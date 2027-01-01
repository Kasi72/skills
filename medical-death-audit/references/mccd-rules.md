# MCCD rule catalogue — NCHS guidance for every error code

> Ported from CauseChainLens `src/data/rules.ts` (MIT © 2026 Dr Nilesh Panchal). All 51 rule texts are CCL's wording of the guidance in the CDC / NCHS Physician's Handbook on Medical Certification of Death, 2023 Revision (public domain). This file gives residents and committee reviewers the exact NCHS remediation text for every `mccd_error_types` code that the validator emits; the error table in `framework.md` §8.2 maps rules to NCHS page numbers, the validator in `scripts/validate_dataset.py` fires them, and this file explains each one.

> Each entry lists: the CCL rule id, our short code, NCHS severity, the NCHS summary (what the handbook says), and the fix (what the certifier does about it).


## Structure of Part I and Part II

### `LineAEmpty` — Line a is empty

**CCL id:** `CC-LINE-A-EMPTY` · **NCHS severity:** error


**Summary.** An immediate cause must always be entered on line a. It may be the only entry if that one condition caused the death.


**Fix.** Enter the final disease, injury or complication on line a, then work downwards.

### `LineGap` — A line in the sequence is skipped

**CCL id:** `CC-LINE-GAP` · **NCHS severity:** warning


**Summary.** Part I is written one condition per line, each line giving rise to the one above it, with the underlying cause on the lowest line used. A blank line in the middle breaks that chain.


**Fix.** Move the entries up so the lines are consecutive (a, then b, then c).

### `MultiplePerLine` — More than one condition on a line

**CCL id:** `CC-MULTIPLE-CONDITIONS` · **NCHS severity:** suggestion


**Summary.** Only one condition belongs on each line of Part I. Conditions that are not part of the same causal sequence go in Part II.


**Fix.** If these are separate conditions, put the one in the causal chain on this line and move the other to the line below (if it caused this one) or to Part II.

### `DueToOnLine` — “Due to” written inside one line

**CCL id:** `CC-DUE-TO-ON-LINE` · **NCHS severity:** suggestion


**Summary.** Writing “due to” between conditions on the same line is acceptable only when more than four lines are needed.


**Fix.** Put the condition after “due to” on the next line down; it is free.

### `NoInterval` — Interval from onset to death left blank

**CCL id:** `CC-INTERVAL-MISSING` · **NCHS severity:** warning


**Summary.** An approximate interval between the presumed onset of each Part I condition and death should be given. Estimates and general terms (minutes, hours, days) are acceptable; if onset is unknown, write “Unknown”. The item should not be left blank.


**Fix.** Enter an approximate interval, or “Unknown”.

### `IntervalDash` — Dash used in an interval

**CCL id:** `CC-INTERVAL-DASH` · **NCHS severity:** suggestion


**Summary.** The handbook asks certifiers not to use dashes in the interval.


**Fix.** Write a single approximate value, for example “Approximately 3 days”.

### `IntervalOrder` — Intervals do not fit the sequence

**CCL id:** `CC-INTERVAL-ORDER` · **NCHS severity:** warning


**Summary.** Each condition in Part I should have caused the one above it, so a lower line normally began at least as long before death as the line above. NCHS notes the intervals are a useful check on the reported sequence.


**Fix.** Check the order of the lines and the intervals. If the lower condition really began later, it probably did not cause the one above it.

### `Parenthetical` — Parenthetical statement

**CCL id:** `CC-PARENTHETICAL` · **NCHS severity:** suggestion


**Summary.** Parenthetical statements should not be used in the cause-of-death section.


**Fix.** Rewrite the entry as plain words without brackets.

### `ICDCodeAsCause` — ICD code written as a cause

**CCL id:** `CC-ICD-CODE` · **NCHS severity:** warning


**Summary.** ICD codes should not be entered as causes. NCHS assigns codes from the words the certifier writes.


**Fix.** Replace the code with the full name of the condition.

### `Parenthetical (numbered)` — Causes are numbered

**CCL id:** `CC-NUMBERED` · **NCHS severity:** suggestion


**Summary.** Causes should not be numbered; the lines a to d already order them.


**Fix.** Remove the number.

### `PartIIDuplicatesPartI` — Part II continues the sequence

**CCL id:** `CC-PART-II-SEQUENCE` · **NCHS severity:** warning


**Summary.** Part II must not be used to continue the Part I sequence. It is for other significant conditions that contributed to death but did not lead to the underlying cause.


**Fix.** Move the causal chain into Part I (use “due to” on the last line only if more than four lines are needed). Separate Part II conditions with commas or semicolons.

### `PartIIDuplicatesPartI` — Same condition in Part I and Part II

**CCL id:** `CC-PART-II-DUPLICATE` · **NCHS severity:** suggestion


**Summary.** Part II is for conditions that were not reported in the Part I chain of events.


**Fix.** Keep the condition in one place: Part I if it is in the causal chain, otherwise Part II.

### `DuplicateLine` — Same condition on two lines

**CCL id:** `CC-DUPLICATE-LINE` · **NCHS severity:** warning


**Summary.** Each condition in Part I should cause the condition above it. A condition cannot be its own cause.


**Fix.** Remove the repeated line, or replace it with the condition that caused it.

### `Unknown` — Cause entered as unknown

**CCL id:** `CC-UNKNOWN` · **NCHS severity:** suggestion


**Summary.** “Unknown” is acceptable when a cause cannot be established with reasonable medical certainty, but only as a last resort after every effort, including autopsy where possible.


**Fix.** If any part of the sequence is known, enter it and qualify the uncertain parts (for example “probable”). Consider an autopsy or consulting the medical examiner or coroner.


## Terms that cannot stand alone

### `ModeOfDying` — Terminal event as the underlying cause

**CCL id:** `CC-MECHANISM-UNDERLYING` · **NCHS severity:** error


**Summary.** Mechanisms such as cardiac arrest or respiratory arrest only attest to the fact of death. They must not be the immediate or underlying cause without the disease that produced them.


**Fix.** Report the disease or injury that led to the terminal event on the line(s) below, or replace the mechanism with that disease.

### `ModeOfDying (with cause)` — Terminal event above its cause

**CCL id:** `CC-MECHANISM-WITH-CAUSE` · **NCHS severity:** suggestion


**Summary.** If a mechanism is entered on line a, its cause must be listed on the line(s) below it. Here a cause is given below, which is acceptable, but the mechanism adds little information.


**Fix.** Consider starting line a with the disease process instead of the terminal event.

### `OldAge` — Old age or senescence as a cause

**CCL id:** `CC-OLD-AGE` · **NCHS severity:** error


**Summary.** Terms such as senescence, infirmity, old age and advanced age have little public health value, and age is already recorded elsewhere on the certificate. An older decedent should have a clear etiological sequence if possible.


**Fix.** Choose the single sequence that best describes the process leading to death; put other conditions in Part II. If no sequence can be determined, consult the medical examiner or coroner.

### `NonspecificUnderlying` — Process without an etiology as the underlying cause

**CCL id:** `CC-NONSPECIFIC-UNDERLYING` · **NCHS severity:** warning


**Summary.** NCHS lists processes (for example sepsis, pneumonia, cirrhosis, pulmonary embolism) that need their etiology reported and should not be the underlying cause. If the etiology cannot be found, say so explicitly.


**Fix.** Add the condition that caused this process on the line below, or qualify it as of unknown, undetermined or unspecified etiology.

### `OrganFailureNoCause` — Organ system failure without its cause

**CCL id:** `CC-ORGAN-FAILURE` · **NCHS severity:** warning


**Summary.** When an organ system failure such as heart, liver, kidney or respiratory failure is listed, its etiology should always be reported on the line(s) beneath it.


**Fix.** Add the disease that caused the organ failure below it, for example “renal failure” due to “type 1 diabetes mellitus”.

### `Abbreviation` — Abbreviation

**CCL id:** `CC-ABBREVIATION` · **NCHS severity:** warning


**Summary.** Abbreviations should not be used in the cause-of-death section. Many have more than one meaning.


**Fix.** Write the term in full.

### `Abbreviation (possible)` — Possible abbreviation

**CCL id:** `CC-POSSIBLE-ABBREVIATION` · **NCHS severity:** suggestion


**Summary.** A short capitalised word may be an abbreviation. Abbreviations should not be used in the cause-of-death section.


**Fix.** If this is an abbreviation, write it in full.


## Specificity

### `NeoplasmNoSite` — Cancer without primary site or type

**CCL id:** `CC-NEOPLASM-DETAIL` · **NCHS severity:** warning


**Summary.** For a neoplasm give the primary site (or state it is unknown), any secondary sites, and whether it is benign or malignant; if known, add cell type, grade or stage and the part or lobe affected.


**Fix.** For example “Well-differentiated squamous cell carcinoma of the left upper lobe of the lung”, or “Metastatic adenocarcinoma, primary site unknown”.

### `StrokeNoType` — Stroke without type

**CCL id:** `CC-STROKE-TYPE` · **NCHS severity:** warning


**Summary.** For stroke deaths, specify whether it was a hemorrhage or an infarction.


**Fix.** For example “Cerebral infarction” or “Intracerebral hemorrhage”, with its cause below if known.

### `DementiaNoType` — Dementia without type

**CCL id:** `CC-DEMENTIA-TYPE` · **NCHS severity:** warning


**Summary.** When dementia is reported, specify the type (for example Alzheimer disease, vascular dementia or Lewy body dementia). If suspected but not definitive, qualify it as possible, probable or presumed.


**Fix.** Name the type of dementia, qualified if needed.

### `DiabetesNoType` — Diabetes without type

**CCL id:** `CC-DIABETES-TYPE` · **NCHS severity:** warning


**Summary.** When diabetes is reported, specify the type: type 1, type 2, gestational, monogenic, or another specific type.


**Fix.** For example “Type 2 diabetes mellitus”.

### `InfectionNoOrganism` — Infection without organism

**CCL id:** `CC-ORGANISM` · **NCHS severity:** suggestion


**Summary.** For infectious diseases, and conditions such as pneumonia or sepsis that arise from an infection, name the organism if it is known.


**Fix.** Add the organism if known (for example “Streptococcus pneumoniae pneumonia”), or leave as is if it was not identified.

### `DrugNotNamed` — Drug not named

**CCL id:** `CC-DRUG-SPECIFIC` · **NCHS severity:** warning


**Summary.** For drug-related deaths name every substance involved (no brand names; check spelling). If the drug cannot be identified, give the class. Avoid broad words such as drug, medicine, multidrug, polysubstance and polypharmacy. Drug overdose or poisoning should be reported to the medical examiner or coroner.


**Fix.** Replace the broad term with each specific substance, for example “Combined fentanyl and methamphetamine toxicity”.

### `Prematurity` — Prematurity without its etiology

**CCL id:** `CC-PREMATURITY` · **NCHS severity:** warning


**Summary.** “Prematurity” should not be entered without explaining why the infant was premature. Maternal conditions that started the sequence should be reported too.


**Fix.** Add the cause of prematurity below it, for example a maternal condition such as placental abruption.

### `SIDS` — Sudden infant death syndrome

**CCL id:** `CC-SIDS` · **NCHS severity:** warning


**Summary.** When the cause is unknown or SIDS is suspected, the case should be referred to the medical examiner or coroner for a complete investigation. SIDS applies to infants under 1 year with no cause found after scene investigation, clinical history review and a complete autopsy.


**Fix.** Confirm the case was referred and investigated. If the investigation was incomplete, NCHS guidance allows “presumed” SIDS.

### `NonspecificUnderlying (MODS)` — Multiple system failure without the systems

**CCL id:** `CC-MULTISYSTEM-PART-II` · **NCHS severity:** suggestion


**Summary.** “Multiple system failure” can go in Part II, but the systems involved should be named so the information is captured.


**Fix.** Name the systems, for example “Hepatic and renal failure”.

### `CareComplication` — Complication of medical or surgical care

**CCL id:** `CC-CARE-COMPLICATION` · **NCHS severity:** suggestion


**Summary.** If the immediate cause arose from a complication or an error of surgery or other treatment, report the condition being treated, the procedure, the complication or error, and its result. Some states require these deaths to be referred to the medical examiner or coroner.


**Fix.** Make sure the chain names the condition treated, the procedure and the complication, and check your state's referral rules.

### `InjuryItems (detail)` — Injury without the trauma and impairment

**CCL id:** `CC-INJURY-DETAIL` · **NCHS severity:** suggestion


**Summary.** For each fatal injury, report the trauma (for example transection of a vessel) and the impairment of function (for example air embolism) as well as the injury itself.


**Fix.** Add the trauma and the impairment of function above the injury, with the injury on the lowest line.


## Manner of death and referral

### `MannerMissing` — Manner of death not selected

**CCL id:** `CC-MANNER-MISSING` · **NCHS severity:** error


**Summary.** Manner of death (item 37) must be completed for every death.


**Fix.** Select the manner. Deaths not due to external causes are “Natural”.

### `ExternalNatural` — Injury or poisoning wording with manner “Natural”

**CCL id:** `CC-EXTERNAL-NATURAL` · **NCHS severity:** error


**Summary.** Only deaths not due to external causes are “Natural”. All deaths due to external causes (injury or poisoning) must be referred to the medical examiner or coroner, who usually certifies them; if the medical examiner or coroner declines jurisdiction, the manner must reflect the circumstances.


**Fix.** Refer the death to the medical examiner or coroner. If jurisdiction is declined, select the manner that fits the circumstances and complete items 38 to 44.

### `MEReferral` — Condition that may need medical examiner or coroner referral

**CCL id:** `CC-ME-REFERRAL` · **NCHS severity:** warning


**Summary.** NCHS lists conditions (for example falls, fractures, choking, burns, surgery) that may seem natural but can be complications of an injury or poisoning, even one long ago. Such deaths should be referred regardless of the interval between injury and death.


**Fix.** If an injury, poisoning or complication contributed, refer the death to the medical examiner or coroner and record that in item 31.

### `MEReferralCheck` — Check for an earlier injury

**CCL id:** `CC-ME-REFERRAL-CHECK` · **NCHS severity:** suggestion


**Summary.** Some usually natural conditions on the NCHS referral list (sepsis, pulmonary emboli, seizure disorder, subarachnoid hemorrhage) can be late effects of an injury.


**Fix.** If this condition followed an injury or poisoning (for example a fracture or a head injury), refer the death to the medical examiner or coroner.

### `MENotContacted` — Accident, suicide or homicide without medical examiner or coroner

**CCL id:** `CC-ME-NOT-CONTACTED` · **NCHS severity:** error


**Summary.** In cases of accident, suicide or homicide, the medical examiner or coroner must be notified (item 31).


**Fix.** Notify the medical examiner or coroner and answer item 31 “Yes”.

### `MEItemMissing` — Item 31 not answered

**CCL id:** `CC-ME-ITEM-MISSING` · **NCHS severity:** warning


**Summary.** Item 31 records whether the medical examiner or coroner was contacted about this death. It should not be left blank.


**Fix.** Answer “Yes” or “No”.

### `InjuryItems` — Injury items incomplete

**CCL id:** `CC-INJURY-ITEMS` · **NCHS severity:** warning


**Summary.** When injury or poisoning caused or contributed to death, or the manner is anything other than natural, items 38 to 44 must be completed, including where and how the injury occurred and whether it was at work.


**Fix.** Complete the injury block: place of injury (general type), injury at work, how the injury occurred, and transportation role if relevant.

### `TransportRole` — Transportation role not given

**CCL id:** `CC-TRANSPORT-ROLE` · **NCHS severity:** warning


**Summary.** For a transportation injury, item 44 records the decedent's role: driver or operator, passenger, pedestrian, or other.


**Fix.** Select the decedent's role in item 44.

### `InjuryLowestLine` — Injury not on the lowest line

**CCL id:** `CC-INJURY-LOWEST-LINE` · **NCHS severity:** suggestion


**Summary.** In a violent death the external violence or accident happened first, so the injury belongs on the lowest line used in Part I, below the conditions it caused.


**Fix.** Put the injury or poisoning (for example “Blunt force injuries of head”) on the lowest line used.

### `MannerPending` — Manner pending investigation

**CCL id:** `CC-MANNER-PENDING` · **NCHS severity:** suggestion


**Summary.** “Pending investigation” is for when the manner cannot be determined within the time limit for filing. It must be updated later; the known cause of death should still be entered.


**Fix.** File the supplemental report or amendment once the investigation is complete.

### `MannerUndetermined` — Manner could not be determined

**CCL id:** `CC-MANNER-UNDETERMINED` · **NCHS severity:** suggestion


**Summary.** “Could not be determined” is only for when it is impossible to determine the manner after thorough investigation. It is not a substitute for “Pending investigation”.


**Fix.** Use this only after the investigation is complete.


## Item 31-36 checkboxes

### `AutopsyMissing` — Autopsy item not answered

**CCL id:** `CC-AUTOPSY-MISSING` · **NCHS severity:** warning


**Summary.** Item 33 is “Yes” if a partial or complete autopsy was performed, otherwise “No”.


**Fix.** Answer item 33.

### `AutopsyFindings` — Autopsy findings item inconsistent

**CCL id:** `CC-AUTOPSY-FINDINGS` · **NCHS severity:** warning


**Summary.** Item 34 says whether autopsy findings were available to complete the cause of death. Answer it when an autopsy was performed and leave it blank when none was.


**Fix.** Answer item 34 if item 33 is “Yes”; clear it if item 33 is “No”.

### `TobaccoMissing` — Tobacco item not answered

**CCL id:** `CC-TOBACCO-MISSING` · **NCHS severity:** warning


**Summary.** Item 35 asks whether, in the certifier's opinion, tobacco use contributed to death: Yes, Probably, No or Unknown.


**Fix.** Answer item 35.

### `TobaccoConsider` — Consider the tobacco item

**CCL id:** `CC-TOBACCO-CONSIDER` · **NCHS severity:** suggestion


**Summary.** The handbook gives emphysema, lung cancer, some heart disease, cancers of the head and neck, and fires started by smoking as examples where tobacco use may contribute.


**Fix.** Review item 35 in light of the conditions entered. This is your clinical judgement.

### `PregnancyMissing` — Pregnancy item not answered for a female decedent

**CCL id:** `CC-PREGNANCY-MISSING` · **NCHS severity:** warning


**Summary.** For a female decedent, item 36 records pregnancy status within the year before death. If she was not of reproductive age, select “Not pregnant within past year”.


**Fix.** Select one pregnancy status in item 36.

### `PregnancyMale` — Pregnancy item answered for a male decedent

**CCL id:** `CC-PREGNANCY-MALE` · **NCHS severity:** error


**Summary.** If the decedent was male, item 36 is left blank.


**Fix.** Clear item 36.

### `PregnancyAgeVerify` — Pregnancy status unusual for the age

**CCL id:** `CC-PREGNANCY-AGE-VERIFY` · **NCHS severity:** warning


**Summary.** NCHS found checkbox errors, especially overreporting at older ages, and since 2018 does not use the checkbox alone in coding for decedents aged 45 and over. A female too young or too old to be fecund should be marked “Not pregnant within past year”.


**Fix.** Verify item 36. If pregnancy did contribute, state the pregnancy-related condition in the cause of death.

### `PregnancyCause` — Pregnancy checked but not in the cause of death

**CCL id:** `CC-PREGNANCY-CAUSE` · **NCHS severity:** suggestion


**Summary.** For decedents aged 10 to 44, NCHS assigns a maternal underlying cause from the checkbox alone when the cause-of-death text does not mention pregnancy. An accurate checkbox matters, and so does describing any pregnancy-related condition.


**Fix.** Verify item 36. If pregnancy or its complications contributed, say so in Part I or Part II.
