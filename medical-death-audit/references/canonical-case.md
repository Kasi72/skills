# Canonical case record — design

The canonical case (`case.json`, validated by `schemas/case.schema.json`) is the V5 single source of truth for one audited death. Every substantive claim about the case — what happened, what went wrong, what the reviewer recommends, what the committee decided — lives there, under a permanent identifier. The committee brief, the dossier, the slide deck, the monthly dataset row and the action register are, from Phase 3 onwards, generated from `case.json`. Today (Phase 2) only the schema and the tooling exist; the markdown workflow continues to drive deliverables, while `case.json` can be produced as a parallel record that will become canonical once Phase 3 lands.

## Why this exists

The architectural review identified one dominant weakness: Claude is responsible for maintaining consistency across six or seven independently written outputs (brief, dossier, slides, CSV row, action register, monthly summary). When a grade is revised, a finding is withdrawn or a reviewer corrects a standard at the mortality meeting, every output has to be hand-revised in step. That burden is out of scope for a language model — the failure mode is silent drift, not a detectable crash, so the audit erodes over months without anyone noticing.

The canonical case moves the responsibility to deterministic software. Generation is a one-way function: `case.json → (brief, dossier, slides, row, action register)`. There is no path back. A revision edits the JSON, which emits a new set of deliverables atomically. Drift cannot happen.

## The seven ID families

A readable case needs stable handles. Eight prefixes cover every durable thing in the audit:

| Prefix | Meaning | Where created | Example |
| --- | --- | --- | --- |
| `E001` | Evidence — an atomic source observation taken verbatim from the case sheet | Step 1, record reconstruction | `E003` Patient arrived 08:10, p.3 casualty register |
| `T001` | Timeline event — reconstructed chronology entry, each citing its evidence | Step 2, timeline build | `T014` 10:45, CBNAAT result reviewed by PG, `evidence_refs: [E017]` |
| `S001` | Standard — the benchmark this case is judged against, pinned at the version audited | Step 7, grading | `S002` Senior bedside review ≤1 h when NEWS2 ≥7, RCP 2017 |
| `F001` | Finding — an audit judgement with its five components (observation, standard, variance, significance, conclusion) and its five dimensions (evidence / quality / impact / confidence / priority) | Step 4 (domain review) and Step 7 (grading) | `F007` Delayed senior bedside review, domain B |
| `R001` | RCA hypothesis — a contributory factor with an explicit status: established / supported / hypothesised / disputed / excluded | Step 8, Tier 3 only | `R003` "ICU blanket TB exclusion policy", status: established |
| `V001` | Verification question — something the reviewer cannot confirm from the record, blocking a finding until faculty or the unit answers | Step 10 self-check; Part J1 of the report | `V002` "Is the ICU's infection-control TB refusal a documented local policy?" |
| `A001` | Action — a SMART corrective step with owner (role, never a name), due date, strength, effectiveness measure | Step 9 | `A003` Infection-control leaflet at every notifiable-disease death |
| `D001` | Decision — a binding committee decision taken at the mortality meeting | Committee sign-off | `D001` Grade confirmed SJR 2, Hogan 4, NCEPOD D |

IDs are permanent within a case. If an evidence entry turns out wrong, its reliability flips to `conflicting` and a new `E-xxx` is added citing the disagreement. The original never disappears, because findings cited by `evidence_refs: [E017]` in any revision of the dossier must still resolve.

IDs are monotonic but not necessarily contiguous (`E001, E002, E005` is fine if `E003` and `E004` were dropped at review). They are per-case, not per-institution — `E001` in `TB-2027-001.json` and `E001` in `TB-2027-002.json` are unrelated.

## The five-component finding structure

Every finding follows the same shape, enforced by the schema:

1. `observation` — what the clinical record actually establishes.
2. `standard_ref` + the phrase expressing `variance` — what the benchmark says, and whether the observed care met it.
3. `clinical_significance` — whether the variance plausibly affected the outcome, with competing explanations acknowledged.
4. `conclusion` — the audit judgement in one sentence.
5. `confidence` — high / moderate / low, reflecting the strength of the evidence chain.

This prevents the most common failure mode in AI-generated audit prose: a long narrative that describes an apparent deficiency but never establishes clinical significance. The validator in Phase 4 will refuse a finding that has `quality = not_met` but no `clinical_significance` paragraph.

## The five-dimension classification

The review critiqued the current framework for collapsing distinct concepts into one label. Every finding now carries five independent classifications:

| Dimension | Values | Purpose |
| --- | --- | --- |
| `evidence_status` | documented / inferred / conflicting / unavailable | How solid the underlying source is. |
| `quality` | met / partly_met / not_met / not_assessable / not_applicable | Did the care meet the standard? |
| `impact` | substantial / possible / minimal / none_established / indeterminate | Did the variance plausibly affect the death? |
| `confidence` | high / moderate / low | Reviewer's confidence in the judgement. |
| `priority` | immediate / high / routine / verification_required | Urgency of acting, regardless of whether contribution to this specific death is established. |

An urgent system-safety problem may warrant `priority: immediate` even when `impact: none_established`. A missing family-communication note is `evidence_status: unavailable` and `quality: not_assessable`, not `quality: not_met`.

## Certified vs corrected vs adjudicated MCCD

Three parallel chains live under `mccd`:

- `mccd.certified` — the MCCD exactly as the attending doctor wrote it. This is what the institution's MCCD-accuracy run chart scores.
- `mccd.corrected` — the reviewer's alternative, with the clinical rationale and the ICD-10 codes (immediate, underlying, contributory, drug-resistance U-chapter, external V/W/X/Y).
- `mccd.adjudicated` — the final cause of death as confirmed by the authorised committee / clinician after adjudication. Empty until Phase 4 is in place.

Statistics aggregate errors from `mccd.certified.error_types`. Cause-of-death distributions aggregate from `mccd.corrected.icd10` (or `adjudicated`, when present).

## Governance and revisions

Revisions are first-class: `governance.revisions[]` names what changed, who requested it (role, not person), and which deliverables were regenerated. Every revision also ships a new set of deliverables atomically from the same JSON — there is no such thing as "the brief was updated but the slides were not".

A reviewer's agreement is tracked per-reviewer, with values `agree / agree_with_reservation / disagree / not_yet`. The skill's self-check rule at Step 10 requires that no dossier be distributed while any mandatory reviewer sits at `not_yet`.

## What Phase 2 ships vs what waits

This commit ships:

- `schemas/case.schema.json` — the JSON Schema (draft-07).
- `schemas/case.example.json` — the worked example for the TB-2027-002 mock case, showing every ID family in use.
- `scripts/case_record.py` — stdlib loader and validator with cross-reference checks; `--strict` delegates to `jsonschema` when present.
- `scripts/case_from_csv.py` — one-way CSV → JSON stub migrator for historical rows.
- This design document.

This commit does **not** yet ship:

- Regeneration of the brief, dossier, slides or dataset row from `case.json`. The existing markdown templates remain the primary production path. `case.json` is a parallel record that will become canonical in Phase 3.
- The hyper-coherence validator (`validate_case_integrity.py`) — Phase 4.
- The ID minting pass on the existing markdown templates — Phase 3 will add `<!-- ref:E003 -->` style anchors so the markdown and JSON stay in sync.

## How to produce a `case.json` today

1. Complete the audit using the existing markdown workflow. Save the dossier as `<case>-dossier.md` and the dataset row as usual.
2. `python scripts/case_from_csv.py deaths_dataset.csv --case-code <CASE> --out <CASE>.json`. The stub carries case_metadata, MCCD and grading numbers; evidence[], timeline[] and findings[] are empty.
3. By hand (or with a later Phase-3 tool), lift the evidence citations from the dossier into `evidence[]`, then the timeline into `timeline[]`, then the findings into `findings[]` keeping the `[p.14]` citations as `evidence_refs`.
4. `python scripts/case_record.py <CASE>.json` validates. `--strict` runs full JSON Schema validation if `jsonschema` is installed (`pip install jsonschema`).

Even without Phase 3, a populated `case.json` is valuable on its own: it is the only format in which the same audit can be replayed, diffed across revisions or combined into institution-level analytics with the guarantees the review asks for — extract once, interpret once, validate once, render many times.
