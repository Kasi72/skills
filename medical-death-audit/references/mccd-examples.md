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


---

## Appendix — CauseChainLens US before/after cases (10)


> Ported verbatim from CauseChainLens `src/data/examples.ts` (MIT © 2026 Dr Nilesh Panchal). Each case is CCL's own synthetic scenario (not a real patient) illustrating a specific NCHS rule. Use alongside the Indian-context cases above when coaching residents on Form 4.


### “Cardiac arrest” as the only cause


**Scenario.** Synthetic: a man in his late 60s with known coronary disease collapses at home and cannot be resuscitated; his physician certifies.


**Before:**

- I(a) Cardiac arrest — Minutes

**After:**

- I(a) Acute myocardial infarction — 2 hours
- I(b) Coronary artery thrombosis — 2 hours
- I(c) Atherosclerotic coronary artery disease — Approximately 7 years
- II Hypertension

**What changed.** The terminal event is replaced by the disease process that caused it. The chain ends in a specific underlying cause on the lowest line used. Each line has an approximate interval, longest at the bottom.

**Illustrates:** `CC-MECHANISM-UNDERLYING`

### “Old age” in an older decedent


**Scenario.** Synthetic: a woman in her late 80s with long-standing Alzheimer disease, dysphagia and a final aspiration pneumonia in a nursing home.


**Before:**

- I(a) Old age — Years

**After:**

- I(a) Aspiration pneumonia — 3 days
- I(b) Oropharyngeal dysphagia — 6 months
- I(c) Alzheimer disease — 8 years
- II Hypertension

**What changed.** “Old age” is replaced by the single sequence that best explains the death. Other relevant conditions go to Part II. Age is already recorded elsewhere on the certificate.

**Illustrates:** `CC-OLD-AGE`

### Sepsis with no source


**Scenario.** Synthetic: a man in his 70s admitted with fever and hypotension; imaging shows an obstructing ureteral stone and urine grows Escherichia coli.


**Before:**

- I(a) Sepsis — 4 days

**After:**

- I(a) Septic shock — 1 day
- I(b) Escherichia coli pyelonephritis — 4 days
- I(c) Obstructing ureteral calculus — 2 weeks

**What changed.** Sepsis is no longer the underlying cause; the infection and what caused it are shown below it. The organism is named because it was known.

**Illustrates:** `CC-NONSPECIFIC-UNDERLYING`, `CC-ORGANISM`

### “Metastatic cancer” without a primary site


**Scenario.** Synthetic: a woman in her 60s with colon adenocarcinoma found two years earlier, now with liver metastases and liver failure.


**Before:**

- I(a) Metastatic cancer — 2 years

**After:**

- I(a) Hepatic failure — 10 days
- I(b) Adenocarcinoma of sigmoid colon metastatic to liver — 2 years

**What changed.** The primary site, the cell type and the site of spread are named. The organ failure sits above the cancer that caused it.

**Illustrates:** `CC-NEOPLASM-DETAIL`

### Hip fracture after a fall, certified as natural


**Scenario.** Synthetic: a woman in her 80s trips at home, fractures her hip, and dies of a pulmonary embolism nine days after surgery.


**Before:**

- I(a) Pulmonary embolism — 1 hour
- I(b) Hip fracture — 10 days
- II Osteoporosis

**After:**

- I(a) Pulmonary embolism — 1 hour
- I(b) Deep vein thrombosis of left femoral vein — 8 days
- I(c) Fracture of left femoral neck — 10 days
- I(d) Fall from standing height — 10 days
- II Osteoporosis

**What changed.** The fall, the event that started the chain, is on the lowest line. An injury death is not “Natural”: the medical examiner or coroner is notified and the manner reflects the circumstances. The injury items describe where and how it happened, without names or addresses in this tool.

**Illustrates:** `CC-ME-REFERRAL`

### Abbreviations


**Scenario.** Synthetic: a man in his 70s with long-standing coronary disease, ischemic cardiomyopathy and type 2 diabetes dies of decompensated heart failure.


**Before:**

- I(a) CHF — 2 days
- I(b) CAD — 10 years
- II DM, COPD

**After:**

- I(a) Congestive heart failure — 2 days
- I(b) Ischemic cardiomyopathy — 3 years
- I(c) Atherosclerotic coronary artery disease — 10 years
- II Type 2 diabetes mellitus, chronic obstructive pulmonary disease

**What changed.** Every abbreviation is written out; “DM” also gains its type. Tobacco use is reconsidered in light of the lung disease (the certifier's judgement).

**Illustrates:** `CC-ABBREVIATION`

### Stroke without type or cause


**Scenario.** Synthetic: a man in his 70s with atrial fibrillation and hypertensive heart disease has an embolic left middle cerebral artery infarction.


**Before:**

- I(a) Stroke — 3 days

**After:**

- I(a) Cerebral infarction of left middle cerebral artery territory — 3 days
- I(b) Embolism of left middle cerebral artery — 3 days
- I(c) Atrial fibrillation — 4 years
- I(d) Hypertensive heart disease — 10 years

**What changed.** The stroke is typed as an infarction. Atrial fibrillation is not left as the underlying cause; its cause is given below it.

**Illustrates:** `CC-STROKE-TYPE`

### “Polysubstance overdose” certified as natural


**Scenario.** Synthetic: a man in his 30s found unresponsive at home; toxicology shows fentanyl and methamphetamine. The medical examiner accepts the case.


**Before:**

- I(a) Polysubstance overdose — Unknown

**After:**

- I(a) Combined fentanyl and methamphetamine toxicity — Unknown

**What changed.** Each substance is named instead of “polysubstance”. A drug death is referred to and usually certified by the medical examiner or coroner, and its manner is not “Natural”.

**Illustrates:** `CC-DRUG-SPECIFIC`, `CC-EXTERNAL-NATURAL`

### Renal failure with no cause


**Scenario.** Synthetic: a man in his 60s with type 2 diabetes for 15 years develops a hyperosmolar hyperglycemic state and acute renal failure.


**Before:**

- I(a) Renal failure — 5 days

**After:**

- I(a) Acute renal failure — 5 days
- I(b) Hyperosmolar hyperglycemic state — 8 days
- I(c) Type 2 diabetes mellitus — 15 years

**What changed.** The organ failure is followed by the conditions that caused it.

**Illustrates:** `CC-ORGAN-FAILURE`

### “Prematurity” in an infant


**Scenario.** Synthetic: a boy born at 28 weeks after placental abruption dies of respiratory distress at two days old.


**Before:**

- I(a) Prematurity — 2 days

**After:**

- I(a) Hyaline membrane disease — 2 days
- I(b) Prematurity at 28 weeks gestation — 2 days
- I(c) Maternal placental abruption — 2 days

**What changed.** The cause of prematurity, a maternal condition, is reported on the infant's certificate.

**Illustrates:** `CC-PREMATURITY`