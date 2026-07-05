#!/usr/bin/env python3
"""Parse a web_search JSON response and extract LinkedIn recruiter profiles.

Usage:
    python parse_search.py <json_file> <output_csv>
"""
import json
import csv
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

LINKEDIN_RE = re.compile(r"https?://(?:www\.)?linkedin\.com/in/([a-zA-Z0-9\-_%]+)/?", re.IGNORECASE)
NAME_RE = re.compile(r"\*\*([^*]+)\*\*")  # bold names in LinkedIn snippets


def parse_query_company(snippet: str) -> str:
    """Try to figure out which company the lead works at from the content."""
    # Common patterns in the snippets
    s = snippet
    # Look for " at <Company>" or "@<Company>"
    m = re.search(r"\b(?:at|@)\s+([A-Z][\w&.]{2,30}(?:\s+[A-Z][\w&.]{1,20})?)", s)
    if m:
        return m.group(1).strip()
    return ""


def extract_title(snippet: str) -> str:
    """Extract recruiter title from LinkedIn snippet."""
    # Title is usually the second **bold** chunk after the name
    bolds = NAME_RE.findall(snippet)
    if len(bolds) >= 2:
        return bolds[1].strip()
    return ""


def extract_name(snippet: str) -> str:
    bolds = NAME_RE.findall(snippet)
    if bolds:
        return bolds[0].strip()
    return ""


def extract_location(snippet: str) -> str:
    """Look for "City, State, Country" patterns."""
    # Heuristic: find a comma-separated location-looking chunk
    lines = snippet.split("\n")
    for line in lines[:20]:
        # Look for capitalized city + state/country patterns
        m = re.search(r"\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?),?\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)", line)
        if m and "United" not in line[:m.end()]:
            continue
        # Try simpler location detection
        m = re.search(r"([A-Z][\w\s]+,\s+[A-Z]{2,}(?:\s+United\s+States)?)", line)
        if m:
            return m.group(1).strip()
    return ""


def main():
    if len(sys.argv) < 2:
        print("Usage: parse_search.py <json_file> [<json_file>...] -o <output_csv>")
        sys.exit(1)

    args = sys.argv[1:]
    output = None
    if "-o" in args:
        idx = args.index("-o")
        output = Path(args[idx + 1])
        del args[idx:idx + 2]

    seen_usernames = set()
    leads = []

    for json_path in args:
        path = Path(json_path)
        if not path.exists():
            print(f"  ! Missing: {path}", file=sys.stderr)
            continue
        try:
            data = json.loads(path.read_text())
        except json.JSONDecodeError as e:
            print(f"  ! Bad JSON in {path}: {e}", file=sys.stderr)
            continue

        for r in data.get("results", []):
            link = r.get("link", "")
            m = LINKEDIN_RE.search(link)
            if not m:
                continue
            username = m.group(1).lower()
            if username in seen_usernames:
                continue
            seen_usernames.add(username)

            content = r.get("content", "") or r.get("snippet", "")
            name = extract_name(content)
            title = extract_title(content)
            company = parse_query_company(content)
            location = extract_location(content)

            leads.append({
                "name": name,
                "title": title,
                "company": company,
                "linkedin": f"https://www.linkedin.com/in/{m.group(1)}",
                "username": m.group(1),
                "location": location,
                "source_query": path.stem,
            })

    if output is None:
        # print to stdout as CSV
        writer = csv.DictWriter(sys.stdout, fieldnames=["name", "title", "company", "linkedin", "username", "location", "source_query"])
        writer.writeheader()
        for lead in leads:
            writer.writerow(lead)
    else:
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=["name", "title", "company", "linkedin", "username", "location", "source_query"])
            w.writeheader()
            for lead in leads:
                w.writerow(lead)
        print(f"Wrote {len(leads)} leads to {output}")


if __name__ == "__main__":
    main()