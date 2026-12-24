# -*- coding: utf-8 -*-
"""Static OOXML gate audit + PyMuPDF page-by-page rasterization for visual inspection."""
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
import pymupdf

DOCX_PATH = Path(r"e:\HuanCun\Desktop\项目_小高速\大纲\面向高机动无人系统XXX技术研究_技术测试大纲_20261224.docx")
PDF_PATH = Path(r"E:\HuanCun\AI_tmp\Gemini\tmp_20261224_outline_docx\outline_preview.pdf")
PAGES_DIR = Path(r"E:\HuanCun\AI_tmp\Gemini\tmp_20261224_outline_docx\pdf_pages")
PAGES_DIR.mkdir(parents=True, exist_ok=True)
for old in PAGES_DIR.glob("*.png"):
    old.unlink()

# 1. Static OOXML Gate Audit
with zipfile.ZipFile(DOCX_PATH) as z:
    xml_bytes = z.read("word/document.xml")
root = ET.fromstring(xml_bytes)
all_text = "".join(root.itertext())
omath_cnt = len(root.findall(".//{http://schemas.openxmlformats.org/officeDocument/2006/math}oMath"))
omath_para_cnt = len(root.findall(".//{http://schemas.openxmlformats.org/officeDocument/2006/math}oMathPara"))
nary_cnt = len(root.findall(".//{http://schemas.openxmlformats.org/officeDocument/2006/math}nary"))
tbl_cnt = len(root.findall(".//{http://schemas.openxmlformats.org/wordprocessingml/2006/main}tbl"))
hl_cnt = len(root.findall(".//{http://schemas.openxmlformats.org/wordprocessingml/2006/main}highlight"))

print("=== STATIC OOXML AUDIT ===")
print(f"  Raw '$' count      : {all_text.count('$')}  (MUST BE 0)")
print(f"  U+200B count       : {all_text.count(chr(0x200B))}  (MUST BE 0)")
print(f"  Raw '⚠️' count     : {all_text.count('⚠️')}  (MUST BE 0)")
print(f"  Backtick '`' count : {all_text.count('`')}  (MUST BE 0)")
print(f"  Markdown '**' count: {all_text.count('**')}  (MUST BE 0)")
print(f"  oMath count        : {omath_cnt}")
print(f"  oMathPara count    : {omath_para_cnt}")
print(f"  nary (∑) count     : {nary_cnt}")
print(f"  Tables count       : {tbl_cnt} (1 cover + 7 main + 2 signoff + 7 forms = 17)")
print(f"  Yellow highlights  : {hl_cnt}")

# 2. Render all PDF pages
doc = pymupdf.open(PDF_PATH)
print(f"=== PDF RENDER ({len(doc)} pages) ===")
for idx, page in enumerate(doc, 1):
    pix = page.get_pixmap(dpi=150, alpha=False)
    out = PAGES_DIR / f"page_{idx:02d}.png"
    pix.save(str(out))
print(f"Rendered {len(doc)} PNG pages -> {PAGES_DIR}")
doc.close()
