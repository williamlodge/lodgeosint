import unittest

from app.adapters import exact_named_site, maigret_status


class AdapterSelectionTests(unittest.TestCase):
    def test_maigret_substring_matches_are_not_accepted(self):
        candidates = {"GitHub": object(), "GitHubGist": object()}
        selected = exact_named_site(candidates, "GitHub")
        self.assertEqual(list(selected), ["GitHub"])

    def test_missing_or_disabled_site_has_no_candidate(self):
        self.assertEqual(exact_named_site({"GitHubGist": object()}, "GitHub"), {})

    def test_maigret_statuses_map_to_known_vocabulary(self):
        self.assertEqual(maigret_status("Claimed"), "Found")
        self.assertEqual(maigret_status("Available"), "Not Found")
        self.assertEqual(maigret_status("Unknown"), "error")
        self.assertEqual(maigret_status("Illegal"), "inconclusive")


if __name__ == "__main__":
    unittest.main()
