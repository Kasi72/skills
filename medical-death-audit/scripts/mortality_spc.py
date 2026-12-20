#!/usr/bin/env python3
"""Fair comparisons of mortality: control charts, funnel plots and risk-adjusted O/E.

The audit dataset holds only deaths, so it cannot say whether a death rate is high.
These analyses need hospital denominators from the MRD.

1. Monthly p-chart (is this month unusual for us?)
     python mortality_spc.py pchart monthly.csv --out spc_out
   monthly.csv: month (YYYY-MM), discharges (incl. deaths), deaths[, deaths_48h]
2. Funnel plot by department or unit (is a unit an outlier, allowing for its size?)
     python mortality_spc.py funnel units.csv --out spc_out [--label "Department, Dec 2026"]
   units.csv: unit, discharges (incl. deaths), deaths
3. Risk-adjusted observed/expected (O/E) by unit, from an admission-level file
     python mortality_spc.py oe admissions.csv --out spc_out
   admissions.csv: unit, age, news2, charlson, died (1/0)[, sex (M/F)]
   Fits a logistic model on all admissions, reports the c-statistic, and O/E per unit
   with 95% CI (Byar). Use only with several hundred admissions and at least ~10
   deaths per predictor; treat O/E as a screening signal, never as a league table.

Templates: assets/spc-monthly-template.csv, spc-units-template.csv, spc-admissions-template.csv.
Requires pandas, numpy, matplotlib; oe also needs statsmodels or scikit-learn.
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

BLUE, GREY, RED, AMBER = "#1f6fb2", "#9aa0a6", "#d93025", "#e8710a"
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "figure.dpi": 150, "savefig.bbox": "tight"})


def md_table(df):
    cols = list(df.columns)
    lines = ["| " + " | ".join(cols) + " |", "| " + " | ".join("---" for _ in cols) + " |"]
    for _, r in df.iterrows():
        lines.append("| " + " | ".join(str(r[c]) for c in cols) + " |")
    return "\n".join(lines)


def pchart(a):
    df = pd.read_csv(a.csv)
    need = {"month", "discharges", "deaths"}
    if not need <= set(df.columns):
        sys.exit(f"monthly file needs columns {sorted(need)}")
    df = df.sort_values("month").reset_index(drop=True)
    out_rows, figs = [], []
    series = [("Gross death rate", df["deaths"], df["discharges"])]
    if "deaths_48h" in df.columns:
        series.append(("Net death rate (excluding deaths <48 h)", df["deaths"] - df["deaths_48h"],
                       df["discharges"] - df["deaths_48h"]))
    for name, d, n in series:
        p = d / n
        pbar = d.sum() / n.sum()
        se = np.sqrt(pbar * (1 - pbar) / n)
        ucl, lcl = pbar + 3 * se, np.clip(pbar - 3 * se, 0, None)
        uwl = pbar + 2 * se
        signals = []
        for i in range(len(df)):
            s = []
            if p[i] > ucl[i]:
                s.append("above 3-sigma limit")
            elif p[i] < lcl[i]:
                s.append("below 3-sigma limit")
            if i >= 7 and all(p[i - k] > pbar for k in range(8)):
                s.append("8 months in a row above mean (shift)")
            if i >= 7 and all(p[i - k] < pbar for k in range(8)):
                s.append("8 months in a row below mean (shift)")
            signals.append("; ".join(s) or "—")
        fig, ax = plt.subplots(figsize=(9, 4))
        x = range(len(df))
        ax.plot(x, p * 100, "o-", color=BLUE, label="Monthly rate")
        ax.axhline(pbar * 100, color=GREY, lw=1, label=f"Mean {pbar*100:.2f}%")
        ax.step(x, ucl * 100, where="mid", color=RED, ls="--", lw=1, label="3-sigma limits")
        ax.step(x, lcl * 100, where="mid", color=RED, ls="--", lw=1)
        ax.step(x, uwl * 100, where="mid", color=AMBER, ls=":", lw=1, label="2-sigma warning")
        for i in x:
            if signals[i] != "—":
                ax.plot(i, p[i] * 100, "o", ms=10, mfc="none", mec=RED)
        ax.set_xticks(list(x)); ax.set_xticklabels(df["month"], rotation=45, ha="right")
        ax.set_ylabel("Deaths per 100 discharges"); ax.set_title(f"{name} — p-chart")
        ax.legend(fontsize=8, frameon=False, loc="upper left")
        fn = "pchart_gross.png" if name.startswith("Gross") else "pchart_net.png"
        fig.savefig(os.path.join(a.out, fn)); plt.close(fig)
        figs.append((name, fn))
        out_rows.append((name, pd.DataFrame({
            "Month": df["month"], "Deaths": d.astype(int), "Denominator": n.astype(int),
            "Rate %": (p * 100).round(2), "Mean %": round(pbar * 100, 2),
            "Upper limit %": (ucl * 100).round(2), "Signal": signals})))
    L = ["# Monthly mortality control chart (p-chart)", "",
         "> Confidential — for quality improvement only. Limits are mean ± 3 standard errors for each month's denominator. "
         "A signal means the month differs from the hospital's own usual variation and should be looked into; it is not proof of worse care.", ""]
    for (name, tbl), (_, fn) in zip(out_rows, figs):
        L += [f"## {name}", "", md_table(tbl), "", f"![{name}]({fn})", ""]
    write(a.out, "pchart_report.md", L)


def funnel_limits(p0, n, z):
    se = np.sqrt(p0 * (1 - p0) / n)
    return np.clip(p0 - z * se, 0, 1), np.clip(p0 + z * se, 0, 1)


def funnel(a):
    df = pd.read_csv(a.csv)
    if not {"unit", "discharges", "deaths"} <= set(df.columns):
        sys.exit("units file needs columns unit, discharges, deaths")
    df = df[df["discharges"] > 0].copy()
    p0 = df["deaths"].sum() / df["discharges"].sum()
    df["rate"] = df["deaths"] / df["discharges"]
    df["z"] = (df["rate"] - p0) / np.sqrt(p0 * (1 - p0) / df["discharges"])
    df["flag"] = np.where(df["z"] > 3.09, "above 99.8% limit (alarm)",
                  np.where(df["z"] > 1.96, "above 95% limit (alert)",
                  np.where(df["z"] < -1.96, "below 95% limit", "within limits")))
    n = np.linspace(max(5, df["discharges"].min() * 0.6), df["discharges"].max() * 1.15, 300)
    fig, ax = plt.subplots(figsize=(8, 5))
    for z, ls, lab in ((1.96, "--", "95%"), (3.09, ":", "99.8%")):
        lo, hi = funnel_limits(p0, n, z)
        ax.plot(n, hi * 100, color=RED if z > 2 else AMBER, ls=ls, lw=1, label=f"{lab} limits")
        ax.plot(n, lo * 100, color=RED if z > 2 else AMBER, ls=ls, lw=1)
    ax.axhline(p0 * 100, color=GREY, lw=1, label=f"Hospital rate {p0*100:.2f}%")
    colors = [RED if f.startswith("above 99.8") else AMBER if f.startswith("above 95") else BLUE for f in df["flag"]]
    ax.scatter(df["discharges"], df["rate"] * 100, c=colors, s=40, zorder=3)
    for _, r in df.iterrows():
        ax.annotate(str(r["unit"]), (r["discharges"], r["rate"] * 100), fontsize=8, xytext=(4, 3), textcoords="offset points")
    ax.set_xlabel("Discharges (including deaths)"); ax.set_ylabel("Deaths per 100 discharges")
    ax.set_title(f"Funnel plot — {a.label}" if a.label else "Funnel plot of death rate by unit")
    ax.legend(fontsize=8, frameon=False)
    fig.savefig(os.path.join(a.out, "funnel.png")); plt.close(fig)
    tbl = pd.DataFrame({"Unit": df["unit"], "Discharges": df["discharges"], "Deaths": df["deaths"],
                        "Rate %": (df["rate"] * 100).round(2), "z": df["z"].round(2), "Position": df["flag"]})
    L = ["# Funnel plot of death rates", "",
         "> Confidential — for quality improvement only. Crude rates: departments with sicker patients sit higher without worse care. "
         "Use the funnel to choose where to look, then read the deaths (and case mix) before drawing conclusions.", "",
         md_table(tbl.sort_values("z", ascending=False)), "", "![Funnel plot](funnel.png)", ""]
    write(a.out, "funnel_report.md", L)


def byar_ci(o, e):
    if e <= 0:
        return (float("nan"), float("nan"))
    lo = 0.0 if o == 0 else o * (1 - 1 / (9 * o) - 1.96 / (3 * math.sqrt(o))) ** 3 / e
    o1 = o + 1
    hi = o1 * (1 - 1 / (9 * o1) + 1.96 / (3 * math.sqrt(o1))) ** 3 / e
    return lo, hi


def auc(y, p):
    order = np.argsort(p)
    y = np.asarray(y)[order]
    n1 = y.sum(); n0 = len(y) - n1
    if n1 == 0 or n0 == 0:
        return float("nan")
    ranks = np.arange(1, len(y) + 1)
    return (ranks[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)


def oe(a):
    df = pd.read_csv(a.csv)
    need = {"unit", "age", "news2", "charlson", "died"}
    if not need <= set(df.columns):
        sys.exit(f"admissions file needs columns {sorted(need)}")
    df = df.dropna(subset=list(need)).copy()
    X = pd.DataFrame({"age": df["age"], "news2": df["news2"], "charlson": df["charlson"]})
    if "sex" in df.columns:
        X["male"] = (df["sex"].astype(str).str.upper() == "M").astype(int)
    y = df["died"].astype(int).values
    deaths, k = y.sum(), X.shape[1]
    warn = []
    if deaths < 10 * k:
        warn.append(f"Only {deaths} deaths for {k} predictors (fewer than 10 per predictor): the model may be unstable.")
    try:
        import statsmodels.api as sm
        model = sm.Logit(y, sm.add_constant(X)).fit(disp=0)
        prob = model.predict(sm.add_constant(X))
        coefs = model.params.round(3).to_dict()
    except Exception:
        from sklearn.linear_model import LogisticRegression
        m = LogisticRegression(max_iter=1000).fit(X, y)
        prob = m.predict_proba(X)[:, 1]
        coefs = dict(zip(["const"] + list(X.columns), [round(m.intercept_[0], 3)] + list(np.round(m.coef_[0], 3))))
    df["expected"] = prob
    c = auc(y, prob)
    if c < 0.7:
        warn.append(f"c-statistic {c:.2f} is below 0.70: the model separates poorly; do not rely on O/E.")
    rows = []
    for unit, g in df.groupby("unit"):
        o, e = int(g["died"].sum()), float(g["expected"].sum())
        lo, hi = byar_ci(o, e)
        flag = "higher than expected" if lo > 1 else "lower than expected" if hi < 1 else "as expected"
        rows.append({"Unit": unit, "Admissions": len(g), "Observed": o, "Expected": round(e, 1),
                     "O/E": round(o / e, 2) if e else "—", "95% CI": f"{lo:.2f}–{hi:.2f}", "Reading": flag})
    tbl = pd.DataFrame(rows).sort_values("Observed", ascending=False)
    fig, ax = plt.subplots(figsize=(8, 0.5 * len(rows) + 1.5))
    t2 = tbl.reset_index(drop=True)
    for i, r in t2.iterrows():
        lo, hi = [float(x) for x in r["95% CI"].split("–")]
        ax.plot([lo, hi], [i, i], color=GREY)
        ax.plot(r["O/E"], i, "o", color=RED if r["Reading"].startswith("higher") else BLUE)
    ax.axvline(1, color=GREY, ls="--", lw=1)
    ax.set_yticks(range(len(t2))); ax.set_yticklabels(t2["Unit"])
    ax.set_xlabel("Observed / expected deaths (95% CI)"); ax.set_title("Risk-adjusted mortality by unit")
    fig.savefig(os.path.join(a.out, "oe_forest.png")); plt.close(fig)
    L = ["# Risk-adjusted mortality (observed / expected)", "",
         "> Confidential — for quality improvement only. Expected deaths come from a logistic model on age, NEWS2 and Charlson index"
         + (" and sex" if "male" in X.columns else "") + " fitted to this hospital's own admissions. O/E above 1 with a CI wholly above 1 "
         "is a signal to review that unit's deaths; it is not a measure of individual performance.", "",
         f"Admissions: {len(df)} · deaths: {deaths} · c-statistic (discrimination): **{c:.2f}**", "",
         "Model coefficients (log-odds): " + ", ".join(f"{k} {v}" for k, v in coefs.items()), ""]
    if warn:
        L += ["**Cautions:**", ""] + [f"- {w}" for w in warn] + [""]
    L += [md_table(tbl), "", "![O/E by unit](oe_forest.png)", ""]
    write(a.out, "oe_report.md", L)


def write(out, name, lines):
    path = os.path.join(out, name)
    open(path, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("Report:", path)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, f in (("pchart", pchart), ("funnel", funnel), ("oe", oe)):
        p = sub.add_parser(name); p.add_argument("csv"); p.add_argument("--out", default="spc_out")
        p.add_argument("--label", default=""); p.set_defaults(f=f)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    a.f(a)


if __name__ == "__main__":
    main()
