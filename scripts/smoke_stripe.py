"""Stripe integration smoke test — 16 checks, no real Stripe calls.

Run from the backend directory on any machine with the deps installed:
    python3 /path/to/scripts/smoke_stripe.py

Fakes the Checkout API with a stub, signs webhook payloads locally with the
same HMAC scheme Stripe uses, and drives the real FastAPI app end-to-end:
order -> webhook -> paid, replay no-op, bad signature rejected, expired
session noted, crypto flow intact, legacy DB migration.
"""
import json, os, sys, time
os.environ.update({
    "LODL_DB": "/tmp/lodl_test/lodgeosint.db",
    "LODL_REPORTS": "/tmp/lodl_test/reports",
    "LODL_PUBLIC_URL": "https://lodgeosint.com",
    "LODL_STRIPE_SECRET": "sk_test_4eC39HqLyjWDarjtT1zdp7dc",
    "LODL_STRIPE_WEBHOOK": "whsec_testsecret_1234567890",
    "LODL_BTC": "bc1qtestaddress",
    "LODL_ADMIN_TOKEN": "admintoken123",
})
if os.path.exists("/tmp/lodl_test/lodgeosint.db"):
    os.remove("/tmp/lodl_test/lodgeosint.db")

BACKEND = os.environ.get("LODL_BACKEND", "/home/admin/projects/lodgeosint-report/backend")
sys.path.insert(0, BACKEND)

from unittest.mock import patch
from fastapi.testclient import TestClient
from app import main, payments, db as dbmod

client = TestClient(main.app)
passed, failed = [], []
def check(name, cond, extra=""):
    (passed if cond else failed).append(name)
    print(("PASS " if cond else "FAIL ") + name + (f"  [{extra}]" if extra and not cond else ""))

# --- 1. stripe order creates checkout session ---
class FakeSession:
    url = "https://checkout.stripe.com/pay/cs_test_123#fake"
with patch("stripe.checkout.Session.create", return_value=FakeSession()):
    r = client.post("/api/order", json={
        "target_type": "username", "target_value": "johnsmith88",
        "email": "buyer@example.com", "tier": "basic",
        "payment_method": "stripe", "tos_accepted": True})
check("stripe order 200", r.status_code == 200, r.text)
d = r.json()
check("checkout_url returned", d.get("payment", {}).get("checkout_url", "").startswith("https://checkout.stripe.com"), d)
ouuid = d["order_uuid"]

db = dbmod.DB()
order = db.get_order(ouuid)
check("order pending in db", order["payment_status"] == "pending")

# --- 2. signed webhook flips order to paid ---
payload = json.dumps({
    "id": "evt_1", "type": "checkout.session.completed",
    "data": {"object": {"id": "cs_test_123", "payment_status": "paid",
                        "metadata": {"order_uuid": ouuid, "tier": "basic"}}},
}).encode()
sig = payments._sign(payload, os.environ["LODL_STRIPE_WEBHOOK"], int(time.time()))
r = client.post("/api/stripe-webhook", content=payload,
                headers={"stripe-signature": sig})
check("webhook 200", r.status_code == 200, r.text)
order = db.get_order(ouuid)
check("order paid via webhook", order["payment_status"] == "paid", dict(order))
check("stripe_session_id stored", order["stripe_session_id"] == "cs_test_123")
paid_at = order["paid_at"]

# --- 3. replayed webhook is a no-op ---
r = client.post("/api/stripe-webhook", content=payload,
                headers={"stripe-signature": sig})
check("webhook replay 200", r.status_code == 200, r.text)
order = db.get_order(ouuid)
check("replay did not touch order", order["paid_at"] == paid_at)

# --- 4. bad signature rejected ---
r = client.post("/api/stripe-webhook", content=payload,
                headers={"stripe-signature": "t=1,v1=bad"})
check("bad signature 400", r.status_code == 400, str(r.status_code))

# --- 5. session.expired notes the order ---
ouuid2 = db.create_order("username", "janedoe22", "b2@example.com", "full", 19.0, "stripe", True)
payload2 = json.dumps({
    "id": "evt_2", "type": "checkout.session.expired",
    "data": {"object": {"id": "cs_test_456", "metadata": {"order_uuid": ouuid2}}},
}).encode()
sig2 = payments._sign(payload2, os.environ["LODL_STRIPE_WEBHOOK"], int(time.time()))
r = client.post("/api/stripe-webhook", content=payload2, headers={"stripe-signature": sig2})
check("expired webhook 200", r.status_code == 200, r.text)
check("expired noted, still pending", db.get_order(ouuid2)["note"] and db.get_order(ouuid2)["payment_status"] == "pending")

# --- 6. crypto flow intact ---
r = client.post("/api/order", json={
    "target_type": "username", "target_value": "bobby tables",
    "email": "c@example.com", "tier": "basic",
    "payment_method": "btc", "tos_accepted": True})
check("bad handle 422", r.status_code == 422, r.text)
r = client.post("/api/order", json={
    "target_type": "username", "target_value": "bobbytables",
    "email": "c@example.com", "tier": "basic",
    "payment_method": "btc", "tos_accepted": True})
check("crypto order 200 + address", r.status_code == 200 and r.json()["payment"]["address"] == "bc1qtestaddress", r.text)

# --- 7. admin manual confirm still works ---
ouuid3 = r.json()["order_uuid"]
r = client.post("/api/payment-notify", json={"order_uuid": ouuid3, "token": "admintoken123", "method": "btc"})
check("payment-notify 200", r.status_code == 200, r.text)
check("manual confirm paid", db.get_order(ouuid3)["payment_status"] == "paid")

# --- 8. migration: open a pre-stripe database ---
import sqlite3
old = "/tmp/lodl_test/old.db"
if os.path.exists(old): os.remove(old)
c = sqlite3.connect(old)
c.execute("""CREATE TABLE orders (id INTEGER PRIMARY KEY AUTOINCREMENT,
 order_uuid TEXT UNIQUE NOT NULL, target_type TEXT NOT NULL, target_value TEXT NOT NULL,
 email TEXT NOT NULL, tier TEXT NOT NULL, price_usd REAL NOT NULL,
 payment_status TEXT NOT NULL DEFAULT 'pending', payment_method TEXT,
 status TEXT NOT NULL DEFAULT 'queued', tos_accepted INTEGER NOT NULL DEFAULT 0,
 created_at TEXT NOT NULL, paid_at TEXT, completed_at TEXT, report_path TEXT, note TEXT)""")
c.execute("INSERT INTO orders (order_uuid,target_type,target_value,email,tier,price_usd,created_at)"
          " VALUES ('legacy-1','username','olduser','o@example.com','basic',9.0,'2026-10-01')")
c.commit(); c.close()
db2 = dbmod.DB(path=old)
row = db2.conn.execute("SELECT stripe_session_id FROM orders WHERE order_uuid='legacy-1'").fetchone()
check("legacy db migrated", row is not None and row[0] is None)
db2.close()

db.close()
print(f"\n==== {len(passed)} passed, {len(failed)} failed ====")
sys.exit(1 if failed else 0)
