# MCCD before / after examples

> Training examples for residents writing MCCD Form 4. Adapted from CauseChainLens (MIT © 2026 Dr Nilesh Panchal; derived from NCHS HB2023 public-domain content) and extended with Indian-context scenarios that recur in Tamil Nadu government-hospital mortality audits. Each example names the rule that fires, how to fix it, and the NCHS / Indian reference. No real patient data.

The numbering maps to the error codes in `references/framework.md` §8.2.

---

## Example 1 — mechanism alone (CC-MECHANISM-UNDERLYING)

**Certified:**
- I(a) Cardiopulmonary arrest — minutes

**Fix:**
- I(a) Cardiopulmonary arrest — minutes
- I(b) Acute myocardial infarction — 2 hours
- I(c) Coronary artery atherosclerosis — 10 years

Rationale: cardiac arrest is how the heart stopped, not why. Source: NCHS HB2023 p. 12.

## Example 2 — old age (CC-OLD-AGE)

**Certified:** I(a) Senescence.
**Fix:** state the disease ("Alzheimer disease, moderate" / "End-stage chronic kidney disease, aetiology diabetic nephropathy"). Age is already in the case sheet. Source: NCHS HB2023 p. 31.

## Example 3 — sepsis without organism and without source (CC-ORGANISM)

**Certified:** I(a) Septic shock — hours; I(b) Sepsis — 3 days.
**Fix:** I(a) Septic shock — hours; I(b) *Escherichia coli* septicaemia — 3 days; I(c) Ascending pyelonephritis — 5 days; I(d) Obstructive uropathy, renal calculi — months. Source: NCHS HB2023 p. 11.

## Example 4 — cancer without site (CC-NEOPLASM-DETAIL)

**Certified:** I(a) Metastatic carcinoma.
**Fix:** I(a) Disseminated metastatic adenocarcinoma; I(b) Primary adenocarcinoma of the pancreas, body — 8 months. Source: NCHS HB2023 p. 11.

## Example 5 — fall in an older adult (external-cause omitted)

**Certified:** I(a) Pneumonia; I(b) Hip fracture; II Diabetes.
**Fix:** I(a) Bronchopneumonia — 2 weeks; I(b) Prolonged immobilisation — 6 weeks; I(c) Fracture of right neck of femur — 6 weeks; I(d) Accidental fall at home — 6 weeks. External cause: `W19` (fall). Manner: Accident, NOT Natural. MLC required. Source: NCHS HB2023 p. 43; framework §8.

## Example 6 — abbreviations

**Certified:** I(a) MI; I(b) CAD; II DM, HTN, CKD.
**Fix:** I(a) Acute myocardial infarction; I(b) Coronary artery disease; II Type 2 diabetes mellitus, hypertension, chronic kidney disease stage 4. Source: NCHS HB2023 p. 7, p. 12.

## Example 7 — stroke without type (CC-STROKE-TYPE)

**Certified:** I(a) Stroke.
**Fix:** I(a) Acute ischaemic stroke, left middle cerebral artery territory — 3 days; I(b) Atrial fibrillation with cardioembolic source — years; II Hypertension, type 2 diabetes mellitus. Source: NCHS HB2023 p. 11.

## Example 8 — overdose / poisoning (CC-DRUG-SPECIFIC + CC-EXTERNAL-NATURAL)

**Certified:** I(a) Respiratory failure; I(b) Drug overdose.
**Fix:** I(a) Respiratory failure — hours; I(b) Intentional ingestion of monocrotophos 36% EC — 14 hours. Manner: Suicide (requires MLC). External cause: `X68` (intentional self-poisoning by pesticide). Source: NCHS HB2023 pp. 11–12, p. 43.

## Example 9 — renal failure without cause (CC-ORGAN-FAILURE)

**Certified:** I(a) Renal failure; I(b) Dehydration.
**Fix:** I(a) Acute kidney injury (KDIGO 3) — 4 days; I(b) Hypovolaemic shock — 4 days; I(c) Severe gastroenteritis, *Vibrio cholerae* O1 culture-positive — 6 days. Source: NCHS HB2023 p. 11.

## Example 10 — prematurity / neonatal

**Certified:** I(a) Prematurity.
**Fix:** I(a) Hyaline membrane disease — 1 day; I(b) Extreme prematurity, 28 weeks gestation — 1 day; I(c) Spontaneous preterm labour, aetiology unknown — 1 day. II Chorioamnionitis. Source: NCHS HB2023 §Perinatal.

---

## Indian-context examples

### Example 11 — snake bite (hump-nosed viper)

**Certified:** I(a) Cardiopulmonary arrest; I(b) Snake bite.
**Fix:** I(a) Disseminated intravascular coagulopathy — 3 days; I(b) Hump-nosed viper (*Hypnale hypnale*) envenomation with acute kidney injury and thrombotic microangiopathy — 4 days; External cause: `X20`. Manner: Accident. MLC required (NCSA / BNSS 2023 §194 inquest if unclear circumstances).

### Example 12 — atonic PPH after home delivery

**Certified:** I(a) Shock; I(b) PPH.
**Fix:** I(a) Class IV haemorrhagic shock — hours; I(b) Atonic postpartum haemorrhage, estimated blood loss 3.5 L — hours; I(c) Grand multiparity with precipitate home delivery — hours; II Undiagnosed gestational anaemia, iron deficiency. MDSR notification mandatory. Manner: Natural. No MLC by default (FOGSI MDSR 2017 §3.4).

### Example 13 — rifampicin-resistant TB

**Certified:** I(a) Respiratory failure; I(b) MDR-TB.
**Fix:** I(a) Acute respiratory failure, type 2 — 4 days; I(b) Multilobar caseating pneumonia, *Mycobacterium tuberculosis* complex, rifampicin-resistant — 4 months; I(c) Advanced pulmonary tuberculosis with bilateral cavitation. `drug_resistance_icd`: `U84.3` (rifampicin resistance). Source: Central TB Division technical guide 2026.

### Example 14 — road traffic (two-wheeler, no helmet)

**Certified:** I(a) Brain death; I(b) Head injury; I(c) RTA.
**Fix:** I(a) Cerebral herniation with brain death declared by apnoea test — 2 days; I(b) Severe traumatic brain injury (Marshall IV) with bilateral frontal contusions and acute subdural haematoma — 2 days; I(c) Motorcycle rider collision with stationary goods vehicle, not wearing helmet, at intersection — 2 days. External cause: `V23.4`. Manner: Accident. MLC mandatory.

---

Use these to calibrate trainees: show the "certified" column, ask the resident to correct it, then compare. Record systematic errors in the monthly summary so the calibration session can target them.
