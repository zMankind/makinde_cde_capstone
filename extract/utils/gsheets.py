"""Read-only Google Sheets client (service account)."""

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
