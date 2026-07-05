#!/usr/bin/env python3
"""
Merge helper — combines Mailmeteor batch results + India wave CSVs into all_recruiters.csv.

Usage:
    python merge_results.py

Reads:
- data/leads/all_recruiters.csv (current master)
- data/leads/mm_batch*.csv (Mailmeteor results)
- data/leads/india_ec_wave*.csv (new India leads)

Writes:
- data/leads/all_recruiters.csv (updated master)
"""

import csv
import sys
from pathlib import Path
from collections import Counter


OUT = Path("data/leads")


def load_master() -> dict:
    """Load master leads, keyed by username."""
    p = OUT / "all_recruiters.csv"
    if not p.exists():
        return {}
    with p.open() as f:
        return {r["username"].strip().lower(): r for r in csv.DictReader(f)}


def merge_mailmeteor(master: dict) -> int:
    """Merge all Mailmeteor batch results into master."""
    count = 0
    for path in sorted(OUT.glob("mm_batch*.csv")):
        with path.open() as f:
            for r in csv.DictReader(f):
                u = r.get("username", "").strip().lower()
                if not u or u not in master:
                    continue
                for k in ["mailmeteor_email", "mailmeteor_status", "mailmeteor_company", "mailmeteor_title", "mm_error"]:
                    master[u][k] = r.get(k, "")
                count += 1
    return count


def merge_india_waves(master: dict) -> int:
    """Merge all India EC wave CSVs into master (add new, dedupe by username)."""
    count = 0
    # Skip india_ec_raw since wave1 was already merged
    for path in sorted(OUT.glob("india_ec_wave*.csv")):
        with path.open() as f:
            for r in csv.DictReader(f):
                u = r.get("username", "").strip().lower()
                if not u or u in master:
                    continue
                for k in ["mailmeteor_email", "mailmeteor_status", "mailmeteor_company", "mailmeteor_title", "mm_error"]:
                    r[k] = ""
                master[u] = r
                count += 1
    return count


def write_master(master: dict):
    fieldnames = list(next(iter(master.values())).keys())
    p = OUT / "all_recruiters.csv"
    with p.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(master.values())


def main():
    print("[merge] loading master...")
    master = load_master()
    print(f"[merge] master: {len(master)} leads")

    print("[merge] merging Mailmeteor results...")
    mm_count = merge_mailmeteor(master)
    print(f"[merge] updated {mm_count} Mailmeteor fields")

    print("[merge] merging India waves...")
    new_count = merge_india_waves(master)
    print(f"[merge] added {new_count} new leads")

    print("[merge] writing master...")
    write_master(master)

    # Stats
    locs = Counter(r.get("location", "") for r in master.values())
    mm_valid = sum(1 for r in master.values() if r.get("mailmeteor_status") == "valid")
    mm_unknown = sum(1 for r in master.values() if r.get("mailmeteor_status") == "unknown")
    india_count = locs.get("India", 0)
    ta_titles = sum(1 for r in master.values() if any(k in (r.get("title") or "").lower() for k in ["talent acquisition","early career","campus","university"]))

    print(f"\n[merge] === MASTER SUMMARY ===")
    print(f"  Total leads:       {len(master)}")
    print(f"  India:             {india_count}")
    print(f"  TA/EC titles:      {ta_titles}")
    print(f"  MM valid:          {mm_valid}")
    print(f"  MM unknown:        {mm_unknown}")
    print(f"\n[merge] done")


if __name__ == "__main__":
    main()