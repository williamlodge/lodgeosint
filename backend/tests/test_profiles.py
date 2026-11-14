import unittest

from app.profiles import profile_manifest, profile_sites


class ScanProfileTests(unittest.TestCase):
    def test_quick_is_smaller_validated_subset(self):
        quick = profile_sites("quick")
        standard = profile_sites("standard")
        self.assertGreater(len(quick), 0)
        self.assertLess(len(quick), len(standard))
        self.assertTrue({site.name for site in quick}.issubset(
            {site.name for site in standard}))
        self.assertFalse(any(site.experimental for site in quick))

    def test_experimental_coverage_is_extended_only(self):
        standard = profile_sites("standard")
        extended = profile_sites("extended")
        self.assertFalse(any(site.experimental for site in standard))
        experimental = [site for site in extended if site.experimental]
        self.assertEqual({site.name for site in experimental},
                         {"reddit", "tiktok", "threads", "steam", "roblox"})

    def test_manifest_is_exact_and_stable(self):
        first = profile_manifest("standard")
        second = profile_manifest("standard")
        self.assertEqual(first, second)
        self.assertEqual(len(first["sites"]), len(profile_sites("standard")))
        self.assertEqual(len(first["sha256"]), 64)

    def test_unknown_profile_fails_closed(self):
        with self.assertRaises(ValueError):
            profile_sites("everything")


if __name__ == "__main__":
    unittest.main()
