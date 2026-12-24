# -*- coding: utf-8 -*-
r"""
Build publication-grade Word (.docx) for 《2026年度科技报告》（高机动多足底盘纯底盘完整版）:
  - Read-only load of mother template `2026年度科技报告.docx` -> write temp -> atomic copy (NEVER touch template!)
  - Preserves template styles, A4 page geometry (146.5 mm / 8306 dxa text width), 2-section pagination
    (Section 1: 目录 / 插图清单 / 附表清单 in upperRoman I, II...; Section 2: 正文 in decimal 1, 2...)
  - Real automatic Word TOC / List of Figures (SEQ 图 \* ARABIC) / List of Tables (SEQ 表 \* ARABIC) fields
  - Full recursive-descent LaTeX -> native Word OMML (<m:oMath> / <m:oMathPara>) covering all 84+ macros
    (including bmatrix, cases, \int, \sum, \sqrt, \frac, \overrightarrow, \tilde/\bar/\dot/\ddot/\hat, \mathcal, \mathbb, \left/\right)
  - 22 lossless MATLAB R2025b 1:1 SVGs embedded via native OOXML asvg:svgBlip + 600 DPI PNG fallback (146.0 mm exact width)
  - 5 dual-subfigure groups (图3, 图10, 图25, 图26, 图27) laid out as height-matched 2x2 borderless tables
    with native editable Word 宋体五号 (a)/(b) subcaptions (cantSplit + keepNext)
  - All 26 data tables formatted as strict standard three-line tables (1.5 pt top/bottom, 0.5 pt header rule,
    tuned column widths summing to exact 8306 dxa, repeat header row, cantSplit, zero orphan wraps)
  - Bordered shaded Code blocks (Consolas + 宋体 8.5 pt, single merged pBdr box, exact leading-space preservation)
  - SI symbol run-splitting (°·μ±×≤≥℃Φü– -> Times New Roman + w:hint="default"), autoSpaceDE/DN=0, widowControl=0
  - 100% pure-chassis deliverable (zero CS placeholders, zero ⚠️ markers)
"""
from __future__ import annotations

import os
import re
import shutil
import zipfile
from pathlib import Path

from PIL import Image
import docx
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_COLOR_INDEX
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.opc.packuri import PackURI
from docx.opc.part import Part
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Emu, Pt, RGBColor

TEMPLATE_DOCX = Path(r"E:\HuanCun\Desktop\项目_小高速\科技报告\2026年度科技报告.docx")
MD_PATH = Path(r"E:\HuanCun\Desktop\项目_小高速\科技报告\2026年度科技报告_第1章_高机动多足底盘.md")
BASE_DIR = MD_PATH.parent
SVG_DIR = BASE_DIR / "images_svg"

TMP_DIR = Path(r"E:\HuanCun\AI_tmp\Gemini\tmp_20261224_tech_report")
TMP_DOCX = TMP_DIR / "tech_report_build_tmp.docx"
FINAL_DOCX = BASE_DIR / "2026年度科技报告_第1章_高机动多足底盘_20261224.docx"

TEXT_WIDTH_DXA = 8306       # 11906 - 1800*2 = 8306 dxa = 146.51 mm
TEXT_WIDTH_CM = 14.60       # 146.0 mm matches 1:1 MATLAB curves

# ==============================================================================
# 1. Full Native LaTeX -> Word OMML (<m:oMath>) Recursive-Descent Parser
# ==============================================================================
def m_el(tag: str, attrib: dict | None = None):
    el = OxmlElement(f"m:{tag}")
    if attrib:
        for k, v in attrib.items():
            el.set(qn(f"m:{k}") if ":" not in k else qn(k), v)
    return el


def m_run(text: str, sty: str | None = None, scr: str | None = None,
          normal: bool = False, sz_half_pt: int = 24):
    """Create <m:r>. sty in {'p','b','i','bi'}, scr in {'script','double-struck'}."""
    r = m_el("r")
    mrpr = None
    if normal or sty or scr:
        mrpr = m_el("rPr")
        if normal and not sty and not scr:
            mrpr.append(m_el("nor"))
        if scr:
            mrpr.append(m_el("scr", {"val": scr}))
        if sty:
            mrpr.append(m_el("sty", {"val": sty}))
        r.append(mrpr)
    wrpr = OxmlElement("w:rPr")
    rfonts = OxmlElement("w:rFonts")
    rfonts.set(qn("w:ascii"), "Cambria Math")
    rfonts.set(qn("w:hAnsi"), "Cambria Math")
    rfonts.set(qn("w:eastAsia"), "宋体")
    wrpr.append(rfonts)
    sz = OxmlElement("w:sz")
    sz.set(qn("w:val"), str(sz_half_pt))
    szCs = OxmlElement("w:szCs")
    szCs.set(qn("w:val"), str(sz_half_pt))
    wrpr.append(sz)
    wrpr.append(szCs)
    r.append(wrpr)
    t = m_el("t")
    if text.startswith(" ") or text.endswith(" ") or "  " in text:
        t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    t.text = text
    r.append(t)
    return r


# (glyph, is_normal_upright)
LATEX_SYMBOLS: dict[str, tuple[str, bool]] = {
    # Greek uppercase
    "Delta": ("Δ", True),
    "Omega": ("Ω", True),
    "Phi": ("Φ", True),
    # Greek lowercase (italic math vars by default -> normal=False)
    "alpha": ("α", False),
    "beta": ("β", False),
    "gamma": ("γ", False),
    "delta": ("δ", False),
    "epsilon": ("ϵ", False),
    "varepsilon": ("ε", False),
    "eta": ("η", False),
    "theta": ("θ", False),
    "kappa": ("κ", False),
    "lambda": ("λ", False),
    "mu": ("μ", False),
    "nu": ("ν", False),
    "xi": ("ξ", False),
    "pi": ("π", False),
    "rho": ("ρ", False),
    "sigma": ("σ", False),
    "tau": ("τ", False),
    "phi": ("ϕ", False),
    "varphi": ("φ", False),
    "chi": ("χ", False),
    "psi": ("ψ", False),
    "omega": ("ω", False),
    # Relations & operators
    "le": ("≤", True),
    "ge": ("≥", True),
    "ll": ("≪", True),
    "gg": ("≫", True),
    "sim": ("~", True),
    "neq": ("≠", True),
    "approx": ("≈", True),
    "equiv": ("≡", True),
    "in": ("∈", True),
    "setminus": ("∖", True),
    "cdot": ("·", True),
    "times": ("×", True),
    "pm": ("±", True),
    "circ": ("°", True),
    "partial": ("∂", True),
    "to": ("→", True),
    "angle": ("∠", True),
    "triangle": ("△", True),
    "land": ("∧", True),
    "neg": ("¬", True),
    "mid": (" | ", True),
    "cdots": ("⋯", True),
    "dots": ("⋯", True),
    "infty": ("∞", True),
    # Functions (upright)
    "sin": ("sin", True),
    "cos": ("cos", True),
    "tan": ("tan", True),
    "arccos": ("arccos", True),
    "arctan": ("arctan", True),
    "det": ("det", True),
    "min": ("min", True),
    "max": ("max", True),
    "arg": ("arg", True),
    "lim": ("lim", True),
    # Delimiters / escaped chars
    "{": ("{", True),
    "}": ("}", True),
    "|": ("‖", True),
    "lfloor": ("⌊", True),
    "rfloor": ("⌋", True),
    "%": ("%", True),
    # Spacing
    "qquad": ("    ", True),
    "quad": ("  ", True),
    ",": (" ", True),
    " ": (" ", True),
    "!": ("", True),
}

ACCENT_MAP = {
    "tilde": "\u0303",
    "bar": "\u0304",
    "dot": "\u0307",
    "ddot": "\u0308",
    "hat": "\u0302",
}


def _delim_char(tok: str) -> str:
    m = {
        "(": "(", ")": ")", "[": "[", "]": "]",
        "\\{": "{", "\\}": "}", "|": "|", "\\|": "‖",
        "\\lfloor": "⌊", "\\rfloor": "⌋", ".": "",
    }
    return m.get(tok, tok)


class LatexParser:
    def __init__(self, s: str, sz_half_pt: int = 24, display: bool = False):
        self.s = s.strip()
        self.n = len(self.s)
        self.i = 0
        self.sz = sz_half_pt
        self.display = display

    def peek(self) -> str:
        return self.s[self.i] if self.i < self.n else ""

    def skip_ws(self):
        while self.i < self.n and self.s[self.i] in " \t\r\n":
            self.i += 1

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

    def read_group_str(self) -> str:
        self.skip_ws()
        if self.i >= self.n:
            return ""
        if self.peek() == "{":
            self.i += 1
            depth = 1
            start = self.i
            while self.i < self.n and depth > 0:
                if self.s[self.i] == "\\" and self.i + 1 < self.n:
                    self.i += 2
                    continue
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

    def read_delim_token(self) -> str:
        self.skip_ws()
        if self.i >= self.n:
            return ""
        if self.peek() == "\\":
            return self.read_cmd()
        ch = self.s[self.i]
        self.i += 1
        return ch

    def read_until_right(self) -> tuple[str, str]:
        """Read balanced content between \\left<d1> and matching \\right<d2>."""
        depth = 1
        start = self.i
        while self.i < self.n:
            if self.s.startswith("\\left", self.i) and (
                self.i + 5 >= self.n or not self.s[self.i + 5].isalpha()
            ):
                depth += 1
                self.i += 5
            elif self.s.startswith("\\right", self.i) and (
                self.i + 6 >= self.n or not self.s[self.i + 6].isalpha()
            ):
                depth -= 1
                if depth == 0:
                    inner = self.s[start : self.i]
                    self.i += 6
                    end_d = self.read_delim_token()
                    return inner, end_d
                self.i += 6
            else:
                self.i += 1
        return self.s[start:], ""

    def read_until_end_env(self, env: str) -> str:
        """Read content inside \\begin{env}...\\end{env}."""
        target_beg = f"\\begin{{{env}}}"
        target_end = f"\\end{{{env}}}"
        depth = 1
        start = self.i
        while self.i < self.n:
            if self.s.startswith(target_beg, self.i):
                depth += 1
                self.i += len(target_beg)
            elif self.s.startswith(target_end, self.i):
                depth -= 1
                if depth == 0:
                    inner = self.s[start : self.i]
                    self.i += len(target_end)
                    return inner
                self.i += len(target_end)
            else:
                self.i += 1
        return self.s[start:]

    @staticmethod
    def _split_rows(body: str) -> list[str]:
        rows = []
        depth = 0
        cur = []
        i = 0
        n = len(body)
        while i < n:
            if body[i] == "{":
                depth += 1
                cur.append(body[i])
                i += 1
            elif body[i] == "}":
                depth -= 1
                cur.append(body[i])
                i += 1
            elif depth == 0 and body[i : i + 2] == "\\\\":
                rows.append("".join(cur).strip())
                cur = []
                i += 2
                # Skip optional vertical space like [4pt]
                while i < n and body[i] in " \t":
                    i += 1
                if i < n and body[i] == "[":
                    end_br = body.find("]", i)
                    if end_br != -1:
                        i = end_br + 1
            else:
                cur.append(body[i])
                i += 1
        tail = "".join(cur).strip()
        if tail:
            rows.append(tail)
        return rows

    @staticmethod
    def _split_cols(row: str) -> list[str]:
        cols = []
        depth = 0
        cur = []
        for ch in row:
            if ch == "{":
                depth += 1
                cur.append(ch)
            elif ch == "}":
                depth -= 1
                cur.append(ch)
            elif ch == "&" and depth == 0:
                cols.append("".join(cur).strip())
                cur = []
            else:
                cur.append(ch)
        cols.append("".join(cur).strip())
        return cols

    def _build_matrix(self, body: str, beg_chr: str, end_chr: str, jc: str = "center") -> list:
        rows = self._split_rows(body)
        grid = [self._split_cols(r) for r in rows]
        ncols = max((len(r) for r in grid), default=1)
        m_node = m_el("m")
        mpr = m_el("mPr")
        mcs = m_el("mcs")
        mc = m_el("mc")
        mcpr = m_el("mcPr")
        mcpr.append(m_el("count", {"val": str(ncols)}))
        mcpr.append(m_el("mcJc", {"val": jc}))
        mc.append(mcpr)
        mcs.append(mc)
        mpr.append(mcs)
        m_node.append(mpr)
        for r in grid:
            mr = m_el("mr")
            for c_idx in range(ncols):
                cell_txt = r[c_idx] if c_idx < len(r) else ""
                e_box = m_el("e")
                for node in LatexParser(cell_txt, self.sz, display=self.display).parse_seq():
                    e_box.append(node)
                mr.append(e_box)
            m_node.append(mr)

        d_node = m_el("d")
        dpr = m_el("dPr")
        dpr.append(m_el("begChr", {"val": beg_chr}))
        dpr.append(m_el("endChr", {"val": end_chr}))
        d_node.append(dpr)
        de = m_el("e")
        de.append(m_node)
        d_node.append(de)
        return [d_node]

    def parse_atom(self) -> list:
        self.skip_ws()
        if self.i >= self.n:
            return []
        ch = self.s[self.i]
        if ch == "{":
            grp = self.read_group_str()
            return LatexParser(grp, self.sz, display=self.display).parse_seq()
        if ch == "\\":
            cmd = self.read_cmd()[1:]
            if cmd in ("displaystyle", "tag"):
                if cmd == "tag":
                    _ = self.read_group_str()
                return []
            if cmd in ("frac", "dfrac"):
                num_s = self.read_group_str()
                den_s = self.read_group_str()
                f = m_el("f")
                num = m_el("num")
                for e in LatexParser(num_s, self.sz, display=self.display).parse_seq():
                    num.append(e)
                den = m_el("den")
                for e in LatexParser(den_s, self.sz, display=self.display).parse_seq():
                    den.append(e)
                f.append(num)
                f.append(den)
                return [f]
            if cmd == "sqrt":
                inner = self.read_group_str()
                rad = m_el("rad")
                rpr = m_el("radPr")
                rpr.append(m_el("degHide", {"val": "1"}))
                rad.append(rpr)
                rad.append(m_el("deg"))
                e_box = m_el("e")
                for e in LatexParser(inner, self.sz, display=self.display).parse_seq():
                    e_box.append(e)
                rad.append(e_box)
                return [rad]
            if cmd in ("text", "mathrm", "operatorname"):
                txt = self.read_group_str()
                if "\\" in txt:
                    # e.g. \text{N}\cdot\text{m} rarely nested; handle clean text
                    return [m_run(txt, normal=True, sz_half_pt=self.sz)]
                return [m_run(txt, normal=True, sz_half_pt=self.sz)]
            if cmd == "mathbf":
                txt = self.read_group_str()
                return [m_run(txt, sty="b", sz_half_pt=self.sz)]
            if cmd == "boldsymbol":
                txt = self.read_group_str().strip()
                if txt.startswith("\\") and txt[1:] in LATEX_SYMBOLS:
                    glyph, _ = LATEX_SYMBOLS[txt[1:]]
                    return [m_run(glyph, sty="bi", sz_half_pt=self.sz)]
                return [m_run(txt, sty="bi", sz_half_pt=self.sz)]
            if cmd == "mathcal":
                txt = self.read_group_str()
                return [m_run(txt, scr="script", sz_half_pt=self.sz)]
            if cmd == "mathbb":
                txt = self.read_group_str()
                return [m_run(txt, scr="double-struck", sty="p", sz_half_pt=self.sz)]
            if cmd in ACCENT_MAP:
                inner = self.read_group_str()
                acc = m_el("acc")
                apr = m_el("accPr")
                apr.append(m_el("chr", {"val": ACCENT_MAP[cmd]}))
                acc.append(apr)
                e_box = m_el("e")
                for e in LatexParser(inner, self.sz, display=self.display).parse_seq():
                    e_box.append(e)
                acc.append(e_box)
                return [acc]
            if cmd == "overrightarrow":
                inner = self.read_group_str()
                gc = m_el("groupChr")
                gpr = m_el("groupChrPr")
                gpr.append(m_el("chr", {"val": "→"}))
                gpr.append(m_el("pos", {"val": "top"}))
                gpr.append(m_el("vertJc", {"val": "bot"}))
                gc.append(gpr)
                e_box = m_el("e")
                for e in LatexParser(inner, self.sz, display=self.display).parse_seq():
                    e_box.append(e)
                gc.append(e_box)
                return [gc]
            if cmd == "left":
                beg_tok = self.read_delim_token()
                inner, end_tok = self.read_until_right()
                d_node = m_el("d")
                dpr = m_el("dPr")
                dpr.append(m_el("begChr", {"val": _delim_char(beg_tok)}))
                dpr.append(m_el("endChr", {"val": _delim_char(end_tok)}))
                d_node.append(dpr)
                e_box = m_el("e")
                for e in LatexParser(inner, self.sz, display=self.display).parse_seq():
                    e_box.append(e)
                d_node.append(e_box)
                return [d_node]
            if cmd == "begin":
                env = self.read_group_str().strip()
                body = self.read_until_end_env(env)
                if env == "bmatrix":
                    return self._build_matrix(body, "[", "]", jc="center")
                if env == "cases":
                    return self._build_matrix(body, "{", "", jc="left")
                return self._build_matrix(body, "", "", jc="left")
            if cmd in ("sum", "int"):
                sub_el = None
                sup_el = None
                for _ in range(2):
                    self.skip_ws()
                    if self.peek() == "_":
                        self.i += 1
                        sub_el = LatexParser(self.read_group_str(), self.sz, display=False).parse_seq()
                    elif self.peek() == "^":
                        self.i += 1
                        sup_el = LatexParser(self.read_group_str(), self.sz, display=False).parse_seq()
                # N-ary operand: keep empty <m:e> so subsequent multi-term integrands stay inline cleanly
                # (In Word OMML, nary with single-token e OR rest-of-term both work; putting next term inside e gives proper sizing!)
                nary = m_el("nary")
                npr = m_el("naryPr")
                npr.append(m_el("chr", {"val": "∑" if cmd == "sum" else "∫"}))
                lim_loc = "undOvr" if (cmd == "sum" and self.display) else "subSup"
                npr.append(m_el("limLoc", {"val": lim_loc}))
                if sub_el is None:
                    npr.append(m_el("subHide", {"val": "1"}))
                if sup_el is None:
                    npr.append(m_el("supHide", {"val": "1"}))
                nary.append(npr)
                sub_box = m_el("sub")
                for e in (sub_el or []):
                    sub_box.append(e)
                sup_box = m_el("sup")
                for e in (sup_el or []):
                    sup_box.append(e)
                e_box = m_el("e")
                # Attach next term cleanly into nary's <m:e> so Word displays ∫ cleanly without empty dotted box!
                nxt = self.parse_single_term_with_scripts()
                for e in nxt:
                    e_box.append(e)
                nary.append(sub_box)
                nary.append(sup_box)
                nary.append(e_box)
                return [nary]
            if cmd in LATEX_SYMBOLS:
                sym, is_nor = LATEX_SYMBOLS[cmd]
                if not sym:
                    return []
                return [m_run(sym, normal=is_nor, sz_half_pt=self.sz)]
            return [m_run(cmd, normal=True, sz_half_pt=self.sz)]

        self.i += 1
        if ch == "-":
            return [m_run("−", normal=True, sz_half_pt=self.sz)]
        if ch == "'":
            # Collect consecutive primes (' -> ′, '' -> ″)
            cnt = 1
            while self.i < self.n and self.s[self.i] == "'":
                cnt += 1
                self.i += 1
            glyph = "″" if cnt == 2 else ("′" * cnt)
            return [m_run(glyph, normal=True, sz_half_pt=self.sz)]
        if ch in "0123456789.,=+-/()[]%<>:|*":
            if ch.isdigit():
                buf = ch
                while self.i < self.n and (
                    self.s[self.i].isdigit()
                    or (self.s[self.i] == "." and self.i + 1 < self.n and self.s[self.i + 1].isdigit())
                ):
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
        prime_cnt = 0
        while True:
            self.skip_ws()
            if self.peek() == "_" and sub_nodes is None:
                self.i += 1
                sub_nodes = LatexParser(self.read_group_str(), self.sz, display=False).parse_seq()
            elif self.peek() == "^" and sup_nodes is None:
                self.i += 1
                sup_nodes = LatexParser(self.read_group_str(), self.sz, display=False).parse_seq()
            elif self.peek() == "'" and prime_cnt == 0:
                while self.i < self.n and self.s[self.i] == "'":
                    prime_cnt += 1
                    self.i += 1
            else:
                break

        # Emit baseline ′/″ (already superscript-height in Cambria Math) after base/subscript
        # instead of putting ′ inside <m:sup>, eliminating double-superscripted microscopic primes!
        prime_nodes = []
        if prime_cnt > 0:
            pglyph = "″" if prime_cnt == 2 else ("′" * prime_cnt)
            prime_nodes = [m_run(pglyph, normal=True, sz_half_pt=self.sz)]

        if sub_nodes is not None and sup_nodes is not None:
            box = m_el("sSubSup")
            e_box = m_el("e")
            for x in base:
                e_box.append(x)
            s_box = m_el("sub")
            for x in sub_nodes:
                s_box.append(x)
            p_box = m_el("sup")
            for x in sup_nodes:
                p_box.append(x)
            box.append(e_box)
            box.append(s_box)
            box.append(p_box)
            return [box] + prime_nodes
        if sub_nodes is not None:
            box = m_el("sSub")
            e_box = m_el("e")
            for x in base:
                e_box.append(x)
            s_box = m_el("sub")
            for x in sub_nodes:
                s_box.append(x)
            box.append(e_box)
            box.append(s_box)
            return [box] + prime_nodes
        if sup_nodes is not None:
            box = m_el("sSup")
            e_box = m_el("e")
            for x in base:
                e_box.append(x)
            p_box = m_el("sup")
            for x in sup_nodes:
                p_box.append(x)
            box.append(e_box)
            box.append(p_box)
            return [box] + prime_nodes
        return base + prime_nodes

    def parse_seq(self) -> list:
        res = []
        while True:
            self.skip_ws()
            if self.i >= self.n:
                break
            old_i = self.i
            nodes = self.parse_single_term_with_scripts()
            res.extend(nodes)
            if self.i == old_i:
                self.i += 1
        return res


def make_omath(latex: str, sz_half_pt: int = 23, display: bool = False):
    om = m_el("oMath")
    for node in LatexParser(latex, sz_half_pt=sz_half_pt, display=display).parse_seq():
        om.append(node)
    return om


def make_omath_para(latex: str, jc: str = "center", sz_half_pt: int = 24):
    omp = m_el("oMathPara")
    pr = m_el("oMathParaPr")
    pr.append(m_el("jc", {"val": jc}))
    omp.append(pr)
    omp.append(make_omath(latex, sz_half_pt=sz_half_pt, display=True))
    return omp


# ==============================================================================
# 2. OOXML Typography, SI Splitting, Fields, Three-Line Tables & SVG Embedding
# ==============================================================================
SI_WESTERN_CHARS = set("°·μ±×≤≥℃Φü–")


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


def suppress_numpr(ppr):
    numpr = ppr.find(qn("w:numPr"))
    if numpr is None:
        numpr = OxmlElement("w:numPr")
        ppr.append(numpr)
    else:
        for ch in list(numpr):
            numpr.remove(ch)
    nid = OxmlElement("w:numId")
    nid.set(qn("w:val"), "0")
    numpr.append(nid)


def set_run_font(run, ea_font: str = "宋体", ascii_font: str = "Times New Roman",
                 size_pt: float = 12.0, bold: bool = False,
                 color_rgb: tuple | None = None, highlight: bool = False,
                 hint: str = "eastAsia"):
    run.bold = bold
    run.font.name = ascii_font
    run.font.size = Pt(size_pt)
    if color_rgb is not None:
        run.font.color.rgb = RGBColor(*color_rgb)
    else:
        run.font.color.rgb = RGBColor(0, 0, 0)
    if highlight:
        run.font.highlight_color = WD_COLOR_INDEX.YELLOW
    rpr = run._r.get_or_add_rPr()
    # Prevent bold complex-script mismatch
    if not bold:
        bcs = rpr.find(qn("w:bCs"))
        if bcs is None:
            bcs = OxmlElement("w:bCs")
            rpr.append(bcs)
        bcs.set(qn("w:val"), "0")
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
    if run.text and (run.text[0] == " " or run.text[-1] == " "):
        for t in run._r.findall(qn("w:t")):
            t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")


def add_si_split_text(p, text: str, ea_font: str = "宋体", ascii_font: str = "Times New Roman",
                      size_pt: float = 12.0, bold: bool = False, highlight: bool = False,
                      superscript: bool = False):
    if not text:
        return
    buf = ""
    is_si = text[0] in SI_WESTERN_CHARS
    for ch in text:
        cur_si = ch in SI_WESTERN_CHARS
        if cur_si != is_si and buf:
            r = p.add_run(buf)
            r.font.superscript = superscript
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
        r.font.superscript = superscript
        if is_si:
            set_run_font(r, "Times New Roman", "Times New Roman", size_pt, bold=bold, highlight=highlight, hint="default")
        else:
            set_run_font(r, ea_font, ascii_font, size_pt, bold=bold, highlight=highlight, hint="eastAsia")


def add_rich_inline(p, text: str, ea_font: str = "宋体", ascii_font: str = "Times New Roman",
                    size_pt: float = 12.0, bold: bool = False, allow_cite_sup: bool = True):
    # Remove any accidental readability spaces around inline math
    text = re.sub(r"([\u4e00-\u9fff（）《》、，。：；])\s+(\$[^$\n]+\$)", r"\1\2", text)
    text = re.sub(r"(\$[^$\n]+\$)\s+([\u4e00-\u9fff（）《》、，。：；])", r"\1\2", text)
    # Match ⚠️...⚠️, **...**, $...$, and academic citations [1], [1–3], [4,5]
    if allow_cite_sup:
        pat = re.compile(r"(⚠️[^⚠️]+⚠️|\*\*[^*\n]+\*\*|\$[^$\n]+\$|\[\d+(?:[,–-]\d+)*\])")
    else:
        pat = re.compile(r"(⚠️[^⚠️]+⚠️|\*\*[^*\n]+\*\*|\$[^$\n]+\$)")
    pos = 0
    sz_half = int(round((size_pt - 0.5) * 2)) if size_pt >= 12.0 else int(round(size_pt * 2))
    for m in pat.finditer(text):
        if m.start() > pos:
            add_si_split_text(p, text[pos : m.start()], ea_font=ea_font, ascii_font=ascii_font, size_pt=size_pt, bold=bold)
        tok = m.group(0)
        if tok.startswith("⚠️") and tok.endswith("⚠️"):
            inner = tok[2:-2]
            for sp in re.split(r"(\$[^$\n]+\$)", inner):
                if not sp:
                    continue
                if sp.startswith("$") and sp.endswith("$"):
                    p._p.append(make_omath(sp[1:-1], sz_half_pt=sz_half))
                else:
                    add_si_split_text(p, sp, ea_font=ea_font, ascii_font=ascii_font, size_pt=size_pt, bold=bold, highlight=True)
        elif tok.startswith("**") and tok.endswith("**"):
            add_rich_inline(p, tok[2:-2], ea_font=ea_font, ascii_font=ascii_font, size_pt=size_pt, bold=True, allow_cite_sup=allow_cite_sup)
        elif tok.startswith("$") and tok.endswith("$"):
            p._p.append(make_omath(tok[1:-1], sz_half_pt=sz_half))
        elif tok.startswith("[") and tok.endswith("]"):
            # Render range dashes inside superscript citations with native <w:noBreakHyphen/> so [16-18] never splits across lines/pages
            parts_cite = re.split(r"([–-])", tok)
            for pc in parts_cite:
                if not pc:
                    continue
                if pc in ("–", "-"):
                    r_nb = p.add_run()
                    r_nb.font.superscript = True
                    set_run_font(r_nb, "Times New Roman", "Times New Roman", size_pt, bold=bold, hint="default")
                    r_nb._r.append(OxmlElement("w:noBreakHyphen"))
                else:
                    add_si_split_text(p, pc, ea_font=ea_font, ascii_font=ascii_font, size_pt=size_pt, bold=bold, superscript=True)
        pos = m.end()
    if pos < len(text):
        add_si_split_text(p, text[pos:], ea_font=ea_font, ascii_font=ascii_font, size_pt=size_pt, bold=bold)


def add_ref_inline(p, text: str, ea_font: str = "宋体", ascii_font: str = "Times New Roman",
                   size_pt: float = 10.5):
    """Dedicated reference renderer: protects GB/T, JJF, JJG with NBSP and sets Times New Roman on ASCII punctuation/Latin."""
    text = re.sub(r"\b(GB/T|JJF|JJG|ISO)\s+", "\\1\u00A0", text)
    # Split CJK segments (宋体 eastAsia) vs ASCII/Latin/punctuation segments (Times New Roman default) for crisp GB/T 7714 typography!
    for seg in re.split(r"([\u4e00-\u9fff\u3000-\u303f\uff00-\uffef]+)", text):
        if not seg:
            continue
        if re.match(r"^[\u4e00-\u9fff\u3000-\u303f\uff00-\uffef]+$", seg):
            r = p.add_run(seg)
            set_run_font(r, ea_font, ascii_font, size_pt, bold=False, hint="eastAsia")
        else:
            r = p.add_run(seg)
            set_run_font(r, ascii_font, ascii_font, size_pt, bold=False, hint="default")


def set_para_format(p, align=WD_ALIGN_PARAGRAPH.JUSTIFY, first_line_chars: int = 0,
                    line_val: int = 360, line_rule: str = "auto",
                    before_pt: float = 0.0, after_pt: float = 0.0,
                    keep_next: bool = False, keep_together: bool = False,
                    outline_lvl: int | None = None, page_break_before: bool = False,
                    widow_ctrl: bool = False, left_dxa: int = 0, hanging_dxa: int = 0):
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

    sp = ppr.find(qn("w:spacing"))
    if sp is None:
        sp = OxmlElement("w:spacing")
        ppr.append(sp)
    sp.set(qn("w:line"), str(line_val))
    sp.set(qn("w:lineRule"), line_rule)
    for k in ("w:beforeLines", "w:afterLines", "w:beforeAutospacing", "w:afterAutospacing"):
        if qn(k) in sp.attrib:
            del sp.attrib[qn(k)]

    ind = ppr.find(qn("w:ind"))
    if ind is None:
        ind = OxmlElement("w:ind")
        ppr.append(ind)
    for k in list(ind.attrib.keys()):
        del ind.attrib[k]
    if hanging_dxa > 0:
        ind.set(qn("w:left"), str(left_dxa))
        ind.set(qn("w:hanging"), str(hanging_dxa))
        ind.set(qn("w:firstLineChars"), "0")
    elif first_line_chars > 0:
        ind.set(qn("w:firstLineChars"), str(first_line_chars * 100))
        ind.set(qn("w:firstLine"), str(first_line_chars * 240))
    else:
        if left_dxa > 0:
            ind.set(qn("w:left"), str(left_dxa))
        ind.set(qn("w:firstLineChars"), "0")
        ind.set(qn("w:firstLine"), "0")

    if outline_lvl is not None:
        ol = ppr.find(qn("w:outlineLvl"))
        if ol is None:
            ol = OxmlElement("w:outlineLvl")
            ppr.append(ol)
        ol.set(qn("w:val"), str(outline_lvl))


def add_field(p, instr: str, placeholder: str = "", ea_font: str = "宋体",
              ascii_font: str = "Times New Roman", size_pt: float = 10.5, bold: bool = False):
    r_beg = p.add_run()
    set_run_font(r_beg, ea_font, ascii_font, size_pt, bold=bold)
    f1 = OxmlElement("w:fldChar")
    f1.set(qn("w:fldCharType"), "begin")
    r_beg._r.append(f1)

    r_ins = p.add_run()
    set_run_font(r_ins, ea_font, ascii_font, size_pt, bold=bold)
    it = OxmlElement("w:instrText")
    it.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    it.text = f" {instr} "
    r_ins._r.append(it)

    r_sep = p.add_run()
    set_run_font(r_sep, ea_font, ascii_font, size_pt, bold=bold)
    f2 = OxmlElement("w:fldChar")
    f2.set(qn("w:fldCharType"), "separate")
    r_sep._r.append(f2)

    if placeholder:
        r_val = p.add_run(placeholder)
        set_run_font(r_val, ea_font, ascii_font, size_pt, bold=bold)

    r_end = p.add_run()
    set_run_font(r_end, ea_font, ascii_font, size_pt, bold=bold)
    f3 = OxmlElement("w:fldChar")
    f3.set(qn("w:fldCharType"), "end")
    r_end._r.append(f3)


def add_svg_or_png_picture(doc, p, png_path: Path, width_cm: float | None = None,
                           height_cm: float | None = None, svg_counter: list[int] | None = None):
    """Embed PNG, and if matching lossless SVG exists in SVG_DIR, attach native asvg:svgBlip!"""
    r = p.add_run()
    if width_cm is not None:
        r.add_picture(str(png_path), width=Cm(width_cm))
    elif height_cm is not None:
        r.add_picture(str(png_path), height=Cm(height_cm))
    else:
        r.add_picture(str(png_path), width=Cm(TEXT_WIDTH_CM))

    svg_path = SVG_DIR / (png_path.stem + ".svg")
    if svg_path.exists():
        idx = svg_counter[0] if svg_counter else 1
        if svg_counter is not None:
            svg_counter[0] += 1
        partname = PackURI(f"/word/media/tech_vec_{idx:02d}.svg")
        svg_part = Part(partname, "image/svg+xml", svg_path.read_bytes(), doc.part.package)
        r_id = doc.part.relate_to(svg_part, RT.IMAGE)
        # Attach <a:extLst><a:ext uri="..."><asvg:svgBlip r:embed="..."/></a:ext></a:extLst> onto <a:blip>
        blips = r._r.findall(".//" + qn("a:blip"))
        if blips:
            blip = blips[0]
            ext_xml = (
                f'<a:extLst xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
                f'<a:ext uri="{{96DAC541-7B7A-43D3-8B79-37D633B846F1}}">'
                f'<asvg:svgBlip xmlns:asvg="http://schemas.microsoft.com/office/drawing/2016/SVG/main" '
                f'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
                f'r:embed="{r_id}"/>'
                f'</a:ext></a:extLst>'
            )
            blip.append(parse_xml(ext_xml))
        return True
    return False


def set_table_borders_none(tbl):
    tblPr = tbl._tbl.tblPr
    bdr = tblPr.find(qn("w:tblBorders"))
    if bdr is not None:
        tblPr.remove(bdr)
    tblPr.append(parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '<w:top w:val="none"/><w:left w:val="none"/><w:bottom w:val="none"/>'
        '<w:right w:val="none"/><w:insideH w:val="none"/><w:insideV w:val="none"/>'
        '</w:tblBorders>'
    ))


def set_table_three_line(tbl):
    """Standard academic three-line table: 1.5pt (sz=12) top/bottom, 0.5pt (sz=4) header rule, no verticals."""
    tblPr = tbl._tbl.tblPr
    bdr = tblPr.find(qn("w:tblBorders"))
    if bdr is not None:
        tblPr.remove(bdr)
    tblPr.append(parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '<w:top w:val="single" w:sz="12" w:space="0" w:color="000000"/>'
        '<w:bottom w:val="single" w:sz="12" w:space="0" w:color="000000"/>'
        '<w:left w:val="none"/><w:right w:val="none"/>'
        '<w:insideH w:val="none"/><w:insideV w:val="none"/>'
        '</w:tblBorders>'
    ))
    # Header row bottom border 0.5pt (sz=4)
    hdr = tbl.rows[0]
    trPr = hdr._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:tblHeader"))
    for tc in hdr._tr.findall(qn("w:tc")):
        tcPr = tc.get_or_add_tcPr()
        tb = tcPr.find(qn("w:tcBorders"))
        if tb is not None:
            tcPr.remove(tb)
        tcPr.append(parse_xml(
            f'<w:tcBorders {nsdecls("w")}>'
            '<w:bottom w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
            '</w:tcBorders>'
        ))


def set_table_widths_and_layout(tbl, col_widths_dxa: list[int], cell_pad_lr: int = 80, cell_pad_tb: int = 55):
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    tblPr = tbl._tbl.tblPr
    # Fixed table layout & exact total width
    tw = tblPr.find(qn("w:tblW"))
    if tw is None:
        tw = OxmlElement("w:tblW")
        tblPr.append(tw)
    tw.set(qn("w:w"), str(sum(col_widths_dxa)))
    tw.set(qn("w:type"), "dxa")

    tl = tblPr.find(qn("w:tblLayout"))
    if tl is None:
        tl = OxmlElement("w:tblLayout")
        tblPr.append(tl)
    tl.set(qn("w:type"), "fixed")

    tcm = tblPr.find(qn("w:tblCellMar"))
    if tcm is not None:
        tblPr.remove(tcm)
    tblPr.append(parse_xml(
        f'<w:tblCellMar {nsdecls("w")}>'
        f'<w:top w:w="{cell_pad_tb}" w:type="dxa"/>'
        f'<w:bottom w:w="{cell_pad_tb}" w:type="dxa"/>'
        f'<w:left w:w="{cell_pad_lr}" w:type="dxa"/>'
        f'<w:right w:w="{cell_pad_lr}" w:type="dxa"/>'
        f'</w:tblCellMar>'
    ))

    # Update tblGrid
    grid = tbl._tbl.find(qn("w:tblGrid"))
    if grid is not None:
        tbl._tbl.remove(grid)
    grid = OxmlElement("w:tblGrid")
    for w in col_widths_dxa:
        gc = OxmlElement("w:gridCol")
        gc.set(qn("w:w"), str(w))
        grid.append(gc)
    tblPr.addnext(grid)

    for tr in tbl._tbl.findall(qn("w:tr")):
        trPr = tr.get_or_add_trPr()
        if trPr.find(qn("w:cantSplit")) is None:
            trPr.append(OxmlElement("w:cantSplit"))
        for ci, tc in enumerate(tr.findall(qn("w:tc"))):
            tcPr = tc.get_or_add_tcPr()
            tcw = tcPr.find(qn("w:tcW"))
            if tcw is None:
                tcw = OxmlElement("w:tcW")
                tcPr.append(tcw)
            tcw.set(qn("w:w"), str(col_widths_dxa[ci]))
            tcw.set(qn("w:type"), "dxa")
            va = tcPr.find(qn("w:vAlign"))
            if va is None:
                va = OxmlElement("w:vAlign")
                tcPr.append(va)
            va.set(qn("w:val"), "center")


# Custom tuned column widths (exact sum = 8306 dxa) for all 26 chapter-prefixed tables!
TABLE_COL_WIDTHS: dict[str, list[int]] = {
    "1-1":  [2206, 1450, 1450, 1450, 1750],                 # 表1-1: 国内外指标对比 (5 cols)
    "1-2":  [2250, 1406, 4650],                             # 表1-2: 六杆参数 (3 cols)
    "1-3":  [1850, 1956, 4500],                             # 表1-3: 1.2函数映射 (3 cols)
    "1-4":  [620, 1520, 1080, 1560, 1526, 2000],            # 表1-4: 6杆敏感度与公差偏差 (6 cols)
    "1-5":  [1350, 1780, 1120, 1200, 2856],                 # 表1-5: 7铰链逆动力学反力 (5 cols)
    "1-6":  [2230, 1750, 2080, 2246],                       # 表1-6: 非圆齿轮校验 (4 cols, zero 1-char widows & +100 dxa for [0.643, 1.407]!)
    "1-7":  [1520, 1180, 1240, 1460, 1446, 1460],           # 表1-7: 非圆齿轮赫兹与弯曲校核 (6 cols, zero orphan 峰!)
    "1-8":  [1800, 3106, 3400],                             # 表1-8: Adams建模参数 (3 cols)
    "1-9":  [3506, 1200, 1200, 1200, 1200],                 # 表1-9: 平地多转速 (5 cols)
    "1-10": [1250, 1120, 1320, 1416, 1480, 1720],           # 表1-10: 35°纵坡消融 (6 cols)
    "1-11": [1160, 1020, 1520, 1240, 1010, 2356],           # 表1-11: 21组台阶二分扫描 (6 cols)
    "1-12": [1400, 1320, 1450, 1250, 1086, 1800],           # 表1-12: 连续阶梯纵坡扫描 (6 cols)
    "1-13": [1180, 1300, 1420, 1556, 1450, 1400],           # 表1-13: FEA六类关键件 (6 cols)
    "1-14": [1320, 1280, 1340, 1360, 1456, 1550],           # 表1-14: 传动箱304三轴校核 (6 cols)
    "1-15": [520, 1260, 1080, 540, 760, 2326, 1820],        # 表1-15: 20类非标件明细总表 (7 cols, 数量 1-line & 单重(kg) 2-line!)
    "1-16": [1250, 2350, 1080, 1520, 2106],                 # 表1-16: 4条公差链蒙特卡洛统计 (5 cols)
    "1-17": [1850, 3206, 3250],                             # 表1-17: 动力能源链五大总成 (3 cols)
    "1-18": [880, 1120, 1120, 1120, 1080, 1346, 1640],      # 表1-18: 电压×减速比极速扭矩对照 (7 cols)
    "1-19": [1850, 1656, 4800],                             # 表1-19: ESP32硬件与规则 (3 cols)
    "1-20": [1950, 2006, 4350],                             # 表1-20: 固件函数映射 (3 cols)
    "1-21": [1550, 2050, 1900, 1906, 900],                  # 表1-21: 控制8场景验证 (5 cols, wider col 5!)
    "1-22": [2150, 3056, 3100],                             # 表1-22: 双模式固件对照 (3 cols, zero 1-char widows!)
    "1-23": [560, 1580, 2360, 1906, 1900],                  # 表1-23: 8项国标考核指标总表 (5 cols, 序号 1-line & zero 1-char orphans!)
    "1-24": [520, 1530, 2200, 1826, 2230],                  # 表1-24: 4台外场主计量设备、科研用万用表与陪试品 (5 cols, 序号 1-line & zero orphan wraps!)
    "1-25": [1420, 1920, 1700, 1380, 1886],                 # 表1-25: 不确定度评定预算 (5 cols)
    "2-1":  [1500, 2200, 3206, 1400],                       # 表2-1: 2026节点任务对照 (4 cols)
}
for _tk, _tw in TABLE_COL_WIDTHS.items():
    assert sum(_tw) == TEXT_WIDTH_DXA, f"Table {_tk} width sum {sum(_tw)} != {TEXT_WIDTH_DXA}"

# Strict 2-tier table typography: 10.5pt (五号) for standard 3-5 col tables, 9.0pt (小五) ONLY for dense 6-7 col tables (ZERO 8.5pt!)
TABLE_FONT_PT: dict[str, float] = {
    "1-1": 10.5, "1-2": 10.5, "1-3": 10.5, "1-4": 9.0,  "1-5": 10.5, "1-6": 10.5,
    "1-7": 9.0,  "1-8": 10.5, "1-9": 10.5, "1-10": 9.0, "1-11": 9.0, "1-12": 9.0,
    "1-13": 10.5, "1-14": 9.0, "1-15": 9.0, "1-16": 9.0, "1-17": 10.5, "1-18": 9.0,
    "1-19": 10.5, "1-20": 10.5, "1-21": 9.0, "1-22": 10.5, "1-23": 9.0, "1-24": 9.0,
    "1-25": 9.0, "2-1": 10.5,
}


def add_anti_merge_spacer(doc, pt_height: float = 2.0):
    """Tiny empty borderless paragraph preventing Word from merging adjacent tables or bordered code boxes."""
    p = doc.add_paragraph()
    set_para_format(p, align=WD_ALIGN_PARAGRAPH.LEFT, first_line_chars=0,
                    line_val=max(20, int(round(pt_height * 20))), line_rule="exact",
                    before_pt=0, after_pt=0, widow_ctrl=False)


# Uniform sz=22 (11.0 pt) across ALL 76 display equations, with clean multi-line splits for wide equations -> ZERO clipping, ZERO 9pt shrinking!
UNIFORM_EQ_SZ = 22
MULTILINE_EQ_OVERRIDES: dict[str, tuple[list[str], int]] = {
    "1-5": ([
        r"l_{O_1A}\mathrm{e}^{\mathrm{i}\varphi_2} + l_{AC}\mathrm{e}^{\mathrm{i}(\theta_3 - \beta_1)} + l_{CE}\mathrm{e}^{\mathrm{i}\theta_5}",
        r"= l_{O_1O_2}\mathrm{e}^{\mathrm{i}\theta_1} + l_{O_2D}\mathrm{e}^{\mathrm{i}(\theta_4 + \beta_2)} + l_{DE}\mathrm{e}^{\mathrm{i}\psi}",
    ], UNIFORM_EQ_SZ),
    "1-9": ([
        r"\mathbf{r}_F(\varphi_2) = \begin{bmatrix} x_F(\varphi_2) \\ y_F(\varphi_2) \end{bmatrix} = \mathbf{r}_D(\varphi_2) + \mathbf{R}(\psi)\mathbf{p}_{DF}",
        r"= \mathbf{r}_D(\varphi_2) + \begin{bmatrix} \cos\psi & -\sin\psi \\ \sin\psi & \cos\psi \end{bmatrix}\begin{bmatrix} p_x \\ p_y \end{bmatrix}",
    ], UNIFORM_EQ_SZ),
    "1-11": ([
        r"\mathbf{J}_2\begin{bmatrix}\theta_5' \\ \psi'\end{bmatrix} = \begin{bmatrix} -l_{CE}\sin\theta_5 & l_{DE}\sin\psi \\ l_{CE}\cos\theta_5 & -l_{DE}\cos\psi \end{bmatrix}\begin{bmatrix}\theta_5' \\ \psi'\end{bmatrix}",
        r"= \begin{bmatrix} l_{O_1A}\sin\varphi_2 + l_{AC}\sin(\theta_3-\beta_1)\theta_3' - l_{O_2D}\sin(\theta_4+\beta_2)\theta_4' \\ -l_{O_1A}\cos\varphi_2 - l_{AC}\cos(\theta_3-\beta_1)\theta_3' + l_{O_2D}\cos(\theta_4+\beta_2)\theta_4' \end{bmatrix}",
    ], UNIFORM_EQ_SZ),
    "1-13": ([
        r"\mathbf{J}_2\begin{bmatrix}\theta_5'' \\ \psi''\end{bmatrix} =",
        r"\begin{bmatrix} l_{O_1A}\cos\varphi_2 + l_{AC}\!\left[\sin(\theta_3-\beta_1)\theta_3'' + \cos(\theta_3-\beta_1)(\theta_3')^2\right] + l_{CE}\cos\theta_5(\theta_5')^2 \\ l_{O_1A}\sin\varphi_2 + l_{AC}\!\left[-\cos(\theta_3-\beta_1)\theta_3'' + \sin(\theta_3-\beta_1)(\theta_3')^2\right] + l_{CE}\sin\theta_5(\theta_5')^2 \end{bmatrix}",
        r"- \begin{bmatrix} l_{O_2D}\!\left[\sin(\theta_4+\beta_2)\theta_4'' + \cos(\theta_4+\beta_2)(\theta_4')^2\right] + l_{DE}\cos\psi(\psi')^2 \\ l_{O_2D}\!\left[-\cos(\theta_4+\beta_2)\theta_4'' + \sin(\theta_4+\beta_2)(\theta_4')^2\right] + l_{DE}\sin\psi(\psi')^2 \end{bmatrix}",
    ], UNIFORM_EQ_SZ),
    "1-15": ([
        r"\tilde{s}_x(\tilde{\varphi}_2) = -\frac{\mathrm{d}x_F}{\mathrm{d}\tilde{\varphi}_2} = \frac{\mathrm{d}x_F}{\mathrm{d}\varphi_2} > 0, \qquad v_x(\tilde{\varphi}_2) = \tilde{s}_x(\tilde{\varphi}_2)\,\tilde{\omega}_2",
        r"a_x(\tilde{\varphi}_2) = \frac{\mathrm{d}\tilde{s}_x}{\mathrm{d}\tilde{\varphi}_2}\,\tilde{\omega}_2^2 = -\frac{\mathrm{d}^2 x_F}{\mathrm{d}\varphi_2^2}\,\tilde{\omega}_2^2",
    ], UNIFORM_EQ_SZ),
    "1-16": ([
        r"m^*(\tilde{\varphi}_2) = \arg\min_{m \in \{0,1,2,3\}} y_{c,m}(\tilde{\varphi}_2), \qquad \tilde{s}_{x,\text{4leg}}(\tilde{\varphi}_2) = \tilde{s}_x\!\left(\tilde{\varphi}_{2,m^*}\right)",
        r"\delta_v = \frac{\max \tilde{s}_{x,\text{4leg}} - \min \tilde{s}_{x,\text{4leg}}}{\operatorname{mean}(\tilde{s}_{x,\text{4leg}})}",
    ], UNIFORM_EQ_SZ),
    "1-17": ([
        r"\gamma_1(\tilde{\varphi}_2) = \arccos\!\left(\left|\frac{l_{AB}^2 + l_{O_2B}^2 - d_1^2(\tilde{\varphi}_2)}{2 l_{AB} l_{O_2B}}\right|\right)",
        r"\gamma_2(\tilde{\varphi}_2) = \arccos\!\left(\left|\frac{l_{CE}^2 + l_{DE}^2 - d_2^2(\tilde{\varphi}_2)}{2 l_{CE} l_{DE}}\right|\right)",
    ], UNIFORM_EQ_SZ),
    "1-18": ([
        r"\frac{\partial\boldsymbol{\theta}}{\partial l_i} = -\mathbf{J}_{\boldsymbol{\theta}}^{-1}\frac{\partial\mathbf{G}}{\partial l_i}, \qquad \mathbf{S}_{l_i}(\tilde{\varphi}_2) = \frac{\partial\mathbf{r}_F}{\partial l_i} = \left.\frac{\partial\mathbf{r}_F}{\partial l_i}\right|_{\boldsymbol{\theta}} + \frac{\partial\mathbf{r}_F}{\partial\boldsymbol{\theta}}\frac{\partial\boldsymbol{\theta}}{\partial l_i}",
        r"S_{l_i}(\tilde{\varphi}_2) = \left\|\mathbf{S}_{l_i}(\tilde{\varphi}_2)\right\|_2",
    ], UNIFORM_EQ_SZ),
    "1-20": ([
        r"\mathbf{f} = [R_{O_1x},\ R_{O_1y},\ R_{Ax},\ R_{Ay},\ R_{Bx},\ R_{By},\ R_{O_2x},\ R_{O_2y},",
        r"R_{Cx},\ R_{Cy},\ R_{Dx},\ R_{Dy},\ R_{Ex},\ R_{Ey},\ T_2]^{\mathrm{T}}",
    ], UNIFORM_EQ_SZ),
    "1-21": ([
        r"\sum_{j \in \mathcal{J}_k} \mathbf{R}_{j}^{(k)} + \mathbf{F}_{\text{ext},k} + m_k(\mathbf{g} - \mathbf{a}_{G_k}) = \mathbf{0}",
        r"\sum_{j \in \mathcal{J}_k} \left(\mathbf{r}_j - \mathbf{r}_{P_k}\right) \times \mathbf{R}_{j}^{(k)} + \left(\mathbf{r}_{\text{ext},k} - \mathbf{r}_{P_k}\right) \times \mathbf{F}_{\text{ext},k}",
        r"+ M_{\text{ext},k} + \left(\mathbf{r}_{G_k} - \mathbf{r}_{P_k}\right) \times m_k(\mathbf{g} - \mathbf{a}_{G_k}) - I_k\alpha_k = 0",
    ], UNIFORM_EQ_SZ),
    "1-23": ([
        r"\varepsilon_{\text{vw}}(\tilde{\varphi}_2) = \left| T_2(\tilde{\varphi}_2) + \mathbf{F}_{\text{ext}}^{\mathrm{T}}\frac{\mathrm{d}\mathbf{r}_F}{\mathrm{d}\varphi_2} \right| < 10^{-12}\ \text{N}\cdot\text{m}",
        r"\eta_{\text{div}} = 1 - \frac{\max \|\mathbf{R}_{O_1}\|_2}{\max \|\mathbf{R}_{O_2}\|_2}",
    ], UNIFORM_EQ_SZ),
    "1-24": ([
        r"i_{12}(\tilde{\varphi}_2) = \begin{cases} k_0\,\tilde{s}_x(\tilde{\varphi}_2), & \tilde{\varphi}_2 \in \Omega_{\text{st},2\text{leg}} \\ i_{\text{sw}}(\tilde{\varphi}_2), & \tilde{\varphi}_2 \in [0,2\pi)\setminus\Omega_{\text{st},2\text{leg}} \end{cases}",
        r"\int_{0}^{\pi} i_{12}(\tau)\,\mathrm{d}\tau = \pi",
    ], UNIFORM_EQ_SZ),
    "1-25": ([
        r"\varphi_1(\tilde{\varphi}_2) = \int_{0}^{\tilde{\varphi}_2} i_{12}(\tau)\,\mathrm{d}\tau, \qquad \tilde{\varphi}_2(\varphi_1) = \int_{0}^{\varphi_1} \frac{\mathrm{d}\xi}{i_{12}(\xi)}",
        r"\int_{0}^{2\pi} \frac{\mathrm{d}\varphi_1}{i_{12}(\varphi_1)} = 2\pi",
    ], UNIFORM_EQ_SZ),
    "1-28": ([
        r"\rho_1(\varphi_1) = \frac{\left[r_1^2 + (r_1')^2\right]^{3/2}}{r_1^2 + 2(r_1')^2 - r_1 r_1''}, \qquad \rho_2(\tilde{\varphi}_2) = \frac{\left[r_2^2 + (\dot{r}_2)^2\right]^{3/2}}{r_2^2 + 2(\dot{r}_2)^2 - r_2 \ddot{r}_2}",
    ], UNIFORM_EQ_SZ),
    "1-32": ([
        r"y_c(\tilde{\varphi}_2) = y_{C,\text{arc}}(\tilde{\varphi}_2) - R_f, \qquad \Delta y(\tilde{\varphi}_2) = \max_{\tau \in [0,2\pi)} y_{c,\text{4leg}}(\tau) - y_{c,\text{4leg}}(\tilde{\varphi}_2)",
        r"\Delta y_{\text{p-p}} = \max_{\tilde{\varphi}_2} \Delta y(\tilde{\varphi}_2)",
    ], UNIFORM_EQ_SZ),
    "1-37": ([
        r"F_t(\varphi_1) = \frac{T_2}{r_2(\tilde{\varphi}_2)} = \frac{T_1}{r_1(\varphi_1)}",
        r"\frac{1}{\rho_{\text{eq}}(\varphi_1)} = \frac{1}{\rho_{1,\text{inv}}(\varphi_1)} + \frac{1}{\rho_{2,\text{inv}}(\varphi_1)} = \frac{1}{\sin\alpha_0}\left(\frac{1}{\rho_1(\varphi_1)} + \frac{1}{\rho_2(\tilde{\varphi}_2)}\right)",
    ], UNIFORM_EQ_SZ),
    "1-41": ([
        r"\begin{cases} \mathbf{M}(\mathbf{q})\ddot{\mathbf{q}} + \mathbf{C}(\mathbf{q}, \dot{\mathbf{q}})\dot{\mathbf{q}} + \boldsymbol{\Phi}_{\mathbf{q}}^{\mathrm{T}}(\mathbf{q}, t)\boldsymbol{\lambda} = \mathbf{Q}_g(\mathbf{q}) + \mathbf{Q}_c(\mathbf{q}, \dot{\mathbf{q}}) + \mathbf{Q}_a(t) \\ \boldsymbol{\Phi}(\mathbf{q}, t) = \mathbf{0} \end{cases}",
    ], UNIFORM_EQ_SZ),
    "1-44": ([
        r"P_g(t) = \sum_{k \in \mathcal{K}_g} \omega_{z,k}(t)\,T_{z,k}(t), \qquad W_g^+ = \int_{t_1}^{t_2} \max\!\left(0,\, P_g(t)\right)\mathrm{d}t",
        r"P_{\text{pos}} = \frac{1}{t_2 - t_1}\sum_{g=1}^{4} W_g^+, \qquad \text{MCOT} = \frac{P_{\text{pos}}}{M g V}",
    ], UNIFORM_EQ_SZ),
    "1-45": ([
        r"\sin\varphi \approx \frac{H + h_{\text{f}} - h_{\text{r}}}{L}",
        r"\begin{cases} s_{\text{f}}(t) = \operatorname{STEP}(t, 20, 0, 30, +0.05) + \operatorname{STEP}(t, 50, 0, 60, -0.05) \\ s_{\text{r}}(t) = \operatorname{STEP}(t, 80, 0, 90, -0.05) + \operatorname{STEP}(t, 100, 0, 110, +0.05) \end{cases}",
    ], UNIFORM_EQ_SZ),
    "1-47": ([
        r"H_{\text{hi}}^{(k)} - H_{\text{lo}}^{(k)} \le \varepsilon_H = 2.0\text{mm}, \qquad H_{\text{lim}} = H_{\text{lo}}^{(k^*)}",
        r"\begin{cases} \text{模式I（跨阶卡滞）}: & \Delta y_F \ge H,\ \Delta y_R \le 20\text{mm},\ z_{R,\text{end}} \approx -0.495\text{m} \\ \text{模式II（前壁顶阻）}: & \Delta y_F \le 5\text{mm},\ \Delta y_R \le 5\text{mm},\ z_{R,\text{end}} \approx +0.221\text{m} \end{cases}",
    ], UNIFORM_EQ_SZ),
    "1-48": ([
        r"\mathbf{R}_{313}(\psi,\theta,\phi) = \mathbf{R}_z(\psi)\mathbf{R}_x(\theta)\mathbf{R}_z(\phi)",
        r"= \begin{bmatrix} c_\psi c_\phi - s_\psi c_\theta s_\phi & -c_\psi s_\phi - s_\psi c_\theta c_\phi & s_\psi s_\theta \\ s_\psi c_\phi + c_\psi c_\theta s_\phi & -s_\psi s_\phi + c_\psi c_\theta c_\phi & -c_\psi s_\theta \\ s_\theta s_\phi & s_\theta c_\phi & c_\theta \end{bmatrix}",
    ], UNIFORM_EQ_SZ),
    "1-51": ([
        r"\sigma_{\text{eq}} = \sqrt{\frac{1}{2}\left[(\sigma_1 - \sigma_2)^2 + (\sigma_2 - \sigma_3)^2 + (\sigma_3 - \sigma_1)^2\right]}",
        r"= \sqrt{\frac{1}{2}\left[(\sigma_x - \sigma_y)^2 + (\sigma_y - \sigma_z)^2 + (\sigma_z - \sigma_x)^2 + 6(\tau_{xy}^2 + \tau_{yz}^2 + \tau_{zx}^2)\right]}",
        r"n_s = \frac{\sigma_s}{\sigma_{\text{eq},\max}} \ge [n_s] > 1",
    ], UNIFORM_EQ_SZ),
    "1-55": ([
        r"r_m = \frac{1}{2}\left[\left(D_{\text{bore}} - D_{\text{o}}\right)_+ + \left(d_{\text{i}} - D_{\text{zcd}}\right)_+ + \left(d_{\text{zcd}} - d_{\text{shf}}\right)_+ + c_{\text{int}}\right]",
        r"m \in \{1,\ 2\}",
    ], UNIFORM_EQ_SZ),
    "1-56": ([
        r"\Delta C_{\text{un}} = e_{\text{cnc}} + r_1\cos\theta_1 + r_2\cos\theta_2, \qquad \Delta C_{\text{load}} = e_{\text{cnc}} + r_1 + r_2",
        r"\Delta j_t = 2\,\Delta C_{\text{load}}\tan\alpha_0, \qquad \Delta j_n = 2\,\Delta C_{\text{load}}\sin\alpha_0",
    ], UNIFORM_EQ_SZ),
    "1-58": ([
        r"U_m = D\,U_{\text{bus}} = K_e\,\omega_m + I\,R, \qquad T_m = K_t\,(I - I_0)",
        r"P_{\text{loss}} = I^2 R + K_e\,\omega_m\,I_0",
    ], UNIFORM_EQ_SZ),
    "1-63": ([
        r"E_{\text{batt}} = \frac{1}{\text{DoD}}\left(\frac{\text{MCOT}\cdot M g\,S_{\text{target}}}{3.6 \times 10^6\,\eta_{\text{sys}}} + \frac{P_{\text{aux}}\,T_{\text{target}}}{1000}\right)",
        r"m_{\text{batt}} = \frac{1000\,E_{\text{batt}}}{\rho_E}",
    ], UNIFORM_EQ_SZ),
    "1-64": ([
        r"v = \frac{v_R + v_L}{2}, \qquad \omega_{\text{ideal}} = \frac{v_R - v_L}{B}",
        r"\omega = \frac{v_R - v_L}{B_{\text{eff}}}, \qquad R = \left|\frac{v}{\omega}\right| = \frac{B_{\text{eff}}}{2}\left|\frac{v_R + v_L}{v_R - v_L}\right|",
    ], UNIFORM_EQ_SZ),
    "1-66": ([
        r"u_j^*(k) = \begin{cases} u_{j,0}, & |\Delta u_k| \le \delta \\ \operatorname{clip}\!\left(u_{j,0} + s_{\text{out}}\,q_j(k),\ u_{j,\min},\ u_{j,\max}\right), & |\Delta u_k| > \delta \end{cases}",
        r"q_j(k) = \left\lfloor \frac{|\Delta u_k|\,\Delta u_{j,\text{out}}^{(s_{\text{out}})} + \lfloor \Delta u_{\text{in}}^{(s_{\text{in}})} / 2 \rfloor}{\Delta u_{\text{in}}^{(s_{\text{in}})}} \right\rfloor",
    ], UNIFORM_EQ_SZ),
    "1-67": ([
        r"y_j(k) = \begin{cases} u_{j,0}, & \text{非受控态或满足}\ \mathcal{N}_k \\ y_j(k-1) + \delta y_j(k), & \text{受控运行态且}\ \neg\mathcal{N}_k \end{cases}",
        r"\delta y_j(k) = \operatorname{clip}\!\left(u_j^*(k) - y_j(k-1),\ -\Delta y_{\max}(k),\ +\Delta y_{\max}(k)\right)",
    ], UNIFORM_EQ_SZ),
    "1-73": ([
        r"H = \min\!\left(H_{\text{左}},\ H_{\text{中}},\ H_{\text{右}}\right), \qquad \eta = \frac{H}{H_{\text{腿}}} \times 100\% \ge 50\%",
        r"\theta = \min_{k=1,\dots,9} \theta_k \ge 35^\circ, \qquad R_{\text{区}} = \frac{D_0}{2} + 500\text{mm}",
    ], UNIFORM_EQ_SZ),
    "1-74": ([
        r"s(x) = \sqrt{\frac{1}{n-1}\sum_{i=1}^{n}\left(x_i - \bar{x}\right)^2}, \qquad u_A(\bar{x}) = \frac{s(x)}{\sqrt{n}}",
        r"u_B = \frac{a}{\sqrt{3}}, \qquad u_{B,\text{res}} = \frac{\delta}{2\sqrt{3}}",
    ], UNIFORM_EQ_SZ),
    "1-76": ([
        r"\frac{u_c(v)}{v} = \sqrt{\left(\frac{u(L)}{L}\right)^2 + \left(\frac{u(\Delta t)}{\Delta t}\right)^2}",
        r"\frac{u_c(\eta)}{\eta} = \sqrt{\left(\frac{u(H)}{H}\right)^2 + \left(\frac{u(H_{\text{腿}})}{H_{\text{腿}}}\right)^2}",
    ], UNIFORM_EQ_SZ),
}


def add_display_equation(doc, latex: str, eq_num: str):
    """Wide borderless 3-column table: left spacer (180) | centered OMML (7286) | right (1-x) (840)."""
    tbl = doc.add_table(rows=1, cols=3)
    set_table_borders_none(tbl)
    set_table_widths_and_layout(tbl, [180, 7286, 840], cell_pad_lr=10, cell_pad_tb=45)
    # Left spacer empty
    p0 = tbl.cell(0, 0).paragraphs[0]
    set_para_format(p0, align=WD_ALIGN_PARAGRAPH.LEFT, line_val=240, line_rule="auto")

    # Center OMML equation (uniform 11.0 pt = sz=22 across ALL 76 equations!)
    cell_mid = tbl.cell(0, 1)
    if eq_num in MULTILINE_EQ_OVERRIDES:
        eq_parts, sz_eq = MULTILINE_EQ_OVERRIDES[eq_num]
        for idx_l, part_tex in enumerate(eq_parts):
            pm = cell_mid.paragraphs[0] if idx_l == 0 else cell_mid.add_paragraph()
            set_para_format(pm, align=WD_ALIGN_PARAGRAPH.CENTER, line_val=265, line_rule="auto",
                            before_pt=(2 if idx_l > 0 else 0), after_pt=0)
            pm._p.append(make_omath_para(part_tex, jc="center", sz_half_pt=sz_eq))
    else:
        p1 = cell_mid.paragraphs[0]
        set_para_format(p1, align=WD_ALIGN_PARAGRAPH.CENTER, line_val=240, line_rule="auto")
        p1._p.append(make_omath_para(latex, jc="center", sz_half_pt=UNIFORM_EQ_SZ))

    # Right number
    p2 = tbl.cell(0, 2).paragraphs[0]
    set_para_format(p2, align=WD_ALIGN_PARAGRAPH.RIGHT, line_val=240, line_rule="auto")
    r = p2.add_run(f"({eq_num})")
    set_run_font(r, "宋体", "Times New Roman", 12.0, bold=False, hint="default")


def add_dual_subfigure(doc, img1: tuple[str, Path], img2: tuple[str, Path],
                       main_cap: str, chap_num: int, fig_num: int, svg_counter: list[int]):
    """Equal-column [4153, 4153] 2x2 borderless table: row 0 = height-matched images, row 1 = editable 宋体五号 (a)/(b)."""
    alt1, p1_path = img1
    alt2, p2_path = img2
    im1 = Image.open(p1_path)
    im2 = Image.open(p2_path)
    ar1 = im1.width / im1.height
    ar2 = im2.width / im2.height
    im1.close()
    im2.close()

    # For Fig 1-27 (third FEA dual-figure), break cleanly to a fresh page so 6 FEA contours span 2 spacious pages!
    if chap_num == 1 and fig_num == 27:
        p_pb = doc.add_paragraph()
        set_para_format(p_pb, align=WD_ALIGN_PARAGRAPH.LEFT, line_val=20, line_rule="exact",
                        before_pt=0, after_pt=0, page_break_before=True, widow_ctrl=False)

    max_col_w = 7.02  # fits comfortably inside 4153 dxa (~7.325 cm) with clean margins
    max_h = 7.2 if fig_num in (25, 26, 27) else 6.6
    h_cm = min(max_h, max_col_w / ar1, max_col_w / ar2)
    w1_cm = h_cm * ar1
    w2_cm = h_cm * ar2

    tbl = doc.add_table(rows=2, cols=2)
    set_table_borders_none(tbl)
    set_table_widths_and_layout(tbl, [4153, 4153], cell_pad_lr=40, cell_pad_tb=30)

    for ci, (alt, path, w_cm) in enumerate([(alt1, p1_path, w1_cm), (alt2, p2_path, w2_cm)]):
        p_img = tbl.cell(0, ci).paragraphs[0]
        set_para_format(p_img, align=WD_ALIGN_PARAGRAPH.CENTER, line_val=240, line_rule="auto", keep_next=True)
        add_svg_or_png_picture(doc, p_img, path, width_cm=w_cm, svg_counter=svg_counter)

        p_sub = tbl.cell(1, ci).paragraphs[0]
        set_para_format(p_sub, align=WD_ALIGN_PARAGRAPH.CENTER, line_val=240, line_rule="auto", before_pt=2, after_pt=2, keep_next=True)
        add_rich_inline(p_sub, alt, ea_font="宋体", ascii_font="Times New Roman", size_pt=10.5, bold=False, allow_cite_sup=False)

    add_figure_caption(doc, main_cap, chap_num, fig_num)


def add_quad_subfigure(doc, imgs: list[tuple[str, Path]],
                       main_cap: str, chap_num: int, fig_num: int, svg_counter: list[int]):
    """4-panel Adams sequence (2x2 borderless table, equal [4153, 4153] cols, native editable 宋体五号 (a)-(d) captions)."""
    tbl = doc.add_table(rows=4, cols=2)
    set_table_borders_none(tbl)
    set_table_widths_and_layout(tbl, [4153, 4153], cell_pad_lr=40, cell_pad_tb=25)

    w_cm = 7.05
    for idx_im, (alt, path) in enumerate(imgs[:4]):
        r_img = (idx_im // 2) * 2
        r_cap = r_img + 1
        c_idx = idx_im % 2

        p_img = tbl.cell(r_img, c_idx).paragraphs[0]
        set_para_format(p_img, align=WD_ALIGN_PARAGRAPH.CENTER, line_val=240, line_rule="auto", keep_next=True)
        add_svg_or_png_picture(doc, p_img, path, width_cm=w_cm, svg_counter=svg_counter)

        p_sub = tbl.cell(r_cap, c_idx).paragraphs[0]
        set_para_format(p_sub, align=WD_ALIGN_PARAGRAPH.CENTER, line_val=240, line_rule="auto",
                        before_pt=2, after_pt=(4 if r_cap == 1 else 2), keep_next=True)
        add_rich_inline(p_sub, alt, ea_font="宋体", ascii_font="Times New Roman", size_pt=10.5, bold=False, allow_cite_sup=False)

    add_figure_caption(doc, main_cap, chap_num, fig_num)


def add_single_figure(doc, img_path: Path, main_cap: str, chap_num: int, fig_num: int, svg_counter: list[int]):
    im = Image.open(img_path)
    ar = im.width / im.height
    im.close()

    # MATLAB & technical SVGs -> crisp 1:1 14.60 cm width (except narrow diagrams capped cleanly)
    is_svg = (SVG_DIR / (img_path.stem + ".svg")).exists()
    if is_svg:
        w_cm = min(TEXT_WIDTH_CM, 11.5 * ar) if ar < 1.25 else TEXT_WIDTH_CM
    else:
        max_h = 9.5 if ar < 1.35 else 10.5
        w_cm = min(TEXT_WIDTH_CM, max_h * ar)
        if ar >= 1.4:
            w_cm = min(TEXT_WIDTH_CM, max(12.5, w_cm))

    p_img = doc.add_paragraph()
    set_para_format(p_img, align=WD_ALIGN_PARAGRAPH.CENTER, line_val=240, line_rule="auto",
                    before_pt=6, after_pt=3, keep_next=True)
    add_svg_or_png_picture(doc, p_img, img_path, width_cm=w_cm, svg_counter=svg_counter)
    add_figure_caption(doc, main_cap, chap_num, fig_num)


def add_figure_caption(doc, title: str, chap_num: int, fig_num: int):
    p = doc.add_paragraph(style="caption")
    set_para_format(p, align=WD_ALIGN_PARAGRAPH.CENTER, line_val=240, line_rule="auto",
                    before_pt=2, after_pt=6, keep_next=False, keep_together=True)
    r_prefix = p.add_run(f"图{chap_num}-")
    set_run_font(r_prefix, "宋体", "Times New Roman", 10.5, bold=False, hint="eastAsia")
    seq_instr = r"SEQ 图 \* ARABIC \r 1" if (chap_num > 1 and fig_num == 1) else r"SEQ 图 \* ARABIC"
    add_field(p, seq_instr, placeholder=str(fig_num), size_pt=10.5)
    # Double NBSP (\u00A0\u00A0) with ALL-Times-New-Roman rFonts guarantees pixel-identical spacing across ALL LOF entries!
    r_sp = p.add_run("\u00A0\u00A0")
    set_run_font(r_sp, "Times New Roman", "Times New Roman", 10.5, bold=False, hint="default")
    add_rich_inline(p, title, ea_font="宋体", ascii_font="Times New Roman", size_pt=10.5, bold=False, allow_cite_sup=False)


def add_table_caption(doc, title: str, chap_num: int, tbl_num: int, extra_before_pt: float = 6.0):
    p = doc.add_paragraph(style="caption")
    set_para_format(p, align=WD_ALIGN_PARAGRAPH.CENTER, line_val=240, line_rule="auto",
                    before_pt=extra_before_pt, after_pt=3, keep_next=True, keep_together=True)
    r_prefix = p.add_run(f"表{chap_num}-")
    set_run_font(r_prefix, "宋体", "Times New Roman", 10.5, bold=False, hint="eastAsia")
    seq_instr = r"SEQ 表 \* ARABIC \r 1" if (chap_num > 1 and tbl_num == 1) else r"SEQ 表 \* ARABIC"
    add_field(p, seq_instr, placeholder=str(tbl_num), size_pt=10.5)
    r_sp = p.add_run("\u00A0\u00A0")
    set_run_font(r_sp, "Times New Roman", "Times New Roman", 10.5, bold=False, hint="default")
    add_rich_inline(p, title, ea_font="宋体", ascii_font="Times New Roman", size_pt=10.5, bold=False, allow_cite_sup=False)


def add_data_table(doc, headers: list[str], rows: list[list[str]], aligns: list[str], tbl_key: str):
    ncols = len(headers)
    widths = TABLE_COL_WIDTHS.get(tbl_key)
    if not widths or len(widths) != ncols:
        base_w = TEXT_WIDTH_DXA // ncols
        widths = [base_w] * (ncols - 1) + [TEXT_WIDTH_DXA - base_w * (ncols - 1)]
    font_pt = TABLE_FONT_PT.get(tbl_key, 10.5)
    sz_half = int(round(font_pt * 2))

    tbl = doc.add_table(rows=1 + len(rows), cols=ncols)
    set_table_widths_and_layout(tbl, widths, cell_pad_lr=60, cell_pad_tb=48)
    set_table_three_line(tbl)

    # Header row (supports <br> explicit multi-line headers to prevent orphan ） / 1-char wraps!)
    for ci, h_txt in enumerate(headers):
        cell = tbl.cell(0, ci)
        sublines = [seg.strip() for seg in h_txt.split("<br>")] if "<br>" in h_txt else [h_txt]
        for sli, seg in enumerate(sublines):
            p = cell.paragraphs[0] if sli == 0 else cell.add_paragraph()
            set_para_format(p, align=WD_ALIGN_PARAGRAPH.CENTER, line_val=260, line_rule="auto",
                            keep_next=True, widow_ctrl=False)
            add_rich_inline(p, seg, ea_font="宋体", ascii_font="Times New Roman", size_pt=font_pt, bold=True, allow_cite_sup=False)

    # Data rows (keep short tables together nicely; native left-aligned <m:oMathPara> for pure-math left cells!)
    keep_rows = len(rows) <= 8
    for ri, rdata in enumerate(rows):
        is_last = (ri == len(rows) - 1)
        for ci, cell_txt in enumerate(rdata):
            cell = tbl.cell(ri + 1, ci)
            al = aligns[ci] if ci < len(aligns) else "center"
            wd_al = WD_ALIGN_PARAGRAPH.LEFT if al == "left" else WD_ALIGN_PARAGRAPH.CENTER
            sublines = [seg.strip() for seg in cell_txt.split("<br>")] if "<br>" in cell_txt else [cell_txt]
            for sli, seg in enumerate(sublines):
                p = cell.paragraphs[0] if sli == 0 else cell.add_paragraph()
                set_para_format(p, align=wd_al, line_val=255, line_rule="auto",
                                keep_next=(keep_rows and not is_last) or (sli < len(sublines) - 1),
                                widow_ctrl=False)
                if wd_al == WD_ALIGN_PARAGRAPH.LEFT and re.fullmatch(r"\$[^$\n]+\$", seg):
                    p._p.append(make_omath_para(seg[1:-1], jc="left", sz_half_pt=sz_half))
                else:
                    add_rich_inline(p, seg, ea_font="宋体", ascii_font="Times New Roman", size_pt=font_pt, bold=False, allow_cite_sup=False)


def add_code_block(doc, code_lines: list[str], lang: str = ""):
    """N-row x 1-col bordered shaded Word table (insideH=none, cantSplit per single-line row, per-line w:left indent):
    guarantees seamless multi-page code flow (ZERO 90%-blank page jumps!), ONE clean outer border with ZERO inner lines,
    and ZERO '}' indent collapse!"""
    n_lines = len(code_lines)
    tbl = doc.add_table(rows=n_lines, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    tblPr = tbl._tbl.tblPr
    tw = tblPr.find(qn("w:tblW"))
    if tw is None:
        tw = OxmlElement("w:tblW")
        tblPr.append(tw)
    tw.set(qn("w:w"), str(TEXT_WIDTH_DXA))
    tw.set(qn("w:type"), "dxa")
    tl = tblPr.find(qn("w:tblLayout"))
    if tl is None:
        tl = OxmlElement("w:tblLayout")
        tblPr.append(tl)
    tl.set(qn("w:type"), "fixed")

    bdr = tblPr.find(qn("w:tblBorders"))
    if bdr is not None:
        tblPr.remove(bdr)
    tblPr.append(parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '<w:top w:val="single" w:sz="4" w:space="0" w:color="BFBFBF"/>'
        '<w:left w:val="single" w:sz="4" w:space="0" w:color="BFBFBF"/>'
        '<w:bottom w:val="single" w:sz="4" w:space="0" w:color="BFBFBF"/>'
        '<w:right w:val="single" w:sz="4" w:space="0" w:color="BFBFBF"/>'
        '<w:insideH w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        '<w:insideV w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        '</w:tblBorders>'
    ))
    tcm = tblPr.find(qn("w:tblCellMar"))
    if tcm is not None:
        tblPr.remove(tcm)
    tblPr.append(parse_xml(
        f'<w:tblCellMar {nsdecls("w")}>'
        '<w:top w:w="0" w:type="dxa"/><w:bottom w:w="0" w:type="dxa"/>'
        '<w:left w:w="100" w:type="dxa"/><w:right w:w="100" w:type="dxa"/>'
        '</w:tblCellMar>'
    ))
    grid = tbl._tbl.find(qn("w:tblGrid"))
    if grid is not None:
        tbl._tbl.remove(grid)
    grid = OxmlElement("w:tblGrid")
    gc = OxmlElement("w:gridCol")
    gc.set(qn("w:w"), str(TEXT_WIDTH_DXA))
    grid.append(gc)
    tblPr.addnext(grid)

    closing_tokens = {"}", "};", ")", "),", "]", "],", "},", "])", "]),"}
    for idx, line in enumerate(code_lines):
        row = tbl.rows[idx]
        trPr = row._tr.get_or_add_trPr()
        trPr.append(OxmlElement("w:cantSplit"))

        cell = row.cells[0]
        tcPr = cell._tc.get_or_add_tcPr()
        tcw = tcPr.find(qn("w:tcW"))
        if tcw is None:
            tcw = OxmlElement("w:tcW")
            tcPr.append(tcw)
        tcw.set(qn("w:w"), str(TEXT_WIDTH_DXA))
        tcw.set(qn("w:type"), "dxa")
        tcPr.append(parse_xml(
            f'<w:shd {nsdecls("w")} w:val="clear" w:color="auto" w:fill="F7F8FA"/>'
        ))
        if idx == 0 or idx == n_lines - 1:
            t_pad = 65 if idx == 0 else 0
            b_pad = 65 if idx == n_lines - 1 else 0
            tcPr.append(parse_xml(
                f'<w:tcMar {nsdecls("w")}>'
                f'<w:top w:w="{t_pad}" w:type="dxa"/><w:bottom w:w="{b_pad}" w:type="dxa"/>'
                '</w:tcMar>'
            ))

        p = cell.paragraphs[0]
        n_lead = len(line) - len(line.lstrip(" "))
        content = line[n_lead:] if line.strip() else " "
        s_strip = content.strip()
        next_strip = code_lines[idx + 1].strip() if idx + 1 < n_lines else ""
        keep_n = (
            (idx == 0 and n_lines > 1)
            or (idx == n_lines - 2 and n_lines >= 2)
            or (next_strip in closing_tokens)
            or (idx < n_lines - 1 and (
                s_strip.startswith(("def ", "for ", "void ", "bool ", "uint16_t ", "InputSnapshot ", "# ---", "// ---"))
                or s_strip.endswith("{")
            ))
        )
        left_dxa = n_lead * 84
        set_para_format(
            p, align=WD_ALIGN_PARAGRAPH.LEFT, first_line_chars=0,
            line_val=215, line_rule="auto",
            before_pt=0.0, after_pt=0.0,
            keep_next=keep_n, keep_together=True,
            widow_ctrl=False, left_dxa=left_dxa,
        )
        r = p.add_run(content)
        set_run_font(r, ea_font="宋体", ascii_font="Consolas", size_pt=7.6, bold=False, hint="default")
        for t in r._r.findall(qn("w:t")):
            t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")


# ==============================================================================
# 3. Clean Mother Template Styles & Headers/Footers (Read-Only Load!)
# ==============================================================================
def configure_footer_page_num(section, fmt: str = "decimal", start: int = 1):
    section.different_first_page_header_footer = False
    section.header.is_linked_to_previous = False
    section.footer.is_linked_to_previous = False

    # Clear header
    for p in list(section.header.paragraphs):
        p._element.getparent().remove(p._element)
    section.header.add_paragraph()

    # Clean centered PAGE number in footer
    for p in list(section.footer.paragraphs):
        p._element.getparent().remove(p._element)
    fp = section.footer.add_paragraph()
    set_para_format(fp, align=WD_ALIGN_PARAGRAPH.CENTER, line_val=240, line_rule="auto")
    add_field(fp, "PAGE", placeholder=("I" if fmt == "upperRoman" else "1"),
              ea_font="宋体", ascii_font="Times New Roman", size_pt=9.0)

    sectPr = section._sectPr
    # Remove any odd/even/first references so only default footer applies cleanly
    for tag in ("w:headerReference", "w:footerReference"):
        for ref in list(sectPr.findall(qn(tag))):
            if ref.get(qn("w:type")) in ("even", "first"):
                sectPr.remove(ref)
    pgNum = sectPr.find(qn("w:pgNumType"))
    if pgNum is None:
        pgNum = OxmlElement("w:pgNumType")
        sectPr.append(pgNum)
    pgNum.set(qn("w:start"), str(start))
    if fmt == "upperRoman":
        pgNum.set(qn("w:fmt"), "upperRoman")
    elif qn("w:fmt") in pgNum.attrib:
        del pgNum.attrib[qn("w:fmt")]


def clean_template_styles(doc):
    """Normalize key inherited styles in template styles.xml so Word auto-TOC & headings are spotless."""
    # Disable evenAndOddHeaders in settings.xml so footers are uniform on all pages
    settings = doc.settings.element
    eoh = settings.find(qn("w:evenAndOddHeaders"))
    if eoh is not None:
        settings.remove(eoh)
    # Enable automatic field update on open
    uf = settings.find(qn("w:updateFields"))
    if uf is None:
        uf = OxmlElement("w:updateFields")
        settings.append(uf)
    uf.set(qn("w:val"), "true")

    styles_el = doc.styles.element
    for st in styles_el.findall(qn("w:style")):
        sid = st.get(qn("w:styleId"))
        if sid in ("1", "20", "30", "21", "31", "a7"):
            ppr = st.find(qn("w:pPr"))
            if sid in ("1", "20", "30") and ppr is not None:
                numpr = ppr.find(qn("w:numPr"))
                if numpr is not None:
                    ppr.remove(numpr)
            rpr_h = st.find(qn("w:rPr"))
            if rpr_h is not None:
                rf_h = rpr_h.find(qn("w:rFonts"))
                if rf_h is not None:
                    clear_theme_rfonts(rf_h)
        if sid in ("TOC1", "TOC2", "TOC3", "aff9"):
            # Make TOC / 插图清单 / 附表清单 crisp 宋体小四 12pt + Times New Roman, left-aligned, right="480" -> guaranteed dot leaders!
            ppr = st.find(qn("w:pPr"))
            if ppr is None:
                ppr = OxmlElement("w:pPr")
                st.append(ppr)
            disable_autospace(ppr)
            jc = ppr.find(qn("w:jc"))
            if jc is None:
                jc = OxmlElement("w:jc")
                ppr.append(jc)
            jc.set(qn("w:val"), "left")
            sp = ppr.find(qn("w:spacing"))
            if sp is None:
                sp = OxmlElement("w:spacing")
                ppr.append(sp)
            sp.set(qn("w:before"), "20" if sid == "TOC1" else "0")
            sp.set(qn("w:after"), "20" if sid == "TOC1" else "0")
            sp.set(qn("w:line"), "315" if sid != "aff9" else "340")
            sp.set(qn("w:lineRule"), "auto")

            ind = ppr.find(qn("w:ind"))
            if ind is None:
                ind = OxmlElement("w:ind")
                ppr.append(ind)
            for k in list(ind.attrib.keys()):
                del ind.attrib[k]
            left_map = {"TOC1": "0", "TOC2": "240", "TOC3": "480", "aff9": "0"}
            ind.set(qn("w:left"), left_map[sid])
            ind.set(qn("w:right"), "480")
            ind.set(qn("w:firstLine"), "0")
            ind.set(qn("w:firstLineChars"), "0")

            # Keep multi-line TOC / Figure List / Table List entries together so no entry splits across front-matter pages
            if ppr.find(qn("w:keepLines")) is None:
                ppr.append(OxmlElement("w:keepLines"))

            # Add clean right-aligned dot-leader tab at TEXT_WIDTH_DXA
            tabs = ppr.find(qn("w:tabs"))
            if tabs is not None:
                ppr.remove(tabs)
            ppr.append(parse_xml(
                f'<w:tabs {nsdecls("w")}><w:tab w:val="right" w:leader="dot" w:pos="{TEXT_WIDTH_DXA}"/></w:tabs>'
            ))

            rpr = st.find(qn("w:rPr"))
            if rpr is None:
                rpr = OxmlElement("w:rPr")
                st.append(rpr)
            rfonts = rpr.find(qn("w:rFonts"))
            if rfonts is None:
                rfonts = OxmlElement("w:rFonts")
                rpr.insert(0, rfonts)
            clear_theme_rfonts(rfonts)
            rfonts.set(qn("w:ascii"), "Times New Roman")
            rfonts.set(qn("w:hAnsi"), "Times New Roman")
            rfonts.set(qn("w:eastAsia"), "宋体")
            rfonts.set(qn("w:cs"), "Times New Roman")
            for sz_tag in ("w:sz", "w:szCs"):
                el = rpr.find(qn(sz_tag))
                if el is None:
                    el = OxmlElement(sz_tag)
                    rpr.append(el)
                el.set(qn("w:val"), "24")  # 12 pt 小四
            # Strictly upright, non-bold, non-caps across TOC1/TOC2/TOC3/aff9 (uniform dot-leader weight!)
            for clr_tag in ("w:i", "w:iCs", "w:b", "w:bCs", "w:caps", "w:smallCaps"):
                el = rpr.find(qn(clr_tag))
                if el is None:
                    el = OxmlElement(clr_tag)
                    rpr.append(el)
                el.set(qn("w:val"), "0")


def clear_document_body(doc):
    """Remove all existing paragraphs, tables, and intermediate sectPr from template body, keeping final sectPr."""
    body = doc.element.body
    for child in list(body):
        if child.tag != qn("w:sectPr"):
            body.remove(child)


# ==============================================================================
# 4. Markdown Parser & Full Document Assembly
# ==============================================================================
def parse_md_table(lines: list[str], start: int) -> tuple[list[str], list[list[str]], list[str], int]:
    def split_row(s: str) -> list[str]:
        s = s.strip()
        if s.startswith("|"):
            s = s[1:]
        if s.endswith("|"):
            s = s[:-1]
        return [c.strip() for c in s.split("|")]

    headers = split_row(lines[start])
    sep = split_row(lines[start + 1])
    aligns = []
    for s in sep:
        if s.startswith(":") and s.endswith(":"):
            aligns.append("center")
        elif s.endswith(":"):
            aligns.append("right")
        else:
            aligns.append("left")
    rows = []
    i = start + 2
    while i < len(lines) and lines[i].strip().startswith("|"):
        rows.append(split_row(lines[i]))
        i += 1
    return headers, rows, aligns, i


def scrub_docx_metadata(docx_path: Path):
    """Remove unrelated mother-template custom properties, WPS/MathType customXml, and <Company>."""
    tmp_zip = docx_path.with_suffix(".scrub.docx")
    drop_parts = {
        "docProps/custom.xml",
        "customXml/item1.xml",
        "customXml/itemProps1.xml",
        "customXml/_rels/item1.xml.rels",
    }
    with zipfile.ZipFile(docx_path, "r") as zin, zipfile.ZipFile(tmp_zip, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            if item.filename in drop_parts:
                continue
            data = zin.read(item.filename)
            if item.filename == "[Content_Types].xml":
                txt = data.decode("utf-8")
                txt = re.sub(r'<Override[^>]*PartName="/(docProps/custom\.xml|customXml/itemProps1\.xml)"[^>]*/>', "", txt)
                data = txt.encode("utf-8")
            elif item.filename == "_rels/.rels":
                txt = data.decode("utf-8")
                txt = re.sub(r'<Relationship[^>]*Target="docProps/custom\.xml"[^>]*/>', "", txt)
                data = txt.encode("utf-8")
            elif item.filename == "word/_rels/document.xml.rels":
                txt = data.decode("utf-8")
                txt = re.sub(r'<Relationship[^>]*Target="\.\./customXml/item1\.xml"[^>]*/>', "", txt)
                data = txt.encode("utf-8")
            elif item.filename == "docProps/app.xml":
                txt = data.decode("utf-8")
                txt = re.sub(r"<Company>[^<]*</Company>", "<Company></Company>", txt)
                data = txt.encode("utf-8")
            elif item.filename == "docProps/core.xml":
                txt = data.decode("utf-8")
                txt = re.sub(r"<dcterms:created[^>]*>[^<]*</dcterms:created>",
                             '<dcterms:created xsi:type="dcterms:W3CDTF">2026-12-23T00:00:00Z</dcterms:created>', txt)
                txt = re.sub(r"<dcterms:modified[^>]*>[^<]*</dcterms:modified>",
                             '<dcterms:modified xsi:type="dcterms:W3CDTF">2026-12-23T00:00:00Z</dcterms:modified>', txt)
                txt = re.sub(r"<cp:lastPrinted>[^<]*</cp:lastPrinted>", "", txt)
                data = txt.encode("utf-8")
            zout.writestr(item, data)
    shutil.move(str(tmp_zip), str(docx_path))


def build_docx():
    # Read-only load mother template
    doc = docx.Document(str(TEMPLATE_DOCX))
    # Scrub unrelated template core metadata (prevents leaking "关于开展安徽省自然科学基金" / "微软用户")
    cp = doc.core_properties
    cp.title = "2026年度科技报告（高机动多足底盘）"
    cp.subject = "面向高机动无人系统XXX技术研究"
    cp.author = ""
    cp.last_modified_by = ""
    cp.comments = ""
    cp.keywords = ""
    cp.category = ""
    clean_template_styles(doc)
    clear_document_body(doc)

    # ---- SECTION 1: Front Matter (目录 / 插图清单 / 附表清单, Roman I, II...) ----
    sec1 = doc.sections[0]
    sec1.page_width = Emu(int(21.0 * 360000))
    sec1.page_height = Emu(int(29.7 * 360000))
    sec1.top_margin = Cm(2.54)
    sec1.bottom_margin = Cm(2.54)
    sec1.left_margin = Cm(3.175)
    sec1.right_margin = Cm(3.175)
    configure_footer_page_num(sec1, fmt="upperRoman", start=1)

    def add_front_list(title: str, field_instr: str, page_break: bool = False):
        p_t = doc.add_paragraph()
        set_para_format(p_t, align=WD_ALIGN_PARAGRAPH.CENTER, line_val=360, line_rule="auto",
                        before_pt=0, after_pt=12, keep_next=True, page_break_before=page_break)
        r = p_t.add_run(title)
        set_run_font(r, "宋体", "Times New Roman", 16.0, bold=True, hint="eastAsia")

        p_f = doc.add_paragraph(style=("TOC1" if "1-3" in field_instr else "table of figures"))
        set_para_format(p_f, align=WD_ALIGN_PARAGRAPH.LEFT, line_val=360, line_rule="auto")
        add_field(p_f, field_instr, placeholder="（请通过 Word 更新域自动生成）", size_pt=12.0)

    add_front_list("目录", r'TOC \o "1-3" \h \z \u', page_break=False)
    add_front_list("插图清单", r'TOC \h \z \c "图"', page_break=True)
    add_front_list("附表清单", r'TOC \h \z \c "表"', page_break=True)

    # ---- SECTION 2: Main Body (Arabic 1, 2, 3...) ----
    sec2 = doc.add_section(WD_SECTION.NEW_PAGE)
    # Also disable autoSpaceDE/DN on the section-break carrier paragraph (ensures 100% of body paragraphs have autoSpace=0!)
    if doc.paragraphs:
        disable_autospace(doc.paragraphs[-1]._p.get_or_add_pPr())
    sec2.page_width = sec1.page_width
    sec2.page_height = sec1.page_height
    sec2.top_margin = sec1.top_margin
    sec2.bottom_margin = sec1.bottom_margin
    sec2.left_margin = sec1.left_margin
    sec2.right_margin = sec1.right_margin
    configure_footer_page_num(sec2, fmt="decimal", start=1)

    # Parse Master Markdown
    lines = MD_PATH.read_text(encoding="utf-8").splitlines()
    i = 0
    n = len(lines)
    svg_counter = [1]
    in_references = False
    after_table = False
    after_figure = False
    last_was_table = False
    last_was_code = False
    first_h1_seen = False

    while i < n:
        raw = lines[i]
        s = raw.strip()

        if not s or s == "---":
            i += 1
            continue

        # 1. Headings (# / ## / ###)
        if s.startswith("# "):
            title = s[2:].strip()
            in_references = (title == "参考文献")
            p = doc.add_paragraph(style="Heading 1")
            suppress_numpr(p._p.get_or_add_pPr())
            # Start each top-level chapter (1, 2, 3, 参考文献) on a new page cleanly (except 引言 right after sec break)
            pb = first_h1_seen
            first_h1_seen = True
            set_para_format(p, align=WD_ALIGN_PARAGRAPH.LEFT, line_val=360, line_rule="auto",
                            before_pt=12, after_pt=12, keep_next=True, keep_together=True, outline_lvl=0, page_break_before=pb)
            add_rich_inline(p, title, ea_font="宋体", ascii_font="Times New Roman", size_pt=16.0, bold=True, allow_cite_sup=False)
            after_table = False; after_figure = False; last_was_table = False; last_was_code = False
            i += 1
            continue

        if s.startswith("## "):
            title = s[3:].strip()
            p = doc.add_paragraph(style="Heading 2")
            suppress_numpr(p._p.get_or_add_pPr())
            set_para_format(p, align=WD_ALIGN_PARAGRAPH.LEFT, line_val=360, line_rule="auto",
                            before_pt=10, after_pt=6, keep_next=True, keep_together=True, outline_lvl=1)
            add_rich_inline(p, title, ea_font="宋体", ascii_font="Times New Roman", size_pt=14.0, bold=True, allow_cite_sup=False)
            after_table = False; after_figure = False; last_was_table = False; last_was_code = False
            i += 1
            continue

        if s.startswith("### "):
            title = s[4:].strip()
            p = doc.add_paragraph(style="Heading 3")
            suppress_numpr(p._p.get_or_add_pPr())
            set_para_format(p, align=WD_ALIGN_PARAGRAPH.LEFT, line_val=360, line_rule="auto",
                            before_pt=8, after_pt=6, keep_next=True, keep_together=True, outline_lvl=2)
            add_rich_inline(p, title, ea_font="黑体", ascii_font="Times New Roman", size_pt=14.0, bold=True, allow_cite_sup=False)
            after_table = False; after_figure = False; last_was_table = False; last_was_code = False
            i += 1
            continue

        # 2. 引言 subheadings: （1）研究背景... / （2）研究目标 / （3）研究内容 / （4）研究方案
        if re.match(r"^（[1-4]）(研究背景|研究目标|研究内容|研究方案)", s):
            p = doc.add_paragraph()
            set_para_format(p, align=WD_ALIGN_PARAGRAPH.LEFT, first_line_chars=0,
                            line_val=360, line_rule="auto", before_pt=6, after_pt=3, keep_next=True, keep_together=True)
            add_rich_inline(p, s, ea_font="宋体", ascii_font="Times New Roman", size_pt=14.0, bold=True, allow_cite_sup=False)
            after_table = False; after_figure = False; last_was_table = False; last_was_code = False
            i += 1
            continue

        # 3. Fenced Code Block (1x1 shaded bordered table -> prevent merge with adjacent tables/code!)
        if s.startswith("```"):
            lang = s[3:].strip()
            code_lines = []
            i += 1
            while i < n and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            i += 1  # skip closing ```
            if last_was_table or last_was_code:
                add_anti_merge_spacer(doc, pt_height=5.0)
            add_code_block(doc, code_lines, lang=lang)
            after_table = True; after_figure = False; last_was_table = True; last_was_code = True
            continue

        # 4. Display Equation ($$ ... $$)
        if s == "$$":
            eq_lines = []
            i += 1
            while i < n and lines[i].strip() != "$$":
                eq_lines.append(lines[i].strip())
                i += 1
            i += 1  # skip closing $$
            eq_full = " ".join(eq_lines)
            m_tag = re.search(r"\\tag\{([^}]+)\}", eq_full)
            eq_num = m_tag.group(1) if m_tag else ""
            eq_body = re.sub(r"\\tag\{[^}]+\}", "", eq_full).strip()
            if last_was_table:
                add_anti_merge_spacer(doc, pt_height=2.0)
            add_display_equation(doc, eq_body, eq_num)
            after_table = False; after_figure = False; last_was_table = True; last_was_code = False
            continue

        # 5. Image(s) + Figure Caption (single, paired dual-subfigure, or 4-panel quad-subfigure)
        if s.startswith("!["):
            imgs: list[tuple[str, Path]] = []
            while i < n and lines[i].strip().startswith("!["):
                m_im = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)$", lines[i].strip())
                if m_im:
                    imgs.append((m_im.group(1), BASE_DIR / m_im.group(2)))
                i += 1
            while i < n and not lines[i].strip():
                i += 1
            cap_text = ""
            chap_num = 1
            fig_num = 0
            if i < n:
                m_cap = re.match(r"^图(\d+)-(\d+)\s+(.+)$", lines[i].strip())
                if m_cap:
                    chap_num = int(m_cap.group(1))
                    fig_num = int(m_cap.group(2))
                    cap_text = m_cap.group(3).strip()
                    i += 1
            if len(imgs) == 4:
                if last_was_table:
                    add_anti_merge_spacer(doc, pt_height=6.0)
                add_quad_subfigure(doc, imgs, cap_text, chap_num, fig_num, svg_counter)
            elif len(imgs) == 2:
                if last_was_table:
                    add_anti_merge_spacer(doc, pt_height=6.0)
                add_dual_subfigure(doc, imgs[0], imgs[1], cap_text, chap_num, fig_num, svg_counter)
            elif len(imgs) == 1:
                add_single_figure(doc, imgs[0][1], cap_text, chap_num, fig_num, svg_counter)
            after_table = False; after_figure = True; last_was_table = False; last_was_code = False
            continue

        # 6. Table Caption + Markdown Table
        m_tbl = re.match(r"^表(\d+)-(\d+)\s+(.+)$", s)
        if m_tbl:
            chap_num = int(m_tbl.group(1))
            tbl_num = int(m_tbl.group(2))
            tbl_key = f"{chap_num}-{tbl_num}"
            tbl_title = m_tbl.group(3).strip()
            i += 1
            while i < n and not lines[i].strip():
                i += 1
            extra_pt = 10.0 if (after_figure or after_table) else 6.0
            add_table_caption(doc, tbl_title, chap_num, tbl_num, extra_before_pt=extra_pt)
            if i < n and lines[i].strip().startswith("|"):
                headers, rows, aligns, i = parse_md_table(lines, i)
                add_data_table(doc, headers, rows, aligns, tbl_key)
                after_table = True; after_figure = False; last_was_table = True; last_was_code = False
            continue

        # 7. Reference Entry (tab-aligned hanging indent + hint='default' ASCII punctuation + NBSP GB/T!)
        m_ref = re.match(r"^(\[\d+\])\s+(.+)$", s) if in_references else None
        if m_ref:
            p = doc.add_paragraph()
            set_para_format(p, align=WD_ALIGN_PARAGRAPH.JUSTIFY, first_line_chars=0,
                            line_val=290, line_rule="auto", before_pt=0, after_pt=1.8,
                            left_dxa=480, hanging_dxa=480)
            ppr = p._p.get_or_add_pPr()
            tabs = ppr.find(qn("w:tabs"))
            if tabs is not None:
                ppr.remove(tabs)
            ppr.append(parse_xml(f'<w:tabs {nsdecls("w")}><w:tab w:val="left" w:pos="480"/></w:tabs>'))
            r_num = p.add_run(m_ref.group(1))
            set_run_font(r_num, "宋体", "Times New Roman", 10.5, bold=False, hint="default")
            r_tab = p.add_run("\t")
            set_run_font(r_tab, "宋体", "Times New Roman", 10.5, bold=False, hint="default")
            add_ref_inline(p, m_ref.group(2), ea_font="宋体", ascii_font="Times New Roman", size_pt=10.5)
            after_table = False; after_figure = False; last_was_table = False; last_was_code = False
            i += 1
            continue

        # 8. Normal Body Paragraph (keep_together + keep_next on code/short-colon intros -> zero mid-word split or 3-char widow!)
        nxt_idx = i + 1
        while nxt_idx < n and (not lines[nxt_idx].strip() or lines[nxt_idx].strip() == "---"):
            nxt_idx += 1
        followed_by_code = (nxt_idx < n and lines[nxt_idx].strip().startswith("```"))
        short_colon_intro = (len(s) <= 85 and s.endswith("："))

        p = doc.add_paragraph()
        # Add 6pt breathing space after tables without inserting fake blank paragraphs
        before_pt = 6.0 if after_table else 0.0
        set_para_format(p, align=WD_ALIGN_PARAGRAPH.JUSTIFY, first_line_chars=2,
                        line_val=360, line_rule="auto", before_pt=before_pt, after_pt=0.0,
                        keep_next=(followed_by_code or short_colon_intro),
                        keep_together=(followed_by_code or short_colon_intro),
                        widow_ctrl=False)
        add_rich_inline(p, s, ea_font="宋体", ascii_font="Times New Roman", size_pt=12.0, bold=False, allow_cite_sup=True)
        after_table = False; after_figure = False; last_was_table = False; last_was_code = False
        i += 1

    # Save to temp first, scrub template metadata, then atomic copy to target (NEVER overwrite template!)
    doc.save(str(TMP_DOCX))
    scrub_docx_metadata(TMP_DOCX)
    shutil.copy2(TMP_DOCX, FINAL_DOCX)
    print(f"Built DOCX successfully -> {FINAL_DOCX} ({FINAL_DOCX.stat().st_size:,} bytes, SVG blips embedded: {svg_counter[0] - 1})")


if __name__ == "__main__":
    build_docx()
