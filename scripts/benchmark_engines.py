#!/usr/bin/env python3
"""Reproducible fixture and opt-in authorized live scanner benchmark."""
import argparse
import asyncio
import json
import random
import resource
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.adapters import MaigretAdapter, UserScannerAdapter, fixture_adapter
from app.scanner import ScanBudget, ScanRunner, SiteSpec


def legacy_outcome(raw):
    status = str(raw.get("adapter_status", "")).lower()
    if status == "found":
        return "found"
    if status in ("available", "not found", "not_found"):
        return "not_found"
    return "error"


def summarize(rows):
    labeled = [row for row in rows if row["ground_truth"] in ("found", "not_found")]
    positives = [row for row in labeled if row["ground_truth"] == "found"]
    negatives = [row for row in labeled if row["ground_truth"] == "not_found"]
    tp = sum(row["outcome"] == "found" for row in positives)
    fn = sum(row["outcome"] != "found" for row in positives)
    fp = sum(row["outcome"] == "found" for row in negatives)
    tn = sum(row["outcome"] == "not_found" for row in negatives)
    return {
        "labeled_checks": len(labeled), "positive_controls": len(positives),
        "negative_controls": len(negatives), "true_positives": tp,
        "false_negatives": fn, "false_positives": fp, "true_negatives": tn,
        "precision": round(tp / (tp + fp), 4) if tp + fp else None,
        "positive_detection_rate": round(tp / (tp + fn), 4) if tp + fn else None,
        "blocked_rate": round(sum(row["outcome"] == "blocked" for row in rows) / len(rows), 4) if rows else None,
        "error_rate": round(sum(row["outcome"] == "error" for row in rows) / len(rows), 4) if rows else None,
        "inconclusive_rate": round(sum(row["outcome"] == "inconclusive" for row in rows) / len(rows), 4) if rows else None,
        "supplementary_random_checks": sum(row["ground_truth"] == "supplementary" for row in rows),
        "adapter_attempts": sum(row["adapter_attempts"] for row in rows),
        "http_requests": None,
        "request_measurement": "Adapter attempts are exact; upstream HTTP fan-out is not instrumented.",
    }


def fixture_rows():
    scenarios = {
        "known-present": ({"adapter_status": "Found", "http_status": 200, "positive_profile": True}, "found"),
        "known-absent": ({"adapter_status": "Not Found", "http_status": 404}, "not_found"),
        "soft-404": ({"adapter_status": "Found", "http_status": 200,
                      "body_excerpt": "This account doesn't exist"}, "not_found"),
        "login-redirect": ({"adapter_status": "Found", "http_status": 200, "positive_profile": True,
                            "requested_url": "https://x.test/alice", "final_url": "https://login.x.test/session"}, None),
        "captcha": ({"adapter_status": "Found", "http_status": 403,
                     "body_excerpt": "<form class='captcha-form'>", "positive_profile": True}, None),
        "rate-limit": ({"adapter_status": "Error", "http_status": 429}, None),
        "timeout": ({"adapter_status": "Error", "reason": "timed out"}, None),
        "dns-failure": ({"adapter_status": "Error", "reason": "DNS resolution failed"}, None),
        "changed-signature": ({"adapter_status": "Found", "http_status": 200,
                               "body_excerpt": "404 page not found enthusiast", "positive_profile": True}, None),
    }
    rows = []
    for name, (raw, truth) in scenarios.items():
        raw = dict(raw)
        if "body_excerpt" in raw:
            raw["evidence_excerpt"] = raw.pop("body_excerpt")
        adapter = fixture_adapter({name: {"synthetic": raw}})
        site = SiteSpec(name, "fixture", adapters=("fixture",))
        started = time.monotonic()
        budget = ScanBudget(5, 5)
        check = asyncio.run(ScanRunner(adapter).run([site], "synthetic", budget))[0]
        rows.append({"site": name, "engine": "normalized-fixture", "ground_truth": truth or "unresolved",
                     "outcome": check["outcome"], "adapter_attempts": budget.requests,
                     "elapsed_seconds": round(time.monotonic() - started, 4)})
        rows.append({"site": name, "engine": "legacy-raw-fixture", "ground_truth": truth or "unresolved",
                     "outcome": legacy_outcome(raw), "adapter_attempts": 1, "elapsed_seconds": 0})
    left = fixture_adapter({"disagreement": {"synthetic": {
        "adapter_status": "Found", "http_status": 200, "positive_profile": True}}}, version="left")
    right = fixture_adapter({"disagreement": {"synthetic": {
        "adapter_status": "Not Found", "http_status": 404}}}, version="right")
    adapters = {"left": left, "right": right}
    budget = ScanBudget(5, 5)
    check = asyncio.run(ScanRunner(adapters).run(
        [SiteSpec("disagreement", "fixture", adapters=("left", "right"))], "synthetic", budget))[0]
    rows.append({"site": "disagreement", "engine": "normalized-fixture", "ground_truth": "unresolved",
                 "outcome": check["outcome"], "adapter_attempts": budget.requests, "elapsed_seconds": 0})
    return rows


def fixture_benchmark():
    started = time.monotonic()
    rows = fixture_rows()
    engines = {}
    for engine in sorted({row["engine"] for row in rows}):
        selected = [row for row in rows if row["engine"] == engine]
        engines[engine] = summarize(selected)
        engines[engine]["per_site"] = [{key: row[key] for key in (
            "site", "ground_truth", "outcome", "adapter_attempts", "elapsed_seconds")} for row in selected]
    return engines, {
        "type": "fixture", "started_at": datetime.now(timezone.utc).isoformat(),
        "wall_seconds": round(time.monotonic() - started, 4),
        "peak_memory_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        "engines": engines,
        "notes": [
            "Fixtures test classification behavior, not live platform coverage.",
            "Random handles alone do not establish absence ground truth.",
            "Zero observed false positives in this finite set is not a universal accuracy guarantee.",
        ],
    }


LIVE_SITES = [
    ("github", "GitHub", "dev", "torvalds"),
    ("githubgist", "GitHubGist", "dev", "torvalds"),
    ("gitlab", "GitLab", "dev", "kaifcodec"),
    ("wikipedia", "Wikipedia", "community", "torvalds"),
    ("dockerhub", "Docker Hub", "dev", "kaifcodec"),
    ("devto", "DEV Community", "creator", "kaifcodec"),
]
ABSENT = "wlzqvmbrxkq93j"


def live_benchmark(maigret_db):
    started = time.monotonic()
    rng = random.Random(20261113)
    supplementary = [f"lodl-negative-{rng.getrandbits(48):012x}" for _ in range(2)]
    user_sites = [SiteSpec(local, category) for local, _, category, _ in LIVE_SITES]
    user_adapter = UserScannerAdapter(user_sites)
    maigret_adapter = MaigretAdapter(maigret_db)
    engines = {
        "legacy-user-scanner": (user_adapter, False),
        "normalized-user-scanner": (user_adapter, True),
        "normalized-maigret": (maigret_adapter, True),
    }
    rows = []
    for local, remote, category, present in LIVE_SITES:
        for handle, truth in [(present, "found"), (ABSENT, "not_found")] + [
                (value, "supplementary") for value in supplementary]:
            for engine, (adapter, normalized) in engines.items():
                site = SiteSpec(local if adapter is user_adapter else remote, category)
                budget = ScanBudget(30, 3)
                before = time.monotonic()
                if normalized:
                    check = asyncio.run(ScanRunner(adapter, concurrency=1).run([site], handle, budget))[0]
                    outcome = check["outcome"]
                else:
                    raw = asyncio.run(adapter.check(site, handle, 30))
                    outcome = legacy_outcome(raw)
                    budget.requests = 1
                rows.append({"site": local, "handle_kind": truth, "engine": engine,
                             "ground_truth": truth, "outcome": outcome,
                             "adapter_attempts": budget.requests,
                             "elapsed_seconds": round(time.monotonic() - before, 3)})
    summary = {}
    for engine in engines:
        selected = [row for row in rows if row["engine"] == engine]
        summary[engine] = summarize(selected)
        summary[engine]["per_site"] = selected
        summary[engine]["quarantine_recommended"] = sorted({
            row["site"] for row in selected
            if (row["ground_truth"] == "found" and row["outcome"] != "found")
            or (row["ground_truth"] == "not_found" and row["outcome"] == "found")})
    return summary, {
        "type": "live-authorized-controls", "started_at": datetime.now(timezone.utc).isoformat(),
        "wall_seconds": round(time.monotonic() - started, 3),
        "peak_memory_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        "sites": [local for local, _, _, _ in LIVE_SITES],
        "positive_control_accounts": {local: present for local, _, _, present in LIVE_SITES},
        "known_absent_control": ABSENT,
        "supplementary_random_handles": supplementary,
        "engines": summary,
        "notes": [
            "Public control accounts are existing project benchmark controls; no customer targets were used.",
            "A single account per platform does not validate that platform universally.",
            "Live behavior is a dated sample from this VPS, not a guarantee of future availability.",
        ],
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--live-maigret-db", help="Opt into live checks using this reviewed local snapshot")
    parser.add_argument("--output", default=str(ROOT / "docs" / "benchmark-fixtures.json"))
    args = parser.parse_args()
    if args.live_maigret_db:
        engines, report = live_benchmark(args.live_maigret_db)
    else:
        engines, report = fixture_benchmark()
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps({"output": str(output), "engines": engines}, indent=2))


if __name__ == "__main__":
    main()
