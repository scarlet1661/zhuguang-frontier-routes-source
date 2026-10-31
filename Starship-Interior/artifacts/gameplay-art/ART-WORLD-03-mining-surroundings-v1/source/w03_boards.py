# ART-WORLD-03 P0 (Claude): review boards from the CPU renders and the build data (PIL only).
#   W03P0-K1..K4   the four keyframes, each current (installed) | proposed (W03) at the same synthetic pose; 1st / 3rd person pairs
#   W03P0-D1..D3   diagnostics (labelled 诊断, not player views): plan ortho pair, south-west overview pair, protection / scheme map
# Usage: python w03_boards.py <source dir> <游戏 root> <work dir>
import sys, os, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
SRC, ROOT, WORK = sys.argv[1:4]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import w03_kit as K
J = lambda *p: json.load(open(os.path.join(WORK, *p), encoding='utf-8'))
KF = J('data', 'keyframes.json'); BJ = J('data', 'build.json')
FONT = 'C:/Windows/Fonts/msyh.ttc'; f = lambda s: ImageFont.truetype(FONT, s); BG, FG, DIM, ACC, DIA = (14, 16, 20), (232, 236, 240), (160, 168, 178), (240, 200, 120), (120, 200, 240)
OUT = os.path.join(WORK, 'boards'); os.makedirs(OUT, exist_ok=True)
TW, TH = 960, 540
VIEWCN = {'first-person (cockpit)': '第一人称（驾驶舱）', 'third-person (route chase)': '第三人称（航线追尾）'}


PV = J('data', 'pit_visibility.json'); WALLS = ('N', 'W', 'E', 'S')


def wall_line(fid):
    nm = lambda w: PV['walls'][w]['name'].split('（')[0]
    litw = [nm(w) + '台阶' for w in WALLS if PV['walls'][w]['bench']['seenAndLitShare'] > 0.02]
    return '本机位可见（台阶 / 坑壁）：' + '，'.join('%s %d%% / %d%%' % (nm(w), round(100 * PV['walls'][w]['bench']['byKeyframe'][fid]), round(100 * PV['walls'][w]['face']['byKeyframe'][fid]))
                                         for w in WALLS) + '；进近方向看得到且受光的是%s和坑口，其余可见部分背光（D3 逐面标注）。' % '、'.join(litw)


def pair(path_l, path_r, title, lines, tag, out, diag=False):
    top = 60 + 23 * len(lines) + 10; W = 2 * TW + 60; H = top + 26 + TH + 60; im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im)
    d.text((24, 14), title, font=f(26), fill=DIA if diag else FG)
    for k, s in enumerate(lines):
        d.text((24, 56 + 23 * k), s, font=f(15), fill=DIM)
    for k, (p, lab) in enumerate(((path_l, '现装（当前安装：AGP005B 九件，含 VistaGround / VistaRidges）'), (path_r, '提案（W03：替换 VistaGround 底面与 VistaRidges，其余七件不变）'))):
        x0 = 20 + k * (TW + 20); im.paste(Image.open(p).convert('RGB').resize((TW, TH), Image.LANCZOS), (x0, top + 26))
        d.text((x0, top), lab, font=f(16), fill=ACC if k else FG)
    d.text((24, top + 26 + TH + 16), tag, font=f(14), fill=DIM); im.save(out, optimize=True); return out


made = []
for n, fr in enumerate(KF['keyframes'], 1):
    pre = os.path.join(WORK, 'previews', fr['id'])
    made.append(pair(pre + '_current.png', pre + '_proposed.png', 'ART-WORLD-03 P0 · 关键帧 %d/4 · %s · %s' % (n, fr['label'].split('：')[0], VIEWCN[fr['view']]),
                     [fr['label'], '合成机位（矿港无原生进近相机帧）：舰位 (%.0f, %.0f, %.0f) m，相机 (%.1f, %.1f, %.1f) m，水平视场 %.0f°。%s' % (*fr['shipB'], *fr['cameraB'], fr['hfovDeg'], '风挡处视点，机头水平，视线向下 %.0f°（假设）' % fr['glanceDownDeg'] if fr['view'].startswith('first') else '追尾 40 m、高 12 m，视线向下 %.0f°（MAIN263 风格候选，非现装默认）' % fr['glanceDownDeg']),
                      '坐标：mine_surface AGP005B Blender 系（x = UE +Y 登船侧，y = UE +X 机头，z 上），UE cm = 100·(y, x, z)。预览光照：MAIN257 太阳方向（仰角 19°，机头前偏右 14°），黑天无大气，非运行时灯光。',
                      wall_line(fr['id'])],
                     'CPU Cycles 预览（48 采样 + 降噪，Standard），不是 Unreal / GPU 画面。K-01 为参照船体（去掉座舱玻璃）。待 Codex 原生机位复核。',
                     os.path.join(OUT, 'W03P0-K%d-%s.png' % (n, fr['id']))))
for n, dg in enumerate(KF['diagnostics'], 1):
    pre = os.path.join(WORK, 'diagnostic', dg['id'])
    made.append(pair(pre + '_current.png', pre + '_proposed.png', '诊断 D%d · %s（非玩家视角，不计入四张关键帧）' % (n, dg['label'].split('：')[-1]),
                     [dg['label'] + '；K-01 停在坪上作尺度。', '用于核对整体布局：矿坑（西北）、尾矿池与坝、运矿路、废石场与坡道（东北）、石脊（北 1.0–1.9 km）、远山（4.3–8 km）。'],
                     'CPU Cycles 预览，诊断用途。', os.path.join(OUT, 'W03P0-D%d-%s.png' % (n, dg['id']))))
# ---- D3 protection / scheme map from the plan raster
R = np.load(os.path.join(WORK, 'data', 'plan_raster.npz'), allow_pickle=True); z = R['z']; cell = float(R['cell']); half = float(R['half'])
sun, _ = K.sun_dir(ROOT); gy, gx = np.gradient(np.nan_to_num(z, nan=K.GG), cell); nrm = np.dstack([-gx, -gy, np.ones_like(z)]); nrm /= np.linalg.norm(nrm, axis=2)[..., None]
lam = np.clip(nrm @ sun, 0, None); col = {'MI_W01_MoonRegolith': (132, 118, 98), 'MI_W01_MinePitRock': (96, 84, 76), 'MI_AGP005B_VHaulRoad': (160, 136, 104),
                                           'MI_AGP005B_VGravel': (112, 108, 100)}
img = np.zeros(z.shape + (3,)); sl = R['slot']
for s, c in col.items():
    img[sl == s] = c
img = img * (0.35 + 1.4 * lam)[..., None]; pz = R['pz']; ps = R['pslot']; m = np.isfinite(pz)
img[m & (ps == 'MI_AGP005B_VHaulRoad')] = (196, 168, 120); img[m & (ps == 'MI_AGP005B_VGravel')] = (150, 146, 136); img[m & (ps == 'MI_AGP005B_VPond')] = (60, 100, 108)
img[np.isfinite(R['rz'])] = (236, 206, 60)
S = 1.4; base = Image.fromarray(np.clip(img[::-1], 0, 255).astype(np.uint8)).resize((int(z.shape[1] * S), int(z.shape[0] * S)), Image.LANCZOS)
W = base.size[0] + 560; H = base.size[1] + 120; im = Image.new('RGB', (W, H), BG); im.paste(base, (20, 100)); d = ImageDraw.Draw(im)
px = lambda x, y: (20 + (x + half) / cell * S, 100 + (half - y) / cell * S)
d.text((24, 14), '诊断 D3 · 保护范围与方案平面（近区 ±650 m，北向上，2 m 栅格，MAIN257 太阳阴影）', font=f(24), fill=DIA)
d.text((24, 52), '彩色框 = 保护体积的平面投影（r4 碰撞图六个 keepout，全部 0 三角形侵入）；白线 = 进近走廊投影；保留区（现装地面分区 + 场地外廓 + 进近走廊投影），其内地形 = 现装地面 −2.105 m。', font=f(14), fill=DIM)
KO = K.keepouts(ROOT); kcol = {'translation-sweep-0.5m-margin-clamped-above-preserved-pad_0': (255, 80, 80), 'translation-sweep-0.5m-margin-clamped-above-preserved-pad_1': (255, 140, 60),
                               'translation-sweep-0.5m-margin-clamped-above-preserved-pad_2': (255, 200, 60), 'original-apron-no-new-solids_3': (120, 220, 255),
                               'approach_corridor_r2': (200, 120, 255), 'descent_column_r2': (120, 255, 160)}
for k, (mn, mx) in KO.items():
    d.rectangle([px(mn[0], mx[1]), px(mx[0], mn[1])], outline=kcol[k], width=2)
for poly in (np.array([[-40, -340], [40, -340], [40, 0], [-40, 0]]),):
    pts = [px(*p) for p in poly] + [px(*poly[0])]; d.line(pts, fill=(240, 240, 240), width=1)
for lab, (x, y) in (('矿坑：10 圈螺旋台阶 × 15 m = 深 150 m，台阶即顺时针下行运矿路', (-20, 610)), ('尾矿池（现装）+ 4.5 m 坝', (-260, 235)), ('废石场 3 × 10 m + 坡道 12.6%', (340, 430)),
                    ('选矿厂（现装 VistaYard）', (150, 40)), ('港坪（现装，不变）', (-130, -95)), ('进近走廊（保留）', (0, -250)), ('东向运矿路（现装）', (420, -40))):
    x0, y0 = px(x, y); d.text((x0 - 60, y0 - 8), lab, font=f(14), fill=(255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0))
VC = {'seenLit': (90, 230, 110), 'seenShaded': (250, 150, 50), 'hidden': (120, 120, 130)}
for t, c, kd in zip(PV['trianglesB'], PV['class'], PV['kind']):     # pit benches / faces by approach visibility (D3 legend)
    if kd != 'rim':
        d.polygon([px(*p) for p in t], fill=VC[c])
thr = np.linspace(-np.pi, np.pi, 361); rim = K.pit_point(np.full(len(thr), K.PIT['rho0']), thr)          # rim: seen and lit all round
d.line([px(*p) for p in rim], fill=VC['seenLit'], width=2)
ore = BJ['oreRoadNodes']
for a, b in zip(ore[:-1], ore[1:]):
    d.line([px(*a), px(*b)], fill=(255, 230, 120), width=3)
a, b = np.array(ore[-2]), np.array(ore[-1]); u = (b - a) / np.linalg.norm(b - a); tip = b; l = tip - 14 * u + 7 * np.array([-u[1], u[0]]); r = tip - 14 * u - 7 * np.array([-u[1], u[0]])
d.polygon([px(*tip), px(*l), px(*r)], fill=(255, 230, 120)); d.text(px(ore[2][0] + 8, ore[2][1] + 12), '运矿方向 → 选矿厂 → 货坪', font=f(14), fill=(255, 230, 120), stroke_width=2, stroke_fill=(0, 0, 0))
for fr in KF['keyframes']:
    if fr['view'].startswith('first'):
        x0, y0 = px(fr['shipB'][0], fr['shipB'][1]); d.ellipse([x0 - 5, y0 - 5, x0 + 5, y0 + 5], outline=(255, 255, 255), width=2)
        d.text((x0 + 8, y0 - 8), {'A_approach': 'A 进近舰位 (0,−200,120)', 'B_landing': 'B 落坪舰位 (0,0,25)'}[fr['group']], font=f(13), fill=(255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0))
lx = base.size[0] + 40; y = 110
for k, c in kcol.items():
    mn, mx = KO[k]; d.rectangle([lx, y + 3, lx + 18, y + 15], outline=c, width=2)
    d.text((lx + 26, y), k.replace('translation-sweep-0.5m-margin-clamped-above-preserved-pad', 'sweep'), font=f(13), fill=FG)
    d.text((lx + 26, y + 18), 'x %.1f..%.1f  y %.1f..%.1f  z %.2f..%s' % (mn[0], mx[0], mn[1], mx[1], mn[2], '%.1f' % mx[2] if mx[2] < 1e4 else '399 km'), font=f(12), fill=DIM); y += 46
y += 10
tri = {g: sum(u['triangles'] for u in BJ['units'] if u['group'] == g) for g in ('nearTerrain', 'farTerrain')}; SJ = J('data', 'seams.json')
el = next(u for u in BJ['units'] if u['unit'] == 'SM_W03_NearRefs')['elements']; cnt = lambda p: sum(1 for e in el if e['id'].startswith(p))
for s in ('近区 4 块 %d 三角形（≤ 60k），远区 4 块 %d（≤ 40k）' % (tri['nearTerrain'], tri['farTerrain']), '远区 %d 圈方环，近远边界 %d 个共享节点逐位相同' % (len(SJ['farRings']) - 1, SJ['nearFarBorderCount']),
          '近坪尺度参照：%d 道 1.8 m 防护堤，%d 根 8 m 色环杆（1 m 一段），' % (cnt('berm'), cnt('scale_pole')), '%d 块 0.8–5 m 巨石，%d 个运矿路旁半埋轮胎' % (cnt('boulder'), cnt('tyre')),
          '碰撞：全部只是提案，默认关闭（现装 NoCollision）'):
    d.text((lx, y), s, font=f(13), fill=FG); y += 22
y += 14; d.text((lx, y), '矿坑对进近方向的可见性（航线 7 点 + 4 机位，1 m 高度场射线）', font=f(14), fill=DIA); y += 26
for c, lab in (('seenLit', '进近可见且受光'), ('seenShaded', '进近可见但背光'), ('hidden', '进近看不到')):
    d.rectangle([lx, y + 3, lx + 18, y + 15], fill=VC[c]); d.text((lx + 26, y), lab, font=f(13), fill=FG); y += 22
for w in WALLS:
    s = PV['walls'][w]; b, fc = s['bench'], s['face']
    d.text((lx, y), s['name'], font=f(13), fill=FG); y += 20
    d.text((lx + 16, y), '台阶 可见 %d%%（受光 %d%%）· 坑壁 可见 %d%%（受光 %d%%）' % (round(100 * b['seenFromApproachLegShare']), round(100 * b['seenAndLitShare']),
                                                                       round(100 * fc['seenFromApproachLegShare']), round(100 * fc['seenAndLitShare'])), font=f(12), fill=DIM); y += 20
d.text((lx, y), '坑口地面一圈都可见且受光。未计远区石脊对深部坑底的遮挡。', font=f(12), fill=DIM); y += 18
d.text((lx, y), '机位：合同折线 7 点 + 合成关键帧（无原生矿港进近机位）。', font=f(12), fill=DIM)
im.save(os.path.join(OUT, 'W03P0-D3-protection-map.png'), optimize=True); made.append(os.path.join(OUT, 'W03P0-D3-protection-map.png'))
print('W03_BOARDS', len(made), flush=True)
