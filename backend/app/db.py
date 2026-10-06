"""SQLite layer — spec §5 schema plus waitlist and module-health tables."""
import json
import sqlite3
import uuid as uuidlib
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import config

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

    def next_pending_order(self):
        """Oldest paid+queued order, atomically claimed.

        The claim UPDATE is guarded by status='queued' and the order is
        returned only if THIS call flipped it (rowcount==1) — two workers
        hitting the queue concurrently cannot both claim the same order.
        """
        cur = self.conn.execute(
            "SELECT id FROM orders WHERE payment_status='paid' AND status='queued'"
            " ORDER BY paid_at LIMIT 1")
        row = cur.fetchone()
        if not row:
            return None
        claimed = self.conn.execute(
            "UPDATE orders SET status='running', running_since=?"
            " WHERE id=? AND status='queued'",
            (now(), row["id"]))
        self.conn.commit()
        if claimed.rowcount != 1:
            return None            # lost the race — another worker claimed it
        return self.get_order_by_id(row["id"])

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
                     note: str = ""):
        self.conn.execute(
            "UPDATE orders SET status=?, completed_at=?, report_path=?, note=?"
            " WHERE id=?",
            ("done" if ok else "failed", now(), report_path, note, order_id))
        self.conn.commit()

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

    def reset_running(self, minutes: int = 30):
        """Re-queue only genuinely stale running orders."""
        cutoff = (datetime.now(timezone.utc)
                  - timedelta(minutes=minutes)).isoformat(timespec="seconds")
        self.conn.execute(
            "UPDATE orders SET status='queued', running_since=NULL"
            " WHERE status='running' AND (running_since IS NULL OR running_since<?)",
            (cutoff,))
        self.conn.commit()

    def orders_past_retention(self, days: int):
        """Orders eligible for the retention purge (completed > `days` ago)."""
        cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
        return self.conn.execute(
            "SELECT * FROM orders WHERE completed_at IS NOT NULL"
            " AND completed_at<? AND target_value!='[purged]'",
            (cutoff,)).fetchall()

    def purge_old(self, days: int) -> int:
        """Spec §9.4: purge target values 90 days after completion.

        Also removes the order's scan_results rows (profile URLs are
        target-derived data) and clears report_path — the caller is
        responsible for deleting the PDF file itself before calling this.
        """
        cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
        self.conn.execute(
            "DELETE FROM scan_results WHERE order_id IN ("
            " SELECT id FROM orders WHERE completed_at IS NOT NULL"
            "  AND completed_at<? AND target_value!='[purged]')", (cutoff,))
        cur = self.conn.execute(
            "UPDATE orders SET target_value='[purged]', report_path=NULL"
            " WHERE completed_at IS NOT NULL"
            " AND completed_at<? AND target_value!='[purged]'", (cutoff,))
        self.conn.commit()
        return cur.rowcount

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
