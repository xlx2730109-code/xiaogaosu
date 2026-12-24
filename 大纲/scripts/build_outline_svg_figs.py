# -*- coding: utf-8 -*-
"""
Publication-grade Engineering Test Diagrams for 《面向高机动无人系统XXX技术研究》技术测试大纲 (20261224)
All 7 Chapter-5 test figures:
  - fig2a_weight_test        (图5-1 最大多足底盘质量测试原理框图)
  - fig2b_load_test          (图5-2 最大载重测试原理框图)
  - fig3_speed_test_field    (图5-3 最大速度测试场地与测速区布置示意图, L=10m)
  - fig4_step_obstacle_test  (图5-4 最大垂直越障高度/腿长测试示意图, 标称260mm/130mm)
  - fig5_slope_climb_test    (图5-5 最大爬坡角度测试示意图, 坡底起点/坡面区域/坡顶平台三区对称)
  - fig6_turning_radius_test (图5-6 最小转弯半径测试圆形区域示意图, 15°真径向500mm标注)
  - fig7_endurance_test      (图5-7 最大续航时间与最大续航里程测试环形路线示意图)

Strict pure B&W monochrome (0 color pixels enforced by hard assertion), 600 DPI via Inkscape CLI,
1 px white perimeter zero-clipping assertion, transparent-background monochrome SolidWorks orthographic CAD,
SimSun + Times New Roman, zero Pangu spaces, zero self-sabotaging/over-detailed wording.
"""
from __future__ import annotations

import base64
import math
import shutil
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image

PROJECT = Path(r"E:\HuanCun\Desktop\项目_小高速")
CAD_SIDE_SRC = PROJECT / "设计报告" / "images_v2" / "fig2_v2_cad_side_pitch.png"
CAD_TOP_SRC = PROJECT / "设计报告" / "images_v2" / "fig2_v2_cad_top.png"
OUT_IMG_DIR = PROJECT / "大纲" / "images"
OUT_SVG_DIR = PROJECT / "大纲" / "svg_src"
TMP_ROOT = Path(r"E:\HuanCun\AI_tmp\Gemini\tmp_20261224_outline_docx")
TMP_ASSET_DIR = TMP_ROOT / "cad_assets"
BACKUP_FIG2_DIR = TMP_ROOT / "backup_1223_fig2"
INKSCAPE = Path(r"D:\Inkscape_install\bin\inkscape.com")

OUT_SVG_DIR.mkdir(parents=True, exist_ok=True)
TMP_ASSET_DIR.mkdir(parents=True, exist_ok=True)

C_BLK = "#000000"
C_DARK = "#1A1A1A"
C_MID = "#444444"
C_BLUE = "#000000"      # pure B&W engineering drawing (zero color accents)
C_RED = "#000000"       # pure B&W engineering drawing (zero color accents)
C_STONE = "#F2F2F2"     # neutral grayscale step / slope body fill
C_ROAD = "#F7F7F7"      # neutral grayscale track / annulus tint
C_HATCH = "#555555"     # 45-deg engineering hatch stroke

FONT_CN = "SimSun, 'Songti SC', serif"
FONT_EN = "'Times New Roman', Times, serif"


def prep_transparent_cad(src: Path, dst: Path, rotate_ccw: int = 0) -> tuple[str, int, int]:
    im = Image.open(src).convert("RGBA")
    arr = np.array(im, dtype=np.float32)
    min_c = arr[:, :, :3].min(axis=2)
    alpha = np.clip((253.0 - min_c) / (253.0 - 238.0), 0.0, 1.0) * 255.0
    mask = alpha > 0
    a_norm = np.where(mask, alpha / 255.0, 1.0)
    for c in range(3):
        arr[:, :, c] = np.where(
            mask,
            np.clip((arr[:, :, c] - 255.0 * (1.0 - a_norm)) / np.maximum(a_norm, 0.15), 0, 255),
            0,
        )
    # Convert CAD body to crisp neutral monochrome grayscale (zero colored pixels)
    lum = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    for c in range(3):
        arr[:, :, c] = np.where(mask, lum, 0)
    arr[:, :, 3] = alpha
    ys, xs = np.where(alpha > 12)
    cropped = Image.fromarray(
        arr[int(ys.min()):int(ys.max()) + 1, int(xs.min()):int(xs.max()) + 1].astype(np.uint8),
        "RGBA",
    )
    if rotate_ccw:
        cropped = cropped.rotate(rotate_ccw, expand=True)
    cropped.save(dst)
    b64 = base64.b64encode(dst.read_bytes()).decode("ascii")
    return f"data:image/png;base64,{b64}", cropped.size[0], cropped.size[1]


def svg_defs() -> str:
    return f"""
  <defs>
    <pattern id="hatch45" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
      <line x1="0" y1="0" x2="0" y2="7" stroke="{C_HATCH}" stroke-width="0.65"/>
    </pattern>
    <pattern id="hatchGround" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
      <line x1="0" y1="0" x2="0" y2="6" stroke="#333333" stroke-width="0.7"/>
    </pattern>
    <marker id="arrBlk" viewBox="0 0 10 7" refX="9.2" refY="3.5" markerWidth="6.5" markerHeight="4.8" orient="auto-start-reverse">
      <path d="M 0.5 0.6 L 9.5 3.5 L 0.5 6.4 L 2.4 3.5 Z" fill="{C_BLK}"/>
    </marker>
    <marker id="arrBlue" viewBox="0 0 10 7" refX="9.2" refY="3.5" markerWidth="7.0" markerHeight="5.2" orient="auto-start-reverse">
      <path d="M 0.5 0.6 L 9.5 3.5 L 0.5 6.4 L 2.4 3.5 Z" fill="{C_BLUE}"/>
    </marker>
    <marker id="arrRed" viewBox="0 0 10 7" refX="9.2" refY="3.5" markerWidth="6.5" markerHeight="4.8" orient="auto-start-reverse">
      <path d="M 0.5 0.6 L 9.5 3.5 L 0.5 6.4 L 2.4 3.5 Z" fill="{C_RED}"/>
    </marker>
    <marker id="arrThinBlk" viewBox="0 0 10 6" refX="9.2" refY="3" markerWidth="5.8" markerHeight="4.0" orient="auto-start-reverse">
      <path d="M 0.4 0.5 L 9.6 3.0 L 0.4 5.5 L 2.2 3.0 Z" fill="{C_BLK}"/>
    </marker>
  </defs>
  <style>
    .cn   {{ font-family: {FONT_CN}; fill: {C_BLK}; }}
    .cnB  {{ font-family: {FONT_CN}; fill: {C_BLK}; font-weight: bold; }}
    .en   {{ font-family: {FONT_EN}; fill: {C_BLK}; }}
    .var  {{ font-family: {FONT_EN}; fill: {C_BLK}; font-style: italic; }}
    .redC {{ font-family: {FONT_CN}; fill: {C_RED}; }}
    .redE {{ font-family: {FONT_EN}; fill: {C_RED}; }}
    .redV {{ font-family: {FONT_EN}; fill: {C_RED}; font-style: italic; }}
    .bluC {{ font-family: {FONT_CN}; fill: {C_BLUE}; }}
    .bluE {{ font-family: {FONT_EN}; fill: {C_BLUE}; }}
    .subC {{ font-family: {FONT_CN}; font-style: normal; font-size: 72%; }}
    .subE {{ font-family: {FONT_EN}; font-style: normal; font-size: 72%; }}
    .subI {{ font-family: {FONT_EN}; font-style: italic; font-size: 72%; }}
  </style>
"""


def wrap_svg(w: int, h: int, body: str) -> str:
    w_mm = 146.6
    h_mm = w_mm * h / w
    return (
        f'<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
        f'width="{w_mm:.2f}mm" height="{h_mm:.2f}mm" viewBox="0 0 {w} {h}">\n'
        f'{svg_defs()}\n'
        f'  <rect x="0" y="0" width="{w}" height="{h}" fill="#FFFFFF"/>\n'
        f'{body}\n'
        f'</svg>\n'
    )


def render_svg_to_png(svg_path: Path, png_path: Path, dpi: int = 600):
    cmd = [
        str(INKSCAPE),
        str(svg_path),
        "--export-type=png",
        f"--export-filename={png_path}",
        f"--export-dpi={dpi}",
        "--export-background=#FFFFFF",
        "--export-background-opacity=1.0",
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if res.returncode != 0 or not png_path.exists():
        raise RuntimeError(f"Inkscape failed for {svg_path.name}: {res.stderr}")
    im = Image.open(png_path).convert("RGB")
    arr = np.array(im, dtype=np.int16)
    max_chroma = int((arr.max(axis=2) - arr.min(axis=2)).max())
    if max_chroma != 0:
        raise AssertionError(f"Non-monochrome pixel detected in {png_path.name}: max_chroma={max_chroma}")
    border_min = min(
        int(arr[0, :, :].min()),
        int(arr[-1, :, :].min()),
        int(arr[:, 0, :].min()),
        int(arr[:, -1, :].min()),
    )
    if border_min < 255:
        raise AssertionError(f"Edge clipping detected in {png_path.name}: border_min={border_min}")
    print(f"RENDERED OK [0-color, 0-clip]: {png_path.name} -> {im.size} ({png_path.stat().st_size:,} B)")


# ==============================================================================
# 图5-1 (fig2a_weight_test): 最大多足底盘质量测试原理框图 (独立单行4框)
# ==============================================================================
def build_fig2a_weight() -> str:
    W, H = 554, 138
    bw, bh = 112.0, 74.0
    xs = [11.0, 151.0, 291.0, 431.0]
    y0 = 14.0
    hdr_h = 22.0

    def box(x: float, title_svg: str, l1_svg: str, l2_svg: str, l1_fs: float = 8.6) -> str:
        cx = x + bw / 2.0
        return f"""
  <rect x="{x}" y="{y0}" width="{bw}" height="{bh}" fill="#FFFFFF" stroke="{C_BLK}" stroke-width="1.25"/>
  <line x1="{x}" y1="{y0 + hdr_h}" x2="{x + bw}" y2="{y0 + hdr_h}" stroke="{C_BLK}" stroke-width="0.85"/>
  <text x="{cx:.1f}" y="{y0 + 15.0:.1f}" text-anchor="middle" font-size="9.6">{title_svg}</text>
  <text x="{cx:.1f}" y="{y0 + 42.5:.1f}" text-anchor="middle" font-size="{l1_fs:.1f}">{l1_svg}</text>
  <text x="{cx:.1f}" y="{y0 + 60.5:.1f}" text-anchor="middle" font-size="8.6">{l2_svg}</text>"""

    body = (
        box(
            xs[0],
            '<tspan class="cnB">测前状态核查</tspan>',
            '<tspan class="cn">确认完整工作状态</tspan>',
            '<tspan class="cn">动力电池满电无载荷</tspan>',
        )
        + box(
            xs[1],
            '<tspan class="cnB">电子秤起吊称重</tspan>',
            '<tspan class="cn">挂装索具去皮调零</tspan>',
            '<tspan class="cn">静稳读取质量</tspan><tspan class="var">m</tspan><tspan class="subI" dy="2.0">i</tspan>',
        )
        + box(
            xs[2],
            '<tspan class="en" font-weight="bold">3</tspan><tspan class="cnB">次汇总求均值</tspan>',
            '<tspan class="cn">汇总</tspan><tspan class="en">3</tspan><tspan class="cn">次称量读数</tspan>',
            '<tspan class="cn">计算算术平均值</tspan><tspan class="var">m</tspan>',
        )
        + box(
            xs[3],
            '<tspan class="cnB">底盘质量判定</tspan>',
            '<tspan class="var">m</tspan><tspan class="en">≤40kg</tspan>',
            '<tspan class="cn">满足指标要求即合格</tspan>',
            l1_fs=9.0,
        )
        + f"""
  <!-- Forward arrows -->
  <line x1="{xs[0] + bw:.1f}" y1="51.0" x2="{xs[1] - 2.0:.1f}" y2="51.0" stroke="{C_BLK}" stroke-width="1.2" marker-end="url(#arrBlk)"/>
  <line x1="{xs[1] + bw:.1f}" y1="51.0" x2="{xs[2] - 2.0:.1f}" y2="51.0" stroke="{C_BLK}" stroke-width="1.2" marker-end="url(#arrBlk)"/>
  <text x="277.0" y="45.5" text-anchor="middle" font-size="8.2">
    <tspan class="cn">满</tspan><tspan class="en">3</tspan><tspan class="cn">次</tspan>
  </text>
  <line x1="{xs[2] + bw:.1f}" y1="51.0" x2="{xs[3] - 2.0:.1f}" y2="51.0" stroke="{C_BLK}" stroke-width="1.2" marker-end="url(#arrBlk)"/>

  <!-- Dashed 3-round weighing loop under Box 2 -->
  <path d="M 240.0 88.0 L 240.0 110.0 L 174.0 110.0 L 174.0 90.0"
        fill="none" stroke="{C_BLK}" stroke-width="1.05" stroke-dasharray="4.5,3" marker-end="url(#arrBlk)"/>
  <text x="207.0" y="125.0" text-anchor="middle" font-size="8.5">
    <tspan class="cn">未满</tspan><tspan class="en">3</tspan><tspan class="cn">次：下放复位后重复称重</tspan>
  </text>
"""
    )
    return wrap_svg(W, H, body)


# ==============================================================================
# 图5-2 (fig2b_load_test): 最大载重测试原理框图 (独立6框，零形变/损坏/标定)
# ==============================================================================
def build_fig2b_load() -> str:
    W, H = 554, 214
    bw, bh = 158.0, 68.0
    xs = [12.0, 198.0, 384.0]
    y1, y2 = 12.0, 134.0
    hdr_h = 22.0

    def box(x: float, y: float, title_svg: str, l1_svg: str, l2_svg: str) -> str:
        cx = x + bw / 2.0
        return f"""
  <rect x="{x}" y="{y}" width="{bw}" height="{bh}" fill="#FFFFFF" stroke="{C_BLK}" stroke-width="1.25"/>
  <line x1="{x}" y1="{y + hdr_h}" x2="{x + bw}" y2="{y + hdr_h}" stroke="{C_BLK}" stroke-width="0.85"/>
  <text x="{cx:.1f}" y="{y + 15.2:.1f}" text-anchor="middle" font-size="10.2">{title_svg}</text>
  <text x="{cx:.1f}" y="{y + 39.5:.1f}" text-anchor="middle" font-size="9.0">{l1_svg}</text>
  <text x="{cx:.1f}" y="{y + 56.5:.1f}" text-anchor="middle" font-size="9.0">{l2_svg}</text>"""

    body = (
        # Top row: 1 -> 2 -> 3
        box(
            xs[0], y1,
            '<tspan class="cnB">测前核查与区段标记</tspan>',
            '<tspan class="cn">确认完整工作状态与满电</tspan>',
            '<tspan class="cn">测量标记</tspan><tspan class="en">≥10m</tspan><tspan class="cn">直线区段</tspan>',
        )
        + box(
            xs[1], y1,
            '<tspan class="cnB">配重载荷称重（</tspan><tspan class="en" font-weight="bold">3</tspan><tspan class="cnB">次）</tspan>',
            '<tspan class="cn">电子秤测配重载荷</tspan><tspan class="var">M</tspan><tspan class="subI" dy="2.0">i</tspan><tspan class="en" dx="1.5" dy="-2.0">≥50kg</tspan>',
            '<tspan class="cn">重复</tspan><tspan class="en">3</tspan><tspan class="cn">次求算术均值</tspan><tspan class="var">M</tspan><tspan class="subE" dy="2.0">load</tspan>',
        )
        + box(
            xs[2], y1,
            '<tspan class="cnB">均布加载与可靠固定</tspan>',
            '<tspan class="cn">配重载荷均布于顶面承载区</tspan>',
            '<tspan class="cn">使用固定装置可靠紧固</tspan>',
        )
        # Bottom row: 6 <- 5 <- 4
        + box(
            xs[0], y2,
            '<tspan class="cnB">最大载重合格判定</tspan>',
            '<tspan class="var">M</tspan><tspan class="subI" dy="2.0">i</tspan><tspan class="cn" dy="-2.0">、</tspan><tspan class="var">M</tspan><tspan class="subE" dy="2.0">load</tspan><tspan class="en" dx="1.5" dy="-2.0">≥50kg</tspan><tspan class="cn">且</tspan><tspan class="en">3</tspan><tspan class="cn">次前行</tspan>',
            '<tspan class="cn">均无倾覆即合格</tspan>',
        )
        + box(
            xs[1], y2,
            '<tspan class="cnB">复位与</tspan><tspan class="en" font-weight="bold">3</tspan><tspan class="cnB">次汇总</tspan>',
            '<tspan class="cn">每次结束后复位至起点</tspan>',
            '<tspan class="cn">汇总</tspan><tspan class="en">3</tspan><tspan class="cn">次载重前行记录</tspan>',
        )
        + box(
            xs[2], y2,
            '<tspan class="cnB">标记区段载重前行</tspan>',
            '<tspan class="cn">遥控沿标记区段直线前行</tspan><tspan class="en">≥10m</tspan>',
            '<tspan class="cn">观察是否发生倾覆</tspan>',
        )
        + f"""
  <!-- Forward flow arrows (3->4 shifted to x=494 so 5->4 loop has zero crossing!) -->
  <line x1="{xs[0] + bw}" y1="{y1 + bh/2:.1f}" x2="{xs[1] - 2}" y2="{y1 + bh/2:.1f}" stroke="{C_BLK}" stroke-width="1.2" marker-end="url(#arrBlk)"/>
  <line x1="{xs[1] + bw}" y1="{y1 + bh/2:.1f}" x2="{xs[2] - 2}" y2="{y1 + bh/2:.1f}" stroke="{C_BLK}" stroke-width="1.2" marker-end="url(#arrBlk)"/>
  <line x1="494.0" y1="{y1 + bh}" x2="494.0" y2="{y2 - 2}" stroke="{C_BLK}" stroke-width="1.2" marker-end="url(#arrBlk)"/>
  <line x1="{xs[2]}" y1="{y2 + bh/2:.1f}" x2="{xs[1] + bw + 2}" y2="{y2 + bh/2:.1f}" stroke="{C_BLK}" stroke-width="1.2" marker-end="url(#arrBlk)"/>
  <line x1="{xs[1]}" y1="{y2 + bh/2:.1f}" x2="{xs[0] + bw + 2}" y2="{y2 + bh/2:.1f}" stroke="{C_BLK}" stroke-width="1.2" marker-end="url(#arrBlk)"/>
  <text x="{(xs[1] + xs[0] + bw)/2:.1f}" y="{y2 + bh/2 - 6:.1f}" text-anchor="middle" font-size="8.6">
    <tspan class="cn">满</tspan><tspan class="en">3</tspan><tspan class="cn">次</tspan>
  </text>

  <!-- Dashed 3-run loop arrow (Box 5 -> Box 4 top-left; zero crossing with 3->4 at x=494!) -->
  <path d="M 277.0 {y2} L 277.0 107.0 L 424.0 107.0 L 424.0 {y2 - 2:.1f}"
        fill="none" stroke="{C_BLK}" stroke-width="1.05" stroke-dasharray="4.5,3" marker-end="url(#arrBlk)"/>
  <text x="350.5" y="101.0" text-anchor="middle" font-size="8.6">
    <tspan class="cn">未满</tspan><tspan class="en">3</tspan><tspan class="cn">次：复位后重复载重前行</tspan>
  </text>
"""
    )
    return wrap_svg(W, H, body)


# ==============================================================================
# 图5-3 (fig3_speed_test_field): 最大速度测试场地与测速区布置示意图 (L=10m)
# ==============================================================================
def build_fig3_speed(side_uri: str, side_aspect: float) -> str:
    W, H = 554, 180
    y_road = 122.0
    x0, x_s, x_e, x1 = 16.0, 178.0, 412.0, 538.0
    cad_w = 144.0
    cad_h = cad_w / side_aspect
    cad_x = 24.0
    cad_y = y_road - cad_h + 1.0

    body = f"""
  <!-- Ground hatch & road surface -->
  <rect x="{x0}" y="{y_road}" width="{x1 - x0}" height="10" fill="url(#hatchGround)"/>
  <line x1="{x0}" y1="{y_road}" x2="{x1}" y2="{y_road}" stroke="{C_BLK}" stroke-width="1.5"/>

  <!-- Zone header labels -->
  <text x="{(x0 + x_s)/2:.1f}" y="22" text-anchor="middle" font-size="11.2" class="cnB">加速区</text>
  <text x="{(x_s + x_e)/2:.1f}" y="22" text-anchor="middle" font-size="11.2" class="cnB">测速区</text>
  <text x="{(x_e + x1)/2:.1f}" y="22" text-anchor="middle" font-size="11.2" class="cnB">安全减速区</text>

  <!-- Start / End vertical timing reference lines -->
  <line x1="{x_s}" y1="52" x2="{x_s}" y2="{y_road}" stroke="{C_BLK}" stroke-width="1.15" stroke-dasharray="5,3"/>
  <line x1="{x_e}" y1="52" x2="{x_e}" y2="{y_road}" stroke="{C_BLK}" stroke-width="1.15" stroke-dasharray="5,3"/>

  <!-- GB/T top dimension line: L = 10m -->
  <line x1="{x_s}" y1="32" x2="{x_s}" y2="49" stroke="{C_RED}" stroke-width="1.0"/>
  <line x1="{x_e}" y1="32" x2="{x_e}" y2="49" stroke="{C_RED}" stroke-width="1.0"/>
  <line x1="{x_s + 2}" y1="41" x2="{x_e - 2}" y2="41" stroke="{C_RED}" stroke-width="1.15" marker-start="url(#arrRed)" marker-end="url(#arrRed)"/>
  <rect x="235" y="31" width="116" height="16" fill="#FFFFFF"/>
  <text x="297" y="44" text-anchor="middle" font-size="10.8">
    <tspan class="redV">L</tspan><tspan class="redE">=10m</tspan><tspan class="redC" font-size="9.6">（钢卷尺测量）</tspan>
  </text>

  <!-- REAL SolidWorks Side-View CAD in acceleration zone -->
  <image x="{cad_x:.1f}" y="{cad_y:.1f}" width="{cad_w:.1f}" height="{cad_h:.1f}" href="{side_uri}" preserveAspectRatio="xMidYMid meet"/>
  <text x="{cad_x + cad_w/2:.1f}" y="{cad_y - 6:.1f}" text-anchor="middle" font-size="9.5" class="cn">满电空载底盘（水平中位）</text>

  <!-- Traversal velocity arrow across measurement zone -->
  <line x1="186" y1="92" x2="404" y2="92" stroke="{C_BLUE}" stroke-width="1.45" marker-end="url(#arrBlue)"/>
  <text x="295" y="84" text-anchor="middle" font-size="10.2" class="bluC">最大速度指令直线通过</text>
  <line x1="422" y1="92" x2="520" y2="92" stroke="{C_MID}" stroke-width="1.1" stroke-dasharray="4,2.5" marker-end="url(#arrThinBlk)"/>
  <text x="475" y="84" text-anchor="middle" font-size="9.5" class="cn">安全减速停机</text>

  <!-- Start / End timing callout arrows below road -->
  <line x1="{x_s}" y1="154" x2="{x_s}" y2="136" stroke="{C_BLK}" stroke-width="1.1" marker-end="url(#arrThinBlk)"/>
  <text x="{x_s}" y="169" text-anchor="middle" font-size="10.2">
    <tspan class="cn">起点标线（记</tspan><tspan class="var">t</tspan><tspan class="subE" dy="2.5">start,</tspan><tspan class="subI">i</tspan><tspan class="cn" dy="-2.5">）</tspan>
  </text>

  <line x1="{x_e}" y1="154" x2="{x_e}" y2="136" stroke="{C_BLK}" stroke-width="1.1" marker-end="url(#arrThinBlk)"/>
  <text x="{x_e}" y="169" text-anchor="middle" font-size="10.2">
    <tspan class="cn">终点标线（记</tspan><tspan class="var">t</tspan><tspan class="subE" dy="2.5">end,</tspan><tspan class="subI">i</tspan><tspan class="cn" dy="-2.5">）</tspan>
  </text>
"""
    return wrap_svg(W, H, body)


# ==============================================================================
# 图5-4 (fig4_step_obstacle_test): 最大垂直越障高度/腿长测试示意图
# ==============================================================================
def build_fig4_step(side_uri: str, side_aspect: float) -> str:
    W, H = 554, 214
    y_g = 178.0
    cad_w = 136.0
    cad_h = cad_w / side_aspect
    h_step_px = 16.5

    c1_x = 40.0
    c1_y = y_g - cad_h + 1.0
    y_hip = c1_y + 0.410 * cad_h

    st_x0, st_x1 = 222.0, 378.0
    y_st = y_g - h_step_px

    c2_x = 232.0
    c2_y = y_st - cad_h + 1.0

    body = f"""
  <!-- Ground surface & hatch -->
  <rect x="12" y="{y_g}" width="372" height="10" fill="url(#hatchGround)"/>
  <line x1="12" y1="{y_g}" x2="384" y2="{y_g}" stroke="{C_BLK}" stroke-width="1.5"/>

  <!-- Single-stage vertical step -->
  <rect x="{st_x0}" y="{y_st:.1f}" width="{st_x1 - st_x0}" height="{h_step_px:.1f}" fill="{C_STONE}"/>
  <rect x="{st_x0}" y="{y_st:.1f}" width="{st_x1 - st_x0}" height="{h_step_px:.1f}" fill="url(#hatch45)"/>
  <rect x="{st_x0}" y="{y_st:.1f}" width="{st_x1 - st_x0}" height="{h_step_px:.1f}" fill="none" stroke="{C_BLK}" stroke-width="1.4"/>

  <!-- REAL CAD #1: Standing level before step -->
  <image x="{c1_x:.1f}" y="{c1_y:.1f}" width="{cad_w:.1f}" height="{cad_h:.1f}" href="{side_uri}" preserveAspectRatio="xMidYMid meet"/>
  <text x="{c1_x + cad_w/2:.1f}" y="{c1_y - 7:.1f}" text-anchor="middle" font-size="9.6" class="cn">越障前（空载水平站立）</text>

  <!-- EXACT Hip-joint height dimension H_leg -->
  <line x1="19" y1="{y_hip:.1f}" x2="{c1_x + 25:.1f}" y2="{y_hip:.1f}" stroke="{C_MID}" stroke-width="0.8" stroke-dasharray="3,2"/>
  <circle cx="{c1_x + 22.5:.1f}" cy="{y_hip:.1f}" r="2.1" fill="{C_BLK}"/>
  <line x1="24" y1="{y_hip + 1.5:.1f}" x2="24" y2="{y_g - 1.5:.1f}" stroke="{C_BLK}" stroke-width="1.05" marker-start="url(#arrThinBlk)" marker-end="url(#arrThinBlk)"/>
  <text x="24" y="{y_hip - 6:.1f}" text-anchor="middle" font-size="10.0">
    <tspan class="var">H</tspan><tspan class="subC" dy="2.2">腿</tspan>
  </text>

  <!-- Step height threshold dimension H >= 0.5 H_leg (lifted cleanly clear of CAD #2 label!) -->
  <line x1="205" y1="{y_st:.1f}" x2="{st_x0}" y2="{y_st:.1f}" stroke="{C_RED}" stroke-width="0.85"/>
  <line x1="211" y1="{y_st + 1.5:.1f}" x2="211" y2="{y_g - 1.5:.1f}" stroke="{C_RED}" stroke-width="1.15" marker-start="url(#arrRed)" marker-end="url(#arrRed)"/>
  <path d="M 211 {(y_st+y_g)/2:.1f} L 186 {(y_st+y_g)/2:.1f} L 186 103" fill="none" stroke="{C_RED}" stroke-width="0.8" stroke-dasharray="2.5,2"/>
  <text x="186" y="85" text-anchor="middle" font-size="9.8">
    <tspan class="redV">H</tspan><tspan class="redE">≥0.5</tspan><tspan class="redV">H</tspan><tspan class="subC" fill="{C_RED}" dy="2.2">腿</tspan>
  </text>
  <text x="186" y="98" text-anchor="middle" font-size="8.8">
    <tspan class="redC">（</tspan><tspan class="redE">≥130mm</tspan><tspan class="redC">）</tspan>
  </text>

  <!-- REAL CAD #2: All legs cleanly landed on top of step -->
  <image x="{c2_x:.1f}" y="{c2_y:.1f}" width="{cad_w:.1f}" height="{cad_h:.1f}" href="{side_uri}" preserveAspectRatio="xMidYMid meet"/>
  <text x="{c2_x + cad_w/2:.1f}" y="{c2_y - 7:.1f}" text-anchor="middle" font-size="9.4" class="cn">全部16套腿足到达台阶上表面</text>

  <!-- Smooth curved climb trajectory arrow -->
  <path d="M 108 112 Q 178 36 256 82" fill="none" stroke="{C_BLUE}" stroke-width="1.35" marker-end="url(#arrBlue)"/>
  <text x="180" y="42" text-anchor="middle" font-size="10.0" class="bluC">前后推杆调姿登阶</text>

  <!-- Concise symbol & step captions below ground (explicit 260mm, zero hedging!) -->
  <text x="104" y="203" text-anchor="middle" font-size="9.0">
    <tspan class="var">H</tspan><tspan class="subC" dy="2.0">腿</tspan><tspan class="cn" dy="-2.0">：髋关节中心离地高度（</tspan><tspan class="en">260mm</tspan><tspan class="cn">）</tspan>
  </text>
  <text x="300" y="203" text-anchor="middle" font-size="9.0">
    <tspan class="cn">单级垂直台阶（纵深</tspan><tspan class="en">≥1.5m</tspan><tspan class="cn">）</tspan>
  </text>

  <!-- Subtle vertical section divider -->
  <line x1="392" y1="18" x2="392" y2="204" stroke="#888888" stroke-width="0.85" stroke-dasharray="4,3"/>

  <!-- Right sub-view: 3-point step height measurement (explicit elevation view + arrows touching top/bottom lines!) -->
  <text x="472" y="29" text-anchor="middle" font-size="10.6">
    <tspan class="cnB">台阶</tspan><tspan class="en" font-weight="bold">3</tspan><tspan class="cnB">点位测高示意</tspan>
  </text>
  <text x="472" y="43" text-anchor="middle" font-size="8.6" class="cn">（台阶立面正视图）</text>
  <text x="426" y="60" text-anchor="middle" font-size="9.4">
    <tspan class="cn">左侧</tspan><tspan class="var">H</tspan><tspan class="subC" dy="2.2">左</tspan>
  </text>
  <text x="472" y="60" text-anchor="middle" font-size="9.4">
    <tspan class="cn">中部</tspan><tspan class="var">H</tspan><tspan class="subC" dy="2.2">中</tspan>
  </text>
  <text x="518" y="60" text-anchor="middle" font-size="9.4">
    <tspan class="cn">右侧</tspan><tspan class="var">H</tspan><tspan class="subC" dy="2.2">右</tspan>
  </text>

  <rect x="406" y="67" width="132" height="71" fill="{C_ROAD}" stroke="{C_BLK}" stroke-width="1.35"/>
  <line x1="426" y1="68.0" x2="426" y2="137.0" stroke="{C_BLK}" stroke-width="1.05" stroke-dasharray="4,2.5" marker-start="url(#arrThinBlk)" marker-end="url(#arrThinBlk)"/>
  <line x1="472" y1="68.0" x2="472" y2="137.0" stroke="{C_BLK}" stroke-width="1.05" stroke-dasharray="4,2.5" marker-start="url(#arrThinBlk)" marker-end="url(#arrThinBlk)"/>
  <line x1="518" y1="68.0" x2="518" y2="137.0" stroke="{C_BLK}" stroke-width="1.05" stroke-dasharray="4,2.5" marker-start="url(#arrThinBlk)" marker-end="url(#arrThinBlk)"/>

  <text x="472" y="160" text-anchor="middle" font-size="9.8">
    <tspan class="var">H</tspan><tspan class="en">=min(</tspan><tspan class="var">H</tspan><tspan class="subC" dy="2.2">左</tspan><tspan class="en" dy="-2.2">,</tspan><tspan class="var">H</tspan><tspan class="subC" dy="2.2">中</tspan><tspan class="en" dy="-2.2">,</tspan><tspan class="var">H</tspan><tspan class="subC" dy="2.2">右</tspan><tspan class="en" dy="-2.2">)</tspan>
  </text>
  <text x="472" y="180" text-anchor="middle" font-size="9.8">
    <tspan class="var">η</tspan><tspan class="en">=(</tspan><tspan class="var">H</tspan><tspan class="en">/</tspan><tspan class="var">H</tspan><tspan class="subC" dy="2.2">腿</tspan><tspan class="en" dy="-2.2">)×100%≥50%</tspan>
  </text>
  <text x="472" y="200" text-anchor="middle" font-size="8.8">
    <tspan class="cn">（重复</tspan><tspan class="en">3</tspan><tspan class="cn">次，无倾覆）</tspan>
  </text>
"""
    return wrap_svg(W, H, body)


# ==============================================================================
# 图5-5 (fig5_slope_climb_test): 最大爬坡角度测试示意图 (坡底起点/坡面区域/坡顶平台)
# ==============================================================================
def build_fig5_slope(side_uri: str, side_aspect: float) -> str:
    W, H = 554, 224
    y_g = 194.0
    x_toe = 122.0
    ang_deg = 35.0
    ang_rad = math.radians(ang_deg)
    slope_len = 178.0
    x_crest = x_toe + slope_len * math.cos(ang_rad)
    y_top = y_g - slope_len * math.sin(ang_rad)
    x_end = 384.0

    cad_w = 104.0
    cad_h = cad_w / side_aspect

    c1_x = 12.0
    c1_y = y_g - cad_h + 0.8

    s_mid = 0.50 * slope_len
    mx = x_toe + s_mid * math.cos(ang_rad)
    my = y_g - s_mid * math.sin(ang_rad)

    c3_x = x_crest + 8.0
    c3_y = y_top - cad_h + 0.8

    r_arc = 44.0
    ax1, ay1 = x_toe + r_arc, y_g
    ax2 = x_toe + r_arc * math.cos(ang_rad)
    ay2 = y_g - r_arc * math.sin(ang_rad)

    nx, ny = -math.sin(ang_rad), -math.cos(ang_rad)
    p1x = x_toe + 26.0 * math.cos(ang_rad) + 46.0 * nx
    p1y = y_g - 26.0 * math.sin(ang_rad) + 46.0 * ny
    p2x = x_toe + 136.0 * math.cos(ang_rad) + 46.0 * nx
    p2y = y_g - 136.0 * math.sin(ang_rad) + 46.0 * ny

    gx0, gy0, gw, gh = 428.0, 62.0, 110.0, 100.0
    xs_grid = [gx0 + gw * f for f in (0.19, 0.50, 0.81)]
    ys_grid = [gy0 + gh * f for f in (0.20, 0.50, 0.80)]
    dots_svg = []
    idx = 1
    for yy in ys_grid:
        for xx in xs_grid:
            dots_svg.append(f'  <circle cx="{xx - 8:.1f}" cy="{yy:.1f}" r="2.8" fill="{C_BLK}"/>')
            dots_svg.append(
                f'  <text x="{xx - 2:.1f}" y="{yy + 3.5:.1f}" font-size="9.6">'
                f'<tspan class="var">θ</tspan><tspan class="subE" dy="2.2">{idx}</tspan></text>'
            )
            idx += 1

    body = f"""
  <!-- Ground surface & hatch -->
  <rect x="10" y="{y_g}" width="376" height="10" fill="url(#hatchGround)"/>
  <line x1="10" y1="{y_g}" x2="386" y2="{y_g}" stroke="{C_BLK}" stroke-width="1.5"/>

  <!-- 35-deg longitudinal ramp section -->
  <polygon points="{x_toe:.1f},{y_g:.1f} {x_crest:.1f},{y_top:.1f} {x_end:.1f},{y_top:.1f} {x_end:.1f},{y_g:.1f}" fill="{C_STONE}"/>
  <polygon points="{x_toe:.1f},{y_g:.1f} {x_crest:.1f},{y_top:.1f} {x_end:.1f},{y_top:.1f} {x_end:.1f},{y_g:.1f}" fill="url(#hatch45)"/>
  <polygon points="{x_toe:.1f},{y_g:.1f} {x_crest:.1f},{y_top:.1f} {x_end:.1f},{y_top:.1f} {x_end:.1f},{y_g:.1f}" fill="none" stroke="{C_BLK}" stroke-width="1.45"/>

  <!-- True 35-deg angle arc & label with clean white halo mask -->
  <path d="M {ax1:.1f} {ay1:.1f} A {r_arc} {r_arc} 0 0 0 {ax2:.1f} {ay2:.1f}" fill="none" stroke="{C_RED}" stroke-width="1.3"/>
  <rect x="{x_toe + 50:.1f}" y="{y_g - 21:.1f}" width="38" height="14" rx="2" fill="#FFFFFF" fill-opacity="0.92"/>
  <text x="{x_toe + 69:.1f}" y="{y_g - 10.5:.1f}" text-anchor="middle" font-size="10.6">
    <tspan class="redV">θ</tspan><tspan class="redE">≥35°</tspan>
  </text>
  <text x="{(x_toe + x_end)/2:.1f}" y="216" text-anchor="middle" font-size="9.4">
    <tspan class="cn">纵坡坡道（有效斜长</tspan><tspan class="en">≥2.0m</tspan><tspan class="cn">）</tspan>
  </text>

  <!-- REAL CAD #1: Bottom start (unified 9.8/8.8 pt 2-line phase header) -->
  <image x="{c1_x:.1f}" y="{c1_y:.1f}" width="{cad_w:.1f}" height="{cad_h:.1f}" href="{side_uri}" preserveAspectRatio="xMidYMid meet"/>
  <text x="{c1_x + cad_w/2:.1f}" y="{c1_y - 17:.1f}" text-anchor="middle" font-size="9.8" class="cn">坡底起点</text>
  <text x="{c1_x + cad_w/2:.1f}" y="{c1_y - 5:.1f}" text-anchor="middle" font-size="8.8" class="cn">（空载启动）</text>

  <!-- REAL CAD #2: Climbing at exact 35 degrees -->
  <g transform="translate({mx:.1f},{my:.1f}) rotate({-ang_deg})">
    <image x="{-cad_w/2:.1f}" y="{-cad_h + 0.8:.1f}" width="{cad_w:.1f}" height="{cad_h:.1f}" href="{side_uri}" preserveAspectRatio="xMidYMid meet"/>
  </g>

  <!-- Middle phase header: exact same height/style as 抵达坡顶平台 (matching user red box!) -->
  <text x="166.0" y="{c3_y - 17:.1f}" text-anchor="middle" font-size="9.8" class="cn">坡面区域</text>
  <text x="166.0" y="{c3_y - 5:.1f}" text-anchor="middle" font-size="8.8" class="cn">（前后推杆调姿攀爬）</text>

  <!-- Climbing direction arrow parallel to 35-deg ramp -->
  <line x1="{p1x:.1f}" y1="{p1y:.1f}" x2="{p2x:.1f}" y2="{p2y:.1f}" stroke="{C_BLUE}" stroke-width="1.4" marker-end="url(#arrBlue)"/>

  <!-- REAL CAD #3: Top landing platform -->
  <image x="{c3_x:.1f}" y="{c3_y:.1f}" width="{cad_w:.1f}" height="{cad_h:.1f}" href="{side_uri}" preserveAspectRatio="xMidYMid meet"/>
  <text x="{c3_x + cad_w/2:.1f}" y="{c3_y - 17:.1f}" text-anchor="middle" font-size="9.8" class="cn">抵达坡顶平台</text>
  <text x="{c3_x + cad_w/2:.1f}" y="{c3_y - 5:.1f}" text-anchor="middle" font-size="8.8" class="cn">（全部16套腿足完全离坡）</text>

  <!-- Subtle vertical divider -->
  <line x1="398" y1="16" x2="398" y2="212" stroke="#888888" stroke-width="0.85" stroke-dasharray="4,3"/>

  <!-- Right sub-view: 3x3 slope inclination measurement grid -->
  <text x="480" y="34" text-anchor="middle" font-size="10.8">
    <tspan class="cnB">坡面</tspan><tspan class="en" font-weight="bold">9</tspan><tspan class="cnB">点位倾角测量</tspan>
  </text>
  <text x="{xs_grid[0]:.1f}" y="54" text-anchor="middle" font-size="9.4" class="cn">左侧</text>
  <text x="{xs_grid[1]:.1f}" y="54" text-anchor="middle" font-size="9.4" class="cn">中部</text>
  <text x="{xs_grid[2]:.1f}" y="54" text-anchor="middle" font-size="9.4" class="cn">右侧</text>

  <line x1="414" y1="156" x2="414" y2="68" stroke="{C_BLK}" stroke-width="1.15" marker-end="url(#arrThinBlk)"/>
  <text x="414" y="170" text-anchor="middle" font-size="9.0" class="cn">上坡</text>

  <rect x="{gx0:.1f}" y="{gy0:.1f}" width="{gw:.1f}" height="{gh:.1f}" fill="{C_ROAD}" stroke="{C_BLK}" stroke-width="1.35"/>
{chr(10).join(dots_svg)}

  <text x="480" y="186" text-anchor="middle" font-size="9.8">
    <tspan class="var">θ</tspan><tspan class="en">=min(</tspan><tspan class="var">θ</tspan><tspan class="subE" dy="2.2">1</tspan><tspan class="en" dy="-2.2">,…,</tspan><tspan class="var">θ</tspan><tspan class="subE" dy="2.2">9</tspan><tspan class="en" dy="-2.2">)≥35°</tspan>
  </text>
  <text x="480" y="205" text-anchor="middle" font-size="8.8">
    <tspan class="cn">（重复</tspan><tspan class="en">3</tspan><tspan class="cn">次，无倾覆）</tspan>
  </text>
"""
    return wrap_svg(W, H, body)


# ==============================================================================
# 图5-6 (fig6_turning_radius_test): 最小转弯半径测试圆形区域示意图
# ==============================================================================
def build_fig6_turning(top_vert_uri: str, top_vert_w: int, top_vert_h: int) -> str:
    W, H = 554, 250
    cx, cy = 176.0, 130.0
    cad_h = 104.0
    cad_w = cad_h * (top_vert_w / top_vert_h)
    r0 = 0.5842 * cad_h
    margin_500 = r0 * (500.0 / 774.0)
    r_zone = r0 + margin_500

    dx_c = cad_w * 0.455
    dy_c = cad_h * 0.495

    r_rot = 80.0
    a_s, a_e = math.radians(-128), math.radians(-52)
    rx1, ry1 = cx + r_rot * math.cos(a_s), cy + r_rot * math.sin(a_s)
    rx2, ry2 = cx + r_rot * math.cos(a_e), cy + r_rot * math.sin(a_e)

    a_r0 = math.radians(148)
    r0_x, r0_y = cx + (r0 - 1.5) * math.cos(a_r0), cy + (r0 - 1.5) * math.sin(a_r0)

    a_rz = math.radians(38)
    rz_x, rz_y = cx + (r_zone - 1.5) * math.cos(a_rz), cy + (r_zone - 1.5) * math.sin(a_rz)

    # True 15-deg radial double-arrow for exact 500mm margin between r0 and r_zone
    a_m = math.radians(15.0)
    m1x, m1y = cx + (r0 + 1.2) * math.cos(a_m), cy + (r0 + 1.2) * math.sin(a_m)
    m2x, m2y = cx + (r_zone - 1.2) * math.cos(a_m), cy + (r_zone - 1.2) * math.sin(a_m)

    body = f"""
  <!-- Outer boundary circle & inner circumcircle -->
  <circle cx="{cx}" cy="{cy}" r="{r_zone:.1f}" fill="{C_ROAD}" stroke="{C_BLK}" stroke-width="1.6"/>
  <circle cx="{cx}" cy="{cy}" r="{r0:.1f}" fill="#FFFFFF" stroke="{C_DARK}" stroke-width="1.15" stroke-dasharray="5,3"/>

  <!-- Orthogonal centerlines -->
  <line x1="{cx - r_zone - 14:.1f}" y1="{cy}" x2="{cx + r_zone + 14:.1f}" y2="{cy}" stroke="#666666" stroke-width="0.75" stroke-dasharray="8,3,1.5,3"/>
  <line x1="{cx}" y1="{cy - r_zone - 6:.1f}" x2="{cx}" y2="{cy + r_zone + 12:.1f}" stroke="#666666" stroke-width="0.75" stroke-dasharray="8,3,1.5,3"/>

  <!-- REAL SolidWorks Top-View CAD -->
  <image x="{cx - cad_w/2:.1f}" y="{cy - cad_h/2:.1f}" width="{cad_w:.1f}" height="{cad_h:.1f}" href="{top_vert_uri}" preserveAspectRatio="xMidYMid meet"/>

  <!-- Diagonal span D0 -->
  <line x1="{cx - dx_c:.1f}" y1="{cy + dy_c:.1f}" x2="{cx + dx_c:.1f}" y2="{cy - dy_c:.1f}" stroke="{C_BLK}" stroke-width="0.95" stroke-dasharray="3.5,2" marker-start="url(#arrThinBlk)" marker-end="url(#arrThinBlk)"/>
  <rect x="{cx + 10:.1f}" y="{cy - 34:.1f}" width="17" height="13" fill="#FFFFFF" fill-opacity="0.9"/>
  <text x="{cx + 18.5:.1f}" y="{cy - 24:.1f}" text-anchor="middle" font-size="10.0">
    <tspan class="var">D</tspan><tspan class="subE" dy="2.0">0</tspan>
  </text>

  <!-- Center O -->
  <circle cx="{cx}" cy="{cy}" r="3.0" fill="{C_BLK}"/>
  <rect x="{cx + 5:.1f}" y="{cy - 13:.1f}" width="11" height="12" fill="#FFFFFF" fill-opacity="0.9"/>
  <text x="{cx + 10.5:.1f}" y="{cy - 3.5:.1f}" text-anchor="middle" font-size="10.0" class="var">O</text>

  <!-- Front heading arrow -->
  <line x1="{cx}" y1="{cy - cad_h/2 - 2:.1f}" x2="{cx}" y2="{cy - cad_h/2 - 14:.1f}" stroke="{C_BLK}" stroke-width="1.1" marker-end="url(#arrThinBlk)"/>
  <rect x="{cx + 4:.1f}" y="{cy - cad_h/2 - 14:.1f}" width="12" height="11" fill="#FFFFFF" fill-opacity="0.92"/>
  <text x="{cx + 10:.1f}" y="{cy - cad_h/2 - 5:.1f}" text-anchor="middle" font-size="9.0" class="cn">前</text>

  <!-- Differential drive arrows (right arrow raised cleanly above 15-deg radial ray) -->
  <line x1="{cx - r0 - 11:.1f}" y1="{cy - 28:.1f}" x2="{cx - r0 - 11:.1f}" y2="{cy + 20:.1f}" stroke="{C_BLUE}" stroke-width="1.35" marker-end="url(#arrBlue)"/>
  <text x="{cx - r0 - 25:.1f}" y="{cy - 16:.1f}" text-anchor="middle" font-size="8.8" class="bluC">左侧</text>
  <text x="{cx - r0 - 25:.1f}" y="{cy - 5:.1f}" text-anchor="middle" font-size="8.8" class="bluC">反向</text>

  <line x1="{cx + r0 + 11:.1f}" y1="{cy + 8:.1f}" x2="{cx + r0 + 11:.1f}" y2="{cy - 40:.1f}" stroke="{C_BLUE}" stroke-width="1.35" marker-end="url(#arrBlue)"/>
  <text x="{cx + r0 + 25:.1f}" y="{cy - 19:.1f}" text-anchor="middle" font-size="8.8" class="bluC">右侧</text>
  <text x="{cx + r0 + 25:.1f}" y="{cy - 8:.1f}" text-anchor="middle" font-size="8.8" class="bluC">正向</text>

  <!-- Top curved 360-deg turning arc & title -->
  <path d="M {rx2:.1f} {ry2:.1f} A {r_rot} {r_rot} 0 0 0 {rx1:.1f} {ry1:.1f}" fill="none" stroke="{C_BLUE}" stroke-width="1.45" marker-end="url(#arrBlue)"/>
  <text x="{cx}" y="16" text-anchor="middle" font-size="10.0">
    <tspan class="bluC">原地差速转向</tspan><tspan class="bluE">360°</tspan><tspan class="bluC">（顺、逆时针各</tspan><tspan class="bluE">3</tspan><tspan class="bluC">次）</tspan>
  </text>

  <!-- R0 radius vector -->
  <line x1="{cx}" y1="{cy}" x2="{r0_x:.1f}" y2="{r0_y:.1f}" stroke="{C_BLK}" stroke-width="1.05" marker-end="url(#arrThinBlk)"/>
  <text x="{cx - r0 - 15:.1f}" y="{cy + 44:.1f}" text-anchor="middle" font-size="10.2">
    <tspan class="var">R</tspan><tspan class="subE" dy="2.2">0</tspan>
  </text>

  <!-- True radial 500mm margin arrow (touches both circles precisely!) -->
  <line x1="{m1x:.1f}" y1="{m1y:.1f}" x2="{m2x:.1f}" y2="{m2y:.1f}" stroke="{C_RED}" stroke-width="1.15" marker-start="url(#arrRed)" marker-end="url(#arrRed)"/>
  <text x="298.0" y="159.5" text-anchor="middle" font-size="9.6" class="redE">500mm</text>

  <!-- R_zone radius vector -->
  <line x1="{cx}" y1="{cy}" x2="{rz_x:.1f}" y2="{rz_y:.1f}" stroke="{C_RED}" stroke-width="1.2" marker-end="url(#arrRed)"/>
  <text x="{rz_x + 4:.1f}" y="{rz_y + 15:.1f}" text-anchor="start" font-size="10.2">
    <tspan class="redV">R</tspan><tspan class="subC" fill="{C_RED}" dy="2.2">区</tspan><tspan class="redE" dy="-2.2">=</tspan><tspan class="redV">R</tspan><tspan class="subE" fill="{C_RED}" dy="2.2">0</tspan><tspan class="redE" dy="-2.2">+500mm</tspan>
  </text>

  <!-- Clean geometric key on right -->
  <line x1="348" y1="44" x2="540" y2="44" stroke="{C_BLK}" stroke-width="1.1"/>
  <text x="350" y="36" font-size="10.6" class="cnB">圆形测试区域几何定义</text>

  <text x="350" y="67" font-size="9.8">
    <tspan class="var">O</tspan><tspan class="cn">：底盘初始几何中心</tspan>
  </text>
  <text x="350" y="90" font-size="9.8">
    <tspan class="var">D</tspan><tspan class="subE" dy="2.0">0</tspan><tspan class="cn" dy="-2.0">：最大外廓对角跨距</tspan>
  </text>
  <text x="350" y="113" font-size="9.8">
    <tspan class="var">R</tspan><tspan class="subE" dy="2.0">0</tspan><tspan class="en" dy="-2.0">=</tspan><tspan class="var">D</tspan><tspan class="subE" dy="2.0">0</tspan><tspan class="en" dy="-2.0">/2</tspan><tspan class="cn">：外接圆半径</tspan>
  </text>
  <text x="350" y="136" font-size="9.8">
    <tspan class="redV">R</tspan><tspan class="subC" fill="{C_RED}" dy="2.0">区</tspan><tspan class="redE" dy="-2.0">=</tspan><tspan class="redV">R</tspan><tspan class="subE" fill="{C_RED}" dy="2.0">0</tspan><tspan class="redE" dy="-2.0">+500mm</tspan><tspan class="cn">：测试区边界</tspan>
  </text>
  <line x1="348" y1="154" x2="540" y2="154" stroke="#999999" stroke-width="0.75"/>
  <text x="350" y="174" font-size="9.6" class="cnB">合格判据：</text>
  <text x="350" y="193" font-size="9.5">
    <tspan class="cn">顺、逆时针转向</tspan><tspan class="en">360°</tspan><tspan class="cn">各</tspan><tspan class="en">3</tspan><tspan class="cn">次，</tspan>
  </text>
  <text x="350" y="211" font-size="9.5">
    <tspan class="cn">全程外廓在</tspan><tspan class="redV">R</tspan><tspan class="subC" fill="{C_RED}" dy="2.0">区</tspan><tspan class="cn" dy="-2.0">圆内且无倾覆</tspan>
  </text>
  <line x1="348" y1="224" x2="540" y2="224" stroke="{C_BLK}" stroke-width="1.1"/>
"""
    return wrap_svg(W, H, body)


# ==============================================================================
# 图5-7 (fig7_endurance_test): 最大续航时间与最大续航里程测试环形路线示意图
# ==============================================================================
def build_fig7_endurance(top_uri: str, top_aspect: float) -> str:
    W, H = 554, 192
    cx = W / 2.0
    ow, oh, orx = 348.0, 128.0, 64.0
    ox, oy = cx - ow / 2.0, 26.0
    lane_w = 30.0
    ix, iy = ox + lane_w, oy + lane_w
    iw, ih, irx = ow - 2 * lane_w, oh - 2 * lane_w, orx - lane_w
    mx, my = ox + lane_w / 2.0, oy + lane_w / 2.0
    mw, mh, mrx = ow - lane_w, oh - lane_w, orx - lane_w / 2.0

    mc_h = 24.0
    mc_w = mc_h * top_aspect
    mc_x = cx - mc_w / 2.0
    mc_y = my - mc_h / 2.0

    lap_x = 336.0

    body = f"""
  <!-- State annotation above top lane -->
  <text x="{cx:.1f}" y="16" text-anchor="middle" font-size="9.8">
    <tspan class="cn">满电空载底盘（以不低于</tspan><tspan class="en">7km/h</tspan><tspan class="cn">速度连续行进）</tspan>
  </text>

  <!-- Stadium loop (pure B&W) -->
  <rect x="{ox:.1f}" y="{oy:.1f}" width="{ow:.1f}" height="{oh:.1f}" rx="{orx:.1f}" ry="{orx:.1f}" fill="{C_ROAD}" stroke="{C_BLK}" stroke-width="1.45"/>
  <rect x="{ix:.1f}" y="{iy:.1f}" width="{iw:.1f}" height="{ih:.1f}" rx="{irx:.1f}" ry="{irx:.1f}" fill="#FFFFFF" stroke="{C_BLK}" stroke-width="1.3"/>
  <rect x="{mx:.1f}" y="{my:.1f}" width="{mw:.1f}" height="{mh:.1f}" rx="{mrx:.1f}" ry="{mrx:.1f}" fill="none" stroke="#666666" stroke-width="0.9" stroke-dasharray="6,3.5"/>

  <!-- Mask dashed centerline behind hollow middle frame of transparent top-view CAD -->
  <rect x="{mc_x - 2:.1f}" y="{my - 3:.1f}" width="{mc_w + 4:.1f}" height="6.0" fill="{C_ROAD}"/>

  <!-- Real monochrome top-view CAD riding inside the lane -->
  <image x="{mc_x:.1f}" y="{mc_y:.1f}" width="{mc_w:.1f}" height="{mc_h:.1f}" href="{top_uri}" preserveAspectRatio="xMidYMid meet"/>

  <!-- Symmetric 54 px counterclockwise travel direction arrows -->
  <line x1="{mc_x - 8:.1f}" y1="{my:.1f}" x2="{mc_x - 62:.1f}" y2="{my:.1f}" stroke="{C_BLUE}" stroke-width="1.4" marker-end="url(#arrBlue)"/>
  <line x1="222.0" y1="{my + mh:.1f}" x2="276.0" y2="{my + mh:.1f}" stroke="{C_BLUE}" stroke-width="1.4" marker-end="url(#arrBlue)"/>

  <!-- Start / lap-counting line across bottom straight lane -->
  <line x1="{lap_x:.1f}" y1="{iy + ih - 2:.1f}" x2="{lap_x:.1f}" y2="{oy + oh + 8:.1f}" stroke="{C_RED}" stroke-width="1.9"/>
  <text x="{lap_x:.1f}" y="179" text-anchor="middle" font-size="9.6">
    <tspan class="redC">起点与记圈线（完整返回计</tspan><tspan class="redE">1</tspan><tspan class="redC">圈）</tspan>
  </text>

  <!-- Optically centered inner oval parameters (zero 标定!) -->
  <text x="{cx:.1f}" y="82" text-anchor="middle" font-size="10.4">
    <tspan class="cn">测前实测单圈总里程</tspan><tspan class="var">L</tspan><tspan class="subC" dy="2.2">圈</tspan>
  </text>
  <text x="{cx:.1f}" y="104" text-anchor="middle" font-size="10.4">
    <tspan class="cn">累计续航里程</tspan><tspan class="var">S</tspan><tspan class="en">=</tspan><tspan class="var">N</tspan><tspan class="en">×</tspan><tspan class="var">L</tspan><tspan class="subC" dy="2.2">圈</tspan>
  </text>
"""
    return wrap_svg(W, H, body)


def archive_stale_fig2():
    BACKUP_FIG2_DIR.mkdir(parents=True, exist_ok=True)
    for ext, d in (("svg", OUT_SVG_DIR), ("png", OUT_IMG_DIR)):
        old_p = d / f"fig2_weight_load_test.{ext}"
        if old_p.exists():
            shutil.copy2(old_p, BACKUP_FIG2_DIR / old_p.name)
            old_p.unlink()
            print(f"ARCHIVED & REMOVED STALE: {old_p.name}")


def main():
    archive_stale_fig2()
    side_uri, sw, sh = prep_transparent_cad(CAD_SIDE_SRC, TMP_ASSET_DIR / "cad_side_rgba.png")
    top_uri, tw, th = prep_transparent_cad(CAD_TOP_SRC, TMP_ASSET_DIR / "cad_top_rgba.png")
    top_v_uri, tvw, tvh = prep_transparent_cad(CAD_TOP_SRC, TMP_ASSET_DIR / "cad_top_vert_rgba.png", rotate_ccw=90)

    specs = [
        ("fig2a_weight_test", build_fig2a_weight()),
        ("fig2b_load_test", build_fig2b_load()),
        ("fig3_speed_test_field", build_fig3_speed(side_uri, sw / sh)),
        ("fig4_step_obstacle_test", build_fig4_step(side_uri, sw / sh)),
        ("fig5_slope_climb_test", build_fig5_slope(side_uri, sw / sh)),
        ("fig6_turning_radius_test", build_fig6_turning(top_v_uri, tvw, tvh)),
        ("fig7_endurance_test", build_fig7_endurance(top_uri, tw / th)),
    ]
    for stem, svg_txt in specs:
        svg_path = OUT_SVG_DIR / f"{stem}.svg"
        png_path = OUT_IMG_DIR / f"{stem}.png"
        svg_path.write_text(svg_txt, encoding="utf-8")
        render_svg_to_png(svg_path, png_path, dpi=600)
    print("ALL 7 CLEANED PURE-B&W 600 DPI FIGURES GENERATED!")


if __name__ == "__main__":
    main()
