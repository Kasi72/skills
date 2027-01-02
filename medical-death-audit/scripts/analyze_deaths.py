#!/usr/bin/env python3
"""Statistical analysis of a death audit dataset (one row per death).

Usage:
    python analyze_deaths.py deaths_dataset.csv --out stats_output [--holidays tn_holidays.txt]
        [--discharges 2400] [--admissions 2500] [--title "December 2026"]

Inputs follow references/data-dictionary.md. Produces in --out:
    statistical_report.md   all tables (markdown) with figure links and notes
    tables/*.csv            each table as CSV
    figures/*.png           figures 1-12
Requires pandas, numpy, matplotlib. scipy is optional (tests are skipped without it).
"""
import argparse
import math
import os
import sys

import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

try:
    from scipy import stats as sps
except Exception:  # scipy optional
    sps = None

ACCENT = "#1f6fb2"
GREY = "#9aa0a6"
DARK = "#3c4043"
LIGHT = "#d5d8dc"
MULTI = ["#1f6fb2", "#e8710a", "#188038", "#a142f4", "#d93025", "#12b5cb", "#f9ab00", "#5f6368"]
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "figure.dpi": 150, "savefig.bbox": "tight"})

AGE_BINS = [-0.01, 0.999, 17.999, 29.999, 44.999, 59.999, 74.999, 200]
AGE_LABELS = ["<1", "1-17", "18-29", "30-44", "45-59", "60-74", ">=75"]
INTERVAL_BINS = [-0.01, 6, 24, 48, 168, 1e9]
INTERVAL_LABELS = ["<6 h", "6-24 h", "24-48 h", "2-7 d", ">7 d"]
DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
SHIFTS = ["Morning 08-14", "Evening 14-20", "Night 20-08"]
STANDARDS = {"door_to_doctor_min": (10, "min"), "to_senior_review_h": (4, "h"),
             "to_consultant_h": (24, "h"), "to_antibiotic_h": (1, "h")}
# Short, readable names for the A-Q care domains used in Figure 10 / Table 10 so
# the y-axis no longer reads as bare letters that mean nothing to a committee.
DOMAIN_LABELS = {
    "A": "A: Pre-hospital/referral", "B": "B: Triage/emergency",
    "C": "C: Assessment/diagnosis", "D": "D: Investigations",
    "E": "E: Treatment", "F": "F: Monitoring/escalation",
    "G": "G: Critical care", "H": "H: Surgery/anaesthesia",
    "I": "I: Medication safety", "J": "J: Transfusion",
    "K": "K: Infection prevention", "L": "L: Nursing care",
    "M": "M: Communication/consent", "N": "N: End-of-life",
    "O": "O: System/resources", "P": "P: Documentation",
    "Q": "Q: Death declaration",
}
# Columns that are only applicable to a subset of cases. The completeness table
# counts missingness over the APPLICABLE denominator (excluding NA), so a 100%
# natural-death month no longer shows cod_external_icd as a documentation gap.
OPTIONAL_COLUMNS = {"to_antibiotic_h", "icu_wait_h", "cod_external_icd", "cod_contributory_icd"}


# ---------------------------------------------------------------- helpers
def wilson(k, n, z=1.96):
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h) * 100, min(1.0, c + h) * 100


def npct(k, n, ci=False):
    if n == 0:
        return "0/0"
    s = f"{k}/{n} ({100 * k / n:.0f}%)"
    # Wilson CI on n<5 is so wide (e.g. [0-79] on 1/1) it reads as statistical
    # noise, not a finding. Hide the CI for small denominators; keep the count.
    if ci and n >= 5:
        lo, hi = wilson(k, n)
        s += f" [{lo:.0f}-{hi:.0f}]"
    return s


def cont_summary(s):
    s = pd.to_numeric(s, errors="coerce").dropna()
    n = len(s)
    if n == 0:
        return "no data", 0
    # Reporting IQR/range on a single observation misleads committees ("median 31.4
    # (IQR 31.4-31.4)"). Fall back to the raw value for n<=2 and widen guards for n<5.
    if n == 1:
        return f"single case, value {s.iloc[0]:.1f}", n
    if n == 2:
        return f"n=2, values {s.iloc[0]:.1f} and {s.iloc[1]:.1f}", n
    normal = False
    if sps is not None and n >= 8 and s.nunique() > 2:
        try:
            normal = sps.shapiro(s).pvalue > 0.05
        except Exception:
            normal = False
    med, q1, q3 = s.median(), s.quantile(0.25), s.quantile(0.75)
    txt = f"median {med:.1f} (IQR {q1:.1f}-{q3:.1f}); range {s.min():.1f}-{s.max():.1f}"
    if n < 5:
        txt = f"small n={n}; " + txt
    if normal:
        txt = f"mean {s.mean():.1f} ± {s.std():.1f}; " + txt
    return txt, n


def md_table(df):
    cols = [str(c) for c in df.columns]
    out = ["| " + " | ".join(cols) + " |", "| " + " | ".join(["---"] * len(cols)) + " |"]
    for _, r in df.iterrows():
        out.append("| " + " | ".join("" if pd.isna(v) else str(v) for v in r.values) + " |")
    return "\n".join(out)


def split_multi(series):
    vals = []
    for v in series.dropna():
        for x in str(v).split(";"):
            x = x.strip()
            if x and x not in ("None", "NR", "NA"):
                vals.append(x)
    return pd.Series(vals, dtype=object)


def icd_chapter(code):
    if not isinstance(code, str) or len(code) < 2 or code in ("NR", "NA"):
        return "Not coded"
    c = code.strip().upper()
    L = c[0]
    try:
        num = int("".join(ch for ch in c[1:3] if ch.isdigit()) or 0)
    except ValueError:
        num = 0
    if L in "AB":
        return "I Infectious & parasitic (A00-B99)"
    if L == "C" or (L == "D" and num <= 48):
        return "II Neoplasms (C00-D48)"
    if L == "D":
        return "III Blood & immune (D50-D89)"
    if L == "E":
        return "IV Endocrine & metabolic (E00-E90)"
    if L == "F":
        return "V Mental & behavioural (F00-F99)"
    if L == "G":
        return "VI Nervous system (G00-G99)"
    if L == "H":
        return "VII-VIII Eye & ear (H00-H95)"
    if L == "I":
        return "IX Circulatory (I00-I99)"
    if L == "J":
        return "X Respiratory (J00-J99)"
    if L == "K":
        return "XI Digestive (K00-K93)"
    if L == "L":
        return "XII Skin (L00-L99)"
    if L == "M":
        return "XIII Musculoskeletal (M00-M99)"
    if L == "N":
        return "XIV Genitourinary (N00-N99)"
    if L == "O":
        return "XV Pregnancy & childbirth (O00-O99)"
    if L == "P":
        return "XVI Perinatal (P00-P96)"
    if L == "Q":
        return "XVII Congenital (Q00-Q99)"
    if L == "R":
        return "XVIII Ill-defined (R00-R99)"
    if L in "ST":
        return "XIX Injury & poisoning (S00-T98)"
    if L in "VWXY":
        return "XX External causes (V01-Y98)"
    if L == "U":
        return "XXII Special purposes (U00-U99)"
    return "Other"


def external_intent(code):
    if not isinstance(code, str) or code.strip().upper() in ("", "NA", "NR", "NONE"):
        return None
    c = code.strip().upper()
    L = c[0]
    try:
        num = int("".join(ch for ch in c[1:3] if ch.isdigit()) or 0)
    except ValueError:
        num = 0
    if L == "X" and 60 <= num <= 84:
        return "Intentional self-harm (X60-X84)"
    if (L == "X" and num >= 85) or (L == "Y" and num <= 9):
        return "Assault (X85-Y09)"
    if L in "VW" or (L == "X" and num <= 59):
        return "Accident (V01-X59)"
    if L == "Y" and 10 <= num <= 34:
        return "Undetermined intent (Y10-Y34)"
    if L == "Y" and 40 <= num <= 84:
        return "Complication of medical care (Y40-Y84)"
    return "Other external cause"


def shift_of(h):
    if pd.isna(h):
        return np.nan
    h = int(h)
    if 8 <= h < 14:
        return SHIFTS[0]
    if 14 <= h < 20:
        return SHIFTS[1]
    return SHIFTS[2]


def day_type(ts, holidays):
    if pd.isna(ts):
        return np.nan
    if ts.date() in holidays:
        return "Holiday"
    return {5: "Saturday", 6: "Sunday"}.get(ts.weekday(), "Weekday")


def yes(series):
    return series.astype(str).str.upper().eq("Y")


def known(series):
    return series.notna() & ~series.astype(str).isin(["NR", "NA", "nan"])


# ---------------------------------------------------------------- load + derive
def load(path, holidays):
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    df = df.replace({"": np.nan})
    num_cols = ["age_years", "onset_to_arrival_h", "referral_to_arrival_h",
                "charlson_index", "sbp", "hr", "rr", "spo2", "gcs",
                "news2_arrival", "door_to_doctor_min", "to_senior_review_h", "to_consultant_h",
                "to_antibiotic_h", "icu_wait_h", "tests_not_done", "mccd_major_errors",
                "mccd_minor_errors", "tier", "sjr_overall", "hogan"]
    for c in num_cols:
        if c in df:
            df[c + "_num"] = pd.to_numeric(df[c], errors="coerce")
    df["adm_ts"] = pd.to_datetime(df.get("adm_datetime"), errors="coerce", format="%Y-%m-%d %H:%M")
    df["death_ts"] = pd.to_datetime(df.get("death_datetime"), errors="coerce", format="%Y-%m-%d %H:%M")
    df["age_group"] = pd.cut(df["age_years_num"], AGE_BINS, labels=AGE_LABELS)
    df["adm_hour"] = df["adm_ts"].dt.hour
    df["death_hour"] = df["death_ts"].dt.hour
    df["adm_shift"] = df["adm_hour"].map(shift_of)
    df["death_shift"] = df["death_hour"].map(shift_of)
    df["adm_daytype"] = df["adm_ts"].map(lambda t: day_type(t, holidays))
    df["death_daytype"] = df["death_ts"].map(lambda t: day_type(t, holidays))
    df["death_weekday"] = df["death_ts"].dt.weekday
    df["interval_h"] = (df["death_ts"] - df["adm_ts"]).dt.total_seconds() / 3600
    df.loc[df["interval_h"] < 0, "interval_h"] = np.nan
    df["interval_group"] = pd.cut(df["interval_h"], INTERVAL_BINS, labels=INTERVAL_LABELS)
    df["icd_chapter"] = df.get("cod_underlying_icd", pd.Series(dtype=str)).map(icd_chapter)
    df["avoidable"] = df["hogan_num"].between(4, 6).astype(object)
    df.loc[df["hogan_num"].isna(), "avoidable"] = np.nan
    sub = df["sjr_overall_num"].between(1, 2) | df.get("ncepod", pd.Series(dtype=str)).isin(list("BCDE"))
    df["suboptimal"] = sub
    df["avoidability"] = df["hogan_num"].map(lambda h: np.nan if pd.isna(h) else ("Not avoidable" if h <= 2 else ("Possibly avoidable" if h == 3 else "Avoidable")))
    df["early"] = (df["interval_h"] < 24).astype(object)
    df.loc[df["interval_h"].isna(), "early"] = np.nan
    df["death_month"] = df["death_ts"].dt.to_period("M").astype(str)
    return df


# ---------------------------------------------------------------- tables
def cat_rows(df, col, label, order=None, ci=False):
    rows = []
    s = df[col]
    n = len(s)
    counts = s.astype(object).where(known(s), "Not recorded").value_counts()
    keys = list(order) if order is not None else list(counts.index)
    if order is not None and "Not recorded" in counts.index and "Not recorded" not in keys:
        keys.append("Not recorded")
    first = True
    for k in keys:
        c = int(counts.get(k, 0))
        if c == 0 and order is None:
            continue
        rows.append([label if first else "", k, npct(c, n, ci)])
        first = False
    return rows


def multi_rows(df, col, label):
    n = len(df)
    vals = split_multi(df[col]) if col in df else pd.Series(dtype=object)
    rows, first = [], True
    for k, c in vals.value_counts().items():
        rows.append([label if first else "", k, npct(int(c), n)])
        first = False
    if first:
        rows.append([label, "None recorded", f"0/{n}"])
    return rows


def cont_row(df, col, label):
    txt, k = cont_summary(df[col])
    return [label, f"n={k}", txt]


def build_tables(df):
    n = len(df)
    T = {}
    C = ["Characteristic", "Category", "n/N (%)"]

    rows = cat_rows(df, "age_group", "Age group (years)", AGE_LABELS)
    rows.append(cont_row(df, "age_years_num", "Age (years)"))
    for col, lab in [("sex", "Sex"), ("residence", "Residence"), ("occupation", "Occupation"),
                     ("education", "Education"), ("marital_status", "Marital status"),
                     ("insurance", "Insurance")]:
        if col in df:
            rows += cat_rows(df, col, lab)
    if "district" in df:
        rows += cat_rows(df, "district", "District")
    T["Table 1. Sociodemographic profile of deaths (n = %d)" % n] = pd.DataFrame(rows, columns=C)

    rows = []
    for col, lab in [("arrival_mode", "Arrival mode"), ("referral_source", "Referral source"),
                     ("triage_category", "Triage category"),
                     ("mlc_indicated", "MLC indicated"), ("mlc_registered", "MLC registered (of indicated)"),
                     ("department", "Department"), ("first_location", "First location")]:
        if col in df:
            rows += cat_rows(df, col, lab)
    rows += cat_rows(df, "adm_shift", "Admission shift", SHIFTS)
    rows += cat_rows(df, "adm_daytype", "Admission day type", ["Weekday", "Saturday", "Sunday", "Holiday"])
    rows.append(cont_row(df, "onset_to_arrival_h_num", "Onset-to-arrival (h)"))
    rows.append(cont_row(df, "referral_to_arrival_h_num", "Referral-to-arrival (h, non-self)"))
    T["Table 2. Admission and referral characteristics (n = %d)" % n] = pd.DataFrame(rows, columns=C)

    rows = multi_rows(df, "comorbidities", "Comorbidities")
    cnt = df["comorbidities"].map(lambda v: 0 if not isinstance(v, str) or v in ("None", "NR")
                                  else len([x for x in v.split(";") if x])) if "comorbidities" in df else None
    if cnt is not None:
        b = cnt.map(lambda x: "0" if x == 0 else ("1" if x == 1 else ("2" if x == 2 else ">=3")))
        tmp = pd.DataFrame({"cc": b})
        rows += cat_rows(tmp, "cc", "Comorbidity count", ["0", "1", "2", ">=3"])
    for col, lab in [("charlson_index_num", "Charlson index"), ("sbp_num", "Systolic BP (mmHg)"),
                     ("hr_num", "Heart rate (/min)"), ("rr_num", "Respiratory rate (/min)"),
                     ("spo2_num", "SpO2 (%)"), ("gcs_num", "GCS"), ("news2_arrival_num", "NEWS2 at arrival")]:
        if col in df:
            rows.append(cont_row(df, col, lab))
    if "sbp_num" in df:
        k = int((df["sbp_num"] < 90).sum()); m = int(df["sbp_num"].notna().sum())
        rows.append(["Hypotension at arrival", "SBP < 90", npct(k, m)])
    if "spo2_num" in df:
        k = int((df["spo2_num"] < 90).sum()); m = int(df["spo2_num"].notna().sum())
        rows.append(["Hypoxia at arrival", "SpO2 < 90%", npct(k, m)])
    if "news2_arrival_num" in df:
        k = int((df["news2_arrival_num"] >= 7).sum()); m = int(df["news2_arrival_num"].notna().sum())
        rows.append(["High-risk NEWS2", ">= 7", npct(k, m)])
    T["Table 3. Clinical profile at admission (n = %d)" % n] = pd.DataFrame(rows, columns=C)

    rows = cat_rows(df, "death_shift", "Death shift", SHIFTS)
    hb = pd.cut(df["death_hour"], [-1, 3, 7, 11, 15, 19, 23],
                labels=["00-04", "04-08", "08-12", "12-16", "16-20", "20-24"])
    rows += cat_rows(pd.DataFrame({"hb": hb}), "hb", "Death hour band", ["00-04", "04-08", "08-12", "12-16", "16-20", "20-24"])
    rows += cat_rows(df, "death_daytype", "Death day type", ["Weekday", "Saturday", "Sunday", "Holiday"])
    for col, lab in [("place_of_death", "Place of death"), ("cpr_attempted", "CPR attempted"),
                     ("dnar_documented", "DNAR documented")]:
        if col in df:
            rows += cat_rows(df, col, lab)
    rows += cat_rows(df, "interval_group", "Admission-to-death", INTERVAL_LABELS)
    rows.append(cont_row(df, "interval_h", "Admission-to-death (h)"))
    T["Table 4. Timing of death (n = %d)" % n] = pd.DataFrame(rows, columns=C)

    vc = df["icd_chapter"].value_counts()
    rows = [[k, npct(int(v), n, ci=True)] for k, v in vc.items()]
    T["Table 5. Underlying cause of death by ICD-10 chapter (n = %d) [95%% CI]" % n] = pd.DataFrame(rows, columns=["ICD-10 chapter", "n/N (%) [95% CI]"])
    if "cod_underlying" in df:
        vc = df["cod_underlying"].fillna("Not recorded").str.strip().value_counts().head(15)
        rows = [[k, int(v), f"{100 * v / n:.0f}%"] for k, v in vc.items()]
        T["Table 5b. Leading underlying causes (n = %d)" % n] = pd.DataFrame(rows, columns=["Underlying cause", "n", "%"])

    if "cod_external_icd" in df:
        # The denominator for an intent breakdown is injury+poisoning deaths only
        # (ICD-10 chapter XIX / underlying S00-T98), NOT all audited deaths. Earlier
        # builds divided by n which inflated "No external cause" to ~92% of a 25-case
        # month and made intent percentages impossible to compare across months.
        inj_mask = df.get("cod_underlying_icd", pd.Series(dtype=str)).fillna("").str.match(r"^[ST]")
        n_inj = int(inj_mask.sum())
        ext = df.loc[inj_mask, "cod_external_icd"].map(external_intent).dropna()
        if n_inj:
            vc = ext.value_counts()
            rows = [[k, npct(int(v), n_inj, ci=True)] for k, v in vc.items()]
            if n_inj - len(ext) > 0:
                rows.append(["Injury/poisoning death with no external cause coded",
                             npct(n_inj - len(ext), n_inj)])
            T["Table 5c. Intent of injury and poisoning deaths (injury n = %d, of %d total) [95%% CI]" % (n_inj, n)] = pd.DataFrame(rows, columns=["External cause / intent", "n/N (%) [95% CI]"])

    ct = pd.crosstab(df["icd_chapter"], df["age_group"].astype(object).fillna("NR"))
    if "sex" in df:
        ct = ct.join(pd.crosstab(df["icd_chapter"], df["sex"].fillna("NR")), rsuffix="_sex")
    ct["Total"] = df["icd_chapter"].value_counts()
    T["Table 6. Underlying cause chapter by age group and sex (counts)"] = ct.reset_index().rename(columns={"icd_chapter": "ICD-10 chapter"})

    if "cod_immediate" in df:
        vc = df["cod_immediate"].fillna("Not recorded").str.strip().value_counts()
        rows = [[k, npct(int(v), n)] for k, v in vc.items()]
        T["Table 7. Immediate cause of death (n = %d)" % n] = pd.DataFrame(rows, columns=["Immediate cause", "n/N (%)"])

    rows = []
    for col, (std, unit) in STANDARDS.items():
        cn = col + "_num"
        if cn in df:
            s = df[cn].dropna()
            txt, k = cont_summary(s)
            over = int((s > std).sum())
            rows.append([col.replace("_", " "), f"n={k}", txt, f"> {std} {unit}: {npct(over, k)}"])
    for col, lab in [("icu_needed", "ICU needed"), ("icu_admitted", "ICU admitted"),
                     ("icu_refused_bed", "ICU needed, no bed"),
                     ("niv_used", "NIV used (any duration)"),
                     ("invasive_ventilation", "Invasive ventilation (not terminal CPR)"),
                     ("escalation_missed", "Escalation missed")]:
        if col in df:
            m = int(known(df[col]).sum())
            rows.append([lab, f"n={m}", npct(int(yes(df[col]).sum()), m), ""])
    if "icu_wait_h_num" in df:
        txt, k = cont_summary(df["icu_wait_h_num"])
        rows.append(["ICU wait (h)", f"n={k}", txt, ""])
    if "tests_not_done_num" in df:
        k = int((df["tests_not_done_num"] > 0).sum()); m = int(df["tests_not_done_num"].notna().sum())
        rows.append(["Cases with tests not done/not seen", f"n={m}", npct(k, m), ""])
    T["Table 8. Care process intervals and gaps"] = pd.DataFrame(rows, columns=["Measure", "Valid n", "Summary", "Exceeding standard"])

    rows = []
    for col, lab, order in [("tier", "Tier", ["1", "2", "3"]), ("expected_death", "Expected death", ["Expected", "Unexpected"]),
                            ("sjr_overall", "SJR overall", ["1", "2", "3", "4", "5"]),
                            ("hogan", "Hogan preventability", ["1", "2", "3", "4", "5", "6"]),
                            ("ncepod", "NCEPOD grade", list("ABCDEF"))]:
        if col in df:
            rows += cat_rows(df, col, lab, order, ci=True)
    rows += cat_rows(df, "avoidability", "Avoidability (Indian classification)", ["Avoidable", "Possibly avoidable", "Not avoidable"], ci=True)
    if "main_delay" in df:
        rows += cat_rows(df, "main_delay", "Main delay (Three Delays)", ["1", "2", "3a", "3b", "None"])
    m = int(df["avoidable"].notna().sum())
    rows.append(["Avoidable death", "Hogan 4-6", npct(int((df["avoidable"] == True).sum()), m, ci=True)])  # noqa: E712
    rows.append(["Suboptimal care", "SJR 1-2 or NCEPOD B-E", npct(int(df["suboptimal"].sum()), n, ci=True)])
    if "psy_dimension" in df:
        rows += cat_rows(df, "psy_dimension", "Psychiatric dimension", ["Y", "N", "Unclear"])
    T["Table 9. Audit grading (n = %d) [95%% CI]" % n] = pd.DataFrame(rows, columns=C)

    rows = []
    if "contrib_factors" in df:
        vals = split_multi(df["contrib_factors"])
        lv = vals.str.split(":").str[0]
        sev = vals.str.split(":").str[1].fillna("unspecified")
        for level in ["Patient", "Prehospital", "Clinician", "Team", "Task", "Environment", "Organisation"]:
            mj = int(((lv == level) & (sev == "major")).sum())
            mn = int(((lv == level) & (sev == "minor")).sum())
            rows.append(["Contributory factor", level, npct(mj + mn, n), mj, mn])
    if "domain_fail" in df:
        dv = split_multi(df["domain_fail"]).value_counts()
        for d in list("ABCDEFGHIJKLMNOPQ"):
            if d in dv:
                rows.append(["Domain failure", DOMAIN_LABELS.get(d, d), npct(int(dv[d]), n), "", ""])
    T["Table 10. Contributory factors and domain failures (n = %d)" % n] = pd.DataFrame(rows, columns=["Type", "Item", "Cases n/N (%)", "Major", "Minor"])

    rows = []
    if "mccd_major_errors_num" in df:
        ok = int((df["mccd_major_errors_num"] == 0).sum()); m = int(df["mccd_major_errors_num"].notna().sum())
        rows.append(["MCCD with no major error", npct(ok, m, ci=True)])
        allok = int(((df["mccd_major_errors_num"] == 0) & (df.get("mccd_minor_errors_num", 0) == 0)).sum())
        rows.append(["MCCD fully correct", npct(allok, m, ci=True)])
    if "mccd_error_types" in df:
        for k, v in split_multi(df["mccd_error_types"]).value_counts().items():
            rows.append([f"Error: {k}", npct(int(v), n)])
    if "autopsy_done" in df:
        rows.append(["Autopsy done", npct(int(yes(df["autopsy_done"]).sum()), n)])
    T["Table 11. MCCD accuracy (n = %d)" % n] = pd.DataFrame(rows, columns=["Measure", "n/N (%)"])

    T["Table 12. Exploratory comparisons"] = comparisons(df)

    if "referral_source" in df and "place_of_death" in df:
        T["Table 13. Referral source by place of death (flow, counts)"] = pd.crosstab(
            df["referral_source"].fillna("NR"), df["place_of_death"].fillna("NR"), margins=True).reset_index()

    return T


def odds_ratio(a, b, c, d):
    if min(a, b, c, d) == 0:
        a, b, c, d = a + .5, b + .5, c + .5, d + .5
    orr = (a * d) / (b * c)
    se = math.sqrt(1 / a + 1 / b + 1 / c + 1 / d)
    return orr, math.exp(math.log(orr) - 1.96 * se), math.exp(math.log(orr) + 1.96 * se)


def comparisons(df):
    factors = {
        "Age >= 60": df["age_years_num"] >= 60,
        "Male": df.get("sex", pd.Series(dtype=str)).eq("M"),
        "Rural": df.get("residence", pd.Series(dtype=str)).eq("Rural"),
        "Referred (not self)": known(df.get("referral_source", pd.Series(dtype=str))) & ~df.get("referral_source", pd.Series(dtype=str)).eq("Self"),
        "Arrived by 108": df.get("arrival_mode", pd.Series(dtype=str)).eq("108"),
        "Triage red": df.get("triage_category", pd.Series(dtype=str)).eq("Red"),
        "Admitted at night": df["adm_shift"].eq(SHIFTS[2]),
        "Admitted weekend/holiday": df["adm_daytype"].isin(["Saturday", "Sunday", "Holiday"]),
        "Died at night": df["death_shift"].eq(SHIFTS[2]),
        "ICU needed, no bed": yes(df.get("icu_refused_bed", pd.Series(dtype=str))),
        "Escalation missed": yes(df.get("escalation_missed", pd.Series(dtype=str))),
    }
    rows = []
    for gname, g in [("Early death (<24 h) vs later", df["early"]), ("Avoidable (Hogan 4-6) vs not", df["avoidable"])]:
        mask = g.notna()
        gg = g[mask].astype(bool)
        n1, n0 = int(gg.sum()), int((~gg).sum())
        if n1 == 0 or n0 == 0:
            rows.append([gname, "insufficient cases in one group", "", "", "", ""])
            continue
        for fname, f in factors.items():
            f = f.reindex(df.index).fillna(False)[mask].astype(bool)
            a = int((f & gg).sum()); b = int((~f & gg).sum()); c = int((f & ~gg).sum()); d = int((~f & ~gg).sum())
            orr, lo, hi = odds_ratio(a, b, c, d)
            p = sps.fisher_exact([[a, b], [c, d]])[1] if sps is not None else float("nan")
            rows.append([gname, fname, npct(a, n1), npct(c, n0), f"{orr:.2f} ({lo:.2f}-{hi:.2f})", f"{p:.3f}" if p == p else "n/a"])
        for cname, lab in [("age_years_num", "Age (years)"), ("news2_arrival_num", "NEWS2"),
                           ("to_senior_review_h_num", "Hours to senior review"), ("charlson_index_num", "Charlson index")]:
            if cname not in df:
                continue
            x1 = df.loc[mask, cname][gg.values].dropna(); x0 = df.loc[mask, cname][(~gg).values].dropna()
            if len(x1) and len(x0):
                p = sps.mannwhitneyu(x1, x0).pvalue if sps is not None else float("nan")
                rows.append([gname, lab + " (median)", f"{x1.median():.1f} (n={len(x1)})", f"{x0.median():.1f} (n={len(x0)})", "", f"{p:.3f}" if p == p else "n/a"])
    return pd.DataFrame(rows, columns=["Comparison", "Factor", "Group of interest", "Comparison group", "OR (95% CI)", "p (Fisher / Mann-Whitney)"])


# ---------------------------------------------------------------- figures
def save(fig, outdir, name):
    p = os.path.join(outdir, "figures", name)
    fig.savefig(p)
    plt.close(fig)
    return f"figures/{name}"


def figures(df, outdir, title):
    F = []
    n = len(df)
    # 1 pyramid
    if "sex" in df:
        ct = pd.crosstab(df["age_group"], df["sex"]).reindex(AGE_LABELS, fill_value=0)
        m = ct.get("M", pd.Series(0, index=ct.index)); f = ct.get("F", pd.Series(0, index=ct.index))
        fig, ax = plt.subplots(figsize=(7, 4))
        ax.barh(AGE_LABELS, -m.values, color=ACCENT, label="Male")
        ax.barh(AGE_LABELS, f.values, color=GREY, label="Female")
        for i, (a, b) in enumerate(zip(m.values, f.values)):
            if a: ax.text(-a - 0.1, i, str(a), va="center", ha="right")
            if b: ax.text(b + 0.1, i, str(b), va="center")
        lim = max(1, m.max(), f.max()) + 1
        ax.set_xlim(-lim, lim); ax.set_xticks([]); ax.axvline(0, color=DARK, lw=0.8)
        ax.set_ylabel("Age group (years)"); ax.legend(frameon=False, loc="lower right")
        ax.set_title(f"Figure 1. Age-sex distribution of deaths (n = {n})", loc="left")
        F.append(("Figure 1. Age-sex pyramid", save(fig, outdir, "fig01_age_sex_pyramid.png")))
    # 2 district
    if "district" in df:
        vc = df["district"].fillna("NR").value_counts().head(12)[::-1]
        fig, ax = plt.subplots(figsize=(7, 0.35 * len(vc) + 1))
        ax.barh(vc.index, vc.values, color=[ACCENT if i == len(vc) - 1 else GREY for i in range(len(vc))])
        for i, v in enumerate(vc.values): ax.text(v + 0.1, i, str(v), va="center")
        ax.set_xticks([]); ax.set_title(f"Figure 2. Deaths by district of residence (n = {n})", loc="left")
        F.append(("Figure 2. District of residence", save(fig, outdir, "fig02_district.png")))
    # 3 clock
    adm = df["adm_hour"].dropna().astype(int).value_counts().reindex(range(24), fill_value=0)
    dth = df["death_hour"].dropna().astype(int).value_counts().reindex(range(24), fill_value=0)
    fig = plt.figure(figsize=(9, 4.5))
    for k, (s, lab, col) in enumerate([(adm, "Admission", GREY), (dth, "Death", ACCENT)]):
        ax = fig.add_subplot(1, 2, k + 1, projection="polar")
        th = np.linspace(0, 2 * np.pi, 24, endpoint=False)
        ax.bar(th, s.values, width=2 * np.pi / 24 * 0.9, color=col, align="edge")
        ax.set_theta_zero_location("N"); ax.set_theta_direction(-1)
        ax.set_xticks(th[::3]); ax.set_xticklabels([f"{h:02d}:00" for h in range(0, 24, 3)])
        ax.set_yticklabels([]); ax.set_title(f"{lab} hour (n = {int(s.sum())})")
    # Widen horizontal space so "06:00" on the left polar plot and "18:00" on the
    # right do not collide into "06:0018:00" (seen in earlier PDFs).
    fig.subplots_adjust(wspace=0.45)
    fig.suptitle("Figure 3. 24-hour clock of admission and death times", x=0.02, y=1.06, ha="left")
    F.append(("Figure 3. 24-hour clock", save(fig, outdir, "fig03_clock.png")))
    # 4 heatmap
    hm = pd.crosstab(df["death_weekday"], df["death_shift"]).reindex(index=range(7), columns=SHIFTS, fill_value=0)
    fig, ax = plt.subplots(figsize=(6, 3.8))
    im = ax.imshow(hm.values, cmap="Blues", aspect="auto")
    ax.set_xticks(range(3)); ax.set_xticklabels(SHIFTS); ax.set_yticks(range(7)); ax.set_yticklabels(DAYS)
    for i in range(7):
        for j in range(3):
            ax.text(j, i, int(hm.values[i, j]), ha="center", va="center",
                    color="white" if hm.values[i, j] > hm.values.max() / 2 else DARK)
    ax.set_title("Figure 4. Deaths by day of week and shift", loc="left")
    F.append(("Figure 4. Day x shift heatmap", save(fig, outdir, "fig04_day_shift_heatmap.png")))
    # 5 interval
    iv = df["interval_h"].dropna()
    if len(iv):
        fig, ax = plt.subplots(figsize=(7, 3.8))
        bins = [0, 1, 3, 6, 12, 24, 48, 72, 168, 336, max(337, iv.max() + 1)]
        cnt, _ = np.histogram(iv, bins=bins)
        labels = ["<1h", "1-3h", "3-6h", "6-12h", "12-24h", "1-2d", "2-3d", "3-7d", "7-14d", ">14d"]
        ax.bar(labels, cnt, color=[ACCENT if b < 24 else GREY for b in bins[:-1]])
        for i, v in enumerate(cnt):
            if v: ax.text(i, v + 0.05, str(v), ha="center")
        ax.set_ylabel("Deaths"); ax.set_yticks([])
        ax.set_title(f"Figure 5. Admission-to-death interval (n = {len(iv)}); blue = within 24 h", loc="left")
        F.append(("Figure 5. Admission-to-death interval", save(fig, outdir, "fig05_interval.png")))
    # 6 pareto
    vc = df["icd_chapter"].value_counts()
    fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.bar(range(len(vc)), vc.values, color=ACCENT)
    ax.set_xticks(range(len(vc))); ax.set_xticklabels([v.split(" (")[0] for v in vc.index], rotation=35, ha="right")
    ax2 = ax.twinx(); ax2.plot(range(len(vc)), vc.cumsum() / vc.sum() * 100, color=DARK, marker="o")
    ax2.set_ylim(0, 105); ax2.set_ylabel("Cumulative %"); ax.set_ylabel("Deaths")
    ax2.spines["top"].set_visible(False)
    ax.set_title(f"Figure 6. Pareto of underlying cause by ICD-10 chapter (n = {n})", loc="left")
    F.append(("Figure 6. Pareto of underlying cause", save(fig, outdir, "fig06_pareto_cause.png")))
    # 7 stacked by age group / department
    for k, (col, lab, fname) in enumerate([("age_group", "age group", "fig07a_cause_by_age.png"),
                                           ("department", "department", "fig07b_cause_by_department.png")]):
        if col not in df:
            continue
        ct = pd.crosstab(df[col].astype(object).fillna("NR"), df["icd_chapter"])
        if col == "age_group":
            ct = ct.reindex([a for a in AGE_LABELS if a in ct.index])
        pct = ct.div(ct.sum(axis=1), axis=0) * 100
        fig, ax = plt.subplots(figsize=(8, 0.45 * len(pct) + 1.6))
        left = np.zeros(len(pct))
        for i, c in enumerate(pct.columns):
            ax.barh(pct.index.astype(str), pct[c].values, left=left, color=MULTI[i % len(MULTI)], label=c.split(" (")[0])
            left += pct[c].values
        ax.set_xlabel("% of deaths"); ax.legend(frameon=False, fontsize=7, bbox_to_anchor=(1, 1), loc="upper left")
        ax.set_title(f"Figure 7{'ab'[k]}. Underlying cause chapter by {lab}", loc="left")
        F.append((f"Figure 7{'ab'[k]}. Cause by {lab}", save(fig, outdir, fname)))
    # 8 process intervals
    cols = [c for c in STANDARDS if c + "_num" in df and df[c + "_num"].notna().any()]
    if cols:
        fig, axes = plt.subplots(1, len(cols), figsize=(3 * len(cols), 3.6))
        axes = np.atleast_1d(axes)
        for ax, c in zip(axes, cols):
            s = df[c + "_num"].dropna(); std, unit = STANDARDS[c]
            x = np.random.default_rng(1).uniform(-0.12, 0.12, len(s))
            ax.scatter(x, s, color=[ACCENT if v > std else GREY for v in s], zorder=3)
            ax.axhline(std, color=DARK, ls="--", lw=1); ax.text(0.02, std, f"standard {std} {unit}", va="bottom", fontsize=8, transform=ax.get_yaxis_transform())
            ax.axhline(s.median(), color=ACCENT, lw=1.5)
            ax.set_xticks([]); ax.set_title(f"{c.replace('_', ' ')}\n(n={len(s)}, median {s.median():.1f})", fontsize=9)
        fig.suptitle("Figure 8. Care process intervals; blue dots exceed standard", x=0.02, y=1.06, ha="left")
        F.append(("Figure 8. Process intervals", save(fig, outdir, "fig08_process_intervals.png")))
    # 9 grading
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.4))
    for ax, (col, order, lab, bad) in zip(axes, [("sjr_overall", ["1", "2", "3", "4", "5"], "SJR overall", ["1", "2"]),
                                               ("hogan", ["1", "2", "3", "4", "5", "6"], "Hogan preventability", ["4", "5", "6"]),
                                               ("ncepod", list("ABCDEF"), "NCEPOD grade", list("BCDE"))]):
        if col not in df:
            continue
        vc = df[col].astype(str).value_counts().reindex(order, fill_value=0)
        ax.bar(order, vc.values, color=[ACCENT if o in bad else GREY for o in order])
        for i, v in enumerate(vc.values):
            if v: ax.text(i, v + 0.05, str(v), ha="center")
        ax.set_yticks([]); ax.set_title(lab)
    fig.suptitle("Figure 9. Quality-of-care grading; blue = suboptimal / avoidable", x=0.02, y=1.06, ha="left")
    F.append(("Figure 9. Audit grading", save(fig, outdir, "fig09_grading.png")))
    # 10 contributory factors + domains
    if "contrib_factors" in df:
        vals = split_multi(df["contrib_factors"])
        lv = vals.str.split(":").str[0]; sev = vals.str.split(":").str[1].fillna("minor")
        levels = ["Patient", "Prehospital", "Clinician", "Team", "Task", "Environment", "Organisation"]
        mj = [int(((lv == l) & (sev == "major")).sum()) for l in levels]
        mn = [int(((lv == l) & (sev != "major")).sum()) for l in levels]
        order = np.argsort(np.array(mj) + np.array(mn))
        fig, axes = plt.subplots(1, 2, figsize=(11, 3.8))
        ax = axes[0]
        ax.barh([levels[i] for i in order], [mj[i] for i in order], color=ACCENT, label="Major")
        ax.barh([levels[i] for i in order], [mn[i] for i in order], left=[mj[i] for i in order], color=LIGHT, label="Minor")
        ax.legend(frameon=False); ax.set_title("Contributory factor levels (cases)")
        dv = split_multi(df.get("domain_fail", pd.Series(dtype=str))).value_counts().sort_values()
        # Replace bare domain letters with short readable labels on the y-axis.
        dv_labels = [DOMAIN_LABELS.get(k, k) for k in dv.index]
        axes[1].barh(dv_labels, dv.values, color=GREY); axes[1].set_title("Domains with failures (cases)")
        fig.suptitle(f"Figure 10. What went wrong (n = {n})", x=0.02, y=1.06, ha="left")
        F.append(("Figure 10. Contributory factors and domain failures", save(fig, outdir, "fig10_contributory.png")))
    # 11 MCCD errors
    if "mccd_error_types" in df:
        vc = split_multi(df["mccd_error_types"]).value_counts().sort_values()
        if len(vc):
            fig, ax = plt.subplots(figsize=(7, 0.4 * len(vc) + 1.2))
            major = {"ModeOfDying", "WrongSequence", "IllDefined", "MultiplePerLine", "MannerConflict"}
            ax.barh(vc.index, vc.values, color=[ACCENT if k in major else GREY for k in vc.index])
            for i, v in enumerate(vc.values): ax.text(v + 0.05, i, str(v), va="center")
            ax.set_xticks([]); ax.set_title(f"Figure 11. MCCD errors (n = {n}); blue = major", loc="left")
            F.append(("Figure 11. MCCD errors", save(fig, outdir, "fig11_mccd_errors.png")))
    # 12 monthly run chart
    # A run chart with a median line across 2 points is visually misleading; the
    # "median" is just the midpoint of two values. Require at least 6 months of
    # data before drawing one. With fewer months, the batch narrative already
    # shows the numbers in Table 4, so no figure is produced.
    months = df["death_month"].replace("NaT", np.nan).dropna().unique()
    if len(months) >= 6:
        g = df.groupby("death_month")
        m = pd.DataFrame({"Deaths": g.size(),
                          "Avoidable %": g["avoidable"].apply(lambda s: 100 * (s == True).sum() / max(1, s.notna().sum())),  # noqa: E712
                          "Early (<24 h) %": g["early"].apply(lambda s: 100 * (s == True).sum() / max(1, s.notna().sum())),  # noqa: E712
                          "MCCD no major error %": g["mccd_major_errors_num"].apply(lambda s: 100 * (s == 0).sum() / max(1, s.notna().sum()))})
        m = m.sort_index()
        fig, axes = plt.subplots(2, 2, figsize=(10, 6))
        for ax, c in zip(axes.flat, m.columns):
            ax.plot(m.index, m[c], marker="o", color=ACCENT); ax.axhline(m[c].median(), color=GREY, ls="--")
            ax.set_title(c); ax.tick_params(axis="x", rotation=45)
        fig.suptitle("Figure 12. Monthly run charts (dashed = median)", x=0.02, y=1.06, ha="left")
        fig.tight_layout()
        F.append(("Figure 12. Monthly run charts", save(fig, outdir, "fig12_run_charts.png")))
    return F


# ---------------------------------------------------------------- report
def missingness(df, cols):
    """Separate not-applicable (NA) from not-recorded (NR). Optional columns
    (`to_antibiotic_h`, `icu_wait_h`, `cod_external_icd`, `cod_contributory_icd`)
    are structurally NA for many cases (no sepsis, non-ICU death, natural death,
    no Part II), so earlier builds that flagged 85-92% missingness on them as a
    "documentation finding" were pure noise. Count NR over the applicable
    denominator; show NA separately."""
    rows = []
    n = len(df)
    for c in cols:
        if c not in df:
            continue
        s = df[c].astype(str)
        na = int(s.isin(["NA"]).sum())
        nr = int(s.isin(["NR", "nan"]).sum())
        applic = n - na
        if nr == 0 and (c not in OPTIONAL_COLUMNS or na == 0):
            continue
        pct = (nr / applic * 100) if applic else 0.0
        note = ""
        if c in OPTIONAL_COLUMNS and na:
            note = f"NA in {na}/{n} (not applicable); NR denominator = {applic}"
        if pct > 30 and applic >= 5:
            note = (note + "; " if note else "") + "documentation finding (>30% of applicable)"
        rows.append([c, npct(nr, applic) if applic else "no applicable cases",
                     f"{na}" if na else "", note])
    return pd.DataFrame(rows, columns=["Variable", "Not recorded (of applicable)", "NA (not applicable)", "Note"])


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("--out", default="stats_output")
    ap.add_argument("--holidays", help="text file, one YYYY-MM-DD per line (TN Government holidays)")
    ap.add_argument("--admissions", type=int)
    ap.add_argument("--discharges", type=int, help="total discharges including deaths, for gross/net death rate")
    ap.add_argument("--title", default="")
    ap.add_argument(
        "--from",
        dest="from_date",
        default=None,
        help="Include only deaths on or after this date, YYYY-MM-DD. "
             "Use with --to for a monthly or quarterly report. "
             "Applied to death_datetime; rows with missing date are always dropped.",
    )
    ap.add_argument(
        "--to",
        dest="to_date",
        default=None,
        help="Include only deaths on or before this date, YYYY-MM-DD. "
             "Inclusive at 23:59:59.",
    )
    ap.add_argument(
        "--month",
        default=None,
        help="Convenience filter: YYYY-MM. Equivalent to --from YYYY-MM-01 "
             "--to (last day of that month). Rejected if --from or --to given.",
    )
    a = ap.parse_args()

    if a.month and (a.from_date or a.to_date):
        sys.exit("--month cannot be combined with --from or --to; pick one.")
    if a.month:
        try:
            _start = pd.to_datetime(a.month + "-01")
            _end = (_start + pd.offsets.MonthEnd(1)).normalize() + pd.Timedelta(hours=23, minutes=59, seconds=59)
        except Exception:
            sys.exit(f"--month must be YYYY-MM, got '{a.month}'")
        a.from_date = _start.strftime("%Y-%m-%d")
        a.to_date = _end.strftime("%Y-%m-%d")

    holidays = set()
    if a.holidays and os.path.exists(a.holidays):
        for line in open(a.holidays, encoding="utf-8"):
            line = line.strip()[:10]
            try:
                holidays.add(pd.to_datetime(line).date())
            except Exception:
                pass
    os.makedirs(os.path.join(a.out, "figures"), exist_ok=True)
    os.makedirs(os.path.join(a.out, "tables"), exist_ok=True)
    raw_cols = list(pd.read_csv(a.csv, nrows=0).columns)
    df = load(a.csv, holidays)
    n_total = len(df)

    if a.from_date or a.to_date:
        _before = len(df)
        if "death_ts" not in df.columns:
            sys.exit("Cannot filter by date: death_datetime is missing from the dataset.")
        mask_known = df["death_ts"].notna()
        if a.from_date:
            _from_ts = pd.to_datetime(a.from_date)
            mask_known &= (df["death_ts"] >= _from_ts)
        if a.to_date:
            _to_ts = pd.to_datetime(a.to_date) + pd.Timedelta(hours=23, minutes=59, seconds=59)
            mask_known &= (df["death_ts"] <= _to_ts)
        df = df[mask_known].copy()
        _after = len(df)
        _dropped_nodate = _before - (_before if _before == len(df[df["death_ts"].notna()]) else None or 0)
        print(f"Date filter: kept {_after} of {_before} rows "
              f"(from={a.from_date or 'any'}, to={a.to_date or 'any'}). "
              f"Rows with missing death_datetime are excluded.")

    n = len(df)
    if n == 0:
        sys.exit(
            "No rows after filtering. Check --from / --to / --month arguments, "
            "or confirm the dataset has parseable death_datetime values."
        )
    T = build_tables(df)
    F = figures(df, a.out, a.title)

    L = [f"# Statistical report of audited deaths{(' — ' + a.title) if a.title else ''}", "",
         "> Confidential — for quality improvement only. Generated from the de-identified death audit dataset.", "",
         f"Deaths analysed: **{n}**. Period: {df['death_ts'].min():%d %b %Y} to {df['death_ts'].max():%d %b %Y}." if df['death_ts'].notna().any() else f"Deaths analysed: **{n}**.", ""]
    if n < 30:
        L += ["**Small numbers:** with fewer than 30 deaths, percentages are unstable and comparisons (Table 12) are exploratory and hypothesis-generating only. Pool months for inference.", ""]
    if sps is None:
        L += ["*scipy not installed: normality tests and p-values were skipped.*", ""]
    if not holidays:
        L += ["*No holiday list supplied: holidays are counted as weekdays. Pass --holidays with the TN Government holiday dates.*", ""]

    ind = []
    early = int((df["early"] == True).sum())  # noqa: E712
    d48 = int((df["interval_h"] < 48).sum())
    ind.append(["Deaths within 24 h of admission", npct(early, int(df['early'].notna().sum()), ci=True)])
    if a.discharges:
        ind.append(["Gross death rate", f"{100 * n / a.discharges:.2f}% ({n}/{a.discharges})"])
        ind.append(["Net death rate (excl. <48 h)", f"{100 * (n - d48) / max(1, a.discharges - d48):.2f}%"])
    else:
        ind.append(["Gross / net death rate", "needs --discharges (MRD)"])
    ind.append(["Avoidable death proportion", npct(int((df['avoidable'] == True).sum()), int(df['avoidable'].notna().sum()), ci=True)])  # noqa: E712
    ind.append(["Suboptimal care proportion", npct(int(df['suboptimal'].sum()), n, ci=True)])
    if "mccd_major_errors_num" in df:
        ind.append(["MCCD accuracy (no major error)", npct(int((df['mccd_major_errors_num'] == 0).sum()), int(df['mccd_major_errors_num'].notna().sum()), ci=True)])
    if "autopsy_done" in df:
        ind.append(["Autopsy rate", npct(int(yes(df['autopsy_done']).sum()), n)])
    L += ["## Key indicators", "", md_table(pd.DataFrame(ind, columns=["Indicator", "Value [95% CI]"])), ""]

    for i, (title, t) in enumerate(T.items(), 1):
        L += [f"## {title}", "", md_table(t) if len(t) else "_No data._", ""]
        safe = "".join(ch if ch.isalnum() else "_" for ch in title.split(".")[0])
        t.to_csv(os.path.join(a.out, "tables", f"{safe}.csv"), index=False)

    L += ["## Figures", ""]
    for cap, path in F:
        L += [f"### {cap}", "", f"![{cap}]({path})", ""]

    mt = missingness(df, raw_cols)
    L += ["## Data completeness", "", md_table(mt) if len(mt) else "All variables complete.", ""]
    if "uncertain_fields" in df:
        uf = split_multi(df["uncertain_fields"]).value_counts()
        if len(uf):
            L += ["Fields entered from uncertain OCR (cases): " + ", ".join(f"{k} ({v})" for k, v in uf.items()), ""]
    L += ["## Methods note", "",
          "Continuous variables: median (IQR) and range; mean ± SD added when Shapiro-Wilk p > 0.05. "
          "Proportions with 95% Wilson confidence intervals. Comparisons: Fisher's exact test with odds ratio "
          "(Haldane correction for zero cells) and Mann-Whitney U; two-sided, unadjusted, exploratory. "
          "Shifts: morning 08-14, evening 14-20, night 20-08. ICD-10 chapter from the reviewer-corrected underlying cause."]
    with open(os.path.join(a.out, "statistical_report.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(L))
    print(f"Report: {os.path.join(a.out, 'statistical_report.md')}  tables: {len(T)}  figures: {len(F)}")


if __name__ == "__main__":
    main()
