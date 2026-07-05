#!/usr/bin/env python3
"""
SMTP verifier for pattern-guessed emails.

For each row with a mailmeteor_email that's "unknown" or empty,
generate pattern candidates (first.last@domain, firstlast@domain, etc.),
do MX lookup on the domain, and SMTP RCPT TO probe to confirm the
address is deliverable.

Usage:
    python smtp_verify.py --input data/leads/with_mailmeteor.csv \
                          --output data/leads/verified.csv
"""

from __future__ import annotations

import argparse
import csv
import re
import smtplib
import socket
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import dns.resolver  # dnspython


# Common company email patterns
PATTERNS = [
    "{first}.{last}",      # john.doe@
    "{first}{last}",        # johndoe@
    "{f}{last}",            # jdoe@
    "{first}",              # john@
    "{first}.{l}",          # john.d@
    "{f}.{last}",           # j.doe@
]


def derive_domain(company: str) -> str:
    """Heuristic company → domain."""
    c = company.lower().strip()
    # Remove common suffixes
    for suf in [" inc", " inc.", " llc", " ltd", " ltd.", " corp", " corp.", ",", "."]:
        c = c.replace(suf, "")
    # Tokenize
    parts = c.split()
    if not parts:
        return ""
    # Drop generic prefixes
    parts = [p for p in parts if p not in ("the", "a")]
    if not parts:
        return ""
    # 1-word company
    if len(parts) == 1:
        return parts[0] + ".com"
    # 2+ words — join (e.g. "jpmorgan" → "jpmorgan.com", "goldman sachs" → "goldmansachs.com")
    return "".join(parts) + ".com"


def derive_alternate_domains(company: str) -> list[str]:
    """Try multiple domain variations."""
    c = company.lower().strip()
    for suf in [" inc", " inc.", " llc", " ltd", " ltd.", " corp", " corp.", ",", "."]:
        c = c.replace(suf, "")
    parts = [p for p in c.split() if p not in ("the", "a", "and", "&")]

    if not parts:
        return []

    candidates = []
    # 1 word
    if len(parts) == 1:
        candidates.append(parts[0] + ".com")
    else:
        candidates.append("".join(parts) + ".com")     # goldmansachs.com
        candidates.append(parts[0] + ".com")            # goldman.com
        # Acronym: gs.com
        if all(len(p) <= 12 for p in parts):
            acronym = "".join(p[0] for p in parts)
            candidates.append(acronym + ".com")

    # Always include .io fallback
    candidates.extend([d.replace(".com", ".io") for d in candidates])
    return candidates


def split_name(name: str) -> tuple[str, str, str]:
    """Return (first, last, f)."""
    parts = name.strip().split()
    if not parts:
        return ("", "", "")
    if len(parts) == 1:
        return (parts[0].lower(), "", parts[0][0].lower())
    first = parts[0].lower()
    last = parts[-1].lower()
    f = first[0]
    return (first, last, f)


def generate_email_candidates(name: str, domain: str) -> list[str]:
    first, last, f = split_name(name)
    if not first:
        return []
    out = []
    for pat in PATTERNS:
        local = pat.format(first=first, last=last, f=f)
        if local and local != ".":
            out.append(f"{local}@{domain}")
    return out


def resolve_mx(domain: str) -> list[str]:
    try:
        answers = dns.resolver.resolve(domain, "MX", lifetime=5)
        # Sort by preference (lowest first)
        return sorted([str(r.exchange).rstrip(".") for r in answers], key=lambda x: 0)
    except Exception:
        return []


def smtp_check(email: str, mx_hosts: list[str]) -> tuple[str, str]:
    """SMTP RCPT TO probe. Returns (status, detail)."""
    if not mx_hosts:
        return ("no_mx", "no mx hosts")
    mx = mx_hosts[0]
    try:
        with smtplib.SMTP(timeout=8) as s:
            s.connect(mx, 25)
            s.helo("verifier.local")
            s.mail("verifier@verifier.local")
            code, msg = s.rcpt(email)
            s.quit()
            if code in (250, 251):
                return ("deliverable", f"{code} {msg.decode('errors=replace')[:80]}")
            elif code in (550, 551, 552, 553):
                return ("undeliverable", f"{code} {msg.decode('errors=replace')[:80]}")
            else:
                return ("unknown", f"{code} {msg.decode('errors=replace')[:80]}")
    except smtplib.SMTPServerDisconnected:
        return ("smtp_disconnect", "server disconnected")
    except socket.timeout:
        return ("smtp_timeout", "timeout")
    except Exception as e:
        return ("smtp_error", str(e)[:80])


def verify_row(row: dict) -> dict:
    """Returns verified email + status; prefers Mailmeteor's hit, falls back to pattern guesses."""
    # If Mailmeteor already said "valid", trust it
    mm_email = (row.get("mailmeteor_email") or "").strip()
    mm_status = (row.get("mailmeteor_status") or "").strip().lower()
    if mm_email and mm_status == "valid":
        return {"verified_email": mm_email, "verified_status": "valid_mailmeteor", "verified_source": "mailmeteor"}

    company = row.get("mailmeteor_company") or row.get("company") or ""
    name = row.get("name") or ""
    if not company or not name:
        return {"verified_email": "", "verified_status": "no_input", "verified_source": ""}

    domains = derive_alternate_domains(company)
    if not domains:
        return {"verified_email": "", "verified_status": "no_domain", "verified_source": ""}

    # Try each domain, pick first that has MX and SMTP-verified email
    for domain in domains:
        mx = resolve_mx(domain)
        if not mx:
            continue
        candidates = generate_email_candidates(name, domain)
        if not candidates:
            continue
        # Try top 4 candidates per domain
        for cand in candidates[:4]:
            status, detail = smtp_check(cand, mx)
            if status == "deliverable":
                return {"verified_email": cand, "verified_status": status, "verified_source": f"smtp_{domain}"}
        # Tried this domain, move to next
    return {"verified_email": "", "verified_status": "all_failed", "verified_source": ""}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args()

    with args.input.open() as f:
        rows = list(csv.DictReader(f))

    print(f"[smtp] {len(rows)} rows to verify")
    args.output.parent.mkdir(parents=True, exist_ok=True)

    fieldnames = list(rows[0].keys()) + ["verified_email", "verified_status", "verified_source"]
    out_f = args.output.open("w", newline="")
    writer = csv.DictWriter(out_f, fieldnames=fieldnames)
    writer.writeheader()

    verified_count = 0
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = {pool.submit(verify_row, r): r for r in rows}
        for i, fut in enumerate(as_completed(futures)):
            row = futures[fut]
            try:
                v = fut.result()
            except Exception as e:
                v = {"verified_email": "", "verified_status": "exception", "verified_source": str(e)[:60]}
            out_row = {**row, **v}
            writer.writerow(out_row)
            out_f.flush()
            if v.get("verified_email"):
                verified_count += 1
                if verified_count % 10 == 0:
                    print(f"[smtp] {verified_count} verified so far")
            if (i + 1) % 25 == 0:
                print(f"[smtp] {i+1}/{len(rows)} processed")

    out_f.close()
    print(f"[smtp] done — {verified_count} verified of {len(rows)}")


if __name__ == "__main__":
    main()