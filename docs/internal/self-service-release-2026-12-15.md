# First paid self-service release: staging record (2026-12-15)

**LIVE on lodgeosint.com since 2026-12-15 (evening).** Domain Record Report at $5 with live Stripe Checkout;
three-question menu on the homepage and services page; Chat & help on every page; Compass box on
osintcompass.com/questions/is-this-website-legit/. Stripe webhook `we_1Un4cwI4LPBKWKtN0Md4sywb`
→ https://api.lodgeosint.com/api/domain/stripe-webhook (checkout.session.completed, checkout.session.expired,
payment_intent.payment_failed); its secret is only in the production engine `.env`. Worker:
`lodgeosint-domain-worker.timer` (every 2 min). Backups: path in /root/backups/.last-live-release.
Live checks: order → Stripe Checkout "$5.00" → cancel back ("Nothing was charged"); a session expired through
Stripe produced a real signed event that verified and was recorded; a Chat & help message reached hello@.
Not done: no real paid order. Known issue: outbound mail to Gmail is delayed (IPv4 connections to Gmail's
mail servers time out; Exim has IPv6 off), which delays the hello@ → Gmail forward and customer emails to Gmail.

Internal. Not published (docs/ is not deployed). Prices and claims here are drafts unless marked live.

## What is on staging

Staging site: https://staging.lodgeosint.com (noindex, robots Disallow, yellow staging bar).
Staging engine: /home/admin/projects/lodgeosint-staging/backend, port 8789, own `.env`, DB and reports.
Services: `lodgeosint-staging-api`, `lodgeosint-staging-worker.timer` (every 2 min: domain report queue + help resend).
Publish: `sudo tools/publish_staging.sh` (site + engine) or `... site`. Production is not touched.
Operator pages: https://staging.lodgeosint.com/ops (password: `LODL_OPS_PASSWORD` in the staging `.env`).
Payments: `LODL_DOMAIN_PAY_MODE=simulator` (a labeled staging page signs a Stripe-format event and sends it
through the same webhook verification). `test` needs an `sk_test_` key; `live` needs `sk_live_` plus
`LODL_DOMAIN_LIVE_APPROVED=1`. Production default is `off` (orders refused with 503).
Fault switch for testing: list source ids in `<staging data dir>/FAULTS` (e.g. `rdap dns`). Ignored unless `LODL_STAGING=1`.

Customer path to try on a phone:
1. https://staging.lodgeosint.com/compass-preview/is-this-website-legit/ (preview copy of the live Compass guide;
   only the "Want a dated record you can keep?" box is new) → **Get a domain report**.
2. Domain report page → **See an example report first** → back.
3. Enter a domain you own, your email, tick the permitted-use box → **Continue to payment** → simulator → **Pay $5.00 (simulated)**.
4. Report page builds itself: sources, findings, coverage gaps; **Download PDF**; **Ask about F2** opens help with
   that finding; **Ask William to review these findings** opens the private quote form linked to the report.
5. **Chat & help** on any page → Question before buying → message → reference number. Reply from /ops/i/<ref>.

## Three-question menu (staging: services page and homepage)

| Question | Offer | Buyer | Deliverable | Price shown | Action |
|---|---|---|---|---|---|
| Can I trust this website? | Domain Record Report (automated) | Shoppers before paying an unfamiliar store; small businesses checking a partner site | Web report + PDF, 7 sources, findings with supports / does-not-show, coverage gaps, no verdict | $5 per report | Check a website |
| Can I verify this vendor? | Manual research (existing private inquiry) | Small businesses, landlords, event organizers, anyone paying a new supplier | Written memo with dated sources, confirmed vs open | Focused Research Check from $95 · Documented Assessment from $295 | Get a private quote |
| What personal information about me is public? | Personal footprint audit (manual) | The requester, or someone with documented consent | Private inventory of what was found and opt-out routes | Focused Research Check from $95 | Get a private quote (consent choice required, enforced server-side) |

## Roadmap (IDs not mapped)

No original numbered catalog was found (searched this repo, the launch brief, the Kimi spec bundle and shared
memory). The three-product service draft uses its own numbering, so it was not used to resolve these IDs.
They stay open until William supplies the catalog.

| Phase | IDs | Status |
|---|---|---|
| 1 · Self-serve | #7, #24, #22, #3 | Unmapped. The Domain Record Report is the first self-serve product shipped to staging; it is not assigned to an ID. |
| 2 · Monitoring | #6, #9, #21, #15 | Unmapped. Ready foundation: every report saves a versioned result with a `baseline` block and `baseline_sha256` (registrar, dates, name servers, MX, A, certificate issuer/expiry, final host, title, phishing listing), queryable by domain (`domain_results_by_domain` index). A monitor can re-run and diff baselines. |
| 3 · Premium bespoke | #1, #4, #17 | Unmapped. Consulting rates; agreed scope, then a Stripe invoice (existing /ops billing flow). |

## Card-testing guards (added 2026-12-15)

Cheap Checkout products attract card testing. Stripe Checkout blocks much of it; these limits cap what reaches
Stripe from us. All are env settings in the engine `.env` (defaults shown).

| Guard | Default | What happens |
|---|---|---|
| Orders per connection | 6 per 10 min | 429 "slow down" |
| Orders per email address | 5 per 24 h (`LODL_DOMAIN_CAP_EMAIL_DAY`) | 429; other customers unaffected |
| Checkout sessions per order | 5 (`LODL_DOMAIN_CAP_SESSIONS`) | 429 "start a new order" |
| New orders, all customers | 20 per hour (`LODL_DOMAIN_CAP_HOUR`) | Pause + alert |
| Unpaid orders, all customers | 40 per 24 h (`LODL_DOMAIN_CAP_UNPAID_DAY`) | Pause + alert |
| Declined / failed payments | 6 per hour (`LODL_DOMAIN_FAIL_HOUR`) | Pause + alert |

A pause stops new orders and new checkouts for 60 min (`LODL_DOMAIN_PAUSE_MIN`) and emails hello@ once,
with counts and order references only. Paid orders keep being built. The order page says "New orders are paused
for a short while. Nothing was charged." Reopen early: `python -m app.domain_report --unpause` in the engine folder.
Stripe Checkout sessions now expire after 30 min (Stripe's minimum).

Before live: create a separate Stripe webhook destination (Workbench > Webhooks > Create new destination,
"Events on your account") with endpoint `https://api.lodgeosint.com/api/domain/stripe-webhook` and exactly three
events: `checkout.session.completed`, `checkout.session.expired`, `payment_intent.payment_failed` (the decline
counter depends on the last one). Its signing secret goes in the production engine `.env` as
`LODL_DOMAIN_WEBHOOK_SECRET`. Only declines whose payment carries `product=domain_report` count, so declines
on other products don't pause domain orders.

Stripe side: card-testing protection is automatic with Stripe Checkout on every Radar plan (rate limits, models,
CAPTCHA when an attack is detected); there is no switch to turn on. Blocked attempts show as "Blocked by Stripe"
under Payments. Radar settings: Settings > Radar (dashboard.stripe.com/settings/radar/risk-controls). Custom
velocity rules need a Radar plan that supports custom rules (Radar Plus or above).

Tested: 4 unit tests (per-email cap, hourly cap pause with a paid order still built, decline-spike pause with
replayed events not double-counted, checkout-session cap). On staging, six signed decline events paused orders,
the order page showed the pause, the alert reached hello@, and `--unpause` reopened orders.

## Pricing notes (internal only)

- Domain Record Report: **$5 per report, set by William 2026-12-15** (`LODL_DOMAIN_PRICE_CENTS=500`,
  `LODL_DOMAIN_PRICE_APPROVED=1`, which hides the "staging price" flag). Compass also sells a **$1 website check**
  (Square credits; warnings only, not saved, no PDF).
- Focused Research Check from $95; Documented Assessment from $295 (live, unchanged).
- **Proposed $59 Snapshot: internal only until William approves its scope.** Not shown anywhere on the site.
- Three-product draft prices (Website & Domain Legitimacy Check $59/$189/$650; Vendor Verification $95/$395/$1,450;
  Personal Footprint Audit $149/$349): not published.

## Kept unpublished until verified

Legal claims, retention periods and turnaround promises. The new pages make none (the report page says
"This page updates on its own", not a time). Existing production $5 pages already state some: status.html
"typically under 30 min" and "The link works for 90 days, then the report is purged"; order.html "Payment confirms
instantly". These were left as they are; flagged for William.

## Verification (staging, 2026-12-15; owned domains only)

| Check | Result |
|---|---|
| Unit tests | 13 domain/help tests + 8 billing tests pass |
| Compass guide → Lodge → example → order → simulated Stripe payment → report, phone viewport | Pass (report built in 3–25 s) |
| Canceled checkout | Pass: "Nothing was charged", order kept, "Try payment again" creates a new checkout and completes |
| Duplicate payment notifications | Pass: replay ignored, second id "already paid", forged signature 400, one report |
| Source temporarily unavailable | Pass: marked "Source unavailable", listed as a coverage gap, separate from "No matching record found" |
| Paid report needs retry | Pass: core sources down → retry state "You will not be charged again"; Try again → done; same paid session, one payment event, one result |
| Different customer | Pass: other customer's key 404 (JSON and PDF), no key 404, page asks for the private link |
| Report and API agree | Pass: same sha256 on page and API, identical findings, PDF carries the fingerprint |
| Help: pre-sale question from a phone | Pass: no account or order needed; reference shown only after save |
| Help: failed submission | Pass: network dropped → "Not sent", draft kept, Retry sends, draft cleared |
| Help: William receives with context | Pass: hello@ mailbox + forward to William's Gmail accepted; email has ref, page, verified order link, finding id; no report contents |
| Help: William replies, visitor receives | Pass: reply from /ops/i/<ref> arrived in the visitor inbox from hello@lodgeosint.com |
| Help button vs checkout controls | Pass: no overlap on any page while scrolling; hidden while typing on a phone; inline Chat & help on order forms |
| Keyboard / screen reader | Dialog with label, focus moves in, Tab trapped, Escape closes, focus returns to the button |

## Decisions needed before live payments

1. ~~Domain report price~~: decided, $5 (2026-12-15).
2. A Stripe **test** key (`sk_test_...`) and test webhook secret to replace the simulator for a Stripe test-mode run,
   then a live webhook endpoint `/api/domain/stripe-webhook` and `LODL_DOMAIN_LIVE_APPROVED=1`.
3. Approve or drop the $59 Snapshot scope.
4. Verify legal wording, retention period and any turnaround statement before publishing; review the existing
   $5 page claims listed above.
5. Live chat stays off (`LODL_LIVE_CHAT=0`) until someone staffs it.
