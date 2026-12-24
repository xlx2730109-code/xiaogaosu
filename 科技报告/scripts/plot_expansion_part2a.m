function plot_expansion_part2a()
    % Generate 4 new MATLAB R2025b 1:1 (146.0 mm) curves for Sections 1.4.5, 1.4.6, 1.7.5, 1.8.2
    addpath('C:\Users\xu\.gemini\config\skills\academic-visual-style\scripts');
    dataDir = 'E:\HuanCun\AI_tmp\Gemini\tmp_20261224_tech_report\matlab_data';
    outTmp  = 'E:\HuanCun\AI_tmp\Gemini\tmp_20261224_tech_report\matlab_out';
    pngDir  = 'E:\HuanCun\Desktop\项目_小高速\科技报告\images';
    svgDir  = 'E:\HuanCun\Desktop\项目_小高速\科技报告\images_svg';

    % ------------------------------------------------------------------
    % FIG E5: 1.4.5 Real Adams Step Binary Sweep (mu_s=1.0 & mu_s=2.0)
    % ------------------------------------------------------------------
    T5 = readtable(fullfile(dataDir, 'sim_step_sweep.csv'));
    m1 = T5.mu_tag == 1.0;
    m2 = T5.mu_tag == 2.0;

    e5a = struct();
    e5a.Tag = '(a)';
    e5a.ShareX = true;
    e5a.XLim = [145, 235];
    e5a.XTicks = 150:15:230;
    e5a.YLim = [-20, 240];
    e5a.YTicks = 0:60:240;
    e5a.YLabel = '前后车体终态抬升(mm)';
    e5a.XLabel = '台阶高度 H(mm)';
    e5a.RefLines = struct([]);
    e5a.Series = [ ...
        struct('x', T5.h_mm(m1), 'y', T5.dy_front_mm(m1), 'label', '\mu_s=1.0前车体', 'colorIdx', 2, 'style', '-',  'lw', 1.05, 'marker', 'o', 'ms', 3.5), ...
        struct('x', T5.h_mm(m1), 'y', T5.dy_rear_mm(m1),  'label', '\mu_s=1.0后车体', 'colorIdx', 2, 'style', '--', 'lw', 1.00, 'marker', 's', 'ms', 3.2), ...
        struct('x', T5.h_mm(m2), 'y', T5.dy_front_mm(m2), 'label', '\mu_s=2.0前车体', 'colorIdx', 3, 'style', '-',  'lw', 1.05, 'marker', '^', 'ms', 3.5), ...
        struct('x', T5.h_mm(m2), 'y', T5.dy_rear_mm(m2),  'label', '\mu_s=2.0后车体', 'colorIdx', 3, 'style', '--', 'lw', 1.00, 'marker', 'd', 'ms', 3.2) ...
    ];

    e5b = struct();
    e5b.Tag = '(b)';
    e5b.ShareX = true;
    e5b.XLim = [145, 235];
    e5b.XTicks = 150:15:230;
    e5b.YLim = [-0.5, 4.0];
    e5b.YTicks = 0:1:4;
    e5b.YLabel = '后车体终态坐标负值-z_R(m)';
    e5b.XLabel = '台阶高度 H(mm)';
    e5b.RefLines = struct('y', 0.495, 'style', ':');
    e5b.Series = [ ...
        struct('x', T5.h_mm(m1), 'y', T5.z_rear_abs(m1), 'label', '\mu_s=1.0(极限170mm)',    'colorIdx', 2, 'style', '-',  'lw', 1.05, 'marker', 'o', 'ms', 3.5), ...
        struct('x', T5.h_mm(m2), 'y', T5.z_rear_abs(m2), 'label', '\mu_s=2.0(极限206.25mm)', 'colorIdx', 3, 'style', '--', 'lw', 1.05, 'marker', '^', 'ms', 3.5) ...
    ];
    stem5 = fullfile(outTmp, 'fig_sim_step_sweep');
    eng_curve_stack([e5a, e5b], stem5, 'WidthMM', 146.0, 'YGrid', true);
    copyfile(stem5 + ".png", fullfile(pngDir, 'fig_sim_step_sweep.png'));
    copyfile(stem5 + ".svg", fullfile(svgDir, 'fig_sim_step_sweep.svg'));

    % ------------------------------------------------------------------
    % FIG E6: 1.4.6 Real Adams Stair-Slope Continuous Sweep
    % ------------------------------------------------------------------
    T6 = readtable(fullfile(dataDir, 'sim_slope_sweep.csv'));
    s2c = strcmp(T6.series, 'mu2_coarse') & (T6.passed == 1);
    s2f = strcmp(T6.series, 'mu2_fine')   & (T6.passed == 1);
    s5c = strcmp(T6.series, 'mu5_coarse') & (T6.passed == 1);
    s5f = strcmp(T6.series, 'mu5_fine')   & (T6.passed == 1);

    e6a = struct();
    e6a.Tag = '(a)';
    e6a.ShareX = true;
    e6a.XLim = [14, 33];
    e6a.XTicks = 15:3:33;
    e6a.YLim = [180, 420];
    e6a.YTicks = 200:50:400;
    e6a.YLabel = '单级坡道通过耗时(s)';
    e6a.XLabel = '连续阶梯纵坡倾角 \theta(°)';
    e6a.RefLines = struct([]);
    e6a.Series = [ ...
        struct('x', T6.deg(s2f), 'y', T6.dt_stage_s(s2f), 'label', '\mu_s=2精扫(极限24°)', 'colorIdx', 2, 'style', '-',  'lw', 1.05, 'marker', 'o', 'ms', 3.8), ...
        struct('x', T6.deg(s2c), 'y', T6.dt_stage_s(s2c), 'label', '\mu_s=2粗扫',          'colorIdx', 4, 'style', ':',  'lw', 1.00, 'marker', 's', 'ms', 3.5), ...
        struct('x', T6.deg(s5c), 'y', T6.dt_stage_s(s5c), 'label', '\mu_s=5粗扫',          'colorIdx', 3, 'style', '--', 'lw', 1.05, 'marker', '^', 'ms', 3.8), ...
        struct('x', T6.deg(s5f), 'y', T6.dt_stage_s(s5f), 'label', '\mu_s=5精扫(极限31°)', 'colorIdx', 1, 'style', '-.', 'lw', 1.05, 'marker', 'd', 'ms', 3.8) ...
    ];

    e6b = struct();
    e6b.Tag = '(b)';
    e6b.ShareX = true;
    e6b.XLim = [14, 33];
    e6b.XTicks = 15:3:33;
    e6b.YLim = [0, 1900];
    e6b.YTicks = 0:400:1600;
    e6b.YLabel = '连续赛道累计通关时刻(s)';
    e6b.XLabel = '连续阶梯纵坡倾角 \theta(°)';
    e6b.RefLines = struct([]);
    e6b.Series = [ ...
        struct('x', T6.deg(s2f), 'y', T6.t_pass_s(s2f), 'label', '\mu_s=2精(20–24°)', 'colorIdx', 2, 'style', '-',  'lw', 1.05, 'marker', 'o', 'ms', 3.8), ...
        struct('x', T6.deg(s2c), 'y', T6.t_pass_s(s2c), 'label', '\mu_s=2粗(15–20°)', 'colorIdx', 4, 'style', ':',  'lw', 1.00, 'marker', 's', 'ms', 3.5), ...
        struct('x', T6.deg(s5c), 'y', T6.t_pass_s(s5c), 'label', '\mu_s=5粗(15–30°)', 'colorIdx', 3, 'style', '--', 'lw', 1.05, 'marker', '^', 'ms', 3.8), ...
        struct('x', T6.deg(s5f), 'y', T6.t_pass_s(s5f), 'label', '\mu_s=5精(30–31°)', 'colorIdx', 1, 'style', '-.', 'lw', 1.05, 'marker', 'd', 'ms', 3.8) ...
    ];
    stem6 = fullfile(outTmp, 'fig_sim_slope_sweep');
    eng_curve_stack([e6a, e6b], stem6, 'WidthMM', 146.0, 'YGrid', true);
    copyfile(stem6 + ".png", fullfile(pngDir, 'fig_sim_slope_sweep.png'));
    copyfile(stem6 + ".svg", fullfile(svgDir, 'fig_sim_slope_sweep.svg'));

    % ------------------------------------------------------------------
    % FIG E7: 1.7.5 ESP32-S3 LEDC vs RMT Quantization & K84/K85 Slow-Release Bug
    % ------------------------------------------------------------------
    T7a = readtable(fullfile(dataDir, 'ctrl_timing_quant.csv'));
    T7b = readtable(fullfile(dataDir, 'ctrl_arm_slow_release.csv'));

    e7a = struct();
    e7a.Tag = '(a)';
    e7a.ShareX = false;
    e7a.XLim = [1000, 2000];
    e7a.XTicks = 1000:200:2000;
    e7a.YLim = [-4, 34];
    e7a.YTicks = 0:10:30;
    e7a.YLabel = '输出脉宽误差(\mus)';
    e7a.XLabel = '目标指令脉宽(\mus)';
    e7a.RefLines = struct('y', 20, 'style', ':');
    e7a.Series = [ ...
        struct('x', T7a.pw_us, 'y', T7a.err_naive71_us, 'label', '未校71Hz假定(实70Hz)', 'colorIdx', 3, 'style', '--', 'lw', 1.05), ...
        struct('x', T7a.pw_us, 'y', T7a.err_cal70_us,   'label', 'FW=0.4.0自校(\pm0.44\mus)', 'colorIdx', 2, 'style', '-', 'lw', 1.00), ...
        struct('x', T7a.pw_us, 'y', T7a.err_rmt_us,     'label', 'SIMPLE-0.5 RMT(0\mus)', 'colorIdx', 1, 'style', '-.', 'lw', 1.15) ...
    ];

    e7b = struct();
    e7b.Tag = '(b)';
    e7b.ShareX = false;
    e7b.XLim = [0, 2.6];
    e7b.XTicks = 0:0.5:2.5;
    e7b.YLim = [1480, 1680];
    e7b.YTicks = 1500:50:1650;
    e7b.YLabel = '油门输入脉宽(\mus)';
    e7b.XLabel = '解锁流程时间 t(s)';
    e7b.RefLines = [struct('y', 1520, 'style', ':'), struct('y', 1600, 'style', ':')];
    e7b.Series = [ ...
        struct('x', T7b.t_s, 'y', T7b.pw_fast_us, 'label', '快回中(14ms跨带、2.25s解锁)', 'colorIdx', 2, 'style', '-',  'lw', 1.05), ...
        struct('x', T7b.t_s, 'y', T7b.pw_slow_us, 'label', '慢回中(滞留21～99\mus带、解锁失败)', 'colorIdx', 3, 'style', '--', 'lw', 1.05) ...
    ];
    stem7 = fullfile(outTmp, 'fig_ctrl_timing_wcet');
    eng_curve_stack([e7a, e7b], stem7, 'WidthMM', 146.0, 'YGrid', true);
    copyfile(stem7 + ".png", fullfile(pngDir, 'fig_ctrl_timing_wcet.png'));
    copyfile(stem7 + ".svg", fullfile(svgDir, 'fig_ctrl_timing_wcet.svg'));

    % ------------------------------------------------------------------
    % FIG E8: 1.8.2 GUM/JJF 1059.1-2012 Speed Measurement Uncertainty
    % ------------------------------------------------------------------
    T8a = readtable(fullfile(dataDir, 'test_uncertainty_speed.csv'));
    T8b = readtable(fullfile(dataDir, 'test_uncertainty_vs_speed.csv'));

    % Clip/display clean track length L in [5, 40] m in panel (a) so manual & photo & hscam are ALL legible without log-scale blowup!
    % At L=5m manual U_rel = 15.4%, at L=10m = 7.70%! That's super legible!
    mL = T8a.L_m >= 5.0;
    e8a = struct();
    e8a.Tag = '(a)';
    e8a.ShareX = false;
    e8a.XLim = [5, 40];
    e8a.XTicks = 5:5:40;
    e8a.YLim = [0, 18];
    e8a.YTicks = 0:3:18;
    e8a.YLabel = '相对扩展不确定度U_{rel}(%)';
    e8a.XLabel = '平地测速区间长度 L(m)';
    e8a.RefLines = struct([]);
    e8a.Series = [ ...
        struct('x', T8a.L_m(mL), 'y', T8a.U_rel_manual_pct(mL), 'label', '大纲计时器(\pm0.10s)', 'colorIdx', 3, 'style', '-',  'lw', 1.05), ...
        struct('x', T8a.L_m(mL), 'y', T8a.U_rel_photo_pct(mL),  'label', '光电门对照(\pm0.01s)', 'colorIdx', 2, 'style', '--', 'lw', 1.05), ...
        struct('x', T8a.L_m(mL), 'y', T8a.U_rel_hscam_pct(mL),  'label', '高速相机对照',         'colorIdx', 1, 'style', '-.', 'lw', 1.00), ...
        struct('x', [5, 40],     'y', [3.0, 3.0],               'label', '3%工程精密门限',      'colorIdx', 3, 'style', ':',  'lw', 1.20) ...
    ];

    e8b = struct();
    e8b.Tag = '(b)';
    e8b.ShareX = false;
    e8b.XLim = [6, 32];
    e8b.XTicks = 6:4:30;
    e8b.YLim = [0, 4.0];
    e8b.YTicks = 0:1:4;
    e8b.YLabel = '10m扩展不确定度U(km/h)';
    e8b.XLabel = '底盘平地行进速度 v(km/h)';
    e8b.RefLines = struct([]);
    e8b.Series = [ ...
        struct('x', T8b.v_kmh, 'y', T8b.U_10_manual_kmh, 'label', '大纲计时器(1.85km/h)', 'colorIdx', 3, 'style', '-',  'lw', 1.05), ...
        struct('x', T8b.v_kmh, 'y', T8b.U_10_photo_kmh,  'label', '光电门对照(0.19km/h)', 'colorIdx', 2, 'style', '--', 'lw', 1.05), ...
        struct('x', T8b.v_kmh, 'y', T8b.U_10_hscam_kmh,  'label', '高速相机对照(0.02km/h)', 'colorIdx', 1, 'style', '-.', 'lw', 1.00) ...
    ];
    stem8 = fullfile(outTmp, 'fig_test_uncertainty_budget');
    eng_curve_stack([e8a, e8b], stem8, 'WidthMM', 146.0, 'YGrid', true);
    copyfile(stem8 + ".png", fullfile(pngDir, 'fig_test_uncertainty_budget.png'));
    copyfile(stem8 + ".svg", fullfile(svgDir, 'fig_test_uncertainty_budget.svg'));

    disp('PLOT_EXPANSION_PART2A_OK');
end
