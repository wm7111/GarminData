import os
import json
import base64
import pathlib
from datetime import date, timedelta
from garminconnect import Garmin
import gspread
from google.oauth2.service_account import Credentials


def restore_garmin_tokens():
    """Write cached Garmin OAuth tokens from env var to disk."""
    tokens_b64 = os.environ.get("GARMIN_TOKENS_B64")
    if tokens_b64:
        token_dir = pathlib.Path.home() / ".garminconnect"
        token_dir.mkdir(exist_ok=True)
        (token_dir / "garmin_tokens.json").write_bytes(
            base64.b64decode(tokens_b64)
        )


def fetch_garmin_data(target_date):
    garmin = Garmin(os.environ["GARMIN_EMAIL"], os.environ["GARMIN_PASSWORD"])
    garmin.login()

    stats = garmin.get_stats(target_date) or {}
    sleep = garmin.get_sleep_data(target_date) or {}
    hrv = garmin.get_hrv_data(target_date) or {}

    sleep_dto = sleep.get("dailySleepDTO", {}) or {}
    sleep_scores = sleep_dto.get("sleepScores", {}) or {}
    hrv_summary = hrv.get("hrvSummary", {}) if hrv else {}

    return [
        target_date,
        stats.get("totalSteps"),
        stats.get("restingHeartRate"),
        stats.get("bodyBatteryMostRecentValue"),
        round((sleep_dto.get("sleepTimeSeconds") or 0) / 3600, 2),
        round((sleep_dto.get("deepSleepSeconds") or 0) / 3600, 2),
        sleep_scores.get("overall", {}).get("value"),
        hrv_summary.get("lastNightAvg"),
        hrv_summary.get("status"),
    ]


def append_to_sheet(row):
    creds_json = json.loads(os.environ["GOOGLE_SERVICE_ACCOUNT_JSON"])
    creds = Credentials.from_service_account_info(
        creds_json,
        scopes=["https://www.googleapis.com/auth/spreadsheets"],
    )
    gc = gspread.authorize(creds)
    sheet = gc.open_by_key(os.environ["SHEET_ID"]).sheet1
    sheet.append_row(row, value_input_option="USER_ENTERED")


def main():
    restore_garmin_tokens()
    target = (date.today() - timedelta(days=1)).isoformat()
    row = fetch_garmin_data(target)
    append_to_sheet(row)
    print(f"Synced {target}: {row}")


if __name__ == "__main__":
    main()
