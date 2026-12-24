# -*- coding: utf-8 -*-
"""Compute exact Part-2A datasets for 140-page Tech Report MATLAB R2025b figures:
  1. sim_step_sweep.csv           -> 1.4.5 real Adams step binary sweep (mu_s=1.0 & mu_s=2.0)
  2. sim_slope_sweep.csv          -> 1.4.6 real Adams stair-slope sweep (mu_s=2 & mu_s=5)
  3. ctrl_timing_quant.csv +
     ctrl_arm_slow_release.csv    -> 1.7.5 exact FW=0.4.0 LEDC 70Hz vs naive 71Hz vs RMT 1us & K84/K85 slow-release bug
  4. test_uncertainty_speed.csv +
     test_uncertainty_vs_speed.csv-> 1.8.2 GUM/JJF 1059.1-2012 speed & test uncertainty budget
"""
import math
from pathlib import Path
import numpy as np
import pandas as pd

OUT_DIR = Path(r"E:\HuanCun\AI_tmp\Gemini\tmp_20261224_tech_report\matlab_data")
OUT_DIR.mkdir(parents=True, exist_ok=True)
SWEEP_DIR = Path(r"E:\HuanCun\Desktop\项目_小高速\样机指标\4、5_越障爬坡\step_sweep")


def build_step_sweep():
    df1 = pd.read_csv(SWEEP_DIR / "results_mu1.0.csv").sort_values("h_mm")
    df2 = pd.read_csv(SWEEP_DIR / "results_mu2.0.csv").sort_values("h_mm")
    df1["mu_tag"] = 1.0
    df2["mu_tag"] = 2.0
    df = pd.concat([df1, df2], ignore_index=True)
    df["success_int"] = df["success"].astype(int)
    df["z_rear_abs"] = -df["z_rear_final"]
    out = OUT_DIR / "sim_step_sweep.csv"
    df[["mu_tag", "h_mm", "success_int", "dy_front_mm", "dy_rear_mm", "z_rear_final", "z_rear_abs", "dang_front"]].to_csv(out, index=False)
    print(f"[1] {out.name}: rows={len(df)}")


def build_slope_sweep():
    c2 = pd.read_csv(SWEEP_DIR / "results_slope_mu2_coarse.csv")
    f2 = pd.read_csv(SWEEP_DIR / "results_slope_mu2_fine.csv")
    c5 = pd.read_csv(SWEEP_DIR / "results_slope_mu5_coarse.csv")
    f5 = pd.read_csv(SWEEP_DIR / "results_slope_mu5_fine.csv")
    rows = []
    for name, d, mu_val in [("mu2_coarse", c2, 2.0), ("mu2_fine", f2, 2.0), ("mu5_coarse", c5, 5.0), ("mu5_fine", f5, 5.0)]:
        prev_t = 0.0
        for _, r in d.iterrows():
            ok = int(bool(r["passed"]))
            tp = float(r["t_pass"]) if pd.notna(r["t_pass"]) else np.nan
            dt = (tp - prev_t) if (ok and np.isfinite(tp)) else np.nan
            if ok and np.isfinite(tp):
                prev_t = tp
            rows.append(dict(series=name, mu_s=mu_val, stage=int(r["stage"]), deg=float(r["param"]), passed=ok, t_pass_s=tp, dt_stage_s=dt))
    df = pd.DataFrame(rows)
    out = OUT_DIR / "sim_slope_sweep.csv"
    df.to_csv(out, index=False)
    print(f"[2] {out.name}: rows={len(df)}")


def build_ctrl_timing():
    # Exact FW=0.4.0 writePulse formula (main.cpp L342-347):
    # duty = floor((pulseUs * frequencyHz * 16384 + 500000) / 1000000)
    # Real ESP32-S3 board returns actual frequencyHz = 70 Hz when 71 Hz is requested -> T_real = 1e6 / 70 = 14285.7143 us
    pw_us = np.arange(1000, 2001, 1, dtype=np.float64)
    T_real = 1e6 / 70.0
    # 1) Naive firmware assuming nominal 71 Hz while HW runs at 70 Hz:
    duty_naive = np.floor((pw_us * 71.0 * 16384.0 + 500000.0) / 1e6)
    pw_naive_actual = duty_naive * (T_real / 16384.0)
    err_naive_us = pw_naive_actual - pw_us

    # 2) FW=0.4.0 calibrated 14-bit LEDC querying real motor.frequencyHz = 70 Hz:
    duty_cal = np.floor((pw_us * 70.0 * 16384.0 + 500000.0) / 1e6)
    pw_cal_actual = duty_cal * (T_real / 16384.0)
    err_cal_us = pw_cal_actual - pw_us

    # 3) FW=SIMPLE-0.5 RMT clk_div=80 (1 MHz, 1.000 us exact tick):
    err_rmt_us = np.zeros_like(pw_us)

    df_q = pd.DataFrame({
        "pw_us": pw_us,
        "err_naive71_us": err_naive_us,
        "err_cal70_us": err_cal_us,
        "err_rmt_us": err_rmt_us,
    })
    out_q = OUT_DIR / "ctrl_timing_quant.csv"
    df_q.to_csv(out_q, index=False)

    # Panel (b): Exact discrete frame simulation of FW=0.4.0 updateArmState() (L428-477)
    # Frame interval = 14 ms (MC7RE-V2 real measured 13.98-13.99 ms); neutral = 1500 us, deadband = 20 us, gesture = 100 us, frames = 3, hold = 2000 ms
    # Scenario A (fast release): hold 1650 us for t in [0.05, 0.25] s, snap back to 1500 us in 1 frame (14 ms) -> ARMED at t=2.27 s
    # Scenario B (slow release, real bench finding K84/K85): hold 1650 us for t in [0.05, 0.25] s, linearly release to 1500 us over 0.25 s
    # -> crosses 1599..1521 us (7 frames in 21..99 us zone) -> resets armGestureFrameCount=0 & armMovementSeen=false -> NEVER ARMS!
    t_ms = np.arange(0, 2600, 14, dtype=np.float64)

    def sim_arm(slow_release: bool):
        pw = np.full_like(t_ms, 1500.0)
        for i, t in enumerate(t_ms):
            if 50.0 <= t <= 250.0:
                pw[i] = 1650.0
            elif slow_release and 250.0 < t < 500.0:
                pw[i] = 1650.0 - 150.0 * (t - 250.0) / 250.0
            else:
                pw[i] = 1500.0
        # Run exact updateArmState logic
        armed = False
        arm_seen = False
        gcnt = 0
        nsince = 0.0
        seen_arr = np.zeros_like(t_ms)
        arm_arr = np.zeros_like(t_ms)
        for i, t in enumerate(t_ms):
            delta = pw[i] - 1500.0
            both_neutral = abs(delta) <= 20.0
            if not armed and not both_neutral:
                deliberate = abs(delta) >= 100.0
                gcnt = min(3, gcnt + 1) if deliberate else 0
                arm_seen = (gcnt >= 3)
                nsince = 0.0
            if not armed:
                if not both_neutral:
                    nsince = 0.0
                elif arm_seen:
                    if nsince == 0.0:
                        nsince = t
                    elif t - nsince >= 2000.0:
                        armed = True
                        gcnt = 0
            seen_arr[i] = 1.0 if arm_seen else 0.0
            arm_arr[i] = 1.0 if armed else 0.0
        return pw, seen_arr, arm_arr

    pw_fast, seen_fast, arm_fast = sim_arm(False)
    pw_slow, seen_slow, arm_slow = sim_arm(True)
    df_arm = pd.DataFrame({
        "t_s": t_ms / 1000.0,
        "pw_fast_us": pw_fast,
        "pw_slow_us": pw_slow,
        "seen_fast": seen_fast,
        "arm_fast": arm_fast,
        "seen_slow": seen_slow,
        "arm_slow": arm_slow,
    })
    out_arm = OUT_DIR / "ctrl_arm_slow_release.csv"
    df_arm.to_csv(out_arm, index=False)
    print(f"[3] {out_q.name}: naive71@1500={err_naive_us[500]:+.2f} us, cal70 max={np.abs(err_cal_us).max():.3f} us")
    print(f"    {out_arm.name}: fast armed={arm_fast.max():.0f} (t_arm={t_ms[arm_fast>0][0]/1000:.3f}s), slow armed={arm_slow.max():.0f}")


def build_test_uncertainty():
    v_ms = 24.0 / 3.6
    v_kmh = 24.0
    L_arr = np.linspace(1.0, 40.0, 391)
    u_L = (0.001 + 0.0003 * L_arr) / math.sqrt(3.0)
    dt_arr = L_arr / v_ms
    u_t_manual = 0.10 / math.sqrt(3.0)
    u_t_photo = 0.01 / math.sqrt(3.0)
    u_t_hscam = math.sqrt(2.0) * 0.0005 / math.sqrt(3.0)

    def calc_U_rel_pct(u_t):
        return 2.0 * np.sqrt((u_L / L_arr) ** 2 + (u_t / dt_arr) ** 2) * 100.0

    def calc_U_kmh(u_t):
        return 2.0 * np.sqrt((u_L / L_arr) ** 2 + (u_t / dt_arr) ** 2) * v_kmh

    df_spd = pd.DataFrame({
        "L_m": L_arr,
        "U_rel_manual_pct": calc_U_rel_pct(u_t_manual),
        "U_rel_photo_pct": calc_U_rel_pct(u_t_photo),
        "U_rel_hscam_pct": calc_U_rel_pct(u_t_hscam),
        "U_manual_kmh": calc_U_kmh(u_t_manual),
        "U_photo_kmh": calc_U_kmh(u_t_photo),
        "U_hscam_kmh": calc_U_kmh(u_t_hscam),
    })
    df_spd.to_csv(OUT_DIR / "test_uncertainty_speed.csv", index=False)

    v_sweep = np.linspace(6.0, 32.0, 261)
    L_nom = 10.0  # 20261224 test outline: 10m single-pull measurement with DL9010B
    dt_10 = L_nom / (v_sweep / 3.6)
    u_L10 = (0.001 + 0.0003 * L_nom) / math.sqrt(3.0)  # a_L(10m) = 4.0 mm -> u_L = 2.309 mm
    df_v = pd.DataFrame({
        "v_kmh": v_sweep,
        "U_10_manual_kmh": 2.0 * v_sweep * np.sqrt((u_L10 / L_nom) ** 2 + (u_t_manual / dt_10) ** 2),
        "U_10_photo_kmh": 2.0 * v_sweep * np.sqrt((u_L10 / L_nom) ** 2 + (u_t_photo / dt_10) ** 2),
        "U_10_hscam_kmh": 2.0 * v_sweep * np.sqrt((u_L10 / L_nom) ** 2 + (u_t_hscam / dt_10) ** 2),
    })
    df_v.to_csv(OUT_DIR / "test_uncertainty_vs_speed.csv", index=False)
    idx24_L = int(np.argmin(np.abs(L_arr - 10.0)))
    idx24_v = int(np.argmin(np.abs(v_sweep - 24.0)))
    print(f"[4] test_uncertainty CSVs OK (L=10m @ 24km/h: manual={df_spd.loc[idx24_L,'U_manual_kmh']:.3f} km/h [{df_spd.loc[idx24_L,'U_rel_manual_pct']:.2f}%], photo={df_spd.loc[idx24_L,'U_photo_kmh']:.3f} km/h [{df_spd.loc[idx24_L,'U_rel_photo_pct']:.2f}%], hscam={df_spd.loc[idx24_L,'U_hscam_kmh']:.4f} km/h [{df_spd.loc[idx24_L,'U_rel_hscam_pct']:.3f}%])")
    print(f"    max@32km/h: manual={df_v['U_10_manual_kmh'].max():.3f}, photo={df_v['U_10_photo_kmh'].max():.3f}, hscam={df_v['U_10_hscam_kmh'].max():.4f} km/h | chk@24={df_v.loc[idx24_v,'U_10_manual_kmh']:.3f}")


if __name__ == "__main__":
    build_step_sweep()
    build_slope_sweep()
    build_ctrl_timing()
    build_test_uncertainty()
