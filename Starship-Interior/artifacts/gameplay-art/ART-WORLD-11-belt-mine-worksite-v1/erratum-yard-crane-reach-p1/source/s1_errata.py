# MAIN702-p1 (Claude): erratum page (annotated, review only) + erratum.json from the corrected heel.json / extra.json, the W1 / E1 zones kept from
# p0 (analytic, accepted) and the p0 whole-scene sweep scene.json (kept). Usage: python s1_errata.py <work dir> <p0 heel.json> <out.png> <out.json>
import sys, os, json, math
from PIL import Image, ImageDraw, ImageFont
WK, P0H, OUTP, OUTJ = sys.argv[1:5]
HJ = json.load(open(os.path.join(WK, 'heel.json'))); EX = json.load(open(os.path.join(WK, 'extra.json'))); SJ = json.load(open(os.path.join(WK, 'scene.json'))); Z = json.load(open(P0H))['zones']
W, E, Wm = HJ['westSide'], EX['eastSide'], HJ['W1moveHeel']
wc = [W['contact_surfaceBoundDeg'][0], W['contact_sampledDeg'][1]]; ec = [E['contact_sampledDeg'][0], E['contact_surfaceBoundDeg'][1]]   # true contact ends lie inside these
w5, e5 = W['fiveCm_bracketDeg'], E['fiveCm_bracketDeg']
cert_w5, cert_e5 = w5[0], e5[1]                                                                                  # the conservative side of each 5 cm bracket
iv = lambda a, b: [round(a, 3), round(b, 3)]
def inter(a, b):
    lo, hi = max(a[0], b[0]), min(a[1], b[1]); return iv(lo, hi) if lo < hi else None
zones = {}
for k in ('W1', 'E1'):
    hc, fs = Z[k]['hookCentre'][0], Z[k]['fullSupport2mSiteAxes'][0]
    zones[k] = {'hookCentreDeg': iv(*hc), 'fullSupport2mDeg': iv(*fs), 'hookCentre_and_boom5cmDeg': inter(hc, [-180.0, cert_w5]), 'fullSupport_and_boom5cmDeg': inter(fs, [-180.0, cert_w5])}
scn = SJ['W1move_hoisted']['parts']; pk = SJ['parkedToPick_ccw_installedHook']['parts']
mo = min(scn.values(), key=lambda v: v['sampledMinM']); mp = min(pk.values(), key=lambda v: v['sampledMinM'])
ER = {'erratumOf': ['analysis-yard-crane-reach-p0 (7228c4be, frozen)', 'erratum-yard-crane-reach-p0 (1f9c79ca, frozen; heel numbers superseded here)'],
      'engineeringReceipts': ['YardBoom701/erratum-witnesses.json', 'YardBoom701/erratum-slew.json', 'YardBoom701/erratum-review.json', 'YardBoom701/erratum-scene-independent.json'],
      'fix': 'heel samples now lie inside the 12 source triangles (yard faces 468-479) with edges, the r = 3 / 8 clip curves sampled every H / 8 on the curve itself, and refinement seeds taken nearest first; every nearest point carries its source face; empty fine windows are skipped (the p0 grid extrapolated off the triangles: -150 deg witness ~9.6 cm off the surface). Surface bound 1.125 mm.',
      'kept': ['installed geometry and boom pose', '3 m heel-joint exemption', 'fixed-axis 2 m bin, 1 m sling, hook top 46.82', 'W1 / E1 hook-centre and full-support zones (p0, accepted)', 'whole-scene sweep scene.json (p0, accepted)'],
      'boomVsXminus32Beam': {'contactBandDeg': [wc[1], ec[0]], 'contactBrackets': {'west': wc, 'east': ec}, 'fiveCmBrackets': {'west': w5, 'east': e5}, 'below5cmBandConservativeDeg': [cert_w5, cert_e5],
                             'westWitnesses': W['witness'], 'eastWitnesses': E['witness'], 'method': HJ['method']},
      'W1move': {'wholeMinM': Wm['min']['dM'], 'certainLowerM': Wm['certainLowerM'], 'boundM': Wm['boundM'], 'min': Wm['min'], 'ends': {'pick_minus150': Wm['endPick'], 'place_minus115p7': Wm['endPlace']},
                 'otherPartsMin': mo, 'otherBoundM': SJ['W1move_hoisted']['boundM'], 'governedBy': 'boom heel vs x -32 beam at the place end'},
      'zones': zones, 'zoneEdgeClearances': EX['zoneEdges'],
      'parkedToPick': {'counterClockwise': {'heel': HJ['parkedToPickHeel']['ccw'], 'heelCertainLowerM': HJ['parkedToPickHeel']['ccwCertainLowerM'], 'parkedPose': HJ['parkedToPickHeel']['parkedPose'], 'otherPartsMin': mp, 'verified': True,
                                             'notCovered': 'docked ships on the berth pad and the dynamic MAIN701 lower chord'},
                       'clockwise': {'verified': False, 'reason': 'crosses the contact band %.3f .. %.3f deg' % (wc[1], ec[0])}}}
json.dump(ER, open(OUTJ, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
F = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 16); FS = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 14); FB = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 22)
im = Image.new('RGB', (1500, 1080), (250, 250, 247)); d = ImageDraw.Draw(im)
d.text((30, 18), '勘误 p1 · 砾环南堆场吊机作业范围（臂根取点改在源三角形内；原包与 p0 勘误冻结不动）', fill=(20, 20, 20), font=FB)
x0, x1, a0, a1 = 80, 1420, -160.0, -60.0; px = lambda a: x0 + (a - a0) / (a1 - a0) * (x1 - x0)
def band(y, a, b, col, lab, h=26):
    d.rectangle([px(a), y, px(b), y + h], fill=col, outline=(60, 60, 60)); d.text((px(a) + 4, y + 4), lab, fill=(20, 20, 20), font=FS)
for a in range(-160, -59, 5):
    d.line([(px(a), 80), (px(a), 420)], fill=(228, 228, 224)); d.text((px(a) - 14, 424), str(a), fill=(90, 90, 90), font=FS)
d.text((x0, 52), '回转角（度）', fill=(40, 40, 40), font=F); y = 90
for k in ('W1', 'E1'):
    z = zones[k]; band(y, *z['hookCentreDeg'], (255, 214, 150), '%s 吊钩中心 %.3f…%.3f' % (k, *z['hookCentreDeg'])); band(y + 32, *z['fullSupport2mDeg'], (250, 190, 110), '%s 2 m 方斗落稳 %.3f…%.3f' % (k, *z['fullSupport2mDeg'])); y += 74
band(y, -160, cert_w5, (190, 230, 190), '臂架 ≥ 5 cm 至 %.4f°' % cert_w5); band(y, cert_e5, -60, (190, 230, 190), '≥ 5 cm 自 %.4f°' % cert_e5)
band(y + 32, cert_w5, cert_e5, (250, 200, 200), '< 5 cm：%.3f…%.3f；接触 %.3f…%.3f' % (cert_w5, cert_e5, wc[1], ec[0])); y += 74
d.line([(px(-150), y + 10), (px(-115.7), y + 10)], fill=(30, 30, 200), width=5); d.text((px(-150), y + 18), '西甲板 −150° 取 → W1 −115.7° 放', fill=(30, 30, 200), font=FS)
T = ['修正原因：p0 的臂根细化窗口在与源面不相交时仍追加端点，取点落到源三角形之外（−150° 见证点离真实臂面约 9.6 cm），缩小网格不能消除。',
     '  本版在 12 个源三角形（堆场面 468–479）内按重心坐标取点，含三边，并沿 r = 3 / 8 m 裁切曲线本身每 1/8 网格取点；最近点记源面号；细化 1 mm，面误差 ≤ 1.125 mm，另加 8 m × 半角步。',
     '  细化种子按距离由近到远取（p1 初跑按序号取前 60 个，曾把西端接触算成 −97.806°；已改正，见 README）。',
     '接触两端：西 %s，东 %s（二分到 1e-4°）；5 cm 两端：西 %s，东 %s。' % (wc, ec, w5, e5),
     '  −98°：%.6f m（源面 %d）；−98.215°：%.6f m；−76.191°：%.6f m（不足 5 cm，东端不能放行）；−75.97°：%.6f m。' % (W['witness']['minus98']['dM'], W['witness']['minus98']['sourceFace'], W['witness']['minus98p215']['dM'], E['witness']['minus76p191']['dM'], E['witness']['minus75p97']['dM']),
     '西甲板 → W1：全程最小 %.6f m，在放料终点 −115.7°（源面 %d，臂面点 %s → 梁点 %s），确定下限 %.6f m；' % (Wm['min']['dM'], Wm['min']['sourceFace'], Wm['min']['boomPoint'], Wm['min']['beamPoint'], Wm['certainLowerM']),
     '  起点 −150°：%.6f m（源面 %d，臂面点 %s）；其余件全场扫掠沿用 p0：采样最小 %.3f m（%s）。' % (Wm['endPick']['dM'], Wm['endPick']['sourceFace'], Wm['endPick']['boomPoint'], mo['sampledMinM'], mo['nearestPart']),
     '区间沿用 p0（已通过）：W1 中心 %s、落稳 %s；E1 中心 %s、落稳 %s，叠加 ≥ 5 cm 后至 %.4f°。' % (zones['W1']['hookCentreDeg'], zones['W1']['fullSupport2mDeg'], zones['E1']['hookCentreDeg'], zones['E1']['fullSupport2mDeg'], cert_w5),
     '现停姿 → 取料点：逆时针臂根最小 %.6f m（%.2f°，源面 %d），已验证；停靠船与 MAIN701 动态下弦未核。顺时针穿过接触区，不成立。' % (HJ['parkedToPickHeel']['ccw']['dM'], HJ['parkedToPickHeel']['ccw']['deg'], HJ['parkedToPickHeel']['ccw']['sourceFace'])]
yy = 470
for t in T:
    while t:
        d.text((30, yy), t[:96], fill=(150, 30, 20) if t.startswith(('修正', '接触', '西甲板', '区间', '现停姿')) else (40, 40, 40), font=FS); t = t[96:]; yy += 26
    yy += 4
im.save(OUTP); print('ERRATA_OK')
