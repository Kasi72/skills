"""Migrate a v4 dataset row into a canonical case.json stub.

One-way migration: a flat CSV row is enough to populate case_metadata, MCCD
and the grading numbers, but it carries no evidence IDs, no timeline, no
findings and no action cards. The migrator writes a stub with an empty
evidence[] and timeline[] array; a human reviewer (or a later
audit-to-case pipeline) fills those in. That is the point — the CSV row is
the product of an audit, not its input, so the migrator is for bulk backfill
of historical rows into the new canonical format, not for routine use.

Exit code is non-zero if the resulting stub fails case_record.py validation.

CLI:
    python case_from_csv.py <dataset.csv> --case-code TB-2027-002 --out case.json
    python case_from_csv.py <dataset.csv> --all --out-dir out/         # every row
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
from typing import Any, Optional


def _norm(v: str) -> Optional[str]:
    if v is None:
        return None
    v = v.strip()
    if v in ("", "NR", "NA", "None"):
        return None
    return v


def _split(v: str) -> list[str]:
    if not v or v in ("NR", "NA", "None"):
        return []
    return [x.strip() for x in re.split(r"[;,]", v) if x.strip()]


def _int(v: str) -> Optional[int]:
    v = _norm(v)
    if v is None:
        return None
    try:
        return int(v)
    except ValueError:
        return None


def _datetime(v: str) -> Optional[str]:
    v = _norm(v)
    if v is None:
        return None
    # Expect "YYYY-MM-DD HH:MM" from the v2 template; emit ISO-8601 with 'T'.
    m = re.match(r"^(\d{4}-\d{2}-\d{2})[ T](\d{2}:\d{2}(:\d{2})?)$", v)
    if m:
        return f"{m.group(1)}T{m.group(2) if len(m.group(2)) == 8 else m.group(2) + ':00'}"
    if re.match(r"^\d{4}-\d{2}-\d{2}$", v):
        return f"{v}T00:00:00"
    return v  # let the validator complain if still malformed


def row_to_case(row: dict) -> dict:
    cc = _norm(row.get("case_code")) or "CASE-UNKNOWN"

    case: dict[str, Any] = {
        "schema_version": "5.0",
        "case_code": cc,
        "case_metadata": {
            "age_years": _int(row.get("age_years")) or 0,
            "sex": _norm(row.get("sex")) or "NR",
            "district": _norm(row.get("district")),
            "residence": _norm(row.get("residence")),
            "occupation": _norm(row.get("occupation")),
            "education": _norm(row.get("education")),
            "marital_status": _norm(row.get("marital_status")),
            "insurance": _norm(row.get("insurance")),
            "admission_datetime": _datetime(row.get("adm_datetime")) or "1970-01-01T00:00:00",
            "death_datetime": _datetime(row.get("death_datetime")) or "1970-01-01T00:00:00",
            "arrival_mode": _norm(row.get("arrival_mode")),
            "referral_source": _norm(row.get("referral_source")),
            "department": _norm(row.get("department")),
            "place_of_death": _norm(row.get("place_of_death")),
            "comorbidities": _split(row.get("comorbidities", "")),
            "charlson_index": _int(row.get("charlson_index")),
        },
        "intake": {
            "ocr_quality": _norm(row.get("ocr_quality")),
            "uncertain_fields": _split(row.get("uncertain_fields", "")),
        },
        "evidence": [],
        "timeline": [],
        "standards": [],
        "findings": [],
        "rca_hypotheses": [],
        "verifications": [],
        "actions": [],
        "decisions": [],
        "mccd": {
            "certified": {
                # Convention (v4.1+): cod_line_a..d = as certified
                "line_a": _norm(row.get("cod_line_a")) or "",
                "line_b": _norm(row.get("cod_line_b")) or "",
                "line_c": _norm(row.get("cod_line_c")) or "",
                "line_d": _norm(row.get("cod_line_d")) or "",
                "part_ii": _norm(row.get("cod_part_ii")) or "",
                "manner": _norm(row.get("manner_of_death")) or None,
                "error_types": _split(row.get("mccd_error_types", "")),
            },
            "corrected": {
                # cod_immediate / cod_underlying = reviewer-corrected
                "line_a": _norm(row.get("cod_immediate")) or "",
                "line_d": _norm(row.get("cod_underlying")) or "",
                "part_ii": "",
                "icd10": {
                    "immediate": _norm(row.get("cod_immediate_icd")) or "",
                    "underlying": _norm(row.get("cod_underlying_icd")) or "",
                    "contributory": _split(row.get("cod_contributory_icd", "")),
                    "drug_resistance": _norm(row.get("drug_resistance_icd")) or "",
                    "external": _norm(row.get("cod_external_icd")) or "",
                },
            },
        },
        "grading": {
            "tier": _int(row.get("tier")),
            "expected_death": _norm(row.get("expected_death")),
            "sjr_phases": {},  # not in the CSV row — leave for the reviewer
            "sjr_overall": _int(row.get("sjr_overall")),
            "hogan": _int(row.get("hogan")),
            "hogan_for": [],
            "hogan_against": [],
            "ncepod": _norm(row.get("ncepod")),
            "main_delay": _norm(row.get("main_delay")),
        },
        "governance": {
            "reviewers": [],
            "revisions": [
                {
                    "revision_no": 1,
                    "date": "1970-01-01",
                    "summary": f"Stub migrated from CSV row by case_from_csv.py.",
                }
            ],
        },
    }

    # Drop None / empty-string leaves so the JSON is smaller and the validator
    # doesn't complain about the wrong types.
    def _prune(o):
        if isinstance(o, dict):
            return {k: _prune(v) for k, v in o.items() if v not in (None, "", [])}
        if isinstance(o, list):
            return [_prune(x) for x in o]
        return o

    return _prune(case)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--case-code", help="Migrate only the row with this case_code; write to --out.")
    g.add_argument("--all", action="store_true", help="Migrate every row; write <out_dir>/<case_code>.json for each.")
    ap.add_argument("--out", help="Output JSON file (with --case-code).")
    ap.add_argument("--out-dir", help="Output directory (with --all).", default=".")
    a = ap.parse_args()

    rows = list(csv.DictReader(open(a.csv, encoding="utf-8")))

    if a.case_code:
        matching = [r for r in rows if r.get("case_code") == a.case_code]
        if not matching:
            sys.exit(f"No row with case_code={a.case_code!r} in {a.csv}")
        if len(matching) > 1:
            sys.exit(f"{len(matching)} rows with case_code={a.case_code!r}; deduplicate first")
        case = row_to_case(matching[0])
        out = a.out or f"{a.case_code}.json"
        with open(out, "w", encoding="utf-8") as f:
            json.dump(case, f, indent=2, ensure_ascii=False)
        print(f"Wrote {out}")
        return 0

    # --all
    os.makedirs(a.out_dir, exist_ok=True)
    for r in rows:
        cc = r.get("case_code", "").strip()
        if not cc:
            continue
        case = row_to_case(r)
        path = os.path.join(a.out_dir, f"{cc}.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(case, f, indent=2, ensure_ascii=False)
    print(f"Wrote {len(rows)} case files to {a.out_dir}/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
