# -*- coding: utf-8 -*-
from __future__ import annotations
import json, math
from pathlib import Path

TMP_DIR  = Path(r"E:\HuanCun\AI_tmp\Gemini\tmp_20261223_tech_report")
SCENE_DIR = TMP_DIR / "visio_scenes"
PDF_DIR   = TMP_DIR / "visio_pdf"
VSDX_DIR  = Path(r"E:\HuanCun\Desktop\项目_小高速\科技报告\visio_src")
IMG_DIR   = Path(r"E:\HuanCun\Desktop\项目_小高速\科技报告\images")

BLACK = [0, 0, 0]
WHITE = [255, 255, 255]
DARK_GRAY = [80, 80, 80]

def is_cjk(ch: str) -> bool:
    cp = ord(ch)
    return (0x4E00 <= cp <= 0x9FFF or 0x3000 <= cp <= 0x303F or 0xFF00 <= cp <= 0xFFEF or ch in "℃～—…（）【】《》、，。：；“”")

def build_runs(tokens: list) -> tuple[str, list[dict]]:
    full_parts, runs, pos = [], [], 0
    western_force = set("°·μ±×≤≥Δθηφψβωα−")
    for tok in tokens:
        txt, flags = (tok, "") if isinstance(tok, str) else tok
        if not txt: continue
        fset = set(flags.split("+")) if flags else set()
        it = "i" in fset or "isub" in fset
        bd = "b" in fset
        sub = "sub" in fset or "isub" in fset
        sup = "sup" in fset
        cur = ""
        cur_cjk = is_cjk(txt[0]) and txt[0] not in western_force
        for ch in txt:
            cjk = is_cjk(ch) and ch not in western_force
            if cjk != cur_cjk and cur:
                runs.append(dict(start=pos, end=pos+len(cur), italic=it, bold=bd, sub=sub, sup=sup, cjk=cur_cjk))
                full_parts.append(cur); pos += len(cur); cur = ch; cur_cjk = cjk
            else:
                cur += ch
        if cur:
            runs.append(dict(start=pos, end=pos+len(cur), italic=it, bold=bd, sub=sub, sup=sup, cjk=cur_cjk))
            full_parts.append(cur); pos += len(cur)
    return "".join(full_parts), runs

class Scene:
    def __init__(self, width_mm: float, height_mm: float):
        self.W = width_mm; self.H = height_mm; self.items = []
    def pt(self, x_mm, y_mm): return [round(x_mm/25.4,5), round((self.H-y_mm)/25.4,5)]
    def rect(self, x, y, w, h, stroke=BLACK, fill=WHITE, weight_pt=0.95, dash_pat=1, hatch=False):
        self.items.append(dict(type="rect", x0=round(x/25.4,5), y0=round((self.H-(y+h))/25.4,5),
            x1=round((x+w)/25.4,5), y1=round((self.H-y)/25.4,5),
            stroke=stroke, fill=fill, weight_pt=weight_pt, dash_pat=dash_pat, hatch=hatch))
    def line(self, x1, y1, x2, y2, stroke=BLACK, weight_pt=0.85, dash_pat=1, beg_arrow=0, end_arrow=0, arrow_sz=1):
        self.items.append(dict(type="line", p1=self.pt(x1,y1), p2=self.pt(x2,y2),
            stroke=stroke, weight_pt=weight_pt, dash_pat=dash_pat,
            beg_arrow=beg_arrow, end_arrow=end_arrow, arrow_sz=arrow_sz))
    def polyline(self, pts_mm, stroke=BLACK, fill=None, weight_pt=0.85, dash_pat=1, beg_arrow=0, end_arrow=0, arrow_sz=1, hatch=False):
        self.items.append(dict(type="polyline", pts=[self.pt(px,py) for px,py in pts_mm],
            stroke=stroke, fill=fill, weight_pt=weight_pt, dash_pat=dash_pat,
            beg_arrow=beg_arrow, end_arrow=end_arrow, arrow_sz=arrow_sz, hatch=hatch))
    def circle(self, cx, cy, r, stroke=BLACK, fill=None, weight_pt=0.85, dash_pat=1):
        self.items.append(dict(type="circle", cx=round(cx/25.4,5), cy=round((self.H-cy)/25.4,5), r=round(r/25.4,5),
            stroke=stroke, fill=fill, weight_pt=weight_pt, dash_pat=dash_pat))
    def arc(self, cx, cy, r, deg_start, deg_end, n=36, stroke=BLACK, weight_pt=0.75, dash_pat=1, end_arrow=0, arrow_sz=1):
        pts = [(cx + r*math.cos(math.radians(deg_start+(deg_end-deg_start)*k/n)),
                cy - r*math.sin(math.radians(deg_start+(deg_end-deg_start)*k/n))) for k in range(n+1)]
        self.polyline(pts, stroke=stroke, weight_pt=weight_pt, dash_pat=dash_pat, end_arrow=end_arrow, arrow_sz=arrow_sz)
    def text(self, cx, cy, w, h, tokens, size_pt=8.5, bold=False, anchor="middle", color=BLACK, rot_deg=0.0):
        txt, runs = build_runs(tokens if isinstance(tokens, list) else [tokens])
        self.items.append(dict(type="text", cx=round(cx/25.4,5), cy=round((self.H-cy)/25.4,5),
            w=round(w/25.4,5), h=round(h/25.4,5), text=txt, runs=runs,
            size_pt=size_pt, bold=bold, anchor=anchor, color=color, rot_deg=rot_deg))
    def save(self, name: str) -> dict:
        sp = SCENE_DIR / f"{name}.json"
        sp.write_text(json.dumps(dict(width_in=round(self.W/25.4,5), height_in=round(self.H/25.4,5), items=self.items), ensure_ascii=False, indent=2), encoding="utf-8")
        return dict(name=name, scene_json=str(sp), out_vsdx=str(VSDX_DIR/f"{name}.vsdx"),
                    out_pdf=str(PDF_DIR/f"{name}.pdf"), out_final_png=str(IMG_DIR/f"{name}.png"))

# 1. fig1_tech_framework (zero orphan wrap, zero '/')
def build_fig1():
    s = Scene(146.0, 96.0)
    layers = [
        (4,  18, "任务约束与\n耦合需求", [
            (28, 7, 36, 12, ["重载与自重约束\n整机自重≤40kg、载重≥50kg"]),
            (68, 7, 36, 12, ["高速与越障转向\n24km/h、50%腿长\n35°纵坡、≤500mm"]),
            (108,7, 34, 12, ["长续航与减振需求\n6h与40km、机载视觉减振"]),
        ]),
        (26, 22, "机构综合与\n双补偿理论", [
            (28, 29, 36, 16, ["闭链多足拓扑综合\n4组16套六杆闭链分载\n90°交错稳态多足支撑"]),
            (68, 29, 36, 16, ["2阶共轭非圆齿轮补偿\n中心距100mm、180°对称\n水平速度波动降幅90.0%"]),
            (108,29, 34, 16, ["异形圆弧足端补偿\n纯滚动包络半径119mm\n垂向高度起伏降幅72.7%"]),
        ]),
        (52, 20, "多体动力学\n与静力校核", [
            (28, 55, 36, 14, ["非线性接触动力学建模\nIMPACT与平滑库仑摩擦\nDIFF连续积分能量标定"]),
            (68, 55, 36, 14, ["复杂地形力学边界分析\n平地MCOT、台阶五阶段\n35°纵坡倾翻与黏附边界"]),
            (108,55, 34, 14, ["极端载荷畸变能校核\n500N主载与200N侧载\n6类关键件安全系数≥1.39"]),
        ]),
        (76, 17, "嵌入式控制\n与安全保护", [
            (28, 79, 36, 11, ["四级离散信号调理\n3帧中值滤波与±20μs死区"]),
            (68, 79, 36, 11, ["差速映射与斜坡限幅\n≤900μs/s平滑与14位PWM"]),
            (108,79, 34, 11, ["多级安全状态机与接口\n100ms失联锁定与串口遥测"]),
        ]),
    ]
    for y0, h, ltxt, boxes in layers:
        s.rect(25, y0, 119, h, weight_pt=0.80, fill=WHITE)
        s.text(12.5, y0 + h/2, 23, h, [ltxt], size_pt=8.4, bold=True)
        for bx, by, bw, bh, btok in boxes:
            s.rect(bx, by, bw, bh, weight_pt=0.75, fill=WHITE)
            s.text(bx + bw/2, by + bh/2, bw - 1.5, bh - 1, btok, size_pt=7.4)
    for y in (37, 62, 84.5):
        s.line(64, y, 68, y, weight_pt=0.75, end_arrow=4, arrow_sz=1)
        s.line(104, y, 108, y, weight_pt=0.75, end_arrow=4, arrow_sz=1)
    for x in (46, 86, 125):
        s.line(x, 22, x, 26, weight_pt=0.80, end_arrow=4, arrow_sz=1)
        s.line(x, 48, x, 52, weight_pt=0.80, end_arrow=4, arrow_sz=1)
        s.line(x, 72, x, 76, weight_pt=0.80, end_arrow=4, arrow_sz=1)
    return s.save("fig1_tech_framework")

# 2. fig2a_theory_6bar (clean zero-overlap kinematic schematic!)
def build_fig2a():
    s = Scene(112.0, 96.0)
    O1 = (0.0, 0.0); O2 = (70.296, 56.200)
    L_O1A, L_AB, L_AC, L_BC = 26.333, 78.667, 29.484, 72.000
    L_O2B, L_BD, L_O2D      = 56.667, 36.000, 89.864
    L_CE,  L_DE             = 64.333, 62.333
    b1 = math.acos((L_AB**2 + L_AC**2 - L_BC**2)/(2*L_AB*L_AC))
    b2 = math.acos((L_O2B**2 + L_O2D**2 - L_BD**2)/(2*L_O2B*L_O2D))

    def ci(p1, r1, p2, r2, br):
        dx, dy = p2[0]-p1[0], p2[1]-p1[1]; d = math.hypot(dx, dy)
        a = (r1**2 - r2**2 + d**2)/(2*d); h = math.sqrt(max(0.0, r1**2 - a**2))
        ex, ey = dx/d, dy/d
        return (p1[0] + a*ex + br*h*(-ey), p1[1] + a*ey + br*h*ex)

    def pose(phi2):
        A = (L_O1A*math.cos(phi2), L_O1A*math.sin(phi2))
        B = ci(A, L_AB, O2, L_O2B, -1)
        th3 = math.atan2(B[1]-A[1], B[0]-A[0]); th4 = math.atan2(B[1]-O2[1], B[0]-O2[0])
        C = (A[0]+L_AC*math.cos(th3-b1), A[1]+L_AC*math.sin(th3-b1))
        D = (O2[0]+L_O2D*math.cos(th4+b2), O2[1]+L_O2D*math.sin(th4+b2))
        E = ci(C, L_CE, D, L_DE, -1)
        psi = math.atan2(E[1]-D[1], E[0]-D[0])
        R_DF = 183.5; gF = math.radians(38.5)
        F = (D[0]+R_DF*math.cos(psi+gF), D[1]+R_DF*math.sin(psi+gF))
        return A, B, C, D, E, F, th3, th4, math.atan2(E[1]-C[1], E[0]-C[0]), psi

    # Pose phi2 = 195 deg -> A is below-left of O1, cleanly separated from O1 ground hatch!
    phi2_0 = math.radians(195.0)
    A, B, C, D, E, F, th3, th4, th5, psi = pose(phi2_0)

    sc = 0.265
    ox, oy = 42.0, 29.0
    def mp(p): return (ox + p[0]*sc, oy - p[1]*sc)
    pO1, pO2 = mp(O1), mp(O2)
    pA, pB, pC, pD, pE, pF = mp(A), mp(B), mp(C), mp(D), mp(E), mp(F)

    # Ground line & hatch
    gy = pF[1] + 0.6
    s.line(6, gy, 106, gy, weight_pt=0.95)
    for hx in range(10, 106, 5):
        s.line(hx, gy, hx - 2.6, gy + 3.2, weight_pt=0.50, stroke=DARK_GRAY)

    # D-shaped trajectory
    traj = [mp(pose(math.radians(deg))[5]) for deg in range(0, 361, 4)]
    s.polyline(traj, stroke=DARK_GRAY, weight_pt=0.70, dash_pat=2)

    # Circular arc foot contour & center C_arc
    r_arc = 119.0 * sc
    arc_cx, arc_cy = pF[0], pF[1] - r_arc
    s.arc(arc_cx, arc_cy, r_arc, 246, 294, n=30, stroke=BLACK, weight_pt=1.50)
    s.line(arc_cx, arc_cy, pF[0] + r_arc*math.cos(math.radians(284)), arc_cy - r_arc*math.sin(math.radians(284)),
           stroke=DARK_GRAY, weight_pt=0.55, dash_pat=4, end_arrow=4, arrow_sz=0)
    s.circle(arc_cx, arc_cy, 0.85, stroke=BLACK, fill=WHITE, weight_pt=0.70)
    # Place C_arc cleanly to the LEFT of the dot (zero collision with link DF!)
    s.text(arc_cx + 5.6, arc_cy + 0.2, 11, 5, [("C", "i"), ("arc", "sub")], size_pt=7.5)
    s.text(arc_cx + 6.5, arc_cy + 14.5, 9, 5, [("R", "i"), ("f", "isub")], size_pt=7.8)

    # Ground triangles at O1 & O2
    for (fx, fy) in (pO1, pO2):
        s.polyline([(fx, fy), (fx-3.0, fy-3.8), (fx+3.0, fy-3.8), (fx, fy)], weight_pt=0.75)
        s.line(fx-4.3, fy-3.8, fx+4.3, fy-3.8, weight_pt=0.80)
        for hx in (-3.2, -1.2, 0.8, 2.8):
            s.line(fx+hx, fy-3.8, fx+hx+1.2, fy-5.3, weight_pt=0.50)

    # Frame dash-dot line & O1 local axes
    s.line(pO1[0], pO1[1], pO2[0], pO2[1], stroke=DARK_GRAY, weight_pt=0.65, dash_pat=4)
    s.line(pO1[0], pO1[1], pO1[0]+14.5, pO1[1], stroke=BLACK, weight_pt=0.65, end_arrow=4, arrow_sz=0)
    s.line(pO1[0], pO1[1], pO1[0], pO1[1]-17, stroke=BLACK, weight_pt=0.65, end_arrow=4, arrow_sz=0)
    s.text(pO1[0]+13.8, pO1[1]+2.4, 5, 4, [("x", "i")], size_pt=8.0)
    s.text(pO1[0]-2.8, pO1[1]-17.2, 5, 4, [("y", "i")], size_pt=8.0)

    # Short horizontal reference dashes at O2, A, C, D
    s.line(pO2[0], pO2[1], pO2[0]+11, pO2[1], stroke=DARK_GRAY, weight_pt=0.45, dash_pat=2)
    s.line(pA[0], pA[1], pA[0]+10, pA[1], stroke=DARK_GRAY, weight_pt=0.45, dash_pat=2)
    s.line(pC[0], pC[1], pC[0]+11, pC[1], stroke=DARK_GRAY, weight_pt=0.45, dash_pat=2)
    s.line(pD[0], pD[1], pD[0]+11, pD[1], stroke=DARK_GRAY, weight_pt=0.45, dash_pat=2)

    # Mechanism links
    s.line(pO1[0], pO1[1], pA[0], pA[1], weight_pt=1.35)
    s.polyline([pA, pB, pC, pA], weight_pt=1.15)
    s.polyline([pO2, pB, pD, pO2], weight_pt=1.15)
    s.line(pC[0], pC[1], pE[0], pE[1], weight_pt=1.15)
    s.polyline([pD, pE, pF, pD], weight_pt=1.15)

    # Clean non-overlapping angle arcs & labels!
    th1_d = math.degrees(math.atan2(O2[1], O2[0]))
    s.arc(pO1[0], pO1[1], 7.0, 0, th1_d, n=16, weight_pt=0.60, end_arrow=4, arrow_sz=0)
    s.text(pO1[0]+8.8, pO1[1]-2.2, 6, 4, [("θ", "i"), ("1", "sub")], size_pt=7.4)

    # phi_2 (CCW arrow!) & clockwise omega_2 cleanly separated outside left of O1
    s.arc(pO1[0], pO1[1], 5.2, 0, 195, n=26, weight_pt=0.55, dash_pat=2, end_arrow=4, arrow_sz=0)
    s.text(pO1[0]-7.2, pO1[1]-7.2, 7, 4, [("φ", "i"), ("2", "sub")], size_pt=7.5)
    s.arc(pO1[0], pO1[1], 11.2, 195, 145, n=14, weight_pt=0.70, end_arrow=4, arrow_sz=0)
    s.text(pO1[0]-14.2, pO1[1]-2.2, 8, 4, [("ω", "i"), ("2", "sub")], size_pt=7.8)

    # theta_3 at A (small angle above horizontal) & beta_1 cleanly inside triangle ABC
    th3_d = math.degrees(th3); b1_d = math.degrees(b1)
    s.arc(pA[0], pA[1], 8.5, 0, th3_d, n=10, weight_pt=0.55)
    s.text(pA[0]+10.8, pA[1]-1.2, 6, 4, [("θ", "i"), ("3", "sub")], size_pt=7.2)
    s.arc(pA[0], pA[1], 4.8, th3_d - b1_d, th3_d, n=14, weight_pt=0.55)
    s.text(pA[0]+6.4, pA[1]+2.2, 6, 4, [("β", "i"), ("1", "sub")], size_pt=7.2)

    # theta_4 at O2 drawn cleanly BELOW horizontal; beta_2 placed cleanly right of O2-D upper segment!
    th4_d = math.degrees(th4); b2_d = math.degrees(b2)
    s.arc(pO2[0], pO2[1], 6.8, th4_d, 0, n=18, weight_pt=0.55)
    s.text(pO2[0]+9.8, pO2[1]+5.2, 7, 4, [("θ", "i"), ("4", "sub")], size_pt=7.5)
    s.arc(pO2[0], pO2[1], 9.8, th4_d, th4_d + b2_d, n=10, weight_pt=0.55)
    s.text(pO2[0]+3.0, pO2[1]+11.2, 7, 4, [("β", "i"), ("2", "sub")], size_pt=7.2)

    # theta_5 at C
    th5_d = math.degrees(th5)
    s.arc(pC[0], pC[1], 6.2, th5_d, 0, n=14, weight_pt=0.55)
    s.text(pC[0]+8.8, pC[1]+3.5, 7, 4, [("θ", "i"), ("5", "sub")], size_pt=7.4)

    # psi at D
    psi_d = math.degrees(psi)
    s.arc(pD[0], pD[1], 6.8, psi_d, 0, n=16, weight_pt=0.55)
    s.text(pD[0]+9.8, pD[1]+4.2, 6, 4, [("ψ", "i")], size_pt=7.6)

    # Revolute joint pins
    for (jx, jy) in (pO1, pO2, pA, pB, pC, pD, pE):
        s.circle(jx, jy, 1.35, stroke=BLACK, fill=WHITE, weight_pt=0.85)
    s.circle(pF[0], pF[1], 1.15, stroke=BLACK, fill=BLACK, weight_pt=0.80)

    # Joint labels (all outside links, zero overlap!)
    s.text(pO1[0]+4.2, pO1[1]-6.8, 7, 4, [("O", "i"), ("1", "sub")], size_pt=8.2)
    s.text(pO2[0]-5.2, pO2[1]-2.0, 7, 4, [("O", "i"), ("2", "sub")], size_pt=8.2)
    s.text(pA[0]-5.6,  pA[1]+2.2,  6, 4, [("A", "i")], size_pt=8.2)
    s.text(pB[0]-3.5,  pB[1]-3.6,  6, 4, [("B", "i")], size_pt=8.2)
    s.text(pC[0]-4.2,  pC[1]+1.5,  6, 4, [("C", "i")], size_pt=8.2)
    s.text(pD[0]+4.2,  pD[1]-1.5,  6, 4, [("D", "i")], size_pt=8.2)
    s.text(pE[0]-4.2,  pE[1]+0.5,  6, 4, [("E", "i")], size_pt=8.2)
    s.text(pF[0]-4.5,  pF[1]-3.5,  6, 4, [("F", "i")], size_pt=8.2)
    s.text(87.0, pF[1]-10.5, 24, 5, ["D形足端轨迹"], size_pt=7.8)
    s.text(pF[0], gy + 6.2, 34, 5, ["异形圆弧足端轮廓"], size_pt=7.8)
    return s.save("fig2a_theory_6bar")

# 3. fig13_control_fsm (ZERO text-line crossing, ZERO arrow crossing!)
def build_fig13():
    s = Scene(146.0, 94.0)
    # Left column (x=2..44): 4-stage conditioning
    s.rect(2, 3, 42, 88, weight_pt=0.80, fill=WHITE)
    s.text(23.0, 7.5, 40, 6, ["指令输入与四级信号调理"], size_pt=8.3, bold=True)
    l_boxes = [
        (5, 13, 36, 13, ["双边沿中断捕获\nCH2接GPIO15、CH4接GPIO16\n微秒级脉宽与周期采集"]),
        (5, 30, 36, 13, ["帧窗校验与3帧中值滤波\n有效脉宽800～2200μs\n有效周期10～20ms去毛刺"]),
        (5, 47, 36, 13, ["死区抑制与非对称映射\n标定中位±20μs死区\n左1500μs、右1497μs停机"]),
        (5, 64, 36, 13, ["斜坡限幅与回中旁路\n变化率≤900μs/s平滑\n双路回中零延迟直停"]),
    ]
    for bx, by, bw, bh, btok in l_boxes:
        s.rect(bx, by, bw, bh, weight_pt=0.75, fill=WHITE)
        s.text(bx+bw/2, by+bh/2, bw-1.2, bh-1, btok, size_pt=7.3)
    for y1, y2 in ((26, 30), (43, 47), (60, 64)):
        s.line(23.0, y1, 23.0, y2, weight_pt=0.80, end_arrow=4, arrow_sz=1)
    s.text(23.0, 84.0, 38, 8, ["临界区自旋锁原子快照\n100ms无有效帧判失联"], size_pt=7.1)

    # Middle column (x=49..103): 3-State Safety FSM (wide enough so side rails NEVER touch labels!)
    s.rect(49, 3, 54, 88, weight_pt=0.80, fill=WHITE)
    s.text(76.0, 7.5, 50, 6, ["三态安全状态机仲裁（ESP32-S3）"], size_pt=8.3, bold=True)

    # Boxes centered at x=56..96 (width 40 mm, leaving 7 mm clean rails on BOTH sides!)
    s.rect(56, 14, 40, 15, weight_pt=1.05, fill=WHITE)
    s.text(76.0, 21.5, 38, 13, ["安全锁定态（LOCKED）\n上电默认状态\n四路强制输出停机中位"], size_pt=7.5, bold=True)

    s.rect(56, 44, 40, 15, weight_pt=0.90, fill=WHITE)
    s.text(76.0, 51.5, 38, 13, ["受控运行态（ARMED）\n四路执行死区映射与限幅\n支持双路回中零延迟停机"], size_pt=7.5, bold=True)

    s.rect(56, 73, 40, 14, weight_pt=0.80, fill=WHITE)
    s.text(76.0, 80.0, 38, 12, ["单路限时测试态（TEST）\n串口指令触发、5s自动归中"], size_pt=7.4, bold=True)

    # LOCKED <-> ARMED vertical arrows at x=71 (down) and x=81 (up) — labels placed at x=62.5 and x=89.5 (strictly inside [56..96], ZERO touch with side rails!)
    s.line(71, 29, 71, 44, weight_pt=0.80, end_arrow=4, arrow_sz=1)
    s.text(62.5, 36.5, 14, 10, ["同向≥100μs\n3帧后回中2s"], size_pt=6.7)
    s.line(81, 44, 81, 29, weight_pt=0.80, dash_pat=2, end_arrow=4, arrow_sz=1)
    s.text(89.5, 36.5, 14, 10, ["100ms失联\n或串口STOP"], size_pt=6.7)

    # LOCKED -> TEST on left internal rail (x=52.0, completely outside x=56!)
    s.polyline([(56, 25), (52.0, 25), (52.0, 80), (56, 80)], weight_pt=0.70, dash_pat=2, end_arrow=4, arrow_sz=0)
    # TEST -> LOCKED on right internal rail (x=100.0, completely outside x=96!) — stops cleanly at y=25
    s.polyline([(96, 77), (100.0, 77), (100.0, 25), (96, 25)], weight_pt=0.70, dash_pat=2, end_arrow=4, arrow_sz=0)
    s.text(76.0, 66.0, 39, 10, ["仅LOCKED态允许进TEST\n5s超时、失联或STOP重锁"], size_pt=6.7)

    # Right column (x=108..144): Hardware PWM Execution & Telemetry
    s.rect(108, 3, 36, 88, weight_pt=0.80, fill=WHITE)
    s.text(126.0, 7.5, 34, 6, ["硬件驱动与遥测执行"], size_pt=8.3, bold=True)
    r_boxes = [
        (111, 14, 30, 18, ["14位LEDC硬件PWM\n配71Hz/实测70Hz自校\n无偏占空比定时换算\nGPIO4至GPIO7输出"]),
        (111, 39, 30, 19, ["四路差速运动执行\n左右同向等速直行\n左右等幅反向原地转\n满足最小半径≤500mm"]),
        (111, 65, 30, 22, ["串口遥测与看门狗\nUSB-UART 115200bps\n200ms周期状态上报\nLoop WDT防阻塞\n支持RMT 1μs透传标定"]),
    ]
    for bx, by, bw, bh, btok in r_boxes:
        s.rect(bx, by, bw, bh, weight_pt=0.75, fill=WHITE)
        s.text(bx+bw/2, by+bh/2, bw-1.2, bh-1, btok, size_pt=7.2)
    s.line(126.0, 32, 126.0, 39, weight_pt=0.80, end_arrow=4, arrow_sz=1)

    # Cross-column connectors — strictly routed in the 5 mm inter-column channels (x=44..49 and x=103..108), ZERO crossing!
    # Left -> Middle (signal to FSM):
    s.line(44, 51.5, 49, 51.5, weight_pt=0.85, end_arrow=4, arrow_sz=1)
    s.line(44, 21.5, 49, 21.5, weight_pt=0.80, dash_pat=2, end_arrow=4, arrow_sz=1)
    # Middle -> Right:
    # Top output (FSM -> 14-bit LEDC PWM):
    s.line(103, 21.5, 111, 21.5, weight_pt=0.85, end_arrow=4, arrow_sz=1)
    # Bottom bidirectional (FSM <-> Telemetry/Serial):
    s.line(103, 76.0, 111, 76.0, weight_pt=0.75, dash_pat=2, beg_arrow=4, end_arrow=4, arrow_sz=0)

    return s.save("fig13_control_fsm")

manifest = [build_fig1(), build_fig2a(), build_fig13()]
mpath = TMP_DIR / "visio_manifest.json"
mpath.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
