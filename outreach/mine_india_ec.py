#!/usr/bin/env python3
"""
Mine Early Careers + Talent Acquisition + India recruiter leads.

Strategy:
- Query matrix_web_search (brave / perplexity) with India + Early Careers + TA focused queries.
- Mix big-tech companies, banks, quant/HF, consulting, GCCs, and Indian IT/services.
- Extract linkedin.com/in/{user} URLs from results.
- Dedupe against existing leads.
- Output raw leads (no email) ready for mailmeteor_check.py.

Usage:
    python mine_india_ec.py --existing data/leads/all_recruiters.csv \
                            --out data/leads/india_ec_raw.csv \
                            --count 200

Notes:
- This produces raw {name, title, company, linkedin, username, location, source_query}.
- Run mailmeteor_check.py next to discover emails.
- Expect ~30-50% to return a pattern guess from Mailmeteor.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import quote_plus


LINKEDIN_RE = re.compile(r"https?://(?:www\.)?linkedin\.com/in/([a-zA-Z0-9\-_%]+)/?", re.IGNORECASE)
NAME_RE = re.compile(r"\*\*([^*]+)\*\*")


# ────────────────────────── queries ──────────────────────────


# Companies that hire from India aggressively for EC/TA roles
INDIA_COMPANIES = [
    # Big Tech India offices
    "Google India", "Microsoft India", "Amazon India", "Amazon Hyderabad",
    "Amazon Bangalore", "Microsoft IDC", "Google Bangalore", "Google Hyderabad",
    "Apple India", "Nvidia India", "Netflix India", "Meta India",
    # Banks / BFSI India
    "Goldman Sachs Bangalore", "Goldman Sachs Hyderabad", "JP Morgan India",
    "JP Morgan Bangalore", "Morgan Stanley India", "BlackRock India",
    "Citi India", "Bank of America India", "Wells Fargo India", "Capital One India",
    # Quant / HF India presence
    "Citadel India", "Two Sigma India", "Jane Street India", "HRT India",
    "Tower Research India", "Optiver India", "Jump Trading India",
    # Indian IT / Services / GCCs
    "Flipkart", "Razorpay", "CRED", "PhonePe", "Paytm", "Swiggy", "Zomato",
    "Infosys", "TCS", "Wipro", "HCL", "Mphasis", "Mindtree",
    "PayPal India", "Walmart India", "Target India", "Nike India",
    "Uber India", "Stripe India", "Atlassian India", "Slack India",
    "Cisco India", "Intel India", "Qualcomm India", "AMD India",
    "ServiceNow India", "Workday India", "Splunk India", "Akamai India",
    "PhonePe", "Meesho", "Myntra", "Nykaa", "Lenskart",
    # Consulting
    "McKinsey India", "BCG India", "Bain India", "Deloitte India",
    "PwC India", "EY India", "KPMG India",
    # Trading / Quant India
    "Tower Research Capital India", "Quadeye India", "WorldQuant India",
    "DE Shaw India", "Millennium India", "Balyasny India",
]

TITLE_PATTERNS = [
    "Talent Acquisition",
    "Early Careers",
    "Campus Recruiter",
    "University Recruiter",
    "University Talent",
    "Recruiting Coordinator",
    "Talent Partner",
    "Technical Recruiter",
    "India Recruiter",
    "Bangalore Recruiter",
    "Hyderabad Recruiter",
]

LOCATION_TERMS = ["India", "Bangalore", "Bengaluru", "Hyderabad", "Mumbai", "Pune", "Gurgaon", "Gurugram", "Chennai", "Delhi NCR"]


def make_queries(companies: list[str], titles: list[str]) -> list[tuple[str, str]]:
    """Generate (query, company) pairs."""
    out = []
    for c in companies:
        for t in titles:
            # site:linkedin.com/in/ filter for tight results
            q = f'site:linkedin.com/in "{t}" "{c}"'
            out.append((q, c))
    return out


def _parse_json_lenient(text: str):
    """Parse JSON even if mavis CLI appended a [mavis hint] line."""
    # Cut at first newline after a complete top-level JSON value.
    for end in range(len(text), 0, -1):
        try:
            obj = json.loads(text[:end])
            return obj
        except json.JSONDecodeError:
            continue
    # Fallback: strip after first newline that isn't inside a string
    try:
        # Try greedy: find first '}' or ']' matching the opener
        depth = 0
        in_str = False
        esc = False
        for i, ch in enumerate(text):
            if esc:
                esc = False
                continue
            if ch == '\\':
                esc = True
                continue
            if ch == '"':
                in_str = not in_str
                continue
            if in_str:
                continue
            if ch in '{[':
                depth += 1
            elif ch in '}]':
                depth -= 1
                if depth == 0:
                    return json.loads(text[:i+1])
    except Exception:
        pass
    raise json.JSONDecodeError("no valid JSON found", text, 0)


def web_search(query: str, count: int = 20) -> list[dict]:
    """Call matrix_web_search via mavis CLI."""
    try:
        result = subprocess.run(
            [
                "mavis", "mcp", "call", "matrix", "matrix_web_search",
                json.dumps({"query": query, "count": count, "providers": ["brave", "perplexity"]}),
            ],
            capture_output=True, text=True, timeout=60,
        )
        if result.returncode != 0:
            return []
        out = _parse_json_lenient(result.stdout)
        # Output shape varies — normalize to list of {title, url, snippet}
        if isinstance(out, dict) and "results" in out:
            return out["results"]
        if isinstance(out, list):
            return out
        return []
    except Exception as e:
        print(f"  ! web_search error: {e}", file=sys.stderr)
        return []


def extract_linkedin_urls(search_results: list[dict]) -> list[tuple[str, str, str, str]]:
    """Return list of (linkedin_url, username, name, snippet) tuples from search hits."""
    out = []
    seen = set()
    for hit in search_results:
        # Various key names
        url = hit.get("url") or hit.get("link") or hit.get("href") or ""
        title = hit.get("title") or hit.get("name") or ""
        snippet = hit.get("snippet") or hit.get("description") or hit.get("content") or ""
        m = LINKEDIN_RE.search(url)
        if not m:
            # Try inside snippet too — sometimes linkedin URL is in description
            m = LINKEDIN_RE.search(snippet)
        if m:
            username = m.group(1).rstrip("/").lower()
            if username in seen:
                continue
            seen.add(username)
            full_url = f"https://www.linkedin.com/in/{username}"
            # Name from title if it looks like one
            name = title.split("|")[0].split("-")[0].split("—")[0].strip()
            if len(name) < 3 or len(name) > 50:
                # Try bold names from snippet
                bold = NAME_RE.findall(snippet)
                if bold:
                    name = bold[0].strip()
            out.append((full_url, username, name, snippet))
    return out


def extract_title(snippet: str, fallback_company: str) -> str:
    bolds = NAME_RE.findall(snippet)
    if len(bolds) >= 2:
        return bolds[1].strip()
    # Heuristic
    s = snippet.lower()
    for hint in TITLE_PATTERNS:
        if hint.lower() in s:
            return hint
    return f"Recruiter, {fallback_company}"


def extract_location(snippet: str) -> str:
    for term in LOCATION_TERMS:
        if term in snippet:
            return term
    return "India"


def extract_company(snippet: str, fallback: str) -> str:
    """Try to detect company from snippet."""
    s = snippet
    # Look for "at <Company>" or "@<Company>" patterns
    m = re.search(r"\b(?:at|@)\s+([A-Z][\w&.\- ]{2,40})", s)
    if m:
        return m.group(1).strip()
    return fallback


def load_existing_usernames(csv_path: Path) -> set[str]:
    if not csv_path.exists():
        return set()
    out = set()
    with csv_path.open() as f:
        for r in csv.DictReader(f):
            u = r.get("username", "").strip().lower()
            if u:
                out.add(u)
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--existing", type=Path, required=True, help="existing all_recruiters.csv")
    parser.add_argument("--out", type=Path, required=True, help="output raw leads csv")
    parser.add_argument("--count", type=int, default=20, help="results per query")
    parser.add_argument("--max-queries", type=int, default=0, help="0 = all")
    args = parser.parse_args()

    existing = load_existing_usernames(args.existing)
    print(f"[mine] {len(existing)} existing usernames loaded")

    queries = make_queries(INDIA_COMPANIES, TITLE_PATTERNS)
    print(f"[mine] {len(queries)} queries planned")

    if args.max_queries:
        queries = queries[: args.max_queries]

    args.out.parent.mkdir(parents=True, exist_ok=True)
    out_f = args.out.open("w", newline="")
    writer = csv.DictWriter(out_f, fieldnames=[
        "name", "title", "company", "linkedin", "username", "location", "source_query"
    ])
    writer.writeheader()

    seen = set(existing)
    written = 0

    for i, (q, fallback_company) in enumerate(queries):
        print(f"[{i+1}/{len(queries)}] {fallback_company} :: {q[:80]}...")
        hits = web_search(q, count=args.count)
        if not hits:
            print(f"   no results")
            continue
        extracted = extract_linkedin_urls(hits)
        new_count = 0
        for url, username, name, snippet in extracted:
            if username in seen:
                continue
            seen.add(username)
            title = extract_title(snippet, fallback_company)
            company = extract_company(snippet, fallback_company)
            location = extract_location(snippet)
            writer.writerow({
                "name": name,
                "title": title,
                "company": company,
                "linkedin": url,
                "username": username,
                "location": location,
                "source_query": q,
            })
            written += 1
            new_count += 1
        print(f"   +{new_count} new (total {written})")
        out_f.flush()

    out_f.close()
    print(f"\n[mine] done — wrote {written} new leads to {args.out}")


if __name__ == "__main__":
    main()