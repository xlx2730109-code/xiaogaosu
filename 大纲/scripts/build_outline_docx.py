# -*- coding: utf-8 -*-
r"""
Build publication-grade Word (.docx) for 《面向高机动无人系统XXX技术研究》技术测试大纲
(Round 3 — Zero-defect remediation incorporating all 3 Gemini Neon XHigh audit reports):
  1. True built-in TOC1/TOC2/TOC3 styles (name="toc 1/2/3") so manual Word "Update Entire Table" stays 1-page Roman I
  2. Strip all *Theme font overrides on Normal & Heading 1/2/3 + explicit exact line spacing & zero bCs on Heading 2
  3. Raw-XML <w:tc> set_table_col_widths (respects gridSpan & vMerge -> exact 8311 dxa on every row!)
  4. Intact single-page 表5-1 (starts Chapter 5 cleanly on fresh page -> zero blank merged col & zero orphan wraps)
  5. Dynamic cover metadata parsed from MD + wide right column (single-line approval number) + full-width spacing
  6. Harmonized 13pt inline OMML / 14pt display OMML, native \cdots (⋯) & \tau (τ), zero Pangu spaces around math
  7. Global unified checkboxes (□ 是　□ 否 / □ 合格　□ 不合格), 4-underscore temp/humidity, 100% MD-synced 附表1～附表6
  8. widowControl=1 on normal body + keep_with_next on 2.2 items + 1pt trailing lock paragraph after 附表6
"""
from __future__ import annotations

import re
import shutil
from pathlib import Path

import docx
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_COLOR_INDEX
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt, RGBColor

MD_PATH = Path(r"e:\HuanCun\Desktop\项目_小高速\大纲\面向高机动无人系统XXX技术研究_技术测试大纲.md")
IMG_BASE = Path(r"e:\HuanCun\Desktop\项目_小高速\大纲")
TMP_DIR = Path(r"E:\HuanCun\AI_tmp\Gemini\tmp_20261224_outline_docx")
TMP_DIR.mkdir(parents=True, exist_ok=True)
TMP_DOCX = TMP_DIR / "outline_build_tmp.docx"
FINAL_DOCX = Path(r"e:\HuanCun\Desktop\项目_小高速\大纲\面向高机动无人系统XXX技术研究_技术测试大纲_20261224.docx")


# ==============================================================================
# 1. Native LaTeX -> Word OMML (<m:oMath>) Recursive-Descent Converter
# ==============================================================================
def m_el(tag: str, attrib: dict | None = None):
    el = OxmlElement(f"m:{tag}")
    if attrib:
        for k, v in attrib.items():
            el.set(qn(f"m:{k}") if ":" not in k else qn(k), v)
    return el


def m_run(text: str, normal: bool = False, sz_half_pt: int = 26):
    r = m_el("r")
    if normal:
        mrpr = m_el("rPr")
        mrpr.append(m_el("nor"))
        r.append(mrpr)
    wrpr = OxmlElement("w:rPr")
    rfonts = OxmlElement("w:rFonts")
    rfonts.set(qn("w:ascii"), "Cambria Math")
    rfonts.set(qn("w:hAnsi"), "Cambria Math")
    rfonts.set(qn("w:eastAsia"), "仿宋")
    wrpr.append(rfonts)
    sz = OxmlElement("w:sz")
    sz.set(qn("w:val"), str(sz_half_pt))
    szCs = OxmlElement("w:szCs")
    szCs.set(qn("w:val"), str(sz_half_pt))
    wrpr.append(sz)
    wrpr.append(szCs)
    r.append(wrpr)
    t = m_el("t")
    if text.startswith(" ") or text.endswith(" "):
        t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    t.text = text
    r.append(t)
    return r


LATEX_SYMBOLS = {
    "Delta": ("Δ", True),
    "theta": ("θ", False),
    "eta": ("η", False),
    "tau": ("τ", False),
    "le": ("≤", True),
    "ge": ("≥", True),
    "times": ("×", True),
    "circ": ("°", True),
    "cdots": ("⋯", True),
    "dots": ("⋯", True),
    "min": ("min", True),
    "max": ("max", True),
    "qquad": ("    ", True),
    "quad": ("  ", True),
    ",": (" ", True),
    " ": (" ", True),
    "%": ("%", True),
}


class LatexParser:
    def __init__(self, s: str, sz_half_pt: int = 26):
        self.s = s.strip()
        self.n = len(self.s)
        self.i = 0
        self.sz = sz_half_pt

    def peek(self) -> str:
        return self.s[self.i] if self.i < self.n else ""

    def skip_ws(self):
        while self.i < self.n and self.s[self.i] in " \t\r\n":
            self.i += 1

    def read_group_str(self) -> str:
        self.skip_ws()
        if self.peek() == "{":
            self.i += 1
            depth = 1
            start = self.i
            while self.i < self.n and depth > 0:
                if self.s[self.i] == "{":
                    depth += 1
                elif self.s[self.i] == "}":
                    depth -= 1
                self.i += 1
            return self.s[start : self.i - 1]
        if self.peek() == "\\":
            return self.read_cmd()
        ch = self.s[self.i]
        self.i += 1
        return ch

    def read_cmd(self) -> str:
        assert self.s[self.i] == "\\"
        self.i += 1
        if self.i >= self.n:
            return "\\"
        if not self.s[self.i].isalpha():
            ch = self.s[self.i]
            self.i += 1
            return "\\" + ch
        start = self.i
        while self.i < self.n and self.s[self.i].isalpha():
            self.i += 1
        return "\\" + self.s[start : self.i]

    def parse_atom(self) -> list:
        self.skip_ws()
        if self.i >= self.n:
            return []
        ch = self.s[self.i]
        if ch == "{":
            grp = self.read_group_str()
            return LatexParser(grp, self.sz).parse_seq()
        if ch == "\\":
            cmd = self.read_cmd()[1:]
            if cmd == "frac":
                num_s = self.read_group_str()
                den_s = self.read_group_str()
                f = m_el("f")
                num = m_el("num")
                for e in LatexParser(num_s, self.sz).parse_seq():
                    num.append(e)
                den = m_el("den")
                for e in LatexParser(den_s, self.sz).parse_seq():
                    den.append(e)
                f.append(num)
                f.append(den)
                return [f]
            if cmd == "text":
                txt = self.read_group_str()
                return [m_run(txt, normal=True, sz_half_pt=self.sz)]
            if cmd == "sum":
                sub_el = None
                sup_el = None
                for _ in range(2):
                    self.skip_ws()
                    if self.peek() == "_":
                        self.i += 1
                        sub_el = LatexParser(self.read_group_str(), self.sz).parse_seq()
                    elif self.peek() == "^":
                        self.i += 1
                        sup_el = LatexParser(self.read_group_str(), self.sz).parse_seq()
                summand = self.parse_single_term_with_scripts()
                nary = m_el("nary")
                npr = m_el("naryPr")
                npr.append(m_el("chr", {"val": "∑"}))
                npr.append(m_el("limLoc", {"val": "undOvr"}))
                nary.append(npr)
                sub_box = m_el("sub")
                for e in (sub_el or []):
                    sub_box.append(e)
                sup_box = m_el("sup")
                for e in (sup_el or []):
                    sup_box.append(e)
                e_box = m_el("e")
                for e in summand:
                    e_box.append(e)
                nary.append(sub_box)
                nary.append(sup_box)
                nary.append(e_box)
                return [nary]
            if cmd in LATEX_SYMBOLS:
                sym, is_nor = LATEX_SYMBOLS[cmd]
                return [m_run(sym, normal=is_nor, sz_half_pt=self.sz)]
            return [m_run(cmd, normal=True, sz_half_pt=self.sz)]

        self.i += 1
        if ch == "-":
            return [m_run("−", normal=True, sz_half_pt=self.sz)]
        if ch in "0123456789.,=+-/()[]%<>":
            if ch.isdigit():
                buf = ch
                while self.i < self.n and (self.s[self.i].isdigit() or (self.s[self.i] == "." and self.i + 1 < self.n and self.s[self.i + 1].isdigit())):
                    buf += self.s[self.i]
                    self.i += 1
                return [m_run(buf, normal=True, sz_half_pt=self.sz)]
            return [m_run(ch, normal=True, sz_half_pt=self.sz)]
        return [m_run(ch, normal=False, sz_half_pt=self.sz)]

    def parse_single_term_with_scripts(self) -> list:
        base = self.parse_atom()
        if not base:
            return []
        sub_nodes = None
        sup_nodes = None
        for _ in range(2):
            self.skip_ws()
            if self.peek() == "_":
                self.i += 1
                sub_nodes = LatexParser(self.read_group_str(), self.sz).parse_seq()
            elif self.peek() == "^":
                self.i += 1
                sup_nodes = LatexParser(self.read_group_str(), self.sz).parse_seq()
        if sub_nodes is not None and sup_nodes is not None:
            box = m_el("sSubSup")
            e_box = m_el("e")
            for x in base: e_box.append(x)
            s_box = m_el("sub")
            for x in sub_nodes: s_box.append(x)
            p_box = m_el("sup")
            for x in sup_nodes: p_box.append(x)
            box.append(e_box); box.append(s_box); box.append(p_box)
            return [box]
        if sub_nodes is not None:
            box = m_el("sSub")
            e_box = m_el("e")
            for x in base: e_box.append(x)
            s_box = m_el("sub")
            for x in sub_nodes: s_box.append(x)
            box.append(e_box); box.append(s_box)
            return [box]
        if sup_nodes is not None:
            # Render 35^\circ directly as upright ° at baseline (matching plain-text 35°)
            if len(sup_nodes) == 1 and sup_nodes[0].tag == qn("m:r"):
                t_el = sup_nodes[0].find(qn("m:t"))
                if t_el is not None and t_el.text == "°":
                    return base + sup_nodes
            box = m_el("sSup")
            e_box = m_el("e")
            for x in base: e_box.append(x)
            p_box = m_el("sup")
            for x in sup_nodes: p_box.append(x)
            box.append(e_box); box.append(p_box)
            return [box]
        return base

    def parse_seq(self) -> list:
        res = []
        while True:
            self.skip_ws()
            if self.i >= self.n:
                break
            nodes = self.parse_single_term_with_scripts()
            if not nodes:
                break
            res.extend(nodes)
        return res


def make_omath(latex: str, sz_half_pt: int = 26):
    om = m_el("oMath")
    for node in LatexParser(latex, sz_half_pt=sz_half_pt).parse_seq():
        om.append(node)
    return om


def make_omath_para(latex: str, jc: str = "center", sz_half_pt: int = 28):
    omp = m_el("oMathPara")
    pr = m_el("oMathParaPr")
    pr.append(m_el("jc", {"val": jc}))
    omp.append(pr)
    omp.append(make_omath(latex, sz_half_pt=sz_half_pt))
    return omp


# ==============================================================================
# 2. OOXML Typography Helpers
# ==============================================================================
SI_WESTERN_CHARS = set("°·μ±×≤≥℃")


def clear_theme_rfonts(rfonts):
    for attr in ("w:asciiTheme", "w:eastAsiaTheme", "w:hAnsiTheme", "w:cstheme"):
        k = qn(attr)
        if k in rfonts.attrib:
            del rfonts.attrib[k]


def disable_autospace(ppr):
    for tag in ("w:autoSpaceDE", "w:autoSpaceDN"):
        el = ppr.find(qn(tag))
        if el is None:
            el = OxmlElement(tag)
            ppr.append(el)
        el.set(qn("w:val"), "0")


def set_run_font(run, ea_font: str, ascii_font: str, size_pt: float,
                 bold: bool = False, color_rgb: tuple | None = None,
                 highlight: bool = False, hint: str = "eastAsia"):
    run.bold = bold
    run.font.name = ascii_font
    run.font.size = Pt(size_pt)
    if color_rgb:
        run.font.color.rgb = RGBColor(*color_rgb)
    if highlight:
        run.font.highlight_color = WD_COLOR_INDEX.YELLOW
    rpr = run._r.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.insert(0, rfonts)
    clear_theme_rfonts(rfonts)
    rfonts.set(qn("w:ascii"), ascii_font)
    rfonts.set(qn("w:hAnsi"), ascii_font)
    rfonts.set(qn("w:cs"), ascii_font)
    rfonts.set(qn("w:eastAsia"), ea_font)
    rfonts.set(qn("w:hint"), hint)
    sz_cs = rpr.find(qn("w:szCs"))
    if sz_cs is None:
        sz_cs = OxmlElement("w:szCs")
        rpr.append(sz_cs)
    sz_cs.set(qn("w:val"), str(int(round(size_pt * 2))))


def add_si_split_text(p, text: str, ea_font: str = "仿宋", ascii_font: str = "Times New Roman",
                      size_pt: float = 14.0, bold: bool = False, highlight: bool = False):
    if not text:
        return
    buf = ""
    is_si = text[0] in SI_WESTERN_CHARS
    for ch in text:
        cur_si = ch in SI_WESTERN_CHARS
        if cur_si != is_si and buf:
            r = p.add_run(buf)
            if is_si:
                set_run_font(r, "Times New Roman", "Times New Roman", size_pt, bold=bold, highlight=highlight, hint="default")
            else:
                set_run_font(r, ea_font, ascii_font, size_pt, bold=bold, highlight=highlight, hint="eastAsia")
            buf = ch
            is_si = cur_si
        else:
            buf += ch
    if buf:
        r = p.add_run(buf)
        if is_si:
            set_run_font(r, "Times New Roman", "Times New Roman", size_pt, bold=bold, highlight=highlight, hint="default")
        else:
            set_run_font(r, ea_font, ascii_font, size_pt, bold=bold, highlight=highlight, hint="eastAsia")


def add_rich_inline(p, text: str, ea_font: str = "仿宋", ascii_font: str = "Times New Roman",
                    size_pt: float = 14.0, bold: bool = False):
    # Strip Markdown readability spaces adjacent to inline $...$ math (zero Pangu space in Word)
    text = re.sub(r"([\u4e00-\u9fff（）《》、，。：；])\s+(\$[^$\n]+\$)", r"\1\2", text)
    text = re.sub(r"(\$[^$\n]+\$)\s+([\u4e00-\u9fff（）《》、，。：；])", r"\1\2", text)
    pattern = re.compile(r"(⚠️[^⚠️]+⚠️|\$[^$\n]+\$)")
    pos = 0
    # Slightly harmonize 14pt body inline math to 13pt (sz=26) so Cambria Math weight matches 仿宋四号
    sz_half = 26 if abs(size_pt - 14.0) < 0.01 else int(round(size_pt * 2))
    for m in pattern.finditer(text):
        if m.start() > pos:
            add_si_split_text(p, text[pos : m.start()], ea_font=ea_font, ascii_font=ascii_font, size_pt=size_pt, bold=bold)
        tok = m.group(0)
        if tok.startswith("⚠️") and tok.endswith("⚠️"):
            inner = tok[2:-2]
            sub_parts = re.split(r"(\$[^$\n]+\$)", inner)
            for sp in sub_parts:
                if not sp:
                    continue
                if sp.startswith("$") and sp.endswith("$"):
                    p._p.append(make_omath(sp[1:-1], sz_half_pt=sz_half))
                else:
                    add_si_split_text(p, sp, ea_font=ea_font, ascii_font=ascii_font, size_pt=size_pt, bold=bold, highlight=True)
        elif tok.startswith("$") and tok.endswith("$"):
            p._p.append(make_omath(tok[1:-1], sz_half_pt=sz_half))
        pos = m.end()
    if pos < len(text):
        add_si_split_text(p, text[pos:], ea_font=ea_font, ascii_font=ascii_font, size_pt=size_pt, bold=bold)


def set_para_format(p, align=WD_ALIGN_PARAGRAPH.JUSTIFY, first_line_chars: int = 0,
                    line_pt: float | None = 23.0, before_pt: float = 0.0, after_pt: float = 0.0,
                    keep_next: bool = False, keep_together: bool = False, outline_lvl: int | None = None,
                    page_break_before: bool = False, widow_ctrl: bool = True):
    pf = p.paragraph_format
    pf.alignment = align
    pf.space_before = Pt(before_pt)
    pf.space_after = Pt(after_pt)
    pf.keep_with_next = keep_next
    pf.keep_together = keep_together
    pf.page_break_before = page_break_before
    pf.widow_control = widow_ctrl

    ppr = p._p.get_or_add_pPr()
    disable_autospace(ppr)
    wc = ppr.find(qn("w:widowControl"))
    if wc is None:
        wc = OxmlElement("w:widowControl")
        ppr.append(wc)
    wc.set(qn("w:val"), "1" if widow_ctrl else "0")

    if line_pt is not None:
        sp = ppr.find(qn("w:spacing"))
        if sp is None:
            sp = OxmlElement("w:spacing")
            ppr.append(sp)
        sp.set(qn("w:line"), str(int(round(line_pt * 20))))
        sp.set(qn("w:lineRule"), "exact")
    else:
        # Explicitly override Normal's exact line spacing so inline images & display equations are NEVER clipped!
        sp = ppr.find(qn("w:spacing"))
        if sp is None:
            sp = OxmlElement("w:spacing")
            ppr.append(sp)
        sp.set(qn("w:line"), "240")
        sp.set(qn("w:lineRule"), "auto")

    ind = ppr.find(qn("w:ind"))
    if ind is None:
        ind = OxmlElement("w:ind")
        ppr.append(ind)
    if first_line_chars > 0:
        ind.set(qn("w:firstLineChars"), str(first_line_chars * 100))
        ind.set(qn("w:firstLine"), str(int(first_line_chars * 280)))
    else:
        ind.set(qn("w:firstLineChars"), "0")
        ind.set(qn("w:firstLine"), "0")

    if outline_lvl is not None:
        ol = ppr.find(qn("w:outlineLvl"))
        if ol is None:
            ol = OxmlElement("w:outlineLvl")
            ppr.append(ol)
        ol.set(qn("w:val"), str(outline_lvl))


def add_field(p, instr: str, font_name: str = "Times New Roman", size_pt: float = 10.5):
    r_beg = p.add_run()
    fld1 = OxmlElement("w:fldChar")
    fld1.set(qn("w:fldCharType"), "begin")
    r_beg._r.append(fld1)

    r_ins = p.add_run()
    it = OxmlElement("w:instrText")
    it.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    it.text = f" {instr} "
    r_ins._r.append(it)

    r_sep = p.add_run()
    fld2 = OxmlElement("w:fldChar")
    fld2.set(qn("w:fldCharType"), "separate")
    r_sep._r.append(fld2)

    r_txt = p.add_run("1")
    set_run_font(r_txt, "仿宋", font_name, size_pt, hint="default")

    r_end = p.add_run()
    fld3 = OxmlElement("w:fldChar")
    fld3.set(qn("w:fldCharType"), "end")
    r_end._r.append(fld3)


def set_cell_margins(cell, top_dxa=65, bottom_dxa=65, left_dxa=80, right_dxa=80):
    tcPr = cell._tc.get_or_add_tcPr()
    old = tcPr.find(qn("w:tcMar"))
    if old is not None:
        tcPr.remove(old)
    tcMar = OxmlElement("w:tcMar")
    for side, val in (("top", top_dxa), ("bottom", bottom_dxa), ("left", left_dxa), ("right", right_dxa)):
        el = OxmlElement(f"w:{side}")
        el.set(qn("w:w"), str(val))
        el.set(qn("w:type"), "dxa")
        tcMar.append(el)
    tcPr.append(tcMar)


def set_table_grid_borders(table, outer_sz: int = 10, inner_sz: int = 6):
    tblPr = table._tbl.tblPr
    borders = tblPr.find(qn("w:tblBorders"))
    if borders is not None:
        tblPr.remove(borders)
    if inner_sz > 0:
        in_h = f'<w:insideH w:val="single" w:sz="{inner_sz}" w:space="0" w:color="000000"/>'
        in_v = f'<w:insideV w:val="single" w:sz="{inner_sz}" w:space="0" w:color="000000"/>'
    else:
        in_h = '<w:insideH w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        in_v = '<w:insideV w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
    borders = parse_xml(f"""
        <w:tblBorders {nsdecls("w")}>
            <w:top w:val="single" w:sz="{outer_sz}" w:space="0" w:color="000000"/>
            <w:bottom w:val="single" w:sz="{outer_sz}" w:space="0" w:color="000000"/>
            <w:left w:val="single" w:sz="{outer_sz}" w:space="0" w:color="000000"/>
            <w:right w:val="single" w:sz="{outer_sz}" w:space="0" w:color="000000"/>
            {in_h}
            {in_v}
        </w:tblBorders>
    """)
    tblPr.append(borders)


def set_row_cant_split(row):
    trPr = row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:cantSplit"))


def set_row_header(row):
    trPr = row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:tblHeader"))


def set_row_height(row, cm_val: float, rule: str = "atLeast"):
    trPr = row._tr.get_or_add_trPr()
    trH = OxmlElement("w:trHeight")
    trH.set(qn("w:val"), str(int(round(cm_val * 566.93))))
    trH.set(qn("w:hRule"), rule)
    trPr.append(trH)


def set_table_col_widths(table, widths_cm: list[float]):
    """Set fixed layout + tblGrid + EXACT raw-XML <w:tc> widths (respecting gridSpan & vMerge)."""
    table.autofit = False
    tblPr = table._tbl.tblPr
    old_lay = tblPr.find(qn("w:tblLayout"))
    if old_lay is not None:
        tblPr.remove(old_lay)
    tblLayout = OxmlElement("w:tblLayout")
    tblLayout.set(qn("w:type"), "fixed")
    tblPr.append(tblLayout)

    widths_dxa = [int(round(w * 566.93)) for w in widths_cm]
    if abs(sum(widths_dxa) - 8311) <= 5:
        widest = max(range(len(widths_dxa)), key=lambda idx: widths_dxa[idx])
        widths_dxa[widest] += 8311 - sum(widths_dxa)
    total_dxa = sum(widths_dxa)
    tblW = tblPr.find(qn("w:tblW"))
    if tblW is None:
        tblW = OxmlElement("w:tblW")
        tblPr.append(tblW)
    tblW.set(qn("w:w"), str(total_dxa))
    tblW.set(qn("w:type"), "dxa")

    tblGrid = table._tbl.tblGrid
    if tblGrid is not None:
        for child in list(tblGrid):
            tblGrid.remove(child)
        for d in widths_dxa:
            gc = OxmlElement("w:gridCol")
            gc.set(qn("w:w"), str(d))
            tblGrid.append(gc)

    for tr in table._tbl.findall(qn("w:tr")):
        col_idx = 0
        for tc in tr.findall(qn("w:tc")):
            tcPr = tc.find(qn("w:tcPr"))
            if tcPr is None:
                tcPr = OxmlElement("w:tcPr")
                tc.insert(0, tcPr)
            gs = tcPr.find(qn("w:gridSpan"))
            span = int(gs.get(qn("w:val"))) if gs is not None else 1
            cell_dxa = sum(widths_dxa[col_idx : col_idx + span])
            tcW = tcPr.find(qn("w:tcW"))
            if tcW is None:
                tcW = OxmlElement("w:tcW")
                tcPr.insert(0, tcW)
            tcW.set(qn("w:w"), str(cell_dxa))
            tcW.set(qn("w:type"), "dxa")
            col_idx += span


def clear_cell_paragraphs(cell):
    tc = cell._tc
    ps = tc.findall(qn("w:p"))
    for extra in ps[1:]:
        tc.remove(extra)


def set_tc_borders_and_shading_el(tc, borders: tuple | None, fill_hex: str | None, margins: tuple):
    """Apply tcBorders -> shd -> tcMar -> vAlign in STRICT OOXML CT_TcPr schema order on raw <w:tc>."""
    tcPr = tc.find(qn("w:tcPr"))
    if tcPr is None:
        tcPr = OxmlElement("w:tcPr")
        tc.insert(0, tcPr)
    for tag in ("w:tcBorders", "w:shd", "w:tcMar", "w:vAlign"):
        old = tcPr.find(qn(tag))
        if old is not None:
            tcPr.remove(old)
    if borders is not None:
        t_sz, b_sz, l_sz, r_sz = borders
        def b_xml(side: str, sz: int) -> str:
            if sz <= 0:
                return f'<w:{side} w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
            return f'<w:{side} w:val="single" w:sz="{sz}" w:space="0" w:color="000000"/>'
        tcPr.append(parse_xml(f"""
            <w:tcBorders {nsdecls("w")}>
                {b_xml("top", t_sz)}
                {b_xml("bottom", b_sz)}
                {b_xml("left", l_sz)}
                {b_xml("right", r_sz)}
            </w:tcBorders>
        """))
    if fill_hex:
        tcPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:val="clear" w:color="auto" w:fill="{fill_hex}"/>'))
    top_dxa, bot_dxa, left_dxa, right_dxa = margins
    tcMar = OxmlElement("w:tcMar")
    for side, val in (("top", top_dxa), ("bottom", bot_dxa), ("left", left_dxa), ("right", right_dxa)):
        el = OxmlElement(f"w:{side}")
        el.set(qn("w:w"), str(val))
        el.set(qn("w:type"), "dxa")
        tcMar.append(el)
    tcPr.append(tcMar)
    va = OxmlElement("w:vAlign")
    va.set(qn("w:val"), "center")
    tcPr.append(va)


def set_table_three_line_borders(table):
    """Standard GB/academic three-line table: 1.5pt top/bottom (sz=12), no vertical/insideH."""
    tblPr = table._tbl.tblPr
    borders = tblPr.find(qn("w:tblBorders"))
    if borders is not None:
        tblPr.remove(borders)
    borders = parse_xml(f"""
        <w:tblBorders {nsdecls("w")}>
            <w:top w:val="single" w:sz="12" w:space="0" w:color="000000"/>
            <w:bottom w:val="single" w:sz="12" w:space="0" w:color="000000"/>
            <w:left w:val="none" w:sz="0" w:space="0" w:color="auto"/>
            <w:right w:val="none" w:sz="0" w:space="0" w:color="auto"/>
            <w:insideH w:val="none" w:sz="0" w:space="0" w:color="auto"/>
            <w:insideV w:val="none" w:sz="0" w:space="0" w:color="auto"/>
        </w:tblBorders>
    """)
    tblPr.append(borders)


def fill_cell(cell, text: str, ea_font: str = "仿宋", size_pt: float = 10.5,
              bold: bool = False, align=WD_ALIGN_PARAGRAPH.CENTER,
              line_pt: float = 15.0, shade: str | None = None,
              margins: tuple = (60, 60, 75, 75), explicit_borders: tuple | None = None,
              keep_next: bool = False):
    clear_cell_paragraphs(cell)
    set_tc_borders_and_shading_el(cell._tc, explicit_borders, shade, margins)
    sub_lines = text.split("\n")
    for idx, sub in enumerate(sub_lines):
        p = cell.paragraphs[0] if idx == 0 else cell.add_paragraph()
        p.text = ""
        set_para_format(p, align=align, first_line_chars=0, line_pt=line_pt, before_pt=0, after_pt=0,
                        keep_next=keep_next, widow_ctrl=False)
        add_rich_inline(p, sub, ea_font=ea_font, ascii_font="Times New Roman", size_pt=size_pt, bold=bold)


def configure_a4_section(sec, top_cm=2.54, bot_cm=2.54, left_cm=3.17, right_cm=3.17):
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.top_margin = Cm(top_cm)
    sec.bottom_margin = Cm(bot_cm)
    sec.left_margin = Cm(left_cm)
    sec.right_margin = Cm(right_cm)
    sec.header_distance = Cm(1.50)
    sec.footer_distance = Cm(1.75)


def set_section_page_num(sec, fmt: str = "decimal", start: int | None = None):
    sectPr = sec._sectPr
    pg = sectPr.find(qn("w:pgNumType"))
    if pg is None:
        pg = OxmlElement("w:pgNumType")
        sectPr.append(pg)
    pg.set(qn("w:fmt"), fmt)
    if start is not None:
        pg.set(qn("w:start"), str(start))


# ==============================================================================
# 3. Document Base Setup (Theme-Free Headings, True Built-in TOC1/2/3, 261115 Body)
# ==============================================================================
def inject_builtin_toc_styles(doc: docx.Document):
    """Define genuine Word built-in styleId=TOC1/TOC2/TOC3 (name='toc 1/2/3') in styles.xml.
    Match 261115: ALL TOC levels non-bold & identical 11pt (sz=22) so EVERY dot leader and page
    number has 100% uniform thickness while fitting cleanly on 1 single Roman page I."""
    styles_el = doc.styles.element
    specs = [
        ("TOC1", "toc 1", 22, False, 30, 10, 340, 0),
        ("TOC2", "toc 2", 22, False, 0, 0, 320, 280),
        ("TOC3", "toc 3", 22, False, 0, 0, 320, 560),
    ]
    for sid, sname, sz_half, is_bold, bef, aft, line_dxa, left_dxa in specs:
        for existing in list(styles_el.findall(qn("w:style"))):
            if existing.get(qn("w:styleId")) == sid:
                styles_el.remove(existing)
            else:
                nm = existing.find(qn("w:name"))
                if nm is not None and nm.get(qn("w:val"), "").lower() == sname:
                    styles_el.remove(existing)
        b_xml = "<w:b/><w:bCs/>" if is_bold else ""
        st_xml = f"""
        <w:style {nsdecls("w")} w:type="paragraph" w:styleId="{sid}">
            <w:name w:val="{sname}"/>
            <w:basedOn w:val="Normal"/>
            <w:next w:val="Normal"/>
            <w:uiPriority w:val="39"/>
            <w:pPr>
                <w:widowControl w:val="0"/>
                <w:autoSpaceDE w:val="0"/>
                <w:autoSpaceDN w:val="0"/>
                <w:tabs><w:tab w:val="right" w:leader="dot" w:pos="8311"/></w:tabs>
                <w:spacing w:before="{bef}" w:after="{aft}" w:line="{line_dxa}" w:lineRule="exact"/>
                <w:ind w:left="{left_dxa}" w:firstLine="0" w:firstLineChars="0"/>
            </w:pPr>
            <w:rPr>
                <w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman" w:eastAsia="仿宋"/>
                {b_xml}
                <w:color w:val="000000"/>
                <w:sz w:val="{sz_half}"/>
                <w:szCs w:val="{sz_half}"/>
            </w:rPr>
        </w:style>
        """
        styles_el.append(parse_xml(st_xml))


def configure_base_styles(doc: docx.Document):
    # Clean docDefaults rFonts so no Calibri/DengXian theme leaks anywhere
    dd = doc.styles.element.find(qn("w:docDefaults"))
    if dd is not None:
        rpr_def = dd.find(f".//{qn('w:rPr')}")
        if rpr_def is not None:
            rf = rpr_def.find(qn("w:rFonts"))
            if rf is not None:
                clear_theme_rfonts(rf)
                rf.set(qn("w:ascii"), "Times New Roman")
                rf.set(qn("w:hAnsi"), "Times New Roman")
                rf.set(qn("w:cs"), "Times New Roman")
                rf.set(qn("w:eastAsia"), "仿宋")

    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(14)
    nrpr = normal.element.get_or_add_rPr()
    nrf = nrpr.find(qn("w:rFonts"))
    if nrf is None:
        nrf = OxmlElement("w:rFonts")
        nrpr.insert(0, nrf)
    clear_theme_rfonts(nrf)
    nrf.set(qn("w:ascii"), "Times New Roman")
    nrf.set(qn("w:hAnsi"), "Times New Roman")
    nrf.set(qn("w:eastAsia"), "仿宋")
    nrf.set(qn("w:cs"), "Times New Roman")
    nppr = normal.element.get_or_add_pPr()
    disable_autospace(nppr)
    nsp = nppr.find(qn("w:spacing"))
    if nsp is None:
        nsp = OxmlElement("w:spacing")
        nppr.append(nsp)
    nsp.set(qn("w:before"), "0")
    nsp.set(qn("w:after"), "0")
    nsp.set(qn("w:line"), "460")
    nsp.set(qn("w:lineRule"), "exact")

    h_specs = [
        ("Heading 1", "黑体", 16.0, True, 0, 10.0, 8.0),
        ("Heading 2", "楷体", 16.0, False, 1, 6.0, 6.0),
        ("Heading 3", "楷体", 14.0, True, 2, 8.0, 4.0),
    ]
    for sname, ea, sz, bld, olvl, sb, sa in h_specs:
        st = doc.styles[sname]
        st.font.name = "Times New Roman"
        st.font.size = Pt(sz)
        st.font.bold = bld
        st.font.color.rgb = RGBColor(0, 0, 0)
        rpr = st.element.get_or_add_rPr()
        rf = rpr.find(qn("w:rFonts"))
        if rf is None:
            rf = OxmlElement("w:rFonts")
            rpr.insert(0, rf)
        clear_theme_rfonts(rf)
        rf.set(qn("w:ascii"), "Times New Roman")
        rf.set(qn("w:hAnsi"), "Times New Roman")
        rf.set(qn("w:eastAsia"), ea)
        rf.set(qn("w:cs"), "Times New Roman")
        if not bld:
            for btag in ("w:b", "w:bCs"):
                bel = rpr.find(qn(btag))
                if bel is not None:
                    rpr.remove(bel)
        ppr = st.element.get_or_add_pPr()
        disable_autospace(ppr)
        ol = ppr.find(qn("w:outlineLvl"))
        if ol is None:
            ol = OxmlElement("w:outlineLvl")
            ppr.append(ol)
        ol.set(qn("w:val"), str(olvl))
        old_sp = ppr.find(qn("w:spacing"))
        if old_sp is not None:
            ppr.remove(old_sp)
        sp = OxmlElement("w:spacing")
        sp.set(qn("w:before"), str(int(round(sb * 20))))
        sp.set(qn("w:after"), str(int(round(sa * 20))))
        sp.set(qn("w:line"), "460")
        sp.set(qn("w:lineRule"), "exact")
        ppr.append(sp)
        st.paragraph_format.keep_with_next = True
        st.paragraph_format.widow_control = True

    inject_builtin_toc_styles(doc)

    settings = doc.settings.element
    old_csc = settings.find(qn("w:characterSpacingControl"))
    if old_csc is not None:
        settings.remove(old_csc)
    csc = OxmlElement("w:characterSpacingControl")
    csc.set(qn("w:val"), "compressPunctuation")
    settings.append(csc)
    upd = OxmlElement("w:updateFields")
    upd.set(qn("w:val"), "true")
    settings.append(upd)


def parse_md_header_meta(lines: list[str]) -> dict[str, str]:
    meta = {
        "项目名称": "面向高机动无人系统XXX技术研究",
        "任务来源": "XXXX",
        "立项批复文号": "XXX",
    }
    for ln in lines[:20]:
        s = ln.strip()
        for k in list(meta.keys()):
            if s.startswith(f"{k}："):
                meta[k] = s[len(k) + 1 :].strip()
    return meta


def build_cover_page(doc: docx.Document, md_meta: dict[str, str]):
    sec0 = doc.sections[0]
    configure_a4_section(sec0)
    sec0.footer.is_linked_to_previous = False
    sec0.header.is_linked_to_previous = False

    for _ in range(3):
        p = doc.add_paragraph()
        set_para_format(p, align=WD_ALIGN_PARAGRAPH.CENTER, line_pt=24.0, widow_ctrl=False)

    p1 = doc.add_paragraph()
    set_para_format(p1, align=WD_ALIGN_PARAGRAPH.CENTER, line_pt=36.0, before_pt=18, after_pt=12, widow_ctrl=False)
    add_si_split_text(p1, f"《{md_meta['项目名称']}》", ea_font="黑体", size_pt=22.0, bold=True)

    p2 = doc.add_paragraph()
    set_para_format(p2, align=WD_ALIGN_PARAGRAPH.CENTER, line_pt=42.0, before_pt=12, after_pt=24, widow_ctrl=False)
    add_si_split_text(p2, "技　术　测　试　大　纲", ea_font="黑体", size_pt=28.0, bold=True)

    for _ in range(6):
        p = doc.add_paragraph()
        set_para_format(p, align=WD_ALIGN_PARAGRAPH.CENTER, line_pt=24.0, widow_ctrl=False)

    meta_rows = [
        ("项目名称：", md_meta["项目名称"]),
        ("任务来源：", md_meta["任务来源"]),
        ("立项批复文号：", md_meta["立项批复文号"]),
        ("编制单位：", "北京交通大学机械与电子控制工程学院"),
        ("编制日期：", "2026年12月"),
    ]
    tb = doc.add_table(rows=len(meta_rows), cols=2)
    tb.alignment = WD_TABLE_ALIGNMENT.CENTER
    tb._tbl.tblPr.append(parse_xml(f"""
        <w:tblBorders {nsdecls("w")}>
            <w:top w:val="none"/><w:bottom w:val="none"/>
            <w:left w:val="none"/><w:right w:val="none"/>
            <w:insideH w:val="none"/><w:insideV w:val="none"/>
        </w:tblBorders>
    """))
    for ri, (k, v) in enumerate(meta_rows):
        row = tb.rows[ri]
        set_row_height(row, 1.05, "atLeast")
        set_row_cant_split(row)
        c0, c1 = row.cells[0], row.cells[1]
        c0.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        c1.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_margins(c0, 60, 60, 20, 20)
        set_cell_margins(c1, 60, 60, 40, 20)
        c1._tc.get_or_add_tcPr().append(parse_xml(
            f'<w:tcBorders {nsdecls("w")}><w:bottom w:val="single" w:sz="4" w:space="0" w:color="404040"/></w:tcBorders>'
        ))
        pk = c0.paragraphs[0]
        set_para_format(pk, align=WD_ALIGN_PARAGRAPH.RIGHT, line_pt=22.0, widow_ctrl=False)
        add_si_split_text(pk, k, ea_font="仿宋", size_pt=14.0, bold=True)
        pv = c1.paragraphs[0]
        set_para_format(pv, align=WD_ALIGN_PARAGRAPH.LEFT, line_pt=22.0, widow_ctrl=False)
        add_rich_inline(pv, v, ea_font="仿宋", size_pt=14.0, bold=False)
    set_table_col_widths(tb, [3.76, 10.90])


def build_toc_section(doc: docx.Document):
    sec1 = doc.add_section(WD_SECTION.NEW_PAGE)
    configure_a4_section(sec1)
    sec1.header.is_linked_to_previous = False
    sec1.footer.is_linked_to_previous = False
    set_section_page_num(sec1, fmt="upperRoman", start=1)

    fp = sec1.footer.paragraphs[0]
    set_para_format(fp, align=WD_ALIGN_PARAGRAPH.CENTER, line_pt=14.0, widow_ctrl=False)
    add_field(fp, "PAGE", font_name="Times New Roman", size_pt=10.5)

    pt = doc.add_paragraph()
    set_para_format(pt, align=WD_ALIGN_PARAGRAPH.CENTER, line_pt=24.0, before_pt=0.0, after_pt=10.0, widow_ctrl=False)
    add_si_split_text(pt, "目　录", ea_font="黑体", size_pt=16.0, bold=True)

    ptoc = doc.add_paragraph()
    set_para_format(ptoc, align=WD_ALIGN_PARAGRAPH.LEFT, line_pt=16.5, widow_ctrl=False)
    add_field(ptoc, r'TOC \o "1-3" \h \z \u', font_name="Times New Roman", size_pt=10.5)


def start_body_section(doc: docx.Document):
    sec2 = doc.add_section(WD_SECTION.NEW_PAGE)
    configure_a4_section(sec2)
    sec2.header.is_linked_to_previous = False
    sec2.footer.is_linked_to_previous = False
    set_section_page_num(sec2, fmt="decimal", start=1)

    fp = sec2.footer.paragraphs[0]
    set_para_format(fp, align=WD_ALIGN_PARAGRAPH.CENTER, line_pt=14.0, widow_ctrl=False)
    add_field(fp, "PAGE", font_name="Times New Roman", size_pt=10.5)


# ==============================================================================
# 4. Main-Body Three-Line Tables (100% UNIFIED 10.5pt 五号 matching 261115!)
# ==============================================================================
MAIN_TABLE_SPECS = {
    "1-1": ([4.20, 5.86, 4.60], 10.5, [WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.LEFT], True),
    "2-1": ([1.15, 6.95, 6.56], 10.5, [WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT], True),
    "3-1": ([0.90, 2.38, 2.38, 3.46, 3.56, 1.98], 10.5, [WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER], True),
    "4-1": ([3.60, 1.15, 4.35, 5.56], 10.5, [WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT], True),
    "4-2": ([0.92, 3.26, 6.14, 4.34], 10.5, [WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER], True),
    "5-1": ([0.90, 2.46, 1.58, 4.06, 4.40, 1.26], 10.5, [WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER], True),
    "7-1": ([1.05, 5.11, 2.30, 3.95, 2.25], 10.5, [WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER], True),
}


def add_main_table(doc: docx.Document, tbl_key: str, rows_data: list[list[str]]):
    """Render standard three-line table (UNIFIED 10.5pt 五号; 黑体 non-bold header matching 261115 T01)."""
    widths, fsz, aligns, keep_intact = MAIN_TABLE_SPECS[tbl_key]
    ncols = len(widths)
    nrows = len(rows_data)
    tb = doc.add_table(rows=nrows, cols=ncols)
    tb.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_three_line_borders(tb)
    h_pad = 28 if tbl_key == "5-1" else (35 if tbl_key == "3-1" else (24 if tbl_key == "1-1" else 45))

    for ri, rdata in enumerate(rows_data):
        row = tb.rows[ri]
        set_row_cant_split(row)
        is_hdr = (ri == 0)
        is_last = (ri == nrows - 1)
        row_kn = True if is_hdr else (keep_intact and ri < nrows - 1)
        if is_hdr:
            set_row_header(row)
            set_row_height(row, 0.78, "atLeast")
        elif tbl_key == "7-1":
            set_row_height(row, 0.90, "atLeast")
        elif tbl_key == "5-1":
            set_row_height(row, 0.66, "atLeast")
        else:
            set_row_height(row, 0.74, "atLeast")

        for ci in range(ncols):
            txt = rdata[ci] if ci < len(rdata) else ""
            if tbl_key == "3-1" and not is_hdr:
                if ci == 4 and txt == "测量纵坡坡面9点位倾角":
                    txt = "测量纵坡坡面\n9点位倾角"
                elif ci == 5 and txt.startswith("至") and "年" in txt:
                    # Clean 2-line date matching 261115 Table 1 (e.g., 至2027年\n7月1日)
                    yr_idx = txt.index("年") + 1
                    txt = txt[:yr_idx] + "\n" + txt[yr_idx:]
            elif tbl_key == "4-2" and not is_hdr:
                if ci == 3 and txt == "最大多足底盘质量测试、最大载重测试":
                    txt = "最大多足底盘质量测试、\n最大载重测试"
                elif ci == 3 and txt == "最大垂直越障高度/腿长测试":
                    txt = "最大垂直越障\n高度/腿长测试"
                elif ci == 3 and txt == "最大载重、最大速度、最小转弯半径及连续续航测试":
                    txt = "最大载重、最大速度、\n最小转弯半径及\n连续续航测试"
            elif tbl_key == "5-1" and not is_hdr:
                if ci == 1 and txt == "最大多足底盘质量":
                    txt = "最大多足\n底盘质量"
                elif ci == 1 and txt == "最大垂直越障高度/腿长":
                    txt = "最大垂直越障\n高度/腿长"
                elif ci == 2 and txt == "不大于500mm":
                    txt = "不大于\n500mm"
                elif ci == 5 and len(txt) == 5 and txt.endswith("同测"):
                    txt = txt[:3] + "\n" + txt[3:]
            t_b = 12 if is_hdr else 0
            b_b = 4 if is_hdr else (12 if is_last else 0)
            if is_hdr:
                fill_cell(row.cells[ci], txt, ea_font="黑体", size_pt=fsz, bold=False,
                          align=WD_ALIGN_PARAGRAPH.CENTER, line_pt=fsz * 1.38, shade=None,
                          margins=(65, 65, h_pad, h_pad), explicit_borders=(t_b, b_b, 0, 0), keep_next=row_kn)
            else:
                fill_cell(row.cells[ci], txt, ea_font="仿宋", size_pt=fsz, bold=False,
                          align=aligns[ci], line_pt=14.2 if tbl_key == "5-1" else 14.8, shade=None,
                          margins=(50, 50, h_pad, h_pad) if tbl_key == "5-1" else (58, 58, h_pad, h_pad),
                          explicit_borders=(t_b, b_b, 0, 0), keep_next=row_kn)

    # Set exact widths on raw XML BEFORE vertical merge, then cleanly merge col 0 of 表5-1!
    set_table_col_widths(tb, widths)
    if tbl_key == "5-1" and nrows > 2:
        c_top = tb.cell(1, 0)
        for r_i in range(2, nrows):
            c_top.merge(tb.cell(r_i, 0))
        fill_cell(c_top, "技术\n指标", ea_font="仿宋", size_pt=fsz, bold=False,
                  align=WD_ALIGN_PARAGRAPH.CENTER, line_pt=15.0,
                  margins=(50, 50, 30, 30), explicit_borders=(0, 0, 0, 0), keep_next=True)
        trs = tb._tbl.findall(qn("w:tr"))
        for r_i in range(2, nrows):
            tc0 = trs[r_i].findall(qn("w:tc"))[0]
            b_sz = 12 if r_i == nrows - 1 else 0
            set_tc_borders_and_shading_el(tc0, (0, b_sz, 0, 0), None, (50, 50, 30, 30))
        set_table_col_widths(tb, widths)


# ==============================================================================
# 5. Standalone Printable Field Record Forms (附表1～附表6, 100% MD-Synced!)
# ==============================================================================
def add_form_title(doc: docx.Document, title: str):
    p = doc.add_paragraph()
    set_para_format(p, align=WD_ALIGN_PARAGRAPH.CENTER, first_line_chars=0,
                    line_pt=24.0, before_pt=0.0, after_pt=8.0,
                    keep_next=True, outline_lvl=3, page_break_before=True, widow_ctrl=False)
    add_si_split_text(p, title, ea_font="黑体", size_pt=14.0, bold=True)


def merge_span(tb, row_idx: int, c0: int, c1: int):
    cell = tb.cell(row_idx, c0)
    if c1 > c0:
        cell.merge(tb.cell(row_idx, c1))
    return cell


def build_unified_form(doc: docx.Document, title: str, grid_widths_cm: list[float],
                       spec_rows: list[tuple[float, list[tuple[int, int, str, str | None, WD_ALIGN_PARAGRAPH, bool]]]],
                       base_fsz: float = 10.5):
    add_form_title(doc, title)
    ncols = len(grid_widths_cm)
    nrows = len(spec_rows)
    tb = doc.add_table(rows=nrows, cols=ncols)
    tb.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_grid_borders(tb, outer_sz=10, inner_sz=6)

    h_pad = 40 if ncols >= 7 else 52
    for ri, (h_cm, cells_spec) in enumerate(spec_rows):
        row = tb.rows[ri]
        set_row_cant_split(row)
        set_row_height(row, h_cm, "atLeast")
        for c0, c1, text, shade, align, is_lbl in cells_spec:
            cell = merge_span(tb, ri, c0, c1)
            t_b = 10 if ri == 0 else 6
            b_b = 10 if ri == nrows - 1 else 6
            l_b = 10 if c0 == 0 else 6
            r_b = 10 if c1 == ncols - 1 else 6
            fill_cell(cell, text,
                      ea_font="黑体" if is_lbl else "仿宋",
                      size_pt=base_fsz,
                      bold=False,
                      align=align,
                      line_pt=base_fsz * 1.40,
                      shade=shade,
                      margins=(52, 52, h_pad, h_pad),
                      explicit_borders=(t_b, b_b, l_b, r_b))

    set_table_col_widths(tb, grid_widths_cm)


def build_signoff_page(doc: docx.Document, heading_title: str, prompt_line: str, sign_lines: list[str]):
    """Render a dedicated printable sign-off page (承研单位意见 / 技术测试大纲评审意见)."""
    p_h = doc.add_paragraph(style="Heading 1")
    set_para_format(p_h, align=WD_ALIGN_PARAGRAPH.LEFT, first_line_chars=0,
                    line_pt=23.0, before_pt=0.0, after_pt=12.0,
                    keep_next=True, outline_lvl=0, page_break_before=True, widow_ctrl=False)
    add_si_split_text(p_h, heading_title, ea_font="黑体", size_pt=16.0, bold=True)

    tb = doc.add_table(rows=2, cols=1)
    tb.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_grid_borders(tb, outer_sz=10, inner_sz=0)

    # Row 0: large blank opinion writing area (~13.2 cm)
    r0 = tb.rows[0]
    set_row_cant_split(r0)
    set_row_height(r0, 13.2, "atLeast")
    c0 = r0.cells[0]
    clear_cell_paragraphs(c0)
    set_tc_borders_and_shading_el(c0._tc, (10, 0, 10, 10), None, (160, 80, 180, 180))
    va0 = c0._tc.find(qn("w:tcPr")).find(qn("w:vAlign"))
    if va0 is not None:
        va0.set(qn("w:val"), "top")
    p0 = c0.paragraphs[0]
    set_para_format(p0, align=WD_ALIGN_PARAGRAPH.LEFT, first_line_chars=0,
                    line_pt=23.0, before_pt=0, after_pt=0, widow_ctrl=False)
    add_si_split_text(p0, prompt_line, ea_font="仿宋", size_pt=14.0, bold=False)

    # Row 1: formal signature / seal / date block (~5.5 cm) with generous handwriting space after colons!
    r1 = tb.rows[1]
    set_row_cant_split(r1)
    set_row_height(r1, 5.5, "atLeast")
    c1 = r1.cells[0]
    clear_cell_paragraphs(c1)
    set_tc_borders_and_shading_el(c1._tc, (0, 10, 10, 10), None, (120, 200, 180, 220))
    va1 = c1._tc.find(qn("w:tcPr")).find(qn("w:vAlign"))
    if va1 is not None:
        va1.set(qn("w:val"), "bottom")
    for idx, sl in enumerate(sign_lines):
        ps = c1.paragraphs[0] if idx == 0 else c1.add_paragraph()
        ps.text = ""
        is_date = ("年" in sl and "月" in sl and "日" in sl)
        set_para_format(ps, align=WD_ALIGN_PARAGRAPH.RIGHT if is_date else WD_ALIGN_PARAGRAPH.LEFT,
                        first_line_chars=0, line_pt=30.0, before_pt=0, after_pt=0, widow_ctrl=False)
        if not is_date:
            ps.paragraph_format.left_indent = Cm(5.6)
        add_si_split_text(ps, sl, ea_font="仿宋", size_pt=14.0, bold=False)

    set_table_col_widths(tb, [14.66])


def build_all_appendix_forms(doc: docx.Document):
    C = WD_ALIGN_PARAGRAPH.CENTER
    L = WD_ALIGN_PARAGRAPH.LEFT
    SH = None
    HD = "F2F2F2"

    # --- 附表1 (6 cols summing to 14.66; 独立最大多足底盘质量测试记录表, clean & direct) ---
    build_unified_form(doc, "附表1 最大多足底盘质量测试记录表", [3.00, 2.38, 2.32, 2.32, 2.32, 2.32], [
        (0.82, [(0, 0, "测试日期", SH, C, True), (1, 2, "", None, C, False),
                (3, 3, "测试地点", SH, C, True), (4, 5, "", None, C, False)]),
        (0.86, [(0, 0, "环境温湿度", SH, C, True), (1, 2, "温度：____℃\n湿度：____%", None, C, False),
                (3, 3, "指标要求", SH, C, True), (4, 5, "最大多足底盘质量40kg", None, C, False)]),
        (0.82, [(0, 0, "测试设备", SH, C, True), (1, 2, "电子秤", None, C, False),
                (3, 3, "测试对象", SH, C, True), (4, 5, "高机动多足底盘原理样机", None, C, False)]),
        (0.84, [(0, 1, "测试项目与次数", HD, C, True), (2, 2, "第1次", HD, C, True),
                (3, 3, "第2次", HD, C, True), (4, 4, "第3次", HD, C, True), (5, 5, "算术平均值", HD, C, True)]),
        (1.06, [(0, 1, "底盘自身质量读数$m_i$（kg）", None, L, False),
                (2, 2, "", None, C, False), (3, 3, "", None, C, False), (4, 4, "", None, C, False), (5, 5, "", None, C, False)]),
        (0.94, [(0, 0, "实测底盘质量\n均值$m$（kg）", SH, C, True), (1, 1, "", None, C, False),
                (2, 3, "达标情况\n（$m\\le 40\\text{kg}$为合格）", SH, C, True), (4, 5, "□ 合格　□ 不合格", None, C, False)]),
        (0.88, [(0, 0, "记录人员", SH, C, True), (1, 2, "", None, C, False),
                (3, 3, "核对人员", SH, C, True), (4, 5, "", None, C, False)]),
        (2.80, [(0, 0, "备　注", SH, C, True), (1, 5, "", None, L, False)]),
    ], base_fsz=10.5)

    # --- 附表2 (6 cols summing to 14.66; 独立最大载重测试记录表) ---
    build_unified_form(doc, "附表2 最大载重测试记录表", [3.00, 1.98, 2.42, 2.42, 2.42, 2.42], [
        (0.82, [(0, 0, "测试日期", SH, C, True), (1, 2, "", None, C, False),
                (3, 3, "测试地点", SH, C, True), (4, 5, "", None, C, False)]),
        (0.86, [(0, 0, "环境温湿度", SH, C, True), (1, 2, "温度：____℃\n湿度：____%", None, C, False),
                (3, 3, "指标要求", SH, C, True), (4, 5, "最大载重50kg", None, C, False)]),
        (0.82, [(0, 0, "测试设备", SH, C, True), (1, 2, "电子秤、钢卷尺", None, C, False),
                (3, 3, "测试对象", SH, C, True), (4, 5, "高机动多足底盘原理样机", None, C, False)]),
        (0.82, [(0, 1, "称量项目与次数", HD, C, True), (2, 2, "第1次", HD, C, True),
                (3, 3, "第2次", HD, C, True), (4, 4, "第3次", HD, C, True), (5, 5, "算术平均值", HD, C, True)]),
        (1.02, [(0, 1, "配重载荷质量读数$M_i$（kg）", None, L, False),
                (2, 2, "", None, C, False), (3, 3, "", None, C, False), (4, 4, "", None, C, False), (5, 5, "", None, C, False)]),
        (0.82, [(0, 2, "载重前行观察项与次数（不少于10m）", HD, C, True),
                (3, 3, "第1次", HD, C, True), (4, 4, "第2次", HD, C, True), (5, 5, "第3次", HD, C, True)]),
        (0.92, [(0, 2, "是否完成不少于10m直线前行", None, L, False),
                (3, 3, "□ 是　□ 否", None, C, False), (4, 4, "□ 是　□ 否", None, C, False), (5, 5, "□ 是　□ 否", None, C, False)]),
        (0.92, [(0, 2, "行进过程是否发生倾覆", None, L, False),
                (3, 3, "□ 是　□ 否", None, C, False), (4, 4, "□ 是　□ 否", None, C, False), (5, 5, "□ 是　□ 否", None, C, False)]),
        (0.98, [(0, 0, "实测配重载荷\n均值$M_{\\text{load}}$（kg）", SH, C, True), (1, 1, "", None, C, False),
                (2, 3, "达标情况（$M_i$、$M_{\\text{load}}\\ge 50\\text{kg}$\n且3次前行无倾覆为合格）", SH, C, True),
                (4, 5, "□ 合格　□ 不合格", None, C, False)]),
        (0.88, [(0, 0, "记录人员", SH, C, True), (1, 2, "", None, C, False),
                (3, 3, "核对人员", SH, C, True), (4, 5, "", None, C, False)]),
        (2.40, [(0, 0, "备　注", SH, C, True), (1, 5, "", None, L, False)]),
    ], base_fsz=10.5)

    # --- 附表3 (7-col grid summing to 14.66; symmetric 6-col data table + generous 3.75cm 达标情况, zero ） orphan!) ---
    build_unified_form(doc, "附表3 最大速度测试记录表", [2.26, 2.40, 2.45, 2.45, 1.30, 1.20, 2.60], [
        (0.82, [(0, 0, "测试日期", SH, C, True), (1, 2, "", None, C, False),
                (3, 3, "测试地点", SH, C, True), (4, 6, "", None, C, False)]),
        (0.86, [(0, 0, "环境温湿度", SH, C, True), (1, 2, "温度：____℃\n湿度：____%", None, C, False),
                (3, 3, "指标要求", SH, C, True), (4, 6, "最大速度24km/h", None, C, False)]),
        (0.84, [(0, 0, "测试设备", SH, C, True), (1, 2, "钢卷尺、计时器", None, C, False),
                (3, 3, "测试对象", SH, C, True), (4, 6, "高机动多足底盘原理样机", None, C, False)]),
        (0.82, [(0, 0, "测试路面", SH, C, True), (1, 2, "平直路面", None, C, False),
                (3, 3, "测速区长度$L$", SH, C, True), (4, 6, "10m", None, C, False)]),
        (0.90, [(0, 0, "测试次数", HD, C, True), (1, 1, "测速区长度\n$L$（m）", HD, C, True),
                (2, 2, "起点时刻\n$t_{\\text{start},i}$（s）", HD, C, True), (3, 3, "终点时刻\n$t_{\\text{end},i}$（s）", HD, C, True),
                (4, 5, "耗时\n$\\Delta t_i$（s）", HD, C, True), (6, 6, "平均速度\n$v_i$（km/h）", HD, C, True)]),
        (1.05, [(0, 0, "第1次", None, C, False), (1, 1, "10", None, C, False), (2, 2, "", None, C, False),
                (3, 3, "", None, C, False), (4, 5, "", None, C, False), (6, 6, "", None, C, False)]),
        (1.05, [(0, 0, "第2次", None, C, False), (1, 1, "10", None, C, False), (2, 2, "", None, C, False),
                (3, 3, "", None, C, False), (4, 5, "", None, C, False), (6, 6, "", None, C, False)]),
        (1.05, [(0, 0, "第3次", None, C, False), (1, 1, "10", None, C, False), (2, 2, "", None, C, False),
                (3, 3, "", None, C, False), (4, 5, "", None, C, False), (6, 6, "", None, C, False)]),
        (0.96, [(0, 1, "实测速度$v$\n（3次最小值，km/h）", SH, C, True), (2, 2, "", None, C, False),
                (3, 4, "达标情况\n（$v\\ge 24\\text{km/h}$为合格）", SH, C, True), (5, 6, "□ 合格　□ 不合格", None, C, False)]),
        (0.88, [(0, 0, "记录人员", SH, C, True), (1, 2, "", None, C, False),
                (3, 3, "核对人员", SH, C, True), (4, 6, "", None, C, False)]),
        (1.85, [(0, 0, "备　注", SH, C, True), (1, 6, "", None, L, False)]),
    ], base_fsz=10.5)

    # --- 附表4 (6-col grid summing to 14.66; 3.90cm 最终结果 single-line + ZERO orphans!) ---
    build_unified_form(doc, "附表4 最大垂直越障高度/腿长测试记录表", [3.26, 2.50, 1.40, 0.86, 3.20, 3.44], [
        (0.80, [(0, 0, "测试日期", SH, C, True), (1, 3, "", None, C, False),
                (4, 4, "测试地点", SH, C, True), (5, 5, "", None, C, False)]),
        (0.86, [(0, 0, "环境温湿度", SH, C, True), (1, 3, "温度：____℃\n湿度：____%", None, C, False),
                (4, 4, "指标要求", SH, C, True), (5, 5, "最大垂直越障\n高度/腿长50%", None, C, False)]),
        (0.84, [(0, 0, "测试设备", SH, C, True), (1, 3, "钢卷尺", None, C, False),
                (4, 4, "测试对象", SH, C, True), (5, 5, "高机动多足底盘\n原理样机", None, C, False)]),
        (0.92, [(0, 0, "实测腿长$H_{\\text{腿}}$（mm）", SH, C, True),
                (1, 3, "______", None, C, False),
                (4, 4, "目标最低台阶高度\n$H_0=0.5H_{\\text{腿}}$（mm）", SH, C, True),
                (5, 5, "______", None, C, False)]),
        (0.86, [(0, 0, "台阶测高点位", HD, C, True), (1, 1, "左侧$H_{\\text{左}}$", HD, C, True),
                (2, 3, "中部$H_{\\text{中}}$", HD, C, True), (4, 4, "右侧$H_{\\text{右}}$", HD, C, True),
                (5, 5, "实际台阶高度$H$\n（最小值，mm）", HD, C, True)]),
        (0.98, [(0, 0, "测量值（mm）", None, C, False), (1, 1, "", None, C, False),
                (2, 3, "", None, C, False), (4, 4, "", None, C, False), (5, 5, "", None, C, False)]),
        (0.80, [(0, 1, "越障观察项与测试次数", HD, C, True), (2, 3, "第1次", HD, C, True),
                (4, 4, "第2次", HD, C, True), (5, 5, "第3次", HD, C, True)]),
        (0.98, [(0, 1, "全部16套闭链腿足是否\n到达台阶上表面", None, L, False),
                (2, 3, "□ 是　□ 否", None, C, False), (4, 4, "□ 是　□ 否", None, C, False), (5, 5, "□ 是　□ 否", None, C, False)]),
        (0.92, [(0, 1, "越障过程是否发生倾覆", None, L, False),
                (2, 3, "□ 是　□ 否", None, C, False), (4, 4, "□ 是　□ 否", None, C, False), (5, 5, "□ 是　□ 否", None, C, False)]),
        (0.98, [(0, 0, "最终结果", SH, C, True), (1, 2, "台阶高度$H$：___mm；\n越障比$\\eta$：___%", None, C, False),
                (3, 4, "达标情况（$\\eta\\ge 50\\%$且\n3次登阶无倾覆为合格）", SH, C, True), (5, 5, "□ 合格　□ 不合格", None, C, False)]),
        (0.88, [(0, 0, "记录人员", SH, C, True), (1, 3, "", None, C, False),
                (4, 4, "核对人员", SH, C, True), (5, 5, "", None, C, False)]),
        (1.60, [(0, 0, "备　注", SH, C, True), (1, 5, "", None, L, False)]),
    ], base_fsz=10.5)

    # --- 附表5 (4 cols summing to 14.66; 2.66cm 温湿度 clean 2-line + 4.10cm 达标情况 100% MD parity!) ---
    build_unified_form(doc, "附表5 最大爬坡角度测试记录表", [4.24, 2.66, 4.10, 3.66], [
        (0.80, [(0, 0, "测试日期", SH, C, True), (1, 1, "", None, C, False),
                (2, 2, "测试地点", SH, C, True), (3, 3, "", None, C, False)]),
        (0.88, [(0, 0, "环境温湿度", SH, C, True), (1, 1, "温度：____℃\n湿度：____%", None, C, False),
                (2, 2, "指标要求", SH, C, True), (3, 3, "最大爬坡角度35°", None, C, False)]),
        (0.84, [(0, 0, "测试设备", SH, C, True), (1, 1, "倾角仪", None, C, False),
                (2, 2, "测试对象", SH, C, True), (3, 3, "高机动多足底盘\n原理样机", None, C, False)]),
        (0.80, [(0, 0, "纵坡测点位置（°）", HD, C, True), (1, 1, "左侧", HD, C, True),
                (2, 2, "中部", HD, C, True), (3, 3, "右侧", HD, C, True)]),
        (0.92, [(0, 0, "上排（$\\theta_1$～$\\theta_3$）", None, C, False),
                (1, 1, "", None, C, False), (2, 2, "", None, C, False), (3, 3, "", None, C, False)]),
        (0.92, [(0, 0, "中排（$\\theta_4$～$\\theta_6$）", None, C, False),
                (1, 1, "", None, C, False), (2, 2, "", None, C, False), (3, 3, "", None, C, False)]),
        (0.92, [(0, 0, "下排（$\\theta_7$～$\\theta_9$）", None, C, False),
                (1, 1, "", None, C, False), (2, 2, "", None, C, False), (3, 3, "", None, C, False)]),
        (0.90, [(0, 0, "实际纵坡角度$\\theta$\n（9点最小值，°）", SH, C, True), (1, 3, "", None, C, False)]),
        (0.80, [(0, 0, "爬坡观察项与测试次数", HD, C, True), (1, 1, "第1次", HD, C, True),
                (2, 2, "第2次", HD, C, True), (3, 3, "第3次", HD, C, True)]),
        (1.30, [(0, 0, "是否由坡底起点经坡面区域完整抵达坡顶平台且全部16套闭链腿足完全离开坡面区域", None, L, False),
                (1, 1, "□ 是　□ 否", None, C, False), (2, 2, "□ 是　□ 否", None, C, False), (3, 3, "□ 是　□ 否", None, C, False)]),
        (0.90, [(0, 0, "攀爬过程是否发生倾覆", None, L, False),
                (1, 1, "□ 是　□ 否", None, C, False), (2, 2, "□ 是　□ 否", None, C, False), (3, 3, "□ 是　□ 否", None, C, False)]),
        (0.94, [(0, 0, "3次攀爬是否均完整登顶", SH, C, True), (1, 1, "□ 是　□ 否", None, C, False),
                (2, 2, "达标情况（$\\theta\\ge 35^\\circ$且\n3次登顶无倾覆为合格）", SH, C, True), (3, 3, "□ 合格　□ 不合格", None, C, False)]),
        (0.86, [(0, 0, "记录人员", SH, C, True), (1, 1, "", None, C, False),
                (2, 2, "核对人员", SH, C, True), (3, 3, "", None, C, False)]),
        (1.40, [(0, 0, "备　注", SH, C, True), (1, 3, "", None, L, False)]),
    ], base_fsz=10.5)

    # --- 附表6 (5 cols summing to 14.66; 1.72cm 测试次数 + balanced 2-line headers + 100% MD parity!) ---
    build_unified_form(doc, "附表6 最小转弯半径测试记录表", [1.72, 1.72, 3.96, 3.70, 3.56], [
        (0.78, [(0, 1, "测试日期", SH, C, True), (2, 2, "", None, C, False),
                (3, 3, "测试地点", SH, C, True), (4, 4, "", None, C, False)]),
        (0.84, [(0, 1, "环境温湿度", SH, C, True), (2, 2, "温度：____℃\n湿度：____%", None, C, False),
                (3, 3, "指标要求", SH, C, True), (4, 4, "最小转弯半径\n不大于500mm", None, C, False)]),
        (0.84, [(0, 1, "测试设备", SH, C, True), (2, 2, "钢卷尺", None, C, False),
                (3, 3, "测试对象", SH, C, True), (4, 4, "高机动多足底盘\n原理样机", None, C, False)]),
        (0.96, [(0, 1, "外廓对角跨距$D_0$与\n外接圆半径$R_0$（mm）", SH, C, True),
                (2, 2, "$D_0$：____；$R_0$：____", None, C, False),
                (3, 3, "圆形测试区半径\n$R_{\\text{区}}=R_0+500$（mm）", SH, C, True),
                (4, 4, "______", None, C, False)]),
        (0.86, [(0, 0, "转向方向", HD, C, True), (1, 1, "测试次数", HD, C, True),
                (2, 2, "原地转向360°全程\n是否位于$R_{\\text{区}}$圆内", HD, C, True),
                (3, 3, "是否发生倾覆", HD, C, True),
                (4, 4, "过程观察与复核说明", HD, C, True)]),
        (0.84, [(0, 0, "顺时针", None, C, False), (1, 1, "第1次", None, C, False), (2, 2, "□ 是　□ 否", None, C, False), (3, 3, "□ 是　□ 否", None, C, False), (4, 4, "", None, L, False)]),
        (0.84, [(0, 0, "顺时针", None, C, False), (1, 1, "第2次", None, C, False), (2, 2, "□ 是　□ 否", None, C, False), (3, 3, "□ 是　□ 否", None, C, False), (4, 4, "", None, L, False)]),
        (0.84, [(0, 0, "顺时针", None, C, False), (1, 1, "第3次", None, C, False), (2, 2, "□ 是　□ 否", None, C, False), (3, 3, "□ 是　□ 否", None, C, False), (4, 4, "", None, L, False)]),
        (0.84, [(0, 0, "逆时针", None, C, False), (1, 1, "第1次", None, C, False), (2, 2, "□ 是　□ 否", None, C, False), (3, 3, "□ 是　□ 否", None, C, False), (4, 4, "", None, L, False)]),
        (0.84, [(0, 0, "逆时针", None, C, False), (1, 1, "第2次", None, C, False), (2, 2, "□ 是　□ 否", None, C, False), (3, 3, "□ 是　□ 否", None, C, False), (4, 4, "", None, L, False)]),
        (0.84, [(0, 0, "逆时针", None, C, False), (1, 1, "第3次", None, C, False), (2, 2, "□ 是　□ 否", None, C, False), (3, 3, "□ 是　□ 否", None, C, False), (4, 4, "", None, L, False)]),
        (0.96, [(0, 1, "6次转向综合核查", SH, C, True),
                (2, 2, "□ 均在$R_{\\text{区}}$圆内无倾覆\n□ 存在越界或倾覆", None, L, False),
                (3, 3, "达标情况（6次均在\n圆内无倾覆为合格）", SH, C, True), (4, 4, "□ 合格　□ 不合格", None, C, False)]),
        (0.84, [(0, 1, "记录人员", SH, C, True), (2, 2, "", None, C, False),
                (3, 3, "核对人员", SH, C, True), (4, 4, "", None, C, False)]),
        (1.35, [(0, 1, "备　注", SH, C, True), (2, 4, "", None, L, False)]),
    ], base_fsz=10.5)

    # --- 附表7 (6 cols summing to 14.66; 2.46cm cols 0 & 3 fit 6-char labels on 1 line, zero orphans!) ---
    build_unified_form(doc, "附表7 最大续航时间与最大续航里程测试记录表", [2.46, 2.44, 2.44, 2.46, 2.43, 2.43], [
        (0.82, [(0, 0, "测试日期", SH, C, True), (1, 2, "", None, C, False),
                (3, 3, "测试地点", SH, C, True), (4, 5, "", None, C, False)]),
        (0.86, [(0, 0, "环境温湿度", SH, C, True), (1, 2, "温度：____℃\n湿度：____%", None, C, False),
                (3, 3, "指标要求", SH, C, True), (4, 5, "最大续航时间6h；\n最大续航里程40km", None, C, False)]),
        (0.86, [(0, 0, "测试设备", SH, C, True), (1, 2, "钢卷尺、计时器", None, C, False),
                (3, 3, "测试对象", SH, C, True), (4, 5, "高机动多足底盘原理样机", None, C, False)]),
        (1.16, [(0, 0, "测试路线与\n单圈里程", SH, C, True),
                (1, 2, "平整环形测试路线\n实测单圈总里程$L_{\\text{圈}}$：___km", None, L, False),
                (3, 3, "行进速度与\n终止条件", SH, C, True),
                (4, 5, "速度：不低于7km/h\n终止：低电量无法继续行走", None, L, False)]),
        (1.04, [(0, 0, "测试项目", HD, C, True),
                (1, 1, "开始时刻\n$\\tau_{\\text{start}}$（h）", HD, C, True), (2, 2, "结束时刻\n$\\tau_{\\text{end}}$（h）", HD, C, True),
                (3, 3, "完整圈数\n$N$（圈）", HD, C, True),
                (4, 4, "续航时间\n$T$（h）", HD, C, True), (5, 5, "续航里程\n$S$（km）", HD, C, True)]),
        (1.30, [(0, 0, "正式测试", None, C, False), (1, 1, "", None, C, False), (2, 2, "", None, C, False),
                (3, 3, "", None, C, False), (4, 4, "", None, C, False), (5, 5, "", None, C, False)]),
        (0.92, [(0, 0, "实测续航时间\n$T$（h）", SH, C, True), (1, 2, "", None, C, False),
                (3, 3, "实测续航里程\n$S$（km）", SH, C, True), (4, 5, "", None, C, False)]),
        (0.94, [(0, 0, "续航时间达标\n（$T\\ge 6\\text{h}$）", SH, C, True), (1, 2, "□ 合格　□ 不合格", None, C, False),
                (3, 3, "续航里程达标\n（$S\\ge 40\\text{km}$）", SH, C, True), (4, 5, "□ 合格　□ 不合格", None, C, False)]),
        (0.88, [(0, 0, "记录人员", SH, C, True), (1, 2, "", None, C, False),
                (3, 3, "核对人员", SH, C, True), (4, 5, "", None, C, False)]),
        (2.40, [(0, 0, "备　注", SH, C, True), (1, 5, "", None, L, False)]),
    ], base_fsz=10.5)


# ==============================================================================
# 6. Markdown Body Parser -> Authentic 261115 Word Flow
# ==============================================================================
def parse_md_table(lines: list[str], start: int) -> tuple[list[list[str]], int]:
    rows = []
    i = start
    while i < len(lines) and lines[i].strip().startswith("|"):
        raw = lines[i].strip()
        cells = [c.strip() for c in raw.strip("|").split("|")]
        if not all(re.match(r"^:?-{2,}:?$", c) for c in cells):
            rows.append(cells)
        i += 1
    return rows, i


def next_nonempty_line(lines: list[str], idx: int) -> str:
    j = idx + 1
    while j < len(lines):
        s = lines[j].strip()
        if s and s != "---":
            return s
        j += 1
    return ""


def build_docx():
    md_text = MD_PATH.read_text(encoding="utf-8")
    lines = md_text.splitlines()
    md_meta = parse_md_header_meta(lines)

    doc = docx.Document()
    configure_base_styles(doc)

    build_cover_page(doc, md_meta)
    build_toc_section(doc)
    start_body_section(doc)

    i = 0
    n = len(lines)
    pending_tbl_key = None
    just_finished_table = False
    in_sec_2_2 = False

    while i < n:
        line = lines[i].strip()
        if not line or line == "---":
            i += 1
            continue

        if line.startswith("# "):
            i += 1
            continue

        if line.startswith("### 7.2 "):
            p = doc.add_paragraph(style="Heading 2")
            set_para_format(p, align=WD_ALIGN_PARAGRAPH.LEFT, first_line_chars=0,
                            line_pt=23.0, before_pt=8.0 if just_finished_table else 6.0, after_pt=6.0, keep_next=True, outline_lvl=1)
            add_si_split_text(p, line[4:].strip(), ea_font="楷体", size_pt=16.0, bold=False)
            # Read lead-in paragraph right after ### 7.2 from MD
            nxt_l = next_nonempty_line(lines, i)
            if nxt_l and not nxt_l.startswith("#"):
                p_intro = doc.add_paragraph()
                set_para_format(p_intro, align=WD_ALIGN_PARAGRAPH.JUSTIFY, first_line_chars=2,
                                line_pt=23.0, before_pt=0.0, after_pt=0.0)
                add_rich_inline(p_intro, nxt_l, ea_font="仿宋", size_pt=14.0)
            build_all_appendix_forms(doc)
            # Tiny 1pt trailing lock paragraph after 附表7 so page count never spills across printers
            p_end = doc.add_paragraph()
            set_para_format(p_end, align=WD_ALIGN_PARAGRAPH.LEFT, first_line_chars=0,
                            line_pt=1.0, before_pt=0.0, after_pt=0.0, widow_ctrl=False)
            r_end = p_end.add_run("")
            set_run_font(r_end, "仿宋", "Times New Roman", 1.0)
            break

        if line.startswith("## 承研单位意见"):
            build_signoff_page(
                doc,
                "承研单位意见",
                "承研单位审核意见：",
                [
                    "承研单位（盖章）：",
                    "单位负责人（签字）：",
                    "　　　年　　月　　日",
                ],
            )
            just_finished_table = False
            i += 1
            while i < n and not lines[i].strip().startswith("## ") and lines[i].strip() != "---":
                i += 1
            continue

        if line.startswith("## 技术测试大纲评审意见"):
            build_signoff_page(
                doc,
                "技术测试大纲评审意见",
                "专家评审意见：",
                [
                    "评审专家组组长（签字）：",
                    "评审专家（签字）：",
                    " ",
                    "　　　年　　月　　日",
                ],
            )
            just_finished_table = False
            i += 1
            while i < n and not lines[i].strip().startswith("## ") and lines[i].strip() != "---":
                i += 1
            continue

        if line.startswith("## "):
            title = line[3:].strip()
            in_sec_2_2 = False
            # Start Chapter 5 and Chapter 7 cleanly on fresh pages!
            pbb = title.startswith("5.") or title.startswith("7.")
            p = doc.add_paragraph(style="Heading 1")
            set_para_format(p, align=WD_ALIGN_PARAGRAPH.LEFT, first_line_chars=0,
                            line_pt=23.0, before_pt=0.0 if pbb else 10.0, after_pt=8.0,
                            keep_next=True, outline_lvl=0, page_break_before=pbb)
            add_si_split_text(p, title, ea_font="黑体", size_pt=16.0, bold=True)
            just_finished_table = False
            i += 1
            continue

        if line.startswith("### "):
            title = line[4:].strip()
            in_sec_2_2 = title.startswith("2.2 ")
            p = doc.add_paragraph(style="Heading 2")
            set_para_format(p, align=WD_ALIGN_PARAGRAPH.LEFT, first_line_chars=0,
                            line_pt=23.0, before_pt=8.0 if just_finished_table else 6.0, after_pt=6.0, keep_next=True, outline_lvl=1)
            add_si_split_text(p, title, ea_font="楷体", size_pt=16.0, bold=False)
            just_finished_table = False
            i += 1
            continue

        if line.startswith("#### "):
            title = line[5:].strip()
            in_sec_2_2 = False
            p = doc.add_paragraph(style="Heading 3")
            set_para_format(p, align=WD_ALIGN_PARAGRAPH.LEFT, first_line_chars=0,
                            line_pt=23.0, before_pt=8.0, after_pt=4.0, keep_next=True, outline_lvl=2)
            add_si_split_text(p, title, ea_font="楷体", size_pt=14.0, bold=True)
            just_finished_table = False
            i += 1
            continue

        m_tbl = re.match(r"^表(\d+-\d+)\s+(.+)$", line)
        if m_tbl:
            pending_tbl_key = m_tbl.group(1)
            p = doc.add_paragraph()
            set_para_format(p, align=WD_ALIGN_PARAGRAPH.CENTER, first_line_chars=0,
                            line_pt=20.0, before_pt=6.0, after_pt=3.0, keep_next=True, widow_ctrl=False)
            add_si_split_text(p, line, ea_font="黑体", size_pt=12.0, bold=False)
            just_finished_table = False
            i += 1
            continue

        if line.startswith("|"):
            rows_data, next_i = parse_md_table(lines, i)
            if pending_tbl_key is not None:
                add_main_table(doc, pending_tbl_key, rows_data)
                pending_tbl_key = None
                just_finished_table = True
            i = next_i
            continue

        m_img = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)$", line)
        if m_img:
            img_rel = m_img.group(2)
            img_path = IMG_BASE / img_rel
            p = doc.add_paragraph()
            set_para_format(p, align=WD_ALIGN_PARAGRAPH.CENTER, first_line_chars=0,
                            line_pt=None, before_pt=6.0, after_pt=2.0, keep_next=True, widow_ctrl=False)
            r = p.add_run()
            w_cm = 12.6 if "fig1_" in img_rel else 14.3
            r.add_picture(str(img_path), width=Cm(w_cm))
            just_finished_table = False
            i += 1
            continue

        m_fig = re.match(r"^\*(图\d+-\d+\s+.+)\*$", line)
        if m_fig:
            p = doc.add_paragraph()
            set_para_format(p, align=WD_ALIGN_PARAGRAPH.CENTER, first_line_chars=0,
                            line_pt=20.0, before_pt=2.0, after_pt=8.0, keep_next=False, widow_ctrl=False)
            add_si_split_text(p, m_fig.group(1), ea_font="黑体", size_pt=12.0, bold=False)
            just_finished_table = False
            i += 1
            continue

        if line == "$$":
            expr_lines = []
            i += 1
            while i < n and lines[i].strip() != "$$":
                expr_lines.append(lines[i].strip())
                i += 1
            i += 1
            expr = " ".join(expr_lines)
            p = doc.add_paragraph()
            set_para_format(p, align=WD_ALIGN_PARAGRAPH.CENTER, first_line_chars=0,
                            line_pt=None, before_pt=4.0, after_pt=4.0, widow_ctrl=False)
            p._p.append(make_omath_para(expr, jc="center", sz_half_pt=28))
            just_finished_table = False
            continue

        if re.match(r"^（[1-5]）(?:测试目的|测试原理与场地|测试步骤|数据处理|合格判据)$", line):
            p = doc.add_paragraph()
            set_para_format(p, align=WD_ALIGN_PARAGRAPH.LEFT, first_line_chars=2,
                            line_pt=23.0, before_pt=4.0, after_pt=0.0, keep_next=True, widow_ctrl=True)
            add_si_split_text(p, line, ea_font="仿宋", size_pt=14.0, bold=True)
            just_finished_table = False
            i += 1
            continue

        if line.startswith("注："):
            p = doc.add_paragraph()
            set_para_format(p, align=WD_ALIGN_PARAGRAPH.JUSTIFY, first_line_chars=0,
                            line_pt=18.0, before_pt=6.0 if just_finished_table else 4.0, after_pt=4.0, widow_ctrl=True)
            add_rich_inline(p, line, ea_font="仿宋", size_pt=10.5, bold=False)
            just_finished_table = False
            i += 1
            continue

        nxt = next_nonempty_line(lines, i)
        # Keep 2.2 items intact (title + 时间 + 地点 on the same page!)
        is_2_2_keep = in_sec_2_2 and (bool(re.match(r"^[a-g]）", line)) or line.startswith("时间："))
        kn = (nxt == "$$") or bool(re.match(r"^表\d+-\d+\s+", nxt)) or is_2_2_keep
        kt = in_sec_2_2 and bool(re.match(r"^[a-g]）", line))
        p = doc.add_paragraph()
        set_para_format(p, align=WD_ALIGN_PARAGRAPH.JUSTIFY, first_line_chars=2,
                        line_pt=23.0, before_pt=6.0 if just_finished_table else 0.0, after_pt=0.0,
                        keep_next=kn, keep_together=kt, widow_ctrl=True)
        add_rich_inline(p, line, ea_font="仿宋", size_pt=14.0, bold=False)
        just_finished_table = False
        i += 1

    doc.save(str(TMP_DOCX))
    shutil.copy2(str(TMP_DOCX), str(FINAL_DOCX))
    print(f"SAVED OK (20261224): {FINAL_DOCX} ({FINAL_DOCX.stat().st_size:,} bytes)")


if __name__ == "__main__":
    build_docx()
