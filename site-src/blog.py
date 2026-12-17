"""LodgeOSINT blog (/blog/): practical guides that answer the questions people search before they hire research.

Each post targets a keyword cluster from docs/seo/keyword-research-2026-12.md and ends at the matching
service (request.html?service=<id>). Keep every claim checkable: name the public tool or record, say what it
can't prove, and never invent client stories. Posts are written in William's first person.
"""
import json
from html import escape

from common import FEATURES, SITE, crumbs, footer, head, nav

AUTHOR = {"@type": "Person", "@id": "https://williamlodge.com/#person", "name": "William Lodge",
          "url": f"{SITE}/about.html"}


def cta(service, title, text, sample=None):
    s = (f'<a class="btn btn-ghost" href="{sample[0]}">{escape(sample[1])}</a>' if sample else "")
    return f"""<aside class="callout lime post-cta">
  <h3>{escape(title)}</h3>
  <p>{text}</p>
  <p class="ctas" style="margin-top:14px"><a class="btn btn-solid" href="/request.html?service={service}">Get a private quote</a>{s}</p>
</aside>"""


OSINT_DEF_TEXT = ("Research that answers questions using only information anyone can lawfully see: websites and their "
                  "past versions, public records, business filings, published photos and public social media. Each "
                  "finding is written down with where it came from and when, so someone else can check it.")


def osint_def(link=True):
    """The plain-language definition shown near the top of every blog page, for readers new to the word."""
    more = ' <a href="/blog/what-is-osint/">What OSINT is, with examples →</a>' if link else ""
    return f"""<aside class="osint-def" aria-label="What OSINT means">
  <p class="osint-def-term"><strong>OSINT</strong> = <strong>Open-Source Intelligence</strong></p>
  <p>{escape(OSINT_DEF_TEXT)}{more}</p>
</aside>"""


# ---------------------------------------------------------------------------------------------- posts ----
POSTS = [
dict(
    slug="what-is-osint",
    title="What is OSINT? Open-source intelligence, explained in plain English",
    seo_title="What is OSINT? Open-source intelligence explained | LodgeOSINT",
    description="OSINT means open-source intelligence: answering questions from public information. What it covers, everyday examples, what it isn’t, and how to tell good OSINT work from bad.",
    keywords=["what is osint", "osint meaning", "what does osint stand for", "open source intelligence",
              "osint definition", "osint examples", "what is open source intelligence"],
    date="2026-12-15",
    service="other",
    lede="OSINT stands for open-source intelligence. It means answering a question using information that is already public, and showing where every piece of it came from. Here is what that looks like in everyday terms.",
    faq=[
        ("What does OSINT stand for?",
         "OSINT stands for open-source intelligence. “Open source” here means publicly available, not open-source software. “Intelligence” means information that has been checked and organized to answer a question."),
        ("Is OSINT legal?",
         "Looking at information that is lawfully public is generally legal. How the information is gathered and used still matters: getting into private accounts, pretending to be someone else, or using findings to harass someone is not acceptable, and screening people for jobs, housing or credit is regulated. This is general information, not legal advice."),
        ("Is OSINT the same as hacking?",
         "No. OSINT uses only what anyone could lawfully see. It does not involve breaking into accounts, guessing passwords, or getting around privacy settings."),
        ("Who uses OSINT?",
         "Journalists, fraud and security teams, attorneys and their staff, researchers, small business owners and ordinary people checking a seller or a website before they pay."),
    ],
    body=lambda: f"""
<p>Many people have done some OSINT without knowing the word. If you have looked up a company before hiring it, checked reviews and the business registration, or searched a photo to see where else it appears, you have used open-source intelligence.</p>

<h2>What the words mean</h2>
<ul>
  <li><strong>Open source</strong> means the information is publicly available: anyone could lawfully find it. It has nothing to do with open-source software.</li>
  <li><strong>Intelligence</strong> means information that has been checked, compared and organized to answer a specific question. A pile of search results is not intelligence. A short, sourced answer is.</li>
</ul>
<p>So OSINT is the practice of answering a question from public information, and recording where each finding came from so someone else can check it.</p>

<h2>Where OSINT information comes from</h2>
<ul>
  <li>Websites, and their past versions saved in web archives</li>
  <li>Domain and hosting records</li>
  <li>State business filings and licensing databases</li>
  <li>Court, property and other public records</li>
  <li>Published photos and videos</li>
  <li>Social media posts and profiles that are visible to the public</li>
  <li>News articles, press releases and government publications</li>
</ul>

<h2>Everyday questions OSINT can answer</h2>
<div class="tbl-wrap"><table class="tbl">
  <thead><tr><th scope="col">The question</th><th scope="col">Guide</th></tr></thead>
  <tbody>
    <tr><td>Is this online store or website real?</td><td><a href="/blog/is-this-website-legit/">Is this website legit?</a></td></tr>
    <tr><td>Is this contractor or vendor a real, registered business?</td><td><a href="/blog/is-this-company-legit/">Is this company legit?</a></td></tr>
    <tr><td>Who is behind this website?</td><td><a href="/blog/who-owns-this-website/">Who owns this website?</a></td></tr>
    <tr><td>Who owns this LLC?</td><td><a href="/blog/who-owns-an-llc/">Who owns an LLC?</a></td></tr>
    <tr><td>Where did this photo first appear?</td><td><a href="/blog/find-original-source-of-image/">Find the original source of an image</a></td></tr>
    <tr><td>What did this page say before it was changed?</td><td><a href="/blog/website-history-past-date/">See an old version of a website</a></td></tr>
    <tr><td>What can people find about me online?</td><td><a href="/blog/digital-footprint-check/">Digital footprint check</a></td></tr>
  </tbody>
</table></div>

<h2>What OSINT is not</h2>
<ul>
  <li><strong>Not hacking.</strong> No getting into private accounts, guessing passwords or getting around privacy settings.</li>
  <li><strong>Not tracking people.</strong> Following someone’s location or finding a private person’s home is not something I do. Work in the physical world, like surveillance, belongs to licensed private investigators. See <a href="/blog/osint-researcher-vs-private-investigator/">OSINT researcher or private investigator</a>.</li>
  <li><strong>Not a background screening service.</strong> Checking a person for a job, an apartment or credit is regulated by the Fair Credit Reporting Act and needs an FCRA-compliant screening company.</li>
  <li><strong>Not a guess.</strong> A finding without a source is an opinion. Good OSINT says what the evidence shows and what it can’t prove.</li>
</ul>

<h2>How to tell good OSINT work from bad</h2>
<p>Whether you do it yourself or pay someone, good work has the same marks:</p>
<ul>
  <li>Every finding has a source link and the date it was checked.</li>
  <li>Important pages are captured, so the finding still holds if the page changes. See <a href="/blog/are-screenshots-enough-evidence/">capturing web evidence</a>.</li>
  <li>It separates what is confirmed from what is likely and what is unknown.</li>
  <li>It answers the question that was asked, not everything that could be found.</li>
</ul>

<h2>Try it yourself</h2>
<p>Most of the guides on this blog walk through free checks you can do on your own. For free tools grouped by task, see <a href="https://osintcompass.com/tools/" rel="noopener">the OSINTCompass tools directory</a>, my free tools site, and its <a href="https://osintcompass.com/guides/what-is-osint/" rel="noopener">beginner’s guide to OSINT</a>.</p>

{cta("other", "Have a question you’d like answered from public sources?",
     "Describe it in your own words. I’ll tell you whether public sources can answer it and what it would cost, before you pay anything. I’m an OSINT researcher, not a licensed private investigator.",
     ("/samples/", "See sample reports"))}
"""),

dict(
    slug="osint-researcher-vs-private-investigator",
    title="OSINT researcher or private investigator: which do you need?",
    seo_title="OSINT researcher vs private investigator: which to hire | LodgeOSINT",
    description="The difference between OSINT research and a licensed private investigator, what each can and can’t do, how to check a Colorado PI license, and who to hire.",
    keywords=["osint investigator", "osint researcher", "digital investigator", "private investigator online",
              "social media investigator", "do i need a private investigator", "osint vs private investigator"],
    date="2026-12-15",
    service="other",
    lede="Some questions can be answered from public records and the open web. Others need someone in the field, a licensed professional or a lawyer. Here is how to tell which you have, before you pay anyone.",
    faq=[
        ("What is OSINT research?",
         "OSINT stands for open-source intelligence: information gathered from publicly available sources such as websites, archives, public records, business filings, social media that is visible to the public, and published images. Good OSINT work records where each finding came from, so someone else can check it."),
        ("Is William Lodge a private investigator?",
         "No. I’m an OSINT researcher, not a licensed private investigator. I work from public sources and material clients are authorized to share, and I’ll tell you when a question needs a licensed investigator instead, for example surveillance or locating a person."),
        ("How do I check whether a Colorado private investigator is licensed?",
         "Colorado issues private investigator licenses through the Department of Regulatory Agencies (DORA). Ask for the license number and look it up in DORA’s online license lookup before you hire."),
    ],
    body=lambda: f"""
<p>“Investigator” covers a lot of different work. Hiring the wrong kind of help wastes money, and some work legally needs a particular kind of professional. This guide explains the differences plainly. To be clear from the start: <strong>I’m an OSINT researcher, not a licensed private investigator.</strong></p>

<h2>The short answer</h2>
<div class="tbl-wrap"><table class="tbl">
  <thead><tr><th scope="col">If you need to…</th><th scope="col">Usually ask</th></tr></thead>
  <tbody>
    <tr><td>Check a business, website, seller or vendor before you pay</td><td>OSINT researcher</td></tr>
    <tr><td>Document what a website, listing or post said, and when</td><td>OSINT researcher</td></tr>
    <tr><td>Trace where a photo or claim first appeared</td><td>OSINT researcher</td></tr>
    <tr><td>Organize documents into a timeline for your attorney</td><td>OSINT researcher or paralegal</td></tr>
    <tr><td>Watch someone, follow them, or find where a person is</td><td>Licensed private investigator</td></tr>
    <tr><td>Interview witnesses or serve legal papers</td><td>Licensed private investigator or process server</td></tr>
    <tr><td>Recover data from a phone or computer</td><td>Digital forensics examiner</td></tr>
    <tr><td>Screen a job applicant or tenant</td><td>FCRA-compliant background screening company</td></tr>
    <tr><td>Decide what to do in a dispute or lawsuit</td><td>Attorney, who may hire any of the above</td></tr>
  </tbody>
</table></div>

<h2>What OSINT research is</h2>
<p>Open-source intelligence (OSINT) research answers questions from information anyone could lawfully access: websites and their archived versions, domain and hosting records, business filings, court and property records, licensing databases, published images, and public social media. What you pay for is knowing where to look, how to read what you find, and how to document it so others can check it: sources, dates, captures and clear limits on what the evidence shows.</p>
<p>It works well for questions about businesses, websites, online content and records. It is done remotely and can usually be scoped and priced up front.</p>

<h2>What a licensed private investigator does</h2>
<p>Private investigators handle work that happens in the physical world or involves people directly: surveillance, locating people, interviewing witnesses, background investigations for legal matters and, in some cases, testifying about what they observed. Many have access to commercial data services that are restricted to licensed professionals with a permitted purpose, and they work under state licensing rules.</p>
<p>In Colorado, private investigator licenses are issued by the Department of Regulatory Agencies, and only license holders may call themselves licensed private investigators. Before hiring, ask for the license number and check it in <a href="https://apps2.colorado.gov/dora/licensing/lookup/licenselookup.aspx" rel="noopener">DORA’s license lookup</a>. In other states, check that state’s licensing board.</p>

<h2>Two other specialists people confuse with both</h2>
<ul>
  <li><strong>Digital forensics examiners</strong> work on devices: imaging a phone or laptop, recovering deleted files, analyzing metadata in a way that holds up to scrutiny. OSINT research doesn’t touch devices.</li>
  <li><strong>Background screening companies</strong> run checks for hiring, renting and credit decisions. Those checks are regulated by the federal Fair Credit Reporting Act, which sets rules on consent, accuracy and disputes. Use an FCRA-compliant screening company for them, not an OSINT researcher or a general web search.</li>
</ul>

<h2>What I do and don’t do</h2>
<p>I research websites, businesses, images and public records, and document what I find with dated sources. From my <a href="/services.html#what-i-dont-do">services page</a>: “No doxxing or finding private people’s home details, no live tracking, no getting into private accounts, and no screening people for jobs, housing or credit. I work from public sources and material you’re authorized to share.” If your question needs a licensed investigator, a forensic examiner or an attorney, I’ll say so before you pay anything.</p>

{cta("other", "Not sure which kind of help your question needs?",
     "Describe it in your own words. I’ll tell you whether it can be answered from public sources, what it would cost, and if it can’t, what kind of professional to look for. There’s no charge for that answer.",
     ("/samples/", "See sample reports"))}

<h2>Questions to ask anyone you hire</h2>
<ul>
  <li>What exactly will you deliver, and how will I be able to check it?</li>
  <li>Which sources and methods will you use, and which won’t you use?</li>
  <li>Are you licensed for this work in my state, and what is your license number?</li>
  <li>Is the price fixed, or hourly with a cap?</li>
  <li>How do you handle my information, and how long do you keep it?</li>
  <li>Is there anything you would refuse to do? A good professional has a clear answer.</li>
</ul>
<p>Be wary of anyone who promises to get into someone’s private accounts, phone records or messages. That work is generally unlawful, and anything gathered that way can damage your position. For legal matters, talk to your attorney first; they often hire and direct the specialists themselves.</p>

<h2>When to use both</h2>
<p>The kinds of work fit together. Public-source research often comes first because it is quicker and cheaper: it can confirm a company’s history, document online statements and narrow down what is still unknown. A licensed investigator or attorney can then pick up the parts that need fieldwork or legal process, starting from a documented file instead of from scratch. See the <a href="/blog/case-timeline-template/">case timeline guide</a> for how to hand that file over.</p>
"""),

dict(
    slug="backlink-audit-seo-agency",
    title="Did my SEO agency actually build the backlinks? How to check",
    seo_title="Backlink audit: did your SEO agency build the links? | LodgeOSINT",
    description="How to check the backlinks in your SEO agency’s report: is each link live, does it point to you, is it followed and indexed, and is the site a link farm?",
    keywords=["backlink audit", "check backlinks", "who is linking to my website", "seo agency backlinks",
              "toxic backlinks", "spam backlinks", "did my seo company do anything"],
    date="2026-12-15",
    service="backlink-review",
    lede="You pay an SEO agency every month, and the report lists dozens of “links built”. Here is how to check whether those links exist, point where they should, and come from sites that are worth anything.",
    faq=[
        ("How do I see who is linking to my website?",
         "Start with the Links report in Google Search Console, which is free and shows top linking sites and pages. Bing Webmaster Tools has a backlinks report too. Paid SEO tools show more, but none of them sees every link on the web."),
        ("Do I need to disavow bad backlinks?",
         "Usually not. Google says most sites don’t need the disavow tool, and that it is for cases where you have a large number of spammy, artificial or low-quality links pointing to your site and have received, or expect, a manual action because of them. Ask before using it, because it can remove the value of good links if misused."),
        ("Is it a problem if my agency bought links?",
         "It can be. Google’s spam policies treat buying or selling links for ranking purposes as link spam, unless the links are marked rel=\"sponsored\" or rel=\"nofollow\". Links like that can be ignored by Google or, in serious cases, lead to a manual action against your site."),
    ],
    body=lambda: f"""
<p>Most small businesses can’t easily tell whether link-building work was done. Reports list URLs, metrics and charts, and few people click through to check each one. This guide shows how to check a report yourself in an afternoon, and how to raise what you find with the agency.</p>

<p class="ctas" style="margin:18px 0 8px"><a class="btn btn-solid" href="/assets/templates/backlink-check-template.csv" download>Download the backlink check sheet (CSV)</a></p>

<h2>1. Get the list in writing</h2>
<p>Ask the agency for every link it built in the period you paid for, as a spreadsheet, with the full URL of the page that links to you, the page on your site it links to, and the date it went live. “We built 40 links” isn’t checkable. Forty URLs are.</p>

<h2>2. Check that each link exists</h2>
<p>For each linking page:</p>
<ul>
  <li><strong>Does the page load?</strong> Note any that are gone, redirected or behind a login.</li>
  <li><strong>Is your link on it?</strong> Use your browser’s find (Ctrl+F or Cmd+F) for your domain name. If you don’t see it, right-click, choose View page source, and search there; some links aren’t visible on the page.</li>
  <li><strong>Where does it point?</strong> The right page on your site, or the home page, or somewhere else entirely?</li>
  <li><strong>What is the link text?</strong> Natural text such as your business name is normal. The same exact keyword on every link is a warning sign.</li>
</ul>

<h2>3. Check how the link is marked</h2>
<p>In the page source, look at the link’s <span class="mono">rel</span> attribute. <span class="mono">rel="sponsored"</span>, <span class="mono">rel="nofollow"</span> or <span class="mono">rel="ugc"</span> tell Google not to treat it as an endorsement (<a href="https://developers.google.com/search/docs/crawling-indexing/qualify-outbound-links" rel="noopener">Google’s guidance on qualifying links</a>). Those links aren’t worthless, since they can still send visitors, but a report that sells them as ranking links should say so.</p>

<h2>4. Check that Google knows about the page</h2>
<p>Search Google for the exact URL of the linking page. If the page isn’t in Google, a link on it is unlikely to help your rankings. Also check your own <a href="https://support.google.com/webmasters/answer/9049606" rel="noopener">Search Console Links report</a> over the following months. It shows a sample of linking sites, not every link, but sites that never appear there after months deserve a closer look.</p>

<h2>5. Check that the site is real</h2>
<p>A link from a real local news site, trade association or supplier is worth far more than dozens from sites built only to sell links. Warning signs:</p>
<ul>
  <li>posts on unrelated topics side by side: casinos, CBD, roofing, crypto, wedding dresses;</li>
  <li>every post has one or two outbound links to businesses, and nothing else;</li>
  <li>a “write for us” or “sponsored posts” page with a price list;</li>
  <li>no real authors, contact details or audience, and no comments or social activity;</li>
  <li>a domain whose history shows it was a different business until recently (check the <a href="https://web.archive.org/" rel="noopener">Wayback Machine</a>);</li>
  <li>many of the agency’s links coming from sites that share a design, hosting or owner (<a href="/blog/who-owns-this-website/">how to spot connected websites</a>).</li>
</ul>

<h2>6. Know the risk of bought links</h2>
<p>Google’s <a href="https://developers.google.com/search/docs/essentials/spam-policies" rel="noopener">spam policies</a> treat buying or selling links for ranking purposes as link spam, unless they are marked as sponsored or nofollow. Google may simply ignore such links. In serious cases a site can receive a manual action, which appears in Search Console’s <a href="https://support.google.com/webmasters/answer/9044175" rel="noopener">Manual actions report</a>. If you find one, ask an experienced SEO before using the <a href="https://support.google.com/webmasters/answer/2648487" rel="noopener">disavow tool</a>; Google says most sites don’t need it.</p>

{cta("backlink-review", "Want an independent check of the report?",
     "I check each placement on your vendor’s report: whether the page exists, whether it links to the right page on your site, how the link is marked, and what changed since it was reported, with dated captures for each one.",
     None)}

<h2>7. Record what you found</h2>
<p>Use one row per link: the URL from the report, the date you checked, whether the link was there, where it pointed, how it was marked, and a capture of the page. Links disappear, so capture each page when you check it (<a href="/blog/are-screenshots-enough-evidence/">how to capture pages others can verify</a>). Re-check a sample a few months later to see whether links are still live.</p>

<h2>8. Raise it with the agency</h2>
<p>Lead with the spreadsheet, not accusations: “Of the 40 links on the October report, 31 load and link to us, 5 have no link to our site, and 4 pages no longer exist. Can you explain the 9?” Good agencies fix or replace missing work. If you are considering a billing dispute or ending a contract, your records are what you’ll rely on, so check the contract terms and, for larger amounts, talk to an attorney. Choosing a new vendor? Use the <a href="/blog/vendor-due-diligence-checklist/">vendor due diligence checklist</a>.</p>
"""),

dict(
    slug="digital-footprint-check",
    title="How to check your digital footprint, and what you can remove",
    seo_title="Digital footprint check: what’s online about you | LodgeOSINT",
    description="How to check your digital footprint: search yourself, find people-search listings, check breaches and old accounts, and what you can actually get removed.",
    keywords=["digital footprint check", "how to check your digital footprint", "remove my information from the internet",
              "people search opt out", "remove personal information from google", "what is online about me"],
    date="2026-12-15",
    service="directory-removal",
    lede="Your home address on a people-search site, an old forum account under your name, a photo you forgot about. Here is how to see what someone searching for you would find, and which parts you can realistically get removed.",
    faq=[
        ("Can I remove myself from the internet completely?",
         "No. You can remove a lot: people-search listings, old accounts, many search results showing your contact details. Public records such as property and court records usually stay public at the source, and new listings appear over time, so plan to check again every few months."),
        ("Does removing a Google result delete the page?",
         "No. Google can remove a result from its search, but the page stays on the website. To get the page itself removed, you have to ask the site that hosts it."),
        ("Are paid removal services worth it?",
         "They save time by sending opt-out requests to many people-search sites and re-checking them. They don’t reach everything, and you can do the same opt-outs yourself for free. Read what a service covers before paying."),
    ],
    body=lambda: f"""
<p>Your digital footprint is everything about you that someone can find online: what you posted, what others posted about you, what companies collected and published, and what leaked in data breaches. Checking it once a year is good housekeeping. Checking it now makes sense if you are job hunting, starting a business, leaving a difficult relationship or have been harassed.</p>

<h2>1. Search yourself the way a stranger would</h2>
<p>Use a private browser window, signed out, so results aren’t tailored to you. Search, each in quotes:</p>
<ul>
  <li>your full name, with and without your middle name or initial, plus your city;</li>
  <li>your email addresses and phone numbers;</li>
  <li>your home address and any past addresses;</li>
  <li>your usernames and handles, including old ones from school or gaming.</li>
</ul>
<p>Check the image results too, and repeat in a second search engine. Keep a simple list of what you find, with the URL and the date.</p>

<h2>2. Check people-search sites</h2>
<p>People-search and data broker sites combine public records, marketing data and other sources into profiles with addresses, relatives, phone numbers and ages. Search for yourself on the larger ones that appear in your results. Most have an opt-out page, often linked in small print at the bottom. Expect to verify by email, and expect the same data to reappear on sister sites run by the same company.</p>
<p>If you live in California, the state’s <strong>DROP</strong> system on privacy.ca.gov lets you send one deletion request to every registered data broker; brokers have had to process those requests since August 2026. Colorado and several other states give residents the right to ask covered businesses to delete personal data and to opt out of its sale, and a browser setting called <a href="https://globalprivacycontrol.org/" rel="noopener">Global Privacy Control</a> sends that opt-out signal automatically to sites that honor it.</p>

<h2>3. Use Google’s own tools</h2>
<p>Google’s <a href="https://support.google.com/websearch/answer/12719076" rel="noopener">Results about you</a> lets you request removal of search results that show your phone number, home address or email address, and can alert you when new ones appear. In 2026 Google added government ID numbers such as Social Security and driver’s license numbers. Removal hides the result in Google Search; the page itself stays on the site unless the site removes it.</p>

<h2>4. Check for data breaches</h2>
<p>Enter your email addresses at <a href="https://haveibeenpwned.com/" rel="noopener">Have I Been Pwned</a> to see which known breaches included them. For each one: change that password, change it anywhere else you reused it, and turn on two-step sign-in. A password manager makes unique passwords practical.</p>

<h2>5. Find and close old accounts</h2>
<ul>
  <li>Search your email for “welcome”, “verify your account” and “confirm your email” to find services you signed up for years ago.</li>
  <li>Delete accounts you don’t use rather than leaving them dormant. Download anything you want to keep first.</li>
  <li>On accounts you keep, review the privacy settings: who can see your friends list, tagged photos, phone number and email, and whether your profile appears in search engines.</li>
  <li>Check <a href="https://myactivity.google.com/" rel="noopener">Google My Activity</a> and the equivalent settings in other services for location and search history you may want to delete.</li>
</ul>

<h2>6. Know what you usually can’t remove</h2>
<ul>
  <li><strong>Public records at the source:</strong> property records, court records, business filings and voter information are generally public by law. Some states, Colorado included, have address-confidentiality programs for people at risk; ask a victim advocate if that applies to you.</li>
  <li><strong>News articles:</strong> publishers rarely remove accurate reporting, though some will update or add context.</li>
  <li><strong>Other people’s posts:</strong> you can report content that breaks a platform’s rules, such as harassment, private information or intimate images, but not posts you simply dislike.</li>
  <li><strong>Archives:</strong> old copies may remain in the Wayback Machine and other archives (<a href="/blog/website-history-past-date/">how those archives work</a>).</li>
</ul>

{cta("directory-removal", "Want the list made for you?",
     "I search for your details across search engines and people-search sites, and give you a private inventory of where they appear, the official opt-out link for each, and a sheet to track your requests.",
     None)}

<h2>7. Make it a routine</h2>
<ul>
  <li>Keep your list of listings and opt-outs with the date of each request.</li>
  <li>Re-check every three to six months. Listings return as brokers refresh their data.</li>
  <li>Use a separate email address and a call-forwarding number for sign-ups and shopping, so fewer records tie back to your main ones.</li>
</ul>
<p>If someone is using your name, photos or business to impersonate you, that is a different problem: see <a href="/blog/typosquatting-lookalike-domains/">lookalike domains and brand impersonation</a> and <a href="/blog/find-original-source-of-image/">finding where your photos have been used</a>. If you are in danger, contact local law enforcement or a victim advocate first.</p>
"""),

dict(
    slug="are-screenshots-enough-evidence",
    title="Are screenshots enough? How to capture web evidence others can verify",
    seo_title="Are screenshots admissible? Capture web evidence properly | LodgeOSINT",
    description="Why screenshots get challenged, and how to capture web pages, social posts and texts so others can verify them: URLs, archives, hashes and a collection log.",
    keywords=["are screenshots admissible in court", "screenshots as evidence", "chain of custody digital evidence",
              "web page capture", "how to preserve social media evidence", "how to save text messages for court"],
    date="2026-12-15",
    service="capture-today",
    lede="A screenshot is the first thing most people save, and the easiest thing for the other side to question. Here is how to capture web pages, social media posts and messages so that someone else can check what you saved and when.",
    faq=[
        ("Are screenshots admissible in court?",
         "Often, but not automatically. In US courts, evidence generally has to be authenticated: someone has to show it is what it claims to be, often a person who saw the page and can say the screenshot accurately shows it. A screenshot with a URL, date, independent archive copy and collection note is much easier to stand behind than a cropped image. Whether a particular capture will be admitted is for the court, so ask your attorney."),
        ("What is chain of custody for digital evidence?",
         "A record of where a file came from, who has handled it and whether it has changed. For most people that means keeping the original files unedited, recording when and how each was collected, and listing a hash (a digital fingerprint) for each file so any later change can be detected."),
        ("Can I just forward the screenshots to my lawyer?",
         "Send them, but keep the originals and the device they came from too. Forwarding through chat apps can compress images and strip information. Ask your attorney how they want evidence delivered."),
    ],
    body=lambda: f"""
<p>This is a practical guide to collecting information carefully, not legal advice. Whether something is admitted as evidence depends on the court, the case and the rules that apply, and your attorney is the person to decide that.</p>

<h2>1. Why screenshots get challenged</h2>
<p>A screenshot is a picture of a screen. Anyone can edit one in seconds, and a cropped image usually leaves out the address, the date, who posted it and what surrounded it. In US federal courts, <a href="https://www.law.cornell.edu/rules/fre/rule_901" rel="noopener">Federal Rule of Evidence 901</a> requires evidence to be authenticated, meaning enough to support a finding that it is what you say it is. Colorado’s rules follow the same approach. The more context and independent support your capture has, the easier that is.</p>

<h2>2. What a capture others can verify includes</h2>
<ul>
  <li><strong>The full page</strong>, not a crop, with the address bar visible.</li>
  <li><strong>The date and time</strong> visible on screen or recorded in your notes, with the time zone.</li>
  <li><strong>A second format:</strong> a PDF or a saved page as well as the image.</li>
  <li><strong>An independent copy</strong> made by a third party, such as the Wayback Machine’s <a href="https://web.archive.org/save" rel="noopener">Save Page Now</a> or <a href="https://archive.ph/" rel="noopener">archive.today</a>. A copy you didn’t make yourself is harder to dispute.</li>
  <li><strong>A collection note:</strong> who captured it, when, on what device and browser, and whether they were signed in.</li>
</ul>

<h2>3. Social media posts</h2>
<ul>
  <li>Open the post on its own page and record its <strong>permalink</strong>, not just the profile or feed.</li>
  <li>Capture the <strong>profile page</strong> too, showing the name, handle and profile URL. Display names change; handles and profile IDs are more stable.</li>
  <li>Expand comments and replies you rely on, and capture them with the original post visible.</li>
  <li>Save videos and images as files where the platform allows, as well as capturing the post around them.</li>
  <li>Use the platform’s own <strong>download your data</strong> feature for your own account; it includes dates and metadata that screenshots don’t.</li>
  <li>Many platforms can’t be archived by the Wayback Machine. Note when an independent copy wasn’t possible.</li>
</ul>

<h2>4. Text messages and chats</h2>
<ul>
  <li>Capture the conversation with the <strong>contact’s name and phone number</strong> visible, not just a nickname.</li>
  <li>Capture continuous runs of messages, overlapping each screenshot, so nothing in between appears to be missing.</li>
  <li>Use the phone’s or app’s <strong>export</strong> feature as well where one exists.</li>
  <li><strong>Keep the phone</strong> and don’t delete the thread. The device itself may matter later.</li>
</ul>

<h2>5. Fingerprint your files</h2>
<p>A hash is a short code calculated from a file’s contents. Change one pixel and the hash changes. List the SHA-256 hash of each original file in your log on the day you collect it, and anyone can later confirm the file is unchanged.</p>
<ul>
  <li><strong>Windows:</strong> <span class="mono">certutil -hashfile "file.png" SHA256</span></li>
  <li><strong>Mac:</strong> <span class="mono">shasum -a 256 file.png</span></li>
</ul>
<p>Since 2017, <a href="https://www.law.cornell.edu/rules/fre/rule_902" rel="noopener">Federal Rule of Evidence 902(13) and (14)</a> have allowed some electronic records and copied data to be authenticated by a qualified person’s certification, and hash values are one way to show a copy is identical. Whether that route fits your matter is for your attorney.</p>

<h2>6. Keep a collection log</h2>
<div class="tbl-wrap"><table class="tbl">
  <thead><tr><th scope="col">Column</th><th scope="col">Example</th></tr></thead>
  <tbody>
    <tr><td>Item ID</td><td class="mono">C1</td></tr>
    <tr><td>URL or source</td><td class="mono">https://example.com/listing/123</td></tr>
    <tr><td>Captured</td><td class="mono">2026-12-15 14:05 America/Denver</td></tr>
    <tr><td>Captured by, device, browser</td><td>Your name, laptop, Chrome, signed out</td></tr>
    <tr><td>Files</td><td class="mono">C1-full.png, C1.pdf</td></tr>
    <tr><td>SHA-256</td><td>The full hash. A report can quote just the first and last few characters.</td></tr>
    <tr><td>Independent copy</td><td>Wayback URL, or “not possible: login required”</td></tr>
  </tbody>
</table></div>
<p>If anyone else handles the files, note who, when and why. That is the practical meaning of chain of custody. The <a href="/blog/case-timeline-template/">document index template</a> works for this too.</p>

<h2>7. What not to do</h2>
<ul>
  <li>Don’t edit, crop, annotate or rename the originals. Make marked-up copies.</li>
  <li>Don’t rely on a forwarded copy when you can get the original file.</li>
  <li>Don’t create fake accounts, pretend to be someone else, or access accounts or content you aren’t authorized to see. It can be unlawful and can undermine everything you collected.</li>
  <li>Don’t delete your own posts or messages in a dispute without asking your attorney first.</li>
</ul>

{cta("capture-today", "Need it captured properly today?",
     "I capture the pages and posts you identify with full-page images, PDFs and independent archive copies where possible, a collection log with hashes, and a file index another reviewer can follow.",
     ("/samples/website-history.html", "See a sample website history report"))}

<h2>8. When an independent capture matters most</h2>
<p>If a page is central to a dispute, if the other side is likely to say a screenshot was faked, or if the content may be deleted once you raise it, consider having someone other than you capture it and document how. A capture made by a person with no stake in the outcome, following a written method, is easier to explain later. For pages that have already changed, see <a href="/blog/website-history-past-date/">how to see what a website said on a past date</a>.</p>
"""),

dict(
    slug="case-timeline-template",
    title="How to make a case timeline your lawyer can use (free template)",
    seo_title="Case timeline template: build a chronology of events | LodgeOSINT",
    description="How to build a case timeline or chronology of events your attorney can use: what to include, sources, dates, a document index, and a free template.",
    keywords=["case timeline", "case timeline template", "chronology of events template", "exhibit list template",
              "legal timeline", "timeline of events for lawyer", "how to write a timeline of events"],
    date="2026-12-15",
    service="attorney-chronology",
    lede="Your attorney, adjuster or HR investigator asks for “a timeline of what happened”. A good one saves hours of billable time and stops important details getting lost. Here is how to build one that someone else can check, with a free template.",
    faq=[
        ("What should a case timeline include?",
         "For each entry: the date (and time where it matters), what happened, who was involved, and the document that shows it. Mark which entries come from documents and which come from memory, and keep a separate index of the documents themselves."),
        ("Should I put my opinions in the timeline?",
         "Keep them out of the main entries. Write what happened and what the document says, and put your explanation or questions in a separate notes column. A timeline that reads as neutral is more useful to your attorney and easier to rely on."),
        ("Is this legal advice?",
         "No. This is a way to organize your own information. Ask your attorney how they want it prepared and before sharing it with anyone else, since materials you prepare for your lawyer can be treated differently from ones you send to the other side."),
    ],
    body=lambda: f"""
<p>A case timeline, also called a chronology of events, puts what happened in date order with a source for each step. It is useful in insurance claims, employment disputes, contractor and landlord disputes, family matters and anything else where someone has to understand months of events quickly. This is a practical guide to organizing your own information, not legal advice.</p>

<p class="ctas" style="margin:18px 0 8px"><a class="btn btn-solid" href="/assets/templates/case-timeline-template.csv" download>Download the timeline template (CSV)</a><a class="btn btn-ghost" href="/assets/templates/document-index-template.csv" download>Download the document index (CSV)</a></p>
<p style="font-size:14px">Both open in Excel, Google Sheets or Numbers. The example rows are fictional; delete them before you start.</p>

<h2>1. Gather everything before you write</h2>
<p>Collect emails, texts, letters, contracts, invoices, photos, call logs, voicemails and notes in one folder. Export rather than screenshot where you can, so dates and senders are kept. Don’t edit or rename the originals; work on copies.</p>

<h2>2. Give every document an ID</h2>
<p>Before building the timeline, list each document in a <strong>document index</strong> with a short ID: D1, D2, D3. Note its date, type, who sent it to whom, a one-line description, the original file name and where it is stored. The timeline then refers to “D7” instead of “that email from April”, and anyone can find the document behind every line. (Your attorney may later turn some of these into numbered exhibits; that is their call.)</p>

<h2>3. Use these columns</h2>
<div class="tbl-wrap"><table class="tbl">
  <thead><tr><th scope="col">Column</th><th scope="col">What goes in it</th></tr></thead>
  <tbody>
    <tr><td>Date</td><td class="mono">2026-03-02</td></tr>
    <tr><td>Time and time zone</td><td>Only where order within a day matters. Note the time zone once.</td></tr>
    <tr><td>What happened</td><td>One event per row, in plain words.</td></tr>
    <tr><td>Who was involved</td><td>Names or roles: you, the adjuster, the landlord.</td></tr>
    <tr><td>Source ID</td><td>The document IDs from your index: <span class="mono">D3, D4</span>.</td></tr>
    <tr><td>Date type</td><td>Documented, message date, or recollection (see below).</td></tr>
    <tr><td>Notes</td><td>Gaps, questions and your explanation, kept apart from the facts.</td></tr>
  </tbody>
</table></div>

<h2>4. Separate three kinds of date</h2>
<p>This one habit makes a timeline far more reliable:</p>
<ul>
  <li><strong>Documented:</strong> the document itself shows the event happened on that date, like a signed contract or a dated inspection report.</li>
  <li><strong>Message date:</strong> the date an email or text was sent, which may be days after the event it describes.</li>
  <li><strong>Recollection:</strong> what you remember, with no document yet. Write “about May 2026” rather than guessing a precise date.</li>
</ul>
<p>When a document and your memory disagree, record both and say so in the notes. Don’t quietly pick one.</p>

<h2>5. Write entries that can be checked</h2>
<ul>
  <li><strong>One event per row.</strong> “Sent inventory” and “insurer asked for receipts” are two rows.</li>
  <li><strong>Quote, don’t characterize.</strong> Write the adjuster wrote “we need receipts or proof of ownership”, not “the adjuster stonewalled me”.</li>
  <li><strong>Record what didn’t happen.</strong> “No reply found to D5” is often the most important line in the file.</li>
  <li><strong>Use consistent names</strong> for people and companies throughout.</li>
</ul>

<h2>6. Add a one-page summary on top</h2>
<p>Above the timeline, write a short summary: the question you need answered, the key dates, what the documents show, and what is missing or disputed. Your attorney will read that first and use the timeline to check it.</p>

{cta("attorney-chronology", "Months of email and no time to sort it?",
     "I build a source-linked chronology from the documents you provide, keep event dates, message dates and recollections apart, and flag the gaps, so your attorney can read the story in minutes.",
     ("/samples/chronology.html", "See a sample chronology"))}

<h2>7. Include online evidence properly</h2>
<p>Posts, listings, reviews and web pages change. For each one in your timeline, save a full-page capture with the address and date visible, plus an archived copy, and give it an ID in the index like any other document. See <a href="/blog/website-history-past-date/">how to capture and date web pages</a>. Public records you request belong in the index too (<a href="/blog/colorado-open-records-request-cora/">how to file a Colorado records request</a>).</p>

<h2>8. Keep it up to date, and keep it private</h2>
<ul>
  <li>Add new events as they happen, the same day if you can.</li>
  <li>Keep a dated copy each time you send a version to someone.</li>
  <li>Share it with your attorney first, and ask before sending it to an insurer, employer or the other side.</li>
</ul>
<p>Want to see the finished format? The <a href="/samples/chronology.html">sample claim chronology</a> shows a fictional insurance claim with a summary, source-labeled timeline, document index and list of gaps.</p>
"""),

dict(
    slug="find-original-source-of-image",
    title="How to find where a photo came from, and who used it first",
    seo_title="How to find the original source of an image | LodgeOSINT",
    description="How to find the original source of a photo: reverse image search tricks, sorting matches by date, archives, clues in the scene, and what to do if it’s yours.",
    keywords=["find original image source", "how to find the original source of an image", "find where a photo was taken",
              "reverse image search", "who posted this photo first", "someone stole my photo"],
    date="2026-12-15",
    service="image-provenance",
    lede="A photo is on a listing, a fake profile, a competitor’s website or a viral post, and you want to know where it really came from. Here is how to work back to the earliest copy you can find, and how to say what you found without overclaiming.",
    faq=[
        ("Can a reverse image search find the original photographer?",
         "Sometimes. It finds other public copies of the image, and the earliest or highest-quality copy often leads to the photographer, a stock agency or the first post. It can’t search private accounts, deleted posts or images that were never public, so “no earlier copy found” is not the same as “this is the original”."),
        ("Which reverse image search is best?",
         "Use more than one. Google Lens, TinEye, Bing and Yandex each index different parts of the web and return different matches. TinEye is useful for sorting by date and finding edited versions; the others often find more pages."),
        ("Someone is using my photo without permission. What can I do?",
         "Document where it appears first. Then ask the site to remove it, or send a takedown notice to the site’s host under the DMCA. A copyright attorney can advise on licensing fees or a claim; in the US, registering the copyright matters before you can sue."),
    ],
    body=lambda: f"""
<p>Working out where a photo came from is usually the fastest way to answer the questions that matter: is this listing real, is this profile who it claims to be, is this picture from the event it’s attached to, and did someone copy my work? This guide goes deeper than the quick check in <a href="/blog/is-this-photo-edited-or-ai/">how to tell if a photo is edited or AI-generated</a>.</p>

<h2>1. Start with the best copy</h2>
<p>Save the image at the largest size available: open it in its own tab, or download the original file, rather than screenshotting a thumbnail. Note the page it came from, the date and who posted it. A screenshot with interface around it, captions or stickers will match far fewer copies.</p>

<h2>2. Search more than one engine</h2>
<p>Each reverse image search covers a different part of the web:</p>
<ul>
  <li><strong><a href="https://lens.google/" rel="noopener">Google Lens</a></strong> finds the most pages and visually similar images. Where available, Google’s “About this image” shows other sites that used the picture and when Google first saw it.</li>
  <li><strong><a href="https://tineye.com/" rel="noopener">TinEye</a></strong> finds exact and edited copies, and can sort results by oldest, biggest or most changed.</li>
  <li><strong>Bing Visual Search</strong> often finds shopping and product pages the others miss.</li>
  <li><strong><a href="https://yandex.com/images/" rel="noopener">Yandex</a></strong> is strong on buildings, landscapes and Eastern European sites.</li>
</ul>

<h2>3. Help the search engine</h2>
<p>When a search finds nothing useful, change the image and try again:</p>
<ul>
  <li><strong>Crop</strong> to one distinctive part: a building, a product, a sign, a piece of artwork.</li>
  <li><strong>Remove what was added:</strong> crop out captions, borders, watermarks and stickers.</li>
  <li><strong>Flip it horizontally.</strong> Copied images are often mirrored to dodge matching.</li>
  <li><strong>Search a video’s key frames</strong> as still images, especially the first frame and any clear wide shot.</li>
</ul>

<h2>4. Sort the matches by time</h2>
<p>A pile of matches isn’t an answer. For each one, note the URL, the date it was posted and its size, then put them in date order. Be careful with dates:</p>
<ul>
  <li>A page’s “published” date can be later than when the image first appeared, or updated after the fact.</li>
  <li>The <a href="https://web.archive.org/" rel="noopener">Wayback Machine</a> can show that a page and its image existed by a certain date (<a href="/blog/website-history-past-date/">how to check what a page showed in the past</a>).</li>
  <li>Social posts show their own dates, but a repost can carry an earlier date than the copy you first saw.</li>
  <li>The largest, sharpest version with the most of the scene is often closest to the original. Copies get cropped and compressed.</li>
</ul>

<h2>5. Read the clues around the image</h2>
<ul>
  <li><strong>Watermarks and credits:</strong> a photographer’s name, a stock agency, a news outlet.</li>
  <li><strong>The file name:</strong> camera-style names (IMG_1234) or stock-agency ID numbers can point to the source.</li>
  <li><strong>Captions and comments</strong> on early copies, where people often name the photographer or the place.</li>
  <li><strong>Metadata</strong> in the original file, if you can get it. See <a href="/blog/is-this-photo-edited-or-ai/">reading metadata carefully</a>.</li>
</ul>

<h2>6. Work out where it was taken</h2>
<p>If no earlier copy names the place, the picture itself may. Look for signs, shop names, license plates, languages, road markings, distinctive buildings, mountains or coastlines. Search the distinctive ones, then compare with satellite and street-level views in <a href="https://www.google.com/maps" rel="noopener">Google Maps</a>. Shadows and the angle of the sun can narrow the time of day.</p>
<p>These techniques are for verifying claims about places and events, not for finding where a private person lives or spends time. Finding private people’s home details is on my list of <a href="/services.html#what-i-dont-do">things I don’t do</a>.</p>

{cta("image-provenance", "Need the earliest appearance of a photo, documented?",
     "I search across engines and archives, put every match in date order with side-by-side crops, and report the earliest public appearance I could locate, with each source captured and dated.",
     ("/services.html#images-identity", "See image & identity research"))}

<h2>7. Say what you found, precisely</h2>
<p>The honest conclusion is usually “earliest found”, not “original”:</p>
<ul>
  <li>“The earliest copy located was published on [date] at [URL], credited to [name].”</li>
  <li>“The same image appears on [number] other listings with different business names, all dated later.”</li>
  <li>“Searches in Google Lens, TinEye, Bing and Yandex on [date] found no copy earlier than [date].”</li>
</ul>
<p>Capture every page you rely on, with its URL and the date you viewed it, because matches disappear.</p>

<h2>8. If the photo is yours</h2>
<ol>
  <li><strong>Document each use</strong> with captures, URLs and dates before you contact anyone.</li>
  <li><strong>Ask the site to remove or credit it.</strong> Many uses are careless rather than malicious.</li>
  <li><strong>Send a takedown notice</strong> to the hosting provider or platform under the <a href="https://www.copyright.gov/512/" rel="noopener">DMCA notice-and-takedown process</a>. Marketplaces and social networks have their own copyright report forms.</li>
  <li><strong>Talk to a copyright attorney</strong> about licensing fees or a claim. In the US, registering the copyright matters before you can sue.</li>
</ol>
<p>If the copies are on lookalike sites using your business name, see <a href="/blog/typosquatting-lookalike-domains/">how to find and report lookalike domains</a>.</p>
"""),

dict(
    slug="is-this-photo-edited-or-ai",
    title="How to tell if a photo is edited or AI-generated",
    seo_title="How to tell if a photo is edited or AI-generated | LodgeOSINT",
    description="How to check if a photo was edited or made with AI: reverse image search, metadata, Content Credentials, visual clues, and why detectors aren’t proof.",
    keywords=["how to tell if a picture is photoshopped", "how to tell if an image is ai generated", "is this photo real",
              "image verification", "check if photo is edited", "photo authenticity checker", "detect edited image"],
    date="2026-12-15",
    service="image-provenance",
    lede="A photo shows up in a dispute, a listing, a news story or a group chat, and someone asks whether it’s real. No single tool can answer that. Here is the order I check things in, and what each check can and can’t tell you.",
    faq=[
        ("Can an AI detector prove a photo is fake?",
         "No. AI-image detectors give a probability, not proof, and they get real photos wrong as well as fake ones, especially after an image has been resized, compressed or screenshotted. Treat a detector result as one clue to follow up, never as the conclusion."),
        ("Does missing metadata mean a photo was edited?",
         "No. Most social networks and messaging apps strip metadata when you upload a photo, so a missing camera model or date is normal. Metadata that is present can help, but it can also be edited, so it supports a finding rather than proving one."),
        ("What is the best evidence that a photo is genuine?",
         "The original file from the person who took it, ideally with the camera’s own metadata or Content Credentials, plus other photos or records from the same time and place that agree with it. A copy that has been forwarded several times is the weakest version to judge."),
    ],
    body=lambda: f"""
<p>“Edited” covers a lot: brightness and cropping, a removed object, a pasted-in person, a changed date on a screenshot, or a picture generated from scratch by AI. Some edits matter and many don’t. The useful question is usually narrower than “is it real?”: <em>was this scene photographed where and when it is claimed, and has anything that matters been changed?</em></p>

<h2>1. Get the best copy you can</h2>
<p>Every forward, screenshot and upload throws away detail. Before checking anything, try to get the original file from whoever took it, sent as a file or document rather than as an image in a chat. Save what you received exactly as it came, note who sent it and when, and work on a copy.</p>

<h2>2. Search for earlier copies</h2>
<p>This is the single most useful check. Run the image through <a href="https://lens.google/" rel="noopener">Google Lens</a>, <a href="https://tineye.com/" rel="noopener">TinEye</a> and Bing Visual Search. TinEye can sort results by oldest first.</p>
<ul>
  <li>If the same picture appeared years ago in a different story, it is real but being reused out of context. That is the most common kind of “fake photo”.</li>
  <li>If an earlier version exists without the object, person or text in question, you have found the edit.</li>
  <li>If it’s a stock photo, a product image from another site, or a well-known picture, you know where it came from.</li>
</ul>
<p>Crop to the main subject and search again if the full image finds nothing. (<a href="/blog/find-original-source-of-image/">More on finding where a photo came from.</a>)</p>

<h2>3. Read the metadata, carefully</h2>
<p>Photos from cameras and phones usually carry EXIF metadata: camera model, date and time, sometimes location and the editing software used. Free tools such as <a href="https://exiftool.org/" rel="noopener">ExifTool</a> show it all.</p>
<ul>
  <li><strong>Missing metadata is normal</strong> for anything that went through social media or a messaging app.</li>
  <li><strong>An editing program’s name</strong> in the software field tells you the file was opened and saved in it, not what was changed.</li>
  <li><strong>Dates and locations can be wrong or edited.</strong> A phone with the wrong clock gives a wrong date. Check them against other evidence.</li>
</ul>

<h2>4. Look for Content Credentials</h2>
<p>A growing number of cameras, phones, editing apps and AI image generators attach <strong>Content Credentials</strong> (the C2PA standard): a signed record of how the file was made and edited. Upload the file to <a href="https://contentcredentials.org/verify" rel="noopener">Content Credentials Verify</a> to see it. If credentials are present and intact, they are strong evidence. If they’re absent, that proves nothing, since most images still don’t have them and most platforms strip them.</p>
<p>Some AI companies also hide an invisible watermark in images their tools make. Google’s <a href="https://deepmind.google/models/synthid/" rel="noopener">SynthID</a> is one; it can only identify images made with that company’s own tools.</p>

<h2>5. Look closely at the image itself</h2>
<p>Zoom in and check whether the picture is consistent with itself:</p>
<ul>
  <li><strong>Light and shadows:</strong> do shadows fall the same way for every object and person?</li>
  <li><strong>Edges:</strong> blurring, halos or mismatched sharpness around a person or object that might have been added or removed.</li>
  <li><strong>Repeated patterns:</strong> copied patches of grass, brick, crowd or sky used to cover something.</li>
  <li><strong>Text and signs:</strong> AI images often produce garbled lettering; edited screenshots often have mismatched fonts, spacing or alignment.</li>
  <li><strong>Hands, ears, jewelry, reflections and backgrounds:</strong> still common trouble spots for AI images, although newer models make fewer of these mistakes.</li>
  <li><strong>Straight lines:</strong> doorframes and walls that bend near a person can mean body-shape editing.</li>
</ul>
<p>Tools such as <a href="https://fotoforensics.com/" rel="noopener">FotoForensics</a> and <a href="https://29a.ch/photo-forensics/" rel="noopener">Forensically</a> offer error level analysis and clone detection. They can point you to areas worth a closer look, but their results are easy to misread, especially on images that have been compressed many times.</p>

<h2>6. Check the scene against the claim</h2>
<p>A photo can be untouched and still misleading. Compare what it shows with what is claimed:</p>
<ul>
  <li>Does the location match street views or other photos of the place: signs, buildings, skyline, terrain?</li>
  <li>Do the weather, season, daylight and shadows fit the claimed date and time?</li>
  <li>Do other photos, videos or records from the same event agree with it?</li>
</ul>

<h2>7. AI detectors: one clue, never the answer</h2>
<p>AI-image detectors give a percentage, and they are wrong in both directions, especially on resized, compressed or screenshotted images. A “95% AI” result on a forwarded copy proves nothing on its own. If you use one, record which tool and version, the result and the date, and look for evidence that confirms or contradicts it.</p>

{cta("image-provenance", "Need to know where a photo came from, and say so in writing?",
     "I trace a photo or screenshot to its earliest findable copies, compare versions, read the metadata and credentials, and report what can and can’t be established, with every source captured and dated.",
     ("/services.html#images-identity", "See image & identity research"))}

<h2>8. Write down what you can and can’t conclude</h2>
<p>Good image checks end with careful wording, not “fake” or “real”:</p>
<ul>
  <li>“The earliest copy found was posted on [date] at [URL], two years before the claimed event.”</li>
  <li>“No earlier copies were found in Google Lens, TinEye or Bing on [date].”</li>
  <li>“The file has no metadata, which is consistent with it having been shared through a messaging app.”</li>
</ul>
<p>Keep the file you received, the copies you found (captured with their URLs and dates), and a note of each check you ran. If a photo matters to a legal dispute, the original device and file may need to be preserved, which is a conversation to have with your attorney.</p>
<p>For a step-by-step checklist with free tools, see the <a href="https://osintcompass.com/guides/verify-image-authenticity/" rel="noopener">image authenticity guide on OSINTCompass</a>, my free tools site.</p>
"""),

dict(
    slug="colorado-open-records-request-cora",
    title="How to file a Colorado open records (CORA) request, with a template",
    seo_title="How to file a CORA request in Colorado (with template) | LodgeOSINT",
    description="How to file a Colorado Open Records Act request: who to ask, what to write, deadlines, fees, police records and body-camera footage, and what to do if denied.",
    keywords=["cora request colorado", "colorado open records request", "open records request",
              "how to file an open records request", "open records request template", "public records request template",
              "how to get police body camera footage"],
    date="2026-12-15",
    service="records-request",
    lede="The Colorado Open Records Act lets anyone ask a state or local government body for its records. I’ve filed a CORA request myself. Here is how to write one that gets a useful answer the first time.",
    faq=[
        ("Do I have to say why I want the records?",
         "Generally no. CORA lets “any person” inspect public records, and you usually don’t have to give a reason. Saying briefly what you’re trying to find can still help the custodian search the right place."),
        ("How long does a CORA request take?",
         "The custodian generally has three working days to respond, and can extend that by up to seven more working days in extenuating circumstances. Large requests may also be produced in batches, and the clock can pause while you agree on a fee."),
        ("Can I use CORA to get court records?",
         "No. Court case files have their own access rules, so ask the court clerk or use the court’s records system. Police and sheriff records fall under the Colorado Criminal Justice Records Act, which works a little differently."),
    ],
    body=lambda: f"""
<p>This is a practical guide, not legal advice. The <a href="https://coloradofoic.org/open-government-guide/" rel="noopener">Colorado Freedom of Information Coalition’s open government guide</a> is the best free reference on the law itself. Use it alongside this.</p>

<h2>1. Make sure CORA is the right law</h2>
<ul>
  <li><strong>CORA covers</strong> state agencies, counties, cities, school districts, special districts and other public bodies: emails, contracts, invoices, policies, inspection reports, meeting records and more.</li>
  <li><strong>Police and sheriff records</strong> (incident reports, arrest records, body-camera footage) fall under the <strong>Colorado Criminal Justice Records Act</strong>. You ask the same way, but the agency has more discretion to withhold.</li>
  <li><strong>Court case files</strong> are requested from the court, not through CORA.</li>
  <li><strong>Federal agencies</strong> use the federal FOIA, not CORA.</li>
  <li><strong>Private businesses</strong> aren’t covered. A store’s security camera footage isn’t a public record.</li>
</ul>

<h2>2. Find the right custodian</h2>
<p>Every public body has a records custodian, usually listed on a “CORA” or “Open Records” page on its website. Many use an online request portal; others take email. Send the request to the body that actually holds the record. If a city contracted the work out, the city is still the place to ask.</p>

<h2>3. Write a request a custodian can act on</h2>
<p>Most slow or disappointing responses come from vague requests. A good request names:</p>
<ul>
  <li><strong>the record type:</strong> emails, contracts, invoices, inspection reports, policies;</li>
  <li><strong>a date range:</strong> as narrow as you can honestly make it;</li>
  <li><strong>the people or offices involved:</strong> emails between two named positions, for example;</li>
  <li><strong>search terms</strong> for email searches: an address, a case number, a business name;</li>
  <li><strong>the format you want:</strong> electronic copies are usually faster and avoid per-page copy charges.</li>
</ul>
<p>Compare “all records about the Smith Street project” with “emails between the Public Works director and Example Paving LLC from 1 March to 30 April 2026 containing ‘Smith Street’”. The second is quicker and cheaper, and harder to deny.</p>

<h2>4. Use this template</h2>
<div class="callout" style="margin-top:14px"><p class="mono" style="font-size:14px;line-height:1.6;color:var(--ink)">To: Records Custodian, [Agency name]<br>
Subject: Colorado Open Records Act request<br><br>
Under the Colorado Open Records Act, C.R.S. § 24-72-201 et seq., I request copies of the following records:<br><br>
[Record type] relating to [subject], dated [start date] to [end date], [sent to or from / created by named position or office], [containing the terms “…”].<br><br>
I prefer electronic copies sent to this email address. If any fees will exceed $[amount], please tell me before starting work.<br><br>
If any record or part of a record is withheld, please identify it and cite the specific legal basis for withholding it, and release any reasonably segregable portions.<br><br>
Thank you,<br>[Name, email, phone]</p></div>
<p>For police records, cite the Colorado Criminal Justice Records Act, C.R.S. § 24-72-301 et seq., in place of CORA, and include any case or incident number you have.</p>

<h2>5. Know the deadlines and fees</h2>
<ul>
  <li><strong>Response time:</strong> generally three working days, extendable by up to seven more working days in extenuating circumstances. The custodian must tell you about an extension in writing.</li>
  <li><strong>Research and retrieval:</strong> the first hour is free. State agencies currently list the maximum hourly rate after that as $41.37.</li>
  <li><strong>Copies:</strong> no more than 25 cents per standard page, or actual cost for other formats.</li>
  <li><strong>Deposits:</strong> large requests may require payment before work starts. A fee cap in your request avoids surprises.</li>
</ul>

<h2>6. Police body-camera footage</h2>
<p>Colorado’s Law Enforcement Integrity Act (SB 20-217) requires agencies to release unedited body-worn and dash camera footage of incidents involving a complaint of officer misconduct, with limited exceptions and privacy redactions. In 2026 the Colorado Court of Appeals held that agencies can’t charge fees as a condition of releasing that footage (<a href="https://yellowscene.com/2026/04/09/court-of-appeals-colorado-law-enforcement-agencies-cannot-charge-fees-for-bodycam-footage-of-alleged-officer-misconduct/" rel="noopener">coverage of the ruling</a>). For other footage, the criminal justice records rules apply, and the agency can weigh privacy and investigation interests.</p>

<h2>7. Ask private businesses to preserve footage, quickly</h2>
<p>Security systems overwrite footage, often within days or weeks. If an incident happened at a business, ask the business in writing, the same day if possible, to preserve the footage for a specific time window and camera view. You can’t make a private business hand footage over with a records request. In a dispute, that is a question for your attorney, but a timely preservation request keeps the option open.</p>

{cta("records-request", "Not sure which office holds the record?",
     "I identify the custodian, the official request channel and the exact record description, draft the request with you, and keep a tracker of deadlines and responses. You send it in your own name.",
     ("/samples/chronology.html", "See a sample records chronology"))}

<h2>8. If the request is denied</h2>
<ol>
  <li><strong>Ask for the legal basis in writing.</strong> A custodian who denies a request should cite the statute or rule relied on.</li>
  <li><strong>Narrow or clarify.</strong> Many denials are really “too broad” or “we don’t keep it that way.” A narrower request often succeeds.</li>
  <li><strong>Ask for partial release.</strong> Exempt material can often be redacted and the rest released.</li>
  <li><strong>The court route.</strong> CORA lets you ask a district court to order disclosure. At least 14 days before filing, you must notify the custodian in writing, and the custodian must try to resolve the dispute with you. A prevailing applicant is generally awarded costs and reasonable attorney fees. Talk to an attorney before taking this step.</li>
</ol>

<h2>9. Keep a log</h2>
<p>Record what you asked for, when, from whom, the reference number, every reply and every deadline. Save the records exactly as you received them, with the cover email. When the response arrives as hundreds of files, a log and an index are what make it usable. (<a href="/blog/case-timeline-template/">A free timeline and document index template.</a>) (<a href="/blog/website-history-past-date/">The same capture-and-log habit works for web pages.</a>)</p>
"""),

dict(
    slug="typosquatting-lookalike-domains",
    title="Typosquatting and lookalike domains: how to find sites copying your brand",
    seo_title="Typosquatting: find lookalike domains copying your brand | LodgeOSINT",
    description="How to find typosquatting and lookalike domains using your brand, document them, and get them taken down through registrars, hosts, UDRP or counsel.",
    keywords=["typosquatting", "cybersquatting", "lookalike domain", "brand impersonation", "impersonation scam",
              "someone is using my company name", "fake website using my business name"],
    date="2026-12-15",
    service="brand-impersonation",
    lede="A customer forwards an invoice from your company that you never sent, from a domain one letter off from yours. Here is how to find lookalike domains before customers do, document them, and take them down.",
    faq=[
        ("Is typosquatting illegal?",
         "Registering a similar domain isn’t automatically illegal. Registering or using one in bad faith to profit from someone else’s trademark can be. In the US that is covered by the Anticybersquatting Consumer Protection Act, and internationally the UDRP gives trademark holders a faster dispute process. Whether a particular domain crosses the line is a question for a trademark attorney."),
        ("How much does a UDRP complaint cost?",
         "WIPO’s fee for one to five domains decided by a single panelist has been about US$1,500, and a three-member panel costs more. Check WIPO’s current fee schedule, and remember that attorney fees are separate. A UDRP can transfer or cancel the domain but doesn’t award money."),
        ("Can I just buy the lookalike domains myself?",
         "For the most obvious variants, yes. Many businesses register common misspellings and other endings of their name defensively. You can’t register every variant, which is why monitoring matters too."),
    ],
    body=lambda: f"""
<p>Typosquatting means registering a domain that is a near-miss of a real one, so that people who mistype, misread or trust a familiar name end up somewhere else. The somewhere else might be ads, a competitor, a fake store, a login page that steals passwords, or an email account that sends your customers fake invoices. Cybersquatting is the broader term for registering a domain in bad faith to profit from someone else’s trademark.</p>

<h2>1. Know what lookalikes look like</h2>
<div class="tbl-wrap"><table class="tbl">
  <thead><tr><th scope="col">Pattern</th><th scope="col">Example for <span class="mono">examplebakery.com</span></th></tr></thead>
  <tbody>
    <tr><td>Missing, doubled or swapped letter</td><td class="mono">exampelbakery.com, examplebakkery.com</td></tr>
    <tr><td>Similar-looking characters</td><td class="mono">examp1ebakery.com, rn for m</td></tr>
    <tr><td>Hyphens and added words</td><td class="mono">example-bakery.com, examplebakery-orders.com</td></tr>
    <tr><td>Different ending</td><td class="mono">examplebakery.co, .shop, .net</td></tr>
    <tr><td>Brand plus a trust word</td><td class="mono">examplebakery-support.com, login-examplebakery.com</td></tr>
    <tr><td>Non-Latin lookalike letters</td><td>A Cyrillic “а” in place of a Latin “a”. It looks identical, and the real address starts with <span class="mono">xn--</span></td></tr>
  </tbody>
</table></div>

<h2>2. Find the ones that already exist</h2>
<ul>
  <li><strong>Generate and check variants.</strong> The free, open-source <a href="https://github.com/elceef/dnstwist" rel="noopener">dnstwist</a> generates hundreds of permutations of your domain and checks which ones are registered, whether they have a website or a mail server, and how similar the page is to yours.</li>
  <li><strong>Search the certificate logs.</strong> Most websites now get an HTTPS certificate, and every certificate is published in public logs. Search your brand name at <a href="https://crt.sh/" rel="noopener">crt.sh</a> to find new subdomains and domains that include it, often within hours of a fake site going up.</li>
  <li><strong>Search the web for your brand.</strong> Search your business name, product names and phone number, and set up a Google Alert for them. Copied sites often reuse your text word for word, so search a distinctive sentence from your About page in quotes.</li>
  <li><strong>Listen to customers and staff.</strong> Forwarded emails, odd invoices and “I paid but you never shipped” complaints are often the first sign.</li>
</ul>

<h2>3. Sort what you find</h2>
<p>Not every similar domain is a threat. For each one, note:</p>
<ul>
  <li><strong>Is it registered and live?</strong> A parked page with ads is a nuisance. A copy of your site or a login page is urgent.</li>
  <li><strong>Can it send email?</strong> A lookalike with mail (MX) records can send invoices and password resets in your name. DMARC on your own domain stops exact spoofing of your address, but it does nothing about a lookalike domain.</li>
  <li><strong>When was it registered?</strong> Check <a href="https://lookup.icann.org/" rel="noopener">ICANN Lookup</a>. A domain registered last week that copies your site is a different matter from one a stranger has owned since 2009.</li>
  <li><strong>Who might hold it?</strong> Some lookalikes belong to an unrelated business with a similar name. That is a trademark question, not a scam.</li>
</ul>
<p>Don’t sign in, download files or enter details on a suspicious page. Services such as <a href="https://urlscan.io/" rel="noopener">urlscan.io</a> let you see what a page shows without visiting it yourself.</p>

<h2>4. Document it before you report it</h2>
<p>Takedown requests move faster with evidence, and the site may vanish once it’s reported. For each domain, save:</p>
<ul>
  <li>full-page captures with the address and date visible, plus an independent copy using the Wayback Machine’s <a href="https://web.archive.org/save" rel="noopener">Save Page Now</a> (<a href="/blog/website-history-past-date/">how to capture pages properly</a>);</li>
  <li>the registration data: registrar, creation date and nameservers;</li>
  <li>any emails it sent, with full headers;</li>
  <li>a side-by-side of your genuine page and the copy, showing the copied logo, text or photos.</li>
</ul>

{cta("brand-impersonation", "Someone is using your name, logo or photos?",
     "I find where your brand, text and images are being used, document each instance with URLs, captures and registration data, and organize it for the registrar, the platform or your counsel.",
     ("/services.html#images-identity", "See brand & identity research"))}

<h2>5. Report it to the right place</h2>
<ol>
  <li><strong>Phishing and fake login pages:</strong> report to <a href="https://safebrowsing.google.com/safebrowsing/report_phish/" rel="noopener">Google Safe Browsing</a>, which warns Chrome users, and to the Anti-Phishing Working Group at reportphishing@apwg.org.</li>
  <li><strong>The registrar:</strong> the abuse contact appears in the ICANN Lookup result. Registrars act fastest on clear phishing, malware and fraud.</li>
  <li><strong>The hosting provider:</strong> find it from the site’s IP address, and send the same evidence to its abuse address.</li>
  <li><strong>Payment and platform providers:</strong> if the fake store takes card payments or advertises on social media, report it to those companies too.</li>
  <li><strong>Trademark disputes:</strong> when the domain isn’t clearly fraudulent but uses your trademark in bad faith, a trademark attorney can file a UDRP complaint. It can transfer or cancel the domain, but doesn’t award money. A lawsuit under the Anticybersquatting Consumer Protection Act is the other route.</li>
</ol>

<h2>6. Reduce the next one</h2>
<ul>
  <li>Register the most obvious misspellings and endings of your main domain, and point them at your real site.</li>
  <li>Publish SPF, DKIM and a DMARC policy on your domain, and tell customers which domain your invoices come from.</li>
  <li>Re-run the domain and certificate checks every month or two. New lookalikes appear all the time.</li>
</ul>
<p>Customers already paying a lookalike store? Send them <a href="/blog/is-this-website-legit/">the 10-minute website check</a>.</p>
"""),

dict(
    slug="who-owns-an-llc",
    title="Who owns an LLC? How to find the people behind a company",
    seo_title="Who owns an LLC? How to find the owner of a company | LodgeOSINT",
    description="How to find out who owns an LLC: state filings, the person who formed it, property and court records, licenses, SEC filings, and why some LLCs stay anonymous.",
    keywords=["who owns an llc", "llc owner lookup", "find owner of llc", "how to find out who owns a company",
              "how to find the owner of an llc", "anonymous llc"],
    date="2026-12-15",
    service="company-history",
    lede="State business searches often show a registered agent and nothing else. The people behind an LLC usually do appear somewhere in the public record, just not where most people look first.",
    faq=[
        ("Is there a free LLC owner lookup?",
         "There’s no single database of LLC owners. The free sources are the state business registry and its filed documents, county property records, court records, license lookups and SEC filings. Paid “LLC owner lookup” sites mostly combine those same records, and they’re sometimes out of date."),
        ("Can an LLC be completely anonymous?",
         "In its public filings, often yes. States such as Delaware, Wyoming and New Mexico generally don’t require members’ names in public records, and a filing service can act as organizer and registered agent. But an LLC that owns property, signs contracts, gets sued or holds licenses tends to leave a trail."),
        ("Is the registered agent the owner?",
         "Not necessarily. A registered agent is whoever accepts legal papers for the company. It’s often a commercial agent service or a lawyer. Sometimes it is the owner, but you need another record to confirm that."),
    ],
    body=lambda: f"""
<p>“Who owns this LLC?” comes up when a company is behind a lease, a lawsuit, a property next door, a contractor dispute or a website. The answer is rarely in one record. It’s usually a chain: an LLC, a filing signed by a person, a deed signed by a manager, a lawsuit naming a member. Here is where I look, in order.</p>

<h2>1. Read the filed documents, not just the search result</h2>
<p>The business search page is a summary. Open the filing history and read the documents themselves: the articles of organization, annual or periodic reports, amendments and any statement of change.</p>
<ul>
  <li><strong>Who formed it.</strong> Colorado’s articles must give the true name and mailing address of each person forming the LLC. That person may be the owner, or a lawyer or filing service, and doesn’t have to stay a member. Either way, it’s a lead. Search in the <a href="https://www.sos.state.co.us/biz/BusinessEntityCriteriaExt.do" rel="noopener">Colorado Secretary of State business database</a>.</li>
  <li><strong>Who signs later filings.</strong> Periodic reports and amendments are often filed by a member or manager, and that name may appear on the document.</li>
  <li><strong>Managers and members.</strong> Some states require managers or managing members in their annual reports. Nevada is the best-known example.</li>
  <li><strong>The registered agent.</strong> If it’s a person rather than an agent service, it may be the owner, but treat that as a lead, not an answer.</li>
</ul>
<p>Some states make anonymity easy. Delaware, Wyoming and New Mexico generally don’t require members’ names in public filings. An LLC formed there to do business in Colorado will still register here as a foreign entity, so check both states.</p>

<h2>2. Follow the chain of companies</h2>
<p>An LLC is often owned by another LLC. If the filing names a company as manager or organizer, look that company up too, in its own state. Write the chain down as you go: <em>Example Rentals LLC (CO), managed by Example Holdings LLC (WY), registered agent: a commercial agent.</em> The chain itself is a finding, even when it ends in an anonymous state.</p>

<h2>3. Check property records</h2>
<p>When an LLC buys, sells or borrows against real estate, a person has to sign. Search the county assessor and the clerk and recorder for the LLC’s name:</p>
<ul>
  <li>deeds and deeds of trust are signed by a manager or member, with a printed name and title;</li>
  <li>in Colorado, entities often record a <em>statement of authority</em> naming who can sign for them;</li>
  <li>the tax-bill mailing address can point to an owner’s home or office.</li>
</ul>
<p>If the record you need is held by a local government rather than published online, a <a href="/blog/colorado-open-records-request-cora/">Colorado open records request</a> is the way to ask for it.</p>

<h2>4. Search court records</h2>
<p>Lawsuits are where anonymity tends to break down. Search the state courts and, for federal cases and bankruptcies, PACER. Look for cases where the LLC is a party, filings verified by a member, and judgments that name individuals as well. Even an old small-claims case can show who appeared for the company.</p>

<h2>5. Check licenses and permits</h2>
<p>Many licenses list the people behind a business. Look at contractor and trade licenses (the qualifying person), liquor licenses (owners and officers), professional licenses and local business licenses. In Colorado, state-licensed trades are in the <a href="https://apps2.colorado.gov/dora/licensing/lookup/licenselookup.aspx" rel="noopener">DORA license lookup</a>.</p>

<h2>6. Check federal filings</h2>
<ul>
  <li><strong>SEC filings.</strong> If the company raised money from investors, it may have filed a Form D, which lists executive officers, directors and promoters. Search <a href="https://www.sec.gov/edgar/search/" rel="noopener">SEC EDGAR</a>.</li>
  <li><strong>Nonprofits.</strong> Tax-exempt organizations file a Form 990 listing officers and directors. <a href="https://projects.propublica.org/nonprofits/" rel="noopener">ProPublica’s Nonprofit Explorer</a> makes them searchable.</li>
  <li><strong>Not available:</strong> beneficial-ownership reports. US companies are no longer required to report their owners to FinCEN, and those reports were never public.</li>
</ul>

<h2>7. Look at what the company says about itself</h2>
<p>Owners often name themselves: on the company website, in press releases, in interviews, on LinkedIn, and in trade-association member lists. Look at older versions of the company website in the <a href="https://web.archive.org/" rel="noopener">Wayback Machine</a> too. Early “About us” pages are often more personal. (<a href="/blog/who-owns-this-website/">How to trace who runs a website</a>.)</p>

{cta("company-history", "Need the ownership trail documented?",
     "I trace an entity’s filing history across states, its name changes, transfers and the people who appear in public records, and deliver a dated chronology. Each link is labeled documented, supported inference or unresolved.",
     ("/services.html#businesses-vendors", "See business & vendor checks"))}

<h2>What you can and can’t conclude</h2>
<p>Be precise about what each record shows. A deed signed by “Jane Doe, Manager” documents that Jane Doe signed as manager on that date. It doesn’t prove she owns the LLC, because managers can be hired. Someone who formed an LLC in 2019 may have sold out by 2022. Write each finding with its source and date, and keep “owner” for records that actually say so.</p>
<p>If public records run out, the remaining answer usually sits in the company’s operating agreement or bank records. Those are private, and in a dispute your attorney can tell you whether there’s a way to get them.</p>
<p>A note on purpose: this guide is for understanding a business you’re dealing with. It isn’t for locating or targeting a private person, and LodgeOSINT doesn’t take on that kind of work.</p>
"""),

dict(
    slug="vendor-due-diligence-checklist",
    title="Vendor due diligence checklist for small businesses",
    seo_title="Vendor due diligence checklist for small businesses | LodgeOSINT",
    description="A practical vendor due diligence checklist: identity, tax ID, sanctions, licenses, insurance, payment controls, data access and reputation, scaled to the risk.",
    keywords=["vendor due diligence", "vendor due diligence checklist", "vendor risk assessment", "vendor verification",
              "third party due diligence", "supplier verification", "how to vet a vendor"],
    date="2026-12-15",
    service="vendor-verification",
    lede="Big companies have vendor-risk teams. Small businesses have an owner and an inbox. This is a checklist sized for the second case: what to check before you sign, where to check it, and what should make you stop.",
    faq=[
        ("What’s the difference between vendor due diligence and a vendor risk assessment?",
         "The risk assessment decides how much checking a vendor needs, based on what it could cost you if things go wrong. Due diligence is the checking itself. Do the assessment first, so a one-off supply order doesn’t get the same work as a vendor that holds your customer data."),
        ("Does a small business need to screen vendors against sanctions lists?",
         "US law prohibits US persons, including small businesses, from dealing with sanctioned parties. OFAC doesn’t prescribe one screening program for every business, but searching an overseas vendor’s name in OFAC’s free Sanctions List Search takes a minute and is a sensible safeguard."),
        ("How long does vendor due diligence take?",
         "For a low-risk vendor, under an hour with this checklist. For a high-risk vendor (large prepayments, access to your systems or data, or an overseas supplier), plan on a few days, mostly spent waiting for documents and callbacks."),
    ],
    body=lambda: f"""
<p>The point of vendor due diligence isn’t paperwork. It is making sure that, before money or data leaves your business, the vendor is who it says it is, can legally do the work, and won’t leave you exposed if something goes wrong. For one-off purchases, <a href="/blog/is-this-company-legit/">the deposit check</a> is enough. This checklist is for vendors you’ll rely on.</p>

<h2>Step 1: Decide how much checking each vendor needs</h2>
<p>A vendor risk assessment can be one honest question: <strong>what is the worst realistic outcome if this vendor fails, disappears or turns out to be fake?</strong> Then sort vendors into three tiers.</p>
<div class="tbl-wrap"><table class="tbl">
  <thead><tr><th scope="col">Tier</th><th scope="col">Typical vendor</th><th scope="col">What to check</th></tr></thead>
  <tbody>
    <tr><td><strong>Low</strong></td><td>Small or one-time purchases, paid by card</td><td>Identity, contact channel, payee name</td></tr>
    <tr><td><strong>Medium</strong></td><td>Recurring supplier, moderate spend, deposits</td><td>Everything in sections 1–5 below</td></tr>
    <tr><td><strong>High</strong></td><td>Large prepayments, overseas suppliers, anyone with access to your systems, customer data or money</td><td>The full checklist, documented, and repeated at renewal</td></tr>
  </tbody>
</table></div>

<h2>Step 2: Run the checklist</h2>

<h3 class="q">1. Identity and registration</h3>
<ul>
  <li>Get a completed <strong>Form W-9</strong> from US vendors. If you file 1099s, the IRS’s free <a href="https://www.irs.gov/tax-professionals/taxpayer-identification-number-tin-matching" rel="noopener">TIN Matching</a> service (through IRS e-Services, for eligible payers) confirms that the name and tax ID match IRS records.</li>
  <li>Look the legal name up in the <strong>secretary of state</strong> registry where the vendor is formed. Check status, formation date, trade names and recent changes. In Colorado, use the <a href="https://www.sos.state.co.us/biz/BusinessEntityCriteriaExt.do" rel="noopener">Secretary of State business database</a>.</li>
  <li>Confirm the name on the W-9, the contract and the bank account all match.</li>
</ul>
<p>Don’t expect a public list of owners. US companies are not required to report their beneficial owners to FinCEN, and state filings often name only an agent. (<a href="/blog/who-owns-an-llc/">How to find the people behind an LLC</a>.)</p>

<h3 class="q">2. Sanctions and exclusions</h3>
<ul>
  <li>Search overseas vendors, and their owners if you know them, in OFAC’s <a href="https://sanctionssearch.ofac.treas.gov/" rel="noopener">Sanctions List Search</a>.</li>
  <li>If you work on federal contracts, check the vendor against the exclusions list on <a href="https://sam.gov/" rel="noopener">SAM.gov</a>.</li>
</ul>

<h3 class="q">3. Licenses and insurance</h3>
<ul>
  <li>Verify every license the work requires, with the agency that issues it, not from a number on a quote.</li>
  <li>Ask for a certificate of insurance showing the coverage your contract requires. If you need to be named as an additional insured, ask for that too.</li>
  <li>Call the agent or insurer named on the certificate to confirm the policy is active. From my years co-owning an insurance agency: a certificate only shows coverage on the day it was printed.</li>
</ul>

<h3 class="q">4. Financial and legal history</h3>
<ul>
  <li>Search the vendor’s state UCC filings for liens. In Colorado, the Secretary of State runs a separate UCC search.</li>
  <li>Search court records in the counties where it operates for judgments, collections suits and contract disputes.</li>
  <li>Ask for two references from clients like you, and call them.</li>
</ul>

<h3 class="q">5. Contact and payment controls</h3>
<ul>
  <li>Record the vendor’s phone number <strong>from an independent source</strong>, such as its official website or state filing, when you onboard it.</li>
  <li>Make a rule: any change to bank details is confirmed by calling that recorded number, never a number in the request. The FBI’s Internet Crime Complaint Center has warned repeatedly about payment-change fraud that uses real vendors’ names.</li>
  <li>Check the vendor’s email domain. A lookalike domain, or one registered recently (search it at <a href="https://lookup.icann.org/" rel="noopener">ICANN Lookup</a>), is a reason to stop.</li>
</ul>

<h3 class="q">6. Data and system access (high tier)</h3>
<ul>
  <li>Write down exactly which data or systems the vendor will touch, and give it no more access than the job needs.</li>
  <li>Ask how it protects that data: where it’s stored, who can access it, and whether it uses multi-factor authentication. Ask for a security report such as a SOC 2 if it has one.</li>
  <li>Search the vendor’s name with “breach” and “data incident” in the news.</li>
</ul>

<h3 class="q">7. Reputation and online footprint</h3>
<ul>
  <li>Search the name with “complaint”, “lawsuit” and “scam”, and check the Better Business Bureau and your state attorney general’s consumer complaints.</li>
  <li>Open the vendor’s website in the <a href="https://web.archive.org/" rel="noopener">Wayback Machine</a>. Look for name changes, a new address, or a history much shorter than claimed. (<a href="/blog/website-history-past-date/">How to read a website’s history</a>.)</li>
  <li>Reverse-search a few portfolio or product photos to make sure the work is really theirs.</li>
</ul>

<h3 class="q">8. Contract basics</h3>
<p>Before you sign, make sure the contract covers the scope, the payment schedule, insurance requirements, data handling and how either side can end the agreement. Have your attorney review contracts for high-tier vendors.</p>

{cta("vendor-verification", "Want the checks done and documented?",
     "I run the public-record side of vendor due diligence: state filings, trade names, licenses, liens and court indexes, contact channels and online history. You get a dated written summary you can keep in the vendor file.",
     ("/services.html#businesses-vendors", "See business & vendor checks"))}

<h2>Step 3: Keep a record and check again</h2>
<p>Write down what you checked, where, and on what date, with a link or a saved copy. A short note in the vendor file (“SOS good standing, checked 15 Dec 2026; COI confirmed by phone with the agent”) protects you later and makes the next review quicker.</p>
<p>Re-check high-tier vendors at each renewal, and any vendor whose name, address, ownership or bank details change. Most of the risk shows up in those changes.</p>

<h2>Red flags that should stop the process</h2>
<ul>
  <li>The names on the W-9, the contract and the bank account don’t match</li>
  <li>The entity is dissolved or delinquent, or was formed recently despite a claimed long history</li>
  <li>A license or insurance policy can’t be confirmed with the issuer</li>
  <li>Pressure to skip checks, pay early, or pay a new or personal account</li>
  <li>The vendor won’t say who will have access to your data</li>
</ul>
"""),

dict(
    slug="is-this-company-legit",
    title="Is this company legit? How to check a business before you pay a deposit",
    seo_title="Is this company legit? Check a business before you pay | LodgeOSINT",
    description="How to check if a company is legit before you pay: who you are paying, state business filings, licenses, insurance, complaints and payment-change scams.",
    keywords=["is this company legit", "how to check if a business is legit", "business background check",
              "company background check", "verify a business", "how to verify a business"],
    date="2026-12-15",
    service="vendor-verification",
    lede="A contractor, supplier or event vendor wants a deposit before they start. Here is how I check that the business is real, in good standing, and actually the one you’ll be paying.",
    faq=[
        ("Is there a free business background check?",
         "Most of it is free. State business filings, license lookups, court indexes and complaint records are public. Paid “business background check” reports mostly repackage those records, sometimes out of date, so check the original source for anything you plan to rely on."),
        ("What if the business isn’t registered with the state?",
         "A sole proprietor working under their own legal name may not have to register, so a missing filing isn’t proof of a scam by itself. A business using a brand name, or calling itself an LLC or corporation, should appear in the state’s records. If it doesn’t, ask why before you pay."),
        ("Is this the same as a background check on a person?",
         "No. This guide is about checking a business you’re about to pay. Screening a person for a job, housing or credit is regulated separately, and LodgeOSINT doesn’t do it."),
    ],
    body=lambda: f"""
<p>“Is this company legit?” usually hides two questions. Is the business real and in good standing? And is the person asking for your money actually that business? Most deposit losses I hear about fail the second test, not the first.</p>
<p>This guide is about businesses you deal with directly: contractors, suppliers, event vendors and service providers. For an online store, start with <a href="/blog/is-this-website-legit/">the 10-minute website check</a>.</p>

<h2>1. Pin down exactly who you would be paying</h2>
<p>Put three names side by side:</p>
<ul>
  <li>the <strong>brand</strong> on the website, truck or business card,</li>
  <li>the <strong>legal name</strong> on the quote, contract or invoice,</li>
  <li>the <strong>payee</strong> on the bank details, payment link or check instructions.</li>
</ul>
<p>They don’t have to match word for word, since many businesses trade under a different name. But you should be able to explain every difference. A deposit going to a person’s own account, or to a company name that appears nowhere else, needs an answer before you pay.</p>

<h2>2. Look the business up with the secretary of state</h2>
<p>Search the legal name in the business registry of the state where the company says it is based. In Colorado, the <a href="https://www.sos.state.co.us/biz/BusinessEntityCriteriaExt.do" rel="noopener">Secretary of State business database</a> lets you search by name, trade name or ID number. For each match, read:</p>
<ul>
  <li><strong>Status:</strong> “good standing” is what you want; “delinquent”, “dissolved” or “withdrawn” is worth a question.</li>
  <li><strong>Formation date:</strong> compare it with “serving the area for 20 years.” A newer entity isn’t necessarily a problem, since businesses re-form, but the story should fit.</li>
  <li><strong>Filing history:</strong> name changes, a recent change of registered agent or address, or a dissolution followed by a new entity with a similar name.</li>
  <li><strong>Trade names:</strong> whether the brand you know is filed as a trade name of this entity.</li>
</ul>
<p>Keep the limits in mind. The registry shows what was filed, not whether the business is honest. A registered agent is often a service company, not the owner. (<a href="/blog/who-owns-this-website/">What filings can and can’t tell you about ownership</a>.)</p>

<h2>3. Check the licenses the job needs</h2>
<p>Licensing depends on the work and the place. In Colorado, for example:</p>
<ul>
  <li>electricians and plumbers are licensed by the state, and you can check them in the <a href="https://apps2.colorado.gov/dora/licensing/lookup/licenselookup.aspx" rel="noopener">DORA license lookup</a>;</li>
  <li>there is no statewide general contractor license, so contractors are licensed by cities and counties. Ask the building department where the work will happen, such as Denver or Aurora, how to check a contractor.</li>
</ul>
<p>Look up the license yourself rather than trusting a number on a quote. Check that the name on the license matches the business you’re paying and that it’s current.</p>

<h2>4. Confirm the insurance with the insurer</h2>
<p>For contractors and event vendors, ask for a certificate of insurance. I co-owned an independent insurance agency for years, and the habit I’d pass on is this: a certificate is a snapshot from the day it was printed. Call the agent or insurer named on it, using a number you find yourself, and confirm the policy is active and covers the kind of work you’re hiring for.</p>

<h2>5. Search complaints, court records and liens</h2>
<ul>
  <li><strong>Complaints:</strong> the Better Business Bureau, your state attorney general’s consumer complaints, and a web search of the business name with “complaint”, “lawsuit” and “scam”. Look for patterns, such as several people describing the same unfinished job.</li>
  <li><strong>Court records:</strong> search the courts in the county where the business operates. Some states offer free online search, and others go through approved vendors or the clerk’s office.</li>
  <li><strong>Liens:</strong> state UCC filings show whether lenders hold claims against the business’s assets. In Colorado, the Secretary of State has a separate UCC search.</li>
</ul>
<p>One lawsuit or a single bad review means little on its own. Many judgments, a string of identical complaints, or a dissolved entity that keeps taking deposits mean a lot.</p>

<h2>6. Verify the contact channel, especially for payment changes</h2>
<p>This is where most deposit fraud happens. A real company’s name is used by someone who isn’t that company, or a real vendor’s email account is hijacked and an “updated bank details” message arrives just before you pay.</p>
<ul>
  <li>Find the company’s phone number yourself, from its official website or state filing, and call it to confirm the quote and the payment details.</li>
  <li>Never confirm a bank change by replying to the email, or by calling a number that came with it.</li>
  <li>Check the email domain. A free webmail address, or a lookalike domain registered last week (search it at <a href="https://lookup.icann.org/" rel="noopener">ICANN Lookup</a>), is a reason to slow down.</li>
</ul>

{cta("vendor-verification", "Big deposit, unfamiliar vendor?",
     "I check the vendor’s state filings, trade names, licenses, public contact channels and online history, and compare them with your quote or invoice. You get a short written summary with dated sources, before you pay.",
     ("/services.html#businesses-vendors", "See business & vendor checks"))}

<h2>7. Check their online history and past work</h2>
<p>Open the company’s website in the <a href="https://web.archive.org/" rel="noopener">Wayback Machine</a> to see how long it has existed and whether the name, address or phone number changed. Run two or three portfolio photos through a reverse image search. A contractor’s “recent projects” that also appear on other companies’ sites is a clear warning sign.</p>

<h2>8. Pay in a way you can trace</h2>
<p>Keep the deposit proportionate to the job, put the payment terms in writing, and pay the business, not an individual, by a method you can dispute or trace: a credit card, or a check made out to the business’s legal name. Pressure to wire money, pay in gift cards or crypto, or pay a personal account “to save on fees” is a reason to stop.</p>

<h2>Red flags at a glance</h2>
<ul>
  <li>Payee name doesn’t match the business on the contract</li>
  <li>Entity dissolved, delinquent, or formed weeks ago despite claims of long history</li>
  <li>No license on record for work that needs one</li>
  <li>Certificate of insurance the insurer can’t confirm</li>
  <li>A last-minute email changing the bank details</li>
  <li>Portfolio photos that appear on other companies’ websites</li>
</ul>
<p>Hiring a vendor your business will rely on for months? Use the <a href="/blog/vendor-due-diligence-checklist/">vendor due diligence checklist</a>. If a check turns up something you can’t explain, or the business’s history involves name changes and transferred brands, see <a href="/services.html#businesses-vendors">businesses and vendors</a>. A dated filing history is often the fastest way to settle it.</p>
"""),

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
<p>Keep two limits in mind. A registered agent is a service address, not necessarily the owner. And some states let LLCs form without naming their members in public filings. (<a href="/blog/who-owns-an-llc/">How to find the people behind an LLC</a>.)</p>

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
    keywords=["is this website legit", "how to check if a website is legit", "is this website a scam",
              "how to tell if a website is a scam", "online store scam", "dropshipping scam", "is this seller legit"],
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
<p>Check the exact spelling. Lookalike domains swap letters (rn for m), add words (“-official”, “-outlet”) or use a different ending (.shop or .co instead of .com). If you reached the store through an ad or a text message, type the brand’s address yourself and compare. (<a href="/blog/typosquatting-lookalike-domains/">More on lookalike domains</a>.)</p>

<h2>2. Check how old the domain is</h2>
<p>Search the domain at <a href="https://lookup.icann.org/" rel="noopener">ICANN Lookup</a> and read the creation date. A store that claims decades of history on a domain registered a few months ago is a red flag. Then open the domain in the <a href="https://web.archive.org/" rel="noopener">Wayback Machine</a>: a “family business since 1985” with no archived pages before this year deserves questions.</p>

<h2>3. Find the business behind the brand</h2>
<p>A legitimate store tells you who it is: a legal business name, a physical address and a working phone number, usually in the terms, returns or contact pages. Look the business up in the secretary of state database for the state it names. Check that it exists, is in good standing, and was formed before the store claims it was.</p>
<p>No legal name anywhere on a site that takes payments is a warning sign in its own right.</p>
<p>Paying a contractor or supplier rather than a web store? <a href="/blog/is-this-company-legit/">How to check a business before you pay a deposit</a> goes further.</p>

<h2>4. Reverse-search the product photos</h2>
<p>Fake stores rarely photograph their own products. Run two or three product images through <a href="https://lens.google/" rel="noopener">Google Lens</a>, <a href="https://tineye.com/" rel="noopener">TinEye</a> or Bing Visual Search. If the same photos appear on a well-known brand’s site, or on dozens of storefronts with different names, you are probably looking at stolen photos or a dropshipping operation. (<a href="/blog/who-owns-this-website/">How to tell whether those storefronts share an operator</a>, and <a href="/blog/is-this-photo-edited-or-ai/">how to tell whether a photo is edited or AI-generated</a>.)</p>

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
              "how old is a website", "when was a website created"],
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
  <li><strong>Keep the originals unedited.</strong> Crop or annotate copies, never the original files. A list of SHA-256 file hashes shows later that nothing changed. (<a href="/blog/are-screenshots-enough-evidence/">More on capturing evidence others can verify.</a>)</li>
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

# Further reading per post (2026-12-17): the matching free guides and tool lists on OSINTCompass
# (William's free tools site), William's own SEO tools on williamlodge.com, and the automated domain
# report where a post is about checking a website. Every URL was checked to return 200 on 2026-12-17.
OC = "https://osintcompass.com"
WL = "https://williamlodge.com"
DOMAIN_REPORT = ("/domain-report.html", "Domain record report: seven public sources on any website, dated, $5", "LodgeOSINT")
G = {
    "guides": (f"{OC}/guides/", "All free OSINT guides"),
    "footprint": (f"{OC}/guides/how-to-check-your-digital-footprint/", "How to check your own digital footprint: a self-audit"),
    "optout": (f"{OC}/guides/how-to-remove-yourself-from-people-search-sites/", "How to remove yourself from people-search sites"),
    "username": (f"{OC}/guides/username-search-osint/", "Username search: finding accounts across sites"),
    "archive": (f"{OC}/guides/archive-web-page-as-evidence/", "How to archive a web page as evidence"),
    "archives-tools": (f"{OC}/category/web-search-archives/", "Web search and archive tools"),
    "image": (f"{OC}/guides/verify-image-authenticity/", "How to check if an image is fake or edited"),
    "image-tools": (f"{OC}/category/image-media/", "Image and media verification tools"),
    "public-info": (f"{OC}/guides/what-is-public-information/", "What counts as public information"),
    "court": (f"{OC}/guides/how-to-find-county-court-records/", "How to find county court records"),
    "bg-how": (f"{OC}/guides/how-background-checks-work/", "How a background check works"),
    "fcra": (f"{OC}/guides/people-search-vs-fcra-background-check/", "People search vs. FCRA background checks"),
    "email": (f"{OC}/guides/investigate-suspicious-email/", "How to investigate a suspicious email address"),
    "dns-tools": (f"{OC}/category/domain-dns-ip/", "Domain, DNS and IP lookup tools"),
    "subdomains": (f"{OC}/guides/find-subdomains-passively/", "How to find a domain’s subdomains passively"),
    "ip-rep": (f"{OC}/guides/check-ip-reputation/", "How to check if an IP address is malicious"),
    "recon-tools": (f"{OC}/category/web-recon-crawling/", "Web recon and crawling tools"),
    "seo-health": (f"{WL}/tools/seo-health/", "Free 14-point technical SEO health check"),
    "site-audit": (f"{WL}/tools/site-audit/", "Site audit: SEO and AI-crawler checks"),
}
FURTHER = {
    "what-is-osint": ["guides", "public-info"],
    "osint-researcher-vs-private-investigator": ["bg-how", "fcra"],
    "backlink-audit-seo-agency": ["seo-health", "site-audit", "recon-tools"],
    "digital-footprint-check": ["footprint", "optout", "username"],
    "are-screenshots-enough-evidence": ["archive", "archives-tools"],
    "case-timeline-template": ["archive", "public-info"],
    "find-original-source-of-image": ["image", "image-tools"],
    "is-this-photo-edited-or-ai": ["image-tools", "image"],
    "colorado-open-records-request-cora": ["court", "public-info"],
    "typosquatting-lookalike-domains": ["DOMAIN", "subdomains", "dns-tools"],
    "who-owns-an-llc": ["public-info", "court"],
    "vendor-due-diligence-checklist": ["DOMAIN", "email", "dns-tools"],
    "is-this-company-legit": ["DOMAIN", "email"],
    "who-owns-this-website": ["DOMAIN", "dns-tools", "subdomains"],
    "is-this-website-legit": ["DOMAIN", "dns-tools", "ip-rep"],
    "website-history-past-date": ["archive", "archives-tools"],
}


def further_reading(slug):
    items = []
    for key in FURTHER.get(slug, []):
        if key == "DOMAIN":
            if not FEATURES:
                continue
            href, text, src = DOMAIN_REPORT
            items.append(f'<li><a href="{href}">{escape(text)}</a> <span class="meta">· {src}</span></li>')
        else:
            href, text = G[key]
            src = "williamlodge.com" if href.startswith(WL) else "OSINTCompass, free tools"
            items.append(f'<li><a href="{href}" rel="noopener">{escape(text)}</a> <span class="meta">· {src}</span></li>')
    if not items:
        return ""
    return f"""<section class="post-related" aria-labelledby="fr-h">
      <h2 id="fr-h">Free tools and further reading</h2>
      <ul>{"".join(items)}</ul>
    </section>
    """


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
         "image": f"{SITE}/brand/social.png", "keywords": ", ".join(p["keywords"])},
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
    {osint_def() if p['slug'] != 'what-is-osint' else osint_def(link=False)}
    <p class="byline meta">By <a href="/about.html" rel="author">William Lodge</a> · <time datetime="{p['date']}">{_fmt(p['date'])}</time></p>
  </header>
  <div class="post-body prose">
{p['body']()}
    <section class="post-faq" aria-labelledby="faq-h">
      <h2 id="faq-h">Questions people ask</h2>
      {faq_html}
    </section>
    <section class="post-author" aria-label="About the author">
      <p><strong>William Lodge</strong> runs LodgeOSINT, an open-source research practice in Denver operated by William Lodge LLC. He documents websites, businesses, images and public records with dated sources, and publishes free guides at <a href="https://osintcompass.com/">OSINTCompass</a>. <a href="/about.html">More about William</a> · <a href="https://williamlodge.com/" rel="me">williamlodge.com</a> · <a href="https://www.linkedin.com/in/williamlodge12" rel="me noopener">LinkedIn</a></p>
    </section>
    {further_reading(p['slug'])}<section class="post-related" aria-labelledby="rel-h">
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
    crumb_html, crumb_ld = crumbs([("Home", "/"), ("Blog", "/blog/")], show_current=True, style="margin-bottom:22px")
    ld += crumb_ld
    body = f"""<div class="wrap" style="padding-bottom:clamp(56px,8vw,100px)">
<header class="hero" style="grid-template-columns:1fr;padding-bottom:20px">
  <div>{crumb_html}<div class="eyebrow">Blog</div>
  <h1 style="font-size:clamp(2.5rem,5.6vw,5rem)">Check it <span class="u">yourself</span> first.</h1>
  <p class="lede">Practical guides to checking websites, businesses, images and public records, written from the way I work on client projects. When a question needs more than a guide, <a href="/request.html">ask me to research it</a>.</p>
  {osint_def()}</div>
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
