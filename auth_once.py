"""
One-time script to authenticate with Garmin Connect and cache OAuth tokens locally.
Run this on your own machine (not in CI/cloud) before setting up the routine.

Usage:
    python auth_once.py

After running, your tokens will be cached at:
    Windows: C:\\Users\\<you>\\.garminconnect\\garmin_tokens.json
    Mac/Linux: ~/.garminconnect/garmin_tokens.json

Then base64-encode the token file to use as GARMIN_TOKENS_B64:
    Windows PowerShell:
        [Convert]::ToBase64String([IO.File]::ReadAllBytes("$env:USERPROFILE\\.garminconnect\\garmin_tokens.json"))
    Mac/Linux:
        base64 -i ~/.garminconnect/garmin_tokens.json
"""

from garminconnect import Garmin
import getpass

email = input("Garmin email: ")
password = getpass.getpass("Garmin password: ")

g = Garmin(email, password)
g.login()
print("Logged in successfully. Tokens cached to ~/.garminconnect/")
