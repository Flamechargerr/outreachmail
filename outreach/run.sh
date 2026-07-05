#!/usr/bin/env bash
# Run the full enrichment + draft pipeline.
# Usage: ./run.sh /path/to/recruiter.csv

set -euo pipefail
cd "$(dirname "$0")"

source .venv/bin/activate

INPUT="${1:-/Users/anamay/Downloads/goagentic_contacts_2026-07-05.csv}"
OUTDIR="data/outputs/$(date +%Y%m%d_%H%M%S)"
mkdir -p "$OUTDIR"

echo "=== 1. Enrich (pattern + SMTP verify) ==="
python pipeline.py enrich --input "$INPUT" --output "$OUTDIR/enriched.csv"

echo ""
echo "=== 2. X-ray remaining gaps (optional, capped at 30/day) ==="
python pipeline.py xray --input "$OUTDIR/enriched.csv" --output "$OUTDIR/enriched_xray.csv"

echo ""
echo "=== 3. Draft personalized emails (NO SEND) ==="
python pipeline.py draft --input "$OUTDIR/enriched_xray.csv" --output "$OUTDIR/drafts/"

echo ""
echo "Review drafts in: $OUTDIR/drafts/"
echo "When ready to send:"
echo "  python pipeline.py send --input $OUTDIR/enriched_xray.csv"