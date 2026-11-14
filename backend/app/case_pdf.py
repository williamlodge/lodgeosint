"""Offline PDF renderer for one immutable canonical case-file report."""
import re
from pathlib import Path

from fpdf import FPDF
from fpdf.enums import WrapMode

PAPER = (242, 245, 240)
INK = (17, 19, 16)
MUTED = (89, 97, 89)
ACID = (212, 255, 0)
LINE = (203, 209, 200)


def _text(value):
    return re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", "" if value is None else str(value))


class CasePDF(FPDF):
    def __init__(self, report):
        super().__init__(format="A4")
        self.report = report
        self.set_auto_page_break(True, 18)
        self.set_margins(16, 18, 16)
        self.alias_nb_pages()
        regular = Path("/usr/share/fonts/dejavu-sans-fonts/DejaVuSans.ttf")
        bold = Path("/usr/share/fonts/dejavu-sans-fonts/DejaVuSans-Bold.ttf")
        if not regular.is_file():
            regular = Path("/usr/share/fonts/liberation-sans/LiberationSans-Regular.ttf")
            bold = Path("/usr/share/fonts/liberation-sans/LiberationSans-Bold.ttf")
        self.add_font("CaseSans", "", str(regular))
        self.add_font("CaseSans", "B", str(bold))
        cjk = Path(__file__).parent / "fonts" / "NotoSansCJK-Regular.ttc"
        if cjk.is_file():
            self.add_font("CaseCJK", "", str(cjk))
            self.set_fallback_fonts(["CaseCJK"], exact_match=False)
        self.set_font("CaseSans", "", 10)
        try:
            self.set_text_shaping(True)
        except Exception:
            pass
        reference = report["case"]["reference"]
        version = report["report_version"]["version"]
        self.set_title(f"LodgeOSINT case {reference} v{version}")
        self.set_author("LodgeOSINT")
        self.set_subject("Private public-account evidence snapshot; not identity proof")

    def header(self):
        self.set_font("CaseSans", "B", 8)
        self.set_text_color(*MUTED)
        self.cell(0, 6, "LODGEOSINT / PRIVATE CASE FILE", new_x="LMARGIN", new_y="NEXT")
        self.set_draw_color(*LINE)
        self.line(self.l_margin, self.get_y(), self.w - self.r_margin, self.get_y())
        self.ln(5)
        self.set_text_color(*INK)

    def footer(self):
        self.set_y(-14)
        self.set_font("CaseSans", "", 7)
        self.set_text_color(*MUTED)
        self.cell(0, 5,
                  f"Case {self.report['case']['reference']} / v{self.report['report_version']['version']} / "
                  f"Page {self.page_no()} of {{nb}} / Account existence is not identity",
                  align="C")
        self.set_text_color(*INK)

    def _background(self):
        self.set_fill_color(*PAPER)
        self.rect(0, 0, self.w, self.h, "F")

    def _need(self, height):
        if self.get_y() + height > self.h - self.b_margin:
            self.add_page()

    def _section(self, number, title):
        self.add_page()
        self._background()
        self.set_fill_color(*ACID)
        self.rect(self.l_margin, self.get_y(), 34, 5, "F")
        self.ln(10)
        self.set_font("CaseSans", "", 8)
        self.set_text_color(*MUTED)
        self.cell(0, 5, f"{number} / CASE {self.report['case']['reference']}", new_x="LMARGIN", new_y="NEXT")
        self.ln(3)
        self.set_font("CaseSans", "B", 21)
        self.set_text_color(*INK)
        self.multi_cell(0, 10, title, new_x="LMARGIN", new_y="NEXT")
        self.ln(3)

    def _label(self, value):
        self._need(18)
        self.set_font("CaseSans", "B", 8)
        self.set_text_color(*MUTED)
        self.multi_cell(0, 5, _text(value).upper(), new_x="LMARGIN", new_y="NEXT")
        self.set_text_color(*INK)

    def _body(self, value, size=10, height=5, link=None, character_wrap=False):
        self.set_font("CaseSans", "", size)
        self.multi_cell(0, height, _text(value), link=link,
                        wrapmode=WrapMode.CHAR if character_wrap else WrapMode.WORD,
                        new_x="LMARGIN", new_y="NEXT")

    def _key_values(self, values):
        for label, value in values:
            self._need(12)
            self.set_font("CaseSans", "B", 8)
            self.cell(48, 6, _text(label), new_x="RIGHT", new_y="TOP")
            self.set_font("CaseSans", "", 9)
            self.multi_cell(0, 6, _text(value), new_x="LMARGIN", new_y="NEXT")

    def _rule(self):
        self.set_draw_color(*LINE)
        self.line(self.l_margin, self.get_y(), self.w - self.r_margin, self.get_y())
        self.ln(5)

    def cover(self):
        self.add_page()
        self._background()
        self.set_fill_color(*ACID)
        self.rect(0, 0, self.w, 18, "F")
        self.set_y(42)
        self.set_font("CaseSans", "", 10)
        self.cell(0, 6, "PUBLIC-ACCOUNT EVIDENCE / PRIVATE SNAPSHOT", new_x="LMARGIN", new_y="NEXT")
        self.ln(14)
        self.set_font("CaseSans", "B", 27)
        self.multi_cell(0, 12, _text(self.report["case"]["submitted_query"]),
                        wrapmode=WrapMode.CHAR, new_x="LMARGIN", new_y="NEXT")
        self.ln(12)
        self._key_values([
            ("Case reference", self.report["case"]["reference"]),
            ("Report", f"Version {self.report['report_version']['version']} / schema {self.report['schema_version']}"),
            ("Report ID", self.report["report_version"]["id"]),
            ("Collection", self.report["scan_run"]["completed_at"] or self.report["scan_run"]["started_at"]),
            ("Profile", self.report["scan_run"]["profile"]),
            ("Completion", self.report["scan_run"]["state"]),
        ])
        self.ln(10)
        self._label("Read first")
        self._body("Matching usernames do not establish common ownership. Blocked, errored, ambiguous, and skipped checks are not negative results. This is not a certified chain of custody or legal-admissibility claim.", 11, 6)

    def summary(self):
        self._section("01", "Scope & summary")
        summary = self.report["summary"]
        self._key_values([
            ("Profiles observed", summary["found_profiles"]),
            ("Resolved checks", f"{summary['resolved_checks']} of {summary['selected_checks']}"),
            ("Unresolved checks", summary["unresolved_checks"]),
            ("Attempted checks", f"{summary['attempted_checks']} of {summary['selected_checks']}"),
            ("Skipped checks", summary["skipped_checks"]),
            ("Explicit not-found", summary["not_found_checks"]),
        ])
        self.ln(5)
        self._label("Limitations relevant to this run")
        for limitation in self.report["limitations"]:
            self._body("• " + limitation, 9, 5)
            self.ln(2)
        if self.report["leads"]:
            self._label("Candidate leads — separate from supported findings")
            for lead in self.report["leads"]:
                self._body(f"{lead['value']}: {lead['label']}", 9, 5)

    def findings(self):
        self._section("02", "Supported findings")
        if not self.report["findings"]:
            self._body("No public profiles were observed in the selected checks. This does not establish that the query is unused elsewhere.", 11, 6)
            return
        by_id = {check["id"]: check for check in self.report["checks"]}
        for finding in self.report["findings"]:
            check = by_id[finding["evidence_ids"][0]]
            self._need(48)
            self.set_fill_color(*ACID)
            self.rect(self.l_margin, self.get_y(), 3, 12, "F")
            self.set_x(self.l_margin + 6)
            self.set_font("CaseSans", "B", 13)
            self.cell(0, 8, _text(finding["site"]), new_x="LMARGIN", new_y="NEXT")
            self._body(f"{finding['evidence_label']} / {finding['category']} / {finding['review_status']}", 8, 4)
            self._body(f"Reason: {check['reason']}", 9, 5)
            url = finding["profile_url"]
            if url:
                self._body(url, 8, 4, link=url, character_wrap=True)
            if check["evidence_excerpt"]:
                self._body(f"Excerpt: {check['evidence_excerpt']}", 8, 4)
            self._body(f"Evidence ID: {check['id']} / collected {check['collected_at']}", 7, 4)
            self.ln(3)
            self._rule()

    def relationships(self):
        if not self.report["relationships"]:
            return
        self._section("03", "Connections")
        by_id = {check["id"]: check for check in self.report["checks"]}
        for relationship in self.report["relationships"]:
            self._need(28)
            source = by_id[relationship["source_check_id"]]["site"]
            target = by_id[relationship["target_check_id"]]["site"]
            kind = "TENTATIVE SIMILARITY" if relationship["tentative"] else "EXPLICIT LINK"
            self._label(f"{kind} / {relationship['type']}")
            self._body(f"{source} ↔ {target}", 11, 6)
            self._body(relationship["label"], 9, 5)
            self._body("Evidence: " + ", ".join(relationship["evidence_ids"]), 7, 4)
            self._rule()

    def unresolved(self):
        self._section("04", "Unresolved checks")
        if not self.report["unresolved_checks"]:
            self._body("Every selected check produced a resolved account outcome.", 10, 5)
            return
        for check in self.report["unresolved_checks"]:
            self._need(24)
            self._label(f"{check['site']} / {check['outcome']}")
            attempted = "attempted" if check["attempted"] else f"not attempted: {check['skip_reason']}"
            self._body(f"{attempted}. {check['reason']}", 9, 5)
            self._rule()

    def coverage(self):
        self._section("05", "Coverage & methodology")
        self._body(f"Exact selected checks: {self.report['summary']['selected_checks']}. Counts refer to site checks, not unique people or identities.", 10, 5)
        self._body(f"Site selection SHA-256: {self.report['scan_run']['site_definition_sha256']}", 8, 4, character_wrap=True)
        for name, adapter in self.report["scan_run"]["adapters"].items():
            self._body(f"{name} {adapter['version']} / rules {adapter['rules_hash']}", 8, 4, character_wrap=True)
        self._label("Outcome definitions")
        for outcome, definition in self.report["methodology"]["outcome_definitions"].items():
            self._body(f"{outcome}: {definition}", 9, 5)
        self._label("Exact site-check list")
        not_found = [check for check in self.report["checks"] if check["outcome"] == "not_found"]
        if not_found:
            self._body(f"Explicit not-found ({len(not_found)}): "
                       + ", ".join(sorted((check["site"] for check in not_found), key=str.lower)), 8, 4)
            self.ln(2)
        for check in self.report["checks"]:
            if check["outcome"] == "not_found":
                continue
            self._need(20)
            self.set_font("CaseSans", "B", 9)
            self.cell(45, 5, _text(check["site"]), new_x="RIGHT", new_y="TOP")
            self.set_font("CaseSans", "", 8)
            self.multi_cell(0, 5, _text(f"{check['outcome']} / {'attempted' if check['attempted'] else 'skipped'} / {check['reason']}"), new_x="LMARGIN", new_y="NEXT")
            self._rule()

    def evidence_index(self):
        self._section("06", "Evidence index")
        self._body("Hashes help detect changes to stored evidence. They do not independently prove authenticity or collection time.", 9, 5)
        listed = [check for check in self.report["checks"] if check["outcome"] != "not_found"]
        omitted = len(self.report["checks"]) - len(listed)
        if omitted:
            self._body(f"Listed below: found and unresolved checks. The {omitted} explicit not-found checks keep their hashes in the JSON and CSV exports of this case file.", 9, 5)
        for check in listed:
            self._need(28)
            self._label(f"{check['site']} / {check['id']}")
            self._body(f"Collected: {check['collected_at']} / review: {check['review_status']}", 8, 4)
            self._body(f"SHA-256: {check['evidence_hash']}", 7, 4, character_wrap=True)
            self._rule()


def build_case_pdf(report, out_path):
    pdf = CasePDF(report)
    pdf.cover()
    pdf.summary()
    pdf.findings()
    pdf.relationships()
    pdf.unresolved()
    pdf.coverage()
    pdf.evidence_index()
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    pdf.output(str(out_path))
    return out_path
