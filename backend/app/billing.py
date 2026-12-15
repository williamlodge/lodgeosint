"""Operator billing for custom research: research request -> agreed quote -> Stripe-hosted invoice.

Private operator pages (password login, noindex, no-store) served by the API at
https://api.lodgeosint.com/ops. Public intake never touches billing.

Flow for one approved quote revision (one row in `billing`, unique per inquiry_ref + quote_rev):
    review -> customer -> invoice -> line item -> finalize -> send -> open/paid/void (from Stripe)
Every step is persisted with Stripe IDs and uses a stable idempotency key derived from the row, so
a double tap, two tabs or a timeout resume the SAME customer and invoice instead of creating new ones.
If sending fails after finalization, "Retry send" re-sends the existing invoice.

Stripe safety: the mode (test|live) comes from LODL_BILLING_MODE; the key prefix must match the mode
and the account ID returned by Stripe must equal the configured expected account ID, or nothing is
called. Webhook events are signature-checked, de-duplicated by event ID, and applied by re-reading the
invoice from Stripe (so out-of-order delivery can't regress a paid invoice).

Env (backend/.env):
    LODL_BILLING_MODE=test                 # or live
    LODL_BILLING_TEST_SECRET=sk_test_...   # restricted key with Customers/Invoices write is fine
    LODL_BILLING_TEST_ACCOUNT=acct_...
    LODL_BILLING_TEST_WEBHOOK=whsec_...
    LODL_BILLING_LIVE_SECRET=sk_live_...   # defaults to LODL_STRIPE_SECRET
    LODL_BILLING_LIVE_ACCOUNT=acct_...
    LODL_BILLING_LIVE_WEBHOOK=whsec_...
    LODL_OPS_PASSWORD=...                  # operator login; falls back to LODL_ADMIN_TOKEN
"""
import hashlib
import hmac
import html
import os
import secrets
import sqlite3
import time
from datetime import date, datetime, time as dtime, timedelta, timezone
from zoneinfo import ZoneInfo

from urllib.parse import parse_qs

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse

from . import config
from .inquiries import EMAIL_RE, SERVICES, _conn as _inq_conn


def inquiries_email_ok(e):
    return bool(EMAIL_RE.match((e or '').strip()))

DENVER = ZoneInfo("America/Denver")
OPS_ORIGIN = os.environ.get("LODL_API_URL", "https://api.lodgeosint.com").rstrip("/")   # staging: https://staging.lodgeosint.com
router = APIRouter()

SCHEMA = """
CREATE TABLE IF NOT EXISTS billing (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    inquiry_ref TEXT NOT NULL,
    quote_rev INTEGER NOT NULL,
    idem TEXT UNIQUE NOT NULL,
    mode TEXT NOT NULL,
    account_id TEXT,
    recipient_email TEXT NOT NULL,
    recipient_name TEXT NOT NULL DEFAULT '',
    scope TEXT NOT NULL DEFAULT '',
    description TEXT NOT NULL,
    amount_cents INTEGER NOT NULL,
    due_date TEXT NOT NULL,
    use_customer TEXT,                 -- operator-confirmed existing customer id, or NULL = create
    customer_id TEXT,
    invoice_id TEXT,
    item_added INTEGER NOT NULL DEFAULT 0,
    finalized INTEGER NOT NULL DEFAULT 0,
    hosted_url TEXT,
    invoice_number TEXT,
    sent_at TEXT,
    send_attempt INTEGER NOT NULL DEFAULT 0,
    stripe_status TEXT,                -- draft | open | paid | void | uncollectible (from Stripe)
    paid_at TEXT,
    last_error TEXT,
    lock_until REAL NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE (inquiry_ref, quote_rev)
);
CREATE TABLE IF NOT EXISTS stripe_events (
    id TEXT PRIMARY KEY,
    type TEXT,
    received_at TEXT NOT NULL
);
"""


def _conn():
    c = _inq_conn()
    c.executescript(SCHEMA)
    cols = [r[1] for r in c.execute("PRAGMA table_info(inquiries)")]
    if "stripe_customer_id" not in cols:
        c.execute("ALTER TABLE inquiries ADD COLUMN stripe_customer_id TEXT")
        c.commit()
    # Brief (2026-12-15): record the client's approval of scope and price before any invoice.
    bcols = [r[1] for r in c.execute("PRAGMA table_info(billing)")]
    for col in ("approved_at", "approval_note"):
        if col not in bcols:
            c.execute(f"ALTER TABLE billing ADD COLUMN {col} TEXT")
            c.commit()
    return c


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


# ------------------------------------------------------------------ due date ----

def _nth_weekday(y, m, weekday, n):
    d = date(y, m, 1)
    d += timedelta(days=(weekday - d.weekday()) % 7)
    return d + timedelta(weeks=n - 1)


def _last_weekday(y, m, weekday):
    d = date(y, m + 1, 1) - timedelta(days=1) if m < 12 else date(y, 12, 31)
    return d - timedelta(days=(d.weekday() - weekday) % 7)


def _observed(d):
    if d.weekday() == 5:
        return d - timedelta(days=1)
    if d.weekday() == 6:
        return d + timedelta(days=1)
    return d


def federal_holidays(y):
    """US federal holidays as observed (5 U.S.C. 6103)."""
    MON, THU = 0, 3
    fixed = [date(y, 1, 1), date(y, 6, 19), date(y, 7, 4), date(y, 11, 11), date(y, 12, 25)]
    days = {_observed(d) for d in fixed}
    days |= {_nth_weekday(y, 1, MON, 3), _nth_weekday(y, 2, MON, 3), _last_weekday(y, 5, MON),
             _nth_weekday(y, 9, MON, 1), _nth_weekday(y, 10, MON, 2), _nth_weekday(y, 11, THU, 4)}
    nxt = _observed(date(y + 1, 1, 1))   # Jan 1 on a Saturday is observed Dec 31
    if nxt.year == y:
        days.add(nxt)
    return days


def add_business_days(start, n):
    d, left = start, n
    while left:
        d += timedelta(days=1)
        if d.weekday() < 5 and d not in federal_holidays(d.year):
            left -= 1
    return d


def default_due(today=None):
    today = today or datetime.now(DENVER).date()
    return add_business_days(today, 5)


def due_timestamp(d):
    """End of the due day in Denver, as a Unix timestamp for Stripe."""
    return int(datetime.combine(d, dtime(23, 59, 0), DENVER).timestamp())


# -------------------------------------------------------------------- stripe ----

class BillingConfigError(Exception):
    pass


def billing_config():
    mode = os.environ.get("LODL_BILLING_MODE", "test").strip().lower()
    if mode not in ("test", "live"):
        raise BillingConfigError("LODL_BILLING_MODE must be test or live")
    up = mode.upper()
    key = os.environ.get(f"LODL_BILLING_{up}_SECRET", "") or (config.STRIPE_SECRET_KEY if mode == "live" else "")
    acct = os.environ.get(f"LODL_BILLING_{up}_ACCOUNT", "")
    hook = os.environ.get(f"LODL_BILLING_{up}_WEBHOOK", "")
    return dict(mode=mode, key=key, account=acct, webhook=hook)


_verified: dict[str, float] = {}


class StripeAPI:
    """Thin adapter over the stripe library; tests swap in a fake with the same methods."""

    def __init__(self, cfg):
        import stripe
        self.s = stripe
        self.cfg = cfg
        self.k = dict(api_key=cfg["key"])

    def verify(self):
        cfg = self.cfg
        if not cfg["key"]:
            raise BillingConfigError(f"No Stripe {cfg['mode']} key set (LODL_BILLING_{cfg['mode'].upper()}_SECRET).")
        if not cfg["account"]:
            raise BillingConfigError(f"Expected account ID not set (LODL_BILLING_{cfg['mode'].upper()}_ACCOUNT).")
        want = ("sk_test_", "rk_test_") if cfg["mode"] == "test" else ("sk_live_", "rk_live_")
        if not cfg["key"].startswith(want):
            raise BillingConfigError(f"The configured key is not a {cfg['mode']}-mode key.")
        cache = cfg["mode"] + cfg["account"]
        if _verified.get(cache, 0) > time.time():
            return
        acct = self.s.Account.retrieve(**self.k)
        if acct["id"] != cfg["account"]:
            raise BillingConfigError("The Stripe key belongs to a different account than LODL_BILLING_*_ACCOUNT.")
        _verified[cache] = time.time() + 600

    def find_customers(self, email):
        res = self.s.Customer.list(email=email, limit=5, **self.k)
        return [dict(id=c["id"], name=c.get("name") or "", email=c.get("email") or "",
                     created=c.get("created")) for c in res["data"]]

    def create_customer(self, email, name, ref, idem):
        return self.s.Customer.create(email=email, name=name or None, metadata={"lodge_ref": ref},
                                      idempotency_key=idem, **self.k)["id"]

    def create_invoice(self, customer, due_ts, meta, idem):
        return self.s.Invoice.create(customer=customer, collection_method="send_invoice", due_date=due_ts,
                                     currency="usd", auto_advance=False,
                                     pending_invoice_items_behavior="exclude",
                                     payment_settings={"payment_method_types": ["card"]},
                                     metadata=meta, idempotency_key=idem, **self.k)["id"]

    def add_item(self, customer, invoice, amount_cents, description, idem):
        self.s.InvoiceItem.create(customer=customer, invoice=invoice, amount=amount_cents, currency="usd",
                                  description=description, idempotency_key=idem, **self.k)

    def get_invoice(self, invoice):
        return self.s.Invoice.retrieve(invoice, **self.k)

    def finalize(self, invoice, idem):
        return self.s.Invoice.finalize_invoice(invoice, auto_advance=False, idempotency_key=idem, **self.k)

    def send(self, invoice, idem):
        return self.s.Invoice.send_invoice(invoice, idempotency_key=idem, **self.k)

    def construct_event(self, payload, sig):
        return self.s.Webhook.construct_event(payload, sig, self.cfg["webhook"])


def stripe_api():
    """Overridable factory (tests replace it)."""
    return StripeAPI(billing_config())


def _is_definitive(err):
    """A Stripe error with an HTTP status (card/invalid request) vs a connection problem."""
    status = getattr(err, "http_status", None)
    return isinstance(status, int) and 400 <= status < 500


# ---------------------------------------------------------------- the flow ----

def _row(c, bid):
    r = c.execute("SELECT * FROM billing WHERE id=?", (bid,)).fetchone()
    return dict(r) if r else None


def _upd(c, bid, **kw):
    kw["updated_at"] = _now()
    c.execute("UPDATE billing SET " + ", ".join(f"{k}=?" for k in kw) + " WHERE id=?", (*kw.values(), bid))
    c.commit()


def run_send(bid, api=None):
    """Advance one billing row as far as it can go. Safe to call repeatedly and concurrently."""
    c = _conn()
    try:
        now = time.time()
        got = c.execute("UPDATE billing SET lock_until=? WHERE id=? AND lock_until<?", (now + 90, bid, now)).rowcount
        c.commit()
        if not got:
            return _row(c, bid), "in_progress"
        try:
            api = api or stripe_api()
            api.verify()
            b = _row(c, bid)
            if b["sent_at"]:
                return b, "already_sent"
            if not b["approved_at"]:
                raise BillingConfigError("Record the client's approval of the scope and price before sending an invoice.")
            cfg_mode = api.cfg["mode"]
            if b["mode"] != cfg_mode:
                raise BillingConfigError(f"This invoice was prepared in {b['mode']} mode but the server is in {cfg_mode} mode.")
            # 1. customer
            if not b["customer_id"]:
                if b["use_customer"]:
                    cust = b["use_customer"]
                else:
                    inq = c.execute("SELECT stripe_customer_id FROM inquiries WHERE ref=?", (b["inquiry_ref"],)).fetchone()
                    cust = (inq and inq["stripe_customer_id"]) or api.create_customer(
                        b["recipient_email"], b["recipient_name"], b["inquiry_ref"], f"{b['idem']}-customer")
                _upd(c, bid, customer_id=cust)
                c.execute("UPDATE inquiries SET stripe_customer_id=? WHERE ref=? AND stripe_customer_id IS NULL",
                          (cust, b["inquiry_ref"]))
                c.commit()
                b = _row(c, bid)
            # 2. invoice
            if not b["invoice_id"]:
                inv = api.create_invoice(b["customer_id"], due_timestamp(date.fromisoformat(b["due_date"])),
                                         {"lodge_ref": b["inquiry_ref"], "quote_rev": str(b["quote_rev"]),
                                          "billing_id": str(bid)}, f"{b['idem']}-invoice")
                _upd(c, bid, invoice_id=inv)
                b = _row(c, bid)
            # 3. line item
            if not b["item_added"]:
                api.add_item(b["customer_id"], b["invoice_id"], b["amount_cents"], b["description"], f"{b['idem']}-item")
                _upd(c, bid, item_added=1)
                b = _row(c, bid)
            # 4. finalize
            if not b["finalized"]:
                inv = api.get_invoice(b["invoice_id"])
                if inv["status"] == "draft":
                    inv = api.finalize(b["invoice_id"], f"{b['idem']}-finalize")
                _upd(c, bid, finalized=1, hosted_url=inv.get("hosted_invoice_url"),
                     invoice_number=inv.get("number"), stripe_status=inv["status"])
                b = _row(c, bid)
            # 5. send (the existing invoice; never a new one)
            try:
                api.send(b["invoice_id"], f"{b['idem']}-send-{b['send_attempt']}")
            except Exception as e:  # noqa: BLE001
                if _is_definitive(e):
                    _upd(c, bid, send_attempt=b["send_attempt"] + 1)   # next retry gets a fresh key
                raise
            inv = api.get_invoice(b["invoice_id"])
            _upd(c, bid, sent_at=_now(), last_error=None, stripe_status=inv["status"],
                 hosted_url=inv.get("hosted_invoice_url") or b["hosted_url"])
            return _row(c, bid), "sent"
        except Exception as e:  # noqa: BLE001
            msg = str(e) if isinstance(e, BillingConfigError) else f"{type(e).__name__}: {getattr(e, 'user_message', None) or str(e)[:200]}"
            _upd(c, bid, last_error=msg)
            print(f"[billing] row {bid} stopped: {type(e).__name__}")
            return _row(c, bid), "error"
        finally:
            c.execute("UPDATE billing SET lock_until=0 WHERE id=?", (bid,))
            c.commit()
    finally:
        c.close()


def refresh(bid, api=None):
    c = _conn()
    try:
        b = _row(c, bid)
        if not b or not b["invoice_id"]:
            return b
        api = api or stripe_api()
        api.verify()
        _apply_invoice(c, api.get_invoice(b["invoice_id"]))
        return _row(c, bid)
    finally:
        c.close()


def _apply_invoice(c, inv):
    b = c.execute("SELECT id, stripe_status FROM billing WHERE invoice_id=?", (inv["id"],)).fetchone()
    if not b:
        return False
    paid_at = None
    if inv["status"] == "paid":
        ts = (inv.get("status_transitions") or {}).get("paid_at")
        paid_at = datetime.fromtimestamp(ts, timezone.utc).isoformat(timespec="seconds") if ts else _now()
    _upd(c, b["id"], stripe_status=inv["status"], hosted_url=inv.get("hosted_invoice_url"),
         invoice_number=inv.get("number"), **({"paid_at": paid_at} if paid_at else {}))
    return True


def billing_state(b):
    """What the operator sees, kept separate from research progress."""
    if not b:
        return "none"
    s = b["stripe_status"]
    if s == "paid":
        return "paid · ready to start"
    if s in ("void", "uncollectible"):
        return s
    if b["sent_at"] and s == "open":
        if datetime.now(DENVER).date() > date.fromisoformat(b["due_date"]):
            return "overdue"
        return "open"
    if b["last_error"]:
        return "needs attention"
    if b["invoice_id"]:
        return "in progress"
    return "not sent"


# ------------------------------------------------------------ operator auth ----

def _ops_secret():
    pw = os.environ.get("LODL_OPS_PASSWORD") or (config.ADMIN_TOKEN if config.ADMIN_TOKEN != "change-me-in-env" else "")
    return pw


def _sign(val):
    key = hashlib.sha256(("ops-cookie:" + _ops_secret()).encode()).digest()
    return hmac.new(key, val.encode(), hashlib.sha256).hexdigest()


def _session(request: Request):
    raw = request.cookies.get("lo_ops", "")
    try:
        exp, nonce, sig = raw.split(".")
        if int(exp) < time.time() or not hmac.compare_digest(sig, _sign(f"{exp}.{nonce}")):
            return None
        return f"{exp}.{nonce}"
    except ValueError:
        return None


def _csrf(sess):
    return _sign("csrf:" + sess)[:32]


def _require(request: Request, token: str | None = None):
    sess = _session(request)
    if not sess or not _ops_secret():
        raise HTTPException(303, headers={"Location": "/ops"})
    if request.method == "POST":
        origin = request.headers.get("origin")
        if origin and origin != OPS_ORIGIN and not origin.startswith("http://127.0.0.1"):
            raise HTTPException(403, "bad origin")
        if not token or not hmac.compare_digest(token, _csrf(sess)):
            raise HTTPException(403, "form expired; reload the page")
    return sess


_login_hits: dict[str, list[float]] = {}

HEADERS = {"Cache-Control": "no-store", "X-Robots-Tag": "noindex, nofollow", "Referrer-Policy": "no-referrer",
           "X-Frame-Options": "DENY", "X-Content-Type-Options": "nosniff"}


def _page(title, body, status=200):
    doc = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow"><title>{html.escape(title)} · LodgeOSINT ops</title>
<link rel="stylesheet" href="https://lodgeosint.com/assets/lodge.css">
<style>body{{background:var(--paper)}} .ops{{max-width:860px;margin:0 auto;padding:20px 16px 80px}} .ops h1{{font-size:clamp(2rem,6vw,3rem)}}
.row{{display:flex;gap:10px;flex-wrap:wrap;align-items:center}} .pill{{font-family:'IBM Plex Mono',monospace;font-size:11px;letter-spacing:.08em;text-transform:uppercase;border:1.5px solid var(--ink);padding:3px 8px}}
.pill.paid{{background:var(--ink);color:var(--lime)}} .pill.overdue,.pill.needs{{background:#ffe1dc}} .card{{background:var(--card);border:1px solid var(--line);padding:16px;margin:12px 0}}
.card a{{word-break:break-word}} table{{width:100%;border-collapse:collapse}} td,th{{text-align:left;padding:8px 6px;border-bottom:1px solid var(--line);font-size:15px;vertical-align:top}}
.warn{{border:2px solid var(--bad);background:#fff5f4;padding:14px;margin:12px 0}} .ok{{border:1px solid var(--lime-deep);background:rgba(212,255,0,.25);padding:14px;margin:12px 0}}</style>
</head><body><div class="ops"><p class="meta"><a href="/ops">LodgeOSINT · operator</a></p>{body}</div></body></html>"""
    return HTMLResponse(doc, status_code=status, headers=HEADERS)


def _money(cents):
    return f"${cents / 100:,.2f}"


def _e(v):
    return html.escape(str(v or ""))


def _mode_banner():
    try:
        cfg = billing_config()
    except BillingConfigError as e:
        return f'<div class="warn">{_e(e)}</div>'
    tag = "TEST MODE — no real money" if cfg["mode"] == "test" else "LIVE MODE — real invoices"
    missing = [n for n, v in (("key", cfg["key"]), ("account ID", cfg["account"]), ("webhook secret", cfg["webhook"])) if not v]
    extra = f' · missing: {", ".join(missing)}' if missing else ""
    cls = "warn" if (missing or cfg["mode"] == "live") else "ok"
    return f'<div class="{cls}"><strong>Stripe {tag}</strong>{_e(extra)}</div>'


# ----------------------------------------------------------------- routes ----

@router.get("/ops", response_class=HTMLResponse)
def ops_home(request: Request):
    if not _ops_secret():
        return _page("Not configured", "<h1>Operator login is not configured.</h1><p>Set LODL_OPS_PASSWORD in backend/.env and restart lodgeosint-api.</p>", 503)
    sess = _session(request)
    if not sess:
        return _page("Sign in", """<h1>Operator sign-in</h1><form method="post" action="/ops/login" class="field">
<label for="pw">Password</label><input id="pw" name="password" type="password" autocomplete="current-password" required>
<p style="margin-top:14px"><button class="btn btn-solid" type="submit">Sign in</button></p></form>""")
    c = _conn()
    try:
        rows = c.execute("""SELECT i.*, (SELECT id FROM billing b WHERE b.inquiry_ref=i.ref ORDER BY quote_rev DESC LIMIT 1) AS bid
                            FROM inquiries i WHERE i.status!='spam' ORDER BY i.id DESC LIMIT 100""").fetchall()
        items = []
        for r in rows:
            b = _row(c, r["bid"]) if r["bid"] else None
            st = billing_state(b)
            items.append(f'<tr><td><a href="/ops/i/{_e(r["ref"])}">{_e(r["ref"])}</a><br><span class="meta">{_e(r["created_at"][:10])}</span></td>'
                         f'<td>{_e(SERVICES.get(r["service"], r["service"]))}<br>{_e(r["email"])}</td>'
                         f'<td>research: {_e(r["status"])}<br><span class="pill {st.split()[0]}">{_e(st)}</span></td></tr>')
    finally:
        c.close()
    body = (f"<h1>Requests</h1>{_mode_banner()}<table><tr><th>Ref</th><th>Request</th><th>Status</th></tr>{''.join(items) or '<tr><td colspan=3>No requests yet.</td></tr>'}</table>"
            f'<form method="post" action="/ops/logout"><input type="hidden" name="t" value="{_csrf(sess)}"><p style="margin-top:20px"><button class="btn" type="submit">Sign out</button></p></form>')
    return _page("Requests", body)


@router.post("/ops/login")
async def ops_login(request: Request):
    password = (await _form(request)).get("password", "")
    ip = request.client.host if request.client else "?"
    t = time.time()
    hits = [h for h in _login_hits.get(ip, []) if t - h < 900]
    _login_hits[ip] = hits
    if len(hits) >= 5:
        return _page("Wait", "<h1>Too many attempts.</h1><p>Wait 15 minutes.</p>", 429)
    secret = _ops_secret()
    if not secret or not hmac.compare_digest(password.encode(), secret.encode()):
        hits.append(t)
        return _page("Sign in", '<h1>Wrong password.</h1><p><a href="/ops">Try again</a></p>', 401)
    exp = str(int(t) + 12 * 3600)
    nonce = secrets.token_hex(8)
    r = RedirectResponse("/ops", status_code=303, headers=HEADERS)
    r.set_cookie("lo_ops", f"{exp}.{nonce}.{_sign(exp + '.' + nonce)}", max_age=12 * 3600, httponly=True,
                 secure=True, samesite="strict", path="/ops")
    return r


@router.post("/ops/logout")
async def ops_logout(request: Request):
    t = (await _form(request)).get("t", "")
    _require(request, t)
    r = RedirectResponse("/ops", status_code=303, headers=HEADERS)
    r.delete_cookie("lo_ops", path="/ops")
    return r


async def _form(request: Request) -> dict:
    """URL-encoded form fields (the ops pages only post simple forms; no multipart needed)."""
    body = (await request.body())[:20000].decode("utf-8", "replace")
    return {k: v[0] for k, v in parse_qs(body, keep_blank_values=True).items()}


def _first_name(name):
    return (name or "").strip().split(" ")[0] or "there"


@router.get("/ops/i/{ref}", response_class=HTMLResponse)
def ops_inquiry(ref: str, request: Request):
    sess = _require(request)
    c = _conn()
    try:
        r = c.execute("SELECT * FROM inquiries WHERE ref=?", (ref,)).fetchone()
        if not r:
            raise HTTPException(404)
        bills = [dict(x) for x in c.execute("SELECT * FROM billing WHERE inquiry_ref=? ORDER BY quote_rev", (ref,))]
    finally:
        c.close()
    blist = "".join(f'<div class="card"><a href="/ops/b/{b["id"]}">Quote rev {b["quote_rev"]}: {_money(b["amount_cents"])}, due {_e(b["due_date"])}</a> '
                    f'<span class="pill {billing_state(b).split()[0]}">{_e(billing_state(b))}</span></div>' for b in bills)
    open_rev = next((b for b in bills if not b["invoice_id"]), None)
    rev = open_rev["quote_rev"] if open_rev else (bills[-1]["quote_rev"] + 1 if bills else 1)
    pre = open_rev or {}
    svc = SERVICES.get(r["service"], "Research")
    from .inquiries import HELP_TOPICS, OPERATOR_TO
    c2 = _conn()
    try:
        replies = [dict(x) for x in c2.execute("SELECT * FROM inquiry_replies WHERE inquiry_ref=? ORDER BY id", (ref,))]
    finally:
        c2.close()
    rk = r.keys()
    kind = r["kind"] if "kind" in rk else "research"
    ctx = ""
    if kind == "help":
        svc = "Help: " + HELP_TOPICS.get(r["topic"] or "else", "Something else")
        olink = ""
        if r["order_ref"]:
            olink = (f'<a href="/ops/domain/{_e(r["order_ref"])}">{_e(r["order_ref"])}</a>' if r["order_kind"] == "domain_report"
                     else _e(r["order_ref"]) + " ($5 username report)")
        ctx = (f'<p class="meta">Page: {_e(r["page"] or "unknown")} · Order: {olink or "none linked"}'
               f' · Finding: {_e(r["finding"] or "none")}</p>')
    thread = "".join(f'<div class="card" style="margin-top:8px"><p class="meta">You replied {_e(x["sent_at"][:16])} UTC</p>'
                     f'<p style="white-space:pre-wrap">{_e(x["body"])}</p></div>' for x in replies)
    reply_form = f"""<h2 style="font-size:1.6rem;margin-top:24px">Reply by email</h2>{thread}
<form method="post" action="/ops/i/{_e(ref)}/reply"><input type="hidden" name="t" value="{_csrf(sess)}">
<div class="field"><label for="rp">Your reply to {_e(r['email'])} <span class="opt">(sent from {_e(OPERATOR_TO)}; their answer comes back to that inbox)</span></label>
<textarea id="rp" name="reply" required style="min-height:120px"></textarea></div>
<button class="btn btn-solid" type="submit">Send reply</button></form>"""
    desc = pre.get("description") or "Public-source research assessment"
    due = pre.get("due_date") or default_due().isoformat()
    amount = f'{pre["amount_cents"] / 100:.2f}' if pre.get("amount_cents") else ""
    body = f"""<h1>{_e(ref)}</h1>
<div class="card"><p><strong>{_e(svc)}</strong> · from {_e(r['email'])} · {_e(r['created_at'][:16])} UTC · via {_e(r['source'])}</p>
<p style="white-space:pre-wrap;margin-top:8px">{_e(r['question'])}</p>
<p class="meta" style="margin-top:8px">Links: {_e(r['links'] or 'none')} · Deadline: {_e(r['deadline'] or 'none')}</p>{ctx}</div>{reply_form}
<h2 style="font-size:1.6rem;margin-top:24px">Billing</h2>{blist or '<p>No invoice yet.</p>'}
<h3 style="margin-top:18px">{'Edit' if open_rev else 'New'} quote (revision {rev})</h3>{_mode_banner()}
<form method="post" action="/ops/i/{_e(ref)}/review">
<input type="hidden" name="t" value="{_csrf(sess)}"><input type="hidden" name="rev" value="{rev}">
<div class="field"><label for="em">Recipient email</label><input id="em" name="email" type="email" required value="{_e(pre.get('recipient_email') or r['email'])}"></div>
<div class="field"><label for="nm">Recipient name</label><input id="nm" name="name" value="{_e(pre.get('recipient_name'))}"></div>
<div class="field"><label for="sc">Approved scope summary <span class="opt">(private, not on the invoice)</span></label><textarea id="sc" name="scope" style="min-height:90px">{_e(pre.get('scope'))}</textarea></div>
<div class="field"><label for="ds">Invoice line description <span class="opt">(client sees this; keep case details out)</span></label><input id="ds" name="description" required maxlength="200" value="{_e(desc)}"></div>
<div class="field"><label for="am">Agreed amount (USD)</label><input id="am" name="amount" inputmode="decimal" required value="{amount}" placeholder="295.00"></div>
<fieldset class="card" style="margin:14px 0"><legend>Client approval</legend>
<label style="display:block;padding:4px 0"><input type="checkbox" name="approved" value="yes" required{' checked' if pre.get('approved_at') else ''}> The client approved this scope and price in writing</label>
<div class="field" style="margin-top:8px"><label for="ap">How they approved <span class="opt">(private)</span></label><input id="ap" name="approval_note" maxlength="300" value="{_e(pre.get('approval_note'))}" placeholder="Email reply, Dec 16"></div></fieldset>
<div class="field"><label for="du">Due date</label><input id="du" name="due" type="date" required value="{_e(due)}"><span class="hint">Default: 5 business days (America/Denver, skipping weekends and federal holidays).</span></div>
<button class="btn btn-solid" type="submit">Review invoice</button></form>"""
    return _page(ref, body)


@router.post("/ops/i/{ref}/reply", response_class=HTMLResponse)
async def ops_reply(ref: str, request: Request):
    from .inquiries import send_reply
    f = await _form(request)
    _require(request, f.get("t", ""))
    text = (f.get("reply") or "").strip()
    if len(text) < 2:
        return _page("Fix", '<div class="warn">Write a reply first.</div>', 422)
    if not send_reply(ref, text[:8000]):
        return _page("Not sent", f'<div class="warn">The reply was not sent (mail error). Your text is below; go back and try again.</div><pre style="white-space:pre-wrap">{_e(text)}</pre>', 502)
    return RedirectResponse(f"/ops/i/{ref}", status_code=303, headers=HEADERS)


@router.post("/ops/i/{ref}/review", response_class=HTMLResponse)
async def ops_review(ref: str, request: Request):
    f = await _form(request)
    sess = _require(request, f.get("t", ""))
    email, name, scope = f.get("email", ""), f.get("name", ""), f.get("scope", "")
    approved, approval_note = f.get("approved", "") == "yes", f.get("approval_note", "").strip()[:300]
    description, amount, due = f.get("description", ""), f.get("amount", ""), f.get("due", "")
    try:
        rev = int(f.get("rev", "1"))
    except ValueError:
        rev = 1
    if not inquiries_email_ok(email) or not description.strip():
        return _page("Fix", '<div class="warn">Recipient email and line description are required.</div>', 422)
    if not approved:
        return _page("Fix", '<div class="warn">Record the client’s approval first. Send the written quote, wait for the client to accept the scope and price, then tick the approval box.</div>', 422)
    try:
        cents = int(round(float(amount.replace("$", "").replace(",", "")) * 100))
        due_d = date.fromisoformat(due)
    except ValueError:
        return _page("Fix", '<div class="warn">Amount or due date is not valid. Go back and fix it.</div>', 422)
    if cents < 100 or cents > 5_000_000:
        return _page("Fix", '<div class="warn">Amount must be between $1 and $50,000.</div>', 422)
    if due_d <= datetime.now(DENVER).date():
        return _page("Fix", '<div class="warn">The due date must be in the future.</div>', 422)
    mode = billing_config()["mode"]
    c = _conn()
    try:
        if not c.execute("SELECT 1 FROM inquiries WHERE ref=?", (ref,)).fetchone():
            raise HTTPException(404)
        ex = c.execute("SELECT * FROM billing WHERE inquiry_ref=? AND quote_rev=?", (ref, rev)).fetchone()
        if ex and ex["invoice_id"]:
            return RedirectResponse(f"/ops/b/{ex['id']}", status_code=303, headers=HEADERS)
        vals = dict(recipient_email=email.strip(), recipient_name=name.strip(), scope=scope.strip()[:2000],
                    description=description.strip()[:200], amount_cents=cents, due_date=due_d.isoformat(), mode=mode,
                    approved_at=(ex["approved_at"] if ex and ex["approved_at"] else _now()), approval_note=approval_note)
        if ex:
            _upd(c, ex["id"], **vals)
            bid = ex["id"]
        else:
            idem = f"lo-{ref}-r{rev}-{secrets.token_hex(4)}"
            cur = c.execute("INSERT INTO billing (inquiry_ref, quote_rev, idem, created_at, updated_at, "
                            + ", ".join(vals) + ") VALUES (?,?,?,?,?," + ",".join("?" * len(vals)) + ")",
                            (ref, rev, idem, _now(), _now(), *vals.values()))
            c.commit()
            bid = cur.lastrowid
        inq = c.execute("SELECT stripe_customer_id FROM inquiries WHERE ref=?", (ref,)).fetchone()
    finally:
        c.close()
    # customer resolution: stored engagement customer, else operator-confirmed match, else create
    cust_html = ""
    if inq["stripe_customer_id"]:
        cust_html = f'<p>Billing customer: <span class="mono">{_e(inq["stripe_customer_id"])}</span> (already linked to this request)</p>'
    else:
        try:
            api = stripe_api()
            api.verify()
            matches = api.find_customers(email.strip())
            opts = "".join(f'<label style="display:block;padding:6px 0"><input type="radio" name="use_customer" value="{_e(m["id"])}"> '
                           f'Use existing <span class="mono">{_e(m["id"])}</span> — {_e(m["name"] or "no name")} &lt;{_e(m["email"])}&gt;</label>' for m in matches)
            cust_html = (f'<fieldset class="card"><legend>Billing customer</legend>{opts}<label style="display:block;padding:6px 0">'
                         f'<input type="radio" name="use_customer" value="" checked> Create a new customer for {_e(email)}</label></fieldset>')
        except Exception as e:  # noqa: BLE001
            cust_html = f'<div class="warn">Stripe is not ready: {_e(e)}. You can save this review and send once it is configured.</div>'
    body = f"""<h1>Review invoice</h1>{_mode_banner()}
<table><tr><th>Recipient</th><td>{_e(name)} &lt;{_e(email)}&gt;</td></tr>
<tr><th>Scope (private)</th><td style="white-space:pre-wrap">{_e(scope) or '—'}</td></tr>
<tr><th>Line item</th><td>{_e(description)}</td></tr>
<tr><th>Amount</th><td><strong>{_money(cents)} USD</strong></td></tr>
<tr><th>Due</th><td>{due_d.strftime('%A %B %-d, %Y')} (end of day, Denver)</td></tr>
<tr><th>Payment</th><td>Card, on Stripe’s hosted invoice page</td></tr>
<tr><th>Client approval</th><td>Recorded{(': ' + _e(approval_note)) if approval_note else ''}</td></tr></table>
<form method="post" action="/ops/b/{bid}/send"><input type="hidden" name="t" value="{_csrf(sess)}">{cust_html}
<p class="row" style="margin-top:16px"><button class="btn btn-solid" type="submit" onclick="this.disabled=true;this.textContent='Sending…';this.form.submit()">Send invoice</button>
<a class="btn" href="/ops/i/{_e(ref)}">Back and edit</a></p></form>"""
    return _page("Review", body)


@router.post("/ops/b/{bid}/send")
async def ops_send(bid: int, request: Request):
    f = await _form(request)
    _require(request, f.get("t", ""))
    use_customer = f.get("use_customer", "")
    c = _conn()
    try:
        b = _row(c, bid)
        if not b:
            raise HTTPException(404)
        if use_customer and not b["customer_id"] and use_customer.startswith("cus_"):
            _upd(c, bid, use_customer=use_customer)
    finally:
        c.close()
    run_send(bid)
    return RedirectResponse(f"/ops/b/{bid}", status_code=303, headers=HEADERS)


@router.post("/ops/b/{bid}/refresh")
async def ops_refresh(bid: int, request: Request):
    _require(request, (await _form(request)).get("t", ""))
    try:
        refresh(bid)
    except Exception as e:  # noqa: BLE001
        c = _conn()
        _upd(c, bid, last_error=f"refresh failed: {type(e).__name__}")
        c.close()
    return RedirectResponse(f"/ops/b/{bid}", status_code=303, headers=HEADERS)


@router.get("/ops/b/{bid}", response_class=HTMLResponse)
def ops_billing(bid: int, request: Request):
    sess = _require(request)
    c = _conn()
    try:
        b = _row(c, bid)
    finally:
        c.close()
    if not b:
        raise HTTPException(404)
    st = billing_state(b)
    tok = _csrf(sess)
    err = f'<div class="warn"><strong>Stopped:</strong> {_e(b["last_error"])}</div>' if b["last_error"] and not b["sent_at"] else ""
    actions = ""
    if b["sent_at"]:
        reply = (f"Hi {_first_name(b['recipient_name'])}, I sent your Stripe invoice for {_money(b['amount_cents'])}. "
                 f"You can also pay it by card here: {b['hosted_url']}. Research starts once Stripe confirms payment, and I’ll confirm "
                 f"the delivery date then. Thank you for your business. — William")
        actions = f"""<div class="ok"><strong>Invoice sent by Stripe</strong> to {_e(b['recipient_email'])} at {_e(b['sent_at'][:16])} UTC.</div>
<p class="row"><button class="btn btn-solid" type="button" data-copy="{_e(b['hosted_url'])}">Copy payment link</button></p>
<div class="field" style="margin-top:16px"><label for="rp">Optional personal email (edit, then copy)</label><textarea id="rp" style="min-height:120px">{_e(reply)}</textarea>
<p class="row" style="margin-top:8px"><button class="btn" type="button" data-copy-from="rp">Copy email reply</button></p></div>"""
    elif b["invoice_id"] or b["last_error"]:
        actions = f"""<form method="post" action="/ops/b/{bid}/send"><input type="hidden" name="t" value="{tok}">
<button class="btn btn-solid" type="submit">{'Retry send' if b['finalized'] else 'Resume'}</button></form>"""
    else:
        actions = f'<p><a class="btn btn-solid" href="/ops/i/{_e(b["inquiry_ref"])}">Review and send</a></p>'
    body = f"""<h1>{_money(b['amount_cents'])} · <span class="pill {st.split()[0]}">{_e(st)}</span></h1>
<p><a href="/ops/i/{_e(b['inquiry_ref'])}">{_e(b['inquiry_ref'])}</a> · quote rev {b['quote_rev']} · {_e(b['mode'])} mode</p>{err}
<table><tr><th>Billing status</th><td>{_e(st)}{' · paid ' + _e(b['paid_at'][:16]) + ' UTC' if b['paid_at'] else ''}</td></tr>
<tr><th>Client approval</th><td>{_e((b['approved_at'] or '')[:16]) + ' UTC' if b['approved_at'] else 'not recorded'}{(' · ' + _e(b['approval_note'])) if b['approval_note'] else ''}</td></tr>
<tr><th>Due</th><td>{_e(b['due_date'])}</td></tr><tr><th>Line item</th><td>{_e(b['description'])}</td></tr>
<tr><th>Recipient</th><td>{_e(b['recipient_email'])}</td></tr><tr><th>Stripe</th><td class="mono" style="font-size:13px">{_e(b['customer_id'] or '—')}<br>{_e(b['invoice_id'] or '—')} {_e(b['invoice_number'] or '')}</td></tr></table>
{actions}
<form method="post" action="/ops/b/{bid}/refresh" style="margin-top:16px"><input type="hidden" name="t" value="{tok}"><button class="btn" type="submit">Refresh status from Stripe</button></form>
<p class="meta" style="margin-top:14px">Billing status is separate from research progress. Release the report when you decide to.</p>
<script>document.querySelectorAll('[data-copy],[data-copy-from]').forEach(function(b){{b.addEventListener('click',function(){{
var v=b.dataset.copy||document.getElementById(b.dataset.copyFrom).value;navigator.clipboard.writeText(v).then(function(){{var o=b.textContent;b.textContent='Copied';setTimeout(function(){{b.textContent=o}},1500)}});}});}});</script>"""
    return _page("Invoice", body)


@router.post("/api/stripe-billing-webhook")
async def billing_webhook(request: Request):
    payload = await request.body()
    try:
        api = stripe_api()
        if not api.cfg["webhook"]:
            raise HTTPException(503, "billing webhook not configured")
        event = api.construct_event(payload, request.headers.get("stripe-signature", ""))
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(400, "signature verification failed")
    ev = event.to_dict() if hasattr(event, "to_dict") else event
    c = _conn()
    try:
        try:
            c.execute("INSERT INTO stripe_events (id, type, received_at) VALUES (?,?,?)", (ev["id"], ev.get("type"), _now()))
            c.commit()
        except sqlite3.IntegrityError:
            return JSONResponse({"ok": True, "duplicate": True})
        obj = (ev.get("data") or {}).get("object") or {}
        if str(ev.get("type", "")).startswith("invoice.") and obj.get("id"):
            if c.execute("SELECT 1 FROM billing WHERE invoice_id=?", (obj["id"],)).fetchone():
                api.verify()
                _apply_invoice(c, api.get_invoice(obj["id"]))   # current state, not the event's snapshot
    finally:
        c.close()
    return JSONResponse({"ok": True})
