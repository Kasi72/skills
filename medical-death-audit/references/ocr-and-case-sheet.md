# OCR'd case sheets: structure, pitfalls, capture protocol

## 1. Expected sections of a government hospital case sheet

Use this as the Step 0 intake checklist. Mark each Present / Partial / Absent, with page numbers.

| # | Section | What to extract |
| --- | --- | --- |
| 1 | Front sheet / admission record | Unit, ward, date-time of admission, MLC no., provisional and final diagnosis, outcome, date-time of death |
| 2 | Casualty / ED record, triage slip | Arrival time, triage colour, first vitals, first treatment, time seen |
| 3 | Referral slip | Referring facility, diagnosis, treatment given, time |
| 4 | Admission notes (history, examination) | Clerking time, seniority, differentials, plan |
| 5 | Progress notes (daily, night, ward round) | Each review: date, time, author grade, vitals, assessment, plan |
| 6 | Doctor's orders / treatment chart | Drugs, doses, routes, start/stop times, verbal orders |
| 7 | Drug administration record (nursing) | Given / not given / time — compare with orders |
| 8 | Nursing notes and TPR / vitals chart | Vitals frequency, NEWS-type triggers, intimation to doctor times |
| 9 | Input-output chart | Fluid balance, urine output |
| 10 | ICU / HDU flow sheet, ventilator chart | Settings, ABG, vasopressors, sedation |
| 11 | Investigation reports | Date-time of sample and report; critical values |
| 12 | Imaging reports | Requested vs reported times |
| 13 | Cross-referral notes | Requested vs seen times, advice |
| 14 | Consent forms (general, high-risk, procedure, anaesthesia, blood, refusal/LAMA, DNAR) | Signatures, witness, language, date-time |
| 15 | PAC, anaesthesia record, OT notes, WHO checklist | ASA, events, blood loss, checklist completeness |
| 16 | Blood transfusion record | Component, bags, start/end, reactions |
| 17 | Code blue / CPR record | Times, rhythm, drugs, shocks, duration |
| 18 | Death summary / death note | Course, declared by, time, cause |
| 19 | MCCD (Form 4) copy | Part I a–d, Part II, intervals, manner |
| 20 | MLC / police intimation, inquest, PM request and report | Dates, numbers (do not repeat identifiers), findings |
| 21 | Body handover record | Time, receiver |

## 2. Common abbreviations (Tamil Nadu / Indian government hospitals)

c/o complaints of · h/o history of · k/c/o known case of · s/p status post · O/E on examination · PR pulse rate · BP · RR · SpO2 · GRBS random glucose (glucometer) · CBG · GCS · P/A per abdomen · CVS · RS · CNS · B/L bilateral · NAD no abnormality detected · Inj. injection · T. / Tab. tablet · Syp. syrup · IVF IV fluids · NS normal saline · RL Ringer lactate · DNS dextrose-normal saline · OD / BD / TDS / QID / HS / SOS / STAT · NBM nil by mouth · RT Ryle's tube · FC Foley catheter · ICD intercostal drain · ET / ETT endotracheal tube · NIV · MV mechanical ventilation · CPR · DC shock · ROSC · ABG · RFT · LFT · CBC · PT/INR · USG · CECT · NCCT · ECHO · ECG · CXR · MLC medicolegal case · LAMA left against medical advice · DAMA · DNR/DNAR · PG postgraduate · AP Assistant Professor · CMO casualty medical officer · SN staff nurse · DOA / BD brought dead · OP poisoning organophosphorus poisoning · ASV anti-snake venom · CMCHIS Chief Minister's insurance scheme.

When an abbreviation is ambiguous (e.g., "PE" = pulmonary embolism / pleural effusion / per examination), resolve from context and note the ambiguity if it matters.

## 3. OCR error patterns to watch

- **Digits:** 0↔O, 1↔l↔I↔7, 5↔S, 8↔B, 2↔Z, 6↔b. Check doses and times against plausibility (e.g., "Inj. KCl 4O mEq" = 40; "BP 9O/6O").
- **Decimal points lost:** "0.5 mg" → "05 mg" or "5 mg" — a 10× error. Never accept an implausible dose without flagging it as possibly OCR.
- **Units:** mg vs mcg (µ often lost), ml vs mg, U (units) misread as 0.
- **Times:** 24-h vs 12-h mixing; "a.m./p.m." dropped; date formats DD/MM vs MM/DD — Indian records use DD/MM/YY.
- **Handwriting:** progress notes often partially illegible; tick marks and arrows (↑ ↓) lost; struck-out text may appear as normal text — watch for contradictory adjacent entries.
- **Tables:** TPR and drug charts lose their grid; values shift columns. Re-align by date-time headers; if alignment is uncertain, say so.
- **Tamil text:** consent forms and family statements may be in Tamil; OCR may garble it. Report what is legible and flag the rest. Do not guess the content of a consent.
- **Signatures and stamps:** usually unreadable; record only "signed / unsigned / stamp present".
- **Page order:** photos may be out of order; use dates, times and page headers to re-sequence.

## 4. Handling uncertainty

- Tag every uncertain value: `[uncertain OCR: "4O" read as 40]`, `[illegible]`, `[page missing?]`.
- If a key judgement (e.g., delayed antibiotic) depends on an uncertain time, say so in the finding and add it to the verification checklist.
- Prefer "the record does not show X" over "X was not done".

## 5. Capture protocol to recommend to the user

Better input gives a better audit. Suggest this once, briefly, if input quality is poor:

1. **De-identify first:** cover or crop patient name, IP/OP number, address, phone, Aadhaar before photographing, or redact in the markdown. Write the audit case code (e.g., 2026-12-07) on a slip in the first photo.
2. **One page per photo**, flat, well lit, no shadow, all four edges visible, phone parallel to page. Include the back of each sheet if written on.
3. **Keep original order**; name files `CASECODE_p001.jpg` onward.
4. **OCR** with a handwriting-capable engine; keep one markdown file per case with a page marker before each page: `--- Page 7 ---`.
5. **Keep charts as tables** if the OCR tool supports tables; otherwise photograph TPR/drug charts at higher resolution.
6. **Add a header** at the top of the markdown: case code, unit, ward type, age band, sex, date of death (no names).
