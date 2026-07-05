#!/usr/bin/env python3
"""
Build final ranked, deduped, ready-to-send recruiter list.

Combines:
- Mailmeteor results (status: valid / unknown)
- Hunter.io / Snov / Tomba API verifications (if you've run them)

Confidence scoring:
- valid (any source): confidence 100
- unknown pattern guess (Mailmeteor): confidence 70
- Hunter score 80+: 90
- Hunter score 50-79: 75
- Hunter score <50: 40

Output columns:
- name, title, company, linkedin, username, location, source_query
- email (best guess)
- confidence (0-100)
- verification_source (mailmeteor / hunter / snov / tomba / combined)
- mailmeteor_email, mailmeteor_status, mailmeteor_company
- hunter_status, hunter_score, snov_status, tomba_status

Usage:
    python build_final.py
    python build_final.py --output data/leads/FINAL_ready_to_send.csv
"""

import argparse
import csv
from pathlib import Path
from collections import Counter


OUT = Path("data/leads")


def load_master() -> list[dict]:
    p = OUT / "all_recruiters.csv"
    if not p.exists():
        return []
    with p.open() as f:
        return list(csv.DictReader(f))


def compute_confidence(row: dict) -> tuple[int, str, str]:
    """Return (confidence, best_email, verification_source)."""
    candidates = []

    # Mailmeteor results
    mm_email = (row.get("mailmeteor_email") or "").strip()
    mm_status = (row.get("mailmeteor_status") or "").strip().lower()
    if mm_email and mm_status == "valid":
        candidates.append((100, mm_email, "mailmeteor"))
    elif mm_email and mm_status == "unknown":
        candidates.append((70, mm_email, "mailmeteor_pattern"))

    # Hunter.io results
    hunter_status = (row.get("hunter_status") or "").strip().lower()
    hunter_score = int(row.get("hunter_score") or 0)
    if hunter_status and mm_email:  # hunter uses same email field as mailmeteor
        if hunter_status == "valid":
            candidates.append((100, mm_email, "hunter"))
        elif hunter_status == "accept_all":
            candidates.append((75, mm_email, "hunter"))
        elif hunter_status == "invalid":
            candidates = [c for c in candidates if c[2] != "mailmeteor_pattern"]
        # score-based override
        if hunter_score >= 90:
            candidates.append((95, mm_email, f"hunter_score_{hunter_score}"))
        elif hunter_score >= 70:
            candidates.append((85, mm_email, f"hunter_score_{hunter_score}"))

    # Snov.io
    snov_status = (row.get("snov_status") or "").strip().lower()
    if snov_status == "valid" and mm_email:
        candidates.append((100, mm_email, "snov"))
    elif snov_status == "catch_all" and mm_email:
        candidates.append((80, mm_email, "snov_catchall"))

    # Tomba
    tomba_status = (row.get("tomba_status") or "").strip().lower()
    if tomba_status == "valid" and mm_email:
        candidates.append((100, mm_email, "tomba"))
    elif tomba_status == "risky" and mm_email:
        candidates.append((70, mm_email, "tomba_risky"))

    if not candidates:
        return (0, "", "")

    # Pick highest confidence
    candidates.sort(key=lambda x: -x[0])
    return candidates[0]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=OUT / "FINAL_ready_to_send.csv")
    args = parser.parse_args()

    rows = load_master()
    print(f"[final] master: {len(rows)} leads")

    # Compute confidence for each
    enriched = []
    for r in rows:
        conf, email, source = compute_confidence(r)
        if conf == 0:
            continue  # skip rows with no email
        new_r = dict(r)
        new_r["best_email"] = email
        new_r["confidence"] = conf
        new_r["verification_source"] = source
        enriched.append(new_r)

    # Sort by confidence desc, then by title priority
    def sort_key(r):
        title = (r.get("title") or "").lower()
        loc = (r.get("location") or "").lower()
        bonus = 0
        if "early career" in title: bonus += 30
        if "campus" in title: bonus += 20
        if "university" in title: bonus += 15
        if "talent acquisition" in title: bonus += 10
        if "india" in loc: bonus += 25
        return (-r["confidence"] - bonus, r.get("name", ""))

    enriched.sort(key=sort_key)

    # Write
    fieldnames = list(rows[0].keys()) + ["best_email", "confidence", "verification_source"]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(enriched)

    # Stats
    conf_dist = Counter(e["confidence"] for e in enriched)
    src_dist = Counter(e["verification_source"] for e in enriched)
    print(f"\n[final] === READY-TO-SEND CSV ===")
    print(f"  Output: {args.output}")
    print(f"  Total with email: {len(enriched)}")
    print(f"\n  Confidence distribution:")
    for c in sorted(conf_dist.keys(), reverse=True):
        print(f"    {c:3}: {conf_dist[c]} leads")
    print(f"\n  Source distribution:")
    for s, c in src_dist.most_common():
        print(f"    {s:<25} {c}")
    print(f"\n[final] done")


if __name__ == "__main__":
    main()