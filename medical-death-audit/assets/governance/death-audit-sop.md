# Standard Operating Procedure — Death Audit

**[Name of Government Medical College Hospital]** · SOP No. [ ] · Version [1.0] · Effective [ ] · Review [ ]
Owner: Member Secretary, Death Audit Committee

> Template. Times are working days (excluding Saturdays, Sundays and Tamil Nadu Government holidays) unless stated.

## 1. Purpose and scope

How every in-hospital death is notified, documented, reviewed, graded, discussed, acted on and reported. Applies to all departments.

## 2. Responsibilities

| Role | Responsibility |
| --- | --- |
| Treating PG / unit | Death declaration, MCCD, death summary, MLC intimation when required, case sheet to MRD within 24 h, unit self-review |
| Medical Records Officer | Death register, case sheet completeness check, de-identified copy and audit case code, monthly MRD denominators |
| Member Secretary | Allocation to reviewers, timelines, action register, minutes, returns |
| Reviewers 1 and 2 (other departments) | Independent review and grading using the institutional framework |
| Treating unit chief | Written response to draft findings within 5 working days |
| Death Audit Committee | Final grading, actions, escalation, indicators |
| Medical Superintendent | Sentinel event notification, medicolegal advice, action ownership at hospital level |

## 3. Procedure and timeline

| Day | Step | By | Output |
| --- | --- | --- | --- |
| 0 | Death declared; MCCD; MLC intimation if injury, poisoning, suspicious, custodial or in-hospital injury; sentinel events reported to MS within 24 h | Treating unit | MCCD, death summary, incident report |
| 0–1 | Case sheet to MRD; completeness check; audit case code assigned; identifiers covered before photography | MRD | Case file, code |
| 1–3 | Case sheet photographed page by page and OCR'd; `deidentify.py` run and output checked | MRD / Member Secretary | De-identified markdown |
| 1–3 | Unit self-review (Part 1 of the Unit response form) | Treating unit | Self-review |
| 3–7 | Tier 1 screen of every death (red flags, categories, MCCD check) | Reviewer 1 (AI-assisted draft permitted) | Tier allocation |
| 7–14 | Tier 2 structured review: timeline, domains A–Q, mental health lens, specialty module, MCCD audit, grading; dataset row; `validate_dataset.py` | Reviewers 1 and 2, independently | Draft report, grades |
| 14 | Draft findings (Part A3) sent to treating unit | Member Secretary | Unit response form |
| 14–19 | Unit written response | Treating unit chief | Response |
| 14–21 | Tier 3 root cause analysis for sentinel events and SJR 1–2 / Hogan 4–6, with staff interviews | RCA team | RCA, actions |
| ≤30 calendar days | Mortality meeting: presentation (slides), unit response heard, grades confirmed, actions agreed | Committee | Minutes, final report |
| Meeting + 5 | Minutes circulated; actions entered in register (`action_register.py add`) | Member Secretary | Register |
| Monthly | Statistics (`analyze_deaths.py`), control charts (`mortality_spc.py`), Action Taken Report (`action_register.py report`), monthly return to Directorate | Member Secretary | Monthly pack |
| Quarterly | Inter-rater agreement (`reliability.py`); learning bulletin; indicator report to quality committee | Convenor | Reports |
| Annually | Annual report; review of SOP, standards library and templates | Committee | Annual report |

## 4. Tier criteria

As in the framework (sections 3 and 5): Tier 1 all deaths; Tier 2 any red flag, unexpected, ICU, peri-operative, psychiatric dimension, young deaths; Tier 3 sentinel events, SJR overall 1–2 or Hogan 4–6.

## 5. Quality checks

- Two independent reviewers grade before seeing each other's scores; disagreements resolved at the meeting and logged.
- Every finding cites a page; the self-check (references/self-check.md) is completed before the draft is circulated.
- The dataset passes `validate_dataset.py` with no errors before statistics are produced.
- Each action has an owner by designation, a level, a strength and a due date in working days.

## 6. Indicators and targets

| Indicator | Target |
| --- | --- |
| Deaths reviewed within 30 days | 100% |
| MCCD with no major error | >90% |
| Actions closed on time | >80% |
| Strong or intermediate actions | >60% of actions |
| Treating unit responses received on time | >90% |
| Reviewer agreement on avoidability (kappa) | ≥0.6 |

## 7. Records and confidentiality

As in the Terms of Reference. De-identified material only leaves the MRD.

## 8. Related documents

Terms of Reference; Unit response form; case report template; monthly summary template; standards library; specialty modules; learning bulletin template.
