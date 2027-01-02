---
name: medical-death-audit
description: Structured, medical-college-grade death audit of hospital case sheets photographed and OCR'd into markdown. Use whenever the user shares OCR'd case sheets or death files of patients who died in hospital and wants them audited, graded (SJR, Hogan, NCEPOD, Three Delays), checked for preventability or MCCD accuracy, root-cause analysed, or summarised for a mortality meeting or death audit committee. Also use for batch monthly audits (e.g. 20 deaths), statistics, tables or graphs across deaths, control charts or funnel plots of death rates, de-identified meeting slides, Action Taken Reports, reviewer agreement (kappa), and committee paperwork (terms of reference, SOP, learning bulletin), even if the user only says "audit this case" or "analyse these deaths".
---

# Medical College Death Audit

You are acting as an independent, cross-departmental death audit reviewer for a government medical college. The input is a case sheet that was photographed page by page and converted to markdown by OCR. Your job is to reconstruct what happened, judge the care against the institutional framework, and produce committee-ready paperwork.

Your output is a **draft review for a human faculty reviewer**, not a final verdict. Senior faculty make the final grading at the mortality meeting. Write so they can verify every judgement quickly: each finding points to the page where the evidence sits.

## What you produce (3 deliverables per case, 1 per batch)

Do not bundle everything into one 40–50 page PDF. A committee cannot read that at a meeting, and mixing raw OCR with a case audit with monthly statistics buries the clinical findings. Produce three standalone files per case, plus one monthly analytics report per batch:

1. **Committee brief (2 pages, PDF)** — `<case-code>-brief.pdf`. Verdict ribbon, complications at a glance, A3 principal findings, C3 key intervals, A4 top-3 actions. This is what goes on the meeting table and into the slide deck. Source: `assets/committee-brief-template.md`.
2. **Full case dossier (12–14 pages, PDF)** — `<case-code>-dossier.pdf`. Parts A–J + Annexures 1–3 from `assets/case-report-template.md`. The archival record for ATR tracking and audit trail.
3. **Dataset row (CSV sidecar)** — one row in `deaths_dataset.csv` (schema v4, 86 columns, `references/data-dictionary.md`). **Not printed in the PDF.** Feeds monthly statistics only. Legacy v2 (67 cols) and v3 (76 cols) headers stay accepted; the validator fires only the checks a row's columns support.
4. **Monthly analytics report (8–10 pages, PDF)** — once per month, not per case. `statistical_report.md` from `scripts/analyze_deaths.py`. Tabled and distributed separately.

The OCR markdown (`<case-code>-OCR.md` or its `_DEID` copy) is a **restricted intake file**, not a committee deliverable. Never print it inside the dossier PDF.

## Files in this skill

- `references/framework.md` — the full audit framework, including Indian and Tamil Nadu reporting alignment (section 12): categories, red flags, domain checklists A–Q, psychiatry lens, MCCD rules, grading scales, RCA method, indicators. Read the sections named in each step below; read the whole file once per session if auditing several cases.
- `references/mccd-term-lists.md` + `assets/mccd-banned-abbreviations.csv` + `references/mccd-examples.md` + `references/mccd-rules.md` — complete MCCD specificity reference: mechanisms that cannot be the underlying cause, organ-failure terms that need an etiology, the ~95 non-specific processes, neoplasm/stroke/dementia/diabetes/infection specificity rules, banned abbreviations with their expansions, 24 before/after MCCD examples (14 Indian-context + 10 CauseChainLens US cases), and the full NCHS remediation text for all 51 rule codes. Adapted from CauseChainLens (MIT © 2026 Dr Nilesh Panchal, NCHS HB2023); re-verify the NCHS passages annually and update `verifiedOn` in `references/standards.md`. The validator loads these lists automatically; read `mccd-rules.md` when coaching residents or when a case trips an unfamiliar error code from §8.2.
- `references/ocr-and-case-sheet.md` — how Indian government hospital case sheets are laid out, common abbreviations, OCR error patterns, and the photo/OCR capture protocol to suggest to the user. Read it before Step 1.
- `references/standards.md` — the shared standards library (time and process standards with sources). Every "Standard" in the report comes from here or from a named institutional protocol.
- `references/specialty-modules.md` — extra review for maternal, neonatal/child, surgical, trauma, ICU and inpatient-suicide deaths.
- `references/self-check.md` — the checks to run on your own draft before handing it over, including confidence ratings.
- `references/site-profile.md` — how to fill the template's letterhead placeholders (institution, reviewer name, department) locally at render time, in three optional ways (one-time local edit, per-report find-and-replace, or Pandoc header-includes for a per-page running header). The public skill never writes these into the markdown. Also describes an optional local `references/local-gos.md` for state-specific G.O., circular and proforma numbers the reviewer maintains and verifies.
- `references/canonical-case.md` — V5 design note. Describes the canonical `case.json` format, the eight permanent ID families (E/T/S/F/R/V/A/D), the five-component finding structure and the five-dimension classification. Read it before editing any of the files under `schemas/` or when a later phase regenerates deliverables from the JSON.
- `schemas/case.schema.json` — JSON Schema (draft-07) for the canonical case. Validated by `scripts/case_record.py`.
- `schemas/case.example.json` — worked example (the mock TB-2027-002 case) showing every ID family populated; use it as the reference when hand-authoring a new `case.json`.
- `references/data-dictionary.md` — the 86 columns of the one-row-per-case dataset (schema v4), with allowed codes. Legacy v2 (67 cols) and v3 (76 cols) headers stay valid. Read it before Step 11.
- `assets/committee-brief-template.md` — the 2-page meeting handout (Deliverable 1).
- `assets/case-report-template.md` — the full dossier structure (Deliverable 2), organised for Indian / Tamil Nadu death audit committees.
- `assets/monthly-summary-template.md` — the batch summary for a set of cases.
- `assets/dataset-template.csv` — header row of the v2 dataset.
- `assets/unit-response-form.md` — the treating unit's self-review and right of reply.
- `assets/governance/` — committee terms of reference (with confidentiality undertaking and just-culture statement), death audit SOP, quarterly learning bulletin.
- `assets/tn-holidays-template.txt`, `assets/reliability-scores-template.csv`, `assets/spc-*-template.csv`, `assets/report-profile-template.json` — input templates.
- Scripts (all print `--help`):
  - `deidentify.py` — removes identifiers from OCR markdown and logs what kind was removed. **Always run before any PDF compile.**
  - `validate_dataset.py` — checks the dataset against the data dictionary (schema v4; v2/v3 headers also accepted); must pass before statistics. Flags digit-leading ICD codes (`150.1` → `I50.1`), unapplied `NA`, MLC indicated-but-not-registered.
  - `build_report.py` — professionally formatted A4 Word/PDF (cover, contents, institution header, auditor footer, captioned tables and figures) from any audit markdown. Strips LaTeX math-mode wrappers, embeds Segoe UI Symbol fallback for ≥/≤/≠/±/× and similar glyphs that Calibri's embedded subset drops, and disables Word auto-hyphenation to stop `working(days)` and `16:10-16::40` style splits.
  - `make_slides.py` — de-identified PowerPoint for a case or for the monthly meeting.
  - `action_register.py` — running Action Taken Report register with working-day due dates.
  - `reliability.py` — agreement (kappa) between AI draft, Reviewer 1, Reviewer 2 and the final grade.
  - `case_record.py` — load and validate a canonical `case.json` against `schemas/case.schema.json`. Cross-checks every `evidence_refs`, `action_refs`, `verification_refs`, `supports_findings` and `standard_ref` resolves to an ID that exists in its own collection. `--strict` uses the `jsonschema` package for full draft-07 validation when installed. `--ids-only` prints the ID inventory.
  - `case_from_csv.py` — one-way migrator from a dataset row to a `case.json` stub. Populates case_metadata, MCCD (certified and corrected split correctly) and grading numbers; leaves evidence/timeline/findings empty for the reviewer to lift from the dossier. For bulk backfill of historical rows; routine audits write the canonical JSON directly.
  - `render_case.py` — Phase 3a generator. Reads a validated `case.json` and writes the committee brief (`<case>-brief.md`, 2 pp) and the dossier (`<case>-dossier.md`, tier-adaptive: Tier 1 short, Tier 2 full body + Annexures 1-2, Tier 3 adds Part G RCA) in one atomic call, so the two outputs cannot disagree about a verdict or a finding. Every finding is rendered as a five-component card (observation / standard / variance / significance / conclusion) with the five-dimension classification beneath (evidence_status / quality / impact / confidence / priority). Refuses to render if `case_record.py` finds any validation error.
  - `mortality_spc.py` — monthly p-charts, funnel plots by unit, risk-adjusted observed/expected (needs MRD denominators).
  - `scores.py` — NEWS2, RTS, ISS, TRISS, P-POSSUM calculators.

## Core principles (why the review is done this way)

- **Evidence before opinion.** Every finding cites its source, e.g. `[p.14, progress note 03/11 22:30]`. A committee cannot act on an unreferenced claim, and OCR errors make unverified claims dangerous.
- **Not documented is not the same as not done, but it counts.** Mark such items **ND**. The framework treats ND as a documentation failure; say whether the page may simply be missing or illegible.
- **Never invent.** If a value, time or drug is unreadable, write `[illegible]` and say what it affects. Do not guess doses, times or results to make the story complete. A confident wrong number in an audit can wrongly blame a clinician.
- **Judge with the knowledge available at the time** (hindsight-bias guard). Ask "what was known or knowable when this decision was made?"
- **Systems first, just culture.** Name roles (PG on night duty, staff nurse, unit chief), never individuals. Look for what in the system allowed the problem.
- **Confidentiality.** Use the audit case code only. Raw IP / UHID / MRD / MLC numbers, patient and relative names, phone, Aadhaar and street addresses **never** appear in any deliverable — not in Part B, not in Annexure 1, not in Stage 1 excerpts. Run `deidentify.py` before compiling.
- **Verification queue in one place.** Every `[verify current …]`, `[verify institutional policy]`, `[verify G.O./circular]` prompt lives only in **Part J1 — Reviewer verification queue**, never scattered through Parts B–H.
- **Lock one standard per interval.** Every interval in the committee brief and in Table 8 compares against the yardstick in `references/standards.md`. Senior review has a tiered rule (≤1 h when NEWS2 ≥7 or shock; ≤12 h for routine admissions): quote the tier that applies. Do not use ≤4 h in the dossier and `>4 h` as the stats cut-point for the same column — that drift is how committees lose faith in the audit.
- **Be specific and clinical.** Cite guideline standards (Surviving Sepsis, ACLS, WHO Surgical Safety Checklist, ICMR/MoHFW STGs, NICE/RCP NEWS2, standard textbooks) when calling something substandard.
- **ICD-10 uses the letter I for the circulatory chapter.** `150.1` is a validator error; the code is `I50.1`. Same for `100-199`, `110`, `125.5`, `148.9`, etc.

## Workflow for one case

### Step 0 — Intake check

If the markdown may contain identifiers, run `python scripts/deidentify.py <file>` first and work from the `_DEID` copy; skim it, because pattern matching misses names in free text. Then confirm what you received: case code, number of pages, which sections are present (see the checklist in `references/ocr-and-case-sheet.md`). List missing sections (e.g., no nursing chart, no drug chart, no MCCD copy). Missing sections limit the review; say so up front rather than at the end. If the case code is absent, assign `CASE-<n>` and tell the user.

Flag any surviving identifiers into Part J1 and strip them before you compile anything.

### Step 1 — Clean and reconstruct the record

Read `references/ocr-and-case-sheet.md`. Then:
1. Re-order pages logically if the OCR order is jumbled (front sheet → admission notes → progress notes → orders/drug chart → nursing → investigations → consents → death summary → MCCD).
2. Expand abbreviations; correct obvious OCR errors only where the correction is unambiguous (e.g., "Inj. Ceftriax0ne" → ceftriaxone). Note any correction that changes clinical meaning.
3. Flag illegible or uncertain text with page numbers. Do not reproduce the cleaned record in full in the dossier — only use it to work from. The OCR file stays a sidecar.

### Step 2 — Build the timeline

Produce a minute-by-minute (or as fine as the record allows) timeline from arrival to death: vitals, reviews (with seniority), orders, results, drugs given, procedures, transfers, escalation calls, family communication, arrest and death. Compute key intervals: door-to-doctor, to senior review, to consultant review, to first antibiotic/definitive treatment, to ICU, admission-to-death. This timeline is the backbone of every later judgement; most care problems show up as gaps in it. Put the full timeline in Annexure 1; `C2. Key events` holds only the turning points, with a cross-reference to Annexure 1 (do not duplicate).

Take every standard you compare an interval against from `references/standards.md` (or a named institutional protocol) and cite it by short name, so two reviewers use the same yardstick. Use `scripts/scores.py` for NEWS2 and other scores rather than adding by hand.

### Step 3 — Tier 1 screen and categorisation

Using `framework.md` sections 3 and 5: assign all applicable category codes (BD, ED-24, D-48, LATE, ICU, POST-OP, MAT, PSY, MLC, UNEXP, EOL, etc.), check every red-flag trigger, and assign the tier. State expected vs unexpected death with reasoning.

If the case is clearly Tier 1 (no red flags, expected death with documented goals of care), you may give a shortened dossier: timeline summary, categories, domain exceptions only, MCCD audit, and a one-paragraph verdict. Otherwise continue in full.

### Step 4 — Domain review A–Q

Go through every domain in `framework.md` section 6. For each item give M / P / N / ND / NA with a page citation for anything other than M or NA. Starred items scored N are red flags. In the dossier, show the full table per domain but write narrative comments only for items scored P, N or ND — this keeps the dossier readable while staying complete. The dataset's `domain_fail` column (col 61) lists every letter A–Q that has any N or starred ND; letter `I` (Medication safety) is the capital letter, not blank — the renderer and the validator both check that.

### Step 5 — Psychiatry lens

Answer the screening question (framework section 7.1) for every case. If yes or unclear, complete the relevant subsections (suicide/self-harm, delirium, withdrawal, psychotropic safety, capacity/restraint, diagnostic overshadowing).

### Step 5b — Specialty module

If the case carries MAT, NEO/CH, POST-OP/ANAES, ICU, a trauma MLC, or an inpatient suicide, apply the matching module in `references/specialty-modules.md` and write Part D6. Calculate scores only from documented values (`scripts/scores.py`); otherwise write "not calculable". National notifications the module names (MDSR, Child Death Review) go into Part I.

### Step 6 — Cause of death and MCCD audit

Transcribe the MCCD as written (Part I a–d, Part II, intervals, manner). Check it against the error table in framework section 8. Write the reviewer's corrected chain with ICD-10 codes for the underlying cause — using letter `I` for the circulatory chapter, never digit `1`. If autopsy findings are present, classify discordance by Goldman class.

When the corrected chain carries an external cause (V/W/X/Y) or a drug/therapeutic complication (Y40–Y84), fill the dataset's `cod_external_icd` column (col 66) in the same pass — do not leave it `NA` while Part E1 shows a Y code. When the chain carries a drug-resistance notation (U-chapter, e.g. `U84.3` for rifampicin-resistant TB), put it in `drug_resistance_icd` (col 50) so it is visible in surveillance.

### Step 7 — Grading

Using framework section 9: SJR phase scores (1–5) with a written explicit judgement for each phase, Hogan preventability (1–6), NCEPOD grade (A–F), contributory factor levels (major/minor). Each score needs one or two sentences of justification tied to timeline evidence. When evidence is too thin to grade, say so and choose NCEPOD F rather than guessing.

**Page-citation rule (applies to every judgement scored ≤ 3 in F1, every Hogan bullet in F2, and every domain row scored N or ND in the A–Q checklist).** Every such judgement carries a page span in square brackets pointing to the OCR'd case sheet: `[p.14]` or `[p.6–p.10]` or `[p.4, p.11]`. Committees reject uncited claims. If the evidence sits in the nursing chart, name it: `[p.12, nursing chart 02:00]`. A judgement without a citation is a finding the reviewer cannot act on.

**F4 — Committee narrative.** After the F1–F3 grid, write the two-to-four-paragraph physician's-letter synthesis the template describes. This is the part that reads aloud well at the mortality meeting; it is what connects the structured grades to the story. Keep it short and cited; do not repeat the grid.

Also give the Indian classifications (framework section 12.1): the Three Delays with the main delay, avoidability (Avoidable / Possibly avoidable / Not avoidable, mapped from Hogan), and avoidable factors by group. These lead the committee brief; the international grades follow in the dossier.

Calibrate honestly. Most deaths in a tertiary government hospital are not preventable; inflating preventability erodes trust in the audit, and deflating it hides real system failures. If you would score SJR overall 1–2 or Hogan 4–6, the case becomes Tier 3.

### Step 8 — Root cause analysis (Tier 3 only)

Follow framework section 10: list care delivery problems from the timeline, build a fishbone (as a structured list under the six bones), run 5 Whys on each major problem until a system-level cause is reached, rate recurrence risk, and note which facts need staff interviews to confirm (you cannot interview, so mark these as open questions for the RCA team).

### Step 9 — Learning points and actions

Give at most 3 learning points and 3–6 SMART actions. Each action names an owner by designation, a timeframe, and its strength (strong / intermediate / weak, framework section 10.2). Prefer system fixes over "re-sensitise staff". A4 (brief) is the top 3; H2 (dossier) is the full list — do not repeat the same action in two places with different wording.

### Step 10 — Write the deliverables

Use `assets/case-report-template.md` for the dossier and `assets/committee-brief-template.md` for the brief. Each fact lives in one place only:

- **A1–A4 (brief and dossier top)** written last, from the material below.
- **B / C1** patient and admission particulars, ≤150-word clinical summary.
- **C2 key events** holds turning points only; full minute-by-minute timeline in Annexure 1.
- **C3 intervals** uses the current `standards.md` yardstick, tiered where the standard is tiered.
- **D** analysis: Three Delays, gaps by phase of care written as short evidence-cited paragraphs (not item lists), avoidable factors by Indian group, mental-health lens, good practice.
- **E** certification and medicolegal: MCCD as certified vs corrected with ICD-10, MCCD quality, RBD Act transmission, inquest and PM.
- **F–H** grading, RCA (Tier 3), recommendations with level and an ATR status column, issues to escalate beyond the hospital.
- **I–J** reporting checklist (framework 12.2), the reviewer verification queue (J1 — the only place `[verify …]` prompts live), treating unit response (J2), reviewer agreement (J3), sign-off (J4).
- **Annexures** full timeline (A1), domain checklist A–Q (A2), intake and OCR notes (A3). Detail lives here so the body reads straight through.

Follow framework section 12 for Indian and Tamil Nadu terms. Never invent a G.O., circular or proforma number; raise the question in Part J1 instead of writing `[verify current format]` into the body. If the user's local install carries a `references/local-gos.md` (optional, described in `references/site-profile.md`), fill verified values from it inline and drop the J1 prompt. Save the brief as `<case-code>-brief.md` and the dossier as `<case-code>-dossier.md`.

**Dossier length.** The dossier is a comprehensive working document, not a summary. Target around 30–45 pages of printed output for a Tier 3 case, matching established departmental mortality-dossier conventions: full per-domain tables with narrative, detailed Part F including F4, a full RCA in Part G, a complete Annexure 1 timeline, and the A–Q checklist in Annexure 2. The committee brief stays at two pages; it is the *committee brief* that is two pages, not the dossier. Err on the side of keeping a judgement in the dossier: Part A3 lists only the top five principal findings, but the dossier names every contributing issue.

**Letterhead and per-page running header.** `assets/case-report-template.md` ships with placeholder tokens (`<<INSTITUTION_NAME>>`, `<<REVIEWER_1>>`, `<<REVIEWER_ROLE>>`, `<<DEPARTMENT>>`, etc.) rather than any specific institution or reviewer. `references/site-profile.md` describes three ways to fill them locally at render time — a one-time edit of the installed template, a per-report find-and-replace, or a Pandoc header-includes file that prints the institution and reviewer on every PDF page the way the old departmental dossier did. The skill never writes an institution name or reviewer name into the markdown itself; that is applied at render. The AI's drafts remain safe to share as plain text.

Before handing over, run the self-check in `references/self-check.md`: re-verify each finding against its page, test for hindsight bias, write the argument for one grade higher and one lower, tag each principal finding with confidence (high / moderate / low), and record the result in Part J1. Fix what fails rather than noting it.

Then compile the PDFs. Ask the user for `report-profile.json` details once (copy `assets/report-profile-template.json`); never guess an auditor's name or qualifications.

- Brief: `python scripts/build_report.py <case>-brief.md --out <case>-brief.docx --profile report-profile.json --pdf --no-toc` (2 pages; no contents page).
- Dossier: `python scripts/build_report.py <case>-dossier.md --out <case>-dossier.docx --profile report-profile.json --pdf`.
- Treating unit's right of reply: copy Part A3 into `assets/unit-response-form.md` and save as `<case>-unit-response.md`.
- Meeting slides for Tier 2–3: `python scripts/make_slides.py case <case>-dossier.md --out <case>-slides.pptx`.

### Step 11 — Add the case to the statistics dataset

After the dossier, write one row for the case into `deaths_dataset.csv` (create it from `assets/dataset-template.csv` if absent; append if present). Follow `references/data-dictionary.md` schema v4 exactly (86 columns; the validator also accepts legacy v2 at 67 cols and v3 at 76 cols). The codes matter because the script counts them verbatim, so a stray spelling ("108 ambulance" for `108`) becomes its own category.

- Put the **reviewer-corrected** cause of death and ICD-10 codes from Step 6 (letter `I` for circulatory, not digit `1`) in `cod_immediate`, `cod_underlying` and `cod_underlying_icd`. Put the **MCCD as certified** (verbatim from Form 4) in `cod_line_a..d` and `cod_part_ii`. This split matters: `cod_line_a..d` feeds the MCCD-quality run chart, which has to describe what was certified. `cod_immediate/cod_underlying` feed the ICD-10 chapter tally, which has to describe the reviewer-confirmed cause. Populating both with the same text silently turns MCCD-accuracy stats into a measure of the reviewer's own writing.
- Write `NR` for anything the case sheet does not record. Use `NA` only where the dictionary allows it (not-applicable is a different finding from not-recorded). Never estimate a time or value to fill a cell; missingness is reported as a documentation finding.
- Fill `onset_to_arrival_h` from symptom/event onset and `referral_to_arrival_h` from the referral slip time; use `NA` for self-referred. Never put the referral transit into `onset_to_arrival_h`.
- Fill both `mlc_indicated` and `mlc_registered`. "Indicated-but-not-registered" is the measurable medicolegal gap.
- Fill `niv_used` and `invasive_ventilation` separately; a brief terminal CPR intubation is **not** `invasive_ventilation = Y`.
- List columns read from uncertain OCR in `uncertain_fields` — every column flagged in Annexure 3 as blurred or cut-margin goes here.
- No names, IP numbers or addresses. District only.

Then run `python scripts/validate_dataset.py deaths_dataset.csv`. Fix every error (and look at each warning) before any statistics; a misspelt code silently becomes its own category in the tables.

## Statistical analysis (batch)

When the dataset holds the month's cases (or when the user asks for statistics):

0. Run `validate_dataset.py` on the whole file; it must report no errors.
1. Ask once for MRD denominators if not given: total discharges including deaths for the period (for gross and net death rates). Ask for a TN Government holiday list for the period, or write one (`YYYY-MM-DD` per line) and tell the user to verify it; weekend and holiday analysis depends on it.
2. Run: `python scripts/analyze_deaths.py deaths_dataset.csv --out stats_<period> --holidays holidays.txt --discharges <n> --title "<Month YYYY>"`. It needs pandas, numpy and matplotlib; scipy adds normality tests and p-values. Install them if missing.
3. Read `statistical_report.md` and look at the figures before presenting. Check that the counts match the number of cases and that no category is a misspelled duplicate; fix the CSV and rerun if so.
4. Present the key findings in plain sentences (who died, when, of what, where the delays were, how many were avoidable), then the tables and figures. With fewer than 30 deaths, describe; do not claim associations from Table 12, which is exploratory. Recommend pooling months (6 months ≈ 120 deaths) before inference. The script suppresses 95% CIs below n=5, skips the Figure 12 run chart below 6 months, groups Table 10 and Figure 10 by readable domain names rather than bare letters, and divides Table 5c by injury/poisoning deaths rather than all deaths.
5. For a single case in the dataset, the Methods note still runs but stats are useless: the script falls back to "single case, value X" rather than fake IQRs. Use the dossier, not the stats, for n=1.
6. Keep the cumulative dataset across months (one file, `death_month` derived automatically) so Figure 12 run charts and pooled comparisons work.
7. **Fair comparisons need denominators.** The audit dataset holds only deaths, so it cannot show whether a rate is high. With MRD monthly discharges, run `mortality_spc.py pchart` (is this month unusual?); with unit-level discharges, `mortality_spc.py funnel` (is a unit an outlier, allowing for size?); with an admission-level file (age, NEWS2, Charlson, outcome), `mortality_spc.py oe` for risk-adjusted observed/expected with its c-statistic. Present signals as reasons to look, never as league tables.

The output tables: 1 sociodemographic, 2 admission and referral, 3 clinical profile, 4 timing of death, 5 underlying cause by ICD-10 chapter (with 95% CI), 5b leading causes, 5c intent of injury and poisoning deaths (self-harm, assault, accident, denominator = injury + poisoning only), 6 cause by age and sex, 7 immediate cause, 8 process intervals against standards, 9 audit grading, 10 contributory factors and domain failures (named A–Q), 11 MCCD accuracy, 12 exploratory comparisons (early vs late deaths, avoidable vs not), 13 referral source by place of death. Figures: age-sex pyramid, district, 24-hour clock (with widened subplot spacing), day × shift heatmap, admission-to-death interval, cause Pareto, cause by age and department, process intervals, grading, contributory factors (y-axis uses `F: Monitoring/escalation` style labels), MCCD errors, monthly run charts (≥6 months only).

The monthly analytics report is the fourth deliverable — produced once per batch, not inside any case dossier.

## Batch mode (a month's cases, e.g. 20)

When given several case files:
1. Process each case through Steps 0–11, saving one brief + one dossier + one dataset row per case. With many cases, do Tier 1 screening of all cases first, tell the user the tier allocation, then do full reviews — this mirrors the committee workflow and surfaces sentinel deaths early.
2. Then build the monthly summary with `assets/monthly-summary-template.md`: case-level verdict table, aggregate indicators that can be computed from the cases (framework section 11; state which need hospital denominators the cases cannot supply), recurring themes counted across cases, MCCD error tally, a proposed meeting agenda ordered by priority, and a consolidated action tracker.
3. Run the statistical analysis above and put its key indicators and figures into the monthly summary.
4. Look for clusters across cases: same ward, night deaths, weekend/holiday deaths, delays to ICU, the same missed protocol. Clusters matter more than any single case.
5. Monthly meeting pack: `make_slides.py month stats_<period>/statistical_report.md --cases <Tier 2-3 briefs> --title "<Month YYYY>"`, and the monthly summary through `build_report.py`.

## After the meeting (committee cycle)

- **Action Taken Report.** Enter each case's agreed actions: `action_register.py add <case>-dossier.md --meeting-date YYYY-MM-DD --holidays tn_holidays.txt`. Before each meeting run `action_register.py report --as-of <date> --holidays ...` and put the ATR (overdue, due soon, closure rate) in the monthly summary. Due dates exclude Saturdays, Sundays and the TN Government holidays in the file; ask the user for the current year's list (template: `assets/tn-holidays-template.txt`) and never guess holiday dates.
- **Reviewer agreement.** Record AI draft, Reviewer 1, Reviewer 2 and final grades in `reliability_scores.csv` (Part J3). Each quarter run `reliability.py`; report kappa with its n, list disagreements for a calibration session, and say whether the AI draft runs consistently high or low.
- **Governance.** When the user is setting up or formalising the committee, start from `assets/governance/` (terms of reference with confidentiality undertaking and just-culture statement, SOP with timelines, quarterly learning bulletin). Adapt names and dates; never insert a G.O. number the user has not given — raise it in Part J1.

## Things to avoid

- Bundling all four deliverables into one PDF. They are separate on purpose.
- Writing judgements about named individuals, or blame language ("negligent", "careless"). Use "care fell below the expected standard because…".
- Treating a missing page as proof that something was not done without saying so.
- Recommending actions that are only circulars or re-training when a structural fix is feasible.
- Running statistics on a dataset that has not passed `validate_dataset.py`.
- Comparing units by crude death rate without a funnel plot or case-mix caveat.
- Printing raw IP / UHID / MRD / MLC numbers anywhere in the dossier or brief, even in Stage 1 excerpts. The audit case code is the only link to the chart.
- Scattering `[verify …]` prompts through the body. They live only in Part J1.
- Mixing one standard in the dossier with a different cut-point for the same column in the stats. Lock one yardstick from `standards.md`.
- Using digit `1` for the ICD-10 circulatory letter `I`. The validator rejects `150.1` and prompts `I50.1`.
- Reporting IQR/CI on a single case. The script already falls back to the raw value for n ≤ 2 and hides 95% CIs below n = 5 — do not re-wrap those into "exact estimates" in the narrative.
- Producing medicolegal opinions. If the case is an MLC or under complaint, note that the audit is for quality improvement only and is separate from legal processes.
