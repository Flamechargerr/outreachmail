#!/usr/bin/env python3
"""
Multi-API email verifier — Hunter.io, Snov.io, Tomba.io.

These three have free tiers that can verify a few hundred emails/month combined.
Use this to back up Mailmeteor results and double-check pattern guesses.

Usage:
    python api_verify.py --input data/leads/all_recruiters.csv \
                         --output data/leads/api_verified.csv \
                         --provider hunter \
                         --api-key <YOUR_HUNTER_KEY>

Free tier limits (verify only):
- Hunter.io: 50 verifications/month
- Snov.io:   100 verifications/month
- Tomba.io:  25 verifications/month
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import time
import urllib.parse
from pathlib import Path
import requests


HUNTER_URL = "https://api.hunter.io/v2/email-verifier"
SNOV_URL = "https://api.snov.io/v1/get-emails-verification-status"
TOMBA_URL = "https://api.tomba.io/v1/email-verifier/{email}"


def verify_hunter(email: str, api_key: str) -> dict:
    """Hunter.io Email Verifier. Free: 50/month.
    Returns {status: 'valid'|'invalid'|'accept_all'|'unknown'|'disposable'|'webmail', score: 0-100}"""
    params = {"email": email, "api_key": api_key}
    try:
        r = requests.get(HUNTER_URL, params=params, timeout=15)
        if r.status_code == 429:
            return {"provider": "hunter", "status": "rate_limited", "score": 0, "raw": ""}
        if r.status_code != 200:
            return {"provider": "hunter", "status": "error", "score": 0, "raw": r.text[:200]}
        data = r.json().get("data", {})
        return {
            "provider": "hunter",
            "status": data.get("status", "unknown"),
            "score": data.get("score", 0),
            "raw": json.dumps(data)[:300],
        }
    except Exception as e:
        return {"provider": "hunter", "status": "exception", "score": 0, "raw": str(e)[:200]}


def verify_snov(email: str, api_key: str, secret: str) -> dict:
    """Snov.io Email Verifier. Free: 100 credits/month.
    Returns {status: 'valid'|'invalid'|'unknown'}"""
    try:
        r = requests.post(SNOV_URL, data={"emails[]": email}, auth=(api_key, secret), timeout=15)
        if r.status_code != 200:
            return {"provider": "snov", "status": "error", "score": 0, "raw": r.text[:200]}
        data = r.json()
        result = data.get("data", [{}])[0] if data.get("data") else {}
        # status: 'valid' | 'invalid' | 'catch_all' | 'unknown'
        return {
            "provider": "snov",
            "status": result.get("status", "unknown"),
            "score": 100 if result.get("status") == "valid" else 0,
            "raw": json.dumps(result)[:300],
        }
    except Exception as e:
        return {"provider": "snov", "status": "exception", "score": 0, "raw": str(e)[:200]}


def verify_tomba(email: str, api_key: str, secret: str) -> dict:
    """Tomba.io Email Verifier. Free: 25/month.
    Returns {status: 'valid'|'invalid'|'risky'|'unknown'}"""
    url = TOMBA_URL.format(email=urllib.parse.quote(email))
    try:
        r = requests.get(url, auth=(api_key, secret), timeout=15)
        if r.status_code != 200:
            return {"provider": "tomba", "status": "error", "score": 0, "raw": r.text[:200]}
        data = r.json().get("data", {})
        # status: 'valid' | 'invalid' | 'risky' | 'unknown' | 'webmail'
        smtp_check = data.get("smtp_check", "false") == "true"
        return {
            "provider": "tomba",
            "status": data.get("status", "unknown"),
            "score": data.get("score", 0),
            "raw": json.dumps(data)[:300],
        }
    except Exception as e:
        return {"provider": "tomba", "status": "exception", "score": 0, "raw": str(e)[:200]}


def load_candidates(input_csv: Path) -> list[dict]:
    """Yield rows with a mailmeteor_email (regardless of status) for verification."""
    with input_csv.open() as f:
        rows = list(csv.DictReader(f))
    out = []
    for r in rows:
        email = (r.get("mailmeteor_email") or "").strip()
        if not email or "@" not in email:
            continue
        # Skip already-valid (we trust those) — only verify unknown pattern guesses
        if r.get("mailmeteor_status") == "valid":
            continue
        out.append({**r, "_email_to_check": email})
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--provider", choices=["hunter", "snov", "tomba"], required=True)
    parser.add_argument("--api-key", required=True, help="API key (and for snov/tomba, also :secret)")
    args = parser.parse_args()

    api_key = args.api_key
    secret = ""
    if args.provider in ("snov", "tomba") and ":" in args.api_key:
        api_key, secret = args.api_key.split(":", 1)

    cands = load_candidates(args.input)
    print(f"[api] {len(cands)} candidates to verify via {args.provider}")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = list(cands[0].keys()) + [f"{args.provider}_status", f"{args.provider}_score", f"{args.provider}_raw"]
    out_f = args.output.open("w", newline="")
    writer = csv.DictWriter(out_f, fieldnames=fieldnames)
    writer.writeheader()

    for i, row in enumerate(cands):
        email = row["_email_to_check"]
        if args.provider == "hunter":
            r = verify_hunter(email, api_key)
        elif args.provider == "snov":
            r = verify_snov(email, api_key, secret)
        else:
            r = verify_tomba(email, api_key, secret)

        out_row = {**row,
                   f"{args.provider}_status": r.get("status", ""),
                   f"{args.provider}_score": r.get("score", 0),
                   f"{args.provider}_raw": r.get("raw", "")}
        writer.writerow(out_row)
        out_f.flush()

        print(f"[{i+1}/{len(cands)}] {email:<40} → {r.get('status','-'):<15} (score={r.get('score',0)})")
        if r.get("status") == "rate_limited":
            print(f"[api] rate limited — stopping")
            break
        time.sleep(1.5)  # be polite

    out_f.close()
    print(f"[api] done — {args.output}")


if __name__ == "__main__":
    main()