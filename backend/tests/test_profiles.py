import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from app import config, modules_curated
from app.profiles import profile_manifest, profile_sites, site_key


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
        self.assertTrue({site.name for site in experimental}.issubset(
            {"reddit", "tiktok", "threads", "steam", "roblox"}))
        keys = [site_key(site.name) for site in extended]
        self.assertEqual(len(keys), len(set(keys)), "a site must never be scanned twice")

    def test_maigret_sites_come_only_from_the_approved_snapshot(self):
        snapshot = {"engines": {}, "tags": [], "sites": {
            "Medium": {"tags": ["blog"]},
            "GitHub": {"tags": ["coding"]},          # Tier A already covers it
            "Twitter": {"tags": ["social"]},         # same destination as Tier A "x"
            "Broken": {"tags": ["social"], "disabled": True},
        }}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "snap.json"
            path.write_text(json.dumps(snapshot))
            with mock.patch.object(config, "MAIGRET_DB", str(path)):
                standard = profile_sites("standard")
                manifest = profile_manifest("standard")
        maigret = [site for site in standard if site.adapters == ("maigret",)]
        self.assertEqual([(site.name, site.category) for site in maigret], [("Medium", "community")])
        self.assertIn("maigret_snapshot_sha256", manifest)
        self.assertEqual(len(standard), len(modules_curated.TIER_A_FLAT) + 1)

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
