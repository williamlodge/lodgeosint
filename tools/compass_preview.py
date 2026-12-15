#!/usr/bin/env python3
"""Staging preview of the OSINTCompass "Is this website legit?" guide with the Lodge domain report box.

Takes the live Compass page from its docroot, swaps its Lodge referral box for the domain report box
(the same markup as osintcompass-source branch lodge-domain-report-preview), points the links at
staging, and writes a noindexed copy for staging.lodgeosint.com/compass-preview/. Compass itself is
not changed.

    python3 tools/compass_preview.py <out-dir> [lodge-base]
"""
import re
import sys
from pathlib import Path

SRC = Path("/home/admin/domains/osintcompass.com/public_html/questions/is-this-website-legit/index.html")
out = Path(sys.argv[1])
lodge = sys.argv[2] if len(sys.argv) > 2 else "https://staging.lodgeosint.com"

sys.path.insert(0, "/root/projects/osintcompass-source/tooling")
try:
    import importlib
    ref = importlib.import_module("lodge_referrals_202612")
    box = ref.domain_report_box(lodge) if hasattr(ref, "domain_report_box") else None
except Exception:  # noqa: BLE001
    box = None
if box is None:   # same markup as the Compass branch, kept here so the preview builds from main too
    box = ('<!--LODGE:REF--><aside class="note oc-hire" data-lodge="ref" aria-label="Paid report option">'
           '<strong>Want a dated record you can keep?</strong>'
           '<p>LodgeOSINT’s Domain Record Report checks seven public sources for one domain and saves the result as a '
           'web report and PDF. Each source is marked found, no record, or unavailable, and nothing is turned into a '
           'safe-or-scam verdict. $9 per report (price not final). If something looks off, you can ask William Lodge '
           'to review the findings.</p>'
           f'<p><a href="{lodge}/domain-report.html?from=osintcompass"><strong>Get a domain report</strong></a> · '
           f'<a href="{lodge}/samples/domain-report-example.html">See an example report</a></p>'
           '<p style="font-size:.9em;opacity:.8">Paid service from LodgeOSINT, run by the same owner as OSINTCompass. '
           'Not an affiliate link.</p></aside><!--/LODGE:REF-->')

s = SRC.read_text()
s = re.sub(r"<!--LODGE:REF-->.*?<!--/LODGE:REF-->", lambda m: box, s, count=1, flags=re.S)
s = s.replace("<head>", '<head>\n<base href="https://osintcompass.com/questions/is-this-website-legit/">\n'
              '<meta name="robots" content="noindex,nofollow">', 1)
s = re.sub(r'<link rel="canonical"[^>]*>', "", s)
banner = ('<div style="background:#ffe9a8;color:#231f20;font:600 12px/1.4 monospace;text-align:center;padding:7px 12px">'
          'STAGING PREVIEW of osintcompass.com · only the “Want a dated record you can keep?” box is new</div>')
s = re.sub(r"(<body[^>]*>)", r"\1" + banner, s, count=1)
dest = out / "compass-preview" / "is-this-website-legit" / "index.html"
dest.parent.mkdir(parents=True, exist_ok=True)
dest.write_text(s)
print("wrote", dest)
