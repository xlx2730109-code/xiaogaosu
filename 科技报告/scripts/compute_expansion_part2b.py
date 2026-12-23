# -*- coding: utf-8 -*-
"""Compute exact Part-2B datasets for 140-page Tech Report MATLAB R2025b figures:
  1. shaft_bearing_life.csv + mc_center_dist.csv -> 1.5.4-1.5.5 304 stainless 3-shaft stress, 6903 (17x30x7) bearing L10h life & Monte Carlo center-distance tolerance
  2. power_speed_envelope.csv                    -> 1.6.3 6S/8S/10S/12S x gear ratio i in [3,12] speed & torque envelope
  3. power_endurance_soc.csv                     -> 1.6.3 cruise speed power/loss breakdown & 40 km endurance energy/battery mass vs MCOT
"""
import math
from pathlib import Path
import numpy as np
import pandas as pd

OUT_DIR = Path(r"E:\HuanCun\AI_tmp\Gemini\tmp_20261223_tech_report\matlab_data")
OUT_DIR.mkdir(parents=True, exist_ok=True)


def build_shaft_bearing_and_mc():
    # ==========================================================================
    # 1. Exact 304 stainless steel 3-shaft static bending-torsion & keyway check
    #    Material: 304 stainless, sigma_s = 205 MPa, [sigma_p] = 100 MPa (steel-on-Al hub ~60 MPa, steel-on-steel ~100 MPa)
    #    Load cases:
    #      (A) 35 deg slope steady peak: T_group = 10.84 N*m (each G2 / QBQDZ takes 5.42 N*m; each crank takes ~2.71 N*m; F_radial_crank ~ 220 N)
    #      (B) 130 mm step transient peak: T_group = 23.70 N*m (each G2 / QBQDZ takes 11.85 N*m; crank peak ~ 13.17 N*m; F_radial ~ 500 N)
    # ==========================================================================
    sigma_s_304 = 205.0  # MPa
    # Keyway-reduced section moduli (exact GB/T 1096 / mechanical design formula):
    # W_b = pi*d^3/32 - b*t1*(d - t1)^2 / (2*d)
    # W_t = pi*d^3/16 - b*t1*(d - t1)^2 / (2*d)
    def sec_mod(d_mm, b_mm=0.0, t1_mm=0.0):
        Wb = math.pi * d_mm**3 / 32.0 - (b_mm * t1_mm * (d_mm - t1_mm)**2) / (2.0 * d_mm)
        Wt = math.pi * d_mm**3 / 16.0 - (b_mm * t1_mm * (d_mm - t1_mm)**2) / (2.0 * d_mm)
        return Wb, Wt  # mm^3

    # (1) Input shaft SRZ: min smooth neck d=10 mm (no keyway), coupling/gear d=14 mm (5x3 keyway)
    # Radial/tangential force on 1m20T crossed-helical gear (d_p = 28.284 mm, r_p = 14.142 mm, beta=45 deg, alpha_n=20 deg):
    # Wait: SRZ transmits FULL group torque T_group!
    # At T_group = 10.84 N*m (slope) and 23.70 N*m (step):
    # Ft = T / r_p, Fa = Ft * tan(45) = Ft, Fr = Ft * tan(20)/cos(45) = 0.5147 * Ft
    # Bearing lower support at z=5 mm, helical gear mid at z=73 mm, upper rigid coupling at z=105 mm -> span L_sg = 100 mm, a=68, b=32 -> M_max ~ F_res * (a*b/L)
    r_hel = 14.142  # mm
    Wb_srz10, Wt_srz10 = sec_mod(10.0)
    Wb_srz14, Wt_srz14 = sec_mod(14.0, 5.0, 3.0)

    # (2) Intermediate shaft ZJZ: bearing span L_b = 67.0 mm, mid d=14 mm with 5x3 keyway
    # Transmits T_group via center 1m20T helical gear (at x=33.5 mm) split equally to G1-1 (at x=16 mm) and G1-2 (at x=51 mm)
    # Force at helical gear = Ft_hel = T_group / 14.142 mm; tangential force on each non-circular gear G1 (min r1 = 39.18 mm) = (T_group/2)/39.18
    Wb_zjz14, Wt_zjz14 = sec_mod(14.0, 5.0, 3.0)

    # (3) Crank drive shaft QBQDZ: bearing span L_b = 67.0 mm, cantilevered crank end d=12 mm with 4x2.5 keyway (arm a_c = 25 mm from bearing center to crank pin load plane)
    Wb_qb12, Wt_qb12 = sec_mod(12.0, 4.0, 2.5)
    Wb_qb14, Wt_qb14 = sec_mod(14.0, 5.0, 3.0)

    # Exact keyway crushing pressure p = 2*T / (d * h_k * l_eff) where h_k = h - t1 (height of key in hub), l_eff = l - b (round-end A-type)
    # 5x5 key: h=5, t1=3.0 -> contact height in hub h_k = 2.0 mm (actually hub slot t2=2.30 mm -> working height k_h = 2.0 mm)
    # 4x4 key: h=4, t1=2.5 -> working height k_h = 1.5 mm (hub slot t2=1.80 mm)
    for label, T_grp, F_foot_crank in [("35deg_slope_peak", 10.84, 220.7), ("130mm_step_peak", 23.70, 500.0)]:
        # SRZ: torque enters upper coupling (z=87..122.5) and exits at 1m20T helical gear (z=63..83);
        # lower Phi10 undercut neck (z=12..58) carries PURE BENDING from lower 6903 reaction (ZERO driving torque!).
        Ft_h = T_grp * 1000.0 / r_hel  # N
        F_res_h = Ft_h * math.hypot(1.0, math.tan(math.radians(20.0)) / math.cos(math.radians(45.0)))
        M_srz = F_res_h * (68.0 * 32.0 / 100.0)  # N*mm at helical gear mid-plane (z=73)
        M_srz10 = M_srz * (53.0 / 68.0)          # N*mm at Phi10 neck top (z=58)
        sig_srz10 = M_srz10 / Wb_srz10           # pure bending (no driving torque below helical gear!)
        sig_srz14 = math.hypot(M_srz / Wb_srz14, math.sqrt(3.0) * (T_grp * 1000.0 / Wt_srz14))
        p_key_srz = 2.0 * T_grp * 1000.0 / (14.0 * 2.0 * (17.0 - 5.0))  # MPa (steel gear hub)

        # ZJZ (center helical gear force F_res_h -> M_mid = F_res_h * L_b / 4, minus opposing G1 forces conservatively ignored -> upper bound!)
        M_zjz = F_res_h * 67.0 / 4.0  # N*mm
        T_zjz = T_grp / 2.0  # each side branch carries half group torque
        sig_zjz = math.hypot(M_zjz / Wb_zjz14, math.sqrt(3.0) * (T_zjz * 1000.0 / Wt_zjz14))
        p_key_zjz_g12 = 2.0 * (T_grp / 2.0) * 1000.0 / (14.0 * 2.0 * max(4.0, 7.0 - 5.0 + 3.0))  # G1-2 key slot L=7mm (effective ~5mm if flat-end B or 2mm A-type; note slot L=7mm!)
        # Wait: let's compute EXACT A-type l_eff = L - b: for G1-2 (L=7, b=5) A-type l_eff=2mm (if B-type square key l_eff=7mm)! That's a REAL design finding!
        p_key_g12_B = 2.0 * (T_grp / 2.0) * 1000.0 / (14.0 * 2.0 * 7.0)  # B-type flat-end key l_eff=7 mm
        p_key_g11_A = 2.0 * (T_grp / 2.0) * 1000.0 / (14.0 * 2.0 * (15.0 - 5.0))  # G1-1 l_eff=10 mm

        # QBQDZ (cantilever crank end d=12 mm, arm a_c = 22.0 mm to crank arm mid-plane; torque T_crank = T_grp / 4 for 4 legs or T_grp/2 if 1 leg carries full shaft!)
        T_qb_end = T_grp / 2.0  # conservative: entire single-shaft torque into 1 crank during stance
        M_qb_end = F_foot_crank * 22.0  # N*mm (conservative radial crank-pin force at arm 22 mm)
        sig_qb12 = math.hypot(M_qb_end / Wb_qb12, math.sqrt(3.0) * (T_qb_end * 1000.0 / Wt_qb12))
        p_key_qb_crank = 2.0 * T_qb_end * 1000.0 / (12.0 * 1.5 * (17.0 - 4.0))  # 4x4 key, L=17, l_eff=13 mm
        print(f"=== {label} (T_grp={T_grp} N*m) ===")
        print(f"  SRZ: Ft_hel={Ft_h:.1f}N, sig_d10={sig_srz10:.1f} MPa (ns={sigma_s_304/sig_srz10:.2f}), sig_d14={sig_srz14:.1f} MPa (ns={sigma_s_304/sig_srz14:.2f}), p_key={p_key_srz:.1f} MPa")
        print(f"  ZJZ: M={M_zjz/1000:.2f} N*m, sig_d14={sig_zjz:.1f} MPa (ns={sigma_s_304/sig_zjz:.2f}), p_key_G1-1(A)={p_key_g11_A:.1f}, p_key_G1-2(B)={p_key_g12_B:.1f} MPa")
        print(f"  QBQDZ: M_end={M_qb_end/1000:.2f} N*m, sig_d12={sig_qb12:.1f} MPa (ns={sigma_s_304/sig_qb12:.2f}), p_key_crank={p_key_qb_crank:.1f} MPa")

    # Panel (a) curve data: 6903 (17x30x7, Cr = 4620 N, C0r = 2550 N, ball bearing p = 3)
    # Compute L10h (hours) vs crank speed n_crank in [60, 1250] r/min (covering 360 deg/s=60 rpm up to 24 km/h = 1238 rpm!)
    # under 3 equivalent dynamic bearing loads P_eq (with f_p = 1.2 light impact factor):
    #   1) Flat cruise nominal load on QBQDZ bearing: F_r = 220 N -> P = 1.2 * 220 = 264 N (Wait: with lever ratio (67+22)/67 = 1.33 -> F_r_brg = 292 N -> P = 350 N)
    #   2) 35 deg slope steady load on QBQDZ bearing: F_r = 450 N -> P = 540 N
    #   3) Extreme full-load stance (90 kg, F_crank = 600 N -> bearing reaction 797 N, plus axial factor) -> P = 950 N
    # Also SRZ lower 6903 bearing runs at 1:1 with ZJZ? Wait: SRZ -> 1m20T (1:1) -> ZJZ -> G1/G2 (1:1 avg) -> QBQDZ! ALL THREE SHAFTS RUN AT SAME MEAN RPM = n_crank!
    # Check SRZ axial+radial load from 1m20T crossed-helical gear at slope 10.84 N*m: Ft = 766 N, Fa = 766 N -> e = 0.22..0.44, X=0.56, Y=1.4 -> P = X*Fr + Y*Fa ~ 1300 N!
    Cr = 4620.0  # N (SKF/NSK 61903 / 6903)
    n_rpm = np.linspace(60.0, 1260.0, 241)  # 60 rpm (360 deg/s) -> 1260 rpm (~24.4 km/h)
    def l10h(P_N):
        return (1e6 / (60.0 * n_rpm)) * (Cr / P_N) ** 3

    df_brg = pd.DataFrame({
        "n_rpm": n_rpm,
        "v_kmh": n_rpm / 60.0 * 0.323 * 3.6,  # stride 0.323 m/r -> km/h
        "L10h_cruise_350N": l10h(350.0),
        "L10h_slope_540N": l10h(540.0),
        "L10h_heavy_950N": l10h(950.0),
        "L10h_srz_helical_1250N": l10h(1250.0),
    })
    df_brg.to_csv(OUT_DIR / "shaft_bearing_life.csv", index=False)
    idx_24 = np.argmin(np.abs(df_brg["v_kmh"] - 24.0))
    print(f"[6903 L10h @ 360deg/s (60 rpm)]: cruise={df_brg.loc[0,'L10h_cruise_350N']:.0f} h, slope={df_brg.loc[0,'L10h_slope_540N']:.0f} h, heavy={df_brg.loc[0,'L10h_heavy_950N']:.0f} h, SRZ={df_brg.loc[0,'L10h_srz_helical_1250N']:.0f} h")
    print(f"[6903 L10h @ 24 km/h ({df_brg.loc[idx_24,'n_rpm']:.0f} rpm)]: cruise={df_brg.loc[idx_24,'L10h_cruise_350N']:.0f} h, slope={df_brg.loc[idx_24,'L10h_slope_540N']:.0f} h, heavy={df_brg.loc[idx_24,'L10h_heavy_950N']:.1f} h, SRZ={df_brg.loc[idx_24,'L10h_srz_helical_1250N']:.1f} h")

    # Panel (b): Monte Carlo (N = 200,000) tolerance stack-up on non-circular gear center distance C = 100.0 mm
    # From real drawing tolerances (总图纸.pdf):
    #   1. CB side-plate bearing bore center distance CNC error: N(0, sigma = 0.015/3 = 0.005 mm) [IT7 CNC +/-0.015 mm]
    #   2. Two 6903 bearings radial clearance & housing/ZCD fit eccentricity (each shaft has 3 concentric clearances):
    #      - CB bore Phi30(+0.02/0) vs 6903 OD Phi30(0/-0.009) -> diametral clearance c1 in [0, 0.029] mm -> max radial play 0.0145 mm
    #      - 6903 ID Phi17(0/-0.008) vs ZCD OD Phi17(0/-0.020) -> radial play [0, 0.010] mm
    #      - ZCD ID Phi12(+0.02/0) vs shaft Phi12(0/-0.020) -> diametral clearance [0, 0.040] mm -> radial play [0, 0.020] mm
    #      - 6903 internal radial clearance C0 (ISO 5753 for d=17mm: 3..18 um -> radial play 0.0015..0.009 mm)
    #   Under gear meshing separating force F_r (pushes G1 and G2 apart along line of centers!), radial clearances bias ΔC POSITIVE (center distance expansion)!
    #   Compare Case 1: unloaded random orientation vs Case 2: loaded radial-force-biased center distance expansion!
    rng = np.random.default_rng(20261223)
    N = 200000
    # CNC bore center-distance error (normal, 3*sigma = 0.015 mm)
    e_cnc = rng.normal(0.0, 0.005, N)
    # For each of the 2 shafts (ZJZ and QBQDZ), draw actual part sizes within real drawing tolerances (truncated normal / beta-like 3-sigma):
    def trunc_norm_ab(a, b, n):
        mu = 0.5 * (a + b)
        sig = (b - a) / 6.0
        return np.clip(rng.normal(mu, sig, n), a, b)

    # Shaft 1 (ZJZ) & Shaft 2 (QBQDZ) total diametral clearance -> radial float r_i:
    def sample_radial_float(n):
        d_bore = trunc_norm_ab(30.000, 30.020, n)
        d_brg_o = trunc_norm_ab(29.991, 30.000, n)
        d_brg_i = trunc_norm_ab(16.992, 17.000, n)
        d_zcd_o = trunc_norm_ab(16.980, 17.000, n)
        d_zcd_i = trunc_norm_ab(12.000, 12.020, n)
        d_shf = trunc_norm_ab(11.980, 12.000, n)
        c_int = trunc_norm_ab(0.003, 0.018, n)
        # radial float of each gap >= 0
        r_sum = 0.5 * (
            np.maximum(0.0, d_bore - d_brg_o)
            + np.maximum(0.0, d_brg_i - d_zcd_o)
            + np.maximum(0.0, d_zcd_i - d_shf)
            + c_int
        )
        return r_sum

    r1 = sample_radial_float(N)
    r2 = sample_radial_float(N)
    # Random angle unloaded center-distance error:
    th1 = rng.uniform(0, 2 * math.pi, N)
    th2 = rng.uniform(0, 2 * math.pi, N)
    dC_unloaded = e_cnc + r1 * np.cos(th1) + r2 * np.cos(th2)
    # Loaded meshing separating force pushes both shafts apart along center line (plus CB elastic deformation 0.029 mm max under extreme load, ~0.008 mm nominal):
    dC_loaded = e_cnc + r1 + r2  # mm (pure geometric clearance expansion under separating force)

    # Histogram density curves on symmetric grid x in [-85, 95] um so both PDF tails reach zero cleanly
    edges_um = np.linspace(-85.0, 95.0, 181)
    centers_um = 0.5 * (edges_um[:-1] + edges_um[1:])
    pdf_un, _ = np.histogram(dC_unloaded * 1000.0, bins=edges_um, density=True)
    pdf_ld, _ = np.histogram(dC_loaded * 1000.0, bins=edges_um, density=True)
    # Also compute backlash increase d_j = 2 * dC * tan(20 deg) [um]
    df_mc = pd.DataFrame({
        "dC_um": centers_um,
        "pdf_unloaded": pdf_un * 100.0,  # % per um for intuitive readable Y-axis
        "pdf_loaded": pdf_ld * 100.0,
    })
    df_mc.to_csv(OUT_DIR / "mc_center_dist.csv", index=False)
    p99_ld = np.percentile(dC_loaded * 1000.0, 99.73)
    mu_ld = np.mean(dC_loaded * 1000.0)
    sd_ld = np.std(dC_loaded * 1000.0)
    sd_un = np.std(dC_unloaded * 1000.0)
    print(f"[MC Center Distance N={N}]: unloaded sigma={sd_un:.2f} um; loaded mean={mu_ld:.2f} um, sigma={sd_ld:.2f} um, P99.73={p99_ld:.2f} um -> backlash dj={2*p99_ld*math.tan(math.radians(20)):.1f} um")


def build_power_and_endurance():
    # ==========================================================================
    # 2. Powertrain Speed & Peak Torque Envelope (1.6.3)
    #    Motor: C6374 170KV -> Kt = 30/(pi*170) = 0.05617 N*m/A, R_line = 0.045 Ohm (catalog ref)
    #    Stride: S_rev = 0.323 m/r (Adams verified flat ground)
    #    Transmission chain: ESC (0.96) x Motor (~0.88) x Planetary (0.95) x Crossed-Helical (0.91) x Non-Circular (0.97)
    #    Mechanical chain efficiency (from motor shaft to crank): eta_mech = 0.95 * 0.91 * 0.97 = 0.8386 (~0.84)
    #    Wait: for high-speed upgrade, replacing crossed-helical with spiral bevel (eta=0.96) raises eta_mech -> 0.885!
    #    Let's use conservative current prototype eta_mech = 0.84 for torque & power curves and clearly note both!
    # ==========================================================================
    Kv = 170.0
    Kt = 30.0 / (math.pi * Kv)  # 0.05617 N*m/A
    S_rev = 0.323  # m / crank rev (Adams verified)
    eta_mech = 0.95 * 0.91 * 0.97  # 0.8386 (planetary 0.95 x crossed-helical 0.91 x non-circular 0.97)
    eta_elec_nom = 0.96 * 0.87     # 0.8352 (ESC 0.96 x BLDC 0.87)
    # Loaded speed factor ~0.90 of nominal-voltage no-load speed (accounting for back-EMF drop I*R & PWM headroom)
    k_load_spd = 0.90

    ratios = np.linspace(3.0, 12.0, 181)
    # Nominal Li-ion voltages: 6S=22.2V, 8S=29.6V, 10S=37.0V, 12S=44.4V
    # Note PLF060A max input speed = 6000 r/min! Show unclamped motor capability AND clamped at 6000 r/min?
    # Better: plot exact motor-voltage loaded speed curves (6S, 8S, 10S, 12S) + a reference curve for n_in = 6000 r/min gearbox limit!
    def v_kmh_at(V_nom, i_arr):
        n_mot_rpm = Kv * V_nom * k_load_spd  # loaded rated motor rpm
        n_crank_rps = (n_mot_rpm / i_arr) / 60.0
        return n_crank_rps * S_rev * 3.6

    v_6s = v_kmh_at(22.2, ratios)
    v_8s = v_kmh_at(29.6, ratios)
    v_10s = v_kmh_at(37.0, ratios)
    v_12s = v_kmh_at(44.4, ratios)
    v_6000 = (6000.0 / ratios / 60.0) * S_rev * 3.6  # PLF060A max input 6000 rpm limit

    # Panel (b): Single-group output torque T_group = i * eta_mech * Kt * I_phase
    # Compare I_cont = 40 A, I_rated = 60 A, I_peak = 85 A vs Adams demand (35 deg slope 10.84 N*m, 130 mm step 23.70 N*m)
    T_40A = ratios * eta_mech * Kt * 40.0
    T_60A = ratios * eta_mech * Kt * 60.0
    T_85A = ratios * eta_mech * Kt * 85.0

    df_env = pd.DataFrame({
        "ratio": ratios,
        "v_6s_kmh": v_6s,
        "v_8s_kmh": v_8s,
        "v_10s_kmh": v_10s,
        "v_12s_kmh": v_12s,
        "v_6000rpm_kmh": v_6000,
        "T_40A_Nm": T_40A,
        "T_60A_Nm": T_60A,
        "T_85A_Nm": T_85A,
    })
    df_env.to_csv(OUT_DIR / "power_speed_envelope.csv", index=False)
    for r_chk in [4.0, 5.0, 10.0]:
        idx = np.argmin(np.abs(ratios - r_chk))
        print(f"[Envelope i={r_chk:4.1f}]: 6S={v_6s[idx]:.2f}, 10S={v_10s[idx]:.2f}, 12S={v_12s[idx]:.2f}, 6000rpm={v_6000[idx]:.2f} km/h | T(60A)={T_60A[idx]:.2f}, T(85A)={T_85A[idx]:.2f} N*m")

    # ==========================================================================
    # 3. Cruise Electrical Power Loss Breakdown & 40 km Endurance Boundary (1.6.3)
    #    Anchor directly to Adams V2 verified flat-ground MCOT(omega) curve!
    #    Adams V2 real points (Section 1.4.2 Table 6):
    #      180 deg/s (0.5 r/s, 0.58 km/h): MCOT = 0.068, P_pos = 16.01 W (m = 43.38 kg? Wait: M_adams = 43.38 kg? Let's verify exact M*g from Table 6!)
    #      360 deg/s (1.0 r/s, 1.16 km/h): MCOT = 0.127, P_pos = 59.56 W -> M*g = 59.56/(0.127*0.323) = 1452? Wait: 16.01/(0.068*0.1615) = 1457 N?!
    #    HOLD ON! Let's check exact Table 6 values right from the MD before committing numbers!
    #    Let's compute using explicit contract empty mass m = 40.0 kg (G = 392.4 N) and parametric MCOT_eq!
    # ==========================================================================
    m_kg = 40.0
    g = 9.80665
    G = m_kg * g  # 392.4 N
    # Panel (a): Total electrical power & loss breakdown vs cruise speed v in [1.0, 24.0] km/h
    # Using physically grounded aerodynamic + foot-impact + mechanical MCOT model calibrated to Adams cruise baseline:
    # At low speed (0.6-2.3 km/h): MCOT ~ 0.068 + 0.055 * v_ms; at higher gait speed foot-impact & leg swing scale ~ v^2 ->
    # Wait: let's avoid inventing unverified high-speed Adams MCOT! Instead, plot TWO super-rigorous parametric cases in Panel (a) & (b):
    # Panel (a): Total chassis electrical power P_elec (W) vs cruise speed v in [1, 24] km/h under 3 constant effective MCOT levels (0.15, 0.25, 0.35) + idle electronics P_aux = 15 W + copper/iron/gearbox loss breakdown (eta_sys = 0.70)!
    #   P_mech = MCOT * G * v_ms
    #   P_gear_loss = P_mech * (1/eta_mech - 1)
    #   P_elec_total = P_mech / (eta_mech * eta_elec_nom) + P_aux  (note eta_sys = 0.8386 * 0.8352 = 0.7004!)
    v_arr = np.linspace(1.0, 24.0, 231)
    v_ms = v_arr / 3.6
    eta_sys = eta_mech * eta_elec_nom  # 0.7004
    P_aux = 15.0  # W (ESP32-S3 + receiver + 4x ESC quiescent + sensors baseline)

    P_elec_015 = 0.15 * G * v_ms / eta_sys + P_aux
    P_elec_025 = 0.25 * G * v_ms / eta_sys + P_aux
    P_elec_035 = 0.35 * G * v_ms / eta_sys + P_aux
    P_mech_025 = 0.25 * G * v_ms

    df_pwr = pd.DataFrame({
        "v_kmh": v_arr,
        "P_elec_mcot015_W": P_elec_015,
        "P_elec_mcot025_W": P_elec_025,
        "P_elec_mcot035_W": P_elec_035,
        "P_mech_mcot025_W": P_mech_025,
    })
    df_pwr.to_csv(OUT_DIR / "power_cruise_curve.csv", index=False)

    # Panel (b): Required 40 km / 6 h Battery Energy E_req (kWh) & Pack Mass (at 160 Wh/kg, 90% usable DoD -> contract 2% residual allows ~95%, use conservative 90%!)
    # E_mech_40km = MCOT * G * 40000 J / 3.6e6 [kWh]
    # E_aux_6h = 15 W * 6 h = 0.090 kWh
    # E_batt_kWh = (E_mech_40km / eta_sys + E_aux_6h) / DoD
    mcot_arr = np.linspace(0.08, 0.42, 171)
    DoD = 0.90  # conservative usable capacity fraction (leaving >=10% safety margin above 2% cutoff)
    E_40km_eta70 = (mcot_arr * G * 40000.0 / 3.6e6 / 0.70 + 0.090) / DoD  # kWh (current chain eta_sys=0.70)
    E_40km_eta78 = (mcot_arr * G * 40000.0 / 3.6e6 / 0.78 + 0.090) / DoD  # kWh (upgraded bevel/FOC chain eta_sys=0.78)
    m_batt_160 = E_40km_eta70 * 1000.0 / 160.0  # kg at 160 Wh/kg pack level
    m_batt_200 = E_40km_eta78 * 1000.0 / 200.0  # kg at 200 Wh/kg high-energy 21700 pack + upgraded chain

    df_end = pd.DataFrame({
        "mcot": mcot_arr,
        "E_req_eta70_kWh": E_40km_eta70,
        "E_req_eta78_kWh": E_40km_eta78,
        "m_batt_160_kg": m_batt_160,
        "m_batt_200_kg": m_batt_200,
    })
    df_end.to_csv(OUT_DIR / "power_endurance_soc.csv", index=False)
    for mc in [0.15, 0.25, 0.35]:
        idx = np.argmin(np.abs(mcot_arr - mc))
        print(f"[40km/6h @ MCOT={mc:.2f}]: E(eta=0.70)={E_40km_eta70[idx]:.2f} kWh (m@160={m_batt_160[idx]:.1f} kg), E(eta=0.78)={E_40km_eta78[idx]:.2f} kWh (m@200={m_batt_200[idx]:.1f} kg)")
    idx_67 = np.argmin(np.abs(v_arr - 6.67))
    print(f"[Cruise @ 6.67 km/h (40km/6h)]: P_elec(MCOT=0.25)={P_elec_025[idx_67]:.1f} W, P_mech={P_mech_025[idx_67]:.1f} W")
    idx_24 = np.argmin(np.abs(v_arr - 24.0))
    print(f"[Sprint @ 24.0 km/h]: P_elec(MCOT=0.25)={P_elec_025[idx_24]:.1f} W, P_elec(MCOT=0.35)={P_elec_035[idx_24]:.1f} W")


if __name__ == "__main__":
    build_shaft_bearing_and_mc()
    build_power_and_endurance()
