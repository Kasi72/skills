# DEATH AUDIT REPORT

<!-- PER-PAGE LETTERHEAD.
The block below is the cover-page letterhead. For a multi-page PDF that
repeats it on every page (matching the old departmental dossier style),
fill the placeholders in `references/site-profile.md` and render with
one of the methods described there (Pandoc with a header-includes file,
browser print with an `@page` CSS rule, or a word-processor master
page). The AUDIT-BY line is deliberately separate so it prints in the
running footer, once per page, not here.
-->

**<<INSTITUTION_NAME>>**
**Death Audit Report — Case <<CASE_CODE>>**
<<INSTITUTION_LOCATION>>
Death Audit Committee

| Audit case code | Date of death | Date of review | Mortality meeting no. / date | Review tier |
| --- | --- | --- | --- | --- |
| <<CASE_CODE>> | <<DATE_OF_DEATH>> | <<DATE_OF_REVIEW>> | <<MEETING_NO>> | <<TIER>> |

| Reviewer 1 (designation, dept) | Reviewer 2 (designation, dept) | Treating unit |
| --- | --- | --- |
| <<REVIEWER_1>> | <<REVIEWER_2>> | <<TREATING_UNIT>> — not a reviewer |

> **Confidential — for quality improvement only.** This report is a peer review document prepared for the institutional Death Audit Committee. It is not a medicolegal opinion, is not to be used for disciplinary action against individuals, and is separate from police, inquest and court processes. Patient identifiers are replaced by the audit case code.

<!-- RUNNING-FOOTER CONTENT (repeated on every PDF page by Pandoc/print CSS).
Do not delete these comments. The renderer reads them.

FOOTER-LEFT:  <<INSTITUTION_NAME>> · Death Audit Report — Case <<CASE_CODE>>
FOOTER-CENTER: Page <<page>> of <<total>>
FOOTER-RIGHT: Confidential — quality improvement only · Fictional / Real case (delete one)

HEADER-LEFT:  Audit by <<REVIEWER_1>> — <<REVIEWER_ROLE>>, <<DEPARTMENT>>
HEADER-RIGHT: <<DATE_OF_REVIEW>>
-->

---

---

## PART A — SUMMARY SHEET

*One page. Everything the committee and the monthly return to the Directorate need.*

### A1. Key facts

| Item | Entry |
| --- | --- |
| Age band / sex | |
| Department / unit / place of death | |
| Referred from / mode of arrival | [PHC / GH / private / self] · [108 / other] |
| Admitted (date, time, day) | [DD/MM/YYYY HH:MM, day; weekend / TN Government holiday?] |
| Died (date, time, day) | |
| Admission-to-death interval | [h] · [<24 h / 24–48 h / >48 h] |
| Final diagnosis | |
| MLC indicated / registered / post-mortem | [Y/N indicated] · [Y/N registered] · [done / report awaited / not done] |
| Insurance | [CMCHIS-PMJAY / none / not recorded] |
| Category codes | [framework 3.1] |

> **No raw identifiers.** Do not paste IP / UHID / MRD / MLC numbers, patient or relative names, phone, Aadhaar or addresses anywhere in the report, Annexure 1 included. Everything has been (or must be) run through `scripts/deidentify.py` before compilation; the audit case code is the only link to the chart. Record a missed raw identifier as a finding in Part J1 and strip it.

### A2. Audit verdict

| Classification | Result |
| --- | --- |
| **Avoidability (Indian classification)** | **[Avoidable / Possibly avoidable / Not avoidable]** |
| Expected or unexpected death | |
| Main delay (Three Delays model) | [Delay 1 / 2 / 3a / 3b / none] |
| Main avoidable factor group | [Patient-family / Provider / Health system–facility / Health system–referral / Administrative] |
| Quality of care — SJR overall (1–5) | |
| Preventability — Hogan (1–6) | |
| NCEPOD grade (A–F) | |
| MCCD | [Correct / Minor errors only / Major error] |
| Review tier | |

### A3. Principal findings (maximum 5, in order of impact)

1. [Finding — evidence page] *(confidence: high / moderate / low — see references/self-check.md)*

### A4. Priority actions (maximum 3; full list in Part H)

1. [Action — owner — due date]

---

## PART B — PATIENT AND ADMISSION PARTICULARS

| Item | Entry | Source |
| --- | --- | --- |
| Age band / sex | | |
| District / rural or urban | [district only] | |
| Occupation / education / marital status | | |
| Insurance | | |
| Attender present | | |
| Date-time of illness onset or event | | |
| Facilities visited before this hospital | [facility, date-time, treatment given] | |
| Referral slip | [present / absent; diagnosis; treatment given; accompanied by health worker Y/N] | |
| Mode of arrival | | |
| Arrival date-time / triage category / time triaged | | |
| Admitting unit / ward / bed type | | |
| Provisional diagnosis | | |
| Comorbidities / Charlson index | | |
| Arrival vitals / GCS / NEWS2 | | |
| MLC indicated / registered / police intimation time | [Indicated Y/N · Registered Y/N · time] | |
| Case sheet received | [pages; missing pages or sections] | |
| OCR quality | [Good / Fair / Poor — notes] | |

---

## PART C — CLINICAL COURSE

### C1. Summary (≤150 words)

[Presenting problem, course, key turning points, final diagnosis.]

### C2. Key events

*The turning points only. Full timeline in Annexure 1.*

| Date-time | Event | By (role) | Source |
| --- | --- | --- | --- |
| | | | [p.] |

### C3. Key intervals against standards

| Interval | Observed | Standard | Met? |
| --- | --- | --- | --- |
| Onset to arrival | | — | |
| Door-to-doctor | | ≤10 min | |
| Door-to-senior bedside review (Asst Prof or above) | | ≤4 h | |
| Admission-to-consultant review | | ≤24 h | |
| Time to definitive treatment / antidote | | [condition-specific] | |
| Sepsis recognition to first antibiotic | | ≤1 h | |
| ICU request to bed | | — | |
| [Other relevant] | | | |

---

## PART D — ANALYSIS

### D1. Three Delays

| Delay | Present? | Evidence |
| --- | --- | --- |
| Delay 1 — deciding to seek care | | |
| Delay 2 — reaching an appropriate facility (including referral) | | |
| Delay 3a — receiving care in casualty / emergency | | |
| Delay 3b — receiving adequate care in ward / ICU | | |

### D2. Gaps in care, by phase of care

*Narrative, evidence-cited. Draws on the domain checklist in Annexure 2. Each paragraph: what was expected, what happened, why it matters.*

**Admission and initial care (first 24 h)** —

**Ongoing care, monitoring and escalation** —

**Critical care and resuscitation** —

**Procedures / surgery / anaesthesia** — [or "Not applicable"]

**Medication, investigations, transfusion, infection control** —

**Communication, consent and end-of-life care** —

**Documentation** —

### D3. Avoidable factors

| Factor group | Factor | Major / minor | Evidence |
| --- | --- | --- | --- |
| Patient / family | | | |
| Provider (clinical decisions and skills) | | | |
| Health system — facility (drugs, equipment, beds, staff, diagnostics) | | | |
| Health system — referral and transport | | | |
| Administrative (policy, roster, supervision) | | | |

### D4. Mental health lens (Mental Healthcare Act 2017)

- Screening: [Yes / No / Unclear] — [reason]
- [If yes: self-harm management, psychiatry referral, Section 115 presumption of severe stress, capacity and consent, Section 97 restraint, delirium, withdrawal, psychotropic safety, family support and staff postvention]

### D5. Good practice to acknowledge

- [Finding — source]

### D6. Specialty module

*Only when a module in `references/specialty-modules.md` applies (MAT, NEO/CH, POST-OP/ANAES, trauma, ICU, inpatient suicide). Otherwise write "Not applicable".*

- Module applied and why:
- Extra data (from the case sheet; NR if not recorded):
- Score(s) with components, or "not calculable — [component] not recorded":
- Module checklist exceptions [page]:
- Module classification:
- External notifications required / done:

---

## PART E — CAUSE OF DEATH, CERTIFICATION AND MEDICOLEGAL PROCESS

### E1. MCCD (Form 4, RBD Act 1969 as amended 2023)

| Line | As certified | Interval | Reviewer's corrected chain | Interval | ICD-10 |
| --- | --- | --- | --- | --- | --- |
| I(a) Immediate cause | | | | | |
| I(b) Due to | | | | | |
| I(c) Due to | | | | | |
| I(d) Underlying cause | | | | | |
| II Other significant conditions | | | | | |
| Manner of death | | | | | [External cause code, if injury/poisoning] |
| Pregnancy status (women 15–49) | | | | | |

### E2. MCCD quality

| Check | Result |
| --- | --- |
| Major errors | [mode of dying as cause / wrong sequence / ill-defined underlying cause / multiple causes on one line / manner–MLC conflict] |
| Minor errors | [abbreviations / missing intervals / illegible or unsigned / no registration number / pregnancy status omitted] |
| Certified by (grade) and within 24 h | |
| Sent to Registrar (CRS) and copy to nearest relative (Section 10, RBD Amendment Act 2023) | [Documented / not documented] |

### E3. Medicolegal process

| Check | Result |
| --- | --- |
| MLC registered / police intimation time | |
| Inquest (BNSS 2023 Section 194; magistrate inquiry Section 196 where applicable) | |
| Post-mortem requested / done / report | |
| Autopsy concordance (Goldman class) | [class or "report awaited"] |
| Body handover documented | |

---

## PART F — GRADING

### F1. Structured Judgement Review by phase

| Phase (Structured Judgement Review) | Score (1–5) | Explicit judgement |
| --- | --- | --- |
| Admission and initial care | | |
| Ongoing care | | |
| Care during procedure | | |
| Peri-operative care | | |
| End-of-life care | | |
| **Overall** | | |

**Justifying each phase score.** Every phase scored ≤3 needs one to two sentences citing the page(s) or time(s) in the timeline that led to the score. Phases scored NA say why (no procedure, no EOL decision point, etc.). Do not leave a phase blank — `NA` with a one-line reason is an answer; blank is not.

SJR scale: 1 very poor · 2 poor · 3 adequate · 4 good · 5 excellent.

### F2. Hogan preventability — for / against

Use this structure to discipline the score and avoid inflating preventability. Write three concrete items each side, drawn from the timeline; the committee then sees what a realistic counterfactual would require.

| For preventability (a different system or decision would have saved or meaningfully delayed death) | Against preventability (unsalvageable factors at the time of the relevant decision) |
| --- | --- |
| 1. | 1. |
| 2. | 2. |
| 3. | 3. |

- **Hogan preventability [1–6]:** ___ · 1 definitely not preventable · 2 slight chance · 3 possibly preventable (<50 %) · 4 probably preventable (>50 %) · 5 strong chance · 6 definitely preventable.
- **Avoidability (Indian classification):** Hogan 1–2 Not avoidable · 3 Possibly avoidable · 4–6 Avoidable → ___
- **NCEPOD [A–F]:** ___ · A good practice · B room for improvement in clinical care · C organisational · D both · E less than satisfactory · F insufficient data.

### F3. Points for committee decision

Any grade where reviewers could reasonably differ, or where a phase was scored against a standard marked **[verify]** in `references/standards.md`. Committee signs off after discussing these.

### F4. Committee narrative (physician's-letter synthesis)

Two to four short paragraphs, written in the first person plural ("The Committee finds..."), that read the way a senior physician would read the case out at the mortality meeting. The purpose is to connect the grades in F1–F3 to the story in Parts C and D, so the structured scores do not stand alone.

Structure:

1. **What happened** (one paragraph) — the patient in one sentence; the hospital journey in one or two more, in plain clinical language, each clinical claim cited to its page: *"The patient was a 58-year-old woman with smear-positive pulmonary tuberculosis, type 2 diabetes mellitus and chronic kidney disease, who self-presented with four days of breathlessness and a NEWS2 of 11 [p.2]..."*.
2. **Where the care fell short** (one paragraph) — the two or three findings that drive the SJR overall and the Hogan score, each grounded in the timeline, named as system issues rather than individual failings.
3. **What is defensible** (one short paragraph) — advanced disease, patient factors, programmatic limits — the "against preventability" side, acknowledged.
4. **Committee recommendation in one sentence** — the single sentence a reviewer can read aloud when presenting the case at the mortality meeting.

This section is deliberately less structured than F1–F3. It is the bridge between the grading grid and the narrative, which committees read aloud more easily than tables.

---

## PART G — ROOT CAUSE ANALYSIS (Tier 3 only)

### G1. Care delivery problems
1. [date-time — deviation — source]

### G2. Contributory factors (fishbone)
- **Patient:**
- **People (staff):**
- **Process / protocol:**
- **Equipment / supplies / drugs:**
- **Environment:**
- **Organisation / management:**

### G3. 5 Whys (per major care delivery problem)

### G4. Recurrence risk
Likelihood [1–5] × Severity [1–5] = [ ] — [low / moderate / high]

### G5. Questions for the RCA team (staff interviews)
- [ ]

---

## PART H — RECOMMENDATIONS AND ACTION TAKEN REPORT

### H1. Learning points for teaching (maximum 3)
1.

### H2. Action plan

| No. | Level | Action | Strength | Responsible (designation) | Due (working days) | Evidence of completion | Status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | [Unit / Department / Hospital / District / State] | | [Strong / Intermediate / Weak] | | | | Open |

*Due dates count working days only, excluding Saturdays, Sundays and Tamil Nadu Government holidays. The Status column becomes the Action Taken Report at the next meeting.*

### H3. Issues for escalation beyond the hospital

- [e.g. PHC antidote stock to Deputy Director of Health Services; ventilator capacity to the Directorate]

---

## PART I — REPORTING AND COMPLIANCE CHECKLIST

| Requirement | Applies? | Done / due |
| --- | --- | --- |
| Death reviewed within 30 days (institutional audit policy; NQAS ME G6.1 death audit) | | |
| MCCD issued, sent to Registrar, copy to nearest relative | | |
| Maternal death — notified within 24 h; facility-based review (MDSR guidelines) | | |
| Neonatal / child death — child death review | | |
| Adverse drug reaction reported to PvPI | | |
| Healthcare-associated infection notified to infection control | | |
| Sentinel event reported to Medical Superintendent / Dean within 24 h | | |
| Included in monthly death audit return to the Directorate [verify current format] | | |
| Institutional Ethics Committee approval if used for teaching beyond the department or for publication | | |

---

## PART J — VERIFICATION, TREATING UNIT RESPONSE AND SIGN-OFF

### J1. Reviewer verification queue

All drafting prompts that read `[verify current ESC/ACC guidance]`, `[verify institutional policy]`, `[verify current G.O./circular]`, `[verify the current Makkalai Thedi Maruthuvam scheme]`, `[verify selection between codes]` etc. **live here only** — they must not be scattered through Parts B–H, where they break committee reading. When the draft needs one, write the question into the table below and leave the body text clean.

| # | Section | Question for the human reviewer | Evidence to check | Resolved |
| --- | --- | --- | --- | --- |
| 1 | [e.g. E1] | [e.g. choose between I25.2 and I25.5] | [p./guideline] | [Y/N, decided value] |

- [ ] Judgements that depend on uncertain OCR or a missing page — [page reference]
- Self-check done: [n] findings re-verified; [changes made]; moderate/low-confidence findings: [list]

### J2. Treating unit response (right of reply)

*Send `unit-response-form.md`, with Part A3 copied into it, to the treating unit chief. Record the reply here; do not rewrite the analysis above.*

| Item | Entry |
| --- | --- |
| Form sent / response due (5 working days) / received | [DD/MM/YYYY] / [DD/MM/YYYY] / [DD/MM/YYYY or not received] |
| Findings agreed | [nos.] |
| Findings disputed (unit's reason in brief) | [no. — reason] |
| Factual corrections accepted | [what changed, where] |
| Additional records supplied | [e.g. night nursing chart] |
| Committee decision on each dispute | [upheld / modified / withdrawn — reason] |

### J3. Reviewer agreement

| Grade | AI draft | Reviewer 1 | Reviewer 2 | Final (committee) |
| --- | --- | --- | --- | --- |
| Avoidability | | | | |
| Main delay | | | | |
| SJR overall | | | | |
| Hogan | | | | |
| NCEPOD | | | | |

*Reviewers grade independently before seeing each other's or the draft's scores. Record each in `reliability_scores.csv` for the quarterly agreement report.*

### J4. Sign-off

| Role | Name | Signature | Date |
| --- | --- | --- | --- |
| Reviewer 1 | | | |
| Reviewer 2 | | | |
| Head of Department (treating) — comments seen | | | |
| Convenor, Death Audit Committee | | | |
| Chairperson (Dean / Medical Superintendent) | | | |

---

## ANNEXURE 1 — FULL TIMELINE

| Date-time | Event | By (role) | Source |
| --- | --- | --- | --- |

## ANNEXURE 2 — DOMAIN CHECKLIST (A–Q)

| Domain | Scores (M / P / N / ND / NA) | ★ red flag | Comment |
| --- | --- | --- | --- |
| A Pre-hospital and referral | | | |
| B Triage and emergency | | | |
| C Assessment and diagnosis | | | |
| D Investigations | | | |
| E Treatment | | | |
| F Monitoring and escalation | | | |
| G Critical care and resuscitation | | | |
| H Surgery, anaesthesia, procedures | | | |
| I Medication safety | | | |
| J Transfusion | | | |
| K Infection prevention | | | |
| L Nursing care | | | |
| M Communication and consent | | | |
| N End-of-life care | | | |
| O System and resources | | | |
| P Documentation | | | |
| Q Death declaration and post-death | | | |

*M met · P partly met · N not met · ND not documented · NA not applicable · ★ red-flag item scored N*

## ANNEXURE 3 — RECORD INTAKE AND OCR NOTES

| Section (intake checklist) | Present / partial / absent | Pages |
| --- | --- | --- |

- OCR corrections that change clinical meaning:
- Illegible or uncertain values:
