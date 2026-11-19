# MAIN646: (1) same-camera pairs (game capture of the installed P0 hangar from Hangar646 | CPU before = P0 | CPU after = P0 + increment), (2) unfolded
# sight-line section from the berth-after eye, (3) errata: ship-fit r1 (geometric clearance vs full loading verdict, from Hangar646/operations.json) and the
# off-station airlock planar distance. The P0 package is not touched.   Usage: python c2_sheets.py <gallery dir> <P0 hangar dir> <render dir> <out dir>
import os, sys, json, math, hashlib, numpy as np
from PIL import Image, ImageDraw, ImageFont
GL, HG, RND, OUT = sys.argv[1:5]; os.makedirs(OUT, exist_ok=True); F = lambda s: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', s); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
def RECT(dr, box, **kw):
    (a, b), (c, e2) = box; dr.rectangle([min(a, c), min(b, e2), max(a, c), max(b, e2)], **kw)
GAME = r'C:\Users\A\Documents\ChatGPT\游戏'; EV = os.path.join(GAME, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'Hangar646'); P0 = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art', 'ART-WORLD-10-outer-hub-exterior-v1', 'candidate-neighbour-hangar-p0')
G = json.load(open(os.path.join(GL, 'gallery.json'), encoding='utf-8')); L0 = json.load(open(os.path.join(HG, 'layout.json'), encoding='utf-8')); OPS = json.load(open(os.path.join(EV, 'operations.json'), encoding='utf-8')); FIT0 = json.load(open(os.path.join(P0, 'data', 'ship-fit.json'), encoding='utf-8'))
# ---------------------------------------------------------------- (1) pairs
M = {}
for vid, game, title in (('berth', 'berth-after.png', '泊位回望（Hangar646 berth-after 原眼点与朝向）'), ('arrival', 'arrival-after.png', '正常进港（Hangar646 arrival-after 原机位）')):
    b, a = Image.open(os.path.join(RND, 'BG_%s_before.png' % vid)).convert('RGB'), Image.open(os.path.join(RND, 'BG_%s_after.png' % vid)).convert('RGB'); gp = os.path.join(EV, '720', game)
    lb, la = np.asarray(b, float) @ [0.2126, 0.7152, 0.0722], np.asarray(a, float) @ [0.2126, 0.7152, 0.0722]; m = np.abs(la - lb) > 6; ys, xs = np.where(m)
    M[vid] = {'pixelsChanged': int(m.sum()), 'box': [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if m.any() else None, 'gameCapture': {'path': 'Starship-Unreal-Lab/Automation/Evidence/Hangar646/720/' + game, 'sha256': sha(gp)}}
    panels = [('游戏实拍：已隔离导入的 P0 邻库（Hangar646 720p，%s…）' % sha(gp)[:12], Image.open(gp).convert('RGB')), ('CPU 前：现装站体 + P0 邻库', b), ('CPU 后：+ 楼梯塔与屋面检修廊（合成预览，非实拍）', a)]
    W = 1280 * 3 + 48; sh = Image.new('RGB', (W, 720 + 92), (18, 24, 28)); d = ImageDraw.Draw(sh); d.text((10, 8), title + ' · 720p 原大 · CPU 两张同光照（WORLD-04 预览太阳）', font=F(22), fill=(240, 240, 240))
    for i, (cap, im) in enumerate(panels): x = i * 1304; sh.paste(im, (x, 86)); d.text((x + 6, 50), cap, font=F(18), fill=(255, 200, 120) if 'CPU 后' in cap else (220, 220, 220))
    sh.save(os.path.join(OUT, 'pair_%s_720.png' % vid))
# ---------------------------------------------------------------- (2) unfolded sight-line section
V = G['berthAfterView']; EYE = np.array(V['eye']); X1 = L0['dimensions']['outer'][1]; ROOF_TOP = L0['dimensions']['roofUndersideM'] + 1.0; DECK = L0['dimensions']['deckTopM']; WALK = ROOF_TOP + 0.3
W, H = 1800, 900; sh = Image.new('RGB', (W, H), (18, 24, 28)); d = ImageDraw.Draw(sh, 'RGBA'); S = 11.0; SV = 2.6; ox, oy = 70, 720; P = lambda r, z: (ox + r * S, oy - (z - DECK) * S * SV)
d.text((24, 14), '视线剖面（展开）：泊位回望原眼点 → 七榀检修廊门架', font=F(26), fill=(240, 240, 240)); d.text((24, 52), '每榀门架沿各自的视线方位展开到同一张纵剖面；灰 = P0 库体屋檐线（遮挡边），实线 = 眼点擦过屋檐的视线；绿 = 门架露出部分', font=F(15), fill=(170, 180, 186))
d.line([P(0, DECK), P(150, DECK)], fill=(90, 92, 96), width=2); ex, ey = P(0, EYE[2]); d.ellipse([ex - 6, ey - 6, ex + 6, ey + 6], fill=(255, 255, 255)); d.text(P(0.8, EYE[2] + 0.8), '眼点 z 4.5', font=F(14), fill=(255, 255, 255))
for v in V['frames']:
    x = v['frameX']; az = math.atan2(70.0 - EYE[1], x - EYE[0]); r_frame = v['horizontalDistanceM']
    # occluding edge: the P0 roof's east overhang edge x = X1 + 0.5 (top z ROOF_TOP) along this azimuth
    r_edge = (X1 + 0.5 - EYE[0]) / math.cos(az); z_need = EYE[2] + (ROOF_TOP - EYE[2]) * r_frame / r_edge
    d.line([P(0, EYE[2]), P(r_frame + 3, EYE[2] + (ROOF_TOP - EYE[2]) * (r_frame + 3) / r_edge)], fill=(255, 255, 255, 70), width=1)
    RECT(d, [P(r_edge - 0.4, DECK), P(r_edge + 0.4, ROOF_TOP)], fill=(110, 112, 116, 120))
    top = WALK + 3.5; lo = max(WALK, min(top, z_need)); RECT(d, [P(r_frame - 0.3, WALK), P(r_frame + 0.3, top)], fill=(120, 120, 120)); RECT(d, [P(r_frame - 0.3, lo), P(r_frame + 0.3, top)], fill=(90, 230, 120))
    d.text(P(r_frame - 1.0, top + 0.9), '%.0f' % v['depthFromBackWallM'], font=F(13), fill=(200, 200, 200)); d.text(P(r_frame - 1.6, WALK - 0.25), '%d%%' % round(v['visibleShare'] * 100), font=F(13), fill=(90, 230, 120))
d.text((24, 92), '竖向放大 2.6 倍。数字：离东背墙的库深（m）；百分比：射线核对的可见比例', font=F(15), fill=(200, 200, 200))
d.text((24, 118), '屋面走道顶 z %.2f，门架顶 z %.2f；最远一榀（库深 36 m）露出顶部 %d%%' % (WALK, WALK + 3.5, round(V['frames'][-1]['visibleShare'] * 100)), font=F(14), fill=(200, 200, 200))
for r in range(0, 151, 25): d.text((P(r, DECK)[0] - 10, P(r, DECK)[1] + 8), '%d m' % r, font=F(13), fill=(170, 170, 170))
y = 800
for line_ in ('楼梯塔东面可见 %d%%；门架在 720p 上从 x %.0f 排到 %.0f 像素、顶边从 y %.0f 到 %.0f，沿库深逐榀变小。' % (round(V['towerEastFaceVisibleShare'] * 100), V['frames'][0]['screenTop720'][0], V['frames'][-1]['screenTop720'][0], V['frames'][0]['screenTop720'][1], V['frames'][-1]['screenTop720'][1]),
              '眼点与朝向：Hangar646 berth-after（X −3200 Y 1800 Z 450 cm，P −0.278448 Y 154.680313，FOV 62）；遮挡核对对象：41 个现装站件 + P0 邻库。'):
    d.text((24, y), line_, font=F(15), fill=(220, 225, 228)); y += 28
sh.save(os.path.join(OUT, 'sightline-section.png'))
# ---------------------------------------------------------------- (3) errata
k1 = OPS['k01']; c3 = OPS['c03']; dock = OPS['largeDock']
FIT1 = {'basis': 'MAIN646 E644-04 / E644-05 and Automation/Evidence/Hangar646/operations.json (%s…); P0 data/ship-fit.json kept unchanged in its package' % sha(os.path.join(EV, 'operations.json'))[:12],
 'C03 雪鸮': {'geometry': {'door': FIT0['fit']['C03 雪鸮']['door'], 'park': FIT0['fit']['C03 雪鸮']['park'], 'liftFlapToSouthWallM': 2.52, 'cartSweepM': 1.70, 'cartSpareEachSideM': 0.41, 'stairFootToNorthWallM': 2.52, 'note': 'geometric clearance only (P0 values)'},
              'fullLoading': {'released': False, 'reason': 'the installed four-bay unloading track puts the receive centre at site y %.1f m, %.1f m beyond the south inner wall (y %.1f); the current route does not release loading in this hangar' % (c3['outsideSouthWall'][0]['siteM'][1], c3['maxCentreOvershootM'], c3['southWallY']), 'source': 'operations.json c03 (route from Content/Vessels/C03/bindings.json)'},
              'verdict': {'door': True, 'park': True, 'loadingGeometry': True, 'loadingWithInstalledRoute': False}},
 'K01 红隼': {'geometry': {'door': FIT0['fit']['K01 红隼']['door'], 'park': FIT0['fit']['K01 红隼']['park'], 'boardingFullOpenShipLocalM': k1['boarding']['fullOpenShipLocalM'], 'boardingToNorthWallM': k1['boardingNorthWallMarginAtFullExtensionM'], 'source': k1['boarding']['source']},
              'fullLoading': {'released': False, 'reason': 'installed rover park position at site y %.0f m, %.0f m beyond the north inner wall; the inbound route crosses the north wall' % (k1['roverParkSiteY'], k1['roverBeyondNorthWallM']), 'source': k1['source']},
              'verdict': {'door': True, 'park': True, 'boardingGeometry': True, 'loadingWithInstalledRoute': False}},
 'offStationDock': {'airlockTubePlanarLengthM': round(dock['planarTubeLengthM'], 2), 'eastWestComponentM': 7.0, 'finalHeadingForPortSideToStation': dock['finalHeadingForPortSideWest'], 'hallConnection': dock['hallConnection'], 'erratum': 'P0 text said "7 m airlock tube": the tube (113, 133) -> (120, 137) is 8.06 m in plan, 7 m of it east-west; the port side faces the station with the final heading -Y'}}
json.dump(FIT1, open(os.path.join(OUT, 'ship-fit-r1.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
W, H = 1700, 560; sh = Image.new('RGB', (W, H), (18, 24, 28)); d = ImageDraw.Draw(sh); d.text((24, 14), '勘误 · 北辰邻库作业表 r1（P0 原件保留）', font=F(26), fill=(240, 240, 240))
d.text((24, 52), '几何余量与"按现装路线能否装卸"分列；数据来自 MAIN646 与 Hangar646/operations.json', font=F(15), fill=(170, 180, 186))
cols = [24, 290, 420, 540, 820, 1080]; hdr = ['船', '过库门', '停妥', '装卸几何余量', '按现装路线装卸', '原因（工程实测）']
for x, h_ in zip(cols, hdr): d.text((x, 100), h_, font=F(17), fill=(170, 180, 186))
rows = [('雪鸮 C-03', '可以', '可以', '有：翻板到南墙 2.52 m', '不放行', '收货中心 y 47.5，越南内墙 2.5 m'), ('红隼 K-01', '可以', '可以', '有：登船机构到北墙 2.74 m', '不放行', '搬运车归位 y 88，越北内墙 18 m')]
yy = 140
for r in rows:
    for i, (x, t) in enumerate(zip(cols, r)): d.text((x, yy), t, font=F(18), fill=(255, 120, 120) if t == '不放行' else ((120, 255, 160) if t in ('可以',) else (235, 235, 235)))
    yy += 44
d.text((24, yy + 10), 'P0 表中雪鸮"装卸：可以"只代表几何余量，不是完整装卸结论；红隼的登船机构包络改用工程实测（101 档源姿态保守包络最外至右舷 7.26 m）。', font=F(15), fill=(220, 225, 228))
d.text((24, yy + 40), '站外对接：气闸管两端平距 %.2f m（东西向分量 7 m），左舷靠站的最终艏向 −Y；去大厅的封闭通道仍缺。P0 文字"7 m 气闸管"应以此为准。' % dock['planarTubeLengthM'], font=F(15), fill=(220, 225, 228))
d.text((24, yy + 70), '本表只勘误 P0 的作业结论与气闸平距；P0 包（6dfaa5f6）与已做的隔离验收不需要重验。', font=F(15), fill=(170, 180, 186))
sh.save(os.path.join(OUT, 'errata-ship-fit-r1.png'))
json.dump(M, open(os.path.join(OUT, 'frame-metrics.json'), 'w', encoding='utf-8', newline='\n'), indent=1); print(json.dumps(M))
