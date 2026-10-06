#!/usr/bin/env python3
"""Smoke test — email footprint module (holehe subprocess wrapper).

Fully offline: the runner subprocess is faked with canned JSON. Run on the VPS
after deploy with the venv python:

    venv-uscan/bin/python scripts/smoke_email_recon.py
"""
import json
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

BACKEND = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(BACKEND))

from app import email_recon  # noqa: E402

CHECKS = []


def check(name, cond, detail=""):
    CHECKS.append((name, bool(cond)))
    print(f"{'PASS' if cond else 'FAIL'}  {name}" + (f"  [{detail}]" if detail else ""))


CANNED = [
    {"name": "github", "domain": "github.com", "method": "register",
     "frequent_rate_limit": False, "exists": True,
     "emailrecovery": "t***@g***.com", "phoneNumber": None, "others": None},
    {"name": "instagram", "domain": "instagram.com", "method": "register",
     "frequent_rate_limit": True, "exists": False,
     "emailrecovery": None, "phoneNumber": None, "others": None},
    {"name": "snapchat", "domain": "snapchat.com", "method": "register",
     "frequent_rate_limit": False, "exists": None,
     "emailrecovery": None, "phoneNumber": None, "others": None},
    {"name": "spotify", "domain": "spotify.com", "method": "password recovery",
     "frequent_rate_limit": False, "exists": False,
     "emailrecovery": None, "phoneNumber": None, "others": None},
]


class FakeProc:
    def __init__(self, rc=0, stdout=None, stderr=""):
        self.returncode, self.stdout, self.stderr = rc, stdout or "", stderr


def fake_run_factory(rc=0, stdout=None, stderr="", side_effect=None):
    def _run(*a, **k):
        if side_effect:
            raise side_effect
        return FakeProc(rc, stdout, stderr)
    return _run


def main():
    stdout = json.dumps(CANNED)

    with patch.object(email_recon.subprocess, "run",
                      side_effect=fake_run_factory(stdout=stdout)):
        r = email_recon.run_footprint("probe@example.com")
    check("runner JSON parsed", r["sites_checked"] == 4)
    check("registered extracted", len(r["found"]) == 1 and r["found"][0]["site"] == "github")
    check("masked recovery kept", "t***@g***.com" in r["found"][0]["extras"])
    check("inconclusive counted", r["inconclusive"] == 2,
          "snapchat None + instagram throttled-False")
    check("clean negative excluded", all(f["site"] != "spotify" for f in r["found"]))
    check("no error on success", r["error"] == "")

    with patch.object(email_recon.subprocess, "run",
                      side_effect=fake_run_factory(rc=1, stderr="boom")):
        r = email_recon.run_footprint("probe@example.com")
    check("runner crash -> error string, no exception",
          r["found"] == [] and "boom" in r["error"])

    with patch.object(email_recon.subprocess, "run",
                      side_effect=fake_run_factory(
                          side_effect=subprocess.TimeoutExpired("x", 480))):
        r = email_recon.run_footprint("probe@example.com")
    check("timeout -> error string, no exception", "timed out" in r["error"])

    with patch.object(email_recon.subprocess, "run",
                      side_effect=fake_run_factory(stdout="not json")):
        r = email_recon.run_footprint("probe@example.com")
    check("garbage stdout -> error string", "parse failed" in r["error"])

    # report renders with footprint rows (offline, fpdf2 only)
    import tempfile
    from app.report import build_pdf
    order = {"target_value": "probe@example.com", "order_uuid": "smoke",
             "tier": "full", "stamp": "smoke", "email_footprint": r | {
                 "sites_checked": 4, "found": [{}], "inconclusive": 2, "error": ""}}
    rows = [{"site": "github", "category": "social", "found": 1,
             "profile_url": "https://github.com/x", "reason": "",
             "confidence": "verified"},
            {"site": "github", "category": "email_footprint", "found": 1,
             "profile_url": "https://github.com",
             "reason": "holehe registration probe (register)",
             "confidence": "unverified"}]
    out = Path(tempfile.mkdtemp()) / "smoke.pdf"
    build_pdf(order, rows, out, scanner_version="smoke")
    check("PDF builds with footprint section", out.exists() and out.stat().st_size > 3000)

    fails = [n for n, ok in CHECKS if not ok]
    print(f"\n{len(CHECKS) - len(fails)}/{len(CHECKS)} passed")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
