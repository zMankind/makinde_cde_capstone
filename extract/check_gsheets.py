"""Read-only smoke test for the Google Sheets source.

Lists every spreadsheet shared with the service account, with each tab's
header row and data-row count. Prints no cell values beyond the headers.
Run: python -m extract.check_gsheets
"""

import os

import gspread

KEY_PATH = os.getenv("GOOGLE_SA_KEY_PATH", "gcp-sa-cdebite.json")

# Read-only scopes: the service account cannot modify the sheets even by mistake.
SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets.readonly",
    "https://www.googleapis.com/auth/drive.readonly",
]


def get_client() -> gspread.Client:
    return gspread.service_account(filename=KEY_PATH, scopes=SCOPES)


def main():
    client = get_client()
    spreadsheets = client.openall()  # every file shared with the service account
    print(f"{len(spreadsheets)} spreadsheet(s) shared with the service account\n")
    for ss in spreadsheets:
        print(f"== {ss.title}  (id ...{ss.id[-6:]})")
        for ws in ss.worksheets():
            values = ws.get_all_values()  # everything as strings
            header = values[0] if values else []
            print(f"   tab '{ws.title}': {max(len(values) - 1, 0)} rows")
            print(f"   columns: {header}")
        print()


if __name__ == "__main__":
    main()
