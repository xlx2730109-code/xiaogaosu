function plot_expansion_part2b()
    % Generate remaining 3 new MATLAB R2025b 1:1 (146.0 mm) curves for Sections 1.5.4-1.5.5 and 1.6.3
    addpath('C:\Users\xu\.gemini\config\skills\academic-visual-style\scripts');
    dataDir = 'E:\HuanCun\AI_tmp\Gemini\tmp_20261223_tech_report\matlab_data';
    outTmp  = 'E:\HuanCun\AI_tmp\Gemini\tmp_20261223_tech_report\matlab_out';
    pngDir  = 'E:\HuanCun\Desktop\项目_小高速\科技报告\images';
    svgDir  = 'E:\HuanCun\Desktop\项目_小高速\科技报告\images_svg';

    % ------------------------------------------------------------------
    % FIG E9: 1.5.4-1.5.5 6903 (17x30x7) Bearing L10h Life & Monte Carlo Center Distance
    % ------------------------------------------------------------------
    T9a = readtable(fullfile(dataDir, 'shaft_bearing_life.csv'));
    T9b = readtable(fullfile(dataDir, 'mc_center_dist.csv'));

    % Panel (a): Bearing L10h life in log10(h) or linear? eng_curve_stack uses linear Y!
    % Wait: let's check values at 24 km/h (1238 rpm) vs 180-1260 rpm!
    % Better: plot log10(L10h) OR plot L10h across v in [4, 24] km/h (200-1260 rpm) OR plot in hours with cap?
    % Wait: log10(L10h) is clean linear axis [1, 5.5] (10 h to 300,000 h) with explicit YLabel 'log_{10}[L_{10h}(h)]'!
    % Even cleaner and zero cognitive friction: plot L10h / 1000 (kh) for cruise/slope? No, heavy/SRZ is 10-500 h while cruise is 30,000 h!
    % So log10(L10h) with YLim [0.5, 5.5] (ticks 1, 2, 3, 4, 5 -> 10^1..10^5 h) and refline at y=3 (1000 h) is crystal clear & standard ISO 281 presentation!
    e9a = struct();
    e9a.Tag = '(a)';
    e9a.ShareX = false;
    e9a.XLim = [60, 1260];
    e9a.XTicks = 60:240:1260;
    e9a.YLim = [0.5, 6.3];
    e9a.YTicks = 1:1:6;
    e9a.YLabel = '轴承寿命lg[L_{10h}(h)]';
    e9a.XLabel = '曲柄驱动轴转速 n(r/min)';
    e9a.RefLines = struct('y', 3.0, 'style', ':');
    e9a.Series = [ ...
        struct('x', T9a.n_rpm, 'y', log10(T9a.L10h_cruise_350N),      'label', '平地(350N)',       'colorIdx', 2, 'style', '-',  'lw', 1.05), ...
        struct('x', T9a.n_rpm, 'y', log10(T9a.L10h_slope_540N),       'label', '纵坡(540N)',       'colorIdx', 1, 'style', '--', 'lw', 1.00), ...
        struct('x', T9a.n_rpm, 'y', log10(T9a.L10h_heavy_950N),       'label', '满载(950N)',       'colorIdx', 4, 'style', '-.', 'lw', 1.00), ...
        struct('x', T9a.n_rpm, 'y', log10(T9a.L10h_srz_helical_1250N),'label', '输入轴斜齿(1250N)','colorIdx', 3, 'style', ':',  'lw', 1.05) ...
    ];

    e9b = struct();
    e9b.Tag = '(b)';
    e9b.ShareX = false;
    e9b.XLim = [-90, 90];
    e9b.XTicks = -90:30:90;
    e9b.YLim = [0, 7.0];
    e9b.YTicks = 0:1.5:6.0;
    e9b.YLabel = '概率密度(%/\mum)';
    e9b.XLabel = '非圆齿轮副中心距误差 \DeltaC(\mum)';
    e9b.RefLines = struct([]);
    e9b.Series = [ ...
        struct('x', T9b.dC_um, 'y', T9b.pdf_unloaded, 'label', '无载随机装配(N=2\times10^5)', 'colorIdx', 2, 'style', '-',  'lw', 1.05), ...
        struct('x', T9b.dC_um, 'y', T9b.pdf_loaded,   'label', '啮合径向力偏置膨胀分布',     'colorIdx', 3, 'style', '--', 'lw', 1.05) ...
    ];
    stem9 = fullfile(outTmp, 'fig_shaft_bearing_life');
    eng_curve_stack([e9a, e9b], stem9, 'WidthMM', 146.0, 'YGrid', true);
    copyfile(stem9 + ".png", fullfile(pngDir, 'fig_shaft_bearing_life.png'));
    copyfile(stem9 + ".svg", fullfile(svgDir, 'fig_shaft_bearing_life.svg'));

    % ------------------------------------------------------------------
    % FIG E10: 1.6.3 Voltage x Gear Ratio Speed & Torque Envelope
    % ------------------------------------------------------------------
    T10 = readtable(fullfile(dataDir, 'power_speed_envelope.csv'));
    e10a = struct();
    e10a.Tag = '(a)';
    e10a.ShareX = true;
    e10a.XLim = [3, 12];
    e10a.XTicks = 3:1:12;
    e10a.YLim = [0, 50];
    e10a.YTicks = 0:10:50;
    e10a.YLabel = '理论平地行进极速(km/h)';
    e10a.XLabel = '行星减速器减速比 i';
    e10a.RefLines = struct('y', 24.0, 'style', ':');
    e10a.Series = [ ...
        struct('x', T10.ratio, 'y', T10.v_6s_kmh,      'label', '6S(22.2V现装)',   'colorIdx', 4, 'style', ':',  'lw', 1.05), ...
        struct('x', T10.ratio, 'y', T10.v_10s_kmh,     'label', '10S(37.0V)',       'colorIdx', 2, 'style', '--', 'lw', 1.05), ...
        struct('x', T10.ratio, 'y', T10.v_12s_kmh,     'label', '12S(44.4V)',       'colorIdx', 3, 'style', '-',  'lw', 1.05), ...
        struct('x', T10.ratio, 'y', T10.v_6000rpm_kmh, 'label', '6000r/min输入红线','colorIdx', 1, 'style', '-.', 'lw', 1.00) ...
    ];

    e10b = struct();
    e10b.Tag = '(b)';
    e10b.ShareX = true;
    e10b.XLim = [3, 12];
    e10b.XTicks = 3:1:12;
    e10b.YLim = [0, 52];
    e10b.YTicks = 0:10:50;
    e10b.YLabel = '单组输出扭矩(N\cdotm)';
    e10b.XLabel = '行星减速器减速比 i';
    e10b.RefLines = [struct('y', 10.84, 'style', ':'), struct('y', 23.70, 'style', ':')];
    e10b.Series = [ ...
        struct('x', T10.ratio, 'y', T10.T_85A_Nm, 'label', '峰值电流85A', 'colorIdx', 3, 'style', '-',  'lw', 1.05), ...
        struct('x', T10.ratio, 'y', T10.T_60A_Nm, 'label', '额定电流60A', 'colorIdx', 2, 'style', '--', 'lw', 1.05), ...
        struct('x', T10.ratio, 'y', T10.T_40A_Nm, 'label', '持续电流40A', 'colorIdx', 1, 'style', '-.', 'lw', 1.00) ...
    ];
    stem10 = fullfile(outTmp, 'fig_power_speed_envelope');
    eng_curve_stack([e10a, e10b], stem10, 'WidthMM', 146.0, 'YGrid', true);
    copyfile(stem10 + ".png", fullfile(pngDir, 'fig_power_speed_envelope.png'));
    copyfile(stem10 + ".svg", fullfile(svgDir, 'fig_power_speed_envelope.svg'));

    % ------------------------------------------------------------------
    % FIG E11: 1.6.3 Cruise Power & 40 km / 6 h Endurance Energy/Mass Boundary
    % ------------------------------------------------------------------
    T11a = readtable(fullfile(dataDir, 'power_cruise_curve.csv'));
    T11b = readtable(fullfile(dataDir, 'power_endurance_soc.csv'));

    e11a = struct();
    e11a.Tag = '(a)';
    e11a.ShareX = false;
    e11a.XLim = [1, 24];
    e11a.XTicks = [1, 4, 8, 12, 16, 20, 24];
    e11a.YLim = [0, 1450];
    e11a.YTicks = 0:300:1200;
    e11a.YLabel = '整机功率(W)';
    e11a.XLabel = '平地稳定巡航速度 v(km/h)';
    e11a.RefLines = struct([]);
    e11a.Series = [ ...
        struct('x', T11a.v_kmh, 'y', T11a.P_elec_mcot035_W, 'label', 'MCOT=0.35电功', 'colorIdx', 3, 'style', '-',  'lw', 1.05), ...
        struct('x', T11a.v_kmh, 'y', T11a.P_elec_mcot025_W, 'label', 'MCOT=0.25电功', 'colorIdx', 2, 'style', '--', 'lw', 1.05), ...
        struct('x', T11a.v_kmh, 'y', T11a.P_elec_mcot015_W, 'label', 'MCOT=0.15电功', 'colorIdx', 1, 'style', '-.', 'lw', 1.00), ...
        struct('x', T11a.v_kmh, 'y', T11a.P_mech_mcot025_W, 'label', 'MCOT=0.25机械', 'colorIdx', 4, 'style', ':',  'lw', 1.00) ...
    ];

    e11b = struct();
    e11b.Tag = '(b)';
    e11b.ShareX = false;
    e11b.XLim = [0.08, 0.42];
    e11b.XTicks = 0.10:0.05:0.40;
    e11b.YLim = [0, 22];
    e11b.YTicks = 0:5:20;
    e11b.YLabel = '40km所需电池质量(kg)';
    e11b.XLabel = '巡航综合机械能耗系数 MCOT';
    e11b.RefLines = struct('y', 12.0, 'style', ':');
    e11b.Series = [ ...
        struct('x', T11b.mcot, 'y', T11b.m_batt_160_kg, 'label', '现链\eta=0.70(160Wh/kg)', 'colorIdx', 3, 'style', '-',  'lw', 1.05), ...
        struct('x', T11b.mcot, 'y', T11b.m_batt_200_kg, 'label', '定型\eta=0.78(200Wh/kg)', 'colorIdx', 2, 'style', '--', 'lw', 1.05) ...
    ];
    stem11 = fullfile(outTmp, 'fig_power_endurance_soc');
    eng_curve_stack([e11a, e11b], stem11, 'WidthMM', 146.0, 'YGrid', true);
    copyfile(stem11 + ".png", fullfile(pngDir, 'fig_power_endurance_soc.png'));
    copyfile(stem11 + ".svg", fullfile(svgDir, 'fig_power_endurance_soc.svg'));

    disp('PLOT_EXPANSION_PART2B_OK');
end
