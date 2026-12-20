#!/usr/bin/env python3
"""Remove patient identifiers from OCR'd case sheet markdown before analysis.

Usage:
    python deidentify.py 2026-12-04_casesheet_OCR.md [--out 2026-12-04_casesheet_DEID.md] [--names "Name1,Name2"]

Removes: patient and relative names in labelled fields (Name, S/o, W/o, D/o, father,
husband, attender, informant), names given with --names, IP/OP/MRD/MLC/UHID numbers,
Aadhaar, phone and mobile numbers, insurance and ration card numbers, e-mail addresses,
street addresses (keeping the district) and PIN codes.
Keeps: age, sex, district, dates, clinical content, staff designations. "c/o" and "k/c/o"
(complaining of, known case of) are clinical and never treated as names.

Writes the redacted file and prints a log of what kind of identifier was removed on which
line. The log never shows the removed values. Pattern matching misses some identifiers
(handwritten names in free text, unusual formats): always skim the output before sharing.
This supports, but does not replace, the hospital's duties under the Digital Personal Data
Protection Act 2023 and its own confidentiality rules.
"""
import argparse
import os
import re
import sys

LABEL_NAME = re.compile(
    r"(?im)(?P<pre>\b(?:(?:patient'?s? name|name of (?:the )?patient|name|father'?s? name|husband'?s? name|mother'?s? name|"
    r"attender(?:'s)? name|informant|relative'?s? name|guardian)\s*[:.\-]\s*|(?<![a-z/])(?:s/o|w/o|d/o|son of|wife of|daughter of)\s*[:.\-]?\s*))"
    r"(?P<val>[^|\n,;]*?)(?=\s{2,}|\s*[|,;]|\s+(?:age|sex|ip|op|uhid|ph|mob)\b|$)")
NUMBER_FIELDS = re.compile(
    r"(?i)\b(?P<lab>IP\s*No\.?|I\.P\.?\s*No\.?|OP\s*No\.?|O\.P\.?\s*No\.?|UHID|MRD\s*No\.?|MR\s*No\.?|CR\s*No\.?|"
    r"MLC\s*No\.?|A\.?R\.?\s*No\.?|Reg(?:istration)?\.?\s*No\.?\s*(?=\s*[:.]?\s*\d)|Card\s*No\.?|CMCHIS(?:\s*card)?(?:\s*No\.?)?|"
    r"PMJAY\s*(?:ID|No\.?)|Ration\s*card(?:\s*No\.?)?|Policy\s*No\.?|Aadhaa?r(?:\s*No\.?)?)\s*[:.\-]?\s*(?P<val>[A-Za-z0-9/\- ]{3,24}?\d[A-Za-z0-9/\-]*)")
AADHAAR = re.compile(r"(?<!\d)\d{4}[ -]?\d{4}[ -]?\d{4}(?!\d)")
PHONE = re.compile(r"(?<![\d/])(?:\+?91[ -]?|0)?[6-9]\d{4}[ -]?\d{5}(?![\d/])")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
ADDRESS = re.compile(r"(?im)^(?P<pre>[^\n]*?\baddress\s*[:.\-]\s*)(?P<val>[^\n|]*)")
# Only labelled PIN codes: a bare 6-digit number may be a lab value (platelets 620000).
PIN = re.compile(r"(?i)\bpin(?:\s*code)?\s*[:.\-]?\s*\d{3}\s?\d{3}\b")
DISTRICT = re.compile(r"(?i)\b([A-Z][a-zA-Z]+)\s*(?:Dt\.?|Dist\.?|District)\b")


def redact(text, names):
    log = []
    lines = text.split("\n")  # a trailing \r on CRLF files is kept with each line
    out = []
    for n, line in enumerate(lines, start=1):
        orig = line
        def note(kind):
            log.append((n, kind))

        m = ADDRESS.search(line)
        if m and m.group("val").strip() and not m.group("val").strip().startswith("["):
            dist = DISTRICT.search(m.group("val"))
            keep = f" (district: {dist.group(1)})" if dist else ""
            line = line[:m.start("val")] + "[ADDRESS REMOVED]" + keep + line[m.end("val"):]
            note("address")
        for m in reversed(list(LABEL_NAME.finditer(line))):
            v = m.group("val").strip()
            if v and not v.startswith("[") and re.search(r"[A-Za-z]{2,}", v):
                line = line[:m.start("val")] + "[NAME REMOVED]" + line[m.end("val"):]
                note("name (labelled field)")
        for nm in names:
            if nm and re.search(re.escape(nm), line, flags=re.I):
                line = re.sub(re.escape(nm), "[NAME REMOVED]", line, flags=re.I)
                note("name (from --names)")

        def num_sub(m):
            note(f"number field ({re.sub(r'[^A-Za-z]', '', m.group('lab'))[:10] or 'id'})")
            return m.group(0)[: m.start("val") - m.start(0)] + "[ID REMOVED]"
        new, k = AADHAAR.subn("[ID REMOVED]", line)
        if k:
            line = new
            note("Aadhaar-like 12-digit number")
        line = NUMBER_FIELDS.sub(lambda m: m.group(0) if "[ID REMOVED]" in m.group("val") else num_sub(m), line)
        for rx, kind, rep in ((EMAIL, "e-mail", "[EMAIL REMOVED]"),
                              (PHONE, "phone number", "[PHONE REMOVED]"), (PIN, "PIN code", "[PIN REMOVED]")):
            new, k = rx.subn(rep, line)
            if k:
                line = new
                note(kind)
        out.append(line)
    return "\n".join(out), log


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("--out")
    ap.add_argument("--names", default="", help="comma-separated names to remove wherever they appear")
    a = ap.parse_args()
    out = a.out or re.sub(r"(_OCR)?\.md$", "", a.input) + "_DEID.md"
    with open(a.input, encoding="utf-8", newline="") as f:
        text = f.read()
    red, log = redact(text, [x.strip() for x in a.names.split(",") if x.strip()])
    with open(out, "w", encoding="utf-8", newline="") as f:
        f.write(red)
    print(f"De-identified file: {out}")
    print(f"Identifiers removed: {len(log)}")
    for n, kind in log:
        print(f"  line {n}: {kind}")
    print("Skim the output for names in free text before sharing or analysis.")


if __name__ == "__main__":
    main()
