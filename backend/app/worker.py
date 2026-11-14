"""Scan queue worker — engine in library mode, Tier A list only.

Usage:
    python -m app.worker --once        # process oldest paid order (cron every 2 min)
    python -m app.worker --healthcheck # weekly control-account module check
    python -m app.worker --purge       # 90-day retention purge (cron monthly)

Cron (spec section 8):
    */2 * * * *  cd /home/admin/projects/lodgeosint-report/backend && \
        /home/admin/projects/venv-uscan/bin/python -m app.worker --once >> ../logs/worker.log 2>&1
"""
import argparse
import asyncio
import json
import re
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import config, modules_curated
from .db import DB, now

HANDLE_RE = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9._-]{1,39}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

FLAGS_PATH = config.DATA_DIR / "module_flags.json"


# ---------------------------------------------------------------- scanner --

def _setup_proxy():
    if not config.PROXY_URL:
        return
    try:
        from user_scanner.core import helpers
        url = config.PROXY_URL
        def fake_get_proxy(*a, **k):
            return url
        helpers.get_proxy = fake_get_proxy
        print(f"[worker] proxy enabled (host hidden)")
    except Exception as e:
        print(f"[worker] proxy setup failed: {e}")


def _scanner_version() -> str:
    try:
        import importlib.metadata as md
        return md.version("user-scanner")
    except Exception:
        return ""


def _load_excluded() -> set:
    if FLAGS_PATH.exists():
        try:
            return set(json.loads(FLAGS_PATH.read_text()).get("excluded", []))
        except Exception:
            pass
    return set()


def load_engine(exclude: set | None = None):
    """Returns {site: module} for Tier A minus excluded/failed-to-load."""
    try:
        import user_scanner  # noqa: F401  (confirms install)
    except ImportError:
        sys.exit("user-scanner not importable — run inside the venv-uscan virtualenv")
    mods = modules_curated.load_tier_a(scanner_root=None, exclude=exclude)
    return mods


async def scan_target(mods: dict, target: str):
    """Scan one handle across Tier A. Returns list of result dicts."""
    from user_scanner.core.engine import check

    sem = asyncio.Semaphore(config.CONCURRENCY)

    async def one(site, mod):
        async with sem:
            t0 = time.time()
            try:
                r = await asyncio.wait_for(check(mod, target),
                                           timeout=config.PER_SITE_TIMEOUT)
                status = str(getattr(r, "status", r))
                reason = str(getattr(r, "reason", "") or "")
                url = str(getattr(r, "url", "") or "")
            except asyncio.TimeoutError:
                status, reason, url = "Error", "timeout (10s cap)", ""
            except Exception as e:
                status, reason, url = "Error", f"{type(e).__name__}: {e}"[:200], ""
            return {
                "site": site,
                "category": modules_curated.TIER_A_FLAT.get(site, ""),
                "found": status.lower() == "found",
                "error": status.lower() == "error",
                "profile_url": url if status.lower() == "found" else "",
                "reason": reason,
                "elapsed": round(time.time() - t0, 1),
            }

    return list(await asyncio.gather(*[one(s, m) for s, m in mods.items()]))


# ---------------------------------------------------------------- modes --

def process_one_order(db: DB, adapter=None, pdf_builder=None, notifier=None) -> bool:
    """Claim and process one paid order without logging investigation targets."""
    _setup_proxy()
    order = db.next_pending_order()
    if not order:
        return False
    print(f"[worker] order {order['order_uuid']} attempt={order['attempt_count']} started")
    try:
        from .pipeline import process_order
        result = process_order(db, order, adapter=adapter, pdf_builder=pdf_builder)
    except Exception as exc:
        db.finish_order(order["id"], "", ok=False,
                        note=f"processing failed ({type(exc).__name__}); support can retry")
        print(f"[worker] order {order['order_uuid']} failed type={type(exc).__name__}")
        return True
    print(f"[worker] order {order['order_uuid']} state={result['state']}")
    if result["state"] in ("completed", "partial"):
        try:
            if notifier is None:
                from .notify import send_delivery
                notifier = send_delivery
            delivery_order = dict(db.get_order_by_id(order["id"]))
            delivery_order["access_url"] = result.get("access_url", "")
            notifier(delivery_order, result["rows"])
            db.record_delivery(order["id"], "report_ready", True)
        except Exception as exc:
            db.record_delivery(order["id"], "report_ready", False, type(exc).__name__)
            print(f"[worker] order {order['order_uuid']} delivery failed type={type(exc).__name__}")
    return True


def run_healthcheck(db: DB):
    """Weekly control-account check (spec section 8). Flags flip → excludes module."""
    _setup_proxy()
    mods = load_engine(exclude=set())
    if not mods:
        sys.exit("no modules loaded")

    async def run_all(target):
        return await scan_target(mods, target)

    flags = {"checked_at": now(), "excluded": [], "details": {}}
    existing = _load_excluded()

    # 1) absent handle must be found NOWHERE — a hit is a false positive
    absent = asyncio.run(run_all(modules_curated.ABSENT_HANDLE))
    for r in absent:
        if r["found"]:
            flags["excluded"].append(r["site"])
            db.record_health(r["site"], "false_positive",
                             f"claims absent handle exists: {r['profile_url']}")

    # 2) positive controls must be found
    for site, handle in modules_curated.POSITIVE_CONTROLS.items():
        mod = mods.get(site)
        if not mod:
            continue
        res = asyncio.run(scan_target({site: mod}, handle))[0]
        if not res["found"]:
            flags["excluded"].append(site)
            db.record_health(site, "miss",
                             f"control {handle!r} not found ({res['reason'][:80]})")
        else:
            db.record_health(site, "ok", f"control {handle!r} found")

    flags["excluded"] = sorted(set(flags["excluded"]) | existing)
    FLAGS_PATH.write_text(json.dumps(flags, indent=1))
    new_flags = set(flags["excluded"]) - existing
    print(f"[health] {len(mods)} modules checked, {len(flags['excluded'])} excluded"
          + (f", NEW: {sorted(new_flags)}" if new_flags else ""))
    return flags


def run_purge(db: DB):
    """Retention purge: delete expired PDFs, then scrub DB rows (spec §9.4)."""
    days = config.TARGET_RETENTION_DAYS
    removed = 0
    for order in db.orders_past_retention(days):
        artifacts = [Path(order["report_path"])] if order["report_path"] else []
        artifacts.extend(config.REPORTS_DIR / f"report_{report_id}.pdf"
                         for report_id in db.report_artifact_ids(order["id"]))
        artifacts.extend(config.REPORTS_DIR / f"{prefix}_{order['order_uuid']}.eml"
                         for prefix in ("delivery", "received"))
        for artifact in artifacts:
            try:
                if artifact.resolve().parent == config.REPORTS_DIR.resolve():
                    artifact.unlink(missing_ok=True)
                    removed += 1
            except OSError:
                pass
    n = db.purge_old(days)
    print(f"[purge] {n} order target(s) purged (>{days}d), {removed} report file(s) deleted")
    return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--once", action="store_true", help="process one order then exit")
    ap.add_argument("--healthcheck", action="store_true")
    ap.add_argument("--purge", action="store_true")
    args = ap.parse_args()

    db = DB()
    try:
        # crash recovery: ONLY orders running longer than 30 minutes (dead
        # worker) go back to queued — a scan still in progress is never
        # reset, so the same order cannot be scanned twice
        for o in db.stale_orders(minutes=30):
            print(f"[worker] resetting stale running order {o['order_uuid']}")
        db.reset_running(minutes=30)

        if args.healthcheck:
            run_healthcheck(db)
        elif args.purge:
            run_purge(db)
        else:
            processed = process_one_order(db)
            if not processed:
                print("[worker] queue empty")
    finally:
        db.close()


if __name__ == "__main__":
    main()
