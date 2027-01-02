#!/usr/bin/env python3
"""Check a death audit dataset against references/data-dictionary.md before analysis.

Usage:
    python validate_dataset.py deaths_dataset.csv [--report validation_report.md]

Errors (exit code 1) stop the statistics being trusted: unknown codes, misspellings,
impossible dates, contradictory grades. Warnings flag implausible but possible values.
Run it after every Step 11 and always before analyze_deaths.py.
"""
import argparse
import csv
import os
import re
import sys
from datetime import datetime

SCHEMA_VERSION = 4
# Schema v4 (Jan 2027) adds 10 MCCD Item 31-44 checkbox columns so the
# validator can run CauseChainLens's manner and items checks (MIT, NCHS
# HB2023): manner_of_death, me_contacted, injury_date/place/at_work/
# description, transport_role, autopsy_findings_used, tobacco_contributed,
# pregnancy_status. v2 and v3 rows stay valid (the checks that need these
# fields skip when the fields are absent).
# Schema v3 (Jan 2027) adds per-line MCCD columns so the validator can run
# structural checks ported from CauseChainLens (MIT, NCHS HB2023):
#   cod_line_a..d + cod_part_ii: the four Part I lines and Part II (NA allowed).
#       The validator prefers these when any is filled; otherwise it falls back
#       to v2 cod_immediate / cod_underlying.
#   interval_a..d: the onset-to-death interval per line ("2 days", "hours",
#       "Unknown"). Parsed by parse_interval_minutes() so the validator can
#       flag IntervalOrder errors (a line below shorter than the line above it).
# Schema v2 (Dec 2026) splits three columns that drifted across case audits:
#   referral_delay_h -> onset_to_arrival_h + referral_to_arrival_h;
#   mlc              -> mlc_indicated + mlc_registered;
#   ventilated       -> niv_used + invasive_ventilation.
# v2 rows remain valid: the validator keeps the v2 columns and the v3 per-line
# columns are optional. Writers should fill them for new audits.
V2_COLUMNS = [
    "case_code", "age_years", "sex", "district", "residence", "occupation", "education",
    "marital_status", "insurance", "adm_datetime", "death_datetime", "arrival_mode",
    "referral_source", "onset_to_arrival_h", "referral_to_arrival_h", "triage_category",
    "mlc_indicated", "mlc_registered", "department",
    "first_location", "place_of_death", "comorbidities", "charlson_index", "sbp", "hr", "rr",
    "spo2", "gcs", "news2_arrival", "door_to_doctor_min", "to_senior_review_h",
    "to_consultant_h", "to_antibiotic_h", "icu_needed", "icu_admitted", "icu_refused_bed",
    "icu_wait_h", "niv_used", "invasive_ventilation",
    "surgery_done", "escalation_missed", "tests_not_done",
    "cpr_attempted", "dnar_documented", "cod_immediate", "cod_immediate_icd", "cod_underlying",
    "cod_underlying_icd", "cod_contributory_icd", "drug_resistance_icd",
    "mccd_major_errors", "mccd_minor_errors",
    "mccd_error_types", "autopsy_done", "tier", "expected_death", "sjr_overall", "hogan",
    "ncepod", "contrib_factors", "domain_fail", "psy_dimension", "category_codes",
    "ocr_quality", "uncertain_fields", "cod_external_icd", "main_delay",
]
V3_EXTRA = [
    "cod_line_a", "cod_line_b", "cod_line_c", "cod_line_d", "cod_part_ii",
    "interval_a", "interval_b", "interval_c", "interval_d",
]
V4_EXTRA = [
    "manner_of_death", "me_contacted",
    "injury_date", "injury_place", "injury_at_work", "injury_description",
    "transport_role",
    "autopsy_findings_used", "tobacco_contributed", "pregnancy_status",
]
COLUMNS = V2_COLUMNS + V3_EXTRA + V4_EXTRA

YN = {"Y", "N", "NR"}
ENUM = {
    "sex": {"M", "F", "TG", "NR"},
    "residence": {"Rural", "Urban", "Semi-urban", "NR"},
    "occupation": {"Agriculture", "Labourer", "Homemaker", "Student", "Salaried", "Business",
                   "Unemployed", "Retired", "Child", "Other", "NR"},
    "education": {"Illiterate", "Primary", "Secondary", "HigherSecondary", "Graduate", "NR"},
    "marital_status": {"Single", "Married", "Widowed", "Separated", "NR"},
    "insurance": {"CMCHIS", "Other", "None", "NR"},
    "arrival_mode": {"108", "PrivateAmbulance", "OwnVehicle", "Police", "InterUnit", "Other", "NR"},
    "referral_source": {"Self", "PHC", "CHC_GH", "DistrictHQ", "Private", "OtherMCH", "NR"},
    "triage_category": {"Red", "Yellow", "Green", "NR"},
    "mlc_indicated": YN, "mlc_registered": {"Y", "N", "NA", "NR"},
    "icu_needed": YN, "icu_admitted": YN, "icu_refused_bed": YN,
    "niv_used": YN, "invasive_ventilation": YN,
    "escalation_missed": YN, "cpr_attempted": YN, "dnar_documented": YN,
    # Oncology, Haematology and Neurosurgery added in v2 so oncology and
    # haemato-oncology deaths do not spill into "Other" and disappear from
    # Table 2 / Figure 7b. Keep this enum in sync with the cover-field options
    # the case-report-template offers.
    "department": {"Medicine", "Surgery", "OG", "Paediatrics", "Neonatology", "Orthopaedics",
                   "Neurology", "Neurosurgery", "Cardiology", "Nephrology", "Gastro",
                   "Pulmonology", "Psychiatry", "Emergency",
                   "Oncology", "Haematology", "Other"},
    "first_location": {"ED", "Ward", "ICU", "HDU", "LabourRoom", "NR"},
    "place_of_death": {"ED", "Ward", "ICU", "HDU", "OT", "LabourRoom", "NR"},
    "surgery_done": {"Emergency", "Elective", "N", "NR"},
    "autopsy_done": {"Y", "N"},
    "tier": {"1", "2", "3"},
    "expected_death": {"Expected", "Unexpected"},
    "ncepod": {"A", "B", "C", "D", "E", "F"},
    "psy_dimension": {"Y", "N", "Unclear"},
    "ocr_quality": {"Good", "Fair", "Poor"},
    "main_delay": {"None", "1", "2", "3a", "3b"},
    # v4 Item 31-44 checkboxes (MCCD Form 4). NR = not recorded on this copy;
    # NA = not applicable to this case (e.g. pregnancy_status for a male).
    "manner_of_death": {"Natural", "Accident", "Suicide", "Homicide",
                        "Pending", "Undetermined", "NR"},
    "me_contacted": {"Y", "N", "NA", "NR"},
    "injury_at_work": {"Y", "N", "NA", "NR"},
    "transport_role": {"Driver", "Passenger", "Pedestrian", "Cyclist",
                       "Motorcyclist", "Other", "NA", "NR"},
    "autopsy_findings_used": {"Y", "N", "NA", "NR"},
    "tobacco_contributed": {"Y", "N", "Probably", "Unknown", "NA", "NR"},
    "pregnancy_status": {"NotPregnant", "PregnantAtDeath", "Within42d",
                         "Within1y", "Unknown", "NA", "NR"},
}
MULTI = {
    "comorbidities": {"DM", "HTN", "CAD", "CKD", "CLD", "COPD", "Asthma", "TB", "HIV", "Malignancy",
                      "Stroke", "MentalIllness", "SubstanceUse", "Pregnancy", "Other", "None", "NR"},
    # MCCD error types: the v1 set (ModeOfDying, WrongSequence, ...) plus the
    # structural / specificity codes adapted from CauseChainLens (MIT, NCHS
    # HB2023), covering the errors the committee's MCCD reviewer actually
    # catches. See references/framework.md §8.2 for the full table.
    "mccd_error_types": {
        # v1 major
        "ModeOfDying", "WrongSequence", "IllDefined", "MultiplePerLine", "MannerConflict",
        # v1 minor
        "Abbreviation", "NoInterval", "Illegible", "MaternalOmitted",
        # v2 structural additions (from CCL)
        "LineAEmpty", "LineGap", "DueToOnLine", "IntervalDash", "IntervalOrder",
        "DuplicateLine", "PartIIDuplicatesPartI", "ICDCodeAsCause", "Parenthetical",
        "Unknown",
        # v2 specificity additions (from CCL)
        "OldAge", "NonspecificUnderlying", "OrganFailureNoCause",
        "NeoplasmNoSite", "StrokeNoType", "DementiaNoType", "DiabetesNoType",
        "InfectionNoOrganism", "DrugNotNamed", "CareComplication",
        # v2 manner / external (from CCL)
        "MannerMissing", "ExternalNatural", "MLCNotRegistered",
        # v4 manner + items additions (from CCL checkManner / checkItems)
        "MEReferral", "MEReferralCheck", "MENotContacted", "MEItemMissing",
        "InjuryItems", "InjuryLowestLine", "TransportRole",
        "MannerPending", "MannerUndetermined",
        "AutopsyMissing", "AutopsyFindings",
        "TobaccoMissing", "TobaccoConsider",
        "PregnancyMissing", "PregnancyMale", "PregnancyAgeVerify", "PregnancyCause",
        "Prematurity", "SIDS",
        "None",
    },
    "category_codes": {"BD", "ED-24", "D-48", "LATE", "ICU", "POST-OP", "ANAES", "MAT", "NEO", "CH",
                       "MLC", "UNEXP", "EOL", "LAMA", "PSY", "HAI", "TRF"},
    "domain_fail": set("ABCDEFGHIJKLMNOPQ") | {"None"},
}
MAJOR_TYPES = {
    "ModeOfDying", "WrongSequence", "IllDefined", "MultiplePerLine", "MannerConflict",
    "LineAEmpty", "OldAge", "MannerMissing", "ExternalNatural", "ICDCodeAsCause",
    "MENotContacted",
}
MINOR_TYPES = {
    "Abbreviation", "NoInterval", "Illegible", "MaternalOmitted",
    "LineGap", "DueToOnLine", "IntervalDash", "IntervalOrder", "DuplicateLine",
    "PartIIDuplicatesPartI", "Parenthetical",
    "NonspecificUnderlying", "OrganFailureNoCause", "NeoplasmNoSite",
    "StrokeNoType", "DementiaNoType", "DiabetesNoType", "InfectionNoOrganism",
    "DrugNotNamed", "CareComplication", "MLCNotRegistered",
}
CONTRIB_LEVELS = {"Patient", "Prehospital", "Clinician", "Team", "Task", "Environment", "Organisation"}
# (column, min, max, allow NA)
NUMERIC = [
    ("age_years", 0, 110, False),
    ("onset_to_arrival_h", 0, 10000, True),   # NA for unknown-onset (e.g. found down)
    ("referral_to_arrival_h", 0, 240, True),   # NA when self-referred
    ("charlson_index", 0, 37, False),
    ("sbp", 0, 300, False), ("hr", 0, 250, False), ("rr", 0, 80, False), ("spo2", 0, 100, False),
    ("gcs", 3, 15, False), ("news2_arrival", 0, 20, False), ("door_to_doctor_min", 0, 1440, False),
    ("to_senior_review_h", 0, 2000, False), ("to_consultant_h", 0, 2000, False),
    ("to_antibiotic_h", 0, 2000, True), ("icu_wait_h", 0, 2000, True), ("tests_not_done", 0, 50, False),
    # Caps widened to match the enum catalogue: MAJOR_TYPES has 11 entries and
    # MINOR_TYPES has 21. A real certificate may plausibly carry several of each,
    # especially a multi-line chain with abbreviations, missing intervals and
    # non-specific terms. The cross-check against `mccd_error_types` at line
    # ~1016 is what enforces semantic consistency; the range check is only a
    # sanity rail against typos.
    ("mccd_major_errors", 0, 15, False), ("mccd_minor_errors", 0, 25, False),
    ("sjr_overall", 1, 5, False), ("hogan", 1, 6, False),
]
# Strict ICD-10 shape: a letter and two digits, optional dot + 1-2 alphanumerics.
# The `1` vs `I` confusion ("150.1" for "I50.1") shows up as a leading digit,
# which the regex rejects outright; we add a targeted hint in the error text.
ICD = re.compile(r"^[A-Z][0-9]{2}(\.[0-9A-Z]{1,2})?$")
ICD_DIGIT_TYPO = re.compile(r"^[0-9]{2,3}(\.[0-9A-Z]{1,2})?$")
SUSPECT_UNDERLYING = re.compile(r"^(R|I46|I49\.9|J96|R09|R57|R99)", re.I)

# ---------------------------------------------------------------------------
# MCCD text-field checks. Adapted from CauseChainLens (MIT, (c) 2026 Dr Nilesh
# Panchal; derived from CDC/NCHS HB2023 public-domain content); see
# references/mccd-term-lists.md. The term lists back the error codes in
# references/framework.md §8.2 that fire against cod_immediate and cod_underlying
# free-text.
# ---------------------------------------------------------------------------

# Terminal events. Standing alone on I(a) is usually tolerated, but standing as
# the underlying cause (lowest populated line) is an error (NCHS HB2023 p. 12).
MECHANISM_WORDS = re.compile(
    r"\b(cardiac arrest|cardiopulmonary arrest|cardio-?respiratory arrest|respiratory arrest|"
    r"pulmonary arrest|ventricular fibrillation|sudden death)\b", re.I,
)

OLD_AGE_WORDS = re.compile(r"\b(senescence|old age|infirmity|advanced age)\b", re.I)

ORGAN_FAILURE_WORDS = re.compile(
    r"\b(congestive heart failure|cardiac failure|heart failure|"
    r"hepatic failure|liver failure|renal failure|kidney failure|respiratory failure)\b", re.I,
)

# The long NONSPECIFIC list (NCHS HB2023 Common Problems p. 32, ~95 entries).
# Presence on the UNDERLYING line is flagged; on I(a) it is fine.
NONSPECIFIC_WORDS = re.compile(
    r"\b(abdominal haemorrhage|abscess|acute myocardial infarction|acute respiratory distress syndrome|"
    r"a?rds|adhesions|altered mental status|anaemia|anemia|anoxia|anoxic encephalopathy|arrhythmia|"
    r"ascites|aspiration|atrial fibrillation|bacteraemia|bacteremia|bedridden|biliary obstruction|"
    r"bowel obstruction|brain injury|brain ?stem herniation|carcinogenesis|carcinomatosis|"
    r"cardiac dysrhythmia|cardiomyopathy|cellulitis|cerebellar tonsillar herniation|"
    r"cerebral oedema|cerebral edema|cerebrovascular accident|chronic bedridden|cirrhosis|"
    r"coagulopathy|compression fracture|convulsions|decubitus ulcer|dehydration|dementia|"
    r"diarrhoea|diarrhea|disseminated intravascular coagulopathy|disseminated intravascular coagulation|"
    r"dic|dysrhythmia|end-stage liver disease|end-stage renal disease|epidural haematoma|"
    r"epidural hematoma|exsanguination|failure to thrive|fracture|gangrene|"
    r"gastrointestinal haemorrhage|gastrointestinal bleed|haemothorax|hemothorax|hepatitis|"
    r"hepatorenal syndrome|hyperglycaemia|hyperglycemia|hyperkalaemia|hyperkalemia|"
    r"hyponatraemia|hyponatremia|hypotension|hypovolaemic shock|hypovolemic shock|"
    r"immunosuppression|increased intracranial pressure|intracranial haemorrhage|"
    r"intracranial hemorrhage|malnutrition|metabolic encephalopathy|multiorgan failure|"
    r"multi-?organ failure|multisystem organ failure|multiple organ dysfunction syndrome|mods?|"
    r"myocardial infarction|necrotizing soft[- ]tissue infection|head injury|"
    r"pancytopenia|paralysis|perforated gallbladder|peritonitis|pleural effusion|pneumonia|"
    r"pulmonary oedema|pulmonary edema|pulmonary embolism|pulmonary insufficiency|"
    r"seizures?|sepsis|septic shock|shock|starvation|subarachnoid haemorrhage|"
    r"subarachnoid hemorrhage|subdural haematoma|subdural hematoma|thrombocytopenia|"
    r"uncal herniation|urinary tract infection|ventricular tachycardia|volume depletion)\b",
    re.I,
)

# Specificity regexes (NCHS HB2023 p. 11).
NEOPLASM_WORDS = re.compile(
    r"\b(cancer|carcinoma|adenocarcinoma|malignancy|malignant neoplasm|neoplasm|"
    r"tumou?r(?! lysis)|sarcoma|lymphoma|leukaemia|leukemia|myeloma|"
    r"metastatic disease|metastases)\b", re.I,
)
NEOPLASM_SITE_WORDS = re.compile(
    r"\b(of (the )?[a-z]+|lung|bronch\w*|breast|colon\w*|rect\w*|colorectal|sigmoid|cecum|caecum|"
    r"prostat\w*|pancrea\w*|ovar\w*|liver|hepatocellular|stomach|gastric|esophag\w*|oesophag\w*|"
    r"bladder|urothelial|kidney|renal|brain|glioblastoma|glioma|astrocytoma|skin|melanoma|"
    r"cervi\w*|uter\w*|endometri\w*|thyroid|bone|osteosarcoma|laryn\w*|tongue|oral|pharyn\w*|"
    r"oropharyn\w*|nasopharyn\w*|head and neck|bile duct|cholangiocarcinoma|gallbladder|"
    r"testi\w*|mesothelioma|pleura\w*|thym\w*|adrenal|intestin\w*|duoden\w*|appendi\w*|"
    r"anal|anus|vulv\w*|penile|sinus|salivary|parotid|primary (site )?unknown|unknown primary)\b",
    re.I,
)
HEME_TYPE_WORDS = re.compile(
    r"\b(acute|chronic|myeloid|myelogenous|lymphocytic|lymphoblastic|promyelocytic|hodgkin|"
    r"non-hodgkin|b-cell|t-cell|follicular|mantle|burkitt|diffuse large|marginal|multiple|"
    r"plasma cell|hairy cell)\b", re.I,
)
STROKE_WORDS = re.compile(r"(?<!heat )(?<!sun )\b(stroke|cerebrovascular accident|cva)\b", re.I)
STROKE_TYPE_WORDS = re.compile(
    r"\b(haemorrhag\w*|hemorrhag\w*|infarct\w*|isch[a]?emic|embolic|thrombotic|lacunar|bleed\w*)\b",
    re.I,
)
DEMENTIA_WORDS = re.compile(r"\bdementia\b", re.I)
DEMENTIA_TYPE_WORDS = re.compile(
    r"\b(alzheimer\w*|vascular|lewy|frontotemporal|parkinson\w*|huntington\w*|mixed|"
    r"alcohol\w*|multi-infarct|creutzfeldt|human immunodeficiency virus|semantic)\b", re.I,
)
DIABETES_WORDS = re.compile(r"\bdiabet(es|ic)\b(?! insipidus)", re.I)
DIABETES_TYPE_WORDS = re.compile(
    r"\b(type ?(1|2|i|ii|one|two)|gestational|monogenic|neonatal|maturity[- ]onset|secondary|"
    r"insulin[- ]dependent|non[- ]?insulin[- ]dependent|cystic fibrosis|steroid[- ]induced|"
    r"drug[- ]induced|pancreatogenic|t1dm|t2dm|iddm|niddm)\b", re.I,
)
INFECTION_WORDS = re.compile(
    r"\b(pneumonia|sepsis|septic shock|septicaemia|septicemia|bacteraemia|bacteremia|"
    r"urinary tract infection|cellulitis|abscess|meningitis|endocarditis|osteomyelitis|"
    r"peritonitis|empyema|encephalitis|pyelonephritis|cholangitis)\b(?! of)", re.I,
)
ORGANISM_WORDS = re.compile(
    r"\b(staphylococc\w*|streptococc\w*|pneumococc\w*|enterococc\w*|escherichia|e\.? ?coli|"
    r"klebsiella|pseudomonas|acinetobacter|proteus|enterobacter\w*|serratia|clostridi\w*|"
    r"clostridioides|haemophilus|legionella|neisseria|listeria|salmonella|mycobacter\w*|"
    r"tubercul\w*|candida|aspergill\w*|pneumocystis|cryptococc\w*|influenza|covid-?19|"
    r"sars-?cov-?2|coronavirus|respiratory syncytial|cytomegalovirus|herpes|varicella|measles|"
    r"virus|viral|bacterial|fungal|organism|culture[- ]negative|methicillin|vancomycin|aureus|"
    r"vibrio|shigella|rotavirus|hepatitis [abce]|cholera|typhoid|malaria|dengue|leptospir\w*|"
    r"rickettsi\w*|plasmodium)\b", re.I,
)
BROAD_DRUG_WORDS = re.compile(
    r"\b(drugs?|medicines?|medications?|multidrug|multi-drug|multiple drugs?|mixed drugs?|"
    r"polysubstance|poly-substance|polypharmacy)\b", re.I,
)
CARE_COMPLICATION_WORDS = re.compile(
    r"\b(complication of surgery|surgical complication|post-?operative|iatrogenic|"
    r"adverse (drug )?reaction|adverse effect)\b", re.I,
)
# External-cause wording that, if present in any MCCD text field, implies the
# manner of death is NOT Natural and an ICD-10 V01-Y98 code must be populated.
EXTERNAL_CAUSE_WORDS = re.compile(
    r"\b(injur\w*|trauma\w*|gunshot|firearm|stab wound|stabbing|fall(?:ing|en|s)?|fell|"
    r"drown\w*|hanging|strangulation|ligature|suffocation|smother\w*|overdose|poisoning|"
    r"motor vehicle|car crash|collision|struck by|hit by|run over|electrocution|"
    r"carbon monoxide|smoke inhalation|assault|beaten|self-inflicted|suicide|homicide|"
    r"snake ?bite|envenomation|organophosphate|pesticide|insecticide)\b", re.I,
)

# Clinical compound terms where "injury" (or "trauma") is a pathological
# descriptor, not an external-cause event. These are stripped from the text
# before EXTERNAL_CAUSE_WORDS runs, so the cue "external-cause wording present"
# does not fire on acute kidney injury, acute lung injury, ischaemic brain
# injury, etc. Match order matters: longer / more specific phrases first so
# they consume the "injury" token before shorter ones can.
CLINICAL_INJURY_COMPOUNDS = re.compile(
    r"\b(transfusion[- ]related acute lung injur\w*|"
    r"hypoxic[- ]ischa?emic (brain|encephalopathic) injur\w*|"
    r"acute kidney injur\w*|acute lung injur\w*|"
    r"(ischa?emic|hypoxic|anoxic|reperfusion|myocardial|kidney|renal|hepatic|"
    r"drug[- ]induced|chemotherapy[- ]induced|radiation[- ]induced) "
    r"(brain )?injur\w*|"
    r"ventilator[- ]induced lung injur\w*)\b", re.I,
)


def _strip_clinical_injury(text):
    """Replace clinical compound injury/trauma phrases with spaces so they
    do not trigger the external-cause cue. Preserves length for offset-based
    messages downstream."""
    if not text:
        return text
    return CLINICAL_INJURY_COMPOUNDS.sub(lambda m: " " * len(m.group(0)), text)

# Intervals typed on the MCCD ("2 days", "hours", "about 3 years", "Unknown").
# parse_interval_minutes returns (min, max) in minutes or None when unreadable;
# the engine uses the range to check that Part I intervals descend from the
# underlying line up to I(a). Adapted from CCL src/lib/engine/interval.ts.
_INTERVAL_UNITS = [
    (re.compile(r"^(sec|secs|second|seconds)$"), 1/60, 1),
    (re.compile(r"^(min|mins|minute|minutes)$"), 1, 60),
    (re.compile(r"^(h|hr|hrs|hour|hours)$"), 60, 1440),
    (re.compile(r"^(d|day|days)$"), 1440, 10080),
    (re.compile(r"^(wk|wks|week|weeks)$"), 10080, 43200),
    (re.compile(r"^(mo|mos|month|months)$"), 43200, 525600),
    (re.compile(r"^(y|yr|yrs|year|years)$"), 525600, float("inf")),
]
_WORD_NUMBERS = {"a": 1, "an": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
                 "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11,
                 "twelve": 12, "several": 3, "few": 2}


def parse_interval_minutes(raw):
    """Return (min_minutes, max_minutes) or None if unreadable.

    Reads intervals like "2 days", "about 3 years", "hours", "< 1 hour", "Unknown".
    Unknown intervals return (0, inf) so they never contradict an ordering check.
    """
    if not raw or not raw.strip():
        return None
    text = raw.lower()
    text = re.sub(r"[–—]", "-", text)
    text = re.sub(r"\b(approximately|approx\.?|about|around|roughly|estimated|est\.?|~)\s*", "", text)
    text = re.sub(r"[~,]", " ", text).strip()
    if not text:
        return None
    if re.match(r"^(unknown|unk\.?|undetermined|not known|nr|na)$", text):
        return (0.0, float("inf"))
    less = bool(re.match(r"^(less than|under|<)\s*", text))
    more = bool(re.match(r"^(more than|over|greater than|>|at least)\s*", text)) or text.endswith("+")
    cleaned = re.sub(r"^(less than|under|<|more than|over|greater than|>|at least)\s*", "", text)
    cleaned = cleaned.rstrip("+")
    cleaned = re.sub(r"(\d)([a-z])", r"\1 \2", cleaned)
    cleaned = re.sub(r"(\d)\s*-\s*(\d)", r"\1 to \2", cleaned)
    words = [w for w in cleaned.split() if w and w != "of"]
    if not words:
        return None
    # Bare unit ("hours", "days").
    if len(words) == 1:
        for rx, lo, hi in _INTERVAL_UNITS:
            if rx.match(words[0]):
                return (lo, hi)
        return None
    unit_word = words[-1]
    unit = next(((lo, hi) for rx, lo, hi in _INTERVAL_UNITS if rx.match(unit_word)), None)
    if not unit:
        return None
    lo_unit, hi_unit = unit
    nums = [w for w in words[:-1] if w not in ("to", "a")]
    values = []
    for w in nums:
        if re.match(r"^\d+(\.\d+)?$", w):
            values.append(float(w))
        elif w in _WORD_NUMBERS:
            values.append(float(_WORD_NUMBERS[w]))
        else:
            return None
    if not values:
        return (lo_unit, hi_unit)
    lo = min(values) * lo_unit
    hi = max(values) * lo_unit
    if less:
        return (0.0, hi)
    if more:
        return (lo, float("inf"))
    return (lo, hi)


def interval_starts_later(lower, upper):
    """True iff lower line's interval is CERTAINLY shorter than upper's.
    lower/upper are (min, max) tuples or None. None means unreadable -> no flag."""
    if not lower or not upper:
        return False
    return lower[1] < upper[0]


# Abbreviations loaded from assets/mccd-banned-abbreviations.csv on first use.
_ABBREVIATIONS_CACHE = None


def load_abbreviations():
    global _ABBREVIATIONS_CACHE
    if _ABBREVIATIONS_CACHE is not None:
        return _ABBREVIATIONS_CACHE
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..",
                        "assets", "mccd-banned-abbreviations.csv")
    out = {}
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or line.startswith("abbr,"):
                    continue
                parts = next(csv.reader([line]))
                if len(parts) < 2:
                    continue
                abbr, expansion = parts[0].strip(), parts[1].strip()
                is_word = len(parts) >= 3 and parts[2].strip() == "1"
                out[abbr] = (expansion, is_word)
    except OSError:
        pass
    _ABBREVIATIONS_CACHE = out
    return out


def find_abbreviations(text):
    """Return [(abbr, expansion)] found in `text`. Case-sensitive: `AMI` flags,
    `ami` does not. `is_word` abbreviations (AIDS, PAD) flag only when text is
    not all caps (so ALL-CAPS brand names are fine)."""
    if not text or text in ("None", "NR", "NA"):
        return []
    abbrs = load_abbreviations()
    hits = []
    all_caps = text.upper() == text and any(c.isalpha() for c in text)
    for token in re.findall(r"\b[A-Za-z][A-Za-z0-9-]*\b", text):
        entry = abbrs.get(token)
        if not entry:
            continue
        expansion, is_word = entry
        if is_word and all_caps:
            continue
        hits.append((token, expansion))
    return hits


def check_mccd_text(field_label, text, is_underlying=False):
    """Return [(error_code, message)] for the MCCD free-text field.

    field_label is "I(a)", "I(b)", "underlying" etc. (used in messages).
    is_underlying=True applies the stricter "terminal event / organ failure /
    non-specific / old age must not stand as the underlying cause" rules.
    """
    out = []
    if not text or text.strip() in ("", "NR", "NA", "None"):
        return out
    t = text.strip()
    for abbr, exp in find_abbreviations(t):
        out.append(("Abbreviation", f"{field_label}: '{abbr}' is an abbreviation — write '{exp}' instead"))
    if OLD_AGE_WORDS.search(t):
        out.append(("OldAge", f"{field_label}: 'old age' / 'senescence' is not a cause (age is recorded elsewhere)"))
    if is_underlying:
        if MECHANISM_WORDS.search(t):
            out.append(("ModeOfDying", f"{field_label}: terminal event ('{t}') cannot be the underlying cause"))
        if ORGAN_FAILURE_WORDS.search(t):
            out.append(("OrganFailureNoCause", f"{field_label}: organ-system failure as underlying cause — state the disease that caused the failure"))
        if NONSPECIFIC_WORDS.search(t):
            out.append(("NonspecificUnderlying", f"{field_label}: '{t}' is a process that needs an etiology below it, not the underlying cause"))
    # Specificity checks (apply to every line)
    if NEOPLASM_WORDS.search(t):
        if not (NEOPLASM_SITE_WORDS.search(t) or HEME_TYPE_WORDS.search(t)):
            out.append(("NeoplasmNoSite", f"{field_label}: '{t}' names a cancer without primary site or cell type"))
    if STROKE_WORDS.search(t) and not STROKE_TYPE_WORDS.search(t):
        out.append(("StrokeNoType", f"{field_label}: stroke without type (ischaemic / haemorrhagic)"))
    if DEMENTIA_WORDS.search(t) and not DEMENTIA_TYPE_WORDS.search(t):
        out.append(("DementiaNoType", f"{field_label}: dementia without type (Alzheimer / vascular / Lewy / FTD / mixed)"))
    if DIABETES_WORDS.search(t) and not DIABETES_TYPE_WORDS.search(t):
        out.append(("DiabetesNoType", f"{field_label}: diabetes without type (type 1 / type 2 / gestational / secondary)"))
    if INFECTION_WORDS.search(t) and not ORGANISM_WORDS.search(t):
        out.append(("InfectionNoOrganism", f"{field_label}: infection without organism — name it or mark 'culture-negative'"))
    if BROAD_DRUG_WORDS.search(t):
        out.append(("DrugNotNamed", f"{field_label}: broad drug term — name each substance"))
    if CARE_COMPLICATION_WORDS.search(t):
        out.append(("CareComplication", f"{field_label}: complication of care — state the underlying disease being treated plus the complication"))
    if EXTERNAL_CAUSE_WORDS.search(_strip_clinical_injury(t)):
        out.append(("ExternalCueHint", f"{field_label}: external-cause wording present — confirm cod_external_icd is V01-Y98 and MLC is registered"))
    # Prematurity / SIDS (neonatal specificity). Age < 1 year.
    if re.search(r"\bprematur\w*\b|\bpreterm\b", t, re.I):
        out.append(("Prematurity", f"{field_label}: prematurity must be followed by the condition that caused the preterm delivery (chorioamnionitis, pre-eclampsia, placental abruption, etc.)."))
    if re.search(r"\b(sudden infant death syndrome|sids)\b", t, re.I):
        out.append(("SIDS", f"{field_label}: SIDS needs a complete investigation by the inquest authority before certification."))
    return out


# ---------------------------------------------------------------------------
# Structure checks. Ported from CauseChainLens src/lib/engine/engine.ts
# (MIT, (c) 2026 Dr Nilesh Panchal; derived from CDC/NCHS HB2023 public-domain
# content). Fire only when the row has v3 per-line data (cod_line_a..d +
# interval_a..d); v2 rows skip these.
# ---------------------------------------------------------------------------

# Multi-condition: and / & / plus / + / semicolon / slash between conditions.
STRUCT_MULTI_CONDITION = re.compile(r"\s(and|&|plus|\+)\s|;|\s/\s|\w/\w", re.I)
# Compound phrases that are single conditions even though they contain "and".
STRUCT_COMPOUND_AND = re.compile(
    r"\b(head and neck|hypertensive and atherosclerotic|atherosclerotic and hypertensive|"
    r"hand,? foot and mouth|ear,? nose and throat)\b", re.I,
)
# Toxicity wording that may legitimately name several substances together.
STRUCT_DRUG_COMBINATION = re.compile(r"\b(toxicity|intoxication|poisoning|overdose)\b", re.I)
STRUCT_INLINE_DUE_TO = re.compile(
    r"\b(due to|secondary to|caused by|as a consequence of|as a result of|resulting from)\b", re.I,
)
STRUCT_ICD_CODE = re.compile(r"(?<![Vv]itamin\s)\b[A-Z]\d{2}(?:\.[0-9A-Z]{1,4})?\b")
STRUCT_NUMBERED = re.compile(r"^\s*(\d{1,2}|[ivx]{1,4})[.)]\s+", re.I)
STRUCT_PARENTHESES = re.compile(r"[()\[\]{}]")
STRUCT_UNKNOWN_ONLY = re.compile(
    r"^(unknown|undetermined|unknown cause|cause unknown|cause undetermined)\.?$", re.I,
)
STRUCT_DASH = re.compile(r"[-–—]")


def _condition_key(text):
    """Normalized fingerprint of a condition for duplicate detection.
    Lower-cases, strips punctuation and common qualifiers."""
    if not text:
        return ""
    t = text.lower().strip()
    t = re.sub(r"\b(acute|chronic|probable|probably|presumed|possible|suspected|possible)\b", " ", t)
    t = re.sub(r"[^a-z0-9]+", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t


def check_mccd_structure(lines, intervals, part_ii):
    """Port of CCL checkStructure + checkFormatting.

    lines: dict {'a': '...', 'b': '...', 'c': '...', 'd': '...'}; empty / NA
           means the line is not used.
    intervals: dict of the same shape with the interval text per line.
    part_ii: free text for Part II (NA / '' means empty).

    Returns a list of (error_code, message). Message names the line (I(a), I(b),
    ...) so the committee can locate the finding on Form 4.
    """
    out = []
    order = ["a", "b", "c", "d"]
    LABEL = {"a": "I(a)", "b": "I(b)", "c": "I(c)", "d": "I(d)"}

    def _filled(v):
        return bool(v and v.strip() and v.strip().upper() not in ("NA", "NR", "NONE"))

    used = [k for k in order if _filled(lines.get(k, ""))]
    if not used:
        out.append(("LineAEmpty", "Part I is empty. Line a must always have an entry."))
        return out

    # LineAEmpty when a is blank but lower lines are filled.
    if not _filled(lines.get("a", "")):
        out.append(("LineAEmpty", "I(a) is blank but lower lines are filled — the immediate cause belongs on I(a)."))

    # LineGap: any blank line between used lines.
    lowest_idx = order.index(used[-1])
    for i in range(1, lowest_idx):
        key = order[i]
        if not _filled(lines.get(key, "")):
            out.append(("LineGap", f"Line {LABEL[key]} is blank between filled lines."))

    # Duplicate conditions across Part I lines.
    seen = {}
    for line in used:
        text = lines[line].strip()
        key = _condition_key(text)
        if key and key in seen:
            out.append(("DuplicateLine", f"{LABEL[line]}: '{text}' repeats {LABEL[seen[key]]}."))
        elif key:
            seen[key] = line

        # Per-line formatting checks.
        if STRUCT_PARENTHESES.search(text):
            out.append(("Parenthetical", f"{LABEL[line]}: parenthetical statement confuses ICD coding."))
        code_hit = STRUCT_ICD_CODE.search(text)
        if code_hit:
            out.append(("ICDCodeAsCause", f"{LABEL[line]}: '{code_hit.group(0)}' looks like an ICD code — write the disease in words."))
        if STRUCT_NUMBERED.match(text):
            out.append(("Parenthetical", f"{LABEL[line]}: the line starts with a number or Roman numeral."))
        if STRUCT_MULTI_CONDITION.search(text) and not STRUCT_COMPOUND_AND.search(text) and not STRUCT_DRUG_COMBINATION.search(text):
            out.append(("MultiplePerLine", f"{LABEL[line]}: more than one condition on one line — '{text}'."))
        # DueToOnLine: 'due to' inside one line when the next line below is free.
        next_idx = order.index(line) + 1
        room_below = next_idx < len(order) and not _filled(lines.get(order[next_idx], ""))
        due_hit = STRUCT_INLINE_DUE_TO.search(text)
        if due_hit and room_below:
            out.append(("DueToOnLine", f"{LABEL[line]}: '{due_hit.group(0)}' written inline while the next line is free — use the next line for the antecedent cause."))
        if STRUCT_UNKNOWN_ONLY.match(text):
            out.append(("Unknown", f"{LABEL[line]}: cause entered as unknown — attempt a best-judgement cause with 'probable' or ask the coroner."))

        # Interval checks.
        interval = intervals.get(line, "").strip()
        if not interval or interval.upper() in ("NA", "NR"):
            out.append(("NoInterval", f"{LABEL[line]}: no interval from onset to death given."))
        elif STRUCT_DASH.search(interval):
            out.append(("IntervalDash", f"{LABEL[line]}: the interval '{interval}' contains a dash — write one figure or a range with 'to'."))

    # IntervalOrder: a lower line (supposedly earlier) must not be shorter than the line above.
    for i in range(1, len(used)):
        up, lo = used[i - 1], used[i]
        up_iv = parse_interval_minutes(intervals.get(up, ""))
        lo_iv = parse_interval_minutes(intervals.get(lo, ""))
        if interval_starts_later(lo_iv, up_iv):
            out.append(("IntervalOrder", f"{LABEL[lo]} ('{intervals.get(lo, '').strip()}') began after {LABEL[up]} ('{intervals.get(up, '').strip()}'), yet it is listed as its cause."))

    # Part II duplicates Part I.
    if _filled(part_ii):
        ii_terms = [t.strip() for t in re.split(r"[;,]", part_ii) if t.strip()]
        for term in ii_terms:
            key = _condition_key(term)
            if key and key in seen:
                out.append(("PartIIDuplicatesPartI", f"Part II: '{term}' also appears on {LABEL[seen[key]]}."))
            # Part II should not continue the due-to sequence.
            if STRUCT_INLINE_DUE_TO.search(term):
                out.append(("PartIIDuplicatesPartI", f"Part II: '{term}' continues the Part I sequence — contributing conditions stand alone."))

    return out


# ---------------------------------------------------------------------------
# Manner + items checks. Ported from CauseChainLens src/lib/engine/engine.ts
# checkManner and checkItems (MIT, (c) 2026 Dr Nilesh Panchal; NCHS HB2023).
# Indian adaptation: "medical examiner or coroner" -> "police surgeon /
# inquest authority / MLC registry" (CrPC/BNSS 2023 section 174/194).
# ---------------------------------------------------------------------------

# NCHS HB2023 p. 33: conditions that may need ME / coroner referral.
ME_REFERRAL_REFER = re.compile(
    r"\b(asphyxia|asphyxiation|bolus|food bolus|choking|drug abuse|alcohol abuse|substance abuse|"
    r"drug overdose|alcohol overdose|intoxication|toxicity|epidural hae?matoma|exsanguination|"
    r"fall|fracture|fractured|fractures|hip fracture|hyperthermia|hypothermia|"
    r"open reduction|subdural hae?matoma|surgery|surgical|postoperative|post-operative|"
    r"operation|operative|thermal burn|chemical burn|burns?)\b", re.I,
)
ME_REFERRAL_CHECK = re.compile(
    r"\b(pulmonary emboli|pulmonary embolism|pulmonary embolus|seizure disorder|sepsis|"
    r"subarachnoid hae?morrhage)\b", re.I,
)


def check_mccd_manner(ws, all_text, lines_used_text=""):
    """Port of checkManner. ws is the dict of v4 fields.

    lines_used_text is the text of the lowest Part I line (for the
    InjuryLowestLine check). all_text is every MCCD text field joined.
    """
    out = []
    manner = (ws.get("manner_of_death", "") or "").strip()
    manner_l = manner.lower()

    if manner == "NR" or not manner:
        out.append(("MannerMissing", "Manner of death (Item 37) is not selected."))
    if manner_l == "pending":
        out.append(("MannerPending", "Manner of death is pending investigation — will need re-certification once findings are final."))
    if manner_l == "undetermined":
        out.append(("MannerUndetermined", "Manner of death is 'Could not be determined' — ensure autopsy, toxicology and inquest findings were considered."))

    has_external = bool(EXTERNAL_CAUSE_WORDS.search(_strip_clinical_injury(all_text)))
    external_natural = False
    if manner_l == "natural" and has_external:
        external_natural = True
        out.append(("ExternalNatural", "Cause-of-death text mentions an injury or poisoning, but manner is 'Natural'."))

    me = (ws.get("me_contacted", "") or "").strip().upper()
    # ME referral hints (only when the case is certified Natural and ME not contacted).
    if manner_l in ("natural", "", "nr") and me != "Y" and not external_natural:
        if ME_REFERRAL_REFER.search(all_text):
            out.append(("MEReferral", "Cause-of-death text names a condition on the NCHS list of possible late effects of injury (surgery, burns, fall, fracture, overdose, subdural/epidural haematoma). Item 31 does not show the inquest authority / police surgeon was informed."))
        if ME_REFERRAL_CHECK.search(all_text):
            out.append(("MEReferralCheck", "Cause-of-death text names a condition that can occasionally be a late effect of injury (sepsis, PE, SAH, seizure disorder). Check if recent trauma was ruled out."))

    if manner_l in ("accident", "suicide", "homicide") and me == "N":
        out.append(("MENotContacted", f"Manner is '{manner}' but Item 31 says the inquest authority / police surgeon was NOT informed — mandatory under CrPC 174 / BNSS 2023 section 194."))
    if me in ("", "NR"):
        out.append(("MEItemMissing", "Item 31 (inquest authority contacted) is not answered."))

    non_natural = manner_l not in ("", "nr", "natural")
    if non_natural or has_external:
        missing = []
        if not (ws.get("injury_place", "") or "").strip() or (ws.get("injury_place", "") or "").strip().upper() in ("NA", "NR"):
            missing.append("injury place (Item 40)")
        injury_work = (ws.get("injury_at_work", "") or "").strip().upper()
        try:
            age = float(ws.get("age_years", "0"))
        except (TypeError, ValueError):
            age = 0.0
        if injury_work in ("", "NR") and age >= 14:
            missing.append("injury at work (Item 41)")
        if not (ws.get("injury_description", "") or "").strip() or (ws.get("injury_description", "") or "").strip().upper() in ("NA", "NR"):
            missing.append("how the injury occurred (Item 43)")
        if missing:
            where = f"Manner is '{manner}'" if non_natural else "The cause mentions an injury or poisoning"
            out.append(("InjuryItems", f"{where}, but these injury items are blank: {', '.join(missing)}."))
        transport_hint = re.search(
            r"\b(motor vehicle|vehicle|car|truck|motorcycle|bicycle|cyclist|bike|pedestrian|"
            r"bus|train|aircraft|airplane|plane crash|boat|watercraft|collision|crash|"
            r"driver|passenger|all-terrain|snowmobile|tractor|auto)\b",
            all_text + " " + (ws.get("injury_description", "") or ""), re.I,
        )
        transport_role = (ws.get("transport_role", "") or "").strip().upper()
        if transport_hint and transport_role in ("", "NR"):
            out.append(("TransportRole", f"'{transport_hint.group(0)}' suggests a transportation injury, but Item 44 (transport role) is blank."))

    if manner_l in ("accident", "suicide", "homicide") and lines_used_text:
        if not EXTERNAL_CAUSE_WORDS.search(_strip_clinical_injury(lines_used_text)) and not ME_REFERRAL_REFER.search(lines_used_text):
            out.append(("InjuryLowestLine", f"Manner is '{manner}' but the lowest Part I line does not describe an injury or poisoning — the external cause should be the underlying cause."))

    return out


def check_mccd_items(ws, all_text):
    """Port of checkItems. ws is the dict of v4 fields."""
    out = []
    autopsy = (ws.get("autopsy_done", "") or "").strip().upper()
    autopsy_used = (ws.get("autopsy_findings_used", "") or "").strip().upper()
    if autopsy in ("", "NR"):
        out.append(("AutopsyMissing", "Item 33 (autopsy performed) is not answered."))
    if autopsy == "Y" and autopsy_used in ("", "NR", "NA"):
        out.append(("AutopsyFindings", "Autopsy was performed but Item 34 (findings used) is blank."))
    if autopsy == "N" and autopsy_used == "Y":
        out.append(("AutopsyFindings", "No autopsy was performed, so Item 34 should be blank."))

    tobacco = (ws.get("tobacco_contributed", "") or "").strip()
    if tobacco in ("", "NR"):
        out.append(("TobaccoMissing", "Item 35 (tobacco use contributed) is not answered."))
    tobacco_hint = re.search(
        r"\b(emphysema|lung cancer|carcinoma of (the )?lung|cancer of (the )?lung|lung carcinoma|"
        r"bronchogenic carcinoma|non-small cell lung|small cell lung|head and neck cancer|"
        r"laryngeal|larynx|oropharyngeal|pharynx|carcinoma of tongue|copd|chronic obstructive)\b",
        all_text, re.I,
    )
    if tobacco_hint and tobacco in ("N", ""):
        out.append(("TobaccoConsider", f"Cause of death names '{tobacco_hint.group(0)}'; Item 35 is '{tobacco or 'blank'}'."))

    sex = (ws.get("sex", "") or "").strip().upper()
    pregnancy = (ws.get("pregnancy_status", "") or "").strip()
    try:
        age = float(ws.get("age_years", "0"))
    except (TypeError, ValueError):
        age = 0.0
    pregnant_recently = pregnancy in ("PregnantAtDeath", "Within42d", "Within1y")

    if sex == "F" and pregnancy in ("", "NR"):
        in_range = 10 <= age <= 44
        if in_range:
            out.append(("PregnancyMissing", "Item 36 (pregnancy status) is blank; NCHS uses it to code maternal deaths in decedents aged 10-44."))
        else:
            out.append(("PregnancyMissing", "Item 36 (pregnancy status) is blank for a female decedent."))
    if sex == "M" and pregnancy and pregnancy not in ("NA", "NR", "NotPregnant"):
        out.append(("PregnancyMale", "Item 36 (pregnancy status) is answered for a male decedent."))
    if sex == "F" and pregnant_recently and (age < 10 or age >= 45):
        out.append(("PregnancyAgeVerify", f"Item 36 shows a pregnancy within the past year for a decedent aged {int(age)} — verify."))
    if sex == "F" and pregnant_recently and 10 <= age <= 44 and not re.search(
        r"\b(pregnan\w*|postpartum|post-partum|puerper\w*|obstetric\w*|eclampsia|preeclampsia|"
        r"pre-eclampsia|ectopic|abortion|miscarriage|placent\w*|amniotic|peripartum|gestation\w*|"
        r"cesarean|caesarean|hellp)\b", all_text, re.I):
        out.append(("PregnancyCause", "Item 36 shows a recent pregnancy, but neither Part I nor Part II mentions pregnancy — add the maternal cause to the chain."))

    return out


def parse_dt(v):
    try:
        return datetime.strptime(v, "%Y-%m-%d %H:%M")
    except ValueError:
        return None


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("--report", default=None)
    ap.add_argument(
        "--jurisdiction",
        choices=["india", "us", "all"],
        default="india",
        help=(
            "Which MCCD certification-quality rule set to apply. "
            "'india' (default) runs universal CoD principles plus the Indian "
            "MCCD Form 4 checks but skips the US NCHS Item 31-44 checks "
            "(medical examiner referral, tobacco, injury items, transport role, "
            "autopsy-findings-used), which contaminate Indian MCCD statistics "
            "when applied out of jurisdiction. 'us' runs the full NCHS-aligned "
            "rule set (what CauseChainLens itself does). 'all' is an alias for "
            "'us' and keeps every rule on; useful only for research comparison."
        ),
    )
    a = ap.parse_args()

    errors, warnings = [], []
    with open(a.csv, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.reader(f))
    if not rows:
        print("Empty file"); sys.exit(1)
    hdr = rows[0]
    # Accept two header shapes: full v3 (V2_COLUMNS + V3_EXTRA) and legacy v2
    # (V2_COLUMNS alone). v2 rows keep working; the structure checks that need
    # per-line data simply don't fire, and the validator says so once.
    # Accept v2 (67 cols), v3 (76 cols) and v4 (86 cols). The validator
    # only fires v3 structure checks on v3+ rows and v4 manner/items checks
    # on v4 rows; missing columns are reported once in the header warning.
    if hdr == COLUMNS:
        schema_in_use = 4
    elif hdr == V2_COLUMNS + V3_EXTRA:
        schema_in_use = 3
        warnings.append(("header", "-", "Dataset uses schema v3; manner/items checks "
                         "(MannerMissing, MEReferral, AutopsyMissing, TobaccoMissing, PregnancyMissing, ...) "
                         "are skipped. Add the v4 columns for the next audit."))
    elif hdr == V2_COLUMNS:
        schema_in_use = 2
        warnings.append(("header", "-", "Dataset uses legacy schema v2; MCCD structure, manner and items checks "
                         "are skipped. Add the v3 + v4 columns for the next audit."))
    else:
        missing = [c for c in V2_COLUMNS if c not in hdr]
        extra = [c for c in hdr if c not in COLUMNS]
        errors.append(("header", "-", f"Header does not match v2, v3 or v4 data dictionary. Missing: {missing or 'none'}; "
                       f"unexpected: {extra or 'none'}"))
        if missing:
            report(errors, warnings, len(rows) - 1, a.report); sys.exit(1)
        schema_in_use = 2
    seen = {}
    for n, r in enumerate(rows[1:], start=2):
        if len(r) != len(hdr):
            errors.append((f"row {n}", "-", f"{len(r)} cells, expected {len(hdr)} (unquoted comma?)"))
            continue
        d = dict(zip(hdr, r))
        cc = d["case_code"] or f"row {n}"

        def E(col, msg):
            errors.append((cc, col, msg))

        def W(col, msg):
            warnings.append((cc, col, msg))

        # v3+ per-line MCCD columns (cod_line_a..d) are **the text as certified**
        # by the attending doctor. cod_immediate / cod_underlying (v2) are the
        # **reviewer-corrected** chain, used downstream for ICD-10 coding and
        # cause-of-death statistics. MCCD-quality error statistics must reflect
        # what was certified — not what the reviewer corrected — so the text
        # checks run against cod_line_a..d when present, not against the
        # corrected values. The two remain populated independently:
        #   cod_line_a..d  → input for check_mccd_text, check_mccd_structure
        #   cod_immediate, cod_underlying  → ICD-10 chapter tallies, leading-
        #     causes table, exported CSV downstream
        # On v2-only rows (no per-line columns), the fallback below uses
        # cod_immediate / cod_underlying since nothing else is available.
        def _f(v): return v and v.strip() and v.strip().upper() not in ("NA", "NR", "NONE")
        if schema_in_use >= 3:
            order = ["a", "b", "c", "d"]
            used_keys = [k for k in order if _f(d.get(f"cod_line_{k}", ""))]
            if used_keys:
                # Only backfill when the reviewer left the v2 field blank, so
                # we do not overwrite an explicit reviewer-corrected entry.
                if not d["cod_immediate"].strip():
                    d["cod_immediate"] = d.get(f"cod_line_{used_keys[0]}", "").strip()
                if not d["cod_underlying"].strip():
                    d["cod_underlying"] = d.get(f"cod_line_{used_keys[-1]}", "").strip()

        # v3 per-line cells (cod_line_b/c/d, cod_part_ii, interval_b/c/d) are
        # allowed to be blank — a 2-line MCCD fills only a and b. Treat empty
        # as "line not used" rather than a missing-data error. cod_line_a must
        # hold something.
        V3_OPT = set(V3_EXTRA) - {"cod_line_a", "interval_a"} if schema_in_use >= 3 else set()
        # v4 Item 31-44 cells: blank allowed (the checks themselves flag it as
        # the relevant code, e.g. MannerMissing / AutopsyMissing); this keeps
        # the blank-cell error out of the report when a v4 row has not yet
        # captured the checkbox values.
        V4_OPT = set(V4_EXTRA) if schema_in_use >= 4 else set()
        OPTIONAL_BLANK = V3_OPT | V4_OPT
        for col, v in d.items():
            if v.strip() == "":
                if col in OPTIONAL_BLANK:
                    continue
                E(col, "blank cell; use NR (not recorded), NA or None as the dictionary says")
            elif v != v.strip():
                E(col, f"leading/trailing space in '{v}'")
        if d["case_code"] in seen:
            E("case_code", f"duplicate of row {seen[d['case_code']]}")
        seen[d["case_code"]] = n
        for col, allowed in ENUM.items():
            # Legacy v2 (67 cols) and v3 (76 cols) rows will not carry v4-only
            # columns such as manner_of_death. Skip silently — the header
            # detection above already emitted the one-time schema warning.
            v = d.get(col)
            if v is None:
                continue
            if v and v not in allowed:
                close = [x for x in allowed if x.lower() == v.lower().replace(" ", "")]
                hint = f" (did you mean '{close[0]}'?)" if close else ""
                E(col, f"'{v}' is not an allowed code{hint}. Allowed: {', '.join(sorted(allowed))}")
        for col, allowed in MULTI.items():
            if d.get(col) is None:  # legacy row: column not present
                continue
            if not d[col]:
                continue
            if " " in d[col] or "," in d[col]:
                E(col, f"multi-select values must be separated by ';' with no spaces: '{d[col]}'")
            for item in d[col].replace(",", ";").split(";"):
                item = item.strip()
                if item and item not in allowed:
                    E(col, f"'{item}' is not an allowed value")
        for col, lo, hi, na in NUMERIC:
            v = d[col]
            if v in ("NR", "") or (na and v == "NA"):
                continue
            try:
                x = float(v)
            except ValueError:
                E(col, f"'{v}' is not a number (no units in the cell)"); continue
            if not lo <= x <= hi:
                E(col, f"{v} outside plausible range {lo}-{hi}")
        # dates
        adm, dth = d["adm_datetime"], d["death_datetime"]
        ta, td = parse_dt(adm) if adm != "NR" else None, parse_dt(dth) if dth != "NR" else None
        if adm not in ("NR",) and ta is None:
            E("adm_datetime", f"'{adm}' is not YYYY-MM-DD HH:MM")
        if dth not in ("NR",) and td is None:
            E("death_datetime", f"'{dth}' is not YYYY-MM-DD HH:MM")
        if ta and td:
            h = (td - ta).total_seconds() / 3600
            if h < 0:
                E("death_datetime", "death is before admission")
            cats = set(d["category_codes"].split(";"))
            if h < 24 and "ED-24" not in cats:
                W("category_codes", f"died {h:.1f} h after admission but ED-24 not tagged")
            if 24 <= h < 48 and "D-48" not in cats:
                W("category_codes", f"died {h:.1f} h after admission but D-48 not tagged")
            if h >= 48 and "LATE" not in cats:
                W("category_codes", f"died {h:.1f} h after admission but LATE not tagged")
            for col in ("to_senior_review_h", "to_consultant_h"):
                try:
                    if float(d[col]) > h + 0.5:
                        E(col, f"{d[col]} h is after death ({h:.1f} h); use NR if no review before death")
                except ValueError:
                    pass
        # ICD. Classic drafting typo is digit `1` for letter `I` on circulatory codes
        # ("150.1" for "I50.1"). Flag digit-leading codes with a targeted hint so the
        # mistake is caught before Table 5 misclassifies the chapter.
        for col in ("cod_immediate_icd", "cod_underlying_icd", "drug_resistance_icd"):
            v = d.get(col, "")
            if v in ("NR", "NA", "None", ""):
                continue
            if not ICD.match(v):
                hint = ""
                if ICD_DIGIT_TYPO.match(v):
                    # `150.1` was typed as digits where the first `1` should be the
                    # letter `I`; suggest `I50.1` by swapping that leading `1` for `I`.
                    suggest = ("I" + v[1:]) if v[:1] == "1" else ("I" + v)
                    hint = f" (did you mean '{suggest}'? Circulatory codes use letter I, not digit 1)"
                E(col, f"'{v}' is not an ICD-10 code like J18.9{hint}")
        if d["cod_underlying_icd"] == "NR":
            E("cod_underlying_icd", "required; drives cause-of-death statistics")
        if SUSPECT_UNDERLYING.match(d["cod_underlying_icd"]):
            W("cod_underlying_icd", f"{d['cod_underlying_icd']} is a symptom/mode-of-dying code; an underlying cause is usually a disease or injury")
        # MCCD free-text checks on the reviewer-corrected chain (adapted from
        # CauseChainLens, MIT; NCHS HB2023). For each hit we collect the error
        # code (which matches an entry in mccd_error_types) and the message.
        # We report every finding as a warning so the committee sees it, except
        # for the classical "mode of dying as underlying cause" which stays an
        # error (it is the single most common MCCD failure in Indian audits).
        # Score MCCD quality on CERTIFIED text (per-line on v3+, else v2
        # cod_immediate/cod_underlying as a fallback). This is what reaches the
        # institution's MCCD-accuracy run chart; the reviewer's corrected chain
        # is not what the attending doctor wrote and so cannot be used to
        # measure certification quality.
        mccd_hits = []
        if schema_in_use >= 3:
            order = ["a", "b", "c", "d"]
            certified_used = [k for k in order if _f(d.get(f"cod_line_{k}", ""))]
            if certified_used:
                immediate_cert = d.get(f"cod_line_{certified_used[0]}", "").strip()
                underlying_cert = d.get(f"cod_line_{certified_used[-1]}", "").strip()
            else:
                immediate_cert = d["cod_immediate"]
                underlying_cert = d["cod_underlying"]
        else:
            immediate_cert = d["cod_immediate"]
            underlying_cert = d["cod_underlying"]
        mccd_hits += check_mccd_text("I(a) immediate (as certified)", immediate_cert, is_underlying=False)
        mccd_hits += check_mccd_text("underlying cause (as certified)", underlying_cert, is_underlying=True)
        # Structure checks fire only on v3 rows with per-line data.
        lowest_line_text = ""
        if schema_in_use >= 3:
            lines = {k: d.get(f"cod_line_{k}", "") for k in ("a", "b", "c", "d")}
            ivs = {k: d.get(f"interval_{k}", "") for k in ("a", "b", "c", "d")}
            if any(v and v.strip() and v.strip().upper() not in ("NA", "NR", "NONE") for v in lines.values()):
                mccd_hits += check_mccd_structure(lines, ivs, d.get("cod_part_ii", ""))
                used = [k for k in ("a", "b", "c", "d")
                        if lines[k] and lines[k].strip() and lines[k].strip().upper() not in ("NA", "NR", "NONE")]
                if used:
                    lowest_line_text = lines[used[-1]]
        # v4 manner + items checks. all_text is every MCCD free-text field joined.
        if schema_in_use >= 4:
            all_text = " ".join([
                d.get("cod_immediate", ""), d.get("cod_underlying", ""),
                d.get("cod_line_a", ""), d.get("cod_line_b", ""),
                d.get("cod_line_c", ""), d.get("cod_line_d", ""),
                d.get("cod_part_ii", ""),
            ])
            # US NCHS Item 31-44 checks. Gated by --jurisdiction so Indian
            # MCCD statistics are not polluted with US-only compliance warnings
            # (medical examiner referral, tobacco, injury-item fields,
            # transport role, autopsy-findings-used). See argparse for details.
            if a.jurisdiction in ("us", "all"):
                mccd_hits += check_mccd_manner(d, all_text, lowest_line_text)
                mccd_hits += check_mccd_items(d, all_text)
            else:  # india
                # Even on 'india', keep the universal subset that Indian MCCD
                # Form 4 does expect: a natural-manner death must not carry
                # external-cause wording (ExternalNatural / ExternalCueHint),
                # and a female death of reproductive age should carry a
                # pregnancy-status finding.
                india_codes = {
                    "MannerMissing", "ExternalNatural", "ExternalCueHint",
                    "PregnancyMissing", "PregnancyMale", "PregnancyAgeVerify",
                    "PregnancyCause",
                }
                _manner_hits = check_mccd_manner(d, all_text, lowest_line_text)
                _item_hits = check_mccd_items(d, all_text)
                mccd_hits += [
                    (c, m) for c, m in (_manner_hits + _item_hits)
                    if c in india_codes
                ]
        for code, msg in mccd_hits:
            if code == "ModeOfDying":
                E("cod_immediate" if "I(a)" in msg else "cod_underlying", msg)
            elif code == "ExternalCueHint":
                # Convert to a warning only when cod_external_icd is NA; if it is
                # already populated with a V/W/X/Y code the hint is redundant.
                if d["cod_external_icd"] in ("NA", "NR", "None", ""):
                    W("cod_underlying", msg)
            else:
                W("cod_underlying" if "underlying" in msg else "cod_immediate", msg)
        # Cross-check mccd_error_types against what the text actually shows: if a
        # code fires in text but is not listed, warn. This is how the monthly
        # tally stays honest about the mix of MCCD failures.
        listed = set(d["mccd_error_types"].split(";")) - {"None", ""}
        found = {c for c, _ in mccd_hits if c != "ExternalCueHint"}
        missing = found - listed
        if missing:
            W("mccd_error_types", f"text checks found {sorted(missing)} but only {sorted(listed) or 'none'} listed — update the error-type list")
        if d["cod_contributory_icd"] not in ("None", ""):
            for c in d["cod_contributory_icd"].split(";"):
                if not ICD.match(c):
                    E("cod_contributory_icd", f"'{c}' is not an ICD-10 code")
        ext = d["cod_external_icd"]
        under = d["cod_underlying_icd"]
        no_ext = ("NA", "", "NR", "None")
        if under[:1] in ("S", "T"):
            if ext in no_ext:
                E("cod_external_icd", "injury/poisoning underlying cause needs an external cause code (V01-Y98)")
        if ext in ("NR", "None"):
            W("cod_external_icd", f"use NA (not {ext}) when there is no injury or poisoning")
        if ext not in no_ext:
            if not ICD.match(ext) or ext[:1] not in "VWXY":
                E("cod_external_icd", f"'{ext}' must be V01-Y98 or NA")
            if d["mlc_indicated"] == "N":
                W("mlc_indicated", f"external cause {ext} recorded but MLC indicated = N; confirm and report as a medicolegal gap")
            if d["mlc_indicated"] == "Y" and d["mlc_registered"] == "N":
                W("mlc_registered", "MLC indicated but not registered: track as a measurable medicolegal gap in the monthly summary")
        # MCCD consistency
        types = set(d["mccd_error_types"].split(";")) - {"None"}
        try:
            maj, mnr = int(d["mccd_major_errors"]), int(d["mccd_minor_errors"])
            if maj != len(types & MAJOR_TYPES):
                E("mccd_major_errors", f"{maj} major errors but {len(types & MAJOR_TYPES)} major types listed")
            if mnr != len(types & MINOR_TYPES):
                E("mccd_minor_errors", f"{mnr} minor errors but {len(types & MINOR_TYPES)} minor types listed")
        except ValueError:
            pass
        if "None" in d["mccd_error_types"].split(";") and len(d["mccd_error_types"].split(";")) > 1:
            E("mccd_error_types", "'None' combined with error types")
        # grading consistency
        try:
            hog = int(d["hogan"])
            sjr = int(d["sjr_overall"]) if d["sjr_overall"] != "NR" else None
            if (hog >= 4 or (sjr is not None and sjr <= 2)) and d["tier"] != "3":
                E("tier", f"Hogan {hog} / SJR {sjr} requires Tier 3")
            if d["ncepod"] == "A" and (hog >= 4 or (sjr is not None and sjr <= 2)):
                E("ncepod", "NCEPOD A (good practice) contradicts an avoidable or poor-care grade")
            if hog >= 4 and d["main_delay"] == "None":
                W("main_delay", f"avoidable death (Hogan {hog}) with no main delay recorded")
            if hog >= 4 and d["contrib_factors"] == "None":
                E("contrib_factors", f"avoidable death (Hogan {hog}) needs contributory factors")
            if d["tier"] == "1" and d["expected_death"] == "Unexpected":
                W("tier", "unexpected death screened as Tier 1; framework sends all UNEXP to Tier 2")
        except ValueError:
            pass
        if d["contrib_factors"] != "None":
            for item in d["contrib_factors"].split(";"):
                parts = item.split(":")
                if len(parts) != 2 or parts[0] not in CONTRIB_LEVELS or parts[1] not in ("major", "minor"):
                    E("contrib_factors", f"'{item}' must be Level:major or Level:minor with Level in {sorted(CONTRIB_LEVELS)}")
        cats = set(d["category_codes"].split(";"))
        if d["psy_dimension"] == "Y" and "PSY" not in cats:
            W("category_codes", "psy_dimension = Y but PSY not tagged")
        if d["place_of_death"] in ("ICU", "HDU") and "ICU" not in cats:
            W("category_codes", "died in ICU/HDU but ICU not tagged")
        if d["mlc_indicated"] == "Y" and "MLC" not in cats:
            W("category_codes", "MLC indicated but MLC not tagged in category_codes")
        if d["icu_admitted"] == "Y" and d["icu_needed"] == "N":
            E("icu_needed", "ICU admitted but ICU needed = N")
        if d["icu_refused_bed"] == "Y" and d["icu_needed"] != "Y":
            E("icu_refused_bed", "bed refused but ICU need not recorded as Y")
        if d["sex"] == "M" and "MAT" in cats:
            E("category_codes", "MAT tagged for a male patient")
        try:
            if d["sex"] == "F" and 15 <= float(d["age_years"]) <= 49 and "MAT" not in cats:
                W("category_codes", "woman 15-49: confirm pregnancy status and MAT exclusion")
            if float(d["age_years"]) < 18 and not ({"CH", "NEO"} & cats):
                W("category_codes", "under 18 but CH/NEO not tagged")
        except ValueError:
            pass
        if re.search(r"\b\d{4,}/\d{2}\b|\b\d{12}\b|\b[6-9]\d{9}\b", ",".join(r)):
            E("identifiers", "a value looks like an IP number, Aadhaar or phone number; remove identifiers")

    report(errors, warnings, len(rows) - 1, a.report)
    sys.exit(1 if errors else 0)


def report(errors, warnings, n, path):
    lines = [f"# Dataset validation report", "", f"Rows checked: **{n}** · Errors: **{len(errors)}** · Warnings: **{len(warnings)}**", ""]
    if not errors:
        lines.append("No errors: the dataset can go to `analyze_deaths.py`." if not warnings else
                     "No errors. Review the warnings, then run `analyze_deaths.py`.")
    for title, items in (("Errors (must fix)", errors), ("Warnings (check)", warnings)):
        if items:
            lines += ["", f"## {title}", "", "| Case | Column | Problem |", "| --- | --- | --- |"]
            lines += [f"| {c} | {col} | {m} |" for c, col, m in items]
    text = "\n".join(lines) + "\n"
    print(text)
    if path:
        open(path, "w", encoding="utf-8").write(text)


if __name__ == "__main__":
    main()
