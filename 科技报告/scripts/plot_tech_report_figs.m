function plot_tech_report_figs()
    addpath('C:\Users\xu\.gemini\config\skills\academic-visual-style\scripts');
    dataDir = 'E:\HuanCun\AI_tmp\Gemini\tmp_20261223_tech_report\matlab_data';
    outTmp  = 'E:\HuanCun\AI_tmp\Gemini\tmp_20261223_tech_report\matlab_out';
    if ~exist(outTmp, 'dir'), mkdir(outTmp); end
    pngDir = 'E:\HuanCun\Desktop\项目_小高速\科技报告\images';
    svgDir = 'E:\HuanCun\Desktop\项目_小高速\科技报告\images_svg';

    % ------------------------------------------------------------------
    % FIG A: 6-bar 1st-order speed transfer & 2nd-order accel influence
    % ------------------------------------------------------------------
    T1 = readtable(fullfile(dataDir, 'kin_6bar_curves.csv'));
    p1 = struct();
    p1.Tag = '(a)';
    p1.ShareX = true;
    p1.XLim = [0, 360];
    p1.XTicks = 0:60:360;
    p1.YLim = [-120, 100];
    p1.YTicks = -120:40:100;
    p1.YLabel = '水平速度传递系数(mm/rad)';
    p1.XLabel = '曲柄前行转角 \phi_2(°)';
    p1.RefLines = struct('y', 0, 'style', ':');
    p1.Series = [ ...
        struct('x', T1.phi2_deg, 'y', T1.sx_single, 'label', '单腿传递系数', 'colorIdx', 2, 'style', '--', 'lw', 0.90), ...
        struct('x', T1.phi2_deg, 'y', T1.sx_4leg,   'label', '四足90°交错包络', 'colorIdx', 3, 'style', '-',  'lw', 1.05) ...
    ];

    p2 = struct();
    p2.Tag = '(b)';
    p2.ShareX = true;
    p2.XLim = [0, 360];
    p2.XTicks = 0:60:360;
    p2.YLim = [-140, 120];
    p2.YTicks = -120:60:120;
    p2.YLabel = '加速度影响系数(mm/rad^2)';
    p2.XLabel = '曲柄前行转角 \phi_2(°)';
    p2.RefLines = struct('y', 0, 'style', ':');
    p2.Series = [ ...
        struct('x', T1.phi2_deg, 'y', T1.ax_single, 'label', '单腿加速度系数', 'colorIdx', 2, 'style', '--', 'lw', 0.90), ...
        struct('x', T1.phi2_deg, 'y', T1.ax_4leg,   'label', '四足90°交错包络', 'colorIdx', 1, 'style', '-',  'lw', 1.00) ...
    ];
    stemA = fullfile(outTmp, 'fig_kin_vel_acc');
    eng_curve_stack([p1, p2], stemA, 'WidthMM', 146.0, 'YGrid', true);
    copyfile(stemA + ".png", fullfile(pngDir, 'fig_kin_vel_acc.png'));
    copyfile(stemA + ".svg", fullfile(svgDir, 'fig_kin_vel_acc.svg'));

    % ------------------------------------------------------------------
    % FIG B: Real G1/G2 pitch radii & tangent angle (pressure check)
    % ------------------------------------------------------------------
    T2 = readtable(fullfile(dataDir, 'gear_pitch_check.csv'));
    q1 = struct();
    q1.Tag = '(a)';
    q1.ShareX = true;
    q1.XLim = [0, 360];
    q1.XTicks = 0:60:360;
    q1.YLim = [35, 65];
    q1.YTicks = 35:5:65;
    q1.YLabel = '节曲线极径(mm)';
    q1.XLabel = '主动非圆齿轮转角 \phi_1(°)';
    q1.RefLines = struct('y', 50, 'style', ':');
    q1.Series = [ ...
        struct('x', T2.phi1_deg, 'y', T2.r1_mm, 'label', '主动轮G1极径 r_1', 'colorIdx', 1, 'style', '-',  'lw', 1.00), ...
        struct('x', T2.phi1_deg, 'y', T2.r2_mm, 'label', '从动轮G2极径 r_2', 'colorIdx', 2, 'style', '--', 'lw', 0.95) ...
    ];

    q2 = struct();
    q2.Tag = '(b)';
    q2.ShareX = true;
    q2.XLim = [0, 360];
    q2.XTicks = 0:60:360;
    q2.YLim = [40, 140];
    q2.YTicks = 40:20:140;
    q2.YLabel = '向径切线角 \mu_g(°)';
    q2.XLabel = '主动非圆齿轮转角 \phi_1(°)';
    q2.RefLines = struct('y', 90, 'style', ':');
    q2.Series = [ ...
        struct('x', T2.phi1_deg, 'y', T2.mu1_deg, 'label', '主动轮G1切线角', 'colorIdx', 3, 'style', '-',  'lw', 1.00), ...
        struct('x', T2.phi1_deg, 'y', T2.mu2_deg, 'label', '从动轮G2切线角', 'colorIdx', 2, 'style', '--', 'lw', 0.95) ...
    ];
    stemB = fullfile(outTmp, 'fig_gear_curvature_check');
    eng_curve_stack([q1, q2], stemB, 'WidthMM', 146.0, 'YGrid', true);
    copyfile(stemB + ".png", fullfile(pngDir, 'fig_gear_curvature_check.png'));
    copyfile(stemB + ".svg", fullfile(svgDir, 'fig_gear_curvature_check.svg'));

    % ------------------------------------------------------------------
    % FIG C: ESP32-S3 Filter + Deadband + Slew + Instant Stop Bypass
    % ------------------------------------------------------------------
    T3 = readtable(fullfile(dataDir, 'ctrl_filter_slew.csv'));
    c1 = struct();
    c1.Tag = '(a)';
    c1.ShareX = true;
    c1.XLim = [0, 3.0];
    c1.XTicks = 0:0.5:3.0;
    c1.YLim = [1200, 2600];
    c1.YTicks = 1200:350:2600;
    c1.YLabel = '输入脉宽(\mus)';
    c1.XLabel = '测试时间(s)';
    c1.RefLines = [struct('y', 1500, 'style', ':'), struct('y', 2200, 'style', '--')];
    c1.Series = [ ...
        struct('x', T3.t_s, 'y', T3.raw_us, 'label', '含毛刺原始输入', 'colorIdx', 4, 'style', '--', 'lw', 0.85), ...
        struct('x', T3.t_s, 'y', T3.med_us, 'label', '3帧中值滤波输出', 'colorIdx', 2, 'style', '-',  'lw', 1.05) ...
    ];

    c2 = struct();
    c2.Tag = '(b)';
    c2.ShareX = true;
    c2.XLim = [0, 3.0];
    c2.XTicks = 0:0.5:3.0;
    c2.YLim = [1250, 1800];
    c2.YTicks = 1250:125:1750;
    c2.YLabel = '驱动输出脉宽(\mus)';
    c2.XLabel = '测试时间(s)';
    c2.RefLines = struct('y', 1500, 'style', ':');
    c2.Series = [ ...
        struct('x', T3.t_s, 'y', T3.target_us, 'label', '死区映射目标脉宽', 'colorIdx', 2, 'style', '--', 'lw', 0.90), ...
        struct('x', T3.t_s, 'y', T3.out_us,    'label', '斜坡限幅与回中旁路输出', 'colorIdx', 3, 'style', '-',  'lw', 1.05) ...
    ];
    stemC = fullfile(outTmp, 'fig_ctrl_filter_slew');
    eng_curve_stack([c1, c2], stemC, 'WidthMM', 146.0, 'YGrid', true);
    copyfile(stemC + ".png", fullfile(pngDir, 'fig_ctrl_filter_slew.png'));
    copyfile(stemC + ".svg", fullfile(svgDir, 'fig_ctrl_filter_slew.svg'));

    % ------------------------------------------------------------------
    % FIG D: ESP32-S3 Safety FSM (LOCKED->ARMED->100ms Loss Lockout)
    % ------------------------------------------------------------------
    T4 = readtable(fullfile(dataDir, 'ctrl_fsm_failsafe.csv'));
    d1 = struct();
    d1.Tag = '(a)';
    d1.ShareX = true;
    d1.XLim = [0, 6.2];
    d1.XTicks = 0:1.0:6.0;
    d1.YLim = [1250, 1750];
    d1.YTicks = 1250:125:1750;
    d1.YLabel = '遥控输入脉宽(\mus)';
    d1.XLabel = '测试时间(s)';
    d1.RefLines = struct('y', 1500, 'style', ':');
    d1.Series = [ ...
        struct('x', T4.t_s, 'y', T4.inL_us, 'label', '左侧通道CH2输入', 'colorIdx', 2, 'style', '-',  'lw', 0.95), ...
        struct('x', T4.t_s, 'y', T4.inR_us, 'label', '右侧通道CH4输入', 'colorIdx', 3, 'style', '--', 'lw', 0.95) ...
    ];

    d2 = struct();
    d2.Tag = '(b)';
    d2.ShareX = true;
    d2.XLim = [0, 6.2];
    d2.XTicks = 0:1.0:6.0;
    d2.YLim = [1250, 1750];
    d2.YTicks = 1250:125:1750;
    d2.YLabel = '电调PWM输出(\mus)';
    d2.XLabel = '测试时间(s)';
    d2.RefLines = struct('y', 1500, 'style', ':');
    d2.Series = [ ...
        struct('x', T4.t_s, 'y', T4.outL_us, 'label', '左侧电调输出(GPIO4)', 'colorIdx', 1, 'style', '-',  'lw', 1.00), ...
        struct('x', T4.t_s, 'y', T4.outR_us, 'label', '右侧电调输出(GPIO6)', 'colorIdx', 3, 'style', '--', 'lw', 1.00) ...
    ];
    stemD = fullfile(outTmp, 'fig_ctrl_fsm_failsafe');
    eng_curve_stack([d1, d2], stemD, 'WidthMM', 146.0, 'YGrid', true);
    copyfile(stemD + ".png", fullfile(pngDir, 'fig_ctrl_fsm_failsafe.png'));
    copyfile(stemD + ".svg", fullfile(svgDir, 'fig_ctrl_fsm_failsafe.svg'));

    disp('ALL 4 MATLAB FIGURES GENERATED SUCCESSFULLY!');
end
