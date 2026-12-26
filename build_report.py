"""Assemble the IEEE-conference-style Word report from text modules + results."""
import os
import re

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

from report_front import LIT_TABLE, TITLE, front_matter
from report_refs import REFS
from report_results import results_blocks, fill

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(HERE, "figures")
OUT = os.path.join(HERE, "SEG2102_InfluxDB_Report_DRAFT_9.docx")

ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII", "XIII", "XIV", "XV", "XVI", "XVII", "XVIII", "XIX", "XX", "XXI", "XXII", "XXIII", "XXIV", "XXV"]
FONT = "Times New Roman"


# ------------------------------------------------------------- citations --
class Cites:
    def __init__(self):
        self.order = []

    def num(self, k):
        if k not in REFS:
            raise KeyError(k)
        if k not in self.order:
            self.order.append(k)
        return self.order.index(k) + 1

    def render(self, text):
        def rep(m):
            nums = sorted(self.num(k.strip().lstrip("@")) for k in m.group(1).split(","))
            return "".join(f"[{n}]" for n in nums)
        return re.sub(r"\[@([^\]]+)\]", rep, text)


# ------------------------------------------------------------ formatting --
def set_cols(section, n, space_in=0.2):
    sp = section._sectPr
    for c in sp.findall(qn("w:cols")):
        sp.remove(c)
    cols = OxmlElement("w:cols")
    cols.set(qn("w:num"), str(n))
    cols.set(qn("w:space"), str(int(space_in * 1440)))
    sp.append(cols)


def page_setup(section):
    section.page_width, section.page_height = Inches(8.27), Inches(11.69)
    section.top_margin = Inches(0.75)
    section.bottom_margin = Inches(1.0)
    section.left_margin = section.right_margin = Inches(0.625)


def para(doc, text="", size=10, bold=False, italic=False, align="justify",
         indent=True, before=0, after=0, smallcaps=False):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before, pf.space_after = Pt(before), Pt(after)
    pf.line_spacing = 1.0
    pf.alignment = {"justify": WD_ALIGN_PARAGRAPH.JUSTIFY,
                    "center": WD_ALIGN_PARAGRAPH.CENTER,
                    "left": WD_ALIGN_PARAGRAPH.LEFT}[align]
    if indent:
        pf.first_line_indent = Inches(0.14)
    if text:
        r = p.add_run(text)
        style_run(r, size, bold, italic, smallcaps)
    return p


def style_run(r, size=10, bold=False, italic=False, smallcaps=False):
    r.font.name = FONT
    r._element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    r.font.size = Pt(size)
    r.bold, r.italic = bold, italic
    r.font.small_caps = smallcaps


def cell_text(cell, text, size=7, bold=False, align="left"):
    cell.text = ""
    p = cell.paragraphs[0]
    p.paragraph_format.alignment = (WD_ALIGN_PARAGRAPH.CENTER if align == "center"
                                    else WD_ALIGN_PARAGRAPH.LEFT)
    p.paragraph_format.space_after = Pt(0)
    style_run(p.add_run(text), size, bold)


def shade(cell, hexcolor="D9E2F3"):
    tcPr = cell._tc.get_or_add_tcPr()
    s = OxmlElement("w:shd")
    s.set(qn("w:val"), "clear")
    s.set(qn("w:color"), "auto")
    s.set(qn("w:fill"), hexcolor)
    tcPr.append(s)


def table(doc, header, rows, caption, num, widths=None, size=7):
    c1 = para(doc, f"TABLE {ROMAN[num - 1]}", 8, align="center", indent=False,
              before=6, smallcaps=True)
    c2 = para(doc, caption, 8, align="center", indent=False, after=3,
              smallcaps=True)
    c1.paragraph_format.keep_with_next = True
    c2.paragraph_format.keep_with_next = True
    t = doc.add_table(rows=1, cols=len(header))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    for i, h in enumerate(header):
        cell_text(t.rows[0].cells[i], h, size, True, "center")
        shade(t.rows[0].cells[i])
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cell_text(cells[i], str(v), size,
                      align="left" if i == 0 or len(str(v)) > 18 else "center")
    for row in t.rows:                      # never split a row across pages
        row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
    if len(t.rows) <= 12:                   # keep short tables in one piece
        for row in t.rows[:-1]:
            for c in row.cells:
                for q in c.paragraphs:
                    q.paragraph_format.keep_with_next = True
    if not widths:
        widths = [3.3 / len(header)] * len(header)
    if widths:
        for row in t.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Inches(w)
    para(doc, "", 4, indent=False, after=2)
    return t



# ------------------------------------------------- IEEE algorithmic style --
ALGO_TOKEN = re.compile(r"(\*\*.+?\*\*|\*.+?\*|\^.+?\^|_\{.+?\})")


def algo_runs(p, text, size=8):
    """Add runs for markup: **bold**, *italic*, ^SMALL CAPS^, _{subscript}."""
    for part in ALGO_TOKEN.split(text):
        if not part:
            continue
        bold = italic = caps = sub = False
        if part.startswith("**"):
            part, bold = part[2:-2], True
        elif part.startswith("*"):
            part, italic = part[1:-1], True
        elif part.startswith("^"):
            part, caps = part[1:-1], True
        elif part.startswith("_{"):
            part, sub, italic = part[2:-1], True, True
        r = p.add_run(part)
        style_run(r, size, bold, italic, caps)
        if sub:
            r.font.subscript = True


def _border(el_pr, tag, edges):
    b = OxmlElement(tag)
    for edge, sz in edges.items():
        e = OxmlElement(f"w:{edge}")
        if sz:
            e.set(qn("w:val"), "single")
            e.set(qn("w:sz"), str(sz))
            e.set(qn("w:space"), "1")
            e.set(qn("w:color"), "000000")
        else:
            e.set(qn("w:val"), "nil")
        b.append(e)
    el_pr.append(b)


def render_algorithm(doc, label, title, lines):
    """Render pseudocode as in LaTeX algorithm/algpseudocode (IEEE papers):
    thick top rule, caption, thin rule, numbered body, thick bottom rule."""
    from docx.enum.text import WD_TAB_ALIGNMENT
    t = doc.add_table(rows=1, cols=1)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = t.rows[0].cells[0]
    cell.width = Inches(3.35)
    tcPr = cell._tc.get_or_add_tcPr()
    _border(tcPr, "w:tcBorders", {"top": 12, "left": 0, "bottom": 12, "right": 0})
    trPr = t.rows[0]._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:cantSplit"))
    # caption line with a thin rule underneath
    cap = cell.paragraphs[0]
    cap.paragraph_format.space_after = Pt(2)
    r = cap.add_run(label + " ")
    style_run(r, 8, True)
    style_run(cap.add_run(title), 8)
    pPr = cap._p.get_or_add_pPr()
    _border(pPr, "w:pBdr", {"bottom": 6})
    n = 0
    for kind, level, text, comment in lines:
        p = cell.add_paragraph()
        pf = p.paragraph_format
        pf.space_after = Pt(0)
        pf.space_before = Pt(0)
        pf.line_spacing = 1.0
        if kind in ("req", "ens"):
            pf.left_indent = Inches(0.5)
            pf.first_line_indent = Inches(-0.5)
            pf.space_before = Pt(1)
            style_run(p.add_run("Require:" if kind == "req" else "Ensure:"), 8, True)
            p.add_run("\t")
            pf.tab_stops.add_tab_stop(Inches(0.5))
            algo_runs(p, text)
            continue
        n += 1
        code_at = 0.3 + 0.17 * level
        pf.tab_stops.add_tab_stop(Inches(0.2), WD_TAB_ALIGNMENT.RIGHT)
        pf.tab_stops.add_tab_stop(Inches(code_at))
        pf.tab_stops.add_tab_stop(Inches(3.15), WD_TAB_ALIGNMENT.RIGHT)
        pf.left_indent = Inches(code_at)
        pf.first_line_indent = Inches(-code_at)
        style_run(p.add_run(f"\t{n}:\t"), 7)
        algo_runs(p, text)
        if comment:
            p.add_run("\t")
            style_run(p.add_run("\u25b7 "), 8)
            algo_runs(p, comment, 7.5)
    para(doc, "", 4, indent=False, after=2)



# -------------------------------------------------------------- equations --
_XSL = None


def _omml(mathml):
    """Convert MathML to an OMML <m:oMath> element with Office's own XSLT."""
    global _XSL
    from lxml import etree
    if _XSL is None:
        path = os.environ.get("MML2OMML",
                              r"C:\Program Files\Microsoft Office\root\Office16\MML2OMML.XSL")
        _XSL = etree.XSLT(etree.parse(path))
    res = _XSL(etree.fromstring(mathml.encode("utf8")))
    root = res.getroot()
    return root if root.tag.endswith("oMath") else root.find(".//{*}oMath")


def render_equation(doc, mathml, number):
    from docx.enum.text import WD_TAB_ALIGNMENT
    from docx.oxml import parse_xml
    from lxml import etree
    p = para(doc, "", 10, align="left", indent=False, before=4, after=4)
    pf = p.paragraph_format
    pf.tab_stops.add_tab_stop(Inches(1.67), WD_TAB_ALIGNMENT.CENTER)
    pf.tab_stops.add_tab_stop(Inches(3.35), WD_TAB_ALIGNMENT.RIGHT)
    style_run(p.add_run("\t"), 10)
    om = parse_xml(etree.tostring(_omml(mathml)))
    p._p.append(om)
    style_run(p.add_run(f"\t({number})"), 10)
    pf.keep_together = True

# ----------------------------------------------------------------- build --
# a web address, or a DOI (without the full stop that ends the reference)
LINK_RE = re.compile(r"(https?://\S+|10\.\d{4,}/\S*[^\s.])")


def add_link(p, text, url, size):
    """Append a clickable external hyperlink to paragraph p."""
    rid = p.part.relate_to(url, RT.HYPERLINK, is_external=True)
    h = OxmlElement("w:hyperlink")
    h.set(qn("r:id"), rid)
    run = p.add_run(text)
    style_run(run, size)
    run.font.color.rgb = RGBColor(0x05, 0x63, 0xC1)
    h.append(run._r)
    p._p.append(h)


def build(results, repo):
    doc = Document()
    st = doc.styles["Normal"]
    st.font.name, st.font.size = FONT, Pt(10)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    cites = Cites()

    # ---- cover page (single column) -----------------------------------
    s0 = doc.sections[0]
    page_setup(s0)
    set_cols(s0, 1)
    for line, sz, b in [
        ("SCHOOL OF ENGINEERING AND TECHNOLOGY", 12, True),
        ("FINAL ASSESSMENT FOR BSC (HONS) IN COMPUTER SCIENCE; BSC (HONS) "
         "INFORMATION TECHNOLOGY; BACHELOR OF SOFTWARE ENGINEERING (HONS); BSC "
         "(HONS) INFORMATION SYSTEMS (DATA ANALYTICS)", 11, True),
        ("YEAR 2; ACADEMIC SESSION SEPTEMBER 2026", 11, True),
        ("SEG2102 DATABASE MANAGEMENT SYSTEMS", 11, True),
        ("DUE DATE: BY END OF THE 27 DECEMBER (MONDAY), 2026", 11, True)]:
        para(doc, line, sz, b, align="center", indent=False, after=6)
    para(doc, "", after=12)
    para(doc, "Academic Honesty Acknowledgement", 12, True, align="center",
         indent=False, after=8)
    para(doc, "“We [STUDENT NAME 1], [STUDENT NAME 2], [STUDENT NAME 3] "
         "verify that this paper contains entirely our own work. We have not "
         "consulted with any outside person other than what was specified in the "
         "assignment requirements. Further, we have not copied or inadvertently "
         "copied ideas, sentences, or paragraphs from another student. We realize "
         "the penalties (refer to the student handbook of undergraduate programme) "
         "for any kind of copying or collaboration on any assignment.”",
         11, indent=False, after=14)
    t = doc.add_table(rows=5, cols=4)
    t.style = "Table Grid"
    for i, lab in enumerate(["", "Signature", "Student ID", "Name", "Date"]):
        cell_text(t.rows[i].cells[0], lab, 10, True)
    for j in range(1, 4):
        cell_text(t.rows[0].cells[j], f"Member {j}", 10, True, "center")
        for i in range(1, 5):
            cell_text(t.rows[i].cells[j], "", 10)

    # ---- title block (single column, new page) ------------------------
    s1 = doc.add_section(WD_SECTION.NEW_PAGE)
    page_setup(s1)
    set_cols(s1, 1)
    para(doc, TITLE, 22, align="center", indent=False, after=10)
    at = doc.add_table(rows=1, cols=3)
    for j in range(3):
        c = at.rows[0].cells[j]
        c.text = ""
        for k, (txt, it) in enumerate([
                (f"[Student Name {j + 1}]", False),
                ("School of Engineering and Technology", True),
                ("Sunway University", True),
                ("Subang Jaya, Malaysia", True),
                ("[student ID]@imail.sunway.edu.my", False)]):
            p = c.paragraphs[0] if k == 0 else c.add_paragraph()
            p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_after = Pt(0)
            style_run(p.add_run(txt), 10 if k == 0 else 9, False, it)
    para(doc, "", after=6)

    # ---- two-column body ----------------------------------------------
    s2 = doc.add_section(WD_SECTION.CONTINUOUS)
    page_setup(s2)
    set_cols(s2, 2)

    blocks = front_matter() + results_blocks(results, repo)
    # promote ("table", ..., "wide") to widetable
    blocks = [("widetable",) + tuple(b[1:6]) if b[0] == "table" and len(b) > 6
              and b[6] == "wide" else b for b in blocks]
    TKEYS = [("Comparison of Reviewed Studies", "lit"), ("Descriptive Statistics", "desc"),
             ("Ingestion Throughput", "ingest"), ("Query Latency in ms", "query"),
             ("Concurrency Scaling", "conc"), ("Q3 Latency (ms) Without", "mixed"),
             ("Query Selectivity", "sel"), ("Batch-Size Sensitivity", "batch"),
             ("Rollup-Interval Sensitivity", "roll"), ("Effect of Schema Design", "schema"),
             ("Data-Integrity Tests", "integ"), ("Access-Control Matrix", "acl"),
             ("Ablation of CATS Rules", "abl"), ("Cumulative Ablation", "inc"),
             ("Repeated-Trial Results", "trials"), ("Significance Tests", "sig"),
             ("Controlled Comparison", "ctrl"), ("Comparison With Published", "pub"),
             ("Group Member Contributions", "contrib"),
             ("Cardinality Sweep at 216,000", "card"), ("Fields-per-Point Sweep", "fields")]
    FKEYS = [("Methodology flowchart", "method"), ("CATS architecture", "arch"),
             ("Hourly campus means", "data"), ("Ingestion throughput vs. data volume", "ingest"),
             ("On-disk footprint", "storage"), ("Median query latency per query", "query"),
             ("concurrent writers", "conc"), ("number of devices", "sel"),
             ("Batch-size sensitivity", "batch"), ("Rollup-interval trade-off", "roll"),
             ("Distributions of repeated trials", "box"), ("Multi-metric comparison", "heat"),
             ("E15: (a) latency vs. series", "e15")]
    tmap, fmap, smap, emap = {}, {}, {}, {}
    tn = fn_ = a1 = a2 = a3 = 0
    for bl in blocks:
        kd = bl[0]
        if kd in ("table", "widetable", "littable", "contrib"):
            tn += 1
            cap = {"littable": "Comparison of Reviewed Studies",
                   "contrib": "Group Member Contributions"}.get(kd) or bl[3]
            for sub, key in TKEYS:
                if sub in cap and key not in tmap:
                    tmap[key] = ROMAN[tn - 1]
        elif kd == "fig":
            fn_ += 1
            for sub, key in FKEYS:
                if sub in bl[2] and key not in fmap:
                    fmap[key] = str(fn_)
        elif kd == "math":
            emap[bl[1]] = str(len(emap) + 1)
        elif kd == "h1":
            a1 += 1
            a2 = 0
        elif kd == "h3":
            a3 += 1
            if a1 < 99:
                smap.setdefault(bl[1], f"{ROMAN[a1 - 1]}-{chr(64 + a2)}{a3}")
        elif kd == "h2":
            a2 += 1
            a3 = 0
            if a1 < 99:
                smap.setdefault(bl[1], f"{ROMAN[a1 - 1]}-{chr(64 + a2)}")
        elif kd == "appendix":
            a1 = 99

    def resolve(text):
        def rep(m):
            kind_, key = m.group(1), m.group(2)
            if kind_ == "T":
                return tmap[key]
            if kind_ == "F":
                return fmap[key]
            if kind_ == "E":
                return emap[key]
            hits = [v for t_, v in smap.items() if t_.startswith(key)]
            if not hits:
                raise KeyError(key)
            return hits[0]
        return re.sub(r"\{([TFSE]):([^{}]+)\}", rep, text)

    def R_(text):
        return resolve(cites.render(fill(text, results, repo)))

    h1 = h2 = h3 = 0
    fig_n = 0
    tab_n = 0
    for blk in blocks:
        kind = blk[0]
        if kind == "abstract":
            txt = R_(blk[1])
            p = para(doc, "", 9, indent=False, after=4)
            style_run(p.add_run("Abstract—"), 9, True, True)
            style_run(p.add_run(txt), 9, True)
        elif kind == "keywords":
            p = para(doc, "", 9, indent=False, after=8)
            style_run(p.add_run("Index Terms—"), 9, True, True)
            style_run(p.add_run(blk[1]), 9, True)
        elif kind == "h1":
            h1 += 1
            h2 = h3 = 0
            para(doc, f"{ROMAN[h1 - 1]}. {blk[1].upper()}", 10, align="center",
                 indent=False, before=8, after=4,
                 smallcaps=True).paragraph_format.keep_with_next = True
        elif kind == "h2":
            h2 += 1
            h3 = 0
            para(doc, f"{chr(64 + h2)}. {blk[1]}", 10, italic=True,
                 align="left", indent=False, before=5,
                 after=3).paragraph_format.keep_with_next = True
        elif kind == "h3":
            h3 += 1
            para(doc, f"{h3}) {blk[1]}:", 10, italic=True, align="left",
                 indent=True, before=3, after=1).paragraph_format.keep_with_next = True
        elif kind == "p":
            txt = R_(blk[1])
            if "_{" in txt:
                pp = para(doc, "")
                for part in re.split(r"(_\{[^}]+\})", txt):
                    if part.startswith("_{"):
                        rr = pp.add_run(part[2:-1])
                        style_run(rr, 10, italic=True)
                        rr.font.subscript = True
                    elif part:
                        style_run(pp.add_run(part), 10)
            else:
                para(doc, txt)
        elif kind == "bullets":
            for b in blk[1]:
                p = para(doc, "", indent=False)
                p.paragraph_format.left_indent = Inches(0.18)
                p.paragraph_format.first_line_indent = Inches(-0.12)
                style_run(p.add_run("• " + R_(b)))
        elif kind == "algo":
            render_algorithm(doc, blk[1], blk[2], blk[3])
        elif kind == "code":
            t = doc.add_table(rows=1, cols=1)
            t.alignment = WD_TABLE_ALIGNMENT.CENTER
            cell = t.rows[0].cells[0]
            cell.width = Inches(3.35)
            _border(cell._tc.get_or_add_tcPr(), "w:tcBorders",
                    {"top": 6, "left": 0, "bottom": 6, "right": 0})
            t.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
            first = True
            for line in blk[1].split("\n"):
                cp = cell.paragraphs[0] if first else cell.add_paragraph()
                first = False
                cp.paragraph_format.space_after = Pt(0)
                cp.paragraph_format.line_spacing = 1.0
                r = cp.add_run(line if line else " ")
                r.font.name = "Courier New"
                r._element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), "Courier New")
                r.font.size = Pt(6.5)
            para(doc, blk[2], 8, align="center", indent=False, before=2, after=6)
        elif kind == "math":
            from equations import EQS
            render_equation(doc, EQS[blk[1]], emap[blk[1]])
        elif kind == "eq":
            para(doc, blk[1], 10, italic=True, align="center", indent=False,
                 before=3, after=3)
        elif kind == "fig":
            fig_n += 1
            p = para(doc, "", align="center", indent=False, before=4)
            p.add_run().add_picture(os.path.join(FIG, blk[1]),
                                    width=Inches(3.3))
            p.paragraph_format.keep_with_next = True
            para(doc, f"Fig. {fig_n}. {resolve(blk[2])}", 8, align="center",
                 indent=False, after=6)
        elif kind == "widetable":
            tab_n += 1
            _, header, rows, cap, widths = blk[:5]
            fsize = blk[5] if len(blk) > 5 else 7
            rows = [[resolve(cites.render(str(c))) for c in r] for r in rows]
            sct = doc.add_section(WD_SECTION.CONTINUOUS)
            page_setup(sct)
            set_cols(sct, 1)
            table(doc, header, rows, cap, tab_n, widths, fsize)
            sct = doc.add_section(WD_SECTION.CONTINUOUS)
            page_setup(sct)
            set_cols(sct, 2)
        elif kind == "table":
            tab_n += 1
            _, header, rows, cap = blk[:4]
            widths = blk[4] if len(blk) > 4 else None
            fsize = blk[5] if len(blk) > 5 else 7
            rows = [[resolve(cites.render(str(c))) for c in r] for r in rows]
            table(doc, header, rows, cap, tab_n, widths, fsize)
        elif kind == "littable":
            tab_n += 1
            # full-width section for the wide comparison table
            s = doc.add_section(WD_SECTION.CONTINUOUS)
            page_setup(s)
            set_cols(s, 1)
            rows = sorted(([cites.num(k), a, b, c] for k, a, b, c in LIT_TABLE),
                          key=lambda r: r[0])
            rows = [[f"[{n}]", a, b, c] for n, a, b, c in rows]
            table(doc, ["Ref.", "Problem Statement", "Algorithm / Methodology",
                        "Key Findings"], rows,
                  "Comparison of Reviewed Studies", tab_n,
                  [0.45, 2.15, 2.25, 2.15])
            s = doc.add_section(WD_SECTION.CONTINUOUS)
            page_setup(s)
            set_cols(s, 2)
        elif kind == "appendix":
            h2 = 0
            para(doc, "APPENDIX", 10, align="center", indent=False, before=8,
                 after=4, smallcaps=True)
        elif kind == "figA":
            p = para(doc, "", align="center", indent=False, before=4)
            p.add_run().add_picture(os.path.join(FIG, blk[1]), width=Inches(2.3 if "A2" in blk[1] else 3.3))
            p.paragraph_format.keep_with_next = True
            para(doc, blk[2], 8, align="center", indent=False, after=6)
        elif kind == "references":
            para(doc, "REFERENCES", 10, align="center", indent=False,
                 before=8, after=4, smallcaps=True).paragraph_format.keep_with_next = True
            for i, k in enumerate(cites.order, 1):
                # IEEE style: justified, hanging indent, [n] in its own tab
                # column, journal / proceedings / book titles in italics.
                p = para(doc, "", 8, indent=False, align="justify")
                p.paragraph_format.left_indent = Inches(0.3)
                p.paragraph_format.first_line_indent = Inches(-0.3)
                p.paragraph_format.tab_stops.add_tab_stop(Inches(0.3))
                p.paragraph_format.space_after = Pt(1)
                style_run(p.add_run(f"[{i}]\t"), 8)
                for j, part in enumerate(REFS[k].split("*")):
                    for piece in LINK_RE.split(part):
                        if not piece:
                            continue
                        if LINK_RE.fullmatch(piece):
                            url = piece if piece.startswith("http") else \
                                "https://doi.org/" + piece
                            add_link(p, piece, url, 8)
                        else:
                            style_run(p.add_run(piece), 8, italic=(j % 2 == 1))
        elif kind == "contrib":
            s = doc.add_section(WD_SECTION.CONTINUOUS)
            page_setup(s)
            set_cols(s, 1)
            tab_n += 1
            para(doc, f"Table {ROMAN[tab_n - 1]} lists the contribution of each "
                 "group member.", before=6).paragraph_format.keep_with_next = True
            table(doc, ["Student Name (ID)", "Contribution",
                        "Percentage of the overall participation"],
                  [[f"[Student Name {i}] ([ID])", "[tasks]", "[ ]%"]
                   for i in (1, 2, 3)],
                  "Group Member Contributions", tab_n, [2.2, 3.0, 1.8], 9)
        else:
            raise ValueError(kind)

    unused = [k for k in REFS if k not in cites.order]
    # make the repository address clickable wherever it appears in the text
    for p in doc.paragraphs:
        for run in list(p.runs):
            if repo in run.text:
                size = run.font.size.pt if run.font.size else 10
                pre, post = run.text.split(repo, 1)
                add_link(p, repo, repo, size)
                h = p._p[-1]
                run.text = pre
                run._r.addnext(h)
                tail = p.add_run(post)
                style_run(tail, size)
                h.addnext(tail._r)
    doc.save(OUT)
    return OUT, len(cites.order), unused, fig_n, tab_n


if __name__ == "__main__":
    import json
    R = os.path.join(HERE, "results")
    res = {n[:-5]: json.load(open(os.path.join(R, n)))
           for n in os.listdir(R) if n.endswith(".json")}
    repo = os.environ.get("REPO_URL",
                          "https://github.com/[your-group]/seg2102-influxdb-cats")
    print(build(res, repo))
