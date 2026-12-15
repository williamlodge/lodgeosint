"""Automated domain record report (staging release, 2026-12-15).

One paid report per order. The report is built from public sources, saved once as a versioned JSON
result, and everything the customer sees (the readable HTML report, the PDF and the authenticated
API response) is rendered from that saved result, never from a second live lookup.

Source outcomes are three-valued and never merged:
    ok           the source answered and returned a matching record
    no_record    the source answered and returned no matching record
    unavailable  the source could not be checked (timeout, error, rate limit, our own fetch failed)

There is no safe/unsafe verdict. Each finding states what a record shows, what it supports and what
it does not show. Coverage gaps list every source that could not be checked.

Orders: pending -> (checkout) -> paid/queued -> running -> done
                                               \\-> retry (core sources unavailable or a crash)
                                                    -> queued again later, same order, no new charge
                                                    -> needs_attention after MAX_ATTEMPTS (William is alerted)
Access: each order has a random access key; only its SHA-256 is stored. The customer API and PDF
require ref + key. A wrong key and a missing order get the same 404.

Payment modes (LODL_DOMAIN_PAY_MODE): off (default, production) | simulator (staging, no money,
signed webhooks through the same verification code) | test (Stripe test keys) | live (requires
LODL_DOMAIN_LIVE_APPROVED=1 and an sk_live_ key).
"""
from __future__ import annotations

import concurrent.futures as cf
import hashlib
import hmac
import html
import ipaddress
import json
import os
import re
import secrets
import socket
import sqlite3
import ssl
import subprocess
import sys
import tempfile
import time
import unicodedata
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from pathlib import Path

from . import config

SCHEMA_VERSION = "lodgeosint.domain-report/1"
UA = "Mozilla/5.0 (compatible; LodgeOSINT-domain-report/1.0; +https://lodgeosint.com/domain-report.html)"
MAX_ATTEMPTS = 4
RETRY_DELAYS_MIN = [2, 10, 30]          # minutes before attempt 2, 3, 4
CORE_SOURCES = ("rdap", "dns")          # if both are unavailable, the report is retried, not delivered

STATUS_LABEL = {"ok": "Record found", "no_record": "No matching record found", "unavailable": "Source unavailable"}


# ------------------------------------------------------------------ config ----

def settings() -> dict:
    env = os.environ.get
    mode = env("LODL_DOMAIN_PAY_MODE", "off").strip().lower()
    if mode not in ("off", "simulator", "test", "live"):
        mode = "off"
    return dict(
        mode=mode,
        price_cents=int(env("LODL_DOMAIN_PRICE_CENTS", "500")),
        price_approved=env("LODL_DOMAIN_PRICE_APPROVED", "0") == "1",
        live_approved=env("LODL_DOMAIN_LIVE_APPROVED", "0") == "1",
        stripe_secret=env("LODL_DOMAIN_STRIPE_SECRET", ""),
        webhook_secret=env("LODL_DOMAIN_WEBHOOK_SECRET", ""),
        public_url=env("LODL_PUBLIC_URL", config.PUBLIC_BASE_URL).rstrip("/"),
        api_url=env("LODL_API_URL", config.API_BASE_URL).rstrip("/"),
        operator_to=env("LODL_INQUIRY_TO", "hello@lodgeosint.com"),
        staging=env("LODL_STAGING", "0") == "1",
        # card-testing guards (see guard_new_order / record_payment_failure)
        cap_hour=int(env("LODL_DOMAIN_CAP_HOUR", "20")),            # new orders per hour, all customers
        cap_unpaid_day=int(env("LODL_DOMAIN_CAP_UNPAID_DAY", "40")),  # unpaid orders created in 24 h
        cap_email_day=int(env("LODL_DOMAIN_CAP_EMAIL_DAY", "5")),    # orders per email address in 24 h
        cap_sessions=int(env("LODL_DOMAIN_CAP_SESSIONS", "5")),      # checkout sessions per order
        fail_hour=int(env("LODL_DOMAIN_FAIL_HOUR", "6")),            # declined payments per hour before pausing
        pause_min=int(env("LODL_DOMAIN_PAUSE_MIN", "60")),
    )


class PaymentConfigError(Exception):
    pass


def check_payment_config(s: dict | None = None) -> dict:
    s = s or settings()
    if s["mode"] == "off":
        raise PaymentConfigError("The domain report is not open for orders.")
    if not s["webhook_secret"]:
        raise PaymentConfigError("Payment webhook secret is not configured.")
    if s["mode"] == "test" and not s["stripe_secret"].startswith(("sk_test_", "rk_test_")):
        raise PaymentConfigError("Test mode needs a Stripe test key (sk_test_...).")
    if s["mode"] == "live":
        if not s["live_approved"]:
            raise PaymentConfigError("Live payments for the domain report are not approved yet.")
        if not s["stripe_secret"].startswith(("sk_live_", "rk_live_")):
            raise PaymentConfigError("Live mode needs a Stripe live key.")
    return s


# ------------------------------------------------------------------ storage ----

SCHEMA = """
CREATE TABLE IF NOT EXISTS domain_orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ref TEXT UNIQUE NOT NULL,                 -- LD-YYYYMMDD-XXXXX, shown to the customer
    client_ref TEXT UNIQUE,                   -- idempotency key from the order form
    domain TEXT NOT NULL,
    submitted TEXT NOT NULL,
    email TEXT NOT NULL,
    key_hash TEXT NOT NULL,                   -- sha256 of the customer's access key
    mail_key TEXT,                            -- the key itself, kept only until the "ready" email is sent
    price_cents INTEGER NOT NULL,
    pay_mode TEXT NOT NULL,                   -- simulator | test | live
    status TEXT NOT NULL DEFAULT 'pending',   -- pending|queued|running|retry|done|needs_attention|canceled
    payment_status TEXT NOT NULL DEFAULT 'unpaid',   -- unpaid | paid
    checkout_session TEXT,                    -- the latest checkout session we created
    paid_session TEXT UNIQUE,                 -- the session that actually paid
    paid_at TEXT,
    attempts INTEGER NOT NULL DEFAULT 0,
    next_attempt_at TEXT,
    running_since TEXT,
    last_error TEXT,
    current_result_id INTEGER,
    notified_at TEXT,                         -- customer "ready" email handed to the MTA
    alert TEXT,                               -- operator-facing note (e.g. duplicate payment to refund)
    tos_accepted_at TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS domain_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER NOT NULL REFERENCES domain_orders(id),
    domain TEXT NOT NULL,
    version INTEGER NOT NULL,
    schema TEXT NOT NULL,
    retrieved_at TEXT NOT NULL,
    result_json TEXT NOT NULL,                -- canonical JSON (sorted keys); the single source of truth
    sha256 TEXT NOT NULL,                     -- of result_json; printed on the PDF and returned by the API
    baseline_sha256 TEXT NOT NULL,            -- of the monitoring baseline fields only
    pdf_path TEXT,
    partial INTEGER NOT NULL DEFAULT 0,       -- 1 when any source was unavailable
    created_at TEXT NOT NULL,
    UNIQUE (order_id, version)
);
CREATE INDEX IF NOT EXISTS domain_results_by_domain ON domain_results (domain, retrieved_at);
CREATE TABLE IF NOT EXISTS domain_guard (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    kind TEXT NOT NULL,                       -- payment_failed | paused | alert | unpaused
    at TEXT NOT NULL,
    detail TEXT                               -- counts and order refs only; no card data ever reaches us
);
CREATE TABLE IF NOT EXISTS domain_flags (
    name TEXT PRIMARY KEY,                    -- 'paused_until'
    value TEXT
);
CREATE TABLE IF NOT EXISTS domain_events (
    event_id TEXT PRIMARY KEY,                -- payment notification id; duplicates are ignored
    type TEXT,
    order_ref TEXT,
    outcome TEXT,
    received_at TEXT NOT NULL
);
"""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def conn() -> sqlite3.Connection:
    config.DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(config.DB_PATH, timeout=30)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA journal_mode=WAL")
    c.executescript(SCHEMA)
    if "checkout_count" not in {r[1] for r in c.execute("PRAGMA table_info(domain_orders)")}:
        c.execute("ALTER TABLE domain_orders ADD COLUMN checkout_count INTEGER NOT NULL DEFAULT 0")
        c.commit()
    return c


def _hash_key(key: str) -> str:
    return hashlib.sha256(key.encode()).hexdigest()


def _new_ref() -> str:
    alphabet = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"
    return f"LD-{datetime.now(timezone.utc):%Y%m%d}-" + "".join(secrets.choice(alphabet) for _ in range(5))


def _row(c, ref):
    r = c.execute("SELECT * FROM domain_orders WHERE ref=?", (ref,)).fetchone()
    return dict(r) if r else None


def _upd(c, ref, **kw):
    kw["updated_at"] = _now()
    c.execute("UPDATE domain_orders SET " + ", ".join(f"{k}=?" for k in kw) + " WHERE ref=?", (*kw.values(), ref))
    c.commit()


def verify_access(ref: str, key: str):
    """Returns the order dict when ref + key match, else None (same answer for both failure kinds)."""
    if not isinstance(ref, str) or not isinstance(key, str) or not re.fullmatch(r"LD-\d{8}-[A-Z0-9]{5}", ref) or len(key) < 20:
        return None
    c = conn()
    try:
        o = _row(c, ref)
    finally:
        c.close()
    if not o or not hmac.compare_digest(o["key_hash"], _hash_key(key)):
        return None
    return o


# ------------------------------------------------------------- normalizing ----

HOST_RE = re.compile(r"^(?=.{4,253}$)([a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z][a-z0-9-]{0,61}[a-z0-9]$")


def normalize_domain(raw) -> str | None:
    """'https://www.Example.com/path' -> 'example.com'. Names only; IP literals and odd input are refused."""
    if not isinstance(raw, str):
        return None
    s = raw.strip().lower()
    if not s or len(s) > 300:
        return None
    s = re.sub(r"^[a-z][a-z0-9+.-]*://", "", s)
    s = s.split("/")[0].split("?")[0].split("#")[0].split("@")[-1].split(":")[0].rstrip(".")
    try:
        s = s.encode("idna").decode("ascii")
    except UnicodeError:
        return None
    if s.startswith("www."):
        s = s[4:]
    return s if HOST_RE.match(s) else None


def _public_ip(ip: str) -> bool:
    try:
        a = ipaddress.ip_address(ip)
    except ValueError:
        return False
    return a.is_global and not (a.is_multicast or a.is_reserved)


# --------------------------------------------------------------- network deps ----
# Every network touch goes through DEPS so tests can replace it.

def _http_get(url, timeout=12, accept="application/json", max_bytes=8 * 1024 * 1024):
    import httpx
    with httpx.Client(timeout=timeout, headers={"User-Agent": UA, "Accept": accept}, follow_redirects=True) as h:
        with h.stream("GET", url) as r:
            body = b""
            for chunk in r.iter_bytes():
                body += chunk
                if len(body) > max_bytes:
                    break
            return r.status_code, body


def _resolve(host):
    infos = socket.getaddrinfo(host, 443, proto=socket.IPPROTO_TCP)
    return sorted({i[4][0] for i in infos})


def _doh(name, rtype):
    """DNS over HTTPS (JSON). Tries Google then Cloudflare. Raises if neither answers."""
    last = None
    for base, hdr in (("https://dns.google/resolve", "application/json"),
                      ("https://cloudflare-dns.com/dns-query", "application/dns-json")):
        try:
            st, body = _http_get(f"{base}?name={name}&type={rtype}", timeout=8, accept=hdr)
            if st == 200:
                return json.loads(body)
            last = f"HTTP {st}"
        except Exception as e:  # noqa: BLE001
            last = type(e).__name__
    raise RuntimeError(f"DNS-over-HTTPS unavailable ({last})")


def _decode_der(der: bytes) -> dict:
    pem = ssl.DER_cert_to_PEM_cert(der)
    with tempfile.NamedTemporaryFile("w", suffix=".pem", delete=True) as f:
        f.write(pem)
        f.flush()
        return ssl._ssl._test_decode_cert(f.name)  # noqa: SLF001  (stdlib parser, no extra dependency)


def _tls(host):
    """Live TLS handshake on port 443. Returns details whether or not the certificate verifies."""
    ips = [ip for ip in _resolve(host) if _public_ip(ip)]
    if not ips:
        return {"answered": False, "error": "no public address"}
    ctx = ssl.create_default_context()
    try:
        with socket.create_connection((host, 443), timeout=8) as raw:
            with ctx.wrap_socket(raw, server_hostname=host) as s:
                cert, verified, err = s.getpeercert(), True, None
    except ssl.SSLCertVerificationError as e:
        verified, err = False, e.verify_message or "certificate did not verify"
        ctx2 = ssl.create_default_context()
        ctx2.check_hostname = False
        ctx2.verify_mode = ssl.CERT_NONE
        try:
            with socket.create_connection((host, 443), timeout=8) as raw:
                with ctx2.wrap_socket(raw, server_hostname=host) as s:
                    cert = _decode_der(s.getpeercert(binary_form=True))
        except Exception:  # noqa: BLE001
            cert = {}
    except (ConnectionRefusedError, socket.timeout, TimeoutError, OSError) as e:
        return {"answered": False, "error": type(e).__name__}
    name = lambda seq, k: next((v for rdn in seq or () for (kk, v) in rdn if kk == k), None)  # noqa: E731
    return {
        "answered": True, "verified": verified, "error": err,
        "issuer": name(cert.get("issuer"), "organizationName") or name(cert.get("issuer"), "commonName"),
        "subject": name(cert.get("subject"), "commonName"),
        "sans": [v for (k, v) in cert.get("subjectAltName", ()) if k == "DNS"][:20],
        "not_before": cert.get("notBefore"), "not_after": cert.get("notAfter"),
    }


def _fetch_home(host):
    """GET the homepage over HTTPS (HTTP fallback), following up to 5 redirects. Every hop must resolve
    to public addresses (no requests into private networks)."""
    import httpx
    chain = []
    url = f"https://{host}/"
    tried_http = False
    with httpx.Client(timeout=10, headers={"User-Agent": UA, "Accept": "text/html,*/*"}, follow_redirects=False) as h:
        for _ in range(6):
            hop = httpx.URL(url)
            ips = _resolve(hop.host)
            if not ips or not all(_public_ip(ip) for ip in ips):
                raise RuntimeError("redirect to a non-public address was not followed")
            try:
                r = h.get(url)
            except httpx.ConnectError:
                if not tried_http and url.startswith("https://") and not chain:
                    tried_http, url = True, f"http://{host}/"
                    continue
                raise
            chain.append({"url": str(r.url), "status": r.status_code})
            if r.status_code in (301, 302, 303, 307, 308) and r.headers.get("location"):
                url = str(r.url.join(r.headers["location"]))
                continue
            text = r.content[:2_000_000].decode(r.encoding or "utf-8", errors="replace")
            return {"chain": chain, "final_url": str(r.url), "status": r.status_code,
                    "headers": {k.lower(): v for k, v in r.headers.items()}, "text": text}
    raise RuntimeError("too many redirects")


DEPS = {"http_get": _http_get, "resolve": _resolve, "doh": _doh, "tls": _tls, "fetch_home": _fetch_home,
        "now": lambda: datetime.now(timezone.utc)}

_phish_cache = {"at": 0.0, "hosts": None}


# ------------------------------------------------------------------ sources ----

def _fault(sid):
    """STAGING ONLY: list source ids in <data>/FAULTS (e.g. "rdap dns") to simulate an outage of those sources."""
    if os.environ.get("LODL_STAGING") != "1":
        return False
    try:
        return sid in (config.DATA_DIR / "FAULTS").read_text().split()
    except OSError:
        return False


def _src(sid, name, query, status, detail="", data=None, at=None):
    return {"id": sid, "name": name, "query": query, "status": status, "label": STATUS_LABEL[status],
            "detail": detail, "data": data or {}, "retrieved_at": at or _now()}


def src_rdap(host):
    if _fault("rdap"):
        return _src("rdap", "Domain registry (RDAP)", f"https://rdap.org/domain/{host}", "unavailable", "The source did not answer (simulated outage on staging).")
    labels = host.split(".")
    tried = []
    for i in range(0, len(labels) - 1):
        d = ".".join(labels[i:])
        url = f"https://rdap.org/domain/{d}"
        tried.append(d)
        st = None
        for attempt in range(2):
            try:
                st, body = DEPS["http_get"](url, accept="application/rdap+json, application/json")
            except Exception as e:  # noqa: BLE001
                st, body = None, str(type(e).__name__)
            if st in (200, 404):
                break
            if attempt == 0:
                time.sleep(1.0)
        if st == 200:
            try:
                j = json.loads(body)
            except ValueError:
                return _src("rdap", "Domain registry (RDAP)", url, "unavailable", "The registry answered with unreadable data.")
            ev = {e.get("eventAction"): e.get("eventDate") for e in j.get("events", [])}
            reg = next((e for e in j.get("entities", []) if "registrar" in (e.get("roles") or [])), {})
            rname = None
            for item in (reg.get("vcardArray") or [None, []])[1]:
                if item and item[0] == "fn":
                    rname = item[3]
            return _src("rdap", "Domain registry (RDAP)", url, "ok", f"Registry record for {d}.", {
                "registered_domain": d, "created": ev.get("registration"), "expires": ev.get("expiration"),
                "updated": ev.get("last changed"), "registrar": rname,
                "status_codes": sorted(j.get("status", []))[:10],
                "nameservers": sorted({(n.get("ldhName") or "").lower() for n in j.get("nameservers", []) if n.get("ldhName")})[:10],
            })
        if st != 404:
            return _src("rdap", "Domain registry (RDAP)", url, "unavailable",
                        f"The registry lookup did not answer ({'HTTP ' + str(st) if st else body}).")
    return _src("rdap", "Domain registry (RDAP)", f"https://rdap.org/domain/{tried[-1]}", "no_record",
                f"No registry record was returned for {', '.join(tried)}.")


def src_dns(host, registered):
    if _fault("dns"):
        return _src("dns", "Public DNS", f"DNS over HTTPS for {host}", "unavailable", "The source did not answer (simulated outage on staging).")
    q = f"DNS over HTTPS for {host}"
    try:
        out, nx = {}, False
        for key, name, rtype in (("a", host, "A"), ("aaaa", host, "AAAA"), ("ns", registered, "NS"),
                                 ("mx", registered, "MX"), ("txt", registered, "TXT"), ("dmarc", f"_dmarc.{registered}", "TXT")):
            j = DEPS["doh"](name, rtype)
            if j.get("Status") == 3 and key in ("a", "ns"):
                nx = True
            out[key] = [a.get("data", "").strip('"') for a in (j.get("Answer") or []) if a.get("type") in (1, 28, 2, 15, 16)]
    except Exception as e:  # noqa: BLE001
        return _src("dns", "Public DNS", q, "unavailable", f"DNS lookups could not be completed ({e}).")
    spf = [t for t in out["txt"] if t.lower().startswith("v=spf1")]
    dmarc = [t for t in out["dmarc"] if t.lower().startswith("v=dmarc1")]
    data = {"a": sorted(out["a"])[:10], "aaaa": sorted(out["aaaa"])[:10],
            "ns": sorted(x.rstrip(".").lower() for x in out["ns"])[:10],
            "mx": sorted(x.rstrip(".").lower() for x in out["mx"])[:10],
            "spf": spf[:2], "dmarc": dmarc[:2], "nxdomain": nx}
    if nx and not any(data[k] for k in ("a", "aaaa", "ns", "mx")):
        return _src("dns", "Public DNS", q, "no_record", "DNS reports that this name does not exist (NXDOMAIN).", data)
    return _src("dns", "Public DNS", q, "ok", "DNS answered.", data)


def src_tls(host):
    if _fault("tls"):
        return _src("tls", "Live HTTPS certificate", f"TLS handshake with {host}:443", "unavailable", "The source did not answer (simulated outage on staging).")
    q = f"TLS handshake with {host}:443"
    try:
        t = DEPS["tls"](host)
    except Exception as e:  # noqa: BLE001
        return _src("tls", "Live HTTPS certificate", q, "unavailable", f"The certificate check could not run ({type(e).__name__}).")
    if not t.get("answered"):
        return _src("tls", "Live HTTPS certificate", q, "no_record", f"No HTTPS service answered on port 443 ({t.get('error')}).", t)
    return _src("tls", "Live HTTPS certificate", q, "ok", "A certificate was presented.", t)


def src_ct(registered):
    if _fault("ct"):
        return _src("ct", "Certificate Transparency logs (crt.sh)", f"https://crt.sh/?q={registered}&output=json", "unavailable", "The source did not answer (simulated outage on staging).")
    url = f"https://crt.sh/?q={registered}&output=json"
    st, body, err = None, b"", None
    for attempt in range(2):          # crt.sh often answers 502 or times out on the first try
        try:
            st, body = DEPS["http_get"](url, timeout=20)
            err = None
        except Exception as e:  # noqa: BLE001
            st, err = None, type(e).__name__
        if st == 200:
            break
        if attempt == 0:
            time.sleep(3)
    if err:
        return _src("ct", "Certificate Transparency logs (crt.sh)", url, "unavailable", f"crt.sh did not answer ({err}).")
    if st != 200:
        return _src("ct", "Certificate Transparency logs (crt.sh)", url, "unavailable", f"crt.sh answered HTTP {st}.")
    try:
        rows = json.loads(body or b"[]")
    except ValueError:
        return _src("ct", "Certificate Transparency logs (crt.sh)", url, "unavailable", "crt.sh returned unreadable data.")
    if not rows:
        return _src("ct", "Certificate Transparency logs (crt.sh)", url, "no_record", "No logged certificates were found for this domain.")
    starts = sorted(r.get("not_before", "") for r in rows if r.get("not_before"))
    issuers = {}
    for r in rows:
        n = (r.get("issuer_name") or "")
        o = re.search(r"O=([^,]+)", n)
        issuers[(o.group(1) if o else n)[:60]] = issuers.get((o.group(1) if o else n)[:60], 0) + 1
    return _src("ct", "Certificate Transparency logs (crt.sh)", url, "ok", f"{len(rows)} logged certificate entries.", {
        "entries": len(rows), "earliest_not_before": starts[0] if starts else None,
        "latest_not_before": starts[-1] if starts else None,
        "issuers": dict(sorted(issuers.items(), key=lambda kv: -kv[1])[:5])})


def src_archive(host):
    if _fault("archive"):
        return _src("archive", "Internet Archive (Wayback Machine)", f"https://web.archive.org/cdx/search/cdx?url={host}", "unavailable", "The source did not answer (simulated outage on staging).")
    base = f"https://web.archive.org/cdx/search/cdx?url={host}&output=json&fl=timestamp,statuscode"
    try:
        st1, b1 = DEPS["http_get"](base + "&limit=1", timeout=20)
        st2, b2 = DEPS["http_get"](base + "&limit=-1", timeout=20)
    except Exception as e:  # noqa: BLE001
        return _src("archive", "Internet Archive (Wayback Machine)", base, "unavailable", f"The archive did not answer ({type(e).__name__}).")
    if st1 != 200 or st2 != 200:
        return _src("archive", "Internet Archive (Wayback Machine)", base, "unavailable", f"The archive answered HTTP {st1 if st1 != 200 else st2}.")
    try:
        r1, r2 = json.loads(b1 or b"[]"), json.loads(b2 or b"[]")
    except ValueError:
        return _src("archive", "Internet Archive (Wayback Machine)", base, "unavailable", "The archive returned unreadable data.")
    fmt = lambda ts: f"{ts[0:4]}-{ts[4:6]}-{ts[6:8]}"  # noqa: E731
    if len(r1) < 2:
        return _src("archive", "Internet Archive (Wayback Machine)", base, "no_record", "The archive holds no captures of this site.")
    return _src("archive", "Internet Archive (Wayback Machine)", base, "ok", "Captures exist.", {
        "first_capture": fmt(r1[1][0]), "last_capture": fmt(r2[-1][0]) if len(r2) > 1 else fmt(r1[1][0])})


SEC_HEADERS = {"strict-transport-security": "HSTS", "content-security-policy": "Content-Security-Policy",
               "x-frame-options": "X-Frame-Options", "x-content-type-options": "X-Content-Type-Options"}


def src_home(host):
    if _fault("home"):
        return _src("home", "The website itself", f"GET https://{host}/", "unavailable", "The source did not answer (simulated outage on staging).")
    q = f"GET https://{host}/"
    try:
        r = DEPS["fetch_home"](host)
    except Exception as e:  # noqa: BLE001
        return _src("home", "The website itself", q, "unavailable",
                    f"The homepage could not be retrieved ({str(e)[:80] or type(e).__name__}). The site may be down, "
                    "blocking automated requests, or not serving a website.")
    t = r.get("text") or ""
    m = re.search(r"<title[^>]*>([^<]{0,200})", t, re.I)
    title = html.unescape(m.group(1)).strip() if m else None
    has = lambda p: bool(re.search(p, t, re.I))  # noqa: E731
    final_host = (re.sub(r"^https?://", "", r["final_url"]).split("/")[0].split(":")[0].lower().removeprefix("www."))
    return _src("home", "The website itself", q, "ok", f"HTTP {r['status']} after {len(r['chain'])} request(s).", {
        "status": r["status"], "final_url": r["final_url"], "final_host": final_host,
        "redirects": [c["url"] for c in r["chain"][:-1]], "title": title,
        "signals": {"contact": has(r"mailto:|tel:|/contact"), "policies": has(r"privacy|terms|refund|return policy|shipping"),
                    "shop": has(r"add to cart|checkout|shopify|woocommerce")},
        "security_headers": sorted(v for k, v in SEC_HEADERS.items() if k in r["headers"]),
        "https": r["final_url"].startswith("https://")})


def src_phish(host, registered):
    if _fault("phish"):
        return _src("phish", "OpenPhish community phishing feed", "https://openphish.com/feed.txt", "unavailable", "The source did not answer (simulated outage on staging).")
    url = "https://openphish.com/feed.txt"
    hosts = _phish_cache["hosts"] if time.time() - _phish_cache["at"] < 3600 else None
    if hosts is None:
        try:
            st, body = DEPS["http_get"](url, accept="text/plain")
            if st != 200:
                raise RuntimeError(f"HTTP {st}")
            hosts = set()
            for line in body.decode("utf-8", "replace").splitlines():
                h = normalize_domain(line)
                if h:
                    hosts.add(h)
            _phish_cache.update(at=time.time(), hosts=hosts)
        except Exception as e:  # noqa: BLE001
            return _src("phish", "OpenPhish community phishing feed", url, "unavailable", f"The feed could not be fetched ({e}).")
    if host in hosts or registered in hosts:
        return _src("phish", "OpenPhish community phishing feed", url, "ok", "The domain is on the feed.", {"listed": True})
    return _src("phish", "OpenPhish community phishing feed", url, "no_record", "The domain is not on the feed at retrieval time.", {"listed": False})


# ------------------------------------------------------------------ findings ----

def _parse_date(s):
    if not s:
        return None
    for f in ("%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%dT%H:%M:%S.%fZ", "%Y-%m-%d", "%b %d %H:%M:%S %Y %Z", "%Y-%m-%dT%H:%M:%S"):
        try:
            d = datetime.strptime(s, f)
            return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return None


def _days(a, b):
    return (b - a).days if a and b else None


def build_findings(host, src, now):
    F = []

    def add(topic, statement, sources, supports, not_shown):
        F.append({"id": f"F{len(F) + 1}", "topic": topic, "statement": statement, "sources": sources,
                  "supports": supports, "does_not_show": not_shown})

    r = src["rdap"]
    if r["status"] == "ok":
        d = r["data"]
        created = _parse_date(d.get("created"))
        if created:
            age = _days(created, now)
            add("Registration", f"The registry lists {d['registered_domain']} as registered on {created:%Y-%m-%d}, "
                f"{age} days before retrieval.", ["rdap"],
                "How long the current registration record has existed." + (" A registration under 90 days old is common for short-lived sites." if age < 90 else ""),
                "Whether the same person or business has held the domain the whole time; transfers and re-registrations can keep or reset dates.")
        else:
            add("Registration", f"The registry record for {d['registered_domain']} does not publish a registration date.", ["rdap"],
                "Only that this registry withholds the date.", "The domain's age.")
        if d.get("registrar"):
            add("Registrar", f"The registrar of record is {d['registrar'].rstrip('.')}.", ["rdap"],
                "Which company manages the registration.", "Who the registrant is; most registrations use privacy services.")
        exp = _parse_date(d.get("expires"))
        if exp and created:
            term = _days(created, exp)
            add("Expiry", f"The registration is paid through {exp:%Y-%m-%d}.", ["rdap"],
                "When the registration lapses unless renewed." + (" A one-year term on a new domain is common for throwaway sites, and also for new legitimate businesses." if term is not None and term <= 366 and _days(created, now) < 365 else ""),
                "Whether the owner intends to renew.")
    elif r["status"] == "no_record":
        add("Registration", "The registry returned no record for this domain.", ["rdap"],
            "That the name may not be registered, or that its registry does not publish RDAP data.",
            "That the domain is unused; some country-code registries do not answer RDAP.")

    d = src["dns"]
    if d["status"] == "ok":
        dd = d["data"]
        addrs = len(dd["a"]) + len(dd["aaaa"])
        add("DNS", f"DNS lists {addrs} web address record(s), name servers {', '.join(dd['ns']) or 'none'}, and "
            f"{len(dd['mx'])} mail server record(s).", ["dns"],
            "Where the domain is hosted and whether it is set up to receive email.",
            "Who operates the servers.")
        if dd["mx"]:
            add("Email authentication", f"SPF is {'published' if dd['spf'] else 'not published'}; DMARC is "
                f"{'published (' + dd['dmarc'][0][:60] + ')' if dd['dmarc'] else 'not published'}.", ["dns"],
                "Whether receivers can check mail claiming to come from this domain.",
                "Whether a specific email really came from the domain.")
    elif d["status"] == "no_record":
        add("DNS", "DNS reports that this name does not exist.", ["dns"],
            "That no website or mail can currently be served under this name.", "Whether it existed earlier.")

    t = src["tls"]
    if t["status"] == "ok":
        td = t["data"]
        nb, na = _parse_date(td.get("not_before")), _parse_date(td.get("not_after"))
        if td.get("verified"):
            add("HTTPS", f"The site presented a certificate that verified for {host}, issued by {td.get('issuer') or 'an unnamed issuer'}"
                + (f", valid {nb:%Y-%m-%d} to {na:%Y-%m-%d}" if nb and na else "") + ".", ["tls"],
                "That traffic to the site is encrypted to a certificate issued for this name.",
                "Who runs the site. Certificates are issued automatically to anyone who controls the domain.")
        else:
            add("HTTPS", f"The site's certificate did not verify ({td.get('error')}).", ["tls"],
                "That a browser would warn visitors. Do not enter card details on a page with this warning.",
                "Why it fails; misconfiguration and interception look the same from outside.")
    elif t["status"] == "no_record":
        add("HTTPS", "No HTTPS service answered on port 443.", ["tls"], "That the site does not offer encrypted connections at this name.", "Whether HTTP-only service is intentional.")

    c = src["ct"]
    if c["status"] == "ok" and c["data"].get("earliest_not_before"):
        add("Certificate history", f"Public certificate logs show {c['data']['entries']} entries; the earliest certificate became valid on "
            f"{c['data']['earliest_not_before'][:10]}.", ["ct"],
            "The earliest date anyone obtained a publicly trusted certificate for this exact name.",
            "Activity before certificate logging became routine (around 2018), or under other names.")

    a = src["archive"]
    if a["status"] == "ok":
        add("Archive history", f"The Internet Archive's first capture is dated {a['data']['first_capture']}; the most recent is {a['data']['last_capture']}.",
            ["archive"], "That a public page existed at this address on those dates.",
            "What the site said then or who ran it; open the captures to compare content.")
    elif a["status"] == "no_record":
        add("Archive history", "The Internet Archive holds no captures of this site.", ["archive"],
            "That the archive never recorded it; new and little-linked sites often have none.", "That the site is new.")

    h = src["home"]
    if h["status"] == "ok":
        hd = h["data"]
        moved = hd["final_host"] and hd["final_host"] != host and not hd["final_host"].endswith("." + host) and not host.endswith("." + hd["final_host"])
        add("Website", f"The homepage answered HTTP {hd['status']}" + (f" after redirecting to {hd['final_host']}" if moved else "")
            + (f", titled “{hd['title'][:90]}”" if hd.get("title") else "") + ".", ["home"],
            "What the address served at retrieval time.", "Whether the content is accurate.")
        s = hd["signals"]
        if s["shop"]:
            add("Store signals", "The homepage contains shopping-cart wording; it "
                + ("links to contact details" if s["contact"] else "shows no contact email, phone or contact page")
                + " and " + ("mentions privacy, returns or shipping policies." if s["policies"] else "mentions no privacy, returns or shipping policy."),
                ["home"], "What a shopper can find from the homepage alone.",
                "Whether the policies are honored or the contact details work.")

    p = src["phish"]
    if p["status"] == "ok" and p["data"].get("listed"):
        add("Phishing feed", "The domain appears on the OpenPhish community phishing feed at retrieval time.", ["phish"],
            "That the feed's operators flagged a URL on this domain as phishing.", "When it was flagged or whether it has been cleaned up.")
    elif p["status"] == "no_record":
        add("Phishing feed", "The domain does not appear on the OpenPhish community phishing feed at retrieval time.", ["phish"],
            "Only that this feed has not listed it.", "That the site is safe; most scam sites are never listed on any feed.")
    return F


LIMITS = [
    "This report shows what public records said when they were retrieved. It does not say whether a website or business is safe, honest or legitimate.",
    "“No matching record found” means the source answered and had nothing; “Source unavailable” means we could not check it. Neither proves anything by itself.",
    "Registrant identity is not covered: most registrations are behind privacy services, and the report does not try to unmask them.",
    "Not a consumer report. Do not use it for employment, housing, credit or insurance decisions. Not legal advice.",
]


def baseline_of(host, src):
    """The fields a future monitoring subscription would compare. Stable across runs when nothing changed."""
    g = lambda sid, k: (src[sid]["data"].get(k) if src[sid]["status"] == "ok" else None)  # noqa: E731
    return {
        "domain": host,
        "registrar": g("rdap", "registrar"), "created": g("rdap", "created"), "expires": g("rdap", "expires"),
        "nameservers": g("dns", "ns"), "mx": g("dns", "mx"), "a": g("dns", "a"),
        "cert_issuer": g("tls", "issuer"), "cert_not_after": g("tls", "not_after"),
        "final_host": g("home", "final_host"), "title": g("home", "title"),
        "phishing_listed": bool(src["phish"]["status"] == "ok" and src["phish"]["data"].get("listed")),
    }


def canonical(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def build_result(host: str, submitted: str, ref: str, version: int) -> dict:
    started = DEPS["now"]()
    jobs = {"rdap": (src_rdap, (host,)), "tls": (src_tls, (host,)), "archive": (src_archive, (host,)), "home": (src_home, (host,))}
    with cf.ThreadPoolExecutor(max_workers=6) as ex:
        futs = {k: ex.submit(f, *a) for k, (f, a) in jobs.items()}
        src = {k: f.result() for k, f in futs.items()}
    registered = src["rdap"]["data"].get("registered_domain") or ".".join(host.split(".")[-2:])
    with cf.ThreadPoolExecutor(max_workers=3) as ex:
        f1, f2, f3 = ex.submit(src_dns, host, registered), ex.submit(src_ct, registered), ex.submit(src_phish, host, registered)
        src["dns"], src["ct"], src["phish"] = f1.result(), f2.result(), f3.result()
    order = ["rdap", "dns", "tls", "ct", "archive", "home", "phish"]
    sources = [src[k] for k in order]
    gaps = [{"source": s["id"], "text": f"{s['name']}: {s['detail']}"} for s in sources if s["status"] == "unavailable"]
    base = baseline_of(host, src)
    return {
        "schema": SCHEMA_VERSION, "report_ref": ref, "version": version,
        "domain": host, "submitted": submitted[:300],
        "retrieved_at": started.isoformat(timespec="seconds"),
        "completed_at": DEPS["now"]().isoformat(timespec="seconds"),
        "sources": sources,
        "findings": build_findings(host, src, started),
        "coverage_gaps": gaps,
        "limits": LIMITS,
        "baseline": base,
        "baseline_sha256": hashlib.sha256(canonical(base).encode()).hexdigest(),
        "core_unavailable": all(src[k]["status"] == "unavailable" for k in CORE_SOURCES),
    }


# ------------------------------------------------------------------ rendering ----

def human_time(iso) -> str:
    """'2026-12-15T22:22:23+00:00' -> '2026-12-15 22:22 UTC' (display only; the saved result keeps ISO time)."""
    d = _parse_date(iso) if isinstance(iso, str) else None
    return d.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M UTC") if d else ("" if iso is None else str(iso))


def _e(v) -> str:
    return html.escape("" if v is None else str(v), quote=True)


def render_html(res: dict, sha256: str, example_note: str = "") -> str:
    """Readable report fragment. Everything is escaped; rendered only from the saved result."""
    rows = "".join(
        f'<tr><th scope="row">{_e(s["name"])}</th><td><span class="dr-st dr-{_e(s["status"])}">{_e(s["label"])}</span></td>'
        f'<td>{_e(s["detail"])}<br><small>Retrieved {_e(human_time(s["retrieved_at"]))}</small></td></tr>' for s in res["sources"])
    names = {s["id"]: s["name"] for s in res["sources"]}
    finds = "".join(
        f'<li class="dr-finding" id="{_e(f["id"])}"><p class="dr-fid">{_e(f["id"])} · {_e(f["topic"])}</p>'
        f'<p class="dr-fact"><strong>Record:</strong> {_e(f["statement"])}</p>'
        f'<p><strong>What this supports:</strong> {_e(f["supports"])}</p>'
        f'<p><strong>What it does not show:</strong> {_e(f["does_not_show"])}</p>'
        f'<p class="dr-src">Source: {_e(", ".join(names.get(x, x) for x in f["sources"]))}</p></li>' for f in res["findings"])
    gaps = "".join(f"<li>{_e(g['text'])}</li>" for g in res["coverage_gaps"]) or "<li>None. Every source answered.</li>"
    limits = "".join(f"<li>{_e(x)}</li>" for x in res["limits"])
    note = f'<p class="dr-example">{_e(example_note)}</p>' if example_note else ""
    return f"""<article class="dr-report" data-ref="{_e(res['report_ref'])}" data-version="{_e(res['version'])}" data-sha256="{_e(sha256)}">
{note}<header class="dr-head"><p class="eyebrow">Domain record report · {_e(res['report_ref'])} · version {_e(res['version'])}</p>
<h2 class="dr-domain">{_e(res['domain'])}</h2>
<dl class="dr-meta"><div><dt>Submitted</dt><dd>{_e(res['submitted'])}</dd></div><div><dt>Retrieved</dt><dd><time datetime="{_e(res['retrieved_at'])}">{_e(human_time(res['retrieved_at']))}</time></dd></div>
<div><dt>Result fingerprint</dt><dd class="mono">sha256 {_e(sha256[:16])}…</dd></div></dl>
<p class="dr-nov">No safe or unsafe verdict. Each finding says what a public record shows, what it supports and what it does not show.</p></header>
<section><h3>Sources checked</h3><div class="dr-tablewrap"><table class="dr-sources"><thead><tr><th>Source</th><th>Outcome</th><th>Detail</th></tr></thead><tbody>{rows}</tbody></table></div></section>
<section><h3>Findings</h3><ol class="dr-findings">{finds or '<li>No findings could be drawn; see coverage gaps.</li>'}</ol></section>
<section><h3>Coverage gaps</h3><ul class="dr-gaps">{gaps}</ul></section>
<section><h3>Limits</h3><ul class="dr-limits">{limits}</ul></section>
</article>"""


def _latin(s) -> str:
    s = unicodedata.normalize("NFKD", "" if s is None else str(s))
    s = s.replace("“", '"').replace("”", '"').replace("’", "'").replace("—", "-").replace("–", "-").replace("…", "...")
    return s.encode("latin-1", "replace").decode("latin-1")


def render_pdf(res: dict, sha256: str, out_path: Path) -> Path:
    from fpdf import FPDF
    from .report import CREAM, INK, LIME, GREY, LOCKUP_SVG, LOCKUP_PNG

    class P(FPDF):
        def header(self):
            self.set_fill_color(*CREAM)
            self.rect(0, 0, self.w, self.h, style="F")

        def footer(self):
            self.set_y(-13)
            self.set_font("helvetica", "", 7)
            self.set_text_color(*GREY)
            self.cell(0, 5, _latin(f"{res['report_ref']} v{res['version']} | sha256 {sha256[:16]}... | page {self.page_no()} | lodgeosint.com"), align="C")
            self.set_text_color(*INK)

    p = P(format="A4")
    p.set_auto_page_break(auto=True, margin=18)
    p.set_margins(16, 16, 16)
    p.add_page()
    p.set_fill_color(*LIME)
    p.rect(0, 0, p.w, 10, style="F")
    try:
        p.image(str(LOCKUP_SVG), x=16, y=16, w=62)
    except Exception:  # noqa: BLE001
        try:
            p.image(str(LOCKUP_PNG), x=16, y=16, w=62)
        except Exception:  # noqa: BLE001
            pass
    p.set_y(16 + 62 * 395 / 1200 + 6)
    W = p.w - 32

    def label(t):
        p.set_font("helvetica", "B", 8)
        p.set_text_color(*GREY)
        p.cell(0, 5, _latin(t.upper()), new_x="LMARGIN", new_y="NEXT")
        p.set_text_color(*INK)

    def para(t, size=9.5, style=""):
        p.set_font("helvetica", style, size)
        p.multi_cell(W, 4.8, _latin(t), new_x="LMARGIN", new_y="NEXT")

    label(f"Domain record report  /  {res['report_ref']}  /  version {res['version']}")
    p.set_font("helvetica", "B", 26)
    p.multi_cell(W, 11, _latin(res["domain"]), new_x="LMARGIN", new_y="NEXT")
    para(f"Submitted: {res['submitted']}")
    para(f"Retrieved: {human_time(res['retrieved_at'])}")
    para(f"Result fingerprint: sha256 {sha256}", 8)
    p.ln(2)
    para("No safe or unsafe verdict. Each finding says what a public record shows, what it supports and what it does not show.", 9.5, "I")
    p.ln(4)
    label("Sources checked")
    for s in res["sources"]:
        p.set_font("helvetica", "B", 9.5)
        p.multi_cell(W, 4.8, _latin(f"{s['name']}  -  {s['label']}"), new_x="LMARGIN", new_y="NEXT")
        para(f"{s['detail']} (retrieved {human_time(s['retrieved_at'])})", 8.5)
        p.ln(1)
    p.ln(3)
    label("Findings")
    for f in res["findings"]:
        if p.get_y() + 30 > p.page_break_trigger:
            p.add_page()
        p.set_font("helvetica", "B", 10)
        p.multi_cell(W, 5, _latin(f"{f['id']}  {f['topic']}"), new_x="LMARGIN", new_y="NEXT")
        para("Record: " + f["statement"], 9.5)
        para("What this supports: " + f["supports"], 9)
        para("What it does not show: " + f["does_not_show"], 9)
        p.ln(2)
    label("Coverage gaps")
    for g in res["coverage_gaps"] or [{"text": "None. Every source answered."}]:
        para("- " + g["text"], 9)
    p.ln(3)
    label("Limits")
    for x in res["limits"]:
        para("- " + x, 8.5)
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    p.output(str(out_path))
    return out_path


# ------------------------------------------------------------------ orders ----

class OrderError(Exception):
    def __init__(self, field, message, code=422):
        super().__init__(message)
        self.field, self.message, self.code = field, message, code


# ------------------------------------------------------------- card-testing guards ----
# Cheap Checkout products attract card testing (bots trying stolen cards). Stripe Checkout and Radar
# block much of it on Stripe's side; these guards limit what reaches Stripe from us and pause new
# orders when declines spike. Paid orders keep being built while paused.

PAUSED_MSG = ("New orders are paused for a short while. Nothing was charged. Please try again later, "
              "or use Chat & help to reach William.")


def _ago(minutes):
    return (datetime.now(timezone.utc) - timedelta(minutes=minutes)).isoformat(timespec="seconds")


def paused_until(c=None):
    own = c is None
    c = c or conn()
    try:
        r = c.execute("SELECT value FROM domain_flags WHERE name='paused_until'").fetchone()
        if r and r[0] and r[0] > _now():
            return r[0]
        return None
    finally:
        if own:
            c.close()


def _pause(c, reason: str, s: dict):
    """Pause new orders for pause_min minutes and alert William once per pause."""
    if paused_until(c):
        return
    until = (datetime.now(timezone.utc) + timedelta(minutes=s["pause_min"])).isoformat(timespec="seconds")
    c.execute("INSERT INTO domain_flags (name, value) VALUES ('paused_until', ?) "
              "ON CONFLICT(name) DO UPDATE SET value=excluded.value", (until,))
    c.execute("INSERT INTO domain_guard (kind, at, detail) VALUES ('paused', ?, ?)", (_now(), reason))
    c.commit()
    _alert_guard(f"New domain report orders are paused until {human_time(until)}.\n\nReason: {reason}\n\n"
                 "Paid orders are still being built. Check Stripe > Payments for declined attempts and Radar for "
                 "card testing. To reopen early: python -m app.domain_report --unpause (in the engine folder).")


def unpause():
    c = conn()
    try:
        c.execute("DELETE FROM domain_flags WHERE name='paused_until'")
        c.execute("INSERT INTO domain_guard (kind, at, detail) VALUES ('unpaused', ?, 'manual')", (_now(),))
        c.commit()
    finally:
        c.close()


def guard_new_order(email: str):
    """Raise OrderError(503) when new orders must wait. Pauses (and alerts) when a global cap trips."""
    s = settings()
    c = conn()
    try:
        if paused_until(c):
            raise OrderError("form", PAUSED_MSG, 503)
        n_email = c.execute("SELECT COUNT(*) FROM domain_orders WHERE email=? AND created_at > ?",
                            (email.strip().lower(), _ago(24 * 60))).fetchone()[0]
        if n_email >= s["cap_email_day"]:
            raise OrderError("email", "That email address has started several orders today. Finish one of them, "
                             "or use Chat & help to reach William.", 429)
        n_hour = c.execute("SELECT COUNT(*) FROM domain_orders WHERE created_at > ?", (_ago(60),)).fetchone()[0]
        n_unpaid = c.execute("SELECT COUNT(*) FROM domain_orders WHERE payment_status='unpaid' AND created_at > ?",
                             (_ago(24 * 60),)).fetchone()[0]
        if n_hour >= s["cap_hour"]:
            _pause(c, f"{n_hour} new orders in the last hour (limit {s['cap_hour']}).", s)
            raise OrderError("form", PAUSED_MSG, 503)
        if n_unpaid >= s["cap_unpaid_day"]:
            _pause(c, f"{n_unpaid} unpaid orders in the last 24 hours (limit {s['cap_unpaid_day']}).", s)
            raise OrderError("form", PAUSED_MSG, 503)
    finally:
        c.close()


def record_payment_failure(c, ref: str, reason: str):
    """A declined or failed payment attempt (from Stripe's payment_intent.payment_failed)."""
    s = settings()
    c.execute("INSERT INTO domain_guard (kind, at, detail) VALUES ('payment_failed', ?, ?)",
              (_now(), f"{ref} {reason}"[:200]))
    c.commit()
    n = c.execute("SELECT COUNT(*) FROM domain_guard WHERE kind='payment_failed' AND at > ?", (_ago(60),)).fetchone()[0]
    if n >= s["fail_hour"]:
        _pause(c, f"{n} declined or failed payments in the last hour (limit {s['fail_hour']}). "
                  "This is the usual sign of card testing.", s)
    return n


def create_order(submitted: str, email: str, client_ref: str, tos_accepted: bool, check_dns=True):
    """Returns (order, access_key). The access key is shown once to the browser and emailed on payment."""
    s = check_payment_config()
    host = normalize_domain(submitted)
    if not host:
        raise OrderError("domain", "Enter a domain name like example.com. IP addresses are not accepted.")
    if not re.fullmatch(r"[^@\s<>\"]{1,64}@[A-Za-z0-9.-]{1,253}\.[A-Za-z]{2,24}", email.strip()):
        raise OrderError("email", "Enter the email address the report link should go to.")
    if not tos_accepted:
        raise OrderError("tos", "Please confirm the permitted-use statement.")
    if check_dns:
        try:
            ips = DEPS["resolve"](host)
        except Exception:  # noqa: BLE001
            ips = None
        if ips is not None and ips and not any(_public_ip(i) for i in ips):
            raise OrderError("domain", "That name points to a private network address, so it can't be checked.")
    c = conn()
    try:
        if client_ref and re.fullmatch(r"[A-Za-z0-9_-]{8,64}", client_ref):
            ex = c.execute("SELECT * FROM domain_orders WHERE client_ref=?", (client_ref,)).fetchone()
            if ex:
                return dict(ex), None          # same form submitted twice: same order, key already shown
        else:
            client_ref = None
        guard_new_order(email)
        key = secrets.token_urlsafe(24)
        ref = _new_ref()
        c.execute("INSERT INTO domain_orders (ref, client_ref, domain, submitted, email, key_hash, mail_key, price_cents, pay_mode,"
                  " tos_accepted_at, created_at, updated_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                  (ref, client_ref, host, submitted.strip()[:300], email.strip().lower(), _hash_key(key), key,
                   s["price_cents"], s["mode"], _now(), _now(), _now()))
        c.commit()
        return _row(c, ref), key
    finally:
        c.close()


def start_checkout(order: dict) -> dict:
    """A checkout for an unpaid order. A paid order never gets a second checkout."""
    s = check_payment_config()
    if order["payment_status"] == "paid":
        return {"paid": True}
    if order["status"] == "canceled":
        raise OrderError("order", "This order was canceled. Start a new one.")
    if order.get("checkout_count", 0) >= s["cap_sessions"]:
        raise OrderError("form", "This order has been sent to payment several times. Please start a new order, "
                         "or use Chat & help to reach William.", 429)
    if paused_until():
        raise OrderError("form", PAUSED_MSG, 503)
    view = f"{s['public_url']}/domain-report/view.html?r={order['ref']}"
    if s["mode"] == "simulator":
        sid = "simcs_" + secrets.token_urlsafe(18)
        url = f"{s['api_url']}/api/domain/sim/{sid}"
    else:
        import stripe
        old = order.get("checkout_session")
        if old and not old.startswith("simcs_"):
            try:
                stripe.checkout.Session.expire(old, api_key=s["stripe_secret"])
            except Exception:  # noqa: BLE001
                pass   # already expired or completed; the webhook guard handles the rest
        sess = stripe.checkout.Session.create(
            api_key=s["stripe_secret"], mode="payment", customer_email=order["email"],
            line_items=[{"price_data": {"currency": "usd", "unit_amount": order["price_cents"],
                                        "product_data": {"name": "Lodge OSINT Domain Record Report",
                                                         "description": f"Automated public-record report for {order['domain']}."}},
                         "quantity": 1}],
            metadata={"product": "domain_report", "order_ref": order["ref"]},
            payment_intent_data={"metadata": {"product": "domain_report", "order_ref": order["ref"]},
                                 "statement_descriptor_suffix": "LODGEOSINT"},
            client_reference_id=order["ref"],
            success_url=f"{view}&paid=1", cancel_url=f"{view}&canceled=1",
            expires_at=int(time.time()) + 1800)   # Stripe's minimum; stale sessions can't be reused for testing
        sid, url = sess.id, sess.url
    c = conn()
    try:
        _upd(c, order["ref"], checkout_session=sid, checkout_count=order.get("checkout_count", 0) + 1)
    finally:
        c.close()
    return {"paid": False, "checkout_url": url, "session_id": sid}


def sign_payload(payload: bytes, secret: str, ts: int | None = None) -> str:
    ts = ts or int(time.time())
    sig = hmac.new(secret.encode(), f"{ts}.".encode() + payload, hashlib.sha256).hexdigest()
    return f"t={ts},v1={sig}"


def verify_signature(payload: bytes, header: str, secret: str, tolerance=300) -> dict:
    """Stripe's scheme (HMAC-SHA256 over 't.payload'). Used for both Stripe and the staging simulator."""
    parts = dict(kv.split("=", 1) for kv in header.split(",") if "=" in kv)
    ts = int(parts.get("t", "0"))
    if abs(time.time() - ts) > tolerance:
        raise ValueError("timestamp outside tolerance")
    want = hmac.new(secret.encode(), f"{ts}.".encode() + payload, hashlib.sha256).hexdigest()
    sigs = [v for k, v in (kv.split("=", 1) for kv in header.split(",") if "=" in kv) if k == "v1"]
    if not any(hmac.compare_digest(want, s) for s in sigs):
        raise ValueError("signature mismatch")
    return json.loads(payload)


def handle_event(payload: bytes, sig_header: str) -> str:
    s = settings()
    ev = verify_signature(payload, sig_header, s["webhook_secret"])
    eid, etype = ev.get("id", ""), ev.get("type", "")
    obj = (ev.get("data") or {}).get("object") or {}
    ref = (obj.get("metadata") or {}).get("order_ref") or obj.get("client_reference_id") or ""
    if (obj.get("metadata") or {}).get("product") not in (None, "domain_report"):
        return "not a domain report event"
    c = conn()
    try:
        try:
            c.execute("INSERT INTO domain_events (event_id, type, order_ref, received_at) VALUES (?,?,?,?)", (eid, etype, ref, _now()))
            c.commit()
        except sqlite3.IntegrityError:
            return f"duplicate event {eid} ignored"
        o = _row(c, ref)
        outcome = "ignored"
        if not o and etype == "payment_intent.payment_failed" and (obj.get("metadata") or {}).get("product") == "domain_report":
            n = record_payment_failure(c, ref or "?", "failed (unknown order)")
            outcome = f"payment failure recorded ({n} in the last hour)"
        elif not o:
            outcome = "no such order"
        elif etype == "checkout.session.completed" and obj.get("payment_status") == "paid":
            sid = obj.get("id")
            if o["payment_status"] == "paid":
                if o["paid_session"] != sid:
                    _upd(c, ref, alert=f"Second payment received on session {sid}; refund it. The order was already paid by {o['paid_session']}.")
                    _alert_operator(o, f"A second payment arrived for {ref} (session {sid}). Refund it in Stripe; the customer was not given a second report.")
                    outcome = "second payment flagged for refund"
                else:
                    outcome = "already paid"
            else:
                n = c.execute("UPDATE domain_orders SET payment_status='paid', status='queued', paid_session=?, paid_at=?, updated_at=?"
                              " WHERE ref=? AND payment_status='unpaid'", (sid, _now(), _now(), ref)).rowcount
                c.commit()
                outcome = "paid" if n == 1 else "already paid"
        elif etype == "checkout.session.expired":
            outcome = "checkout expired (order stays unpaid; customer can try again)"
        elif etype == "payment_intent.payment_failed":
            err = (obj.get("last_payment_error") or {})
            n = record_payment_failure(c, ref, (err.get("decline_code") or err.get("code") or "failed"))
            outcome = f"payment failure recorded ({n} in the last hour)"
        c.execute("UPDATE domain_events SET outcome=? WHERE event_id=?", (outcome, eid))
        c.commit()
        return outcome
    finally:
        c.close()


def cancel_checkout(ref: str):
    c = conn()
    try:
        o = _row(c, ref)
        if o and o["payment_status"] == "unpaid":
            _upd(c, ref, last_error="Checkout canceled by the customer; nothing was charged.")
    finally:
        c.close()


def _alert_guard(text: str):
    s = settings()
    msg = EmailMessage()
    msg["From"] = config.MAIL_FROM
    msg["To"] = s["operator_to"]
    msg["Subject"] = f"{'[STAGING] ' if s['staging'] else ''}Domain report orders paused (possible card testing)"
    msg.set_content(text + "\n")
    _sendmail(msg)


def _alert_operator(order: dict, text: str):
    s = settings()
    msg = EmailMessage()
    msg["From"] = config.MAIL_FROM
    msg["To"] = s["operator_to"]
    msg["Subject"] = f"{'[STAGING] ' if s['staging'] else ''}Domain report {order['ref']} needs attention"
    msg.set_content(f"{text}\n\nOpen: {s['api_url']}/ops/domain/{order['ref']}\n")
    _sendmail(msg)


def _sendmail(msg: EmailMessage) -> bool:
    if os.environ.get("LODL_MAIL_DISABLED") == "1":
        return True
    try:
        subprocess.run(["/usr/sbin/sendmail", "-t", "-i", "-f", config.MAIL_FROM], input=msg.as_bytes(), check=True, timeout=30)
        return True
    except Exception as e:  # noqa: BLE001
        print(f"[domain] mail failed: {type(e).__name__}", file=sys.stderr)
        return False


def send_ready_email(order: dict, key: str | None = None):
    """The ready email carries a link, never report contents. The access key travels in the URL fragment."""
    s = settings()
    msg = EmailMessage()
    msg["From"] = config.MAIL_FROM
    msg["To"] = order["email"]
    msg["Reply-To"] = s["operator_to"]
    msg["Subject"] = f"{'[STAGING] ' if s['staging'] else ''}Your Lodge OSINT domain report {order['ref']} is ready"
    link = f"{s['public_url']}/domain-report/view.html?r={order['ref']}" + (f"#k={key}" if key else "")
    msg.set_content(f"""Your domain record report {order['ref']} is ready.

Open it here (keep this link private; it is the key to your report):
{link}

Need help with this order? Open the report and choose "Get help with this order",
or reply to this email. Please don't forward this link; anyone with it can open the report.

Lodge OSINT, William Lodge LLC
""")
    return _sendmail(msg)


def run_order(ref: str) -> str:
    """Build and save a new result version for a paid order. Safe to call again; never charges."""
    c = conn()
    try:
        now = _now()
        n = c.execute("UPDATE domain_orders SET status='running', running_since=?, attempts=attempts+1, updated_at=?"
                      " WHERE ref=? AND payment_status='paid' AND status IN ('queued','retry')", (now, now, ref)).rowcount
        c.commit()
        if n != 1:
            return "not runnable"
        o = _row(c, ref)
        version = (c.execute("SELECT COALESCE(MAX(version),0) FROM domain_results WHERE order_id=?", (o["id"],)).fetchone()[0]) + 1
    finally:
        c.close()
    try:
        res = build_result(o["domain"], o["submitted"], ref, version)
        if res["core_unavailable"]:
            raise RuntimeError("registry and DNS were both unavailable")
        body = canonical(res)
        sha = hashlib.sha256(body.encode()).hexdigest()
        pdf = render_pdf(res, sha, config.REPORTS_DIR / "domain" / f"{ref}-v{version}.pdf")
        c = conn()
        try:
            cur = c.execute("INSERT INTO domain_results (order_id, domain, version, schema, retrieved_at, result_json, sha256,"
                            " baseline_sha256, pdf_path, partial, created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                            (o["id"], o["domain"], version, SCHEMA_VERSION, res["retrieved_at"], body, sha,
                             res["baseline_sha256"], str(pdf), 1 if res["coverage_gaps"] else 0, _now()))
            c.commit()
            _upd(c, ref, status="done", current_result_id=cur.lastrowid, last_error=None, running_since=None, next_attempt_at=None)
            first = not o["notified_at"]
        finally:
            c.close()
        if first and send_ready_email(o, o.get("mail_key")):
            c = conn()
            try:
                _upd(c, ref, notified_at=_now(), mail_key=None)
            finally:
                c.close()
        return "done"
    except Exception as e:  # noqa: BLE001
        msg = str(e)[:300]
        c = conn()
        try:
            o2 = _row(c, ref)
            if o2["attempts"] >= MAX_ATTEMPTS:
                _upd(c, ref, status="needs_attention", last_error=msg, running_since=None)
                _alert_operator(o2, f"The paid report for {o2['domain']} failed {o2['attempts']} times ({msg}). The customer has not been charged again.")
                return "needs_attention"
            delay = RETRY_DELAYS_MIN[min(o2["attempts"] - 1, len(RETRY_DELAYS_MIN) - 1)]
            _upd(c, ref, status="retry", last_error=msg, running_since=None,
                 next_attempt_at=(datetime.now(timezone.utc) + timedelta(minutes=delay)).isoformat(timespec="seconds"))
            return "retry"
        finally:
            c.close()


def customer_retry(ref: str) -> str:
    """The customer's "Try again" on a paid order that is waiting to retry or needs attention. No new charge."""
    c = conn()
    try:
        n = c.execute("UPDATE domain_orders SET status='queued', next_attempt_at=NULL, attempts=MIN(attempts, ?), updated_at=?"
                      " WHERE ref=? AND payment_status='paid' AND status IN ('retry','needs_attention')",
                      (MAX_ATTEMPTS - 1, _now(), ref)).rowcount
        c.commit()
        return "queued" if n else "not retryable"
    finally:
        c.close()


def process_queue(limit=5) -> int:
    now = _now()
    stale = (datetime.now(timezone.utc) - timedelta(minutes=15)).isoformat(timespec="seconds")
    c = conn()
    try:
        c.execute("UPDATE domain_orders SET status='retry', running_since=NULL WHERE status='running' AND running_since < ?", (stale,))
        c.commit()
        refs = [r[0] for r in c.execute(
            "SELECT ref FROM domain_orders WHERE payment_status='paid' AND (status='queued' OR (status='retry' AND"
            " (next_attempt_at IS NULL OR next_attempt_at <= ?))) ORDER BY paid_at LIMIT ?", (now, limit))]
    finally:
        c.close()
    for r in refs:
        print(f"[domain] {r}: {run_order(r)}")
    return len(refs)


def current_result(order: dict):
    if not order.get("current_result_id"):
        return None
    c = conn()
    try:
        r = c.execute("SELECT * FROM domain_results WHERE id=?", (order["current_result_id"],)).fetchone()
        return dict(r) if r else None
    finally:
        c.close()


def public_view(order: dict) -> dict:
    """What the authenticated API returns: order state plus the saved result, verbatim."""
    out = {"ref": order["ref"], "domain": order["domain"], "status": order["status"],
           "payment_status": order["payment_status"], "price_cents": order["price_cents"],
           "pay_mode": order["pay_mode"], "created_at": order["created_at"], "paid_at": order["paid_at"],
           "message": None, "result": None}
    if order["payment_status"] == "unpaid":
        out["message"] = ("Payment was canceled; nothing was charged. You can try again."
                          if order.get("last_error") and "canceled" in order["last_error"] else "Waiting for payment.")
    elif order["status"] in ("queued", "running"):
        out["message"] = "Paid. The report is being built. This page updates on its own."
    elif order["status"] == "retry":
        out["message"] = ("Paid. Some sources did not answer, so the report will be retried automatically. "
                          "You will not be charged again.")
    elif order["status"] == "needs_attention":
        out["message"] = "Paid. The report could not be completed automatically. William has been alerted; you will not be charged again."
    r = current_result(order)
    if r:
        res = json.loads(r["result_json"])
        out.update(result=res, result_sha256=r["sha256"], version=r["version"],
                   report_html=render_html(res, r["sha256"]), partial=bool(r["partial"]))
    return out


if __name__ == "__main__":   # worker: python -m app.domain_report   |   reopen orders: --unpause
    if "--unpause" in sys.argv:
        unpause()
        print("[domain] new orders reopened")
    else:
        print(f"[domain] processed {process_queue()} order(s)")
