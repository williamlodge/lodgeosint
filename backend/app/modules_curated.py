"""Curated Tier A launch list — frozen from the Phase 1 gate benchmark
(docs/PHASE1_GATE.md, 2026-10-05). 60 sites, all verified reachable and
accurate direct-from-VPS with zero false positives.

Tier B (reddit, facebook, instagram, threads, tiktok, medium, producthunt,
quora, stackoverflow, academia, codepen, kickstarter, rumble, vinted,
letterboxd, nexusmods, lastfm) is intentionally NOT here — it arrives in
Phase 2 behind a proxy pool, only after per-site verification.
"""
from pathlib import Path

TIER_A = {
    "social": [
        "bluesky", "discord", "pinterest", "snapchat", "telegram", "tumblr",
        "youtube", "x", "linkedin", "vk",
    ],
    "dev": [
        "github", "githubgist", "gitlab", "bitbucket", "codeberg", "gitea",
        "gitee", "sourceforge", "dockerhub", "npmjs", "huggingface",
        "leetcode", "codewars", "hackerrank",
    ],
    "creator": [
        "devto", "hashnode", "substack", "linktree", "patreon", "gumroad",
        "twitch", "vimeo", "odysee",
    ],
    "shopping": ["fiverr", "grailed", "redbubble", "amazon"],
    "community": ["hackernews", "disqus", "wikipedia"],
    "gaming": ["chess_com", "lichess", "faceit", "minecraft", "modrinth",
               "battlenet", "kick"],
    "music": ["spotify", "soundcloud", "bandcamp", "mixcloud", "myspace"],
    "finance": ["paypal", "opensea", "gofundme", "etoro"],
    "dating": ["tinder"],
    "learning": ["duolingo", "anki"],
    "entertainment": ["trakt"],
}

TIER_A_FLAT = {name: cat for cat, names in TIER_A.items() for name in names}

# Sites whose engine verdict we ground-truthed by hand in Phase 0/1
# (docs/PHASE0_BENCHMARK.md, docs/PHASE1_GATE.md). Everything else stays
# 'unverified' — honest labeling is the product.
BENCHMARK_VERIFIED = {
    "github", "githubgist", "gitlab", "devto", "wikipedia", "pinterest",
    "snapchat", "fiverr", "paypal", "bandcamp", "bluesky", "telegram",
    "tumblr", "spotify", "soundcloud", "linkedin", "youtube", "vimeo",
}

# Weekly health-check controls (healthcheck.py):
#  - ABSENT must return Not Found on every module, always.
#  - POSITIVE controls must return Found; a miss flags the module 'suspect'.
ABSENT_HANDLE = "wlzqvmbrxkq93j"
POSITIVE_CONTROLS = {
    "github": "torvalds",
    "githubgist": "torvalds",
    "wikipedia": "torvalds",
    "devto": "kaifcodec",
    "gitlab": "kaifcodec",
    "npmjs": "kaifcodec",
    "dockerhub": "kaifcodec",
}


def load_tier_a(scanner_root: Path, exclude: set | None = None):
    """Import Tier A modules from the installed user-scanner package.

    scanner_root: path to the user_scan/ directory inside the installed
    user_scanner package. Discovered automatically when not given.
    Returns {site_name: module} for sites found (missing ones are logged
    by the caller — we never silently shrink the report).
    """
    from user_scanner.core.helpers import load_modules

    if scanner_root is None:
        import user_scanner
        scanner_root = Path(user_scanner.__file__).parent / "user_scan"

    exclude = exclude or set()
    mods = {}
    for cat, names in TIER_A.items():
        cat_path = Path(scanner_root) / cat
        if not cat_path.exists():
            continue
        for m in load_modules(cat_path):
            stem = Path(m.__file__).stem
            if stem in names and stem not in exclude:
                mods[stem] = m
    return mods
