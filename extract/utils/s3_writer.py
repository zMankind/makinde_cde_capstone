"""Write a DataFrame to the raw layer of the lake as Parquet.

Path convention (one file per entity per run):
    s3://<lake>/raw/<source>/<entity>/ingest_date=YYYY-MM-DD/run_id=<run_id>/data.parquet

Idempotency: the key depends only on (source, entity, ingest_date, run_id), so
re-running the same run overwrites its own file instead of appending a duplicate.
"""

import io
import os
from datetime import datetime, timezone

import boto3
import pandas as pd

from extract.utils.naming import normalise_columns

LAKE_BUCKET = os.getenv("LAKE_BUCKET", "cdebite-lake-340752803932")
REGION = os.getenv("AWS_REGION", "eu-central-1")


def raw_key(source: str, entity: str, ingest_date: str, run_id: str) -> str:
    safe_run_id = run_id.replace(":", "-").replace("+", "_")  # Airflow run_ids contain ':' and '+'
    return f"raw/{source}/{entity}/ingest_date={ingest_date}/run_id={safe_run_id}/data.parquet"


def add_metadata(df: pd.DataFrame, source: str, run_id: str) -> pd.DataFrame:
    """Normalise column names and append lineage columns. Values are left untouched."""
    out = df.copy()
    out.columns = normalise_columns(out.columns)
    out["_loaded_at"] = pd.Timestamp(datetime.now(timezone.utc))
    out["_source_system"] = source
    out["_run_id"] = run_id
    return out


def write_raw(
    df: pd.DataFrame,
    source: str,
    entity: str,
    ingest_date: str,
    run_id: str,
    bucket: str = LAKE_BUCKET,
) -> dict:
    """Add metadata, write Parquet to S3 (overwrite), return a small summary for logs."""
    out = add_metadata(df, source, run_id)
    buf = io.BytesIO()
    out.to_parquet(buf, index=False, engine="pyarrow")  # Snappy-compressed by default
    key = raw_key(source, entity, ingest_date, run_id)
    boto3.client("s3", region_name=REGION).put_object(Bucket=bucket, Key=key, Body=buf.getvalue())
    return {"entity": entity, "rows": len(out), "s3_uri": f"s3://{bucket}/{key}"}
