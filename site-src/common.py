"""Shared head, nav and footer for the LodgeOSINT research-services pages."""
from html import escape

SITE = "https://lodgeosint.com"
UPDATED = "2026-12-15"
ASSET_V = "2026-12-15i"   # bump when lodge.css / lodge.js change
# Staging build (2026-12-15): LODGE_BUILD=staging LODGE_OUT=<dir> python3 site-src/build.py
# adds the domain report, the three-question menu and the "Chat & help" panel, marks every page
# noindex and points the forms at the staging API. The production build output is unchanged.
import os as _os
STAGING = _os.environ.get("LODGE_BUILD") == "staging"
# Self-service features (domain report, three-question menu, Chat & help): live since 2026-12-15.
# LODGE_FEATURES=0 builds the site without them.
FEATURES = STAGING or _os.environ.get("LODGE_FEATURES", "1") != "0"
API_BASE = _os.environ.get("LODGE_API", "https://staging.lodgeosint.com" if STAGING else "https://api.lodgeosint.com")
APP_V = "2026-12-15s6"     # bump when lodge-app.css / lodge-help.js / domain-report.js change
CONTACT = "hello@lodgeosint.com"
NINE_DOLLAR_OPEN = True   # 2026-12-15: $5 report reopened (William). Set False and create backend/data/SALES_PAUSED to pause.
NINE_SUB = "Automated, $5 PDF" if NINE_DOLLAR_OPEN else "Coming soon"
NINE_FOOT = "Order a report" if NINE_DOLLAR_OPEN else "Coming soon"
COMPASS = "https://osintcompass.com/"
LINKEDIN = "https://www.linkedin.com/in/williamlodge12"
OG_IMAGE = f"{SITE}/brand/social.png"   # brand kit 2026-12-15

ANALYTICS = """<!-- Umami (cookie-free analytics) -->
<script defer src="https://stats.williamlodge.com/script.js" data-website-id="f9a92383-93f5-4a4f-8992-6f5bea326b9f"></script>
<!-- Google tag (gtag.js) -->
<script async src="https://www.googletagmanager.com/gtag/js?id=G-Y8NRM13VQM"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){dataLayer.push(arguments);}
  gtag('js', new Date());
  gtag('config', 'G-Y8NRM13VQM');
</script>"""

FONTS = """<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Antic+Didone&family=IBM+Plex+Mono:wght@400;500;600&family=Instrument+Sans:ital,wght@0,400;0,500;0,600;1,400&display=swap" rel="stylesheet">"""

FAVICON = ('<link rel="icon" href="/favicon.ico" sizes="16x16 32x32 48x48">\n'
           '<link rel="icon" href="/brand/icon.svg" type="image/svg+xml" sizes="any">\n'
           '<link rel="apple-touch-icon" sizes="180x180" href="/brand/icon-180.png">\n'
           '<link rel="manifest" href="/site.webmanifest">')

NAV = [
    ("/services.html", "Services"),
    ("/samples/", "Samples"),
    ("/method.html", "Method"),
    ("/blog/", "Blog"),
    ("/about.html", "About"),
    ("/#how", "Pricing"),
]


def head(title, description, path, *, noindex=False, extra="", ld="", og_type="website", image=OG_IMAGE,
         image_alt="Lodge OSINT. Research by William Lodge."):
    robots = '<meta name="robots" content="noindex,follow">\n' if noindex else ""
    if FEATURES:
        robots += f'<link rel="stylesheet" href="/assets/lodge-app.css?v={APP_V}">\n'
    if STAGING:
        robots = ('<meta name="robots" content="noindex,nofollow">\n'
                  f'<meta name="lodge-api" content="{API_BASE}">\n'
                  f'<link rel="stylesheet" href="/assets/lodge-app.css?v={APP_V}">\n')
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
{ANALYTICS}
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{escape(title)}</title>
<meta name="description" content="{escape(description)}">
{robots}<link rel="canonical" href="{SITE}{path}">
<link rel="alternate" type="text/plain" href="/llms.txt" title="llms.txt: site summary for AI tools">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="LodgeOSINT">
<meta property="og:title" content="{escape(title)}">
<meta property="og:description" content="{escape(description)}">
<meta property="og:url" content="{SITE}{path}">
<meta property="og:image" content="{image}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{escape(image_alt)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:site" content="@williamlodgex">
<meta name="twitter:image" content="{image}">
<meta name="theme-color" content="#f2f5f0">
{FAVICON}
{FONTS}
<link rel="stylesheet" href="/assets/lodge.css?v={ASSET_V}">
<script>document.documentElement.classList.add('js')</script>
{extra}{ld}</head>
"""


def nav(current=""):
    cur = ' aria-current="page"'
    links = "".join(f'<a href="{h}"{cur if h == current else ""}>{t}</a>' for h, t in NAV)
    banner = ('<div class="staging-bar" role="note">Staging site · payments are simulated or Stripe test mode · '
              'not indexed</div>\n') if STAGING else ""
    return f"""<body>
{banner}<a class="skip" href="#main">Skip to content</a>
<nav class="site-nav" aria-label="Main">
  <a class="wordmark" href="/" aria-label="Lodge OSINT home"><img src="/brand/wordmark.svg" alt="Lodge OSINT" width="190" height="47"></a>
  <div class="navlinks">
    {links}
    <a class="btn btn-solid" href="/request.html">Start a request</a>
  </div>
  <details class="menu">
    <summary aria-label="Menu">Menu</summary>
    <div class="menu-panel">
      <a class="hot" href="/request.html">Start a research request<small>William replies with scope and price</small></a>
      <a href="/services.html">Services<small>What I research and what you get</small></a>
      <a href="/samples/">Sample reports</a>
      <a href="/method.html">The Lodge OSINT Method</a>
      <a href="/blog/">Blog<small>Guides to checking websites, businesses and records</small></a>
      <a href="/about.html">About William</a>
      <a href="/#how">How hiring works &amp; pricing</a>
      <a href="/privacy.html">Privacy &amp; Trust</a>
      <a href="/username-report.html">$5 Username Report<small>{NINE_SUB}</small></a>
      <a href="{COMPASS}">Free OSINT tools &amp; guides<small>osintcompass.com</small></a>
    </div>
  </details>
</nav>
<main id="main">
"""


def crumbs(trail, *, show_current=False, cls="crumbs meta", style=""):
    """Breadcrumbs: (visible nav, BreadcrumbList JSON-LD <script>). trail = [(name, path), ...] from Home
    to the current page. The visible trail lists the parent pages; show_current adds the current page as
    plain text (used on section index pages, where the parents alone would be just "Home")."""
    import json
    parts = [f'<a href="{p}">{escape(n)}</a>' for n, p in trail[:-1]]
    if show_current:
        parts.append(f'<span aria-current="page">{escape(trail[-1][0])}</span>')
    st = f' style="{style}"' if style else ""
    html = f'<nav class="{cls}"{st} aria-label="Breadcrumb">{" / ".join(parts)}</nav>'
    data = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i, "name": n, "item": f"{SITE}{p}"} for i, (n, p) in enumerate(trail, 1)]}
    return html, f'<script type="application/ld+json">{json.dumps(data, ensure_ascii=False)}</script>\n'


HELP_TAG = f'<script src="/assets/lodge-help.js?v={APP_V}" defer></script>\n'


def footer():
    return f"""</main>
<footer class="site-foot">
  <div class="wrap">
    <div class="foot-grid">
      <div>
        <h3>LodgeOSINT</h3>
        <p>Open-source research by William Lodge. LodgeOSINT is operated by William Lodge LLC, Denver, Colorado.</p>
        <p style="margin-top:10px">Research requests: <a style="display:inline" href="mailto:{CONTACT}">{CONTACT}</a></p>
      </div>
      <div>
        <h3>Hire research</h3>
        <a href="/request.html">Start a research request</a>
        <a href="/services.html">Services</a>
        <a href="/method.html">The Lodge OSINT Method</a>
        <a href="/samples/">Sample reports</a>
        <a href="/blog/">Blog</a>
        <a href="/#how">How it works &amp; pricing</a>
      </div>
      <div>
        <h3>Automated reports</h3>
        {'<a href="/domain-report.html">Domain record report</a>' if FEATURES else ''}
        {'<a href="/samples/domain-report-example.html">Example domain report</a>' if FEATURES else ''}
        <a href="/username-report.html">$5 Username Report{'' if NINE_DOLLAR_OPEN else ' (coming soon)'}</a>
        <a href="/sample.html">Sample dossier</a>
        <a href="/status.html">Track an earlier order</a>
        <a href="/methodology.html">Methodology</a>
      </div>
      <div>
        <h3>More</h3>
        <a href="{COMPASS}">Explore free OSINT tools and guides</a>
        <a href="/about.html">About William</a>
        <a href="/privacy.html">Privacy &amp; Trust</a>
        <a href="/terms.html">Terms</a>
        <a href="{LINKEDIN}" rel="me">William on LinkedIn</a>
        <a href="https://williamlodge.com" rel="me">williamlodge.com</a>
      </div>
    </div>
    <div class="foot-base meta">
      <span>© 2026 William Lodge LLC</span>
      <span>Public sources · client-authorized material · no private-account access</span>
    </div>
  </div>
</footer>
<script src="/assets/lodge.js?v={ASSET_V}" defer></script>
{HELP_TAG if FEATURES else ""}</body>
</html>
"""
