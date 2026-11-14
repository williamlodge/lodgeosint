import json
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from app import config, main
from app.casefile import build_case_file
from app.db import DB


class PrivateCaseAccessTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="lodl_access_")
        self.db_path = Path(self.temp.name) / "access.db"
        self.db = DB(self.db_path)
        self.old_reports = config.REPORTS_DIR
        config.REPORTS_DIR = Path(self.temp.name) / "reports"
        config.REPORTS_DIR.mkdir()
        main._db = lambda: DB(self.db_path)
        self.client = TestClient(main.app, base_url="https://testserver")
        self.order_uuid = self.db.create_order(
            "username", "synthetic-user", "customer@example.test", "basic", 9, "stripe", True)
        order = self.db.get_order(self.order_uuid)
        run_id = self.db.create_scan_run(order, "quick", {"sha256": "abc", "sites": []})
        self.db.complete_scan_run(run_id, "completed")
        report = build_case_file(order, self.db.get_scan_run(run_id), [], "", 0)
        self.version = self.db.create_report_version(order["id"], run_id, report)
        self.grant_id, self.token = self.db.create_access_grant(order["id"], self.version["id"])
        pdf = config.REPORTS_DIR / f"report_{self.version['id']}.pdf"
        pdf.write_bytes(b"%PDF-1.4 synthetic")
        self.db.finish_order(order["id"], str(pdf), state="completed")

    def tearDown(self):
        self.client.close()
        self.db.close()
        config.REPORTS_DIR = self.old_reports
        self.temp.cleanup()

    def exchange(self):
        response = self.client.get(
            f"/api/case/access?order={self.order_uuid}&token={self.token}",
            follow_redirects=False)
        self.assertEqual(response.status_code, 303)
        self.assertNotIn("token=", response.headers["location"])
        self.assertIn("HttpOnly", response.headers["set-cookie"])
        self.assertIn("Secure", response.headers["set-cookie"])

    def test_token_exchange_clean_url_and_authorized_exports(self):
        self.exchange()
        report = self.client.get("/api/case")
        self.assertEqual(report.status_code, 200)
        self.assertEqual(report.json()["report_version"]["id"], self.version["id"])
        self.assertEqual(report.headers["x-robots-tag"], "noindex, nofollow, noarchive")
        self.assertEqual(self.client.get("/api/case/history").status_code, 200)
        self.assertEqual(self.client.get("/api/case/export.json").status_code, 200)
        self.assertEqual(self.client.get("/api/case/export.csv").status_code, 200)
        self.assertEqual(self.client.get("/api/case/export.pdf").status_code, 200)

    def test_missing_session_cannot_read_report_or_exports(self):
        for path in ("/api/case", "/api/case/history", "/api/case/export.json",
                     "/api/case/export.csv", "/api/case/export.pdf"):
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 401)

    def test_revocation_invalidates_existing_session(self):
        self.exchange()
        order = self.db.get_order(self.order_uuid)
        self.db.revoke_order_access(order["id"])
        self.assertEqual(self.client.get("/api/case").status_code, 401)

    def test_expired_grant_cannot_exchange(self):
        self.db.conn.execute("UPDATE access_grants SET expires_at='2000-01-01T00:00:00+00:00'")
        self.db.conn.commit()
        response = self.client.get(
            f"/api/case/access?order={self.order_uuid}&token={self.token}",
            follow_redirects=False)
        self.assertEqual(response.status_code, 410)

    def test_other_report_version_is_not_object_authorized(self):
        self.exchange()
        response = self.client.get(f"/api/case/versions/{self.version['id']}-other")
        self.assertEqual(response.status_code, 404)


if __name__ == "__main__":
    unittest.main()
