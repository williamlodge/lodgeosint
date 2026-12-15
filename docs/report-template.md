# LodgeOSINT custom report template (The Lodge OSINT Method)

Internal template. Public explanation: https://lodgeosint.com/method.html
Worked examples: /samples/two-websites.html, /samples/website-history.html

Labels, used for every material claim:
- **Documented**: a source shows it directly; cite the exhibit ID.
- **Supported inference**: no source states it, but documented facts point to it; name the alternative.
- **Unresolved**: public sources don't settle it; name the record that would.

---

## Header
- Title (the question in plain words)
- Ref: LO-YYYY-NNN · Prepared for: client name (private) · Researcher: William Lodge, William Lodge LLC
- Collection window and time zone (America/Denver; state MST/MDT and UTC offset)

## 1. Client question (Stage 1: define the question)
- The question as the client asked it.
- Agreed scope: sources in scope, date range, fee, deliverable. Quote revision and approval date.
- The question split into claims C1…Cn.

## 2. Answer (lead with it)
One paragraph. Use the three labels in bold. End with the missing record most likely to change the answer.

## 3. Observable facts / timeline
Dated entries. Keep event date and publication/collection date separate. Each entry cites an exhibit ID.

## 4. Claim-by-claim table (Stage 3: test each explanation)
| Claim | Label | What the sources show | Other plausible explanation | What would distinguish them | Exhibits |
|---|---|---|---|---|---|
Check for syndication: identical text across outlets is one source, not corroboration.

## 5. Limits (Stage 4: state the limits)
- Documented: …
- Supported inference: …
- Unresolved: … (and the record that would resolve it)
- Things the report deliberately does not say.

## 6. Exhibit index (Stage 2: preserve the sources)
| ID | Type | Source URL / publisher | Event date | Collected (local + UTC) | Method | SHA-256 |
|---|---|---|---|---|---|---|

## 7. Delivered (Stage 5)
Itemize only what was actually sent (e.g. "report PDF", "exhibit folder with N files"). Do not list
files that only appeared in drafts. Include how to open and verify the files.

## 8. Follow-up
The client's next question and the answer. Say plainly when further records need the client or
counsel (subpoena, records request, direct inquiry).

## Corrections
If a source disappears or contradicts a finding: keep the original observation, add a dated
correction below it. Never silently rewrite.

## Sign-off checklist (William)
- [ ] I read the decisive source for each material claim in context.
- [ ] Every material claim carries a label and an exhibit ID.
- [ ] Wording of each material claim approved.
- [ ] No private client material in anything that could become public.
