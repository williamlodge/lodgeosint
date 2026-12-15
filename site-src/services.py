"""Service catalog. ids are stable: they appear in URLs (?service=, #anchors), the API
(backend/app/inquiries.py SERVICES) and OSINTCompass referral links. Never rename one."""

SERVICES = [
    dict(
        id="website-history", name="Website history and evidence", short="Website history",
        ask="Did the warranty page say something different when I bought this?",
        examine=[
            "Public web archives (Internet Archive, archive.today and others) for the pages in question",
            "Search-engine caches, sitemaps, feeds and other dated copies a site leaves behind",
            "Your own screenshots, receipts or saved emails, if you choose to share them later",
        ],
        receive="A dated before-and-after comparison with the exact wording that changed, archive links, "
                "capture dates with time zones, and a plain list of the gaps where no copy exists.",
        limits="Archives show what a page said on the dates they captured it. They rarely show the exact "
               "minute a page changed or who changed it, and I'll say so when that's the case.",
        sample="/samples/website-history.html",
    ),
    dict(
        id="storefront-connections", name="Domain and storefront connections", short="Storefront connections",
        ask="Do these two shops show evidence of a common operator?",
        examine=[
            "Domain registration history, name servers, certificates and site code",
            "Shared contact details, return addresses, payment and analytics identifiers",
            "Business filings and marketplace seller pages that name an operator",
        ],
        receive="A table of every public link I find between the sites, how strong each one is, which are "
                "corroborated by a second source, and the innocent explanations that fit the same facts.",
        sample="/samples/two-websites.html",
        limits="Shared hosting, a shared theme or the same app vendor proves very little on its own. "
               "I separate weak overlaps from links that actually point to the same operator.",
    ),
    dict(
        id="image-provenance", name="Image and listing provenance", short="Image provenance",
        ask="Where else has this listing photo appeared, and which appearance can you date earliest?",
        examine=[
            "Reverse image search across several engines, including cropped and mirrored versions",
            "Marketplaces, stock libraries, social posts and archived copies of the pages that used it",
            "Any metadata that survives, read with caution",
        ],
        receive="Side-by-side matches with dated source links and a note on which copy is the earliest I could locate.",
        limits="The earliest copy I can find is not necessarily the original. The creator may never have posted "
               "it publicly, so I report \"earliest located\", never \"original\", unless the evidence supports more.",
    ),
    dict(
        id="vendor-verification", name="Vendor and business verification", short="Vendor verification",
        ask="Does the company asking for a deposit have a public record consistent with its claims?",
        examine=[
            "Secretary of State and other registration records, licenses where they are public",
            "The company's website history, domain age, address and phone listings",
            "Court and complaint records that are public in the relevant jurisdiction",
        ],
        receive="The public registration and business details, where they match or contradict what the company "
                "told you, and the questions still worth asking before you pay.",
        limits="A clean public record doesn't guarantee a company is honest, and a messy one isn't proof of fraud. "
               "This isn't a credit or background check on a person.",
    ),
    dict(
        id="brand-impersonation", name="Brand impersonation and copied content", short="Brand impersonation",
        ask="Is another storefront using my logo, photos or sales copy?",
        examine=[
            "Search for copies of your images, logo and distinctive text",
            "The copying sites' structure, domains and any marketplace listings",
            "Archived copies that show when the copied material first appeared",
        ],
        receive="Documented side-by-side comparisons and an indexed set of dated captures you can review and "
                "hand to a platform, a lawyer or a host.",
        limits="I document what is public. Takedown requests and legal claims stay with you or your attorney.",
    ),
    dict(
        id="backlink-review", name="SEO and backlink review", short="Backlink review",
        ask="Do the links on my agency's invoice exist, and what can I verify about them?",
        examine=[
            "Each listed URL: whether the page loads and whether your link is on it",
            "Link attributes (follow, nofollow, sponsored), placement and surrounding content",
            "Archived copies that date when the link appeared or disappeared",
        ],
        receive="A sampled or complete link inventory, depending on size, with what I observed on each page, "
                "the date I checked, and what can't be attributed to anyone from public evidence.",
        limits="I can show that a link exists and roughly when it appeared. I can't prove who placed it or "
               "what was paid for it.",
    ),
    dict(
        id="records-timeline", name="Public records and event timelines", short="Records timeline",
        ask="Which came first, the name change, the filing or the website announcement?",
        examine=[
            "Filings, notices and official publications from the issuing office",
            "Press releases, news coverage and archived web pages",
            "The difference between when something happened and when it was published",
        ],
        receive="A chronology in which every entry links to the office, publication or archive it came from, "
                "with event dates and publication dates kept separate.",
        limits="Some records are only available in person or for a fee. I'll tell you before charging for those.",
    ),
    dict(
        id="legal-media-support", name="Research support for attorneys and journalists", short="Attorney & journalist support",
        ask="Can somebody organize these web sources so another reviewer can retrace them?",
        examine=[
            "The sources you've gathered and the public sources they lead to",
            "Capture and collection details: what was saved, when, from where and how",
        ],
        receive="A research memo, an exhibit index, dated captures and collection notes written so another "
                "person can retrace each step.",
        limits="I document collection carefully, but I don't promise that any material will be admitted as "
               "evidence, and I don't offer expert testimony.",
    ),
    dict(
        id="footprint-review", name="Authorized digital footprint review", short="Footprint review",
        ask="What public profiles are associated with my own brand handle?",
        examine=[
            "Automated: the $9 Username Report checks one handle across 60 curated sites",
            "Manual: a custom review of the hits, related handles and what each profile actually shows",
        ],
        receive="The $9 report lists where an account with that exact username exists. It establishes that "
                "a profile exists under the handle, not who runs it. For a manual review, I quote separately.",
        limits="For your own handles and brands, or with the account holder's permission. I don't research "
               "private individuals for someone else.",
    ),
    dict(
        id="other", name="Unusual or mixed requests", short="Not sure / something else",
        ask="I have a dead link, an old screenshot and part of a product name. Can you find what the page used to say?",
        examine=[
            "Whatever fragments you have, and every public route that might lead from them",
        ],
        receive="First, a short reply on whether the question can be answered, a proposed scope and the likely "
                "gaps. I don't charge for that reply.",
        limits="Some questions can't be answered from public sources. If that's likely, I'll say so before you pay.",
    ),
]

BY_ID = {s["id"]: s for s in SERVICES}
