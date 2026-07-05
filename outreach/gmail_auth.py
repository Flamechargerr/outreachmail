"""
One-time OAuth setup for Gmail API.
Run this, sign in via browser, and credentials.json + token.json land in ~/.config/outreach/
"""

from __future__ import annotations

import os
from pathlib import Path

from google_auth_oauthlib.flow import InstalledAppFlow
from google.oauth2.credentials import Credentials

SCOPES = [
    "https://www.googleapis.com/auth/gmail.send",
    "https://www.googleapis.com/auth/gmail.compose",
]

CONFIG_DIR = Path(os.environ.get("OUTREACH_GMAIL_DIR", Path.home() / ".config" / "outreach"))
CONFIG_DIR.mkdir(parents=True, exist_ok=True)
CLIENT_SECRET = CONFIG_DIR / "client_secret.json"
TOKEN = CONFIG_DIR / "token.json"


def main() -> int:
    if not CLIENT_SECRET.exists():
        print(
            f"\nMissing {CLIENT_SECRET}.\n\n"
            "1. Go to https://console.cloud.google.com/\n"
            "2. Create a project, enable Gmail API.\n"
            "3. OAuth consent screen → External → add your email as test user.\n"
            "4. Credentials → Create OAuth client ID → Desktop app → download JSON.\n"
            f"5. Save it as {CLIENT_SECRET}\n"
            "6. Re-run this script.\n"
        )
        return 1

    flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT_SECRET), SCOPES)
    creds = flow.run_local_server(port=0, open_browser=True)
    TOKEN.write_text(creds.to_json())
    print(f"\nWrote {TOKEN}. You can now use send.py.")
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())