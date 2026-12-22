"""High-water marks for incremental extraction, stored as JSON in the lake.

s3://<lake>/_state/watermarks/<source>/<entity>.json
{
  "current": "2026-10-31T23:59:58+00:00",            # max updated_at loaded so far
  "runs": {"<run_id>": {"from": "...", "to": "..."}}  # window each run used
}

Why remember each run's window? Idempotency. If run X loads rows with
updated_at > W and then advances the mark to W2, a RERUN of X must load the
same rows again (> W), not the empty set (> W2). So a rerun reuses the
"from" value it recorded the first time.
"""

import json
import os

import boto3
from botocore.exceptions import ClientError

LAKE_BUCKET = os.getenv("LAKE_BUCKET", "cdebite-lake-340752803932")
REGION = os.getenv("AWS_REGION", "eu-central-1")


def _key(source: str, entity: str) -> str:
    return f"_state/watermarks/{source}/{entity}.json"


def _s3():
    return boto3.client("s3", region_name=REGION)


def read_state(source: str, entity: str, bucket: str = LAKE_BUCKET) -> dict:
    try:
        obj = _s3().get_object(Bucket=bucket, Key=_key(source, entity))
        return json.loads(obj["Body"].read())
    except ClientError as e:
        if e.response["Error"]["Code"] in ("NoSuchKey", "404"):
            return {"current": None, "runs": {}}  # first run ever -> full load
        raise


def window_start(state: dict, run_id: str) -> str | None:
    """Lower bound for this run: the recorded 'from' on a rerun, else the current mark."""
    if run_id in state["runs"]:
        return state["runs"][run_id]["from"]
    return state["current"]


def window_end(state: dict, run_id: str) -> str | None:
    """Upper bound: on a rerun, the 'to' recorded first time (same rows again); else open-ended."""
    if run_id in state["runs"]:
        return state["runs"][run_id]["to"]
    return None


def commit(
    source: str, entity: str, run_id: str, start: str | None, new_max: str | None,
    bucket: str = LAKE_BUCKET,
) -> dict:
    """Record this run's window and advance the mark. Call only AFTER the data write succeeded."""
    state = read_state(source, entity, bucket)
    end = new_max or start  # no new rows -> mark stays where it was
    state["runs"][run_id] = {"from": start, "to": end}
    if end and (state["current"] is None or end > state["current"]):
        state["current"] = end
    _s3().put_object(
        Bucket=bucket, Key=_key(source, entity),
        Body=json.dumps(state, indent=2).encode(), ContentType="application/json",
    )
    return state
