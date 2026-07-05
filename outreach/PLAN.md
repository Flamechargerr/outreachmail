# Plan — 1000 Verified Recruiter Emails

> **Read this first** if you're starting a new session and want to pick up where we left off.
> Last updated: 2026-07-05 12:57 IST

---

## TL;DR — Where we are right now

| Thing | Status |
|---|---|
| Raw leads mined | **1023 (in `all_recruiters.csv`)** + waves 2/3 still mining |
| Mailmeteor batch | **38/200 done** (~13% valid, ~10% unknown pattern) |
| Background miners | Wave 3 running |
| Realistic verified target | **300-500 emails** with current free tooling (Mailmeteor only) |
| To hit 1000 | Need Hunter/Snov/Tomba API keys OR run more Mailmeteor batches on more leads |

---

## What we built (in `/Users/anamay/Desktop/Projects/internmailer/outreach/`)

### Scripts
| File | Purpose |
|---|---|
| `mine_india_ec.py` | Mine LinkedIn profiles via matrix_web_search (Brave+Perplexity). Focus: India + Early Careers + Talent Acquisition. |
| `mailmeteor_check.py` | Drive mailmeteor.com/tools/linkedin-email-finder via Playwright MCP. Returns `{email, status: valid/unknown, company, title}`. |
| `smtp_verify.py` | Pattern guess + SMTP RCPT TO probe. **DEAD** — port 25 blocked on this network. |
| `api_verify.py` | Hunter.io / Snov.io / Tomba.io bulk email verifier. Needs API key. |

### Data files
| File | Status |
|---|---|
| `data/leads/all_recruiters.csv` | **Master file — 1023 leads** (292 original + 731 wave 1) |
| `data/leads/all_recruiters.backup_pre_india.csv` | Backup of pre-merge 292 |
| `data/leads/india_ec_raw.csv` | Wave 1: 731 India/EC leads |
| `data/leads/india_ec_wave2.csv` | Wave 2: 464 India/EC leads (done) |
| `data/leads/india_ec_wave3.csv` | Wave 3: 57+ (in progress) |
| `data/leads/india_ec_combined.csv` | Combined India waves 1+2: 1195 |
| `data/leads/priority_mailmeteor.csv` | 884 leads ranked for Mailmeteor (India+EC/TA first) |
| `data/leads/mm_batch1.csv` | Mailmeteor results — 38/200 rows done (growing) |
| `data/leads/mm_test.csv` | Test run, 5 rows |
| `data/leads/mm_batch1.log` | Live log of batch 1 |

### Logs (live)
| File | What it shows |
|---|---|
| `data/leads/mm_batch1.log` | Mailmeteor batch progress |
| `data/leads/mine_wave3.log` | Wave 3 miner progress |

---

## Background processes (PID + command)

```
PID 45245: mailmeteor_check.py  --input priority_mailmeteor.csv --output mm_batch1.csv --limit 200 --sleep 1 --start 0 --resume
PID 46137: mine_india_ec.py     --existing all_recruiters.csv --out india_ec_wave3.csv --count 15 --max-queries 120
```

To check: `ps -p 45245,46137`  
To kill: `kill 45245 46137`

---

## To continue in a new session (3 steps)

### 1. Verify state
```bash
ps aux | grep -E "mailmeteor|mine_india" | grep -v grep
wc -l /Users/anamay/Desktop/Projects/internmailer/outreach/data/leads/mm_batch1.csv
wc -l /Users/anamay/Desktop/Projects/internmailer/outreach/data/leads/india_ec_wave3.csv
wc -l /Users/anamay/Desktop/Projects/internmailer/outreach/data/leads/all_recruiters.csv
```

### 2. Merge results back into master file
```bash
cd /Users/anamay/Desktop/Projects/internmailer/outreach
.venv/bin/python << 'PYEOF'
import csv
from pathlib import Path

OUT = Path('data/leads')

# Load existing master
with (OUT / 'all_recruiters.csv').open() as f:
    master = {r['username'].strip().lower(): r for r in csv.DictReader(f)}

# Merge Mailmeteor batch 1 results
mm_count = 0
with (OUT / 'mm_batch1.csv').open() as f:
    for r in csv.DictReader(f):
        u = r['username'].strip().lower()
        if u in master:
            for k in ['mailmeteor_email','mailmeteor_status','mailmeteor_company','mailmeteor_title','mm_error']:
                master[u][k] = r.get(k,'')
            mm_count += 1
print(f'Merged Mailmeteor results: {mm_count}')

# Merge new India waves
for fname in ['india_ec_raw.csv','india_ec_wave2.csv','india_ec_wave3.csv']:
    p = OUT / fname
    if not p.exists(): continue
    with p.open() as f:
        for r in csv.DictReader(f):
            u = r['username'].strip().lower()
            if u and u not in master:
                for k in ['mailmeteor_email','mailmeteor_status','mailmeteor_company','mailmeteor_title','mm_error']:
                    r[k] = ''
                master[u] = r

# Write back
fieldnames = list(next(iter(master.values())).keys())
with (OUT / 'all_recruiters.csv').open('w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=fieldnames)
    w.writeheader()
    w.writerows(master.values())

from collections import Counter
locs = Counter(r.get('location','') for r in master.values())
mm_valid = sum(1 for r in master.values() if r.get('mailmeteor_status') == 'valid')
mm_unknown = sum(1 for r in master.values() if r.get('mailmeteor_status') == 'unknown')
print(f'Total master: {len(master)} | India: {locs.get("India",0)} | MM valid: {mm_valid} | MM unknown: {mm_unknown}')
PYEOF
```

### 3. Continue Mailmeteor or start API verification
```bash
# Mailmeteor batch 2 (next 200, skip ones already done)
cd /Users/anamay/Desktop/Projects/internmailer/outreach
nohup .venv/bin/python mailmeteor_check.py \
    --input data/leads/priority_mailmeteor.csv \
    --output data/leads/mm_batch2.csv \
    --limit 200 --sleep 1 --start 200 --resume \
    > data/leads/mm_batch2.log 2>&1 &

# Hunter.io (50 free/month) — when you have API key
.venv/bin/python api_verify.py \
    --input data/leads/all_recruiters.csv \
    --output data/leads/hunter_verified.csv \
    --provider hunter \
    --api-key YOUR_HUNTER_KEY

# Snov.io (100 free/month) — when you have key+secret
.venv/bin/python api_verify.py \
    --input data/leads/all_recruiters.csv \
    --output data/leads/snov_verified.csv \
    --provider snov \
    --api-key YOUR_KEY:YOUR_SECRET

# Tomba.io (25 free/month) — when you have key+secret
.venv/bin/python api_verify.py \
    --input data/leads/all_recruiters.csv \
    --output data/leads/tomba_verified.csv \
    --provider tomba \
    --api-key YOUR_KEY:YOUR_SECRET
```

---

## Hit rate so far (Mailmeteor)

| Status | Count | % |
|---|---|---|
| valid (SMTP-verified by Mailmeteor) | 4 of 38 | **13%** |
| unknown (pattern guess, not SMTP-verified) | 3 of 38 | **10%** |
| empty (no email found) | 24 of 38 | **63%** |

**Sample valid results:**
- gayatri.wavhal@thoughtworks.com (Thoughtworks)
- bhaskar.shrotriya@microsoft.com (Microsoft)
- vikas.sharma@barclays.com (Barclays)
- soumya.sulegai@uber.com (Uber)

**Sample unknown pattern guesses:**
- ssmriti@amazon.com (Amazon)
- (and 2 more)

**Realistic projection to 1000 verified:**
- Mailmeteor alone: 13% of leads = need ~7700 leads for 1000 valid. At 7s/lookup = 15 hours.
- Mailmeteor + Hunter + Snov + Tomba: ~20-25% combined = need ~4500 leads. At 7s/lookup = ~9 hours.
- Plus user's manual Hunter/Snov/ContactOut browser reveals (50-100 free/month per tool) = +300-500

---

## Known constraints

1. **Port 25 blocked** on this network → SMTP verification dead. `smtp_verify.py` won't work.
2. **Mailmeteor rate limits** — if we get blocked/CAPTCHA'd, back off 5 min (handled in script).
3. **Mailmeteor takes 7-25s per lookup** — batch size 200 takes ~25-50 min.
4. **Free API tier limits** — Hunter 50/mo, Snov 100/mo, Tomba 25/mo. Save them for unknown-pattern guesses only.
5. **Web search (matrix_web_search)**: Brave + Perplexity — both return good LinkedIn profile hits.

---

## Things you (Anamay) need to do

1. **Get API keys** for at least Hunter.io — that's the highest-value free tier for email verification. https://hunter.io/users/sign_up
2. **Wait for Mailmeteor batch 1 to finish** (~25 more min from last update), then merge.
3. **Run Mailmeteor batch 2** on the next 200 priority leads.
4. **Once Mailmeteor is done**, run api_verify.py with your Hunter key on `mailmeteor_status=unknown` rows.
5. **Manual browser reveals** for top-priority leads using ContactOut / Lusha Chrome extensions.

---

## Venv info

The right Python to use is the venv at `/Users/anamay/Desktop/Projects/internmailer/outreach/.venv/bin/python` (Python 3.14). It has `requests`, `bs4`, `yaml`, `dns.resolver` (dnspython) installed.

---

## What NOT to do

- Don't run the scripts with `python3` — they need the venv.
- Don't run more than 1 Mailmeteor batch at a time — Mailmeteor will rate-limit.
- Don't expect 1000 verified in one session. With current tools, 300-500 is realistic per day.
- Don't trust Mailmeteor "unknown" results blindly — they're pattern guesses. Confirm with Hunter/Snov before sending.

---

## File IDs (so you can find them in a new session)

| File | Path |
|---|---|
| Master leads | `/Users/anamay/Desktop/Projects/internmailer/outreach/data/leads/all_recruiters.csv` |
| Plan | `/Users/anamay/Desktop/Projects/internmailer/outreach/PLAN.md` |
| Miner | `/Users/anamay/Desktop/Projects/internmailer/outreach/mine_india_ec.py` |
| Mailmeteor checker | `/Users/anamay/Desktop/Projects/internmailer/outreach/mailmeteor_check.py` |
| API verifier | `/Users/anamay/Desktop/Projects/internmailer/outreach/api_verify.py` |
| SMTP verifier (dead) | `/Users/anamay/Desktop/Projects/internmailer/outreach/smtp_verify.py` |