"""Research requests (custom work for William Lodge LLC) — intake for /request.html.

Flow:
    request.html  -> POST /api/inquiry (JSON)
                  -> row committed to SQLite (durable receipt; only then do we say "received")
                  -> notification email to the operator (Reply-To = the visitor)
    worker timer  -> resend_pending() retries any notification that failed to send

Privacy: the question, email and links are never logged, never sent to analytics and
never put in a URL. Only the service id travels in query strings (?service=...).

Idempotency: the page sends a random client_ref per form fill. A retry with the same
client_ref returns the original reference and never creates a second row or email.

Operator CLI:
    python -m app.inquiries list [--all]      newest first
    python -m app.inquiries show REF
    python -m app.inquiries done REF          mark answered
    python -m app.inquiries resend            retry failed notification emails
"""
import argparse
import os
import re
import secrets
import sqlite3
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from . import config

# Stable service identifiers. Shared with services.html, request.html and the
# OSINTCompass referral links. Do not rename an id once published; add a new one.
from .service_catalog import LEGACY as _LEGACY, SERVICES as _CATALOG

# Generated from site-src/services.py; earlier ids (still linked from older pages/emails) stay valid.
SERVICES = dict(_CATALOG)
SERVICES.update({old: _CATALOG[new] for old, new in _LEGACY.items()})
SOURCES = {"lodgeosint", "osintcompass"}

OPERATOR_TO = os.environ.get("LODL_INQUIRY_TO", "hello@lodgeosint.com")
FALLBACK_CONTACT = "hello@lodgeosint.com"

EMAIL_RE = re.compile(r"^[^@\s<>\"]{1,64}@[A-Za-z0-9.-]{1,253}\.[A-Za-z]{2,24}$")
URL_RE = re.compile(r"^https?://[^\s<>\"]{3,500}$", re.I)
REF_RE = re.compile(r"^[A-Za-z0-9_-]{8,64}$")

SCHEMA = """
CREATE TABLE IF NOT EXISTS inquiries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ref TEXT UNIQUE NOT NULL,            -- shown to the visitor, e.g. R-20261215-7K3QX
    client_ref TEXT UNIQUE NOT NULL,     -- idempotency key from the form
    created_at TEXT NOT NULL,
    email TEXT NOT NULL,
    service TEXT NOT NULL,
    question TEXT NOT NULL,
    links TEXT NOT NULL DEFAULT '',
    deadline TEXT NOT NULL DEFAULT '',
    source TEXT NOT NULL DEFAULT 'lodgeosint',
    notified_at TEXT,                    -- operator email handed to the MTA
    notify_attempts INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'new'   -- new | answered | spam
);
"""

router = APIRouter()
_buckets: dict[str, list[float]] = {}


def _limited(ip: str, cap: int = 6, window: int = 3600) -> bool:
    t = time.time()
    hits = [h for h in _buckets.get(ip, []) if t - h < window]
    _buckets[ip] = hits
    if len(hits) >= cap:
        return True
    hits.append(t)
    return False


def _conn() -> sqlite3.Connection:
    config.DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(config.DB_PATH, timeout=30)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA journal_mode=WAL")
    c.executescript(SCHEMA)
    return c


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _new_ref() -> str:
    alphabet = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"
    tail = "".join(secrets.choice(alphabet) for _ in range(5))
    return f"R-{datetime.now(timezone.utc):%Y%m%d}-{tail}"


class InquiryIn(BaseModel):
    email: str = Field(default="", max_length=254)
    question: str = Field(default="", max_length=4000)
    service: str = Field(default="other", max_length=40)
    links: str = Field(default="", max_length=3000)
    deadline: str = Field(default="", max_length=80)
    client_ref: str = Field(default="", max_length=64)
    source: str = Field(default="lodgeosint", max_length=20)
    website: str = Field(default="", max_length=200)   # honeypot: humans never see it


def _err(field: str, msg: str, code: int = 422):
    raise HTTPException(code, {"field": field, "message": msg})


def _clean_links(raw: str) -> list[str]:
    out = []
    for part in re.split(r"[\s,]+", raw.strip()):
        if not part:
            continue
        if not URL_RE.match(part):
            _err("links", f"“{part[:60]}” is not a web address. Use full links that start with https://, one per line.")
        out.append(part)
    if len(out) > 10:
        _err("links", "Please include 10 links or fewer. You can send more once William replies.")
    return out


@router.post("/api/inquiry")
def create_inquiry(body: InquiryIn, request: Request):
    if body.website.strip():
        # bot filled the hidden field: look successful, store nothing
        return {"ok": True, "ref": "R-RECEIVED", "duplicate": False}

    email = body.email.strip()
    question = body.question.replace("\r\n", "\n").strip()
    service = body.service if body.service in SERVICES else "other"
    source = body.source if body.source in SOURCES else "lodgeosint"
    deadline = " ".join(body.deadline.split())[:80]
    client_ref = body.client_ref.strip()

    if not EMAIL_RE.match(email):
        _err("email", "Enter an email address William can reply to, like name@example.com.")
    if len(question) < 15:
        _err("question", "Describe your question in at least a sentence so William can judge whether it can be answered.")
    links = _clean_links(body.links)
    if not REF_RE.match(client_ref):
        client_ref = secrets.token_urlsafe(16)   # old page or no JS crypto: still accept

    c = _conn()
    try:
        row = c.execute("SELECT ref FROM inquiries WHERE client_ref=?", (client_ref,)).fetchone()
        if row:
            return {"ok": True, "ref": row["ref"], "duplicate": True}
        if _limited(request.client.host if request.client else "unknown"):
            _err("form", "Too many requests from this connection. Please wait an hour or email "
                 f"{FALLBACK_CONTACT}.", 429)
        ref = _new_ref()
        try:
            c.execute(
                "INSERT INTO inquiries (ref, client_ref, created_at, email, service, question, links,"
                " deadline, source) VALUES (?,?,?,?,?,?,?,?,?)",
                (ref, client_ref, _now(), email, service, question, "\n".join(links), deadline, source))
            c.commit()
        except sqlite3.Error:
            print("[inquiry] database write failed", file=sys.stderr)
            _err("form", "Your request could not be saved, so it was not sent. Nothing was lost on your "
                 f"screen: please try again in a minute or email {FALLBACK_CONTACT}.", 503)
        inq = dict(c.execute("SELECT * FROM inquiries WHERE ref=?", (ref,)).fetchone())
    finally:
        c.close()

    _notify(inq)   # best effort; the row is already durable and the worker retries
    return {"ok": True, "ref": ref, "duplicate": False}


# ------------------------------------------------------------------ email ----

def _operator_email(inq: dict) -> EmailMessage:
    links = inq["links"] or "(none)"
    body = f"""New research request — {inq['ref']}

Service:   {SERVICES.get(inq['service'], inq['service'])}  [{inq['service']}]
From:      {inq['email']}   (hit Reply to answer them)
Deadline:  {inq['deadline'] or '(none given)'}
Came from: {inq['source']}
Received:  {inq['created_at']} UTC

Question:
{inq['question']}

Public links:
{links}

---
Next step: reply with scope and price. When the client agrees, open
https://api.lodgeosint.com/ops/i/{inq['ref']}
and press Send invoice (Stripe emails the invoice; card payment).
"""
    msg = EmailMessage()
    msg["From"] = config.MAIL_FROM
    msg["To"] = OPERATOR_TO
    msg["Reply-To"] = inq["email"]
    msg["Subject"] = f"Research request {inq['ref']}: {SERVICES.get(inq['service'], 'Other')}"
    msg.set_content(body)
    return msg


def _notify(inq: dict) -> bool:
    c = _conn()
    try:
        c.execute("UPDATE inquiries SET notify_attempts = notify_attempts + 1 WHERE id=?", (inq["id"],))
        c.commit()
        try:
            subprocess.run(["/usr/sbin/sendmail", "-t", "-i", "-f", config.MAIL_FROM],
                           input=_operator_email(inq).as_bytes(), check=True, timeout=30)
        except Exception as e:  # noqa: BLE001
            print(f"[inquiry] notify failed for {inq['ref']}: {type(e).__name__}", file=sys.stderr)
            return False
        c.execute("UPDATE inquiries SET notified_at=? WHERE id=?", (_now(), inq["id"]))
        c.commit()
        print(f"[inquiry] notified operator about {inq['ref']}")
        return True
    finally:
        c.close()


def purge_unbilled(days: int = 365) -> int:
    """Privacy page promise: research requests that never became paid work are deleted 12 months after arrival."""
    c = _conn()
    try:
        has_billing = c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='billing'").fetchone()
        cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat(timespec="seconds")
        q = "DELETE FROM inquiries WHERE created_at < ?"
        if has_billing:
            q += " AND ref NOT IN (SELECT inquiry_ref FROM billing)"
        n = c.execute(q, (cutoff,)).rowcount
        c.commit()
        if n:
            print(f"[inquiries] purged {n} request(s) older than {days} days with no invoice")
        return n
    finally:
        c.close()


def resend_pending(max_attempts: int = 20) -> int:
    c = _conn()
    try:
        rows = [dict(r) for r in c.execute(
            "SELECT * FROM inquiries WHERE notified_at IS NULL AND status != 'spam'"
            " AND notify_attempts < ? ORDER BY id", (max_attempts,))]
    finally:
        c.close()
    return sum(1 for r in rows if _notify(r))


# -------------------------------------------------------------------- CLI ----

def _cli():
    ap = argparse.ArgumentParser(prog="python -m app.inquiries")
    sub = ap.add_subparsers(dest="cmd", required=True)
    ls = sub.add_parser("list")
    ls.add_argument("--all", action="store_true")
    sh = sub.add_parser("show"); sh.add_argument("ref")
    dn = sub.add_parser("done"); dn.add_argument("ref")
    sp = sub.add_parser("spam"); sp.add_argument("ref")
    sub.add_parser("resend")
    a = ap.parse_args()
    c = _conn()
    try:
        if a.cmd == "list":
            q = "SELECT * FROM inquiries " + ("" if a.all else "WHERE status='new' ") + "ORDER BY id DESC LIMIT 100"
            for r in c.execute(q):
                mail = "emailed" if r["notified_at"] else "NOT EMAILED"
                print(f"{r['ref']}  {r['created_at'][:16]}  {r['status']:<8} {mail:<11} {r['service']:<22} {r['email']}")
        elif a.cmd == "show":
            r = c.execute("SELECT * FROM inquiries WHERE ref=?", (a.ref,)).fetchone()
            if not r:
                sys.exit("no such ref")
            for k in r.keys():
                print(f"{k}: {r[k]}")
        elif a.cmd in ("done", "spam"):
            n = c.execute("UPDATE inquiries SET status=? WHERE ref=?",
                          ("answered" if a.cmd == "done" else "spam", a.ref)).rowcount
            c.commit()
            print("updated" if n else "no such ref")
        elif a.cmd == "resend":
            c.close()
            print(f"sent {resend_pending()} pending notification(s)")
            return
    finally:
        try:
            c.close()
        except Exception:  # noqa: BLE001
            pass


if __name__ == "__main__":
    _cli()
