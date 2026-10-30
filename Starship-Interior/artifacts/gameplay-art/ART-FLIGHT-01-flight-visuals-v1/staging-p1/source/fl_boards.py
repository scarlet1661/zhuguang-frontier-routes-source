# ART-FLIGHT-01 (Claude): five CPU boards from the numpy composites (fl_view.py), the atmosphere references (fl_atmo.py), the Cycles CPU buoy
# renders (fl_render.py) and the interface files (fl_build.py). Q1 quantum states in the cockpit view; Q2 external view, levels, luminance
# estimate and safety; A1 青禾 atmosphere; A2 mining moon candidate; M1 navigation buoy. Numbers are read from the reports, never typed.
# Usage: python fl_boards.py <fl_params.json> <work dir> <out previews dir> <游戏 root>
import sys, os, json, math
from PIL import Image, ImageDraw, ImageFont

P = json.load(open(sys.argv[1], encoding='utf-8')); W, OUT, ROOT = sys.argv[2:5]; os.makedirs(OUT, exist_ok=True)
FD = os.path.join(ROOT, 'Starship-Interior/artifacts/freight-art-v132/staging/fonts/HarmonyOS_Sans_SC')
V = os.path.join(W, 'views'); A = os.path.join(W, 'atmo'); R = os.path.join(W, 'renders')
LUM = json.load(open(os.path.join(V, 'luminance.json'), encoding='utf-8')); EFF = json.load(open(os.path.join(W, 'out', 'effects.json'), encoding='utf-8'))
ATM = json.load(open(os.path.join(W, 'out', 'atmosphere.json'), encoding='utf-8')); MK = json.load(open(os.path.join(W, 'out', 'markers.json'), encoding='utf-8'))
BG, FG, DIM, ACC, WARN, CYAN, LINE = (16, 22, 26), (232, 238, 236), (160, 176, 176), (224, 170, 60), (230, 120, 90), (120, 200, 220), (70, 80, 84)
CAPTION = 'CPU 合成设计图（numpy / Cycles CPU / 程序绘制，非 Unreal、非实机验收）'


def F(size, w='Regular'):
    return ImageFont.truetype(os.path.join(FD, 'HarmonyOS_Sans_SC_%s.ttf' % w), size)


def board(w, h, title, sub):
    im = Image.new('RGB', (w, h), BG); d = ImageDraw.Draw(im)
    d.text((40, 28), title, font=F(34, 'Medium'), fill=FG)
    for i, s in enumerate(sub if isinstance(sub, list) else [sub]):
        d.text((40, 76 + 26 * i), s, font=F(18), fill=DIM)
    return im, d


def foot(im, d, lines):
    y = im.height - 30 - 28 * len(lines)
    for i, t in enumerate(lines):
        d.text((40, y + 28 * i), t, font=F(18 if i else 20, 'Regular' if i else 'Medium'), fill=DIM if i else FG)


def pic(path, w):
    p = Image.open(path).convert('RGB'); return p.resize((w, int(p.height * w / p.width)), Image.LANCZOS)


def ellipse(d, x, y, w, h, fill=WARN):
    c, r = P['safety']['centreEllipse']['centre'], P['safety']['centreEllipse']['radii']
    d.ellipse((x + (c[0] - r[0]) * w, y + (c[1] - r[1]) * h, x + (c[0] + r[0]) * w, y + (c[1] + r[1]) * h), outline=fill, width=1)


S = LUM['levels']['standard']; Lw = LUM['levels']['low']; T = LUM['targets']
# ============================================================================================================ Q1
im, d = board(1920, 1360, 'Q1 · 量子航行表现：驾驶视角（窗外）',
              ['驾驶员眼位 (725, 0, 187) cm、水平视场 76°；座舱遮罩沿用 TRANSIT r2（下方仪表区与两根窗柱）；红色椭圆 = 中心安全区，亮度增量必须为 0。',
               '标准档；时间只随 Animate 推进（暂停冻结），一次性表现只吃 FCursor 新边沿（首次绑定、换视角、读档、恢复不补播）。'])
frames = [('charge_p50', '充能 · PhaseProgress 0.5', 'charge'), ('charge_p100', '充能 · 1.0（场环成形）', 'charge'), ('cruise', '巡航 · 护套与流线', 'cruise'),
          ('exit_p50', '退出 · 0.5（护套散去）', 'exit'), ('exit_completed', 'ExitCompleted 一次性 · 1.0 s', 'ExitCompleted'), ('interrupted', 'Interrupted 一次性 · 0.5 s（真实中断）', 'Interrupted')]
for i, (nm, lab, key) in enumerate(frames):
    x, y = 40 + (i % 3) * 620, 150 + (i // 3) * 420; p = pic(os.path.join(V, 'cockpit_%s.png' % nm), 600); im.paste(p, (x, y + 28))
    ellipse(d, x, y + 28, 600, p.height, WARN)
    s = S[key]; d.text((x, y), lab, font=F(18, 'Medium'), fill=FG)
    d.text((x, y + 28 + p.height + 6), 'ΔL 平均峰值 %.4f · P95 %.3f · 椭圆内 %.3f' % (s['meanMax'], s['p95Max'], s['ellipseMax']), font=F(15), fill=DIM)
ty = 1010
d.text((40, ty), '状态映射（MAIN183 FSnapshot / FCursor）', font=F(20, 'Medium'), fill=FG)
rows = [('关闭', 'Valid 假 · View = interior（舱内步行）· 无航程 · ShowQuantum 假 · 未知阶段 / 未知 Cue · 档位 off · MAIN235 空间 Valid 假'),
        ('冻结', 'Animate 假（暂停 / 终端 / 报告 / 保存失败 / 只读）：保持当前帧，不推进时间，不产生新的一次性表现'),
        ('charge 8 s', '场环 p^1.5，光点 smoothstep(0.1, 0.9, p)，护套 0.35 p'), ('cruise 30–90 s', '护套与流线常亮；流线按美术时间常数滑动并回卷，不读速度'),
        ('exit 4 s', '护套 (1−p)²，流线 (1−p)；ExitCompleted 时放 1.0 s 外环'), ('CruiseStarted', '0.8 s 外环（0.6 增益）；ChargeStarted / ExitStarted 无画面'),
        ('Interrupted', '0.5 s 琥珀碎环，同时持续表现 0.15 s 内清零；只由真实中断 Cue 触发，不从 manual 推算'),
        ('失败 / 舱内', '持续表现 0.15 s 内清零 / 舱内立即关闭')]
for i, (a, b) in enumerate(rows):
    d.text((40, ty + 36 + 28 * i), a, font=F(16, 'Medium'), fill=ACC); d.text((240, ty + 36 + 28 * i), b, font=F(16), fill=FG)
foot(im, d, [CAPTION, 'ΔL = 叠加线性辐亮的相对亮度（曝光锁定、线性显示的估算口径，见 reports/luminance.json），不是 UE / GPU 测量。'])
im.save(os.path.join(OUT, 'Q1-quantum-cockpit.png'), optimize=True)
# ============================================================================================================ Q2
im, d = board(1920, 1260, 'Q2 · 量子航行表现：外部视角、档位与亮度安全',
              '外部视角为默认环绕相机（FOV 52°）；船体用碰撞包围盒作遮挡代理（深度测试，不覆盖船壳）。爆散卡在外部视角面向相机。')
for i, (nm, lab) in enumerate((('charge_p100', '充能 1.0'), ('cruise', '巡航'), ('exit_completed', 'ExitCompleted'), ('interrupted', 'Interrupted'))):
    x, y = 40 + (i % 2) * 620, 140 + (i // 2) * 390; p = pic(os.path.join(V, 'external_%s.png' % nm), 600); im.paste(p, (x, y + 26)); d.text((x, y), lab, font=F(18, 'Medium'), fill=FG)
tx = 1300; ty = 140
d.text((tx, ty), '亮度估算 vs TRANSIT r2 目标（标准档）', font=F(20, 'Medium'), fill=FG)
chk = [('charge 平均', S['charge']['meanMax'], T['chargeMean']), ('cruise 平均', S['cruise']['meanMax'], T['cruiseMean']), ('cruise P95', S['cruise']['p95Max'], T['cruiseP95']),
       ('ExitCompleted 峰值平均', S['ExitCompleted']['meanMax'], T['exitCompletedPeakMean']), ('Interrupted 峰值平均', S['Interrupted']['meanMax'], T['interruptedPeakMean'])]
for i, (a, v, t) in enumerate(chk):
    yy = ty + 40 + 30 * i; d.text((tx, yy), a, font=F(16), fill=FG); d.text((tx + 250, yy), '%.4f ≤ %.3f' % (v, t), font=F(16), fill=ACC if v <= t else WARN)
yy = ty + 40 + 30 * len(chk) + 10
rate = max(v['rateOfMeanPer0_5s'] for lv in LUM['levels'].values() for v in lv.values()); flash = max(v['flashAreaFractionMax'] for lv in LUM['levels'].values() for v in lv.values())
ell = max(v['ellipseMax'] for lv in LUM['levels'].values() for v in lv.values())
for t in ['每 0.5 s 平均变化最大 %.4f ≤ %.2f' % (rate, T['rateOfMeanPer0_5s']), 'WCAG 闪光面积（ΔL ≥ 0.1 的变化）最大 %.1f%% < 25%%' % (flash * 100),
          '中心安全椭圆内最大 ΔL = %.4f（两档、全部状态）' % ell, '座舱遮罩内（仪表 / 窗柱）一律为 0：深度遮挡代理']:
    d.text((tx, yy), t, font=F(16), fill=DIM); yy += 28
yy += 20; d.text((tx, yy), '档位（r2 预设）', font=F(20, 'Medium'), fill=FG); yy += 38
for k in ('off', 'low', 'standard'):
    lv = EFF['levels'][k]; b = EFF['budget'][k]
    d.text((tx, yy), k, font=F(16, 'Medium'), fill=ACC)
    d.text((tx + 110, yy), '增益 %.2f · 流线 %d · 光点 %d · %d 次绘制 · %d 三角 · 贴图 %.0f KB' % (lv['gain'], lv['streakCards'], lv['moteCards'], b['drawCalls'], b['triangles'], b['texturesKB']),
           font=F(15), fill=FG); yy += 28
yy += 20; d.text((tx, yy), '低档实测（平均峰值）', font=F(18, 'Medium'), fill=FG); yy += 32
for k in ('charge', 'cruise', 'ExitCompleted', 'Interrupted'):
    d.text((tx, yy), '%s %.4f' % (k, Lw[k]['meanMax']), font=F(15), fill=DIM); yy += 24
# design notes
ny = 960
d.text((40, ny), '设计要点', font=F(20, 'Medium'), fill=FG)
for i, t in enumerate(['护套是无前盖的开口管：驾驶员只在窗口四周看到内壁流动，正前方永远空着；外部视角为贴着船体的半透明流场。',
                       '场环 / 爆散卡置于护套口前方（x %.0f cm，环心 z %.0f cm），内圈投影落在中心椭圆之外；序列帧每格半径 0.55 内一律为 0。' % (P['quantum']['geometry']['ringXCm'], P['quantum']['geometry']['effectCentreZCm']),
                       '加色混合、深度测试、不写深度、无灯光、无屏幕后处理、无声音、无碰撞；不改速度 / 导航 / 相机 / FOV / 曝光。',
                       '颜色沿用 r2：量子青 (0.55, 0.85, 1.0)，中断琥珀 (1.0, 0.55, 0.15)（线性）；贴图均为单通道线性遮罩，颜色由 Tint 给。',
                       '流线速度是美术时间常数（%.0f cm/s，回卷跨度 %.0f cm），只在 Animate 时推进，不代表任何真实速度。' % (P['quantum']['motion']['streakSpeedCmS'], P['quantum']['motion']['streakSpanCm'])]):
    d.text((40, ny + 36 + 28 * i), t, font=F(16), fill=DIM)
foot(im, d, [CAPTION])
im.save(os.path.join(OUT, 'Q2-quantum-external-safety.png'), optimize=True)
# ============================================================================================================ A1 / A2


def atmo_board(bid, fname, title, sub, views, notes):
    b = ATM['bodies'][bid]; im, d = board(1920, 1060, title, sub)
    n = len(views); w = 600 if n == 3 else 900
    for i, (vid, lab) in enumerate(views):
        x = 40 + i * (w + 20); p = pic(os.path.join(A, '%s_%s.png' % (bid, vid)), w); im.paste(p, (x, 176)); d.text((x, 148), lab, font=F(18, 'Medium'), fill=FG)
    py = 176 + int(360 * w / 640) + 30
    for j, (rn, lab) in enumerate((('skyRampGround', '地面天空渐变（仰角 −2° → 90°）'), ('limbRamp', '侧缘光带（切点高度 0 → %.0f km）' % b['atmosphereHeightKm']))):
        p = Image.open(os.path.join(A, 'T_ATM_%s_%s.png' % (bid, rn))).convert('RGB').resize((820, 26), Image.NEAREST)
        im.paste(p, (40 + j * 900, py + 30)); d.text((40 + j * 900, py), lab + ' · %s' % os.path.basename(b['ramps'][rn]), font=F(16), fill=DIM)
    ty = py + 90; u = b['ueSkyAtmosphere']
    d.text((40, ty), 'UE SkyAtmosphere 参数（km / 1/km）', font=F(20, 'Medium'), fill=FG)
    rows = [('BottomRadius / AtmosphereHeight', '%.0f / %.0f km（真实半径）' % (u['BottomRadius_km'], u['AtmosphereHeight_km'])),
            ('Rayleigh 散射 · 指数分布', '(%s) · %.1f km' % (', '.join('%.4f' % v for v in u['RayleighScattering_perKm']), u['RayleighExponentialDistribution_km'])),
            ('Mie 散射 / 吸收 · 各向异性 · 分布', '(%s) / (%s) · g %.2f · %.1f km' % (', '.join('%.5f' % v for v in u['MieScattering_perKm']), ', '.join('%.5f' % v for v in u['MieAbsorption_perKm']),
                                                                    u['MieAnisotropy'], u['MieExponentialDistribution_km'])),
            ('其他吸收 · 帐篷层', '(%s) · 峰 %.0f km 宽 %.0f km' % (', '.join('%.5f' % v for v in u['OtherAbsorption_perKm']), u['OtherTentDistribution']['TipAltitude_km'], u['OtherTentDistribution']['Width_km'])),
            ('地面反照率 · 多次散射', '(%s) · %.2f' % (', '.join('%.2f' % v for v in u['GroundAlbedo_linear']), u['MultiScatteringFactor']))]
    for i, (a, v) in enumerate(rows):
        d.text((40, ty + 36 + 28 * i), a, font=F(16, 'Medium'), fill=ACC); d.text((420, ty + 36 + 28 * i), v, font=F(16), fill=FG)
    nx = 1180
    d.text((nx, ty), '外观与边界', font=F(20, 'Medium'), fill=FG)
    for i, t in enumerate(notes):
        d.text((nx, ty + 36 + 28 * i), t, font=F(16), fill=DIM)
    foot(im, d, [CAPTION, '参照图由 fl_atmo.py 用同一组参数做单次散射 + 多次散射系数计算，固定曝光；太阳方向为参照假设（运行时没有太阳，由 Codex 选现有灯）。'])
    im.save(os.path.join(OUT, fname), optimize=True)


g = ATM['bodies']['agri_world']; m = ATM['bodies']['mining_moon']
atmo_board('agri_world', 'A1-agri-world-atmosphere.png', 'A1 · 青禾行星大气：轨道侧缘 / 高空 / 地面',
           ['三视角：%s；%s；%s。' % tuple(v['label'] for v in g['referenceViews']), '参照太阳：概念 K7/M0 4000 K 暖光（运行时无太阳）；单色曝光固定。'],
           [('orbit_limb', '轨道侧缘'), ('high_alt', '高空向地表'), ('ground_up', '地面仰视')],
           ['青蓝天：在类地瑞利散射上加少量红光吸收，偏青而不是标准地球蓝。', '轻度农业雾霾：Mie 约为地球的 1.25 倍；绿金色地面反照率。',
            '不复活 wpart_00001（2.2 km 灰球、距港口 36 m）；', '不用全局雾、曝光或天光把舱内洗灰；不改地形、碰撞、太阳或现有灯光。',
            '轨道侧缘只是一圈薄光带；近船巨球、深度尺度和相机相对放置由 Codex，', '依据 MAIN235 的 RadiusCm / CenterFromShipCm。'])
atmo_board('mining_moon', 'A2-mining-moon-candidate.png', 'A2 · 矿业月体候选：近似无大气、低悬浮尘',
           ['%s；%s。概念记录为无大气黑天，这里只给地平线 / 晨昏线附近一层暖灰悬浮尘微光，不复制地球蓝色大气。' % tuple(v['label'] for v in m['referenceViews'])],
           [('orbit_limb', '轨道侧缘（无蓝边）'), ('ground_up', '地面仰视（黑天，近地平线微光）')],
           ['Rayleigh = 0：天空保持黑色，星背景可见。', 'Mie 极低（约青禾的 1/15）、标高 1.5 km：只在低仰角与晨昏线出现暖灰微光。',
            '备选：完全关闭（BottomRadius 与 AtmosphereHeight 不变，散射全 0），由验收选择。', '地面反照率偏暗灰，不改地形与碰撞。'])
# ============================================================================================================ M1
im, d = board(1920, 1200, 'M1 · 导航浮标：近远识别与进近放置',
              ['可复用分件浮标（cm，+Z = 浮标轴，无碰撞）；左侧琥珀、右侧青绿（以朝船坞进近的飞船视角）；放置用 MAIN235 的 <port>/approach/<1..3>/<left|right> 候选点。',
               '世界位置固定在港口坐标系，不跟随相机；可见范围、淡出、遮挡和航线净空由 Codex 接入时核验。'])
p = pic(os.path.join(R, 'buoy_close.png'), 900); im.paste(p, (40, 150)); d.text((48, 156), 'LOD1（右侧 · 青绿）', font=F(16), fill=CYAN); d.text((40 + 900 - 200, 156), 'LOD0（左侧 · 琥珀）', font=F(16), fill=ACC)
p = pic(os.path.join(R, 'approach_gates.png'), 940); im.paste(p, (960, 150)); d.text((968, 156), '进近示意：3 对浮标，±40 m，距船坞 100 / 200 / 300 m，眼点 450 m 外', font=F(16), fill=FG)
ty = 150 + 600 + 30; bu = MK['buoy']
d.text((40, ty), '分件与 LOD', font=F(20, 'Medium'), fill=FG)
rows = [('尺寸', '高 %.0f cm · 核心半径 %.0f · 反光环半径 %.0f · %d 块反光板' % (bu['dimensionsCm']['height'], bu['dimensionsCm']['coreRadius'], bu['dimensionsCm']['reflectorRingRadius'],
                                                         bu['dimensionsCm']['reflectorPanels'])),
        ('LOD0 ≤ %d m' % MK['lod']['lod0MaxM'], '%d 三角 · %d 个分件' % (bu['meshes']['LOD0']['triangles'], len(bu['meshes']['LOD0']['parts']))),
        ('LOD1 ≤ %d m' % MK['lod']['lod1MaxM'], '%d 三角 · %d 个分件' % (bu['meshes']['LOD1']['triangles'], len(bu['meshes']['LOD1']['parts']))),
        ('远景卡 ≤ %d m' % MK['lod']['farCardMaxM'], '%d cm 面向相机光晕卡，屏幕 %d–%d px，%d m 起淡出' % (bu['meshes']['far']['cardCm'], MK['lod']['farCardMinScreenPx'], MK['lod']['farCardMaxScreenPx'],
                                                                           MK['lod']['farFadeStartM'])),
        ('屏幕高度（1280 宽、76°）', ' · '.join('%s %s px' % (k, v) for k, v in bu['screenHeightPxAt1280'].items()))]
for i, (a, v) in enumerate(rows):
    d.text((40, ty + 36 + 28 * i), a, font=F(16, 'Medium'), fill=ACC); d.text((300, ty + 36 + 28 * i), v, font=F(16), fill=FG)
idn = MK['identification']; ix = 1000
d.text((ix, ty), '识别方案', font=F(20, 'Medium'), fill=FG)
for i, t in enumerate(['左琥珀 / 右青绿：信标灯与色带同色，远景光晕同色同相闪烁。', '闪烁 %.1f Hz、亮 %.2f s；最近一对（gate 1）双闪，其余单闪。' % (idn['flashHz'], idn['flashOnS']),
                       '追光：各对相位依次错开 %.2f s，进近时朝船坞方向流动，离港时反向。' % idn['chaseOffsetS'], '反光板只反射船灯，不自发光；近处看形体，远处看灯与追光。']):
    d.text((ix, ty + 36 + 28 * i), t, font=F(16), fill=DIM)
# flash timeline
fy = ty + 36 + 28 * 4 + 30; d.text((ix, fy), '2 s 闪烁时序（gate 3 → 2 → 1，朝船坞）', font=F(16, 'Medium'), fill=FG)
for gi, g_ in enumerate((3, 2, 1)):
    yy = fy + 34 + gi * 30; d.text((ix, yy - 2), 'gate %d' % g_, font=F(15), fill=DIM); x0 = ix + 80; d.line((x0, yy + 9, x0 + 760, yy + 9), fill=LINE)
    for k in range(2):
        t0 = k * 1.0 + gi * idn['chaseOffsetS']
        for s_ in ([0.0, 0.3] if g_ == 1 else [0.0]):
            a = x0 + (t0 + s_) / 2.0 * 760; d.rectangle((a, yy, a + idn['flashOnS'] / 2.0 * 760 * (0.6 if g_ == 1 else 1), yy + 18), fill=ACC)
foot(im, d, [CAPTION, '普通飞行不加常驻速度线；浮标不生成碰撞、不改航线或安全线；远处行星 / 空间站提供大尺度参照，星背景只给转动参照。'])
im.save(os.path.join(OUT, 'M1-navigation-buoy.png'), optimize=True)
print('FL_BOARDS_OK', sorted(os.listdir(OUT)), flush=True)
