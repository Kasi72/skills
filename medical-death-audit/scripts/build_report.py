#!/usr/bin/env python3
"""Turn audit markdown (case report, monthly summary, statistical report) into a
print-ready Word document, and optionally PDF.

Usage:
    python build_report.py 2026-12-04-audit.md --out 2026-12-04-audit.docx \
        --institution "Government Medical College Hospital, <town>" [--pdf]
    python build_report.py part1.md part2.md --out combined.docx   # several files, one document

Each extra input starts on a new page. Images (![...](path)) are embedded relative to
the markdown file that names them. --pdf uses Microsoft Word (Windows) or LibreOffice
(soffice) if present; otherwise only the .docx is written. Requires python-docx.
"""
import argparse
import os
import re
import shutil
import subprocess
import sys

try:
    from docx import Document
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Cm, Pt, RGBColor
except ImportError:
    sys.exit("python-docx is required: pip install python-docx")

BLUE = RGBColor(0x1F, 0x4E, 0x79)
GREY = RGBColor(0x59, 0x59, 0x59)
INLINE = re.compile(r"(\*\*[^*]+\*\*|`[^`]+`|\*[^*\s][^*]*\*)")


def add_inline(p, text, size=None, bold=False, color=None):
    for part in INLINE.split(text):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**") and len(part) > 4:
            r = p.add_run(part[2:-2]); r.bold = True
        elif part.startswith("`") and part.endswith("`") and len(part) > 2:
            r = p.add_run(part[1:-1]); r.font.name = "Consolas"
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            r = p.add_run(part[1:-1]); r.italic = True
        else:
            r = p.add_run(part)
        if bold:
            r.bold = True
        if size:
            r.font.size = Pt(size)
        if color:
            r.font.color.rgb = color


def shade(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    s = OxmlElement("w:shd")
    s.set(qn("w:val"), "clear"); s.set(qn("w:color"), "auto"); s.set(qn("w:fill"), fill)
    tcPr.append(s)


def repeat_header(row):
    trPr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:tblHeader"); el.set(qn("w:val"), "true"); trPr.append(el)


def page_field(paragraph):
    for kind, text in (("begin", None), (None, "PAGE"), ("end", None)):
        r = paragraph.add_run()
        if kind:
            fc = OxmlElement("w:fldChar"); fc.set(qn("w:fldCharType"), kind); r._r.append(fc)
        else:
            it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = text; r._r.append(it)
        r.font.size = Pt(8)


def setup(doc, institution, footer_text):
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    sec.left_margin = sec.right_margin = Cm(1.8)
    sec.top_margin = sec.bottom_margin = Cm(1.8)
    st = doc.styles["Normal"]
    st.font.name = "Calibri"; st.font.size = Pt(10)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
    for lvl, size in [(1, 15), (2, 12.5), (3, 11), (4, 10.5), (5, 10), (6, 10)]:
        h = doc.styles[f"Heading {lvl}"]
        h.font.name = "Calibri"; h.font.size = Pt(size); h.font.color.rgb = BLUE
    if institution:
        hp = sec.header.paragraphs[0]
        hp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        add_inline(hp, institution + " · Death Audit Committee", size=8, color=GREY)
    fp = sec.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_inline(fp, footer_text + " · Page ", size=8, color=GREY)
    page_field(fp)


def add_table(doc, lines):
    cells = [[c.strip() for c in l.strip().strip("|").split("|")] for l in lines]
    cells = [r for r in cells if not all(re.fullmatch(r":?-{2,}:?", c or "--") for c in r)]
    ncol = max(len(r) for r in cells)
    t = doc.add_table(rows=0, cols=ncol)
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    fs = 7.5 if ncol >= 7 else 8.5 if ncol >= 5 else 9
    for i, r in enumerate(cells):
        row = t.add_row()
        for j in range(ncol):
            txt = r[j] if j < len(r) else ""
            p = row.cells[j].paragraphs[0]
            add_inline(p, txt.replace("<br>", "\n"), size=fs, bold=(i == 0))
            if i == 0:
                shade(row.cells[j], "D9E2F3")
        if i == 0:
            repeat_header(row)
    doc.add_paragraph()


def render(doc, md, base, title_done):
    lines = md.replace("\r\n", "\n").split("\n")
    i = 0
    while i < len(lines):
        line = lines[i]; s = line.strip()
        if s.startswith("|"):
            block = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                block.append(lines[i]); i += 1
            add_table(doc, block); continue
        m = re.match(r"^(#{1,6}) (.*)", s)
        if m:
            lvl, text = len(m.group(1)), m.group(2).replace("`", "")
            if lvl == 1 and not title_done[0]:
                p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                add_inline(p, text, size=18, bold=True, color=BLUE)
                title_done[0] = True
            else:
                doc.add_heading(text, level=lvl)
            i += 1; continue
        im = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)", s)
        if im:
            path = os.path.join(base, im.group(2))
            if os.path.exists(path):
                doc.add_picture(path, width=Cm(15.5))
                doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
            else:
                add_inline(doc.add_paragraph(), f"[image not found: {im.group(2)}]", color=GREY)
            i += 1; continue
        if not s or s == "---":
            i += 1; continue
        if s.startswith(">"):
            p = doc.add_paragraph(); p.paragraph_format.left_indent = Cm(0.6)
            add_inline(p, s.lstrip(">").strip(), color=GREY)
            i += 1; continue
        lm = re.match(r"^(\s*)[-*] (\[[ xX]\] )?(.*)", line)
        if lm:
            p = doc.add_paragraph(style="List Bullet")
            if lm.group(1):
                p.paragraph_format.left_indent = Cm(1.2)
            box = "☐ " if lm.group(2) and lm.group(2).strip() == "[ ]" else ("☑ " if lm.group(2) else "")
            add_inline(p, box + lm.group(3))
            i += 1; continue
        nm = re.match(r"^\s*(\d+)\. (.*)", line)
        if nm:
            p = doc.add_paragraph(); p.paragraph_format.left_indent = Cm(0.6)
            add_inline(p, nm.group(1) + ". " + nm.group(2))
            i += 1; continue
        add_inline(doc.add_paragraph(), s)
        i += 1


def to_pdf(docx_path):
    pdf = os.path.splitext(docx_path)[0] + ".pdf"
    if sys.platform.startswith("win"):
        ps = ("$w=New-Object -ComObject Word.Application;"
              f"$d=$w.Documents.Open('{os.path.abspath(docx_path)}',$false,$true);"
              f"$d.ExportAsFixedFormat('{os.path.abspath(pdf)}',17);"
              "try{$d.Saved=$true;$d.Close()}catch{};try{$w.Quit()}catch{};"
              "try{[void][Runtime.InteropServices.Marshal]::ReleaseComObject($w)}catch{}")
        # PowerShell 7 (pwsh) first: Windows PowerShell 5.1 often fails to bind Word's COM interface.
        for shell in ("pwsh", "powershell"):
            if not shutil.which(shell):
                continue
            try:
                subprocess.run([shell, "-NoProfile", "-Command", ps], capture_output=True, timeout=300)
            except Exception:
                continue
            if os.path.exists(pdf):
                return pdf
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    if soffice:
        subprocess.run([soffice, "--headless", "--convert-to", "pdf", "--outdir",
                        os.path.dirname(os.path.abspath(docx_path)), docx_path], capture_output=True, timeout=300)
        if os.path.exists(pdf):
            return pdf
    return None


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("inputs", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--institution", default="")
    ap.add_argument("--footer", default="Confidential — for quality improvement only")
    ap.add_argument("--pdf", action="store_true")
    a = ap.parse_args()
    doc = Document()
    setup(doc, a.institution, a.footer)
    title_done = [False]
    for n, path in enumerate(a.inputs):
        if n:
            doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
        render(doc, open(path, encoding="utf-8").read(), os.path.dirname(os.path.abspath(path)), title_done)
    doc.save(a.out)
    print("Word:", a.out)
    if a.pdf:
        pdf = to_pdf(a.out)
        print("PDF:", pdf or "not produced (needs Microsoft Word or LibreOffice); open the .docx and save as PDF")


if __name__ == "__main__":
    main()
