"""Billing flow tests against a fake Stripe that honors idempotency keys like the real API.

Run:  cd backend && LODL_DB=/tmp/x.db /home/admin/projects/venv-uscan/bin/python -m pytest -q tests/test_billing.py
(or plain python: python tests/test_billing.py)
"""
import os
import sys
import tempfile
import threading
from datetime import date
from pathlib import Path

os.environ.setdefault("LODL_DB", str(Path(tempfile.mkdtemp()) / "t.db"))
os.environ["LODL_BILLING_MODE"] = "test"
os.environ["LODL_BILLING_TEST_SECRET"] = "sk_test_fake"
os.environ["LODL_BILLING_TEST_ACCOUNT"] = "acct_EXPECTED"
os.environ["LODL_BILLING_TEST_WEBHOOK"] = "whsec_fake"
os.environ["LODL_OPS_PASSWORD"] = "pw-for-tests"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import billing, inquiries  # noqa: E402


class StripeErr(Exception):
    def __init__(self, msg, http_status=None):
        super().__init__(msg)
        self.http_status = http_status


class FakeStripe:
    """Idempotent like Stripe: the same key returns the first result; errors are replayed too."""

    def __init__(self, account="acct_EXPECTED", key="sk_test_fake"):
        self.cfg = dict(mode="test", key=key, account=account, webhook="whsec_fake")
        self.customers, self.invoices, self.items, self.sends = {}, {}, [], []
        self.keys = {}
        self.fail_send = 0          # number of upcoming send calls that fail
        self.fail_send_kind = "network"
        self.lock = threading.Lock()
        import secrets
        self.tag = secrets.token_hex(3)

    def _idem(self, key, fn):
        with self.lock:
            if key in self.keys:
                r = self.keys[key]
                if isinstance(r, Exception):
                    raise r
                return r
            try:
                r = fn()
            except StripeErr as e:
                if e.http_status:      # Stripe stores 4xx results under the key
                    self.keys[key] = e
                raise
            self.keys[key] = r
            return r

    def verify(self):
        if not self.cfg["key"].startswith(("sk_test_", "rk_test_")):
            raise billing.BillingConfigError("The configured key is not a test-mode key.")
        if self.cfg["account"] != "acct_EXPECTED":
            raise billing.BillingConfigError("The Stripe key belongs to a different account than LODL_BILLING_*_ACCOUNT.")

    def find_customers(self, email):
        return [dict(id=k, name=v["name"], email=v["email"], created=0) for k, v in self.customers.items() if v["email"] == email]

    def create_customer(self, email, name, ref, idem):
        def f():
            cid = f"cus_{self.tag}{len(self.customers) + 1}"
            self.customers[cid] = dict(email=email, name=name)
            return cid
        return self._idem(idem, f)

    def create_invoice(self, customer, due_ts, meta, idem):
        def f():
            iid = f"in_{self.tag}{len(self.invoices) + 1}"
            self.invoices[iid] = dict(id=iid, customer=customer, due=due_ts, status="draft", meta=meta,
                                      hosted_invoice_url=None, number=None, items=[])
            return iid
        return self._idem(idem, f)

    def add_item(self, customer, invoice, amount_cents, description, idem):
        def f():
            self.invoices[invoice]["items"].append((amount_cents, description))
            return True
        return self._idem(idem, f)

    def get_invoice(self, invoice):
        return dict(self.invoices[invoice])

    def finalize(self, invoice, idem):
        def f():
            inv = self.invoices[invoice]
            inv.update(status="open", hosted_invoice_url=f"https://invoice.stripe.com/i/test_{invoice}", number="TEST-0001")
            return dict(inv)
        return self._idem(idem, f)

    def send(self, invoice, idem):
        def f():
            if self.fail_send:
                self.fail_send -= 1
                raise StripeErr("send failed", 400 if self.fail_send_kind == "definitive" else None)
            self.sends.append(invoice)
            return dict(self.invoices[invoice])
        return self._idem(idem, f)


def new_inquiry(email="client@example.com"):
    c = inquiries._conn()
    ref = inquiries._new_ref()
    c.execute("INSERT INTO inquiries (ref, client_ref, created_at, email, service, question) VALUES (?,?,?,?,?,?)",
              (ref, ref + "x", inquiries._now(), email, "storefront-connections", "Two sites: same operator?"))
    c.commit()
    c.close()
    return ref


def new_billing(ref, cents=29500, due="2026-12-28", approved=True):
    c = billing._conn()
    cur = c.execute("INSERT INTO billing (inquiry_ref, quote_rev, idem, mode, recipient_email, recipient_name, description,"
                    " amount_cents, due_date, created_at, updated_at, approved_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                    (ref, 1, f"lo-{ref}-r1-test", "test", "client@example.com", "Pat Example",
                     "Two-website public-source assessment", cents, due, billing._now(), billing._now(),
                     billing._now() if approved else None))
    c.commit()
    bid = cur.lastrowid
    c.close()
    return bid


# ---------------------------------------------------------------- tests ----

def test_due_date_skips_weekend_and_holidays():
    assert billing.add_business_days(date(2026, 12, 15), 5) == date(2026, 12, 22)     # Tue -> next Tue
    assert billing.add_business_days(date(2026, 12, 18), 5) == date(2026, 12, 28)     # Fri: skips weekend + Dec 25
    assert billing.add_business_days(date(2026, 12, 24), 5) == date(2027, 1, 4)       # skips Dec 25, Jan 1 and weekends
    assert date(2026, 7, 3) in billing.federal_holidays(2026)                          # July 4 on Sat -> Fri
    assert date(2027, 12, 31) in billing.federal_holidays(2027)                       # Jan 1 2028 is Sat -> Dec 31
    assert date(2026, 11, 26) in billing.federal_holidays(2026)                       # Thanksgiving


def test_free_inquiry_creates_no_invoice_until_approved():
    api = FakeStripe()
    ref = new_inquiry()
    c = billing._conn()
    assert c.execute("SELECT COUNT(*) FROM billing WHERE inquiry_ref=?", (ref,)).fetchone()[0] == 0
    c.close()
    bid = new_billing(ref, approved=False)
    b, res = billing.run_send(bid, api)
    assert res == "error" and "approval" in b["last_error"] and not b["invoice_id"]
    assert not api.customers and not api.invoices and not api.sends
    c = billing._conn()
    billing._upd(c, bid, approved_at=billing._now(), last_error=None)
    c.close()
    b, res = billing.run_send(bid, api)
    assert res == "sent" and len(api.invoices) == 1
    b["stripe_status"]                      # sent and open, not ready to start yet
    assert billing.billing_state(b) == "open"
    c = billing._conn()
    billing._upd(c, bid, stripe_status="paid", paid_at=billing._now())
    assert billing.billing_state(billing._row(c, bid)) == "paid · ready to start"
    c.close()


def test_double_submit_one_customer_one_invoice():
    api = FakeStripe()
    ref = new_inquiry()
    bid = new_billing(ref)
    results = []
    ts = [threading.Thread(target=lambda: results.append(billing.run_send(bid, api)[1])) for _ in range(5)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    results.append(billing.run_send(bid, api)[1])       # a later tap after completion
    assert len(api.customers) == 1, api.customers
    assert len(api.invoices) == 1, api.invoices
    inv1 = next(iter(api.invoices))
    assert api.invoices[inv1]["items"] == [(29500, "Two-website public-source assessment")]
    assert len(api.sends) == 1, api.sends
    assert "sent" in results and results[-1] == "already_sent"
    c = billing._conn()
    b = billing._row(c, bid)
    assert b["hosted_url"].endswith("test_" + inv1) and b["stripe_status"] == "open" and b["sent_at"]
    assert c.execute("SELECT stripe_customer_id FROM inquiries WHERE ref=?", (ref,)).fetchone()[0] == next(iter(api.customers))
    c.close()


def test_send_failure_then_retry_reuses_invoice():
    for kind in ("network", "definitive"):
        api = FakeStripe()
        bid = new_billing(new_inquiry())
        api.fail_send, api.fail_send_kind = 1, kind
        b, res = billing.run_send(bid, api)
        assert res == "error" and b["finalized"] == 1 and not b["sent_at"] and b["last_error"]
        b, res = billing.run_send(bid, api)                    # operator presses Retry send
        assert res == "sent", (kind, b["last_error"])
        assert len(api.invoices) == 1 and api.sends == list(api.invoices), (kind, api.invoices, api.sends)


def test_existing_customer_reused():
    api = FakeStripe()
    api.customers["cus_OLD"] = dict(email="client@example.com", name="Pat")
    ref = new_inquiry()
    bid = new_billing(ref)
    c = billing._conn()
    billing._upd(c, bid, use_customer="cus_OLD")
    c.close()
    b, res = billing.run_send(bid, api)
    assert res == "sent" and b["customer_id"] == "cus_OLD" and len(api.customers) == 1


def test_wrong_account_or_live_key_blocks_everything():
    for api in (FakeStripe(account="acct_OTHER"), FakeStripe(key="sk_live_x")):
        bid = new_billing(new_inquiry())
        b, res = billing.run_send(bid, api)
        assert res == "error" and not api.customers and not api.invoices, b["last_error"]


def test_webhook_dedupe_and_out_of_order():
    api = FakeStripe()
    bid = new_billing(new_inquiry())
    billing.run_send(bid, api)
    inv1 = next(iter(api.invoices))
    api.invoices[inv1]["status"] = "paid"
    api.invoices[inv1]["status_transitions"] = {"paid_at": 1797400000}
    c = billing._conn()
    billing._apply_invoice(c, api.get_invoice(inv1))       # invoice.paid arrives
    # a stale invoice.finalized arrives late: handler re-reads Stripe, which still says paid
    billing._apply_invoice(c, api.get_invoice(inv1))
    b = billing._row(c, bid)
    c.close()
    assert b["stripe_status"] == "paid" and b["paid_at"] and billing.billing_state(b) == "paid · ready to start"


def test_ops_pages_require_login_and_csrf():
    from fastapi.testclient import TestClient
    from app.main import app
    billing.stripe_api = lambda: FakeStripe()
    cl = TestClient(app, base_url="https://api.lodgeosint.com")
    r = cl.get("/ops")
    assert "Operator sign-in" in r.text and r.headers["x-robots-tag"].startswith("noindex")
    ref = new_inquiry()
    assert cl.get(f"/ops/i/{ref}", follow_redirects=False).status_code == 303
    assert cl.post("/ops/login", data={"password": "nope"}).status_code == 401
    r = cl.post("/ops/login", data={"password": "pw-for-tests"}, follow_redirects=False)
    assert r.status_code == 303
    page = cl.get(f"/ops/i/{ref}").text
    assert "Public-source research assessment" in page
    tok = page.split('name="t" value="')[1].split('"')[0]
    assert cl.post(f"/ops/i/{ref}/review", data={"t": "bad", "rev": 1, "email": "a@b.co", "description": "x",
                                                 "amount": "295", "due": "2027-01-05"}).status_code == 403
    quote = {"t": tok, "rev": 1, "email": "client@example.com", "name": "Pat Example",
             "description": "Two-website public-source assessment", "amount": "295.00", "due": "2027-01-05"}
    r = cl.post(f"/ops/i/{ref}/review", data=quote)                       # no approval recorded yet
    assert r.status_code == 422 and "approval" in r.text
    r = cl.post(f"/ops/i/{ref}/review", data=quote | {"approved": "yes", "approval_note": "Email reply"})
    assert "Client approval" in r.text and "Email reply" in r.text
    assert "$295.00 USD" in r.text and "Create a new customer" in r.text, r.text[:500]
    bid = int(r.text.split('action="/ops/b/')[1].split("/")[0])
    r = cl.post(f"/ops/b/{bid}/send", data={"t": tok, "use_customer": ""})
    assert "Invoice sent by Stripe" in r.text and "Copy payment link" in r.text and "Copy email reply" in r.text
    assert "Hi Pat, I sent your Stripe invoice for $295.00" in r.text


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
