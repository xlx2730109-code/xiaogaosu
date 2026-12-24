# -*- coding: utf-8 -*-
"""
1. Open compiled DOCX in Microsoft Word COM -> Update ALL TOC / List of Figures / List of Tables / SEQ / PAGE fields -> Save -> Export PDF
2. Run strict static OOXML audit gates ($=0, U+200B=0, ⚠️=0, **=0, raw backtick outside code=0, svgBlip=11, all SEQ fields intact)
3. Rasterize key pages (and summary contact sheets + targeted hi-res PNGs) via PyMuPDF (fitz) for mandatory read_file visual inspection!
"""
from __future__ import annotations

import re
import time
import zipfile
from pathlib import Path

import pymupdf as fitz

DOCX_PATH = Path(r"E:\HuanCun\Desktop\项目_小高速\科技报告\2026年度科技报告_第1章_高机动多足底盘_20261224.docx")
TMP_DIR = Path(r"E:\HuanCun\AI_tmp\Gemini\tmp_20261224_tech_report")
PDF_PATH = TMP_DIR / "tech_report_preview.pdf"
PAGES_DIR = TMP_DIR / "pdf_pages"
PAGES_DIR.mkdir(parents=True, exist_ok=True)


def update_word_fields_and_export_pdf():
    word = win32.DispatchEx("Word.Application")
    word.Visible = False
    word.DisplayAlerts = 0
    try:
        doc = word.Documents.Open(str(DOCX_PATH.resolve()), ReadOnly=False)
        time.sleep(0.5)
        # Update all fields in main body & headers/footers
        doc.Fields.Update()
        for toc in doc.TablesOfContents:
            toc.Update()
        for tof in doc.TablesOfFigures:
            tof.Update()
        for sec in doc.Sections:
            for hdr in (sec.Headers(1), sec.Footers(1)):
                hdr.Range.Fields.Update()
        doc.Repaginate()
        # Second pass after repagination so page numbers in TOC / 插图清单 / 附表清单 are 100% locked!
        for toc in doc.TablesOfContents:
            toc.Update()
        for tof in doc.TablesOfFigures:
            tof.Update()
        doc.Repaginate()
        total_pages = doc.ComputeStatistics(2)  # wdStatisticPages = 2
        doc.Save()
        # Export PDF (wdExportFormatPDF = 17)
        doc.ExportAsFixedFormat(
            OutputFileName=str(PDF_PATH.resolve()),
            ExportFormat=17,
            OptimizeFor=0,
            CreateBookmarks=1,
        )
        doc.Close(False)
        print(f"Word COM update & PDF export OK! Total pages = {total_pages} -> {PDF_PATH}")
        return total_pages
    finally:
        word.Quit()


def audit_ooxml():
    with zipfile.ZipFile(DOCX_PATH) as z:
        names = set(z.namelist())
        xml = z.read("word/document.xml").decode("utf-8")
        rels = z.read("word/_rels/document.xml.rels").decode("utf-8")
        ct = z.read("[Content_Types].xml").decode("utf-8")
        core_xml = z.read("docProps/core.xml").decode("utf-8") if "docProps/core.xml" in names else ""
        app_xml = z.read("docProps/app.xml").decode("utf-8") if "docProps/app.xml" in names else ""

    # Strip tags to inspect visible text
    texts = re.findall(r"<w:t[^>]*>(.*?)</w:t>", xml)
    full_t = "".join(texts)

    # Check math texts too
    m_texts = re.findall(r"<m:t[^>]*>(.*?)</m:t>", xml)
    full_m = "".join(m_texts)

    n_dollar = full_t.count("$")
    n_zwsp = full_t.count("\u200b") + full_m.count("\u200b")
    n_warn = full_t.count("⚠️")
    n_stars = full_t.count("**")
    n_omath = len(re.findall(r"<m:oMath\b", xml))
    n_omath_para = len(re.findall(r"<m:oMathPara\b", xml))
    n_empty_me = len(re.findall(r"<m:e\s*/>|<m:e>\s*</m:e>", xml))
    n_svg_blip = len(re.findall(r"asvg:svgBlip", xml))
    n_raw_bs = len(re.findall(r"\\(?:frac|sqrt|sum|int|alpha|beta|theta|varphi|omega|text|mathbf|left|right|begin|setminus)", full_t + full_m))
    n_seq_fig = len(re.findall(r"SEQ 图 \\\* ARABIC", xml))
    n_seq_tbl = len(re.findall(r"SEQ 表 \\\* ARABIC", xml))
    has_svg_ct = 'Extension="svg"' in ct
    meta_leaks = [s for s in ("安徽省自然科学基金", "微软用户") if s in core_xml or s in app_xml]
    stale_parts = sorted(names & {"docProps/custom.xml", "customXml/item1.xml", "customXml/itemProps1.xml"})

    print("=== STATIC OOXML GATE AUDIT ===")
    print(f"  Raw '$' in w:t          : {n_dollar}")
    print(f"  U+200B zero-width chars : {n_zwsp}")
    print(f"  Stray '⚠️' in w:t       : {n_warn}")
    print(f"  Stray '**' in w:t       : {n_stars}")
    print(f"  Raw LaTeX macros leaked : {n_raw_bs}")
    print(f"  Empty <m:e> boxes       : {n_empty_me}")
    print(f"  Native <m:oMath> count  : {n_omath} (display <m:oMathPara>: {n_omath_para})")
    print(f"  Native asvg:svgBlip     : {n_svg_blip} (ContentType svg={has_svg_ct})")
    print(f"  SEQ 图 fields           : {n_seq_fig}")
    print(f"  SEQ 表 fields           : {n_seq_tbl}")
    print(f"  Metadata leaks          : {meta_leaks}")
    print(f"  Stale custom parts      : {stale_parts}")

    # Find exact leaking macros if any
    if n_raw_bs > 0:
        for t in m_texts + texts:
            if "\\" in t and any(k in t for k in ("frac", "sqrt", "sum", "int", "alpha", "theta", "text", "mathbf", "left", "begin", "setminus")):
                print("  LEAKED MACRO:", repr(t[:120]))
    if n_dollar > 0:
        for t in texts:
            if "$" in t:
                print("  LEAKED DOLLAR:", repr(t[:120]))


def render_pdf_pages():
    for old in PAGES_DIR.glob("*.png"):
        old.unlink()
    pdf = fitz.open(str(PDF_PATH))
    total = len(pdf)
    print(f"=== PDF RASTERIZATION: {total} pages ===")

    # Print page map (first non-empty heading/caption on each page)
    for pi in range(total):
        txt = pdf[pi].get_text("text").strip()
        lines = [l.strip() for l in txt.splitlines() if l.strip()]
        head = " | ".join(lines[:3])[:110] if lines else "<BLANK>"
        print(f"  P{pi+1:02d}: {head}")

    # Render ALL pages at 120 DPI for contact sheets AND key representative pages at 180 DPI
    mat_hi = fitz.Matrix(180 / 72, 180 / 72)
    for pi in range(total):
        pix = pdf[pi].get_pixmap(matrix=mat_hi, alpha=False)
        pix.save(str(PAGES_DIR / f"page_{pi+1:03d}.png"))

    # Build 2x2 contact sheets (4 pages per sheet) for fast 100% page-by-page visual sweep!
    from PIL import Image
    sheet_dir = TMP_DIR / "pdf_sheets"
    sheet_dir.mkdir(parents=True, exist_ok=True)
    for old in sheet_dir.glob("*.png"):
        old.unlink()
    imgs = sorted(PAGES_DIR.glob("page_*.png"))
    for si in range(0, len(imgs), 4):
        chunk = imgs[si : si + 4]
        opened = [Image.open(p) for p in chunk]
        w, h = opened[0].size
        tw, th = w // 2, h // 2
        canvas = Image.new("RGB", (tw * 2 + 24, th * 2 + 24), (225, 225, 225))
        positions = [(8, 8), (tw + 16, 8), (8, th + 16), (tw + 16, th + 16)]
        for im, (px, py) in zip(opened, positions):
            canvas.paste(im.resize((tw, th), Image.LANCZOS), (px, py))
            im.close()
        p_start, p_end = si + 1, si + len(chunk)
        canvas.save(str(sheet_dir / f"sheet_{p_start:02d}_{p_end:02d}.png"))
    pdf.close()
    print(f"Saved {len(imgs)} individual PNGs and {(len(imgs)+3)//4} 2x2 contact sheets in {sheet_dir}")


if __name__ == "__main__":
    audit_ooxml()
    render_pdf_pages()
