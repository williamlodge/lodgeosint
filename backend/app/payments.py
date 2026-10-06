"""Stripe payments — hosted Checkout + signed webhook (Phase 1 card rail).

Customer flow:  order.html -> POST /api/order (payment_method=stripe)
                -> Stripe-hosted Checkout page (card data never touches us)
                -> Stripe webhook checkout.session.completed
                -> order flips to paid -> worker picks it up next tick.

Idempotency:    mark_paid_stripe() only flips orders still in 'pending' /
                'manual_review'; a replayed webhook is a no-op. The stripe
                session id is stored on the order for refund reconciliation.

Keys live in backend/.env (LODL_STRIPE_SECRET / LODL_STRIPE_WEBHOOK) — never
in git, never in chat.
"""
import hmac
import hashlib
import time

from . import config


def stripe_available() -> bool:
    try:
        import stripe  # noqa: F401
    except ImportError:
        return False
    return bool(config.STRIPE_SECRET_KEY and config.STRIPE_WEBHOOK_SECRET)


def create_checkout_session(order_uuid: str, tier: str, email: str) -> str:
    """Returns the hosted Checkout URL the customer is redirected to."""
    import stripe

    stripe.api_key = config.STRIPE_SECRET_KEY
    price = config.PRICES[tier]
    product = "LodgeOSINT Username Report" if tier == "basic" else "LodgeOSINT Full Dossier"

    session = stripe.checkout.Session.create(
        mode="payment",
        customer_email=email,
        line_items=[{
            "price_data": {
                "currency": "usd",
                "unit_amount": int(round(price * 100)),
                "product_data": {"name": product},
            },
            "quantity": 1,
        }],
        metadata={"order_uuid": order_uuid, "tier": tier},
        success_url=f"{config.PUBLIC_BASE_URL}/status.html?o={order_uuid}&paid=1",
        cancel_url=f"{config.PUBLIC_BASE_URL}/order.html",
        expires_at=int(time.time()) + 3600,   # checkout hour expires -> session.expired webhook
    )
    return session.url


def _sign(payload: bytes, secret: str, timestamp: int) -> str:
    """Test helper parity — Stripe signs 'timestamp.payload' with HMAC-SHA256."""
    sig = hmac.new(secret.encode(), f"{timestamp}.".encode() + payload,
                   hashlib.sha256).hexdigest()
    return f"t={timestamp},v1={sig}"


def verify_webhook(payload: bytes, sig_header: str):
    """Construct the event or raise. Returns stripe.Event."""
    import stripe
    return stripe.Webhook.construct_event(payload, sig_header,
                                          config.STRIPE_WEBHOOK_SECRET)


def handle_event(event, db) -> str:
    """Dispatch a verified event. Returns a short log line."""
    if hasattr(event, "to_dict"):               # stripe.Event -> plain dict
        event = event.to_dict()
    etype = event.get("type", "")
    obj = event.get("data", {}).get("object", {})

    if etype == "checkout.session.completed":
        if obj.get("payment_status") != "paid":
            return f"session {obj.get('id')} completed but payment_status=" \
                   f"{obj.get('payment_status')} — ignored"
        ouuid = (obj.get("metadata") or {}).get("order_uuid", "")
        if not ouuid:
            return "checkout.session.completed without order_uuid metadata — ignored"
        flipped = db.mark_paid_stripe(ouuid, obj.get("id", ""))
        if flipped:
            try:
                from .notify import send_received_notice
                send_received_notice(dict(db.get_order(ouuid)))
            except Exception:
                pass
            return f"order {ouuid} marked paid (stripe session {obj.get('id')})"
        return f"order {ouuid} already paid — webhook replay ignored"

    if etype == "checkout.session.expired":
        ouuid = (obj.get("metadata") or {}).get("order_uuid", "")
        if ouuid:
            db.note_order(ouuid, "stripe checkout expired before payment — "
                                "customer can re-order")
            return f"order {ouuid} checkout expired"
        return "session.expired without order_uuid — ignored"

    return f"event {etype} ignored"
