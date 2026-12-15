"""Release checks for the automated domain report and site-wide help (staging release 2026-12-15).

Covers: successful and canceled checkout, duplicate payment notifications, a temporarily
unavailable source, a paid report that needs a retry (recovered without a new charge), access by a
different customer, report/API agreement, production default (off), and help messages
(pre-sale, verified order link with a finding, wrong key, operator email privacy, replies).

Run:  cd backend && PYTHONPATH=<dir with pytest> /home/admin/projects/venv-uscan/bin/python -m pytest -q tests/test_domain_report.py
"""
import json
import os
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

TMP = Path(tempfile.mkdtemp())
os.environ["LODL_DB"] = str(TMP / "t.db")
os.environ["LODL_REPORTS"] = str(TMP / "reports")
os.environ["LODL_MAIL_DISABLED"] = "1"
os.environ["LODL_DOMAIN_PAY_MODE"] = "simulator"
os.environ["LODL_DOMAIN_WEBHOOK_SECRET"] = "whsec_test_domain"
os.environ["LODL_PUBLIC_URL"] = "https://staging.example.test"
os.environ["LODL_API_URL"] = "https://staging.example.test"
os.environ["LODL_OPS_PASSWORD"] = "pw-for-tests"
GENEROUS = {"LODL_DOMAIN_CAP_HOUR": "1000", "LODL_DOMAIN_CAP_EMAIL_DAY": "1000", "LODL_DOMAIN_CAP_UNPAID_DAY": "1000",
            "LODL_DOMAIN_FAIL_HOUR": "1000"}   # most tests create many orders; the guard tests set real limits
os.environ.update(GENEROUS)
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient  # noqa: E402

from app import domain_report as dr  # noqa: E402
from app import inquiries  # noqa: E402
from app.main import app  # noqa: E402

from app import domain_api  # noqa: E402

domain_api._limited = lambda *a, **k: False    # every test request comes from one address
inquiries._limited = lambda *a, **k: False
domain_api._kick = lambda: None                  # tests drive the queue themselves
client = TestClient(app)
DOMAIN = "example-shop.test"   # fictional; every network call below is faked


class Net:
    """Fake network. Flip the switches to make a source unavailable."""

    def __init__(self):
        self.rdap_down = self.dns_down = self.ct_down = False
        self.calls = []

    def http_get(self, url, timeout=12, accept="", max_bytes=0):
        self.calls.append(url)
        if "rdap.org" in url:
            if self.rdap_down:
                return 503, b"busy"
            return 200, json.dumps({"events": [{"eventAction": "registration", "eventDate": "2026-10-01T00:00:00Z"},
                                               {"eventAction": "expiration", "eventDate": "2027-10-01T00:00:00Z"}],
                                    "entities": [{"roles": ["registrar"], "vcardArray": ["vcard", [["fn", {}, "text", "Example Registrar, Inc."]]]}],
                                    "status": ["active"], "nameservers": [{"ldhName": "NS1.EXAMPLE-DNS.TEST"}]}).encode()
        if "crt.sh" in url:
            if self.ct_down:
                raise TimeoutError("read timeout")
            return 200, json.dumps([{"not_before": "2026-10-02T00:00:00", "issuer_name": "C=US, O=Let's Encrypt, CN=R11"}]).encode()
        if "web.archive.org" in url:
            return 200, b"[]"
        if "openphish" in url:
            return 200, b"https://bad.example.test/login\n"
        raise AssertionError("unexpected url " + url)

    def doh(self, name, rtype):
        if self.dns_down:
            raise RuntimeError("DNS-over-HTTPS unavailable (HTTP 503)")
        ans = {"A": [{"type": 1, "data": "93.184.216.34"}], "NS": [{"type": 2, "data": "ns1.example-dns.test."}],
               "MX": [{"type": 15, "data": "10 mx.example-dns.test."}], "TXT": [{"type": 16, "data": '"v=spf1 -all"'}]}
        if name.startswith("_dmarc"):
            return {"Status": 3}
        return {"Status": 0, "Answer": ans.get(rtype, [])}

    def tls(self, host):
        return {"answered": True, "verified": True, "error": None, "issuer": "Let's Encrypt", "subject": host,
                "sans": [host], "not_before": "Oct  2 00:00:00 2026 GMT", "not_after": "Dec 31 00:00:00 2026 GMT"}

    def fetch_home(self, host):
        return {"chain": [{"url": f"https://{host}/", "status": 200}], "final_url": f"https://{host}/", "status": 200,
                "headers": {"strict-transport-security": "max-age=1"},
                "text": "<title>Example Shop &amp; Co</title> Add to cart. Checkout. Privacy policy."}


NET = Net()
dr.DEPS.update(http_get=NET.http_get, doh=NET.doh, tls=NET.tls, fetch_home=NET.fetch_home,
               resolve=lambda h: ["93.184.216.34"], now=lambda: datetime(2026, 12, 15, 21, 0, tzinfo=timezone.utc))
dr._phish_cache.update(at=0, hosts=None)


def reset_net():
    NET.rdap_down = NET.dns_down = NET.ct_down = False


def new_order(domain=DOMAIN, email="buyer@example.test"):
    r = client.post("/api/domain/orders", json={"domain": f"https://www.{domain}/shop", "email": email,
                                                "tos_accepted": True, "client_ref": os.urandom(8).hex()})
    assert r.status_code == 200, r.text
    j = r.json()
    assert j["checkout_url"].startswith("https://staging.example.test/api/domain/sim/simcs_")
    return j


def sim_pay(checkout_url):
    path = checkout_url.replace("https://staging.example.test", "")
    return client.post(path, data={"action": "pay"}, follow_redirects=False)


def pdf_text(data: bytes) -> str:
    import fitz  # PyMuPDF; test-only dependency
    with fitz.open(stream=data, filetype="pdf") as d:
        return "\n".join(pg.get_text() for pg in d)


def view(ref, key):
    return client.get(f"/api/domain/orders/{ref}", headers={"Authorization": f"Bearer {key}"})


def row(ref):
    c = dr.conn()
    try:
        return dict(c.execute("SELECT * FROM domain_orders WHERE ref=?", (ref,)).fetchone())
    finally:
        c.close()


def results(ref):
    c = dr.conn()
    try:
        return [dict(r) for r in c.execute("SELECT r.* FROM domain_results r JOIN domain_orders o ON o.id=r.order_id WHERE o.ref=? ORDER BY version", (ref,))]
    finally:
        c.close()


def event(ref, session, eid):
    ev = {"id": eid, "type": "checkout.session.completed",
          "data": {"object": {"id": session, "payment_status": "paid", "client_reference_id": ref,
                              "metadata": {"product": "domain_report", "order_ref": ref}}}}
    p = json.dumps(ev).encode()
    return client.post("/api/domain/stripe-webhook", content=p,
                       headers={"stripe-signature": dr.sign_payload(p, "whsec_test_domain")})


# ------------------------------------------------------------------ checks ----

def test_successful_checkout_builds_report_and_api_agrees():
    reset_net()
    o = new_order()
    assert view(o["ref"], o["key"]).json()["payment_status"] == "unpaid"
    r = sim_pay(o["checkout_url"])
    assert r.status_code == 303 and r.headers["location"].endswith(f"?r={o['ref']}&paid=1")
    dr.process_queue()
    v = view(o["ref"], o["key"]).json()
    assert v["status"] == "done" and v["payment_status"] == "paid" and v["version"] == 1
    res = v["result"]
    assert res["domain"] == DOMAIN and res["submitted"].startswith("https://www.")
    assert res["retrieved_at"] and {s["id"] for s in res["sources"]} == {"rdap", "dns", "tls", "ct", "archive", "home", "phish"}
    # no verdict: no verdict/score field, and no finding statement calls the site safe, unsafe, legit or a scam
    assert not {"verdict", "score", "rating", "safe"} & set(res)
    for f in res["findings"]:
        assert set(f) == {"id", "topic", "statement", "sources", "supports", "does_not_show"}
        assert not any(w in f["statement"].lower() for w in ("safe", "scam", "legit", "fraud", "trust"))
    # API and saved result are the same bytes
    stored = results(o["ref"])[0]
    assert v["result_sha256"] == stored["sha256"] and dr.canonical(res) == stored["result_json"]
    # readable HTML is rendered from the same result: every finding statement and the fingerprint appear
    import html as h
    for f in res["findings"]:
        assert h.escape(f["statement"], quote=True) in v["report_html"]
    assert stored["sha256"][:16] in v["report_html"]
    # PDF from the same result
    pdf = client.get(f"/api/domain/orders/{o['ref']}/report.pdf", headers={"Authorization": f"Bearer {o['key']}"})
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF")
    t = pdf_text(pdf.content)
    assert DOMAIN in t and stored["sha256"] in t.replace("\n", "")
    for f in res["findings"]:
        assert f["id"] in t
    # baseline for future monitoring is saved and stable
    assert res["baseline"]["registrar"] == "Example Registrar, Inc." and len(stored["baseline_sha256"]) == 64


def test_canceled_checkout_charges_nothing_and_can_resume():
    reset_net()
    o = new_order()
    path = o["checkout_url"].replace("https://staging.example.test", "")
    r = client.post(path, data={"action": "cancel"}, follow_redirects=False)
    assert r.headers["location"].endswith("&canceled=1")
    v = view(o["ref"], o["key"]).json()
    assert v["payment_status"] == "unpaid" and v["result"] is None and "nothing was charged" in v["message"]
    first_session = row(o["ref"])["checkout_session"]
    again = client.post(f"/api/domain/orders/{o['ref']}/checkout", headers={"Authorization": f"Bearer {o['key']}"}).json()
    assert again["paid"] is False and again["session_id"] != first_session
    assert client.get(path).status_code == 404     # the canceled simulator session is gone
    sim_pay(again["checkout_url"])
    dr.process_queue()
    assert view(o["ref"], o["key"]).json()["status"] == "done"


def test_duplicate_payment_notifications_are_ignored():
    reset_net()
    o = new_order()
    sess = row(o["ref"])["checkout_session"]
    assert event(o["ref"], sess, "evt_A").json()["outcome"] == "paid"
    assert event(o["ref"], sess, "evt_A").json()["outcome"].startswith("duplicate event")
    assert event(o["ref"], sess, "evt_B").json()["outcome"] == "already paid"
    dr.process_queue()
    dr.process_queue()
    assert len(results(o["ref"])) == 1
    # a payment on a different session after the order is paid is flagged for refund, not fulfilled twice
    assert event(o["ref"], "cs_other", "evt_C").json()["outcome"] == "second payment flagged for refund"
    assert "refund" in row(o["ref"])["alert"] and len(results(o["ref"])) == 1
    # a forged notification is refused
    p = json.dumps({"id": "evt_X", "type": "checkout.session.completed", "data": {"object": {}}}).encode()
    assert client.post("/api/domain/stripe-webhook", content=p, headers={"stripe-signature": "t=1,v1=bad"}).status_code == 400


def test_unavailable_source_is_reported_as_a_gap_not_as_no_record():
    reset_net()
    NET.ct_down = True
    o = new_order()
    sim_pay(o["checkout_url"])
    dr.process_queue()
    v = view(o["ref"], o["key"]).json()
    assert v["status"] == "done" and v["partial"] is True
    src = {s["id"]: s for s in v["result"]["sources"]}
    assert src["ct"]["status"] == "unavailable" and src["ct"]["label"] == "Source unavailable"
    assert src["archive"]["status"] == "no_record" and src["archive"]["label"] == "No matching record found"
    assert any(g["source"] == "ct" for g in v["result"]["coverage_gaps"])
    assert not any(g["source"] == "archive" for g in v["result"]["coverage_gaps"])
    assert "Source unavailable" in v["report_html"] and "No matching record found" in v["report_html"]


def test_paid_report_that_needs_retry_recovers_without_new_charge():
    reset_net()
    NET.rdap_down = NET.dns_down = True       # both core sources down
    o = new_order()
    sim_pay(o["checkout_url"])
    session_before = row(o["ref"])["checkout_session"]
    dr.process_queue()
    r1 = row(o["ref"])
    assert r1["status"] == "retry" and r1["payment_status"] == "paid" and r1["attempts"] == 1 and not results(o["ref"])
    v = view(o["ref"], o["key"]).json()
    assert "will not be charged again" in v["message"]
    # keep failing until it needs attention; the customer can still ask for a retry
    for _ in range(dr.MAX_ATTEMPTS):
        c = dr.conn(); c.execute("UPDATE domain_orders SET next_attempt_at=NULL WHERE ref=?", (o["ref"],)); c.commit(); c.close()
        dr.process_queue()
    assert row(o["ref"])["status"] == "needs_attention"
    reset_net()
    assert client.post(f"/api/domain/orders/{o['ref']}/retry", headers={"Authorization": f"Bearer {o['key']}"}).json()["result"] == "queued"
    dr.process_queue()
    r2 = row(o["ref"])
    assert r2["status"] == "done" and r2["checkout_session"] == session_before and r2["paid_session"] == session_before
    c = dr.conn()
    n_events = c.execute("SELECT COUNT(*) FROM domain_events WHERE order_ref=?", (o["ref"],)).fetchone()[0]
    c.close()
    assert n_events == 1          # one payment, one notification, no new checkout
    assert results(o["ref"])[0]["version"] == 1


def test_a_different_customer_cannot_see_the_report():
    reset_net()
    a, b = new_order(email="a@example.test"), new_order(email="b@example.test")
    sim_pay(a["checkout_url"])
    dr.process_queue()
    for path in ("", "/report.pdf"):
        assert client.get(f"/api/domain/orders/{a['ref']}{path}", headers={"Authorization": f"Bearer {b['key']}"}).status_code == 404
        assert client.get(f"/api/domain/orders/{a['ref']}{path}").status_code == 404
    assert client.post(f"/api/domain/orders/{a['ref']}/retry", headers={"Authorization": f"Bearer {b['key']}"}).status_code == 404
    # missing order and wrong key look identical
    miss = client.get("/api/domain/orders/LD-20990101-AAAAA", headers={"Authorization": f"Bearer {b['key']}"})
    wrong = client.get(f"/api/domain/orders/{a['ref']}", headers={"Authorization": f"Bearer {b['key']}"})
    assert miss.status_code == wrong.status_code == 404 and miss.json() == wrong.json()


def test_resubmitted_order_form_returns_the_same_order():
    reset_net()
    body = {"domain": DOMAIN, "email": "x@example.test", "tos_accepted": True, "client_ref": "samefill12345"}
    one = client.post("/api/domain/orders", json=body).json()
    two = client.post("/api/domain/orders", json=body).json()
    assert two["ref"] == one["ref"] and two["duplicate"] is True and "key" not in two


def test_input_rules():
    for bad in ("10.0.0.1", "localhost", "not a domain", ""):
        r = client.post("/api/domain/orders", json={"domain": bad, "email": "x@example.test", "tos_accepted": True})
        assert r.status_code == 422
    r = client.post("/api/domain/orders", json={"domain": DOMAIN, "email": "x@example.test", "tos_accepted": False})
    assert r.status_code == 422 and r.json()["detail"]["field"] == "tos"
    dr.DEPS["resolve"] = lambda h: ["10.1.2.3"]
    try:
        assert client.post("/api/domain/orders", json={"domain": "intranet.example.test", "email": "x@example.test", "tos_accepted": True}).status_code == 422
    finally:
        dr.DEPS["resolve"] = lambda h: ["93.184.216.34"]


def test_production_default_is_closed():
    old = os.environ["LODL_DOMAIN_PAY_MODE"]
    os.environ["LODL_DOMAIN_PAY_MODE"] = "off"
    try:
        assert client.get("/api/domain/config").json()["open"] is False
        assert client.post("/api/domain/orders", json={"domain": DOMAIN, "email": "x@example.test", "tos_accepted": True}).status_code == 503
        os.environ["LODL_DOMAIN_PAY_MODE"] = "live"   # live without approval and keys stays closed
        assert client.get("/api/domain/config").json()["open"] is False
    finally:
        os.environ["LODL_DOMAIN_PAY_MODE"] = old


# ------------------------------------------------------------------ help ----

def inquiry_row(ref):
    c = inquiries._conn()
    try:
        return dict(c.execute("SELECT * FROM inquiries WHERE ref=?", (ref,)).fetchone())
    finally:
        c.close()


def test_presale_help_needs_no_account_or_order():
    r = client.post("/api/inquiry", json={"kind": "help", "topic": "presale", "page": "/domain-report.html",
                                          "email": "visitor@example.test", "question": "Do you cover .io domains?",
                                          "client_ref": "helpfill000001"})
    assert r.status_code == 200 and r.json()["ref"].startswith("R-") and r.json()["order_linked"] is False
    row_ = inquiry_row(r.json()["ref"])
    assert row_["kind"] == "help" and row_["topic"] == "presale" and row_["page"] == "/domain-report.html" and row_["order_ref"] is None
    msg = inquiries._operator_email(row_)
    assert msg["Subject"].startswith("Help ") and msg["Reply-To"] == "visitor@example.test"


def test_order_help_links_only_with_proof_and_keeps_report_contents_out_of_email():
    reset_net()
    o = new_order()
    sim_pay(o["checkout_url"])
    dr.process_queue()
    res = view(o["ref"], o["key"]).json()["result"]
    f2 = res["findings"][1]
    ok = client.post("/api/inquiry", json={"kind": "help", "topic": "finding", "page": "/domain-report/view.html",
                                           "email": "buyer@example.test", "question": "Is this registrar date right?",
                                           "order_ref": o["ref"], "order_key": o["key"], "finding": f2["id"],
                                           "client_ref": "helpfill000002"}).json()
    assert ok["order_linked"] is True
    r = inquiry_row(ok["ref"])
    assert r["order_ref"] == o["ref"] and r["order_kind"] == "domain_report" and r["finding"] == f2["id"]
    body = inquiries._operator_email(r).get_content()
    assert o["ref"] in body and f2["id"] in body
    assert f2["statement"] not in body and DOMAIN not in body and "Example Registrar" not in body
    bad = client.post("/api/inquiry", json={"kind": "help", "topic": "order", "email": "buyer@example.test",
                                            "question": "Where is my report?", "order_ref": o["ref"],
                                            "order_key": "wrong-key-wrong-key-wrong", "client_ref": "helpfill000003"}).json()
    assert bad["order_linked"] is False and inquiry_row(bad["ref"])["order_ref"] is None


def test_help_resubmit_is_idempotent_and_reply_is_recorded():
    body = {"kind": "help", "topic": "else", "email": "v@example.test", "question": "Hello there, quick question.",
            "client_ref": "helpfill000004"}
    a, b = client.post("/api/inquiry", json=body).json(), client.post("/api/inquiry", json=body).json()
    assert a["ref"] == b["ref"] and b["duplicate"] is True
    assert inquiries.send_reply(a["ref"], "Thanks, here is the answer.")
    c = inquiries._conn()
    n = c.execute("SELECT COUNT(*) FROM inquiry_replies WHERE inquiry_ref=?", (a["ref"],)).fetchone()[0]
    st = c.execute("SELECT status FROM inquiries WHERE ref=?", (a["ref"],)).fetchone()[0]
    c.close()
    assert n == 1 and st == "answered"


def test_help_config_hides_live_chat_unless_staffed():
    assert client.get("/api/help/config").json()["live_chat"] is False


# ------------------------------------------------------------- card-testing guards ----

def _clear_guards():
    c = dr.conn()
    c.execute("DELETE FROM domain_flags"); c.execute("DELETE FROM domain_guard")
    c.execute("UPDATE domain_orders SET created_at='2000-01-01T00:00:00+00:00'")   # age out earlier test orders
    c.commit(); c.close()


def _capture_alerts():
    sent = []
    dr._sendmail = lambda msg: sent.append(msg) or True
    return sent


def _fail_event(ref, eid):
    ev = {"id": eid, "type": "payment_intent.payment_failed",
          "data": {"object": {"id": "pi_" + eid, "metadata": {"product": "domain_report", "order_ref": ref},
                              "last_payment_error": {"code": "card_declined", "decline_code": "generic_decline"}}}}
    p = json.dumps(ev).encode()
    return client.post("/api/domain/stripe-webhook", content=p,
                       headers={"stripe-signature": dr.sign_payload(p, "whsec_test_domain")})


def test_per_email_cap():
    _clear_guards(); reset_net()
    os.environ["LODL_DOMAIN_CAP_EMAIL_DAY"] = "2"
    try:
        new_order(email="same@example.test"); new_order(email="same@example.test")
        r = client.post("/api/domain/orders", json={"domain": DOMAIN, "email": "same@example.test", "tos_accepted": True})
        assert r.status_code == 429 and r.json()["detail"]["field"] == "email"
        assert new_order(email="other@example.test")["ref"]          # other customers unaffected
    finally:
        os.environ["LODL_DOMAIN_CAP_EMAIL_DAY"] = GENEROUS["LODL_DOMAIN_CAP_EMAIL_DAY"]


def test_hourly_cap_pauses_new_orders_and_alerts_once():
    _clear_guards(); reset_net(); sent = _capture_alerts()
    os.environ["LODL_DOMAIN_CAP_HOUR"] = "3"
    try:
        paid = new_order(email="p1@example.test")
        new_order(email="p2@example.test"); new_order(email="p3@example.test")
        for _ in range(2):
            r = client.post("/api/domain/orders", json={"domain": DOMAIN, "email": "p4@example.test", "tos_accepted": True})
            assert r.status_code == 503 and "paused" in r.json()["detail"]["message"]
        assert len(sent) == 1 and "paused" in sent[0]["Subject"]
        assert "@" not in sent[0].get_content().split("Reason:")[1].split("\n")[0]   # counts only, no customer data
        assert client.get("/api/domain/config").json() == client.get("/api/domain/config").json()
        assert client.get("/api/domain/config").json()["paused"] is True
        # an order created before the pause can't open a new checkout, but a paid order is still built
        assert client.post(f"/api/domain/orders/{paid['ref']}/checkout", headers={"Authorization": f"Bearer {paid['key']}"}).status_code == 503
        sess = row(paid["ref"])["checkout_session"]
        assert event(paid["ref"], sess, "evt_paused_pay").json()["outcome"] == "paid"
        dr.process_queue()
        assert row(paid["ref"])["status"] == "done"
        dr.unpause()
        assert client.get("/api/domain/config").json()["paused"] is False
    finally:
        os.environ["LODL_DOMAIN_CAP_HOUR"] = GENEROUS["LODL_DOMAIN_CAP_HOUR"]


def test_declined_payment_spike_pauses_orders():
    _clear_guards(); reset_net(); sent = _capture_alerts()
    os.environ["LODL_DOMAIN_FAIL_HOUR"] = "3"
    try:
        o = new_order(email="tester@example.test")
        outs = [_fail_event(o["ref"], f"evt_fail_{i}").json()["outcome"] for i in range(3)]
        assert outs[0].startswith("payment failure recorded (1")
        assert _fail_event(o["ref"], "evt_fail_0").json()["outcome"].startswith("duplicate event")   # replays don't count twice
        assert dr.paused_until() and len(sent) == 1 and "card testing" in sent[0].get_content()
        r = client.post("/api/domain/orders", json={"domain": DOMAIN, "email": "new@example.test", "tos_accepted": True})
        assert r.status_code == 503
        dr.unpause()
        assert new_order(email="new@example.test")["ref"]
    finally:
        os.environ["LODL_DOMAIN_FAIL_HOUR"] = GENEROUS["LODL_DOMAIN_FAIL_HOUR"]


def test_checkout_sessions_per_order_are_capped():
    _clear_guards(); reset_net()
    o = new_order(email="sessions@example.test")              # session 1
    h = {"Authorization": f"Bearer {o['key']}"}
    for _ in range(4):                                         # sessions 2-5
        assert client.post(f"/api/domain/orders/{o['ref']}/checkout", headers=h).status_code == 200
    r = client.post(f"/api/domain/orders/{o['ref']}/checkout", headers=h)
    assert r.status_code == 429 and row(o["ref"])["checkout_count"] == 5


def test_declines_from_other_products_do_not_count():
    _clear_guards()
    ev = {"id": "evt_other_decline", "type": "payment_intent.payment_failed",
          "data": {"object": {"id": "pi_other", "metadata": {}, "last_payment_error": {"code": "card_declined"}}}}
    p = json.dumps(ev).encode()
    r = client.post("/api/domain/stripe-webhook", content=p,
                    headers={"stripe-signature": dr.sign_payload(p, "whsec_test_domain")})
    assert r.json()["outcome"] == "no such order"
    c = dr.conn(); n = c.execute("SELECT COUNT(*) FROM domain_guard").fetchone()[0]; c.close()
    assert n == 0
