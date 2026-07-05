"""
Email pattern generator + SMTP verifier.
Takes a CSV with recruiter names + company, guesses work emails, and verifies them
via SMTP RCPT TO probes (no email is ever actually sent).
"""

from __future__ import annotations

import csv
import dns.resolver
import re
import smtplib
import socket
import ssl
import sys
import time
import yaml
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Iterable
from tqdm import tqdm


# ----------------------------- data classes -----------------------------


@dataclass
class Contact:
    name: str = ""
    first: str = ""
    last: str = ""
    title: str = ""
    company: str = ""
    domain: str = ""
    linkedin: str = ""
    location: str = ""
    employee_count: int = 0
    industry: str = ""
    email_candidate: str = ""
    email_status: str = "unknown"     # verified | invalid | catch_all | unknown | no_mx | skipped
    email_confidence: float = 0.0     # 0.0 - 1.0
    priority: float = 0.0
    notes: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


# ----------------------------- helpers -----------------------------


def normalize_name(name: str) -> tuple[str, str]:
    """Split 'Abhishek Kishore' -> ('abhishek', 'kishore')."""
    parts = re.findall(r"[A-Za-z][A-Za-z'-]+", name)
    if not parts:
        return ("", "")
    if len(parts) == 1:
        return (parts[0].lower(), "")
    first = parts[0].lower()
    last = " ".join(parts[1:]).lower()  # supports hyphenated / multi-word last names
    return (first, last)


def slug(s: str) -> str:
    """Normalize a string for fuzzy company matching."""
    s = s.lower()
    s = re.sub(r"[^a-z0-9]+", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def infer_domain(company: str, mapping: dict[str, str]) -> str:
    """Look up company domain from config map. Supports partial / slug matches."""
    if not company:
        return ""
    s = slug(company)
    if s in mapping:
        return mapping[s]
    # try first word(s) — e.g. 'Goldman Sachs Group' → 'goldman sachs'
    for key, domain in mapping.items():
        if key in s or s in key:
            return domain
    # try generating a guess from first word
    head = s.split()[0] if s else ""
    if head:
        return f"{head}.com"
    return ""


def gen_patterns(first: str, last: str, domain: str, templates: list[str]) -> list[str]:
    if not first or not domain:
        return []
    f = first
    l = last.split()[-1] if last else ""  # primary last token
    out = []
    for tpl in templates:
        try:
            email = tpl.format(first=f, last=l, f=f[0], domain=domain)
            if "@" in email and " " not in email:
                out.append(email.lower())
        except (KeyError, IndexError):
            continue
    # dedupe but preserve order
    return list(dict.fromkeys(out))


# ----------------------------- DNS + SMTP -----------------------------


def get_mx(domain: str) -> list[str]:
    """Resolve MX records, fall back to A record."""
    try:
        answers = dns.resolver.resolve(domain, "MX")
        hosts = []
        for rdata in answers:
            host = str(rdata.exchange).rstrip(".")
            if host:
                hosts.append((rdata.preference, host))
        hosts.sort()
        return [h for _, h in hosts]
    except Exception:
        pass
    try:
        dns.resolver.resolve(domain, "A")
        return [domain]
    except Exception:
        return []


def smtp_probe(email: str, mx_host: str, *, timeout: int, verify_from: str) -> str:
    """
    Connect to MX, EHLO, MAIL FROM, RCPT TO. Return status code:
      'verified'  — 250 OK
      'invalid'   — 5xx reject
      'unknown'   — 4xx, timeout, anything else
    """
    ctx = ssl.create_default_context()
    try:
        with smtplib.SMTP(timeout=timeout) as s:
            s.connect(mx_host, 25)
            s.ehlo("internmailer.invalid")
            try:
                s.starttls(context=ctx)
                s.ehlo("internmailer.invalid")
            except smtplib.SMTPException:
                pass  # STARTTLS not supported; continue
            s.mail(verify_from)
            code, _ = s.rcpt(email)
            s.quit()
        if 200 <= code < 300:
            return "verified"
        if 500 <= code < 600:
            return "invalid"
        return "unknown"
    except (smtplib.SMTPRecipientsRefused, smtplib.SMTPSenderRefused):
        return "invalid"
    except (socket.timeout, smtplib.SMTPException, OSError):
        return "unknown"


def verify_catch_all(domain: str, mx_host: str, *, timeout: int, verify_from: str) -> bool:
    """If the domain accepts a random gibberish address, it's catch-all (don't trust 250)."""
    rand = f"intmailer-probe-{int(time.time())}-{id(object()) % 100000}@{domain}"
    return smtp_probe(rand, mx_host, timeout=timeout, verify_from=verify_from) == "verified"


def verify_patterns(
    patterns: list[str],
    *,
    timeout: int,
    verify_from: str,
    catch_all_skip: bool,
    retries: int,
) -> tuple[str, str, float]:
    """
    Try each pattern in order. Return (status, winning_email, confidence).
    """
    for email in patterns:
        domain = email.split("@", 1)[1]
        mx_hosts = get_mx(domain)
        if not mx_hosts:
            return ("no_mx", email, 0.95)
        host = mx_hosts[0]
        status = "unknown"
        for attempt in range(retries + 1):
            status = smtp_probe(email, host, timeout=timeout, verify_from=verify_from)
            if status in ("verified", "invalid"):
                break
            time.sleep(1)
        if status == "verified" and catch_all_skip:
            if verify_catch_all(domain, host, timeout=timeout, verify_from=verify_from):
                return ("catch_all", email, 0.6)
            return ("verified", email, 0.95)
        if status == "invalid":
            return ("invalid", email, 0.9)
        # status == 'unknown' → try next pattern
    return ("unknown", patterns[0] if patterns else "", 0.1)


# ----------------------------- CSV I/O -----------------------------


def parse_employee_count(s: str) -> int:
    if not s:
        return 0
    s = s.replace(",", "").strip().lower()
    if s in ("n/a", "na", "-"):
        return 0
    mult = 1
    if s.endswith("k"):
        mult, s = 1000, s[:-1]
    elif s.endswith("m"):
        mult, s = 1_000_000, s[:-1]
    try:
        return int(float(s) * mult)
    except ValueError:
        return 0


def read_csv(path: Path) -> list[Contact]:
    contacts: list[Contact] = []
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            name = (row.get("Name") or "").strip()
            first, last = normalize_name(name)
            c = Contact(
                name=name,
                first=first,
                last=last,
                title=(row.get("Title") or "").strip(),
                company=(row.get("Company") or "").strip(),
                linkedin=(row.get("Linkedin") or "").strip(),
                location=(row.get("Location") or "").strip(),
                employee_count=parse_employee_count(row.get("EmployeeCount", "")),
                industry=(row.get("Industry") or "").strip(),
            )
            contacts.append(c)
    return contacts


def write_csv(path: Path, contacts: list[Contact]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = [
        "name", "title", "company", "domain", "linkedin", "location",
        "employee_count", "industry", "email_candidate", "email_status",
        "email_confidence", "priority", "notes",
    ]
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for c in contacts:
            w.writerow(c.to_dict())


# ----------------------------- priority -----------------------------


def score_priority(c: Contact, cfg: dict) -> float:
    s = 0.0
    title_l = c.title.lower()
    for kw in cfg["priority"]["vp_keywords"]:
        if kw in title_l:
            s += 2.0
            break
    if cfg["priority"]["finance_industry_bonus"] and "financial" in c.industry.lower():
        s += cfg["priority"]["finance_industry_bonus"]
    if c.employee_count >= cfg["priority"]["large_company_threshold"]:
        s += 1.0
    elif cfg["priority"]["small_company_threshold"] <= c.employee_count < cfg["priority"]["large_company_threshold"]:
        s += 0.5
    if c.domain:
        s += 0.3
    return round(s, 2)


# ----------------------------- main -----------------------------


def enrich(path_in: Path, path_out: Path, cfg: dict) -> None:
    contacts = read_csv(path_in)
    patterns_tpl = cfg["patterns"]
    mapping = cfg["company_domains"]

    print(f"Loaded {len(contacts)} contacts from {path_in}")

    for c in tqdm(contacts, desc="Enriching"):
        if not c.first:
            c.notes = "missing first name; skip"
            c.email_status = "skipped"
            c.priority = score_priority(c, cfg)
            continue
        c.domain = infer_domain(c.company, mapping)
        if not c.domain:
            c.notes = "no domain inferred (company empty / unknown)"
            c.email_status = "skipped"
            c.priority = score_priority(c, cfg)
            continue
        patterns = gen_patterns(c.first, c.last, c.domain, patterns_tpl)
        if not patterns:
            c.notes = "no patterns generated"
            c.email_status = "skipped"
            c.priority = score_priority(c, cfg)
            continue
        status, winning, conf = verify_patterns(
            patterns,
            timeout=cfg["smtp"]["timeout_seconds"],
            verify_from=cfg["smtp"]["verify_from"],
            catch_all_skip=cfg["smtp"]["catch_all_skip"],
            retries=cfg["smtp"]["retries"],
        )
        c.email_candidate = winning
        c.email_status = status
        c.email_confidence = conf
        c.priority = score_priority(c, cfg)

    write_csv(path_out, contacts)
    print(f"\nWrote {path_out}")
    by_status: dict[str, int] = {}
    for c in contacts:
        by_status[c.email_status] = by_status.get(c.email_status, 0) + 1
    print("\nStatus breakdown:")
    for k, v in sorted(by_status.items(), key=lambda x: -x[1]):
        print(f"  {k:12s} {v}")


def main() -> int:
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--input", required=True, type=Path)
    p.add_argument("--output", required=True, type=Path)
    p.add_argument("--config", type=Path, default=Path(__file__).parent / "config.yaml")
    args = p.parse_args()

    with args.config.open() as f:
        cfg = yaml.safe_load(f)

    enrich(args.input, args.output, cfg)
    return 0


if __name__ == "__main__":
    sys.exit(main())