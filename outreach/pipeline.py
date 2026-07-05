"""
CLI orchestrator for the full pipeline.
"""

from __future__ import annotations

import sys
from pathlib import Path

import yaml

from enrich import enrich
from xray import run_xray
from personalize import load_profile, render_email
from enrich import read_csv, write_csv


def cmd_enrich(args, cfg):
    enrich(args.input, args.output, cfg)


def cmd_xray(args, cfg):
    run_xray(args.input, args.output, cfg)


def cmd_draft(args, cfg):
    """Write per-contact .eml drafts for review. Does NOT send."""
    contacts = read_csv(args.input)
    profile = load_profile(Path(cfg.get("profile_path", "../candidate_profile.md")))
    sender = cfg["sender"]
    args.output.mkdir(parents=True, exist_ok=True)

    eligible = [c for c in contacts
                if c.email_status in ("verified", "xray_hit", "catch_all")
                and c.email_candidate]
    print(f"Drafting {len(eligible)} emails into {args.output}")

    for c in eligible:
        subject, body = render_email(c, profile, sender["email"], sender["physical_address"])
        safe_name = c.name.replace(" ", "_").replace("/", "_") or "contact"
        path = args.output / f"{safe_name}__{c.email_candidate.replace('@', '_at_')}.txt"
        path.write_text(f"Subject: {subject}\n\n{body}", encoding="utf-8")

    print(f"\nDone. Review drafts in {args.output}, then run `send`.")


def cmd_send(args, cfg):
    from send import run_send
    run_send(args.input, args.log, cfg)


def main() -> int:
    import argparse
    p = argparse.ArgumentParser(prog="pipeline")
    sub = p.add_subparsers(dest="cmd", required=True)

    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--input", required=True, type=Path)
    common.add_argument("--output", type=Path)
    common.add_argument("--config", type=Path, default=Path(__file__).parent / "config.yaml")

    sp = sub.add_parser("enrich", parents=[common])
    sp.set_defaults(func=cmd_enrich)

    sp = sub.add_parser("xray", parents=[common])
    sp.set_defaults(func=cmd_xray)

    sp = sub.add_parser("draft", parents=[common])
    sp.set_defaults(func=cmd_draft)

    sp = sub.add_parser("send", parents=[common])
    sp.add_argument("--log", type=Path, default=Path("logs/sent.csv"))
    sp.set_defaults(func=cmd_send)

    args = p.parse_args()
    with args.config.open() as f:
        cfg = yaml.safe_load(f)
    return args.func(args, cfg)


if __name__ == "__main__":
    sys.exit(main())