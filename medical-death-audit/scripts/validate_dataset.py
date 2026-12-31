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
import re
import sys
from datetime import datetime

SCHEMA_VERSION = 2
# Schema v2 (Dec 2026) splits three columns that drifted across case audits:
#   referral_delay_h -> onset_to_arrival_h + referral_to_arrival_h  (symptom onset vs
#       PHC referral-slip to arrival; mixing them made Table 2 incomparable);
#   mlc              -> mlc_indicated + mlc_registered  (so missed MLCs are visible
#       in monthly stats instead of hidden behind a single Y/N);
#   ventilated       -> niv_used + invasive_ventilation  (so terminal CPR intubation
#       isn't counted as the patient being "on a ventilator").
# One new column, drug_resistance_icd, carries U-chapter resistance codes alongside
# the main ICD-10 chain. Writers must use schema v2 going forward.
COLUMNS = [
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
}
MULTI = {
    "comorbidities": {"DM", "HTN", "CAD", "CKD", "CLD", "COPD", "Asthma", "TB", "HIV", "Malignancy",
                      "Stroke", "MentalIllness", "SubstanceUse", "Pregnancy", "Other", "None", "NR"},
    "mccd_error_types": {"ModeOfDying", "WrongSequence", "IllDefined", "MultiplePerLine",
                         "MannerConflict", "Abbreviation", "NoInterval", "Illegible",
                         "MaternalOmitted", "None"},
    "category_codes": {"BD", "ED-24", "D-48", "LATE", "ICU", "POST-OP", "ANAES", "MAT", "NEO", "CH",
                       "MLC", "UNEXP", "EOL", "LAMA", "PSY", "HAI", "TRF"},
    "domain_fail": set("ABCDEFGHIJKLMNOPQ") | {"None"},
}
MAJOR_TYPES = {"ModeOfDying", "WrongSequence", "IllDefined", "MultiplePerLine", "MannerConflict"}
MINOR_TYPES = {"Abbreviation", "NoInterval", "Illegible", "MaternalOmitted"}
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
    ("mccd_major_errors", 0, 5, False), ("mccd_minor_errors", 0, 4, False),
    ("sjr_overall", 1, 5, False), ("hogan", 1, 6, False),
]
# Strict ICD-10 shape: a letter and two digits, optional dot + 1-2 alphanumerics.
# The `1` vs `I` confusion ("150.1" for "I50.1") shows up as a leading digit,
# which the regex rejects outright; we add a targeted hint in the error text.
ICD = re.compile(r"^[A-Z][0-9]{2}(\.[0-9A-Z]{1,2})?$")
ICD_DIGIT_TYPO = re.compile(r"^[0-9]{2,3}(\.[0-9A-Z]{1,2})?$")
SUSPECT_UNDERLYING = re.compile(r"^(R|I46|I49\.9|J96|R09|R57|R99)", re.I)
MODE_WORDS = re.compile(r"cardio\s*-?\s*respiratory arrest|cardiac arrest|respiratory failure|cardio pulmonary arrest", re.I)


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
    a = ap.parse_args()

    errors, warnings = [], []
    with open(a.csv, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.reader(f))
    if not rows:
        print("Empty file"); sys.exit(1)
    hdr = rows[0]
    if hdr != COLUMNS:
        missing = [c for c in COLUMNS if c not in hdr]
        extra = [c for c in hdr if c not in COLUMNS]
        errors.append(("header", "-", f"Header does not match the data dictionary. Missing: {missing or 'none'}; "
                       f"unexpected: {extra or 'none'}; order differs: {hdr != COLUMNS and not missing and not extra}"))
        if missing:
            report(errors, warnings, len(rows) - 1, a.report); sys.exit(1)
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

        for col, v in d.items():
            if v.strip() == "":
                E(col, "blank cell; use NR (not recorded), NA or None as the dictionary says")
            elif v != v.strip():
                E(col, f"leading/trailing space in '{v}'")
        if d["case_code"] in seen:
            E("case_code", f"duplicate of row {seen[d['case_code']]}")
        seen[d["case_code"]] = n
        for col, allowed in ENUM.items():
            if d[col] and d[col] not in allowed:
                close = [x for x in allowed if x.lower() == d[col].lower().replace(" ", "")]
                hint = f" (did you mean '{close[0]}'?)" if close else ""
                E(col, f"'{d[col]}' is not an allowed code{hint}. Allowed: {', '.join(sorted(allowed))}")
        for col, allowed in MULTI.items():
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
                if ICD_DIGIT_TYPO.match(v) and v[:1] == "1":
                    # Classic drafting typo: `150.1` where the first `1` should be
                    # letter `I` (circulatory chapter). Swap that one digit for
                    # the letter. For other leading digits (`2`, `3`...) the fix is
                    # ambiguous (`250.1` is not `I250.1`), so no hint is emitted.
                    hint = f" (did you mean 'I{v[1:]}'? Circulatory codes use letter I, not digit 1)"
                E(col, f"'{v}' is not an ICD-10 code like J18.9{hint}")
        if d["cod_underlying_icd"] == "NR":
            E("cod_underlying_icd", "required; drives cause-of-death statistics")
        if SUSPECT_UNDERLYING.match(d["cod_underlying_icd"]):
            W("cod_underlying_icd", f"{d['cod_underlying_icd']} is a symptom/mode-of-dying code; an underlying cause is usually a disease or injury")
        if MODE_WORDS.search(d["cod_underlying"]) or MODE_WORDS.search(d["cod_immediate"]):
            E("cod_immediate", "mode of dying entered as a cause; the dataset must use the reviewer-corrected chain")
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
        elif ext in ("NR", "None"):
            # Only nag about the NA/NR/None distinction when the row is NOT an injury/
            # poisoning case; an injury row already errored on the previous check, and
            # advising "use NA when there is no injury" would contradict it.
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
