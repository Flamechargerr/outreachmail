# Outreach — Free recruiter email enrichment + cold send

End-to-end pipeline that takes a CSV of recruiter contacts (name + LinkedIn),
finds their work emails via pattern guessing + SMTP verification (free, unlimited),
optionally enriches via Google X-ray search, personalizes emails from your
candidate profile, and sends them via Gmail API with proper throttling and
CAN-SPAM compliance.

## The honest pricing reality

| Lane                | Free tier        | Cost     | What it does                      |
|---------------------|------------------|----------|-----------------------------------|
| Pattern + SMTP verify | Unlimited     | Free     | Guess `first.last@co.com`, verify |
| Google X-ray        | Unlimited        | Free     | Search `site:linkedin.com "@co"`  |
| Hunter.io           | 25/month         | Free     | Domain-level email finder         |
| Snov.io             | 50/month         | Free     | Per-person lookup                 |
| Lusha extension     | 5 on signup      | Free     | B2B phone+email reveal            |
| ContactOut ext.     | 40/month         | Free     | LinkedIn sidebar reveal           |
| Apollo extension    | ~50/month        | Free     | Reveals on LinkedIn               |
| SignalHire          | 100 on signup    | Free     | Reveals on LinkedIn               |

**Realistic hit rate on 270 mixed recruiters: 30–50% verified emails**
(industry average). That's 80–135 emails, more than enough for an internship
campaign. Don't pay anyone until you've stacked the free tiers.

## Setup (one-time)

```bash
cd /Users/anamay/Desktop/Projects/internmailer/outreach
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Gmail OAuth (one-time, opens browser)
python gmail_auth.py
```

Then edit `config.yaml` — set your physical address (CAN-SPAM requirement)
and your sender info.

## Usage

### 1. Enrich a CSV (find emails)

```bash
python pipeline.py enrich \
  --input ../Downloads/goagentic_contacts_2026-07-05.csv \
  --output data/outputs/enriched.csv
```

This will:
- Read the CSV
- For each row: infer company domain, generate email patterns, SMTP-verify each
- Write `enriched.csv` with `email_candidate`, `email_status`, `email_confidence`

### 2. (Optional) X-ray the remaining gaps

```bash
python pipeline.py xray \
  --input data/outputs/enriched.csv \
  --output data/outputs/enriched_xray.csv
```

### 3. (Optional) Use Chrome extensions on priority contacts

After running enrich, filter `enriched.csv` for `email_status == 'unknown'`
and sort by priority (VP-level, FAANG, target companies). Open each in
LinkedIn and run Hunter/Snov/Lusha/ContactOut one at a time. Manual but free.

### 4. Personalize and send

```bash
# Dry-run: write drafts as .eml files for review (NEVER sends)
python pipeline.py draft \
  --input data/outputs/enriched.csv \
  --output data/outputs/drafts/

# Live send (CAN-SPAM compliant, throttled to 50/day)
python pipeline.py send \
  --input data/outputs/enriched.csv \
  --drafts data/outputs/drafts/ \
  --daily-cap 50
```

## What this will NOT do

- Scrape LinkedIn directly (against LinkedIn ToS, will get your account banned)
- Send from aliases / fake senders (kills your domain reputation)
- Bypass Gmail's daily caps (Google will rate-limit or suspend)
- Skip unsubscribe headers / physical address (CAN-SPAM violation, $51k fine)

## Hard limits baked in

- **Max 50 emails/day** — Gmail personal accounts
- **Min 90 seconds between sends** — looks human, not bot
- **Max 250 emails to any single domain** — Gmail hard limit
- **Always includes List-Unsubscribe + physical address** — CAN-SPAM
- **Always personalized from `candidate_profile.md`** — no copy-paste blasts

## File layout

```
outreach/
├── README.md                ← this file
├── requirements.txt
├── config.yaml              ← EDIT THIS with your info
├── enrich.py                ← pattern + SMTP verify
├── xray.py                  ← Google X-ray search
├── personalize.py           ← email body generator
├── gmail_auth.py            ← one-time OAuth
├── send.py                  ← Gmail API sender (throttled)
├── pipeline.py              ← CLI orchestrator
├── templates/
│   └── referral.md          ← email template (Jinja-style)
├── data/
│   ├── inputs/              ← drop raw CSVs here
│   └── outputs/             ← enriched + drafts land here
└── logs/                    ← sent log, bounces, replies
```