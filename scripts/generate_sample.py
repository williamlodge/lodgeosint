#!/usr/bin/env python3
"""Generate the public, entirely synthetic case-file sample in all formats."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.case_pdf import build_case_pdf
from app.casefile import build_case_file
from app.exports import report_csv


def check(number, site, outcome, attempted=True):
    return {
        "id": f"synthetic-check-{number}", "site": site, "category": "developer" if number < 4 else "social",
        "outcome": outcome, "attempted": attempted, "skip_reason": "" if attempted else "job_budget_exhausted",
        "requested_url": f"https://{site}.example/synthetic-observer" if attempted else "",
        "final_url": "", "http_status": 200 if outcome == "found" else (429 if outcome == "blocked" else None),
        "reason": {
            "found": "Synthetic positive profile indicators observed.",
            "not_found": "Synthetic explicit missing-account response.",
            "blocked": "Synthetic rate-limit response; no account conclusion.",
            "error": "Synthetic timeout; no account conclusion.",
            "inconclusive": "The synthetic job budget ended before this check.",
        }[outcome],
        "evidence_excerpt": "Synthetic fixture only — no real person or account is represented.",
        "collected_at": "2026-11-13T18:00:00+00:00",
        "evidence_hash": f"{number:064x}", "review_status": "unreviewed",
        "observations": [{"adapter": "synthetic-fixture", "adapter_version": "1.0.0",
                          "rules_hash": "a" * 64, "outcome": outcome,
                          "reason": "Deterministic synthetic observation."}],
        "experimental": False,
    }


def main():
    checks = [
        check(1, "github", "found"), check(2, "gitlab", "found"),
        check(3, "wikipedia", "not_found"), check(4, "example-social", "blocked"),
        check(5, "example-video", "error"), check(6, "example-community", "inconclusive", False),
    ]
    order = {"order_uuid": "00000000-0000-4000-8000-00000000sample".replace("sample", "0001"),
             "target_value": "synthetic-observer", "target_type": "username"}
    run = {"id": "synthetic-run-1", "state": "partial", "profile": "standard",
           "query": "synthetic-observer", "query_type": "username",
           "manifest_json": json.dumps({"sha256": "b" * 64, "sites": [item["site"] for item in checks]}),
           "started_at": "2026-11-13T17:59:00+00:00", "completed_at": "2026-11-13T18:00:00+00:00",
           "limitation": "Synthetic partial run: one check was not attempted."}
    report = build_case_file(order, run, checks, "synthetic-report-1", 1)
    (ROOT / "docs" / "synthetic-sample.json").write_text(json.dumps(report, indent=2) + "\n")
    (ROOT / "sample-lodgeosint.json").write_text(json.dumps(report, indent=2) + "\n")
    (ROOT / "sample-lodgeosint.csv").write_text(report_csv(report))
    build_case_pdf(report, ROOT / "sample-lodgeosint.pdf")
    print(json.dumps(report["summary"], indent=2))


if __name__ == "__main__":
    main()
