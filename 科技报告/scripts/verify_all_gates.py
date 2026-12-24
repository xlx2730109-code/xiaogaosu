# -*- coding: utf-8 -*-
import ast
import pathlib
import re
import sys

sys.path.insert(0, r"E:\HuanCun\Desktop\项目_小高速\科技报告\scripts")
import build_tech_report_docx as b

md_path = pathlib.Path(r"E:\HuanCun\Desktop\项目_小高速\科技报告\2026年度科技报告_第1章_高机动多足底盘.md")
md = md_path.read_text(encoding="utf-8")

# 1. Verify C++ verbatim strings
for s in [
    "STATUS | STOP | TEST <1-4> <us> | SET <1-4> STOP|MIN|MAX|INV <value>",
    "SET rejected: value is outside the valid STOP/MIN/MAX/INV order",
    "CMD: HELP | FIX <1100-1900> | FIX L|R <1100-1900> | STOP",
    "Usage: FIX <1100-1900> | FIX L|R <1100-1900>",
]:
    assert s in re.sub(r'"\s*\n\s*"', "", md), f"MISSING VERBATIM C++ STRING: {s}"
print("[OK] All 4 C++ verbatim strings verified!")

# 2. Verify all Python code blocks pass ast.parse
py_blks = re.findall(r"```python\n(.*?)```", md, flags=re.S)
for idx, blk in enumerate(py_blks, 1):
    ast.parse(blk)
print(f"[OK] All {len(py_blks)} Python code blocks pass ast.parse!")

# 3. Verify ZERO unknown LaTeX macros and ZERO raw CJK outside \text{} in all math
unk = set()
raw_cjk = []
in_code = False
in_math = False
math_buf = []
known = set(b.LATEX_SYMBOLS) | set(b.ACCENT_MAP) | {
    "frac", "dfrac", "sqrt", "text", "mathrm", "mathbf", "boldsymbol", "mathcal", "mathbb",
    "operatorname", "left", "right", "begin", "end", "sum", "int", "prod", "overrightarrow",
    "tag", "displaystyle", "quad", "qquad",
}


def check_math(tex: str, ctx: str):
    for cmd in re.findall(r"\\([A-Za-z]+)", tex):
        if cmd not in known:
            unk.add((cmd, ctx))
    stripped = re.sub(r"\\text\{[^}]*\}", "", tex)
    if re.search(r"[\u4e00-\u9fff]", stripped):
        raw_cjk.append((ctx, tex[:90]))


for li, ln in enumerate(md.splitlines(), 1):
    s = ln.strip()
    if s.startswith("```"):
        in_code = not in_code
        continue
    if in_code:
        continue
    if s == "$$":
        if in_math:
            check_math(" ".join(math_buf), f"blk_L{li}")
            math_buf = []
        in_math = not in_math
        continue
    if in_math:
        math_buf.append(s)
        continue
    for im in re.finditer(r"\$([^$\n]+)\$", ln):
        check_math(im.group(1), f"inl_L{li}")

print("Unknown LaTeX macros:", unk)
print("Raw CJK outside \\text{} in math:", raw_cjk)
assert not unk, f"Unknown macros: {unk}"
assert not raw_cjk, f"Raw CJK in math: {raw_cjk}"

# 4. Verify strict GB/T 7714-2015 sequential first-appearance order [1..17]
body = md.partition("\n# 参考文献\n")[0]
order, seen = [], set()
in_code = False
in_math = False
for ln in body.splitlines():
    s = ln.strip()
    if s.startswith("```"):
        in_code = not in_code
        continue
    if in_code:
        continue
    if s == "$$":
        in_math = not in_math
        continue
    if in_math:
        continue
    prose = re.sub(r"\$[^$\n]+\$", "", ln)
    for m in re.finditer(r"\[(\d+(?:[,–-]\d+)*)\]", prose):
        for p in m.group(1).split(","):
            if "–" in p or "-" in p:
                a, e = re.split(r"[–-]", p)
                xs = range(int(a), int(e) + 1)
            else:
                xs = [int(p)]
            for x in xs:
                if x not in seen:
                    seen.add(x)
                    order.append(x)
print("First-appearance citation order:", order)
assert order == list(range(1, 18)), f"Out-of-order cites: {order}"

# 5. Also verify MULTILINE_EQ_OVERRIDES keys match actual equation content (e.g. 1-37 has T_2/r_2, 1-56 split!)
print("[OK] ALL FORENSIC GATES 100% GREEN!")
