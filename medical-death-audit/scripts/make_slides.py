#!/usr/bin/env python3
"""De-identified mortality meeting slides (PowerPoint) from audit outputs.

Case deck (one per Tier 2-3 case, from the case report):
    python make_slides.py case 2026-12-04-audit.md --out 2026-12-04-slides.pptx
Monthly deck (from the statistical report, plus the case reports to be presented):
    python make_slides.py month stats_dec/statistical_report.md --cases 2026-12-04-audit.md ... \
        --title "December 2026" --out dec-2026-meeting.pptx

Slides use only the audit case code: no names, IP numbers or addresses. Requires python-pptx.
"""
import argparse
import os
import re
import sys

try:
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.util import Cm, Pt
except ImportError:
    sys.exit("python-pptx is required: pip install python-pptx")

BLUE = RGBColor(0x1F, 0x4E, 0x79)
GREY = RGBColor(0x59, 0x59, 0x59)
FOOT = "Confidential — for quality improvement only · de-identified"


def strip_md(s):
    return re.sub(r"\*\*|`|\*", "", s).strip()


def section(text, start, stop_levels=("## ", "### ")):
    """Text from the heading that starts with `start` to the next heading of the same or higher level."""
    lines = text.split("\n")
    out, on, lvl = [], False, 0
    for l in lines:
        if l.startswith("#") and strip_md(l.lstrip("#").strip()).startswith(start):
            on, lvl = True, len(l) - len(l.lstrip("#")); continue
        if on and l.startswith("#") and len(l) - len(l.lstrip("#")) <= lvl:
            break
        if on:
            out.append(l)
    return "\n".join(out).strip()


def table(md):
    rows = [l for l in md.split("\n") if l.strip().startswith("|")]
    cells = [[strip_md(c) for c in r.strip().strip("|").split("|")] for r in rows]
    return [r for r in cells if not all(re.fullmatch(r":?-{2,}:?", c or "--") for c in r)]


def bullets(md):
    out = []
    for l in md.split("\n"):
        m = re.match(r"^\s*(?:\d+\.|[-*])\s+(.*)", l)
        if m:
            out.append(strip_md(m.group(1)))
    return out


class Deck:
    def __init__(self):
        self.p = Presentation()
        self.p.slide_width, self.p.slide_height = Cm(33.867), Cm(19.05)

    def _base(self, title):
        s = self.p.slides.add_slide(self.p.slide_layouts[5])
        t = s.shapes.title
        t.text = title
        for para in t.text_frame.paragraphs:
            for r in para.runs:
                r.font.size = Pt(28); r.font.bold = True; r.font.color.rgb = BLUE
        t.left, t.top, t.width, t.height = Cm(1.2), Cm(0.6), Cm(31.5), Cm(2.4)
        fb = s.shapes.add_textbox(Cm(1.2), Cm(17.9), Cm(31.5), Cm(0.9))
        fb.text_frame.text = FOOT
        fb.text_frame.paragraphs[0].runs[0].font.size = Pt(10)
        fb.text_frame.paragraphs[0].runs[0].font.color.rgb = GREY
        return s

    def title(self, title, sub):
        s = self.p.slides.add_slide(self.p.slide_layouts[0])
        s.shapes.title.text = title
        s.placeholders[1].text = sub
        return s

    def bullets(self, title, items, size=20):
        s = self._base(title)
        box = s.shapes.add_textbox(Cm(1.5), Cm(3.3), Cm(31), Cm(14.2))
        tf = box.text_frame; tf.word_wrap = True
        for i, it in enumerate(items or ["(none recorded)"]):
            para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            para.text = "• " + it
            para.space_after = Pt(8)
            for r in para.runs:
                r.font.size = Pt(size)
        return s

    def table(self, title, rows, col_widths=None, size=14, max_rows=12):
        rows = [r for r in rows if any(r)]
        if not rows:
            return self.bullets(title, ["(no data)"])
        head, body = rows[0], rows[1:]
        chunks = [body[i:i + max_rows] for i in range(0, max(len(body), 1), max_rows)] or [[]]
        for n, chunk in enumerate(chunks):
            s = self._base(title + (f" ({n+1}/{len(chunks)})" if len(chunks) > 1 else ""))
            ncol = len(head)
            shape = s.shapes.add_table(len(chunk) + 1, ncol, Cm(1.2), Cm(3.3), Cm(31.5), Cm(1.0 * (len(chunk) + 1)))
            tbl = shape.table
            if col_widths:
                for j, w in enumerate(col_widths[:ncol]):
                    tbl.columns[j].width = Cm(w)
            for i, r in enumerate([head] + chunk):
                for j in range(ncol):
                    cell = tbl.cell(i, j)
                    cell.text = (r[j] if j < len(r) else "")[:300]
                    for para in cell.text_frame.paragraphs:
                        for run in para.runs:
                            run.font.size = Pt(size)
                            run.font.bold = (i == 0)

    def image(self, title, path):
        s = self._base(title)
        if os.path.exists(path):
            pic = s.shapes.add_picture(path, Cm(1.2), Cm(3.2), height=Cm(14.3))
            if pic.width > Cm(31.5):
                ratio = Cm(31.5) / pic.width
                pic.width = Cm(31.5); pic.height = int(pic.height * ratio)
            pic.left = int((self.p.slide_width - pic.width) / 2)

    def save(self, out):
        self.p.save(out)


def case_slides(deck, md_path):
    text = open(md_path, encoding="utf-8").read().replace("\r\n", "\n")
    code = table(text)[1][0] if table(text) else os.path.basename(md_path)
    a1 = table(section(text, "A1."))
    facts = {r[0]: r[1] for r in a1[1:] if len(r) > 1}
    verdict = table(section(text, "A2."))
    deck.title(f"Death audit — case {code}",
               f"{facts.get('Age band / sex', '')} · {facts.get('Department / unit / place of death', '')}\n"
               f"Tier {verdict[-1][1] if verdict else ''} · for discussion")
    deck.table("Key facts", [["Item", "Entry"]] + [r[:2] for r in a1[1:]], col_widths=[9, 22.5], size=14)
    deck.table("Audit verdict (draft — committee to confirm)", verdict, col_widths=[14, 17.5], size=16)
    ev = table(section(text, "C2."))
    deck.table("Key events", [r[:3] for r in ev], col_widths=[5, 19.5, 7], size=12, max_rows=9)
    deck.table("Three Delays", table(section(text, "D1.")), col_widths=[9, 4, 18.5], size=13)
    deck.bullets("Principal findings", bullets(section(text, "A3.")), size=16)
    deck.table("Cause of death — certified vs corrected",
               [[r[0], r[1], r[3], r[5] if len(r) > 5 else ""] for r in table(section(text, "E1."))],
               col_widths=[6, 9, 11, 5.5], size=12)
    deck.table("Grading", [r[:3] for r in table(section(text, "PART F"))], col_widths=[8, 3, 20.5], size=11, max_rows=7)
    pts = [l for l in section(text, "PART F").split("\n") if "Points for committee decision" in l or re.match(r"^\s+\d+\.", l)]
    deck.bullets("For committee decision", [strip_md(re.sub(r"^.*?:\*\*", "", p)) for p in pts] or ["Confirm grades"], size=18)
    acts = table(section(text, "H2."))
    deck.table("Proposed actions", [[r[0], r[1], r[2], r[3], r[4], r[5]] for r in acts if len(r) >= 6],
               col_widths=[1.5, 4, 14, 3.5, 5.5, 3], size=10, max_rows=6)
    deck.bullets("Learning points", bullets(section(text, "H1.")), size=18)


def month_slides(deck, stats_path, cases, title):
    text = open(stats_path, encoding="utf-8").read().replace("\r\n", "\n")
    base = os.path.dirname(os.path.abspath(stats_path))
    n = re.search(r"Deaths analysed: \*\*(\d+)\*\*", text)
    deck.title(f"Mortality meeting — {title}", f"{n.group(1) if n else ''} deaths audited · de-identified")
    deck.table("Key indicators", table(section(text, "Key indicators")), col_widths=[18, 13.5], size=16)
    grading = table(section(text, "Table 9."))
    if grading:
        deck.table("Audit grading", grading, col_widths=[12, 9, 10.5], size=12, max_rows=11)
    for fig, label in [("fig06_pareto_cause.png", "Leading causes of death"), ("fig04_day_shift_heatmap.png", "When deaths happened"),
                       ("fig08_process_intervals.png", "Care process delays"), ("fig09_grading.png", "Grading"),
                       ("fig10_contributory.png", "Contributory factors"), ("fig11_mccd_errors.png", "MCCD errors"),
                       ("fig12_run_charts.png", "Monthly trends")]:
        p = os.path.join(base, "figures", fig)
        if os.path.exists(p):
            deck.image(label, p)
    if cases:
        agenda = []
        for c in cases:
            t = open(c, encoding="utf-8").read()
            v = {r[0]: r[1] for r in table(section(t, "A2."))[1:] if len(r) > 1}
            code = table(t)[1][0]
            agenda.append(f"Case {code}: {v.get('Avoidability (Indian classification)', '')} · main delay {v.get('Main delay (Three Delays model)', '')} · Tier {v.get('Review tier', '')}")
        deck.bullets("Cases for discussion", agenda, size=18)
        for c in cases:
            case_slides(deck, c)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("case"); p.add_argument("report"); p.add_argument("--out", required=True)
    p = sub.add_parser("month"); p.add_argument("stats"); p.add_argument("--cases", nargs="*", default=[])
    p.add_argument("--title", default=""); p.add_argument("--out", required=True)
    a = ap.parse_args()
    deck = Deck()
    if a.cmd == "case":
        case_slides(deck, a.report)
    else:
        month_slides(deck, a.stats, a.cases, a.title)
    deck.save(a.out)
    print(f"Slides: {a.out} ({len(deck.p.slides)} slides)")


if __name__ == "__main__":
    main()
