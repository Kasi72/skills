# Data dictionary for the deaths dataset (one row per case)

Write one row per audited case into `deaths_dataset.csv` using exactly these column names, in this order (63 columns) (the header is in `assets/dataset-template.csv`). `scripts/analyze_deaths.py` reads this file.

## Coding rules

- **Unknown / not documented:** write `NR` (not recorded). Never leave a cell blank and never guess. Missingness is itself a documentation finding.
- **Yes/No fields:** `Y`, `N` or `NR`.
- **Date-times:** `YYYY-MM-DD HH:MM`, 24-hour clock (convert from DD/MM/YY in the case sheet).
- **Multi-select fields:** values separated by `;` with no spaces, e.g. `DM;HTN;CKD`.
- **Numbers:** plain numbers, no units in the cell.
- **Uncertain OCR:** still enter the best reading, and list the column name in `uncertain_fields` (e.g. `death_datetime;to_antibiotic_h`).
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
| 14 | referral_delay_h | number / NR | Symptom onset to arrival |
| 15 | triage_category | Red / Yellow / Green / NR | |
| 16 | mlc | Y / N / NR | |
| 17 | department | Medicine / Surgery / OG / Paediatrics / Neonatology / Orthopaedics / Neurology / Neurosurgery / Cardiology / Nephrology / Gastro / Pulmonology / Psychiatry / Emergency / Other | Admitting department |
| 18 | first_location | ED / Ward / ICU / HDU / LabourRoom / NR | |
| 19 | place_of_death | ED / Ward / ICU / HDU / OT / LabourRoom / NR | |
| 20 | comorbidities | `;` list of DM, HTN, CAD, CKD, CLD, COPD, Asthma, TB, HIV, Malignancy, Stroke, MentalIllness, SubstanceUse, Pregnancy, Other, None, NR | |
| 21 | charlson_index | number / NR | |
| 22 | sbp | number / NR | Arrival systolic BP |
| 23 | hr | number / NR | |
| 24 | rr | number / NR | |
| 25 | spo2 | number / NR | |
| 26 | gcs | 3–15 / NR | |
| 27 | news2_arrival | number / NR | Or MEOWS/PEWS for OG/paeds, note in uncertain_fields |
| 28 | door_to_doctor_min | number / NR | |
| 29 | to_senior_review_h | number / NR | Arrival to first **bedside** review by Assistant Professor or above. Phone advice does not count; note it in the report |
| 30 | to_consultant_h | number / NR | Arrival to first bedside review by unit chief / Associate Professor; NR if none before death |
| 31 | to_antibiotic_h | number / NA / NR | Hours from **sepsis recognition** (documented suspicion of infection or sepsis, or arrival if septic on arrival) to first antibiotic dose. NA if sepsis never suspected |
| 32 | icu_needed | Y / N / NR | |
| 33 | icu_admitted | Y / N / NR | |
| 34 | icu_refused_bed | Y / N / NR | ICU needed but no bed/ventilator |
| 35 | icu_wait_h | number / NA / NR | |
| 36 | ventilated | Y / N / NR | |
| 37 | surgery_done | Emergency / Elective / N / NR | |
| 38 | escalation_missed | Y / N / NR | Abnormal vitals / NEWS2 trigger with no documented **bedside doctor review** within 1 h. A nurse informing a doctor, or phone advice, is not a response |
| 39 | tests_not_done | number / NR | Ordered but not done or not seen |
| 40 | cpr_attempted | Y / N / NR | |
| 41 | dnar_documented | Y / N / NR | |
| 42 | cod_immediate | text | Reviewer-corrected I(a) |
| 43 | cod_immediate_icd | ICD-10 code / NR | e.g. R57.2 |
| 44 | cod_underlying | text | Reviewer-corrected lowest line |
| 45 | cod_underlying_icd | ICD-10 code | e.g. J18.9 — required; drives cause-of-death statistics. For injury and poisoning, enter the nature-of-injury code (S00–T98, e.g. T60.0) and put the external cause in `cod_external_icd` |
| 46 | cod_contributory_icd | `;` list / None | Part II |
| 47 | mccd_major_errors | number | Count per framework 8.2 |
| 48 | mccd_minor_errors | number | |
| 49 | mccd_error_types | `;` list of ModeOfDying, WrongSequence, IllDefined, MultiplePerLine, MannerConflict, Abbreviation, NoInterval, Illegible, MaternalOmitted, None | |
| 50 | autopsy_done | Y / N | Y when the post-mortem was done, even if the report is awaited |
| 51 | tier | 1 / 2 / 3 | |
| 52 | expected_death | Expected / Unexpected | |
| 53 | sjr_overall | 1–5 / NR | NR for Tier 1 shortened reviews |
| 54 | hogan | 1–6 / NR | |
| 55 | ncepod | A / B / C / D / E / F | |
| 56 | contrib_factors | `;` list of `level:major` or `level:minor`; levels = Patient, Prehospital, Clinician, Team, Task, Environment, Organisation; or None | e.g. `Prehospital:major;Environment:minor` |
| 57 | domain_fail | `;` list of domain letters A–Q with any N or starred ND, or None | |
| 58 | psy_dimension | Y / N / Unclear | |
| 59 | category_codes | `;` list of framework 3.1 codes | e.g. `ED-24;ICU;MLC` |
| 60 | ocr_quality | Good / Fair / Poor | |
| 61 | uncertain_fields | `;` list of column names / None | |
| 62 | cod_external_icd | ICD-10 code (V01–Y98) / NA | External cause for injury and poisoning deaths, e.g. X68 intentional self-poisoning by pesticide, W19 fall, V89 road traffic. NA for natural deaths |
| 63 | main_delay | None / 1 / 2 / 3a / 3b | Main delay in the Three Delays model (framework 12.1): 1 seeking care, 2 reaching facility, 3a casualty care, 3b ward/ICU care |

## Derived by the script (do not enter)

age_group, adm_hour, death_hour, shifts (Morning 08–14, Evening 14–20, Night 20–08), day type (Weekday, Saturday, Sunday, Holiday from an optional holiday list), interval_h, interval_group (<6 h, 6–24 h, 24–48 h, 2–7 d, >7 d), ICD-10 chapter, avoidable (Hogan 4–6), suboptimal care (SJR 1–2 or NCEPOD B–E), avoidability class (Hogan 1–2 Not avoidable, 3 Possibly avoidable, 4–6 Avoidable), death month.
