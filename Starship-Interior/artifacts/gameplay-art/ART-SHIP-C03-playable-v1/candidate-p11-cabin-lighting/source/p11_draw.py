# ART-SHIP-C03 candidate-p11-cabin-lighting (Claude): two plain layout drawings from the frozen geometry (PIL, no render).
#   plan.png    - top view of the cabin: walls / bays / cabinets cut at Z 100, lamps, beam footprints on the floor, mechanism sweeps, pilot view wedge
#   sections.png - left: cross-section X -330 (service aisle + cooling cabinet A); right: longitudinal section Y 0 (stair, flight deck, helm)
# Usage: python p11_draw.py <work dir>
import sys, os, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.argv_backup = list(sys.argv); WORK = sys.argv[1]
import importlib.util
spec = importlib.util.spec_from_file_location('lay', os.path.join(HERE, 'p11_layout.py'))      # reuse the measured geometry (it re-runs the layout and its checks)
lay = importlib.util.module_from_spec(spec); spec.loader.exec_module(lay)
LAY = json.load(open(os.path.join(WORK, 'lighting-layout.json'), encoding='utf-8')); LAMPS = LAY['lights']
FONT = os.path.join(lay.LAB, 'SourceData', 'RuntimeCabin', 'NotoSansSC.ttf'); f14 = ImageFont.truetype(FONT, 14); f16 = ImageFont.truetype(FONT, 16); f20 = ImageFont.truetype(FONT, 20)
COL = {'SM_C03_Interior': (120, 110, 100), 'SM_C03_Deck': (90, 95, 105), 'SM_C03_Cooling_A': (40, 120, 160), 'SM_C03_Cooling_B': (40, 120, 160), 'SM_C03_Hull': (175, 180, 185)}
ZONE = {'service aisle': (230, 150, 20), 'cooling service face': (30, 150, 220), 'boarding entry': (40, 170, 90), 'helm': (200, 60, 160)}
def slice_tris(axis, c):
    """segments where the plane coord[axis] = c cuts the frozen triangles, with the owner"""
    T = lay.T; d = T[:, :, axis] - c; s = np.sign(d); out = []
    for i in np.nonzero((s.min(1) < 0) & (s.max(1) > 0))[0]:
        pts = []
        for a, b in ((0, 1), (1, 2), (2, 0)):
            if (d[i, a] < 0) != (d[i, b] < 0): t = d[i, a] / (d[i, a] - d[i, b]); pts.append(T[i, a] + t * (T[i, b] - T[i, a]))
        if len(pts) == 2: out.append((pts[0], pts[1], lay.OWN[i][0], lay.OWN[i][1]))
    return out
# ------------------------------------------------------------------ plan
W, H = 1500, 820; S = 0.46; X0, Y0 = 760, 410                                       # px = X0 + (x - (-250)) * S ; py = Y0 - y * S   (starboard up)
P = lambda x, y: (X0 + (x + 250) * S, Y0 - y * S)
im = Image.new('RGB', (W, H), (250, 250, 248)); dr = ImageDraw.Draw(im)
for a, b, own, piece in slice_tris(2, 100.0):
    if own == 'SM_C03_Hull' and not piece.startswith('hull_shell'): continue
    dr.line([P(a[0], a[1]), P(b[0], b[1])], fill=COL[own], width=2 if own != 'SM_C03_Hull' else 1)
for k, (lo, hi) in lay.MECH.items():
    if 'Gear' in k or 'gear' in k: continue
    dr.rectangle([P(lo[0], hi[1]), P(hi[0], lo[1])], outline=(200, 80, 80), width=1)
    dr.text(P(lo[0], hi[1]), k.split('/')[0], fill=(190, 70, 70), font=f14)
e = np.array([842.0, 0]); th = math.radians(38)
for yaw in (0.0,):
    for s_ in (-1, 1): q = e + 260 * np.array([math.cos(th * s_), math.sin(th * s_)]); dr.line([P(*e), P(*q)], fill=(200, 60, 160), width=1)
dr.text(P(980, -150), '驾驶员前视 76°', fill=(200, 60, 160), font=f14)
for l in LAMPS:
    p = np.array(l['positionUECm']); c = ZONE[l['zone']]; fl = lay.floor(p[0], p[1], p[2] - 1, exclude=('cold_',))[0]; hgt = p[2] - fl
    if l['lightPreset']['unityType'] == 'spot' and l['directionUE'][2] < -0.99:
        r = min(math.tan(math.radians(l['lightPreset']['spotAngleDeg'] / 2 * 0.7)) * hgt, 260); x, y = P(p[0], p[1]); dr.ellipse([x - r * S, y - r * S, x + r * S, y + r * S], outline=c, width=1)
    if l['directionUE'][2] > -0.99 or l['lightPreset']['unityType'] == 'point':
        a = np.array(l['aimPointUECm']); dr.line([P(p[0], p[1]), P(a[0], a[1])], fill=c, width=2)
    x, y = P(p[0], p[1]); dr.ellipse([x - 7, y - 7, x + 7, y + 7], fill=c, outline=(0, 0, 0)); dr.text((x + 9, y - 22), l['id'], fill=(20, 20, 20), font=f14)
dr.text((20, 14), '雪鸮 C-03 舱内照明布置 · 平面（Z 100 剖切，右为船首，上为右舷）', fill=(0, 0, 0), font=f20)
lg = [('检修通道', 'service aisle'), ('制冷柜操作面', 'cooling service face'), ('登船入口', 'boarding entry'), ('驾驶台', 'helm')]
for i, (t, z) in enumerate(lg): dr.ellipse([20, 52 + i * 24, 34, 66 + i * 24], fill=ZONE[z]); dr.text((42, 48 + i * 24), t, fill=(0, 0, 0), font=f16)
dr.text((20, H - 110), '圆：吊顶聚光在地面的主要照区（锥角 × 0.7）', fill=(60, 60, 60), font=f14); dr.text((20, H - 90), '线：作业灯 / 点光的瞄准方向', fill=(60, 60, 60), font=f14); dr.text((20, H - 70), '红框：机构扫掠范围（舱门、货梯、登船梯、内门）', fill=(190, 70, 70), font=f14)
dr.text((20, H - 30), '布置图，非渲染；亮度由工程在真实光照下校准。坐标：船体厘米。', fill=(90, 90, 90), font=f14)
im.save(os.path.join(WORK, 'plan.png'), optimize=True)
# ------------------------------------------------------------------ sections
W2, H2 = 1500, 760; im = Image.new('RGB', (W2, H2), (250, 250, 248)); dr = ImageDraw.Draw(im)
def panel(ox, oy, s, horiz_axis, cut_axis, cut, hrange, title, lamps, extra=None):
    Q = lambda h, z: (ox + (h - hrange[0]) * s, oy - (z + 60) * s)
    for a, b, own, piece in slice_tris(cut_axis, cut):
        if own == 'SM_C03_Hull' and not piece.startswith('hull_shell'): continue
        ha, hb = (a[horiz_axis], b[horiz_axis])
        if max(ha, hb) < hrange[0] or min(ha, hb) > hrange[1]: continue
        dr.line([Q(ha, a[2]), Q(hb, b[2])], fill=COL[own], width=2)
    for li, l in enumerate(lamps):
        p = np.array(l['positionUECm']); a = np.array(l['aimPointUECm']); c = ZONE[l['zone']]
        dr.line([Q(p[horiz_axis], p[2]), Q(a[horiz_axis], a[2])], fill=c, width=2); x, y = Q(p[horiz_axis], p[2]); dr.ellipse([x - 7, y - 7, x + 7, y + 7], fill=c, outline=(0, 0, 0))
        dr.line([(x, y), (x + 14, y - 30 - 22 * li)], fill=(150, 150, 150), width=1); dr.text((x + 16, y - 40 - 22 * li), '%s  X %.0f  Z %.0f' % (l['id'], p[0], p[2]), fill=(20, 20, 20), font=f14)
    if extra: extra(Q)
    dr.text((ox, 40), title, fill=(0, 0, 0), font=f16)
near = lambda x0, w: [l for l in LAMPS if abs(l['positionUECm'][0] - x0) <= w]
def aisle_extra(Q):
    for y, z, t in ((200, 130, '站姿眼高 160'), (230, 70, '蹲姿眼高 100')): x_, y_ = Q(y, z); dr.text((x_ - 40, y_), t, fill=(90, 90, 90), font=f14)
    x1, y1 = Q(277, 106.5); x2, y2 = Q(277, 133.5); dr.line([(x1, y1), (x2, y2)], fill=(0, 160, 200), width=5); dr.text((x2 + 6, y2 - 4), '柜面屏', fill=(0, 120, 170), font=f14)
panel(30, 700, 0.62, 1, 0, -330.0, (-480, 480), '横剖 X −330：检修通道（Y 123–277）与制冷柜 A 操作面；作业灯在 X −440 投影到此剖面', near(-330, 150), aisle_extra)
def helm_extra(Q):
    e = (842.0, 220.0); tv = math.radians(23.724)
    for s_ in (-1, 1): dr.line([Q(*e), Q(e[0] + 220, e[1] + 220 * math.tan(tv) * s_)], fill=(200, 60, 160), width=1)
    x_, y_ = Q(*e); dr.ellipse([x_ - 5, y_ - 5, x_ + 5, y_ + 5], fill=(200, 60, 160)); dr.text((x_ - 70, y_ + 6), '驾驶员眼 (842, 0, 220)', fill=(200, 60, 160), font=f14)
panel(760, 700, 0.95, 0, 1, 0.5, (440, 1000), '纵剖 Y 0.5：登驾驶台楼梯与驾驶台；两盏灯都在驾驶员前视范围之外', near(700, 120), helm_extra)
dr.text((20, 10), '雪鸮 C-03 舱内照明布置 · 剖面', fill=(0, 0, 0), font=f20)
dr.text((20, H2 - 30), '布置图，非渲染；屏面反光与前视遮挡按几何检查（check-p11.json）。', fill=(90, 90, 90), font=f14)
im.save(os.path.join(WORK, 'sections.png'), optimize=True); print('P11_DRAW ok')
