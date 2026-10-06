"""Standalone holehe JSON runner — executed as a SUBPROCESS by email_recon.py.

Usage:
    python holehe_runner.py <email>

Prints a single-line JSON array of holehe result dicts to stdout.
All diagnostics go to stderr; stdout carries ONLY the JSON payload.

Why a subprocess: holehe is GPL-3.0. LodgeOSINT's backend is proprietary.
Running holehe in an isolated interpreter process (no code copied into this
repo, no in-process import from the backend) keeps the two licenses cleanly
separated. Requires `holehe` installed in the same venv as the backend
(see docs/deploy or requirements.txt note).
"""
import json
import sys


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: holehe_runner.py <email>", file=sys.stderr)
        return 2
    email = sys.argv[1].strip()
    try:
        from holehe.core import import_submodules, get_functions, is_email
    except ImportError:
        print("holehe not installed in this interpreter — "
              "run: venv-uscan/bin/pip install holehe", file=sys.stderr)
        return 3
    if not is_email(email):
        print(f"invalid email: {email!r}", file=sys.stderr)
        return 2

    import httpx
    import trio

    modules = import_submodules("holehe.modules")
    websites = get_functions(modules)
    out = []

    async def guarded(website, email_, client):
        # holehe's own launch_module maps crashes to "not registered", which is
        # a false negative for us — a crashed probe must be INCONCLUSIVE.
        try:
            await website(email_, client, out)
        except Exception as e:
            out.append({"name": getattr(website, "__name__", str(website)),
                        "domain": "", "method": "",
                        "frequent_rate_limit": True, "exists": None,
                        "emailrecovery": None, "phoneNumber": None,
                        "others": f"probe error: {type(e).__name__}"})

    async def run_all():
        client = httpx.AsyncClient(timeout=10)
        try:
            async with trio.open_nursery() as nursery:
                for website in websites:
                    nursery.start_soon(guarded, website, email, client)
        finally:
            await client.aclose()

    try:
        trio.run(run_all)
    except Exception as e:
        print(f"holehe run failed: {type(e).__name__}: {e}", file=sys.stderr)
        return 1

    out.sort(key=lambda r: r.get("name", ""))
    print(json.dumps(out, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
