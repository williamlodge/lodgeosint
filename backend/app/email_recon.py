"""Email footprint recon — wraps holehe (megadose/holehe, GPL-3.0) as a subprocess.

License discipline: holehe is GPL-3.0 and LodgeOSINT's backend is proprietary.
This module NEVER imports holehe in-process and no holehe code lives in this
repo — the runner (holehe_runner.py) is spawned with the venv interpreter and
its JSON stdout is parsed here. That is subprocess-only use.

Normalization rules (honesty-first):
  * exists is True        -> registered account (found)
  * exists is None        -> inconclusive (rate-limited / throttled / crashed)
  * exists is False       -> no account signal
  * frequent_rate_limit   -> site throttles automated probes often; a False
                             there is weak evidence, so it is NOT counted as
                             a clean negative anywhere user-facing.
"""
import json
import subprocess
import sys
from pathlib import Path

RUNNER = Path(__file__).with_name("holehe_runner.py")
HOLEHE_TIMEOUT = 480   # seconds; whole-run cap, well inside the 20min job cap


def holehe_available() -> bool:
    try:
        import holehe  # noqa: F401
        return True
    except ImportError:
        return False


def run_footprint(email: str) -> dict:
    """Run holehe on one email. Never raises — failures land in result['error'].

    Returns:
        available      holehe importable in this venv
        sites_checked  total probes launched
        found          [{site, domain, method, extras, throttled}]
        inconclusive   count of probes with no verdict
        error          "" on success, else a short diagnostic
    """
    result = {"available": holehe_available(), "sites_checked": 0, "found": [],
              "inconclusive": 0, "error": ""}
    if not result["available"]:
        result["error"] = "holehe not installed (venv-uscan/bin/pip install holehe)"
        return result

    try:
        proc = subprocess.run(
            [sys.executable, str(RUNNER), email],
            capture_output=True, text=True, timeout=HOLEHE_TIMEOUT,
        )
    except subprocess.TimeoutExpired:
        result["error"] = f"holehe timed out after {HOLEHE_TIMEOUT}s"
        return result
    except Exception as e:
        result["error"] = f"holehe spawn failed: {type(e).__name__}: {e}"
        return result

    if proc.returncode != 0:
        result["error"] = (f"holehe exited {proc.returncode}: "
                           + (proc.stderr or "").strip()[-300:])
        return result

    try:
        rows = json.loads(proc.stdout.strip().splitlines()[-1])
    except Exception as e:
        result["error"] = f"holehe JSON parse failed: {type(e).__name__}"
        return result

    result["sites_checked"] = len(rows)
    for r in rows:
        exists = r.get("exists")
        throttled = bool(r.get("frequent_rate_limit")) or bool(r.get("rateLimit"))
        if exists is True:
            extras = []
            if r.get("emailrecovery"):
                extras.append(f"masked recovery email visible: {r['emailrecovery']}")
            if r.get("phoneNumber"):
                extras.append(f"masked phone hint visible: {r['phoneNumber']}")
            if r.get("others"):
                extras.append(str(r["others"])[:200])
            result["found"].append({
                "site": str(r.get("name", "unknown")),
                "domain": str(r.get("domain", "")),
                "method": str(r.get("method", "")),
                "extras": "; ".join(extras),
                "throttled": throttled,
            })
        elif exists is None or throttled:
            # no verdict, or a 'no' from a site that throttles probes (weak evidence)
            result["inconclusive"] += 1
    return result
