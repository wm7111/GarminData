"""
test_sync.py — validates garmin_sync.py logic without real credentials.

Three test levels:
  Level 1 (always):  imports, data-shaping logic, row structure
  Level 2 (env set): Google Sheets write (needs SHEET_ID + GOOGLE_SERVICE_ACCOUNT_JSON)
  Level 3 (env set): Full Garmin fetch (needs all 5 env vars + GARMIN_TOKENS_B64)

Run:
    python test_sync.py
"""

import os
import json
import base64
import pathlib
import sys
from unittest.mock import MagicMock, patch
from datetime import date, timedelta

print("=" * 60)
print("LEVEL 1: Logic & imports (no credentials needed)")
print("=" * 60)

# --- Test 1: imports ---
try:
    import garmin_sync
    print("✅ garmin_sync.py imports OK")
except ImportError as e:
    print(f"❌ Import failed: {e}")
    sys.exit(1)

# --- Test 2: restore_garmin_tokens writes the file correctly ---
fake_token = {"jti": "test-token", "sub": "test@example.com"}
fake_b64 = base64.b64encode(json.dumps(fake_token).encode()).decode()

os.environ["GARMIN_TOKENS_B64"] = fake_b64
garmin_sync.restore_garmin_tokens()

token_path = pathlib.Path.home() / ".garminconnect" / "garmin_tokens.json"
assert token_path.exists(), "Token file was not created"
written = json.loads(token_path.read_text())
assert written == fake_token, f"Token content mismatch: {written}"
print("✅ restore_garmin_tokens() writes token file correctly")

# --- Test 3: row shape from fetch_garmin_data (mocked Garmin) ---
mock_stats = {
    "totalSteps": 9842,
    "restingHeartRate": 52,
    "bodyBatteryMostRecentValue": 74,
}
mock_sleep = {
    "dailySleepDTO": {
        "sleepTimeSeconds": 27720,   # 7.7 hours
        "deepSleepSeconds": 5400,    # 1.5 hours
        "sleepScores": {"overall": {"value": 81}},
    }
}
mock_hrv = {
    "hrvSummary": {
        "lastNightAvg": 58.3,
        "status": "BALANCED",
    }
}

with patch("garmin_sync.Garmin") as MockGarmin:
    instance = MockGarmin.return_value
    instance.get_stats.return_value = mock_stats
    instance.get_sleep_data.return_value = mock_sleep
    instance.get_hrv_data.return_value = mock_hrv

    os.environ["GARMIN_EMAIL"] = "test@example.com"
    os.environ["GARMIN_PASSWORD"] = "testpass"

    target = (date.today() - timedelta(days=1)).isoformat()
    row = garmin_sync.fetch_garmin_data(target)

print(f"\nRow produced: {row}")
assert row[0] == target,                    f"Date wrong: {row[0]}"
assert row[1] == 9842,                      f"Steps wrong: {row[1]}"
assert row[2] == 52,                        f"Resting HR wrong: {row[2]}"
assert row[3] == 74,                        f"Body Battery wrong: {row[3]}"
assert row[4] == round(27720/3600, 2),      f"Sleep hours wrong: {row[4]}"
assert row[5] == round(5400/3600, 2),       f"Deep sleep wrong: {row[5]}"
assert row[6] == 81,                        f"Sleep score wrong: {row[6]}"
assert row[7] == 58.3,                      f"HRV avg wrong: {row[7]}"
assert row[8] == "BALANCED",               f"HRV status wrong: {row[8]}"
print("✅ fetch_garmin_data() returns correct 9-column row")

# --- Test 4: handles missing/None fields gracefully ---
with patch("garmin_sync.Garmin") as MockGarmin:
    instance = MockGarmin.return_value
    instance.get_stats.return_value = {}
    instance.get_sleep_data.return_value = {}
    instance.get_hrv_data.return_value = {}

    sparse_row = garmin_sync.fetch_garmin_data(target)

assert sparse_row[1] is None,  "Steps should be None when missing"
assert sparse_row[4] == 0.0,   "Sleep hours should be 0.0 when missing"
assert sparse_row[7] is None,  "HRV avg should be None when missing"
print("✅ fetch_garmin_data() handles missing/empty Garmin data gracefully")

# --- Test 5: append_to_sheet (mocked gspread) ---
fake_sa_json = {
    "type": "service_account",
    "project_id": "test-project",
    "private_key_id": "key-id",
    "private_key": "-----BEGIN RSA PRIVATE KEY-----\nMIIEowIBAAKCAQEA0Z3VS5JJcds3xHn/ygWep4PAtEsHAcPmFCGrbTALNwKNHxKI\n-----END RSA PRIVATE KEY-----\n",
    "client_email": "garmin-sync@test-project.iam.gserviceaccount.com",
    "client_id": "123456789",
    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
    "token_uri": "https://oauth2.googleapis.com/token",
}
os.environ["GOOGLE_SERVICE_ACCOUNT_JSON"] = json.dumps(fake_sa_json)
os.environ["SHEET_ID"] = "fake-sheet-id"

with patch("garmin_sync.Credentials.from_service_account_info") as mock_creds, \
     patch("garmin_sync.gspread.authorize") as mock_gc:

    mock_sheet = MagicMock()
    mock_gc.return_value.open_by_key.return_value.sheet1 = mock_sheet

    test_row = [target, 9842, 52, 74, 7.7, 1.5, 81, 58.3, "BALANCED"]
    garmin_sync.append_to_sheet(test_row)

    mock_gc.return_value.open_by_key.assert_called_once_with("fake-sheet-id")
    mock_sheet.append_row.assert_called_once_with(test_row, value_input_option="USER_ENTERED")
    print("✅ append_to_sheet() calls gspread with correct sheet ID and row")

print()
print("=" * 60)
print("LEVEL 1 COMPLETE — all logic tests passed ✅")
print("=" * 60)

# --- Level 2: real Google Sheets write ---
print()
print("=" * 60)
print("LEVEL 2: Real Google Sheets write (optional)")
print("=" * 60)

real_sheet_id = os.environ.get("SHEET_ID", "").strip()
real_sa_json  = os.environ.get("GOOGLE_SERVICE_ACCOUNT_JSON", "").strip()

if not real_sheet_id or real_sheet_id == "fake-sheet-id" or not real_sa_json or "fake_sa_json" in real_sa_json:
    print("⏭  Skipped — set SHEET_ID and GOOGLE_SERVICE_ACCOUNT_JSON to run this test.")
else:
    try:
        test_row = ["TEST-ROW-DELETE-ME", 0, 0, 0, 0, 0, 0, 0, "TEST"]
        garmin_sync.append_to_sheet(test_row)
        print(f"✅ Wrote test row to sheet {real_sheet_id} — delete it after verifying.")
    except Exception as e:
        print(f"❌ Sheet write failed: {type(e).__name__}: {e}")

# --- Level 3: real Garmin fetch ---
print()
print("=" * 60)
print("LEVEL 3: Real Garmin fetch (optional)")
print("=" * 60)

real_email    = os.environ.get("GARMIN_EMAIL", "test@example.com")
real_password = os.environ.get("GARMIN_PASSWORD", "testpass")
real_tokens   = os.environ.get("GARMIN_TOKENS_B64", fake_b64)

if real_email == "test@example.com" or real_password == "testpass":
    print("⏭  Skipped — set GARMIN_EMAIL, GARMIN_PASSWORD, and GARMIN_TOKENS_B64 to run this test.")
else:
    try:
        garmin_sync.restore_garmin_tokens()
        target = (date.today() - timedelta(days=1)).isoformat()
        row = garmin_sync.fetch_garmin_data(target)
        print(f"✅ Fetched real Garmin data for {target}:")
        cols = ["Date","Steps","Resting HR","Body Battery","Sleep Hrs",
                "Deep Sleep Hrs","Sleep Score","HRV Avg","HRV Status"]
        for col, val in zip(cols, row):
            print(f"   {col:20s}: {val}")
    except Exception as e:
        print(f"❌ Garmin fetch failed: {type(e).__name__}: {e}")
