"""Branded PDF report builder — paper-cream editorial, acid-green accent.

Matches the public site split: cream paper, near-black ink, lime #d4ff00
marks, monospace labels. Every page carries the defensive-use footer.
"""
from datetime import datetime, timezone
from pathlib import Path

from fpdf import FPDF

CREAM = (242, 245, 240)
INK = (10, 10, 10)
LIME = (212, 255, 0)
GREY = (110, 118, 112)
WHITE = (255, 255, 255)

ASSETS = Path(__file__).resolve().parent / "assets"
LOCKUP_SVG = ASSETS / "report-lockup.svg"
LOCKUP_PNG = ASSETS / "report-lockup.png"

FOOTER = "Defensive OSINT - authorized use only  |  account existence != identity  |  lodgeosint.com"


class ReportPDF(FPDF):
    def __init__(self, order, results, scanner_version: str = ""):
        super().__init__(format="A4")
        self.order = order
        self.results = results          # list of sqlite Row / dicts
        self.scanner_version = scanner_version
        # rows from the email footprint module (holehe) vs username-engine rows
        self.fp_rows = [r for r in results if r["category"] == "email_footprint"]
        self.handle_rows = [r for r in results if r["category"] != "email_footprint"]
        self.set_auto_page_break(auto=True, margin=18)
        self._sec = 0
        self.set_margins(16, 16, 16)
        self._cover()
        self._summary()
        self._profiles()
        self._email_footprint()
        self._caveats()
        self._methodology()

    # -- helpers --
    def _bg(self):
        self.set_fill_color(*CREAM)
        self.rect(0, 0, self.w, self.h, style="F")

    def _footer(self):
        self.set_y(-14)
        self.set_font("helvetica", "", 7)
        self.set_text_color(*GREY)
        self.cell(0, 5, FOOTER, align="C")
        self.set_text_color(*INK)

    def _section(self, title, y=22):
        """Numbered section heading; numbers stay consecutive when optional sections are skipped."""
        self._sec += 1
        self._label(f"{self._sec:02d}  /  {title}", y=y)

    def _label(self, txt, y=None):
        self.set_font("helvetica", "B", 8)
        self.set_text_color(*GREY)
        if y is not None:
            self.set_y(y)
        self.cell(0, 4, txt.upper())
        self.ln(6)
        self.set_text_color(*INK)

    # -- pages --
    def _cover(self):
        self.add_page()
        self._bg()
        self.set_fill_color(*LIME)
        self.rect(0, 0, self.w, 14, style="F")
        self.set_fill_color(*INK)
        self.rect(0, 14, self.w, 1.2, style="F")

        # Brand kit 2026-12-15: report-cover lockup ("Lodge OSINT" + "Research by William Lodge").
        # Vector SVG first; the transparent PNG is the fallback; plain text if both fail.
        lw = 74
        try:
            self.image(str(LOCKUP_SVG), x=self.l_margin, y=25, w=lw)
        except Exception:  # noqa: BLE001
            try:
                self.image(str(LOCKUP_PNG), x=self.l_margin, y=25, w=lw)
            except Exception:  # noqa: BLE001
                self.set_xy(self.l_margin, 30)
                self.set_font("helvetica", "B", 11)
                self.cell(0, 6, "Lodge OSINT  -  Research by William Lodge")
        self.set_y(25 + lw * 395 / 1200 + 6)

        self.set_font("helvetica", "", 9)
        self.set_text_color(*GREY)
        self.cell(0, 5, "FOOTPRINT REPORT  /  CONFIDENTIAL  /  PREPARED FOR THE ORDERING CUSTOMER ONLY")
        self.set_text_color(*INK)
        self.ln(16)

        target = self.order["target_value"]
        self.set_font("helvetica", "B", 34)
        self.multi_cell(0, 13, target)

        stamp = self.order.get("stamp") or datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        self.ln(4)
        self.set_fill_color(*LIME)
        self.set_draw_color(*INK)
        self.set_line_width(0.5)
        tw = 92
        x, y = self.get_x(), self.get_y()
        self.rect(x, y, tw, 12, style="DF")
        self.set_xy(x + 3, y + 3.4)
        self.set_font("helvetica", "B", 10)
        self.cell(tw - 6, 5, f"VERIFIED  -  SCANNED {stamp}")
        self.ln(20)

        self._label("REPORT REFERENCE")
        self.set_font("helvetica", "", 10)
        self.cell(0, 5, f"Order:   {self.order['order_uuid']}")
        self.ln(5.5)
        self.cell(0, 5, f"Tier:    {'Email Report (LO-F)' if self.order['tier']=='full' else 'Username Report (LO-B)'}")
        self.ln(5.5)
        n = len(self.handle_rows)
        scope = f"Scope:   {n} curated sites  /  engine v{self.scanner_version or 'n/a'}"
        if self.fp_rows:
            scope += f"  +  email footprint ({len(self.fp_rows)} registered)"
        self.cell(0, 5, scope)
        self.ln(14)

        self._label("READ FIRST")
        self.set_font("helvetica", "", 9)
        self.multi_cell(0, 4.6,
            "This report shows where an account exists under the searched handle. "
            "The same handle on different platforms is frequently a different person. "
            "Nothing in this report identifies a human being; it identifies accounts. "
            "Use it defensively and lawfully.")

    def _summary(self):
        self.add_page()
        self._bg()
        self._section("EXECUTIVE SUMMARY")

        found = [r for r in self.handle_rows if r["found"]]
        errors = [r for r in self.handle_rows if not r["found"] and "error" in (r["reason"] or "").lower()]
        clean_neg = len(self.handle_rows) - len(found) - len(errors)
        verified = [r for r in found if r["confidence"] == "verified"]

        rows = [
            ("Accounts found under this handle", str(len(found)), True),
            ("of which benchmark-verified sites", str(len(verified)), False),
            ("Sites checked, no account found", str(clean_neg), False),
            ("Inconclusive (site blocked scan)", str(len(errors)), False),
        ]
        if self.fp_rows:
            rows.append(("Registered accounts tied to the email address",
                         str(len(self.fp_rows)), False))
        for label, val, hot in rows:
            self.set_font("helvetica", "", 11)
            self.cell(0, 8, label)
            self.set_font("helvetica", "B", 12)
            if hot:
                self.set_fill_color(*LIME)
                x, y = self.get_x(), self.get_y()
                # value chip right-aligned
                self.set_xy(self.w - self.r_margin - 22, y)
                self.rect(self.w - self.r_margin - 22, y + 0.5, 22, 7.5, style="F")
                self.set_xy(self.w - self.r_margin - 22, y + 1.6)
                self.cell(22, 5, val, align="C")
                self.set_xy(self.l_margin, y + 8)
            else:
                self.set_xy(self.w - self.r_margin - 22, self.get_y())
                self.cell(22, 8, val, align="R")
                self.set_xy(self.l_margin, self.get_y() + 8)
            self.ln(2)
            self.set_draw_color(200, 205, 198)
            self.set_line_width(0.2)
            self.line(self.l_margin, self.get_y(), self.w - self.r_margin, self.get_y())
            self.ln(5)

        self.ln(6)
        self._label("HEADLINE")
        self.set_font("helvetica", "", 10)
        if found:
            sites = ", ".join(sorted({r["site"] for r in found})[:12])
            more = f" (+{len(found)-12} more)" if len(found) > 12 else ""
            self.multi_cell(0, 5,
                f"{len(found)} account(s) exist under '{self.order['target_value']}': {sites}{more}. "
                f"Treat each as an account under the same handle - not proof of one owner."
                + (f" The email address itself is registered on {len(self.fp_rows)} "
                   f"service(s) (see Email Footprint section)." if self.fp_rows else ""))
        else:
            self.multi_cell(0, 5,
                f"No accounts were found under '{self.order['target_value']}' on the curated site set. "
                "This narrows the field; it does not prove the handle is unused everywhere - "
                "private, renamed, or Tier-B-platform accounts would not appear.")

    def _profiles(self):
        found = sorted((r for r in self.handle_rows if r["found"]),
                       key=lambda r: (r["confidence"] != "verified", r["site"]))
        if not found:
            return
        self.add_page()
        self._bg()
        self._section("ACCOUNTS FOUND")
        self.set_font("helvetica", "", 9)
        self.set_text_color(*GREY)
        self.multi_cell(0, 4.5,
            "Each row is a live account under the searched handle at scan time. "
            "'Benchmark-verified' means this site's check was hand-verified for accuracy "
            "in our 2026-10 testing program.")
        self.set_text_color(*INK)
        self.ln(4)

        target = (self.order.get("target_value") or "").lower().split("@")[0]   # email orders scan the local part
        for r in found:
            if self.get_y() + 30 > self.page_break_trigger:
                self.add_page()
                self._bg()
                self.set_y(22)
            self.set_fill_color(*INK)
            self.rect(self.l_margin, self.get_y(), 1.6, 13, style="F")
            self.set_x(self.l_margin + 5)
            self.set_font("helvetica", "B", 11)
            self.cell(60, 6, r["site"].replace("_", " ").title())
            self.set_font("helvetica", "B", 7.5)
            if r["confidence"] == "verified":
                self.set_fill_color(*LIME)
                tag = " BENCHMARK-VERIFIED "
            else:
                self.set_fill_color(228, 232, 225)
                tag = " UNVERIFIED "
            tw = self.get_string_width(tag) + 2
            self.rect(self.get_x(), self.get_y() + 0.4, tw, 5, style="F")
            self.cell(tw, 6, tag)
            self.ln(7)
            self.set_x(self.l_margin + 5)
            self.set_font("helvetica", "", 8.5)
            self.set_text_color(*GREY)
            url = r["profile_url"] or ""
            if url and target and target not in url.lower():
                url = "Username is registered; this site has no public profile page to link to"
            self.multi_cell(0, 4.5, (url or "profile url withheld by site module") + "   |   " + (r["category"] or "").title())
            self.set_text_color(*INK)
            self.ln(4)
            self.set_draw_color(210, 215, 208)
            self.set_line_width(0.2)
            self.line(self.l_margin, self.get_y(), self.w - self.r_margin, self.get_y())
            self.ln(6)

    def _email_footprint(self):
        if not self.fp_rows:
            return
        fp = self.order.get("email_footprint") or {}
        self.add_page()
        self._bg()
        self._section("EMAIL FOOTPRINT - REGISTERED ACCOUNTS")
        self.set_font("helvetica", "", 9)
        self.set_text_color(*GREY)
        self.multi_cell(0, 4.5,
            "The email address itself was probed against public registration and "
            "password-recovery endpoints ('does this address have an account here?'). "
            "'Registered' means the endpoint's public response treated the address as "
            "an account - the same signal a password-reset form gives. Sites that "
            "throttle automated probes are counted as inconclusive, never as 'no'.")
        self.set_text_color(*INK)
        self.ln(3)
        self.set_font("helvetica", "B", 9)
        self.cell(0, 5,
                  f"Endpoints probed: {fp.get('sites_checked', len(self.fp_rows))}   /   "
                  f"registered: {len(self.fp_rows)}   /   "
                  f"inconclusive: {fp.get('inconclusive', 0)}")
        self.ln(9)

        for r in self.fp_rows:
            self.set_fill_color(*INK)
            self.rect(self.l_margin, self.get_y(), 1.6, 13, style="F")
            self.set_x(self.l_margin + 5)
            self.set_font("helvetica", "B", 11)
            self.cell(60, 6, r["site"].replace("_", " ").title())
            self.ln(7)
            self.set_x(self.l_margin + 5)
            self.set_font("helvetica", "", 8.5)
            self.set_text_color(*GREY)
            extra = (r["reason"] or "").replace("holehe registration probe", "").strip(" ()")
            line = ((r["profile_url"] or "") + "   |   " if r["profile_url"] else "")
            line += extra or "endpoint confirmed registration"
            self.multi_cell(0, 4.5, line[:260])
            self.set_text_color(*INK)
            self.ln(4)
            self.set_draw_color(210, 215, 208)
            self.set_line_width(0.2)
            self.line(self.l_margin, self.get_y(), self.w - self.r_margin, self.get_y())
            self.ln(6)

        if fp.get("error"):
            self.set_font("helvetica", "", 8)
            self.multi_cell(0, 4, f"probe note: {str(fp['error'])[:200]}")
        self.ln(2)
        self.set_font("helvetica", "", 7.5)
        self.multi_cell(0, 4, "Footprint module: holehe (GPL-3.0) by megadose - "
                              "github.com/megadose/holehe")
        self.set_text_color(*INK)

    def _caveats(self):
        errors = [r for r in self.handle_rows if not r["found"] and "error" in (r["reason"] or "").lower()]
        self.add_page()
        self._bg()
        self._section("CAVEATS - READ BEFORE ACTING")
        self.set_font("helvetica", "", 9.5)
        text = (
            "1.  Same handle, different person. A username is not unique to a human. "
            "Corroborate anything you act on with a second, independent signal.\n"
            "2.  Absence is not proof. 'Not found' means no public account under this exact "
            "handle on the scanned sites, at scan time. Private or renamed accounts are invisible.\n"
            "3.  Snapshot in time. Accounts are created and deleted daily. This report is true "
            "as of the verification stamp on the cover, and decays from that moment.\n"
            "4.  Existence != identity. Nothing here verifies who operates an account.")
        if self.fp_rows:
            text += (
                "\n5.  Email probes answer like a password-reset form. A 'registered' verdict "
                "means the site's public endpoint treated the address as an account at scan "
                "time. Some services throttle these probes; throttled sites are listed as "
                "inconclusive, not as 'no account'.")
        self.multi_cell(0, 5, text)
        if errors:
            self.ln(4)
            self._label("INCONCLUSIVE SITES THIS RUN")
            self.set_font("helvetica", "", 8.5)
            self.set_text_color(*GREY)
            names = ", ".join(sorted(r["site"] for r in errors))
            self.multi_cell(0, 4.5,
                f"{len(errors)} site(s) blocked or errored during this scan and returned no verdict "
                f"(a site refusing an automated check is not evidence either way): {names}. "
                "They are excluded from the counts above.")
            self.set_text_color(*INK)

    def _methodology(self):
        self.add_page()
        self._bg()
        self._section("METHODOLOGY + LIMITATIONS")
        self.set_font("helvetica", "", 9.5)
        self.multi_cell(0, 5,
            "HOW THIS REPORT WAS PRODUCED\n"
            "LodgeOSINT runs an open-source OSINT engine (user-scanner, MIT license) in library "
            "mode against a curated list of high-signal sites. For each site the engine requests "
            "the public profile URL for the handle and classifies the response: profile page, "
            "definitive not-found signal, or inconclusive (blocked / errored). Sites that return "
            "HTTP 200 for non-existent profiles are parsed by body content, not status code.\n\n"
            + ("EMAIL FOOTPRINT\n"
               "For email orders, the address is additionally checked against public "
               "registration and password-recovery endpoints using the open-source holehe "
               "tool (GPL-3.0, megadose), run as an isolated subprocess. A 'registered' "
               "result means the endpoint's public response pattern matched an existing "
               "account; it is an account-existence signal, not identity proof.\n\n"
               if self.fp_rows else "")
            + "QUALITY CONTROL\n"
            "The curated list is re-tested weekly against control accounts that definitely exist "
            "and a handle that exists nowhere. Any module that flips verdict is pulled from reports "
            "automatically until reviewed. Benchmark of 5 Oct 2026: 91 modules tested against "
            "3 handles (2 with known real accounts, 1 that exists nowhere) with zero false "
            "positives; 18 of the 60 curated sites are hand-verified.\n\n"
            "SCOPE\n"
            f"This run scanned {len(self.handle_rows)} curated sites (Tier A). A second tier covering "
            "additional platforms ships when each site passes individual verification.\n\n"
            "LEGAL + ETHICAL\n"
            "Only public, unauthenticated profile-existence checks are performed. No login, no "
            "private data, no scraping of profile content beyond the public URL. This report is "
            "produced for defensive, authorized use, such as checking a marketplace seller or buyer, "
            "an online contact, or your own handle. It is not a consumer report: it must not be used "
            "for employment, housing, credit or insurance decisions. Using it to stalk, harass, or "
            "discriminate is prohibited by the terms of service and may be unlawful.")

    def footer(self):
        self._footer()


def build_pdf(order: dict, results: list, out_path: Path, scanner_version: str = "") -> Path:
    pdf = ReportPDF(order, results, scanner_version)
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    pdf.output(str(out_path))
    return out_path
