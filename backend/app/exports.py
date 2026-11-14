"""Documented CSV export derived only from a canonical report version."""
import csv
import io

COLUMNS = [
    "case_id", "report_id", "report_version", "report_created_at", "scan_run_id",
    "scan_profile", "scan_started_at", "scan_completed_at", "check_id", "site",
    "category", "outcome", "attempted", "skip_reason", "requested_url", "final_url",
    "http_status", "detection_reason", "evidence_excerpt", "evidence_sha256",
    "review_status", "collected_at", "experimental",
]


def csv_cell(value):
    if value is None:
        return ""
    if isinstance(value, bool):
        value = "true" if value else "false"
    text = str(value)
    if text.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + text
    return text


def report_csv(report):
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=COLUMNS, lineterminator="\r\n")
    writer.writeheader()
    for check in report["checks"]:
        row = {
            "case_id": report["case"]["id"],
            "report_id": report["report_version"]["id"],
            "report_version": report["report_version"]["version"],
            "report_created_at": report["report_version"]["created_at"],
            "scan_run_id": report["scan_run"]["id"],
            "scan_profile": report["scan_run"]["profile"],
            "scan_started_at": report["scan_run"]["started_at"],
            "scan_completed_at": report["scan_run"]["completed_at"],
            "check_id": check["id"], "site": check["site"], "category": check["category"],
            "outcome": check["outcome"], "attempted": check["attempted"],
            "skip_reason": check.get("skip_reason", ""),
            "requested_url": check.get("requested_url", ""), "final_url": check.get("final_url", ""),
            "http_status": check.get("http_status"), "detection_reason": check.get("reason", ""),
            "evidence_excerpt": check.get("evidence_excerpt", ""),
            "evidence_sha256": check.get("evidence_hash", ""),
            "review_status": check.get("review_status", "unreviewed"),
            "collected_at": check.get("collected_at", ""),
            "experimental": check.get("experimental", False),
        }
        writer.writerow({key: csv_cell(row.get(key, "")) for key in COLUMNS})
    return output.getvalue()
