"""Canonical, versioned case-file schema shared by web, PDF, CSV, and JSON."""
import itertools
import json
from datetime import datetime, timezone

SCHEMA_VERSION = "1.0"
EMAIL_DERIVATION_LABEL = (
    "Candidate username derived from the email address; no account ownership connection established."
)


def _dict(value):
    return dict(value) if not isinstance(value, dict) else dict(value)


def _json(value, default):
    if isinstance(value, str):
        try:
            return json.loads(value)
        except json.JSONDecodeError:
            return default
    return value if value is not None else default


def _public_check(check):
    value = _dict(check)
    value["observations"] = _json(value.get("observations"), [])
    value["attempted"] = bool(value["attempted"])
    value["experimental"] = bool(value.get("experimental", False))
    value["reason"] = value.get("reason", value.get("detection_reason", ""))
    return value


def build_case_file(order, run, checks, report_id, version):
    order, run = _dict(order), _dict(run)
    checks = [_public_check(check) for check in checks]
    manifest = _json(run.get("manifest_json"), {})
    attempted = [check for check in checks if check["attempted"]]
    skipped = [check for check in checks if not check["attempted"]]
    found = [check for check in checks if check["outcome"] == "found"]
    not_found = [check for check in checks if check["outcome"] == "not_found"]
    unresolved = [check for check in checks if check["outcome"] not in ("found", "not_found")]
    state = run["state"]
    if skipped and state == "completed":
        state = "partial"
    created_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    findings = [{
        "id": f"finding-{check['id']}",
        "site": check["site"],
        "category": check["category"],
        "profile_url": check["final_url"] or check["requested_url"],
        "evidence_label": "Profile observed",
        "evidence_ids": [check["id"]],
        "review_status": check["review_status"],
        "collected_at": check["collected_at"],
    } for check in found]
    leads = []
    if order["target_type"] in ("email", "both") and "@" in order["target_value"]:
        leads.append({
            "id": f"lead-{run['id']}-local-part",
            "type": "candidate_username",
            "value": run["query"],
            "label": EMAIL_DERIVATION_LABEL,
            "evidence_ids": [],
        })
    relationships = []
    # Every found profile shares the queried username, so pairs add nothing past a
    # handful; with hundreds of sites they would fill pages (n*(n-1)/2 entries).
    if len(found) <= 6:
        for left, right in itertools.combinations(found, 2):
            relationships.append({
                "id": f"relationship-{left['id']}-{right['id']}",
                "type": "shared_username",
                "source_check_id": left["id"],
                "target_check_id": right["id"],
                "label": "Profiles share a username; this does not establish common ownership.",
                "tentative": True,
                "evidence_ids": [left["id"], right["id"]],
            })
    limitations = [
        "Matching usernames do not establish that accounts belong to the same person.",
        "Not found applies only to this exact query, site, and collection time.",
        "Blocked, errored, inconclusive, and skipped checks are not negative results.",
        "Evidence hashes can detect changes to stored content; they do not independently prove authenticity or collection time.",
    ]
    if unresolved:
        limitations.append(f"{len(unresolved)} checks did not produce a resolved account outcome.")
    if any(check["experimental"] for check in checks):
        limitations.append("Extended-profile experimental sites are labeled and are not part of Standard coverage.")
    adapters = {}
    for check in checks:
        for observation in check["observations"]:
            key = observation.get("adapter", "unknown")
            adapters[key] = {
                "version": observation.get("adapter_version", "unknown"),
                "rules_hash": observation.get("rules_hash", ""),
            }
    report = {
        "schema_version": SCHEMA_VERSION,
        "report_version": {"id": report_id, "version": version, "created_at": created_at},
        "case": {
            "id": order["order_uuid"],
            "reference": order["order_uuid"][:8].upper(),
            "submitted_query": order["target_value"],
            "query_type": order["target_type"],
        },
        "scan_run": {
            "id": run["id"], "state": state, "profile": run["profile"],
            "query": run["query"], "query_type": run.get("query_type", "username"),
            "started_at": run["started_at"], "completed_at": run.get("completed_at"),
            "site_definition_sha256": manifest.get("sha256", ""),
            "adapters": adapters,
            "limitation": run.get("limitation", ""),
        },
        "summary": {
            "selected_checks": len(checks),
            "attempted_checks": len(attempted),
            "skipped_checks": len(skipped),
            "resolved_checks": len(found) + len(not_found),
            "unresolved_checks": len(unresolved),
            "found_profiles": len(found),
            "not_found_checks": len(not_found),
            "blocked_checks": sum(check["outcome"] == "blocked" for check in checks),
            "error_checks": sum(check["outcome"] == "error" for check in checks),
            "inconclusive_checks": sum(check["outcome"] == "inconclusive" for check in checks),
        },
        "findings": findings,
        "leads": leads,
        "checks": checks,
        "unresolved_checks": unresolved,
        "relationships": relationships,
        "limitations": limitations,
        "methodology": {
            "outcome_definitions": {
                "found": "Positive public-profile indicators were observed.",
                "not_found": "An explicit missing-account response was observed.",
                "blocked": "The destination rate-limited or challenged the check.",
                "error": "The check failed or timed out; no account conclusion was available.",
                "inconclusive": "The available response was ambiguous or observations disagreed.",
            },
            "identity_notice": "Account existence is not identity attribution.",
            "review_notice": "Human reviewed appears only after a recorded reviewer decision.",
        },
    }
    validate_case_file(report)
    return report


def validate_case_file(report):
    checks = report["checks"]
    summary = report["summary"]
    assert summary["selected_checks"] == len(checks), "selected count does not reconcile"
    assert summary["attempted_checks"] == sum(check["attempted"] for check in checks)
    assert summary["skipped_checks"] == sum(not check["attempted"] for check in checks)
    assert summary["found_profiles"] == sum(check["outcome"] == "found" for check in checks)
    assert summary["not_found_checks"] == sum(check["outcome"] == "not_found" for check in checks)
    assert summary["unresolved_checks"] == sum(
        check["outcome"] not in ("found", "not_found") for check in checks)
    check_ids = {check["id"] for check in checks}
    assert len(check_ids) == len(checks), "evidence IDs must be unique"
    for finding in report["findings"]:
        assert finding["evidence_ids"] and set(finding["evidence_ids"]) <= check_ids
    for relationship in report["relationships"]:
        assert relationship["evidence_ids"] and set(relationship["evidence_ids"]) <= check_ids
    return True


def compare_reports(previous, current):
    old = {check["site"]: check for check in previous["checks"]}
    new = {check["site"]: check for check in current["checks"]}
    changes = []
    for site in sorted(set(old) | set(new)):
        before, after = old.get(site), new.get(site)
        if not before:
            if after["outcome"] == "found":
                changes.append({"site": site, "type": "newly_observed_profile",
                                "previous_outcome": None, "current_outcome": "found"})
            continue
        if not after:
            changes.append({"site": site, "type": "not_checked_in_current_version",
                            "previous_outcome": before["outcome"], "current_outcome": None})
            continue
        if before["outcome"] == after["outcome"]:
            if before["outcome"] == "found":
                old_fields = before.get("enrichment", {})
                new_fields = after.get("enrichment", {})
                if old_fields != new_fields:
                    changes.append({"site": site, "type": "public_field_changed",
                                    "previous_outcome": "found", "current_outcome": "found"})
                else:
                    changes.append({"site": site, "type": "still_observed",
                                    "previous_outcome": "found", "current_outcome": "found"})
            continue
        if after["outcome"] == "found":
            change_type = "newly_observed_profile"
        elif before["outcome"] == "found" and after["outcome"] == "not_found":
            change_type = "profile_now_explicitly_reported_absent"
        elif before["outcome"] == "found":
            change_type = "previously_observed_now_unresolved"
        else:
            change_type = "outcome_changed"
        changes.append({"site": site, "type": change_type,
                        "previous_outcome": before["outcome"],
                        "current_outcome": after["outcome"]})
    return {
        "previous_report_id": previous["report_version"]["id"],
        "current_report_id": current["report_version"]["id"],
        "changes": changes,
        "identity_notice": "Changes describe observations, not account ownership or deletion unless explicitly absent.",
    }
