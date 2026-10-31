# ART-WORLD-01-P0 (Claude): data/layer-manifest.json and the review boards.
#   W01-1-system-overview   three projections; row 1 TRUE-SCALE schematic (true radii, sub-pixel bodies marked), row 2 PRESENTATION composite
#                           (declared per-body magnification, proposed orbits); two true-scale local insets (agri_world neighbourhood with the
#                           haven -> meadow route and the proposed rounded corner; mining_moon + parent candidate)
#   W01-2-route-pairs       the same-route cockpit / external pairs (departure, bypass, quantum exit, approach)
#   W01-3-departure-sequence contact sheet of the departure sequence + motion metrics (star shift = rotation only; near parallax)
#   W01-4-bodies-and-sky    body / sky candidates from real vantage points (true scale, w01_far) + port illumination table
# Usage: python w01_boards.py <source dir> <游戏 root> <work dir>
import sys, os, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
SRC, ROOT, WORK = sys.argv[1:4]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import w01_common as C, w01_far as F, w01_scene as SCN
J = lambda n: json.load(open(os.path.join(WORK, 'data', n), encoding='utf-8'))
LAY = J('system-layout.json'); RT = J('routes.json')['routes']; SH = J('flight-shots.json'); MM = J('motion-metrics.json')
P = LAY['proposed']; BOD = {b['id']: b for b in P['bodies']}; LOC = {l['id']: l for l in LAY['baseline']['snapshot']['locations']}
SITES = {s['locationId']: s for s in P['portSites']}
NAMES = {'haven': '启明港', 'relay': '远望站', 'meadow': '麦穗站', 'agri_surface': '青禾地表港', 'mine_surface': '石脊矿港'}
BNAME = {'primary_star': '主恒星（候选）', 'agri_world': 'agri_world（青禾）', 'mining_moon': 'mining_moon（矿业月体）', 'warm_giant': '母巨星候选'}
FONT = 'C:/Windows/Fonts/msyh.ttc'; FONTB = 'C:/Windows/Fonts/msyhbd.ttc'
BG, FG, MUT, ACC, WARN, OK_ = (13, 16, 20), (232, 236, 240), (150, 158, 168), (96, 210, 220), (240, 175, 70), (120, 200, 130)
COL = {'primary_star': (255, 196, 120), 'agri_world': (110, 200, 170), 'mining_moon': (175, 165, 150), 'warm_giant': (215, 180, 120)}
CAPTION = 'CPU 概念图：恒星位置、母子关系、轨道与自转都是提案（proposed），baseline 坐标未改；非 Unreal / GPU 画面，不代表航行时间或物理'
_f = {}
OUT = os.path.join(WORK, 'previews'); os.makedirs(OUT, exist_ok=True)


def font(sz, bold=False):
    k = (sz, bold)
    if k not in _f:
        _f[k] = ImageFont.truetype(FONTB if bold and os.path.isfile(FONTB) else FONT, sz)
    return _f[k]


def canvas(w, h, title, sub):
    im = Image.new('RGB', (w, h), BG); d = ImageDraw.Draw(im)
    d.text((40, 22), title, font=font(34, True), fill=FG); d.text((40, 72), sub, font=font(18), fill=MUT); d.text((40, h - 38), CAPTION, font=font(16), fill=MUT)
    return im, d


# ---------------------------------------------------------------- layer manifest
def ref(path):
    p = os.path.join(ROOT, path)
    return {'path': path, 'sha256': C.sha(p) if os.path.isfile(p) else None}


GA = C.GA
near_rep = json.load(open(os.path.join(WORK, 'reports', 'near-shots.json'), encoding='utf-8'))['linked']
manifest = {'schema': 'world01-layer-manifest/1', 'units': 'system metres float64 (+Y up); near layers metres in their location frame; UE cm = 100 * (-back, right, up)',
            'layers': {
                'near': {'intent': 'ship-scale parallax: berths, buoys, terrain and facilities, fixed in the location frame (never camera attached); true scale; <= ~2 km',
                         'previewTransform': 'Blender: (x, -z, y) of (system - shot anchor), float64 subtraction first; scale 1.0',
                         'locations': {
                             'haven': {'assets': [near_rep['SRC_haven_006A_LOD0'], near_rep['SRC_haven_006B_LOD0'],
                                                  ref(GA + 'ART-GP-006-main175-marker-slot/staging/SHA256SUMS.txt')], 'frame': 'station165', 'status': 'CPU-passed (MAIN174), not installed',
                                       'renderedHere': True},
                             'meadow': {'assets': [near_rep['SRC_meadow_Module'], ref('Starship-Interior/artifacts/stellar-concepts-main165-r4/data/proxies_meadow.json')],
                                        'frame': 'station165', 'status': 'concept only (no production FBX)', 'renderedHere': True},
                             'relay': {'assets': [ref('Starship-Interior/artifacts/stellar-concepts-main165-r4/work/stations/station_relay.blend'),
                                                  ref('Starship-Interior/artifacts/stellar-concepts-main165-r4/data/proxies_relay.json')], 'frame': 'station165',
                                       'status': 'concept only; anchor proxy here', 'renderedHere': False},
                             'agri_surface': {'assets': [ref(GA + 'ART-GP-005/staging/SHA256SUMS.txt'), ref(GA + 'ART-GP-006C-qinghe/staging-near-r2/SHA256SUMS.txt'),
                                                         ref(GA + 'ART-GP-006C-qinghe/staging-far/SHA256SUMS.txt')], 'frame': 'surface005',
                                              'status': 'pad kit + Qinghe terrain / facilities (CPU-passed); the far terrain reaches +-18 km', 'renderedHere': False},
                             'mine_surface': {'assets': [ref(GA + 'ART-GP-005B/staging/SHA256SUMS.txt')], 'frame': 'surface005',
                                              'status': 'pad kit only; the 190 m pit is a MAIN165 concept', 'renderedHere': False}},
                         'buoys': dict(near_rep['SRC_buoy_left'], placement='MAIN235 <port>/approach/<1..3>/<left|right>: +-40 m, 100 / 200 / 300 m; left amber, right teal',
                                       markers=ref(C.FLIGHT01 + '/markers.json')),
                         'ship': {'source': ref(GA + 'ART-GP-010-K01-defense-grey-v1/staging-p1-socket-fix/source/k01d_prep.py'), 'note': 'current K-01 import reference (GP010 prep, read only)'}},
                'mid': {'intent': 'direction and scale: body silhouettes, limb / cloud / day-night, distant facilities; 2 km .. 1e9 km',
                        'previewTransform': 'w01_far: analytic spheres in TRUE scale (float64), no preview scaling; distant stations 2..200 km as FLIGHT-01 far-card-sized beacons',
                        'bodies': {'agri_world': {'maps': ['textures/T_W01_agri_world_albedo.png', 'textures/T_W01_agri_world_clouds.png', 'textures/T_W01_agri_world_night.png'],
                                                  'atmosphere': ref(C.FLIGHT01 + '/atmosphere.json'), 'limbRamp': ref(C.FLIGHT01 + '/textures/T_ATM_agri_world_limbRamp.png')},
                                   'mining_moon': {'maps': ['textures/T_W01_mining_moon_albedo.png'], 'atmosphere': 'FLIGHT-01 airless candidate (Rayleigh 0)',
                                                   'limbRamp': ref(C.FLIGHT01 + '/textures/T_ATM_mining_moon_limbRamp.png')},
                                   'warm_giant': {'maps': ['textures/T_W01_warm_giant_albedo.png'], 'appearanceId': 'sky_mining_parent_candidate', 'rings': BOD['warm_giant']['rings'],
                                                  'status': 'proposal; ring shadow / daylight need a separate review'}},
                        'lookParameters': {k: v for k, v in SCN.LOOK.items()}, 'exposure': SCN.EXPOSURE, 'whiteBalance': SCN.WHITE_BALANCE.round(5).tolist()},
                'far': {'intent': 'stable star field and the primary star direction; responds to camera attitude only at local travel scale',
                        'previewTransform': 'directions at infinity (no translation, no speed streaks)', 'starfield': {'catalogue': 'data/starfield-catalog.json',
                                                                                                                       'equirect': 'textures/T_W01_StarField_equirect.png'},
                        'primaryStar': {k: P['star'][k] for k in ('teffK', 'radiusMetres', 'colorLinear', 'luminositySolar')},
                        'lighting': 'one sun lamp from the proposed star direction per active location (Codex picks / aims the existing DirectionalLight); starDiscCastsShadow false '
                                    '(StellarEnvironment168); planet-shine fill is a CPU approximation'},
                'quantum': {'intent': 'separate effect layer, never moves stars or destinations', 'effects': ref(C.FLIGHT01 + '/effects.json')}},
            'viewDistanceIntent': {'near': '<= 2 km true geometry (LOD0 <= 400 m, LOD1 <= 1500 m for buoys per FLIGHT-01)', 'mid': '2 km .. 1e9 km impostor / analytic body',
                                   'far': 'infinity'}}
json.dump(manifest, open(os.path.join(WORK, 'data', 'layer-manifest.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
# ---------------------------------------------------------------- board 1: system overview
S = np.array(P['star']['centerMetres'])
PTS = {'primary_star': S, **{b: np.array(BOD[b]['centerMetres']) for b in ('agri_world', 'mining_moon', 'warm_giant')}}
RAD = {'primary_star': P['star']['radiusMetres'], **{b: BOD[b]['radiusMetres'] for b in ('agri_world', 'mining_moon', 'warm_giant')}}
PROJ = [('俯视 X–Z（沿 −Y 看，+Z 朝下）', 0, 2, -1), ('正视 X–Y（沿 −Z 看，+Y 朝上）', 0, 1, 1), ('侧视 Z–Y（沿 +X 看，+Y 朝上）', 2, 1, 1)]
allp = np.array(list(PTS.values()) + [np.array(l['frame']['origin']) for l in LOC.values()])
PW, PHt = 700, 560
MAG = {'primary_star': 4.0, 'agri_world': 250.0, 'mining_moon': 400.0, 'warm_giant': 40.0}


GROUPS = [('青禾组：agri_world + 启明港 / 麦穗站 / 青禾地表港', ['agri_world'], ['haven', 'meadow', 'agri_surface']),
          ('矿月组：mining_moon + 母巨星候选 + 石脊矿港', ['mining_moon', 'warm_giant'], ['mine_surface']), ('relay 远望站', [], ['relay'])]


def fit(points, ax_h, ax_v, w, h, margin):
    lo, hi = points.min(0), points.max(0); c = (lo + hi) / 2
    k = min((w - 2 * margin) / max(hi[ax_h] - lo[ax_h], 1.0), (h - 2 * margin - 40) / max(hi[ax_v] - lo[ax_v], 1.0))
    return c, k


def panel(ax_h, ax_v, sgn, present):
    """one projection on its own canvas (clipped); true scale or presentation composite"""
    pim = Image.new('RGB', (PW, PHt), BG); pd = ImageDraw.Draw(pim)
    pts = allp
    if present:                                                          # frame the proposed orbits around the star
        orb = []
        for b in ('agri_world', 'warm_giant'):
            o = BOD[b]['orbit']; n = np.array(o['normal']); r0 = PTS[b] - S; e2 = np.cross(n, r0)
            orb.append([S + r0 * math.cos(t) + e2 * math.sin(t) for t in np.linspace(0, 2 * math.pi, 181)])
        pts = np.vstack([allp] + [np.array(o) for o in orb])
    c, k = fit(pts, ax_h, ax_v, PW, PHt, 40)
    tp = lambda p: (PW / 2 + (p[ax_h] - c[ax_h]) * k, PHt / 2 + 20 - sgn * (p[ax_v] - c[ax_v]) * k)
    for r in RT:                                                         # every runtime route polyline (thin)
        pd.line([tp(np.array(q)) for q in r['points']], fill=(60, 80, 96), width=1)
    if present:
        for b, o in zip(('agri_world', 'warm_giant'), orb):
            pd.line([tp(q) for q in o], fill=COL[b], width=1)
    for b, p in PTS.items():
        x, y = tp(p); rr = RAD[b] * k * (MAG[b] if present else 1.0); rd = max(rr, 2.5)
        pd.ellipse((x - rd, y - rd, x + rd, y + rd), outline=COL[b], fill=COL[b] if rr < 2.5 else None, width=1)
    for lid, l in LOC.items():
        x, y = tp(np.array(l['frame']['origin'])); pd.rectangle((x - 2, y - 2, x + 2, y + 2), fill=FG)
    x, y = tp(S); rr = RAD['primary_star'] * k * (MAG['primary_star'] if present else 1.0)
    t = '主恒星候选 R %.0f km%s' % (RAD['primary_star'] / 1e3, '' if present else '（%.1f px）' % rr); tw = pd.textlength(t, font=font(13))
    pd.text((x + max(rr, 3) + 5 if x + 5 + tw < PW - 8 else x - max(rr, 3) - 5 - tw, y - 22), t, font=font(13), fill=COL['primary_star'])
    for t, bs, ls in GROUPS:                                             # one label per group of coincident points, flipped left near the edge
        p = PTS[bs[0]] if bs else np.array(LOC[ls[0]]['frame']['origin']); x, y = tp(p)
        t = t + ('' if present or not bs else '（真实半径 < 1 px）'); tw = pd.textlength(t, font=font(13))
        pd.text((x + 8 if x + 8 + tw < PW - 8 else x - 8 - tw, y + 4), t, font=font(13), fill=COL[bs[0]] if bs else FG)
    gm = 10e9 * k; pd.line((20, PHt - 24, 20 + gm, PHt - 24), fill=FG, width=2); pd.text((24, PHt - 46), '10 Gm（0.067 AU）', font=font(13), fill=FG)
    pd.text((12, 8), ('表现合成：天体放大 恒星×%g 青禾×%g 月体×%g 巨星×%g；彩环 = 提案圆轨道（投影）' % (MAG['primary_star'], MAG['agri_world'], MAG['mining_moon'], MAG['warm_giant']))
            if present else '真实比例示意：天体按真实半径画，细线 = 现行 20 条航线', font=font(13), fill=MUT)
    pd.rectangle((0, 0, PW - 1, PHt - 1), outline=(40, 46, 54))
    return pim


im, d = canvas(2400, 1760, 'ART-WORLD-01 P0 · 首个星系总体布局', 'baseline = MAIN253 快照（坐标 / 半径 / 地点框架未改）；恒星、母子关系、轨道与自转为提案；青禾组与矿月组的细节见下方真实比例插图')
for i, (name, ah, av, sg) in enumerate(PROJ):
    x0 = 40 + i * (PW + 30)
    d.text((x0, 112), name, font=font(20, True), fill=ACC)
    im.paste(panel(ah, av, sg, False), (x0, 145)); im.paste(panel(ah, av, sg, True), (x0, 145 + PHt + 30))


def inset(x0, y0, w, h, centre, half, ax_h, ax_v, sgn, title, items, routes):
    pim = Image.new('RGB', (w, h), BG); pd = ImageDraw.Draw(pim); k = min(w, h - 40) / 2 / half
    tp = lambda p: (w / 2 + (p[ax_h] - centre[ax_h]) * k, h / 2 + 16 - sgn * (p[ax_v] - centre[ax_v]) * k)
    for pts, col in routes:
        pd.line([tp(q) for q in pts], fill=col, width=2)
    for kind, p, r, col, lab in items:
        x, y = tp(p)
        if kind == 'disc':
            pd.ellipse((x - r * k, y - r * k, x + r * k, y + r * k), outline=col, width=2)
        elif kind == 'ring':
            pd.ellipse((x - r * k, y - r * k, x + r * k, y + r * k), outline=col, width=1)
        else:
            pd.rectangle((x - 3, y - 3, x + 3, y + 3), fill=col)
        if lab:
            pd.text((x + 6, y - 8), lab, font=font(13), fill=col)
    bar = 10 ** math.floor(math.log10(half)); pd.line((14, h - 20, 14 + bar * k, h - 20), fill=FG, width=2)
    pd.text((16, h - 42), '%g km' % (bar / 1e3), font=font(13), fill=FG)
    pd.rectangle((0, 0, w - 1, h - 1), outline=(40, 46, 54)); pd.rectangle((0, 0, w - 1, 30), fill=BG); pd.text((10, 6), title, font=font(15, True), fill=ACC)
    im.paste(pim, (x0, y0))


A = PTS['agri_world']; rt = next(r for r in RT if r['origin'] == 'haven' and r['destination'] == 'meadow')
byp = next(s for s in SH['shots'] if s['id'] == 'BYP-cp')['ship']['position']
items = [('disc', A, RAD['agri_world'], COL['agri_world'], 'agri_world R 6000 km'), ('ring', A, RAD['agri_world'] + 300e3, (70, 110, 100), '禁入 R+300 km')]
items += [('pt', np.array(LOC[l]['frame']['origin']), 0, FG, '%s %s' % (l, NAMES[l])) for l in ('haven', 'meadow', 'agri_surface')]
items += [('pt', np.array(rt['points'][1]), 0, WARN, 'hub（运行时折点）'), ('pt', np.array(byp), 0, ACC, 'BYP 采样点')]
inset(40, 1300, 1150, 420, A + np.array([2.5e6, 5.5e6, 0]), 1.15e7, 0, 1, 1, '插图 1 · 青禾近域（真实比例，正视 X–Y）：启明港 → 麦穗站 现行折线（灰）与提案圆角（青）',
      items, [(rt['points'], (120, 130, 140)), ([np.array(q) for q in SH['route']['proposedCruisePath']], ACC)])
Gm = PTS['warm_giant']; Mo = PTS['mining_moon']
items2 = [('disc', Gm, RAD['warm_giant'], COL['warm_giant'], None), ('ring', Gm, BOD['warm_giant']['rings']['outerMetres'], (150, 130, 90), None),
          ('pt', Gm + np.array([0.0, -1.6e8, 0.0]), 0, BG, '母巨星候选 R 60000 km，环外缘 129000 km'),
          ('disc', Mo, RAD['mining_moon'], COL['mining_moon'], None), ('pt', np.array(LOC['mine_surface']['frame']['origin']), 0, FG, 'mining_moon + 石脊矿港（月半径 1800 km，此比例 < 1 px）')]
toM = [r for r in RT if r['destination'] == 'mine_surface']
inset(1220, 1300, 1140, 420, (Gm + Mo) / 2, 5.0e8, 2, 1, 1, '插图 2 · 矿业月体与母巨星候选（真实比例，侧视 Z–Y）：月体距巨星 650000 km；进矿港航线（灰）离巨星 ≥ %.1f R' %
      P['parentBody']['routeClearanceRadii'], items2, [(r['points'][-2:], (120, 130, 140)) for r in toM])
im.save(os.path.join(OUT, 'W01-1-system-overview.png'), optimize=True)
# ---------------------------------------------------------------- board 2: route pairs
PH = {'DEP': '离港（启明港出港走廊）', 'BYP': '天体绕行（青禾北极上空圆角）', 'EXI': '量子退出（麦穗站前 50 km）', 'APP': '进近（麦穗站前 260 m）'}
im, d = canvas(2400, 150 + 4 * 600 + 60, 'ART-WORLD-01 P0 · 同一路线 启明港 → 麦穗站：第一 / 第三人称对照',
               '座舱 = 现装眼位与 FOV 76；外部 = 离港用默认轨道（回看船体与港区），其余三段用玩家拖拽半圈（看行进方向，非默认）；时间线与圆角 / 滚转为合成提案')
for i, pair in enumerate(('DEP', 'BYP', 'EXI', 'APP')):
    y = 140 + i * 600; d.text((40, y), '%s · %s' % (pair, PH[pair]), font=font(22, True), fill=ACC)
    for j, v in enumerate(('cp', 'ext')):
        s = next(x for x in SH['shots'] if x['id'] == '%s-%s' % (pair, v)); im.paste(Image.open(os.path.join(WORK, 'frames', s['id'] + '.png')).resize((960, 540), Image.LANCZOS), (40 + j * 1000, y + 40))
    s = next(x for x in SH['shots'] if x['id'] == pair + '-cp'); sr = s['sourceRelative']
    lines = ['t = %.1f s（合成）' % s['sampleTimeS'], '青禾高度 %.0f km' % sr['agriAltitudeKm'], '距启明港 %.0f km' % (np.linalg.norm(sr['havenLocalUEm']) / 1e3),
             '距麦穗站 %.1f km' % (np.linalg.norm(sr['meadowLocalUEm']) / 1e3), '量子层：%s' % ('关' if s['quantumLayer'] == 'off' else '另层，本图不画')]
    for k_, t in enumerate(lines):
        d.text((2010, y + 60 + 30 * k_), t, font=font(17), fill=FG)
im.save(os.path.join(OUT, 'W01-2-route-pairs.png'), optimize=True)
# ---------------------------------------------------------------- board 3: departure sequence + motion metrics
fr = SH['sequence']['frames']; pick = list(range(0, len(fr), 5)); nrow = -(-len(pick) // 4)
im, d = canvas(2400, 150 + 2 * (nrow * 250 + 40) + 560, 'ART-WORLD-01 P0 · 离港 3 秒确定性序列（12 fps）',
               '沿出港走廊 40 → 64 m/s 并开始 22° 爬升转向（合成）；浮标与港区产生视差，星空只随姿态转动，青禾方向随位置与姿态改变')
y = 130
for view in ('cp', 'ext'):
    d.text((40, y), '座舱第一人称' if view == 'cp' else '外部默认机位', font=font(20, True), fill=ACC); y += 34
    for n, i in enumerate(pick):
        x = 40 + (n % 4) * 590; yy = y + (n // 4) * 250
        im.paste(Image.open(os.path.join(WORK, 'frames', 'SEQ_%s_%03d.png' % ('coc' if view == 'cp' else 'ext', i))).resize((570, 320), Image.LANCZOS).crop((0, 0, 570, 230)), (x, yy))
        d.text((x + 6, yy + 4), '第 %d 帧 · %.2f s' % (i, fr[i]['timeS']), font=font(14), fill=FG)
    y += nrow * 250 + 40
rows = [r for r in MM['rows'] if r['view'] == 'external' and 'attitudeChangeDeg' in r]
series = [('starMeanShiftPx', ACC, '星点平均位移 px（只由姿态决定）'), ('buoyMedianShiftPx', WARN, '浮标位移中位数 px（近景视差）'),
          ('stationMeanShiftPx', OK_, '港区锚点平均位移 px'), ('agriCentreShiftPx', (190, 150, 230), '青禾中心方向位移 px')]
cw, chh = 530, 300
for n, (k, col, lab) in enumerate(series):
    cx0, cy0 = 40 + n * (cw + 30), y + 30; d.rectangle((cx0, cy0, cx0 + cw, cy0 + chh), outline=(40, 46, 54))
    vals = [(r.get(k) or 0.0) for r in rows]; vmax = max(vals) or 1.0
    pts = [(cx0 + 15 + i * (cw - 30) / max(1, len(rows) - 1), cy0 + chh - 15 - v / vmax * (chh - 70)) for i, v in enumerate(vals)]
    d.line(pts, fill=col, width=3); d.text((cx0 + 12, cy0 + 8), lab, font=font(15), fill=col); d.text((cx0 + 12, cy0 + 30), '纵轴最大 %.1f px / 帧' % vmax, font=font(13), fill=MUT)
dev = max((r.get('starShiftMinusRotationOnlyPx') or 0) for r in MM['rows'])
d.text((40, y + chh + 44), '外部默认机位，相邻帧（12 fps）；星点位移与“只转姿态”预测之差最大 %.2g px（= 星空不随平移滑动）；浮标贴近相机时位移跳大属透视正常' % dev,
       font=font(16), fill=FG)
im.save(os.path.join(OUT, 'W01-3-departure-sequence.png'), optimize=True)
# ---------------------------------------------------------------- board 4: bodies and sky from real vantage points + illumination table
scene = SCN.build(ROOT, WORK)


def view_from(pos, look, up, fov, w=760, h=428):
    rot = C.look_rotation(np.asarray(look) - np.asarray(pos), up)
    img, _, _ = F.render(scene, {'pos': list(pos), 'rot': rot, 'fov': fov}, w, h, ss=2)
    return Image.fromarray(F.lin_to_srgb8(F.tonemap(img / SCN.WHITE_BALANCE, SCN.EXPOSURE)))


Ah = PTS['agri_world']; sA = C.unit(S - Ah); up = np.array([0.0, 1.0, 0.0])
side = C.unit(np.cross(sA, up)); mp = np.array(LOC['mine_surface']['frame']['origin']); mu = np.array(LOC['mine_surface']['frame']['up'])
hv = Ah + C.unit(np.array(LOC['haven']['frame']['origin']) - Ah) * (6.0e6 + 1.595e6); rad_h = C.unit(hv - Ah)
tan_h = C.unit(side - (side @ rad_h) * rad_h); beta = math.asin(6.0e6 / np.linalg.norm(hv - Ah)) + math.radians(3)
limb_look = hv + (-rad_h * math.cos(beta) + tan_h * math.sin(beta)) * 1e6           # just above the horizon of the haven-altitude view
sM = C.unit(S - PTS['mining_moon']); sideM = C.unit(np.cross(sM, up))
views = [('青禾 · 晨昏线与云层（距中心 20000 km，相位约 90°）', Ah + side * 2.0e7, Ah, up, 40),
         ('青禾 · 夜侧灯光与晨昏辉光（距中心 16000 km，背光）', Ah - sA * 1.6e7 + up * 2e6, Ah, up, 50),
         ('青禾 · 侧缘大气（启明港高度 1595 km，望向地平线）', hv, limb_look, rad_h, 50),
         ('矿业月体 · 无大气岩质（距中心 9000 km，相位约 90°）', PTS['mining_moon'] + sideM * 9e6, PTS['mining_moon'], up, 30),
         ('石脊矿港仰望 · 母巨星候选（仰角 %.0f°，视径 %.1f°）' % (P['parentBody']['elevationAtMinePortDeg'], P['parentBody']['angularDiameterAtMinePortDeg']),
          mp + mu * 2.0, PTS['warm_giant'], mu, 60),
         ('远望站视角 · 主恒星与两天体方向（真实视径）', np.array(LOC['relay']['frame']['origin']), S, up, 60)]
im, d = canvas(2400, 1520, 'ART-WORLD-01 P0 · 天体、恒星与星空候选（真实比例 numpy 渲染）', '视角都在真实位置；云 / 夜灯 / 月面为程序化 CPU 候选，大气用 FLIGHT-01 侧缘渐变；不是 UE SkyAtmosphere')
for i, (t, pos, look, upv, fov) in enumerate(views):
    x = 40 + (i % 3) * 790; y = 120 + (i // 3) * 500; vi = view_from(pos, look, upv, fov)
    if i == 5:                                                           # relay: mark the true directions of the sub-pixel bodies
        vd = ImageDraw.Draw(vi); rot = C.look_rotation(np.asarray(look) - np.asarray(pos), upv); tx = math.tan(math.radians(fov) / 2); ty = tx * 428 / 760
        for b in ('agri_world', 'mining_moon', 'warm_giant'):
            v = rot @ C.unit(PTS[b] - pos)
            if v[2] > 0 and abs(v[0] / v[2]) < tx and abs(v[1] / v[2]) < ty:
                px, py = (v[0] / v[2] / tx + 1) / 2 * 760, (1 - v[1] / v[2] / ty) / 2 * 428
                vd.ellipse((px - 7, py - 7, px + 7, py + 7), outline=COL[b], width=1)
                vd.text((px + 10, py - 8), '%s %.3f°' % (BNAME[b], C.angular_diameter_deg(RAD[b], np.linalg.norm(PTS[b] - pos))), font=font(13), fill=COL[b])
            else:
                off = math.degrees(math.acos(np.clip(v[2], -1, 1)))
                vd.text((10, 400 - 18 * ('agri_world', 'mining_moon', 'warm_giant').index(b)), '%s 在画面外：离视轴 %.0f°，视径 %.3f°' %
                        (BNAME[b], off, C.angular_diameter_deg(RAD[b], np.linalg.norm(PTS[b] - pos))), font=font(13), fill=COL[b])
    im.paste(vi, (x, y + 32)); d.text((x, y), t, font=font(17, True), fill=ACC)
ty = 1130; d.text((40, ty), '各港冻结时刻光照（提案恒星）', font=font(20, True), fill=ACC); ty += 36
hdr = ['地点', '天体', '太阳高度', '当地时', '纬度', '恒星视径', '阴影']
xs = [40, 260, 470, 620, 760, 900, 1060]
for x, h in zip(xs, hdr):
    d.text((x, ty), h, font=font(16, True), fill=MUT)
for n, s in enumerate(P['portSites']):
    yy = ty + 30 + 28 * n
    vals = ['%s %s' % (s['locationId'], NAMES[s['locationId']]), s['bodyId'] or '—', '%.1f°' % s['sunElevationDeg'],
            ('%.1f h' % s['localSolarHour']) if s.get('localSolarHour') is not None else '—', ('%.1f°' % s['latDeg']) if s.get('latDeg') is not None else '—',
            '%.2f°' % s['starAngularDiameterDeg'], '、'.join(s['inShadowOf']) or '无']
    for x, v in zip(xs, vals):
        d.text((x, yy), v, font=font(16), fill=FG)
st = P['star']; d.text((1300, ty), '主恒星候选：%s，%g K，%.2f R☉，%.3f L☉' % (st['class'], st['teffK'], st['radiusSolar'], st['luminositySolar']), font=font(17), fill=FG)
d.text((1300, ty + 30), '距青禾 %.4f AU（等效地球日照）；baseline 原点方案使两地表港入夜，作备选' % st['habitableDistanceAU'], font=font(17), fill=FG)
ag = BOD['agri_world']; d.text((1300, ty + 60), '青禾自转轴倾角 %.1f°，地表港北纬 %.0f°，春分附近午后' % (ag['spin']['obliquityDeg'], 50), font=font(17), fill=FG)
gb = P['parentBody']; d.text((1300, ty + 90), '母巨星候选（MAIN165 原样）：R 60000 km、月距 650000 km、土星质量；与青禾轨道间距 %.2f 互 Hill 半径' % gb['agriGiantSeparationMutualHill'],
                             font=font(17), fill=FG)
im.save(os.path.join(OUT, 'W01-4-bodies-and-sky.png'), optimize=True)
print('W01_BOARDS_OK', flush=True)
