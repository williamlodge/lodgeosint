import unittest

from app.exports import csv_cell, report_csv
from app.security import public_url_error


class SSRFPolicyTests(unittest.TestCase):
    def test_public_https_url_is_accepted(self):
        self.assertIsNone(public_url_error("https://example.com/profile"))

    def test_non_http_and_credentialed_urls_are_rejected(self):
        self.assertIsNotNone(public_url_error("file:///etc/passwd"))
        self.assertIsNotNone(public_url_error("https://user:secret@example.com/"))

    def test_internal_literal_destinations_are_rejected_for_both_families(self):
        urls = [
            "http://127.0.0.1/", "http://10.0.0.1/", "http://169.254.169.254/",
            "http://192.168.1.1/", "http://[::1]/", "http://[fd00::1]/",
            "http://[fe80::1]/", "http://0.0.0.0/",
        ]
        for url in urls:
            with self.subTest(url=url):
                self.assertIsNotNone(public_url_error(url))


class ExportSafetyTests(unittest.TestCase):
    def test_csv_formula_cells_are_neutralized(self):
        for value in ("=1+1", "+cmd", "-2+3", "@SUM(A1)", "\t=1+1"):
            with self.subTest(value=value):
                self.assertTrue(csv_cell(value).startswith("'"))

    def test_csv_quotes_unicode_and_distinguishes_evidence(self):
        report = {
            "case": {"id": "case-1", "reference": "CASE-1", "submitted_query": "synthetic"},
            "report_version": {"id": "report-1", "version": 1, "created_at": "2026-11-13T00:00:00+00:00"},
            "scan_run": {"id": "run-1", "profile": "quick", "started_at": "", "completed_at": ""},
            "checks": [{
                "id": "check-1", "site": "example", "category": "test", "outcome": "found",
                "attempted": True, "skip_reason": "", "requested_url": "https://example.test/u",
                "final_url": "", "http_status": 200, "reason": "profile", "evidence_excerpt": "=formula, café",
                "evidence_hash": "abc", "review_status": "unreviewed", "collected_at": "",
                "experimental": False,
            }],
        }
        output = report_csv(report)
        self.assertIn("'=formula, café", output)
        self.assertIn("evidence_excerpt", output)
        self.assertIn("evidence_sha256", output)


if __name__ == "__main__":
    unittest.main()
