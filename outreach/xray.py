"""
Google X-ray search for emails.
Uses Google's own search index to find recruiter emails that pattern+verify missed.
Rate-limited and polite — Google's anti-bot is aggressive.
"""

from __future__ import annotations

import csv
import random
import re
import sys
import time
from pathlib import Path
from urllib.parse import quote_plus, parse_qs, urlparse
import requests
import yaml
from bs4 import BeautifulSoup  # type: ignore

from enrich import read_csv, write_csv, Contact


EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")


def xray_query(first: str, last: str, domain: str) -> str:
    return f'"{first}.{last}@{domain}" OR "{first}{last}@{domain}" site:linkedin.com OR site:{domain}'


def xray_search(query: str, *, user_agent: str, max_results: int = 5) -> list[str]:
    url = f"https://www.google.com/search?q={quote_plus(query)}&num={max_results}"
    headers = {"User-Agent": user_agent, "Accept-Language": "en-US,en;q=0.9"}
    try:
        r = requests.get(url, headers=headers, timeout=15)
    except requests.RequestException:
        return []
    if r.status_code != 200:
        return []
    soup = BeautifulSoup(r.text, "html.parser")
    snippets = []
    for block in soup.select("div.VwiC3b, div.BNeawe.s3v9rd.AP7Wnd, div.BNeawe"):
        txt = block.get_text(" ", strip=True)
        if txt:
            snippets.append(txt)
    emails = set()
    for s in snippets:
        for m in EMAIL_RE.findall(s):
            emails.add(m.lower())
    return sorted(emails)


def run_xray(path_in: Path, path_out: Path, cfg: dict) -> None:
    contacts = read_csv(path_in)
    xcfg = cfg["xray"]
    cap = xcfg["daily_query_cap"]
    delay = xcfg["min_seconds_between"]

    print(f"Loaded {len(contacts)} contacts. X-ray daily cap = {cap}")

    queried = 0
    for c in contacts:
        if c.email_status in ("verified",):
            continue
        if not c.first or not c.last or not c.domain:
            continue
        if queried >= cap:
            print(f"Hit daily cap ({cap}). Stopping.")
            break
        q = xray_query(c.first, c.last.split()[-1], c.domain)
        emails = xray_search(q, user_agent=xcfg["user_agent"])
        if emails:
            c.email_candidate = emails[0]
            c.email_status = "xray_hit"
            c.email_confidence = 0.7
            c.notes = (c.notes + " | " if c.notes else "") + "found via xray"
        queried += 1
        time.sleep(delay + random.uniform(0, 3))

    write_csv(path_out, contacts)
    print(f"\nWrote {path_out}. Queried {queried} contacts.")


def main() -> int:
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--input", required=True, type=Path)
    p.add_argument("--output", required=True, type=Path)
    p.add_argument("--config", type=Path, default=Path(__file__).parent / "config.yaml")
    args = p.parse_args()

    with args.config.open() as f:
        cfg = yaml.safe_load(f)

    run_xray(args.input, args.output, cfg)
    return 0


if __name__ == "__main__":
    sys.exit(main())