"""Extract the 4 Google Sheets trackers to the raw layer of the lake.

- Full refresh every run (the sheets are small, static trackers).
- Every cell is read as a STRING: hand-typed dates/numbers stay exactly as
  typed; dbt staging parses them (raw stays raw).
- Spreadsheets are found among those shared with the service account and
  matched by a normalised title, so "Copy of ..." prefixes and the
  "restuarant" typo don't need fixing in Drive.

Callable from Airflow (extract_gsheets(...)) and from the CLI:
    python -m extract.gsheets_extract --dry-run
"""

import argparse
import logging
import re
import time
from datetime import datetime, timezone

import gspread
import pandas as pd

from extract.utils.gsheets import get_client
from extract.utils.s3_writer import write_raw

log = logging.getLogger(__name__)
SOURCE = "gsheets"
MAX_ATTEMPTS = 3

ENTITIES = [
    "marketing_campaigns_promos",
    "courier_shifts_incentives",
    "restaurant_commission_contracts",
    "support_refunds_disputes",
]


def normalise_title(title: str) -> str:
    """'Copy of restuarant_commission_contracts ' -> 'restaurant_commission_contracts'."""
    t = re.sub(r"^\s*copy of\s+", "", title.strip(), flags=re.IGNORECASE).lower()
    t = t.replace("restuarant", "restaurant")  # known typo in the provided sheet title
    return re.sub(r"[^a-z0-9]+", "_", t).strip("_")


def find_spreadsheets(client: gspread.Client) -> dict[str, gspread.Spreadsheet]:
    """Map entity name -> spreadsheet. Fails loudly if a tracker is missing or duplicated."""
    found: dict[str, list[gspread.Spreadsheet]] = {}
    for ss in client.openall():
        found.setdefault(normalise_title(ss.title), []).append(ss)
    mapping = {}
    for entity in ENTITIES:
        matches = found.get(entity, [])
        if len(matches) != 1:
            raise RuntimeError(
                f"Expected exactly 1 spreadsheet for '{entity}', found {len(matches)}. "
                "Is it shared with the service account?"
            )
        mapping[entity] = matches[0]
    return mapping


def sheet_to_frame(ss: gspread.Spreadsheet) -> pd.DataFrame:
    """First tab -> DataFrame of strings. Header = first row; ragged rows padded with ''."""
    worksheets = ss.worksheets()
    if len(worksheets) > 1:
        log.warning("gsheets %s has %d tabs; reading the first ('%s')", ss.title, len(worksheets), worksheets[0].title)
    values = worksheets[0].get_all_values()  # list of lists, every cell a string
    if not values:
        return pd.DataFrame()
    header, rows = values[0], values[1:]
    width = len(header)
    rows = [(r + [""] * width)[:width] for r in rows if any(cell.strip() for cell in r)]  # drop blank rows
    return pd.DataFrame(rows, columns=header, dtype="string")


def extract_entity(ss, entity: str, run_id: str, ingest_date: str, dry_run: bool) -> dict:
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            df = sheet_to_frame(ss)
            break
        except gspread.exceptions.APIError as exc:  # quota (429) or transient Google errors
            if attempt == MAX_ATTEMPTS:
                raise
            log.warning("gsheets %s attempt %d failed (%s); retrying", entity, attempt, exc)
            time.sleep(10 * attempt)

    summary = {"entity": entity, "sheet_title": ss.title, "rows": len(df), "columns": len(df.columns)}
    if not dry_run:
        summary.update(write_raw(df, SOURCE, entity, ingest_date, run_id))
    return summary


def extract_gsheets(
    run_id: str, ingest_date: str, entities: list[str] | None = None, dry_run: bool = False
) -> list[dict]:
    """Entry point for Airflow and the CLI. Returns one summary per sheet."""
    mapping = find_spreadsheets(get_client())
    results = []
    for entity in entities or ENTITIES:
        result = extract_entity(mapping[entity], entity, run_id, ingest_date, dry_run)
        log.info("gsheets %s", result)
        results.append(result)
    return results


def main():
    now = datetime.now(timezone.utc)
    p = argparse.ArgumentParser(description="Extract Google Sheets trackers to the raw lake layer")
    p.add_argument("--entities", nargs="*", choices=ENTITIES, help="default: all 4")
    p.add_argument("--run-id", default=f"manual__{now:%Y-%m-%dT%H:%M:%S}")
    p.add_argument("--ingest-date", default=f"{now:%Y-%m-%d}")
    p.add_argument("--dry-run", action="store_true", help="read + count only; write nothing")
    args = p.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(message)s")
    for r in extract_gsheets(args.run_id, args.ingest_date, args.entities, args.dry_run):
        print(r)


if __name__ == "__main__":
    main()
