# MAIN711 009 ramp (Claude), fallback deliverable: y-z section through x = -50 (MAIN707 route end at the pad edge) of the trial ramp between
# deck 009 (top -2.05) and the berth pad (top -1.65, riser y = 60), with the berth-wide sightline, plus the exposed-pixel table from b1_probe_bl.py.
# Engineering figure (annotated on purpose; not a player image). Usage: python c1_section.py <probe.json> <site.json> <out png> <out json>
import sys, json, math
sys.dont_write_bytecode = True
from PIL import Image, ImageDraw, ImageFont
PJ, SJ, OPNG, OJS = sys.argv[1:5]
PR = json.load(open(PJ)); SI = json.load(open(SJ))
E = (109.82372, -109.82372, 39.4383); XC = -50.0
hd = math.hypot(XC - E[0], 62.0 - E[1]); elev = math.degrees(math.atan2(E[2] - (-1.85), hd))
YL = SI['yellowSiteYMedian']
# figure frame: y 53.5 .. 70.5 m to the right, z -4.6 .. -0.6 m up; 110 px / m both axes (true scale)
S_ = 110; Y0, Y1, Z0, Z1 = 53.5, 70.5, -4.6, -0.6; W, H = int((Y1 - Y0) * S_) + 120, int((Z1 - Z0) * S_) + 330
im = Image.new('RGB', (W, H), (250, 250, 248)); dr = ImageDraw.Draw(im)
fnt = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 20); fs = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 16)
ox, oy = 60, 70
P = lambda y, z: (ox + (y - Y0) * S_, oy + (Z1 - z) * S_)
def poly(pts, fill, outline=(60, 60, 60)): dr.polygon([P(*p) for p in pts], fill=fill, outline=outline)
def line(a, b, col, w=2, dash=None):
    if not dash: dr.line([P(*a), P(*b)], fill=col, width=w); return
    n = int(math.dist(P(*a), P(*b)) / dash)
    for k in range(0, n, 2):
        t0, t1 = k / n, min(1, (k + 1) / n); dr.line([P(a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0), P(a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1)], fill=col, width=w)
def txt(y, z, s, col=(30, 30, 30), f=fs, anchor='la'): dr.text(P(y, z), s, fill=col, font=f, anchor=anchor)
# grid
for y in range(54, 71):
    line((y, Z0), (y, Z1), (228, 228, 228), 1); txt(y, Z0 - 0.05, str(y), (120, 120, 120), fs, 'ma')
for z10 in range(-45, -5, 5):
    z = z10 / 10; line((Y0, z), (Y1, z), (228, 228, 228), 1); txt(Y0 - 0.05, z, '%.1f' % z, (120, 120, 120), fs, 'rm')
# installed: pad slab (top -1.65, underside -2.155) to y 60; support baseN y <= 58.5 down to -5.97; deck 009 top -2.05 / bottom -4.20 from y 60
poly([(Y0, -1.65), (60.0, -1.65), (60.0, -2.155), (Y0, -2.155)], (150, 160, 175))
poly([(Y0, -2.155), (58.5, -2.155), (58.5, Z0), (Y0, Z0)], (190, 195, 205))
poly([(60.0, -2.05), (Y1, -2.05), (Y1, -4.20), (60.0, -4.20)], (200, 200, 196))
dr.rectangle([P(YL - 0.075, -1.62), P(YL + 0.075, -1.65)], fill=(225, 175, 20))
# trial ramps: A 1:12 (4.8 m) solid, B 1:8 (3.2 m) dashed; lip 0.30 m onto the pad, 2 cm proud
for L, col, dash in ((4.8, (40, 90, 170), None), (3.2, (200, 80, 40), 9)):
    line((59.70, -1.63), (60.0, -1.63), col, 4, dash); line((60.0, -1.63), (60.0 + L, -2.045), col, 4, dash)
# sightline at the berth-wide elevation through the ramp top edge
k = math.tan(math.radians(elev)); line((55.0, -1.63 + 5.0 * k), (64.0, -1.63 - 4.0 * k), (120, 120, 120), 2, 7)
# labels
txt(54.0, -1.40, '泊位垫 顶 −1.65 / 底 −2.155', f=fnt); txt(54.0, -2.60, 'pad577/baseN 支座 y ≤ 58.5', f=fs)
txt(62.0, -2.65, '009 作业甲板 顶 −2.05 / 板底 −4.20', f=fnt); txt(YL, -1.50, '黄线 y %.2f' % YL, (170, 120, 0), fs, 'ma')
txt(60.05, -1.15, '立面 y 60（朝北，背向相机）', f=fs)
txt(64.9, -2.15, 'A 1:12  4.8 m  4.8°', (40, 90, 170), fnt); txt(61.2, -1.30, 'B 1:8  3.2 m  7.1°（虚线）', (200, 80, 40), fnt)
txt(55.0, -0.95, 'berth-wide 视线 仰角 %.1f°（相机在 −y 侧）' % elev, (110, 110, 110), fs)
txt(Y0, Z1 + 0.42, '009 作业甲板—泊位 接驳坡板 剖面  x = −50 m（站点米，UE cm = ×100）', f=fnt)
txt(Y0, Z1 + 0.22, '坡顶唇板 0.30 m 搭在泊位顶（2 cm 凸出），坡脚落 009；黄线离唇板 %.2f m；坡脚离门架轨道（y 68.78，x −43…43）≥ 4 m' % (59.70 - YL - 0.075), f=fs)
# exposed-pixel table (720p berth-wide, 4x4 sub-samples, occlusion by the installed rows)
rows = [r for r in PR if r['xc'] == XC]
ty = oy + (Z1 - Z0) * S_ + 50
dr.text((ox, ty), '720p 原大实际露出（x = −50，宽 4.0 m）', fill=(30, 30, 30), font=fnt)
for i, r in enumerate(rows):
    c = r['coveredPxArea']
    s = '%s：坡面 %.1f px² + 唇板 %.1f + 东侧帮 %.1f；≥半覆盖 %d px；条带厚 中位 %.0f / 最大 %d px（%d 列）；侧帮（0.4 m 高差）最高 %.2f px' % (
        'A 1:12' if r['L'] == 4.8 else 'B 1:8', c['surface'], c['lip'], c['cheekE'], r['pxHalfCover'], r['bandThicknessPx']['median'], r['bandThicknessPx']['max'], r['bandThicknessPx']['columns'], r['cheekEColumnHeightPx']['max'])
    dr.text((ox, ty + 34 + 30 * i), s, fill=(30, 30, 30), font=fs)
allA = [r for r in PR if r['L'] == 4.8]; allB = [r for r in PR if r['L'] == 3.2]
dr.text((ox, ty + 110), '沿 x −66…−46 每 4 m：条带厚最大 A %d–%d px / B %d–%d px；侧帮最高 A ≤ %.2f px / B ≤ %.2f px → 只读成一条色带，未建灰模' % (
    min(r['bandThicknessPx']['max'] for r in allA), max(r['bandThicknessPx']['max'] for r in allA), min(r['bandThicknessPx']['max'] for r in allB), max(r['bandThicknessPx']['max'] for r in allB),
    max(r['cheekEColumnHeightPx']['max'] for r in allA), max(r['cheekEColumnHeightPx']['max'] for r in allB)), fill=(150, 30, 30), font=fs)
im.save(OPNG)
cm = lambda p: [round(v * 100, 1) for v in p]
out = {'sectionX': XC, 'sightElevationDeg': round(elev, 2), 'horizontalDistanceM': round(hd, 1), 'yellowLineY': YL, 'yellowLineXRange': SI['yellowSiteXRange'],
       'installed': {'padTop': -1.65, 'padUnderside': -2.155, 'riserY': 60.0, 'riserFaces': 'north (+y), away from the camera', 'deck009Top': -2.05, 'deck009Bottom': -4.20,
                     'padSupportBaseN': {'yMax': 58.5, 'zTop': -2.155}, 'gantry000': {'legX': [-44.0, -41.0], 'legYFrom': 68.0, 'railY': [68.78, 69.3], 'railX': [-43.0, 43.0]},
                     'reuse03Overhead': {'yFrom': 71.12, 'bottomZ': 1.12}, 'route707EndAtPadEdge': [-50.05, 60.05]},
       'trialRamp': {'widthM': 4.0, 'x': [XC - 2.0, XC + 2.0], 'lipOntoPadM': 0.30, 'lipProudM': 0.02,
                     'A_1in12': {'lengthM': 4.8, 'slopeDeg': 4.76, 'cornersUeCm': {'lipW': cm([XC - 2, 59.70, -1.63]), 'topW': cm([XC - 2, 60.0, -1.63]), 'toeW': cm([XC - 2, 64.8, -2.045]), 'toeE': cm([XC + 2, 64.8, -2.045])}},
                     'B_1in8': {'lengthM': 3.2, 'slopeDeg': 7.13, 'cornersUeCm': {'lipW': cm([XC - 2, 59.70, -1.63]), 'topW': cm([XC - 2, 60.0, -1.63]), 'toeW': cm([XC - 2, 63.2, -2.045]), 'toeE': cm([XC + 2, 63.2, -2.045])}},
                     'supports': 'top lip bears on the pad slab (top -1.65, underside -2.155); toe bears on deck 009 (top -2.05); both ends on installed surfaces',
                     'clearances': {'yellowLineToLipM': round(59.70 - YL - 0.075, 2), 'toeToGantryRailYM_A': round(68.78 - 64.8, 2), 'eastEdgeToGantryLegXM': round(-44.0 - (XC + 2), 2)}},
       'exposure720': PR,
       'verdict': 'only a colour band: at native 720p every trial (x -66..-46, 1:8 and 1:12, 4 m wide) is a 2-3 px thick strip (max 3-5 px) along the pad edge; the 0.4 m step shows on the east cheek at <= 1.5 px; the riser faces away. No grey model built.',
       'why': 'sight elevation %.1f deg over %.0f m, the ramp surface tilts away from the camera (4.8-7.1 deg), and at yaw 135 the site x and y axes both project leftwards, so the ramp length folds into the band length' % (elev, hd)}
json.dump(out, open(OJS, 'w', encoding='utf-8'), indent=1, ensure_ascii=False); print('SEC_OK', round(elev, 2), round(hd, 1), out['trialRamp']['clearances'])
