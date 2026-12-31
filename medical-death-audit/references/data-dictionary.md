# Data dictionary for the deaths dataset (one row per case)

**Schema version 2 (Dec 2026).** 67 columns. v2 splits three v1 columns that drifted across case audits (`referral_delay_h`, `mlc`, `ventilated`) and adds `drug_resistance_icd`. Rename v1 files only after re-coding the split fields: do not simply copy a v1 value into both halves. Write one row per audited case into `deaths_dataset.csv` using exactly these column names, in this order (the header is in `assets/dataset-template.csv`). `scripts/analyze_deaths.py` and `scripts/validate_dataset.py` both read schema v2.

## Coding rules

- **Unknown / not documented:** write `NR` (not recorded). Never leave a cell blank and never guess. Missingness is itself a documentation finding.
- **Not applicable:** use `NA` for the few columns the dictionary allows it on (e.g. `referral_to_arrival_h` for a self-referral, `niv_used` for a brief ED death). `NA` is counted separately from `NR` in the completeness table, so do not use `NR` to mean "did not apply".
- **Yes/No fields:** `Y`, `N` or `NR` (and `NA` where the dictionary says).
- **Date-times:** `YYYY-MM-DD HH:MM`, 24-hour clock (convert from DD/MM/YY in the case sheet).
- **Multi-select fields:** values separated by `;` with no spaces, e.g. `DM;HTN;CKD`.
- **Numbers:** plain numbers, no units in the cell.
- **ICD-10 codes:** strict shape `^[A-Z][0-9]{2}(\.[0-9A-Z]{1,2})?$`. Circulatory codes use the letter **I** (I21.9, I50.1) not the digit **1** — the validator rejects `150.1` and suggests `I50.1`.
- **Uncertain OCR:** still enter the best reading, and list the column name in `uncertain_fields` (e.g. `death_datetime;to_antibiotic_h`). Whenever Annexure 3 of the report flags a missing or blurred page that touches a cell, list the column here too.
- **No identifiers:** no names, IP numbers, phone numbers or street addresses. District only.

## Columns

| # | Column | Allowed values / format | Notes |
| --- | --- | --- | --- |
| 1 | case_code | text | Audit code, e.g. 2026-12-07 |
| 2 | age_years | number | Use decimals for infants (0.25 = 3 months) |
| 3 | sex | M / F / TG / NR | |
| 4 | district | text / NR | District name only |
| 5 | residence | Rural / Urban / Semi-urban / NR | |
| 6 | occupation | Agriculture / Labourer / Homemaker / Student / Salaried / Business / Unemployed / Retired / Child / Other / NR | |
| 7 | education | Illiterate / Primary / Secondary / HigherSecondary / Graduate / NR | |
| 8 | marital_status | Single / Married / Widowed / Separated / NR | |
| 9 | insurance | CMCHIS / Other / None / NR | |
| 10 | adm_datetime | YYYY-MM-DD HH:MM / NR | Arrival time if admission time missing; note which in uncertain_fields |
| 11 | death_datetime | YYYY-MM-DD HH:MM / NR | |
| 12 | arrival_mode | 108 / PrivateAmbulance / OwnVehicle / Police / InterUnit / Other / NR | |
| 13 | referral_source | Self / PHC / CHC_GH / DistrictHQ / Private / OtherMCH / NR | |
| 14 | onset_to_arrival_h | number / NR / NA | Symptom onset (or event, e.g. fall, poisoning) to arrival at this hospital. `NA` when onset is genuinely unknown (e.g. found down with no witness). Do **not** use this to record the PHC-to-here transit — that is the next column |
| 15 | referral_to_arrival_h | number / NA / NR | PHC / private-clinic referral slip time to arrival here. `NA` for self-referred cases. Keeping transit separate stops onset time and transit time being mixed into one field |
| 16 | triage_category | Red / Yellow / Green / NR | |
| 17 | mlc_indicated | Y / N / NR | Was MLC indicated by the clinical picture (any V/W/X/Y injury, poisoning, custody, suspicious burn, OGSI etc.)? Independent of whether it was actually registered |
| 18 | mlc_registered | Y / N / NA / NR | Was an MLC number actually issued and police intimation sent? `NA` when not indicated. A `Y`/`N` combination of 17/18 produces a measurable "MLCs indicated but not registered" rate in the monthly summary |
| 19 | department | Medicine / Surgery / OG / Paediatrics / Neonatology / Orthopaedics / Neurology / Neurosurgery / Cardiology / Nephrology / Gastro / Pulmonology / Psychiatry / Emergency / Oncology / Haematology / Other | Admitting department. v2 adds Oncology and Haematology so oncology deaths stop spilling into "Other" |
| 20 | first_location | ED / Ward / ICU / HDU / LabourRoom / NR | |
| 21 | place_of_death | ED / Ward / ICU / HDU / OT / LabourRoom / NR | |
| 22 | comorbidities | `;` list of DM, HTN, CAD, CKD, CLD, COPD, Asthma, TB, HIV, Malignancy, Stroke, MentalIllness, SubstanceUse, Pregnancy, Other, None, NR | |
| 23 | charlson_index | number / NR | |
| 24 | sbp | number / NR | Arrival systolic BP |
| 25 | hr | number / NR | |
| 26 | rr | number / NR | |
| 27 | spo2 | number / NR | |
| 28 | gcs | 3–15 / NR | |
| 29 | news2_arrival | number / NR | Or MEOWS/PEWS for OG/paeds, note in uncertain_fields |
| 30 | door_to_doctor_min | number / NR | |
| 31 | to_senior_review_h | number / NR | Arrival to first **bedside** review by Assistant Professor or above. Phone advice does not count; note it in the report |
| 32 | to_consultant_h | number / NR | Arrival to first bedside review by unit chief / Associate Professor; NR if none before death |
| 33 | to_antibiotic_h | number / NA / NR | Hours from **sepsis recognition** (documented suspicion of infection or sepsis, or arrival if septic on arrival) to first antibiotic dose. NA if sepsis never suspected |
| 34 | icu_needed | Y / N / NR | |
| 35 | icu_admitted | Y / N / NR | |
| 36 | icu_refused_bed | Y / N / NR | ICU needed but no bed/ventilator |
| 37 | icu_wait_h | number / NA / NR | |
| 38 | niv_used | Y / N / NR | Any non-invasive ventilation (HFNC / BiPAP / CPAP) of ≥15 min |
| 39 | invasive_ventilation | Y / N / NR | True endotracheal intubation + mechanical ventilation. Intubation only for terminal CPR, without ventilator support, is **not** counted here — note it in the report |
| 40 | surgery_done | Emergency / Elective / N / NR | |
| 41 | escalation_missed | Y / N / NR | Abnormal vitals / NEWS2 trigger with no documented **bedside doctor review** within 1 h. A nurse informing a doctor, or phone advice, is not a response |
| 42 | tests_not_done | number / NR | Ordered-but-not-done + ordered-but-not-seen + indicated-but-never-ordered. Reconcile against Annexure 2 Domain D (`ND`/`N`) counts in the report |
| 43 | cpr_attempted | Y / N / NR | |
| 44 | dnar_documented | Y / N / NR | |
| 45 | cod_immediate | text | Reviewer-corrected I(a) |
| 46 | cod_immediate_icd | ICD-10 code / NR | e.g. R57.2 |
| 47 | cod_underlying | text | Reviewer-corrected lowest line |
| 48 | cod_underlying_icd | ICD-10 code | e.g. J18.9 — required; drives cause-of-death statistics. For injury and poisoning, enter the nature-of-injury code (S00–T98, e.g. T60.0) and put the external cause in `cod_external_icd` |
| 49 | cod_contributory_icd | `;` list / None | Part II |
| 50 | drug_resistance_icd | ICD-10 U-chapter code / NA | e.g. `U84.3` (MDR-TB rifampicin resistance), `U84.7` (XDR-TB), `U82-U85` series. `NA` for cases with no documented resistance. Kept separate from Part II so resistance surveillance is measurable without losing comorbidities |
| 51 | mccd_major_errors | number | Count per framework 8.2 |
| 52 | mccd_minor_errors | number | |
| 53 | mccd_error_types | `;` list of ModeOfDying, WrongSequence, IllDefined, MultiplePerLine, MannerConflict, Abbreviation, NoInterval, Illegible, MaternalOmitted, None | |
| 54 | autopsy_done | Y / N | Y when the post-mortem was done, even if the report is awaited |
| 55 | tier | 1 / 2 / 3 | |
| 56 | expected_death | Expected / Unexpected | |
| 57 | sjr_overall | 1–5 / NR | NR for Tier 1 shortened reviews |
| 58 | hogan | 1–6 / NR | |
| 59 | ncepod | A / B / C / D / E / F | |
| 60 | contrib_factors | `;` list of `level:major` or `level:minor`; levels = Patient, Prehospital, Clinician, Team, Task, Environment, Organisation; or None | e.g. `Prehospital:major;Environment:minor` |
| 61 | domain_fail | `;` list of domain letters A–Q with any N or starred ND, or None | Letter `I` (Medication safety) must be the capital letter; the validator and the renderer both treat `I` as data, so OCR that strips it on export shows up as missing-in-list warnings |
| 62 | psy_dimension | Y / N / Unclear | |
| 63 | category_codes | `;` list of framework 3.1 codes | e.g. `ED-24;ICU;MLC` |
| 64 | ocr_quality | Good / Fair / Poor | |
| 65 | uncertain_fields | `;` list of column names / None | |
| 66 | cod_external_icd | ICD-10 code (V01–Y98) / NA | External cause for injury and poisoning deaths, e.g. `X68` intentional self-poisoning by pesticide, `W19` fall, `V89` road traffic. `NA` for natural deaths. Must be populated whenever Part E1 of the report carries a V/W/X/Y code; the validator errors if a S/T underlying cause is left without one |
| 67 | main_delay | None / 1 / 2 / 3a / 3b | Main delay in the Three Delays model (framework 12.1): 1 seeking care, 2 reaching facility, 3a casualty care, 3b ward/ICU care |

## Derived by the script (do not enter)

age_group, adm_hour, death_hour, shifts (Morning 08–14, Evening 14–20, Night 20–08), day type (Weekday, Saturday, Sunday, Holiday from an optional holiday list), interval_h, interval_group (<6 h, 6–24 h, 24–48 h, 2–7 d, >7 d), ICD-10 chapter, avoidable (Hogan 4–6), suboptimal care (SJR 1–2 or NCEPOD B–E), avoidability class (Hogan 1–2 Not avoidable, 3 Possibly avoidable, 4–6 Avoidable), death month.
