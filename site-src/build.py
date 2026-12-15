#!/usr/bin/env python3
"""Build the LodgeOSINT research-services pages into the repo root (= public_html).

    python3 site-src/build.py            # writes index.html, services.html, request.html,
                                         # samples/*, username-report.html, sitemap.xml
The $9 product pages (order, sample, methodology, status, terms) are hand-maintained;
username-report.html is generated from the pre-launch homepage (site-src/legacy-home.html).
"""
import json
import re
from html import escape
from pathlib import Path

from common import CONTACT, COMPASS, SITE, UPDATED, footer, head, nav
from services import SERVICES
import samples
import samples_two
import method

ROOT = Path(__file__).resolve().parent.parent


def write(rel, text):
    p = ROOT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)
    print("wrote", rel)


def ld(obj):
    return f'<script type="application/ld+json">{json.dumps(obj, ensure_ascii=False)}</script>\n'


ORG = {"@type": "Organization", "@id": f"{SITE}/#organization", "name": "LodgeOSINT",
       "legalName": "William Lodge LLC", "url": f"{SITE}/", "email": CONTACT,
       "founder": {"@id": "https://williamlodge.com/#person"}}
PERSON = {"@type": "Person", "@id": "https://williamlodge.com/#person", "name": "William Lodge",
          "url": "https://williamlodge.com/", "worksFor": {"@id": f"{SITE}/#organization"}}


# ------------------------------------------------------------------ intake form ----
def intake_form(form_id="inq", heading_level="h2", preselect=""):
    opts = "".join(
        f'<option value="{s["id"]}"{" selected" if s["id"] == preselect else ""}>{escape(s["name"])}</option>'
        for s in SERVICES)
    return f"""<form class="inquiry" id="{form_id}" novalidate data-inquiry>
  <div class="form-status" role="alert" aria-live="assertive" tabindex="-1"></div>
  <div class="field">
    <label for="{form_id}-email">Your email</label>
    <input id="{form_id}-email" name="email" type="email" autocomplete="email" inputmode="email" required aria-describedby="{form_id}-email-err">
    <span class="err" id="{form_id}-email-err"></span>
  </div>
  <div class="field">
    <label for="{form_id}-question">Your research question</label>
    <textarea id="{form_id}-question" name="question" required maxlength="4000" aria-describedby="{form_id}-question-hint {form_id}-question-err" placeholder="Example: My order was placed on April 2. Did the returns page say 60 days back then?"></textarea>
    <span class="hint" id="{form_id}-question-hint">A few sentences is plenty. Please leave out confidential evidence, account passwords and anything you wouldn't put in an email. William will ask for what he needs.</span>
    <span class="err" id="{form_id}-question-err"></span>
  </div>
  <div class="field">
    <label for="{form_id}-service">Service <span class="opt">(if you know it)</span></label>
    <select id="{form_id}-service" name="service" aria-describedby="{form_id}-service-err">
      <option value="other"{"" if preselect else " selected"}>Not sure yet</option>
      {opts}
    </select>
    <span class="err" id="{form_id}-service-err"></span>
  </div>
  <div class="field">
    <label for="{form_id}-links">Public links <span class="opt">(optional)</span></label>
    <textarea id="{form_id}-links" name="links" rows="3" style="min-height:96px" inputmode="url" aria-describedby="{form_id}-links-hint {form_id}-links-err" placeholder="https://example.com/returns"></textarea>
    <span class="hint" id="{form_id}-links-hint">Web pages that are already public. One per line, up to 10.</span>
    <span class="err" id="{form_id}-links-err"></span>
  </div>
  <div class="field">
    <label for="{form_id}-deadline">Deadline <span class="opt">(optional)</span></label>
    <input id="{form_id}-deadline" name="deadline" type="text" maxlength="80" placeholder="e.g. before January 10" aria-describedby="{form_id}-deadline-err">
    <span class="err" id="{form_id}-deadline-err"></span>
  </div>
  <div class="hp" aria-hidden="true"><label>Leave this empty <input name="website" tabindex="-1" autocomplete="off"></label></div>
  <div class="submit-row">
    <p class="expect"><strong>What happens next:</strong> William reads your question, checks whether public sources can answer it, and replies by email with a proposed scope and price. Sending this costs nothing and commits you to nothing.</p>
    <button class="btn btn-solid" type="submit">Send research request</button>
    <span class="err" id="{form_id}-form-err"></span>
  </div>
  <noscript><p class="callout">This form needs JavaScript. You can email your question to <a href="mailto:{CONTACT}">{CONTACT}</a> instead.</p></noscript>
</form>"""


# ---------------------------------------------------------------------- homepage ----
QUESTIONS = [
    ("A company changed its website after I complained.", "website-history", "Website history"),
    ("Two stores are using the same product photos.", "image-provenance", "Image provenance"),
    ("My SEO agency says it earned these backlinks. Can someone check?", "backlink-review", "Backlink review"),
]


def home():
    qcards = "".join(
        f'<a class="qcard" href="/services.html#{sid}"><span class="meta">Example question</span>'
        f'<blockquote>“{escape(q)}”</blockquote><span class="tag">Service: <b>{escape(label)}</b> →</span></a>'
        for q, sid, label in QUESTIONS)
    ldj = ld({"@context": "https://schema.org", "@graph": [
        ORG, PERSON,
        {"@type": "WebSite", "@id": f"{SITE}/#website", "url": f"{SITE}/", "name": "LodgeOSINT",
         "publisher": {"@id": f"{SITE}/#organization"}},
        {"@type": "ProfessionalService", "@id": f"{SITE}/#service", "name": "LodgeOSINT open-source research",
         "provider": {"@id": f"{SITE}/#organization"}, "areaServed": "US", "url": f"{SITE}/",
         "description": "Website history, storefront connections, image provenance, vendor verification and other public-source research, documented with dated sources."},
    ]})
    body = f"""<div class="wrap">
<header class="hero">
  <div>
    <div class="eyebrow">William Lodge LLC · Open-source research</div>
    <h1>What do you need <span class="u">documented</span>?</h1>
    <p class="lede">I’m William Lodge. I research websites, businesses, images and public records. You get a written answer with dated sources and a clear account of what the evidence supports.</p>
    <div class="ctas">
      <a class="btn btn-solid" href="/request.html">Start a research request</a>
      <a class="btn btn-ghost" href="/samples/two-websites.html">See a sample report</a>
    </div>
    <p class="meta hero-meta">Public sources and material you choose to share · Scope and price agreed before you pay</p>
  </div>
  {samples_two.hero_panel()}
</header>
</div>

<section class="band alt" id="questions" aria-labelledby="q-h">
  <div class="wrap">
    <div class="sec-head"><div class="sec-num">01</div><div><div class="sec-label">Questions people bring</div>
      <h2 id="q-h">Specific questions get <span class="u">useful</span> answers.</h2></div></div>
    <div class="qgrid">{qcards}</div>
    <p class="meta qnote">These are examples of the kinds of questions I take on, not customer quotes. <a href="/services.html">See all ten services →</a></p>
  </div>
</section>

<section class="band" id="samples" aria-labelledby="s-h">
  <div class="wrap">
    <div class="sec-head"><div class="sec-num">02</div><div><div class="sec-label">Sample reports</div>
      <h2 id="s-h">Read my work <span class="u">before</span> you hire me.</h2></div></div>
    <div class="about">
      <div class="prose">
        <p><strong>Two websites, one attribution question.</strong> Is a review site that ranks one shop #1 actually run by that shop? The sample splits the question into six claims, traces each to an exhibit, and labels it documented, supported inference or unresolved.</p>
        <p style="margin-top:22px" class="ctas"><a class="btn btn-solid" href="/samples/two-websites.html">Open the two-website sample</a></p>
        <p class="meta" style="margin-top:14px">Fictional sites · simulated exhibits · no account needed</p>
        <p style="margin-top:22px"><strong>Also:</strong> a <a href="/samples/website-history.html">website history assessment</a> (a returns page that changed) and the automated <a href="/sample.html">$9 username dossier</a>. Every custom report follows <a href="/method.html">the Lodge OSINT Method</a>.</p>
      </div>
      <div class="facts">
        <div class="fact"><span class="k">Direct answer first</span><span class="v">yes</span></div>
        <div class="fact"><span class="k">Each claim labeled</span><span class="v">documented · inference · unresolved</span></div>
        <div class="fact"><span class="k">Other explanation for each claim</span><span class="v">yes</span></div>
        <div class="fact"><span class="k">Exhibits you can open</span><span class="v">7</span></div>
        <div class="fact"><span class="k">Itemized delivery + follow-up</span><span class="v">yes</span></div>
      </div>
    </div>
  </div>
</section>

<section class="band dark" id="how" aria-labelledby="h-h">
  <div class="wrap">
    <div class="sec-head"><div class="sec-num">03</div><div><div class="sec-label">How hiring works · what it costs</div>
      <h2 id="h-h" style="color:#f0f0f0">You know the price <span class="u">before</span> any work starts.</h2></div></div>
    <div class="steps">
      <div class="step"><div class="n">1</div><h3>Send your question</h3><p>Use the short form. Public links help; confidential material can wait.</p></div>
      <div class="step"><div class="n">2</div><h3>I reply with scope</h3><p>I check whether public sources can answer it, then email a scope, a price and a delivery date. That reply is free.</p></div>
      <div class="step"><div class="n">3</div><h3>You approve and pay</h3><p>If you want to go ahead, I send a Stripe invoice you can pay by card. Nothing is charged until you approve.</p></div>
      <div class="step"><div class="n">4</div><h3>You get the report</h3><p>A written answer with dated sources, captures and a plain list of what the evidence doesn’t show.</p></div>
    </div>
    <div class="prices">
      <div class="price-card hot">
        <div class="pn">Focused question</div>
        <div class="pv">from $95</div>
        <p>One clear question about one website, business, image or record. I confirm the exact price and delivery date in writing before you pay.</p>
        <a class="btn btn-lime" href="/request.html">Ask for a quote</a>
      </div>
      <div class="price-card">
        <div class="pn">Larger project</div>
        <div class="pv">Quoted</div>
        <p>Several sites, a timeline, a link audit or an exhibit set. You get a written scope and a fixed price for that scope.</p>
        <a class="btn" href="/request.html?service=other">Describe the project</a>
      </div>
      <div class="price-card">
        <div class="pn">Username Report (automated)</div>
        <div class="pv">$9 <small>fixed</small></div>
        <p>One username checked across 60 curated sites, delivered as a dated PDF. No human review. Pay once at checkout.</p>
        <a class="btn" href="/username-report.html">See the $9 Username Report</a>
      </div>
    </div>
    <p class="price-note">Custom work is paid by Stripe invoice after you approve the scope. I never ask for card details on this site, and the price doesn’t change unless you change the question.</p>
  </div>
</section>

<section class="band" id="about" aria-labelledby="a-h">
  <div class="wrap about">
    <div>
      <div class="sec-label">The researcher</div>
      <h2 id="a-h">One person, <span class="u">accountable</span> for the answer.</h2>
      <div class="prose">
        <p>I’m William Lodge, based in Denver. I run William Lodge LLC, which operates LodgeOSINT and the free guide <a href="{COMPASS}">OSINTCompass</a>. I spent more than 25 years in AV production, live events and technology project management, where getting the details right and writing them down clearly was the job.</p>
        <p>Every report separates what a source shows from what I infer, gives the date I saw it and lists what I couldn’t find.</p>
      </div>
    </div>
    <div>
      <div class="sec-label">What I don’t do</div>
      <div class="facts">
        <div class="fact"><span class="k">Find a private person’s home address or contacts</span><span class="v">no</span></div>
        <div class="fact"><span class="k">Get into private accounts or messages</span><span class="v">no</span></div>
        <div class="fact"><span class="k">Track anyone’s location</span><span class="v">no</span></div>
        <div class="fact"><span class="k">Screen people for jobs, housing or credit</span><span class="v">no</span></div>
        <div class="fact"><span class="k">Promise evidence will be admitted in court</span><span class="v">no</span></div>
      </div>
    </div>
  </div>
</section>

<section class="band alt" id="start" aria-labelledby="f-h">
  <div class="wrap form-grid">
    <div>
      <div class="sec-label">Start a research request</div>
      <h2 id="f-h">Tell me what you need <span class="u">documented</span>.</h2>
      {intake_form("home")}
    </div>
    <aside>
      <div class="aside-box"><h3>Good to include</h3><ul><li>The page, shop, image or record you’re asking about</li><li>Dates that matter, like when you bought something</li><li>What you’ll use the answer for</li></ul></div>
      <div class="aside-box"><h3>Leave out for now</h3><ul><li>Confidential documents and private correspondence</li><li>Passwords or account access</li><li>Anything you wouldn’t put in an email</li></ul></div>
      <div class="aside-box"><h3>How I work</h3><p>Every report follows <a href="/method.html">the Lodge OSINT Method</a>: each claim is labeled documented, supported inference or unresolved.</p></div>
      <div class="aside-box"><h3>Prefer email?</h3><p>Write to <a href="mailto:{CONTACT}">{CONTACT}</a>.</p></div>
    </aside>
  </div>
</section>
"""
    legacy = """<script>
/* Old homepage fragments belonged to the $9 Username Report, which moved to /username-report.html. */
(function(){var h=location.hash.slice(1);var old={request:1,pricing:1,process:1,compare:1,guardrails:1,what:1,sample:1,top:0};
if(old[h]){location.replace('/username-report.html#'+h);}})();
</script>
"""
    return (head("LodgeOSINT — Website history, evidence & open-source research by William Lodge",
                 "Hire William Lodge for open-source research: website history, storefront connections, image provenance and vendor checks. A written answer with dated sources. Scope and price agreed first.",
                 "/", extra=legacy, ld=ldj)
            + nav("/") + body + footer())


# ---------------------------------------------------------------------- services ----
def services_page():
    idx = "".join(f'<a href="#{s["id"]}">{escape(s["short"])}</a>' for s in SERVICES)
    blocks = []
    for i, s in enumerate(SERVICES, 1):
        exam = "".join(f"<li>{escape(x)}</li>" for x in s["examine"])
        sample = (f'<a class="btn btn-ghost" href="{s["sample"]}">See a sample report</a>' if s.get("sample") else "")
        extra = ""
        if s["id"] == "footprint-review":
            extra = ('<a class="btn btn-ghost" href="/username-report.html">$9 Username Report (automated)</a>')
        blocks.append(f"""<section class="svc" id="{s['id']}" aria-labelledby="{s['id']}-h">
  <div>
    <div class="sec-label">{i:02d} · Service</div>
    <h2 id="{s['id']}-h">{escape(s['name'])}</h2>
    <p class="ask">“{escape(s['ask'])}”</p>
    <div class="acts">
      <a class="btn btn-solid" href="/request.html?service={s['id']}">Ask about this</a>
      {sample}{extra}
    </div>
  </div>
  <dl>
    <div><dt>What I examine</dt><dd><ul style="padding-left:18px;display:grid;gap:6px">{exam}</ul></dd></div>
    <div><dt>What you receive</dt><dd>{escape(s['receive'])}</dd></div>
    <div><dt>Limits</dt><dd>{escape(s['limits'])}</dd></div>
    <div><dt>How it’s done</dt><dd><a href="/method.html">The Lodge OSINT Method</a>: every claim labeled documented, supported inference or unresolved.</dd></div>
  </dl>
</section>""")
    ldj = ld({"@context": "https://schema.org", "@graph": [ORG, {
        "@type": "ItemList", "name": "LodgeOSINT research services",
        "itemListElement": [{"@type": "ListItem", "position": i, "url": f"{SITE}/services.html#{s['id']}",
                             "name": s["name"]} for i, s in enumerate(SERVICES, 1)]}]})
    body = f"""<div class="wrap">
<header class="hero" style="grid-template-columns:1fr;padding-bottom:28px">
  <div>
    <div class="eyebrow">Services · William Lodge LLC</div>
    <h1 style="font-size:clamp(2.5rem,5.6vw,5rem)">Research services, <span class="u">question first</span>.</h1>
    <p class="lede">Each service starts with a real question. I check public sources and anything you choose to share, then give you a written answer with dated sources. Focused questions start at $95; I quote every job before you pay.</p>
    <nav class="svc-index" aria-label="Services on this page">{idx}</nav>
  </div>
</header>
{''.join(blocks)}
<div class="callout lime" style="margin:10px 0 clamp(56px,8vw,100px)">
  <h3>Not sure which one fits?</h3>
  <p style="margin-bottom:16px">Describe the question in your own words. I’ll tell you whether it can be answered and what it would cost, at no charge.</p>
  <a class="btn btn-solid" href="/request.html?service=other">Start a research request</a>
</div>
</div>
"""
    return (head("Research services — website history, image provenance, vendor checks | LodgeOSINT",
                 "Ten open-source research services from William Lodge: what each one examines, what you receive and its limits. Quoted before you pay.",
                 "/services.html", ld=ldj) + nav("/services.html") + body + footer())


# ----------------------------------------------------------------------- request ----
def request_page():
    body = f"""<div class="wrap">
<section class="band" style="padding-top:clamp(36px,6vw,72px)" aria-labelledby="r-h">
  <div class="form-grid">
    <div>
      <div class="eyebrow">Research request</div>
      <h1 id="r-h" style="font-size:clamp(2.4rem,5vw,4.4rem)">Start a <span class="u">research request</span>.</h1>
      <p class="lede" style="margin-bottom:12px">Five short fields. William replies by email with a scope and a price. Nothing is charged until you approve.</p>
      <p class="svc-chosen" data-svc-note hidden></p>
      {intake_form("req")}
    </div>
    <aside>
      <div class="aside-box"><h3>How it works</h3><ul><li>William checks whether public sources can answer the question.</li><li>He replies with a scope, a price and a delivery date. Focused questions start at $95.</li><li>If you go ahead, you pay a Stripe invoice by card. No card details are collected on this site.</li></ul></div>
      <div class="aside-box"><h3>How the work is done</h3><p><a href="/method.html">The Lodge OSINT Method</a> · <a href="/samples/two-websites.html">a sample report</a></p></div>
      <div class="aside-box"><h3>Want a fixed-price report instead?</h3><p>The automated <a href="/username-report.html">$9 Username Report</a> checks one username across 60 sites and doesn’t involve a person.</p></div>
      <div class="aside-box"><h3>Not on the menu</h3><p>No home addresses of private people, no access to private accounts, no location tracking and no screening for jobs, housing or credit.</p></div>
      <div class="aside-box"><h3>Prefer email?</h3><p><a href="mailto:{CONTACT}">{CONTACT}</a></p></div>
    </aside>
  </div>
</section>
</div>
"""
    return (head("Start a research request | LodgeOSINT",
                 "Send William Lodge your research question. He replies with a scope and price before any work starts.",
                 "/request.html") + nav("/request.html") + body + footer())


# ------------------------------------------------------------- legacy $9 homepage ----
def username_report():
    src = (Path(__file__).resolve().parent / "legacy-home.html").read_text()
    s = src
    s = s.replace('<link rel="canonical" href="https://lodgeosint.com/">',
                  '<link rel="canonical" href="https://lodgeosint.com/username-report.html">')
    s = s.replace('<meta property="og:url" content="https://lodgeosint.com/">',
                  '<meta property="og:url" content="https://lodgeosint.com/username-report.html">')
    s = s.replace("<title>LodgeOSINT — Digital Footprint Reports</title>",
                  "<title>$9 Username Report — Digital Footprint Reports | LodgeOSINT</title>")
    s = s.replace('"@id": "https://lodgeosint.com/#webpage",\n   "url": "https://lodgeosint.com/",',
                  '"@id": "https://lodgeosint.com/username-report.html#webpage",\n   "url": "https://lodgeosint.com/username-report.html",')
    s = s.replace('"name": "LodgeOSINT",\n   "url": "https://lodgeosint.com/",\n   "founder"',
                  '"name": "LodgeOSINT",\n   "legalName": "William Lodge LLC",\n   "url": "https://lodgeosint.com/",\n   "founder"')
    s = s.replace('<a class="wordmark" href="#top">', '<a class="wordmark" href="/">')
    s = s.replace('<div class="navlinks">\n    <a href="/sample.html">Sample Dossier</a>',
                  '<div class="navlinks">\n    <a href="/">Research services</a>\n    <a href="/sample.html">Sample Dossier</a>')
    s = s.replace("Order a Report</a>\n  </div>\n  <div class=\"nav-status\">",
                  "Order — $9</a>\n  </div>\n  <div class=\"nav-status\">")
    s = s.replace('<div class="eyebrow">Case File №001 — Digital Footprint Reports</div>',
                  '<div class="eyebrow">$9 Username Report — automated, fixed price</div>')
    s = s.replace('<a class="btn btn-solid" href="#request">Request a Report</a>',
                  '<a class="btn btn-solid" href="/order.html">Order the $9 report</a>')
    s = s.replace('<a class="btn btn-solid" href="#request">Request — $9</a>',
                  '<a class="btn btn-solid" href="/order.html">Order — $9</a>')
    s = s.replace('Order a Report →</a>', 'Order the $9 Report →</a>')
    s = s.replace("""<div class="hero-meta">Defensive OSINT only""",
                  """<p class="hero-sub" style="margin:26px 0 0;font-size:15.5px">Need a person to research a website, business or image instead? <a href="/services.html" style="color:inherit">See research services</a>.</p>
    <div class="hero-meta">Defensive OSINT only""")
    s = s.replace('<div class="f">© 2026 LodgeOSINT · William Lodge</div>',
                  '<div class="f">© 2026 William Lodge LLC · operator of LodgeOSINT</div>')
    s = s.replace('<div class="f">Defensive OSINT · Authorized Use Only</div>',
                  '<div class="f"><a href="/">Research services</a> · <a href="https://osintcompass.com/">Free OSINT tools &amp; guides</a></div>')
    for needle in ['href="/order.html">Order the $9 report', 'Research services</a>\n    <a href="/sample.html">',
                   'username-report.html#webpage', 'William Lodge LLC · operator']:
        assert needle in s, needle
    return s


# ----------------------------------------------------------------------- sitemap ----
def sitemap():
    urls = [("/", UPDATED), ("/services.html", UPDATED), ("/request.html", UPDATED), ("/samples/", UPDATED),
            ("/samples/two-websites.html", UPDATED), ("/samples/website-history.html", UPDATED), ("/method.html", UPDATED), ("/username-report.html", UPDATED),
            ("/sample.html", "2026-11-13"), ("/methodology.html", "2026-11-13"), ("/order.html", "2026-11-13"),
            ("/terms.html", "2026-10-14")]
    rows = "\n".join(f"  <url><loc>{SITE}{u}</loc><lastmod>{d}</lastmod></url>" for u, d in urls)
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{rows}\n</urlset>\n'


if __name__ == "__main__":
    write("index.html", home())
    write("services.html", services_page())
    write("request.html", request_page())
    write("username-report.html", username_report())
    for rel, html in samples.pages():
        write(rel, html)
    write("method.html", method.page())
    for rel, html in samples_two.pages():
        write(rel, html)
    write("sitemap.xml", sitemap())
