"""Replaceable scanner adapters with explicit versions and rules hashes."""
import hashlib
import importlib.metadata
import json
from pathlib import Path


def exact_named_site(candidates, name):
    return {candidate: value for candidate, value in candidates.items() if candidate == name}


def _package_version(name):
    try:
        return importlib.metadata.version(name)
    except importlib.metadata.PackageNotFoundError:
        return "not-installed"


def _hash_modules(modules):
    digest = hashlib.sha256()
    for name, module in sorted(modules.items()):
        digest.update(name.encode("utf-8"))
        path = Path(module.__file__)
        digest.update(path.read_bytes())
    return digest.hexdigest()


class UserScannerAdapter:
    name = "user-scanner"

    def __init__(self, sites, exclude=None):
        import user_scanner
        from user_scanner.core.helpers import load_modules

        excluded = exclude or set()
        wanted = {site.name: site for site in sites if site.name not in excluded}
        modules = {}
        categories = {site.category for site in wanted.values()}
        root = Path(user_scanner.__file__).parent / "user_scan"
        for category in categories:
            path = root / category
            if not path.exists():
                continue
            for module in load_modules(path):
                stem = Path(module.__file__).stem
                if stem in wanted:
                    modules[stem] = module
        self.modules = modules
        self.missing = sorted(set(wanted) - set(modules))
        self.version = _package_version("user-scanner")
        self.rules_hash = _hash_modules(modules)

    async def check(self, site, username, timeout):
        from user_scanner.core.engine import check

        result = await check(self.modules[site.name], username)
        found = result.is_found()
        status = "Found" if found else str(getattr(result.status, "name", result.status))
        if status.upper() == "AVAILABLE":
            status = "Not Found"
        return {
            "adapter_status": status,
            "reason": result.get_reason()[:500],
            "positive_profile": found,
            "requested_url": result.url or "",
            "final_url": result.url or "",
            "response_format": "expected",
        }


def _quiet_logger():
    """Maigret's warnings can carry the profile URL, which contains the searched
    username; keep them out of service logs, which must not record targets."""
    import logging
    logger = logging.getLogger("lodgeosint.maigret")
    if not logger.handlers:
        logger.addHandler(logging.NullHandler())
        logger.propagate = False
    return logger


def maigret_status(status):
    """Map Maigret's check status onto the adapter vocabulary normalize_observation knows.

    Claimed -> Found, Available -> Not Found. Unknown means the check itself failed and
    Illegal means the site rejects the username format; neither says anything about an
    account, so they stay unresolved instead of becoming negatives.
    """
    value = str(getattr(status, "value", status)).lower()
    return {"claimed": "Found", "available": "Not Found",
            "unknown": "error"}.get(value, "inconclusive")


class MaigretAdapter:
    name = "maigret"

    def __init__(self, database_path, per_site_timeout=None):
        from maigret.sites import MaigretDatabase
        from . import config

        self.per_site_timeout = per_site_timeout or config.PER_SITE_TIMEOUT

        self.database_path = Path(database_path).resolve()
        if not self.database_path.is_file():
            raise ValueError("a reviewed local Maigret data.json snapshot is required")
        self.rules_hash = hashlib.sha256(self.database_path.read_bytes()).hexdigest()
        self.version = _package_version("maigret")
        self.database = MaigretDatabase().load_from_path(str(self.database_path))

    async def check(self, site, username, timeout):
        import logging
        from maigret import search

        candidates = self.database.ranked_sites_dict(names=[site.name], disabled=False)
        selected = exact_named_site(candidates, site.name)
        if not selected:
            return {"adapter_status": "error",
                    "reason": "Site is absent or disabled in the pinned Maigret snapshot."}
        results = await search(
            username=username,
            site_dict=selected,
            logger=_quiet_logger(),
            timeout=max(1, int(min(timeout, self.per_site_timeout))),
            is_parsing_enabled=True,
            max_connections=1,
            no_progressbar=True,
            retries=0,
        )
        result = next(iter(results.values()))
        check = result["status"]
        found = check.is_found()
        status = maigret_status(check.status)
        public_ids = result.get("ids_data") or {}
        enrichment = {
            key: str(public_ids[key])[:1000]
            for key in ("fullname", "bio", "website", "links")
            if key in public_ids
        }
        error = getattr(check, "error", None)
        reason = f"Maigret: {check.status}" + (f" ({error})" if error else "")
        return {
            "adapter_status": status,
            "reason": reason[:300],
            "positive_profile": found,
            "requested_url": result.get("url_user") or "",
            "final_url": result.get("response_url") or result.get("url_user") or "",
            "http_status": result.get("http_status"),
            "enrichment": enrichment,
        }


def fixture_adapter(results, version="fixture-1", rules=None):
    """Small deterministic adapter for benchmarks and integration fixtures."""
    fixture_version = version

    class FixtureAdapter:
        name = "fixture"
        version = fixture_version
        rules_hash = hashlib.sha256(
            json.dumps(rules or {}, sort_keys=True).encode()).hexdigest()

        async def check(self, site, username, timeout):
            return dict(results[site.name][username])

    return FixtureAdapter()
