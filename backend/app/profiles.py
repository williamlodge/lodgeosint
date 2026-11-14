"""Explicit technical scan profiles; experimental coverage never enters Standard.

Standard = the curated Tier A sites (checked with user-scanner) plus every Maigret
site that passed the per-site benchmark (scripts/benchmark_maigret_sites.py) and was
written to the approved snapshot. A site Maigret did not pass is never scanned with it.
"""
import hashlib
import json
import re
from functools import lru_cache
from pathlib import Path

from . import config, modules_curated
from .scanner import SiteSpec

_EXPERIMENTAL = {
    "reddit": "community",
    "tiktok": "social",
    "threads": "social",
    "steam": "gaming",
    "roblox": "gaming",
}

# Maigret sites that are the same destination as a Tier A site under another name.
# Tier A keeps the site; Maigret's copy is skipped so no account is reported twice.
TIER_A_DUPLICATES = {"Twitter": "x", "DEV Community": "devto", "NPM": "npmjs",
                     "Chess": "chess_com", "codeberg.org": "codeberg"}

DEFAULT_MAIGRET_SNAPSHOT = Path(__file__).resolve().parent / "maigret_sites.json"

_CATEGORY_BY_TAG = (
    ("coding", "dev"), ("tech", "dev"), ("social", "social"), ("photo", "creative"),
    ("art", "creative"), ("design", "creative"), ("music", "music"), ("video", "entertainment"),
    ("streaming", "entertainment"), ("movies", "entertainment"), ("gaming", "gaming"),
    ("blog", "community"), ("forum", "community"), ("discussion", "community"),
    ("education", "learning"), ("finance", "finance"), ("crypto", "finance"),
    ("shopping", "shopping"), ("dating", "dating"),
)


def site_key(name):
    return re.sub(r"[^a-z0-9]", "", name.lower())


def maigret_snapshot_path():
    return Path(config.MAIGRET_DB) if config.MAIGRET_DB else DEFAULT_MAIGRET_SNAPSHOT


@lru_cache(maxsize=4)
def _approved_maigret(path_text):
    path = Path(path_text)
    if not path.is_file():
        return ()
    sites = json.loads(path.read_text()).get("sites", {})
    covered = {site_key(name) for name in modules_curated.TIER_A_FLAT}
    approved = []
    for name, raw in sorted(sites.items()):
        if raw.get("disabled") or site_key(name) in covered or name in TIER_A_DUPLICATES:
            continue
        tags = raw.get("tags") or []
        category = next((cat for tag, cat in _CATEGORY_BY_TAG if tag in tags), "other")
        approved.append((name, category))
    return tuple(approved)


def approved_maigret_sites():
    return _approved_maigret(str(maigret_snapshot_path()))


def profile_sites(profile):
    if profile not in ("quick", "standard", "extended"):
        raise ValueError("unknown scan profile")
    if profile == "quick":
        return [SiteSpec(name=name, category=modules_curated.TIER_A_FLAT.get(name, ""),
                         adapters=("user-scanner",))
                for name in sorted(modules_curated.BENCHMARK_VERIFIED)]

    sites = [SiteSpec(name=name, category=modules_curated.TIER_A_FLAT[name],
                      adapters=("user-scanner",))
             for name in sorted(modules_curated.TIER_A_FLAT)]
    sites += [SiteSpec(name=name, category=category, adapters=("maigret",))
              for name, category in approved_maigret_sites()]
    if profile == "extended":
        taken = {site_key(site.name) for site in sites}
        sites += [SiteSpec(name=name, category=category, adapters=("user-scanner",),
                           experimental=True)
                  for name, category in sorted(_EXPERIMENTAL.items())
                  if site_key(name) not in taken]
    return sites


def profile_manifest(profile):
    sites = profile_sites(profile)
    selected = [{"name": site.name, "category": site.category,
                 "adapters": list(site.adapters), "experimental": site.experimental}
                for site in sites]
    encoded = json.dumps(selected, sort_keys=True, separators=(",", ":")).encode()
    manifest = {
        "name": profile,
        "sites": selected,
        "sha256": hashlib.sha256(encoded).hexdigest(),
    }
    if any("maigret" in site.adapters for site in sites):
        manifest["maigret_snapshot_sha256"] = hashlib.sha256(
            maigret_snapshot_path().read_bytes()).hexdigest()
    return manifest
