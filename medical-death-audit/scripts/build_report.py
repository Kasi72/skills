#!/usr/bin/env python3
"""Turn audit markdown (case report, monthly summary, statistical report, end-to-end
audit) into a professionally formatted A4 Word document, and optionally PDF.

Usage:
    python build_report.py 2026-12-04-audit.md --out 2026-12-04-audit.docx --profile report-profile.json --pdf
    python build_report.py part1.md part2.md --out combined.docx --institution "Government Medical College, <town>"

The profile (JSON, template in assets/report-profile-template.json) sets the institution
header, auditor byline, cover page and table of contents once, so every report looks the
same. Command-line options override the profile.

Layout:
- Cover page: institution band, report title, case details, "Audit done by" block,
  confidentiality note. Table of contents on page 2 (filled in when Word makes the PDF).
- Every later page: institution header and a footer with the auditor and "Page X of Y".
- Each top-level (#) section starts on a new page under a coloured band.
- Headings "Table ..." become captions above their table; "Figure ..." headings or image
  alt text become captions below the figure. Other tables take the nearest heading as title.
- Tables: coloured header row repeated on every page, banded rows, rows never split.
- Blockquotes become shaded call-out boxes; ``` fences become monospace record boxes.
- The placeholder "[Name of Government Medical College Hospital]" is replaced by the institution.

--pdf uses Microsoft Word (Windows; updates the contents and page numbers) or LibreOffice.
Requires python-docx.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import date

try:
    from docx import Document
    from docx.enum.section import WD_SECTION
    from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_TAB_ALIGNMENT
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Cm, Pt, RGBColor
except ImportError:
    sys.exit("python-docx is required: pip install python-docx")

NAVY_HEX, ACCENT_HEX, GOLD_HEX = "1F3864", "2E75B6", "C9A227"
LIGHT_HEX, BAND_HEX, RULE_HEX, CODE_HEX = "EAF1FB", "F3F6FA", "BFC9D9", "F7F7F7"
NAVY, ACCENT, GOLD = RGBColor.from_string(NAVY_HEX), RGBColor.from_string(ACCENT_HEX), RGBColor.from_string(GOLD_HEX)
GREY, DARK, WHITE = RGBColor(0x59, 0x59, 0x59), RGBColor(0x26, 0x26, 0x26), RGBColor(0xFF, 0xFF, 0xFF)
FONT, MONO, SYMBOL = "Calibri", "Consolas", "Segoe UI Symbol"
# Glyphs that Calibri does not reliably ship in its PDF-embedded subset; when a
# cell or run contains any of these we fall back to SYMBOL for that run so the
# glyph renders in the PDF instead of appearing as a blank.
SYMBOL_GLYPHS = frozenset(
    # tick/box/bullet/geometric shapes already handled
    "\u2610\u2611\u2612\u2713\u2714\u2715\u2716\u25A0\u25A1\u25CF\u25CB\u25C6\u25CA\u25D6\u25D7\u2588\u2591\u2592\u2593"
    # math comparison and operator glyphs that Calibri's embedded PDF subset often
    # drops (audits saw "\u2265" render as "2"): force a symbol-font fallback.
    "\u2264\u2265\u2260\u2248\u2261\u00B1\u00D7\u00F7\u221E\u2211\u2206\u03BC"
    # arrows and typographic marks also seen missing (process-flow arrows, bullets).
    "\u2190\u2192\u2191\u2193\u2194\u21D2\u00B7\u2219\u2022\u2020\u2021\u00B0\u2032\u2033\u2014\u2013"
)
# Date and short-code patterns that should not wrap mid-token inside table cells.
_NOWRAP_RE = re.compile(r"^(?:\d{1,2}/\d{1,2}/\d{2,4}|\d{1,2}:\d{2}(?::\d{2})?|[A-Z][A-Z0-9]*(?:-[A-Z0-9]+){2,})$")
# LaTeX math-mode artifacts (e.g. $\frac{15}{26}$, $18/12/2026$, $n=26$, $EF \leq 30\%$)
# that some LLM drafts smuggle into tables. We never render as true math; we strip the
# math-mode wrappers and rewrite the few constructs we expect to see so the cell reads
# as plain text ("15/26", "18/12/2026", "n=26", "EF <= 30%") in the audit report.
_MATH_INLINE = re.compile(r"\$([^$\n]{1,120})\$")
_MATH_FRAC = re.compile(r"\\(?:frac|dfrac|tfrac)\s*\{([^{}]{1,40})\}\s*\{([^{}]{1,40})\}")
_MATH_CMD = {
    r"\leq": "<=", r"\geq": ">=", r"\le": "<=", r"\ge": ">=", r"\neq": "!=", r"\ne": "!=",
    r"\approx": "~", r"\pm": "+/-", r"\times": "x", r"\cdot": "*", r"\%": "%",
    r"\to": "->", r"\rightarrow": "->", r"\leftarrow": "<-", r"\alpha": "alpha",
    r"\beta": "beta", r"\mu": "mu", r"\sigma": "sigma", r"\chi": "chi",
    r"\text": "", r"\mathrm": "", r"\mathit": "", r"\mathbf": "", r"\,": " ", r"\;": " ",
}


def demath(s):
    """Strip inline LaTeX math wrappers and the few commands we expect to see.

    Death audit tables must read as plain text. A model-emitted "$\\frac{15}{26}$"
    rendered as stacked fractions breaks alignment and fails for screen readers;
    "$18/12/2026$" shows up italic in math mode. We rewrite them before the run is
    added so the whole renderer stays unaware of math mode.
    """
    def _repl(m):
        inner = m.group(1)
        inner = _MATH_FRAC.sub(lambda f: f"{f.group(1).strip()}/{f.group(2).strip()}", inner)
        for cmd, rep in _MATH_CMD.items():
            inner = inner.replace(cmd, rep)
        return inner
    return _MATH_INLINE.sub(_repl, s)
TEXT_WIDTH_CM = 17.0  # A4 21 cm minus 2 x 2 cm margins
INLINE = re.compile(r"(\*\*[^*]+\*\*|`[^`]+`|\*[^*\s][^*]*\*)")
PLACEHOLDER = "[Name of Government Medical College Hospital]"


# ---------- low-level XML helpers ----------

def _el(tag, **attrs):
    e = OxmlElement(tag)
    for k, v in attrs.items():
        e.set(qn("w:" + k), str(v))
    return e


def shade_cell(cell, fill):
    cell._tc.get_or_add_tcPr().append(_el("w:shd", val="clear", color="auto", fill=fill))


def shade_par(p_or_style_pPr, fill):
    p_or_style_pPr.append(_el("w:shd", val="clear", color="auto", fill=fill))


def par_border(pPr, **sides):
    """sides: bottom=("single", 8, "1F3864", 1) -> val, size (1/8 pt), colour, space."""
    b = _el("w:pBdr")
    for side in ("top", "left", "bottom", "right"):
        if side in sides:
            val, sz, color, space = sides[side]
            b.append(_el("w:" + side, val=val, sz=sz, space=space, color=color))
    pPr.append(b)


def cell_borders(cell, **sides):
    tcPr = cell._tc.get_or_add_tcPr()
    b = _el("w:tcBorders")
    for side in ("top", "left", "bottom", "right"):
        val, sz, color = sides.get(side, ("nil", 0, "auto"))
        b.append(_el("w:" + side, val=val, sz=sz, space=0, color=color))
    tcPr.append(b)


def table_borders(table, color=RULE_HEX, sz=4, inside_v=True):
    tblPr = table._tbl.tblPr
    b = _el("w:tblBorders")
    for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
        if side == "insideV" and not inside_v:
            b.append(_el("w:" + side, val="nil"))
        else:
            b.append(_el("w:" + side, val="single", sz=sz, space=0, color=color))
    tblPr.append(b)


def table_full_width(table, cell_margin_twips=70):
    tblPr = table._tbl.tblPr
    for old in tblPr.findall(qn("w:tblW")):
        tblPr.remove(old)
    tblPr.append(_el("w:tblW", w=5000, type="pct"))
    mar = _el("w:tblCellMar")
    for side, v in (("top", 35), ("bottom", 35), ("left", cell_margin_twips), ("right", cell_margin_twips)):
        mar.append(_el("w:" + side, w=v, type="dxa"))
    tblPr.append(mar)


def row_flags(row, header=False):
    trPr = row._tr.get_or_add_trPr()
    trPr.append(_el("w:cantSplit", val="true"))
    if header:
        trPr.append(_el("w:tblHeader", val="true"))


def add_field(paragraph, instr, size=None, color=None, bold=False, placeholder=""):
    def run():
        r = paragraph.add_run()
        if size:
            r.font.size = Pt(size)
        if color:
            r.font.color.rgb = color
        r.bold = bold
        return r
    run()._r.append(_el("w:fldChar", fldCharType="begin"))
    it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = f" {instr} "
    run()._r.append(it)
    run()._r.append(_el("w:fldChar", fldCharType="separate"))
    r = run(); r.text = placeholder
    run()._r.append(_el("w:fldChar", fldCharType="end"))


def add_inline(p, text, size=None, bold=False, color=None, italic=False, font=None):
    text = demath(text)
    for part in INLINE.split(text):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**") and len(part) > 4:
            r = p.add_run(part[2:-2]); r.bold = True
        elif part.startswith("`") and part.endswith("`") and len(part) > 2:
            r = p.add_run(part[1:-1]); r.font.name = MONO
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            r = p.add_run(part[1:-1]); r.italic = True
        else:
            r = p.add_run(part)
        if bold:
            r.bold = True
        if italic:
            r.italic = True
        if size:
            r.font.size = Pt(size)
        if color is not None:
            r.font.color.rgb = color
        # If this run holds a glyph Calibri does not reliably embed in PDFs,
        # fall back to a font that does. Explicit font= still wins.
        if font:
            r.font.name = font
        elif r.text and any(ch in SYMBOL_GLYPHS for ch in r.text):
            r.font.name = SYMBOL
            r._r.get_or_add_rPr().get_or_add_rFonts().set(qn("w:hAnsi"), SYMBOL)
    return p


def _cell_nowrap(cell):
    """Mark the whole cell as no-wrap so date-shaped or code-shaped tokens do not
    break mid-value (e.g. 28/02/2027 wrapping as 28/02/20 / 27)."""
    tcPr = cell._tc.get_or_add_tcPr()
    for old in tcPr.findall(qn("w:noWrap")):
        tcPr.remove(old)
    tcPr.append(_el("w:noWrap"))


def _set_doc_flag(doc, tag, val):
    """Set a boolean flag on the document's settings.xml (e.g. autoHyphenation)."""
    settings = doc.settings.element
    ns = qn("w:" + tag)
    for old in settings.findall(ns):
        settings.remove(old)
    el = OxmlElement("w:" + tag)
    el.set(qn("w:val"), val)
    settings.append(el)


def spacing(p, before=0, after=0, line=None):
    pf = p.paragraph_format
    pf.space_before, pf.space_after = Pt(before), Pt(after)
    if line:
        pf.line_spacing = line
    return p


# ---------- document setup ----------

def setup_styles(doc):
    st = doc.styles["Normal"]
    st.font.name = FONT; st.font.size = Pt(10); st.font.color.rgb = DARK
    st.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    st.paragraph_format.space_after = Pt(4); st.paragraph_format.line_spacing = 1.12
    specs = {
        1: dict(size=16, color=WHITE, before=0, after=10),
        2: dict(size=13.5, color=NAVY, before=14, after=6),
        3: dict(size=12, color=ACCENT, before=12, after=4),
        4: dict(size=11, color=NAVY, before=10, after=3),
        5: dict(size=10.5, color=DARK, before=8, after=2),
        6: dict(size=10, color=GREY, before=6, after=2),
    }
    for lvl, s in specs.items():
        h = doc.styles[f"Heading {lvl}"]
        h.font.name = FONT; h.font.size = Pt(s["size"]); h.font.bold = True
        h.font.italic = False; h.font.color.rgb = s["color"]
        h.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
        h.element.rPr.rFonts.set(qn("w:ascii"), FONT); h.element.rPr.rFonts.set(qn("w:hAnsi"), FONT)
        pf = h.paragraph_format
        pf.space_before, pf.space_after = Pt(s["before"]), Pt(s["after"])
        pf.keep_with_next = True
        pPr = h.element.get_or_add_pPr()
        if lvl == 1:
            pf.page_break_before = True
            shade_par(pPr, NAVY_HEX)
            par_border(pPr, bottom=("single", 24, GOLD_HEX, 0))
            pf.left_indent = Cm(0)
        elif lvl == 2:
            par_border(pPr, bottom=("single", 8, NAVY_HEX, 2))
        elif lvl == 3:
            par_border(pPr, left=("single", 24, ACCENT_HEX, 6))
            pf.left_indent = Cm(0.25)
    for name in ("Header", "Footer"):
        if name in doc.styles:
            doc.styles[name].paragraph_format.tab_stops.clear_all()
    for name in ("List Bullet", "List Number"):
        if name in doc.styles:
            doc.styles[name].font.name = FONT; doc.styles[name].font.size = Pt(10)


def setup_page(doc, prof):
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    sec.left_margin = sec.right_margin = Cm(2.0)
    # Running header carries institution + current chapter on two lines, so the body
    # needs ~2.6 cm clear above it or an H1 at the top of a page collides with the
    # header rule. The 2.3 cm margin in earlier builds was too tight.
    sec.top_margin, sec.bottom_margin = Cm(2.6), Cm(2.0)
    sec.header_distance, sec.footer_distance = Cm(1.1), Cm(0.9)
    # Disable Word's automatic hyphenation at the document level. Audits of earlier
    # PDFs showed cells like "working( days)" and "16:10-16::40" where Word broke
    # across the soft hyphen boundary of a bracketed token; turning hyphenation
    # off removes that whole class of artefact.
    _set_doc_flag(doc, "autoHyphenation", "false")
    _set_doc_flag(doc, "doNotHyphenateCaps", "true")
    if prof.get("cover"):
        sec.different_first_page_header_footer = True
    right_tab = Cm(TEXT_WIDTH_CM)

    # header
    hp = sec.header.paragraphs[0]
    hp.paragraph_format.tab_stops.add_tab_stop(right_tab, WD_TAB_ALIGNMENT.RIGHT)
    add_inline(hp, prof.get("institution", ""), size=9.5, bold=True, color=NAVY)
    hp.add_run("\t")
    # Running chapter: shows the current Heading 1 text on the right of the header.
    # `\l` picks the *last* Heading 1 on the current page (falls back to the nearest
    # preceding one), so a page that starts with a fresh H1 shows the new chapter,
    # not the previous one. `\n` suppresses non-letter/non-digit noise.
    add_field(hp, 'STYLEREF "Heading 1" \\l \\n \\* MERGEFORMAT', size=8.5, color=GREY,
              placeholder=prof.get("header_right", ""))
    spacing(hp, 0, 0)
    if prof.get("address") or prof.get("department"):
        hp2 = sec.header.add_paragraph()
        hp2.paragraph_format.tab_stops.add_tab_stop(right_tab, WD_TAB_ALIGNMENT.RIGHT)
        add_inline(hp2, prof.get("address", ""), size=8, color=GREY)
        hp2.add_run("\t")
        add_inline(hp2, prof.get("department", ""), size=8, color=GREY)
        spacing(hp2, 0, 0)
        last = hp2
    else:
        last = hp
    par_border(last._p.get_or_add_pPr(), bottom=("single", 12, NAVY_HEX, 4))

    # footer
    fp = sec.footer.paragraphs[0]
    par_border(fp._p.get_or_add_pPr(), top=("single", 6, RULE_HEX, 4))
    fp.paragraph_format.tab_stops.add_tab_stop(right_tab, WD_TAB_ALIGNMENT.RIGHT)
    byline = prof.get("auditor", "")
    if prof.get("auditor_qualifications"):
        byline += ", " + prof["auditor_qualifications"]
    if prof.get("auditor_role"):
        byline += " · " + prof["auditor_role"]
    add_inline(fp, ("Audit by " + byline) if byline else "", size=8, color=GREY)
    fp.add_run("\t")
    r = fp.add_run("Page "); r.font.size = Pt(8); r.font.color.rgb = GREY
    add_field(fp, "PAGE", size=8, color=NAVY, bold=True, placeholder="1")
    r = fp.add_run(" of "); r.font.size = Pt(8); r.font.color.rgb = GREY
    add_field(fp, "NUMPAGES", size=8, color=NAVY, bold=True, placeholder="1")
    spacing(fp, 0, 0)
    if prof.get("footer"):
        fp2 = sec.footer.add_paragraph(); fp2.alignment = WD_ALIGN_PARAGRAPH.CENTER
        add_inline(fp2, prof["footer"], size=7.5, italic=True, color=GREY)
        spacing(fp2, 1, 0)


# ---------- cover and contents ----------

def cover_page(doc, prof, title, subtitle):
    # institution band
    t = doc.add_table(rows=1, cols=1); t.alignment = WD_TABLE_ALIGNMENT.CENTER
    table_full_width(t, 200)
    c = t.rows[0].cells[0]; shade_cell(c, NAVY_HEX)
    cell_borders(c, bottom=("single", 36, GOLD_HEX))
    p = c.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER; spacing(p, 14, 2)
    add_inline(p, prof.get("institution", "").upper(), size=20, bold=True, color=WHITE)
    if prof.get("address"):
        p = c.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; spacing(p, 0, 2)
        add_inline(p, prof["address"], size=11.5, color=RGBColor(0xDD, 0xE6, 0xF3))
    if prof.get("department"):
        p = c.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; spacing(p, 6, 14)
        add_inline(p, prof["department"].upper(), size=10.5, bold=True, color=GOLD)

    p = doc.add_paragraph(); spacing(p, 46, 0)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; spacing(p, 0, 4)
    add_inline(p, prof.get("report_type", "DEATH AUDIT REPORT").upper(), size=12, bold=True, color=ACCENT)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; spacing(p, 0, 6)
    add_inline(p, title, size=24, bold=True, color=NAVY)
    if subtitle:
        p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; spacing(p, 0, 4)
        add_inline(p, subtitle, size=12.5, italic=True, color=GREY)
    p = doc.add_paragraph(); spacing(p, 0, 22)
    p.paragraph_format.left_indent = Cm(6); p.paragraph_format.right_indent = Cm(6)
    par_border(p._p.get_or_add_pPr(), bottom=("single", 18, GOLD_HEX, 1))

    fields = prof.get("cover_fields") or []
    if fields:
        t = doc.add_table(rows=0, cols=2); t.alignment = WD_TABLE_ALIGNMENT.CENTER
        table_full_width(t, 120); table_borders(t, RULE_HEX, 4)
        for label, value in fields:
            row = t.add_row(); row_flags(row)
            a, b = row.cells
            a.width, b.width = Cm(5.2), Cm(TEXT_WIDTH_CM - 5.2)
            shade_cell(a, LIGHT_HEX)
            spacing(add_inline(a.paragraphs[0], label, size=10, bold=True, color=NAVY), 2, 2)
            spacing(add_inline(b.paragraphs[0], value, size=10), 2, 2)
        p = doc.add_paragraph(); spacing(p, 0, 22)

    if prof.get("auditor"):
        t = doc.add_table(rows=1, cols=1); t.alignment = WD_TABLE_ALIGNMENT.CENTER
        table_full_width(t, 220)
        c = t.rows[0].cells[0]; shade_cell(c, BAND_HEX)
        cell_borders(c, left=("single", 36, NAVY_HEX), top=("single", 4, RULE_HEX),
                     bottom=("single", 4, RULE_HEX), right=("single", 4, RULE_HEX))
        p = c.paragraphs[0]; spacing(p, 8, 2)
        add_inline(p, "AUDIT DONE BY", size=9, bold=True, color=ACCENT)
        p = c.add_paragraph(); spacing(p, 0, 1)
        add_inline(p, prof["auditor"], size=15, bold=True, color=NAVY)
        if prof.get("auditor_qualifications"):
            p = c.add_paragraph(); spacing(p, 0, 1)
            add_inline(p, prof["auditor_qualifications"], size=10.5, bold=True, color=DARK)
        for key in ("auditor_role", "auditor_department"):
            if prof.get(key):
                p = c.add_paragraph(); spacing(p, 0, 1)
                add_inline(p, prof[key], size=10.5, color=DARK)
        p = c.add_paragraph(); spacing(p, 0, 1)
        add_inline(p, prof.get("institution", "") + (", " + prof["address"] if prof.get("address") else ""), size=10, color=GREY)
        p = c.add_paragraph(); spacing(p, 16, 8)
        p.paragraph_format.tab_stops.add_tab_stop(Cm(9.5))
        add_inline(p, "Signature: ______________________\tDate: ____________________", size=9.5, color=GREY)

    p = doc.add_paragraph(); spacing(p, 30, 0)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; spacing(p, 0, 0)
    add_inline(p, prof.get("cover_note", "Confidential peer-review document — for quality improvement only. "
               "Not a medicolegal opinion; not for disciplinary use."), size=8.5, italic=True, color=GREY)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; spacing(p, 2, 0)
    add_inline(p, "Prepared " + prof.get("date", date.today().strftime("%d/%m/%Y")), size=8.5, color=GREY)


def contents_page(doc):
    p = doc.add_paragraph(); p.paragraph_format.page_break_before = True; spacing(p, 0, 10)
    add_inline(p, "Contents", size=18, bold=True, color=NAVY)
    par_border(p._p.get_or_add_pPr(), bottom=("single", 12, GOLD_HEX, 4))
    p = doc.add_paragraph()
    add_field(p, 'TOC \\o "1-3" \\h \\z \\u', placeholder="Right-click and choose Update Field to show the contents.")


# ---------- body elements ----------

class Ctx:
    def __init__(self):
        self.last_heading = ""
        self.just_headed = False   # nothing but blank lines since the last heading
        self.pending = None        # ("Table"|"Figure", text) caption waiting for its element


def caption(doc, text, above=True):
    p = doc.add_paragraph()
    if above:
        spacing(p, 8, 3)
        p.paragraph_format.keep_with_next = True
        par_border(p._p.get_or_add_pPr(), left=("single", 24, GOLD_HEX, 5))
        p.paragraph_format.left_indent = Cm(0.2)
        add_inline(p, text, size=10, bold=True, color=NAVY)
    else:
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER; spacing(p, 3, 12)
        add_inline(p, text, size=9.5, italic=True, bold=True, color=NAVY)


def add_table(doc, lines, title):
    cells = [[c.strip() for c in l.strip().strip("|").split("|")] for l in lines]
    cells = [r for r in cells if not all(re.fullmatch(r":?-{2,}:?", c or "--") for c in r)]
    if not cells:
        return
    ncol = max(len(r) for r in cells)
    if title:
        caption(doc, title, above=True)
    t = doc.add_table(rows=0, cols=ncol)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    table_full_width(t); table_borders(t, RULE_HEX, 4)
    fs = 7.5 if ncol >= 8 else 8 if ncol >= 6 else 8.5 if ncol >= 4 else 9.5
    widths = column_widths(cells, ncol, fs)
    fixed_layout(t, widths)
    keep_rows = len(cells) if len(cells) <= 14 else 3   # small tables stay on one page
    for i, r in enumerate(cells):
        row = t.add_row(); row_flags(row, header=(i == 0))
        for j in range(ncol):
            txt = (r[j] if j < len(r) else "").replace("<br>", "\n")
            cell = row.cells[j]
            cell.width = widths[j]
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            # Empty data cells get an en-dash so blanks are explicit in the PDF
            # ("empty by design" vs. "glyph failed to render").
            if i > 0 and not txt.strip():
                txt = "\u2013"
            p = cell.paragraphs[0]; spacing(p, 1, 1, 1.0)
            if i == 0:
                shade_cell(cell, NAVY_HEX)
                add_inline(p, txt, size=fs, bold=True, color=WHITE)
            else:
                if i % 2 == 0:
                    shade_cell(cell, BAND_HEX)
                add_inline(p, txt, size=fs, bold=(j == 0 and ncol == 2), color=NAVY if (j == 0 and ncol == 2) else None)
            # Keep date-shaped and code-shaped tokens on one line inside the cell.
            stripped = re.sub(r"[*`]", "", txt).strip()
            if stripped and _NOWRAP_RE.match(stripped):
                _cell_nowrap(cell)
            if i < keep_rows - 1:
                p.paragraph_format.keep_with_next = True
    p = doc.add_paragraph(); spacing(p, 0, 6)


def column_widths(cells, ncol, fs=9.0):
    """Each column gets at least the width of its longest word (no words split across
    lines); the remaining width is shared by how much text each column holds."""
    char_cm = 0.5 * fs / 28.35           # average Calibri character width at this size
    mins, scores = [], []
    for j in range(ncol):
        col = [re.sub(r"[*`]", "", r[j] if j < len(r) else "") for r in cells]
        # Word may break after a hyphen or slash, so those split a "word" too
        longest_word = max((len(w) for c in col for w in re.split(r"[\s/\-–]+", c) if w), default=1)
        mins.append(max(0.9, longest_word * char_cm + 0.35))
        body = [len(c) for c in col[1:]] or [len(col[0])]
        scores.append(max(min(sum(body) / len(body), 300), 1))   # mean text length per cell
    if sum(mins) > TEXT_WIDTH_CM:
        k = TEXT_WIDTH_CM / sum(mins)
        return [Cm(m * k) for m in mins]
    spare = TEXT_WIDTH_CM - sum(mins)
    # text that already fits its minimum needs no extra room
    need = [max(sc * char_cm - m, 0.05) for sc, m in zip(scores, mins)]
    total = sum(need)
    return [Cm(m + spare * n / total) for m, n in zip(mins, need)]


def fixed_layout(table, widths):
    tblPr = table._tbl.tblPr
    for old in tblPr.findall(qn("w:tblW")):
        tblPr.remove(old)
    tblPr.append(_el("w:tblW", w=int(sum(w.twips for w in widths)), type="dxa"))
    tblPr.append(_el("w:tblLayout", type="fixed"))
    grid = table._tbl.tblGrid
    for gc, w in zip(grid.findall(qn("w:gridCol")), widths):
        gc.set(qn("w:w"), str(int(w.twips)))


def add_callout(doc, text):
    p = doc.add_paragraph(); spacing(p, 4, 6)
    pPr = p._p.get_or_add_pPr()
    shade_par(pPr, LIGHT_HEX)
    par_border(pPr, left=("single", 30, ACCENT_HEX, 8))
    p.paragraph_format.left_indent = Cm(0.35); p.paragraph_format.right_indent = Cm(0.2)
    add_inline(p, text, size=9.5, color=DARK)


def add_code_box(doc, lines):
    t = doc.add_table(rows=1, cols=1); t.alignment = WD_TABLE_ALIGNMENT.CENTER
    table_full_width(t, 160)
    c = t.rows[0].cells[0]; shade_cell(c, CODE_HEX)
    cell_borders(c, left=("single", 18, RULE_HEX), top=("single", 4, RULE_HEX),
                 bottom=("single", 4, RULE_HEX), right=("single", 4, RULE_HEX))
    p = c.paragraphs[0]; spacing(p, 4, 4, 1.0)
    for k, line in enumerate(lines):
        r = p.add_run(line if line else " "); r.font.name = MONO; r.font.size = Pt(8)
        r._r.get_or_add_rPr().get_or_add_rFonts().set(qn("w:hAnsi"), MONO)
        if k < len(lines) - 1:
            r.add_break()
    p = doc.add_paragraph(); spacing(p, 0, 6)


def add_figure(doc, path, cap):
    doc.add_picture(path, width=Cm(15.5))
    pic = doc.paragraphs[-1]
    pic.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pic.paragraph_format.keep_with_next = True
    spacing(pic, 6, 0)
    if cap:
        caption(doc, cap, above=False)


def flush_pending(doc, ctx, level=4):
    if ctx.pending:
        doc.add_heading(ctx.pending[1], level=level)
        ctx.last_heading = ctx.pending[1]; ctx.just_headed = True
        ctx.pending = None


def render(doc, md, base, prof, ctx, consume_title):
    lines = md.replace("\r\n", "\n").split("\n")
    institution_full = prof.get("institution", "") + (", " + prof["address"].split(",")[0] if prof.get("address") else "")
    i = 0
    while i < len(lines):
        line = lines[i].replace(PLACEHOLDER, institution_full) if prof.get("institution") else lines[i]
        s = line.strip()
        if s.startswith("```"):
            block = []; i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                block.append(lines[i].rstrip()); i += 1
            i += 1
            flush_pending(doc, ctx); add_code_box(doc, block); ctx.just_headed = False
            continue
        if s.startswith("|"):
            block = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                block.append(lines[i].replace(PLACEHOLDER, institution_full)); i += 1
            if ctx.pending and ctx.pending[0] == "Table":
                title = ctx.pending[1]; ctx.pending = None
            else:
                flush_pending(doc, ctx)
                title = None if ctx.just_headed else ctx.last_heading
            add_table(doc, block, title); ctx.just_headed = False
            continue
        m = re.match(r"^(#{1,6}) (.*)", s)
        if m:
            lvl, text = len(m.group(1)), m.group(2).replace("`", "").strip()
            flush_pending(doc, ctx)
            if lvl == 1 and consume_title[0]:
                consume_title[0] = False
                i += 1; continue
            if re.match(r"^(Table|Figure)\s", text):
                ctx.pending = (text.split()[0], text)
                i += 1; continue
            if lvl == 1:
                text = text.replace(" — ", "  |  ", 1) if re.match(r"^STAGE \d", text) else text
            doc.add_heading(text, level=lvl)
            ctx.last_heading = re.sub(r"^STAGE \d+\s*\|\s*", "", text)
            ctx.just_headed = True
            i += 1; continue
        im = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)", s)
        if im:
            cap = ctx.pending[1] if ctx.pending and ctx.pending[0] == "Figure" else im.group(1)
            ctx.pending = None
            path = os.path.join(base, im.group(2))
            if os.path.exists(path):
                add_figure(doc, path, cap)
            else:
                add_inline(doc.add_paragraph(), f"[image not found: {im.group(2)}]", color=GREY)
            ctx.just_headed = False
            i += 1; continue
        if not s or s == "---":
            i += 1; continue
        flush_pending(doc, ctx)
        ctx.just_headed = False
        if s.startswith(">"):
            add_callout(doc, s.lstrip(">").strip()); i += 1; continue
        lm = re.match(r"^(\s*)[-*] (\[[ xX]\] )?(.*)", line)
        if lm:
            p = doc.add_paragraph(style="List Bullet"); spacing(p, 0, 2)
            if lm.group(1):
                p.paragraph_format.left_indent = Cm(1.5)
            box = "☐  " if lm.group(2) and lm.group(2).strip() == "[ ]" else ("☑  " if lm.group(2) else "")
            add_inline(p, box + lm.group(3))
            i += 1; continue
        nm = re.match(r"^\s*(\d+)\. (.*)", line)
        if nm:
            p = doc.add_paragraph(); spacing(p, 0, 3)
            p.paragraph_format.left_indent = Cm(0.7); p.paragraph_format.first_line_indent = Cm(-0.5)
            add_inline(p, nm.group(1) + ".  ", bold=True, color=NAVY)
            add_inline(p, nm.group(2))
            i += 1; continue
        add_inline(doc.add_paragraph(), s)
        i += 1
    flush_pending(doc, ctx)


# ---------- PDF ----------

def to_pdf(docx_path):
    pdf = os.path.splitext(docx_path)[0] + ".pdf"
    if os.path.exists(pdf):
        try:
            os.remove(pdf)
        except OSError:
            pass
    if sys.platform.startswith("win"):
        ps = ("$w=New-Object -ComObject Word.Application;$w.DisplayAlerts=0;"
              f"$d=$w.Documents.Open('{os.path.abspath(docx_path)}',$false,$false);"
              "foreach($t in $d.TablesOfContents){$t.Update()};$d.Fields.Update()|Out-Null;"
              "foreach($s in $d.Sections){foreach($h in $s.Footers){$h.Range.Fields.Update()|Out-Null}};"
              "foreach($t in $d.TablesOfContents){$t.Update()};"
              f"$d.ExportAsFixedFormat('{os.path.abspath(pdf)}', 17, $false, 0, 0, 0, 0, 0, $true, $true, 1, $true, $true, $false);"
              "try{$d.Close(0)}catch{};try{$w.Quit()}catch{};"
              "try{[void][Runtime.InteropServices.Marshal]::ReleaseComObject($w)}catch{}")
        # PowerShell 7 (pwsh) first: Windows PowerShell 5.1 often fails to bind Word's COM interface.
        for shell in ("pwsh", "powershell"):
            if not shutil.which(shell):
                continue
            try:
                subprocess.run([shell, "-NoProfile", "-Command", ps], capture_output=True, timeout=600)
            except Exception:
                continue
            if os.path.exists(pdf):
                return pdf
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    if soffice:
        subprocess.run([soffice, "--headless", "--convert-to", "pdf", "--outdir",
                        os.path.dirname(os.path.abspath(docx_path)), docx_path], capture_output=True, timeout=600)
        if os.path.exists(pdf):
            return pdf
    return None


def first_h1(md):
    m = re.search(r"^# (.+)$", md, re.M)
    return m.group(1).strip() if m else ""


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inputs", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--profile", help="JSON file with institution, auditor and cover settings")
    ap.add_argument("--institution"); ap.add_argument("--address"); ap.add_argument("--department")
    ap.add_argument("--auditor"); ap.add_argument("--auditor-qualifications"); ap.add_argument("--auditor-role")
    ap.add_argument("--title", help="cover title (default: first # heading of the first input)")
    ap.add_argument("--subtitle"); ap.add_argument("--header-right")
    ap.add_argument("--footer", help="small line under the footer")
    ap.add_argument("--cover-field", action="append", default=[], metavar="LABEL=VALUE")
    ap.add_argument("--no-cover", action="store_true"); ap.add_argument("--no-toc", action="store_true")
    ap.add_argument("--pdf", action="store_true")
    a = ap.parse_args()

    prof = {"cover": True, "toc": True, "footer": "Confidential — for quality improvement only"}
    if a.profile:
        prof.update(json.load(open(a.profile, encoding="utf-8")))
    for key in ("institution", "address", "department", "auditor", "auditor_qualifications", "auditor_role",
                "title", "subtitle", "header_right", "footer"):
        v = getattr(a, key)
        if v is not None:
            prof[key] = v
    if a.cover_field:
        prof["cover_fields"] = [f.split("=", 1) for f in a.cover_field if "=" in f]
    if a.no_cover:
        prof["cover"] = False
    if a.no_toc:
        prof["toc"] = False

    def _clean_for_render(src):
        """Strip content that should never reach the rendered PDF:
          - HTML comment blocks (renderer hints, header/footer specs)
          - Unresolved <<PLACEHOLDER>> tokens — these appear as blanks so the
            committee does not see raw template syntax
        The cleaned text is only what the renderer sees; the source markdown
        on disk is untouched, so the template tokens stay available for the
        next render after the user fills them via site-profile.md.
        """
        # HTML comments, including multi-line
        src = re.sub(r"<!--.*?-->", "", src, flags=re.DOTALL)
        # Unresolved <<TOKEN>> → blank. Committees should not see template
        # syntax; an empty field is the committee's signal to fill it.
        src = re.sub(r"<<[A-Z_0-9]+>>", "", src)
        return src

    texts = [_clean_for_render(open(p, encoding="utf-8").read()) for p in a.inputs]
    title = prof.get("title") or first_h1(texts[0]) or "Death Audit Report"
    prof.setdefault("header_right", prof.get("report_type", "Death Audit Report").title())

    doc = Document()
    setup_styles(doc)
    setup_page(doc, prof)
    consume = [False]
    if prof.get("cover"):
        cover_page(doc, prof, title, prof.get("subtitle", ""))
        consume = [True]  # the first # heading belongs to the cover; its text becomes the Overview
    if prof.get("toc"):
        contents_page(doc)
    ctx = Ctx()
    for n, (path, md) in enumerate(zip(a.inputs, texts)):
        if n == 0 and prof.get("cover"):
            # text before the first section heading gets its own "Overview" section
            body = re.sub(r"^# .+\n", "", md, count=1) if consume[0] else md
            head, _, _ = body.partition("\n# ")
            if head.strip() and not head.lstrip().startswith("# "):
                md = "# Overview\n" + body
            else:
                md = body
            consume = [False]
        elif n:
            doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
        render(doc, md, os.path.dirname(os.path.abspath(path)), prof, ctx, consume)
    doc.save(a.out)
    print("Word:", a.out)
    if a.pdf:
        pdf = to_pdf(a.out)
        print("PDF:", pdf or "not produced (needs Microsoft Word or LibreOffice); open the .docx and save as PDF")


if __name__ == "__main__":
    main()
