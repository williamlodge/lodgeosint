"""SQLite layer — spec §5 schema plus waitlist and module-health tables."""
import json
import sqlite3
import uuid as uuidlib
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import config
from .security import hash_token, new_token

SCHEMA = """
CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_uuid TEXT UNIQUE NOT NULL,
    target_type TEXT NOT NULL,           -- 'username' | 'email' | 'both'
    target_value TEXT NOT NULL,
    email TEXT NOT NULL,
    tier TEXT NOT NULL,                  -- 'basic' | 'full'
    price_usd REAL NOT NULL,
    payment_status TEXT NOT NULL DEFAULT 'pending',  -- pending | paid | manual_review | refunded
    payment_method TEXT,                 -- btc | ltc | stripe
    stripe_session_id TEXT,              -- set when paid via Stripe (refund reconciliation)
    status TEXT NOT NULL DEFAULT 'queued',           -- queued | running | done | failed | refused
    running_since TEXT,                              -- when a worker claimed it (stale-reset guard)
    tos_accepted INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    paid_at TEXT,
    completed_at TEXT,
    report_path TEXT,
    note TEXT                            -- e.g. refusal / manual_review reason
);

CREATE TABLE IF NOT EXISTS scan_results (
    id INTEGER PRIMARY KEY,
    order_id INTEGER REFERENCES orders(id),
    site TEXT NOT NULL,
    category TEXT,
    found INTEGER NOT NULL DEFAULT 0,    -- 0 | 1
    profile_url TEXT,
    reason TEXT,
    confidence TEXT NOT NULL DEFAULT 'unverified'  -- verified | unverified
);

CREATE TABLE IF NOT EXISTS scan_runs (
    id TEXT PRIMARY KEY,
    order_id INTEGER NOT NULL REFERENCES orders(id),
    profile TEXT NOT NULL,
    state TEXT NOT NULL,
    query TEXT NOT NULL,
    query_type TEXT NOT NULL,
    manifest_json TEXT NOT NULL,
    started_at TEXT NOT NULL,
    completed_at TEXT,
    limitation TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS site_checks (
    id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL REFERENCES scan_runs(id),
    order_id INTEGER NOT NULL REFERENCES orders(id),
    site TEXT NOT NULL,
    category TEXT NOT NULL DEFAULT '',
    outcome TEXT NOT NULL,
    attempted INTEGER NOT NULL,
    skip_reason TEXT NOT NULL DEFAULT '',
    requested_url TEXT NOT NULL DEFAULT '',
    final_url TEXT NOT NULL DEFAULT '',
    detection_reason TEXT NOT NULL DEFAULT '',
    http_status INTEGER,
    evidence_excerpt TEXT NOT NULL DEFAULT '',
    collected_at TEXT NOT NULL,
    evidence_hash TEXT NOT NULL DEFAULT '',
    review_status TEXT NOT NULL DEFAULT 'unreviewed',
    observations_json TEXT NOT NULL DEFAULT '[]',
    experimental INTEGER NOT NULL DEFAULT 0,
    UNIQUE(run_id, site)
);

CREATE TABLE IF NOT EXISTS report_versions (
    id TEXT PRIMARY KEY,
    order_id INTEGER NOT NULL REFERENCES orders(id),
    run_id TEXT NOT NULL REFERENCES scan_runs(id),
    version INTEGER NOT NULL,
    schema_version TEXT NOT NULL,
    state TEXT NOT NULL,
    report_json TEXT NOT NULL,
    created_at TEXT NOT NULL,
    UNIQUE(order_id, version)
);

CREATE TRIGGER IF NOT EXISTS report_versions_immutable
BEFORE UPDATE ON report_versions
BEGIN
    SELECT RAISE(ABORT, 'report versions are immutable');
END;

CREATE TABLE IF NOT EXISTS access_grants (
    id TEXT PRIMARY KEY,
    order_id INTEGER NOT NULL REFERENCES orders(id),
    report_id TEXT NOT NULL REFERENCES report_versions(id),
    token_hash TEXT UNIQUE NOT NULL,
    expires_at TEXT NOT NULL,
    revoked_at TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS case_sessions (
    id TEXT PRIMARY KEY,
    order_id INTEGER NOT NULL REFERENCES orders(id),
    grant_id TEXT NOT NULL REFERENCES access_grants(id),
    token_hash TEXT UNIQUE NOT NULL,
    expires_at TEXT NOT NULL,
    revoked_at TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS delivery_attempts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER NOT NULL REFERENCES orders(id),
    kind TEXT NOT NULL,
    succeeded INTEGER NOT NULL,
    error_type TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS audit_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER REFERENCES orders(id),
    action TEXT NOT NULL,
    actor TEXT NOT NULL,
    metadata_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS reviews (
    id TEXT PRIMARY KEY,
    check_id TEXT NOT NULL REFERENCES site_checks(id),
    reviewer TEXT NOT NULL,
    decision TEXT NOT NULL,
    note TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS waitlist (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS module_health (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    site TEXT NOT NULL,
    checked_at TEXT NOT NULL,
    verdict TEXT NOT NULL,               -- ok | false_positive | miss | error
    detail TEXT
);
"""


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class DB:
    def __init__(self, path: Path = config.DB_PATH):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(self.path, timeout=30)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA journal_mode=WAL")   # API + worker write concurrently
        self.conn.executescript(SCHEMA)
        self.conn.commit()
        self._migrate()

    def _migrate(self):
        """Additive migrations for databases created by earlier builds."""
        cols = [r[1] for r in self.conn.execute("PRAGMA table_info(orders)")]
        if "stripe_session_id" not in cols:
            self.conn.execute(
                "ALTER TABLE orders ADD COLUMN stripe_session_id TEXT")
            self.conn.commit()
        if "running_since" not in cols:
            self.conn.execute(
                "ALTER TABLE orders ADD COLUMN running_since TEXT")
        additions = {
            "attempt_count": "INTEGER NOT NULL DEFAULT 0",
            "lease_until": "TEXT",
            "cancel_requested": "INTEGER NOT NULL DEFAULT 0",
            "scan_profile": "TEXT NOT NULL DEFAULT 'standard'",
        }
        for name, definition in additions.items():
            if name not in cols:
                self.conn.execute(f"ALTER TABLE orders ADD COLUMN {name} {definition}")
        self.conn.commit()

    # --- orders ---
    def create_order(self, target_type, target_value, email, tier, price,
                     payment_method, tos_accepted) -> str:
        ouuid = str(uuidlib.uuid4())
        self.conn.execute(
            "INSERT INTO orders (order_uuid, target_type, target_value, email, tier,"
            " price_usd, payment_method, tos_accepted, created_at)"
            " VALUES (?,?,?,?,?,?,?,?,?)",
            (ouuid, target_type, target_value.lower(), email.lower(), tier, price,
             payment_method, 1 if tos_accepted else 0, now()))
        self.conn.commit()
        return ouuid

    def get_order(self, order_uuid: str):
        return self.conn.execute(
            "SELECT * FROM orders WHERE order_uuid=?", (order_uuid,)).fetchone()

    def get_order_by_id(self, order_id: int):
        return self.conn.execute(
            "SELECT * FROM orders WHERE id=?", (order_id,)).fetchone()

    def next_pending_order(self, lease_minutes: int = 30, max_attempts: int = 3):
        """Atomically claim the oldest paid job with a bounded lease and retry count."""
        self.conn.execute("BEGIN IMMEDIATE")
        try:
            row = self.conn.execute(
                "SELECT id FROM orders WHERE payment_status='paid' AND status='queued'"
                " AND attempt_count<? ORDER BY paid_at LIMIT 1", (max_attempts,)).fetchone()
            if not row:
                self.conn.commit()
                return None
            claimed_at = datetime.now(timezone.utc)
            lease = (claimed_at + timedelta(minutes=lease_minutes)).isoformat(timespec="seconds")
            self.conn.execute(
                "UPDATE orders SET status='running', running_since=?, lease_until=?,"
                " attempt_count=attempt_count+1 WHERE id=? AND status='queued'",
                (claimed_at.isoformat(timespec="seconds"), lease, row["id"]))
            self.conn.commit()
            return self.get_order_by_id(row["id"])
        except Exception:
            self.conn.rollback()
            raise

    def heartbeat_order(self, order_id: int, lease_minutes: int = 30) -> bool:
        lease = (datetime.now(timezone.utc) + timedelta(minutes=lease_minutes)).isoformat(timespec="seconds")
        cur = self.conn.execute(
            "UPDATE orders SET lease_until=? WHERE id=? AND status='running'",
            (lease, order_id))
        self.conn.commit()
        return cur.rowcount == 1

    def request_cancel(self, order_uuid: str) -> bool:
        cur = self.conn.execute(
            "UPDATE orders SET cancel_requested=1,"
            " status=CASE WHEN status='queued' THEN 'cancelled' ELSE status END,"
            " completed_at=CASE WHEN status='queued' THEN ? ELSE completed_at END"
            " WHERE order_uuid=? AND status IN ('queued','running','rendering')",
            (now(), order_uuid))
        self.conn.commit()
        return cur.rowcount == 1

    def is_cancelled(self, order_uuid: str) -> bool:
        row = self.conn.execute(
            "SELECT cancel_requested FROM orders WHERE order_uuid=?", (order_uuid,)).fetchone()
        return bool(row and row["cancel_requested"])

    def mark_paid(self, order_uuid: str, method: str = "btc"):
        # only (re)queue orders that are not being worked on right now and
        # have not already been delivered — a late double-confirmation must
        # never re-scan a running or completed order
        self.conn.execute(
            "UPDATE orders SET payment_status='paid', payment_method=?, paid_at=?,"
            " status='queued' WHERE order_uuid=? AND status IN ('queued','failed','refused')",
            (method, now(), order_uuid))
        self.conn.commit()

    def mark_paid_stripe(self, order_uuid: str, session_id: str) -> int:
        """Flip pending/manual_review -> paid via verified Stripe webhook.

        Idempotent: returns rows changed (0 = already paid, replay ignored).
        """
        cur = self.conn.execute(
            "UPDATE orders SET payment_status='paid', payment_method='stripe',"
            " stripe_session_id=?, paid_at=?, status='queued'"
            " WHERE order_uuid=? AND payment_status IN ('pending','manual_review')",
            (session_id, now(), order_uuid))
        self.conn.commit()
        return cur.rowcount

    def note_order(self, order_uuid: str, note: str):
        self.conn.execute(
            "UPDATE orders SET note=? WHERE order_uuid=?", (note, order_uuid))
        self.conn.commit()

    def mark_manual_review(self, order_uuid: str, note: str):
        self.conn.execute(
            "UPDATE orders SET payment_status='manual_review', status='queued',"
            " note=? WHERE order_uuid=?", (note, order_uuid))
        self.conn.commit()

    def finish_order(self, order_id: int, report_path: str, ok: bool = True,
                     note: str = "", state: str = None):
        self.conn.execute(
            "UPDATE orders SET status=?, completed_at=?, report_path=?, note=?,"
            " lease_until=NULL WHERE id=?",
            (state or ("done" if ok else "failed"), now(), report_path, note, order_id))
        self.conn.commit()

    def set_order_state(self, order_id: int, state: str):
        if state not in ("queued", "running", "rendering", "completed", "partial", "failed", "cancelled"):
            raise ValueError("invalid order state")
        self.conn.execute("UPDATE orders SET status=? WHERE id=?", (state, order_id))
        self.conn.commit()

    def create_scan_run(self, order, profile: str, manifest: dict,
                        query: str = None, query_type: str = None) -> str:
        run_id = str(uuidlib.uuid4())
        self.conn.execute(
            "INSERT INTO scan_runs (id, order_id, profile, state, query, query_type,"
            " manifest_json, started_at) VALUES (?,?,?,?,?,?,?,?)",
            (run_id, order["id"], profile, "running", query or order["target_value"],
             query_type or order["target_type"], json.dumps(manifest, sort_keys=True), now()))
        self.conn.commit()
        return run_id

    def get_scan_run(self, run_id: str):
        return self.conn.execute("SELECT * FROM scan_runs WHERE id=?", (run_id,)).fetchone()

    def complete_scan_run(self, run_id: str, state: str, limitation: str = ""):
        if state not in ("completed", "partial", "failed", "cancelled"):
            raise ValueError("invalid terminal scan state")
        self.conn.execute(
            "UPDATE scan_runs SET state=?, completed_at=?, limitation=? WHERE id=?",
            (state, now(), limitation, run_id))
        self.conn.commit()

    def save_site_check(self, run_id: str, order_id: int, check: dict):
        self.conn.execute(
            "INSERT OR REPLACE INTO site_checks (id, run_id, order_id, site, category,"
            " outcome, attempted, skip_reason, requested_url, final_url, detection_reason,"
            " http_status, evidence_excerpt, collected_at, evidence_hash, review_status,"
            " observations_json, experimental) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (check["id"], run_id, order_id, check["site"], check.get("category", ""),
             check["outcome"], 1 if check["attempted"] else 0, check.get("skip_reason", ""),
             check.get("requested_url", ""), check.get("final_url", ""), check.get("reason", ""),
             check.get("http_status"), check.get("evidence_excerpt", ""), check["collected_at"],
             check.get("evidence_hash", ""), check.get("review_status", "unreviewed"),
             json.dumps(check.get("observations", []), ensure_ascii=False),
             1 if check.get("experimental") else 0))
        self.conn.commit()

    def checks_for_run(self, run_id: str):
        return self.conn.execute(
            "SELECT * FROM site_checks WHERE run_id=? ORDER BY site", (run_id,)).fetchall()

    def create_report_version(self, order_id: int, run_id: str, report: dict):
        version = self.conn.execute(
            "SELECT COALESCE(MAX(version), 0)+1 AS next FROM report_versions WHERE order_id=?",
            (order_id,)).fetchone()["next"]
        report_id = str(uuidlib.uuid4())
        created_at = now()
        report = dict(report)
        report["report_version"] = {"id": report_id, "version": version, "created_at": created_at}
        state = report.get("scan_run", {}).get("state", "completed")
        schema_version = report.get("schema_version", "1.0")
        self.conn.execute(
            "INSERT INTO report_versions (id, order_id, run_id, version, schema_version,"
            " state, report_json, created_at) VALUES (?,?,?,?,?,?,?,?)",
            (report_id, order_id, run_id, version, schema_version, state,
             json.dumps(report, ensure_ascii=False, sort_keys=True), created_at))
        self.conn.commit()
        return {"id": report_id, "version": version, "created_at": created_at, "state": state}

    def get_report_version(self, report_id: str, order_id: int = None):
        row = self.conn.execute(
            "SELECT * FROM report_versions WHERE id=?", (report_id,)).fetchone()
        if not row or (order_id is not None and row["order_id"] != order_id):
            return None
        return row

    def latest_report_version(self, order_id: int):
        return self.conn.execute(
            "SELECT * FROM report_versions WHERE order_id=? ORDER BY version DESC LIMIT 1",
            (order_id,)).fetchone()

    def report_history(self, order_id: int):
        return self.conn.execute(
            "SELECT id, run_id, version, schema_version, state, created_at"
            " FROM report_versions WHERE order_id=? ORDER BY version DESC", (order_id,)).fetchall()

    def create_access_grant(self, order_id: int, report_id: str, days: int = 90):
        raw = new_token()
        grant_id = str(uuidlib.uuid4())
        created = datetime.now(timezone.utc)
        expires = created + timedelta(days=days)
        self.conn.execute(
            "INSERT INTO access_grants (id, order_id, report_id, token_hash, expires_at, created_at)"
            " VALUES (?,?,?,?,?,?)",
            (grant_id, order_id, report_id, hash_token(raw),
             expires.isoformat(timespec="seconds"), created.isoformat(timespec="seconds")))
        self.conn.commit()
        return grant_id, raw

    def exchange_access_token(self, order_uuid: str, token: str, hours: int = 12):
        order = self.get_order(order_uuid)
        current = now()
        if not order:
            return None, "invalid"
        grant = self.conn.execute(
            "SELECT * FROM access_grants WHERE order_id=? AND token_hash=?",
            (order["id"], hash_token(token))).fetchone()
        if not grant:
            return None, "invalid"
        if grant["revoked_at"] or grant["expires_at"] <= current:
            return None, "expired"
        raw_session = new_token()
        session_id = str(uuidlib.uuid4())
        expires = (datetime.now(timezone.utc) + timedelta(hours=hours)).isoformat(timespec="seconds")
        self.conn.execute(
            "INSERT INTO case_sessions (id, order_id, grant_id, token_hash, expires_at, created_at)"
            " VALUES (?,?,?,?,?,?)",
            (session_id, order["id"], grant["id"], hash_token(raw_session), expires, current))
        self.conn.commit()
        return raw_session, "ok"

    def order_for_session(self, token: str):
        if not token:
            return None
        return self.conn.execute(
            "SELECT o.* FROM case_sessions s JOIN orders o ON o.id=s.order_id"
            " JOIN access_grants g ON g.id=s.grant_id"
            " WHERE s.token_hash=? AND s.revoked_at IS NULL AND g.revoked_at IS NULL"
            " AND s.expires_at>? AND g.expires_at>?", (hash_token(token), now(), now())).fetchone()

    def revoke_order_access(self, order_id: int):
        current = now()
        self.conn.execute("UPDATE access_grants SET revoked_at=? WHERE order_id=?", (current, order_id))
        self.conn.execute("UPDATE case_sessions SET revoked_at=? WHERE order_id=?", (current, order_id))
        self.conn.commit()

    def revoke_session(self, token: str):
        self.conn.execute("UPDATE case_sessions SET revoked_at=? WHERE token_hash=?",
                          (now(), hash_token(token)))
        self.conn.commit()

    def audit(self, action: str, actor: str, order_id: int = None, metadata: dict = None):
        self.conn.execute(
            "INSERT INTO audit_events (order_id, action, actor, metadata_json, created_at)"
            " VALUES (?,?,?,?,?)", (order_id, action, actor, json.dumps(metadata or {}), now()))
        self.conn.commit()

    def rescan_order(self, order_uuid: str) -> bool:
        cur = self.conn.execute(
            "UPDATE orders SET status='queued', attempt_count=0, cancel_requested=0,"
            " running_since=NULL, lease_until=NULL, completed_at=NULL,"
            " note='manual rescan queued' WHERE order_uuid=? AND payment_status='paid'"
            " AND status IN ('completed','partial','failed','cancelled')", (order_uuid,))
        self.conn.commit()
        return cur.rowcount == 1

    def record_delivery(self, order_id: int, kind: str, succeeded: bool, error_type: str = ""):
        self.conn.execute(
            "INSERT INTO delivery_attempts (order_id, kind, succeeded, error_type, created_at)"
            " VALUES (?,?,?,?,?)", (order_id, kind, 1 if succeeded else 0, error_type[:80], now()))
        self.conn.commit()

    def delivery_failures(self, limit: int = 50):
        return self.conn.execute(
            "SELECT id, order_id, kind, error_type, created_at FROM delivery_attempts"
            " WHERE succeeded=0 ORDER BY id DESC LIMIT ?", (limit,)).fetchall()

    def record_review(self, check_id: str, reviewer: str, decision: str, note: str = ""):
        if not reviewer.strip() or reviewer.strip().lower() in ("automated", "system", "scanner"):
            raise ValueError("an actual reviewer identity is required")
        if decision not in ("found", "not_found", "inconclusive"):
            raise ValueError("invalid review decision")
        check = self.conn.execute("SELECT * FROM site_checks WHERE id=?", (check_id,)).fetchone()
        if not check:
            raise ValueError("site check not found")
        review_id = str(uuidlib.uuid4())
        self.conn.execute("BEGIN IMMEDIATE")
        try:
            self.conn.execute(
                "INSERT INTO reviews (id, check_id, reviewer, decision, note, created_at)"
                " VALUES (?,?,?,?,?,?)", (review_id, check_id, reviewer.strip(), decision, note[:1000], now()))
            reason = f"Human review by {reviewer.strip()}: {note[:500]}" if note else f"Human review by {reviewer.strip()}."
            self.conn.execute(
                "UPDATE site_checks SET outcome=?, review_status='human_reviewed', detection_reason=?"
                " WHERE id=?", (decision, reason, check_id))
            self.conn.execute(
                "INSERT INTO audit_events (order_id, action, actor, metadata_json, created_at)"
                " VALUES (?,?,?,?,?)", (check["order_id"], "review.recorded", reviewer.strip(),
                                      json.dumps({"check_id": check_id, "decision": decision}), now()))
            self.conn.commit()
        except Exception:
            self.conn.rollback()
            raise
        return review_id

    def add_result(self, order_id: int, site: str, category: str, found: bool,
                   profile_url: str, reason: str, confidence: str):
        self.conn.execute(
            "INSERT INTO scan_results (order_id, site, category, found, profile_url,"
            " reason, confidence) VALUES (?,?,?,?,?,?,?)",
            (order_id, site, category, 1 if found else 0, profile_url,
             (reason or "")[:300], confidence))

    def clear_results(self, order_id: int):
        self.conn.execute("DELETE FROM scan_results WHERE order_id=?", (order_id,))

    def results_for(self, order_id: int):
        return self.conn.execute(
            "SELECT * FROM scan_results WHERE order_id=? ORDER BY found DESC, site",
            (order_id,)).fetchall()

    def recent_buyers_for_target(self, target_value: str, since_iso: str):
        return self.conn.execute(
            "SELECT COUNT(DISTINCT email) AS n FROM orders"
            " WHERE target_value=? AND created_at>=?",
            (target_value.lower(), since_iso)).fetchone()["n"]

    def stale_orders(self, minutes: int = 30):
        """Orders stuck in 'running' longer than `minutes` (dead worker).

        A scan still inside the window is NEVER returned — resetting a live
        scan used to re-queue it and cause a double scan.
        """
        cutoff = (datetime.now(timezone.utc)
                  - timedelta(minutes=minutes)).isoformat(timespec="seconds")
        return self.conn.execute(
            "SELECT * FROM orders WHERE status='running'"
            " AND (running_since IS NULL OR running_since<?)",
            (cutoff,)).fetchall()

    def reset_running(self, minutes: int = 30, max_attempts: int = 3):
        """Recover expired leases; exhausted attempts fail without losing their note."""
        cutoff = (datetime.now(timezone.utc)
                  - timedelta(minutes=minutes)).isoformat(timespec="seconds")
        stale = self.conn.execute(
            "SELECT id, attempt_count FROM orders WHERE status IN ('running','rendering')"
            " AND (lease_until IS NULL OR lease_until<?)"
            " AND (? > 0 OR running_since IS NULL OR running_since<?)",
            (cutoff, minutes, cutoff)).fetchall() if minutes > 0 else self.conn.execute(
                "SELECT id, attempt_count FROM orders WHERE status IN ('running','rendering')").fetchall()
        for row in stale:
            if row["attempt_count"] >= max_attempts:
                self.conn.execute(
                    "UPDATE orders SET status='failed', completed_at=?, lease_until=NULL,"
                    " note='worker lease expired; retry limit reached' WHERE id=?",
                    (now(), row["id"]))
            else:
                self.conn.execute(
                    "UPDATE orders SET status='queued', running_since=NULL, lease_until=NULL"
                    " WHERE id=?", (row["id"],))
        self.conn.commit()

    def orders_past_retention(self, days: int):
        """Orders eligible for the retention purge (completed > `days` ago)."""
        cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
        return self.conn.execute(
            "SELECT * FROM orders WHERE completed_at IS NOT NULL"
            " AND completed_at<? AND target_value!='[purged]'",
            (cutoff,)).fetchall()

    def report_artifact_ids(self, order_id: int):
        return [row["id"] for row in self.conn.execute(
            "SELECT id FROM report_versions WHERE order_id=?", (order_id,)).fetchall()]

    def delete_investigation(self, order_id: int):
        self.conn.execute("BEGIN IMMEDIATE")
        try:
            self.conn.execute(
                "DELETE FROM reviews WHERE check_id IN (SELECT id FROM site_checks WHERE order_id=?)",
                (order_id,))
            for table in ("site_checks", "scan_runs", "scan_results", "case_sessions",
                          "access_grants", "report_versions", "delivery_attempts", "audit_events"):
                self.conn.execute(f"DELETE FROM {table} WHERE order_id=?", (order_id,))
            self.conn.execute(
                "UPDATE orders SET target_value='[purged]', report_path=NULL,"
                " note='investigation content deleted; financial order record retained' WHERE id=?",
                (order_id,))
            self.conn.execute(
                "INSERT INTO audit_events (order_id, action, actor, created_at)"
                " VALUES (?,?,?,?)", (order_id, "investigation.deleted", "retention", now()))
            self.conn.commit()
        except Exception:
            self.conn.rollback()
            raise

    def purge_old(self, days: int) -> int:
        """Delete all investigation content while retaining separate financial fields."""
        orders = self.orders_past_retention(days)
        for order in orders:
            self.delete_investigation(order["id"])
        return len(orders)

    # --- waitlist ---
    def add_waitlist(self, email: str):
        self.conn.execute(
            "INSERT INTO waitlist (email, created_at) VALUES (?,?)",
            (email.lower(), now()))
        self.conn.commit()

    # --- module health ---
    def record_health(self, site: str, verdict: str, detail: str = ""):
        self.conn.execute(
            "INSERT INTO module_health (site, checked_at, verdict, detail)"
            " VALUES (?,?,?,?)", (site, now(), verdict, (detail or "")[:300]))
        self.conn.commit()

    def close(self):
        self.conn.close()
