import unittest

from app.casefile import EMAIL_DERIVATION_LABEL, build_case_file, compare_reports, validate_case_file


def check(check_id, site, outcome, attempted=True, **extra):
    value = {
        "id": check_id, "site": site, "category": "dev", "outcome": outcome,
        "attempted": attempted, "skip_reason": "" if attempted else "cancelled",
        "requested_url": f"https://{site}.test/synthetic-user",
        "final_url": "", "http_status": 200 if outcome == "found" else None,
        "reason": outcome, "evidence_excerpt": "synthetic evidence",
        "collected_at": "2026-11-13T18:00:00+00:00", "evidence_hash": "abc123",
        "review_status": "unreviewed", "observations": [], "experimental": False,
    }
    value.update(extra)
    return value


class CanonicalCaseFileTests(unittest.TestCase):
    def make_report(self, checks=None, target_type="username"):
        order = {
            "order_uuid": "00000000-0000-4000-8000-000000000001",
            "target_value": "person@example.test" if target_type == "email" else "synthetic-user",
            "target_type": target_type,
        }
        run = {
            "id": "run-1", "state": "completed", "profile": "standard",
            "query": "synthetic-user", "query_type": "username",
            "manifest_json": '{"sha256":"def456","sites":[]}',
            "started_at": "2026-11-13T17:59:00+00:00",
            "completed_at": "2026-11-13T18:00:00+00:00", "limitation": "",
        }
        checks = checks if checks is not None else [
            check("c1", "github", "found"),
            check("c2", "gitlab", "not_found"),
            check("c3", "reddit", "blocked"),
            check("c4", "tiktok", "error"),
            check("c5", "threads", "inconclusive"),
            check("c6", "steam", "inconclusive", attempted=False),
        ]
        return build_case_file(order, run, checks, "report-1", 1)

    def test_summary_reconciles_with_underlying_checks(self):
        report = self.make_report()
        summary = report["summary"]
        self.assertEqual(summary["selected_checks"], 6)
        self.assertEqual(summary["attempted_checks"], 5)
        self.assertEqual(summary["skipped_checks"], 1)
        self.assertEqual(summary["resolved_checks"], 2)
        self.assertEqual(summary["unresolved_checks"], 4)
        self.assertEqual(summary["found_profiles"], 1)
        self.assertEqual(summary["found_profiles"], len(report["findings"]))
        validate_case_file(report)

    def test_found_finding_links_to_evidence(self):
        report = self.make_report()
        self.assertEqual(report["findings"][0]["evidence_ids"], ["c1"])
        self.assertEqual(report["findings"][0]["evidence_label"], "Profile observed")
        self.assertNotIn("confidence", report["findings"][0])

    def test_unresolved_and_skipped_are_not_negative(self):
        report = self.make_report()
        self.assertEqual({item["id"] for item in report["unresolved_checks"]},
                         {"c3", "c4", "c5", "c6"})
        self.assertNotIn("not_found", {item["outcome"] for item in report["unresolved_checks"]})

    def test_email_prefix_is_candidate_not_ownership(self):
        report = self.make_report(target_type="email")
        self.assertEqual(report["leads"][0]["label"], EMAIL_DERIVATION_LABEL)
        self.assertEqual(report["leads"][0]["type"], "candidate_username")
        self.assertNotIn("ownership", report["summary"])

    def test_shared_username_is_tentative_relationship(self):
        report = self.make_report([
            check("c1", "github", "found"), check("c2", "gitlab", "found"),
        ])
        self.assertEqual(len(report["relationships"]), 1)
        relationship = report["relationships"][0]
        self.assertEqual(relationship["type"], "shared_username")
        self.assertTrue(relationship["tentative"])
        self.assertEqual(set(relationship["evidence_ids"]), {"c1", "c2"})

    def test_blocked_rescan_does_not_claim_profile_deleted(self):
        old = self.make_report([check("c1", "github", "found")])
        new = self.make_report([check("c2", "github", "blocked")])
        comparison = compare_reports(old, new)
        self.assertEqual(comparison["changes"][0]["type"], "previously_observed_now_unresolved")


if __name__ == "__main__":
    unittest.main()
