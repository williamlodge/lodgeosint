"""Operator CLI; every action requires LODL_ADMIN_TOKEN in the local environment."""
import argparse
import json
import sys

from . import config
from .case_pdf import build_case_pdf
from .casefile import build_case_file
from .db import DB
from .profiles import profile_manifest


def review_and_version(db, check_id, reviewer, decision, note=""):
    check = db.conn.execute("SELECT * FROM site_checks WHERE id=?", (check_id,)).fetchone()
    if not check:
        raise ValueError("site check not found")
    db.record_review(check_id, reviewer, decision, note)
    order = db.get_order_by_id(check["order_id"])
    run = db.get_scan_run(check["run_id"])
    report = build_case_file(order, run, db.checks_for_run(run["id"]), "", 0)
    version = db.create_report_version(order["id"], run["id"], report)
    report["report_version"] = dict(version)
    output = build_case_pdf(report, config.REPORTS_DIR / f"report_{version['id']}.pdf")
    db.conn.execute("UPDATE orders SET report_path=? WHERE id=?", (str(output), order["id"]))
    db.conn.commit()
    return version


def _order(db, order_uuid):
    order = db.get_order(order_uuid.strip())
    if not order:
        raise ValueError("order not found")
    return order


def run(args):
    db = DB()
    try:
        if args.command == "status":
            counts = db.conn.execute(
                "SELECT status, COUNT(*) AS n FROM orders GROUP BY status ORDER BY status").fetchall()
            payload = {
                "queue": {row["status"]: row["n"] for row in counts},
                "delivery_failures": len(db.delivery_failures()),
                "latest_scan_completion": db.conn.execute(
                    "SELECT MAX(completed_at) AS value FROM scan_runs").fetchone()["value"],
                "active_leases": db.conn.execute(
                    "SELECT COUNT(*) AS n FROM orders WHERE status IN ('running','rendering')").fetchone()["n"],
            }
            print(json.dumps(payload, indent=2))
        elif args.command == "profiles":
            print(json.dumps([profile_manifest(name) for name in ("quick", "standard", "extended")], indent=2))
        elif args.command == "adapters":
            flags_path = config.DATA_DIR / "module_flags.json"
            flags = json.loads(flags_path.read_text()) if flags_path.exists() else {"excluded": []}
            health = [dict(row) for row in db.conn.execute(
                "SELECT site, checked_at, verdict, detail FROM module_health ORDER BY id DESC LIMIT 100")]
            print(json.dumps({"quarantined": flags.get("excluded", []), "recent_health": health}, indent=2))
        elif args.command == "delivery":
            print(json.dumps([dict(row) for row in db.delivery_failures()], indent=2))
        elif args.command in ("cancel", "retry", "rescan", "revoke", "delete"):
            order = _order(db, args.order_uuid)
            if args.command == "cancel":
                changed = db.request_cancel(args.order_uuid)
                action = "order.cancelled"
            elif args.command in ("retry", "rescan"):
                changed = db.rescan_order(args.order_uuid)
                action = "order.requeued"
            elif args.command == "revoke":
                db.revoke_order_access(order["id"])
                changed, action = True, "access.revoked"
            else:
                if args.confirm != args.order_uuid:
                    raise ValueError("deletion requires --confirm with the exact order UUID")
                db.revoke_order_access(order["id"])
                db.delete_investigation(order["id"])
                changed, action = True, "investigation.deleted"
            if not changed:
                raise ValueError("order state does not allow that action")
            db.audit(action, "admin-cli", order["id"])
            print(json.dumps({"ok": True, "action": action}))
        elif args.command == "review":
            version = review_and_version(db, args.check_id, args.reviewer, args.decision, args.note)
            print(json.dumps({"ok": True, "report_id": version["id"], "version": version["version"]}))
    finally:
        db.close()


def main():
    parser = argparse.ArgumentParser(prog="python -m app.admin")
    parser.add_argument("command", choices=(
        "status", "profiles", "adapters", "delivery", "cancel", "retry", "rescan",
        "revoke", "delete", "review"))
    parser.add_argument("order_uuid", nargs="?")
    parser.add_argument("--confirm")
    parser.add_argument("--check-id")
    parser.add_argument("--reviewer")
    parser.add_argument("--decision", choices=("found", "not_found", "inconclusive"))
    parser.add_argument("--note", default="")
    args = parser.parse_args()
    if not config.ADMIN_TOKEN or config.ADMIN_TOKEN == "change-me-in-env":
        parser.error("LODL_ADMIN_TOKEN must be set to a non-default value")
    if args.command in ("cancel", "retry", "rescan", "revoke", "delete") and not args.order_uuid:
        parser.error("order UUID required")
    if args.command == "review" and not (args.check_id and args.reviewer and args.decision):
        parser.error("review requires --check-id, --reviewer, and --decision")
    try:
        run(args)
    except (ValueError, OSError) as exc:
        print(f"admin action failed: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
