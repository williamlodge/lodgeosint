#!/usr/bin/env python3
"""Build the LodgeOSINT research-services pages into the repo root (= public_html).

    python3 site-src/build.py
writes index, services, request, about, privacy, method, username-report, samples/*, sitemap.xml
and backend/app/service_catalog.py (the service ids the API accepts).
The $5 product pages (order, sample, methodology, status, terms) are hand-maintained;
username-report.html is generated from the pre-launch homepage (site-src/legacy-home.html).
Brief v2 (2026-12-15): the $5 report was shown as COMING SOON, then reopened the same day (NINE_DOLLAR_OPEN in common.py).
"""
import json
from html import escape
from pathlib import Path

from common import CONTACT, COMPASS, FEATURES, LINKEDIN, NINE_DOLLAR_OPEN, SITE, STAGING, UPDATED, footer, head, nav
import os
import blog
from services import BY_ID, CATEGORIES, EXTRA_SERVICES, LEGACY, ROWS, TIERS
import samples
import samples_two
import samples_chrono
import method

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(os.environ.get("LODGE_OUT", ROOT))   # staging builds write somewhere else
# NINE_DOLLAR_OPEN lives in common.py so the menu, footer and samples follow it too.


def write(rel, text):
    p = OUT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)
    print("wrote", rel)


def ld(obj):
    return f'<script type="application/ld+json">{json.dumps(obj, ensure_ascii=False)}</script>\n'


ORG = {"@type": "Organization", "@id": f"{SITE}/#organization", "name": "LodgeOSINT",
       "legalName": "William Lodge LLC", "url": f"{SITE}/", "email": CONTACT,
       "logo": f"{SITE}/brand/icon-512.png",
       "founder": {"@id": "https://williamlodge.com/#person"}}
PERSON = {"@type": "Person", "@id": "https://williamlodge.com/#person", "name": "William Lodge",
          "url": "https://williamlodge.com/", "jobTitle": "Open-source intelligence (OSINT) researcher",
          "worksFor": {"@id": f"{SITE}/#organization"},
          "address": {"@type": "PostalAddress", "addressLocality": "Denver", "addressRegion": "CO", "addressCountry": "US"},
          "knowsAbout": ["Open-source intelligence", "Website history research", "Business and vendor verification",
                         "Image provenance", "Public records requests", "Chronologies and exhibit indexes"],
          "sameAs": [LINKEDIN, "https://x.com/williamlodgex", "https://github.com/williamlodge",
                     "https://williamlodge.com/", "https://osintcompass.com/"]}

CAREER = [
    ("1997", "The early web",
     "Built my first web pages and helped maintain an independent music website: hand-coded pages, encoded audio and a guestbook."),
    ("Production", "Live sound, theatre and broadcast",
     "Years behind the scenes, where problems get solved under pressure and the technology has to work for the people using it."),
    ("Cox Enterprises", "12 years managing audiovisual technology",
     "I spent 12 years managing audiovisual technology at Cox Enterprises. I managed large budgets and evaluated and introduced "
     "new audio and video technology for meetings and conferences on the corporate campus. It taught me to plan in writing, "
     "track every moving part and who owns it, and leave a record the next person can follow."),
    ("Insurance", "Co-owner, independent insurance agency",
     "Held a property and casualty license and worked directly with claims adjusters. That license is career history; I don’t hold one now."),
    ("Today", "LodgeOSINT and OSINTCompass",
     "Open-source research for clients through William Lodge LLC in Denver, and OSINTCompass, a free guide to doing your own research. "
     "I also build and run my own websites and servers."),
]

QUOTE_NOTE = "Send your question for free. You’ll receive a written quote first and a private link to pay by card after you approve."

PRIVATE_NOTE = """<div class="callout" style="margin:0 0 18px;padding:16px 18px">
      <h3 style="margin-bottom:6px">Your inquiry stays private</h3>
      <p style="font-size:15.5px;color:var(--ink-3)">We keep inquiries and reports private. We don’t sell your information or ask for Google reviews. <a href="/privacy.html">Privacy &amp; Trust</a></p>
    </div>"""

EXPERIENCE = ("I’ve prepared my own filings, from an administrative discrimination complaint to a formal objection when a "
              "complaint was closed. I also co-owned an independent insurance agency, held a property and casualty insurance "
              "license, and worked directly with claims adjusters. Those experiences shape how I prepare a file: put events "
              "in order, connect each point to a record, and identify what still needs an answer.")

RECENT = ("A former professional athlete asked me to trace the history of two websites and find out what public records "
          "could establish about who ran them. I delivered a written assessment for his attorneys, with dated sources and "
          "an explanation of which connections I could verify and which questions remained open.")

TRAIL_ENDS = ("If the answer is in a public filing, I’ll identify the office and show you how to request it. If it is in your "
              "own account, I’ll guide you through the provider’s export or support process. If the remaining question depends "
              "on another party’s private records, I can give your attorney a short memo explaining what is missing, who may "
              "hold it, which dates matter, and how it could change the finding. Counsel decides whether and how to seek it. "
              "With your authorization, I can organize the records you or your attorney receive and update the report.")


# ------------------------------------------------------------------ intake form ----
def intake_form(form_id="inq"):
    groups = "".join(
        f'<optgroup label="{escape(c["short"])}">' + "".join(
            f'<option value="{r["id"]}">{escape(r["name"])}</option>' for r in c["rows"]) + "</optgroup>"
        for c in CATEGORIES)
    consent = ""
    if FEATURES:
        groups = ('<optgroup label="Three-question menu">' + "".join(
            f'<option value="{k}">{escape(v.split(": ", 1)[1])}</option>' for k, v in EXTRA_SERVICES.items()) + "</optgroup>") + groups
        consent = f"""<fieldset class="field consent" data-consent hidden>
    <legend>Whose information is this about?</legend>
    <label class="radio"><input type="radio" name="consent" value="self"> Me. I am asking about my own information.</label>
    <label class="radio"><input type="radio" name="consent" value="documented"> Someone who has given me documented consent to ask (William will ask to see it).</label>
    <span class="hint">Personal footprint audits are only for the requester, or for a person who has given documented consent.</span>
    <span class="err" id="{form_id}-consent-err"></span>
  </fieldset>
  """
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
    <span class="hint" id="{form_id}-question-hint">A few sentences is plenty, and you can describe several related needs in one request. Please save sensitive files, confidential evidence and passwords for a delivery channel we agree on later.</span>
    <span class="err" id="{form_id}-question-err"></span>
  </div>
  <div class="field">
    <label for="{form_id}-service">Service <span class="opt">(optional)</span></label>
    <select id="{form_id}-service" name="service" aria-describedby="{form_id}-service-err">
      <option value="other" selected>Not sure / describe something else</option>
      {groups}
    </select>
    <span class="err" id="{form_id}-service-err"></span>
  </div>
  {consent}<div class="field">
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
    {PRIVATE_NOTE}
    <p class="expect"><strong>What happens next:</strong> William reads your question, checks whether it can be answered, and replies by email with a proposed scope, price and turnaround estimate. Sending this costs nothing and commits you to nothing.</p>
    <button class="btn btn-solid" type="submit">Get a private quote</button>
    <p class="quote-note">{QUOTE_NOTE}</p>
    <span class="err" id="{form_id}-form-err"></span>
  </div>
  <noscript><p class="callout">This form needs JavaScript. You can email your question to <a href="mailto:{CONTACT}">{CONTACT}</a> instead.</p></noscript>
</form>"""


def examples_json():
    """Example questions the form pre-fills (editable) when a service is chosen from the directory."""
    data = {r["id"]: {"name": r["name"], "ask": r["ask"]} for r in ROWS}
    data["_legacy"] = LEGACY
    return f'<script type="application/json" id="svc-examples">{json.dumps(data, ensure_ascii=False)}</script>\n'


def nine_card():
    if NINE_DOLLAR_OPEN:
        return """<div class="price-strip"><div><span class="pn">Automated · Username Report · $5</span>
        <p>One username checked across 60 curated sites and emailed as a dated PDF. Software only, no human review. Pay once at checkout.</p></div>
        <div class="strip-acts"><a class="btn btn-lime" href="/order.html">Buy report · $5</a><a class="strip-link" href="/username-report.html">What’s in it</a></div></div>"""
    return """<div class="price-strip"><div><span class="pn">Automated · Username Report · $5 · coming soon</span>
        <p>One username checked across 60 curated sites, delivered as a dated PDF, without a person reviewing it. Not open for orders yet.</p></div>
        <a class="btn" href="/username-report.html">What it will include</a></div>"""


# ---------------------------------------------------------------------- homepage ----
FEATURED = ["two-websites", "website-history", "vendor-verification"]


def home():
    qcards = "".join(
        f'<a class="qcard" href="/request.html?service={sid}"><span class="meta">{escape(BY_ID[sid]["cat_name"].split(",")[0])}</span>'
        f'<blockquote>“{escape(BY_ID[sid]["ask"])}”</blockquote><span class="tag">Ask about this <b>→</b></span></a>'
        for sid in FEATURED)
    ldj = ld({"@context": "https://schema.org", "@graph": [
        ORG, PERSON,
        {"@type": "WebSite", "@id": f"{SITE}/#website", "url": f"{SITE}/", "name": "LodgeOSINT",
         "publisher": {"@id": f"{SITE}/#organization"}},
        {"@type": "ProfessionalService", "@id": f"{SITE}/#service", "name": "LodgeOSINT research",
         "provider": {"@id": f"{SITE}/#organization"}, "areaServed": "US", "url": f"{SITE}/",
         "description": "Factual research and document preparation: website history, business and vendor checks, image provenance, records chronologies. Written answers with dated sources."},
    ]})
    body = f"""<div class="wrap">
<header class="hero">
  <div>
    <div class="eyebrow">William Lodge · William Lodge LLC</div>
    <h1>What do you need <span class="u">documented</span>?</h1>
    <p class="lede">I research websites, businesses, images and public records, and deliver a written answer with dated sources.</p>
    <div class="ctas">
      <a class="btn btn-solid" href="/request.html">Start a research request</a>
      <a class="btn btn-ghost" href="/samples/two-websites.html">See a sample report</a>
    </div>
    <p class="meta hero-meta">Public sources and material you authorize · scope and price agreed before you pay</p>
  </div>
  {samples_two.hero_panel()}
</header>
{home_menu()}</div>

<section class="band dark" id="experience" aria-labelledby="x-h" style="padding:clamp(48px,7vw,90px) 0">
  <div class="wrap about">
    <div>
      <div class="sec-label">In my own words</div>
      <h2 id="x-h" style="color:#f0f0f0">Events in order. Every point tied to a <span class="u">record</span>.</h2>
    </div>
    <div>
      <blockquote style="font-size:clamp(1.05rem,1.6vw,1.25rem);line-height:1.6;color:rgba(240,240,240,.9);border-left:3px solid var(--lime);padding-left:18px">{escape(EXPERIENCE)}</blockquote>
      <p style="margin-top:18px;color:rgba(240,240,240,.8)">Before research, I spent 12 years managing audiovisual technology at Cox Enterprises, where I managed large budgets and evaluated and introduced new audio and video technology for corporate meetings and conferences.</p>
      <p style="margin-top:18px"><a href="{LINKEDIN}" rel="me noopener" style="color:var(--lime)">William Lodge on LinkedIn</a> · <a href="/about.html" style="color:var(--lime)">More about William →</a></p>
    </div>
  </div>
</section>

<section class="band" id="recent-work" aria-labelledby="r-h">
  <div class="wrap about">
    <div>
      <div class="sec-label">Recent work</div>
      <h2 id="r-h">Two websites, <span class="u">one question</span>.</h2>
      <div class="prose"><p>{escape(RECENT)}</p>
      <p class="meta" style="margin-top:14px">Client details, exhibits and fees stay private. Each new client gets a turnaround estimate after scoping.</p></div>
    </div>
    <div class="callout lime" style="margin-top:0">
      <div class="sec-label">Fictional demonstration</div>
      <h3 style="font-family:'Antic Didone',serif;font-size:1.7rem;text-transform:none;letter-spacing:0;font-weight:400">Two websites, one attribution question</h3>
      <p style="margin:8px 0 16px">Invented domains and two dated records: what a redirect establishes, the earliest date the sources document it, and what it would take to identify the operator.</p>
      <div class="ctas"><a class="btn btn-solid" href="/samples/two-websites.html">Read the demonstration</a><a class="btn btn-ghost" href="/method.html">The method</a></div>
    </div>
  </div>
</section>

<section class="band alt" id="questions" aria-labelledby="q-h">
  <div class="wrap">
    <div class="sec-head"><div class="sec-num">01</div><div><div class="sec-label">Questions people bring</div>
      <h2 id="q-h">Specific questions get <span class="u">useful</span> answers.</h2></div></div>
    <div class="qgrid">{qcards}</div>
    <p class="qnote ctas" style="margin-top:22px"><a class="btn btn-solid" href="/services.html">See all services</a></p>
    <p class="meta qnote">Examples of the kinds of questions I take on, not customer quotes. Each is subject to feasibility.</p>
  </div>
</section>

<section class="band dark" id="how" aria-labelledby="h-h">
  <div class="wrap">
    <div class="sec-head"><div class="sec-num">02</div><div><div class="sec-label">How hiring works · what it costs</div>
      <h2 id="h-h" style="color:#f0f0f0">You know the price <span class="u">before</span> any work starts.</h2></div></div>
    <div class="steps">
      <div class="step"><div class="n">1</div><h3>Send your question</h3><p>Use the short form. Public links help; sensitive files can wait.</p></div>
      <div class="step"><div class="n">2</div><h3>I reply with scope</h3><p>I check whether it can be answered, then email a scope, a price and a turnaround estimate. That reply is free.</p></div>
      <div class="step"><div class="n">3</div><h3>You approve and pay</h3><p>If you go ahead, Stripe emails you an invoice you can pay by card. Nothing is charged until you approve.</p></div>
      <div class="step"><div class="n">4</div><h3>You get the report</h3><p>A written answer with dated sources, exhibits and a plain list of what the evidence doesn’t show.</p></div>
    </div>
    <div class="prices">
      <div class="price-card hot">
        <div class="pn">Focused Research Check</div>
        <div class="pv"><small>from</small> $95</div>
        <p>One narrow question, such as “What did this warranty page say when I bought the product?” A concise written answer with dated sources and any gaps.</p>
        <a class="btn btn-lime" href="/request.html">Get a private quote</a>
      </div>
      <div class="price-card">
        <div class="pn">Documented Assessment</div>
        <div class="pv"><small>from</small> $295</div>
        <p>One defined issue that needs several sources compared, such as “What connects these two websites?” A written report with a chronology, exhibits, findings and what remains uncertain. <a href="/samples/two-websites.html" style="color:inherit">See a fictional example</a>.</p>
        <a class="btn" href="/request.html?service=two-websites">Get a private quote</a>
      </div>
      <div class="price-card">
        <div class="pn">Extended Research Project</div>
        <div class="pv">Custom <small>fixed quote</small></div>
        <p>A larger record set, several entities, or follow-up research with counsel. We agree on the questions, deliverables, fee and turnaround before work begins.</p>
        <a class="btn" href="/request.html?service=other">Get a private quote</a>
      </div>
    </div>
    {nine_card()}
    <p class="price-note">{QUOTE_NOTE} William confirms one fixed fee for the whole engagement before billing, and research starts once payment is confirmed. Card details are never entered on this site.</p>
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
      <div class="aside-box"><h3>Good to include</h3><ul><li>The page, business, image or record you’re asking about</li><li>Dates that matter</li><li>What you’ll use the answer for</li></ul></div>
      <div class="aside-box"><h3>Save for later</h3><ul><li>Sensitive files and private correspondence</li><li>Passwords or account access (I never need them)</li></ul></div>
      <div class="aside-box"><h3>How I work</h3><p><a href="/method.html">The Lodge OSINT Method</a>: every claim labeled documented, supported inference or unresolved.</p></div>
      <div class="aside-box"><h3>Prefer email?</h3><p><a href="mailto:{CONTACT}">{CONTACT}</a></p></div>
    </aside>
  </div>
</section>
"""
    legacy = """<script>
/* Old homepage fragments belonged to the $5 Username Report, which moved to /username-report.html. */
(function(){var h=location.hash.slice(1);var old={request:1,pricing:1,process:1,compare:1,guardrails:1,what:1,sample:1};
if(old[h]){location.replace('/username-report.html#'+h);}})();
</script>
"""
    return (head("LodgeOSINT — research and documentation by William Lodge",
                 "Hire an OSINT researcher for website history, business and vendor checks, image provenance and records chronologies. Written answers with dated sources.",
                 "/", extra=legacy + examples_json(), ld=ldj)
            + nav("/") + body + footer())


# ---------------------------------------------------------------------- services ----
def shop_menu(h="h3"):
    if not FEATURES:
        return ""
    import shop
    return shop.three_questions(h) + "\n"


def home_menu():
    return ('<div style="padding-bottom:clamp(40px,6vw,72px)">' + shop_menu("h3") + "</div>\n") if FEATURES else ""


def services_page():
    jump = "".join(f'<a href="#{c["id"]}">{escape(c["short"])}</a>' for c in CATEGORIES)
    cats = []
    for i, c in enumerate(CATEGORIES, 1):
        rows = []
        for r in c["rows"]:
            extra = ""
            if r.get("sample"):
                extra += f' · <a href="{r["sample"]}">See a fictional demonstration</a>'
            tier_name, tier_price = TIERS[r["tier"]]
            buy = ""
            if r.get("extra"):
                buy = f'<a class="btn" href="{r["extra"][0]}">{escape(r["extra"][1])}</a>'
            rows.append(f"""<li class="svc-row" id="{r['id']}">
      <p class="ask" style="margin-bottom:8px">“{escape(r['ask'])}”</p>
      <p><strong>What you get:</strong> {escape(r['deliver'])}</p>
      <p class="tier"><span class="tier-p">{escape(tier_price)}</span> {escape(tier_name)}</p>
      <div class="acts" style="margin-top:12px"><a class="btn btn-solid" href="/request.html?service={r['id']}">Get a private quote</a>
        <p class="quote-note">{escape(QUOTE_NOTE)}</p>{buy}</div>
      <p class="meta" style="margin-top:8px">{escape(r['name'])}{extra}</p>
    </li>""")
        trail = ""
        if c["id"] == "counsel-support":
            trail = f"""<div class="callout lime" id="when-the-public-trail-ends" style="margin-top:18px">
      <h3>How we help when the public trail ends</h3>
      <p style="margin-top:6px">{escape(TRAIL_ENDS)}</p>
      <p class="meta" style="margin-top:12px">Factual research, documentation and official request channels only. Court filings for others, subpoenas, legal strategy, claim negotiation and promises that a provider will disclose records are outside this offer.</p>
    </div>"""
        cats.append(f"""<section class="svc-cat" id="{c['id']}" aria-labelledby="{c['id']}-h">
  <div class="sec-label">{i:02d}</div>
  <h2 id="{c['id']}-h" style="font-size:clamp(1.7rem,3.2vw,2.6rem)">{escape(c['name'])}</h2>
  <ul class="svc-list">{''.join(rows)}</ul>{trail}
</section>""")
    ldj = ld({"@context": "https://schema.org", "@graph": [ORG, {
        "@type": "ItemList", "name": "LodgeOSINT research services",
        "itemListElement": [{"@type": "ListItem", "position": i, "url": f"{SITE}/services.html#{c['id']}",
                             "name": c["name"]} for i, c in enumerate(CATEGORIES, 1)]}]})
    body = f"""<div class="wrap">
<header class="hero" style="grid-template-columns:1fr;padding-bottom:20px">
  <div>
    <div class="eyebrow">Services · William Lodge LLC</div>
    <h1 style="font-size:clamp(2.5rem,5.6vw,5rem)">What people <span class="u">ask me</span> to document.</h1>
    <p class="lede">Each example shows a kind of question and what I’d deliver, subject to feasibility. Tap one to open the request form with it filled in, then edit it to fit. Focused research checks start at $95 and documented assessments at $295. I quote every job before you pay.</p>
    <nav class="svc-index" aria-label="Service categories">{jump}<a href="/request.html?service=other">Describe something else</a></nav>
  </div>
</header>
{shop_menu()}{''.join(cats)}
<div class="callout" id="what-i-dont-do" style="margin:10px 0 18px">
  <h3>What I don’t do</h3>
  <p>No doxxing or finding private people’s home details, no live tracking, no getting into private accounts, and no screening people for jobs, housing or credit. I work from public sources and material you’re authorized to share.</p>
</div>
<div class="callout lime" style="margin:0 0 clamp(56px,8vw,100px)">
  <h3>Describe something else</h3>
  <p style="margin-bottom:16px">Not on the list? Describe the question in your own words. I’ll tell you whether it can be answered and what it would cost, at no charge.</p>
  <a class="btn btn-solid" href="/request.html?service=other">Describe something else</a>
</div>
</div>
<script>
/* Old anchors from the first services page keep working. */
(function(){{var m={json.dumps(LEGACY)},h=location.hash.slice(1);if(m[h]){{location.replace('#'+m[h]);}}}})();
</script>
"""
    return (head("Research services — websites, businesses, images, records | LodgeOSINT",
                 "Online research services: website ownership and history, vendor checks, image provenance, brand impersonation, records requests and chronologies for counsel.",
                 "/services.html", ld=ldj) + nav("/services.html") + body + footer())


# ----------------------------------------------------------------------- request ----
def request_page():
    body = f"""<div class="wrap">
<section class="band" style="padding-top:clamp(36px,6vw,72px)" aria-labelledby="r-h">
  <div class="form-grid">
    <div>
      <div class="eyebrow">Research request</div>
      <h1 id="r-h" style="font-size:clamp(2.4rem,5vw,4.4rem)">Start a <span class="u">research request</span>.</h1>
      <p class="lede" style="margin-bottom:12px">Only your email and question are required. William replies with a scope, a price and a turnaround estimate. Nothing is charged until you approve.</p>
      <p class="svc-chosen" data-svc-note hidden></p>
      {intake_form("req")}
    </div>
    <aside>
      <div class="aside-box"><h3>How it works</h3><ul><li>William checks whether the question can be answered.</li><li>He replies with a scope, price and turnaround estimate. Focused research checks start at $95; documented assessments at $295.</li><li>If you go ahead, Stripe emails you an invoice you can pay by card. No card details are collected on this site.</li></ul></div>
      <div class="aside-box"><h3>How the work is done</h3><p><a href="/method.html">The Lodge OSINT Method</a> · <a href="/samples/two-websites.html">a fictional demonstration</a></p></div>
      <div class="aside-box"><h3>Not on the menu</h3><p>No doxxing, no private-account access, no location tracking and no screening for jobs, housing or credit.</p></div>
      <div class="aside-box"><h3>Privacy</h3><p>Your question goes to William and is stored on our server, not in analytics or ad tools. <a href="/privacy.html">Privacy &amp; Trust</a></p></div>
    </aside>
  </div>
</section>
</div>
"""
    return (head("Start a research request | LodgeOSINT",
                 "Send William Lodge your research question. He replies with a scope, price and turnaround estimate before any work starts.",
                 "/request.html", extra=examples_json()) + nav("/request.html") + body + footer())


# -------------------------------------------------------------------------- about ----
def about_page():
    career = "".join(f'<li><span class="when">{escape(w)}</span><div><h3>{escape(h)}</h3><p>{escape(d)}</p></div></li>'
                     for w, h, d in CAREER)
    body = f"""<div class="wrap" style="padding-bottom:clamp(56px,8vw,100px)">
<header class="hero" style="grid-template-columns:1fr;padding-bottom:20px">
  <div><div class="eyebrow">About</div>
  <h1 style="font-size:clamp(2.5rem,5.6vw,5rem)">William <span class="u">Lodge</span>.</h1>
  <p class="lede">I research websites, businesses, images and public records, and deliver a written answer with dated sources. I run LodgeOSINT through William Lodge LLC in Denver, Colorado.</p>
  <p class="ctas" style="margin-top:22px"><a class="btn btn-solid" href="{LINKEDIN}" rel="me noopener" target="_blank">Connect on LinkedIn</a><a class="btn btn-ghost" href="/request.html">Start a research request</a></p></div>
</header>
<section class="career" aria-labelledby="career-h">
  <div class="sec-label">Career</div>
  <h2 id="career-h">From corporate production to open-source <span class="u">research</span>.</h2>
  <ol class="career-list">{career}</ol>
  <p class="meta" style="margin-top:14px">Full work history: <a href="{LINKEDIN}" rel="me noopener" target="_blank">linkedin.com/in/williamlodge12</a></p>
</section>
<div class="about">
  <div class="prose">
    <div class="sec-label">Why I prepare files the way I do</div>
    <blockquote style="font-family:'Antic Didone',serif;font-size:clamp(1.2rem,2vw,1.5rem);line-height:1.45;color:var(--ink);border-left:3px solid var(--lime-deep);padding-left:18px">{escape(EXPERIENCE)}</blockquote>
    <p style="margin-top:22px">Those filings were my own matters. They also include a Colorado Open Records Act request and a supplemental statement documenting gaps in surveillance footage. Each one meant working out which record existed, who held it, which dates mattered, and stating plainly what was still missing.</p>
    <p>The insurance work is career history: I co-owned an independent agency and held a property and casualty license then. I don’t hold an insurance license now, I don’t adjust or negotiate claims, and I’m not a lawyer. What carried over is the habit of building a file someone else can follow.</p>
    <p class="ctas" style="margin-top:24px"><a class="btn btn-solid" href="/samples/chronology.html">See a sample chronology</a><a class="btn btn-ghost" href="/request.html">Start a research request</a></p>
  </div>
  <div>
    <div class="sec-label">What I offer, and what I don’t</div>
    <div class="facts">
      <div class="fact"><span class="k">Factual research from public sources and material you authorize</span><span class="v">yes</span></div>
      <div class="fact"><span class="k">Chronologies, exhibit indexes and research memos</span><span class="v">yes</span></div>
      <div class="fact"><span class="k">Finding the right public office and request channel</span><span class="v">yes</span></div>
      <div class="fact"><span class="k">Representing you in court or before an agency</span><span class="v">no</span></div>
      <div class="fact"><span class="k">Legal advice, subpoenas or claim negotiation</span><span class="v">no</span></div>
      <div class="fact"><span class="k">Promising evidence will be admitted</span><span class="v">no</span></div>
      <div class="fact"><span class="k">Doxxing, tracking or private-account access</span><span class="v">no</span></div>
    </div>
    <p class="meta" style="margin-top:16px">LodgeOSINT is operated by William Lodge LLC · <a href="{COMPASS}">OSINTCompass</a> is my free guide to doing your own research · <a href="{LINKEDIN}" rel="me">LinkedIn</a></p>
  </div>
</div>
</div>
"""
    profile = {"@type": "ProfilePage", "@id": f"{SITE}/about.html#webpage", "url": f"{SITE}/about.html",
               "name": "About William Lodge", "mainEntity": {"@id": "https://williamlodge.com/#person"}}
    return (head("About William Lodge, OSINT researcher | LodgeOSINT",
                 "William Lodge: OSINT researcher in Denver. 12 years managing AV technology at Cox Enterprises, insurance agency co-owner, now research with dated sources.",
                 "/about.html", ld=ld({"@context": "https://schema.org", "@graph": [ORG, PERSON, profile]}))
            + nav("/about.html") + body + footer())


# ------------------------------------------------------------------------ privacy ----
def privacy_page():
    body = f"""<div class="wrap" style="padding-bottom:clamp(56px,8vw,100px)">
<header class="hero" style="grid-template-columns:1fr;padding-bottom:20px">
  <div><div class="eyebrow">Privacy &amp; Trust · updated {UPDATED}</div>
  <h1 style="font-size:clamp(2.5rem,5.6vw,5rem)">Your inquiry stays <span class="u">private</span>.</h1>
  <p class="lede">We keep inquiries and reports private. We don’t sell your information or ask for Google reviews. This page says what LodgeOSINT collects, who sees it and how long it’s kept.</p></div>
</header>
<article class="doc" style="box-shadow:none">
  <h2 style="margin-top:0;border:0;padding-top:0">Research requests</h2>
  <ul>
    <li><strong>What we collect:</strong> what you type into the request form: your email, your question, the service you pick, any public links and a deadline. The form doesn’t take file uploads.</li>
    <li><strong>Where it goes:</strong> it’s saved in a database on our web server, then emailed to William. That email arrives in William’s inbox, which Google hosts.</li>
    <li><strong>Who can see it:</strong> William. The database isn’t reachable from the web, and the private operator pages need a password.</li>
    <li><strong>What we don’t do:</strong> your question, email and links aren’t sent to analytics, advertising or marketing tools, and aren’t put in web addresses. You won’t be added to a mailing list, and we don’t ask research clients for reviews.</li>
    <li><strong>AI tools:</strong> we don’t put private case material into AI tools by default. If a tool would help with your matter, William will ask first.</li>
  </ul>

  <h2>Reports and files</h2>
  <ul>
    <li>Custom reports go to the recipients you name, through a delivery channel we agree on. We follow any handling restrictions you or your attorney set.</li>
    <li>Reports and client files are never posted on this website and are kept out of search engines.</li>
    <li>The $5 automated report can be downloaded only with its order ID plus the delivery email on the order.</li>
  </ul>

  <h2>Payments</h2>
  <ul>
    <li>Card payments happen on Stripe’s own pages. We never see or store your card number.</li>
    <li>For custom work, Stripe emails you an invoice. Stripe keeps payment records under its own privacy policy. We keep billing records (name, email, amount, dates and a neutral description of the work) for as long as tax rules require, usually seven years.</li>
  </ul>

  <h2>How long we keep things</h2>
  <ul>
    <li><strong>Research requests that don’t become paid work:</strong> deleted from our database 12 months after they arrive.</li>
    <li><strong>Requests that become paid work:</strong> kept with the billing record.</li>
    <li><strong>$5 report orders:</strong> the name searched and the PDF are deleted about 90 days after delivery (a monthly cleanup).</li>
    <li><strong>Email:</strong> copies of request emails stay in William’s inbox until he deletes them.</li>
    <li><strong>Backups:</strong> copies of the website and database are taken before site changes and kept on the same server. If you ask us to delete your data, we remove it from those copies too.</li>
  </ul>

  <h2>Analytics on this site</h2>
  <p>We use Umami (no cookies) and Google Analytics to count page views. They see which pages you visit, including the service named in a page address, but not what you type into the form.</p>

  <h2>When we might have to share</h2>
  <p>Only when the law requires it, such as a valid subpoena or court order. Where we’re allowed to, we’ll tell you first.</p>

  <h2>Your choices</h2>
  <p>To see, correct or delete what we hold about you, email <a href="mailto:{CONTACT}">{CONTACT}</a>. William reads that inbox and will confirm when it’s done.</p>

  <h2>Hosting and email</h2>
  <p>The website and database run on a virtual server we administer. Request notifications are sent by our server’s own mail system to William’s inbox. Stripe handles payments.</p>

  <p class="meta" style="margin-top:28px">OSINTCompass, our free research guide, has its own <a href="{COMPASS}privacy/">privacy page</a>. When you follow a “Hire a researcher” link from OSINTCompass, only the service you clicked is passed along.</p>
</article>
</div>
"""
    return (head("Privacy & Trust | LodgeOSINT",
                 "What LodgeOSINT collects, who sees it, how long it’s kept, and how Stripe, email and hosting are used. We don’t sell data or ask clients for reviews.",
                 "/privacy.html") + nav("/privacy.html") + body + footer())


# ------------------------------------------------------------- legacy $5 homepage ----
def username_report():
    s = (Path(__file__).resolve().parent / "legacy-home.html").read_text()
    s = s.replace('<link rel="canonical" href="https://lodgeosint.com/">',
                  '<link rel="canonical" href="https://lodgeosint.com/username-report.html">')
    s = s.replace('<meta property="og:url" content="https://lodgeosint.com/">',
                  '<meta property="og:url" content="https://lodgeosint.com/username-report.html">')
    s = s.replace("<title>LodgeOSINT — Digital Footprint Reports</title>",
                  "<title>$5 Username Report — Digital Footprint Reports | LodgeOSINT</title>" if NINE_DOLLAR_OPEN else
                  "<title>$5 Username Report (coming soon) | LodgeOSINT</title>")
    s = s.replace('"@id": "https://lodgeosint.com/#webpage",\n   "url": "https://lodgeosint.com/",',
                  '"@id": "https://lodgeosint.com/username-report.html#webpage",\n   "url": "https://lodgeosint.com/username-report.html",')
    s = s.replace('"name": "LodgeOSINT",\n   "url": "https://lodgeosint.com/",\n   "founder"',
                  '"name": "LodgeOSINT",\n   "legalName": "William Lodge LLC",\n   "url": "https://lodgeosint.com/",\n   "founder"')
    s = s.replace('<a class="wordmark" href="#top">', '<a class="wordmark" href="/">')
    s = s.replace('<div class="navlinks">\n    <a href="/sample.html">Sample Dossier</a>',
                  '<div class="navlinks">\n    <a href="/">Research services</a>\n    <a href="/sample.html">Sample Dossier</a>')
    s = s.replace('<div class="f">© 2026 LodgeOSINT · William Lodge</div>',
                  '<div class="f">© 2026 William Lodge LLC · operator of LodgeOSINT</div>')
    s = s.replace('<div class="f">Defensive OSINT · Authorized Use Only</div>',
                  '<div class="f"><a href="/">Research services</a> · <a href="/privacy.html">Privacy &amp; Trust</a> · <a href="https://osintcompass.com/">Free OSINT tools &amp; guides</a></div>')
    s = s.replace("""<div class="hero-meta">Defensive OSINT only""",
                  """<p class="hero-sub" style="margin:26px 0 0;font-size:15.5px">Need a person to research a website, business or image instead? <a href="/services.html" style="color:inherit">See research services</a>.</p>
    <div class="hero-meta">Defensive OSINT only""")
    # Legacy line conflicted with the no-screening rule; William asked to fix all open issues (2026-12-15).
    s = s.replace("Vetting a seller, a date, a hire, an applicant — fine.",
                  "Checking a seller, a business or your own handle — fine. Screening people for jobs, housing or credit — not offered.")
    if NINE_DOLLAR_OPEN:
        s = s.replace('<a class="btn btn-solid" href="#request">Request a Report</a>', '<a class="btn btn-solid" href="/order.html">Buy report · $5</a>')
        s = s.replace('<a class="btn btn-solid" href="#request">Request — $5</a>', '<a class="btn btn-solid" href="/order.html">Buy report · $5</a>')
        s = s.replace('<div class="eyebrow">Case File №001 — Digital Footprint Reports</div>', '<div class="eyebrow">$5 Username Report — automated, fixed price</div>')
    else:
        s = s.replace('<div class="eyebrow">Case File №001 — Digital Footprint Reports</div>',
                      '<div class="eyebrow">$5 Username Report — coming soon</div>')
        s = s.replace('REPORTS · OPEN', 'REPORTS · COMING SOON')
        s = s.replace('<main>\n', '<main>\n<div class="soon-bar" style="background:#d4ff00;border-bottom:1px solid #0a0a0a;padding:12px 20px;margin-top:64px;text-align:center;font-family:\'IBM Plex Mono\',monospace;font-size:12px;letter-spacing:.1em;text-transform:uppercase;position:relative;z-index:5">The $5 Username Report is coming soon. Orders aren’t open yet. · <a href="/request.html" style="color:inherit">Hire a researcher instead</a></div>\n', 1)
        s = s.replace("</body>", NINE_SOON_JS + "</body>", 1)
    for needle in ['username-report.html#webpage', 'William Lodge LLC · operator', 'Screening people for jobs']:
        assert needle in s, needle
    assert "a hire, an applicant" not in s
    return s


# Turns every order link/button on the legacy $5 page into a disabled "Coming soon" label at load time,
# so it stays correct even where the legacy markup varies. Hrefs it catches: /order.html and #request.
NINE_SOON_JS = """<script>
(function(){
  document.querySelectorAll('a[href="/order.html"],a[href^="/order.html?"],a[href="#request"],a[href="/#request"]').forEach(function(a){
    var s=document.createElement('span');s.className=a.className;s.setAttribute('aria-disabled','true');
    s.style.cssText=(a.getAttribute('style')||'')+';opacity:.55;cursor:default';s.textContent='Coming soon';a.replaceWith(s);
  });
  document.querySelectorAll('.nav-status').forEach(function(n){n.innerHTML='<span class="pulse"></span>COMING SOON';});
})();
</script>
"""


# ----------------------------------------------------------------------- sitemap ----
def sitemap():
    urls = [("/", UPDATED), ("/services.html", UPDATED), ("/request.html", UPDATED), ("/about.html", UPDATED),
            ("/method.html", UPDATED), ("/privacy.html", UPDATED), ("/samples/", UPDATED),
            ("/samples/two-websites.html", UPDATED), ("/samples/chronology.html", UPDATED),
            ("/samples/website-history.html", UPDATED), ("/username-report.html", UPDATED),
            ("/sample.html", "2026-11-13"), ("/methodology.html", UPDATED), ("/terms.html", "2026-10-14"),
            ("/blog/", UPDATED)]
    if FEATURES:
        urls += [("/domain-report.html", UPDATED), ("/samples/domain-report-example.html", UPDATED)]
    urls = urls + [(f"/blog/{p['slug']}/", p.get("updated", p["date"])) for p in blog.POSTS]
    rows = "\n".join(f"  <url><loc>{SITE}{u}</loc><lastmod>{d}</lastmod></url>" for u, d in urls)
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{rows}\n</urlset>\n'


def llms_txt():
    lines = ["# LodgeOSINT", "",
             "> Open-source (OSINT) research by William Lodge, operated by William Lodge LLC in Denver, Colorado. "
             "Written answers with dated sources about websites, businesses, images and public records. "
             "Factual research, not legal advice or representation. No doxxing, tracking or private-account access.", "",
             "## Hire research",
             f"- [Services]({SITE}/services.html): example questions in six categories",
             f"- [Start a research request]({SITE}/request.html): scope and price are confirmed in writing before work starts; focused research checks from $95, documented assessments from $295, larger projects by fixed quote",
             f"- [The Lodge OSINT Method]({SITE}/method.html): five stages; every claim labeled documented, supported inference or unresolved",
             f"- [Sample reports]({SITE}/samples/): fictional, labeled examples",
             f"- [About William Lodge]({SITE}/about.html): career including 12 years managing audiovisual technology at Cox Enterprises; LinkedIn {LINKEDIN}",
             f"- [Privacy & Trust]({SITE}/privacy.html)", ""]
    if NINE_DOLLAR_OPEN:
        lines += ["## Automated report",
                  f"- [$5 Username Report]({SITE}/username-report.html): software checks one username across about 60 curated sites "
                  "and emails a dated PDF of accounts found; no person reviews it. Not for employment, housing, credit or insurance decisions.",
                  f"- [Sample username report]({SITE}/sample.html)", f"- [Report methodology]({SITE}/methodology.html)", ""]
    lines += ["## Guides"]
    lines += [f"- [{p['title']}]({SITE}/blog/{p['slug']}/): {p['description']}" for p in blog.POSTS]
    lines += ["", "## Related", f"- [OSINTCompass]({COMPASS}): William's free OSINT tools directory and guides", "",
              "## Optional", f"- [Full text of every guide]({SITE}/llms-full.txt): all blog guides as plain text in one file", ""]
    return plain_ascii("\n".join(lines))


def plain_ascii(s):
    """llms files are served as text/plain without a charset, so keep them to ASCII punctuation."""
    import html as _h
    s = _h.unescape(s)
    for a, b in {"\u2019": "'", "\u2018": "'", "\u201c": '"', "\u201d": '"', "\u2013": "-", "\u2014": " - ",
                 "\u2026": "...", "\u00a0": " ", "\u2192": "->", "\u00b7": "-", "\u2260": "!=", "\u00a7": "sec."}.items():
        s = s.replace(a, b)
    return s.encode("ascii", "ignore").decode()


def html_to_text(h):
    import re
    h = re.sub(r"<aside.*?</aside>", "", h, flags=re.S)                       # service call-to-action boxes
    h = re.sub(r'<p class="ctas".*?</p>', "", h, flags=re.S)                  # download buttons
    h = re.sub(r'<a [^>]*href="(/[^"]*)"[^>]*>(.*?)</a>', lambda m: f"[{m.group(2)}]({SITE}{m.group(1)})", h, flags=re.S)
    h = re.sub(r'<a [^>]*href="([^"]*)"[^>]*>(.*?)</a>', r"[\2](\1)", h, flags=re.S)
    h = re.sub(r"<h2[^>]*>(.*?)</h2>", r"\n## \1\n", h, flags=re.S)
    h = re.sub(r"<th[^>]*>(.*?)</th>\s*<th[^>]*>(.*?)</th>", r"\n- \1 | \2", h, flags=re.S)
    h = re.sub(r"<tr>\s*<td[^>]*>(.*?)</td>\s*<td[^>]*>(.*?)</td>\s*</tr>", r"\n- \1: \2", h, flags=re.S)
    h = re.sub(r"<li[^>]*>(.*?)</li>", r"\n- \1", h, flags=re.S)
    h = re.sub(r"<br\s*/?>", "\n", h)
    h = re.sub(r"</p>", "\n\n", h)
    h = re.sub(r"<[^>]+>", "", h)
    h = re.sub(r"[ \t]+", " ", h)
    h = re.sub(r"\n[ \t]+", "\n", h)
    return re.sub(r"\n{3,}", "\n\n", h).strip()


def llms_full_txt():
    out = ["# LodgeOSINT guides (full text)", "",
           "> Practical guides by William Lodge, an OSINT researcher in Denver, Colorado (William Lodge LLC). "
           "He is not a licensed private investigator. Guides are general information, not legal advice. "
           f"Summary and services: {SITE}/llms.txt", ""]
    for p in blog.POSTS:
        out += ["---", "", f"# {p['title']}", "", f"URL: {SITE}/blog/{p['slug']}/", f"Published: {p['date']}", "",
                p["lede"], "", html_to_text(p["body"]()), ""]
        if p.get("faq"):
            out += ["## Questions people ask", ""] + [f"**{q}**\n{a}\n" for q, a in p["faq"]]
    return plain_ascii("\n".join(out)) + "\n"


def not_found():
    body = """<div class="wrap" style="padding-bottom:clamp(56px,8vw,100px)">
<header class="hero" style="grid-template-columns:1fr;padding-bottom:20px">
  <div><div class="eyebrow">404 · Not found</div>
  <h1 style="font-size:clamp(2.5rem,5.6vw,5rem)">That page isn’t <span class="u">here</span>.</h1>
  <p class="lede">The address may have changed. Try one of these instead.</p>
  <p class="ctas" style="margin-top:22px"><a class="btn btn-solid" href="/services.html">Research services</a><a class="btn btn-ghost" href="/blog/">Guides</a><a class="btn btn-ghost" href="/request.html">Start a request</a></p></div>
</header></div>
"""
    return head("Page not found | LodgeOSINT", "This page could not be found on LodgeOSINT.", "/404.html", noindex=True) + nav() + body + footer()


def backend_catalog():
    lines = ['"""GENERATED by site-src/build.py from site-src/services.py. Do not edit by hand."""', "", "SERVICES = {"]
    for r in ROWS:
        lines.append(f"    {r['id']!r}: {(r['cat_name'].split(',')[0] + ': ' + r['name'])!r},")
    for k, v in EXTRA_SERVICES.items():
        lines.append(f"    {k!r}: {v!r},")
    lines.append("    'other': 'Something else / not sure',")
    lines.append("}")
    lines.append(f"LEGACY = {LEGACY!r}")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    write("index.html", home())
    write("services.html", services_page())
    write("request.html", request_page())
    write("about.html", about_page())
    write("privacy.html", privacy_page())
    write("method.html", method.page())
    write("username-report.html", username_report())
    for mod in (samples, samples_two, samples_chrono, blog):
        for rel, html in mod.pages():
            write(rel, html)
    write("sitemap.xml", sitemap())
    write("llms.txt", llms_txt())
    write("llms-full.txt", llms_full_txt())
    write("404.html", not_found())
    if not STAGING:
        write("backend/app/service_catalog.py", backend_catalog())
    if FEATURES:
        import shop   # self-service pages: domain report, example report, report view
        for rel, html in shop.pages():
            write(rel, html)
