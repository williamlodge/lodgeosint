"""HTTP routes for the automated domain record report (see domain_report.py).

    GET  /api/domain/config                     price, mode and whether orders are open
    POST /api/domain/orders                     create an order -> ref, access key, checkout URL
    POST /api/domain/orders/{ref}/checkout      new checkout for an unpaid order (after a cancel)
    GET  /api/domain/orders/{ref}               authenticated: order state + the saved result (Bearer key)
    GET  /api/domain/orders/{ref}/report.pdf    authenticated PDF rendered from the same saved result
    POST /api/domain/orders/{ref}/retry         authenticated: re-run a paid order that is retrying (no charge)
    POST /api/domain/stripe-webhook             signed payment notifications (duplicates ignored)
    GET  /api/domain/sim/{session}              STAGING ONLY payment simulator (mode=simulator)
    GET  /ops/domain/{ref}                      operator view (same login as /ops)
"""
import json
import threading
import time
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse
from pydantic import BaseModel, Field

from . import domain_report as dr

router = APIRouter()
NOSTORE = {"Cache-Control": "no-store", "X-Robots-Tag": "noindex, nofollow"}
_hits: dict[str, list[float]] = {}


def _limited(ip, cap=6, window=600):
    t = time.time()
    h = [x for x in _hits.get(ip, []) if t - x < window]
    _hits[ip] = h
    if len(h) >= cap:
        return True
    h.append(t)
    return False


def _kick():
    """Build paid reports right away instead of waiting for the timer."""
    threading.Thread(target=dr.process_queue, daemon=True).start()


def _auth(request: Request, ref: str):
    key = ""
    a = request.headers.get("authorization", "")
    if a.lower().startswith("bearer "):
        key = a[7:].strip()
    o = dr.verify_access(ref, key)
    if not o:
        raise HTTPException(404, "No report matches that reference and key.")
    return o


class OrderIn(BaseModel):
    domain: str = Field(default="", max_length=300)
    email: str = Field(default="", max_length=254)
    tos_accepted: bool = False
    client_ref: str = Field(default="", max_length=64)
    website: str = Field(default="", max_length=200)   # honeypot


@router.get("/api/domain/config")
def domain_config():
    s = dr.settings()
    try:
        dr.check_payment_config(s)
        open_ = True
    except dr.PaymentConfigError:
        open_ = False
    paused = bool(open_ and dr.paused_until())
    return JSONResponse({"open": open_ and not paused, "paused": paused, "mode": s["mode"], "price_cents": s["price_cents"],
                         "price_approved": s["price_approved"], "staging": s["staging"]}, headers=NOSTORE)


@router.post("/api/domain/orders")
def create(body: OrderIn, request: Request):
    if body.website.strip():
        raise HTTPException(422, {"field": "form", "message": "Could not create the order."})
    if _limited(request.client.host if request.client else "?"):
        raise HTTPException(429, {"field": "form", "message": "Too many orders from this connection. Try again in a few minutes."})
    try:
        order, key = dr.create_order(body.domain, body.email, body.client_ref, body.tos_accepted)
        if key is None:     # the same form was submitted twice: the browser already holds the key
            return JSONResponse({"ref": order["ref"], "duplicate": True}, headers=NOSTORE)
        co = dr.start_checkout(order)
    except dr.OrderError as e:
        raise HTTPException(e.code, {"field": e.field, "message": e.message})
    except dr.PaymentConfigError as e:
        raise HTTPException(503, {"field": "form", "message": str(e)})
    except Exception as e:  # noqa: BLE001
        print(f"[domain] checkout start failed: {type(e).__name__}: {e}")
        raise HTTPException(502, {"field": "form", "message": "Payment could not be started. Nothing was charged; please try again."})
    return JSONResponse({"ref": order["ref"], "key": key, "domain": order["domain"], "price_cents": order["price_cents"],
                         "checkout_url": co.get("checkout_url")}, headers=NOSTORE)


@router.post("/api/domain/orders/{ref}/checkout")
def recheckout(ref: str, request: Request):
    o = _auth(request, ref)
    try:
        co = dr.start_checkout(o)
    except dr.OrderError as e:
        raise HTTPException(e.code, {"field": e.field, "message": e.message})
    except dr.PaymentConfigError as e:
        raise HTTPException(503, {"field": "form", "message": str(e)})
    return JSONResponse(co, headers=NOSTORE)


@router.get("/api/domain/orders/{ref}")
def view(ref: str, request: Request):
    return JSONResponse(dr.public_view(_auth(request, ref)), headers=NOSTORE)


@router.get("/api/domain/orders/{ref}/report.pdf")
def pdf(ref: str, request: Request):
    o = _auth(request, ref)
    r = dr.current_result(o)
    if not r or not r["pdf_path"] or not Path(r["pdf_path"]).exists():
        raise HTTPException(409, "The report is not ready yet.")
    return FileResponse(r["pdf_path"], media_type="application/pdf", headers=NOSTORE,
                        filename=f"LodgeOSINT-domain-report-{ref}-v{r['version']}.pdf")


@router.post("/api/domain/orders/{ref}/retry")
def retry(ref: str, request: Request):
    _auth(request, ref)
    out = dr.customer_retry(ref)
    if out == "queued":
        _kick()
    return JSONResponse({"result": out}, headers=NOSTORE)


@router.post("/api/domain/stripe-webhook")
async def webhook(request: Request):
    payload = await request.body()
    try:
        outcome = dr.handle_event(payload, request.headers.get("stripe-signature", ""))
    except Exception:  # noqa: BLE001
        raise HTTPException(400, "signature verification failed")
    if outcome == "paid":
        _kick()
    print(f"[domain] webhook: {outcome}")
    return {"ok": True, "outcome": outcome}


# ---------------------------------------------------------- staging simulator ----

def _sim_order(session):
    s = dr.settings()
    if s["mode"] != "simulator" or not session.startswith("simcs_"):
        raise HTTPException(404)
    c = dr.conn()
    try:
        r = c.execute("SELECT * FROM domain_orders WHERE checkout_session=?", (session,)).fetchone()
    finally:
        c.close()
    if not r:
        raise HTTPException(404, "This simulated checkout has expired. Go back and try again.")
    return dict(r), s


@router.get("/api/domain/sim/{session}", response_class=HTMLResponse)
def sim_page(session: str):
    o, s = _sim_order(session)
    price = f"${o['price_cents'] / 100:.2f}"
    return HTMLResponse(f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex"><title>Staging payment simulator</title>
<style>body{{font-family:system-ui,sans-serif;background:#f2f5f0;color:#111;margin:0;padding:24px;line-height:1.5}}
.box{{max-width:440px;margin:0 auto;background:#fff;border:1px solid #d8dcd5;border-radius:10px;padding:22px}}
.warn{{background:#ffe9a8;border:1px solid #c9a227;padding:10px 12px;border-radius:6px;font-weight:600}}
button{{width:100%;min-height:52px;font-size:17px;margin-top:12px;border-radius:6px;border:1px solid #111;cursor:pointer}}
.pay{{background:#111;color:#fff}}.cancel{{background:#fff}}</style></head><body><div class="box">
<p class="warn">STAGING PAYMENT SIMULATOR. No card is taken and no money moves. In test or live mode this page is Stripe Checkout.</p>
<h1 style="font-size:22px">Lodge OSINT Domain Record Report</h1>
<p>Domain: <strong>{dr._e(o['domain'])}</strong><br>Order: {dr._e(o['ref'])}<br>Amount: <strong>{price}</strong> (simulated: no money moves)</p>
<form method="post" action="/api/domain/sim/{dr._e(session)}"><button class="pay" name="action" value="pay">Pay {price} (simulated)</button>
<button class="cancel" name="action" value="cancel">Cancel and go back</button></form></div></body></html>""", headers=NOSTORE)


@router.post("/api/domain/sim/{session}")
async def sim_submit(session: str, request: Request):
    from .billing import _form
    o, s = _sim_order(session)
    form = await _form(request)
    view = f"{s['public_url']}/domain-report/view.html?r={o['ref']}"
    if form.get("action") != "pay":
        dr.cancel_checkout(o["ref"])
        return RedirectResponse(f"{view}&canceled=1", status_code=303)
    ev = {"id": f"evt_sim_{session[6:]}", "type": "checkout.session.completed",
          "data": {"object": {"id": session, "object": "checkout.session", "payment_status": "paid",
                              "client_reference_id": o["ref"], "amount_total": o["price_cents"],
                              "metadata": {"product": "domain_report", "order_ref": o["ref"]}}}}
    payload = json.dumps(ev).encode()
    # Same verification path as a real Stripe notification.
    outcome = dr.handle_event(payload, dr.sign_payload(payload, s["webhook_secret"]))
    if outcome == "paid":
        _kick()
    return RedirectResponse(f"{view}&paid=1", status_code=303)


# ------------------------------------------------------------------ operator ----

@router.get("/ops/domain/{ref}", response_class=HTMLResponse)
def ops_domain(ref: str, request: Request):
    from .billing import _page, _require
    _require(request)
    c = dr.conn()
    try:
        o = dr._row(c, ref)
        if not o:
            raise HTTPException(404)
        versions = [dict(r) for r in c.execute("SELECT id, version, retrieved_at, sha256, partial FROM domain_results WHERE order_id=? ORDER BY version", (o["id"],))]
    finally:
        c.close()
    v = dr.public_view(o)
    vers = "".join(f"<li>v{x['version']} · {dr._e(x['retrieved_at'])} · sha256 {dr._e(x['sha256'][:16])}… {'· partial' if x['partial'] else ''}</li>" for x in versions)
    alert = f'<div class="warn">{dr._e(o["alert"])}</div>' if o.get("alert") else ""
    body = f"""<h1>{dr._e(ref)} · {dr._e(o['domain'])}</h1>{alert}
<div class="card"><p>Status <strong>{dr._e(o['status'])}</strong> · payment {dr._e(o['payment_status'])} ({dr._e(o['pay_mode'])}) ·
attempts {o['attempts']} · customer {dr._e(o['email'])}</p><p class="meta">{dr._e(o.get('last_error') or '')}</p>
<p>Result versions:</p><ul>{vers or '<li>none yet</li>'}</ul></div>
<link rel="stylesheet" href="{dr._e(dr.settings()['public_url'])}/assets/lodge.css">{v.get('report_html') or ''}"""
    return _page(ref, body)
