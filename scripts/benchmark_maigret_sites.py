#!/usr/bin/env python3
"""Benchmark Maigret sites one by one and write the approved snapshot the paid scan uses.

Every candidate site is checked three times through the same adapter and
normalization path as a paid order:

  1. the site's own known-taken username (Maigret's usernameClaimed) -> must be found
  2. the site's own known-free username (usernameUnclaimed)          -> must be not_found
  3. a fresh random handle that exists nowhere                       -> must be not_found

Only sites that pass all three are written to the approved snapshot. A site
that blocks, errors, times out or gives any ambiguous answer is left out; it
is not counted as a pass. Sites Tier A already covers through user-scanner are
skipped so one site is never reported twice.

Usage (from the repo root, inside a venv with maigret installed):
  python scripts/benchmark_maigret_sites.py --top 800
"""
import argparse
import asyncio
import json
import random
import re
import string
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app import modules_curated  # noqa: E402
from app.adapters import MaigretAdapter  # noqa: E402
from app.outcomes import normalize_observation  # noqa: E402
from app.profiles import TIER_A_DUPLICATES  # noqa: E402
from app.scanner import SiteSpec  # noqa: E402

EXCLUDED_TAGS = {"porn", "gambling", "hacking"}
DEFAULT_SNAPSHOT = ROOT / "backend" / "app" / "maigret_sites.json"
DEFAULT_REPORT = ROOT / "docs" / "maigret-site-benchmark.json"


def key(name):
    return re.sub(r"[^a-z0-9]", "", name.lower())


def random_handle():
    return "lo" + "".join(random.choices(string.ascii_lowercase + string.digits, k=12))


async def observe(adapter, site, username, timeout):
    try:
        raw = await asyncio.wait_for(adapter.check(site, username, timeout), timeout + 5)
    except Exception as exc:  # the benchmark records failures, it never raises on them
        return {"outcome": "error", "reason": f"{type(exc).__name__}"}
    normalized = normalize_observation(
        raw.get("adapter_status", ""), raw.get("reason", ""), raw.get("http_status"),
        raw.get("requested_url", ""), raw.get("final_url", ""), raw.get("evidence_excerpt", ""),
        raw.get("positive_profile", False), raw.get("response_format", "expected"))
    return {"outcome": normalized["outcome"], "reason": normalized["reason"],
            "http_status": raw.get("http_status")}


async def bench_site(adapter, entry, timeout, semaphore):
    site = SiteSpec(name=entry["name"], category=entry["category"], adapters=("maigret",))
    expected = (("claimed", entry["claimed"], "found"),
                ("unclaimed", entry["unclaimed"], "not_found"),
                ("random", random_handle(), "not_found"))
    async with semaphore:
        checks = []
        for label, handle, want in expected:
            started = time.monotonic()
            result = await observe(adapter, site, handle, timeout)
            result.update({"control": label, "handle": handle, "expected": want,
                           "seconds": round(time.monotonic() - started, 2)})
            checks.append(result)
            if result["outcome"] != want:
                break  # one miss disqualifies the site; skip the remaining requests
    passed = len(checks) == 3 and all(c["outcome"] == c["expected"] for c in checks)
    return {**{k: entry[k] for k in ("name", "category", "rank", "tags")},
            "passed": passed, "checks": checks}


def candidates(raw_sites, database, top):
    covered = {key(name) for name in modules_curated.TIER_A_FLAT}
    ranked = database.ranked_sites_dict(top=top, disabled=False, excluded_tags=sorted(EXCLUDED_TAGS))
    picked, skipped = [], []
    for name, site in ranked.items():
        raw = raw_sites.get(name, {})
        if key(name) in covered or name in TIER_A_DUPLICATES:
            skipped.append({"name": name, "reason": "covered by Tier A"})
            continue
        if not site.username_claimed or not site.username_unclaimed:
            skipped.append({"name": name, "reason": "no claimed/unclaimed control usernames"})
            continue
        if raw.get("source"):
            skipped.append({"name": name, "reason": "third-party mirror of another site"})
            continue
        tags = list(site.tags or [])
        picked.append({"name": name, "rank": site.alexa_rank if site.alexa_rank < sys.maxsize else None,
                       "tags": tags, "category": category_for(tags),
                       "claimed": site.username_claimed, "unclaimed": site.username_unclaimed})
    return picked, skipped


CATEGORY_MAP = (
    ("coding", "dev"), ("tech", "dev"), ("social", "social"), ("photo", "creative"),
    ("art", "creative"), ("design", "creative"), ("music", "music"), ("video", "entertainment"),
    ("streaming", "entertainment"), ("movies", "entertainment"), ("gaming", "gaming"),
    ("blog", "community"), ("forum", "community"), ("discussion", "community"),
    ("education", "learning"), ("finance", "finance"), ("crypto", "finance"),
    ("shopping", "shopping"), ("dating", "dating"), ("business", "other"),
)


def category_for(tags):
    for tag, category in CATEGORY_MAP:
        if tag in tags:
            return category
    return "other"


async def main_async(args):
    package_db = Path(__import__("maigret").__file__).parent / "resources" / "data.json"
    source = Path(args.source or package_db)
    raw = json.loads(source.read_text())
    adapter = MaigretAdapter(source)
    picked, skipped = candidates(raw["sites"], adapter.database, args.top)
    print(f"{len(picked)} candidates, {len(skipped)} skipped", flush=True)

    semaphore = asyncio.Semaphore(args.concurrency)
    started = time.monotonic()
    tasks = [asyncio.create_task(bench_site(adapter, entry, args.timeout, semaphore))
             for entry in picked]
    results = []
    for index, task in enumerate(asyncio.as_completed(tasks), 1):
        results.append(await task)
        if index % 50 == 0:
            print(f"  {index}/{len(tasks)} done, {sum(r['passed'] for r in results)} passing", flush=True)
    results.sort(key=lambda r: (r["rank"] is None, r["rank"] or 0, r["name"]))
    approved = [r for r in results if r["passed"]]

    snapshot = {"engines": raw.get("engines", {}), "tags": raw.get("tags", []),
                "sites": {r["name"]: raw["sites"][r["name"]] for r in approved}}
    snapshot_path = Path(args.snapshot)
    snapshot_path.write_text(json.dumps(snapshot, indent=1, sort_keys=True, ensure_ascii=False) + "\n")

    failures = {}
    for r in results:
        if not r["passed"]:
            last = r["checks"][-1]
            failures[f"{last['control']}->{last['outcome']}"] = \
                failures.get(f"{last['control']}->{last['outcome']}", 0) + 1
    report = {
        "type": "maigret-per-site-benchmark",
        "run_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "maigret_version": adapter.version,
        "source_rules_sha256": adapter.rules_hash,
        "top": args.top, "excluded_tags": sorted(EXCLUDED_TAGS),
        "wall_seconds": round(time.monotonic() - started, 1),
        "candidates": len(picked), "approved": len(approved),
        "rejections_by_first_miss": dict(sorted(failures.items())),
        "method": ("Each site: its own known-taken username must be found, its own known-free "
                   "username and a fresh random handle must both be not found. Blocked, error, "
                   "timeout or ambiguous answers reject the site."),
        "skipped": skipped, "results": results,
    }
    Path(args.report).write_text(json.dumps(report, indent=1, ensure_ascii=False) + "\n")
    print(f"approved {len(approved)}/{len(picked)} in {report['wall_seconds']}s")
    print("rejections:", report["rejections_by_first_miss"])


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--top", type=int, default=800, help="Maigret's top-N ranked sites to try")
    parser.add_argument("--source", help="Maigret data.json to test (default: the installed package's)")
    parser.add_argument("--snapshot", default=str(DEFAULT_SNAPSHOT))
    parser.add_argument("--report", default=str(DEFAULT_REPORT))
    parser.add_argument("--timeout", type=int, default=12)
    parser.add_argument("--concurrency", type=int, default=16)
    args = parser.parse_args()
    asyncio.run(main_async(args))


if __name__ == "__main__":
    main()
