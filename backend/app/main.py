"""LodgeOSINT API — FastAPI behind OpenLiteSpeed reverse proxy (api.lodgeosint.com).

Endpoints (spec §6):
    POST /api/order           create order -> uuid + payment (Stripe checkout URL or crypto)
    GET  /api/status          order status JSON (uuid + email combo only, spec §9.5)
    POST /api/stripe-webhook  signed Stripe event -> auto-fulfill paid orders
    POST /api/payment-notify  manual crypto confirmation (admin token)
    GET  /api/download        PDF download (uuid + email combo)
    POST /api/waitlist        email capture

The static pages (order.html, status.html, methodology.html, terms.html) are
served by OpenLiteSpeed from the site root and call this API cross-origin.
"""
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse, RedirectResponse
from pydantic import BaseModel, Field

from . import config, worker
from .db import DB
from .inquiries import router as inquiry_router
from .billing import router as billing_router

app = FastAPI(title="LodgeOSINT API", docs_url=None, redoc_url=None)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[config.PUBLIC_BASE_URL, "https://www.lodgeosint.com", "http://localhost", "http://127.0.0.1"],
    allow_methods=["POST", "GET"],
    allow_headers=["*"],
)
app.include_router(inquiry_router)   # POST /api/inquiry (research requests)
app.include_router(billing_router)   # /ops operator billing + /api/stripe-billing-webhook
from .domain_api import router as domain_router   # noqa: E402
app.include_router(domain_router)    # /api/domain/* automated domain report (off unless LODL_DOMAIN_PAY_MODE is set)

# --- naive rate limit: 10 POSTs / 10 min / IP on order + notify ---
_buckets: dict[str, list[float]] = {}


def _limited(ip: str, cap: int = 10, window: int = 600) -> bool:
    t = time.time()
    hits = [h for h in _buckets.get(ip, []) if t - h < window]
    _buckets[ip] = hits
    if len(hits) >= cap:
        return True
    hits.append(t)
    return False


def _db() -> DB:
    return DB()


class OrderIn(BaseModel):
    target_type: str = Field(pattern="^(username|email|both)$")
    target_value: str = Field(min_length=2, max_length=120)
    email: str = Field(min_length=5, max_length=120)
    tier: str = Field(pattern="^(basic|full)$")
    payment_method: str = Field(pattern="^(btc|ltc|stripe)$")
    tos_accepted: bool


class NotifyIn(BaseModel):
    order_uuid: str
    token: str
    method: str = "btc"


class StatusIn(BaseModel):
    uuid: str
    email: str


@app.get("/api/healthz")
def healthz():
    return {"ok": True, "service": "lodgeosint-api", "time": datetime.now(timezone.utc).isoformat()}


# --- search engines (2026-12-17) ---
# Google finds the bare "https://api.lodgeosint.com" string in the pages' inline JS and
# reported the API root as a 404 in Search Console (Domain property). Send the root to the
# site, and keep crawlers off everything else except the two config GETs that pages fetch
# while Google renders them.
API_ROBOTS_TXT = """User-agent: *
Allow: /$
Allow: /api/help/config
Allow: /api/domain/config
Disallow: /
"""


@app.api_route("/", methods=["GET", "HEAD"], include_in_schema=False)
def api_root():
    return RedirectResponse(config.PUBLIC_BASE_URL.rstrip("/") + "/", status_code=301)


@app.api_route("/robots.txt", methods=["GET", "HEAD"], include_in_schema=False)
def api_robots():
    return PlainTextResponse(API_ROBOTS_TXT)


@app.post("/api/order")
def create_order(body: OrderIn, request: Request):
    # Sales pause switch: while this file exists, no new orders are taken.
    if (config.DATA_DIR / "SALES_PAUSED").exists():
        raise HTTPException(503, "The $5 report is coming soon; orders are not open yet. For research by a person, see https://lodgeosint.com/request.html")
    if _limited(request.client.host if request.client else "unknown"):
        raise HTTPException(429, "rate limited — try again in a few minutes")

    target = body.target_value.strip()
    email = body.email.strip().lower()

    if not worker.EMAIL_RE.match(email):
        raise HTTPException(422, "invalid delivery email")
    if body.target_type == "username":
        if not worker.HANDLE_RE.match(target):
            raise HTTPException(422, "handle must be 2-40 chars: letters, digits, . _ -")
    else:
        if not worker.EMAIL_RE.match(target):
            raise HTTPException(422, "invalid target email")
    if not body.tos_accepted:
        raise HTTPException(422, "terms of service acknowledgment is required")
    # One $5 report (2026-11-13): username and email searches are both the basic tier.
    # An email search runs the same 60-site scan on the part before the @.
    body.tier = "basic"

    db = _db()
    try:
        # guardrail §9.6: harassment pattern — same target, many distinct buyers
        window = (datetime.now(timezone.utc)
                  - timedelta(hours=config.HARASSMENT_WINDOW_HOURS)).isoformat()
        buyers = db.recent_buyers_for_target(target, window)
        ouuid = db.create_order(body.target_type, target, email, body.tier,
                                config.PRICES[body.tier], body.payment_method,
                                body.tos_accepted)
        if buyers + 1 >= config.HARASSMENT_DISTINCT_BUYERS:
            db.mark_manual_review(ouuid, "harassment-pattern guardrail — owner reviews before scanning")
    finally:
        db.close()

    addr = ""
    checkout_url = None
    if body.payment_method == "stripe":
        from . import payments
        if not payments.stripe_available():
            raise HTTPException(503, "card payments not configured yet — "
                                     "use crypto or try again later")
        try:
            checkout_url = payments.create_checkout_session(ouuid, body.tier, email)
        except Exception as e:
            raise HTTPException(502, f"could not start card checkout: {e}")
    else:
        addr = config.BTC_ADDRESS if body.payment_method == "btc" else config.LTC_ADDRESS
        if not addr:
            raise HTTPException(503, f"{body.payment_method.upper()} address not "
                                     "configured — use another method")

    out = {
        "order_uuid": ouuid,
        "status_url": f"{config.PUBLIC_BASE_URL}/status.html?o={ouuid}",
    }
    if checkout_url:
        # card: client redirects to Stripe's hosted page; webhook fulfills
        out["payment"] = {
            "method": "stripe",
            "checkout_url": checkout_url,
            "amount_usd": config.PRICES[body.tier],
            "instructions": "Redirecting to secure card checkout — payment confirms "
                            "instantly and your scan starts automatically.",
        }
    else:
        out["payment"] = {
            "method": body.payment_method,
            "address": addr,
            "amount_usd": config.PRICES[body.tier],
            "instructions": (
                f"Send the equivalent of ${config.PRICES[body.tier]:.0f} in "
                f"{body.payment_method.upper()} to the address above, then email "
                f"the txid to the operator. Your order is queued for scan the moment "
                f"payment is confirmed. One address per order — quote your order ID "
                f"{ouuid} in any message."
            ),
        }
    return out


@app.post("/api/stripe-webhook")
async def stripe_webhook(request: Request):
    """Stripe -> order fulfillment. Raw body REQUIRED for signature verification."""
    from . import payments
    if not payments.stripe_available():
        raise HTTPException(503, "stripe not configured")
    payload = await request.body()                     # raw, unparsed — do not touch
    sig = request.headers.get("stripe-signature", "")
    try:
        event = payments.verify_webhook(payload, sig)
    except Exception:
        raise HTTPException(400, "webhook signature verification failed")
    db = _db()
    try:
        result = payments.handle_event(event, db)
    finally:
        db.close()
    print(f"[stripe] {result}")
    return {"ok": True, "detail": result}


@app.post("/api/payment-notify")
def payment_notify(body: NotifyIn, request: Request):
    if body.token != config.ADMIN_TOKEN:
        raise HTTPException(403, "bad token")
    db = _db()
    try:
        order = db.get_order(body.order_uuid)
        if not order:
            raise HTTPException(404, "order not found")
        db.mark_paid(body.order_uuid, body.method)
        try:
            from .notify import send_received_notice
            send_received_notice(dict(db.get_order(body.order_uuid)))
        except Exception:
            pass
        return {"ok": True, "order_uuid": body.order_uuid, "payment_status": "paid"}
    finally:
        db.close()


@app.get("/api/status")
def order_status(uuid: str, email: str):
    db = _db()
    try:
        order = db.get_order(uuid.strip())
        if not order or order["email"] != email.strip().lower():
            # identical response for missing order / wrong email (§9.5)
            raise HTTPException(404, "no order matches that UUID + email combination")
        out = {
            "order_uuid": order["order_uuid"],
            "status": order["status"],
            "payment_status": order["payment_status"],
            "tier": order["tier"],
            "created_at": order["created_at"],
            "completed_at": order["completed_at"],
            "note": order["note"] or "",
        }
        if order["status"] == "done":
            rows = db.results_for(order["id"])
            out["summary"] = {
                "sites_scanned": len(rows),
                "accounts_found": sum(1 for r in rows if r["found"]),
            }
        if order["payment_status"] == "manual_review":
            out["note"] = out["note"] or "order held for operator review"
        return out
    finally:
        db.close()


@app.get("/api/download")
def download(uuid: str, email: str):
    db = _db()
    try:
        order = db.get_order(uuid.strip())
        if not order or order["email"] != email.strip().lower():
            raise HTTPException(404, "no order matches that UUID + email combination")
        if order["status"] != "done" or not order["report_path"]:
            raise HTTPException(409, "report not ready yet")
        path = Path(order["report_path"])
        if not path.exists():
            raise HTTPException(410, "report file expired — contact support")
        return FileResponse(path, media_type="application/pdf",
                            filename=f"LodgeOSINT_report_{uuid[:8]}.pdf")
    finally:
        db.close()


@app.post("/api/waitlist")
async def waitlist(request: Request):
    form = await request.form()
    email = str(form.get("email", "")).strip().lower()
    if not worker.EMAIL_RE.match(email):
        raise HTTPException(422, "invalid email")
    db = _db()
    try:
        db.add_waitlist(email)
    finally:
        db.close()
    return JSONResponse({"ok": True}, status_code=200)
