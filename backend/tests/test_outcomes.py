import unittest

from app.outcomes import normalize_observation, reconcile_observations


class OutcomeNormalizationTests(unittest.TestCase):
    def test_http_200_alone_is_not_found(self):
        result = normalize_observation("Found", http_status=200)
        self.assertEqual(result["outcome"], "inconclusive")
        self.assertIn("positive profile", result["reason"])

    def test_explicit_profile_indicator_is_found(self):
        result = normalize_observation(
            "Found", http_status=200, positive_profile=True,
            requested_url="https://example.test/user/alice",
        )
        self.assertEqual(result["outcome"], "found")

    def test_soft_404_without_positive_profile_is_not_found(self):
        result = normalize_observation(
            "Found", http_status=200, positive_profile=False,
            body_excerpt="Sorry, this page isn't available. The user may not exist.",
        )
        self.assertEqual(result["outcome"], "not_found")

    def test_login_redirect_is_not_found_evidence(self):
        result = normalize_observation(
            "Found", http_status=200, positive_profile=True,
            requested_url="https://example.test/alice",
            final_url="https://example.test/accounts/login/",
        )
        self.assertEqual(result["outcome"], "inconclusive")

    def test_captcha_is_blocked(self):
        result = normalize_observation(
            "Not Found", http_status=403, body_excerpt="Please complete the CAPTCHA",
        )
        self.assertEqual(result["outcome"], "blocked")

    def test_timeout_is_error(self):
        result = normalize_observation("Error", reason="connection timed out")
        self.assertEqual(result["outcome"], "error")

    def test_rate_limit_is_blocked(self):
        result = normalize_observation("Error", http_status=429, reason="too many requests")
        self.assertEqual(result["outcome"], "blocked")

    def test_definitive_not_found(self):
        result = normalize_observation("Not Found", http_status=404)
        self.assertEqual(result["outcome"], "not_found")

    def test_unexpected_success_format_is_inconclusive(self):
        result = normalize_observation(
            "Found", http_status=200, positive_profile=True,
            body_excerpt="{\",", response_format="unexpected",
        )
        self.assertEqual(result["outcome"], "inconclusive")

    def test_cloudflare_brand_on_real_profile_is_not_a_challenge(self):
        body = "Alice's profile. Performance & security by Cloudflare. Discussing rate limit design."
        result = normalize_observation(
            "Found", http_status=200, positive_profile=True, body_excerpt=body,
        )
        self.assertEqual(result["outcome"], "found")

    def test_actual_cloudflare_challenge_is_blocked(self):
        result = normalize_observation(
            "Found", http_status=503, positive_profile=True,
            body_excerpt="<title>Just a moment...</title><div id='cf-chl-widget'>",
        )
        self.assertEqual(result["outcome"], "blocked")

    def test_captcha_form_is_blocked(self):
        result = normalize_observation(
            "Found", http_status=200, positive_profile=True,
            body_excerpt="<form class='captcha-form'><div class='g-recaptcha'></div></form>",
        )
        self.assertEqual(result["outcome"], "blocked")

    def test_absence_phrase_in_real_bio_conflicts_instead_of_erasing(self):
        result = normalize_observation(
            "Found", http_status=200, positive_profile=True,
            body_excerpt="Bio: 404 page not found enthusiast and photographer",
        )
        self.assertEqual(result["outcome"], "inconclusive")
        self.assertIn("conflicts", result["reason"])

    def test_per_site_absence_signature_still_applies(self):
        result = normalize_observation(
            "Found", http_status=200, positive_profile=False,
            body_excerpt="This synthetic account is absent",
            absence_signatures=("synthetic account is absent",),
        )
        self.assertEqual(result["outcome"], "not_found")


class ScannerDisagreementTests(unittest.TestCase):
    def test_disagreement_is_preserved_and_unresolved(self):
        observations = [
            {"adapter": "one", "outcome": "found", "reason": "profile observed"},
            {"adapter": "two", "outcome": "not_found", "reason": "explicit absent"},
        ]
        result = reconcile_observations(observations)
        self.assertEqual(result["outcome"], "inconclusive")
        self.assertEqual(result["review_status"], "needs_review")
        self.assertEqual(result["observations"], observations)

    def test_agreement_does_not_create_human_review(self):
        result = reconcile_observations([
            {"adapter": "one", "outcome": "found", "reason": "profile observed"},
            {"adapter": "two", "outcome": "found", "reason": "profile observed"},
        ])
        self.assertEqual(result["outcome"], "found")
        self.assertEqual(result["review_status"], "unreviewed")

    def test_unresolved_is_never_negative(self):
        result = reconcile_observations([
            {"adapter": "one", "outcome": "blocked", "reason": "429"},
            {"adapter": "two", "outcome": "error", "reason": "timeout"},
        ])
        self.assertEqual(result["outcome"], "blocked")

    def test_secondary_failure_does_not_erase_found(self):
        for unresolved in ("blocked", "error", "inconclusive"):
            with self.subTest(unresolved=unresolved):
                observations = [
                    {"adapter": "one", "outcome": "found", "reason": "profile observed"},
                    {"adapter": "two", "outcome": unresolved, "reason": "no verdict"},
                ]
                result = reconcile_observations(observations)
                self.assertEqual(result["outcome"], "found")
                self.assertEqual(result["observations"], observations)

    def test_login_subdomain_is_authentication_wall(self):
        result = normalize_observation(
            "Found", http_status=200, positive_profile=True,
            requested_url="https://x.test/alice", final_url="https://login.x.test/session",
        )
        self.assertEqual(result["outcome"], "inconclusive")


if __name__ == "__main__":
    unittest.main()
