"""Extract the 6 Supabase tables to the raw layer of the lake.

- Incremental tables (have updated_at): rows with updated_at in (from, to],
  where `from` is the watermark and `to` is open-ended on a first run, or the
  recorded upper bound on a rerun (so reruns reproduce the same rows).
- Full-load tables (no updated_at): the whole table every run; they're small.

Callable from Airflow (extract_postgres(...)) and from the CLI:
    python -m extract.postgres_extract --tables orders users --dry-run
"""

import argparse
import logging
import time
from datetime import datetime, timezone

import pandas as pd
import psycopg2
from psycopg2 import sql

from extract.utils import watermark
from extract.utils.pg import SCHEMA, get_connection
from extract.utils.s3_writer import write_raw

log = logging.getLogger(__name__)
SOURCE = "postgres"
MAX_ATTEMPTS = 3  # per table, on network errors (Airflow retries the whole task on top)

# table -> incremental column (None = full load)
TABLES = {
    "users": "updated_at",
    "restaurants": "updated_at",
    "orders": "updated_at",
    "payments": "updated_at",
    "order_items": None,
    "couriers": None,
}


def _build_query(table: str, inc_col: str | None, start: str | None, end: str | None):
    query = sql.SQL("select * from {}.{}").format(sql.Identifier(SCHEMA), sql.Identifier(table))
    conditions, params = [], []
    if inc_col and start:
        conditions.append(sql.SQL("{} > %s").format(sql.Identifier(inc_col)))
        params.append(start)
    if inc_col and end:
        conditions.append(sql.SQL("{} <= %s").format(sql.Identifier(inc_col)))
        params.append(end)
    if conditions:
        query += sql.SQL(" where ") + sql.SQL(" and ").join(conditions)
    if inc_col:
        query += sql.SQL(" order by {}").format(sql.Identifier(inc_col))
    return query, params


def extract_table(conn, table: str, run_id: str, ingest_date: str, dry_run: bool = False) -> dict:
    inc_col = TABLES[table]
    start = end = None
    if inc_col:
        state = watermark.read_state(SOURCE, table)
        start, end = watermark.window_start(state, run_id), watermark.window_end(state, run_id)

    query, params = _build_query(table, inc_col, start, end)
    with conn.cursor() as cur:
        cur.execute(query, params)
        df = pd.DataFrame(cur.fetchall(), columns=[c.name for c in cur.description])

    new_max = None
    if inc_col and not df.empty:
        new_max = pd.Timestamp(df[inc_col].max()).isoformat()

    mode = "incremental" if inc_col else "full"
    summary = {"entity": table, "mode": mode, "from": start, "to": end or new_max, "rows": len(df)}
    if dry_run:
        return summary

    # Write first, then advance the watermark: a failed write never skips rows.
    summary.update(write_raw(df, SOURCE, table, ingest_date, run_id))
    if inc_col:
        watermark.commit(SOURCE, table, run_id, start, new_max)
    return summary


def extract_postgres(
    run_id: str, ingest_date: str, tables: list[str] | None = None, dry_run: bool = False
) -> list[dict]:
    """Entry point for Airflow and the CLI. Returns one summary per table."""
    tables = tables or list(TABLES)
    results = []
    conn = get_connection()
    try:
        for table in tables:
            for attempt in range(1, MAX_ATTEMPTS + 1):
                try:
                    result = extract_table(conn, table, run_id, ingest_date, dry_run)
                    break
                except psycopg2.OperationalError as exc:  # network drop, timeout, server closed
                    if attempt == MAX_ATTEMPTS:
                        raise
                    log.warning("postgres %s attempt %d failed (%s); reconnecting", table, attempt, exc)
                    conn.close()
                    time.sleep(5 * attempt)  # simple backoff: 5s, 10s
                    conn = get_connection()
            log.info("postgres %s", result)
            results.append(result)
    finally:
        conn.close()
    return results


def main():
    now = datetime.now(timezone.utc)
    p = argparse.ArgumentParser(description="Extract Supabase tables to the raw lake layer")
    p.add_argument("--tables", nargs="*", choices=list(TABLES), help="default: all 6")
    p.add_argument("--run-id", default=f"manual__{now:%Y-%m-%dT%H:%M:%S}")
    p.add_argument("--ingest-date", default=f"{now:%Y-%m-%d}")
    p.add_argument("--dry-run", action="store_true", help="read + count only; write nothing")
    args = p.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(message)s")
    for r in extract_postgres(args.run_id, args.ingest_date, args.tables, args.dry_run):
        print(r)


if __name__ == "__main__":
    main()
