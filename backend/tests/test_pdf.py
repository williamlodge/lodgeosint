import copy
import json
import tempfile
import unittest
from pathlib import Path

from app.casefile import build_case_file
from app.case_pdf import _text, build_case_pdf
from app.exports import report_csv


def synthetic_check(number, outcome="found"):
    return {
        "id": f"check-{number}", "site": f"platform-{number}", "category": "synthetic",
        "outcome": outcome, "attempted": outcome != "inconclusive" or number % 2 == 0,
        "skip_reason": "job_budget_exhausted" if number % 2 else "",
        "requested_url": f"https://example.test/profile/{'long-handle-' * 12}{number}?private=yes",
        "final_url": "", "http_status": 200 if outcome == "found" else None,
        "reason": "Synthetic evidence — café 東京 " + "wrapped reason " * 8,
        "evidence_excerpt": "Synthetic excerpt only; <script>not markup</script>",
        "collected_at": "2026-11-13T18:00:00+00:00", "evidence_hash": "ab" * 32,
        "review_status": "unreviewed", "observations": [], "experimental": False,
    }


class CanonicalPDFTests(unittest.TestCase):
    def test_zero_is_rendered_not_blank(self):
        self.assertEqual(_text(0), "0")
        self.assertEqual(_text(None), "")

    def report(self, checks):
        order = {"order_uuid": "00000000-0000-4000-8000-000000000001",
                 "target_value": "synthetic-ユーザー-" + "long" * 20, "target_type": "username"}
        run = {"id": "run-1", "state": "partial", "profile": "extended", "query": order["target_value"],
               "query_type": "username", "manifest_json": json.dumps({"sha256": "cd" * 32, "sites": []}),
               "started_at": "2026-11-13T17:00:00+00:00", "completed_at": "2026-11-13T18:00:00+00:00",
               "limitation": "Synthetic partial run."}
        return build_case_file(order, run, checks, "report-1", 3)

    def test_no_findings_pdf_is_readable_artifact(self):
        report = self.report([synthetic_check(1, "not_found")])
        with tempfile.TemporaryDirectory() as temp:
            output = build_case_pdf(report, Path(temp) / "empty.pdf")
            self.assertTrue(output.read_bytes().startswith(b"%PDF"))
            self.assertGreater(output.stat().st_size, 1000)

    def test_many_unicode_partial_findings_paginate(self):
        checks = [synthetic_check(number, "found" if number % 4 else "blocked")
                  for number in range(120)]
        report = self.report(checks)
        original = copy.deepcopy(report)
        with tempfile.TemporaryDirectory() as temp:
            output = build_case_pdf(report, Path(temp) / "many.pdf")
            data = output.read_bytes()
            self.assertGreater(data.count(b"/Type /Page"), 5)
            self.assertGreater(output.stat().st_size, 20000)
        self.assertEqual(report, original)

    def test_pdf_csv_and_json_share_report_identity(self):
        report = self.report([synthetic_check(1)])
        with tempfile.TemporaryDirectory() as temp:
            output = build_case_pdf(report, Path(temp) / "same.pdf")
            self.assertTrue(output.exists())
        self.assertIn("report-1", report_csv(report))
        self.assertEqual(json.loads(json.dumps(report))["report_version"]["id"], "report-1")


if __name__ == "__main__":
    unittest.main()
