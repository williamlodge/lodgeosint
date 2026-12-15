"""Service directory (brief v2, 2026-12-15): six categories of example questions.

Row ids are stable: they appear in URLs (?service=, #anchors), the API (generated
backend/app/service_catalog.py) and OSINTCompass referral links. Never rename one; add new ones.
OSINTCompass links to: website-history, image-provenance, storefront-connections."""

CATEGORIES = [
    dict(id="websites-domains", name="Websites, domains and disputed content", short="Websites & domains", rows=[
        dict(id="two-websites", name="Connections between two websites",
             ask="Two websites point to each other. What connects them, and who appears to run them?",
             deliver="Redirect observations, dated public contacts, registration history where available and a separate finding for each proposed connection.",
             sample="/samples/two-websites.html"),
        dict(id="website-history", name="What a page said on a past date",
             ask="What did the warranty, cancellation policy or sales page say when I bought the product?",
             deliver="Archived versions, a wording comparison and a date range for the change."),
        dict(id="removed-page", name="Documenting a page that disappeared",
             ask="A page about me disappeared. What can still be documented?",
             deliver="Archive and republication search, recoverable copies, source dates and coverage gaps."),
        dict(id="first-appearance", name="First appearance of a statement",
             ask="When did this statement first appear, and which outlets repeated it?",
             deliver="Earliest located publication, subsequent copies and a distinction between original reporting and syndication."),
        dict(id="capture-today", name="Capturing a website before it changes",
             ask="This website may change tomorrow. Can you capture what is there today?",
             deliver="Timestamped captures, URLs, collection notes and a file index another reviewer can follow."),
    ]),
    dict(id="businesses-vendors", name="Businesses, vendors and suspicious offers", short="Businesses & vendors", rows=[
        dict(id="vendor-verification", name="Checking a vendor before a deposit",
             ask="Before I pay a deposit, can you check the vendor’s public business details?",
             deliver="Entity filings, trade names and a comparison with the quote or invoice."),
        dict(id="company-history", name="Name changes, dissolution or brand transfer",
             ask="Did this company change names, dissolve or transfer the brand?",
             deliver="A dated filing history and explicit gaps in the ownership record."),
        dict(id="contact-verification", name="Is this the supplier’s real contact?",
             ask="Is the person emailing me using the supplier’s published contact channel?",
             deliver="Comparison with independently published business contacts and a route for direct confirmation."),
        dict(id="storefront-connections", name="Connections between two stores",
             ask="Two stores have identical product photos and policies. Is that evidence of a connection?",
             deliver="Side-by-side material, independently corroborated links and plausible explanations for overlap."),
        dict(id="offer-verification", name="Verifying a sponsorship or job offer",
             ask="A sponsorship or job offer uses a real company’s name. Can I verify the offer?",
             deliver="Public listing and domain checks, discrepancies and a verified company contact route where available."),
    ]),
    dict(id="images-identity", name="Images, brands and online identity", short="Images & identity", rows=[
        dict(id="image-provenance", name="Where a photo has appeared",
             ask="Where else has this listing photo appeared?",
             deliver="Dated matches, side-by-side crops and the earliest public appearance located."),
        dict(id="brand-impersonation", name="Who is using my logo, text or photos",
             ask="Who is using my business logo, product description or photographs?",
             deliver="Indexed examples with URLs and captures for the rights holder or counsel."),
        dict(id="impersonating-account", name="An account pretending to be me",
             ask="An account claims to represent me or my organization. What can I document for the platform?",
             deliver="Profile capture, comparison with authorized channels and the relevant platform reporting route."),
        dict(id="screenshot-check", name="Does a screenshot match the real page",
             ask="Does this screenshot match a page that was publicly available at the time?",
             deliver="Comparison with available archived material, visible discrepancies and limits on authentication."),
        dict(id="footprint-review", name="Where my own handle or brand appears",
             ask="Where is my own handle or brand visible online?",
             deliver="The existing $5 automated footprint report, or a scoped manual review explaining ambiguous matches.",
             extra=("/order.html", "Buy report · $5")),
        dict(id="directory-removal", name="Removing my details from directories",
             ask="My personal details are appearing in directories. How do I request removal?",
             deliver="A private inventory of located listings, official opt-out links and a tracking sheet for you."),
    ]),
    dict(id="seo-marketing", name="SEO, marketing and digital assets", short="SEO & marketing", rows=[
        dict(id="backlink-review", name="Did the SEO vendor deliver the links",
             ask="Did my SEO vendor deliver the backlinks on this invoice?",
             deliver="Checked placements, destination URLs, observation dates and missing or changed links."),
        dict(id="site-migration", name="What changed in a site rebuild",
             ask="The agency rebuilt my site. Which pages or redirects changed?",
             deliver="A before-and-after URL map, documented changes and examples of broken destinations."),
        dict(id="domain-redirect", name="A domain sending visitors to the wrong place",
             ask="My domain stopped sending visitors to the right site. What does the public record show?",
             deliver="Dated DNS and redirect observations plus questions for the host or registrar."),
        dict(id="listing-audit", name="Old business details still listed",
             ask="Which business listings still show our old name, phone number or location?",
             deliver="A public listing audit, prioritized corrections and each provider’s update route."),
        dict(id="placement-check", name="Did a partner publish the placements",
             ask="Did a partner publish the campaign placements it reported?",
             deliver="A public placement inventory compared with the supplied campaign list, with unavailable items marked."),
    ]),
    dict(id="insurance-records", name="Insurance files, consumer disputes and public records", short="Insurance & records", rows=[
        dict(id="claim-chronology", name="Organizing claim correspondence",
             ask="My adjuster has months of correspondence. Can you organize what was sent and when?",
             deliver="A claim chronology, a correspondence index and a list of missing acknowledgments.",
             sample="/samples/chronology.html"),
        dict(id="inventory-reconcile", name="Reconciling a property inventory",
             ask="I have receipts, photographs and several versions of a property inventory. Can you reconcile them?",
             deliver="An item-to-document cross-reference, duplicates and gaps for you to review."),
        dict(id="billing-sequence", name="Reconstructing a billing sequence",
             ask="My storage bill shows a refund, reversal and later notice. Can you reconstruct the sequence?",
             deliver="A transaction and notice timeline keyed to the records you supply, with disputed entries identified."),
        dict(id="records-request", name="Finding and requesting a public record",
             ask="Which public office holds the record I need, and how do I request a copy?",
             deliver="Custodian research, the official request channel, a record description and a request tracker."),
        dict(id="records-response", name="Sorting a large records response",
             ask="I received a large records response. Which files answer my original question?",
             deliver="A searchable inventory, relevant excerpts, a duplicate list and unanswered questions."),
        dict(id="account-export", name="Getting records from my own account",
             ask="My account portal has statements or activity history I need. How do I retrieve them?",
             deliver="A walkthrough of the provider’s official export or support process. You sign in and obtain your own records."),
    ]),
    dict(id="counsel-support", name="Research support for counsel, journalists and people organizing their own matters", short="Counsel & journalists", rows=[
        dict(id="attorney-chronology", name="A chronology my attorney can read",
             ask="My attorney needs to understand what happened without reading my entire inbox.",
             deliver="A source-linked chronology that separates event dates, message dates and recollections.",
             sample="/samples/chronology.html"),
        dict(id="reproducible-finding", name="A finding another reviewer can reproduce",
             ask="Can another reviewer reproduce the key finding?",
             deliver="A research memo, exhibit IDs, source URLs, capture times and collection notes."),
        dict(id="statement-comparison", name="Checking two statements that disagree",
             ask="Two public statements disagree. Which parts can be checked independently?",
             deliver="A claim-by-claim comparison, corroborating and conflicting records, and open questions."),
        dict(id="missing-records", name="What records could settle the open question",
             ask="We can document a public connection. What would help establish who authorized or paid for the work?",
             deliver="A missing-record list connecting each unresolved question to a possible record, likely custodian and date range."),
        dict(id="counsel-records-review", name="Updating findings with records counsel obtained",
             ask="Counsel obtained a set of records. What changes in the original assessment?",
             deliver="An indexed review of materials counsel authorizes, revised findings and a dated change log."),
        dict(id="feasibility", name="Is this even researchable?",
             ask="I only have an old link, a partial name and a screenshot. Is this researchable?",
             deliver="A feasibility check, available sources and a proposed scope before billing."),
    ]),
]

# Service ids used by the three-question menu (staging, 2026-12-15). Not listed on the public services page yet.
EXTRA_SERVICES = {
    "domain-review": "Websites & domains: Review of an automated domain report",
    "personal-footprint": "Images & identity: Personal footprint audit (requester or documented consent)",
}

OTHER = dict(id="other", name="Something else", ask="", deliver="")

# ids published before 2026-12-15 v2 -> current row (old links keep working)
LEGACY = {"records-timeline": "records-request", "legal-media-support": "reproducible-finding"}

# Starting price shown beside each service (brief, 2026-12-15). William confirms one fixed fee per
# engagement before billing; these only say where a typical job starts. Edit freely.
TIERS = {
    "check": ("Focused Research Check", "From $95"),
    "assess": ("Documented Assessment", "From $295"),
    "free": ("Feasibility reply", "Free"),
}
ROW_TIER = {
    "two-websites": "assess", "website-history": "check", "removed-page": "check", "first-appearance": "assess",
    "capture-today": "check",
    "vendor-verification": "check", "company-history": "check", "contact-verification": "check",
    "storefront-connections": "assess", "offer-verification": "check",
    "image-provenance": "check", "brand-impersonation": "assess", "impersonating-account": "check",
    "screenshot-check": "check", "footprint-review": "check", "directory-removal": "check",
    "backlink-review": "check", "site-migration": "assess", "domain-redirect": "check", "listing-audit": "check",
    "placement-check": "assess",
    "claim-chronology": "assess", "inventory-reconcile": "assess", "billing-sequence": "assess",
    "records-request": "check", "records-response": "assess", "account-export": "check",
    "attorney-chronology": "assess", "reproducible-finding": "assess", "statement-comparison": "assess",
    "missing-records": "assess", "counsel-records-review": "assess", "feasibility": "free",
}
for _c in CATEGORIES:
    for _r in _c["rows"]:
        _r["tier"] = ROW_TIER[_r["id"]]          # KeyError = a new row needs a tier
ROWS = [r | {"cat": c["id"], "cat_name": c["name"]} for c in CATEGORIES for r in c["rows"]]
BY_ID = {r["id"]: r for r in ROWS}
