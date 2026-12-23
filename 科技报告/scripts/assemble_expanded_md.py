# -*- coding: utf-8 -*-
"""Stitch verified v1 base + 9 audited hardcore modules into pure-chassis 135+ page Tech Report MD.
Features:
  - Applies all 5 Gemini Neon (XHigh) audit fixes to preserved v1 chunks deterministically
  - Protects fenced code blocks and inline math ($...$) from ANY prose replacement
  - Automatically renumbers references [1]-[18] in strict GB/T 7714-2015 order of first appearance!
"""
import re
import shutil
from pathlib import Path

TMP = Path(r"E:\HuanCun\AI_tmp\Gemini\tmp_20261223_tech_report")
MD_OUT = Path(r"E:\HuanCun\Desktop\项目_小高速\科技报告\2026年度科技报告_第1章_高机动多足底盘.md")
BACKUP = TMP / "v1_67p_backup.md"

if not BACKUP.exists():
    shutil.copy2(MD_OUT, BACKUP)
v1 = BACKUP.read_text(encoding="utf-8")


def slice_between(text: str, start_marker: str, end_marker: str) -> str:
    i0 = text.index(start_marker)
    i1 = text.index(end_marker, i0)
    return text[i0:i1].rstrip()


def remap_nums(text: str, prefix: str, mapping: dict[int, int]) -> str:
    pat = re.compile(rf"{re.escape(prefix)}(\d+)(?!\d)")
    return pat.sub(lambda m: f"{prefix}{mapping[int(m.group(1))]}" if int(m.group(1)) in mapping else m.group(0), text)


def remap_eqs(text: str, mapping: dict[int, int]) -> str:
    text = re.sub(r"\\tag\{1-(\d+)\}", lambda m: f"\\tag{{1-{mapping[int(m.group(1))]}}}" if int(m.group(1)) in mapping else m.group(0), text)
    text = re.sub(r"\(1-(\d+)\)", lambda m: f"(1-{mapping[int(m.group(1))]})" if int(m.group(1)) in mapping else m.group(0), text)
    return text


def apply_prose_replacements(md_text: str, pairs: list[tuple[str, str]]) -> str:
    """Apply replacements ONLY to non-code, non-inline-math prose segments."""
    out_lines = []
    in_code = False
    in_math = False
    for line in md_text.splitlines():
        s = line.strip()
        if s.startswith("```"):
            in_code = not in_code
            out_lines.append(line)
            continue
        if in_code:
            out_lines.append(line)
            continue
        if s == "$$":
            in_math = not in_math
            out_lines.append(line)
            continue
        if in_math:
            out_lines.append(line)
            continue
        # Split line by inline $...$ so math spans are NEVER mutated
        tokens = re.split(r"(\$[^$\n]+\$)", line)
        for ti in range(0, len(tokens), 2):
            seg = tokens[ti]
            for old, new in pairs:
                seg = seg.replace(old, new)
            tokens[ti] = seg
        out_lines.append("".join(tokens))
    return "\n".join(out_lines)


# Extract 5 verified original body chunks from v1
sec_11_12 = slice_between(v1, "# 1 高机动多足底盘关键技术研究", "## 1.3 二维纯机械高速稳定补偿理论与共轭非圆齿轮合成")
sec_13    = slice_between(v1, "## 1.3 二维纯机械高速稳定补偿理论与共轭非圆齿轮合成", "## 1.4 多体动力学非线性接触建模与越障爬坡机理")
sec_14    = slice_between(v1, "## 1.4 多体动力学非线性接触建模与越障爬坡机理", "## 1.5 极端复合载荷传力与弹性静力畸变能屈服校核")
sec_15    = slice_between(v1, "## 1.5 极端复合载荷传力与弹性静力畸变能屈服校核", "## 1.6 嵌入式差速控制与多级安全保护实现")
sec_17    = slice_between(v1, "## 1.6 嵌入式差速控制与多级安全保护实现", "## 1.7 小结")

FIG_MAP = {
    6: 8, 7: 9, 8: 10, 9: 11, 10: 12, 11: 13,
    12: 16, 13: 17, 14: 18, 15: 19, 16: 20, 17: 21, 18: 22,
    19: 25, 20: 26, 21: 27,
    22: 31, 23: 32, 24: 33,
}
TBL_MAP = {
    4: 6, 5: 8, 6: 9, 7: 10, 8: 13,
    9: 19, 10: 20, 11: 21, 12: 26,
}
EQ_MAP = {
    **{k: k + 7 for k in range(17, 26)},
    **{k: k + 15 for k in range(26, 32)},
    32: 51,
    **{k: k + 31 for k in range(33, 38)},
}

# ---- Audit Fixes to Preserved v1 Chunks ----
# 1.2 fixes (Auditors 1, 3, 4, 7, 8)
sec_11_12 = sec_11_12.replace("## 1.2 闭链构型拓扑综合与全阶运动学建模", "## 1.2 闭链构型拓扑综合、全阶运动学与逆动力学建模", 1)
sec_11_12 = sec_11_12.replace("机载高速高动态视觉感知系统提供低振动", "机载高速高动态视觉感知装备提供低振动", 1)
sec_11_12 = sec_11_12.replace("转动副联接关系", "转动副连接关系", 1)
sec_11_12 = sec_11_12.replace(
    "五杆放大输出子环（由三副杆3、二力杆5、小腿杆6及大腿杆4共同闭锁）",
    "四杆放大输出子环（3—4—6—5，由三副杆3、大腿杆4、小腿杆6及二力杆5共同闭锁）",
    1,
)
sec_11_12 = sec_11_12.replace("弧长102.49mm", "外廓跨距102.49mm", 1)
sec_11_12 = sec_11_12.replace(
    "继而对二级子环中的二力杆$CE$与小腿基段$DE$构成矢量$\\mathbf{d}_2 = \\mathbf{r}_D - \\mathbf{r}_C$（$d_2 = \\|\\mathbf{d}_2\\|_2$），同理求得铰链$E$的闭式坐标",
    "继而对二级子环中的二力杆$CE$与小腿基段$DE$构成矢量$\\mathbf{d}_2 = \\mathbf{r}_D - \\mathbf{r}_C$（$d_2 = \\|\\mathbf{d}_2\\|_2$，局部单位正交基$\\mathbf{e}_{2x} = \\mathbf{d}_2/d_2$、$\\mathbf{e}_{2y} = [-e_{2x,y},\\ e_{2x,x}]^{\\mathrm{T}}$），同理求得铰链$E$的闭式坐标",
    1,
)
sec_11_12 = sec_11_12.replace(
    "进一步对式(1-10)与式(1-11)关于$\\varphi_2$求二阶导数",
    "进一步对式(1-10)与式(1-11)关于$\\varphi_2$再求一阶导数（即对位置闭环方程(1-4)与(1-5)求二阶导数）",
    1,
)
sec_11_12 = sec_11_12.replace(
    "以及匀速曲柄输入（$\\dot{\\tilde{\\omega}}_2 = 0$）下的机身瞬时水平加速度$a_x$分别满足：",
    "以及匀速曲柄输入（$\\mathrm{d}\\tilde{\\omega}_2/\\mathrm{d}t = 0$）下的机身瞬时水平加速度$a_x$分别满足：",
    1,
)
sec_11_12 = sec_11_12.replace(
    "刚性平地上任意瞬时由足端最低点对应机械腿$m^*(\\tilde{\\varphi}_2)$主导承载与推进：",
    "刚性平地上任意瞬时由足底最低接触点纵坐标$y_{c,m}(\\tilde{\\varphi}_2)$（点接触足端退化为$y_{F,m}$）对应机械腿$m^*(\\tilde{\\varphi}_2)$主导承载与推进：",
    1,
)
sec_11_12 = sec_11_12.replace(
    "导致水平速度波动率$\\delta_v$高达40.9%；",
    "导致实装三维圆弧足端装配基线的水平速度波动率$\\delta_v$高达40.9%（垂向起伏5.67mm、标称腿长260mm、Adams滚动步距0.323m/r；下文表2与1.2.4节简化刚性点足解析代理模型$l_{DF}=183.5\\text{mm}$、$\\gamma_F=38.5^\\circ$对应$\\delta_v=40.07\\%$、$\\Delta y=5.87\\text{mm}$，专用于雅可比奇异度、敏感度与15×15铰链分载闭式基准校核）；",
    1,
)
sec_11_12 = sec_11_12.replace(
    "最大数值残差分别仅为$4.39 \\times 10^{-14}\\text{mm}$与$5.78 \\times 10^{-14}\\text{mm}$；解析一阶雅可比与中心差分最大偏差为$5.19 \\times 10^{-10}$",
    "最大数值残差均低于$5.2 \\times 10^{-14}\\text{mm}$（分别约$4.55 \\times 10^{-14}\\text{mm}$与$5.17 \\times 10^{-14}\\text{mm}$）；解析一阶雅可比与中心差分最大偏差为$6.14 \\times 10^{-10}$",
    1,
)
sec_11_12 = sec_11_12.replace(
    "    y_stack = np.vstack([np.roll(y_arr, k * q) for k in range(4)])\n"
    "    sx_stack = np.vstack([np.roll(sx_arr, k * q) for k in range(4)])",
    "    y_stack = np.vstack([np.roll(y_arr, -k * q) for k in range(4)])\n"
    "    sx_stack = np.vstack([np.roll(sx_arr, -k * q) for k in range(4)])",
    1,
)
sec_11_12 = sec_11_12.replace(
    '    return {\n        "F": F, "psi": psi, "dth3": dth3, "dth4": dth4, "dth5": dth5, "dpsi": dpsi,\n        "sx": float(dF[0]), "ax_coeff": float(-ddF[0]),\n        "cond1": float(np.linalg.cond(J1)), "cond2": float(np.linalg.cond(J2)),\n    }',
    '    return {\n        "O1": O1, "O2": O2, "A": A, "B": B, "C": C, "D": D, "E": E, "F": F,\n        "psi": psi, "dth3": dth3, "dth4": dth4, "dth5": dth5, "dpsi": dpsi,\n        "dF_dphi_mm": dF, "sx": float(dF[0]), "ax_coeff": float(-ddF[0]),\n        "cond1": float(np.linalg.cond(J1)), "cond2": float(np.linalg.cond(J2)),\n    }',
    1,
)

# 1.3 fixes (Auditors 1, 3, 4, 6)
sec_13 = remap_nums(sec_13, "图", FIG_MAP)
sec_13 = remap_nums(sec_13, "表", TBL_MAP)
sec_13 = remap_eqs(sec_13, EQ_MAP)
sec_13 = sec_13.replace(
    "（主动轮G1与从动轮G2，啮合节曲线原理如图8所示）[1,2]。外啮合共轭非圆齿轮副",
    "（主动轮G1与从动轮G2，轴心记为$O_m$、$O_f$，啮合节曲线原理如图8所示）[1,2,15]。外啮合共轭非圆齿轮副",
    1,
)
sec_13 = sec_13.replace(
    "具体反求合成遵循“从动域恒速构造—整周封闭归一化—正向积分与单调逆映射”三步闭合算法。首先，在从动曲柄前行转角域$\\tilde{\\varphi}_2 \\in [0,2\\pi)$内，令四足交错主导支撑相底盘前进速度维持恒定目标值$v_0$，即$\\tilde{s}_{x,\\text{4leg}}(\\tilde{\\varphi}_2)\\,\\tilde{\\omega}_2 = v_0$，由此确定与$\\tilde{s}_{x,\\text{4leg}}(\\tilde{\\varphi}_2)$成正比的未归一化期望传动比$\\hat{i}_{12}(\\tilde{\\varphi}_2)$。为保证非圆齿轮副整周连续封闭啮合并维持整周平均总传动比严格为1:1，需引入封闭归一化常数$k_0$，使从动轮旋转一整周$2\\pi$时主动轮亦恰好转过$2\\pi$：\n\n$$\ni_{12}(\\tilde{\\varphi}_2) = k_0\\,\\tilde{s}_{x,\\text{4leg}}(\\tilde{\\varphi}_2), \\qquad\nk_0 = \\frac{2\\pi}{\\displaystyle\\int_{0}^{2\\pi} \\tilde{s}_{x,\\text{4leg}}(\\tau)\\,\\mathrm{d}\\tau}\n\\tag{1-24}\n$$",
    "具体反求合成遵循“单轴双腿$\\pi$周期分段恒速构造—封闭归一化—正向积分与单调逆映射”三步闭合算法。单根曲柄驱动轴仅对称固连2套相位差为$180^\\circ$的闭链腿足（同组前、后两根曲柄轴再彼此错相$90^\\circ$以构成四足连续支撑），因此单对非圆齿轮只需在其本轴两段$90^\\circ$主导支撑扇区$\\Omega_{\\text{st},2\\text{leg}}$（周期$\\pi$）内令$\\tilde{s}_x(\\tilde{\\varphi}_2)\\,\\tilde{\\omega}_2 = v_0$，而在互补两段$90^\\circ$回摆扇区（此时另一错相$90^\\circ$曲柄轴主导支撑）内构造光顺$\\pi$周期回摆过渡传动比$i_{\\text{sw}}(\\tilde{\\varphi}_2)$，并引入封闭归一化常数$k_0$使每半周$\\pi$内主、从动轮转角严格相等（整周平均总速比严格为1:1、自然形成2阶$180^\\circ$中心对称齿廓）：\n\n$$\ni_{12}(\\tilde{\\varphi}_2) = \\begin{cases} k_0\\,\\tilde{s}_x(\\tilde{\\varphi}_2), & \\tilde{\\varphi}_2 \\in \\Omega_{\\text{st},2\\text{leg}} \\\\ i_{\\text{sw}}(\\tilde{\\varphi}_2), & \\tilde{\\varphi}_2 \\in [0,2\\pi)\\setminus\\Omega_{\\text{st},2\\text{leg}} \\end{cases}, \\qquad\n\\int_{0}^{\\pi} i_{12}(\\tau)\\,\\mathrm{d}\\tau = \\pi\n\\tag{1-24}\n$$",
    1,
)
sec_13 = sec_13.replace(
    "其唯一单调逆函数$\\tilde{\\varphi}_2(\\varphi_1)$及主动轮域内的周向封闭条件分别满足：",
    "其唯一单调逆函数$\\tilde{\\varphi}_2(\\varphi_1)$及主动轮域内的周向封闭条件分别满足（下文在不致混淆处将经逆映射后的主动域复合传动比$i_{12}(\\tilde{\\varphi}_2(\\varphi_1))$仍简记为$i_{12}(\\varphi_1)$）：",
    1,
)
sec_13 = sec_13.replace(
    "图9 非圆齿轮变速分流传动箱内部三轴透视装配图",
    "图9 非圆齿轮变速分流传动箱内部三轴透视架构示意图（早期仿生镂空三维构型；实装机加主动轮G1与从动轮G2齿廓及朝向严格以图10、图14与表15图纸为准）",
    1,
)
sec_13 = sec_13.replace(
    "同时任一齿轮的内凹段曲率半径绝对值必须严格大于与之配对啮合齿面的外凸曲率半径，确保啮合无曲率干涉：",
    "同时依据欧拉—萨伐里恒等式，定中心距纯滚动共轭节曲线天然满足$|\\rho_{\\text{内凹}}| > \\rho_{\\text{配对外凸}}$，内凹段实际生效的工艺下界为齿顶等距偏置不自交约束$|\\rho_{\\text{内凹}}| > h_a$：",
    1,
)
sec_13 = sec_13.replace(
    "其与基准压力角$\\alpha_0 = 20^\\circ$共同决定非圆齿轮副的瞬时啮合压力角与许用传力上限：",
    "其与基准压力角$\\alpha_0 = 20^\\circ$共同决定非圆齿轮副的瞬时工作压力角$\\alpha_w = \\alpha_0 + |\\frac{\\pi}{2} - \\mu_g|$与许用传力上限$\\alpha_{\\text{allow}}$（连续重载非圆齿轮常规取$\\alpha_{\\text{allow}} = 45^\\circ$至$55^\\circ$；本设计2阶极值处最大切线角偏离$42.1^\\circ$落在对应曲柄轴的低载回摆扇区，支撑重载段仍保持良好传力角）：",
    1,
)
sec_13 = sec_13.replace("实装异形足端轮廓弧长102.49mm", "实装异形足端外廓跨距102.49mm", 1)
sec_13 = sec_13.replace("基于式(1-24)至式(1-32)，编写了2阶共轭非圆齿轮", "基于式(1-24)至式(1-31)，编写了2阶共轭非圆齿轮", 1)
sec_13 = sec_13.replace(
    "def invert_gear_ratio_to_phi1(phi2_grid: np.ndarray,\n"
    "                              sx_4leg: np.ndarray) -> tuple:\n"
    '    """在从动域按恒速条件反求归一化传动比，并经正向积分与逆插值映射至主动轮等距周期网格（式(1-24)、式(1-25)）。"""\n'
    "    n = len(phi2_grid)\n"
    "    dphi = float(phi2_grid[1] - phi2_grid[0])\n"
    '    assert abs(phi2_grid[-1] + dphi - 2.0 * math.pi) < 1e-6, "须采用[0, 2pi)等距周期网格"\n\n'
    "    # 封闭归一化常数 k0，确保从动轮转过2pi时主动轮精确转过2pi\n"
    "    k0 = (2.0 * math.pi) / float(np.sum(sx_4leg) * dphi)\n"
    "    i12_phi2 = k0 * sx_4leg",
    "def invert_gear_ratio_to_phi1(phi2_grid: np.ndarray,\n"
    "                              i_des_phi2: np.ndarray) -> tuple:\n"
    '    """在从动域对单轴双腿 pi 周期期望传动比做封闭归一化，并逆映射至主动轮等距网格（式(1-24)、(1-25)）。"""\n'
    "    n = len(phi2_grid)\n"
    "    dphi = float(phi2_grid[1] - phi2_grid[0])\n"
    '    assert abs(phi2_grid[-1] + dphi - 2.0 * math.pi) < 1e-6, "须采用[0, 2pi)周期网格"\n\n'
    "    # 封闭归一化常数 k0，确保每半周 pi 与整周 2pi 严格封闭（输入须保持 float64 精度）\n"
    "    k0 = (2.0 * math.pi) / float(np.sum(i_des_phi2) * dphi)\n"
    "    i12_phi2 = k0 * i_des_phi2",
    1,
)
sec_13 = sec_13.replace(
    "| 节曲线极径范围 | 39.18mm～58.79mm | 41.21mm～60.82mm | $r_1+r_2\\equiv 100.0\\text{mm}$，2阶180°中心对称 |\n"
    "| 瞬时传动比与相对角速 | $i_{12}\\in[0.701,\\ 1.552]$ | $\\tilde{\\omega}_2/\\omega_1\\in[0.644,\\ 1.426]$ | 整周平均速比严格1:1，封闭误差$<10^{-14}\\text{rad}$ |",
    "| 节曲线极径范围（12阶傅里叶光顺） | 39.14mm～58.46mm | 41.54mm～60.86mm | $r_1+r_2\\equiv 100.0\\text{mm}$，2阶180°中心对称 |\n"
    "| 瞬时传动比与相对角速 | $i_{12}\\in[0.711,\\ 1.555]$ | $\\tilde{\\omega}_2/\\omega_1\\in[0.643,\\ 1.408]$ | 整周平均速比严格1:1，封闭误差$<10^{-14}\\text{rad}$ |",
    1,
)
sec_13 = sec_13.replace("72.6%", "72.7%")
sec_13 = sec_13.replace("固联", "固连")

# 1.4 fixes (Auditors 2, 7, 8)
sec_14 = remap_nums(sec_14, "图", FIG_MAP)
sec_14 = remap_nums(sec_14, "表", TBL_MAP)
sec_14 = remap_eqs(sec_14, EQ_MAP)
sec_14 = sec_14.replace(
    "设整机多体系统由$N_b = 87$个底盘活动刚体（含前驱动车体、后驱动车体、中间俯仰连接框架、前与后俯仰滑块及16套闭链腿足构件，空载总质量$M = 33.37\\text{kg}$，精确值$33.3659\\text{kg}$；另含1个经固定副固联于大地的地形刚体）构成",
    "设整机多体系统由$N_b = 88$个非大地刚体（含87个底盘活动刚体——前驱动车体、后驱动车体、中间俯仰连接框架、前与后俯仰滑块及16套闭链腿足构件，空载总质量$M = 33.37\\text{kg}$，精确值$33.3659\\text{kg}$——以及1个经固定副固连于大地的地形刚体PART/88）构成",
    1,
)
sec_14 = sec_14.replace("由带拉格朗日乘子的第一类拉格朗日方程", "由带拉格朗日乘子的第一类拉格朗日方程[17]", 1)
sec_14 = sec_14.replace(
    "非线性赫兹弹性恢复与三次多项式平滑阻尼相耦合的IMPACT接触力学模型",
    "借鉴Hunt–Crossley零穿透零阻尼思想的MSC Adams IMPACT非线性赫兹碰撞接触力学模型[16]",
    1,
)
sec_14 = sec_14.replace(
    "以法向穿透深度$\\delta = x_1 - x$及其时间导数$\\dot{\\delta} = -\\dot{x}$（以向实体内部压缩穿透为正）为状态变量",
    "以三维实体几何引擎计算的法向穿透深度$\\delta = x_1 - x$（$x_1$为接触触发临界间距、$x$为瞬时法向间距）及其时间导数$\\dot{\\delta} = -\\dot{x}$（以向实体内部压缩穿透为正）为状态变量",
    1,
)
sec_14 = sec_14.replace("黄金标定", "基准标定")
sec_14 = sec_14.replace("完整跑满目标仿真时长", "完整运行至目标仿真终止时刻")
sec_14 = sec_14.replace("粘附", "黏附").replace("粘滞", "黏滞")
sec_14 = sec_14.replace(
    "! 对应 JOINT/107,108,103,104 的实装标记点对 (I,J) = (407,408),(409,410),(399,400),(401,402)",
    "! 驱动组1（后体+X侧，PART/4，MOTION/1-4）对应 JOINT/107,108,103,104\n"
    "! 实装标记点对 (I,J) = (407,408),(409,410),(399,400),(401,402)",
    1,
)
sec_14 = sec_14.replace(
    "VARIABLE/101\n, FUNCTION = WZ(407,408,408)*MOTION(1,0,8,408) + WZ(409,410,410)*MOTION(2,0,8,410) &\n             + WZ(399,400,400)*MOTION(3,0,8,400) + WZ(401,402,402)*MOTION(4,0,8,402)",
    "VARIABLE/101\n, FUNCTION = WZ(407,408,408)*MOTION(1,0,8,408)\n,          + WZ(409,410,410)*MOTION(2,0,8,410)\n,          + WZ(399,400,400)*MOTION(3,0,8,400)\n,          + WZ(401,402,402)*MOTION(4,0,8,402)",
    1,
)
sec_14 = sec_14.replace("| 平均前进速度$V_i$（m/s） |", "| 平均前进速度$V$（m/s） |", 1)
sec_14 = sec_14.replace(
    "准静态受力平衡：设整机总质心沿坡面法向投影点",
    "准静态受力平衡（驱动持续效能第三边界通过下文表10与图22多体动力学扭矩与推杆轴力时程定量校验）：设整机总质心沿坡面法向投影点",
    1,
)

# 1.5 fixes (Auditors 1, 7)
sec_15 = sec_15.replace("## 1.5 极端复合载荷传力与弹性静力畸变能屈服校核", "## 1.5 极端复合载荷传力、轴系疲劳与公差链统计分析", 1)
sec_15 = remap_nums(sec_15, "图", FIG_MAP)
sec_15 = remap_nums(sec_15, "表", TBL_MAP)
sec_15 = remap_eqs(sec_15, EQ_MAP)
sec_15 = sec_15.replace("| 驱动侧板 | 2A12铝合金 | 275 | 25.3 | 0.029 | 10.85 |", "| 驱动侧板 | 2A12铝合金 | 275 | 25.34 | 0.029 | 10.85 |", 1)
sec_15 = sec_15.replace("最大等效应力仅25.3MPa", "最大等效应力仅25.34MPa", 1)
sec_15 = sec_15.replace("304不锈钢驱动曲柄在Φ12键槽轴孔固支", "304不锈钢驱动曲柄在$\\Phi 12$键槽轴孔固支", 1)

# 1.7 fixes (old 1.6 -> 1.7; Auditors 1, 4, 5, 7)
sec_17 = sec_17.replace("## 1.6 ", "## 1.7 ")
sec_17 = sec_17.replace("### 1.6.", "### 1.7.")
sec_17 = sec_17.replace("第1.6.", "第1.7.")
sec_17 = remap_nums(sec_17, "图", FIG_MAP)
sec_17 = remap_nums(sec_17, "表", TBL_MAP)
sec_17 = remap_eqs(sec_17, EQ_MAP)
sec_17 = sec_17.replace("小半径原地转向[6,8]", "小半径原地转向[6]", 1)
sec_17 = sec_17.replace("72.6%", "72.7%")
sec_17 = sec_17.replace(
    "在主循环固定5ms周期（$\\Delta t_k = 5000\\mu\\text{s}$）下",
    "在主循环名义5ms延时节拍（离线仿真固定步长$\\Delta t_k = 5000\\mu\\text{s}$）下",
    1,
)
sec_17 = sec_17.replace(
    "课题组同步研制并完成编译烧录与逐位离散仿真验证了两套固件程序：主用安全控制固件（FW=0.4.0，源文件esp32_control/src/main.cpp，采用14位LEDC输出、四级信号调理与三态安全状态机）与RMT硬件直通标定固件（FW=SIMPLE-0.5，源文件esp32_control_simple/src/main.cpp，采用ESP32-S3专用RMT外设80MHz时钟80分频实现精确1μs/tick单脉冲硬件转发、5s定宽FIX测试及非阻塞UART底层FIFO写入）。",
    "课题组同步研制了两套固件程序：主用安全控制固件（FW=0.4.0，源文件esp32_control/src/main.cpp，采用14位LEDC输出、四级信号调理与三态安全状态机，已完成板级编译烧录通电核验与8场景逐位离散仿真验证）与RMT硬件直通标定固件（FW=SIMPLE-0.5，源文件esp32_control_simple/src/main.cpp，系在已完成板级编译烧录、具备2路共享RMT 1μs直通与5s定宽FIX测试的SIMPLE-0.4基础上，升级为4路独立RMT发送通道、全非阻塞trySend与uart_tx_chars硬件FIFO排空及6通道定点PWM遥测而成，实机示波器与空载联调验证已列入后续台架排期）。",
    1,
)
sec_17 = sec_17.replace(
    "以下完整列出已完成编译烧录与逐位离散仿真验证的ESP32-S3主用安全控制固件（FW=0.4.0）四段核心C++源码，以及RMT硬件透传标定固件（FW=SIMPLE-0.5）核心非阻塞转发与串口排空源码：",
    "以下列出已完成板级烧录核验与逐位离散仿真验证的主用安全控制固件（FW=0.4.0）四段核心C++源码，以及RMT硬件透传标定固件（FW=SIMPLE-0.5）核心非阻塞转发与串口排空源码：",
    1,
)
sec_17 = sec_17.replace(
    "| 8. 射频失联100ms保护 | 5.200s切断接收机帧流（末有效帧5.190s） | 失联达100ms立即回中并重锁 | 于5.290s瞬时回中并转LOCKED | 通过 |",
    "| 8. 脉冲断流100ms保护 | 5.200s切断接收机脉冲帧流（末有效帧5.190s） | 断流达100ms立即回中并重锁 | 于5.290s瞬时回中并转LOCKED | 通过 |",
    1,
)
sec_17 = sec_17.replace(
    "5.200s射频链路切断后（图33(a)输入曲线随之断链无脉冲，最后有效双通道帧时刻为5.190s），控制器于5.290s（严格等于100ms超时阈值）立即将四路输出复位至标定停机中位并重新锁定至LOCKED态，即使后续射频恢复亦须重新执行完整解锁流程，从软硬件机制上杜绝了失控续跑风险。",
    "5.200s接收机脉冲帧流切断后（对应线缆脱落或接收机掉电故障，图33(a)输入曲线随之断链无脉冲，最后有效双通道帧时刻为5.190s），控制器于5.290s（严格等于100ms超时阈值）立即将四路输出复位至标定停机中位并重新锁定至LOCKED态，信号恢复后仍须重新执行完整解锁流程。需严守实机硬件边界说明：台架实测表明，实装MC7RE-V2接收机在遥控器直接关机断联时并不会中断PWM帧流，而是跳回并持续输出14ms中位帧（1498μs至1499μs），此时由双路回中旁路触发零延迟停机而非NO_PULSE重锁；若需实现遥控关机后强制重锁，须在后续定型阶段引入SBUS失联标志位或上位机心跳监控。",
    1,
)
# Trim decorative 20-'=' C++ comment banners in sec_17 to fit single line inside 14.6cm code box
sec_17 = sec_17.replace("// ==================== ", "// --- ").replace(" ====================", " ---")

# Load all 9 newly edited modules
def load_part(name: str) -> str:
    txt = (TMP / name).read_text(encoding="utf-8").strip()
    txt = txt.replace("彻底超越", "完全超越").replace("彻底解耦", "完全解耦").replace("彻底", "完全")
    return txt

p_intro = load_part("part_intro.md")
p_12ext = load_part("part_12_ext.md")
p_13ext = load_part("part_13_ext.md")
p_14ext = load_part("part_14_ext.md")
p_15ext = load_part("part_15_ext.md")
p_16new = load_part("part_16_new.md")
p_17ext = remap_eqs(load_part("part_17_ext.md"), {k: k - 1 for k in range(69, 80)})
p_18new = remap_eqs(load_part("part_18_new.md"), {k: k - 1 for k in range(69, 80)})
p_concl = load_part("part_concl_refs.md")

# Prose-only cleanups (NEVER touches code blocks or $...$ math!)
PROSE_CLEANUPS = [
    ("表6（原表4）", "表6"),
    ("表8（原表5）", "表8"),
    ("静/逆动力学", "静力学与逆动力学"),
    ("前左/前右", "前左与前右"),
    ("模式I/II", "模式I与模式II"),
    ("滤波/状态机", "滤波与状态机"),
    ("铭牌/图纸", "铭牌与图纸"),
    ("脉宽/占空比/频率", "脉宽、占空比与频率"),
    ("Pass/Fix/Neutral", "Pass、Fix与Neutral"),
    ("钢套/键长", "钢套与键长"),
    ("A/B类", "A类与B类"),
    ("6h/40km", "6h与40km"),
    ("40km/6h", "40km与6h"),
    ("130mm/150mm", "130mm与150mm"),
    ("130/260mm", "130mm与260mm"),
    ("150/160/170/180/190/200mm", "150mm至200mm"),
    ("150.5 / 150.8", "150.5与150.8"),
    ("160.5 / 160.8", "160.5与160.8"),
    ("170.5 / 170.8", "170.5与170.8"),
    ("180.9 / 10.3", "180.9与10.3"),
    ("182.1 / 10.3", "182.1与10.3"),
    ("184.7 / 10.4", "184.7与10.4"),
    ("189.9 / 10.7", "189.9与10.7"),
    ("0.4 / 0.8", "0.4与0.8"),
    ("150.5～200.5 / 150.8～200.8", "150.5～200.5与150.8～200.8"),
    ("205.5 / 205.8", "205.5与205.8"),
    ("206.8 / 207.1", "206.8与207.1"),
    ("218.5 / 11.8", "218.5与11.8"),
    ("221.3 / 11.9", "221.3与11.9"),
    ("0.2 / 0.9", "0.2与0.9"),
    ("前/后车体终态抬升", "前与后车体终态抬升"),
    ("15/15/7mm", "15mm、15mm与7mm"),
    ("电机/PLF060A减速器/120A电调/SXTL推杆", "电机、PLF060A减速器、120A电调与SXTL推杆"),
    ("实频/解锁", "实频与解锁"),
    ("STOP/MIN/MAX/INV", "STOP、MIN、MAX与INV"),
    ("FIX L/R", "FIX L或R"),
    ("CH2/CH4", "CH2与CH4"),
    ("TEST <1-4> <us>", "TEST通道与脉宽指令"),
    ("SET <1-4> STOP、MIN、MAX与INV <val>", "SET通道参数配置指令"),
    ("FIX <1100-1900>", "FIX双侧定宽指令（1100μs至1900μs）"),
    ("FIX L或R <1100-1900>", "FIX单侧定宽指令（1100μs至1900μs）"),
    ("1m/30m", "1m与30m"),
]

parts_cleaned = [
    apply_prose_replacements(p, PROSE_CLEANUPS)
    for p in [p_intro, sec_11_12, p_12ext, sec_13, p_13ext, sec_14, p_14ext, sec_15, p_15ext, p_16new, sec_17, p_17ext, p_18new, p_concl]
]

full_md = "\n\n".join([
    parts_cleaned[0],
    "---",
    parts_cleaned[1],
    parts_cleaned[2],
    parts_cleaned[3],
    parts_cleaned[4],
    parts_cleaned[5],
    parts_cleaned[6],
    parts_cleaned[7],
    parts_cleaned[8],
    parts_cleaned[9],
    parts_cleaned[10],
    parts_cleaned[11],
    parts_cleaned[12],
    "---",
    parts_cleaned[13],
]) + "\n"


# ---- GB/T 7714-2015 Strict Sequential Reference Renumbering ([1]..[18] in order of first appearance!) ----
def renumber_references_gbt(md_text: str) -> str:
    body, sep, refs_sec = md_text.partition("\n# 参考文献\n")
    assert sep, "未找到 # 参考文献 分节"

    # Parse existing reference entries
    ref_map: dict[int, str] = {}
    for ln in refs_sec.splitlines():
        m = re.match(r"^\[(\d+)\]\s+(.+)$", ln.strip())
        if m:
            ref_map[int(m.group(1))] = m.group(2).strip()

    # Scan body prose (excluding code blocks & display math) for citation first-appearance order
    order: list[int] = []
    seen: set[int] = set()
    cite_pat = re.compile(r"\[(\d+(?:[,–-]\d+)*)\]")

    def parse_cite_nums(tok: str) -> list[int]:
        nums = []
        for part in tok.split(","):
            if "–" in part or "-" in part:
                a, b = re.split(r"[–-]", part)
                nums.extend(range(int(a), int(b) + 1))
            else:
                nums.append(int(part))
        return nums

    def format_cite_nums(nums: list[int]) -> str:
        nums = sorted(set(nums))
        groups = []
        s = e = nums[0]
        for x in nums[1:]:
            if x == e + 1:
                e = x
            else:
                groups.append((s, e))
                s = e = x
        groups.append((s, e))
        parts = []
        for a, b in groups:
            if b - a >= 2:
                parts.append(f"{a}–{b}")
            elif b - a == 1:
                parts.append(f"{a},{b}")
            else:
                parts.append(f"{a}")
        return "[" + ",".join(parts) + "]"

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
        for cm in cite_pat.finditer(prose):
            for num in parse_cite_nums(cm.group(1)):
                if num in ref_map and num not in seen:
                    seen.add(num)
                    order.append(num)

    # Append any uncited just in case (should be empty!)
    for num in sorted(ref_map):
        if num not in seen:
            order.append(num)

    old_to_new = {old: idx for idx, old in enumerate(order, 1)}
    print("GB/T 7714-2015 sequential ref permutation (old -> new):", old_to_new)

    # Rewrite citations in body prose (outside code & math)
    new_body_lines = []
    in_code = False
    in_math = False
    for ln in body.splitlines():
        s = ln.strip()
        if s.startswith("```"):
            in_code = not in_code
            new_body_lines.append(ln)
            continue
        if in_code:
            new_body_lines.append(ln)
            continue
        if s == "$$":
            in_math = not in_math
            new_body_lines.append(ln)
            continue
        if in_math:
            new_body_lines.append(ln)
            continue
        tokens = re.split(r"(\$[^$\n]+\$)", ln)
        for ti in range(0, len(tokens), 2):
            def _repl(m):
                orig_nums = parse_cite_nums(m.group(1))
                if all(x in old_to_new for x in orig_nums):
                    return format_cite_nums([old_to_new[x] for x in orig_nums])
                return m.group(0)
            tokens[ti] = cite_pat.sub(_repl, tokens[ti])
        new_body_lines.append("".join(tokens))

    new_refs_lines = ["", "# 参考文献", ""]
    for new_idx, old_idx in enumerate(order, 1):
        new_refs_lines.append(f"[{new_idx}] {ref_map[old_idx]}")
        new_refs_lines.append("")

    return "\n".join(new_body_lines).rstrip() + "\n" + "\n".join(new_refs_lines).rstrip() + "\n"


full_md = renumber_references_gbt(full_md)
MD_OUT.write_text(full_md, encoding="utf-8", newline="\n")
print(f"Assembled audited pure-chassis MD -> {MD_OUT}")
print(f"Total bytes: {len(full_md.encode('utf-8')):,}, Total lines: {len(full_md.splitlines()):,}")
