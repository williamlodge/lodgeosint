#!/usr/bin/env bash
# Publish the repo's current state to https://staging.lodgeosint.com (site + staging engine).
# Production (lodgeosint.com, api.lodgeosint.com) is not touched.
#
#   sudo tools/publish_staging.sh            # site + backend
#   sudo tools/publish_staging.sh site       # site only
#
# Staging engine: /home/admin/projects/lodgeosint-staging/backend (own .env, DB, reports; port 8789)
# Staging docroot: /home/admin/domains/staging.lodgeosint.com/public_html
set -euo pipefail
REPO="$(cd "$(dirname "$0")/.." && pwd)"
DOCROOT=/home/admin/domains/staging.lodgeosint.com/public_html
ENGINE=/home/admin/projects/lodgeosint-staging/backend
API=https://staging.lodgeosint.com
OUT="$(mktemp -d)"; chmod 755 "$OUT"
trap 'rm -rf "$OUT"' EXIT

cd "$REPO"
# 1. static files as in production, then the staging build over them
rsync -a ./*.html robots.txt favicon.ico favicon.svg apple-touch-icon.png site.webmanifest assets samples blog brand "$OUT"/
LODGE_BUILD=staging LODGE_OUT="$OUT" LODGE_API="$API" python3 site-src/build.py >/dev/null

# 2. hand-maintained pages ($5 product): staging API, noindex, help panel, order help, avoid checkout button
python3 - "$OUT" "$API" <<'EOF'
import pathlib, re, sys
out, api = pathlib.Path(sys.argv[1]), sys.argv[2]
head_tags = (f'<meta name="robots" content="noindex,nofollow">\n<meta name="lodge-api" content="{api}">\n'
             f'<script>window.LODL_API = "{api}";</script>\n')
for p in out.rglob("*.html"):
    s = p.read_text()
    if 'name="lodge-api"' not in s:
        s = re.sub(r"<head>", "<head>\n" + head_tags, s, count=1)
        s = re.sub(r'<meta name="robots"[^>]*>\n(?=<meta name="robots")', "", s)
    if "lodge-help.js" not in s:
        s = s.replace("</body>", '<script src="/assets/lodge-help.js" defer></script>\n</body>', 1)
    if p.name == "status.html" and "data-help-open" not in s:
        s = s.replace('<div class="note" id="cHint"></div>',
                      '<div class="note" id="cHint"></div>\n    <button class="btn" type="button" data-help-open="order" style="margin-top:12px">GET HELP WITH THIS ORDER</button>', 1)
    if p.name == "order.html":
        s = s.replace('<button class="submit" id="go">', '<button class="submit" id="go" data-help-avoid>', 1)
        s = s.replace('<div class="err" id="err"></div>\n  </div>', '<div class="err" id="err"></div>\n    <p class="note">Questions before you buy? <a href="#" data-help-open="presale">Chat &amp; help</a></p>\n  </div>', 1)
    p.write_text(s)
(out / "robots.txt").write_text("# staging: not for search engines\nUser-agent: *\nDisallow: /\n")
EOF

# 2b. Compass entry point preview (after the patch step: no Lodge help panel on a Compass page)
python3 tools/compass_preview.py "$OUT" "$API"

# 3. publish the site
rsync -a --delete --chown=admin:admin "$OUT"/ "$DOCROOT"/
echo "site published to $DOCROOT"

# 4. staging engine
if [ "${1:-all}" != "site" ]; then
  rsync -a --delete --chown=admin:admin --exclude __pycache__ backend/app/ "$ENGINE/app/"
  systemctl restart lodgeosint-staging-api
  sleep 2
  systemctl is-active lodgeosint-staging-api
fi
curl -fsS "$API/api/domain/config"; echo
