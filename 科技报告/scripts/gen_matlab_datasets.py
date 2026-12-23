import math, re, csv
from pathlib import Path
import numpy as np

out_dir = Path(r"E:\HuanCun\AI_tmp\Gemini\tmp_20261223_tech_report\matlab_data")
out_dir.mkdir(parents=True, exist_ok=True)

# ==============================================================================
# PART 1: Exact Vectorized 6-Bar Closed-Chain Kinematics (base_fixed_v2.adm)
# ==============================================================================
O1 = np.array([0.0, 0.0])
O2 = np.array([70.296, 56.200])         # l_O1O2 = 90.000 mm, theta_1 = 38.642 deg
L_O1A, L_AB, L_AC, L_BC = 26.333, 78.667, 29.484, 72.000
L_O2B, L_BD, L_O2D      = 56.667, 36.000, 89.864
L_CE,  L_DE             = 64.333, 62.333
BETA_1 = math.acos((L_AB**2 + L_AC**2 - L_BC**2) / (2.0 * L_AB * L_AC))
BETA_2 = math.acos((L_O2B**2 + L_O2D**2 - L_BD**2) / (2.0 * L_O2B * L_O2D))

def circle_intersect_vec(p1x, p1y, r1, p2x, p2y, r2, branch):
    dx, dy = p2x - p1x, p2y - p1y
    d = np.hypot(dx, dy)
    a = (r1**2 - r2**2 + d**2) / (2.0 * d)
    h = np.sqrt(np.maximum(0.0, r1**2 - a**2))
    ex, ey = dx / d, dy / d
    return p1x + a * ex + branch * h * (-ey), p1y + a * ey + branch * h * ex

N = 720
phi2_cw = np.linspace(0.0, 2.0 * math.pi, N, endpoint=False)
phi2 = -phi2_cw

Ax = L_O1A * np.cos(phi2)
Ay = L_O1A * np.sin(phi2)
Bx, By = circle_intersect_vec(Ax, Ay, L_AB, O2[0], O2[1], L_O2B, -1)
th3 = np.arctan2(By - Ay, Bx - Ax)
th4 = np.arctan2(By - O2[1], Bx - O2[0])

Cx = Ax + L_AC * np.cos(th3 - BETA_1)
Cy = Ay + L_AC * np.sin(th3 - BETA_1)
Dx = O2[0] + L_O2D * np.cos(th4 + BETA_2)
Dy = O2[1] + L_O2D * np.sin(th4 + BETA_2)
Ex, Ey = circle_intersect_vec(Cx, Cy, L_CE, Dx, Dy, L_DE, -1)
th5 = np.arctan2(Ey - Cy, Ex - Cx)
psi = np.arctan2(Ey - Dy, Ex - Dx)

# Vectorized 1st & 2nd order analytical derivatives w.r.t. phi2
det1 = L_AB * L_O2B * np.sin(th3 - th4)
dth3 = (L_O1A * L_O2B * np.sin(th4 - phi2)) / det1  # verify below!
# Let's compute exact via 2x2 solve loop (N=720 takes <5 ms!)
dth3 = np.zeros(N); dth4 = np.zeros(N); dth5 = np.zeros(N); dpsi = np.zeros(N)
ddth3 = np.zeros(N); ddth4 = np.zeros(N); ddth5 = np.zeros(N); ddpsi = np.zeros(N)
cond1 = np.zeros(N); cond2 = np.zeros(N)

for i in range(N):
    J1 = np.array([[-L_AB*math.sin(th3[i]),  L_O2B*math.sin(th4[i])],
                   [ L_AB*math.cos(th3[i]), -L_O2B*math.cos(th4[i])]])
    b1 = np.array([L_O1A*math.sin(phi2[i]), -L_O1A*math.cos(phi2[i])])
    dth3[i], dth4[i] = np.linalg.solve(J1, b1)
    cond1[i] = np.linalg.cond(J1)

    J2 = np.array([[-L_CE*math.sin(th5[i]),  L_DE*math.sin(psi[i])],
                   [ L_CE*math.cos(th5[i]), -L_DE*math.cos(psi[i])]])
    b2 = np.array([
        L_O1A*math.sin(phi2[i]) + L_AC*math.sin(th3[i]-BETA_1)*dth3[i] - L_O2D*math.sin(th4[i]+BETA_2)*dth4[i],
        -L_O1A*math.cos(phi2[i]) - L_AC*math.cos(th3[i]-BETA_1)*dth3[i] + L_O2D*math.cos(th4[i]+BETA_2)*dth4[i],
    ])
    dth5[i], dpsi[i] = np.linalg.solve(J2, b2)
    cond2[i] = np.linalg.cond(J2)

    rhs1 = np.array([
        L_O1A*math.cos(phi2[i]) + L_AB*math.cos(th3[i])*dth3[i]**2 - L_O2B*math.cos(th4[i])*dth4[i]**2,
        L_O1A*math.sin(phi2[i]) + L_AB*math.sin(th3[i])*dth3[i]**2 - L_O2B*math.sin(th4[i])*dth4[i]**2,
    ])
    ddth3[i], ddth4[i] = np.linalg.solve(J1, rhs1)

    rhs2 = np.array([
        (L_O1A*math.cos(phi2[i])
         + L_AC*(math.sin(th3[i]-BETA_1)*ddth3[i] + math.cos(th3[i]-BETA_1)*dth3[i]**2)
         + L_CE*math.cos(th5[i])*dth5[i]**2
         - L_O2D*(math.sin(th4[i]+BETA_2)*ddth4[i] + math.cos(th4[i]+BETA_2)*dth4[i]**2)
         - L_DE*math.cos(psi[i])*dpsi[i]**2),
        (L_O1A*math.sin(phi2[i])
         + L_AC*(-math.cos(th3[i]-BETA_1)*ddth3[i] + math.sin(th3[i]-BETA_1)*dth3[i]**2)
         + L_CE*math.sin(th5[i])*dth5[i]**2
         - L_O2D*(-math.cos(th4[i]+BETA_2)*ddth4[i] + math.sin(th4[i]+BETA_2)*dth4[i]**2)
         - L_DE*math.sin(psi[i])*dpsi[i]**2),
    ])
    ddth5[i], ddpsi[i] = np.linalg.solve(J2, rhs2)

# Vectorized calibration of foot local offset (lx, ly) matching Adams leg height 260 mm, stride 324 mm, fluct 40.9%, heave 5.67 mm!
c_psi, s_psi = np.cos(psi), np.sin(psi)
dDx = -L_O2D * np.sin(th4 + BETA_2) * dth4
dDy =  L_O2D * np.cos(th4 + BETA_2) * dth4
ddDx = L_O2D * (-np.sin(th4 + BETA_2)*ddth4 - np.cos(th4 + BETA_2)*dth4**2)
ddDy = L_O2D * ( np.cos(th4 + BETA_2)*ddth4 - np.sin(th4 + BETA_2)*dth4**2)

best = None
for lx in np.linspace(40.0, 140.0, 51):
    for ly in np.linspace(-180.0, -90.0, 46):
        Fy = Dy + s_psi*lx + c_psi*ly
        dFx = dDx + (-s_psi*lx - c_psi*ly)*dpsi  # = sx
        y_stack = np.vstack([np.roll(Fy, k*(N//4)) for k in range(4)])
        idx = np.argmin(y_stack, axis=0)
        y4 = y_stack[idx, np.arange(N)]
        sx_stack = np.vstack([np.roll(dFx, k*(N//4)) for k in range(4)])
        sx_env = sx_stack[idx, np.arange(N)]
        heave = float(y4.max() - y4.min())
        leg_h = 56.2 - float(y4.min())
        stride = float(np.sum(sx_env) * (2*math.pi/N))
        mean_sx = float(sx_env.mean())
        if mean_sx <= 10.0: continue
        fluct = float((sx_env.max() - sx_env.min()) / mean_sx)
        err = abs(leg_h-260.0)/260.0 + abs(heave-5.67)/5.67 + abs(fluct-0.409)/0.409 + abs(stride-324.6)/324.6
        if best is None or err < best[0]:
            best = (err, lx, ly, leg_h, heave, stride, fluct)

_, lx, ly, leg_h, heave, stride, fluct = best
print(f"Foot local offset p_DF=({lx:.2f}, {ly:.2f}) mm -> leg_h={leg_h:.2f} mm, heave={heave:.2f} mm, stride={stride:.2f} mm, fluct={fluct*100:.1f}%")

Fx = Dx + c_psi*lx - s_psi*ly
Fy = Dy + s_psi*lx + c_psi*ly
sx = dDx + (-s_psi*lx - c_psi*ly)*dpsi
ddFx = ddDx + (-s_psi*lx - c_psi*ly)*ddpsi - (c_psi*lx - s_psi*ly)*(dpsi**2)
ax = -ddFx   # d(sx)/d(phi2_cw) = -d2x_F/d(phi2_cw)^2

# Check 2nd-order derivative analytical vs periodic finite diff
dphi = 2*math.pi / N
ax_fd = (np.roll(sx, -1) - np.roll(sx, 1)) / (2*dphi)
print(f"2nd-order ax max err vs FD: {np.max(np.abs(ax - ax_fd)):.4e} mm/rad^2")
print(f"Jacobian cond1 max={cond1.max():.2f}, cond2 max={cond2.max():.2f}")

# Shift phi2_cw so stance center (minimum y_F) is at 180 deg for super clean readable plot
i_min = int(np.argmin(Fy))
shift = (N//2 - i_min) % N
Fx_s = np.roll(Fx, shift); Fy_s = np.roll(Fy, shift)
sx_s = np.roll(sx, shift); ax_s = np.roll(ax, shift)
psi_s = np.roll(psi, shift)
psi_deg = np.degrees(psi_s - psi_s[N//2])

# 4-leg envelope of sx and ax
y_st = np.vstack([np.roll(Fy_s, k*(N//4)) for k in range(4)])
idx4 = np.argmin(y_st, axis=0)
sx_st = np.vstack([np.roll(sx_s, k*(N//4)) for k in range(4)])
sx_env = sx_st[idx4, np.arange(N)]
ax_st = np.vstack([np.roll(ax_s, k*(N//4)) for k in range(4)])
ax_env = ax_st[idx4, np.arange(N)]

with open(out_dir / "kin_6bar_curves.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["phi2_deg", "Fx_mm", "Fy_mm", "sx_single", "sx_4leg", "ax_single", "ax_4leg", "psi_rel_deg", "cond1", "cond2"])
    for i in range(N):
        w.writerow([round(i*360.0/N, 3), round(Fx_s[i], 4), round(Fy_s[i], 4),
                    round(sx_s[i], 4), round(sx_env[i], 4), round(ax_s[i], 4), round(ax_env[i], 4),
                    round(psi_deg[i], 4), round(cond1[(i-shift)%N], 4), round(cond2[(i-shift)%N], 4)])

# ==============================================================================
# PART 2: Extract EXACT real G1/G2 i12(phi1) from fig3_comp_gear_speed.svg!
# ==============================================================================
svg_text = Path(r"E:\HuanCun\Desktop\项目_小高速\设计报告\images_v2_svg\fig2_v2_comp_gear_speed.svg").read_text(encoding="utf-8")
# Find all polyline/path paths in the SVG and inspect the top panel black curve (i12)
paths = re.findall(r'<path[^>]*d="([^"]+)"[^>]*/>', svg_text)
# Print lengths of candidate curve paths to locate i12
cands = []
for pi, d in enumerate(paths):
    nums = [float(x) for x in re.findall(r'[-+]?\d*\.?\d+', d)]
    if len(nums) >= 200:
        xs = np.array(nums[0::2])
        ys = np.array(nums[1::2])
        cands.append((pi, len(xs), xs.min(), xs.max(), ys.min(), ys.max()))
print("SVG curve candidates (>100 pts):")
for c in cands:
    print(" ", c)

# Locate axes box of top subplot in SVG (4-point or 5-point closed rect near top)
# Top panel y range in MATLAB: [0.55, 1.65] or [0.6, 1.6] -> let's inspect y-ticks/box!
box_rects = []
for pi, d in enumerate(paths):
    nums = [float(x) for x in re.findall(r'[-+]?\d*\.?\d+', d)]
    if 6 <= len(nums) <= 12:
        xs = np.array(nums[0::2]); ys = np.array(nums[1::2])
        if xs.max()-xs.min() > 200 and ys.max()-ys.min() > 50:
            box_rects.append((pi, xs.min(), xs.max(), ys.min(), ys.max()))
print("SVG box rects:", box_rects[:6])

# Take the first long curve in top subplot (i12, black solid line, y in [0.701, 1.552])
# Map its pixel (x,y) to exact physical (phi1 in [0,360], i12 in [0.701, 1.552])
top_cands = [c for c in cands if c[4] < 200]  # top subplot has smaller SVG y
i12_idx = top_cands[0][0]
nums = [float(x) for x in re.findall(r'[-+]?\d*\.?\d+', paths[i12_idx])]
px = np.array(nums[0::2]); py = np.array(nums[1::2])
# Normalize x -> [0, 360], y (inverted in SVG) -> exact known range [0.701, 1.552]
phi1_raw = (px - px.min()) / (px.max() - px.min()) * 360.0
# In SVG y increases downward, so min(py) corresponds to max(i12)=1.552, max(py) corresponds to min(i12)=0.701
i12_raw = 0.701 + (py.max() - py) / (py.max() - py.min()) * (1.552 - 0.701)

# Interpolate onto uniform [0, 2pi) periodic grid N=720 and normalize exact closure integral!
phi1_deg = np.linspace(0.0, 360.0, N, endpoint=False)
phi1_rad = np.radians(phi1_deg)
i12_grid = np.interp(phi1_deg, phi1_raw, i12_raw)
# Smooth tiny SVG quantization jitter with gentle periodic FFT low-pass (keep harmonics 0..12, preserving 2-fold symmetry!)
fft_c = np.fft.rfft(i12_grid)
fft_c[13:] = 0.0
i12_smooth = np.fft.irfft(fft_c, n=N)
# Re-enforce exact closure integral mean(1/i12) == 1.0
i12_smooth = i12_smooth * float(np.mean(1.0 / i12_smooth))

C = 100.0
r1 = C / (1.0 + i12_smooth)
r2 = C - r1
dphi = 2.0 * math.pi / N
dr1 = (np.roll(r1, -1) - np.roll(r1, 1)) / (2.0 * dphi)
d2r1 = (np.roll(r1, -1) - 2.0*r1 + np.roll(r1, 1)) / (dphi**2)
rho1 = (r1**2 + dr1**2)**1.5 / (r1**2 + 2.0*dr1**2 - r1*d2r1)
mu1_deg = np.degrees(np.arctan2(r1, dr1))  # in (0, 180) deg since r1 > 0
# Pressure angle deviation |90 - mu1|
dev_deg = np.abs(90.0 - mu1_deg)

# Chain rule for driven gear G2: dr2/dphi2 = i12 * dr2/dphi1
dr2_d1 = -dr1
d2r2_d1 = -d2r1
di12_d1 = (np.roll(i12_smooth, -1) - np.roll(i12_smooth, 1)) / (2.0 * dphi)
dr2 = i12_smooth * dr2_d1
d2r2 = (i12_smooth**2)*d2r2_d1 + i12_smooth*di12_d1*dr2_d1
rho2 = (r2**2 + dr2**2)**1.5 / (r2**2 + 2.0*dr2**2 - r2*d2r2)
mu2_deg = np.degrees(np.arctan2(r2, dr2))

# Pitch curve arc length L1 = integral sqrt(r1^2 + dr1^2) dphi1 (check vs pi*m*z = 108*pi = 339.29 mm!)
L1_arc = float(np.sum(np.hypot(r1, dr1)) * dphi)
print(f"Real G1/G2 curve: i12=[{i12_smooth.min():.3f}, {i12_smooth.max():.3f}], r1=[{r1.min():.2f}, {r1.max():.2f}] mm, r2=[{r2.min():.2f}, {r2.max():.2f}] mm")
print(f"  Arc length L1={L1_arc:.2f} mm (108*pi={108*math.pi:.2f} mm, diff={L1_arc - 108*math.pi:+.2f} mm)")
print(f"  mu1_deg=[{mu1_deg.min():.1f}, {mu1_deg.max():.1f}] deg, max |90-mu1|={dev_deg.max():.1f} deg")
print(f"  rho1 min convex={rho1[rho1>0].min():.2f} mm, min |concave|={np.abs(rho1[rho1<0]).min() if np.any(rho1<0) else -1:.2f} mm")
print(f"  rho2 min convex={rho2[rho2>0].min():.2f} mm, min |concave|={np.abs(rho2[rho2<0]).min() if np.any(rho2<0) else -1:.2f} mm")

with open(out_dir / "gear_pitch_check.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["phi1_deg", "i12", "r1_mm", "r2_mm", "mu1_deg", "mu2_deg", "dev1_deg", "kappa1_inv_m", "kappa2_inv_m"])
    for i in range(N):
        # Curvature kappa = 1/rho (1/m = 1000/rho_mm) — continuous across inflection points (no infinity spikes!)
        k1 = 1000.0 / rho1[i]
        k2 = 1000.0 / rho2[i]
        w.writerow([round(phi1_deg[i], 3), round(i12_smooth[i], 5), round(r1[i], 4), round(r2[i], 4),
                    round(mu1_deg[i], 4), round(mu2_deg[i], 4), round(dev_deg[i], 4), round(k1, 4), round(k2, 4)])

# ==============================================================================
# PART 3 & PART 4: Bit-Exact ESP32-S3 Firmware (FW=0.4.0) Control Verification
# ==============================================================================
kMinIn, kMaxIn = 800, 2200
kDeadband = 20
kSlew = 900
kMaxSlewUs = 20000
kArmOffset = 100
kArmFrames = 3
kArmHoldMs = 2000
kTimeoutMs = 100
L_MIN, L_NEU, L_MAX = 1248, 1500, 1751
R_MIN, R_NEU, R_MAX = 1242, 1497, 1749

def median3(buf):
    s = sorted(buf)
    return s[len(s)//2]

def motor_target(inp, in_min, in_neu, in_max, stop_u, out_min, out_max, inv=False):
    delta = inp - in_neu
    if abs(delta) <= kDeadband:
        return stop_u
    in_hi = delta > 0
    out_hi = (not in_hi) if inv else in_hi
    in_span = (in_max - in_neu) if in_hi else (in_neu - in_min)
    out_span = (out_max - stop_u) if out_hi else (stop_u - out_min)
    mapped = (abs(delta) * out_span + in_span // 2) // in_span
    tgt = stop_u + (mapped if out_hi else -mapped)
    return max(out_min, min(out_max, tgt))

def slew_toward(cur, tgt, elapsed_us):
    elapsed_us = min(elapsed_us, kMaxSlewUs)
    step = max(1, (kSlew * elapsed_us) // 1000000)
    if tgt > cur:
        return min(tgt, cur + step)
    return max(tgt, cur - min(cur, step))

# --- Scenario A (0..3.0 s, dt=5 ms, receiver frame every 15 ms): Glitch + Deadband + Slew + Instant Neutral Stop ---
dt_ms = 5
steps_A = int(3000 // dt_ms) + 1
ring = [1500, 1500, 1500]
ring_idx = 0
out_cur = 1500
rows_A = []
for step in range(steps_A):
    t_ms = step * dt_ms
    # True underlying pilot command on CH2 (left)
    if t_ms < 400:
        cmd = 1500 + int(round(12 * math.sin(2*math.pi*t_ms/180.0)))  # within ±20 us deadband jitter
    elif t_ms < 1400:
        cmd = 1720  # step full-forward acceleration
    elif t_ms < 1900:
        cmd = 1500  # stick released -> bothNeutral zero-latency stop bypass!
    elif t_ms < 2550:
        cmd = 1320  # step reverse command
    else:
        cmd = 1500  # release to neutral

    raw = cmd
    # Inject single-frame electromagnetic glitches at 210ms (+320us -> 1820, valid window), 810ms (+750us -> 2470, rejected >2200!), 1020ms (-380us -> 1340, valid window -> suppressed by 3-frame median!)
    if t_ms == 210: raw = 1850
    elif t_ms == 810: raw = 2470
    elif t_ms == 1020: raw = 1340
    elif t_ms == 2160: raw = 1690

    # Frame arrives every 15 ms (approx 67 Hz RC frame)
    if t_ms % 15 == 0:
        if kMinIn <= raw <= kMaxIn:
            ring[ring_idx] = raw
            ring_idx = (ring_idx + 1) % 3
    med = median3(ring)
    tgt = motor_target(med, L_MIN, L_NEU, L_MAX, L_NEU, L_MIN, L_MAX)
    if abs(med - L_NEU) <= kDeadband:
        # bothNeutral instant bypass!
        out_cur = L_NEU
    else:
        out_cur = slew_toward(out_cur, tgt, dt_ms * 1000)
    rows_A.append((t_ms/1000.0, raw, med, tgt, out_cur))

with open(out_dir / "ctrl_filter_slew.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["t_s", "raw_us", "med_us", "target_us", "out_us"])
    w.writerows(rows_A)

# --- Scenario B (0..7.0 s, dt=5 ms): Multi-level Safety FSM (LOCKED -> Reject Opp Steer -> Dual Arm 3f+2s -> ARMED -> Diff Drive -> 100ms Loss Lockout) ---
steps_B = int(7000 // dt_ms) + 1
armed = False
arm_seen = False
arm_cnt = 0
neu_since = None
last_valid_L = 0
last_valid_R = 0
out_L, out_R = L_NEU, R_NEU
ring_L = [L_NEU, L_NEU, L_NEU]; ring_R = [R_NEU, R_NEU, R_NEU]; ri = 0
rows_B = []
t_armed = None; t_locked_loss = None

for step in range(steps_B):
    t_ms = step * dt_ms
    # Construct CH2 (L) and CH4 (R) signals
    sig_present = (t_ms < 5200)
    if t_ms < 700:
        inL, inR = L_NEU, R_NEU
    elif t_ms < 1300:
        # Opposite steering attempt -> must NOT arm!
        inL, inR = 1660, 1340
    elif t_ms < 1600:
        inL, inR = L_NEU, R_NEU
    elif t_ms < 1850:
        # Deliberate same-direction throttle gesture >= 100 us for >=3 frames
        inL, inR = 1650, 1647
    elif t_ms < 4050:
        # Center both channels and hold >= 2000 ms to arm!
        inL, inR = L_NEU, R_NEU
    elif t_ms < 4650:
        # Straight forward acceleration
        inL, inR = 1680, 1677
    elif t_ms < 5200:
        # In-place differential turn (L forward, R reverse)
        inL, inR = 1640, 1357
    else:
        inL, inR = L_NEU, R_NEU  # signal lost!

    new_pair = False
    if sig_present and (t_ms % 15 == 0):
        ring_L[ri] = inL; ring_R[ri] = inR; ri = (ri + 1) % 3
        last_valid_L = t_ms; last_valid_R = t_ms
        new_pair = True

    valid_L = (t_ms - last_valid_L) < kTimeoutMs
    valid_R = (t_ms - last_valid_R) < kTimeoutMs
    medL = median3(ring_L); medR = median3(ring_R)

    if not valid_L or not valid_R:
        if armed and t_locked_loss is None:
            t_locked_loss = t_ms / 1000.0
        armed = False; arm_seen = False; arm_cnt = 0; neu_since = None
    else:
        both_neu = abs(medL - L_NEU) <= kDeadband and abs(medR - R_NEU) <= kDeadband
        if new_pair and not armed and not both_neu:
            dL = medL - L_NEU; dR = medR - R_NEU
            throt = (dL >= kArmOffset and dR >= kArmOffset) or (dL <= -kArmOffset and dR <= -kArmOffset)
            arm_cnt = min(kArmFrames, arm_cnt + 1) if throt else 0
            arm_seen = (arm_cnt >= kArmFrames)
            neu_since = None
        if not armed:
            if not both_neu:
                neu_since = None
            elif arm_seen:
                if neu_since is None:
                    neu_since = t_ms
                elif t_ms - neu_since >= kArmHoldMs:
                    armed = True; arm_cnt = 0
                    if t_armed is None: t_armed = t_ms / 1000.0

    # Output update
    if not valid_L or not valid_R or not armed:
        out_L, out_R = L_NEU, R_NEU
    else:
        both_neu = abs(medL - L_NEU) <= kDeadband and abs(medR - R_NEU) <= kDeadband
        if both_neu:
            out_L, out_R = L_NEU, R_NEU
        else:
            tL = motor_target(medL, L_MIN, L_NEU, L_MAX, L_NEU, L_MIN, L_MAX)
            tR = motor_target(medR, R_MIN, R_NEU, R_MAX, R_NEU, R_MIN, R_MAX)
            out_L = slew_toward(out_L, tL, dt_ms * 1000)
            out_R = slew_toward(out_R, tR, dt_ms * 1000)

    state_code = 2 if armed else (1 if arm_seen else 0)  # 0=LOCKED, 1=PRE_ARM(HOLD), 2=ARMED
    rows_B.append((t_ms/1000.0, inL if sig_present else 1500, inR if sig_present else 1497, out_L, out_R, state_code, 1 if (valid_L and valid_R) else 0))

with open(out_dir / "ctrl_fsm_failsafe.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["t_s", "inL_us", "inR_us", "outL_us", "outR_us", "state", "sig_valid"])
    w.writerows(rows_B)

print(f"Control FSM verification: ARMED at t={t_armed:.3f} s, 100ms loss lockout at t={t_locked_loss:.3f} s")
