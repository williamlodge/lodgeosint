# LodgeOSINT: technical SEO audit, keyword research and blog plan

Prepared 2026-12-15 for William Lodge.

## Data sources

- **Google Ads search volume** (DataForSEO, US, English, 12-month average) for 240 hand-picked keywords tied to LodgeOSINT's services, plus a 700-keyword ideas pull from 30 seeds.
- **Keyword difficulty** (DataForSEO Labs, 0–100) for 60 blog-target keywords.
- **Google Search Console**, 90 days to 2026-12-14:
  - lodgeosint.com had **17 impressions and 4 clicks**, all on the homepage, average position 3.6. These were brand searches, so it has no topical search presence yet.
  - osintcompass.com had **1,695 queries**. These show real demand next to LodgeOSINT's services: photo authenticity (e.g. "photo authenticity checker", "check if photo is edited"), archiving web pages, digital-footprint checks, "osint background check".

Volumes are monthly US searches. KD = keyword difficulty, where under 20 is easy and over 60 is hard for a new site. CPC = what advertisers pay per click, which shows commercial value.

---

## 1. Technical SEO audit (live site, 2026-12-15)

Lighthouse scored every page checked at **100 for SEO**. Accessibility scored 98–100 and Best Practices 100. Performance was **71 on the homepage** and 97–98 on About and Services. The homepage's blocking time (1.2 s) comes mostly from gtag.js and the Umami script. One Lighthouse run on a busy VPS is noisy, so re-test from PageSpeed Insights.

| Area | Finding | Status |
|---|---|---|
| Redirects | http, www and http://www all 301 to https://lodgeosint.com/ in one hop | OK |
| Canonicals | Every page has a self-referencing canonical; /index.html → canonical / | OK |
| robots.txt / sitemap | Present, valid, sitemap listed in robots.txt | OK, sitemap now includes the blog |
| Indexing controls | status.html and the 11 simulated exhibit pages are noindex | OK, intentional |
| H1s | Exactly one H1 per indexable page | OK |
| Social share image | **No og:image on any page** (blank LinkedIn/X previews); twitter:card was "summary" | **Fixed**: 1200×630 /assets/og-lodgeosint.png on every page, summary_large_image, twitter:site @williamlodgex |
| Favicon | Only an inline data-URI SVG. Google needs a crawlable favicon file, and /favicon.ico returned 404 | **Fixed**: /favicon.ico, /favicon.svg, /apple-touch-icon.png |
| Meta descriptions | 7 pages over 160 characters (home 173, services 188, about 167, samples 169, two-websites 166, username-report 161, sample 162) | **Fixed** on generated pages; sample.html (162) and username-report.html (161) left as is |
| Structured data | Missing on method, privacy, request and samples. Person had no sameAs and Organization had no logo | **Improved**: Person has sameAs (LinkedIn, X, GitHub, williamlodge.com, OSINTCompass), jobTitle and knowsAbout. Organization has a logo. About is a ProfilePage. Blog posts have BlogPosting, BreadcrumbList and FAQPage |
| About heading order | Lighthouse flagged h1 → h3 | **Fixed**: the new Career section adds an h2 |
| llms.txt | 404 | **Added** /llms.txt (services, method, About with LinkedIn, guides) |
| 404 page | The server's default LiteSpeed page (unbranded, no links) | **404.html built**. It still has to be wired in the vhost (see "Still to do") |
| Security headers | Only HSTS is sent | Still to do (server config) |
| Content | **No blog or guide content**, so nothing can rank for problem searches | **Started**: /blog/ plus 3 guides |

### Still to do (server or account access needed)

1. **Wire the custom 404 page.** Add `errorPage 404 { url /404.html }` to the `|*if !SUB|` block of `/usr/local/directadmin/data/users/admin/domains/lodgeosint.com.cust_openlitespeed`, run `./build rewrite_confs`, then `systemctl restart lsws`. Don't use `lswsctrl`, because it silently does nothing when its pid file is stale. The same block could also add `X-Content-Type-Options: nosniff` and `Referrer-Policy: strict-origin-when-cross-origin`. The file also has a duplicated `|*if !SUB|` context block that should be cleaned up.
2. **Search Console.** Submit https://lodgeosint.com/sitemap.xml and request indexing for /blog/ and the three posts. The VPS token is read-only, so you'll need to do this yourself.
3. **LinkedIn.** Post each guide on LinkedIn. Run each URL through linkedin.com/post-inspector first so the new preview image shows.
4. **Homepage speed (optional).** Load gtag.js after the first user interaction, or rely on Umami alone, to cut about 0.5 s of main-thread work.

---

## 2. Keyword research

### What the numbers say

- **Almost nobody searches for "OSINT services" by name.** "osint services" gets 50 searches a month, "osint investigation services" and "hire osint investigator" show no measurable volume, and "osint investigator" gets 480. People don't search for the service. They search for the **problem**: "is this website legit" (33,100), "who owns this website" (2,900), "is this company legit" (14,800). The blog is how LodgeOSINT meets them.
- **The best opportunities have real volume, low difficulty and a matching paid service:**
  - "is this company legit": 14,800, KD 0
  - "who owns an llc": 1,600, KD 0
  - "how old is a website": 590, KD 9
  - "see old version of website" / "check website history": 390 each, KD 12
  - "typosquatting": 4,400, KD 17
  - "vendor due diligence": 260, KD 4, **$39.59 CPC**
  - "case timeline": 720, KD 12
  - "digital footprint check": 2,400, KD 19
- **High commercial value with low volume** (worth one strong page each): brand impersonation ($36 CPC), lookalike domain ($36), vendor verification ($30), vendor risk assessment ($38), company background check (4,400, $70 CPC).

### Keyword clusters (volume / KD / CPC)

**A. Hire an investigator (money terms)**

| Keyword | Vol | KD | CPC |
|---|---|---|---|
| digital investigator | 1,000 | 9 | $13.61 |
| osint investigator | 480 | 17 | $8.16 |
| private investigator online | 480 | 0 | $10.11 |
| osint investigation | 480 | 17 | $8.16 |
| social media investigator | 320 | 0 | $18.29 |
| litigation support services | 320 | 0 | $13.61 |
| private investigator denver | 260 | – | $7.72 (high competition) |
| online investigator / internet investigator | 110 each | – | $7.56 / $3.42 |
| due diligence investigation | 90 | 0 | $12.15 |
| scam investigator | 90 | 84 | $19.66 |
| osint services | 50 | – | $5.02 |

⚠️ **Check before targeting "private investigator" terms:** Colorado's licensing rules for private investigators. LodgeOSINT presents itself as research, not a licensed PI firm. Until that's confirmed, use "OSINT researcher" or "online investigator" wording.

**B. Website ownership and history**

| Keyword | Vol | KD | CPC |
|---|---|---|---|
| who owns this website / who owns a website | 2,900 | 100 | $4.26 |
| domain owner lookup | 3,600 | – | $4.66 |
| website history / web page history | 2,400 | – | $42.85 |
| how to use wayback machine | 2,400 | 47 | – |
| website age checker | 1,600 | 19 | $8.32 |
| find website owner / website owner lookup | 1,000 | 68 / 100 | $3.86 |
| how to find out who owns a website | 880 | 86 | $4.28 |
| whois history / domain history | 720 | 36 | $12.13 |
| how old is a website | 590 | 9 | $7.03 |
| when was a website created | 590 | 22 | $5.05 |
| website timeline | 590 | – | $7.17 |
| see old version of website | 390 | 12 | $78.94 |
| check website history | 390 | 12 | $4.16 |
| website history lookup | 320 | 66 | – |
| domain ownership history | 170 | 48 | $8.32 |
| who runs this website | 140 | 100 | $4.81 |
| are screenshots admissible in court | 70 | 0 | – |
| chain of custody digital evidence | 70 | 0 | – |

**C. Is it legit? (stores, sellers, companies)**

| Keyword | Vol | KD | CPC |
|---|---|---|---|
| is this website legit | 33,100 | 31 | $1.09 |
| is this company legit | 14,800 | 0 | $3.88 |
| scam website checker | 9,900 | – | $1.13 |
| website legit checker | 6,600 | – | $1.10 |
| how to check if a website is legit | 4,400 | 39 | $1.14 |
| is this website a scam | 4,400 | – | $0.85 |
| company background check | 4,400 | – | $69.92 |
| verify a business | 1,300 | 63 | $14.91 |
| how to check if a business is legit | 880 | 24 | $3.66 |
| business background check | 590 | 19 | $52.66 |
| how to tell if a website is a scam | 590 | – | $0.89 |
| online store scam | 390 | – | $2.04 |
| dropshipping scam | 320 | – | $9.61 |
| is this seller legit | 210 | – | – |

**D. Businesses, vendors and LLCs**

| Keyword | Vol | KD | CPC |
|---|---|---|---|
| who owns an llc | 1,600 | 0 | $4.89 |
| llc owner lookup | 1,000 | 71 | $6.14 |
| vendor due diligence | 260 | 4 | $39.59 |
| vendor risk assessment | 260 | 15 | $38.27 |
| find owner of llc | 260 | – | $4.04 |
| how to find out who owns a company | 210 | 40 | $4.41 |
| vendor verification | 90 | – | $30.17 |
| third party due diligence | 90 | – | $9.56 |

**E. Images and photos**

| Keyword | Vol | KD | CPC |
|---|---|---|---|
| is this photo real | 3,600 | 63 | $3.69 |
| how to tell if an image is ai generated | 1,600 | 55 | $5.48 |
| ai generated image detector | 1,600 | – | $0.67 |
| how to tell if a picture is photoshopped | 480 | 13 | $2.36 |
| image verification | 320 | – | $4.32 |
| find original image source | 210 | 61 | $1.20 |
| how to find the original source of an image | 170 | – | – |
| find where a photo was taken | 140 | – | $4.33 |

OSINTCompass already gets impressions at positions 55–90 for "photo authenticity checker", "check if photo is edited", "detect edited image" and "how to tell if a photo has been edited". A LodgeOSINT guide plus cross-links can capture these.

**F. Brand impersonation**

| Keyword | Vol | KD | CPC |
|---|---|---|---|
| typosquatting | 4,400 | 17 | $21.40 |
| cybersquatting | 1,600 | 17 | $13.57 |
| impersonation scam | 320 | 15 | – |
| report fake website | 320 | 100 | $3.73 |
| brand impersonation | 110 | 0 | $36.26 |
| lookalike domain | 70 | – | $35.76 |

**G. Public records (Colorado angle)**

| Keyword | Vol | KD | CPC |
|---|---|---|---|
| foia request | 40,500 | – | $5.69 |
| open records request | 2,400 | 21 | $8.84 |
| how to file a foia request | 880 | 31 | $2.37 |
| cora request colorado | 210 | 46 | – |
| how to get police body camera footage | 90 | – | – |
| colorado open records request | 50 | – | $7.25 |
| public records request template | 50 | – | $8.91 |

**H. Chronologies and files for counsel**

| Keyword | Vol | KD | CPC |
|---|---|---|---|
| case timeline | 720 | 12 | – |
| exhibit list template | 170 | 0 | $5.68 |
| how to win small claims court | 140 | – | – |
| evidence binder | 40 | – | $3.50 |
| chronology of events template | 20 | – | – |

**I. Digital footprint and SEO vendor checks**

| Keyword | Vol | KD | CPC |
|---|---|---|---|
| digital footprint check | 2,400 | 19 | $3.88 |
| remove personal information from internet | 1,300 | – | $15.98 |
| how to check your digital footprint | 210 | 6 | $4.30 |
| who is linking to my website | 210 | – | – |
| backlink audit | 140 | – | $21.61 |
| spam backlinks | 110 | – | $9.59 |
| toxic backlinks | 90 | – | $16.77 |

---

## 3. Blog plan

Every post follows the same pattern:

- answer the search fully, for free;
- show the method (documented / supported inference / unresolved);
- say what DIY can't settle;
- end at the matching service, with `request.html?service=<id>` preselected.

Every post links to a sample report and to one or two sibling guides.

### Published 2026-12-15

| # | Post | Primary keywords | Service CTA |
|---|---|---|---|
| 1 | [How to find out who owns a website, even when WHOIS is private](https://lodgeosint.com/blog/who-owns-this-website/) | who owns this website (2,900), how to find out who owns a website (880), whois history (720), domain ownership history (170) | two-websites + attribution sample |
| 2 | [Is this website legit? A 10-minute check before you pay](https://lodgeosint.com/blog/is-this-website-legit/) | is this website legit (33,100), is this company legit (14,800), how to check if a website is legit (4,400), dropshipping scam (320) | vendor-verification |
| 3 | [How to see what a website said on a past date, and prove it](https://lodgeosint.com/blog/website-history-past-date/) | see old version of website (390, KD 12), check website history (390, KD 12), how old is a website (590, KD 9), how to use wayback machine (2,400) | website-history + website-history sample |

### Next 12, in priority order (easiest money first)

| # | Working title | Primary keywords | Service | Why this order |
|---|---|---|---|---|
| 4 | ✅ **Published 2026-12-15:** [Is this company legit? How to check a business before you pay a deposit](https://lodgeosint.com/blog/is-this-company-legit/) | is this company legit (14,800, **KD 0**), how to check if a business is legit (880), business background check (590, $52 CPC) | vendor-verification | Huge volume at KD 0, and close to the deposit-check service |
| 5 | ✅ **Published 2026-12-15:** [Vendor due diligence checklist for small businesses](https://lodgeosint.com/blog/vendor-due-diligence-checklist/) | vendor due diligence (260, KD 4, **$39.59**), vendor risk assessment (260, KD 15), vendor verification (90, $30) | vendor-verification, contact-verification | Highest commercial value per visitor |
| 6 | ✅ **Published 2026-12-15:** [Who owns an LLC? How to find the people behind a company](https://lodgeosint.com/blog/who-owns-an-llc/) | who owns an llc (1,600, **KD 0**), find owner of llc (260), how to find out who owns a company (210) | company-history | KD 0 with steady volume; reuses William's Colorado SOS know-how |
| 7 | ✅ **Published 2026-12-15:** [Typosquatting and lookalike domains: how to find sites copying your brand](https://lodgeosint.com/blog/typosquatting-lookalike-domains/) | typosquatting (4,400, KD 17), cybersquatting (1,600), brand impersonation ($36), impersonation scam (320) | brand-impersonation | Business owners with budgets; CPC shows buyers |
| 8 | ✅ **Published 2026-12-15:** [How to file a Colorado open records (CORA) request, with a template](https://lodgeosint.com/blog/colorado-open-records-request-cora/) | cora request colorado (210), open records request (2,400, KD 21), colorado open records request, public records request template | records-request | William has filed one himself (first-hand experience); local authority |
| 9 | ✅ **Published 2026-12-15:** [How to tell if a photo is edited or AI-generated](https://lodgeosint.com/blog/is-this-photo-edited-or-ai/) | how to tell if a picture is photoshopped (480, KD 13), how to tell if an image is ai generated (1,600), image verification (320) | image-provenance, screenshot-check | OSINTCompass already shows demand; cross-link both sites |
| 10 | ✅ **Published 2026-12-15:** [How to find where a photo came from, and who used it first](https://lodgeosint.com/blog/find-original-source-of-image/) | find original image source (210), how to find the original source of an image (170), find where a photo was taken (140) | image-provenance | Pairs with #9 |
| 11 | ✅ **Published 2026-12-15:** [How to make a case timeline your lawyer can use (free template)](https://lodgeosint.com/blog/case-timeline-template/) | case timeline (720, KD 12), exhibit list template (170, KD 0), chronology of events template | claim-chronology + sample chronology | A free template earns links; matches William's own filings |
| 12 | ✅ **Published 2026-12-15:** [Are screenshots enough? How to capture web evidence others can verify](https://lodgeosint.com/blog/are-screenshots-enough-evidence/) | are screenshots admissible in court (70, KD 0), chain of custody digital evidence (70, KD 0), web page capture (390) | capture-today, screenshot-check | Low volume but high intent: people already in a dispute |
| 13 | ✅ **Published 2026-12-15:** [How to check your digital footprint, and what you can remove](https://lodgeosint.com/blog/digital-footprint-check/) | digital footprint check (2,400, KD 19), how to check your digital footprint (210, KD 6) | footprint-review, directory-removal, $9 report when it reopens | Feeds the $9 product when it relaunches |
| 14 | ✅ **Published 2026-12-15:** [Did my SEO agency actually build the backlinks? How to check](https://lodgeosint.com/blog/backlink-audit-seo-agency/) | backlink audit (140, $21.61), who is linking to my website (210), spam/toxic backlinks | backlink-review | Niche, but buyers are businesses that already paid a vendor |
| 15 | ✅ **Published 2026-12-15:** [OSINT researcher or private investigator: which do you need?](https://lodgeosint.com/blog/osint-researcher-vs-private-investigator/) (William is not a licensed PI; the post says so and never calls him an investigator) | osint investigator (480, KD 17), digital investigator (1,000, KD 9), private investigator online (480, KD 0), social media investigator (320, KD 0) | all services | The one "hire" keyword cluster with volume. **Confirm the Colorado PI licensing question first** |

### Supporting moves

- **Cadence:** publishing 2 posts a month all 15 planned posts are published; next step is measuring them in Search Console and planning a second batch. Refresh each post's date only when its content changes.
- **Cross-linking with OSINTCompass:** add a "Want it documented?" box to the matching OSINTCompass guides (archive-web-page-as-evidence, verify-image-authenticity, is-this-website-legit) that links to the new LodgeOSINT posts, and have each post link back to the related free OSINTCompass tool page.
- **LinkedIn:** post each guide with a short first-person note. The new share image now appears in the preview.
- **Measure:** use GSC impressions per post at 30 and 60 days. Posts at positions 8–20 get a content refresh before new posts are written.
