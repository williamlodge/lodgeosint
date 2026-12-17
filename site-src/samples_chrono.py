"""Fictional sample chronology (insurance claim correspondence), linked from About and the services
directory (claim-chronology, attorney-chronology). Every name, date, claim number and document is invented."""
from html import escape

from common import crumbs, footer, head, nav

# (event date, what happened, source doc, label, note)
ROWS = [
    ("2026-03-02", "Water line breaks in the kitchen; client photographs damage the same evening.", "D1, D2", "Documented",
     "Photo files carry 2026-03-02 timestamps. Recollection and file metadata agree."),
    ("2026-03-03", "Client reports the claim by phone; claim number assigned.", "D3", "Documented",
     "Confirmation email from the insurer, sent 2026-03-03 09:41."),
    ("2026-03-09", "Adjuster inspects the property.", "D4", "Documented",
     "Inspection appointment email. No written inspection report has been received."),
    ("2026-03-20", "Client emails a 41-item contents inventory (version 1).", "D5", "Documented",
     "Sent; no acknowledgment from the insurer found in the supplied mailbox."),
    ("2026-04-14", "Insurer asks for “receipts or proof of ownership” for contents.", "D6", "Documented", ""),
    ("2026-04-28", "Client sends version 2 of the inventory (38 items) with 22 receipts.", "D7", "Documented",
     "Three items removed between versions; the client recalls removing duplicates. Item-by-item comparison attached."),
    ("about 2026-05", "Client recalls a phone call in which the adjuster said contents were “approved.”", "—", "Unresolved",
     "Recollection only. No call log, note or email confirms the date or what was said."),
    ("2026-06-05", "Partial payment for structure only.", "D8", "Documented",
     "Payment letter does not mention contents."),
    ("2026-06-05 →", "No written decision on contents.", "—", "Unresolved",
     "Missing record: the insurer’s contents determination. Likely held in the insurer’s claim file."),
]

LABEL_CSS = {"Documented": "background:var(--ink);color:var(--lime)",
             "Unresolved": "background:transparent;color:var(--ink);border:1.5px dashed var(--ink)"}


def _label(l):
    return (f'<span class="mono" style="font-size:10.5px;letter-spacing:.1em;text-transform:uppercase;padding:4px 8px;'
            f'white-space:nowrap;border:1.5px solid var(--ink);{LABEL_CSS[l]}">{l}</span>')


def _page():
    _c = crumbs([("Home", "/"), ("Samples", "/samples/"), ("Claim chronology", "/samples/chronology.html")], cls="crumbs", style="display:inline")

    def note(n):
        return f'<br><span style="color:var(--ink-3);font-size:14px">{escape(n)}</span>' if n else ""
    rows = "".join(f'<tr><td class="m">{escape(d)}</td><td><strong>{escape(w)}</strong>{note(n)}</td>'
                   f'<td class="m">{escape(src)}</td><td>{_label(l)}</td></tr>' for d, w, src, l, n in ROWS)
    body = f"""<div class="wrap" style="padding-top:clamp(24px,4vw,48px);padding-bottom:clamp(48px,7vw,90px)">
<div class="meta no-print" style="margin-bottom:16px">{_c[0]} · <a href="/method.html">The Lodge OSINT Method</a></div>
<article class="doc">
  <div class="doc-head">
    <div class="doc-brand">LODGEOSINT<small>CLAIM CHRONOLOGY · REF LO-SAMPLE-CH-01</small></div>
    <div class="sim">Fictional demonstration</div>
  </div>
  <p class="callout lime" style="margin:0 0 22px;font-size:15px"><strong>Fictional demonstration.</strong> The client, insurer, dates and documents are invented to show the format. No real claim file was used.</p>
  <h1>Sample chronology: a contents claim that stalled</h1>
  <dl class="kv">
    <dt>Prepared for</dt><dd>Sample client (fictional), organizing a homeowner’s claim before speaking with an attorney</dd>
    <dt>Sources</dt><dd>Documents the client supplied (D1–D8) and the client’s recollection, kept separate</dd>
    <dt>Time zone</dt><dd>America/Denver</dd>
    <dt>Prepared by</dt><dd>William Lodge, William Lodge LLC</dd>
  </dl>

  <h2>1. The question</h2>
  <p>“My adjuster has months of correspondence. Can you organize what was sent and when, and show what’s missing?”</p>

  <h2>2. Short answer</h2>
  <p class="finding">The file <strong>documents</strong> the loss, the report, two inventory submissions and a structure-only payment. It <strong>does not contain</strong> any written decision on contents or any acknowledgment of the first inventory. The client’s memory of a phone “approval” is <strong>unresolved</strong>.</p>

  <h2>3. Chronology</h2>
  <p style="font-size:15px;color:var(--ink-3)">Event dates come from the documents; message dates and recollections are marked as such.</p>
  <div class="tbl-wrap"><table class="tbl claims" style="min-width:640px">
    <thead><tr><th scope="col">Date</th><th scope="col">Event · note</th><th scope="col">Source</th><th scope="col">Label</th></tr></thead>
    <tbody>{rows}</tbody>
  </table></div>

  <h2>4. Missing acknowledgments and records</h2>
  <ul>
    <li>Acknowledgment of inventory version 1 (sent 2026-03-20).</li>
    <li>A written inspection report from 2026-03-09.</li>
    <li>The insurer’s written decision on contents. The client can ask the insurer for it in writing; whether to seek more is a question for the client’s attorney.</li>
  </ul>

  <h2>5. Limits</h2>
  <p>This is a factual organization of the documents supplied. It isn’t legal advice, a coverage opinion or a claim negotiation, and it doesn’t judge whether the insurer acted correctly.</p>

  <div class="doc-foot"><span>LodgeOSINT · William Lodge LLC</span><span>Fictional demonstration</span></div>
</article>
<div class="callout no-print" style="max-width:880px;margin:28px auto 0">
  <h3>Need your own file put in order?</h3>
  <div class="ctas"><a class="btn btn-solid" href="/request.html?service=claim-chronology">Get a private quote</a><button class="btn btn-ghost" type="button" onclick="window.print()">Print this sample</button></div>
</div>
</div>
"""
    return (head("Sample chronology: an insurance contents claim (fictional) | LodgeOSINT",
                 "A fictional LodgeOSINT chronology: claim correspondence in date order, each entry tied to a document, with missing records listed.",
                 "/samples/chronology.html", ld=_c[1]) + nav("/samples/") + body + footer())


def pages():
    return [("samples/chronology.html", _page())]
