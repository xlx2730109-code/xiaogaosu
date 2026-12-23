import re
from pathlib import Path

md_path = Path(r"E:\HuanCun\Desktop\项目_小高速\科技报告\2026年度科技报告_第1章_高机动多足底盘.md")
img_dir = md_path.parent / "images"
svg_dir = md_path.parent / "images_svg"
text = md_path.read_text(encoding="utf-8")
lines = text.splitlines()

print(f"Total bytes: {len(text.encode('utf-8')):,}, Total chars: {len(text):,}, Total lines: {len(lines):,}")
cjk_chars = len(re.findall(r'[\u4e00-\u9fff]', text))
print(f"CJK characters: {cjk_chars:,}")

in_code = False
in_math_blk = False
prose_issues = []

banned = [
    "削平", "架空调试", "架空联调", "飞车", "跑飞", "飙升", "双双",
    "彻底", "四轮组", "轮距", "底盘自重", "粘滑", "无锁", "四叶", "(LY12)", "大倾角纵坡",
    "外场联调", "高风险起重", "起重装备", "6803", "待计科补充", "⚠️"
]

fig_imgs = []
fig_caps = []
tbl_caps = []
eq_tags = []
cites = set()
code_blocks = 0

ref_start = next((i for i, ln in enumerate(lines, 1) if ln.strip() == "# 参考文献"), len(lines) + 1)

for idx, line in enumerate(lines, 1):
    s = line.strip()
    if s.startswith("```"):
        if not in_code:
            code_blocks += 1
        in_code = not in_code
        continue
    if in_code:
        continue
    if s == "$$":
        in_math_blk = not in_math_blk
        continue
    if in_math_blk:
        m = re.search(r"\\tag\{([^}]+)\}", s)
        if m:
            eq_tags.append((idx, m.group(1)))
        continue

    # Extract images
    for im in re.finditer(r"!\[([^\]]*)\]\(([^)]+)\)", line):
        fig_imgs.append((idx, im.group(1), im.group(2)))

    # Captions
    m_fig = re.match(r"^图(\d+)\s+(.+)$", s)
    if m_fig:
        fig_caps.append((idx, int(m_fig.group(1)), m_fig.group(2)))
    m_tbl = re.match(r"^表(\d+)\s+(.+)$", s)
    if m_tbl:
        tbl_caps.append((idx, int(m_tbl.group(1)), m_tbl.group(2)))

    in_refs = idx >= ref_start

    # Strip inline math $...$ before checking prose tokens
    prose_no_math = re.sub(r"\$[^$]+\$", " MATH ", line)

    # Check citations [1], [1–3], [4,5], etc.
    if not in_refs:
        for cm in re.finditer(r"\[(\d+(?:[,–-]\d+)*)\]", prose_no_math):
            tok = cm.group(1)
            for part in tok.split(","):
                if "–" in part or "-" in part:
                    a, b = re.split(r"[–-]", part)
                    for k in range(int(a), int(b) + 1):
                        cites.add(k)
                else:
                    cites.add(int(part))

    # 1. Backticks outside code blocks
    if "`" in prose_no_math:
        prose_issues.append((idx, "BACKTICK", line))

    # 2. Raw + outside math/code/tables/images (allow C++)
    if not s.startswith("|") and not s.startswith("![") and "+" in prose_no_math.replace("C++", "CPP"):
        prose_issues.append((idx, "PLUS", line))

    # 3. Non-SI slash / outside math/code/image/refs
    if not s.startswith("![") and not in_refs:
        tmp = prose_no_math
        for ok_pat in [
            r"km/h", r"m/s", r"N/m", r"°/s", r"μs/s", r"μs/LSB", r"μs/tick", r"μs/步",
            r"mm/rad", r"mm/mm", r"m/r", r"GB/T", r"N·s/m", r"N·m/A", r"N·m/对",
            r"r/min", r"Wh/kg", r"W/路", r"高度/腿长",
            r"esp32_control\w*/src/main\.cpp", r"step_sweep/\w+\.py", r"adams_export/\w+\.py",
            r"JPRIM/2", r"JOINT/\d+", r"MOTION/\d+", r"PART/\d+", r"MARKER/\d+", r"adams_export/m_out\.adm", r"SSIM/PSNR", r"mm/s"
        ]:
            tmp = re.sub(ok_pat, "", tmp)
        if "/" in tmp:
            prose_issues.append((idx, "SLASH", line))

    # 4. Raw > or -> or → outside math/code/tables
    if not s.startswith("|") and (">" in prose_no_math or "→" in prose_no_math):
        prose_issues.append((idx, "ARROW/GT", line))

    # 5. Banned words
    for bw in banned:
        if bw in line:
            prose_issues.append((idx, f"BANNED({bw})", line))

    # 6. Pangu space check (exclude captions, headings, tables, images, refs)
    if not s.startswith("#") and not s.startswith("|") and not s.startswith("![") and not m_fig and not m_tbl and not in_refs:
        cleaned = re.sub(r" ?MATH ?", "", prose_no_math)
        # Allow legitimate spaces before/after multi-word proper names like "MSC Adams", "GB/T 44251-2024", "Unitree B2", "ISO 281", "JJF 1059.1-2012", "PLANETX GEARBOX", "Arduino-ESP32 2.0.17"
        cleaned = re.sub(r"(?:GB/T|JJF|ISO|IEC|MSC|Unitree|PLANETX|Arduino-ESP32|PlatformIO|C3D10|IRAM_ATTR|MODE|RAM|Flash|MARKER|JOINT|PART|MOTION|CONTACT|JPRIM)\s+[A-Za-z0-9._-]+", "STD", cleaned)
        if re.search(r"[\u4e00-\u9fff] [A-Za-z0-9]|[A-Za-z0-9] [\u4e00-\u9fff]", cleaned):
            prose_issues.append((idx, "PANGU_SPACE", line))

print(f"\n=== CODE BLOCKS: {code_blocks} ===")
print(f"=== FIGURES: {len(fig_caps)} captions, {len(fig_imgs)} image tags ===")
print("Fig caption nums:", [c[1] for c in fig_caps])
expected_figs = list(range(1, len(fig_caps) + 1))
assert [c[1] for c in fig_caps] == expected_figs, f"Figure caption numbering gap! Got {[c[1] for c in fig_caps]}"

used_imgs = set()
for idx, alt, path in fig_imgs:
    p = md_path.parent / path
    used_imgs.add(p.name)
    if not p.exists():
        print(f"  MISSING IMG line {idx}: {path}")
disk_imgs = {p.name for p in img_dir.glob("*.png")}
print(f"Used PNGs: {len(used_imgs)} / Disk PNGs: {len(disk_imgs)}")
if disk_imgs - used_imgs:
    print("  UNUSED DISK PNGs:", sorted(disk_imgs - used_imgs))

print(f"\n=== TABLES: {len(tbl_caps)} captions ===")
print("Table caption nums:", [c[1] for c in tbl_caps])
assert [c[1] for c in tbl_caps] == list(range(1, len(tbl_caps) + 1)), f"Table caption numbering gap! Got {[c[1] for c in tbl_caps]}"

print(f"\n=== EQUATIONS: {len(eq_tags)} numbered equations ===")
print("Eq tags:", [e[1] for e in eq_tags])
assert [e[1] for e in eq_tags] == [f"1-{i}" for i in range(1, len(eq_tags) + 1)], f"Eq numbering gap! Got {[e[1] for e in eq_tags]}"

# Count actual reference entries
ref_nums = []
for ln in lines[ref_start:]:
    m = re.match(r"^\[(\d+)\]\s+", ln.strip())
    if m:
        ref_nums.append(int(m.group(1)))
print(f"\n=== REFERENCES: {len(ref_nums)} entries ({ref_nums[0]}..{ref_nums[-1]}), CITED: {sorted(cites)} ===")
missing_cites = set(ref_nums) - cites
extra_cites = cites - set(ref_nums)
if missing_cites:
    print("  UNCITED REFS:", sorted(missing_cites))
if extra_cites:
    print("  UNDEFINED CITES:", sorted(extra_cites))

print(f"\n=== PROSE ISSUES ({len(prose_issues)}) ===")
for idx, kind, line in prose_issues:
    print(f"  L{idx} [{kind}]: {line[:130]}")
