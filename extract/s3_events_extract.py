"""Extract app_events and driver_gps_pings from the course S3 bucket to our lake.

Source layout (Hive-style partitions):
    s3://cde-capstone-project/cdebite/<entity>/year=YYYY/month=MM/day=DD/part-*.parquet

Window per run: the run date's partition PLUS `lookback_days` earlier ones, so
files that land late in an older partition are still picked up on a later run.
Reprocessed rows are expected; staging dedupes on the primary key.
For backfills, pass an explicit --start-date / --end-date instead.

Callable from Airflow (extract_s3_events(...)) and from the CLI:
    python -m extract.s3_events_extract --start-date 2026-10-01 --end-date 2026-10-31 --dry-run
"""

import argparse
import io
import logging
import os
from datetime import date, datetime, timedelta, timezone

import boto3
import pyarrow as pa
import pyarrow.parquet as pq

from extract.utils.s3_writer import write_raw

log = logging.getLogger(__name__)
SOURCE = "s3"
SOURCE_BUCKET = os.getenv("SOURCE_BUCKET", "cde-capstone-project")
SOURCE_PREFIX = "cdebite"
REGION = os.getenv("AWS_REGION", "eu-central-1")
ENTITIES = ["app_events", "driver_gps_pings"]
DEFAULT_LOOKBACK_DAYS = 3


def date_window(run_date: date, lookback_days: int) -> list[date]:
    """[run_date - lookback, ..., run_date]: 4 partitions with the default lookback of 3."""
    return [run_date - timedelta(days=d) for d in range(lookback_days, -1, -1)]


def date_range(start: date, end: date) -> list[date]:
    return [start + timedelta(days=d) for d in range((end - start).days + 1)]


def partition_prefix(entity: str, d: date) -> str:
    return f"{SOURCE_PREFIX}/{entity}/year={d:%Y}/month={d:%m}/day={d:%d}/"


def read_partition(s3, entity: str, d: date) -> list[pa.Table]:
    """Read every Parquet file in one day's partition, adding partition + lineage columns."""
    tables = []
    pages = s3.get_paginator("list_objects_v2").paginate(
        Bucket=SOURCE_BUCKET, Prefix=partition_prefix(entity, d)
    )
    for page in pages:
        for obj in page.get("Contents", []):
            if not obj["Key"].endswith(".parquet"):
                continue
            body = s3.get_object(Bucket=SOURCE_BUCKET, Key=obj["Key"])["Body"].read()
            t = pq.read_table(io.BytesIO(body))
            n = t.num_rows
            # Partition values live only in the folder names; the brief lists them as columns.
            t = t.append_column("year", pa.array([f"{d:%Y}"] * n))
            t = t.append_column("month", pa.array([f"{d:%m}"] * n))
            t = t.append_column("day", pa.array([f"{d:%d}"] * n))
            t = t.append_column("_source_file", pa.array([f"s3://{SOURCE_BUCKET}/{obj['Key']}"] * n))
            tables.append(t)
    return tables


def extract_entity(
    s3, entity: str, dates: list[date], run_id: str, ingest_date: str, dry_run: bool = False
) -> dict:
    tables, empty_days = [], []
    for d in dates:
        part = read_partition(s3, entity, d)
        if not part:
            empty_days.append(f"{d}")
        tables.extend(part)

    summary = {
        "entity": entity,
        "dates": f"{dates[0]}..{dates[-1]}",
        "partitions_found": len(dates) - len(empty_days),
        "partitions_empty": len(empty_days),
        "rows": sum(t.num_rows for t in tables),
    }
    if dry_run or not tables:
        if not tables:
            log.warning("s3 %s: no files for %s (nothing written)", entity, summary["dates"])
        return summary

    # Same columns in every file today; promote_options tolerates a new nullable column tomorrow.
    df = pa.concat_tables(tables, promote_options="default").to_pandas()
    summary.update(write_raw(df, SOURCE, entity, ingest_date, run_id))
    return summary


def extract_s3_events(
    run_id: str,
    ingest_date: str,
    run_date: str | None = None,
    lookback_days: int = DEFAULT_LOOKBACK_DAYS,
    start_date: str | None = None,
    end_date: str | None = None,
    entities: list[str] | None = None,
    dry_run: bool = False,
) -> list[dict]:
    """Entry point for Airflow and the CLI.

    Daily mode:    run_date (+ lookback_days before it).
    Backfill mode: start_date..end_date inclusive (overrides run_date).
    """
    if start_date and end_date:
        dates = date_range(date.fromisoformat(start_date), date.fromisoformat(end_date))
    else:
        dates = date_window(date.fromisoformat(run_date or ingest_date), lookback_days)

    s3 = boto3.client("s3", region_name=REGION)
    results = []
    for entity in entities or ENTITIES:
        result = extract_entity(s3, entity, dates, run_id, ingest_date, dry_run)
        log.info("s3 %s", result)
        results.append(result)
    return results


def main():
    now = datetime.now(timezone.utc)
    p = argparse.ArgumentParser(description="Extract S3 event/telemetry partitions to the raw lake layer")
    p.add_argument("--entities", nargs="*", choices=ENTITIES, help="default: both")
    p.add_argument("--run-id", default=f"manual__{now:%Y-%m-%dT%H:%M:%S}")
    p.add_argument("--ingest-date", default=f"{now:%Y-%m-%d}")
    p.add_argument("--run-date", help="partition date to process (default: ingest date)")
    p.add_argument("--lookback-days", type=int, default=DEFAULT_LOOKBACK_DAYS)
    p.add_argument("--start-date", help="backfill start (YYYY-MM-DD), with --end-date")
    p.add_argument("--end-date", help="backfill end (YYYY-MM-DD), inclusive")
    p.add_argument("--dry-run", action="store_true", help="read + count only; write nothing")
    args = p.parse_args()
    if bool(args.start_date) != bool(args.end_date):
        p.error("--start-date and --end-date go together")

    logging.basicConfig(level=logging.INFO, format="%(message)s")
    results = extract_s3_events(
        args.run_id, args.ingest_date, args.run_date, args.lookback_days,
        args.start_date, args.end_date, args.entities, args.dry_run,
    )
    for r in results:
        print(r)


if __name__ == "__main__":
    main()
