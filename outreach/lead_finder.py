"""
Lead discovery: finds recruiters across tech/banks/finance/consulting.
Uses DuckDuckGo + Bing + Google as search backends (DuckDuckGo is most lenient).
Outputs a CSV of LinkedIn profile URLs that the user can then run through
enrich.py to find emails.

Strategy:
1. For each target company, generate ~5 search queries that mix
   recruiter titles + company name + LinkedIn site: filter.
2. Hit DuckDuckGo HTML first (no captcha, free).
3. Fall back to Bing if DDG returns nothing.
4. Extract all linkedin.com/in/{username} URLs from results.
5. Dedupe globally and against any existing CSV.
6. Optionally try to extract name/title from URL or surrounding snippet.
"""

from __future__ import annotations

import argparse
import csv
import random
import re
import sys
import time
from dataclasses import dataclass, asdict, field
from pathlib import Path
from urllib.parse import quote_plus, unquote

import requests
import yaml
from bs4 import BeautifulSoup  # type: ignore


LINKEDIN_RE = re.compile(r"https?://(?:www\.)?linkedin\.com/in/([a-zA-Z0-9\-_%]+)/?", re.IGNORECASE)
EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")

# Title keywords that indicate a recruiter / talent partner
TITLE_HINTS = [
    "talent acquisition", "talent partner", "technical recruiter",
    "recruiter", "recruiting", "campus recruiter", "university recruiter",
    "early careers", "early talent", "campus hiring", "talent attraction",
    "headhunter", "sourcing", "people partner", "hiring manager",
    "talent management", "human resources", "people operations",
    "university relations", "campus relations",
]

NEGATIVE_HINTS = [
    "engineer", "developer", "data scientist", "analyst", "designer",
    "product manager", "marketing manager", "sales manager", "consultant",
    "founder", "ceo", "cto", "vp engineering", "head of engineering",
]


# ────────────────────────── data class ──────────────────────────


@dataclass
class Lead:
    name: str = ""
    title: str = ""
    company: str = ""
    domain: str = ""
    linkedin: str = ""
    email: str = ""
    location: str = ""
    source: str = ""           # which backend found it
    query: str = ""            # which query string
    title_match: bool = False  # did title hint match?
    fetched_at: str = ""


# ────────────────────────── search backends ──────────────────────────


UA_POOL = [
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_4) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_4; rv:124.0) Gecko/20100101 Firefox/124.0",
]


def _ua() -> str:
    return random.choice(UA_POOL)


def search_duckduckgo(query: str, *, max_results: int = 30, timeout: int = 15) -> list[str]:
    """Return list of result-page URLs from DuckDuckGo HTML."""
    out: list[str] = []
    try:
        r = requests.post(
            "https://html.duckduckgo.com/html/",
            data={"q": query, "kl": "us-en"},
            headers={"User-Agent": _ua(), "Accept-Language": "en-US,en;q=0.9"},
            timeout=timeout,
        )
    except requests.RequestException:
        return out
    if r.status_code != 200:
        return out
    soup = BeautifulSoup(r.text, "html.parser")
    for a in soup.select("a.result__a, a.result__url"):
        href = a.get("href", "")
        if href.startswith("/"):
            continue  # ignore internal DDG links
        out.append(href)
        if len(out) >= max_results:
            break
    return out


def search_bing(query: str, *, max_results: int = 30, timeout: int = 15) -> list[str]:
    out: list[str] = []
    try:
        r = requests.get(
            "https://www.bing.com/search",
            params={"q": query, "count": max_results},
            headers={"User-Agent": _ua(), "Accept-Language": "en-US,en;q=0.9"},
            timeout=timeout,
        )
    except requests.RequestException:
        return out
    if r.status_code != 200:
        return out
    soup = BeautifulSoup(r.text, "html.parser")
    for a in soup.select("li.b_algo h2 a, a.tilk"):
        href = a.get("href", "")
        if href:
            out.append(href)
        if len(out) >= max_results:
            break
    return out


def search_google(query: str, *, max_results: int = 30, timeout: int = 15) -> list[str]:
    """Last resort — Google captchas aggressively."""
    out: list[str] = []
    try:
        r = requests.get(
            "https://www.google.com/search",
            params={"q": query, "num": max_results},
            headers={"User-Agent": _ua(), "Accept-Language": "en-US,en;q=0.9", "Accept": "text/html"},
            timeout=timeout,
        )
    except requests.RequestException:
        return out
    if r.status_code != 200 or "captcha" in r.text.lower()[:2000]:
        return out
    soup = BeautifulSoup(r.text, "html.parser")
    for a in soup.select("div.yuRUbf > a, a.cz3goc"):
        href = a.get("href", "")
        if href:
            out.append(href)
        if len(out) >= max_results:
            break
    return out


# ────────────────────────── extraction ──────────────────────────


def extract_linkedin_urls(result_urls: list[str], result_htmls: list[str] = None) -> list[str]:
    """Pull linkedin.com/in/... URLs from result URLs or HTML."""
    found = set()
    for u in result_urls:
        if "linkedin.com/in/" in u.lower():
            found.add(u.split("?")[0].rstrip("/"))
    if result_htmls:
        for html in result_htmls:
            for m in LINKEDIN_RE.finditer(html):
                found.add(f"https://www.linkedin.com/in/{m.group(1)}")
    return sorted(found)


def slug_to_name(slug: str) -> str:
    """Turn 'shubham-rawat-3743a1147' -> 'Shubham Rawat' (best effort)."""
    parts = [p for p in re.split(r"[-_]+", slug) if p and not p.isdigit()]
    if not parts:
        return ""
    return " ".join(p.capitalize() for p in parts)


def looks_like_recruiter(snippet: str) -> bool:
    s = snippet.lower()
    pos = any(h in s for h in TITLE_HINTS)
    if not pos:
        return False
    neg = any(h in s for h in NEGATIVE_HINTS if h not in ("recruiter", "recruiting", "talent acquisition"))
    return not neg


# ────────────────────────── core loop ──────────────────────────


def build_queries(company: dict) -> list[str]:
    name = company["name"]
    domain = company.get("domain", "")
    base = [
        f'site:linkedin.com/in "{name}" "Talent Acquisition"',
        f'site:linkedin.com/in "{name}" "Recruiter"',
        f'site:linkedin.com/in "{name}" "Early Careers"',
        f'site:linkedin.com/in "{name}" "Campus Recruiting"',
        f'site:linkedin.com/in "{name}" "University Recruiting"',
        f'site:linkedin.com/in "{name}" "Technical Recruiter"',
        f'site:linkedin.com/in "{name}" "Global Recruiting"',
    ]
    if domain:
        base.append(f'"{name}" "talent" "@{domain}"')
        base.append(f'"{name}" "recruiter" "@{domain}"')
    return base


def fetch_results(query: str) -> tuple[list[str], str]:
    """Try DDG -> Bing -> Google. Return (urls, backend)."""
    urls = search_duckduckgo(query)
    if urls:
        return urls, "duckduckgo"
    time.sleep(random.uniform(1, 3))
    urls = search_bing(query)
    if urls:
        return urls, "bing"
    time.sleep(random.uniform(1, 3))
    urls = search_google(query)
    if urls:
        return urls, "google"
    return [], "none"


def run_discovery(targets: list[dict], *, out_path: Path,
                  max_companies: int | None = None,
                  delay_min: float = 2.5, delay_max: float = 5.0,
                  per_company_cap: int = 12) -> int:
    seen_usernames: set[str] = set()
    leads: list[Lead] = []
    now = time.strftime("%Y-%m-%d %H:%M:%S")

    # Load existing leads to dedupe
    if out_path.exists():
        with out_path.open(newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                url = row.get("linkedin", "")
                if url:
                    m = LINKEDIN_RE.search(url)
                    if m:
                        seen_usernames.add(m.group(1).lower())

    companies = targets if max_companies is None else targets[:max_companies]
    print(f"Searching {len(companies)} companies × ~9 queries = ~{len(companies)*9} requests")
    print(f"Already known usernames: {len(seen_usernames)}")
    print()

    for idx, co in enumerate(companies, 1):
        queries = build_queries(co)
        company_leads: list[Lead] = []
        for q in queries:
            time.sleep(random.uniform(delay_min, delay_max))
            urls, backend = fetch_results(q)
            li_urls = extract_linkedin_urls(urls)
            for li_url in li_urls:
                m = LINKEDIN_RE.search(li_url)
                if not m:
                    continue
                username = m.group(1).lower()
                if username in seen_usernames:
                    continue
                seen_usernames.add(username)
                lead = Lead(
                    name=slug_to_name(username),
                    title="",  # would require profile scrape; we skip ToS violation
                    company=co["name"],
                    domain=co.get("domain", ""),
                    linkedin=li_url,
                    source=backend,
                    query=q[:120],
                    fetched_at=now,
                )
                company_leads.append(lead)
            if len(company_leads) >= per_company_cap:
                break
        leads.extend(company_leads)
        sys.stdout.write(
            f"\r[{idx}/{len(companies)}] {co['name'][:30]:<30s}  "
            f"+{len(company_leads):>2d} leads  total {len(leads):>4d}"
        )
        sys.stdout.flush()
        if idx % 20 == 0:
            _save_partial(out_path, leads)

    sys.stdout.write("\n\n")
    _save_partial(out_path, leads)
    print(f"Final: {len(leads)} unique leads written to {out_path}")
    return len(leads)


def _save_partial(out_path: Path, leads: list[Lead]) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fields = ["name", "title", "company", "domain", "linkedin", "email",
              "location", "source", "query", "title_match", "fetched_at"]
    with out_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for lead in leads:
            w.writerow(asdict(lead))


# ────────────────────────── entry point ──────────────────────────


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--targets", type=Path, default=Path(__file__).parent / "targets.yaml")
    p.add_argument("--output", type=Path, default=Path("data/leads/discovered.csv"))
    p.add_argument("--max-companies", type=int, default=None,
                   help="Cap number of companies (useful for testing).")
    p.add_argument("--sector", default=None,
                   help="Only run companies of a specific sector (tech|bank|finance|consulting|india-it|india-bank|india-fintech).")
    p.add_argument("--delay-min", type=float, default=2.5)
    p.add_argument("--delay-max", type=float, default=5.0)
    args = p.parse_args()

    with args.targets.open() as f:
        cfg = yaml.safe_load(f)

    companies = cfg["companies"]
    if args.sector:
        companies = [c for c in companies if c.get("sector") == args.sector]

    print(f"Loaded {len(companies)} target companies")
    print(f"Sectors: {sorted(set(c.get('sector') for c in companies))}")
    print(f"Output: {args.output}\n")

    n = run_discovery(
        companies,
        out_path=args.output,
        max_companies=args.max_companies,
        delay_min=args.delay_min,
        delay_max=args.delay_max,
    )
    print(f"\n✓ Done. {n} leads discovered.")
    print(f"  Next: run enrich.py on this CSV to find emails.")
    return 0


if __name__ == "__main__":
    sys.exit(main())