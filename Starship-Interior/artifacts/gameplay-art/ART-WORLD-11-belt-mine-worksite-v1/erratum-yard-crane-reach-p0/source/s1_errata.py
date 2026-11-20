# MAIN702 (Claude): erratum page (annotated, review only) + erratum.json from heel.json, extra.json, scene.json.
# Usage: python s1_errata.py <work dir> <out.png> <out.json>
import sys, os, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
WK, OUTP, OUTJ = sys.argv[1:4]
HJ = json.load(open(os.path.join(WK, 'heel.json'))); EX = json.load(open(os.path.join(WK, 'extra.json'))); SJ = json.load(open(os.path.join(WK, 'scene.json')))
E1, EA, W, Z = HJ['E1side'], EX['eastSide'], HJ['W1moveHeel'], HJ['zones']
iv = lambda a, b: [round(a, 3), round(b, 3)]
margin_west = E1['cross_5cm_deg'][0]; margin_west_c = E1['cross_5cm_plus_bound_deg'][0]; margin_east = EA['cross_5cm_deg'][0]; margin_east_c = EA['cross_5cm_plus_bound_deg'][0]
def inter(a, b):
    lo, hi = max(a[0], b[0]), min(a[1], b[1]); return iv(lo, hi) if lo < hi else None
boomOK = [-180.0, margin_west_c]                                                                                          # the band (margin_west, margin_east) is closed; the box-side part is <= margin_west
zones = {}
for k in ('W1', 'E1'):
    hc, fs = Z[k]['hookCentre'][0], Z[k]['fullSupport2mSiteAxes'][0]
    zones[k] = {'hookCentreDeg': iv(*hc), 'fullSupport2mDeg': iv(*fs), 'boomMarginOK': (inter(hc, boomOK) is not None), 'hookCentre_and_boom5cmDeg': inter(hc, boomOK), 'fullSupport_and_boom5cmDeg': inter(fs, boomOK)}
scn = SJ['W1move_hoisted']['parts']; pk = SJ['parkedToPick_ccw_installedHook']['parts']
minother = min(scn.values(), key=lambda v: v['sampledMinM']); minpk = min(pk.values(), key=lambda v: v['sampledMinM'])
ER = {'erratumOf': 'ART-WORLD-11-belt-mine-worksite-v1/analysis-yard-crane-reach-p0 (SHA256SUMS 7228c4be, frozen, unchanged)',
      'counterexamplesFrom': 'Automation/Evidence/YardBoom701/reach-engineering.json (E1 -98 deg 0.008642 m; W1 -115.7 deg 0.596562 m)',
      'kept': ['installed geometry and boom pose', '3 m heel-joint exemption (r < 3 m from the turret axis)', 'hypothetical 2 m bin in fixed site axes, 1 m sling, hook top 46.82'],
      'boomVsXminus32Beam': {'contactBandDeg': [E1['cross_0_deg'][0], EA['cross_0_deg'][0]], 'below5cmBandDeg_sampled': [margin_west, margin_east], 'below5cmBandDeg_certain': [margin_west_c, margin_east_c],
                             'boundM': E1['boundM'], 'at_minus98': E1['witness_minus98'], 'method': HJ['method']},
      'E1boundary': {'old': 'boom free from -98 (0.5 deg grid, 0.5 m samples)', 'new_5cm_sampledDeg': margin_west, 'new_5cm_certainDeg': margin_west_c, 'contactFromDeg': E1['cross_0_deg'][0],
                     'witness_minus99': E1['witness_minus99'], 'witness_minus100': E1['witness_minus100']},
      'W1move': {'old': '0.68 m', 'newHeelToBeamMinM': W['min']['dM'], 'certainLowerM': W['certainLowerM'], 'atDeg': W['min']['deg'], 'boomPoint': W['min']['boomPoint'], 'beamPoint': W['min']['beamPoint'], 'boundM': W['boundM'],
                 'ends': {'pick_minus150': W['endPick'], 'place_minus115p7': W['endPlace']}, 'otherPartsMin': minother, 'otherPartsAll': scn, 'otherBoundM': SJ['W1move_hoisted']['boundM'],
                 'wholeMoveMinM': min(W['min']['dM'], minother['sampledMinM']), 'governedBy': 'boom heel vs x -32 beam at the place end' if W['min']['dM'] <= minother['sampledMinM'] else minother['nearestPart']},
      'zones': zones, 'zoneEdgeClearances': EX['zoneEdges'],
      'parkedToPick': {'counterClockwise': {'path': '-43.60 -> 180 -> -150', 'heelToBeamMinM': HJ['parkedToPickHeel']['ccwMinM'], 'heelCertainLowerM': HJ['parkedToPickHeel']['ccwCertainLowerM'], 'atDeg': HJ['parkedToPickHeel']['ccwAtDeg'],
                                             'otherPartsMin': minpk, 'otherBoundM': SJ['parkedToPick_ccw_installedHook']['boundM'], 'verified': True,
                                             'notCovered': 'docked ships on the berth pad (not in the installed scene) - the hook passes over the pad at 11 .. 130.5 deg'},
                       'clockwise': {'heelToBeamMinM': HJ['parkedToPickHeel']['cwMinM'], 'atDeg': HJ['parkedToPickHeel']['cwAtDeg'], 'verified': False, 'reason': 'boom heel enters the x -32 beam (contact band)'}}}
json.dump(ER, open(OUTJ, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
# ---- page
F = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 16); FS = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 14); FB = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 22)
im = Image.new('RGB', (1500, 1180), (250, 250, 247)); d = ImageDraw.Draw(im)
d.text((30, 18), '勘误 · 砾环南堆场吊机作业范围（原包 analysis-yard-crane-reach-p0 冻结不动）', fill=(20, 20, 20), font=FB)
# azimuth strip -160 .. -60 with zones
x0, x1, a0, a1 = 80, 1420, -160.0, -60.0; px = lambda a: x0 + (a - a0) / (a1 - a0) * (x1 - x0)
def band(y, a, b, col, lab, h=26):
    d.rectangle([px(a), y, px(b), y + h], fill=col, outline=(60, 60, 60)); d.text((px(a) + 4, y + 4), lab, fill=(20, 20, 20), font=FS)
for a in range(-160, -59, 5):
    d.line([(px(a), 80), (px(a), 420)], fill=(228, 228, 224)); d.text((px(a) - 14, 424), str(a), fill=(90, 90, 90), font=FS)
d.text((x0, 52), '回转角（度，站点 atan2，现停姿 −43.60° 在图右外）', fill=(40, 40, 40), font=F)
y = 90
for k, col in (('W1', (255, 214, 150)), ('E1', (255, 214, 150))):
    z = zones[k]; band(y, *z['hookCentreDeg'], col, '%s 吊钩中心可达 %.3f…%.3f' % (k, *z['hookCentreDeg'])); band(y + 32, *z['fullSupport2mDeg'], (250, 190, 110), '%s 2 m 方斗完整落稳 %.3f…%.3f' % (k, *z['fullSupport2mDeg']))
    y += 74
band(y, -160, margin_west_c, (190, 230, 190), '臂架 ≥ 5 cm（计误差界）至 %.2f°' % margin_west_c); band(y, margin_east_c, -60, (190, 230, 190), '≥ 5 cm 自 %.2f°' % margin_east_c)
band(y + 32, margin_west, margin_east, (250, 200, 200), '臂根离 x −32 横梁 < 5 cm：%.2f…%.2f°（采样），接触 %.3f…%.2f°' % (margin_west, margin_east, E1['cross_0_deg'][0], EA['cross_0_deg'][0]))
y += 74
d.line([(px(-150), y + 10), (px(-115.7), y + 10)], fill=(30, 30, 200), width=5); d.text((px(-150), y + 18), '西甲板 −150° 取 → W1 −115.7° 放', fill=(30, 30, 200), font=FS)
for a, lab in ((E1['cross_5cm_deg'][0], 'E1 新边界'), (-98.0, '原报 −98°')):
    d.line([(px(a), 84), (px(a), 410)], fill=(200, 40, 40) if lab.startswith('E1') else (120, 120, 120), width=2); d.text((px(a) + 3, 396 if lab.startswith('E1') else 380), lab, fill=(200, 40, 40) if lab.startswith('E1') else (110, 110, 110), font=FS)
T = ['更正 1 · E1 边界：原包说主臂到 −98° 都不碰；工程反例 −98° 距梁 0.0086 m。连续求距（1 mm 面网格，0.005° 步，误差界 %.4f m）：' % E1['boundM'],
     '  臂根在 %.3f° 起已插入 x −32 横梁（−98° 处距离 0，点 (%.3f, %.3f, %.3f)，r %.3f m）；5 cm 净距边界 = %.2f°，计误差界取 %.2f°。' % (E1['cross_0_deg'][0], *E1['witness_minus98']['boomPoint'], E1['witness_minus98']['radialM'], margin_west, margin_west_c),
     '  另一侧：接触到 %.2f° 止，5 cm 恢复于 %.2f°（计误差界 %.2f°）。' % (EA['cross_0_deg'][0], margin_east, margin_east_c),
     '更正 2 · 西甲板 → W1 全程最小净距：原包 0.68 m；工程反例 −115.7° 为 0.5966 m（上界）。逐 0.01° 扫掠、最近处 1 mm 细化：',
     '  最小 %.4f m，在放料终点 %.1f°，臂面点 (%.3f, %.3f, %.3f)（r %.4f m，贴 3 m 豁免边）→ 梁点 (%.3f, %.3f, %.3f)；确定下限 %.4f m（误差界 %.4f m）。' % (W['min']['dM'], W['min']['deg'], *W['min']['boomPoint'], W['min']['radialM'], *W['min']['beamPoint'], W['certainLowerM'], W['boundM']),
     '  起止角：−150° 取料处 %.4f m；−115.7° 放料处 %.4f m（即全程最小）。其余件（臂其余部分、吊绳、吊钩、方斗对全场）采样最小 %.3f m（%s），误差界 %.3f m。' % (W['endPick']['dM'], W['endPlace']['dM'], minother['sampledMinM'], minother['nearestPart'], SJ['W1move_hoisted']['boundM']),
     '区间（只看回转角）：',
     '  W1：吊钩中心 %.3f…%.3f°；2 m 方斗完整落稳 %.3f…%.3f°；两段都在臂架 ≥ 5 cm 区内（W1 东缘 −109.65° 处余量 0.396 m）。' % (*zones['W1']['hookCentreDeg'], *zones['W1']['fullSupport2mDeg']),
     '  E1：吊钩中心 %.3f…%.3f°；完整落稳 %.3f…%.3f°；与臂架 ≥ 5 cm 相交后只剩 吊钩 %s、落稳 %s。' % (*zones['E1']['hookCentreDeg'], *zones['E1']['fullSupport2mDeg'], zones['E1']['hookCentre_and_boom5cmDeg'], zones['E1']['fullSupport_and_boom5cmDeg']),
     '现停姿 → 取料点：逆时针 −43.60° → 180° → −150°（现装钩高、无吊物）臂根离梁最小 %.3f m（在 %.1f°），其余件采样最小 %.3f m（%s）——已验证；' % (HJ['parkedToPickHeel']['ccwMinM'], HJ['parkedToPickHeel']['ccwAtDeg'], minpk['sampledMinM'], minpk['nearestPart']),
     '  但途中吊钩经过泊位坪上空（11°…130.5°），停靠船不在现装场景里，未核。顺时针走会在 %.2f° 臂根插梁，不成立。' % HJ['parkedToPickHeel']['cwAtDeg'],
     '保留：现装几何与主臂姿态、3 m 接头豁免、固定方向的 2 m 小斗、吊索 1 m、钩顶 46.82；不出网格、动画或新渲染。']
yy = 470
for t in T: d.text((30, yy), t, fill=(150, 30, 20) if t.startswith(('更正', '区间', '现停姿')) else (40, 40, 40), font=FS); yy += 30
im.save(OUTP); print('ERRATA_OK')
