# ART-SHIP-TL26 (Claude): deck plan drawn from layout.json at true scale (1 px = 2 cm): hull outlines at deck level, rooms, furniture footprints,
# the three routes with 64 cm capsules placed along them, the probe (stowed and at the sample pose), the sampling zone and the pilot's sight wedge,
# and the floor taken by compartmentation (vestibule, neck, pressure bulkheads) hatched. Working drawing, not a render.
# Usage: python tl_plan.py <work dir>
import sys, os, json, math
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image, ImageDraw, ImageFont
WORK = sys.argv[1]; L = json.load(open(os.path.join(WORK, 'data', 'layout.json'), encoding='utf-8')); M = {m['id']: m for m in json.load(open(os.path.join(WORK, 'data', 'mechanisms.json'), encoding='utf-8'))['mechanisms']}
CK = json.load(open(os.path.join(WORK, 'data', 'check.json'), encoding='utf-8'))['info']
S = 0.5; X0, X1, Y0, Y1 = -1360.0, 1400.0, -760.0, 700.0; W, H = int((X1 - X0) * S) + 480, int((Y1 - Y0) * S) + 110
F = lambda n: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', n); f14, f16, f20, f26 = F(14), F(16), F(20), F(26)
def px(p): return ((X1 - p[0]) * S, (p[1] - Y0) * S + 70)          # bow to the left, starboard down (as seen from above with the nose pointing left)
im = Image.new('RGB', (W, H), (247, 247, 244)); d = ImageDraw.Draw(im, 'RGBA')
def rect(x0, y0, x1, y1, **kw): a, b = px((x0, y0)), px((x1, y1)); d.rectangle([min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])], **kw)
def poly(pts, **kw): d.polygon([px(p) for p in pts], **kw)
def line(pts, **kw): d.line([px(p) for p in pts], **kw)
hc, hs = L['hulls']['crew'], L['hulls']['sample']; wc = math.sqrt(hc['innerR'] ** 2 - hc['axisZ'] ** 2); ws = math.sqrt(hs['innerR'] ** 2 - hs['axisZ'] ** 2)
# outer hull silhouettes (plan) in light grey
rb = lambda x: 210 if x >= -200 else 210 + (170 - 210) * (-200 - x) / 840.0
sil = [(x, hc['axisY'] - rb(x)) for x in np.linspace(-1040, 1150, 40)] + [(1150 + 150 * math.sin(a), hc['axisY'] - 210 * math.cos(a)) for a in np.linspace(0, math.pi / 2, 12)] + [(1150 + 150 * math.sin(a), hc['axisY'] + 210 * math.cos(a)) for a in np.linspace(math.pi / 2, 0, 12)] + [(x, hc['axisY'] + rb(x)) for x in np.linspace(1150, -1040, 40)]
poly(sil, fill=(225, 228, 226), outline=(120, 124, 122)); rect(-1300, hc['axisY'] - 138, -1060, hc['axisY'] + 138, fill=(205, 207, 206), outline=(120, 124, 122))
sx0, sx1 = hs['x']; sil2 = [(-30, hs['axisY'] - 250), (672, hs['axisY'] - 250)] + [(672 + 100 * math.sin(a), hs['axisY'] - 250 * math.cos(a)) for a in np.linspace(0, math.pi / 3, 8)] + [(672 + 100 * math.sin(a), hs['axisY'] + 250 * math.cos(a)) for a in np.linspace(math.pi / 3, 0, 8)] + [(-30, hs['axisY'] + 250)] + [(-30 - 100 * math.sin(a), hs['axisY'] + 250 * math.cos(a)) for a in np.linspace(0, math.radians(78), 8)] + [(-30 - 100 * math.sin(a), hs['axisY'] - 250 * math.cos(a)) for a in np.linspace(math.radians(78), 0, 8)]
poly(sil2, fill=(225, 228, 226), outline=(120, 124, 122)); rect(140, -60, 360, 100, fill=(215, 218, 216), outline=(120, 124, 122))
# rooms (floor at deck level)
COL = {'helm': (214, 226, 236), 'vestibule': (250, 226, 170), 'duty_room': (226, 236, 222), 'rest_cabin': (232, 226, 240), 'machinery': (214, 214, 214), 'prep_room': (190, 226, 222), 'analysis_lab': (240, 244, 246), 'neck': (250, 226, 170)}
NAME = {'helm': '观察席 / 驾驶', 'vestibule': '前室（气闸）', 'duty_room': '值班间 + 连接厅', 'rest_cabin': '休息舱', 'machinery': '机舱', 'prep_room': '准备间（样本侧）', 'analysis_lab': '分析间（洁净侧）', 'neck': '过渡舱'}
for r in L['rooms']:
    if r['hull'] == 'crew': rect(r['x'][0], hc['axisY'] - wc, r['x'][1], hc['axisY'] + wc, fill=COL[r['id']], outline=(90, 94, 92))
    elif r['hull'] == 'sample': rect(r['x'][0], hs['axisY'] - ws, r['x'][1], hs['axisY'] + ws, fill=COL[r['id']], outline=(90, 94, 92))
    else: rect(r['x'][0], r['y'][0], r['x'][1], r['y'][1], fill=COL[r['id']], outline=(90, 94, 92))
poly([(1150, hc['axisY'] - wc), (1197, hc['axisY'] - 163), (1237, hc['axisY'] - 124), (1268, hc['axisY'] - 49), (1272, hc['axisY']), (1268, hc['axisY'] + 49), (1237, hc['axisY'] + 124), (1197, hc['axisY'] + 163), (1150, hc['axisY'] + wc)], fill=COL['helm'], outline=(90, 94, 92))
# compartmentation overhead: hatch the vestibule, the neck and the pressure bulkheads
def hatch(x0, y0, x1, y1):
    a, b = px((x1, y0)), px((x0, y1)); xa, ya, xb, yb = a[0], a[1], b[0], b[1]
    for k in range(int(-(yb - ya)), int(xb - xa), 9):
        p0 = (max(xa, xa + k), ya + max(0, -k)); t = min(xb - p0[0], yb - p0[1]); d.line([p0, (p0[0] + t, p0[1] + t)], fill=(200, 120, 20, 200), width=1)
for r in L['rooms']:
    if r.get('isolation'):
        if r['hull'] == 'crew': hatch(r['x'][0], hc['axisY'] - wc, r['x'][1], hc['axisY'] + wc)
        else: hatch(r['x'][0], r['y'][0], r['x'][1], r['y'][1])
for xb_, hull in ((880, 'c'), (690, 'c'), (-200, 'c'), (400, 's')):
    yc, w = (hc['axisY'], wc) if hull == 'c' else (hs['axisY'], ws); rect(xb_ - 4, yc - w, xb_ + 4, yc + w, fill=(200, 120, 20))
rect(167.5, hc['axisY'] - wc, 172.5, hc['axisY'] + wc, fill=(110, 114, 112)); rect(650, hs['axisY'] - ws, 656, hs['axisY'] + ws, fill=(110, 114, 112))
# furniture / obstacles
for o in L['obstacles']:
    if o[0].startswith(('bulkhead', 'partition', 'neck_wall')): continue
    col = (255, 200, 60) if o[0].startswith('rail') else (150, 156, 160); rect(o[1], o[2], o[3], o[4], fill=col, outline=(70, 74, 76))
# door openings (white gaps) and platform
for k, dd in L['doors'].items(): rect(dd['opening'][0], dd['opening'][1], dd['opening'][2], dd['opening'][3], fill=(255, 255, 255), outline=(40, 120, 200))
for x0_, x1_, y0_, y1_ in ((740, 840, hc['axisY'] + wc, -84), (740, 840, hc['axisY'] - wc - 20, hc['axisY'] - wc)): rect(x0_, y0_, x1_, y1_, fill=(255, 255, 255), outline=(40, 120, 200))
poly(L['platform']['polygon'], fill=(205, 208, 196), outline=(60, 64, 60))
rm = L['ramp']; rect(745, rm['hinge'][1] - 255, 835, rm['hinge'][1], fill=(205, 208, 196), outline=(60, 64, 60)); d.text(px((835, rm['hinge'][1] - 250)), '登船坡道 38°（放下）', fill=(40, 44, 40), font=f14)
# probe: beam, stowed and sample pose; sampling zone; port
pr = M['probe']; sl = pr['slewAxisUECm']; rect(752, 263, 918, 297, fill=(120, 124, 128))
for pose, col in (('stowed', (30, 30, 30)), ('sample', (200, 60, 30))):
    J = pr['poses'][pose]['joints']; line([J['J1'][:2], J['J2'][:2], J['J3'][:2], J['tip'][:2]], fill=col, width=5)
    for j in ('J1', 'J2', 'J3'): c = px(J[j][:2]); d.ellipse([c[0] - 5, c[1] - 5, c[0] + 5, c[1] + 5], fill=col)
Z = L['sight']['zone']; rect(Z['centre'][0] - Z['halfX'], Z['centre'][1] - Z['halfY'], Z['centre'][0] + Z['halfX'], Z['centre'][1] + Z['halfY'], fill=(240, 150, 40, 70), outline=(200, 90, 20)); d.text(px((Z['centre'][0] + 85, Z['centre'][1] + 95)), '近场采样区', fill=(160, 70, 10), font=f16)
pc = px(L['port']['centre'][:2]); d.ellipse([pc[0] - 9, pc[1] - 9, pc[0] + 9, pc[1] + 9], outline=(220, 100, 20), width=3)
# pilot sight wedge
E = L['sight']['eye']; poly([E[:2], (Z['centre'][0] + Z['halfX'], Z['centre'][1] - Z['halfY']), (Z['centre'][0] + Z['halfX'], Z['centre'][1] + Z['halfY']), (Z['centre'][0] - Z['halfX'], Z['centre'][1] + Z['halfY'])], fill=(60, 140, 230, 40), outline=(60, 140, 230))
# routes with capsules
RC = {'R1_sample': (220, 100, 20), 'R1_prep_operator': (20, 140, 130), 'R1_analyst': (20, 140, 130), 'R2_pilot': (40, 110, 220), 'R3_rest_to_watch': (140, 60, 190), 'R4_probe_service': (90, 90, 90)}
for rid, r in L['routes'].items():
    P = [p[:2] for p in r['points']]; line(P, fill=RC[rid], width=3 if r['kind'] == 'walk' else 4)
    if r['kind'] == 'walk':
        acc = 0.0
        for a, b in zip(P, P[1:]):
            a, b = np.array(a), np.array(b); seg = np.linalg.norm(b - a); t = (110 - acc) % 110
            while t <= seg: c = px(a + (b - a) * t / seg); d.ellipse([c[0] - 16, c[1] - 16, c[0] + 16, c[1] + 16], outline=RC[rid], width=2); t += 110
            acc = (acc + seg) % 110
        c = px(P[-1]); d.ellipse([c[0] - 16, c[1] - 16, c[0] + 16, c[1] + 16], fill=RC[rid] + (120,), outline=RC[rid], width=2)
    else:
        for p in P: c = px(p); d.rectangle([c[0] - 5, c[1] - 5, c[0] + 5, c[1] + 5], fill=RC[rid])
# labels: numbered badges in the rooms, the list and the legend in a panel on the right
PX = int((X1 - X0) * S) + 16
for k, r in enumerate(L['rooms']):
    yc = hc['axisY'] if r['hull'] == 'crew' else hs['axisY'] if r['hull'] == 'sample' else 10; xm = (r['x'][0] + r['x'][1]) / 2; c = px((xm, yc + (wc - 30 if r['hull'] == 'crew' else ws - 30 if r['hull'] == 'sample' else 0)))
    d.ellipse([c[0] - 13, c[1] - 13, c[0] + 13, c[1] + 13], fill=(255, 255, 255), outline=(30, 34, 32), width=2); tw = d.textlength(str(k + 1), font=f16); d.text((c[0] - tw / 2, c[1] - 11), str(k + 1), fill=(30, 34, 32), font=f16)
    d.text((PX, 96 + k * 30), '%d  %s  %.1f m²%s' % (k + 1, NAME[r['id']], r['floorM2'], '  （分舱）' if r.get('isolation') else ''), fill=(30, 34, 32), font=f16)
d.text((20, 14), '听澜 TL-26 轻型勘探船 · 甲板平面与三条路线（工作图，1 px = 2 cm；船首朝左，右舷朝下）', fill=(20, 24, 22), font=f26)
OV = L['compartmentOverhead']; y = 96 + len(L['rooms']) * 30 + 26
leg = [((220, 100, 20), ['R1 样本：采样区 → 接收口 → 准备间台面', '→ 隔窗 → 分析台（方块 = 交接点）']), ((20, 140, 130), ['R1 人员：准备间操作员、分析员各走各的，', '分析员不进准备间']),
       ((40, 110, 220), ['R2 驾驶员：登船口 → 前室 → 观察席；', '蓝色扇形 = 坐姿转向右舷低看采样区', '（网格点可见 %.0f%%）' % CK['sight']['visiblePercent']]),
       ((140, 60, 190), ['R3 第二名船员：休息舱 → 连接厅 → 值班位；', '过渡舱门、准备间门关闭时照常通行']), ((90, 90, 90), ['R4 检修：前室右舷门 → 检修平台', '→ 收回的探头旁']),
       ((200, 120, 20), ['斜线 / 橙色 = 分舱占去的地板：', '前室 %.1f + 过渡舱 %.1f + 压力隔壁 %.1f' % (OV['vestibule'], OV['neck'], OV['pressureBulkheads']), '= %.1f m²，占加压地板 %.1f m² 的 %.1f%%' % (OV['totalM2'], OV['pressurisedFloorM2'], OV['sharePercent'])])]
for col, lines in leg:
    d.rectangle([PX, y + 4, PX + 30, y + 20], fill=col)
    for ln in lines: d.text((PX + 40, y), ln, fill=(30, 34, 32), font=f16); y += 24
    y += 10
for k, ln in enumerate(['圆圈 = 直径 64 cm 的站立胶囊（现装角色，高 178 cm），', '沿路线每 1.1 m 放一个；各路线最小余量见 data/check.json。', '黑色折线 = 探头收回 / 检修位，红色 = 采样位。']): d.text((PX, y + 8 + k * 24), ln, fill=(60, 64, 62), font=f16)
d.line([px((-1300, 640)), px((1300, 640))], fill=(40, 44, 42), width=2)
for xx in (-1300, 0, 1300): d.line([px((xx, 630)), px((xx, 650))], fill=(40, 44, 42), width=2)
d.text(px((120, 652)), '全长 26.0 m', fill=(40, 44, 42), font=f16)
os.makedirs(os.path.join(WORK, 'views'), exist_ok=True); im.save(os.path.join(WORK, 'views', 'TL26_plan_routes.png')); print('TL_PLAN_OK', im.size)
