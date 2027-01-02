# Site profile — how to add your institution's letterhead

This skill ships with a **placeholder** letterhead so the public repository (and anyone else who installs the skill) stays free of any specific institution, reviewer name or identifier. To produce a report that looks like the old departmental dossier — with the institution and the reviewer on every page — fill the placeholders locally.

## The placeholders

`assets/case-report-template.md` uses these tokens. Every reporting engine that can do a global find-and-replace on markdown will work; so does Pandoc's `--metadata-file` with a Jinja2 template; so does editing the file once in your installed copy.

| Token | Fill with | Example |
| --- | --- | --- |
| `<<INSTITUTION_NAME>>` | Full name of the hospital | Government Medical College Hospital, <District> |
| `<<INSTITUTION_LOCATION>>` | Town, district, state | <Town>, <District>, <State> |
| `<<DEPARTMENT>>` | Department signing off the audit | Department of <Specialty> |
| `<<REVIEWER_1>>` | Lead reviewer's name + degrees | Dr <Initial> <Surname>, <Degrees> |
| `<<REVIEWER_ROLE>>` | Lead reviewer's role | Head of Department, <Specialty> |
| `<<REVIEWER_2>>` | Second reviewer | Dr <Initial> <Surname>, <Degrees> |
| `<<TREATING_UNIT>>` | Unit where the patient died | Unit <n>, <Dept> |
| `<<CASE_CODE>>` | Local case code | <YYYY-MM-NN> |
| `<<DATE_OF_DEATH>>` | DD/MM/YYYY | |
| `<<DATE_OF_REVIEW>>` | DD/MM/YYYY | |
| `<<MEETING_NO>>` | Mortality meeting number or date | Meeting <n>, <DD/MM/YYYY> |
| `<<TIER>>` | 1 / 2 / 3 | |

## Three ways to apply the letterhead

### Option 1 — one-time local edit of the template

The quickest and most private. Open `~/.claude/skills/medical-death-audit/assets/case-report-template.md` in your installed copy and replace the eight institution-wide tokens (`INSTITUTION_NAME`, `INSTITUTION_LOCATION`, `DEPARTMENT`, `REVIEWER_1`, `REVIEWER_ROLE`, `REVIEWER_2`, `TREATING_UNIT`) once with your real values. Leave the case-specific tokens (`CASE_CODE`, dates, tier) as tokens — the skill fills those per case.

This edit lives only on your machine. It does **not** get pushed to the public skills repository, because the installed skill is separate from the git checkout. If you ever reinstall from the public repo, redo this edit.

### Option 2 — sed / PowerShell replace per report

Keep the template untouched. When a report is drafted, run:

```powershell
# After the skill writes <case-code>-audit.md to the session's folder:
$report = "TB-2027-002-audit.md"
(Get-Content $report -Raw) `
  -replace '<<INSTITUTION_NAME>>',        'Government Medical College Hospital, <District>' `
  -replace '<<INSTITUTION_LOCATION>>',    '<Town>, <District>, <State>' `
  -replace '<<DEPARTMENT>>',              'Department of <Specialty>' `
  -replace '<<REVIEWER_1>>',              'Dr <Initial> <Surname>, <Degrees>' `
  -replace '<<REVIEWER_ROLE>>',           'Head of Department, <Specialty>' `
  -replace '<<REVIEWER_2>>',              '' `
  -replace '<<TREATING_UNIT>>',           '<Unit>, <Dept>' `
  | Set-Content $report
```

POSIX equivalent:

```bash
sed -i \
  -e 's|<<INSTITUTION_NAME>>|Government Medical College Hospital, <District>|g' \
  -e 's|<<INSTITUTION_LOCATION>>|<Town>, <District>, <State>|g' \
  -e 's|<<DEPARTMENT>>|Department of <Specialty>|g' \
  -e 's|<<REVIEWER_1>>|Dr <Initial> <Surname>, <Degrees>|g' \
  -e 's|<<REVIEWER_ROLE>>|Head of Department, <Specialty>|g' \
  -e 's|<<REVIEWER_2>>||g' \
  -e 's|<<TREATING_UNIT>>|<Unit>, <Dept>|g' \
  "<case-code>-audit.md"
```

### Option 3 — Pandoc with per-page header and footer (recommended for the old-style dossier)

The old departmental dossier had the institution and reviewer printed in a running header on every PDF page. Pandoc reproduces that exactly. The template carries two HTML comment blocks named `HEADER-` and `FOOTER-` under Part A; a small LaTeX or CSS header-includes file reads them and pins them to every page.

Pandoc + XeLaTeX (what the old report used):

```bash
pandoc TB-2027-002-audit.md \
  --from=markdown --pdf-engine=xelatex \
  --variable=header-left:"Audit by Dr <Initial> <Surname>, <Degrees> — Head of Department, Department of <Specialty>" \
  --variable=header-right:"<DD/MM/YYYY>" \
  --variable=footer-left:"Government Medical College Hospital, <District> · Death Audit Report — Case <CASE_CODE>" \
  --variable=footer-center:"Page \\thepage\\ of \\pageref{LastPage}" \
  --variable=footer-right:"Confidential — quality improvement only" \
  --template=references/latex-letterhead.tex \
  -o TB-2027-002-audit.pdf
```

A starter `latex-letterhead.tex` with `fancyhdr`, `lastpage` and compatible margins sits in `references/` of your local install. It is deliberately not committed to the public repository with any institution name filled in.

Browser print (no Pandoc): open the rendered markdown in your browser, add this `@page` CSS rule, and use the browser's Print → Save as PDF. Every page gets the header and footer.

```css
@page {
  size: A4;
  margin: 22mm 18mm 22mm 18mm;
  @top-left { content: "Audit by Dr <Initial> <Surname>, <Degrees> — HOD, Dept of <Specialty>"; font-size: 9pt; color: #555; }
  @top-right { content: "<DD/MM/YYYY>"; font-size: 9pt; color: #555; }
  @bottom-left { content: "Government Medical College Hospital, <District> · Case <CASE_CODE>"; font-size: 9pt; color: #555; }
  @bottom-center { content: counter(page) " of " counter(pages); font-size: 9pt; color: #555; }
  @bottom-right { content: "Confidential — quality improvement only"; font-size: 9pt; color: #555; }
}
```

## What the skill itself leaves as a placeholder — and why

The skill will **not** write your institution or reviewer name into the markdown the AI agent produces, even when it knows them locally. Reasons:

1. **The public repository stays institution-free.** Anyone who installs the skill gets a template with placeholders, not someone else's letterhead.
2. **Reports become safe to attach and share.** A draft with placeholders can be pasted into a thread, a ticket or a review without leaking identity; the letterhead is applied at render time.
3. **The same draft supports multiple departments.** A cross-speciality death (e.g. obstetrics case reviewed by psychiatry) can have two letterheads applied from the same markdown by rendering twice.
4. **Removes the class of errors** where the reviewer name on a letterhead disagrees with the reviewer named in Part J.

The render step above is where you decide what is shown, and to whom.

## G.O., circular and proforma numbers

The old report cited specific Government Order, circular and proforma numbers inline. The current framework marks most of these `[verify current format]` to avoid inventing numbers that have since changed. If you maintain a current list for your state, you can keep a `references/local-gos.md` of the form:

```markdown
| Topic | Reference | Verified on |
| --- | --- | --- |
| MCCD form | Form 4, RBD Act 1969 as amended 2023 | 2026-11-05 |
| TB notification | G.O.(Ms) No. <nn>, Health & FW Dept, <YYYY> | <DD/MM/YYYY> |
| Inquest trigger | BNSS 2023 §194 (magistrate §196 where applicable) | 2026-11-05 |
```

…and the reviewer swaps the `[verify current format]` tokens for the verified values at review time. A G.O. cited this way is traceable; a G.O. invented by the AI is not. The public skill will continue to default to `[verify current format]` for anything beyond nationally-fixed references (RBD Act, CrPC/BNSS, ICMR-published standards).

## Sensitive fields that the skill never fills

Regardless of option, the skill never writes these in a report, even locally:

- patient name, IP number, phone number, address, Aadhaar, MR number
- relatives' names and phone numbers
- named clinicians (PG, CMO, consultant); only the role is used
- free-text identifying details from the OCR

These are redacted at intake under the rules in `ocr-and-case-sheet.md`. The letterhead placeholders above are the one class of institutional identity the render step may reintroduce; everything else remains case-coded.
