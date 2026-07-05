"""
Gmail API sender with proper throttling, jitter, and CAN-SPAM compliance.
- Daily cap (configurable, default 50)
- Min seconds between sends + random jitter
- Per-domain cap
- List-Unsubscribe header
- Physical address in body
- Logs every send to logs/sent.csv
"""

from __future__ import annotations

import base64
import csv
import json
import os
import random
import time
from datetime import datetime, timezone
from email.message import EmailMessage
from email.utils import formataddr, make_msgid
from pathlib import Path

import yaml
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from enrich import read_csv, Contact
from personalize import load_profile, render_email


CONFIG_DIR = Path(os.environ.get("OUTREACH_GMAIL_DIR", Path.home() / ".config" / "outreach"))
TOKEN = CONFIG_DIR / "token.json"
DEFAULT_PROFILE = Path(__file__).parent / ".." / "candidate_profile.md"


def get_service():
    if not TOKEN.exists():
        raise SystemExit(
            f"No token at {TOKEN}. Run `python gmail_auth.py` first."
        )
    creds = Credentials.from_authorized_user_file(str(TOKEN), [
        "https://www.googleapis.com/auth/gmail.send",
        "https://www.googleapis.com/auth/gmail.compose",
    ])
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        TOKEN.write_text(creds.to_json())
    return build("gmail", "v1", credentials=creds, cache_discovery=False)


def build_mime(sender_name: str, sender_email: str,
               to_name: str, to_email: str,
               subject: str, body: str,
               physical_address: str) -> EmailMessage:
    msg = EmailMessage()
    msg["From"] = formataddr((sender_name, sender_email))
    msg["To"] = formataddr((to_name, to_email))
    msg["Subject"] = subject
    msg["Date"] = datetime.now(timezone.utc).strftime("%a, %d %b %Y %H:%M:%S +0000")
    msg["Message-ID"] = make_msgid(domain=sender_email.split("@")[1])
    # CAN-SPAM: List-Unsubscribe header
    msg["List-Unsubscribe"] = f"<mailto:{sender_email}?subject=unsubscribe>"
    msg["List-Unsubscribe-Post"] = "List-Unsubscribe=One-Click"
    msg.set_content(body)
    return msg


def send_one(service, sender_email: str, msg: EmailMessage) -> str:
    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
    sent = service.users().messages().send(userId="me", body={"raw": raw}).execute()
    return sent.get("id", "")


def append_log(log_path: Path, row: dict) -> None:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    exists = log_path.exists()
    with log_path.open("a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(row.keys()))
        if not exists:
            w.writeheader()
        w.writerow(row)


def run_send(path_in: Path, log_path: Path, cfg: dict) -> None:
    contacts = read_csv(path_in)
    sender = cfg["sender"]
    limits = cfg["limits"]
    profile = load_profile(Path(cfg.get("profile_path", DEFAULT_PROFILE)))

    # Only send to rows we trust
    eligible = [c for c in contacts
                if c.email_status in ("verified", "xray_hit", "catch_all")
                and c.email_candidate]
    eligible.sort(key=lambda c: -c.priority)

    print(f"Eligible contacts (verified + xray_hit + catch_all): {len(eligible)}")
    if not eligible:
        print("Nothing to send.")
        return

    service = get_service()

    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    sent_today = 0
    domain_counts: dict[str, int] = {}

    for c in eligible:
        if sent_today >= limits["daily_cap"]:
            print(f"Hit daily cap {limits['daily_cap']}. Stopping.")
            break
        domain = c.email_candidate.split("@", 1)[1]
        if domain_counts.get(domain, 0) >= limits["per_domain_cap"]:
            print(f"Hit per-domain cap for {domain}. Skipping {c.email_candidate}.")
            continue

        subject, body = render_email(
            c, profile,
            sender_addr=sender["email"],
            physical_address=sender["physical_address"],
        )

        msg = build_mime(
            sender_name=sender["name"],
            sender_email=sender["email"],
            to_name=c.name,
            to_email=c.email_candidate,
            subject=subject,
            body=body,
            physical_address=sender["physical_address"],
        )

        try:
            msg_id = send_one(service, sender["email"], msg)
            status = "sent"
        except HttpError as e:
            status = f"error:{e.resp.status}"
            print(f"  Gmail API error sending to {c.email_candidate}: {e}")

        append_log(log_path, {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "to": c.email_candidate,
            "name": c.name,
            "company": c.company,
            "subject": subject,
            "gmail_id": msg_id,
            "status": status,
            "priority": c.priority,
        })

        sent_today += 1
        domain_counts[domain] = domain_counts.get(domain, 0) + 1

        if sent_today < limits["daily_cap"]:
            delay = limits["min_seconds_between"] + random.uniform(
                limits["jitter_seconds_min"], limits["jitter_seconds_max"]
            )
            print(f"  [{sent_today}/{limits['daily_cap']}] Sent {c.email_candidate} — sleeping {delay:.0f}s")
            time.sleep(delay)

    print(f"\nDone. Sent {sent_today} emails today. Log: {log_path}")


def main() -> int:
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--input", required=True, type=Path)
    p.add_argument("--log", type=Path, default=Path("logs/sent.csv"))
    p.add_argument("--config", type=Path, default=Path(__file__).parent / "config.yaml")
    args = p.parse_args()

    with args.config.open() as f:
        cfg = yaml.safe_load(f)

    run_send(args.input, args.log, cfg)
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())