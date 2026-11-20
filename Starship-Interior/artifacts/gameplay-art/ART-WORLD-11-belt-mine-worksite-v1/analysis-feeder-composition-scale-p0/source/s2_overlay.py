# MAIN710 (Claude): 1280x720 berth-wide engineering overlay on 01-泊位原图.png (annotated, engineering only) + point / dimension table PNG + CSV.
# Overlay: the recommended set's proxies coloured per part where visible (installed-scene occlusion from the ID buffer), the section set's drum
# outline, the composition's drawn drum outline, numbered key points, an x4 inset of the cutting end, a short legend.
# Usage: python s2_overlay.py <01 png> <plan.json> <pl dir> <out overlay png> <out table png> <out csv>
import sys, os, json, math, csv
import numpy as np
from PIL import Image, ImageDraw, ImageFont
PH, PJ, PD, OUTO, OUTT, OUTC = sys.argv[1:7]
R = json.load(open(PJ)); base = Image.open(PH).convert('RGB'); W, H = base.size
F = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 13); FS = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 11); FB = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 16)
GN = ['drum', 'boom', 'mainFrame', 'hopper', 'hopperLeg', 'conveyor', 'belt', 'aFrame']
COL = {'drum': (255, 140, 40), 'boom': (240, 200, 60), 'mainFrame': (90, 200, 255), 'hopper': (120, 255, 120), 'hopperLeg': (120, 255, 120), 'conveyor': (255, 90, 200), 'belt': (255, 160, 230), 'aFrame': (180, 120, 255)}
ov = np.asarray(base).astype(float).copy(); idb = np.load(os.path.join(PD, 'idb_recommended.npy'))
for k, g in enumerate(GN):
    m = idb == k; ov[m] = ov[m] * 0.25 + np.array(COL[g]) * 0.75
img = Image.fromarray(ov.astype(np.uint8)); d = ImageDraw.Draw(img)
ids = np.load(os.path.join(PD, 'idb_section.npy')); dm = ids == 0
edge = dm & ~(np.roll(dm, 1, 0) & np.roll(dm, -1, 0) & np.roll(dm, 1, 1) & np.roll(dm, -1, 1))
for y, x in zip(*np.nonzero(edge)): d.point((x, y), fill=(0, 255, 255))
# composition's drawn drum (tooth-tip outline measured on 构图-01: hub (735, 191), 29 x 58 px)
cx, cy, rx, ry = 735.0, 190.5, 14.5, 29.0
for k in range(0, 72, 2):
    a0, a1 = 2 * math.pi * k / 72, 2 * math.pi * (k + 1) / 72; d.line([(cx + rx * math.cos(a0), cy + ry * math.sin(a0)), (cx + rx * math.cos(a1), cy + ry * math.sin(a1))], fill=(255, 40, 40), width=1)
C = R['configs']['recommended']; K = C['keyPoints']
marks = [('1', 'bitePoint'), ('2', 'lowEndReceiving'), ('3', 'mainFrameTop'), ('4', 'aFrameApex'), ('5', 'beltEnd')]
for lab, k in marks:
    x, y = K[k]['px']; d.line([(x - 3, y), (x + 3, y)], fill=(255, 255, 255)); d.line([(x, y - 3), (x, y + 3)], fill=(255, 255, 255))
# inset x4 of the cutting end, placed over the lower right
x0, y0, x1, y1 = 728, 140, 838, 200; crop = img.crop((x0, y0, x1, y1)).resize(((x1 - x0) * 4, (y1 - y0) * 4), Image.NEAREST); ix, iy = 1280 - (x1 - x0) * 4 - 10, 330
img.paste(crop, (ix, iy)); d.rectangle([ix - 1, iy - 1, ix + (x1 - x0) * 4, iy + (y1 - y0) * 4], outline=(255, 255, 255)); d.rectangle([x0, y0, x1, y1], outline=(255, 255, 255))
for lab, k in marks:
    x, y = K[k]['px']; X, Y = ix + (x - x0) * 4, iy + (y - y0) * 4
    if x0 <= x <= x1 and y0 <= y <= y1: d.ellipse([X - 9, Y - 9, X + 9, Y + 9], outline=(255, 255, 255), width=2); d.text((X + 10, Y - 18), lab, fill=(255, 255, 255), font=FB)
d.text((ix, iy - 20), '采料端 ×4（推荐尺寸，CPU 投影，已计现装遮挡）', fill=(255, 255, 255), font=F)
# legend
lx, ly = 12, 380; lines = [('工程叠图 · 设计核对，非玩家图', (255, 255, 255)), ('推荐尺寸：滚筒 Ø5.0 m（齿顶约 17 px）', COL['drum']), ('液压臂 1.2 m 方 · 主架 9.6 m 高', COL['mainFrame']),
                           ('接料斗 3.2 × 3.2 m（斗口 EL +2.8）', COL['hopper']), ('皮带 1.8 m 宽，15° 沿北壁脚向右升', COL['conveyor']), ('中段 A 架：咬岩点外 11.5 m（沿皮带）', COL['aFrame']),
                           ('青线：纵剖暂定 Ø3.2 m 齿顶（约 11 px）', (0, 255, 255)), ('红虚线：首稿画出的滚筒（齿顶约 58 px ≈ 17.7 m）', (255, 60, 60)),
                           ('①咬岩点 ②低端接料点 ③主架顶 ④中段 A 架顶 ⑤皮带续接', (255, 255, 255))]
d.rectangle([lx - 6, ly - 6, lx + 370, ly + 22 * len(lines)], fill=(10, 14, 18))
for t, c in lines: d.text((lx, ly), t, fill=c, font=F); ly += 22
img.save(OUTO)
# ---- table
st = R['station']; rows = [('点位 / 部件', '站点 X', '站点 Y', '站点 Z', '离底 EL', '原大 720p', '落点 / 说明')]
O = st['O_siteM']; EL = lambda z: z - O[2]
for lab, k, note in (('① 咬岩点（齿顶入岩 0.35 m）', 'bitePoint', '北壁立面，法线 (0.287, −0.957)'), ('滚筒中心', 'drumCentre', 'Ø5.0 m · 宽 2.8 m'), ('② 低端接料点（皮带面）', 'lowEndReceiving', '斗下皮带面；落差 1.55 m'),
                       ('斗口中心', 'hopperMouthCentre', '斗口 3.2 × 3.2 m'), ('③ 主架顶', 'mainFrameTop', '双腿门架 9.6 m'), ('④ 中段 A 架顶', 'aFrameApex', '咬岩点外水平 11.5 m（沿皮带）'), ('⑤ 皮带续接（22 m 处）', 'beltEnd', '沿北壁脚向画面右侧续接')):
    p = K[k]; rows.append((lab, '%.2f' % p['siteM'][0], '%.2f' % p['siteM'][1], '%.2f' % p['siteM'][2], '%+.2f' % EL(p['siteM'][2]), '(%.0f, %.0f)' % tuple(p['px']), note))
for grp, nm in (('hopperLegs', '接料斗腿'), ('conveyorTail', '皮带尾架'), ('mainFrame', '主架脚'), ('midAFrame', '中段 A 架脚')):
    for i, f_ in enumerate(C['feet'][grp]):
        ok = abs(f_['deltaM']) <= 0.15; rows.append(('%s %d' % (nm, i + 1), '%.2f' % f_['siteM'][0], '%.2f' % f_['siteM'][1], '%.2f' % f_['floorZ'], '%+.2f' % (f_['floorZ'] - O[2]), '',
                                                    ('直接落现装台面（rock00），调平 %+.2f m' % f_['deltaM']) if ok else ('需新增支承：落在墙脚坡上，比基准高 %.2f m' % f_['deltaM'])))
S_ = R['configs']['section']
dims = [('尺寸', '纵剖暂定', '推荐', '推荐原大投影'),
        ('滚筒齿顶直径', '3.2 m（≈%.0f px）' % S_['drumTipOutlinePx']['height'], '5.0 m', '≈%.0f px' % C['drumTipOutlinePx']['height']),
        ('咬岩高度（滚筒中心）', 'EL +3.6', 'EL +5.6', '入岩 0.35 m'),
        ('咬岩点 → 中段 A 架', '11.5 m（A–A 直线，正对相机，≈%.0f px）' % S_['biteToAFrameScreenPx'], '11.5 m（沿北壁脚的皮带）', '≈%.0f px' % C['biteToAFrameScreenPx']),
        ('接料斗口', '2.0 × 2.0 m · EL +1.9', '3.2 × 3.2 m · EL +2.8', '≈10 px 宽'), ('滚筒底 → 皮带面落差', '1.7 m（自由落差）', '1.55 m', '≈5 px'),
        ('皮带宽 / 桁架高', '1.2 m / 0.35 m', '1.8 m / 0.6 m', '可见 ≈258 px'), ('主架高', '6.6 m', '9.6 m', '可见 ≈300 px'),
        ('首稿实际画出', '齿顶 ≈58 px（≈17.7 m）', '采料端→A 架 ≈215 px', '按北壁深度 3.27 px/m')]
T = Image.new('RGB', (1500, 40 + 26 * (len(rows) + len(dims) + 4)), (250, 250, 247)); dt = ImageDraw.Draw(T)
dt.text((16, 8), 'MAIN710 · 采料端点位与尺寸（站点米；EL 以北壁前台面 z %.3f 为 0；720p 为 berth-wide 原机位投影）' % O[2], fill=(20, 20, 20), font=FB)
cw = [300, 110, 110, 90, 80, 120, 560]; y = 44
for r in rows:
    x = 16
    for k, v in enumerate(r): dt.text((x, y), str(v), fill=(150, 30, 20) if (r is rows[0]) else ((180, 40, 20) if '新增' in str(v) else (30, 30, 30)), font=F); x += cw[k]
    y += 26
y += 14; cw2 = [260, 400, 300, 260]
for r in dims:
    x = 16
    for k, v in enumerate(r): dt.text((x, y), str(v), fill=(150, 30, 20) if r is dims[0] else (30, 30, 30), font=F); x += cw2[k]
    y += 26
T.save(OUTT)
with open(OUTC, 'w', newline='', encoding='utf-8-sig') as fh:
    w = csv.writer(fh); [w.writerow(r) for r in rows]; w.writerow([]); [w.writerow(r) for r in dims]
print('OVERLAY_OK')
