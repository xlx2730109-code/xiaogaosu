# -*- coding: utf-8 -*-
"""
Upgrade & repair all flagged figures in 科技报告/images/ (pure B&W zero-collision vectors + clean splits + FEA polish):
  1. fig1_tech_framework.png & fig13_control_fsm.png: strip 2-3px Visio outer black border + add clean pure-white margin
  2. fig2a_theory_6bar.png + .svg: brand-new Inkscape 600 DPI pure B&W exact-kinematic SVG (zero overlap, clean pose!)
  3. fig2b_theory_noncirc.png + .svg: brand-new Inkscape 600 DPI pure B&W real-pitch-curve SVG (true subscripts!)
  4. fig6_sim_step.png -> fig6_step_a..d.png & fig9_sim_slope.png -> fig9_slope_a..d.png (clean 4-panel splits, tight-cropped robot, zero burned-in labels!)
  5. fig_fea_sideplate.png (erase 2 stray bottom-right sketch circles) & fig_fea_binary.png (+28px top white margin) + stamp 300 DPI metadata on all FEA/CAD PNGs
"""
from __future__ import annotations

import csv
import math
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

IMG_DIR = Path(r"e:\HuanCun\Desktop\项目_小高速\科技报告\images")
SVG_DIR = Path(r"e:\HuanCun\Desktop\项目_小高速\科技报告\images_svg")
DATA_DIR = Path(r"E:\HuanCun\AI_tmp\Gemini\tmp_20261223_tech_report\matlab_data")
TMP_SVG = Path(r"E:\HuanCun\AI_tmp\Gemini\tmp_20261223_tech_report_audit\svg_work")
TMP_SVG.mkdir(parents=True, exist_ok=True)
INKSCAPE = Path(r"D:\Inkscape_install\bin\inkscape.com")


def render_svg_600dpi(svg_path: Path, png_path: Path):
    cmd = [
        str(INKSCAPE),
        str(svg_path),
        "--export-type=png",
        "--export-dpi=600",
        "--export-background=#ffffff",
        "--export-background-opacity=1.0",
        f"--export-filename={png_path}",
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    im = Image.open(png_path).convert("RGB")
    im.save(png_path, dpi=(600, 600))
    print(f"SVG->PNG OK: {png_path.name} ({im.size}, {png_path.stat().st_size:,} B)")


def strip_outer_black_border(png_path: Path, pad: int = 24):
    """Remove 2-6px solid black/dark perimeter border from Visio exports and add crisp #FFFFFF margin (idempotent!)."""
    im = Image.open(png_path).convert("RGB")
    arr = np.asarray(im)
    if min(arr[0].min(), arr[-1].min(), arr[:, 0].min(), arr[:, -1].min()) >= 250:
        im.save(png_path, dpi=(600, 600))
        print(f"BORDER ALREADY CLEAN: {png_path.name} ({im.size})")
        return
    h, w, _ = arr.shape
    # Detect perimeter rows/cols that are predominantly dark (< 120)
    def trim_side(mean_vals):
        k = 0
        while k < 16 and mean_vals[k] < 180:
            k += 1
        return k

    top = trim_side(arr[:20, :, :].mean(axis=(1, 2)))
    bot = trim_side(arr[-20:, :, :][::-1].mean(axis=(1, 2)))
    left = trim_side(arr[:, :20, :].mean(axis=(0, 2)))
    right = trim_side(arr[:, -20:, :][:, ::-1, :].mean(axis=(0, 2)))
    # Safety: strip at least 6px if any dark edge pixel exists on boundary
    if arr[0].min() < 200: top = max(top, 6)
    if arr[-1].min() < 200: bot = max(bot, 6)
    if arr[:, 0].min() < 200: left = max(left, 6)
    if arr[:, -1].min() < 200: right = max(right, 6)

    cropped = im.crop((left, top, w - right, h - bot))
    out = ImageOps.expand(cropped, border=pad, fill=(255, 255, 255))
    out.save(png_path, dpi=(600, 600))
    arr2 = np.asarray(out)
    edge_min = min(arr2[0].min(), arr2[-1].min(), arr2[:, 0].min(), arr2[:, -1].min())
    print(f"STRIPPED BORDER: {png_path.name} ({top},{bot},{left},{right}) -> {out.size}, edge_min={edge_min}")


def build_fig4_6bar_svg() -> str:
    """Pure B&W exact-kinematic 6-bar Watt-I mechanism schematic at clean pose phi2 = 228 deg (ZERO collisions!)."""
    # Exact physical link dimensions (mm)
    O1 = (0.0, 0.0)
    O2 = (70.296, 56.200)
    L_O1A, L_AB, L_AC, L_BC = 26.333, 78.667, 29.484, 72.000
    L_O2B, L_BD, L_O2D = 56.667, 36.000, 89.864
    L_CE, L_DE = 64.333, 62.333
    b1 = math.acos((L_AB**2 + L_AC**2 - L_BC**2) / (2 * L_AB * L_AC))
    b2 = math.acos((L_O2B**2 + L_O2D**2 - L_BD**2) / (2 * L_O2B * L_O2D))

    def ci(p1, r1, p2, r2, br):
        dx, dy = p2[0] - p1[0], p2[1] - p1[1]
        d = math.hypot(dx, dy)
        a = (r1**2 - r2**2 + d**2) / (2 * d)
        h = math.sqrt(max(0.0, r1**2 - a**2))
        ex, ey = dx / d, dy / d
        return (p1[0] + a * ex + br * h * (-ey), p1[1] + a * ey + br * h * ex)

    def pose(phi2):
        A = (L_O1A * math.cos(phi2), L_O1A * math.sin(phi2))
        B = ci(A, L_AB, O2, L_O2B, -1)
        th3 = math.atan2(B[1] - A[1], B[0] - A[0])
        th4 = math.atan2(B[1] - O2[1], B[0] - O2[0])
        C = (A[0] + L_AC * math.cos(th3 - b1), A[1] + L_AC * math.sin(th3 - b1))
        D = (O2[0] + L_O2D * math.cos(th4 + b2), O2[1] + L_O2D * math.sin(th4 + b2))
        E = ci(C, L_CE, D, L_DE, -1)
        psi = math.atan2(E[1] - D[1], E[0] - D[0])
        R_DF = 183.5
        gF = math.radians(38.5)
        F = (D[0] + R_DF * math.cos(psi + gF), D[1] + R_DF * math.sin(psi + gF))
        return A, B, C, D, E, F, th3, th4, math.atan2(E[1] - C[1], E[0] - C[0]), psi

    # Choose phi2 = 232 deg -> A sits cleanly BELOW-LEFT of O1, so AB clears O1 by huge margin!
    phi2_deg = 232.0
    A, B, C, D, E, F, th3, th4, th5, psi = pose(math.radians(phi2_deg))

    # Canvas: 416 x 358 px (at 96 dpi -> 110.1 x 94.7 mm; balanced crisp aspect ratio)
    W, H = 416.0, 358.0
    sc = 1.02
    ox, oy = 148.0, 108.0

    def mp(p):
        return (ox + p[0] * sc, oy - p[1] * sc)

    pO1, pO2 = mp(O1), mp(O2)
    pA, pB, pC, pD, pE, pF = mp(A), mp(B), mp(C), mp(D), mp(E), mp(F)

    # Full trajectory to find true ground tangent y
    traj_phys = [pose(math.radians(deg))[5] for deg in range(0, 360, 2)]
    traj_px = [mp(pt) for pt in traj_phys]
    gy = max(pt[1] for pt in traj_px) + 2.0

    def arc_path(cx, cy, r, deg0, deg1, sweep_ccw=True):
        # Standard math degrees (0=+x, 90=+y up in SVG -> y = cy - r*sin)
        x0 = cx + r * math.cos(math.radians(deg0))
        y0 = cy - r * math.sin(math.radians(deg0))
        x1 = cx + r * math.cos(math.radians(deg1))
        y1 = cy - r * math.sin(math.radians(deg1))
        delta = (deg1 - deg0) % 360 if sweep_ccw else (deg0 - deg1) % 360
        large = 1 if delta > 180 else 0
        sweep_flag = 0 if sweep_ccw else 1  # SVG y-down: 0 = CCW visually!
        return f"M {x0:.2f} {y0:.2f} A {r:.2f} {r:.2f} 0 {large} {sweep_flag} {x1:.2f} {y1:.2f}"

    def ground_pivot(fx, fy, angle_deg=90.0):
        """Draw ground triangle pivot oriented along angle_deg (90=up, 135=up-left, 180=left)."""
        rad = math.radians(angle_deg)
        ux, uy = math.cos(rad), -math.sin(rad)       # outward normal into ground
        tx, ty = -uy, ux                             # tangent along hatch bar
        d_tri = 12.0
        half_w = 9.5
        bar_w = 13.5
        bx, by = fx + d_tri * ux, fy + d_tri * uy
        p1 = (bx - half_w * tx, by - half_w * ty)
        p2 = (bx + half_w * tx, by + half_w * ty)
        b1p = (bx - bar_w * tx, by - bar_w * ty)
        b2p = (bx + bar_w * tx, by + bar_w * ty)
        hatches = []
        for s_off in (-10.0, -5.0, 0.0, 5.0, 10.0):
            hx0 = bx + s_off * tx
            hy0 = by + s_off * ty
            hx1 = hx0 + 5.2 * ux + 3.5 * tx
            hy1 = hy0 + 5.2 * uy + 3.5 * ty
            hatches.append(f'<line x1="{hx0:.1f}" y1="{hy0:.1f}" x2="{hx1:.1f}" y2="{hy1:.1f}" stroke="#444444" stroke-width="0.75"/>')
        return (
            f'<polygon points="{fx:.1f},{fy:.1f} {p1[0]:.1f},{p1[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}" fill="#FFFFFF" stroke="#000000" stroke-width="1.0"/>'
            f'<line x1="{b1p[0]:.1f}" y1="{b1p[1]:.1f}" x2="{b2p[0]:.1f}" y2="{b2p[1]:.1f}" stroke="#000000" stroke-width="1.15"/>'
            + "\n".join(hatches)
        )

    # Foot arc centered directly above pF by R_f = 119*sc (pure rolling envelope)
    r_arc = 119.0 * sc
    arc_cx, arc_cy = pF[0], pF[1] - r_arc
    foot_arc = arc_path(arc_cx, arc_cy, r_arc, 248, 292, sweep_ccw=True)
    rf_ang = math.radians(283)
    rf_ex, rf_ey = arc_cx + (r_arc - 2.0) * math.cos(rf_ang), arc_cy - (r_arc - 2.0) * math.sin(rf_ang)

    # Ground hatch ticks
    g_ticks = "\n".join(
        f'<line x1="{gx}" y1="{gy:.1f}" x2="{gx - 8}" y2="{gy + 10:.1f}" stroke="#555555" stroke-width="0.75"/>'
        for gx in range(38, 392, 16)
    )

    traj_pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in traj_px)
    th1_deg = math.degrees(math.atan2(O2[1], O2[0]))
    th3_deg = math.degrees(th3)
    th4_deg = math.degrees(th4)
    th5_deg = math.degrees(th5)
    psi_deg = math.degrees(psi)
    b1_deg = math.degrees(b1)
    b2_deg = math.degrees(b2)

    # Compute clean non-overlapping axis lengths at O1 (x_axis ends well left of hinge B!)
    x_axis_len = 36.0
    y_axis_len = 56.0  # vertical straight up; O1 ground hatch angled at 148 deg (upper-left) -> ZERO intersection!

    svg = f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{W:.0f}px" height="{H:.0f}px" viewBox="0 0 {W:.0f} {H:.0f}">
  <defs>
    <style>
      .cn   {{ font-family: 'SimSun', 'NSimSun', serif; fill: #000000; }}
      .var  {{ font-family: 'Times New Roman', serif; font-style: italic; fill: #000000; }}
      .en   {{ font-family: 'Times New Roman', serif; font-style: normal; fill: #000000; }}
      .subE {{ font-family: 'Times New Roman', serif; font-size: 72%; font-style: normal; fill: #000000; }}
      .subI {{ font-family: 'Times New Roman', serif; font-size: 72%; font-style: italic; fill: #000000; }}
    </style>
    <marker id="arrBlk" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">
      <path d="M 0 1.5 L 9.5 5 L 0 8.5 z" fill="#000000"/>
    </marker>
    <marker id="arrSm" viewBox="0 0 10 10" refX="8.2" refY="5" markerWidth="5.2" markerHeight="5.2" orient="auto-start-reverse">
      <path d="M 0 2 L 9 5 L 0 8 z" fill="#000000"/>
    </marker>
  </defs>

  <rect width="{W:.0f}" height="{H:.0f}" fill="#FFFFFF"/>

  <!-- Ground line & 45-deg hatch -->
  <line x1="28" y1="{gy:.1f}" x2="388" y2="{gy:.1f}" stroke="#000000" stroke-width="1.45"/>
  {g_ticks}

  <!-- D-shaped foot trajectory -->
  <polygon points="{traj_pts}" fill="none" stroke="#555555" stroke-width="1.0" stroke-dasharray="6,3.5"/>

  <!-- Circular arc foot contour & center C_arc -->
  <path d="{foot_arc}" fill="none" stroke="#000000" stroke-width="2.1"/>
  <line x1="{arc_cx:.1f}" y1="{arc_cy:.1f}" x2="{rf_ex:.1f}" y2="{rf_ey:.1f}" stroke="#444444" stroke-width="0.9" stroke-dasharray="7,3,1.5,3" marker-end="url(#arrSm)"/>
  <circle cx="{arc_cx:.1f}" cy="{arc_cy:.1f}" r="2.7" fill="#FFFFFF" stroke="#000000" stroke-width="1.0"/>
  <text x="{arc_cx + 10:.1f}" y="{arc_cy + 3.5:.1f}" font-size="11.0"><tspan class="var">C</tspan><tspan class="subE" dy="2.5">arc</tspan></text>
  <text x="{arc_cx + 21:.1f}" y="{arc_cy + 62:.1f}" font-size="11.2"><tspan class="var">R</tspan><tspan class="subI" dy="2.5">f</tspan></text>

  <!-- Ground pivots: O1 angled at 148 deg (upper-left, cleanly clears +y axis!), O2 straight up (90 deg) -->
  {ground_pivot(pO1[0], pO1[1], angle_deg=148.0)}
  {ground_pivot(pO2[0], pO2[1], angle_deg=90.0)}

  <!-- Frame centerline O1-O2 & O1 orthogonal axes -->
  <line x1="{pO1[0]:.1f}" y1="{pO1[1]:.1f}" x2="{pO2[0]:.1f}" y2="{pO2[1]:.1f}" stroke="#555555" stroke-width="0.9" stroke-dasharray="8,3,1.5,3"/>
  <line x1="{pO1[0]:.1f}" y1="{pO1[1]:.1f}" x2="{pO1[0] + x_axis_len:.1f}" y2="{pO1[1]:.1f}" stroke="#000000" stroke-width="0.95" marker-end="url(#arrBlk)"/>
  <line x1="{pO1[0]:.1f}" y1="{pO1[1]:.1f}" x2="{pO1[0]:.1f}" y2="{pO1[1] - y_axis_len:.1f}" stroke="#000000" stroke-width="0.95" marker-end="url(#arrBlk)"/>
  <text x="{pO1[0] + x_axis_len + 4:.1f}" y="{pO1[1] + 4.0:.1f}" font-size="11.5" class="var">x</text>
  <text x="{pO1[0] - 11:.1f}" y="{pO1[1] - y_axis_len + 4:.1f}" font-size="11.5" class="var">y</text>

  <!-- Horizontal dashed angle reference rays at O2, A, C, D -->
  <line x1="{pO2[0]:.1f}" y1="{pO2[1]:.1f}" x2="{pO2[0] + 44:.1f}" y2="{pO2[1]:.1f}" stroke="#555555" stroke-width="0.8" stroke-dasharray="4,3"/>
  <line x1="{pA[0]:.1f}"  y1="{pA[1]:.1f}"  x2="{pA[0] + 46:.1f}"  y2="{pA[1]:.1f}"  stroke="#555555" stroke-width="0.8" stroke-dasharray="4,3"/>
  <line x1="{pC[0]:.1f}"  y1="{pC[1]:.1f}"  x2="{pC[0] + 38:.1f}"  y2="{pC[1]:.1f}"  stroke="#555555" stroke-width="0.8" stroke-dasharray="4,3"/>
  <line x1="{pD[0]:.1f}"  y1="{pD[1]:.1f}"  x2="{pD[0] + 42:.1f}"  y2="{pD[1]:.1f}"  stroke="#555555" stroke-width="0.8" stroke-dasharray="4,3"/>

  <!-- Mechanism rigid links -->
  <line x1="{pO1[0]:.1f}" y1="{pO1[1]:.1f}" x2="{pA[0]:.1f}" y2="{pA[1]:.1f}" stroke="#000000" stroke-width="2.0"/>
  <polygon points="{pA[0]:.1f},{pA[1]:.1f} {pB[0]:.1f},{pB[1]:.1f} {pC[0]:.1f},{pC[1]:.1f}" fill="none" stroke="#000000" stroke-width="1.65" stroke-linejoin="round"/>
  <polygon points="{pO2[0]:.1f},{pO2[1]:.1f} {pB[0]:.1f},{pB[1]:.1f} {pD[0]:.1f},{pD[1]:.1f}" fill="none" stroke="#000000" stroke-width="1.65" stroke-linejoin="round"/>
  <line x1="{pC[0]:.1f}" y1="{pC[1]:.1f}" x2="{pE[0]:.1f}" y2="{pE[1]:.1f}" stroke="#000000" stroke-width="1.65"/>
  <polygon points="{pD[0]:.1f},{pD[1]:.1f} {pE[0]:.1f},{pE[1]:.1f} {pF[0]:.1f},{pF[1]:.1f}" fill="none" stroke="#000000" stroke-width="1.65" stroke-linejoin="round"/>

  <!-- Clean angle arcs (ZERO collisions!) -->
  <!-- theta_1: +x to O1-O2 -->
  <path d="{arc_path(pO1[0], pO1[1], 21.0, 0, th1_deg, True)}" fill="none" stroke="#000000" stroke-width="0.85" marker-end="url(#arrSm)"/>
  <text x="{pO1[0] + 25:.1f}" y="{pO1[1] - 6:.1f}" font-size="10.8"><tspan class="var">θ</tspan><tspan class="subE" dy="2.2">1</tspan></text>

  <!-- phi_2: +x CCW to O1-A (outer arc cleanly clearing pivot!) -->
  <path d="{arc_path(pO1[0], pO1[1], 17.5, 0, phi2_deg, True)}" fill="none" stroke="#000000" stroke-width="0.85" stroke-dasharray="3.5,2.5" marker-end="url(#arrSm)"/>
  <text x="{pO1[0] - 34:.1f}" y="{pO1[1] - 22:.1f}" font-size="10.8"><tspan class="var">φ</tspan><tspan class="subE" dy="2.2">2</tspan></text>

  <!-- omega_2: CW curved arrow outside left of crank A -->
  <path d="{arc_path(pO1[0], pO1[1], 36.0, 215, 168, False)}" fill="none" stroke="#000000" stroke-width="1.0" marker-end="url(#arrSm)"/>
  <text x="{pO1[0] - 53:.1f}" y="{pO1[1] + 5:.1f}" font-size="11.0"><tspan class="var">ω</tspan><tspan class="subE" dy="2.2">2</tspan></text>

  <!-- theta_3 at A (horizontal to AB) & beta_1 inside triangle ABC -->
  <path d="{arc_path(pA[0], pA[1], 31.0, 0, th3_deg, True)}" fill="none" stroke="#000000" stroke-width="0.85"/>
  <text x="{pA[0] + 35:.1f}" y="{pA[1] - 4:.1f}" font-size="10.5"><tspan class="var">θ</tspan><tspan class="subE" dy="2.2">3</tspan></text>
  <path d="{arc_path(pA[0], pA[1], 16.5, th3_deg - b1_deg, th3_deg, True)}" fill="none" stroke="#000000" stroke-width="0.85"/>
  <text x="{pA[0] + 20:.1f}" y="{pA[1] + 14:.1f}" font-size="10.5"><tspan class="var">β</tspan><tspan class="subE" dy="2.2">1</tspan></text>

  <!-- theta_4 & beta_2 at O2 -->
  <path d="{arc_path(pO2[0], pO2[1], 24.0, th4_deg, 0, True)}" fill="none" stroke="#000000" stroke-width="0.85"/>
  <text x="{pO2[0] + 27:.1f}" y="{pO2[1] + 22:.1f}" font-size="10.8"><tspan class="var">θ</tspan><tspan class="subE" dy="2.2">4</tspan></text>
  <path d="{arc_path(pO2[0], pO2[1], 38.0, th4_deg, th4_deg + b2_deg, True)}" fill="none" stroke="#000000" stroke-width="0.85"/>
  <text x="{pO2[0] + 4:.1f}" y="{pO2[1] + 50:.1f}" font-size="10.5"><tspan class="var">β</tspan><tspan class="subE" dy="2.2">2</tspan></text>

  <!-- theta_5 at C -->
  <path d="{arc_path(pC[0], pC[1], 21.0, th5_deg, 0, True)}" fill="none" stroke="#000000" stroke-width="0.85"/>
  <text x="{pC[0] + 24:.1f}" y="{pC[1] + 19:.1f}" font-size="10.8"><tspan class="var">θ</tspan><tspan class="subE" dy="2.2">5</tspan></text>

  <!-- psi at D -->
  <path d="{arc_path(pD[0], pD[1], 24.0, psi_deg, 0, True)}" fill="none" stroke="#000000" stroke-width="0.85"/>
  <text x="{pD[0] + 27:.1f}" y="{pD[1] + 21:.1f}" font-size="11.0" class="var">ψ</text>

  <!-- Revolute joint hollow circles & contact point F -->
  {"".join(f'<circle cx="{jx:.1f}" cy="{jy:.1f}" r="4.0" fill="#FFFFFF" stroke="#000000" stroke-width="1.2"/>' for (jx, jy) in (pO1, pO2, pA, pB, pC, pD, pE))}
  <circle cx="{pF[0]:.1f}" cy="{pF[1]:.1f}" r="3.6" fill="#000000"/>

  <!-- Joint labels (100% clear whitespace) -->
  <text x="{pO1[0] + 5:.1f}"  y="{pO1[1] - 19:.1f}" font-size="11.5"><tspan class="var">O</tspan><tspan class="subE" dy="2.2">1</tspan></text>
  <text x="{pO2[0] - 25:.1f}" y="{pO2[1] - 3:.1f}"  font-size="11.5"><tspan class="var">O</tspan><tspan class="subE" dy="2.2">2</tspan></text>
  <text x="{pA[0] - 21:.1f}"  y="{pA[1] + 5:.1f}"   font-size="11.5" class="var">A</text>
  <text x="{pB[0] - 18:.1f}"  y="{pB[1] - 9:.1f}"   font-size="11.5" class="var">B</text>
  <text x="{pC[0] - 18:.1f}"  y="{pC[1] + 6:.1f}"   font-size="11.5" class="var">C</text>
  <text x="{pD[0] + 10:.1f}"  y="{pD[1] - 7:.1f}"   font-size="11.5" class="var">D</text>
  <text x="{pE[0] - 17:.1f}"  y="{pE[1] + 5:.1f}"   font-size="11.5" class="var">E</text>
  <text x="{pF[0] - 16:.1f}"  y="{pF[1] - 9:.1f}"   font-size="11.5" class="var">F</text>

  <!-- Trajectory & contour callouts (in wide open whitespace left of leg, ZERO intersection with Rf!) -->
  <text x="158" y="{gy - 34:.1f}" text-anchor="middle" font-size="11.0"><tspan class="en">D</tspan><tspan class="cn">形足端轨迹</tspan></text>
  <text x="{pF[0]:.1f}" y="{gy + 25:.1f}" text-anchor="middle" font-size="11.0" class="cn">异形圆弧足端轮廓</text>
</svg>
"""
    return svg


def build_fig8_noncirc_svg() -> str:
    """Pure B&W real 2nd-order conjugate non-circular gear pitch-curve diagram with crisp true subscripts."""
    rows = list(csv.DictReader((DATA_DIR / "gear_tooth_env.csv").open(encoding="utf-8")))
    x1 = np.array([float(r["x1_p"]) for r in rows])
    y1 = np.array([float(r["y1_p"]) for r in rows])
    x2 = np.array([float(r["x2_p"]) for r in rows])
    y2 = np.array([float(r["y2_p"]) for r in rows])

    # In gear_tooth_env.csv: O1=(0,0), O2=(100,0), meshing pitch point P=(x1[0], 0)=(39.2964, 0)
    W, H = 436.0, 290.0
    sc = 1.68
    o1x, o1y = 136.0, 138.0
    C_px = 100.0 * sc  # 168 px
    o2x, o2y = o1x + C_px, o1y  # 304.0, 138.0

    g1_pts = " ".join(f"{o1x + x*sc:.1f},{o1y - y*sc:.1f}" for x, y in zip(x1, y1))
    g2_pts = " ".join(f"{o1x + x*sc:.1f},{o1y - y*sc:.1f}" for x, y in zip(x2, y2))

    px = o1x + x1[0] * sc
    py = o1y
    r_ref = 50.0 * sc  # equivalent circular pitch radius 50mm

    y_dim = 248.0

    svg = f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{W:.0f}px" height="{H:.0f}px" viewBox="0 0 {W:.0f} {H:.0f}">
  <defs>
    <style>
      .cn   {{ font-family: 'SimSun', 'NSimSun', serif; fill: #000000; }}
      .var  {{ font-family: 'Times New Roman', serif; font-style: italic; fill: #000000; }}
      .en   {{ font-family: 'Times New Roman', serif; font-style: normal; fill: #000000; }}
      .subE {{ font-family: 'Times New Roman', serif; font-size: 72%; font-style: normal; fill: #000000; }}
      .subI {{ font-family: 'Times New Roman', serif; font-size: 72%; font-style: italic; fill: #000000; }}
    </style>
    <marker id="arrBlk" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">
      <path d="M 0 1.5 L 9.5 5 L 0 8.5 z" fill="#000000"/>
    </marker>
    <marker id="arrSm" viewBox="0 0 10 10" refX="8.2" refY="5" markerWidth="5.8" markerHeight="5.8" orient="auto-start-reverse">
      <path d="M 0 1.8 L 9.2 5 L 0 8.2 z" fill="#000000"/>
    </marker>
  </defs>

  <rect width="{W:.0f}" height="{H:.0f}" fill="#FFFFFF"/>

  <!-- Top gear labels (true italic z) -->
  <text x="{o1x:.1f}" y="26" text-anchor="middle" font-size="11.4">
    <tspan class="cn">主动轮</tspan><tspan class="en">G1</tspan><tspan class="cn">（</tspan><tspan class="var">z</tspan><tspan class="en">=108</tspan><tspan class="cn">，匀速）</tspan>
  </text>
  <text x="{o2x:.1f}" y="26" text-anchor="middle" font-size="11.4">
    <tspan class="cn">从动轮</tspan><tspan class="en">G2</tspan><tspan class="cn">（</tspan><tspan class="var">z</tspan><tspan class="en">=108</tspan><tspan class="cn">，非匀速）</tspan>
  </text>

  <!-- Equivalent circular pitch circles (dashed reference) -->
  <circle cx="{o1x:.1f}" cy="{o1y:.1f}" r="{r_ref:.1f}" fill="none" stroke="#888888" stroke-width="1.0" stroke-dasharray="5,3.5"/>
  <circle cx="{o2x:.1f}" cy="{o2y:.1f}" r="{r_ref:.1f}" fill="none" stroke="#888888" stroke-width="1.0" stroke-dasharray="5,3.5"/>

  <!-- Real 12-order conjugate non-circular pitch curves -->
  <polygon points="{g1_pts}" fill="#F6F6F6" fill-opacity="0.72" stroke="#000000" stroke-width="1.85" stroke-linejoin="round"/>
  <polygon points="{g2_pts}" fill="#F6F6F6" fill-opacity="0.72" stroke="#000000" stroke-width="1.85" stroke-linejoin="round"/>

  <!-- Orthogonal centerlines -->
  <line x1="20" y1="{o1y:.1f}" x2="416" y2="{o1y:.1f}" stroke="#666666" stroke-width="0.85" stroke-dasharray="10,3.5,1.8,3.5"/>
  <line x1="{o1x:.1f}" y1="42" x2="{o1x:.1f}" y2="{y_dim + 10:.1f}" stroke="#666666" stroke-width="0.85" stroke-dasharray="10,3.5,1.8,3.5"/>
  <line x1="{o2x:.1f}" y1="42" x2="{o2x:.1f}" y2="{y_dim + 10:.1f}" stroke="#666666" stroke-width="0.85" stroke-dasharray="10,3.5,1.8,3.5"/>

  <!-- Pitch radius vectors r1(phi1) & r2(phi2) pointing to meshing pitch point P -->
  <line x1="{o1x + 4:.1f}" y1="{o1y:.1f}" x2="{px - 5.5:.1f}" y2="{py:.1f}" stroke="#000000" stroke-width="1.6" marker-end="url(#arrSm)"/>
  <line x1="{o2x - 4:.1f}" y1="{o2y:.1f}" x2="{px + 5.5:.1f}" y2="{py:.1f}" stroke="#000000" stroke-width="1.6" marker-end="url(#arrSm)"/>

  <!-- Rotation arrows omega_1 (CCW on G1) & omega_2 (CW on G2) -->
  <path d="M {o1x - 24:.1f} {o1y - 26:.1f} A 35 35 0 0 0 {o1x - 24:.1f} {o1y + 26:.1f}" fill="none" stroke="#000000" stroke-width="1.2" marker-end="url(#arrSm)"/>
  <text x="{o1x - 32:.1f}" y="{o1y - 34:.1f}" text-anchor="middle" font-size="11.2"><tspan class="var">ω</tspan><tspan class="subE" dy="2.2">1</tspan></text>

  <path d="M {o2x + 24:.1f} {o2y - 26:.1f} A 35 35 0 0 1 {o2x + 24:.1f} {o2y + 26:.1f}" fill="none" stroke="#000000" stroke-width="1.2" marker-end="url(#arrSm)"/>
  <text x="{o2x + 32:.1f}" y="{o2y - 34:.1f}" text-anchor="middle" font-size="11.2"><tspan class="var">ω</tspan><tspan class="subE" dy="2.2">2</tspan></text>

  <!-- Center pivots O1, O2 & meshing pitch point P -->
  <circle cx="{o1x:.1f}" cy="{o1y:.1f}" r="3.8" fill="#FFFFFF" stroke="#000000" stroke-width="1.3"/>
  <circle cx="{o2x:.1f}" cy="{o2y:.1f}" r="3.8" fill="#FFFFFF" stroke="#000000" stroke-width="1.3"/>
  <circle cx="{px:.1f}"  cy="{py:.1f}"  r="3.8" fill="#FFFFFF" stroke="#000000" stroke-width="1.3"/>

  <!-- Clean true-subscript labels -->
  <text x="{o1x - 16:.1f}" y="{o1y + 18:.1f}" text-anchor="middle" font-size="11.4"><tspan class="var">O</tspan><tspan class="subE" dy="2.2">1</tspan></text>
  <text x="{o2x + 16:.1f}" y="{o2y + 18:.1f}" text-anchor="middle" font-size="11.4"><tspan class="var">O</tspan><tspan class="subE" dy="2.2">2</tspan></text>
  <text x="{px:.1f}" y="{py - 12:.1f}" text-anchor="middle" font-size="11.5" class="var">P</text>

  <rect x="{(o1x + px)/2 - 19:.1f}" y="{o1y + 6:.1f}" width="38" height="16" fill="#F6F6F6" fill-opacity="0.85"/>
  <text x="{(o1x + px)/2:.1f}" y="{o1y + 18:.1f}" text-anchor="middle" font-size="10.8">
    <tspan class="var">r</tspan><tspan class="subE" dy="2.2">1</tspan><tspan class="en" dy="-2.2">(</tspan><tspan class="var">φ</tspan><tspan class="subE" dy="2.2">1</tspan><tspan class="en" dy="-2.2">)</tspan>
  </text>

  <rect x="{(o2x + px)/2 - 19:.1f}" y="{o2y + 6:.1f}" width="38" height="16" fill="#F6F6F6" fill-opacity="0.85"/>
  <text x="{(o2x + px)/2:.1f}" y="{o2y + 18:.1f}" text-anchor="middle" font-size="10.8">
    <tspan class="var">r</tspan><tspan class="subE" dy="2.2">2</tspan><tspan class="en" dy="-2.2">(</tspan><tspan class="var">φ</tspan><tspan class="subE" dy="2.2">2</tspan><tspan class="en" dy="-2.2">)</tspan>
  </text>

  <!-- Center distance dimension C = r1(phi1) + r2(phi2) = 100mm -->
  <line x1="{o1x + 2:.1f}" y1="{y_dim:.1f}" x2="{o2x - 2:.1f}" y2="{y_dim:.1f}" stroke="#000000" stroke-width="1.2" marker-start="url(#arrBlk)" marker-end="url(#arrBlk)"/>
  <text x="{(o1x + o2x)/2:.1f}" y="{y_dim + 21:.1f}" text-anchor="middle" font-size="11.2">
    <tspan class="var">C</tspan><tspan class="en"> = </tspan><tspan class="var">r</tspan><tspan class="subE" dy="2.2">1</tspan><tspan class="en" dy="-2.2">(</tspan><tspan class="var">φ</tspan><tspan class="subE" dy="2.2">1</tspan><tspan class="en" dy="-2.2">) + </tspan><tspan class="var">r</tspan><tspan class="subE" dy="2.2">2</tspan><tspan class="en" dy="-2.2">(</tspan><tspan class="var">φ</tspan><tspan class="subE" dy="2.2">2</tspan><tspan class="en" dy="-2.2">) = 100mm</tspan>
  </text>
</svg>
"""
    return svg


def split_adams_quad(src_png: Path, out_prefix: str, x_crops: list[tuple[float, float]]):
    """
    Split a 2x2 Adams collage PNG into 4 clean borderless, text-free, tight-cropped individual PNGs.
    Detects the 4 gray-bordered panel boxes automatically, trims inner border + bottom white seam,
    and applies fractional x_crops (x0_frac, x1_frac) to zoom cleanly onto the robot + terrain!
    """
    im = Image.open(src_png).convert("RGB")
    arr = np.asarray(im)
    H, W, _ = arr.shape
    # Find the horizontal midpoint dividing top row & bottom row, and vertical midpoint dividing left & right
    # Detect dark/gray panel rows (mean < 248 over middle x)
    # Specifically, locate exact y-bands of top & bottom panels (excluding burned-in caption text below each panel)
    mid_x = W // 2
    # Left half: scan y for non-white rows belonging to the gray ground slab (mean RGB < 230)
    gray_mask = (arr[:, :, 0] < 245) & (arr[:, :, 1] < 245) & (arr[:, :, 2] < 245)

    def find_panel_box(x0_s, x1_s, y0_s, y1_s):
        sub = arr[y0_s:y1_s, x0_s:x1_s]
        # The panel border is a uniform light-gray line (~215-225) framing a white sky + gray floor;
        # Inside the border, the gray floor ends just above a thin white strip and then the bottom border line!
        # Find the outer frame x-span (columns where non-white pixels exist in the middle third of height)
        row_nonwhite = (sub.min(axis=2) < 240).mean(axis=1)
        # Locate contiguous image block (width coverage > 0.70 -> border or gray floor!)
        wide_rows = np.where(row_nonwhite > 0.70)[0]
        top_border = int(wide_rows[0])
        # Bottom of the gray ground slab (coverage > 0.80, before any white gap and before the thin bottom frame line)
        # Check rows from top_border+20 downwards where >85% of pixels have R<235 (actual gray floor!)
        floor_rows = np.where((sub.mean(axis=2) < 225).mean(axis=1) > 0.65)[0]
        bot_floor = int(floor_rows[-1])

        col_nonwhite = (sub[top_border + 5 : bot_floor, :, :].min(axis=2) < 235).mean(axis=0)
        wide_cols = np.where(col_nonwhite > 0.25)[0]
        left_b = int(wide_cols[0]) + 4
        right_b = int(wide_cols[-1]) - 4
        return (x0_s + left_b, y0_s + top_border + 4, x0_s + right_b, y0_s + bot_floor - 2)

    quads = [
        (0, mid_x, 0, H // 2),
        (mid_x, W, 0, H // 2),
        (0, mid_x, H // 2, H),
        (mid_x, W, H // 2, H),
    ]
    labels = ["a", "b", "c", "d"]
    for idx, (qx0, qx1, qy0, qy1) in enumerate(quads):
        bx0, by0, bx1, by1 = find_panel_box(qx0, qx1, qy0, qy1)
        pw = bx1 - bx0
        fx0, fx1 = x_crops[idx]
        cx0 = int(round(bx0 + fx0 * pw))
        cx1 = int(round(bx0 + fx1 * pw))
        crop = im.crop((cx0, by0, cx1, by1))
        # Add clean crisp 1px light-gray hairline frame? No, pure borderless clean white-sky image!
        out_p = IMG_DIR / f"{out_prefix}_{labels[idx]}.png"
        crop.save(out_p, dpi=(300, 300))
        print(f"SPLIT OK: {out_p.name} ({crop.size})")


def polish_fea_and_cad():
    # 1. fig_fea_sideplate.png: cleanly erase the 2 tiny black sketch circles on bottom-right edge of the sideplate
    sp = IMG_DIR / "fig_fea_sideplate.png"
    im = Image.open(sp).convert("RGB")
    arr = np.asarray(im).copy()
    h, w, _ = arr.shape
    # The 2 tiny stray black sketch circles sit in the pure white region immediately right of the lower-right sideplate edge:
    # roughly x in [875..925], y in [670..810] on 1444x960! Let's only erase isolated gray/black pixels (where B-R < 35, i.e., NOT blue FEA mesh!)
    roi = arr[int(h * 0.68) : int(h * 0.86), int(w * 0.60) : int(w * 0.66)]
    is_neutral_dark = (roi.max(axis=2) < 235) & ((roi[:, :, 2].astype(int) - roi[:, :, 0].astype(int)) < 35)
    n_fixed = int(is_neutral_dark.sum())
    roi[is_neutral_dark] = [255, 255, 255]
    Image.fromarray(arr).save(sp, dpi=(300, 300))
    print(f"CLEANED SIDEPLATE SKETCH CIRCLES: {sp.name} (whited {n_fixed} neutral pixels)")

    # 2. fig_fea_binary.png: add +28px pure white top padding so '最小' box never crowds top edge
    bp = IMG_DIR / "fig_fea_binary.png"
    imb = Image.open(bp).convert("RGB")
    arrb = np.asarray(imb)
    # Check if top 20px already pure white; only pad if non-white exists within top 20px
    if arrb[:20].min() < 245:
        imb_pad = ImageOps.expand(imb, border=(0, 28, 0, 0), fill=(255, 255, 255))
        imb_pad.save(bp, dpi=(300, 300))
        print(f"PADDED TOP MARGIN: {bp.name} -> {imb_pad.size}")
    else:
        imb.save(bp, dpi=(300, 300))
        print(f"STAMPED DPI: {bp.name} (top margin already clean)")

    # 3. Stamp 300 DPI metadata on remaining FEA & 4 CAD PNGs (zero pixel change!)
    for name in [
        "fig_fea_thigh.png", "fig_fea_ternary.png", "fig_fea_shin.png", "fig_fea_crank.png",
        "fig_topo_overview.png", "fig_topo_unit_iso.png", "fig_topo_unit_side.png", "fig_gearbox_internal.png",
    ]:
        p = IMG_DIR / name
        im_x = Image.open(p)
        im_x.save(p, dpi=(300, 300))
        print(f"STAMPED 300 DPI: {name} ({im_x.size})")


def main():
    # 1. Strip 3px Visio outer border on fig1 & fig31
    strip_outer_black_border(IMG_DIR / "fig1_tech_framework.png", pad=24)
    strip_outer_black_border(IMG_DIR / "fig13_control_fsm.png", pad=24)

    # 2. Rebuild fig4 (6-bar schematic) as crisp pure B&W Inkscape 600 DPI SVG+PNG
    svg4 = SVG_DIR / "fig2a_theory_6bar.svg"
    svg4.write_text(build_fig4_6bar_svg(), encoding="utf-8")
    render_svg_600dpi(svg4, IMG_DIR / "fig2a_theory_6bar.png")

    # 3. Rebuild fig8 (non-circular gear schematic) as crisp pure B&W Inkscape 600 DPI SVG+PNG
    svg8 = SVG_DIR / "fig2b_theory_noncirc.svg"
    svg8.write_text(build_fig8_noncirc_svg(), encoding="utf-8")
    render_svg_600dpi(svg8, IMG_DIR / "fig2b_theory_noncirc.png")

    # 4. Split Adams 2x2 step & slope collages into 4+4 clean enlarged pure PNGs
    # Crop windows tuned tightly around the robot + step/slope interaction (all 4 panels same aspect width fraction = 0.62!)
    split_adams_quad(
        IMG_DIR / "fig6_sim_step.png", "fig6_step",
        x_crops=[(0.34, 0.96), (0.32, 0.94), (0.24, 0.86), (0.10, 0.72)],
    )
    split_adams_quad(
        IMG_DIR / "fig9_sim_slope.png", "fig9_slope",
        x_crops=[(0.34, 0.96), (0.34, 0.96), (0.20, 0.82), (0.04, 0.66)],
    )

    # 5. Polish FEA & stamp DPI
    polish_fea_and_cad()
    print("ALL FIGURE UPGRADES DONE!")


if __name__ == "__main__":
    main()
