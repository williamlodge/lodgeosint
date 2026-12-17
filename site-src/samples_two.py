"""Fictional two-domain attribution sample: "Two websites, one attribution question".

Invented end to end: Harborlight Reviews (harborlight-reviews.example), Tidewater Paddle Co.
(tidewaterpaddle.example), the client, dates, analytics ID and every exhibit. It demonstrates the
Lodge OSINT Method; it is NOT the real engagement it was modeled on (that case text stays private
until William approves a de-identified draft)."""
import hashlib
from html import escape

from common import crumbs, footer, head, nav

REV = "harborlight-reviews.example"
SHOP = "tidewaterpaddle.example"
TAG = "G-SAMPLE0042"


def sha(t):
    return hashlib.sha256(t.encode()).hexdigest()


def pre(t):
    return f'<pre style="white-space:pre-wrap;word-break:break-all;font-family:IBM Plex Mono,monospace;font-size:13px;padding:16px;margin:0">{escape(t)}</pre>'


def webpage(site, heading, text):
    return (f'<div style="padding:18px 20px;font-family:Georgia,serif"><div style="display:flex;justify-content:space-between;'
            f'border-bottom:1px solid #ccc;padding-bottom:10px;margin-bottom:16px;font-family:Arial,sans-serif;font-size:14px">'
            f'<strong>{site}</strong><span>Home · Reviews · About</span></div><h2 style="font-family:Georgia,serif;font-size:24px;'
            f'margin:0 0 12px;border:0;padding:0">{heading}</h2><p style="font-size:16px">{text}</p></div>')


EXHIBITS = [
    dict(id="T1", file="t1-redirect-chain.html", kind="Researcher’s capture of a redirect chain (simulated)",
         when="2026-11-03 10:14 MST (UTC−07:00)", utc="2026-11-03T17:14Z", url=f"https://{REV}/go/tidewater",
         text=f"GET https://{REV}/go/tidewater\nHTTP/1.1 302 Found\nLocation: https://{SHOP}/?ref=harborlight\n\nGET https://{SHOP}/?ref=harborlight\nHTTP/1.1 200 OK",
         method="Requested with a clean browser profile and a command-line client; headers saved. The earliest public web-archive copy of the same link that shows this redirect is dated 2025-03-18."),
    dict(id="T2", file="t2-affiliate-program.html", kind="Researcher’s capture of a web page (simulated)",
         when="2026-11-03 10:20 MST (UTC−07:00)", utc="2026-11-03T17:20Z", url=f"https://{SHOP}/pages/affiliates",
         text="Earn 8% on every sale you refer. Any blog, creator or review site can join. Apply in two minutes.",
         heading="Affiliate program", site="Tidewater Paddle Co.",
         method="Full-page capture saved as HTML and PDF."),
    dict(id="T3", file="t3-contact-page.html", kind="Researcher’s capture of a web page (simulated)",
         when="2026-11-03 10:26 MST (UTC−07:00)", utc="2026-11-03T17:26Z", url=f"https://{REV}/contact",
         text=f"For media and partnership inquiries, email press@{SHOP}. For corrections to a review, use the form below.",
         heading="Contact &amp; partnerships", site="Harborlight Reviews",
         method="Full-page capture saved as HTML and PDF. Also found in two public web-archive copies from 2025."),
    dict(id="T4", file="t4-registration-records.html", kind="Domain registration (RDAP) records (simulated)",
         when="2026-11-03 10:31 MST (UTC−07:00)", utc="2026-11-03T17:31Z", url="RDAP lookups for both domains",
         text=f"{REV}\n  registrar: Example Registrar, Inc.\n  created: 2025-01-14\n  registrant: REDACTED FOR PRIVACY\n\n{SHOP}\n  registrar: Example Registrar, Inc.\n  created: 2024-02-09\n  registrant: REDACTED FOR PRIVACY",
         method="Public RDAP responses saved as JSON."),
    dict(id="T5", file="t5-page-source.html", kind="Page source excerpts from both sites (simulated)",
         when="2026-11-03 10:40 MST (UTC−07:00)", utc="2026-11-03T17:40Z", url=f"https://{REV}/ and https://{SHOP}/",
         text=f"{REV}  <script src=\"https://www.googletagmanager.com/gtag/js?id={TAG}\"></script>\n{SHOP}     <script src=\"https://www.googletagmanager.com/gtag/js?id={TAG}\"></script>",
         method="View-source of each homepage saved as HTML; the matching line is shown here."),
    dict(id="T6", file="t6-syndicated-articles.html", kind="Comparison of three news articles (simulated)",
         when="2026-11-03 11:02 MST (UTC−07:00)", utc="2026-11-03T18:02Z", url="Three regional news sites (fictional)",
         text="Article A (2025-06-02): “Harborlight Reviews has become the trusted voice for paddlers …”\nArticle B (2025-06-02): “Harborlight Reviews has become the trusted voice for paddlers …”\nArticle C (2025-06-03): “Harborlight Reviews has become the trusted voice for paddlers …”\nAll three end: “Media contact: press@tidewaterpaddle.example” and carry a press-release distribution footer.",
         method="Each article captured; text compared line by line (98–100% identical)."),
    dict(id="T7", file="t7-business-search.html", kind="State business-entity search results (simulated)",
         when="2026-11-03 11:15 MST (UTC−07:00)", utc="2026-11-03T18:15Z", url="State business registry search (fictional)",
         text="Search “Tidewater Paddle”: Tidewater Paddle Co. LLC, Good Standing, formed 2024-01-30\nSearch “Harborlight”: no matching entity\nSearch “Harborlight Reviews”: no matching entity",
         method="Search result pages saved as PDF."),
]
for e in EXHIBITS:
    e["frame"] = webpage(e["site"], e["heading"], escape(e["text"])) if "heading" in e else pre(e["text"])

CLAIMS = [
    ("Do the review site’s “Buy” links send readers to the store?", "Documented",
     "Yes. The review site’s link redirects to the store with a referral tag.", "T1",
     "The store runs an affiliate program open to any site [T2], so a referral link on its own shows a commercial link, not shared ownership."),
    ("Does the review site share contacts with the store?", "Documented",
     f"Yes. The review site’s contact page sends media and partnership inquiries to press@{SHOP}.", "T3",
     "This documents a media relationship. It doesn’t show who owns the review site, who writes the reviews or whether money changes hands."),
    ("Are the domains registered to the same person?", "Unresolved",
     "Both use the same large registrar with the owner hidden by privacy redaction.", "T4",
     "Millions of domains share that registrar. Shared registrar is not evidence of common control."),
    ("Is the same party administering both sites?", "Supported inference",
     f"Both homepages load the same analytics measurement ID, {TAG}.", "T5",
     "One party manages analytics for both. That could be the store, or a marketing agency that works for both. The account owner isn’t public."),
    ("Is there independent praise for the review site?", "Documented",
     "Three “independent” news articles are the same press release, carrying the store’s media contact.", "T6",
     "They are one source distributed three times, so they don’t corroborate each other."),
    ("Who operates the review site?", "Unresolved",
     "The store is a registered LLC. No business entity matches the review site’s name.", "T7",
     "Many sites are run by individuals or by a company under another name. Absence of a filing proves nothing."),
]


def hero_panel():
    return f"""<aside class="panel" aria-label="Excerpt from the two-website sample report">
    <div class="panel-bar"><i></i><i></i><i></i><span class="panel-title">Fictional demonstration · two websites</span></div>
    <div class="panel-body">
      <div class="panel-k">Research question</div>
      <p class="panel-q">Is the review site that ranks one paddle shop #1 actually run by that shop?</p>
      <div class="obs"><time datetime="2026-11-03T10:26-07:00">2026-11-03<br>10:26 MST</time><p>The review site’s contact page sends media inquiries to <q>press@{SHOP}</q>. <span class="mono" style="color:var(--w2)">[T3] documented</span></p></div>
      <div class="obs"><time datetime="2026-11-03T10:40-07:00">2026-11-03<br>10:40 MST</time><p>Both sites load the same analytics ID. <span class="mono" style="color:var(--w2)">[T5] supported inference</span></p></div>
      <div class="open-pt"><div class="panel-k">Unresolved</div><p>Who owns the review site. No public record names its operator.</p></div>
    </div>
    <div class="panel-foot"><a href="/samples/two-websites.html">Read the full sample →</a><span>Fictional demonstration</span></div>
  </aside>"""


LABEL_CSS = {"Documented": "background:var(--ink);color:var(--lime)", "Supported inference": "background:var(--lime);color:var(--ink)",
             "Unresolved": "background:transparent;color:var(--ink);border:1.5px dashed var(--ink)"}


def label(l):
    return (f'<span class="mono" style="font-size:10.5px;letter-spacing:.1em;text-transform:uppercase;padding:4px 8px;'
            f'white-space:nowrap;border:1.5px solid var(--ink);{LABEL_CSS[l]}">{l}</span>')


def _report():
    _c = crumbs([("Home", "/"), ("Samples", "/samples/"), ("Two websites, one attribution question", "/samples/two-websites.html")], cls="crumbs", style="display:inline")
    claims = "".join(
        f'<tr><td><strong>{escape(q)}</strong></td><td>{label(l)}</td><td>{escape(f)} '
        f'<a class="src" href="/samples/exhibits/{next(e["file"] for e in EXHIBITS if e["id"] == x)}">[{x}]</a>'
        f'<br><span style="color:var(--ink-3);font-size:14px">{escape(alt)}</span></td></tr>'
        for q, l, f, x, alt in CLAIMS)
    exrows = "".join(
        f'<tr><td class="m"><a href="/samples/exhibits/{e["file"]}">{e["id"]}</a></td><td>{e["kind"]}</td>'
        f'<td class="m">{e["when"]}</td><td style="word-break:break-all;font-size:13.5px">{escape(e["url"])}</td></tr>'
        for e in EXHIBITS)
    body = f"""<div class="wrap" style="padding-top:clamp(24px,4vw,48px);padding-bottom:clamp(48px,7vw,90px)">
<div class="meta no-print" style="margin-bottom:16px">{_c[0]} · <a href="/method.html">The Lodge OSINT Method</a></div>
<article class="doc">
  <div class="doc-head">
    <div class="doc-brand">LODGEOSINT<small>ATTRIBUTION ASSESSMENT · REF LO-SAMPLE-AT-01</small></div>
    <div class="sim">Fictional demonstration</div>
  </div>
  <p class="callout lime" style="margin:0 0 22px;font-size:15px"><strong>Fictional demonstration.</strong> Both websites, the client, the dates, the analytics ID and every exhibit are invented to show the method. <span class="mono">.example</span> domains are reserved and don’t exist.</p>
  <h1>Two websites, one attribution question</h1>
  <dl class="kv">
    <dt>Prepared for</dt><dd>Sample client (fictional), a competing paddle shop</dd>
    <dt>Sites</dt><dd><span class="mono">{REV}</span> (a review blog) and <span class="mono">{SHOP}</span> (an online store)</dd>
    <dt>Collected</dt><dd>2026-11-03, America/Denver (MST, UTC−07:00)</dd>
    <dt>Researcher</dt><dd>William Lodge, William Lodge LLC</dd>
  </dl>

  <h2>1. The client’s question</h2>
  <p>“Harborlight Reviews ranks Tidewater Paddle #1 in every guide. Is the review site actually run by the store?” Before starting, I split that into six separate claims, listed below, and we agreed the scope: public sources only, the two sites and anything they link to, one written report with exhibits.</p>

  <h2>2. Answer</h2>
  <p class="finding">Public sources <strong>document</strong> a referral link and a shared media contact between the two sites, and <strong>support the inference</strong> that one party administers analytics for both. They <strong>do not establish</strong> that the store owns, writes or pays for the review site. The record most likely to change this answer is the account holder behind the shared analytics ID or the review site’s hidden registrant. Neither is public.</p>

  <h2>Chronology</h2>
  <p style="font-size:15px;color:var(--ink-3)">Two dates are kept apart: when something happened, and when a source recorded it.</p>
  <div class="tbl-wrap"><table class="tbl">
    <thead><tr><th scope="col">Event date</th><th scope="col">What happened</th><th scope="col">Recorded by</th></tr></thead>
    <tbody>
      <tr><td class="m">2024-01-30</td><td>Tidewater Paddle Co. LLC formed</td><td>State registry, searched 2026-11-03 [<a href="/samples/exhibits/t7-business-search.html">T7</a>]</td></tr>
      <tr><td class="m">2025-01-14</td><td>Review site’s domain registered (owner hidden)</td><td>RDAP, retrieved 2026-11-03 [<a href="/samples/exhibits/t4-registration-records.html">T4</a>]</td></tr>
      <tr><td class="m">by 2025-03-18</td><td><strong>Earliest date the sources document the redirect</strong> to the store</td><td>Public web-archive copy (noted in [<a href="/samples/exhibits/t1-redirect-chain.html">T1</a>])</td></tr>
      <tr><td class="m">2025-06-02 to 06-03</td><td>Same press release published three times</td><td>News sites, captured 2026-11-03 [<a href="/samples/exhibits/t6-syndicated-articles.html">T6</a>]</td></tr>
      <tr><td class="m">2026-11-03</td><td>Redirect and shared press contact still live</td><td>My captures [<a href="/samples/exhibits/t1-redirect-chain.html">T1</a>] [<a href="/samples/exhibits/t3-contact-page.html">T3</a>]</td></tr>
    </tbody>
  </table></div>
  <p style="font-size:15px">“By 2025-03-18” means the redirect existed then; it may have started earlier, before the archive looked.</p>

  <h2>3. The observable link between the sites</h2>
  <p>Readers who click “Buy” on the review site are redirected to the store with <span class="mono">?ref=harborlight</span> [<a href="/samples/exhibits/t1-redirect-chain.html">T1</a>], and the review site’s contact page sends media inquiries to the store’s press address [<a href="/samples/exhibits/t3-contact-page.html">T3</a>]. Those two inspectable records are what prompted the question. A redirect establishes that, on the date it was recorded, the review site’s server was set up to send readers to the store. It doesn’t establish who set it up or why. Each record has an innocent explanation, tested below.</p>

  <h2>4. Source comparison, claim by claim</h2>
  <div class="tbl-wrap"><table class="tbl claims" style="min-width:660px">
    <thead><tr><th scope="col">Claim</th><th scope="col">Label</th><th scope="col">What the sources show · the other explanation</th></tr></thead>
    <tbody>{claims}</tbody>
  </table></div>

  <h2>5. The limit of attribution</h2>
  <ul>
    <li><strong>Documented:</strong> a referral relationship and a shared media contact.</li>
    <li><strong>Supported inference:</strong> shared administration of analytics, by the store or by an agency working for both.</li>
    <li><strong>Unresolved:</strong> ownership of the review site, who writes its reviews, and whether the store pays for coverage beyond the public affiliate rate.</li>
  </ul>
  <p>Saying the store “runs” the review site would go beyond the evidence. Saying the review site is “independent” would too.</p>

  <h2>6. Exhibit index</h2>
  <div class="tbl-wrap"><table class="tbl">
    <thead><tr><th scope="col">ID</th><th scope="col">Type</th><th scope="col">Collected</th><th scope="col">Source</th></tr></thead>
    <tbody>{exrows}</tbody>
  </table></div>

  <h2>7. What was delivered</h2>
  <ul>
    <li>This report, as a web page and a PDF.</li>
    <li>The seven exhibits above, each saved as HTML and PDF with a SHA-256 hash, in one shared folder.</li>
    <li>A one-page note on how to open and check the files.</li>
  </ul>

  <h2>8. Follow-up</h2>
  <p>The client’s next question was: <em>“What would establish who controls the review site?”</em> My answer, in short:</p>
  <ul>
    <li>A written disclosure from the review site itself. The client can simply ask; I drafted a neutral question.</li>
    <li>The analytics account owner, the domain registrant, or hosting account records. These aren’t public. Getting them would take legal process, so that’s a step for the client and their attorney, not further research.</li>
    <li>If a disclosure or record appears, I’d add it as a dated update to this report, keeping the original observations.</li>
  </ul>
  <p>Which path fits depends on the record. The redirect could be captured directly. The review site’s registrant could export their own account history if they chose to. The analytics or billing records of a third party would need counsel’s involvement. Follow-up work is quoted separately. <a href="/services.html#when-the-public-trail-ends">How we help when the public trail ends</a></p>

  <h2>Method</h2>
  <p>This sample follows <a href="/method.html">the Lodge OSINT Method</a>: define the question, preserve the sources, test each explanation, state the limits, deliver and follow through.</p>
  <div class="doc-foot"><span>LodgeOSINT · William Lodge LLC</span><span>Fictional demonstration · simulated exhibits</span></div>
</article>
<div class="callout no-print" style="max-width:880px;margin:28px auto 0">
  <h3>Wondering who is behind a website?</h3>
  <p style="margin-bottom:16px">Send the sites and your question. I’ll say what public sources can and can’t show, and quote the work before you pay.</p>
  <div class="ctas"><a class="btn btn-solid" href="/request.html?service=two-websites">Get a private quote</a><button class="btn btn-ghost" type="button" onclick="window.print()">Print this sample</button></div>
</div>
</div>
"""
    return (head("Sample report: two websites, one attribution question | LodgeOSINT",
                 "Fictional sample: is a review site run by the store it promotes? Claim-by-claim evidence, exhibits and the limits of website attribution.",
                 "/samples/two-websites.html", ld=_c[1]) + nav("/samples/") + body + footer())


def _exhibit(e):
    body = f"""<div class="wrap" style="padding:clamp(24px,4vw,48px) clamp(16px,4vw,56px) clamp(48px,7vw,90px)">
<article class="doc">
  <div class="doc-head"><div class="doc-brand">EXHIBIT {e['id']}<small>LO-SAMPLE-AT-01 · TWO WEBSITES, ONE ATTRIBUTION QUESTION</small></div><div class="sim">Fictional demonstration</div></div>
  <p class="callout lime" style="margin:0 0 18px;font-size:15px"><strong>Fictional demonstration.</strong> A simulated exhibit made up for a sample report. The sites and domains are fictional; this is not a real capture.</p>
  <dl class="kv">
    <dt>Exhibit ID</dt><dd class="mono">{e['id']}</dd>
    <dt>Type</dt><dd>{e['kind']}</dd>
    <dt>Source</dt><dd class="mono" style="word-break:break-all">{escape(e['url'])}</dd>
    <dt>Collected</dt><dd>{e['when']} · <span class="mono">{e['utc']}</span></dd>
    <dt>How obtained</dt><dd>{e['method']}</dd>
    <dt>SHA-256 (of the text below)</dt><dd class="mono" style="word-break:break-all;font-size:12.5px">{sha(e['text'])}</dd>
  </dl>
  <figure style="border:1px solid var(--ink);background:#fff;margin-top:10px">
    <figcaption class="mono" style="font-size:11px;padding:8px 12px;border-bottom:1px solid var(--line);background:var(--paper-2);word-break:break-all">{escape(e['url'])} · {e['utc']}</figcaption>
    {e['frame']}
  </figure>
  <p class="no-print" style="margin-top:22px"><a href="/samples/two-websites.html">← Back to the sample report</a></p>
  <div class="doc-foot"><span>Exhibit {e['id']} · fictional demonstration</span><span>LodgeOSINT sample</span></div>
</article>
</div>
"""
    return (head(f"Exhibit {e['id']} (simulated) — attribution sample | LodgeOSINT",
                 f"Simulated exhibit {e['id']} for the fictional LodgeOSINT two-website attribution sample.",
                 f"/samples/exhibits/{e['file']}", noindex=True) + nav("/samples/") + body + footer())


def pages():
    return [("samples/two-websites.html", _report())] + [(f"samples/exhibits/{e['file']}", _exhibit(e)) for e in EXHIBITS]
