"""Paid-order scan pipeline: observations -> canonical report -> rendering."""
import asyncio
import re
from pathlib import Path

from . import config
from .adapters import MaigretAdapter, UserScannerAdapter
from .casefile import EMAIL_DERIVATION_LABEL, build_case_file
from .profiles import maigret_snapshot_path, profile_manifest, profile_sites
from .scanner import ScanBudget, ScanRunner

HANDLE_RE = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9._-]{1,39}$")


def _load_excluded():
    import json
    path = config.DATA_DIR / "module_flags.json"
    if not path.exists():
        return set()
    try:
        return set(json.loads(path.read_text()).get("excluded", []))
    except (OSError, ValueError):
        return set()


def build_adapters(sites):
    """One adapter per engine the selected sites name; Maigret loads the approved snapshot."""
    engines = {name for site in sites for name in site.adapters}
    adapters = {}
    if "user-scanner" in engines:
        adapters["user-scanner"] = UserScannerAdapter(
            [site for site in sites if "user-scanner" in site.adapters], exclude=_load_excluded())
    if "maigret" in engines:
        adapters["maigret"] = MaigretAdapter(maigret_snapshot_path())
    return adapters


def process_order(db, order, adapter=None, pdf_builder=None):
    original_target = order["target_value"]
    target = original_target
    limitation = ""
    if order["target_type"] in ("email", "both") and "@" in original_target:
        target = original_target.split("@", 1)[0]
        limitation = EMAIL_DERIVATION_LABEL + " Registration checks are disabled pending side-effect review."
    if not HANDLE_RE.match(target):
        db.finish_order(order["id"], "", ok=False, note="The submitted query has no scannable username.")
        return {"state": "failed", "checks": []}

    profile = order["scan_profile"] or config.SCAN_PROFILE
    sites = profile_sites(profile)
    manifest = profile_manifest(profile)
    if adapter is None:
        adapter = build_adapters(sites)
    run_id = db.create_scan_run(order, profile, manifest, query=target, query_type="username")
    adapter_map = adapter if isinstance(adapter, dict) else {
        name: adapter for name in {name for site in sites for name in site.adapters}
    }
    runner = ScanRunner(adapter_map, concurrency=config.CONCURRENCY,
                        per_destination=config.PER_DESTINATION_CONCURRENCY)
    budget = ScanBudget(config.JOB_TIMEOUT, max(1, len(sites) * 2),
                        should_cancel=lambda: db.is_cancelled(order["order_uuid"]))
    checks = asyncio.run(runner.run(sites, target, budget))
    missing = [name for item in adapter_map.values() for name in getattr(item, "missing", [])]
    if missing:
        by_site = {check["site"]: check for check in checks}
        for name in missing:
            by_site[name] = runner._unattempted(next(site for site in sites if site.name == name),
                                                "adapter_unavailable")
        checks = [by_site[site.name] for site in sites]

    db.clear_results(order["id"])
    for check in checks:
        db.save_site_check(run_id, order["id"], check)
        legacy_reason = f"{check['outcome']}: {check['reason']}"[:300]
        db.add_result(order["id"], check["site"], check["category"],
                      check["outcome"] == "found", check.get("final_url") or check.get("requested_url", ""),
                      legacy_reason, "unverified")
    db.conn.commit()

    if db.is_cancelled(order["order_uuid"]):
        state = "cancelled"
    elif not any(check["attempted"] for check in checks):
        state = "failed"
        limitation = (limitation + " No checks could be attempted.").strip()
    elif any(not check["attempted"] for check in checks):
        state = "partial"
    else:
        state = "completed"
    db.complete_scan_run(run_id, state, limitation)
    if state == "failed":
        db.finish_order(order["id"], "", ok=False, note=limitation, state="failed")
        return {"state": state, "checks": checks, "run_id": run_id}

    db.set_order_state(order["id"], "rendering")
    run = db.get_scan_run(run_id)
    report = build_case_file(dict(order), dict(run), checks, "", 0)
    version = db.create_report_version(order["id"], run_id, report)
    report["report_version"] = dict(version)
    rows = [dict(row) for row in db.results_for(order["id"])]
    output = Path(config.REPORTS_DIR) / f"report_{version['id']}.pdf"
    if pdf_builder is None:
        from .case_pdf import build_case_pdf
        build_case_pdf(report, output)
    else:
        pdf_builder(dict(order), rows, output, scanner_version=", ".join(
            sorted({f"{item.name} {item.version}" for item in adapter_map.values()})))
    db.finish_order(order["id"], str(output), ok=state != "failed", note=limitation, state=state)
    grant_id, access_token = db.create_access_grant(
        order["id"], version["id"], days=config.TARGET_RETENTION_DAYS)
    access_url = (f"{config.API_BASE_URL}/api/case/access?order={order['order_uuid']}"
                  f"&token={access_token}")
    db.audit("report.created", "worker", order["id"],
             {"report_id": version["id"], "grant_id": grant_id, "state": state})
    return {"state": state, "checks": checks, "run_id": run_id,
            "report_id": version["id"], "report_path": str(output), "rows": rows,
            "access_url": access_url}
