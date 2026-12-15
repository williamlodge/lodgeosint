"""LodgeOSINT blog (/blog/): practical guides that answer the questions people search before they hire research.

Each post targets a keyword cluster from docs/seo/keyword-research-2026-12.md and ends at the matching
service (request.html?service=<id>). Keep every claim checkable: name the public tool or record, say what it
can't prove, and never invent client stories. Posts are written in William's first person.
"""
import json
from html import escape

from common import SITE, footer, head, nav

AUTHOR = {"@type": "Person", "@id": "https://williamlodge.com/#person", "name": "William Lodge",
          "url": f"{SITE}/about.html"}


def cta(service, title, text, sample=None):
    s = (f'<a class="btn btn-ghost" href="{sample[0]}">{escape(sample[1])}</a>' if sample else "")
    return f"""<aside class="callout lime post-cta">
  <h3>{escape(title)}</h3>
  <p>{text}</p>
  <p class="ctas" style="margin-top:14px"><a class="btn btn-solid" href="/request.html?service={service}">Ask me to research it</a>{s}</p>
</aside>"""


# ---------------------------------------------------------------------------------------------- posts ----
POSTS = [
dict(
    slug="who-owns-this-website",
    title="How to find out who owns a website, even when WHOIS is private",
    seo_title="Who owns this website? How to find a website owner | LodgeOSINT",
    description="Find out who owns a website: what the site discloses, WHOIS and RDAP, domain history, business records and technical clues, and what each can prove.",
    keywords=["who owns this website", "how to find out who owns a website", "find website owner",
              "whois history", "domain ownership history", "who runs this website"],
    date="2026-12-15",
    service="two-websites",
    lede="Most website owners can be identified from public records, but rarely from one lookup. Here is the order I check things in, and what each source can and can’t prove.",
    faq=[
        ("Is it legal to look up who owns a website?",
         "Yes. WHOIS and RDAP records, archived pages and business registrations are public. What matters is how you use the result: this guide is about documenting who runs a website, not about locating a private person."),
        ("Can I find the owner of a domain with WHOIS privacy for free?",
         "Often, yes, but not from WHOIS. The site’s own legal pages, its checkout, older archived copies of its contact page and state business filings frequently name the operator even when the registration is redacted."),
        ("Will the registrar tell me who owns the domain?",
         "Usually not. Registrars and hosts generally release a customer’s private details only in response to legal process. If you’re in a dispute, ask your attorney how to request it."),
    ],
    body=lambda: f"""
<p>When someone asks me “who owns this website?”, they usually mean one of three things: who registered the domain, which business operates the site, or which person is behind it. Those can be three different answers. Separating them is the first step to getting one you can rely on.</p>

<h2>1. Start with what the site says about itself</h2>
<p>Before any lookup tool, read the website. Operators disclose more than people expect, especially if they take payments.</p>
<ul>
  <li><strong>Terms of service and privacy policy.</strong> Look for “this site is operated by”, a company name with “LLC” or “Inc.”, and the governing-law state. Privacy laws push many sites to name the business responsible for your data.</li>
  <li><strong>Checkout and receipts.</strong> The merchant name on a card statement or payment page is often the legal entity, not the brand.</li>
  <li><strong>Contact, returns and shipping pages.</strong> A returns address tells you more than a contact form.</li>
  <li><strong>The footer.</strong> Copyright lines (“© 2025 Example Holdings LLC”) are easy to overlook.</li>
</ul>
<p>Save a copy of anything useful now. Pages change, and a disclosure you can’t show later is hard to rely on. (<a href="/blog/website-history-past-date/">How to capture and date a web page</a>.)</p>

<h2>2. Check WHOIS (RDAP) for the domain</h2>
<p>Use <a href="https://lookup.icann.org/" rel="noopener">ICANN Lookup</a>, which queries the official RDAP registration data. Since 2018, registrant names and emails for most domains are redacted, so don’t expect a name. You will still get:</p>
<ul>
  <li>the <strong>creation date</strong> (a store claiming “since 1998” on a domain registered last spring has some explaining to do),</li>
  <li>the <strong>registrar</strong> and its abuse contact,</li>
  <li>the <strong>nameservers</strong>, which show where DNS is managed,</li>
  <li>the <strong>status codes</strong>, such as a domain that is locked, on hold or about to expire.</li>
</ul>
<p>Some registrations, often older ones or those under certain country-code domains, still show an organization name. If it’s there, it’s a documented fact, but only about who registered the domain.</p>

<h2>3. Look at the domain’s history</h2>
<p>A domain that is private today may not always have been. Commercial historical-WHOIS services keep snapshots of earlier records, sometimes from before privacy redaction. Treat them as leads: confirm what they show against another source before relying on it.</p>
<p>The <a href="https://web.archive.org/" rel="noopener">Wayback Machine</a> is free and often more useful. Open archived copies of the site’s old contact, about and terms pages. Early versions of a site are frequently less careful about naming the people behind it.</p>

<h2>4. Search official business records</h2>
<p>If the site names a business, look it up with the secretary of state where it claims to be based. In Colorado that is the <a href="https://www.sos.state.co.us/biz/BusinessEntityCriteriaExt.do" rel="noopener">Secretary of State business database</a>. Filings show the entity’s status, formation date, registered agent, and sometimes trade names and the person who filed the documents.</p>
<p>Keep two limits in mind. A registered agent is a service address, not necessarily the owner. And some states let LLCs form without naming their members in public filings.</p>

<h2>5. Compare technical fingerprints, carefully</h2>
<p>Websites run by the same operator often share technical details:</p>
<ul>
  <li>the same analytics or advertising account IDs in the page source,</li>
  <li>the same contact email, phone number or mailing address,</li>
  <li>certificates that cover several domains (search the certificate-transparency logs at <a href="https://crt.sh/" rel="noopener">crt.sh</a>),</li>
  <li>identical policy text with another store’s name accidentally left in.</li>
</ul>
<p>These details are evidence of a connection, not proof of ownership. Thousands of unrelated sites share a server on shared hosting, and agencies reuse templates across clients. In my reports, a shared fingerprint is labeled a <em>supported inference</em> unless a source states the connection directly.</p>

{cta("two-websites", "Need it documented, not just guessed?",
     "I trace who appears to run a website from public records and deliver a written assessment: each connection labeled documented, supported inference or unresolved, with dated sources your attorney or platform can check.",
     ("/samples/two-websites.html", "See a sample attribution report"))}

<h2>6. Know when public records run out</h2>
<p>Sometimes the honest answer is “public sources don’t settle this.” The registrar, the hosting company and the payment processor hold the account details, and they generally disclose them only in response to legal process. If you’re in a dispute, that is a question for your attorney. A clear, dated summary of what public records already show makes that conversation shorter.</p>

<h2>What you can prove at the end</h2>
<p>Write your findings in three columns, the way I do in every report:</p>
<ul>
  <li><strong>Documented:</strong> a source states it directly, for example a terms page naming Example LLC on a captured date.</li>
  <li><strong>Supported inference:</strong> the documented facts point to it, for example two stores sharing an analytics ID and a returns address.</li>
  <li><strong>Unresolved:</strong> nothing public settles it, and you name the record that would.</li>
</ul>
<p>That last column is not a failure. It tells you, or your attorney, exactly what to ask for next.</p>
"""),

dict(
    slug="is-this-website-legit",
    title="Is this website legit? A 10-minute check before you pay",
    seo_title="Is this website legit? How to check before you pay | LodgeOSINT",
    description="How to check if a website or online store is legit: domain age, business records, product photos, policies, payment red flags, and what to do if you paid.",
    keywords=["is this website legit", "how to check if a website is legit", "is this company legit",
              "how to check if a business is legit", "online store scam", "dropshipping scam", "is this seller legit"],
    date="2026-12-15",
    service="vendor-verification",
    lede="Automated “scam checkers” give a score. This is the manual check I’d run myself before paying a store or vendor I’ve never used, and it takes about ten minutes.",
    faq=[
        ("Are website scam checkers accurate?",
         "They’re a useful first signal, but they score patterns such as domain age and traffic. New legitimate businesses can score badly, and a scam on an older, purchased domain can score well. Use them alongside the manual checks."),
        ("What is the safest way to pay an unfamiliar store?",
         "A credit card. US federal law gives credit card holders billing-dispute rights. Requests to pay by wire, gift card, cryptocurrency or a payment app are a strong warning sign, because that money is hard to recover."),
        ("I already paid a scam website. What now?",
         "Contact your card issuer or bank immediately, save captures of the site and your messages, and report it at ReportFraud.ftc.gov and to the FBI’s IC3 at ic3.gov."),
    ],
    body=lambda: f"""
<p>Most fake stores fail several of these checks at once. One failed check isn’t proof of a scam, but three or four should stop you.</p>

<h2>1. Read the address bar</h2>
<p>Check the exact spelling. Lookalike domains swap letters (rn for m), add words (“-official”, “-outlet”) or use a different ending (.shop or .co instead of .com). If you reached the store through an ad or a text message, type the brand’s address yourself and compare.</p>

<h2>2. Check how old the domain is</h2>
<p>Search the domain at <a href="https://lookup.icann.org/" rel="noopener">ICANN Lookup</a> and read the creation date. A store that claims decades of history on a domain registered a few months ago is a red flag. Then open the domain in the <a href="https://web.archive.org/" rel="noopener">Wayback Machine</a>: a “family business since 1985” with no archived pages before this year deserves questions.</p>

<h2>3. Find the business behind the brand</h2>
<p>A legitimate store tells you who it is: a legal business name, a physical address and a working phone number, usually in the terms, returns or contact pages. Look the business up in the secretary of state database for the state it names. Check that it exists, is in good standing, and was formed before the store claims it was.</p>
<p>No legal name anywhere on a site that takes payments is a warning sign in its own right.</p>

<h2>4. Reverse-search the product photos</h2>
<p>Fake stores rarely photograph their own products. Run two or three product images through <a href="https://lens.google/" rel="noopener">Google Lens</a>, <a href="https://tineye.com/" rel="noopener">TinEye</a> or Bing Visual Search. If the same photos appear on a well-known brand’s site, or on dozens of storefronts with different names, you are probably looking at stolen photos or a dropshipping operation. (<a href="/blog/who-owns-this-website/">How to tell whether those storefronts share an operator</a>.)</p>

<h2>5. Read the policies, not just the headlines</h2>
<ul>
  <li>Is the returns address in a different country from the one the store implies?</li>
  <li>Do you have to pay to ship returns overseas, or get “store credit only”?</li>
  <li>Does the policy text mention a different store name? Copy-pasted policies often do.</li>
  <li>Is there any way to contact the store besides a form?</li>
</ul>

<h2>6. Watch how they want to be paid</h2>
<p>Pay by credit card when you can: US federal law gives cardholders billing-dispute rights. Be wary when a store pushes a wire transfer, gift cards, cryptocurrency, or a payment app “for a discount”. It also helps to check whether the checkout shows a different merchant name than the store.</p>

<h2>7. Look for reviews somewhere else</h2>
<p>Reviews on the store’s own site prove little. Search the store name with “scam”, “review” and “reddit”, and check the Better Business Bureau. Look at the pattern: a cluster of five-star reviews written in the same week, or complaints that all describe the same non-delivery, tells you more than an average rating.</p>

<h2>8. Run two quick safety checks</h2>
<p>Enter the address in Google’s <a href="https://transparencyreport.google.com/safe-browsing/search" rel="noopener">Safe Browsing site status</a> tool, and ask the store a specific question by email before you order. A real business answers the question. A scam answers with a discount code, or doesn’t answer.</p>

{cta("vendor-verification", "Paying a deposit to a vendor you can’t verify?",
     "Before a large deposit, I check the vendor’s public business record, trade names, contact channels and online history, and compare them with your quote or invoice. You get a written summary with dated sources.",
     ("/services.html#businesses-vendors", "See business & vendor checks"))}

<h2>If you already paid</h2>
<ol>
  <li>Call your card issuer or bank and dispute the charge. Speed matters.</li>
  <li>Save the evidence: full-page captures of the store, the order confirmation, emails and the tracking number they gave you.</li>
  <li>Report it to the FTC at <a href="https://reportfraud.ftc.gov/" rel="noopener">ReportFraud.ftc.gov</a> and to the FBI’s Internet Crime Complaint Center at <a href="https://www.ic3.gov/" rel="noopener">ic3.gov</a>.</li>
  <li>If the store used someone else’s brand, tell that brand. They have reporting routes you don’t.</li>
</ol>
<p>If two stores look like the same operation, or you need the pattern documented for a bank, platform or attorney, that is the kind of question I take on. See <a href="/services.html#businesses-vendors">businesses and vendors</a>.</p>
"""),

dict(
    slug="website-history-past-date",
    title="How to see what a website said on a past date, and prove it",
    seo_title="See an old version of a website and document it | LodgeOSINT",
    description="See old versions of a website in the Wayback Machine and other archives, find out how old a site is, and capture pages so others can verify them.",
    keywords=["see old version of website", "check website history", "website history", "how to use wayback machine",
              "how old is a website", "when was a website created", "are screenshots admissible in court"],
    date="2026-12-15",
    service="website-history",
    lede="A return policy, a warranty or a sales page changed after you relied on it. Here is how to find what it said before, and how to capture pages so someone else can check your work.",
    faq=[
        ("Can I see a website as it looked years ago?",
         "Usually. The Wayback Machine has archived much of the public web since 1996. Coverage is uneven: popular pages are captured often, small sites rarely, and some pages are excluded or captured without their images and scripts."),
        ("Is the Google cache still available?",
         "No. Google retired its cached-page links in 2024, so use the Wayback Machine, archive.today and the other sources in this guide."),
        ("Are screenshots accepted as evidence?",
         "That depends on the court and the case, and it is a question for your attorney. In US courts, evidence generally has to be authenticated, meaning someone shows it is what it claims to be. Dated captures with a source URL, plus an independent archive copy, make that easier."),
    ],
    body=lambda: f"""
<p>I’m not a lawyer, and this isn’t legal advice. It’s the practical side: where old versions of web pages live, how to date them, and how to record what you find so it holds up when someone else checks it.</p>

<h2>1. Search the Wayback Machine properly</h2>
<p>Go to <a href="https://web.archive.org/" rel="noopener">web.archive.org</a> and paste the exact page address, not just the homepage. The calendar shows every date the page was captured. Two tips:</p>
<ul>
  <li>Put an asterisk after a path, such as <span class="mono">example.com/policies/*</span>, to list every archived address under it. Policy pages often move.</li>
  <li>Read the timestamp in the capture’s own address. In <span class="mono">web.archive.org/web/20250314093000/…</span> it is 14 March 2025 at 09:30:00, in UTC.</li>
</ul>
<p>To find when wording changed, open the captures on either side of the date that matters. The Wayback Machine’s Changes tool highlights differences between two captures. The honest result is often a range: “the 60-day policy appears in the 2 April capture, and the 30-day wording first appears on 19 June.”</p>

<h2>2. Check the other archives</h2>
<ul>
  <li><strong><a href="https://archive.ph/" rel="noopener">archive.today</a></strong> holds snapshots that people saved by hand, often of exactly the page in dispute.</li>
  <li><strong>The site’s own files:</strong> its sitemap (<span class="mono">/sitemap.xml</span>) may list when pages were last modified, and RSS feeds keep old post text.</li>
  <li><strong>Copies elsewhere:</strong> marketplace listings, press releases, forum quotes and social posts often repeat policy wording, with their own dates.</li>
</ul>
<p>Google’s cached pages are no longer an option. Google retired cache links in 2024.</p>

<h2>3. Work out how old a website is</h2>
<p>Three sources, each answering a slightly different question:</p>
<ul>
  <li>the <strong>domain creation date</strong> at <a href="https://lookup.icann.org/" rel="noopener">ICANN Lookup</a>, which tells you when the name was registered (it may have changed owners since),</li>
  <li>the <strong>earliest Wayback capture</strong>, which shows when the site was publicly visible,</li>
  <li>the <strong>first certificate</strong> in the certificate-transparency logs at <a href="https://crt.sh/" rel="noopener">crt.sh</a>, which shows when the site first set up HTTPS.</li>
</ul>

<h2>4. Capture what is there today</h2>
<p>If a page matters, capture it before it changes. I use the same routine on every project:</p>
<ol>
  <li><strong>Make an independent copy.</strong> Use <a href="https://web.archive.org/save" rel="noopener">Save Page Now</a> so a third party holds a dated copy that you didn’t create.</li>
  <li><strong>Save your own copy.</strong> Take a full-page screenshot and a PDF with the address bar and date visible.</li>
  <li><strong>Write a collection note.</strong> Record the URL, the date and time with time zone, the browser, and whether you were signed in.</li>
  <li><strong>Keep the originals unedited.</strong> Crop or annotate copies, never the original files. A list of SHA-256 file hashes shows later that nothing changed.</li>
</ol>

{cta("website-history", "Need a dated record of what a page said?",
     "I find archived versions of a page, compare the wording, give you a date range for the change, and deliver captures with a collection log another reviewer can follow.",
     ("/samples/website-history.html", "See a sample website history report"))}

<h2>5. Know the limits</h2>
<p>Archives miss things. Some sites block archiving, prices and stock levels drawn by scripts may not appear in a capture, and a capture shows what the archive’s crawler received, which isn’t always what you saw in your region or account. A good write-up says so plainly: the gaps are part of the finding.</p>
<p>If you need the history assembled into something a lawyer, insurer or platform can follow, see <a href="/services.html#websites-domains">websites, domains and disputed content</a>, or read <a href="/method.html">how I label each finding</a>.</p>
"""),
]

BY_SLUG = {p["slug"]: p for p in POSTS}


def _fmt(d):
    import datetime as dt
    return dt.date.fromisoformat(d).strftime("%-d %B %Y")


def post_page(p):
    url = f"{SITE}/blog/{p['slug']}/"
    faq_html = "".join(f"<h3 class=\"q\">{escape(q)}</h3><p>{escape(a)}</p>" for q, a in p["faq"])
    related = "".join(
        f'<li><a href="/blog/{o["slug"]}/">{escape(o["title"])}</a></li>' for o in POSTS if o is not p)
    graph = [
        {"@type": "BlogPosting", "@id": url + "#article", "headline": p["title"], "description": p["description"],
         "url": url, "mainEntityOfPage": url, "datePublished": p["date"], "dateModified": p.get("updated", p["date"]),
         "author": AUTHOR, "publisher": {"@id": f"{SITE}/#organization"}, "inLanguage": "en-US",
         "image": f"{SITE}/assets/og-lodgeosint.png", "keywords": ", ".join(p["keywords"])},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{SITE}/"},
            {"@type": "ListItem", "position": 2, "name": "Blog", "item": f"{SITE}/blog/"},
            {"@type": "ListItem", "position": 3, "name": p["title"], "item": url}]},
        {"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in p["faq"]]},
        {"@type": "Organization", "@id": f"{SITE}/#organization", "name": "LodgeOSINT", "url": f"{SITE}/",
         "legalName": "William Lodge LLC"},
    ]
    ld = f'<script type="application/ld+json">{json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False)}</script>\n'
    extra = (f'<meta property="article:published_time" content="{p["date"]}">\n'
             f'<meta property="article:author" content="{SITE}/about.html">\n')
    body = f"""<div class="wrap">
<article class="post">
  <nav class="crumbs meta" aria-label="Breadcrumb"><a href="/">Home</a> / <a href="/blog/">Blog</a></nav>
  <header>
    <h1>{escape(p['title'])}</h1>
    <p class="lede">{escape(p['lede'])}</p>
    <p class="byline meta">By <a href="/about.html" rel="author">William Lodge</a> · <time datetime="{p['date']}">{_fmt(p['date'])}</time></p>
  </header>
  <div class="post-body prose">
{p['body']()}
    <section class="post-faq" aria-labelledby="faq-h">
      <h2 id="faq-h">Questions people ask</h2>
      {faq_html}
    </section>
    <section class="post-author" aria-label="About the author">
      <p><strong>William Lodge</strong> runs LodgeOSINT, an open-source research practice in Denver operated by William Lodge LLC. He documents websites, businesses, images and public records with dated sources, and publishes free guides at <a href="https://osintcompass.com/">OSINTCompass</a>. <a href="/about.html">More about William</a> · <a href="https://www.linkedin.com/in/williamlodge12" rel="me noopener">LinkedIn</a></p>
    </section>
    <section class="post-related" aria-labelledby="rel-h">
      <h2 id="rel-h">More guides</h2>
      <ul>{related}</ul>
    </section>
  </div>
</article>
</div>
"""
    return (head(p["seo_title"], p["description"], f"/blog/{p['slug']}/", extra=extra, ld=ld, og_type="article",
                 image_alt=p["title"])
            + nav("/blog/") + body + footer())


def index_page():
    cards = "".join(f"""<a class="qcard" href="/blog/{p['slug']}/">
      <span class="tag">{_fmt(p['date'])}</span>
      <blockquote>{escape(p['title'])}</blockquote>
      <p style="color:var(--ink-3);font-size:15.5px">{escape(p['description'])}</p>
      <span class="tag">Read the guide <b>→</b></span></a>""" for p in POSTS)
    graph = [{"@type": "Blog", "@id": f"{SITE}/blog/#blog", "name": "LodgeOSINT Blog", "url": f"{SITE}/blog/",
              "publisher": {"@id": f"{SITE}/#organization"},
              "blogPost": [{"@type": "BlogPosting", "headline": p["title"], "url": f"{SITE}/blog/{p['slug']}/",
                            "datePublished": p["date"], "author": AUTHOR} for p in POSTS]}]
    ld = f'<script type="application/ld+json">{json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False)}</script>\n'
    body = f"""<div class="wrap" style="padding-bottom:clamp(56px,8vw,100px)">
<header class="hero" style="grid-template-columns:1fr;padding-bottom:20px">
  <div><div class="eyebrow">Blog</div>
  <h1 style="font-size:clamp(2.5rem,5.6vw,5rem)">Check it <span class="u">yourself</span> first.</h1>
  <p class="lede">Practical guides to checking websites, businesses, images and public records, written from the way I work on client projects. When a question needs more than a guide, <a href="/request.html">ask me to research it</a>.</p></div>
</header>
<div class="qgrid">{cards}</div>
</div>
"""
    return (head("OSINT research guides: websites, businesses, records | LodgeOSINT Blog",
                 "Guides from OSINT researcher William Lodge: find who owns a website, check if a store is legit, see old versions of web pages, and document what you find.",
                 "/blog/", ld=ld) + nav("/blog/") + body + footer())


def pages():
    out = [("blog/index.html", index_page())]
    out += [(f"blog/{p['slug']}/index.html", post_page(p)) for p in POSTS]
    return out
