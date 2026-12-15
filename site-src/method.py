"""The Lodge OSINT Method page (/method.html). The same five stages structure the samples
and docs/report-template.md. Labels used everywhere: documented / supported inference / unresolved."""
from common import footer, head, nav

STAGES = [
    ("Define the question",
     "I break an ambiguous request into specific claims. For two websites, “are they connected?” becomes "
     "separate questions about redirects, editorial contacts, domain registration and who actually runs each site. "
     "We agree the scope, the date range, the fee and what you’ll receive before I start.",
     "A short written scope with a separate question for each claim."),
    ("Preserve the sources",
     "I capture the relevant pages, public records and archive snapshots. For each one I record the source URL, "
     "the publisher, the event date where it’s known, and when I collected it, with the time zone. Every exhibit gets an ID.",
     "A dated exhibit index linking each source to its capture."),
    ("Test each explanation",
     "I compare records that come from independent origins, and check whether apparent corroboration is just the "
     "same text syndicated to several sites. For every conclusion I write down another plausible explanation and "
     "the evidence that would tell the two apart.",
     "A claim-by-claim table with the evidence for and against."),
    ("State the limits",
     "Each conclusion is labeled documented, supported inference or unresolved, in plain language. A published "
     "contact can document a media relationship while leaving ownership, authorship and payment unresolved.",
     "A direct answer, what it rests on, and the missing record most likely to change it."),
    ("Deliver and follow through",
     "The report leads with the answer, then a timeline, evidence references and instructions for opening the "
     "files. After delivery I answer your next question, and tell you when getting further records would need you "
     "or your attorney.",
     "A readable report, an itemized list of exactly what was delivered, and a clearly scoped follow-up."),
]

LABELS = [
    ("Documented", "A source shows it directly, and you can open that source in the exhibits."),
    ("Supported inference", "Not stated by any source, but the documented facts point to it. I name the alternative explanation."),
    ("Unresolved", "Public sources don’t settle it. I name the record that would."),
]


def page():
    rows = "".join(
        f'<tr><td class="m">{i}</td><td><strong>{n}</strong><br>{d}</td><td>{c}</td></tr>'
        for i, (n, d, c) in enumerate(STAGES, 1))
    labels = "".join(f'<div class="fact"><span class="k"><strong>{k}</strong><br><span style="color:var(--ink-3);font-size:15px">{v}</span></span></div>' for k, v in LABELS)
    body = f"""<div class="wrap" style="padding-bottom:clamp(56px,8vw,100px)">
<header class="hero" style="grid-template-columns:1fr;padding-bottom:20px">
  <div><div class="eyebrow">How I work</div>
  <h1 style="font-size:clamp(2.5rem,5.6vw,5rem)">The Lodge OSINT <span class="u">Method</span>.</h1>
  <p class="lede">Five stages every custom report goes through, and what you can check at each one. It’s how the sample reports are built, and how yours will be.</p></div>
</header>
<div class="tbl-wrap"><table class="tbl" style="min-width:640px">
  <thead><tr><th scope="col">Stage</th><th scope="col">What I do</th><th scope="col">What you can inspect</th></tr></thead>
  <tbody>{rows}</tbody>
</table></div>

<div class="about" style="margin-top:clamp(40px,6vw,72px)">
  <div>
    <div class="sec-label">Three labels, used in every report</div>
    <h2>Every claim says how <span class="u">sure</span> it is.</h2>
    <div class="facts">{labels}</div>
  </div>
  <div class="prose">
    <div class="sec-label">Automation and responsibility</div>
    <p>I use software for repetitive work: collecting captures, indexing exhibits and comparing text. I read the decisive source for each claim in context myself, and I sign off on the wording of every material claim.</p>
    <p>If a source disappears or contradicts an earlier finding, I keep the original observation and add a dated correction rather than rewriting history.</p>
    <p>Timing depends on the question. I give each client an estimate after scoping, not a stock turnaround.</p>
    <p style="margin-top:22px" class="ctas"><a class="btn btn-solid" href="/samples/two-websites.html">See the method in a sample</a><a class="btn btn-ghost" href="/request.html">Start a research request</a></p>
  </div>
</div>

<div class="callout" style="margin-top:clamp(40px,6vw,64px)">
  <h3>Looking for the $9 report’s methodology?</h3>
  <p>The automated username report works differently: software checks 60 sites without a person reviewing the results. Its site list, benchmarks and limits are on <a href="/methodology.html">How the $9 Username Report works (technical methodology)</a>.</p>
</div>
</div>
"""
    return (head("The Lodge OSINT Method — how custom research is done | LodgeOSINT",
                 "William Lodge’s five-stage research method: define the question, preserve sources, test each explanation, state the limits, deliver and follow through.",
                 "/method.html") + nav("/method.html") + body + footer())
