# Garmin Sync

Daily sync of Garmin Connect health data → Google Sheets, run automatically as a Claude Routine.

## What it tracks

| Column | Garmin field |
|---|---|
| Date | Yesterday's date |
| Steps | Total daily steps |
| Resting HR | Resting heart rate (bpm) |
| Body Battery | Most recent Body Battery value |
| Sleep Hours | Total sleep (hours) |
| Deep Sleep Hours | Deep sleep (hours) |
| Sleep Score | Overall sleep score |
| HRV Avg | Last night's average HRV |
| HRV Status | HRV status label |

## Setup

### 1. Google Sheets header row

Add this as row 1 of your sheet before the first data sync:

```
Date | Steps | Resting HR | Body Battery | Sleep Hours | Deep Sleep Hours | Sleep Score | HRV Avg | HRV Status
```

### 2. Google service account

1. Create a service account in [Google Cloud Console](https://console.cloud.google.com).
2. Enable the **Google Sheets API** for the project.
3. Download the JSON key file.
4. Share your target Google Sheet with the service account's `client_email` (Editor access).

### 3. Garmin token generation (one-time, run locally)

Because Garmin uses MFA, you must log in once locally to generate cached tokens:

```bash
pip install -r requirements.txt
python auth_once.py
```

Then base64-encode the token file:

**Windows PowerShell:**
```powershell
[Convert]::ToBase64String([IO.File]::ReadAllBytes("$env:USERPROFILE\.garminconnect\garmin_tokens.json"))
```

**Mac/Linux:**
```bash
base64 -i ~/.garminconnect/garmin_tokens.json
```

### 4. Environment variables (set in Claude Routine)

| Variable | Value |
|---|---|
| `GARMIN_EMAIL` | Your Garmin account email |
| `GARMIN_PASSWORD` | Your Garmin account password |
| `GARMIN_TOKENS_B64` | Base64-encoded token file from step 3 |
| `SHEET_ID` | Google Sheet ID from the URL (`/spreadsheets/d/[THIS]/edit`) |
| `GOOGLE_SERVICE_ACCOUNT_JSON` | Full contents of the JSON key file from step 2 |

### 5. Claude Routine allowed domains

Add these to the routine's allowed domains list:

- `connect.garmin.com`
- `connectapi.garmin.com`
- `sso.garmin.com`
- `diauth.garmin.com`
- `sheets.googleapis.com`

### 6. Routine prompt

```
Run the Garmin Connect daily sync. Specifically:
1. Run `pip install -r requirements.txt` to install dependencies.
2. Run `python garmin_sync.py`.
3. Confirm the script printed a line beginning with "Synced" and that it did not raise an exception.
4. If the script failed, report the exception type and message clearly. If it succeeded, report the date and row that was synced.
Do not commit anything to the repository. Do not modify any files.
```

## Token refresh

Garmin tokens rotate over time. If the routine starts failing with auth errors, re-run `auth_once.py` locally, re-encode, and update `GARMIN_TOKENS_B64` in the routine's env vars.
