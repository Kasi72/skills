#!/usr/bin/env python3
"""Clinical score calculators for the specialty modules (references/specialty-modules.md).

    python scores.py news2 --rr 22 --spo2 96 --air --sbp 150 --hr 118 --conscious C --temp 37.3
    python scores.py rts --gcs 9 --sbp 88 --rr 32
    python scores.py iss --ais 4 3 2            # highest AIS in each of the three worst regions
    python scores.py triss --gcs 9 --sbp 88 --rr 32 --iss 29 --age 62 --mechanism blunt
    python scores.py ppossum --phys 28 --op 19

Use only documented values. If a component is not recorded, do not run the score: write
"not calculable" in the report.
"""
import argparse
import math
import sys


def news2(a):
    s = 0
    s += 3 if a.rr <= 8 else 1 if a.rr <= 11 else 0 if a.rr <= 20 else 2 if a.rr <= 24 else 3
    s += 3 if a.spo2 <= 91 else 2 if a.spo2 <= 93 else 1 if a.spo2 <= 95 else 0  # scale 1
    s += 2 if not a.air else 0
    s += 3 if a.sbp <= 90 else 2 if a.sbp <= 100 else 1 if a.sbp <= 110 else 0 if a.sbp <= 219 else 3
    s += 3 if a.hr <= 40 else 1 if a.hr <= 50 else 0 if a.hr <= 90 else 1 if a.hr <= 110 else 2 if a.hr <= 130 else 3
    s += 0 if a.conscious.upper() == "A" else 3
    t = a.temp
    s += 3 if t <= 35.0 else 1 if t <= 36.0 else 0 if t <= 38.0 else 1 if t <= 39.0 else 2
    band = "high (emergency response)" if s >= 7 else "medium (urgent response)" if s >= 5 else "low"
    print(f"NEWS2 = {s} — {band}. (SpO2 scale 1; a single parameter scoring 3 also needs urgent review.)")


def rts_codes(gcs, sbp, rr):
    g = 4 if gcs >= 13 else 3 if gcs >= 9 else 2 if gcs >= 6 else 1 if gcs >= 4 else 0
    b = 4 if sbp > 89 else 3 if sbp >= 76 else 2 if sbp >= 50 else 1 if sbp >= 1 else 0
    r = 4 if 10 <= rr <= 29 else 3 if rr > 29 else 2 if rr >= 6 else 1 if rr >= 1 else 0
    return g, b, r


def rts_value(gcs, sbp, rr):
    g, b, r = rts_codes(gcs, sbp, rr)
    return 0.9368 * g + 0.7326 * b + 0.2908 * r, (g, b, r)


def rts(a):
    v, c = rts_value(a.gcs, a.sbp, a.rr)
    print(f"RTS = {v:.3f} (codes GCS {c[0]}, SBP {c[1]}, RR {c[2]}; range 0-7.84)")


def iss(a):
    ais = sorted(a.ais, reverse=True)[:3]
    if any(x == 6 for x in a.ais):
        print("ISS = 75 (AIS 6 present)"); return
    print(f"ISS = {sum(x * x for x in ais)} (from AIS {ais})")


COEF = {"blunt": (-0.4499, 0.8085, 0.0835, -1.7430), "penetrating": (-2.5355, 0.9934, 0.0651, -1.1360)}


def triss(a):
    v, _ = rts_value(a.gcs, a.sbp, a.rr)
    b0, b1, b2, b3 = COEF[a.mechanism]
    b = b0 + b1 * v + b2 * a.iss + b3 * (1 if a.age >= 55 else 0)
    ps = 1 / (1 + math.exp(-b))
    band = ("unexpected death — full review" if ps > 0.5 else "potentially preventable band" if ps >= 0.25
            else "usually non-preventable unless care errors found")
    print(f"TRISS Ps = {ps:.3f} (RTS {v:.3f}, ISS {a.iss}, age index {1 if a.age >= 55 else 0}, {a.mechanism}) — {band}")


def ppossum(a):
    lo = -9.065 + 0.1692 * a.phys + 0.1550 * a.op
    r = 1 / (1 + math.exp(-lo))
    print(f"P-POSSUM predicted mortality = {r*100:.1f}% (physiological {a.phys}, operative {a.op})")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("news2")
    for k in ("rr", "spo2", "sbp", "hr"):
        p.add_argument(f"--{k}", type=float, required=True)
    p.add_argument("--air", action="store_true", help="on room air (omit if on oxygen)")
    p.add_argument("--conscious", default="A", help="A (alert) or C/V/P/U")
    p.add_argument("--temp", type=float, required=True, help="°C")
    p.set_defaults(f=news2)
    p = sub.add_parser("rts")
    for k in ("gcs", "sbp", "rr"):
        p.add_argument(f"--{k}", type=float, required=True)
    p.set_defaults(f=rts)
    p = sub.add_parser("iss"); p.add_argument("--ais", type=int, nargs="+", required=True); p.set_defaults(f=iss)
    p = sub.add_parser("triss")
    for k in ("gcs", "sbp", "rr", "iss", "age"):
        p.add_argument(f"--{k}", type=float, required=True)
    p.add_argument("--mechanism", choices=["blunt", "penetrating"], required=True); p.set_defaults(f=triss)
    p = sub.add_parser("ppossum"); p.add_argument("--phys", type=float, required=True)
    p.add_argument("--op", type=float, required=True); p.set_defaults(f=ppossum)
    a = ap.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
