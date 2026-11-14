import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from app.casefile import build_case_file
from app.db import DB


class RetentionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="lodl_retention_")
        self.db = DB(Path(self.temp.name) / "retention.db")

    def tearDown(self):
        self.db.close()
        self.temp.cleanup()

    def test_purge_deletes_all_investigation_content_but_keeps_financial_order(self):
        order_uuid = self.db.create_order(
            "username", "sensitive-target", "finance@example.test", "basic", 9, "stripe", True)
        order = self.db.get_order(order_uuid)
        run_id = self.db.create_scan_run(order, "quick", {"sites": []})
        self.db.complete_scan_run(run_id, "completed")
        report = build_case_file(order, self.db.get_scan_run(run_id), [], "", 0)
        version = self.db.create_report_version(order["id"], run_id, report)
        grant_id, token = self.db.create_access_grant(order["id"], version["id"])
        session, result = self.db.exchange_access_token(order_uuid, token)
        self.assertEqual(result, "ok")
        old = (datetime.now(timezone.utc) - timedelta(days=91)).isoformat()
        self.db.conn.execute("UPDATE orders SET completed_at=?, report_path=? WHERE id=?",
                             (old, "/tmp/report.pdf", order["id"]))
        self.db.conn.commit()
        self.assertEqual(self.db.purge_old(90), 1)
        order = self.db.get_order(order_uuid)
        self.assertEqual(order["target_value"], "[purged]")
        self.assertEqual(order["email"], "finance@example.test")
        self.assertEqual(order["price_usd"], 9)
        for table in ("scan_results", "site_checks", "scan_runs", "report_versions",
                      "access_grants", "case_sessions"):
            count = self.db.conn.execute(f"SELECT COUNT(*) AS n FROM {table}").fetchone()["n"]
            self.assertEqual(count, 0, table)
        self.assertIsNone(self.db.order_for_session(session))

    def test_revocation_does_not_delete_investigation(self):
        order_uuid = self.db.create_order(
            "username", "synthetic-target", "finance@example.test", "basic", 9, "stripe", True)
        order = self.db.get_order(order_uuid)
        run_id = self.db.create_scan_run(order, "quick", {"sites": []})
        version = self.db.create_report_version(order["id"], run_id, {"schema_version": "1.0"})
        self.db.revoke_order_access(order["id"])
        self.assertIsNotNone(self.db.get_report_version(version["id"]))
        self.assertEqual(self.db.get_order(order_uuid)["target_value"], "synthetic-target")


if __name__ == "__main__":
    unittest.main()
