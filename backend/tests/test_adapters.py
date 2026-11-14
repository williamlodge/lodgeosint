import unittest

from app.adapters import exact_named_site


class AdapterSelectionTests(unittest.TestCase):
    def test_maigret_substring_matches_are_not_accepted(self):
        candidates = {"GitHub": object(), "GitHubGist": object()}
        selected = exact_named_site(candidates, "GitHub")
        self.assertEqual(list(selected), ["GitHub"])

    def test_missing_or_disabled_site_has_no_candidate(self):
        self.assertEqual(exact_named_site({"GitHubGist": object()}, "GitHub"), {})


if __name__ == "__main__":
    unittest.main()
