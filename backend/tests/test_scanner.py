import asyncio
import time
import unittest

from app.scanner import ScanBudget, ScanRunner, SiteSpec


class FakeAdapter:
    name = "fixture"
    version = "1.0.0"
    rules_hash = "abc123"

    def __init__(self, behavior):
        self.behavior = behavior
        self.active = 0
        self.max_active = 0
        self.calls = []

    async def check(self, site, username, timeout):
        self.calls.append(site.name)
        self.active += 1
        self.max_active = max(self.max_active, self.active)
        try:
            return await self.behavior(site, username, timeout)
        finally:
            self.active -= 1


class ScannerRunnerTests(unittest.TestCase):
    def test_profile_records_exact_sites_and_snapshot(self):
        runner = ScanRunner(FakeAdapter(lambda site, username, timeout: {
            "adapter_status": "Not Found", "http_status": 404,
        }))
        sites = [SiteSpec("one", "test"), SiteSpec("two", "test")]
        checks = asyncio.run(runner.run(sites, "synthetic-user", ScanBudget(10, 10)))
        self.assertEqual([check["site"] for check in checks], ["one", "two"])
        self.assertTrue(all(check["attempted"] for check in checks))
        self.assertTrue(all(check["adapter_version"] == "1.0.0" for check in checks))
        self.assertTrue(all(check["rules_hash"] == "abc123" for check in checks))

    def test_total_budget_marks_unattempted_checks(self):
        async def slow(site, username, timeout):
            await asyncio.sleep(0.2)
            return {"adapter_status": "Not Found", "http_status": 404}

        runner = ScanRunner(FakeAdapter(slow), concurrency=1)
        sites = [SiteSpec(str(i), "test") for i in range(4)]
        started = time.monotonic()
        checks = asyncio.run(runner.run(sites, "synthetic-user", ScanBudget(0.05, 10)))
        self.assertLess(time.monotonic() - started, 0.3)
        self.assertEqual(len(checks), 4)
        self.assertTrue(any(not check["attempted"] for check in checks))

    def test_cancellation_stops_starting_new_checks(self):
        async def slow(site, username, timeout):
            await asyncio.sleep(0.03)
            return {"adapter_status": "Not Found", "http_status": 404}

        runner = ScanRunner(FakeAdapter(slow), concurrency=1)
        budget = ScanBudget(10, 10, should_cancel=lambda: True)
        checks = asyncio.run(runner.run(
            [SiteSpec("one", "test"), SiteSpec("two", "test")],
            "synthetic-user", budget,
        ))
        self.assertFalse(any(check["attempted"] for check in checks))
        self.assertTrue(all(check["skip_reason"] == "cancelled" for check in checks))

    def test_per_destination_concurrency_is_bounded(self):
        async def slow(site, username, timeout):
            await asyncio.sleep(0.02)
            return {"adapter_status": "Not Found", "http_status": 404}

        adapter = FakeAdapter(slow)
        runner = ScanRunner(adapter, concurrency=4, per_destination=1)
        sites = [SiteSpec(f"site-{i}", "test", destination="same") for i in range(4)]
        asyncio.run(runner.run(sites, "synthetic-user", ScanBudget(10, 10)))
        self.assertEqual(adapter.max_active, 1)

    def test_adapter_exception_is_error_not_not_found(self):
        async def crash(site, username, timeout):
            raise ValueError("synthetic failure")

        runner = ScanRunner(FakeAdapter(crash))
        check = asyncio.run(runner.run(
            [SiteSpec("broken", "test")], "synthetic-user", ScanBudget(10, 10),
        ))[0]
        self.assertEqual(check["outcome"], "error")
        self.assertNotIn("synthetic-user", check["reason"])


if __name__ == "__main__":
    unittest.main()
