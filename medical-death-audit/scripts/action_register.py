#!/usr/bin/env python3
"""Running Action Taken Report (ATR) register across cases and months.

One CSV (action_register.csv) holds every action from every audit report. Due dates are
counted in working days, excluding Saturdays, Sundays and the holidays in --holidays
(Tamil Nadu Government holiday list, one YYYY-MM-DD per line).

Commands:
  add     Import the action plan (Part H2 table) from one or more case reports.
            python action_register.py add 2026-12-04-audit.md --meeting-date 2027-01-04 --holidays tn_holidays.txt
  update  Change the status of one action.
            python action_register.py update --id 2026-12-04/3 --status Closed --date 2027-02-10 --evidence "48 beds fitted"
  report  Write the ATR for the next meeting: overdue, due soon, closed, closure rate.
            python action_register.py report --as-of 2027-02-01 --holidays tn_holidays.txt --out atr_2027-02.md
  workdays  Utility: due date N working days after a date.
            python action_register.py workdays 2027-01-04 30 --holidays tn_holidays.txt

Status values: Open, In progress, Closed, Dropped (give a reason in notes).
"""
import argparse
import csv
import os
import re
import sys
from datetime import date, datetime, timedelta

FIELDS = ["action_id", "case_code", "meeting_date", "level", "action", "strength", "responsible",
          "due_working_days", "due_date", "status", "closed_date", "evidence", "notes"]
STATUSES = {"Open", "In progress", "Closed", "Dropped"}


def load_holidays(path):
    hol = set()
    if path:
        for line in open(path, encoding="utf-8"):
            line = line.split("#")[0].strip()
            if line:
                hol.add(datetime.strptime(line[:10], "%Y-%m-%d").date())
    return hol


def is_workday(d, hol):
    return d.weekday() < 5 and d not in hol


def add_workdays(start, n, hol):
    d, left = start, n
    while left > 0:
        d += timedelta(days=1)
        if is_workday(d, hol):
            left -= 1
    return d


def workdays_between(a, b, hol):
    """Working days from a (exclusive) to b (inclusive); negative if b < a."""
    sign = 1
    if b < a:
        a, b, sign = b, a, -1
    n, d = 0, a
    while d < b:
        d += timedelta(days=1)
        if is_workday(d, hol):
            n += 1
    return sign * n


def parse_date(s):
    return datetime.strptime(s, "%Y-%m-%d").date()


def clean(cell):
    return re.sub(r"\*\*|`", "", cell).strip()


def read_register(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def write_register(path, rows):
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)


def extract_actions(md_path):
    text = open(md_path, encoding="utf-8").read().replace("\r\n", "\n")
    m = re.search(r"Audit case code[^\n]*\n\|[^\n]*\n\|\s*([^|\n]+?)\s*\|", text)
    case = clean(m.group(1)) if m else os.path.basename(md_path).replace("-audit.md", "")
    sec = re.search(r"### H2\. Action plan(.*?)(?=\n### |\n## |\Z)", text, flags=re.S)
    if not sec:
        sys.exit(f"{md_path}: no 'H2. Action plan' table found")
    rows = [l for l in sec.group(1).split("\n") if l.strip().startswith("|")]
    hdr = [clean(c).lower() for c in rows[0].strip().strip("|").split("|")]

    def col(name):
        for i, h in enumerate(hdr):
            if h.startswith(name):
                return i
        return None

    idx = {k: col(k) for k in ("no", "level", "action", "strength", "responsible", "due", "evidence", "status")}
    out = []
    for r in rows[2:]:
        c = [clean(x) for x in r.strip().strip("|").split("|")]
        if not c or not c[0] or not re.match(r"\d+", c[idx["no"]]):
            continue
        get = lambda k: c[idx[k]] if idx[k] is not None and idx[k] < len(c) else ""
        due = re.search(r"\d+", get("due"))
        out.append(dict(no=re.match(r"\d+", get("no")).group(0), level=get("level"), action=get("action"),
                        strength=get("strength"), responsible=get("responsible"),
                        due_wd=due.group(0) if due else "", evidence=get("evidence"),
                        status=get("status") or "Open"))
    return case, out


def cmd_add(a):
    hol = load_holidays(a.holidays)
    reg = read_register(a.register)
    ids = {r["action_id"] for r in reg}
    meet = parse_date(a.meeting_date)
    added = 0
    for path in a.reports:
        case, acts = extract_actions(path)
        for x in acts:
            aid = f"{case}/{x['no']}"
            if aid in ids:
                continue
            due = add_workdays(meet, int(x["due_wd"]), hol).isoformat() if x["due_wd"] else ""
            status = x["status"] if x["status"] in STATUSES else "Open"
            reg.append(dict(action_id=aid, case_code=case, meeting_date=meet.isoformat(), level=x["level"],
                            action=x["action"], strength=x["strength"], responsible=x["responsible"],
                            due_working_days=x["due_wd"], due_date=due, status=status, closed_date="",
                            evidence=x["evidence"], notes=""))
            ids.add(aid); added += 1
    write_register(a.register, reg)
    print(f"Added {added} actions; register now holds {len(reg)} ({a.register})")
    if not a.holidays:
        print("Warning: no --holidays file; due dates skip weekends only. Add the TN Government holiday list.")


def cmd_update(a):
    reg = read_register(a.register)
    if a.status not in STATUSES:
        sys.exit(f"status must be one of {sorted(STATUSES)}")
    for r in reg:
        if r["action_id"] == a.id:
            r["status"] = a.status
            if a.status == "Closed":
                r["closed_date"] = a.date or date.today().isoformat()
            if a.evidence:
                r["evidence"] = a.evidence
            if a.notes:
                r["notes"] = a.notes
            write_register(a.register, reg)
            print(f"{a.id} -> {a.status}")
            return
    sys.exit(f"{a.id} not found")


def cmd_report(a):
    hol = load_holidays(a.holidays)
    reg = read_register(a.register)
    asof = parse_date(a.as_of)
    overdue, soon, openlater, closed, dropped = [], [], [], [], []
    for r in reg:
        due = parse_date(r["due_date"]) if r["due_date"] else None
        if r["status"] == "Closed":
            cd = parse_date(r["closed_date"]) if r["closed_date"] else None
            r["_ontime"] = "Yes" if (cd and due and cd <= due) else ("No" if cd and due else "—")
            closed.append(r)
        elif r["status"] == "Dropped":
            dropped.append(r)
        elif due and due < asof:
            r["_late"] = workdays_between(due, asof, hol); overdue.append(r)
        elif due and workdays_between(asof, due, hol) <= 10:
            r["_left"] = workdays_between(asof, due, hol); soon.append(r)
        else:
            openlater.append(r)
    # Denominator: actions whose due date has passed, plus any already closed (closed early counts).
    due_by_now = [r for r in reg if r["status"] != "Dropped" and (r["status"] == "Closed" or
                  (r["due_date"] and parse_date(r["due_date"]) < asof))]
    closed_on_time = [r for r in due_by_now if r["status"] == "Closed" and r.get("_ontime") == "Yes"]
    rate = f"{len(closed_on_time)}/{len(due_by_now)} ({100*len(closed_on_time)/len(due_by_now):.0f}%)" if due_by_now else "no actions due yet"
    strong = sum(1 for r in reg if r["strength"].lower().startswith("strong"))
    L = [f"# Action Taken Report — as of {asof.strftime('%d/%m/%Y')}", "",
         "> Confidential — for quality improvement only. Working days exclude Saturdays, Sundays and the Tamil Nadu Government holidays supplied.", "",
         "## Summary", "", "| Indicator | Value |", "| --- | --- |",
         f"| Actions in register | {len(reg)} |",
         f"| Open / in progress | {len(overdue)+len(soon)+len(openlater)} |",
         f"| **Overdue** | **{len(overdue)}** |",
         f"| Due within 10 working days | {len(soon)} |",
         f"| Closed | {len(closed)} |",
         f"| Dropped | {len(dropped)} |",
         f"| Action closure on time (closed on time ÷ actions past due or closed; target >80%) | {rate} |",
         f"| Strong actions (hierarchy of action strength) | {strong}/{len(reg)} |", ""]

    def table(title, rows, extra_hdr, extra):
        if not rows:
            return
        L.extend([f"## {title}", "", f"| ID | Level | Action | Responsible | Due | {extra_hdr} | Status |",
                  "| --- | --- | --- | --- | --- | --- | --- |"])
        for r in sorted(rows, key=lambda r: r["due_date"]):
            dd = datetime.strptime(r["due_date"], "%Y-%m-%d").strftime("%d/%m/%Y") if r["due_date"] else "—"
            L.append(f"| {r['action_id']} | {r['level']} | {r['action'][:160]} | {r['responsible']} | {dd} | {extra(r)} | {r['status']} |")
        L.append("")

    table("Overdue — explanation required at this meeting", overdue, "Working days late", lambda r: r["_late"])
    table("Due within 10 working days", soon, "Working days left", lambda r: r["_left"])
    table("Open, due later", openlater, "Strength", lambda r: r["strength"])
    table("Closed", closed, "On time / evidence", lambda r: f"{r['_ontime']} — {r['evidence'][:80]}")
    table("Dropped", dropped, "Reason", lambda r: r["notes"] or "reason not recorded")
    by_owner = {}
    for r in overdue:
        by_owner[r["responsible"]] = by_owner.get(r["responsible"], 0) + 1
    if by_owner:
        L += ["## Overdue actions by responsible designation", "", "| Responsible | Overdue |", "| --- | --- |"]
        L += [f"| {k} | {v} |" for k, v in sorted(by_owner.items(), key=lambda x: -x[1])]
        L.append("")
    text = "\n".join(L) + "\n"
    if a.out:
        open(a.out, "w", encoding="utf-8").write(text)
        print("ATR written:", a.out)
    else:
        print(text)


def cmd_workdays(a):
    hol = load_holidays(a.holidays)
    d = add_workdays(parse_date(a.start), a.n, hol)
    print(d.isoformat(), d.strftime("%A"))


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--register", default="action_register.csv")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("add"); p.add_argument("reports", nargs="+"); p.add_argument("--meeting-date", required=True)
    p.add_argument("--holidays"); p.set_defaults(f=cmd_add)
    p = sub.add_parser("update"); p.add_argument("--id", required=True); p.add_argument("--status", required=True)
    p.add_argument("--date"); p.add_argument("--evidence"); p.add_argument("--notes"); p.set_defaults(f=cmd_update)
    p = sub.add_parser("report"); p.add_argument("--as-of", default=date.today().isoformat())
    p.add_argument("--holidays"); p.add_argument("--out"); p.set_defaults(f=cmd_report)
    p = sub.add_parser("workdays"); p.add_argument("start"); p.add_argument("n", type=int)
    p.add_argument("--holidays"); p.set_defaults(f=cmd_workdays)
    a = ap.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
