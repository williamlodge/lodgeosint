"""Self-service pages, first paid release (staging 2026-12-15, then live).

Built unless LODGE_FEATURES=0:
  /domain-report.html                    the automated Domain Record Report: what it is, example, order form
  /domain-report/view.html               order status, the finished report, PDF, help and the human upgrade
  /samples/domain-report-example.html    a clearly labeled example rendered from a real saved result
                                          (lodgeosint.com, a domain William owns) by the same renderer
                                          the paid report uses
and three_questions(), the three-question menu used on the services page and the homepage.

Kept off the page until verified: legal claims, retention periods and turnaround promises.
"""
import json
import sys
from html import escape
from pathlib import Path

from common import APP_V, CONTACT, STAGING, crumbs, footer, head, nav

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "backend"))
from app.domain_report import render_html  # noqa: E402  (the same renderer the paid report uses)

STAGING_PRICE = "$5"   # William set the price 2026-12-15; the page also reads /api/domain/config

SOURCES = [
    ("Domain registry (RDAP)", "registration and expiry dates, registrar, name servers"),
    ("Public DNS", "web, mail and name-server records; SPF and DMARC email settings"),
    ("Live HTTPS certificate", "who issued it, for which names, and whether it verifies"),
    ("Certificate Transparency logs", "the earliest public certificate for the name"),
    ("Internet Archive", "first and most recent captures of the site"),
    ("The website itself", "where it redirects, its title, contact and policy pages, security headers"),
    ("OpenPhish community feed", "whether the domain is on a public phishing list"),
]


def three_questions(h="h2"):
    """The three-question menu. Each offer: description, buyer, deliverable, price basis, one action."""
    cards = [
        dict(q="Can I trust this website?", id="q-website",
             what="An automated report on what public records say about a website: when the domain was registered, "
                  "where it is hosted, its certificate and archive history, and whether it is on a phishing list.",
             who="Shoppers about to pay an unfamiliar store; small businesses checking a partner or supplier site.",
             get="A dated web report and PDF covering seven sources. Each finding says what the record supports and "
                 "what it does not. No safe or unsafe verdict.",
             price=f'<span data-dr-price>{STAGING_PRICE}</span> per report',
             act=('/domain-report.html', 'Check a website'),
             more="Want a person to look? Ask William to review the findings (Focused Research Check, from $95)."),
        dict(q="Can I verify this vendor?", id="q-vendor",
             what="William checks whether a business is who it says it is before you send a deposit or sign: "
                  "registrations, addresses, contact details, web presence and how they connect.",
             who="Small businesses, landlords, event organizers and anyone about to pay a new supplier.",
             get="A written research memo with dated sources and a plain list of what is confirmed and what is still open.",
             price="Focused Research Check from $95 · Documented Assessment from $295 · quoted before any work",
             act=('/request.html?service=vendor-verification', 'Get a private quote'),
             more="Private inquiry: William replies by email with scope and price. Nothing is charged until you approve."),
        dict(q="What personal information about me is public?", id="q-footprint",
             what="William looks for what the public web shows about you: profiles, people-search listings, old "
                  "accounts, and where your name, handle or photos appear.",
             who="You, about yourself. Or someone acting for a person who has given documented consent.",
             get="A private written inventory of what was found, where, and the removal or opt-out route for each item where one exists.",
             price="Focused Research Check from $95 · quoted before any work",
             act=('/request.html?service=personal-footprint', 'Get a private quote'),
             more="Only for yourself or with the person’s documented consent. William does not research other private individuals."),
    ]
    out = []
    for c in cards:
        out.append(f"""<article class="q3-card" id="{c['id']}" aria-labelledby="{c['id']}-h">
  <{h} id="{c['id']}-h" class="q3-q">{escape(c['q'])}</{h}>
  <p>{escape(c['what'])}</p>
  <dl class="q3-dl">
    <div><dt>For</dt><dd>{escape(c['who'])}</dd></div>
    <div><dt>You get</dt><dd>{escape(c['get'])}</dd></div>
    <div><dt>Price</dt><dd>{c['price']}</dd></div>
  </dl>
  <a class="btn btn-solid q3-act" href="{c['act'][0]}">{escape(c['act'][1])}</a>
  <p class="q3-more">{escape(c['more'])}</p>
</article>""")
    return f"""<section class="q3" aria-labelledby="q3-h">
  <div class="sec-label">Start here</div>
  <h2 id="q3-h" class="q3-title">Three questions people <span class="u">bring me</span>.</h2>
  <div class="q3-grid">{''.join(out)}</div>
  <p class="meta" style="margin-top:14px">Not one of these? <a href="/request.html?service=other">Describe your question</a> and William will say whether it can be answered, at no charge.</p>
</section>"""


def _domain_page():
    srcs = "".join(f"<li><strong>{escape(n)}</strong>: {escape(d)}</li>" for n, d in SOURCES)
    body = f"""<div class="wrap">
<header class="hero" style="grid-template-columns:1fr;padding-bottom:12px">
  <div>
    <div class="eyebrow">Domain record report · automated</div>
    <h1 style="font-size:clamp(2.3rem,5.4vw,4.6rem)">Can I trust this <span class="u">website</span>?</h1>
    <p class="lede">Enter a domain. We check seven public sources and give you a dated report of what each one shows,
    what it supports and what it doesn’t. There is no safe or unsafe verdict: you decide, with the records in front of you.</p>
  </div>
</header>
<div class="dr-layout">
  <section class="dr-order" aria-labelledby="order-h">
    <h2 id="order-h">Check a website</h2>
    <p class="dr-price-line"><span class="dr-price" data-dr-price>{STAGING_PRICE}</span> per report <span class="flag" data-dr-flag hidden>staging price</span></p>
    <p class="quote-note" style="margin:-8px 0 14px">Questions first? <button type="button" class="linkish" data-help-open="presale">Chat &amp; help</button> · no account or order needed.</p>
    <form id="dr-form" novalidate data-dr-order data-help-avoid>
      <div class="form-status" role="alert" aria-live="assertive" tabindex="-1"></div>
      <div class="field">
        <label for="dr-domain">Website or domain</label>
        <input id="dr-domain" name="domain" type="text" inputmode="url" autocomplete="off" autocapitalize="off" spellcheck="false"
               placeholder="example.com" required aria-describedby="dr-domain-hint dr-domain-err">
        <span class="hint" id="dr-domain-hint">A web address or a domain name. We check the domain, not one page.</span>
        <span class="err" id="dr-domain-err"></span>
      </div>
      <div class="field">
        <label for="dr-email">Your email</label>
        <input id="dr-email" name="email" type="email" autocomplete="email" inputmode="email" required aria-describedby="dr-email-hint dr-email-err">
        <span class="hint" id="dr-email-hint">We email the private link to your report here.</span>
        <span class="err" id="dr-email-err"></span>
      </div>
      <div class="field check">
        <label><input type="checkbox" name="tos" aria-describedby="dr-tos-err"> I’m using this report for my own decision about a website or business. I won’t use it to screen a person for employment, housing, credit or insurance. <a href="/terms.html">Terms</a></label>
        <span class="err" id="dr-tos-err"></span>
      </div>
      <div class="hp" aria-hidden="true"><label>Leave this empty <input name="website" tabindex="-1" autocomplete="off"></label></div>
      <div class="submit-row" data-help-avoid>
        <button class="btn btn-solid" type="submit">Continue to payment</button>
        <p class="quote-note" data-dr-paynote>{'Card payment through Stripe Checkout. On this staging site payment is simulated and no money moves.' if STAGING else 'Card payment through Stripe Checkout. Card details go to Stripe, not this site.'}</p>
        <p class="quote-note">Questions before you buy? <button type="button" class="linkish" data-help-open="presale">Chat &amp; help</button></p>
      </div>
    </form>
    <p class="meta" style="margin-top:14px"><a href="/samples/domain-report-example.html">See an example report first</a></p>
  </section>
  <aside class="dr-aside">
    <div class="aside-box"><h3>Who it’s for</h3><p>Shoppers about to pay an unfamiliar store, small businesses checking a partner or supplier site, and anyone sent a link they aren’t sure about.</p></div>
    <div class="aside-box"><h3>What you get</h3><ul><li>A web report and a PDF, built from one saved result.</li><li>Each source marked <em>Record found</em>, <em>No matching record found</em>, or <em>Source unavailable</em>.</li><li>Findings that say what each record supports and what it doesn’t show.</li><li>Coverage gaps listed, never hidden.</li></ul></div>
    <div class="aside-box"><h3>Want a person to look?</h3><p>From the finished report you can ask William to review the findings. That is a Focused Research Check, from $95, quoted before any work.</p></div>
  </aside>
</div>
<section class="band" aria-labelledby="src-h" style="padding-top:28px">
  <h2 id="src-h" style="font-size:clamp(1.6rem,3vw,2.3rem)">Sources checked</h2>
  <ul class="dr-srclist">{srcs}</ul>
  <div class="callout" style="margin-top:22px">
    <h3>What this report doesn’t do</h3>
    <p>It doesn’t say a site is safe or a scam, identify who owns a privately registered domain, or check reviews or payment processors. It isn’t a consumer report and isn’t legal advice. If a source can’t be reached, the report says so instead of guessing.</p>
  </div>
</section>
</div>
<script src="/assets/domain-report.js?v={APP_V}" defer></script>
"""
    return (head("Domain record report: check a website before you pay | LodgeOSINT",
                 "An automated, dated report on what public records say about a website: registration, DNS, certificates, archive history and phishing lists. No verdicts.",
                 "/domain-report.html") + nav("/services.html") + body + footer())


def _view_page():
    body = """<div class="wrap">
<section class="dr-view" aria-labelledby="dv-h" data-dr-view>
  <div class="eyebrow">Domain record report</div>
  <h1 id="dv-h" style="font-size:clamp(2rem,4.6vw,3.6rem)" data-dv-title>Your report</h1>
  <div class="dv-state" role="status" aria-live="polite" data-dv-state><p>Loading your report…</p></div>
  <div class="dv-actions" data-dv-actions hidden data-help-avoid>
    <button class="btn btn-solid" type="button" data-dv-pdf>Download PDF</button>
    <a class="btn btn-lime" href="#" data-dv-review>Ask William to review these findings</a>
    <button class="btn" type="button" data-help-open="order">Get help with this order</button>
  </div>
  <p class="dv-note dv-review-note" data-dv-review-note hidden>A review is a Focused Research Check, from $95. William replies with scope and price before any work; the report reference goes with your request, so you don’t need to re-enter the domain.</p>
  <div class="dv-report" data-dv-report></div>
</section>
</div>
<script src="/assets/domain-report.js?v=""" + APP_V + """" defer></script>
"""
    return (head("Your domain report | LodgeOSINT", "Private domain record report.", "/domain-report/view.html", noindex=True)
            + nav() + body + footer())


def _example_page():
    res = json.loads((HERE / "data" / "domain-report-example.json").read_text())
    import hashlib
    from app.domain_report import canonical
    sha = hashlib.sha256(canonical(res).encode()).hexdigest()
    report = render_html(res, sha, example_note=(
        "Example report. This is a real saved result for lodgeosint.com, a domain William Lodge owns, retrieved "
        f"{res['retrieved_at'][:10]}. Records change; a report you buy is retrieved fresh at the time you order."))
    _c = crumbs([("Home", "/"), ("Samples", "/samples/"), ("Example domain record report", "/samples/domain-report-example.html")], style="margin-bottom:22px")
    body = f"""<div class="wrap">
<header class="hero" style="grid-template-columns:1fr;padding-bottom:10px">
  <div>{_c[0]}
    <div class="eyebrow">Example · domain record report</div>
    <h1 style="font-size:clamp(2.1rem,4.8vw,3.8rem)">What a <span class="u">domain report</span> looks like.</h1>
    <p class="lede">This is the same layout and wording a paid report uses. Note the source marked <em>Source unavailable</em>:
    when a source can’t be reached, the report lists it as a coverage gap instead of guessing.</p>
    <p class="ctas" style="margin-top:18px"><a class="btn btn-solid" href="/domain-report.html">Check a website</a></p>
  </div>
</header>
<div class="dv-report">{report}</div>
<p class="ctas" style="margin:28px 0 clamp(56px,8vw,90px)"><a class="btn btn-solid" href="/domain-report.html">Check a website</a>
<a class="btn btn-ghost" href="/request.html?service=domain-review">Ask William to review a site</a></p>
</div>
"""
    return (head("Example domain record report | LodgeOSINT",
                 "A labeled example of the automated domain record report, rendered from a real saved result for a domain William Lodge owns.",
                 "/samples/domain-report-example.html", ld=_c[1]) + nav("/samples/") + body + footer())


def pages():
    return [("domain-report.html", _domain_page()),
            ("domain-report/view.html", _view_page()),
            ("samples/domain-report-example.html", _example_page())]
