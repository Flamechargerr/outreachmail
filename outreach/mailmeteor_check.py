#!/usr/bin/env python3
"""
Mailmeteor batch email checker.

Uses Playwright MCP to drive mailmeteor.com/tools/linkedin-email-finder
and extract (email, status, current_company) for each LinkedIn profile URL.

Usage:
    python mailmeteor_check.py --input data/leads/all_recruiters.csv \
                               --output data/leads/with_mailmeteor.csv \
                               --limit 50

Notes:
- Each lookup takes 4-7s + load time. Be patient.
- Mailmeteor's free tier will rate-limit / captcha eventually.
- If a CAPTCHA appears, we back off for 5 min and skip that lead.
- Output columns: input cols + mailmeteor_email, mailmeteor_status,
  mailmeteor_company, mailmeteor_title.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import subprocess
import sys
import time
from pathlib import Path


# Match the mailmeteor results region. The pattern is:
#   "heading <name>"  then  "status: <valid|unknown|invalid|risk>"
#   then  "<email>"  and  "img <company>"
EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
STATUS_RE = re.compile(r'Email status:\s*(\w+)', re.IGNORECASE)


def mavis_call(tool: str, args: dict, timeout: int = 60) -> dict:
    """Call playwright MCP and return parsed JSON or raw stdout."""
    try:
        result = subprocess.run(
            ["mavis", "mcp", "call", "playwright", tool, json.dumps(args)],
            capture_output=True, text=True, timeout=timeout,
        )
        return {"ok": result.returncode == 0, "stdout": result.stdout, "stderr": result.stderr}
    except subprocess.TimeoutExpired:
        return {"ok": False, "stdout": "", "stderr": "timeout"}
    except Exception as e:
        return {"ok": False, "stdout": "", "stderr": str(e)}


def playwright_navigate(url: str) -> bool:
    r = mavis_call("browser_navigate", {"url": url}, timeout=60)
    return r["ok"] and "Page URL" in r["stdout"]


def playwright_snapshot() -> str:
    """Get accessibility snapshot text."""
    r = mavis_call("browser_snapshot", {}, timeout=30)
    return r.get("stdout", "") if r["ok"] else ""


def playwright_close():
    mavis_call("browser_close", {}, timeout=10)


def playwright_wait(seconds: int):
    mavis_call("browser_wait_for", {"time": seconds}, timeout=seconds + 5)


def parse_mailmeteor_result(snapshot: str) -> dict:
    """Parse the snapshot text for email + status + (best-effort) company/title."""
    out = {"email": "", "status": "", "company": "", "title": ""}

    # Email — find first line that is just an email pattern (after status)
    lines = snapshot.splitlines()
    status_idx = -1
    for i, line in enumerate(lines):
        if "Email status:" in line:
            status_idx = i
            m = STATUS_RE.search(line)
            if m:
                out["status"] = m.group(1).lower()
            break

    # Walk lines after status, find the email line and the company line
    # Pattern (after status):
    #   - 'img "Status: valid"'      (alt line for status indicator)
    #   - text: valid
    #   - generic [ref=eXX]: <email>           <-- EMAIL
    #   - button "Copy email..."
    #   - generic [ref=eXX]:                   <-- empty generic for company
    #     - img "<Company>"                    <-- COMPANY image alt text
    #     - generic [ref=eXX]: <title text>    <-- COMPANY caption
    email_re = re.compile(r"^[-\s]*generic\s*\[ref=[^\]]+\]:\s*([^\s][^\n]*)")
    img_re = re.compile(r"^[-\s]*img\s*\"([^\"]+)\"")

    found_email = False
    found_company_img = False
    for i in range(status_idx + 1 if status_idx >= 0 else 0, len(lines)):
        line = lines[i]
        # Email line: generic with just an email
        if not found_email:
            m = email_re.match(line)
            if m:
                txt = m.group(1).strip()
                if EMAIL_RE.fullmatch(txt):
                    out["email"] = txt
                    found_email = True
                    continue
        # After email, look for img with company alt
        if found_email and not found_company_img:
            m = img_re.match(line)
            if m:
                out["company"] = m.group(1).strip()
                found_company_img = True
                continue

    return out


def detect_captcha_or_block(snapshot: str) -> bool:
    """Heuristic — Mailmeteor may show a captcha or block page."""
    s = snapshot.lower()
    block_signals = ["captcha", "are you human", "verify you are", "rate limit", "too many requests", "blocked"]
    return any(sig in s for sig in block_signals)


def check_one(linkedin_url: str) -> dict:
    """Run a single Mailmeteor check. Returns {email, status, company, title, error}."""
    safe = linkedin_url.replace("https://", "").replace("http://", "")
    mm_url = f"https://mailmeteor.com/tools/linkedin-email-finder?linkedin-url={linkedin_url}"

    if not playwright_navigate(mm_url):
        return {"email": "", "status": "error_navigate", "company": "", "title": "", "error": "navigate_failed"}

    # Wait for async search to complete (typically 3-5s)
    playwright_wait(5)

    snap = playwright_snapshot()
    if not snap:
        return {"email": "", "status": "error_snapshot", "company": "", "title": "", "error": "empty_snapshot"}

    if detect_captcha_or_block(snap):
        return {"email": "", "status": "blocked", "company": "", "title": "", "error": "captcha_or_rate_limit"}

    # If still searching, wait longer
    if "Searching" in snap:
        playwright_wait(5)
        snap = playwright_snapshot()
        if detect_captcha_or_block(snap):
            return {"email": "", "status": "blocked", "company": "", "title": "", "error": "captcha_or_rate_limit"}

    return parse_mailmeteor_result(snap)


def load_input(path: Path) -> list[dict]:
    with path.open() as f:
        return list(csv.DictReader(f))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--limit", type=int, default=0, help="0 = all rows")
    parser.add_argument("--start", type=int, default=0, help="skip first N rows")
    parser.add_argument("--sleep", type=float, default=2.0, help="seconds between requests")
    parser.add_argument("--resume", action="store_true", help="skip rows already in output")
    args = parser.parse_args()

    rows = load_input(args.input)
    if args.start:
        rows = rows[args.start :]
    if args.limit:
        rows = rows[: args.limit]

    # Resume support
    done_usernames: set[str] = set()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    file_exists = args.output.exists() and args.resume
    if file_exists:
        with args.output.open() as f:
            for r in csv.DictReader(f):
                u = r.get("username", "").strip()
                if u:
                    done_usernames.add(u)
        print(f"[mm] resume — {len(done_usernames)} already done")
    else:
        # write header
        with args.output.open("w", newline="") as f:
            w = csv.writer(f)
            w.writerow(list(rows[0].keys()) + [
                "mailmeteor_email", "mailmeteor_status", "mailmeteor_company",
                "mailmeteor_title", "mm_error",
            ])

    todo = [r for r in rows if r.get("username", "").strip().lower() not in done_usernames]
    print(f"[mm] {len(todo)} to check")

    out_f = args.output.open("a", newline="")
    fieldnames = list(rows[0].keys()) + [
        "mailmeteor_email", "mailmeteor_status", "mailmeteor_company",
        "mailmeteor_title", "mm_error",
    ]
    writer = csv.DictWriter(out_f, fieldnames=fieldnames)
    # header already written; in resume mode, still need writer

    consecutive_blocks = 0
    for i, row in enumerate(todo):
        url = row.get("linkedin", "").strip()
        username = row.get("username", "").strip()
        if not url:
            continue
        print(f"[{i+1}/{len(todo)}] {username}")
        result = check_one(url)
        print(f"   → {result.get('email','-')} [{result.get('status','-')}] {result.get('company','')}")

        out_row = {**row, **{
            "mailmeteor_email": result.get("email", ""),
            "mailmeteor_status": result.get("status", ""),
            "mailmeteor_company": result.get("company", ""),
            "mailmeteor_title": result.get("title", ""),
            "mm_error": result.get("error", ""),
        }}
        writer.writerow(out_row)
        out_f.flush()

        if result.get("status") == "blocked":
            consecutive_blocks += 1
            if consecutive_blocks >= 3:
                print(f"[mm] 3 consecutive blocks — backing off 5 min")
                playwright_wait(300)
                consecutive_blocks = 0
            else:
                playwright_wait(int(args.sleep * 5))
        else:
            consecutive_blocks = 0
            playwright_wait(int(args.sleep))

    out_f.close()
    playwright_close()
    print(f"[mm] done — wrote {args.output}")


if __name__ == "__main__":
    main()