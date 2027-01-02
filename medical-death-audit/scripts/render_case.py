"""Render the canonical case.json into the committee brief and the dossier.

Phase 3a: one-way `case.json -> (brief.md, dossier.md)`. Slides and dataset-row
regeneration are deferred to Phase 3b and Phase 3c respectively so each
deliverable can be landed with its own tests. Both outputs are written in a
single call so the brief and the dossier can never disagree about a verdict,
a grade or a finding body — extract once, interpret once, render many times.

The dossier length is tier-adaptive:
  Tier 1 — short: Parts A (summary), C1 (clinical synopsis), E1-E2 (MCCD),
    H1 learning points, J sign-off stub. Typical ~3-5 pages printed.
  Tier 2 — full: adds B (particulars), full C (clinical course), D (analysis),
    F (grading grid + F2 for/against + F4 narrative), H (actions), I
    (compliance), annexures 1-2. Typical ~12-18 pages printed.
  Tier 3 — full + RCA: adds Part G (RCA) with the hypothesis ledger, and any
    Phase-4 items when those land. Typical ~20-35 pages printed.

Every finding is rendered as a five-component card (observation / standard /
variance / significance / conclusion) with the five-dimension classification
(evidence_status / quality / impact / confidence / priority) printed beneath.

CLI:
    python render_case.py <case.json> --out-dir <dir>
    python render_case.py <case.json> --brief <path> --dossier <path>
    python render_case.py <case.json> --dry-run       # validate + print plan
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import sys
from typing import Any

# Reuse the Phase 2 validator so render_case refuses to write anything from a
# malformed case.json. The cross-reference checks (every evidence_ref resolves,
# every action links to at least one finding) are the single most important
# guarantee of this pipeline — we never emit a deliverable that cites an ID
# that does not exist.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from case_record import load_case, validate  # noqa: E402


DOMAIN_NAMES = {
    "A": "Pre-hospital and referral",
    "B": "Triage and emergency",
    "C": "Clinical assessment and diagnosis",
    "D": "Investigations",
    "E": "Treatment and management",
    "F": "Monitoring, deterioration, escalation",
    "G": "Critical care and resuscitation",
    "H": "Surgery, anaesthesia, procedures",
    "I": "Medication safety",
    "J": "Transfusion",
    "K": "Infection prevention",
    "L": "Nursing care",
    "M": "Communication, consent, family",
    "N": "End-of-life care",
    "O": "System and resource factors",
    "P": "Documentation quality",
    "Q": "Death declaration and post-death process",
}

PHASE_LABELS = {
    "admission": "Admission and initial care",
    "ongoing": "Ongoing care",
    "procedure": "Care during procedure",
    "perioperative": "Peri-operative care",
    "end_of_life": "End-of-life care",
}

SJR_SCALE = "1 very poor · 2 poor · 3 adequate · 4 good · 5 excellent"
HOGAN_SCALE = (
    "1 definitely not preventable · 2 slight chance · 3 possibly preventable (<50%) · "
    "4 probably preventable (>50%) · 5 strong chance · 6 definitely preventable"
)
NCEPOD_SCALE = (
    "A good practice · B room for improvement in clinical care · C organisational · "
    "D both · E less than satisfactory · F insufficient data"
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _get(obj: dict, path: str, default=None):
    cur: Any = obj
    for part in path.split("."):
        if not isinstance(cur, dict):
            return default
        cur = cur.get(part)
        if cur is None:
            return default
    return cur


def _fmt_refs(refs: list[str] | None) -> str:
    if not refs:
        return ""
    return " [" + ", ".join(refs) + "]"


def _fmt_date(s: str | None) -> str:
    if not s:
        return ""
    return s.replace("T", " ")[:16]


def _title_case_manner(m: str | None) -> str:
    return m or "NR"


# ---------------------------------------------------------------------------
# Finding card — the shape the review asked for.
# ---------------------------------------------------------------------------


def render_finding_card(f: dict) -> str:
    fid = f.get("id", "?")
    dom = f.get("domain", "")
    dom_name = DOMAIN_NAMES.get(dom, "")
    summary = f.get("summary", "")
    lines = [f"#### {fid} — {summary}", ""]
    if dom:
        lines.append(f"**Domain:** {dom} · {dom_name}")
        lines.append("")

    # Five-component structure
    comp = [
        ("Observation", f.get("observation", "")),
        ("Expected standard", _standard_desc(f)),
        ("Variance", f.get("variance", "")),
        ("Clinical significance", f.get("clinical_significance", "")),
        ("Conclusion", f.get("conclusion", "")),
    ]
    for label, text in comp:
        if text:
            lines.append(f"- **{label}.** {text}")
    refs = f.get("evidence_refs") or []
    if refs:
        lines.append(f"- **Evidence:** {', '.join(refs)}")

    # Five-dimension classification
    dim_rows = [
        ("Evidence status", f.get("evidence_status", "—")),
        ("Quality of care", f.get("quality", "—")),
        ("Clinical impact", f.get("impact", "—")),
        ("Confidence", f.get("confidence", "—")),
        ("Action priority", f.get("priority", "—")),
    ]
    lines.append("")
    lines.append("| Dimension | Value |")
    lines.append("| --- | --- |")
    for label, val in dim_rows:
        lines.append(f"| {label} | {val} |")

    actions = f.get("action_refs") or []
    verifs = f.get("verification_refs") or []
    if actions:
        lines.append("")
        lines.append(f"**Linked action(s):** {', '.join(actions)}")
    if verifs:
        lines.append("")
        lines.append(f"**Blocked on verification:** {', '.join(verifs)}")
    rd = f.get("reviewer_decision")
    if rd:
        lines.append("")
        lines.append(f"**Reviewer decision:** {rd}")
    lines.append("")
    return "\n".join(lines)


def _standard_desc(f: dict) -> str:
    sid = f.get("standard_ref")
    if not sid:
        return ""
    return f"{sid} (see S-table in Annexure)"


# ---------------------------------------------------------------------------
# Brief (two-page committee handout)
# ---------------------------------------------------------------------------


def render_brief(case: dict) -> str:
    cc = case.get("case_code", "?")
    cm = case.get("case_metadata", {}) or {}
    grading = case.get("grading", {}) or {}
    findings = case.get("findings", []) or []
    actions = case.get("actions", []) or []
    mccd = case.get("mccd", {}) or {}

    tier = grading.get("tier")
    sjr = grading.get("sjr_overall")
    hogan = grading.get("hogan")
    ncepod = grading.get("ncepod")
    main_delay = grading.get("main_delay") or "NR"
    avoid = grading.get("avoidability") or ""

    top_findings = sorted(
        findings,
        key=lambda f: {"immediate": 0, "high": 1, "routine": 2, "verification_required": 3}.get(
            f.get("priority", "routine"), 2
        ),
    )[:3]
    top_actions = [a for a in actions if a.get("strength") == "strong"][:3] or actions[:3]

    out = []
    out.append(f"# Death Audit Committee Brief — Case {cc}")
    out.append("")
    out.append(
        "*Reviewer's draft for committee sign-off. Page limit: two pages. "
        "Detailed evidence, RCA and action tracker sit in the dossier.*"
    )
    out.append("")
    out.append("## Verdict at a glance")
    out.append("")
    out.append("| Item | Value |")
    out.append("| --- | --- |")
    out.append(f"| Tier | {tier if tier else 'NR'} |")
    out.append(f"| Age / Sex | {cm.get('age_years', 'NR')} / {cm.get('sex', 'NR')} |")
    out.append(f"| Department | {cm.get('department', 'NR')} |")
    out.append(f"| Length of stay | {_los_string(cm)} |")
    out.append(f"| SJR overall (1–5) | {sjr if sjr else 'NR'} |")
    out.append(f"| Hogan preventability (1–6) | {hogan if hogan else 'NR'} |")
    out.append(f"| Avoidability (Indian) | {avoid or 'NR'} |")
    out.append(f"| NCEPOD | {ncepod or 'NR'} |")
    out.append(f"| Main delay (Three Delays) | {main_delay} |")
    out.append("")

    # Clinical synopsis: if the case carries a prewritten synopsis use it;
    # otherwise compose a minimal one from comorbidities + key timeline events.
    out.append("## Clinical synopsis")
    out.append("")
    out.append(_brief_synopsis(case))
    out.append("")

    out.append("## Principal findings (top 3)")
    out.append("")
    for i, f in enumerate(top_findings, 1):
        out.append(f"{i}. **{f.get('id', '?')}** — {f.get('summary', '')}{_fmt_refs(f.get('evidence_refs'))}")
    out.append("")

    out.append("## Cause of death (corrected chain)")
    out.append("")
    out.append(_brief_mccd(mccd))
    out.append("")

    out.append("---")
    out.append("")
    out.append("## Preventability — for / against")
    out.append("")
    for_bullets = grading.get("hogan_for") or []
    ag_bullets = grading.get("hogan_against") or []
    if for_bullets or ag_bullets:
        out.append("**For preventability**")
        out.append("")
        for b in for_bullets:
            out.append(f"- {b.get('text', '')}{_fmt_refs(b.get('evidence_refs'))}")
        out.append("")
        out.append("**Against preventability**")
        out.append("")
        for b in ag_bullets:
            out.append(f"- {b.get('text', '')}{_fmt_refs(b.get('evidence_refs'))}")
        out.append("")
    else:
        out.append("*Not documented in this case.*")
        out.append("")

    out.append("## Priority actions (top 3)")
    out.append("")
    if top_actions:
        out.append("| ID | Action | Owner | Due | Strength |")
        out.append("| --- | --- | --- | --- | --- |")
        for a in top_actions:
            out.append(
                f"| {a.get('id', '?')} | {a.get('text', '')} | "
                f"{a.get('owner_role', '')} | {a.get('due', '')} | "
                f"{a.get('strength', '')} |"
            )
        out.append("")
    else:
        out.append("*No priority actions proposed.*")
        out.append("")

    verifs = case.get("verifications") or []
    if verifs:
        out.append("## Decisions required from committee")
        out.append("")
        for v in verifs:
            out.append(f"- **{v.get('id', '?')}** — {v.get('question', '')}")
        out.append("")

    out.append("---")
    out.append("")
    out.append(f"*Generated by render_case.py from {cc}.json · schema {case.get('schema_version', '?')}.*")
    out.append("")
    return "\n".join(out)


def _los_string(cm: dict) -> str:
    ad = cm.get("admission_datetime")
    dd = cm.get("death_datetime")
    if not ad or not dd:
        return "NR"
    try:
        a = _dt.datetime.fromisoformat(ad.replace("Z", "+00:00"))
        d = _dt.datetime.fromisoformat(dd.replace("Z", "+00:00"))
        delta = d - a
        days = delta.days
        hours = delta.seconds // 3600
        return f"{days} d {hours} h"
    except Exception:
        return "NR"


def _brief_synopsis(case: dict) -> str:
    cm = case.get("case_metadata", {}) or {}
    comorbs = ", ".join(cm.get("comorbidities", []) or [])
    age = cm.get("age_years", "")
    sex = cm.get("sex", "")
    dept = cm.get("department", "")
    los = _los_string(cm)
    line = (
        f"{age}-year-old {sex}, admitted to {dept}, died after {los}. "
        f"Comorbidities: {comorbs or 'NR'}."
    )
    timeline = case.get("timeline", []) or []
    key_events = [t for t in timeline if t.get("event")][:4]
    if key_events:
        ev = "; ".join(f"{_fmt_date(t.get('timestamp'))} {t.get('event', '')}" for t in key_events)
        line += " Key events: " + ev + "."
    return line


def _brief_mccd(mccd: dict) -> str:
    corr = mccd.get("corrected", {}) or {}
    cert = mccd.get("certified", {}) or {}
    icd = corr.get("icd10", {}) or {}
    line_a = corr.get("line_a") or cert.get("line_a") or "NR"
    line_underlying = corr.get("line_d") or corr.get("line_c") or corr.get("line_b") or cert.get("line_b") or "NR"
    out = [
        f"**I(a) immediate:** {line_a} ({icd.get('immediate', 'NR')})",
        f"**Underlying:** {line_underlying} ({icd.get('underlying', 'NR')})",
    ]
    if icd.get("drug_resistance"):
        out.append(f"**Drug resistance:** {icd['drug_resistance']}")
    if icd.get("external"):
        out.append(f"**External cause:** {icd['external']}")
    manner = corr.get("manner") or cert.get("manner") or "NR"
    out.append(f"**Manner of death:** {manner}")
    return "  \n".join(out)


# ---------------------------------------------------------------------------
# Dossier (tier-adaptive)
# ---------------------------------------------------------------------------


def render_dossier(case: dict) -> str:
    cc = case.get("case_code", "?")
    tier = (case.get("grading") or {}).get("tier") or 2

    out = []
    out.append(f"# Death Audit Dossier — Case {cc}")
    out.append("")
    out.append(
        f"*Tier {tier}. Generated from case.json by render_case.py. "
        f"Schema version {case.get('schema_version', '?')}.*"
    )
    out.append("")

    # Part A always present (same data as brief, but labelled A1-A4 for
    # committee-pack navigation continuity).
    out.append(render_brief(case).split("# Death Audit Committee Brief")[1].split("*Generated by")[0])
    out.append("---\n")

    if tier >= 2:
        out.append(render_part_b(case))
        out.append(render_part_c(case))
        out.append(render_part_d(case))
    out.append(render_part_e(case))

    if tier >= 2:
        out.append(render_part_f(case))

    if tier == 3:
        out.append(render_part_g(case))

    out.append(render_part_h(case))
    out.append(render_part_i(case))
    out.append(render_part_j(case))

    if tier >= 2:
        out.append(render_annex_timeline(case))
        out.append(render_annex_standards(case))

    out.append("")
    out.append(f"*End of dossier. Generated from {cc}.json.*")
    out.append("")
    return "\n".join(out)


def render_part_b(case: dict) -> str:
    cm = case.get("case_metadata", {}) or {}
    intake = case.get("intake", {}) or {}
    out = ["## PART B — Patient and admission particulars\n"]
    out.append("| Item | Value |")
    out.append("| --- | --- |")
    for k, v in (
        ("Age / Sex", f"{cm.get('age_years', 'NR')} / {cm.get('sex', 'NR')}"),
        ("District / Residence", f"{cm.get('district', 'NR')} / {cm.get('residence', 'NR')}"),
        ("Occupation", cm.get("occupation", "NR")),
        ("Marital status", cm.get("marital_status", "NR")),
        ("Insurance", cm.get("insurance", "NR")),
        ("Admission", _fmt_date(cm.get("admission_datetime"))),
        ("Death", _fmt_date(cm.get("death_datetime"))),
        ("Length of stay", _los_string(cm)),
        ("Arrival mode", cm.get("arrival_mode", "NR")),
        ("Referral source", cm.get("referral_source", "NR")),
        ("Department", cm.get("department", "NR")),
        ("Place of death", cm.get("place_of_death", "NR")),
        ("Comorbidities", ", ".join(cm.get("comorbidities", []) or []) or "NR"),
        ("Charlson index", cm.get("charlson_index", "NR")),
        ("OCR quality", intake.get("ocr_quality", "NR")),
    ):
        out.append(f"| {k} | {v} |")
    miss = intake.get("missing_sections") or []
    if miss:
        out.append("")
        out.append("**Missing record sections:** " + ", ".join(miss))
    out.append("")
    return "\n".join(out)


def render_part_c(case: dict) -> str:
    out = ["## PART C — Clinical course\n"]
    timeline = case.get("timeline", []) or []
    if not timeline:
        out.append("*No timeline entries.*\n")
        return "\n".join(out)
    out.append("### C1. Summary")
    out.append("")
    out.append(_brief_synopsis(case))
    out.append("")
    out.append("### C2. Key events")
    out.append("")
    out.append("| Time | Event | Actor role | Phase | Evidence |")
    out.append("| --- | --- | --- | --- | --- |")
    for t in timeline:
        out.append(
            f"| {_fmt_date(t.get('timestamp'))} | {t.get('event', '')} | "
            f"{t.get('actor_role', '')} | {t.get('phase', '')} | "
            f"{', '.join(t.get('evidence_refs', []) or [])} |"
        )
    out.append("")
    return "\n".join(out)


def render_part_d(case: dict) -> str:
    grading = case.get("grading", {}) or {}
    findings = case.get("findings", []) or []
    out = ["## PART D — Analysis\n"]
    out.append("### D1. Three Delays")
    out.append("")
    out.append(f"**Main delay:** {grading.get('main_delay', 'NR')}")
    out.append("")

    # Group findings by domain
    by_domain: dict[str, list[dict]] = {}
    for f in findings:
        dom = f.get("domain", "?")
        by_domain.setdefault(dom, []).append(f)

    if by_domain:
        out.append("### D2. Findings grouped by domain")
        out.append("")
        for dom in sorted(by_domain.keys()):
            out.append(f"#### Domain {dom} — {DOMAIN_NAMES.get(dom, '')}")
            out.append("")
            for f in by_domain[dom]:
                out.append(render_finding_card(f))
    return "\n".join(out)


def render_part_e(case: dict) -> str:
    mccd = case.get("mccd", {}) or {}
    cert = mccd.get("certified", {}) or {}
    corr = mccd.get("corrected", {}) or {}
    adj = mccd.get("adjudicated", {}) or {}
    out = ["## PART E — Cause of death, certification, medicolegal process\n"]
    out.append("### E1. MCCD — certified, corrected, (adjudicated)")
    out.append("")
    out.append("| Line | As certified | Reviewer's corrected | Adjudicated |")
    out.append("| --- | --- | --- | --- |")
    for line in ("line_a", "line_b", "line_c", "line_d", "part_ii"):
        label = {"line_a": "I(a)", "line_b": "I(b)", "line_c": "I(c)", "line_d": "I(d)", "part_ii": "II"}[line]
        out.append(
            f"| {label} | {cert.get(line, '') or '—'} | "
            f"{corr.get(line, '') or '—'} | {adj.get(line, '') or '—'} |"
        )
    out.append(
        f"| Manner | {_title_case_manner(cert.get('manner'))} | "
        f"{_title_case_manner(corr.get('manner'))} | {_title_case_manner(adj.get('manner')) if adj else '—'} |"
    )
    out.append("")
    reasons = corr.get("change_reasons") or []
    if reasons:
        out.append("**Reasons for correction:**")
        out.append("")
        for r in reasons:
            out.append(f"- Line {r.get('line', '?')}: {r.get('reason', '')}{_fmt_refs(r.get('evidence_refs'))}")
        out.append("")

    out.append("### E2. MCCD quality")
    out.append("")
    errs = cert.get("error_types") or []
    if errs:
        out.append("**Errors detected on the certified chain (NCHS codes per framework §8.2):**")
        out.append("")
        for e in errs:
            out.append(f"- {e}")
        out.append("")
    else:
        out.append("*No MCCD errors detected on the certified chain.*")
        out.append("")

    icd = corr.get("icd10", {}) or {}
    if any(icd.values()):
        out.append("**Reviewer-corrected ICD-10:**")
        out.append("")
        for k, label in (
            ("immediate", "Immediate"),
            ("underlying", "Underlying"),
            ("drug_resistance", "Drug resistance"),
            ("external", "External cause"),
        ):
            if icd.get(k):
                out.append(f"- {label}: {icd[k]}")
        if icd.get("contributory"):
            out.append(f"- Contributory: {', '.join(icd['contributory'])}")
        out.append("")
    return "\n".join(out)


def render_part_f(case: dict) -> str:
    grading = case.get("grading", {}) or {}
    phases = grading.get("sjr_phases") or {}
    out = ["## PART F — Grading\n"]
    out.append("### F1. Structured Judgement Review by phase")
    out.append("")
    out.append("| Phase | Score | Explicit judgement | Evidence |")
    out.append("| --- | --- | --- | --- |")
    for key in ("admission", "ongoing", "procedure", "perioperative", "end_of_life"):
        p = phases.get(key, {}) or {}
        score = p.get("score")
        if score is None:
            score_s = "NA — " + (p.get("reason_if_na") or "not applicable")
        else:
            score_s = str(score)
        judgement = p.get("judgement", "")
        refs = ", ".join(p.get("evidence_refs", []) or [])
        out.append(f"| {PHASE_LABELS[key]} | {score_s} | {judgement} | {refs} |")
    sjr_overall = grading.get("sjr_overall")
    out.append(f"| **Overall** | **{sjr_overall if sjr_overall else 'NR'}** | | |")
    out.append("")
    out.append(f"*SJR scale: {SJR_SCALE}.*")
    out.append("")

    out.append("### F2. Hogan preventability — for / against")
    out.append("")
    for_bullets = grading.get("hogan_for") or []
    ag_bullets = grading.get("hogan_against") or []
    out.append("| For preventability | Against preventability |")
    out.append("| --- | --- |")
    for i in range(max(len(for_bullets), len(ag_bullets))):
        l = for_bullets[i].get("text", "") + _fmt_refs(for_bullets[i].get("evidence_refs")) if i < len(for_bullets) else ""
        r = ag_bullets[i].get("text", "") + _fmt_refs(ag_bullets[i].get("evidence_refs")) if i < len(ag_bullets) else ""
        out.append(f"| {l} | {r} |")
    out.append("")
    hogan = grading.get("hogan")
    out.append(f"**Hogan preventability:** {hogan if hogan else 'NR'} · *{HOGAN_SCALE}.*")
    out.append(f"**Avoidability (Indian):** {grading.get('avoidability', 'NR')}.")
    out.append(f"**NCEPOD:** {grading.get('ncepod', 'NR')} · *{NCEPOD_SCALE}.*")
    out.append("")
    return "\n".join(out)


def render_part_g(case: dict) -> str:
    rcas = case.get("rca_hypotheses") or []
    out = ["## PART G — Root cause analysis (Tier 3)\n"]
    if not rcas:
        out.append("*No RCA hypotheses recorded.*\n")
        return "\n".join(out)
    out.append("| ID | Statement | Category | Status | Supports findings | Evidence |")
    out.append("| --- | --- | --- | --- | --- | --- |")
    for r in rcas:
        out.append(
            f"| {r.get('id', '?')} | {r.get('statement', '')} | "
            f"{r.get('category', '')} | {r.get('status', '')} | "
            f"{', '.join(r.get('supports_findings', []) or [])} | "
            f"{', '.join(r.get('evidence_refs', []) or [])} |"
        )
    out.append("")
    out.append(
        "*Status values: `established` = direct documentary evidence · `supported` = multiple "
        "observations align · `hypothesised` = plausible, needs investigation · `disputed` = "
        "reviewers or unit disagree · `excluded` = evidence does not support. "
        "Claude must never promote `hypothesised` to `established` without new evidence.*"
    )
    out.append("")
    return "\n".join(out)


def render_part_h(case: dict) -> str:
    actions = case.get("actions") or []
    out = ["## PART H — Recommendations and Action Taken Report\n"]
    if not actions:
        out.append("*No actions proposed.*\n")
        return "\n".join(out)
    out.append("| ID | Action | Owner (role) | Due | Strength | Status | Outcome measure | Findings addressed |")
    out.append("| --- | --- | --- | --- | --- | --- | --- | --- |")
    for a in actions:
        out.append(
            f"| {a.get('id', '?')} | {a.get('text', '')} | "
            f"{a.get('owner_role', '')} | {a.get('due', '')} | "
            f"{a.get('strength', '')} | {a.get('status', 'proposed')} | "
            f"{a.get('outcome_measure', '')} | "
            f"{', '.join(a.get('findings_addressed', []) or [])} |"
        )
    out.append("")
    return "\n".join(out)


def render_part_i(case: dict) -> str:
    mccd = case.get("mccd", {}) or {}
    cert = mccd.get("certified", {}) or {}
    out = ["## PART I — Reporting and compliance checklist\n"]
    out.append("| Item | Status |")
    out.append("| --- | --- |")
    out.append(f"| MCCD certified by role | {cert.get('certified_by_role', 'NR')} |")
    out.append(f"| MCCD certified on | {_fmt_date(cert.get('certified_on'))} |")
    out.append(f"| Sent to Registrar on | {_fmt_date(cert.get('sent_to_registrar_on')) or 'Not documented'} |")
    out.append("")
    return "\n".join(out)


def render_part_j(case: dict) -> str:
    gov = case.get("governance", {}) or {}
    verifs = case.get("verifications") or []
    out = ["## PART J — Verification, treating-unit response, sign-off\n"]
    if verifs:
        out.append("### J1. Verification queue")
        out.append("")
        out.append("| ID | Question | Blocks | Answer | Answered on | By role |")
        out.append("| --- | --- | --- | --- | --- | --- |")
        for v in verifs:
            out.append(
                f"| {v.get('id', '?')} | {v.get('question', '')} | "
                f"{', '.join(v.get('blocks_findings', []) or [])} | "
                f"{v.get('answer', '')} | {v.get('answered_on', '')} | "
                f"{v.get('answered_by_role', '')} |"
            )
        out.append("")
    reviewers = gov.get("reviewers") or []
    if reviewers:
        out.append("### J3. Reviewer agreement")
        out.append("")
        out.append("| Reviewer role | Agreement | Note |")
        out.append("| --- | --- | --- |")
        for r in reviewers:
            out.append(f"| {r.get('role', '')} | {r.get('agreement', '')} | {r.get('note', '')} |")
        out.append("")
    revs = gov.get("revisions") or []
    if revs:
        out.append("### J4. Revision history")
        out.append("")
        out.append("| No. | Date | Summary | Requested by role | Deliverables regenerated |")
        out.append("| --- | --- | --- | --- | --- |")
        for rv in revs:
            out.append(
                f"| {rv.get('revision_no', '?')} | {rv.get('date', '')} | "
                f"{rv.get('summary', '')} | {rv.get('requested_by_role', '')} | "
                f"{', '.join(rv.get('deliverables_regenerated', []) or [])} |"
            )
        out.append("")
    return "\n".join(out)


def render_annex_timeline(case: dict) -> str:
    timeline = case.get("timeline", []) or []
    out = ["## Annexure 1 — Full timeline\n"]
    if not timeline:
        out.append("*No timeline entries.*\n")
        return "\n".join(out)
    out.append("| ID | Time | Event | Kind | Actor role | Phase | Evidence |")
    out.append("| --- | --- | --- | --- | --- | --- | --- |")
    for t in timeline:
        out.append(
            f"| {t.get('id', '?')} | {_fmt_date(t.get('timestamp'))} | "
            f"{t.get('event', '')} | {t.get('timestamp_kind', '')} | "
            f"{t.get('actor_role', '')} | {t.get('phase', '')} | "
            f"{', '.join(t.get('evidence_refs', []) or [])} |"
        )
    out.append("")
    return "\n".join(out)


def render_annex_standards(case: dict) -> str:
    standards = case.get("standards", []) or []
    out = ["## Annexure — Standards cited in this case (S-table)\n"]
    if not standards:
        out.append("*No standards pinned.*\n")
        return "\n".join(out)
    out.append("| ID | Standard | Threshold | Source | Verified on | Tier applied |")
    out.append("| --- | --- | --- | --- | --- | --- |")
    for s in standards:
        out.append(
            f"| {s.get('id', '?')} | {s.get('name', '')} | "
            f"{s.get('threshold', '')} | {s.get('source', '')} | "
            f"{s.get('verified_on', '')} | {s.get('tier', '')} |"
        )
    out.append("")
    return "\n".join(out)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("case_json")
    ap.add_argument("--out-dir", help="Write <case>-brief.md and <case>-dossier.md here.")
    ap.add_argument("--brief", help="Explicit path for the brief output.")
    ap.add_argument("--dossier", help="Explicit path for the dossier output.")
    ap.add_argument("--dry-run", action="store_true", help="Validate the case and print what would be written; write nothing.")
    a = ap.parse_args()

    case = load_case(a.case_json)
    errors, warnings, _ = validate(case)
    if errors:
        print("Refusing to render: case has validation errors.", file=sys.stderr)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
        return 1
    if warnings:
        print(f"Validation warnings ({len(warnings)}):", file=sys.stderr)
        for w in warnings:
            print(f"  - {w}", file=sys.stderr)

    cc = case.get("case_code", "case")
    brief_path = a.brief
    dossier_path = a.dossier
    if not (brief_path or dossier_path):
        if not a.out_dir:
            sys.exit("Need --out-dir, or --brief and --dossier, or --dry-run.")
        os.makedirs(a.out_dir, exist_ok=True)
        brief_path = os.path.join(a.out_dir, f"{cc}-brief.md")
        dossier_path = os.path.join(a.out_dir, f"{cc}-dossier.md")

    brief_md = render_brief(case)
    dossier_md = render_dossier(case)

    if a.dry_run:
        print(f"Would write: {brief_path} ({len(brief_md)} chars)")
        print(f"Would write: {dossier_path} ({len(dossier_md)} chars)")
        return 0

    with open(brief_path, "w", encoding="utf-8") as f:
        f.write(brief_md)
    with open(dossier_path, "w", encoding="utf-8") as f:
        f.write(dossier_md)
    print(f"Wrote {brief_path}")
    print(f"Wrote {dossier_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
