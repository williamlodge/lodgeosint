import os
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from app.db import DB


class JobReliabilityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="lodl_jobs_")
        self.db = DB(Path(self.temp.name) / "jobs.db")

    def tearDown(self):
        self.db.close()
        self.temp.cleanup()

    def paid_order(self):
        order_id = self.db.create_order(
            "username", "synthetic-user", "customer@example.test", "basic", 9.0, "stripe", True)
        self.db.mark_paid_stripe(order_id, "cs_test_synthetic")
        return order_id

    def test_claim_has_bounded_attempt_and_lease(self):
        order_uuid = self.paid_order()
        order = self.db.next_pending_order(lease_minutes=20)
        self.assertEqual(order["attempt_count"], 1)
        self.assertEqual(order["status"], "running")
        self.assertIsNotNone(order["lease_until"])
        self.assertIsNone(self.db.next_pending_order())
        self.assertTrue(self.db.heartbeat_order(order["id"], lease_minutes=20))

    def test_stale_claim_requeues_until_retry_limit(self):
        order_uuid = self.paid_order()
        for expected_attempt in (1, 2, 3):
            order = self.db.next_pending_order()
            self.assertEqual(order["attempt_count"], expected_attempt)
            self.db.reset_running(minutes=0)
        order = self.db.get_order(order_uuid)
        self.assertEqual(order["status"], "failed")
        self.assertIn("retry limit", order["note"])

    def test_queued_cancellation_is_terminal(self):
        order_uuid = self.paid_order()
        self.assertTrue(self.db.request_cancel(order_uuid))
        self.assertEqual(self.db.get_order(order_uuid)["status"], "cancelled")
        self.assertIsNone(self.db.next_pending_order())

    def test_running_cancellation_is_cooperative(self):
        order_uuid = self.paid_order()
        self.db.next_pending_order()
        self.db.request_cancel(order_uuid)
        order = self.db.get_order(order_uuid)
        self.assertEqual(order["status"], "running")
        self.assertEqual(order["cancel_requested"], 1)
        self.assertTrue(self.db.is_cancelled(order_uuid))

    def test_report_versions_are_immutable(self):
        order_uuid = self.paid_order()
        order = self.db.next_pending_order()
        run_id = self.db.create_scan_run(order, "standard", {"sites": []})
        first = self.db.create_report_version(order["id"], run_id, {"schema_version": "1.0"})
        second = self.db.create_report_version(order["id"], run_id, {"schema_version": "1.0"})
        self.assertEqual(first["version"], 1)
        self.assertEqual(second["version"], 2)
        with self.assertRaises(Exception):
            self.db.conn.execute("UPDATE report_versions SET report_json='{}' WHERE id=?", (first["id"],))


if __name__ == "__main__":
    unittest.main()
