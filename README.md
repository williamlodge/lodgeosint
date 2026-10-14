# LodgeOSINT

One-time digital footprint reports — username scans across 60 curated, weekly health-checked platforms, dated verification stamps. Defensive OSINT only.

**Live:** https://lodgeosint.com

## What's here

| Path | What it is |
|---|---|
| `index.html` | Landing page — single-file, no build step. Paper-cream editorial + acid-green design system. |
| `collect.php` | Waitlist endpoint — appends signup emails to `waitlist.txt`. |
| `order.html` | Order form — target, tier, TOS acknowledgment → creates order via API → redirects to Stripe Checkout. |
| `status.html` | Order status + PDF download (order ID + delivery email required). |
| `methodology.html` | How reports are produced — engine, curated list, weekly health-check, limitations. |
| `terms.html` | Terms of service — authorized/defensive use, refund policy, data handling. |
| `backend/` | FastAPI order/status API + scan worker + branded PDF builder (Python, SQLite). |
| `deploy/` | systemd units (API service, 2-min worker timer, weekly health-check, monthly purge). |
| `scripts/benchmark_vps.py` | VPS benchmark harness used for the Phase 0/1 accuracy gates. |
| `docs/MVP_SPEC.md` | Full MVP spec — product, architecture, schema, phases, gates. |
| `docs/PHASE0_BENCHMARK.md` | Sandbox accuracy benchmark — PASS. |
| `docs/PHASE1_GATE.md` | VPS benchmark + launch-list verdict — GATE PASSED. |

## Architecture

```
order.html / status.html (static, OpenLiteSpeed)
        │  fetch
        ▼
api.lodgeosint.com — FastAPI (backend/app/main.py, uvicorn :8788)
        │  SQLite queue
        ▼
worker (every 2 min, backend/app/worker.py --once)
        │  user-scanner engine, library mode, Tier A list (60 sites)
        ▼
branded PDF (backend/app/report.py) → reports/ → delivery email link
```

Weekly `worker.py --healthcheck` re-tests every module against control
accounts; any module that flips verdict is auto-excluded from future reports.
Monthly `worker.py --purge` deletes target values older than 90 days.

## VPS deploy (summary)

Full step-by-step: see the Phase 1 conversation or the deploy units in `deploy/`.
Short version:

```bash
cd /home/admin/projects
git clone https://github.com/williamlodge/lodgeosint.git lodgeosint-report
cd lodgeosint-report/backend
cp .env.example .env   # then edit: Stripe key + webhook secret, admin token, SMTP
/home/admin/projects/venv-uscan/bin/pip install -r requirements.txt
sudo cp ../deploy/*.service ../deploy/*.timer /etc/systemd/system/
sudo systemctl enable --now lodgeosint-api lodgeosint-worker.timer \
     lodgeosint-healthcheck.timer lodgeosint-purge.timer
```

Then point `api.lodgeosint.com` at `127.0.0.1:8788` in the OpenLiteSpeed
reverse-proxy config, and copy the four static pages into
`/home/admin/domains/lodgeosint.com/public_html/`.

## Status

- Landing + order + status + methodology + terms pages: **built**
- Scan pipeline (API → queue → worker → PDF → email): **built, sandbox-tested end-to-end**
- VPS install: **live** 2026-10-14 — api.lodgeosint.com → 127.0.0.1:8788 (8787 is taken by another service)
- Tier B sites (reddit/facebook/instagram/…): Phase 2, behind proxy, per-site verified
- Stripe: **live** — hosted Checkout + signed webhook (checkout.session.completed / expired). Crypto buttons hidden until wallet addresses are set
- GA4 funnel: generate_lead (waitlist) → begin_checkout (order) → purchase (status page, deduped per order)
- Pending: real $9 card test + refund; reports@lodgeosint.com SMTP mailbox (until then delivery email is written to reports/*.eml)

## Ground rules (non-negotiable)

1. Defensive/authorized use only — acknowledgment required at order time
2. "Account exists" never means "this is your person" — stated in every report
3. Published refund policy: scan fails = refund; completed scan = results stand
4. Target data purged 90 days after delivery
5. Weekly module health-check — false positives are zero-tolerance

---

Built by [William Lodge](https://williamlodge.com) · Powered by the [user-scanner](https://github.com/kaifcodec/user-scanner) engine (MIT)
