import json
import tempfile
import unittest
from pathlib import Path

from app import config, worker
from app.adapters import fixture_adapter
from app.db import DB
from app.profiles import profile_sites


class WorkerPipelineTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="lodl_worker_")
        self.db = DB(Path(self.temp.name) / "worker.db")
        self.old_reports = config.REPORTS_DIR
        config.REPORTS_DIR = Path(self.temp.name) / "reports"

    def tearDown(self):
        self.db.close()
        config.REPORTS_DIR = self.old_reports
        self.temp.cleanup()

    def test_paid_order_produces_canonical_report_without_live_charge(self):
        order_uuid = self.db.create_order(
            "email", "synthetic.person@example.test", "customer@example.test",
            "basic", 9.0, "stripe", True)
        self.db.mark_paid_stripe(order_uuid, "cs_test_synthetic")
        self.db.conn.execute("UPDATE orders SET scan_profile='quick'")
        self.db.conn.commit()
        results = {}
        for site in profile_sites("quick"):
            results[site.name] = {
                "synthetic.person": {
                    "adapter_status": "Found" if site.name in ("github", "gitlab") else "Not Found",
                    "positive_profile": site.name in ("github", "gitlab"),
                    "http_status": 200 if site.name in ("github", "gitlab") else 404,
                    "requested_url": f"https://{site.name}.test/synthetic.person",
                }
            }
        notifications = []

        def fake_pdf(order, rows, output, scanner_version):
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_bytes(b"%PDF-1.4\n%synthetic fixture")
            return output

        processed = worker.process_one_order(
            self.db, adapter=fixture_adapter(results), pdf_builder=fake_pdf,
            notifier=lambda order, rows: notifications.append((order, rows)))
        self.assertTrue(processed)
        order = self.db.get_order(order_uuid)
        self.assertEqual(order["status"], "completed")
        self.assertEqual(len(notifications), 1)
        report_row = self.db.latest_report_version(order["id"])
        report = json.loads(report_row["report_json"])
        self.assertEqual(report["summary"]["selected_checks"], 18)
        self.assertEqual(report["summary"]["found_profiles"], 2)
        self.assertEqual(report["summary"]["not_found_checks"], 16)
        self.assertEqual(report["case"]["submitted_query"], "synthetic.person@example.test")
        self.assertEqual(report["scan_run"]["query"], "synthetic.person")
        self.assertIn("no account ownership connection established", report["leads"][0]["label"])
        self.assertEqual(len(self.db.checks_for_run(report_row["run_id"])), 18)
        self.assertTrue(Path(order["report_path"]).exists())
        self.assertEqual(self.db.mark_paid_stripe(order_uuid, "cs_test_synthetic"), 0)
        self.assertEqual(self.db.get_order(order_uuid)["status"], "completed")


if __name__ == "__main__":
    unittest.main()
