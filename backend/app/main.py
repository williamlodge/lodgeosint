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
import json
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse, Response
from pydantic import BaseModel, Field

from . import config, worker
from .db import DB

app = FastAPI(title="LodgeOSINT API", docs_url=None, redoc_url=None)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[config.PUBLIC_BASE_URL, "http://localhost", "http://127.0.0.1"],
    allow_methods=["POST", "GET"],
    allow_headers=["*"],
)


@app.middleware("http")
async def private_response_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Robots-Tag"] = "noindex, nofollow, noarchive"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; script-src 'self'; style-src 'self'; "
        "img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
    )
    if request.url.path.startswith(("/api/case", "/case", "/api/status", "/api/download")):
        response.headers["Cache-Control"] = "private, no-store, max-age=0"
        response.headers["Pragma"] = "no-cache"
    return response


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


@app.post("/api/order")
def create_order(body: OrderIn, request: Request):
    # Sales pause switch: while this file exists, no new orders are taken.
    if (config.DATA_DIR / "SALES_PAUSED").exists():
        raise HTTPException(503, "Orders are paused right now. Please check back soon, or email support@lodgeosint.com.")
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
    # One $9 report (2026-11-13): username and email searches are both the basic tier.
    # An email search runs the same Standard scan on the part before the @.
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
        if order["status"] in ("done", "completed", "partial"):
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
        if order["status"] not in ("done", "completed", "partial") or not order["report_path"]:
            raise HTTPException(409, "report not ready yet")
        path = Path(order["report_path"])
        if not path.exists():
            raise HTTPException(410, "report file expired — contact support")
        return FileResponse(path, media_type="application/pdf",
                            filename=f"LodgeOSINT_report_{uuid[:8]}.pdf")
    finally:
        db.close()


def _session_order(request: Request, db: DB):
    order = db.order_for_session(request.cookies.get("lodl_case", ""))
    if not order:
        raise HTTPException(401, "case access is expired, revoked, or missing")
    return order


def _case_version(db: DB, order, report_id: str = None):
    row = db.get_report_version(report_id, order["id"]) if report_id else db.latest_report_version(order["id"])
    if not row:
        raise HTTPException(404, "report version not found")
    return row


@app.get("/case")
def case_file_page():
    path = Path(__file__).parent / "static" / "case.html"
    return FileResponse(path, media_type="text/html")


@app.get("/case.css")
def case_file_css():
    return FileResponse(Path(__file__).parent / "static" / "case.css", media_type="text/css")


@app.get("/case.js")
def case_file_js():
    return FileResponse(Path(__file__).parent / "static" / "case.js", media_type="application/javascript")


@app.get("/api/case/access")
def exchange_case_access(order: str, token: str, request: Request):
    ip = request.client.host if request.client else "unknown"
    if _limited("case:" + ip, cap=30):
        raise HTTPException(429, "too many access attempts")
    db = _db()
    try:
        session, result = db.exchange_access_token(order.strip(), token.strip())
        if result == "expired":
            raise HTTPException(410, "case access has expired or been revoked")
        if result != "ok":
            raise HTTPException(404, "case access is not available")
        response = RedirectResponse("/case", status_code=303)
        response.set_cookie("lodl_case", session, max_age=12 * 3600,
                            secure=True, httponly=True, samesite="none", path="/")
        return response
    finally:
        db.close()


@app.post("/api/case/logout")
def logout_case(request: Request):
    db = _db()
    try:
        db.revoke_session(request.cookies.get("lodl_case", ""))
        response = JSONResponse({"ok": True})
        response.delete_cookie("lodl_case", path="/", secure=True, httponly=True, samesite="none")
        return response
    finally:
        db.close()


@app.get("/api/case")
def current_case(request: Request):
    db = _db()
    try:
        order = _session_order(request, db)
        row = _case_version(db, order)
        return JSONResponse(json.loads(row["report_json"]))
    finally:
        db.close()


@app.get("/api/case/history")
def case_history(request: Request):
    db = _db()
    try:
        order = _session_order(request, db)
        return {"versions": [dict(row) for row in db.report_history(order["id"])]}
    finally:
        db.close()


@app.get("/api/case/versions/{report_id}")
def historical_case(report_id: str, request: Request):
    db = _db()
    try:
        order = _session_order(request, db)
        row = _case_version(db, order, report_id)
        return JSONResponse(json.loads(row["report_json"]))
    finally:
        db.close()


@app.get("/api/case/compare/{report_id}")
def compare_case(report_id: str, request: Request):
    from .casefile import compare_reports
    db = _db()
    try:
        order = _session_order(request, db)
        current = _case_version(db, order)
        previous = _case_version(db, order, report_id)
        return compare_reports(json.loads(previous["report_json"]), json.loads(current["report_json"]))
    finally:
        db.close()


@app.get("/api/case/export.json")
def case_json(request: Request, version: str = None):
    db = _db()
    try:
        order = _session_order(request, db)
        row = _case_version(db, order, version)
        report = json.loads(row["report_json"])
        return JSONResponse(report, headers={
            "Content-Disposition": f'attachment; filename="LodgeOSINT_{report["case"]["reference"]}_v{row["version"]}.json"'})
    finally:
        db.close()


@app.get("/api/case/export.csv")
def case_csv(request: Request, version: str = None):
    from .exports import report_csv
    db = _db()
    try:
        order = _session_order(request, db)
        row = _case_version(db, order, version)
        report = json.loads(row["report_json"])
        return Response(report_csv(report), media_type="text/csv; charset=utf-8", headers={
            "Content-Disposition": f'attachment; filename="LodgeOSINT_{report["case"]["reference"]}_v{row["version"]}.csv"'})
    finally:
        db.close()


@app.get("/api/case/export.pdf")
def case_pdf(request: Request, version: str = None):
    db = _db()
    try:
        order = _session_order(request, db)
        row = _case_version(db, order, version)
        report = json.loads(row["report_json"])
        path = (config.REPORTS_DIR / f"report_{row['id']}.pdf").resolve()
        if config.REPORTS_DIR.resolve() not in path.parents:
            raise HTTPException(400, "invalid report artifact")
        if not path.is_file():
            raise HTTPException(410, "report PDF has expired or is not available")
        return FileResponse(path, media_type="application/pdf",
                            filename=f"LodgeOSINT_{report['case']['reference']}_v{row['version']}.pdf")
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
