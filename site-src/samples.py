"""Fictional website-history sample report and its simulated exhibits.

Everything here is invented: Larkspur & Vale Home Goods, larkspurvale.example (a reserved,
non-resolving domain), the client, the captures and the hashes. No real case material."""
import hashlib
from html import escape

from common import FEATURES, NINE_DOLLAR_OPEN, SITE, crumbs, footer, head, nav

MERCHANT = "Larkspur &amp; Vale Home Goods"
DOMAIN = "larkspurvale.example"
PAGE = f"https://{DOMAIN}/pages/returns"

OLD = ("Unused items can be returned within 60 days of delivery for a full refund "
       "to your original payment method.")
NEW = ("Unused items can be returned within 30 days of delivery for store credit. "
       "Opened items are subject to a 15% restocking fee.")
OLD_HTML = ("Unused items can be returned within <del>60 days</del> of delivery for "
            "<del>a full refund to your original payment method</del>.")
NEW_HTML = ("Unused items can be returned within <ins>30 days</ins> of delivery for "
            "<ins>store credit</ins>. <ins>Opened items are subject to a 15% restocking fee.</ins>")


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


EXHIBITS = [
    dict(id="S1", file="s1-archive-2026-03-04.html", kind="Public web archive capture (simulated)",
         when="2026-03-04 14:12 MST (UTC−07:00)", utc="2026-03-04T21:12Z", url=PAGE, text=OLD,
         method="Archived copy retrieved from a public web archive on 2026-06-19 by the researcher."),
    dict(id="S2", file="s2-archive-2026-04-11.html", kind="Public web archive capture (simulated)",
         when="2026-04-11 08:55 MDT (UTC−06:00)", utc="2026-04-11T14:55Z", url=PAGE, text=OLD,
         method="Archived copy retrieved from a public web archive on 2026-06-19 by the researcher."),
    dict(id="S3", file="s3-sitemap-2026-06-19.html", kind="Site sitemap entry (simulated)",
         when="2026-06-19 09:40 MDT (UTC−06:00)", utc="2026-06-19T15:40Z", url=f"https://{DOMAIN}/sitemap.xml",
         text=f"<url><loc>{PAGE}</loc><lastmod>2026-05-28</lastmod></url>",
         method="Researcher's capture of the live sitemap file. The lastmod date is written by the site itself."),
    dict(id="S4", file="s4-live-2026-06-19.html", kind="Researcher's capture of the live page (simulated)",
         when="2026-06-19 09:41 MDT (UTC−06:00)", utc="2026-06-19T15:41Z", url=PAGE, text=NEW,
         method="Full-page capture by the researcher in a clean browser profile, saved as HTML and PDF with a SHA-256 hash."),
]


def hero_panel():
    return f"""<aside class="panel" aria-label="Excerpt from the sample website history report">
    <div class="panel-bar"><i></i><i></i><i></i><span class="panel-title">Sample · website history assessment</span></div>
    <div class="panel-body">
      <div class="panel-k">Research question</div>
      <p class="panel-q">Did the shop’s returns page promise 60 days and a refund when the client ordered on April 2?</p>
      <div class="obs"><time datetime="2026-04-11T08:55-06:00">2026-04-11<br>08:55 MDT</time><p>Archived copy reads <q>within 60 days of delivery for a full refund</q>. <span class="mono" style="color:var(--w2)">[S2]</span></p></div>
      <div class="obs"><time datetime="2026-06-19T09:41-06:00">2026-06-19<br>09:41 MDT</time><p>Live page reads <q>within 30 days of delivery for store credit</q>. <span class="mono" style="color:var(--w2)">[S4]</span></p></div>
      <div class="open-pt"><div class="panel-k">Still open</div><p>The exact edit date and who made it. The copies only show it changed between April 11 and June 19.</p></div>
    </div>
    <div class="panel-foot"><a href="/samples/website-history.html">Read the full sample →</a><span>Fictional shop · simulated exhibits</span></div>
  </aside>"""


def _report():
    _wh_crumb = crumbs([("Home", "/"), ("Samples", "/samples/"), ("Website history assessment", "/samples/website-history.html")], cls="crumbs", style="display:inline")
    rows = "".join(
        f'<tr><td class="m"><a href="/samples/exhibits/{e["file"]}">{e["id"]}</a></td><td>{e["kind"]}</td>'
        f'<td class="m">{e["when"]}</td><td class="m" style="white-space:normal;word-break:break-all">{escape(e["url"])}</td></tr>'
        for e in EXHIBITS)
    body = f"""<div class="wrap" style="padding-top:clamp(24px,4vw,48px);padding-bottom:clamp(48px,7vw,90px)">
<div class="meta no-print" style="margin-bottom:16px">{_wh_crumb[0]} · <a href="/method.html">The Lodge OSINT Method</a></div>
<article class="doc">
  <div class="doc-head">
    <div class="doc-brand">LODGEOSINT<small>WEBSITE HISTORY ASSESSMENT · REF LO-SAMPLE-WH-01</small></div>
    <div class="sim">Fictional demonstration</div>
  </div>
  <p class="callout lime" style="margin:0 0 22px;font-size:15px"><strong>This is a sample.</strong> The shop, the client, the dates and every exhibit are invented to show the format. <span class="mono">{DOMAIN}</span> is a reserved test domain that doesn’t exist.</p>
  <h1>Returns policy wording, March–June 2026</h1>
  <dl class="kv">
    <dt>Prepared for</dt><dd>Sample client (fictional)</dd>
    <dt>Subject</dt><dd>{MERCHANT}, returns page <span class="mono" style="word-break:break-all">{PAGE}</span></dd>
    <dt>Report date</dt><dd>2026-06-20</dd>
    <dt>Time zone</dt><dd>America/Denver. MST is UTC−07:00; MDT (from March 8) is UTC−06:00.</dd>
    <dt>Researcher</dt><dd>William Lodge, William Lodge LLC</dd>
  </dl>

  <h2>Question</h2>
  <p>The client says they ordered from {MERCHANT} on 2026-04-02. In June the shop refused a refund and pointed to a 30-day, store-credit-only policy. <strong>Did the public returns page offer 60 days and a refund around the time of the order?</strong></p>

  <h2>Finding</h2>
  <p class="finding">Two archived copies of the returns page, captured on 2026-03-04 and 2026-04-11, both say unused items can be returned <q>within 60 days of delivery for a full refund to your original payment method</q> [S1, S2]. The April 11 copy was captured nine days after the client’s stated order date, and no copy found shows different wording before it. On 2026-06-19 the live page says <q>within 30 days of delivery for store credit</q> and adds a 15% restocking fee for opened items [S4]. The wording therefore changed at some point between 2026-04-11 08:55 MDT and 2026-06-19 09:41 MDT. The site’s own sitemap gives 2026-05-28 as the page’s last-modified date [S3], which fits a late-May edit but doesn’t prove it.</p>

  <h2>Claims and labels</h2>
  <div class="tbl-wrap"><table class="tbl">
    <thead><tr><th scope="col">Claim</th><th scope="col">Label</th><th scope="col">Basis</th></tr></thead>
    <tbody>
      <tr><td>The page said “60 days … full refund” on March 4 and April 11</td><td><strong>Documented</strong></td><td>S1, S2</td></tr>
      <tr><td>It said the same on the April 2 order date</td><td><strong>Supported inference</strong></td><td>Same wording before and after, no other version found. Alternative: a brief change between captures.</td></tr>
      <tr><td>The page said “30 days … store credit” on June 19</td><td><strong>Documented</strong></td><td>S4</td></tr>
      <tr><td>The edit was made on May 28</td><td><strong>Unresolved</strong></td><td>S3 is the site’s own date. A dated archive copy from late May would settle it.</td></tr>
      <tr><td>Who made the edit, and why</td><td><strong>Unresolved</strong></td><td>No public record.</td></tr>
    </tbody>
  </table></div>

  <h2>What changed</h2>
  <div class="compare">
    <figure><figcaption>S2 · archived 2026-04-11 08:55 MDT</figcaption><blockquote>{OLD_HTML}</blockquote></figure>
    <figure><figcaption>S4 · captured 2026-06-19 09:41 MDT</figcaption><blockquote>{NEW_HTML}</blockquote></figure>
  </div>
  <p style="font-size:14.5px;color:var(--ink-3)">Struck-through text appears only in the earlier copy; highlighted text appears only in the later one. The rest of the page (shipping, exchanges and contact sections) was compared line by line and did not change.</p>

  <h2>Timeline</h2>
  <div class="tbl-wrap"><table class="tbl">
    <thead><tr><th scope="col">Date and time</th><th scope="col">Event</th><th scope="col">Source</th></tr></thead>
    <tbody>
      <tr><td class="m">2026-03-04 14:12 MST</td><td>Returns page reads “60 days … full refund”.</td><td class="m"><a href="/samples/exhibits/s1-archive-2026-03-04.html">S1</a></td></tr>
      <tr><td class="m">2026-04-02</td><td>Client’s stated order date. Not independently checked; the client’s receipt wasn’t part of this sample.</td><td class="m">Client</td></tr>
      <tr><td class="m">2026-04-11 08:55 MDT</td><td>Returns page still reads “60 days … full refund”.</td><td class="m"><a href="/samples/exhibits/s2-archive-2026-04-11.html">S2</a></td></tr>
      <tr><td class="m">2026-05-28 (date only)</td><td>Sitemap lists this as the page’s last-modified date. Written by the site, not by an archive.</td><td class="m"><a href="/samples/exhibits/s3-sitemap-2026-06-19.html">S3</a></td></tr>
      <tr><td class="m">2026-06-19 09:41 MDT</td><td>Live page reads “30 days … store credit” plus a 15% restocking fee.</td><td class="m"><a href="/samples/exhibits/s4-live-2026-06-19.html">S4</a></td></tr>
    </tbody>
  </table></div>

  <h2>Sources</h2>
  <div class="tbl-wrap"><table class="tbl">
    <thead><tr><th scope="col">ID</th><th scope="col">Type</th><th scope="col">Captured</th><th scope="col">URL</th></tr></thead>
    <tbody>{rows}</tbody>
  </table></div>
  <p style="font-size:14.5px;color:var(--ink-3)">Each ID opens a simulated exhibit page with its capture details and hash. In a real report these are the saved archive copies and my own captures, supplied as a folder with the report.</p>

  <h2>Coverage gaps</h2>
  <ul>
    <li>No archived copy exists between 2026-04-11 and 2026-06-19, so the edit can’t be dated more precisely from archives.</li>
    <li>No copy exists for the order date itself. The finding relies on the copies before and after it showing the same wording.</li>
  </ul>

  <h2>What this doesn’t establish</h2>
  <ul>
    <li><strong>Who</strong> changed the page, or why.</li>
    <li>Whether the checkout page, the order confirmation email or the receipt showed different terms. Those weren’t reviewed in this sample; in a real job I’d ask for them.</li>
    <li>Whether the old or new policy legally applies to the client’s order. That’s a question for the client or their attorney, not a research finding.</li>
  </ul>

  <h2>Method</h2>
  <p>This sample follows <a href="/method.html">the Lodge OSINT Method</a>. I searched two public web archives for every capture of the returns page and the site’s sitemap, retrieved each copy, and compared the text of each section. I captured the live page and sitemap myself on 2026-06-19 in a clean browser profile and recorded a SHA-256 hash of each saved file. Times are converted from the archives’ UTC timestamps to America/Denver.</p>

  <div class="doc-foot"><span>LodgeOSINT · William Lodge LLC</span><span>Sample report · fictional case · simulated exhibits</span></div>
</article>
<div class="callout no-print" style="max-width:880px;margin:28px auto 0">
  <h3>Have a page that changed?</h3>
  <p style="margin-bottom:16px">Send the link and the date that matters to you. I’ll tell you what the archives can show and what it would cost before any work starts.</p>
  <div class="ctas"><a class="btn btn-solid" href="/request.html?service=website-history">Get a private quote</a><button class="btn btn-ghost" type="button" onclick="window.print()">Print this sample</button></div>
</div>
</div>
"""
    return (head("Sample report: website history assessment | LodgeOSINT",
                 "A fictional, labeled sample of a LodgeOSINT website history assessment: dated before-and-after wording, timeline, sources, coverage gaps and limits.",
                 "/samples/website-history.html", ld=_wh_crumb[1]) + nav("/samples/") + body + footer())


def _exhibit(e):
    if e["id"] == "S3":
        frame = (f'<pre style="white-space:pre-wrap;word-break:break-all;font-family:IBM Plex Mono,monospace;font-size:13px;padding:16px">'
                 f'&lt;urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"&gt;\n  …\n  {escape(e["text"])}\n  …\n&lt;/urlset&gt;</pre>')
    else:
        frame = f"""<div style="padding:18px 20px;font-family:Georgia,serif">
  <div style="display:flex;justify-content:space-between;border-bottom:1px solid #ccc;padding-bottom:10px;margin-bottom:16px;font-family:Arial,sans-serif;font-size:14px"><strong>{MERCHANT}</strong><span>Shop · About · Help</span></div>
  <h2 style="font-family:Georgia,serif;font-size:26px;margin:0 0 12px;border:0;padding:0">Returns &amp; refunds</h2>
  <p style="font-size:16px;margin-bottom:12px">{escape(e["text"])}</p>
  <p style="font-size:15px;color:#555">To start a return, email help@{DOMAIN} with your order number. Exchanges are free within the U.S.</p>
</div>"""
    body = f"""<div class="wrap" style="padding:clamp(24px,4vw,48px) clamp(16px,4vw,56px) clamp(48px,7vw,90px)">
<article class="doc">
  <div class="doc-head"><div class="doc-brand">EXHIBIT {e['id']}<small>LO-SAMPLE-WH-01 · WEBSITE HISTORY ASSESSMENT</small></div><div class="sim">Simulated exhibit</div></div>
  <p class="callout lime" style="margin:0 0 18px;font-size:15px"><strong>Simulation.</strong> This exhibit was made up for a sample report. The shop and domain are fictional, and this is not a real archive capture.</p>
  <dl class="kv">
    <dt>Source ID</dt><dd class="mono">{e['id']}</dd>
    <dt>Type</dt><dd>{e['kind']}</dd>
    <dt>URL</dt><dd class="mono" style="word-break:break-all">{escape(e['url'])}</dd>
    <dt>Captured</dt><dd>{e['when']} · <span class="mono">{e['utc']}</span></dd>
    <dt>How obtained</dt><dd>{e['method']}</dd>
    <dt>SHA-256 (of the text below)</dt><dd class="mono" style="word-break:break-all;font-size:12.5px">{sha(e['text'])}</dd>
  </dl>
  <figure style="border:1px solid var(--ink);background:#fff;margin-top:10px">
    <figcaption class="mono" style="font-size:11px;padding:8px 12px;border-bottom:1px solid var(--line);background:var(--paper-2);word-break:break-all">{escape(e['url'])} · {e['utc']}</figcaption>
    {frame}
  </figure>
  <p class="no-print" style="margin-top:22px"><a href="/samples/website-history.html">← Back to the sample report</a></p>
  <div class="doc-foot"><span>Exhibit {e['id']} · simulated</span><span>LodgeOSINT sample</span></div>
</article>
</div>
"""
    return (head(f"Exhibit {e['id']} (simulated) — website history sample | LodgeOSINT",
                 f"Simulated exhibit {e['id']} for the fictional LodgeOSINT website history sample report.",
                 f"/samples/exhibits/{e['file']}", noindex=True) + nav("/samples/") + body + footer())


def _index():
    body = """<div class="wrap" style="padding-bottom:clamp(56px,8vw,100px)">
<header class="hero" style="grid-template-columns:1fr;padding-bottom:20px">
  <div>@@CRUMB@@<div class="eyebrow">Sample reports</div>
  <h1 style="font-size:clamp(2.5rem,5.6vw,5rem)">See the <span class="u">output</span> first.</h1>
  <p class="lede">Fictional demonstrations of custom research, plus the format of the automated reports. None contains a real client’s material.</p></div>
</header>
<div class="prices" style="grid-template-columns:repeat(2,1fr);margin-top:0">
  <div class="price-card hot">
    <div class="pn">Custom research · Attribution assessment</div>
    <p>Two websites, one attribution question: is a review site run by the store it ranks #1? Six claims, seven exhibits, each claim labeled documented, supported inference or unresolved, plus the follow-up.</p>
    <a class="btn btn-solid" href="/samples/two-websites.html">Open the two-website sample</a>
  </div>
  <div class="price-card">
    <div class="pn">Custom research · Website history assessment</div>
    <p>A returns page that changed between April and June: the exact wording, capture dates with time zones, four source exhibits, coverage gaps and what the evidence can’t show. Written by a person.</p>
    <a class="btn" href="/samples/website-history.html">Open the website history sample</a>
  </div>
  <div class="price-card">
    <div class="pn">Custom research · Claim chronology</div>
    <p>A stalled insurance contents claim put in date order: every entry tied to a document, recollections kept separate, missing acknowledgments listed.</p>
    <a class="btn" href="/samples/chronology.html">Open the sample chronology</a>
  </div>
  <div class="price-card">
    <div class="pn">Automated · $5 Username Report dossier@@NINE_SOON@@</div>
    <p>The seven-page PDF format of the automated username check: accounts found across 60 sites, verification marks, blocked sites and limitations.</p>
    <a class="btn" href="/sample.html">Open the username report sample</a>
  </div>@@DOMAIN_CARD@@
</div>
<p class="meta" style="margin-top:28px">Custom reports follow <a href="/method.html">the Lodge OSINT Method</a>.</p>
</div>
<style>@media(max-width:900px){.prices{grid-template-columns:1fr!important}}</style>
"""
    body = body.replace("@@NINE_SOON@@", "" if NINE_DOLLAR_OPEN else " (coming soon)")
    crumb_html, crumb_ld = crumbs([("Home", "/"), ("Samples", "/samples/")], show_current=True, style="margin-bottom:22px")
    body = body.replace("@@CRUMB@@", crumb_html).replace("@@DOMAIN_CARD@@", """
  <div class="price-card">
    <div class="pn">Automated · Domain record report</div>
    <p>A real saved result for a domain William owns, in the same layout a paid report uses: registration, DNS, certificates, archive history and phishing-list checks, with a coverage gap marked where a source was unavailable.</p>
    <a class="btn" href="/samples/domain-report-example.html">Open the domain report example</a>
  </div>""" if FEATURES else "")
    return (head("Sample reports | LodgeOSINT",
                 "Fictional, labeled samples of LodgeOSINT reports: a two-website attribution assessment, a website history assessment and a claim chronology.",
                 "/samples/", ld=crumb_ld) + nav("/samples/") + body + footer())


def pages():
    out = [("samples/index.html", _index()), ("samples/website-history.html", _report())]
    out += [(f"samples/exhibits/{e['file']}", _exhibit(e)) for e in EXHIBITS]
    return out
