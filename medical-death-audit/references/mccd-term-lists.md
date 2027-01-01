# MCCD term lists — causes that cannot stand alone

> **Attribution.** This module adapts term lists from CauseChainLens (https://github.com/drmedhealth/causechainlens, MIT © 2026 Dr Nilesh Panchal), which curates them from U.S. CDC / NCHS public-domain handbooks (Physician's Handbook on Medical Certification of Death, 2023 Revision, CDC-NCHS). The NCHS source material is public domain. The wording here is adapted for WHO ICD-10 / MCCD Form 4 usage in Indian government hospitals; the clinical substance and the thresholds come directly from the NCHS handbook.

These lists back the checks in `scripts/validate_dataset.py` (MCCD text fields: `cod_immediate`, `cod_underlying`) and the error codes in `references/framework.md` §8.2. Every list cites the source passage; if the NCHS handbook is revised, re-verify the passages and update `verifiedOn` in `references/standards.md`.

`verifiedOn: 2026-12-05` (the date CauseChainLens re-read the NCHS handbook; re-verify annually).

## 1. Mechanisms of death (terminal events)

**Never stand as the underlying cause.** A mechanism names how the heart or breathing stopped, not why. Writing only a mechanism on the MCCD hides the real disease or injury from national mortality statistics. Source: NCHS HB2023 §Instructions for Certifying Cause of Death, Line a. p. 12; Common Problems p. 32.

| Term | Aliases also matched |
| --- | --- |
| Cardiac arrest | |
| Cardiopulmonary arrest | cardiorespiratory arrest, cardio-pulmonary arrest |
| Respiratory arrest | |
| Pulmonary arrest | |
| Ventricular fibrillation | |
| Sudden death | |

## 2. Organ system failure

**Must be followed on the next line by its etiology** (disease or injury that caused the failure). Source: NCHS HB2023 §Instructions for Certifying Cause of Death, p. 11.

| Term | Aliases |
| --- | --- |
| Congestive heart failure | |
| Heart failure | cardiac failure |
| Hepatic failure | liver failure |
| Renal failure | kidney failure |
| Respiratory failure | |

## 3. Old-age wording

**Never a cause.** Age is recorded elsewhere in the case sheet and in Part B of the dossier; "old age" on the MCCD erases the disease burden. Source: NCHS HB2023 Common Problems §Older decedents, p. 31.

| Term | Aliases |
| --- | --- |
| Senescence | |
| Old age | |
| Infirmity | |
| Advanced age | |

## 4. Processes that need an etiology

**Every term below needs its etiology reported on the next line down.** Standing alone as the underlying cause, each is a documentation failure, not a cause. List from NCHS HB2023 Common Problems §p. 32 (~95 entries).

`Abdominal hemorrhage` · `Abscess` · `Acute myocardial infarction` · `Acute respiratory distress syndrome` (adult respiratory distress syndrome) · `Adhesions` · `Altered mental status` · `Anemia` (anaemia) · `Anoxia` · `Anoxic encephalopathy` · `Arrhythmia` · `Ascites` · `Aspiration` · `Atrial fibrillation` · `Bacteremia` · `Bedridden` · `Biliary obstruction` · `Bowel obstruction` · `Brain injury` · `Brain stem herniation` · `Carcinogenesis` · `Carcinomatosis` · `Cardiac dysrhythmia` · `Cardiomyopathy` · `Cellulitis` · `Cerebellar tonsillar herniation` · `Cerebral edema` · `Cerebrovascular accident` · `Chronic bedridden state` · `Cirrhosis` · `Coagulopathy` · `Compression fracture` · `Convulsions` · `Decubitus ulcers` · `Dehydration` · `Dementia (not otherwise specified)` · `Diarrhea` · `Disseminated intravascular coagulopathy` (DIC) · `Dysrhythmia` · `End-stage liver disease` · `End-stage renal disease` · `Epidural hematoma` · `Exsanguination` · `Failure to thrive` · `Fracture` · `Gangrene` · `Gastrointestinal hemorrhage` · `Hemothorax` · `Hepatitis` · `Hepatorenal syndrome` · `Hyperglycemia` · `Hyperkalemia` · `Hyponatremia` · `Hypotension` · `Hypovolemic shock` · `Immunosuppression` · `Increased intracranial pressure` · `Intracranial hemorrhage` · `Malnutrition` · `Metabolic encephalopathy` · `Multiorgan failure` · `Multisystem organ failure` (MODS) · `Myocardial infarction` · `Necrotizing soft-tissue infection` · `Open/closed head injury` · `Pancytopenia` · `Paralysis` · `Perforated gallbladder` · `Peritonitis` · `Pleural effusions` · `Pneumonia` · `Pulmonary edema` · `Pulmonary embolism` · `Pulmonary insufficiency` · `Seizures` · `Sepsis` · `Septic shock` · `Shock` · `Starvation` · `Subarachnoid hemorrhage` · `Subdural hematoma` · `Thrombocytopenia` · `Uncal herniation` · `Urinary tract infection` · `Ventricular tachycardia` · `Volume depletion`

## 5. Specificity — conditions the handbook says need a type, site or organism

**Cancer / neoplasm** — name the primary site and cell type. "Carcinoma" alone is not a cause. Matched by `NEOPLASM_WORDS` in the validator; needs at least one `NEOPLASM_SITE_WORDS` (lung, colon, breast, prostate, pancreas, ovary, liver, stomach, bladder, kidney, brain, skin/melanoma, cervix, thyroid, head and neck, etc.) or a `HEME_TYPE_WORDS` token (acute/chronic, myeloid, lymphocytic, Hodgkin, B-cell, T-cell, etc.) for leukaemia/lymphoma/myeloma. Source: NCHS HB2023 p. 11.

**Stroke** — name the type (ischaemic, haemorrhagic, embolic, thrombotic, lacunar). Standalone "stroke" or "CVA" needs a type. Source: NCHS HB2023 p. 11.

**Dementia** — name the type (Alzheimer, vascular, Lewy body, frontotemporal, Parkinson-associated, Huntington, mixed, alcohol-related, multi-infarct, Creutzfeldt-Jakob, HIV-associated, semantic). Source: NCHS HB2023 p. 11.

**Diabetes** — name the type (type 1 / type 2, gestational, monogenic, neonatal, MODY, secondary, insulin-dependent, non-insulin-dependent, pancreatogenic, drug-induced). Source: NCHS HB2023 p. 11.

**Infection (pneumonia, sepsis, UTI, meningitis, endocarditis, osteomyelitis, peritonitis, cellulitis, abscess, cholangitis, empyema, pyelonephritis, encephalitis, septic shock, bacteremia, septicaemia)** — name the organism when culture is known (`Staphylococcus`, `Streptococcus`, `E. coli`, `Klebsiella`, `Pseudomonas`, `Acinetobacter`, `Clostridioides`, `Mycobacterium tuberculosis`, `Candida`, `Aspergillus`, `COVID-19`, `SARS-CoV-2`, influenza, CMV, HSV, VZV, etc.). "Culture negative" is an accepted entry. Source: NCHS HB2023 p. 11.

**Drug cause** — name each substance; do not write "drugs", "multidrug", "medication", "polysubstance" or "polypharmacy" alone. Source: NCHS HB2023 pp. 11–12.

**Care complication** — cases with "complication of surgery", "postoperative", "iatrogenic", "procedure", "adverse reaction" need the underlying disease that was being treated plus a description of the complication. Source: NCHS HB2023 p. 13.

## 6. Qualifiers that ARE accepted

Certainty is not required. The handbook accepts `probable` / `probably` / `presumed` / `possible` as qualifiers on any cause. Source: NCHS HB2023 p. 11, p. 14 (Doubt and cause of death). Do not strip them from MCCD text.

## 7. External-cause wording

Presence of any of these words anywhere in the MCCD chain means the manner of death is NOT "Natural" — `cod_external_icd` must be a V01–Y98 code and the case needs an MLC entry. Source: NCHS HB2023 Item 37 p. 43.

`injury` (trauma, blunt force, blunt impact, blunt trauma) · `gunshot wound` (firearm, shotgun) · `stab wound` (stabbing, incised wound) · `fall` (fell, fallen, falling) · `drowning` · `hanging` · `strangulation` (ligature) · `suffocation` (smothering) · `overdose` · `poisoning` · `motor vehicle` (car crash, collision) · `struck by` (hit by, run over) · `electrocution` · `carbon monoxide` · `smoke inhalation` · `assault` (beaten) · `self-inflicted` (suicide, homicide)

## 8. Indian additions (NOT from NCHS — added for this skill)

| Term | Note |
| --- | --- |
| Snake bite | T63.0–T63.9 + external X20; common in rural Tamil Nadu. Never "envenomation" alone without species if known |
| Organophosphate poisoning | T60.0 + external X68 (self-harm) / X48 (accidental). Name the compound if known (monocrotophos, dimethoate, chlorpyrifos) |
| Postpartum haemorrhage | O72 + specify atonic/traumatic/retained placenta. Never "PPH" alone — see the abbreviations list |
| Eclampsia / pre-eclampsia | O15 / O14 + specify antepartum/intrapartum/postpartum |
| Drug-resistant TB | A15 + use `drug_resistance_icd` U-chapter code (`U84.3` rifampicin resistance / `U84.7` XDR). Never "MDR-TB" alone without the U-chapter code |

Bring additional Indian-context entries into this section only when the committee or a specialty module has decided the rule. Never invent Indian thresholds by analogy from NCHS text.
