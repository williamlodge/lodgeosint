#!/usr/bin/env python3
"""LodgeOSINT Phase 0/1 benchmark — VPS + optional proxy.

Usage:
  python benchmark_vps.py                     # direct from VPS IP
  python benchmark_vps.py socks5://IP:PORT    # via proxy
  python benchmark_vps.py socks5://USER:PASS@IP:PORT

Compare results against docs/PHASE0_BENCHMARK.md (sandbox run).
"""
import asyncio, json, os, sys, time
from pathlib import Path

# ---- proxy setup (must happen before engine makes clients) ----
def setup_proxy():
    if len(sys.argv) > 1:
        proxy = sys.argv[1]
        from user_scanner.core import helpers
        original = helpers.get_proxy
        def patched(*a, **k):
            v = original(*a, **k)
            return v or proxy
        helpers.get_proxy = patched
        print(f'proxy: {proxy.split("@")[-1] if "@" in proxy else proxy}')
    else:
        print('proxy: none (direct)')

setup_proxy()

from user_scanner.core.helpers import load_modules
from user_scanner.core.engine import check

BASE = Path(__file__).resolve().parent / 'user_scanner/user_scan'

CURATED = {
    'social': ['about_me','bluesky','blogger','discord','facebook','foursquare','giphy','goodreads',
               'gravatar','ifunny','imgur','instagram','keybase','letterboxd','linkedin','livejournal',
               'mastodon','pinterest','reddit','snapchat','telegram','threads','tiktok','tumblr','vk','x','youtube'],
    'dev': ['github','githubgist','gitlab','bitbucket','codeberg','gitea','gitee','sourceforge',
            'codepen','codewars','hackerrank','leetcode','devcommunity','dockerhub','npmjs','pypi','huggingface'],
    'creator': ['devto','hashnode','medium','substack','linktree','patreon','kickstarter','gumroad',
                'producthunt','twitch','vimeo','rumble'],
    'shopping': ['fiverr','grailed','redbubble','vinted','amazon'],
    'community': ['hackernews','quora','disqus','stackoverflow','wikipedia','academia'],
    'gaming': ['chess_com','lichess','faceit','minecraft','modrinth','nexusmods','battlenet','kick'],
    'music': ['spotify','soundcloud','bandcamp','lastfm','mixcloud','myspace','freecodecamp'],
    'finance': ['paypal','opensea','gofundme','etoro'],
    'dating': ['tinder'],
    'learning': ['duolingo','anki'],
    'entertainment': ['trakt'],
}
# odysee lives in creator/, freecodecamp in music/ (repo miscategorization)
CURATED['creator'].append('odysee')

ABSENT = 'wlzqvmbrxkq93j'
PRESENT = ['kaifcodec', 'torvalds']

def load_curated():
    mods = {}
    for cat, names in CURATED.items():
        if not (BASE / cat).exists():
            continue
        for m in load_modules(BASE / cat):
            stem = Path(m.__file__).stem
            if stem in names and stem not in mods:
                mods[stem] = m
    return mods

def classify(status, reason):
    if status in ('Found', 'Not Found'):
        return 'clean'
    r = reason.lower()
    if 'timed out' in r or 'connection reset' in r or 'network is unreachable' in r:
        return 'blocked'
    if '403' in r or 'challenge' in r or 'blocked' in r or '451' in r or 'invalid status' in r:
        return 'waf'
    if 'refused' in r:
        return 'refused'
    return 'other'

async def run_one(mod, target, sem):
    async with sem:
        t0 = time.time()
        try:
            res = await asyncio.wait_for(check(mod, target), timeout=25)
            status, reason = str(getattr(res, 'status', res)), str(getattr(res, 'reason', ''))[:150]
        except Exception as e:
            status, reason = 'CRASH', str(e)[:150]
        return {'site': Path(mod.__file__).stem, 'status': status, 'reason': reason,
                'elapsed': round(time.time() - t0, 1)}

async def main():
    mods = load_curated()
    print(f'modules loaded: {len(mods)}')
    sem = asyncio.Semaphore(30)
    out = {}
    for target in [ABSENT] + PRESENT:
        t0 = time.time()
        out[target] = await asyncio.gather(*[run_one(m, target, sem) for m in mods.values()])
        print(f'scan {target}: {len(out[target])} sites in {time.time()-t0:.0f}s')

    absent = {r['site']: r for r in out[ABSENT]}
    fps = [s for s, r in absent.items() if r['status'] == 'Found']
    cats = {}
    for r in out[ABSENT]:
        c = classify(r['status'], r['reason'])
        cats[c] = cats.get(c, 0) + 1
    print('\n=== SUMMARY (absent-handle run) ===')
    print('false positives:', len(fps), fps)
    print('outcome buckets:', cats)

    with open('/root/vpsdownload/benchmark_vps_results.json', 'w') as f:
        json.dump(out, f, indent=1)
    print('results -> /root/vpsdownload/benchmark_vps_results.json')

if __name__ == '__main__':
    asyncio.run(main())
