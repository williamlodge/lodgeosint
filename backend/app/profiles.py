"""Explicit technical scan profiles; experimental coverage never enters Standard."""
import hashlib
import json

from . import modules_curated
from .scanner import SiteSpec

_EXPERIMENTAL = {
    "reddit": "community",
    "tiktok": "social",
    "threads": "social",
    "steam": "gaming",
    "roblox": "gaming",
}


def profile_sites(profile):
    if profile == "quick":
        names = sorted(modules_curated.BENCHMARK_VERIFIED)
        experimental = set()
    elif profile == "standard":
        names = sorted(modules_curated.TIER_A_FLAT)
        experimental = set()
    elif profile == "extended":
        names = sorted(set(modules_curated.TIER_A_FLAT) | set(_EXPERIMENTAL))
        experimental = set(_EXPERIMENTAL)
    else:
        raise ValueError("unknown scan profile")
    return [
        SiteSpec(
            name=name,
            category=_EXPERIMENTAL.get(name, modules_curated.TIER_A_FLAT.get(name, "")),
            adapters=("user-scanner",),
            experimental=name in experimental,
        )
        for name in names
    ]


def profile_manifest(profile):
    sites = profile_sites(profile)
    selected = [{"name": site.name, "category": site.category,
                 "adapters": list(site.adapters), "experimental": site.experimental}
                for site in sites]
    encoded = json.dumps(selected, sort_keys=True, separators=(",", ":")).encode()
    return {
        "name": profile,
        "sites": selected,
        "sha256": hashlib.sha256(encoded).hexdigest(),
    }
