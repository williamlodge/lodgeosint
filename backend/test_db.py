"""Regression tests for db.py claim/stale/purge behaviour — stdlib only.

Run from backend/:   python test_db.py
Uses a throwaway DB in a temp dir; never touches backend/data/.
"""
import os
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

tmp = tempfile.mkdtemp(prefix="lodl_test_")
os.environ["LODL_DB"] = str(Path(tmp) / "t.db")
os.environ["LODL_REPORTS"] = str(Path(tmp) / "reports")

sys.path.insert(0, str(Path(__file__).resolve().parent))
from app.db import DB, now  # noqa: E402

ok = lambda name: print(f"  PASS  {name}")

db = DB()

# 1. create -> pay -> claim
ouid = db.create_order("username", "testuser", "a@x.com", "basic", 9.0, "btc", True)
db.mark_paid(ouid, "btc")
o1 = db.next_pending_order()
assert o1 and o1["order_uuid"] == ouid and o1["status"] == "running"
assert o1["running_since"], "running_since must be stamped on claim"
ok("claim sets status=running + running_since")

# 2. concurrent claim loses gracefully (rowcount guard)
o2 = db.next_pending_order()
assert o2 is None, "second claim of the only order must return None"
ok("claim race: second claimant gets None")

# 3. fresh claim not stale at 30min; stale once past a 0-min cutoff
# (sleep 1.1s so running_since < cutoff even after seconds-truncation)
assert len(db.stale_orders(minutes=30)) == 0, "just-claimed order must not be stale"
import time; time.sleep(1.1)
assert len(db.stale_orders(minutes=0)) == 1
ok("stale_orders respects threshold window")

# 4. reset_running only touches stale
db.reset_running(minutes=30)
o = db.get_order(ouid)
assert o["status"] == "running", "30-min reset must NOT touch a live scan"
db.reset_running(minutes=0)
o = db.get_order(ouid)
assert o["status"] == "queued" and o["running_since"] is None
ok("reset_running re-queues only past-threshold orders")

# 5. mark_paid never re-queues a running/done order
db.next_pending_order()  # claim again -> running
db.mark_paid(ouid, "btc")
o = db.get_order(ouid)
assert o["status"] == "running", "late payment confirm must not re-queue a running order"
db.finish_order(o["id"], "/fake/report.pdf", ok=True)
db.mark_paid(ouid, "btc")
o = db.get_order(ouid)
assert o["status"] == "done", "double-confirm must not re-queue a done order"
ok("mark_paid guarded against running/done re-queue")

# 6. purge: deletes scan_results + report_path, worker deletes files
db.add_result(o["id"], "github", "dev", True, "https://github.com/testuser", "found", "verified")
db.add_result(o["id"], "gitlab", "dev", False, "", "not found", "unverified")
pdf = Path(tmp) / "reports" / "report_x.pdf"
pdf.parent.mkdir(exist_ok=True)
pdf.write_text("fake pdf")
# backdate completion so the order is past the 90-day retention window
old = (datetime.now(timezone.utc) - timedelta(days=91)).isoformat(timespec="seconds")
db.conn.execute("UPDATE orders SET completed_at=?, report_path=? WHERE id=?",
                (old, str(pdf), o["id"]))
db.conn.commit()

from app import worker  # safe: only imports config/db/modules_curated at module level
removed = 0
for order in db.orders_past_retention(90):
    if order["report_path"]:
        Path(order["report_path"]).unlink(missing_ok=True)
        removed += 1
n = db.purge_old(90)
o = db.get_order(ouid)
assert o["target_value"] == "[purged]" and o["report_path"] is None
assert db.results_for(o["id"]) == [], "scan_results must be purged with the target"
assert not pdf.exists()
ok(f"purge scrubs target + results + report_path, deletes file (removed={removed}, rows={n})")

# 7. second purge run is a no-op (idempotent)
assert db.purge_old(90) == 0
ok("purge idempotent")

# 8. migration: old-schema DB gains running_since column
db.close()
legacy = Path(tmp) / "legacy.db"
import sqlite3
c = sqlite3.connect(legacy)
c.executescript("""
CREATE TABLE orders (id INTEGER PRIMARY KEY AUTOINCREMENT,
 order_uuid TEXT UNIQUE NOT NULL, target_type TEXT NOT NULL,
 target_value TEXT NOT NULL, email TEXT NOT NULL, tier TEXT NOT NULL,
 price_usd REAL NOT NULL, payment_status TEXT NOT NULL DEFAULT 'pending',
 payment_method TEXT, status TEXT NOT NULL DEFAULT 'queued',
 tos_accepted INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL);
""")
c.commit(); c.close()
db2 = DB(path=legacy)
cols = [r[1] for r in db2.conn.execute("PRAGMA table_info(orders)")]
assert "running_since" in cols and "stripe_session_id" in cols
db2.close()
ok("legacy DB migrates (running_since + stripe_session_id added)")

print("\nALL DB TESTS PASSED")
