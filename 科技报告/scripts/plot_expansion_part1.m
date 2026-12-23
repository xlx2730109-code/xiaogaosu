function plot_expansion_part1()
    % Generate first 4 new MATLAB R2025b 1:1 (146.0 mm) curves for 140-page Tech Report expansion
    addpath('C:\Users\xu\.gemini\config\skills\academic-visual-style\scripts');
    dataDir = 'E:\HuanCun\AI_tmp\Gemini\tmp_20261223_tech_report\matlab_data';
    outTmp  = 'E:\HuanCun\AI_tmp\Gemini\tmp_20261223_tech_report\matlab_out';
    pngDir  = 'E:\HuanCun\Desktop\项目_小高速\科技报告\images';
    svgDir  = 'E:\HuanCun\Desktop\项目_小高速\科技报告\images_svg';

    % ------------------------------------------------------------------
    % FIG E1: 1.2.5 Transmission Angles & Link-Length Sensitivity
    % ------------------------------------------------------------------
    T1 = readtable(fullfile(dataDir, 'kin_trans_sens.csv'));
    e1a = struct();
    e1a.Tag = '(a)';
    e1a.ShareX = true;
    e1a.XLim = [0, 360];
    e1a.XTicks = 0:60:360;
    e1a.YLim = [35, 95];
    e1a.YTicks = 40:10:90;
    e1a.YLabel = '闭链传动角(°)';
    e1a.XLabel = '曲柄前行转角 \phi_2(°)';
    e1a.RefLines = struct('y', 40, 'style', ':');
    e1a.Series = [ ...
        struct('x', T1.phi_deg, 'y', T1.gamma1_deg, 'label', '一级子环传动角\gamma_1', 'colorIdx', 2, 'style', '-',  'lw', 1.05), ...
        struct('x', T1.phi_deg, 'y', T1.gamma2_deg, 'label', '二级子环传动角\gamma_2', 'colorIdx', 3, 'style', '--', 'lw', 1.05) ...
    ];

    e1b = struct();
    e1b.Tag = '(b)';
    e1b.ShareX = true;
    e1b.XLim = [0, 360];
    e1b.XTicks = 0:60:360;
    e1b.YLim = [0, 5.4];
    e1b.YTicks = 0:1:5;
    e1b.YLabel = '杆长位置敏感度(mm/mm)';
    e1b.XLabel = '曲柄前行转角 \phi_2(°)';
    e1b.RefLines = struct([]);
    e1b.Series = [ ...
        struct('x', T1.phi_deg, 'y', T1.S_l_O2B, 'label', '大腿段l_{O2B}', 'colorIdx', 3, 'style', '-',  'lw', 1.05), ...
        struct('x', T1.phi_deg, 'y', T1.S_l_O2D, 'label', '大腿段l_{O2D}', 'colorIdx', 2, 'style', '--', 'lw', 1.00), ...
        struct('x', T1.phi_deg, 'y', T1.S_l_CE,  'label', '二力杆l_{CE}',  'colorIdx', 1, 'style', '-.', 'lw', 0.95), ...
        struct('x', T1.phi_deg, 'y', T1.S_l_O1A, 'label', '曲柄l_{O1A}',   'colorIdx', 4, 'style', ':',  'lw', 1.00) ...
    ];
    stem1 = fullfile(outTmp, 'fig_kin_trans_sens');
    eng_curve_stack([e1a, e1b], stem1, 'WidthMM', 146.0, 'YGrid', true);
    copyfile(stem1 + ".png", fullfile(pngDir, 'fig_kin_trans_sens.png'));
    copyfile(stem1 + ".svg", fullfile(svgDir, 'fig_kin_trans_sens.svg'));

    % ------------------------------------------------------------------
    % FIG E2: 1.2.6 7-Joint Inverse Dynamics Forces & Crank Torque
    % ------------------------------------------------------------------
    T2 = readtable(fullfile(dataDir, 'kin_invdyn_joints.csv'));
    e2a = struct();
    e2a.Tag = '(a)';
    e2a.ShareX = true;
    e2a.XLim = [0, 360];
    e2a.XTicks = 0:60:360;
    e2a.YLim = [0, 1600];
    e2a.YTicks = 0:400:1600;
    e2a.YLabel = '铰链约束反力幅值(N)';
    e2a.XLabel = '曲柄前行转角 \phi_2(°)';
    e2a.RefLines = struct([]);
    e2a.Series = [ ...
        struct('x', T2.phi_deg, 'y', T2.F_O2_N, 'label', '髋关节O_2', 'colorIdx', 3, 'style', '-',  'lw', 1.05), ...
        struct('x', T2.phi_deg, 'y', T2.F_D_N,  'label', '膝关节D',   'colorIdx', 2, 'style', '--', 'lw', 1.00), ...
        struct('x', T2.phi_deg, 'y', T2.F_O1_N, 'label', '曲柄轴O_1', 'colorIdx', 1, 'style', '-.', 'lw', 1.00), ...
        struct('x', T2.phi_deg, 'y', T2.F_B_N,  'label', '中间铰B',   'colorIdx', 4, 'style', ':',  'lw', 1.00) ...
    ];

    e2b = struct();
    e2b.Tag = '(b)';
    e2b.ShareX = true;
    e2b.XLim = [0, 360];
    e2b.XTicks = 0:60:360;
    e2b.YLim = [-10, 18];
    e2b.YTicks = -10:5:15;
    e2b.YLabel = '单腿等效驱动力矩(N\cdotm)';
    e2b.XLabel = '曲柄前行转角 \phi_2(°)';
    e2b.RefLines = struct('y', 0, 'style', ':');
    e2b.Series = [ ...
        struct('x', T2.phi_deg, 'y', T2.T2_cw_Nm, 'label', '闭环逆动力学求解(虚功残差<10^{-13})', 'colorIdx', 2, 'style', '-', 'lw', 1.05) ...
    ];
    stem2 = fullfile(outTmp, 'fig_kin_invdyn_joints');
    eng_curve_stack([e2a, e2b], stem2, 'WidthMM', 146.0, 'YGrid', true);
    copyfile(stem2 + ".png", fullfile(pngDir, 'fig_kin_invdyn_joints.png'));
    copyfile(stem2 + ".svg", fullfile(svgDir, 'fig_kin_invdyn_joints.svg'));

    % ------------------------------------------------------------------
    % FIG E3: 1.3.5 Conjugate Non-Circular Gear Meshing & Concave Tooth Zoom
    % ------------------------------------------------------------------
    T3 = readtable(fullfile(dataDir, 'gear_tooth_env.csv'));
    e3a = struct();
    e3a.Tag = '(a)';
    e3a.ShareX = false;
    e3a.XLim = [-172, 272];
    e3a.XTicks = -150:50:250;
    e3a.YLim = [-64, 64];
    e3a.YTicks = -60:30:60;
    e3a.YLabel = '纵坐标Y(mm)';
    e3a.XLabel = '横坐标X(mm)';
    e3a.RefLines = struct([]);
    e3a.Series = [ ...
        struct('x', [T3.x1_p; T3.x1_p(1)], 'y', [T3.y1_p; T3.y1_p(1)], 'label', '主动轮G1节曲线', 'colorIdx', 2, 'style', '-',  'lw', 1.05), ...
        struct('x', [T3.x2_p; T3.x2_p(1)], 'y', [T3.y2_p; T3.y2_p(1)], 'label', '从动轮G2节曲线(C=100mm)', 'colorIdx', 3, 'style', '--', 'lw', 1.05), ...
        struct('x', [T3.x1_a; T3.x1_a(1)], 'y', [T3.y1_a; T3.y1_a(1)], 'label', 'G1齿顶包络', 'colorIdx', 4, 'style', ':', 'lw', 0.85) ...
    ];

    % Local polar-unwrapped zoom around G1 concave waist: phi1 in [-24, 24] deg (sorted continuously!)
    phi_wrap = T3.phi1_deg;
    phi_wrap(phi_wrap > 180) = phi_wrap(phi_wrap > 180) - 360;
    [phi_s, idx_s] = sort(phi_wrap);
    mask = (phi_s >= -24) & (phi_s <= 24);
    idx_m = idx_s(mask);
    phi_m = phi_s(mask);
    rp_m = hypot(T3.x1_p(idx_m), T3.y1_p(idx_m));
    ra_m = hypot(T3.x1_a(idx_m), T3.y1_a(idx_m));
    rf_m = hypot(T3.x1_f(idx_m), T3.y1_f(idx_m));
    rt_m = hypot(T3.x1_t(idx_m), T3.y1_t(idx_m));
    % Append exact +24.0 deg boundary point via interpolation so curve reaches right edge flush
    if phi_m(end) < 24.0
        idx_hi = idx_s(phi_s >= 24.0);
        idx_hi = idx_hi(1);
        phi_hi = phi_s(phi_s >= 24.0);
        phi_hi = phi_hi(1);
        t_w = (24.0 - phi_m(end)) / (phi_hi - phi_m(end));
        phi_m(end+1) = 24.0;
        rp_m(end+1) = rp_m(end) + t_w * (hypot(T3.x1_p(idx_hi), T3.y1_p(idx_hi)) - rp_m(end));
        ra_m(end+1) = ra_m(end) + t_w * (hypot(T3.x1_a(idx_hi), T3.y1_a(idx_hi)) - ra_m(end));
        rf_m(end+1) = rf_m(end) + t_w * (hypot(T3.x1_f(idx_hi), T3.y1_f(idx_hi)) - rf_m(end));
        rt_m(end+1) = rt_m(end) + t_w * (hypot(T3.x1_t(idx_hi), T3.y1_t(idx_hi)) - rt_m(end));
    end

    e3b = struct();
    e3b.Tag = '(b)';
    e3b.ShareX = false;
    e3b.XLim = [-24, 24];
    e3b.XTicks = -24:8:24;
    e3b.YLim = [36, 56];
    e3b.YTicks = 36:4:56;
    e3b.YLabel = '内凹段极径r(\phi_1)(mm)';
    e3b.XLabel = '主动轮内凹腰部转角 \phi_1(°)';
    e3b.RefLines = struct([]);
    e3b.Series = [ ...
        struct('x', phi_m, 'y', rt_m, 'label', 'G1齿廓极径包络(z=108)', 'colorIdx', 1, 'style', '-',  'lw', 0.90), ...
        struct('x', phi_m, 'y', rp_m, 'label', '节曲线r_1', 'colorIdx', 2, 'style', '--', 'lw', 1.00), ...
        struct('x', phi_m, 'y', ra_m, 'label', '齿顶包络r_a', 'colorIdx', 3, 'style', ':',  'lw', 0.90), ...
        struct('x', phi_m, 'y', rf_m, 'label', '齿根包络r_f', 'colorIdx', 4, 'style', '-.', 'lw', 0.85) ...
    ];
    stem3 = fullfile(outTmp, 'fig_gear_tooth_profile');
    eng_curve_stack([e3a, e3b], stem3, 'WidthMM', 146.0, 'YGrid', true);
    copyfile(stem3 + ".png", fullfile(pngDir, 'fig_gear_tooth_profile.png'));
    copyfile(stem3 + ".svg", fullfile(svgDir, 'fig_gear_tooth_profile.svg'));

    % ------------------------------------------------------------------
    % FIG E4: 1.3.6 Full-Cycle Hertzian Contact & Root Bending Stress
    % ------------------------------------------------------------------
    T4 = readtable(fullfile(dataDir, 'gear_stress_check.csv'));
    e4a = struct();
    e4a.Tag = '(a)';
    e4a.ShareX = true;
    e4a.XLim = [0, 360];
    e4a.XTicks = 0:60:360;
    e4a.YLim = [100, 300];
    e4a.YTicks = 100:50:300;
    e4a.YLabel = '齿面赫兹接触应力(MPa)';
    e4a.XLabel = '主动轮转角 \phi_1(°)';
    e4a.RefLines = struct('y', 275, 'style', ':');
    e4a.Series = [ ...
        struct('x', T4.phi1_deg, 'y', T4.sigH_step_MPa,  'label', '130mm台阶峰值(11.85N\cdotm/对)', 'colorIdx', 3, 'style', '-',  'lw', 1.05), ...
        struct('x', T4.phi1_deg, 'y', T4.sigH_slope_MPa, 'label', '35°纵坡稳态峰(5.42N\cdotm/对)',   'colorIdx', 2, 'style', '--', 'lw', 1.05) ...
    ];

    e4b = struct();
    e4b.Tag = '(b)';
    e4b.ShareX = true;
    e4b.XLim = [0, 360];
    e4b.XTicks = 0:60:360;
    e4b.YLim = [0, 220];
    e4b.YTicks = 0:40:200;
    e4b.YLabel = '齿根弯曲应力(MPa)';
    e4b.XLabel = '主动轮转角 \phi_1(°)';
    e4b.RefLines = struct([]);
    e4b.Series = [ ...
        struct('x', T4.phi1_deg, 'y', T4.sigF_step_MPa,  'label', '130mm台阶峰值(11.85N\cdotm/对)', 'colorIdx', 3, 'style', '-',  'lw', 1.05), ...
        struct('x', T4.phi1_deg, 'y', T4.sigF_slope_MPa, 'label', '35°纵坡稳态峰(5.42N\cdotm/对)',   'colorIdx', 2, 'style', '--', 'lw', 1.05) ...
    ];
    stem4 = fullfile(outTmp, 'fig_gear_stress_check');
    eng_curve_stack([e4a, e4b], stem4, 'WidthMM', 146.0, 'YGrid', true);
    copyfile(stem4 + ".png", fullfile(pngDir, 'fig_gear_stress_check.png'));
    copyfile(stem4 + ".svg", fullfile(svgDir, 'fig_gear_stress_check.svg'));

    disp('PLOT_EXPANSION_PART1_OK');
end
