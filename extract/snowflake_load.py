"""Load raw Parquet files from the lake into Snowflake RAW tables.

One table per dataset: RAW.<SOURCE>_<ENTITY>, e.g. RAW.POSTGRES_ORDERS,
RAW.S3_APP_EVENTS, RAW.GSHEETS_SUPPORT_REFUNDS_DISPUTES.

Why Python (write_pandas) and not COPY INTO from an external stage?
A stage needs a storage integration, which needs an IAM role, and the course
AWS user has no IAM rights (tested: AccessDenied). write_pandas uploads to
Snowflake's own internal stage and runs COPY under the hood, so we keep bulk-load
performance with no IAM and no AWS keys stored in Snowflake.

Idempotency: before loading a run's file, rows with that _run_id are deleted
from the table, so a rerun replaces its own rows instead of duplicating them.
The raw tables keep every run's rows (history); staging picks the latest.

Callable from Airflow (load_to_snowflake(...)) and from the CLI:
    python -m extract.snowflake_load --run-id initial_load --dry-run
"""

import argparse
import io
import logging
import os

import boto3
import pandas as pd
from snowflake.connector.pandas_tools import write_pandas

from extract.utils.snowflake_conn import get_connection

log = logging.getLogger(__name__)
LAKE_BUCKET = os.getenv("LAKE_BUCKET", "cdebite-lake-340752803932")
REGION = os.getenv("AWS_REGION", "eu-central-1")

DATASETS = {
    "postgres": ["users", "restaurants", "orders", "payments", "order_items", "couriers"],
    "s3": ["app_events", "driver_gps_pings"],
    "gsheets": [
        "marketing_campaigns_promos",
        "courier_shifts_incentives",
        "restaurant_commission_contracts",
        "support_refunds_disputes",
    ],
}


def table_name(source: str, entity: str) -> str:
    return f"{source}_{entity}".upper()


def run_files(s3, source: str, entity: str, run_id: str) -> list[str]:
    """Every data.parquet this run wrote for the dataset (normally one)."""
    safe_run_id = run_id.replace(":", "-").replace("+", "_")
    keys = []
    pages = s3.get_paginator("list_objects_v2").paginate(Bucket=LAKE_BUCKET, Prefix=f"raw/{source}/{entity}/")
    for page in pages:
        for obj in page.get("Contents", []):
            if f"/run_id={safe_run_id}/" in obj["Key"] and obj["Key"].endswith(".parquet"):
                keys.append(obj["Key"])
    return keys


def table_exists(cur, table: str) -> bool:
    cur.execute(f"show tables like '{table}' in schema RAW")
    return cur.fetchone() is not None


def load_dataset(conn, s3, source: str, entity: str, run_id: str, dry_run: bool = False) -> dict:
    table = table_name(source, entity)
    keys = run_files(s3, source, entity, run_id)
    frames = [pd.read_parquet(io.BytesIO(s3.get_object(Bucket=LAKE_BUCKET, Key=k)["Body"].read())) for k in keys]
    df = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
    summary = {"table": f"RAW.{table}", "files": len(keys), "rows": len(df)}
    if dry_run or df.empty:
        if df.empty:
            log.warning("load %s: no files for run %s (nothing loaded)", table, run_id)
        return summary

    df.columns = [c.upper() for c in df.columns]  # unquoted, upper-case identifiers in Snowflake
    with conn.cursor() as cur:
        if table_exists(cur, table):
            cur.execute(f"delete from RAW.{table} where _RUN_ID = %s", (run_id,))
            summary["replaced_rows"] = cur.rowcount
    ok, _, nrows, _ = write_pandas(
        conn, df, table_name=table, schema="RAW",
        auto_create_table=True,   # first load creates the table from the Parquet schema
        quote_identifiers=False,  # ORDERS.ORDER_ID, not "order_id"
        use_logical_type=True,    # keep timezone-aware timestamps as timestamps
    )
    if not ok:
        raise RuntimeError(f"write_pandas failed for RAW.{table}")
    summary["loaded_rows"] = nrows
    return summary


def load_to_snowflake(run_id: str, sources: list[str] | None = None, dry_run: bool = False) -> list[dict]:
    """Entry point for Airflow and the CLI. Loads every dataset the run produced."""
    s3 = boto3.client("s3", region_name=REGION)
    conn = None if dry_run else get_connection()
    results = []
    try:
        for source in sources or list(DATASETS):
            for entity in DATASETS[source]:
                result = load_dataset(conn, s3, source, entity, run_id, dry_run)
                log.info("load %s", result)
                results.append(result)
    finally:
        if conn:
            conn.close()
    return results


def main():
    from dotenv import load_dotenv

    load_dotenv()
    p = argparse.ArgumentParser(description="Load a run's raw Parquet files into Snowflake RAW")
    p.add_argument("--run-id", required=True)
    p.add_argument("--sources", nargs="*", choices=list(DATASETS), help="default: all 3")
    p.add_argument("--dry-run", action="store_true", help="list files + count rows only; load nothing")
    args = p.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(message)s")
    for r in load_to_snowflake(args.run_id, args.sources, args.dry_run):
        print(r)


if __name__ == "__main__":
    main()
