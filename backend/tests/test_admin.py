import json
import tempfile
import unittest
from pathlib import Path

from app import config
from app.admin import review_and_version
from app.casefile import build_case_file
from app.db import DB
from app.scanner import evidence_hash, utc_now


class AdminOperationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="lodl_admin_")
        self.db = DB(Path(self.temp.name) / "admin.db")
        self.old_reports = config.REPORTS_DIR
        config.REPORTS_DIR = Path(self.temp.name) / "reports"
        self.order_uuid = self.db.create_order(
            "username", "synthetic-user", "customer@example.test", "basic", 9, "stripe", True)
        self.db.mark_paid_stripe(self.order_uuid, "cs_synthetic")
        order = self.db.next_pending_order()
        self.run_id = self.db.create_scan_run(order, "quick", {"sha256": "abc", "sites": []})
        check = {
            "id": "check-1", "site": "github", "category": "dev", "outcome": "found",
            "attempted": True, "skip_reason": "", "requested_url": "https://example.test/profile",
            "final_url": "", "http_status": 200, "reason": "Profile observed",
            "evidence_excerpt": "synthetic", "collected_at": utc_now(),
            "evidence_hash": evidence_hash({"synthetic": True}), "review_status": "unreviewed",
            "observations": [], "experimental": False,
        }
        self.db.save_site_check(self.run_id, order["id"], check)
        self.db.complete_scan_run(self.run_id, "completed")
        report = build_case_file(order, self.db.get_scan_run(self.run_id), self.db.checks_for_run(self.run_id), "", 0)
        self.version = self.db.create_report_version(order["id"], self.run_id, report)
        self.db.finish_order(order["id"], "", state="completed")

    def tearDown(self):
        self.db.close()
        config.REPORTS_DIR = self.old_reports
        self.temp.cleanup()

    def test_manual_rescan_preserves_history(self):
        order = self.db.get_order(self.order_uuid)
        self.assertTrue(self.db.rescan_order(self.order_uuid))
        self.assertEqual(self.db.get_order(self.order_uuid)["status"], "queued")
        self.assertEqual(self.db.latest_report_version(order["id"])["id"], self.version["id"])
        self.assertEqual(len(self.db.report_history(order["id"])), 1)
        self.assertFalse(self.db.rescan_order("missing-order"))

    def test_human_review_creates_new_version_not_automated_label(self):
        order = self.db.get_order(self.order_uuid)
        with self.assertRaises(ValueError):
            self.db.record_review("check-1", "automated", "found")
        reviewed = review_and_version(self.db, "check-1", "Case Reviewer", "found", "Inspected synthetic fixture")
        self.assertEqual(reviewed["version"], 2)
        old = json.loads(self.db.get_report_version(self.version["id"])["report_json"])
        new = json.loads(self.db.latest_report_version(order["id"])["report_json"])
        self.assertEqual(old["findings"][0]["review_status"], "unreviewed")
        self.assertEqual(new["findings"][0]["review_status"], "human_reviewed")
        review = self.db.conn.execute("SELECT * FROM reviews").fetchone()
        self.assertEqual(review["reviewer"], "Case Reviewer")
        self.assertTrue(review["created_at"])

    def test_delivery_failures_contain_no_customer_payload(self):
        order = self.db.get_order(self.order_uuid)
        self.db.record_delivery(order["id"], "report_ready", False, "TimeoutError")
        failure = self.db.delivery_failures()[0]
        self.assertEqual(failure["error_type"], "TimeoutError")
        self.assertNotIn("email", failure.keys())
        self.assertNotIn("target_value", failure.keys())


if __name__ == "__main__":
    unittest.main()
