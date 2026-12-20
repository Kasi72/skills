# `medical-death-audit`

A skill for auditing hospital deaths at medical-college level. You photograph each case sheet, OCR it to markdown and give it to the agent. The agent turns it into a structured, graded audit report for the Death Audit Committee, then pulls the case into a dataset so a whole batch can be analysed statistically.

The reports follow Indian and Tamil Nadu reporting practice: the Three Delays model, an Indian avoidability classification, MCCD (Form 4) audit under the RBD Act as amended in 2023, medicolegal checks under BNSS 2023, MHCA 2017, NQAS / NABH death-audit standards, and an Action Taken Report.

> **This skill supports a human audit committee; it does not replace one.** Every grade and recommendation it gives is a draft for the committee to confirm. Input must be de-identified, and no patient names, IP/MLC numbers, phone numbers or addresses go into outputs.

## When it triggers
- "Audit this case", "review these deaths", "grade this death for preventability"
- Batch monthly audits (for example 20 deaths in a month), Tier 1 screening
- SJR / Hogan / NCEPOD grading, root cause analysis (fishbone, 5 Whys)
- MCCD accuracy checks, mortality meeting summaries
- Statistics, tables and graphs across a batch of deaths
- Control charts and funnel plots of death rates, risk-adjusted observed/expected
- De-identified meeting slides, Action Taken Reports, reviewer agreement (kappa)
- Committee paperwork: terms of reference, SOP, learning bulletin

## Workflow
1. **Intake check**: OCR quality, missing pages, de-identification (`deidentify.py`).
2. **Clean and reconstruct** the record, building a timeline from admission to death.
3. **Tier 1 screen and categorisation**: death within 48 h, ICU, MLC, psychiatry and so on.
4. **Domain review A–Q** across medical, nursing, diagnostic and administrative care, judged against a shared standards library.
   - **Specialty module** where it applies: maternal, neonatal/child, surgical, trauma, ICU, inpatient suicide (Part D6, with NEWS2/RTS/ISS/TRISS/P-POSSUM from `scores.py`).
5. **Psychiatry / MHCA lens**: suicide, self-harm, delirium, capacity, referral.
6. **Cause of death and MCCD audit**: certified chain against a corrected chain, with ICD-10 and external cause codes.
7. **Grading**: Indian avoidability, Three Delays, SJR phases, Hogan 1–6, NCEPOD A–F.
8. **Root cause analysis** for Tier 3 cases.
9. **Learning points and actions**: an action plan with level, strength, owner, and a due date in working days (excluding Saturdays, Sundays and TN Government holidays).
10. **Report** in a fixed A–J structure, followed by a **self-check** (evidence, hindsight bias, grade calibration, confidence rating per finding).
11. **Deliverables**: professionally formatted A4 Word/PDF report (`build_report.py`), treating unit response form (right of reply), meeting slides (`make_slides.py`).
12. **Dataset row**: one row per death (63 columns), checked with `validate_dataset.py` before any statistics.
13. **After the meeting**: actions into the ATR register (`action_register.py`); quarterly reviewer agreement (`reliability.py`).

## Report structure (Parts A–J)
| Part | Content |
|---|---|
| A | Summary sheet: key facts, verdict, top findings, top actions |
| B | Patient and admission particulars |
| C | Clinical course and intervals against standards |
| D | Analysis: Three Delays, gaps by phase of care, avoidable factors, MHCA lens, good practice, specialty module (D6) |
| E | Cause of death, MCCD quality, medicolegal checks |
| F | Grading |
| G | Root cause analysis (Tier 3) |
| H | Recommendations, action plan (becomes the ATR), escalation |
| I | Reporting and compliance checklist |
| J | Verification, treating unit response, reviewer agreement and sign-off |

Annexures: full timeline, domain checklist A–Q, intake and OCR notes.

## Files
```text
medical-death-audit/
├── SKILL.md                             # workflow and rules the agent follows
├── README.md
├── assets/
│   ├── case-report-template.md          # per-case report, Parts A–J (+ D6, J2–J3)
│   ├── monthly-summary-template.md      # committee meeting summary, ATR, trends
│   ├── unit-response-form.md            # treating unit self-review and right of reply
│   ├── dataset-template.csv             # 63-column header, one row per death
│   ├── reliability-scores-template.csv  # AI / R1 / R2 / Final grades per case
│   ├── spc-*-template.csv               # inputs for control charts, funnel, O/E
│   ├── report-profile-template.json     # institution, auditor byline, cover details for reports
│   ├── tn-holidays-template.txt         # format for the annual holiday list
│   └── governance/
│       ├── committee-terms-of-reference.md   # with confidentiality undertaking, just-culture statement
│       ├── death-audit-sop.md                # day-by-day procedure and indicators
│       └── learning-bulletin-template.md     # quarterly "learning from deaths"
├── references/
│   ├── framework.md                     # audit framework, grading scales, Indian/TN alignment
│   ├── data-dictionary.md               # definition and coding of every dataset column
│   ├── ocr-and-case-sheet.md            # photographing, OCR and case-sheet anatomy
│   ├── standards.md                     # shared standards library with sources
│   ├── specialty-modules.md             # maternal, neonatal/child, surgical, trauma, ICU, suicide
│   └── self-check.md                    # pre-release checks and confidence ratings
└── scripts/
    ├── deidentify.py                    # remove identifiers from OCR markdown
    ├── validate_dataset.py              # check the dataset against the dictionary
    ├── analyze_deaths.py                # batch statistics: tables + figures
    ├── mortality_spc.py                 # p-charts, funnel plots, risk-adjusted O/E
    ├── scores.py                        # NEWS2, RTS, ISS, TRISS, P-POSSUM
    ├── build_report.py                  # formatted A4 Word / PDF: cover, contents, header, footer
    ├── make_slides.py                   # de-identified PowerPoint (case or month)
    ├── action_register.py               # Action Taken Report register, working-day due dates
    └── reliability.py                   # inter-rater agreement (kappa)
```

## Scripts at a glance
All scripts print `--help`. Requires Python 3.9+ with `pandas`, `numpy`, `matplotlib`; `scipy`, `statsmodels` (or `scikit-learn`), `python-docx` and `python-pptx` add significance tests, risk adjustment, Word and PowerPoint output.

```bash
pip install pandas numpy matplotlib scipy statsmodels python-docx python-pptx

python scripts/deidentify.py case_OCR.md                       # writes case_OCR_DEID.md + log
python scripts/validate_dataset.py deaths_dataset.csv          # must report 0 errors
python scripts/build_report.py 2026-12-04-audit.md --out report.docx --profile report-profile.json --pdf
python scripts/make_slides.py case 2026-12-04-audit.md --out case.pptx
python scripts/action_register.py add 2026-12-04-audit.md --meeting-date 2027-01-04 --holidays tn_holidays.txt
python scripts/action_register.py report --as-of 2027-02-01 --holidays tn_holidays.txt
python scripts/reliability.py reliability_scores.csv
python scripts/mortality_spc.py pchart monthly.csv --out spc_out
python scripts/mortality_spc.py funnel units.csv --out spc_out
python scripts/mortality_spc.py oe admissions.csv --out spc_out
python scripts/scores.py triss --gcs 9 --sbp 88 --rr 32 --iss 29 --age 62 --mechanism blunt
```

### Report formatting
`build_report.py` turns any audit markdown (case report, statistics, monthly summary, or several combined) into an A4 document laid out for a committee file:

- **Cover page:** institution band, report title, case details table, "Audit done by" block with signature and date lines.
- **Contents page** with page numbers (filled in when Word makes the PDF).
- **Running header and footer:** institution name and address on every page; auditor byline and "Page X of Y" in the footer.
- **Section layout:** each top-level section starts on a new page under a coloured band; Parts and sub-headings have their own styles.
- **Tables:** titled captions, header row repeated across pages, banded rows, column widths fitted to content, small tables kept on one page.
- **Figures:** centred with numbered captions; notices as shaded call-out boxes; OCR records in monospace boxes.

Set the institution, address and auditor once: copy `assets/report-profile-template.json`, fill it in, and pass it with `--profile`. Command-line options (`--institution`, `--auditor`, `--title`, `--cover-field "Label=Value"`, `--no-cover`, `--no-toc`) override it.

PDF export uses Microsoft Word (Windows) or LibreOffice when available. Control charts, funnel plots and O/E need hospital denominators from the MRD; the audit dataset alone holds only deaths.

## Batch statistics
`scripts/analyze_deaths.py` turns the dataset into a statistical report with about 15 tables and 12 figures. These cover sociodemographics, admission and death timing (hour, weekday, holidays), length of stay, causes of death by ICD chapter, intent of injury and poisoning deaths, process delays against standards, avoidability, main delay, and death rates.

**Requires:** Python 3.9+, `pandas`, `numpy`, `matplotlib`. `scipy` is optional; without it the significance tests are skipped.

```bash
pip install pandas numpy matplotlib scipy

python scripts/analyze_deaths.py deaths_dataset.csv --out stats_output \
    --holidays tn_holidays.txt --discharges 2400 --admissions 2500 --title "December 2026"
```

| Argument | Meaning |
|---|---|
| `csv` | Dataset following `references/data-dictionary.md` |
| `--out` | Output folder (default `stats_output`) |
| `--holidays` | Text file, one `YYYY-MM-DD` per line (TN Government holidays) |
| `--discharges` | Total discharges including deaths, for gross and net death rates |
| `--admissions` | Total admissions in the period |
| `--title` | Period label for the report |

Output: `statistical_report.md`, `tables/*.csv`, `figures/*.png`. With fewer than 30 deaths, report results descriptively and do not over-read significance tests.

## Installation

**Claude Code**
```bash
# Windows PowerShell
Copy-Item -Recurse .\medical-death-audit "$env:USERPROFILE\.claude\skills\medical-death-audit"

# macOS / Linux
cp -r ./medical-death-audit ~/.claude/skills/medical-death-audit
```

**Claude (claude.ai / desktop app):** zip the `medical-death-audit` folder and upload it where you manage your skills in Claude's settings.

**Antigravity:** copy the folder into `~/.gemini/config/skills/` or a project's `.agents/skills/`.

## Caveats
- State proformas and Government Orders change. The skill never invents G.O. or circular numbers, and it marks state-specific formats "[verify current format]". Check them against the current Directorate of Medical Education instructions.
- Governance templates, the standards library and specialty modules mark uncertain items "[verify]"; adapt them to institutional protocol and current national proformas (MDSR, Child Death Review).
- De-identification is pattern-based and can miss names in free text; skim its output before sharing.
- Check the holiday list against the current TN Government gazette before working out due dates or holiday-admission statistics.
