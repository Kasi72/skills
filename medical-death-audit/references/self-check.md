# Self-check before the draft is final

Run this after writing the report and before handing it over. An audit that overstates a finding can wrongly blame a team; one that understates hides a system failure. Read the draft as a sceptical second reviewer would, change what fails, and record the result in Part J1.

## 1. Every finding has evidence

For each principal finding (A3), each gap paragraph (D2) and each grade justification (F):
- Is there a page citation? If not, find it or remove the claim.
- Does the cited page say what the report says? Re-read it. OCR errors in times, doses and GCS are the commonest source of a wrong finding.
- Does the finding depend on a missing page, an illegible value or an "ND" item? Then say so in the finding and list it in J1.

## 2. Hindsight and outcome bias

For each judgement that care fell below standard, answer in one line:
- What did the team know at that moment? (Not what the CT or autopsy later showed.)
- Would a reasonable clinician at this grade, in this hospital, with these resources, have done differently?
- Am I judging harder because the patient died? Ask: would I write the same sentence if the patient had survived?

Rewrite any judgement that only holds with information that came later.

## 3. Attribution

- Every problem is attributed to a role or a system, never a person. No blame words (negligent, careless, failed to bother).
- For each individual-level finding (a decision by one clinician), check whether a system made it likely (no protocol, no senior cover, no equipment, workload). If so, the system cause leads.
- System problems that the treating team could not control are named as such and not counted against the team.

## 4. Calibration of grades

- **Avoidability / Hogan.** Write the strongest argument for a grade one step lower and one step higher. Keep the grade whose argument wins; put the other in "Points for committee decision".
- **Base rate.** Most deaths in a tertiary government hospital are not avoidable. If this batch has more than about a third graded avoidable, re-read the avoidable cases for inflation.
- **Consistency.** SJR 1–2 or Hogan 4–6 → Tier 3. NCEPOD A cannot sit with an avoidable death. The main delay matches the phase where the biggest gap was found. (`validate_dataset.py` checks the coded versions of these.)
- **Thin evidence.** If key pages are missing, prefer NCEPOD F and say why, rather than guessing a grade.

## 5. Confidence rating for each principal finding

Add a confidence tag to each finding in Part A3:

| Confidence | Use when |
| --- | --- |
| **High** | Directly documented on legible pages; timing and content unambiguous |
| **Moderate** | Documented, but depends on an interpretation, an uncertain OCR value or an absence that could be a missing page |
| **Low** | Inferred from gaps or from indirect evidence; needs confirmation from staff or records before action |

A finding rated Low is not used to justify an avoidability grade on its own, and is listed in J1 and in the RCA questions (G5).

## 6. Standards cited

- Each "standard" in C3 and D2 comes from `references/standards.md` or a named institutional protocol, at the version in force at the time of care.
- No standard is stricter than the cited source.

## 7. Confidentiality and tone

- No names, IP/MLC numbers, phone numbers or addresses anywhere in the report, slides or dataset.
- The report reads as a peer review for learning: factual, specific, without sarcasm or emphasis that signals blame.
- Medicolegal matters are flagged for the Medical Superintendent and Forensic Medicine, without a legal opinion.

## 8. Record

In Part J1, add one line: "Self-check done: [n] findings re-verified; [changes made]; findings with moderate/low confidence: [list]."
