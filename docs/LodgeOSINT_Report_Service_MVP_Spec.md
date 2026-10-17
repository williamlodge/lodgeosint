# LodgeOSINT Report Service — MVP Spec v1.0

**Status:** v1.1 — decisions 1–2 resolved, landing page live
**Owner:** William Lodge
**Date:** 2026-10-05
**Repo:** https://github.com/williamlodge/lodgeosint
**Verdict:** GO (conditional) — pilot as a one-time-purchase digital footprint report product. Do NOT attempt a full OSINT platform clone.

---

## 1. Product Definition

**One-liner:** Pay once, get a branded PDF report showing where a given email/username appears online, with confidence notes and a dated verification stamp.

**Customer promise:** "Know who you're dealing with before you send money, hire, rent, or meet."

**Vertical framing (defensive use only):**
- Marketplace seller / buyer vetting (Facebook Marketplace, Craigslist)
- Dating safety pre-check
- Freelancer / hire verification
- Rental applicant screening support

**Explicit non-goals for MVP:**
- Recurring subscriptions / credit wallets (Phase 2 at earliest)
- API access
- Social media content scraping beyond public profile existence
- Any "guaranteed identity" claims

## 2. Pricing

| Tier | Price | Contents |
|---|---|---|
| Basic Username Report | $9 | Username scan, top-site highlights, PDF |
| Full Email + Username Report | $19 | Email scan (210+ sites), username scan (curated set), breach check via Hudson Rock, combined PDF |

Payment rails at launch: **crypto checkout (existing manual-fulfillment flow) + Stripe coming-soon capture**, same honest pattern as the credit-sweep kit. Do not simulate card payments.

## 3. Architecture

```
Visitor (lodgeosint.com or osint subdomain)
    │
    ▼
Static front end (paper-cream editorial, public site style)
    │
    ├──► Checkout (crypto now / Stripe later / email capture fallback)
    │
    └──► POST /api/scan ──► Scan Queue (DB table)
                                  │
                                  ▼
                          Worker on VPS (cron-driven, library mode)
                          └── user-scanner engine
                              └── rotating proxy pool
                                  │
                                  ▼
                          Results JSON → Report builder → Branded PDF
                                  │
                                  ▼
                          Email delivery link + downloadable from
                          a status page (order ID + email lookup)
```

**Key decision: run user-scanner in library mode, imported as a Python module inside your own worker — never shell out to the CLI from the web layer.** This gives you control over which modules run, timeout handling, and per-site confidence flags.

**Curated module set, not all 2,720.** Launch with ~50–80 high-signal sites: major social platforms, marketplaces, code/git platforms, dating apps (existence checks only), forums. Full sweep is a Phase 2 "Deep Scan" add-on once breakage rates are understood.

## 4. VPS Layout

Source (Git repo, /home/admin/projects):

```
/home/admin/projects/lodgeosint-report/
├── app/
│   ├── main.py            # FastAPI app: pages + API
│   ├── worker.py          # scan queue consumer (cron or systemd loop)
│   ├── report.py          # PDF builder (branded template)
│   ├── payments.py        # crypto payment record + email capture
│   ├── modules_curated.py # curated site list + per-site metadata
│   └── db.py              # SQLite at first; MariaDB if volume demands
├── templates/             # HTML templates
├── static/                # CSS/JS (paper-cream public style)
├── reports/               # generated PDFs (outside web root, served via signed link)
├── data/                  # sqlite db file
└── requirements.txt
```

Live (DirectAdmin, OpenLiteSpeed):

```
/home/admin/domains/lodgeosint.com/public_html/   → proxy to FastAPI (via OLS context / node? no — Python via LSAPI or reverse proxy to localhost:port)
```

Domain: **lodgeosint.com** (existing) — put the service at `lodgeosint.com` directly, or `reports.lodgeosint.com` if the main site stays a brochure. Your call before Phase 1 starts.

## 5. Database Schema (SQLite, MVP)

```sql
CREATE TABLE orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_uuid TEXT UNIQUE NOT NULL,
    target_type TEXT NOT NULL,           -- 'username' | 'email' | 'both'
    target_value TEXT NOT NULL,          -- the searched handle/email
    email TEXT NOT NULL,                 -- delivery email
    tier TEXT NOT NULL,                  -- 'basic' | 'full'
    price_usd REAL NOT NULL,
    payment_status TEXT NOT NULL DEFAULT 'pending',  -- pending | paid | manual_review
    payment_method TEXT,                 -- btc | ltc | email_capture
    status TEXT NOT NULL DEFAULT 'queued',           -- queued | running | done | failed
    created_at TEXT NOT NULL,
    paid_at TEXT,
    completed_at TEXT,
    report_path TEXT
);

CREATE TABLE scan_results (
    id INTEGER PRIMARY KEY,
    order_id INTEGER REFERENCES orders(id),
    site TEXT NOT NULL,
    found INTEGER NOT NULL,              -- 0 | 1
    profile_url TEXT,
    metadata TEXT,                       -- JSON: display name, bio snippet, etc.
    confidence TEXT NOT NULL DEFAULT 'unverified'  -- verified | likely | unverified
);
```

## 6. API + Pages

**Pages:**
- `/` — landing: what the report covers, sample (redacted) report, methodology link, pricing
- `/order` — form: target type, value, delivery email, tier → creates order, shows payment instructions
- `/status/<order_uuid>` — lookup page: enter order UUID + email → shows status / download PDF
- `/methodology` — honest writeup: how scans work, dated-verification stamps, confidence definitions, false-positive disclaimer
- `/terms` — authorized-use acknowledgment, defensive-use-only clause, refund policy (scan failure = refund; found/unfound results = no refund, stated plainly)

**API:**
- `POST /api/order` — create order → returns order_uuid + payment instructions
- `GET /api/status?uuid=&email=` — order status JSON (frontend polls)
- `POST /api/payment-notify` — your manual crypto confirmation path (you confirm payment → flip to paid → worker picks up)

## 7. Report Contents (the product)

Branded PDF, paper-cream, acid-green accent (matches your public-site design split):

1. **Cover** — LodgeOSINT branding, order ID, scan date/time (verified stamp), target handle
2. **Executive Summary** — N confirmed matches, N likely, N unverified; breach-check result if full tier
3. **Confirmed Profiles table** — site, URL, scraped display name/bio snippet, confidence
4. **Possible Matches** — same, flagged as same-username-different-person risk
5. **Breach Exposure** (full tier) — Hudson Rock infostealer-log correlation
6. **Methodology + Limitations** — every report carries the disclaimer block: scan date, site modules used and their version, "account existence ≠ identity verification"
7. **Footer on every page:** "Defensive OSINT — authorized use only" + lodgeosint.com

## 8. Worker + Reliability

- Cron (or systemd timer) on the VPS: every 2 minutes, `python3 worker.py` — picks up oldest `paid` order, marks `running`, runs scan, writes results, builds PDF, marks `done`, sends delivery email (SMTP via DirectAdmin account).
- **Timeouts:** per-site timeout 10s hard cap; total job cap 20 minutes.
- **Proxy:** rotating residential/datacenter proxy pool for the curated set; direct connection fallback for tolerant sites. Budget line, see §11.
- **Module health check:** weekly cron runs the curated list against 3–5 known control accounts (accounts that definitely exist + definitely don't). Auto-flag any module with flipped results → exclude from reports until reviewed. This is your answer to the "sites break constantly" problem — it's the Opsis moat at 1% of the scale.

## 9. Compliance & Trust Guardrails (non-negotiable)

1. Terms of service: defensive/authorized use acknowledgment required before order creation (checkbox + timestamp stored).
2. No report ever says "this IS your person" — language is always "account exists under this handle."
3. Refund policy published before payment: failure-to-scan = full refund; completed scan = no refund regardless of results.
4. Data handling: target values retained 90 days for re-download, then purged. Stated on methodology page.
5. No lookup of the *customer's* own email required to view status page without the UUID — UUID + delivery email combo only.
6. Right of refusal: any order that pattern-matches harassment use (e.g., repeated orders on the same target by different buyers) → manual_review → you refund and decline.

## 10. Build Phases (go/no-go gates between each)

| Phase | Scope | Gate |
|---|---|---|
| **0. Local prototype** | Clone user-scanner, run library-mode scan on 3 test usernames from your sandbox; measure per-site accuracy vs manual checks on the curated ~60 list | ≥80% of curated sites return correct result → proceed |
| **1. VPS install** | Repo at /home/admin/projects/lodgeosint-report, FastAPI behind OpenLiteSpeed reverse proxy on lodgeosint.com subdomain, DB + queue working, order → manual-mark-paid → scan → email flow end-to-end with crypto payment | Test order produces correct PDF → proceed |
| **2. Public soft launch** | Landing, methodology, terms live; link from williamlodge.com projects section; 5 friends/testers run real orders | ≥3 successful paid-equivalent orders, zero delivery failures → proceed |
| **3. Hardening** | Module health-check cron, proxy pool tuned, Stripe integration if merchant account lands, "Deep Scan" full-sweep tier at $39 | Sustained for 30 days → consider Phase 4 (subscriptions/API) |

## 11. Cost Estimate (monthly, pilot scale)

| Item | Cost |
|---|---|
| VPS (existing) | $0 marginal |
| Proxy pool (entry residential plan) | $20–50 |
| Transaction email (existing DirectAdmin SMTP) | $0 |
| Crypto processor fees (BTCPay/manual) | ~1% of sales |
| Your time | the real cost |

Break-even: 2–4 full-tier reports/month.

## 12. Open Decisions

1. ~~**Domain:** lodgeosint.com directly vs reports.lodgeosint.com subdomain?~~ **RESOLVED 2026-10-05:** lodgeosint.com directly. Landing page live in waitlist mode.
2. ~~**Brand:** LodgeOSINT branding, or a separate consumer-friendly brand?~~ **RESOLVED 2026-10-05:** LodgeOSINT branding, paper-cream editorial + acid-green accent per existing design-system split.
3. **Crypto rails:** reuse the existing manual-fulfillment crypto flow, or set up BTCPay Server for automatic confirmation at Phase 1?
4. **Delivery:** email with PDF attached, or email with download link only (better: link, keeps inbox reputation clean)?
5. **Test accounts:** do you control accounts on the major platforms for the health-check control set? (Needed for Phase 0 gate.)

---

*Next step: answer the five open decisions, then we start Phase 0 — cloning user-scanner into the sandbox and benchmarking accuracy on the curated site list.*
