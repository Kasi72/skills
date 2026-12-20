#!/usr/bin/env python3
"""Inter-rater agreement for death audit grades (quarterly report).

Input: reliability_scores.csv (assets/reliability-scores-template.csv), one row per case per grade:
    case_code,grade,AI,R1,R2,Final
    2026-12-04,hogan,4,4,5,4
grade is one of: avoidability, main_delay, sjr_overall, hogan, ncepod, tier.
Blank cells mean that rater did not grade.

Usage:
    python reliability.py reliability_scores.csv --out reliability_report.md

Reports, for each grade and each rater pair (R1-R2, AI-Final, AI-R1, AI-R2):
percent agreement, Cohen's kappa (linear-weighted for ordinal SJR, Hogan and tier),
and a disagreement log. Interpretation (Landis & Koch): <0.20 slight, 0.21-0.40 fair,
0.41-0.60 moderate, 0.61-0.80 substantial, >0.80 almost perfect. Kappa from fewer than
10 cases is unstable; report it with the n.
"""
import argparse
import sys
import csv
from collections import defaultdict

ORDINAL = {
    "sjr_overall": ["1", "2", "3", "4", "5"],
    "hogan": ["1", "2", "3", "4", "5", "6"],
    "tier": ["1", "2", "3"],
}
NOMINAL = {
    "avoidability": ["Not avoidable", "Possibly avoidable", "Avoidable"],
    "main_delay": ["None", "1", "2", "3a", "3b"],
    "ncepod": ["A", "B", "C", "D", "E", "F"],
}
PAIRS = [("R1", "R2"), ("AI", "Final"), ("AI", "R1"), ("AI", "R2")]


def kappa(a, b, cats, weighted):
    n = len(a)
    if n == 0:
        return None
    k = len(cats)
    idx = {c: i for i, c in enumerate(cats)}
    obs = [[0] * k for _ in range(k)]
    for x, y in zip(a, b):
        obs[idx[x]][idx[y]] += 1
    ra = [sum(obs[i]) for i in range(k)]
    cb = [sum(obs[i][j] for i in range(k)) for j in range(k)]

    def w(i, j):
        if not weighted:
            return 0.0 if i == j else 1.0
        return abs(i - j) / (k - 1)

    po = sum(w(i, j) * obs[i][j] for i in range(k) for j in range(k)) / n
    pe = sum(w(i, j) * ra[i] * cb[j] for i in range(k) for j in range(k)) / (n * n)
    if pe == 0:
        return 1.0 if po == 0 else None
    return 1 - po / pe


def band(kv):
    if kv is None:
        return "—"
    return ("slight" if kv <= 0.20 else "fair" if kv <= 0.40 else "moderate" if kv <= 0.60
            else "substantial" if kv <= 0.80 else "almost perfect")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("--out", default="reliability_report.md")
    a = ap.parse_args()
    data = defaultdict(list)
    problems = []
    with open(a.csv, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            g = r["grade"].strip()
            cats = ORDINAL.get(g) or NOMINAL.get(g)
            if not cats:
                problems.append(f"{r['case_code']}: unknown grade '{g}'"); continue
            row = {k: (r.get(k) or "").strip() for k in ("AI", "R1", "R2", "Final")}
            for k, v in row.items():
                if v and v not in cats:
                    problems.append(f"{r['case_code']} {g} {k}: '{v}' not in {cats}")
                    row[k] = ""
            data[g].append((r["case_code"], row))

    L = ["# Inter-rater agreement report", "",
         "> Confidential — for quality improvement only. Kappa: linear-weighted for SJR, Hogan and tier; unweighted for the rest. "
         "Bands (Landis & Koch): slight ≤0.20, fair ≤0.40, moderate ≤0.60, substantial ≤0.80, almost perfect >0.80.", "",
         "| Grade | Pair | n | Agreement | Kappa | Band |", "| --- | --- | --- | --- | --- | --- |"]
    disagreements = []
    for g in list(ORDINAL) + list(NOMINAL):
        if g not in data:
            continue
        cats = ORDINAL.get(g) or NOMINAL.get(g)
        for p, q in PAIRS:
            pairs = [(c, r[p], r[q]) for c, r in data[g] if r[p] and r[q]]
            if not pairs:
                continue
            xa = [x for _, x, _ in pairs]; xb = [y for _, _, y in pairs]
            agree = sum(x == y for x, y in zip(xa, xb))
            kv = kappa(xa, xb, cats, g in ORDINAL)
            ks = f"{kv:.2f}" if kv is not None else "—"
            flag = " (n<10, unstable)" if len(pairs) < 10 else ""
            L.append(f"| {g} | {p}–{q} | {len(pairs)} | {agree}/{len(pairs)} ({100*agree/len(pairs):.0f}%) | {ks}{flag} | {band(kv)} |")
            if (p, q) == ("R1", "R2"):
                disagreements += [(c, g, x, y) for c, x, y in pairs if x != y]
    L += ["", "## Disagreements between Reviewer 1 and Reviewer 2", ""]
    if disagreements:
        L += ["| Case | Grade | R1 | R2 |", "| --- | --- | --- | --- |"]
        L += [f"| {c} | {g} | {x} | {y} |" for c, g, x, y in disagreements]
        L += ["", "Discuss these at the next calibration session; agree the rule that would have settled each."]
    else:
        L.append("None.")
    ai_shift = []
    for g in ORDINAL:
        for c, r in data.get(g, []):
            if r["AI"] and r["Final"] and r["AI"] != r["Final"]:
                ai_shift.append((c, g, r["AI"], r["Final"], int(r["AI"]) - int(r["Final"])))
    if ai_shift:
        up = sum(1 for *_, d in ai_shift if d > 0)
        L += ["", "## AI draft vs committee final (ordinal grades)", "",
              f"AI draft higher than final in {up} of {len(ai_shift)} changed grades; lower in {len(ai_shift)-up}. "
              "A consistent direction means the draft needs recalibrating.", "",
              "| Case | Grade | AI draft | Final |", "| --- | --- | --- | --- |"]
        L += [f"| {c} | {g} | {x} | {y} |" for c, g, x, y, _ in ai_shift]
    if problems:
        L += ["", "## Input problems (rows skipped or cells ignored)", ""] + [f"- {p}" for p in problems]
    open(a.out, "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
