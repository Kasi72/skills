"""Canonical case record loader and validator for the V5 death-audit skill.

The canonical case is a single JSON file that holds every substantive claim
about one audited death (evidence, timeline, findings, MCCD, grading, actions,
decisions, governance). All deliverables in Phase 3 — the committee brief, the
dossier, slides, the dataset row — are generated from this file. IDs inside it
are permanent within the case and survive revisions. The format is documented
in `schemas/case.schema.json` and the design rationale in
`references/canonical-case.md`.

This module is stdlib-only. It implements just the checks this project needs,
so there is no dependency on the `jsonschema` package. If `jsonschema` is
installed, the `--strict` flag delegates to it for full draft-07 compliance;
otherwise the built-in checks are used.

CLI:
    python case_record.py <case.json>              # validate, print summary
    python case_record.py <case.json> --strict     # use jsonschema if present
    python case_record.py <case.json> --ids-only   # print the ID inventory
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from typing import Any

SCHEMA_PATH = os.path.join(os.path.dirname(__file__), "..", "schemas", "case.schema.json")

ID_PATTERNS = {
    "evidence": ("E", re.compile(r"^E[0-9]{3,}$")),
    "timeline": ("T", re.compile(r"^T[0-9]{3,}$")),
    "standards": ("S", re.compile(r"^S[0-9]{3,}$")),
    "findings": ("F", re.compile(r"^F[0-9]{3,}$")),
    "rca_hypotheses": ("R", re.compile(r"^R[0-9]{3,}$")),
    "verifications": ("V", re.compile(r"^V[0-9]{3,}$")),
    "actions": ("A", re.compile(r"^A[0-9]{3,}$")),
    "decisions": ("D", re.compile(r"^D[0-9]{3,}$")),
}

ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
ISO_DATETIME = re.compile(r"^\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}(:\d{2})?(\.\d+)?(Z|[+-]\d{2}:?\d{2})?$")


def load_schema() -> dict:
    with open(SCHEMA_PATH, encoding="utf-8") as f:
        return json.load(f)


def load_case(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _check_id(coll_name: str, item: dict, seen: dict, errors: list) -> None:
    prefix, pat = ID_PATTERNS[coll_name]
    item_id = item.get("id", "")
    if not pat.match(item_id):
        errors.append(f"{coll_name}: id '{item_id}' does not match /^{prefix}[0-9]{{3,}}$/")
        return
    if item_id in seen.setdefault(coll_name, set()):
        errors.append(f"{coll_name}: duplicate id '{item_id}'")
    seen[coll_name].add(item_id)


def _check_refs(
    from_coll: str,
    item: dict,
    ref_field: str,
    target_coll: str,
    all_ids: dict,
    errors: list,
) -> None:
    refs = item.get(ref_field) or []
    target_ids = all_ids.get(target_coll, set())
    for ref in refs:
        if ref not in target_ids:
            errors.append(
                f"{from_coll} {item.get('id', '?')}: {ref_field} '{ref}' "
                f"does not resolve to any {target_coll} entry"
            )


def _check_date(path: str, value: str, datetime_ok: bool, errors: list) -> None:
    if not value:
        return
    if datetime_ok and ISO_DATETIME.match(value):
        return
    if ISO_DATE.match(value):
        return
    errors.append(f"{path}: '{value}' is not an ISO-8601 date" + (" or datetime" if datetime_ok else ""))


def validate(case: dict) -> tuple[list[str], list[str], dict]:
    """Returns (errors, warnings, id_inventory). Empty errors list = pass."""
    errors: list[str] = []
    warnings: list[str] = []
    all_ids: dict = {}

    # schema_version
    if case.get("schema_version") != "5.0":
        errors.append(
            f"schema_version must be '5.0', got '{case.get('schema_version')}'"
        )

    # case_code
    cc = case.get("case_code", "")
    if not isinstance(cc, str) or not re.match(r"^[A-Z0-9-]{3,32}$", cc):
        errors.append(f"case_code: '{cc}' does not match the institutional pattern")

    # ID uniqueness per collection
    for coll_name in ID_PATTERNS:
        for item in case.get(coll_name, []) or []:
            _check_id(coll_name, item, all_ids, errors)

    # Dates
    cm = case.get("case_metadata", {}) or {}
    _check_date("case_metadata.admission_datetime", cm.get("admission_datetime", ""), True, errors)
    _check_date("case_metadata.death_datetime", cm.get("death_datetime", ""), True, errors)
    for e in case.get("timeline", []) or []:
        _check_date(f"timeline {e.get('id', '?')}.timestamp", e.get("timestamp", ""), True, errors)

    # Cross-references
    for f in case.get("findings", []) or []:
        _check_refs("findings", f, "evidence_refs", "evidence", all_ids, errors)
        if f.get("standard_ref"):
            sid = f["standard_ref"]
            if sid not in all_ids.get("standards", set()):
                errors.append(f"findings {f.get('id', '?')}: standard_ref '{sid}' is not in standards")
        _check_refs("findings", f, "action_refs", "actions", all_ids, errors)
        _check_refs("findings", f, "verification_refs", "verifications", all_ids, errors)

    for t in case.get("timeline", []) or []:
        _check_refs("timeline", t, "evidence_refs", "evidence", all_ids, errors)

    for r in case.get("rca_hypotheses", []) or []:
        _check_refs("rca_hypotheses", r, "supports_findings", "findings", all_ids, errors)
        _check_refs("rca_hypotheses", r, "evidence_refs", "evidence", all_ids, errors)

    for v in case.get("verifications", []) or []:
        _check_refs("verifications", v, "blocks_findings", "findings", all_ids, errors)

    for a in case.get("actions", []) or []:
        _check_refs("actions", a, "findings_addressed", "findings", all_ids, errors)
        if not a.get("findings_addressed"):
            warnings.append(
                f"actions {a.get('id', '?')}: links to no finding; every action "
                f"should address an identified problem"
            )

    # Grading consistency rails (light; heavy gates come in validate_case_integrity.py at Phase 4)
    grading = case.get("grading", {}) or {}
    hogan = grading.get("hogan")
    sjr = grading.get("sjr_overall")
    tier = grading.get("tier")
    if tier is not None and tier not in (1, 2, 3):
        errors.append(f"grading.tier: {tier} must be 1, 2 or 3")
    if hogan is not None and isinstance(hogan, int):
        if hogan not in range(1, 7):
            errors.append(f"grading.hogan: {hogan} outside 1-6")
        if hogan >= 4 and tier != 3:
            warnings.append(
                f"grading.hogan = {hogan} (probably preventable or worse) "
                f"but tier = {tier}; Hogan 4-6 cases should be Tier 3"
            )
    if sjr is not None and isinstance(sjr, int):
        if sjr not in range(1, 6):
            errors.append(f"grading.sjr_overall: {sjr} outside 1-5")
        if sjr <= 2 and tier != 3:
            warnings.append(
                f"grading.sjr_overall = {sjr} (poor/very poor) but tier = {tier}; "
                f"SJR 1-2 cases should be Tier 3"
            )

    return errors, warnings, all_ids


def validate_with_jsonschema(case: dict) -> list[str]:
    try:
        import jsonschema  # type: ignore
    except ImportError:
        return ["jsonschema not installed; install it or drop --strict"]
    schema = load_schema()
    validator = jsonschema.Draft7Validator(schema)
    return [
        f"{'.'.join(str(p) for p in err.absolute_path) or '<root>'}: {err.message}"
        for err in sorted(validator.iter_errors(case), key=lambda e: list(e.absolute_path))
    ]


def id_inventory(ids: dict) -> str:
    lines = []
    for coll in ("evidence", "timeline", "standards", "findings", "rca_hypotheses", "verifications", "actions", "decisions"):
        seen = ids.get(coll, set())
        if seen:
            lines.append(f"  {coll}: {len(seen)} ({', '.join(sorted(seen)[:5])}{'...' if len(seen) > 5 else ''})")
    return "\n".join(lines) or "  (none)"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("case_json")
    ap.add_argument("--strict", action="store_true", help="Use jsonschema Draft-07 for full schema validation.")
    ap.add_argument("--ids-only", action="store_true", help="Print the ID inventory and exit 0.")
    a = ap.parse_args()

    case = load_case(a.case_json)
    errors, warnings, ids = validate(case)

    if a.ids_only:
        print(f"Case {case.get('case_code', '?')} — ID inventory:")
        print(id_inventory(ids))
        return 0

    print(f"Case {case.get('case_code', '?')} (schema {case.get('schema_version', '?')})")
    print("  IDs:")
    print(id_inventory(ids))
    print()

    if a.strict:
        strict_errors = validate_with_jsonschema(case)
        for e in strict_errors:
            errors.append(f"[strict] {e}")

    if warnings:
        print(f"Warnings ({len(warnings)}):")
        for w in warnings:
            print(f"  - {w}")
        print()
    if errors:
        print(f"Errors ({len(errors)}):")
        for e in errors:
            print(f"  - {e}")
        return 1
    print("OK — no errors.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
