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

## Workflow
1. **Intake check**: OCR quality, missing pages, de-identification.
2. **Clean and reconstruct** the record, building a timeline from admission to death.
3. **Tier 1 screen and categorisation**: death within 48 h, ICU, MLC, psychiatry and so on.
4. **Domain review A–Q** across medical, nursing, diagnostic and administrative care.
5. **Psychiatry / MHCA lens**: suicide, self-harm, delirium, capacity, referral.
6. **Cause of death and MCCD audit**: certified chain against a corrected chain, with ICD-10 and external cause codes.
7. **Grading**: Indian avoidability, Three Delays, SJR phases, Hogan 1–6, NCEPOD A–F.
8. **Root cause analysis** for Tier 3 cases.
9. **Learning points and actions**: an action plan with level, strength, owner, and a due date in working days (excluding Saturdays, Sundays and TN Government holidays).
10. **Report** in a fixed A–J structure.
11. **Dataset row**: one row per death (63 columns) for batch statistics.

## Report structure (Parts A–J)
| Part | Content |
|---|---|
| A | Summary sheet: key facts, verdict, top findings, top actions |
| B | Patient and admission particulars |
| C | Clinical course and intervals against standards |
| D | Analysis: Three Delays, gaps by phase of care, avoidable factors, MHCA lens, good practice |
| E | Cause of death, MCCD quality, medicolegal checks |
| F | Grading |
| G | Root cause analysis (Tier 3) |
| H | Recommendations, action plan (becomes the ATR), escalation |
| I | Reporting and compliance checklist |
| J | Verification and sign-off |

Annexures: full timeline, domain checklist A–Q, intake and OCR notes.

## Files
```text
medical-death-audit/
├── SKILL.md                          # workflow and rules the agent follows
├── README.md
├── assets/
│   ├── case-report-template.md       # per-case report, Parts A–J
│   ├── monthly-summary-template.md   # committee meeting summary + ATR
│   └── dataset-template.csv          # 63-column header, one row per death
├── references/
│   ├── framework.md                  # audit framework, grading scales, Indian/TN alignment
│   ├── data-dictionary.md            # definition and coding of every dataset column
│   └── ocr-and-case-sheet.md         # photographing, OCR and case-sheet anatomy
└── scripts/
    └── analyze_deaths.py             # batch statistics: tables + figures
```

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
- Check the holiday list against the current TN Government gazette before working out due dates or holiday-admission statistics.
