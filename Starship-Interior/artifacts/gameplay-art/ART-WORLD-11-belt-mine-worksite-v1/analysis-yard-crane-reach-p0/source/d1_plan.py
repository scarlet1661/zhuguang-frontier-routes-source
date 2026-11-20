# Yard crane reach (Claude): metric top view. Solid = installed geometry, dashed = assumed slew / hoist, dash-dot = the chosen pick-place move.
# Usage: python d1_plan.py <tr dir> <survey.json> <out.png>
import sys, os, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
TR, SJ, OUT = sys.argv[1:4]; SW = json.load(open(os.path.join(TR, 'sweep.json'))); MV = json.load(open(os.path.join(TR, 'move.json'))); CL = json.load(open(os.path.join(TR, 'clear.json'))); SV = json.load(open(SJ))
F = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 15); FS = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 12); FB = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 20)
X0, X1, Y0, Y1 = -145.0, 60.0, -145.0, -5.0; k = 6.0; ML, MT = 60, 70; W = int((X1 - X0) * k) + ML + 430; H = int((Y1 - Y0) * k) + MT + 60
im = Image.new('RGB', (W, H), (250, 250, 247)); d = ImageDraw.Draw(im); pt = lambda x, y: (ML + (x - X0) * k, MT + (Y1 - y) * k)
def dashed(pts, col, w=2, on=8, off=6):
    acc = 0.0; draw = True
    for (a, b) in zip(pts[:-1], pts[1:]):
        a, b = np.array(a, float), np.array(b, float); L_ = np.linalg.norm(b - a); t = 0.0
        while t < L_:
            seg = min((on if draw else off) - acc, L_ - t)
            if draw: d.line([tuple(a + (b - a) * t / L_), tuple(a + (b - a) * (t + seg) / L_)], fill=col, width=w)
            t += seg; acc += seg
            if acc >= (on if draw else off) - 1e-9: acc = 0.0; draw = not draw
def rect(x0, y0, x1, y1, outline, fill=None, w=1): d.rectangle([pt(x0, y1), pt(x1, y0)], outline=outline, fill=fill, width=w)
for gx in range(-140, 61, 10):
    d.line([pt(gx, Y0), pt(gx, Y1)], fill=(232, 232, 228)); d.text((pt(gx, Y0)[0] - 10, pt(gx, Y0)[1] + 4), str(gx), fill=(110, 110, 110), font=FS)
for gy in range(-140, -4, 10):
    d.line([pt(X0, gy), pt(X1, gy)], fill=(232, 232, 228)); d.text((8, pt(X0, gy)[1] - 8), str(gy), fill=(110, 110, 110), font=FS)
# installed: deck edge, berth pad, bins, yard slab, columns, crossbeams, boxes, gallery
d.line([pt(X0, -60), pt(X1, -60)], fill=(120, 120, 120), width=2); d.text(pt(-138, -58), '甲板 008 北沿 y −60 / 泊位坪（z −1.65）', fill=(90, 90, 90), font=FS)
rect(-70, -60, 60, -5, (150, 170, 190), (236, 240, 246))
for cx in (40,):
    d.polygon([pt(cx + 10 * math.cos(math.radians(30 * i)), -90 + 10 * math.sin(math.radians(30 * i))) for i in range(12)], outline=(150, 120, 50), fill=(240, 228, 196)); d.text(pt(cx - 6, -88), 'belt_mine/010', fill=(110, 80, 20), font=FS)
rect(-68, -131, -32, -71, (110, 110, 110), (238, 238, 234))
labs = {}
for p in SV['parts']:
    f0 = p['faces'][0]; mn, mx = p['min'], p['max']
    if 84 <= f0 <= 443 and mn[2] > 14:                                                                                    # top tier boxes
        col = 'W' if mn[0] < -50 else 'E'; row = 1 + int(round((-125 - (mn[1] + mx[1]) / 2) / -12)); name = '%s%d' % (col, row)
        reach = name in ('W1', 'E1'); rect(mn[0], mn[1], mx[0], mx[1], (40, 40, 40), (255, 214, 150) if reach else (220, 220, 214), 2 if reach else 1)
        d.text(pt(mn[0] + 0.8, mx[1] - 0.6), '%s 顶 %.2f' % (name, mx[2]), fill=(40, 40, 40), font=FS); labs[name] = (mn, mx)
for f0 in (12, 24, 36, 48): p = [q for q in SV['parts'] if q['faces'][0] == f0][0]; rect(p['min'][0], p['min'][1], p['max'][0], p['max'][1], (20, 20, 20), (60, 60, 60))
for f0 in (60, 72): p = [q for q in SV['parts'] if q['faces'][0] == f0][0]; rect(p['min'][0], p['min'][1], p['max'][0], p['max'][1], (20, 20, 20), (120, 120, 120))
d.text(pt(-30.5, -121), '横梁 x −32\n顶 37.45', fill=(30, 30, 30), font=FS); d.text(pt(-80.5, -84), '横梁 x −68\n顶 37.45', fill=(30, 30, 30), font=FS)
rect(-134.4, -136.4, -67.6, -127.0, (90, 90, 90)); d.text(pt(-130, -125.5), '西侧廊架 z 11–19', fill=(90, 90, 90), font=FS)
# installed boom / rope / hook
c0 = np.array(SW['turretCentre']); R = SW['radiusM']; th0 = SW['installedAzimuthDeg']
bv = np.array([[-33.0861, -72.1058], [-30.9139, -69.8942], [11.0861, -109.8942], [8.9139, -112.1058]]); d.polygon([pt(*q) for q in bv], outline=(160, 110, 20), fill=(240, 196, 110))
d.ellipse([pt(10 - .9, -111 + .9), pt(10 + .9, -111 - .9)], fill=(40, 40, 40)); d.text(pt(12, -112), '现装吊钩 (10.0, −111.0)\n钩底 z 36.15', fill=(40, 40, 40), font=FS)
d.ellipse([pt(c0[0] - 2, c0[1] + 2), pt(c0[0] + 2, c0[1] - 2)], outline=(20, 20, 20), width=2); d.text(pt(-29.5, -66), '转座圆心 (−32, −71)', fill=(20, 20, 20), font=F)
# assumed: hook circle (dashed) coloured by what lies below; boom tip sweep (dashed light)
cmap = {'row:008': (90, 140, 90), 'row:berth': (80, 120, 200), 'rock': (150, 110, 80), 'yard:0': (140, 140, 140)}
rows = SW['rows']
for r_ in rows:
    a = math.radians(r_['az']); b = math.radians(r_['az'] + SW['params']['stepDeg']); col = cmap.get(r_['below'], (230, 120, 20) if r_['below'] and r_['below'].startswith('yard') else (0, 0, 0))
    if (int(round(r_['az'] * 2)) % 3) != 2: d.line([pt(c0[0] + R * math.cos(a), c0[1] + R * math.sin(a)), pt(c0[0] + R * math.cos(b), c0[1] + R * math.sin(b))], fill=col, width=3)
Rt = 59.7; dashed([pt(c0[0] + Rt * math.cos(math.radians(t)), c0[1] + Rt * math.sin(math.radians(t))) for t in np.arange(-180, 181, 2)], (180, 180, 180), 1, 4, 6)
# first limit: boom heel over the x -32 crossbeam, az -97.5 .. -78
for t in np.arange(-97.5, -77.9, 1.5):
    a = math.radians(t); d.line([pt(c0[0] + 3 * math.cos(a), c0[1] + 3 * math.sin(a)), pt(c0[0] + 30 * math.cos(a), c0[1] + 30 * math.sin(a))], fill=(220, 60, 60), width=1)
d.text(pt(-16, -131.5), '第一处限制：主臂转到 −97.5°…−78°\n臂根下缘压 x −32 横梁（< 5 cm）\n→ 东侧现装位不能走近路进箱区', fill=(200, 40, 40), font=F)
for az in (-130.0, -129.0, -127.0, -91.5, -90.0, -88.5):
    a = math.radians(az); x, y = c0[0] + R * math.cos(a), c0[1] + R * math.sin(a); p_ = pt(x, y); d.line([(p_[0] - 5, p_[1] - 5), (p_[0] + 5, p_[1] + 5)], fill=(200, 40, 40), width=2); d.line([(p_[0] - 5, p_[1] + 5), (p_[0] + 5, p_[1] - 5)], fill=(200, 40, 40), width=2)
# chosen move (dash-dot thick) from pick to place, clockwise
pa, qa = MV['pickAz'], MV['placeAz']; arc = [pt(c0[0] + (R + 0.0) * math.cos(math.radians(t)), c0[1] + R * math.sin(math.radians(t))) for t in np.arange(pa, qa + 0.01, 0.5)]
dashed(arc, (30, 30, 200), 4, 14, 5)
P = MV['pick']['hookXY']; Q = MV['place']['hookXY']
for (x, y), lab, off in ((P, '取：甲板 008 (%.2f, %.2f)\n地面 z −2.05，假设 2×2×2 m 矿斗' % tuple(P), (-34, 11)), (Q, '放：W1 顶 (%.2f, %.2f)，z 21.54' % tuple(Q), (-12, -9))):
    d.ellipse([pt(x - 1.3, y + 1.3), pt(x + 1.3, y - 1.3)], fill=(30, 30, 200)); d.text(pt(x + off[0], y + off[1]), lab, fill=(30, 30, 200), font=F)
cw = CL['crossbeamWestCrossing']; x, y = cw['hookXY']; d.text(pt(x - 75, y + 2.5), '越 x −68 横梁 (%.1f, %.2f)：吊物底 %.2f / 梁顶 37.45\n竖向净距 %.2f m' % (x, y, cw['loadBottomZ'], cw['verticalClearM']), fill=(30, 30, 200), font=FS)
# legend + notes
lx = ML + int((X1 - X0) * k) + 20; ly = MT
d.text((lx, ly), '图例（站点 m，+X 向右，+Y 向上）', fill=(20, 20, 20), font=F); ly += 28
d.line([(lx, ly + 8), (lx + 40, ly + 8)], fill=(40, 40, 40), width=2); d.text((lx + 48, ly), '实线 = 现装几何（立柱、横梁、箱、主臂）', fill=(20, 20, 20), font=FS); ly += 22
for col, lab in (((90, 140, 90), '吊钩回转圆 r 58.0 m（假设动作）：下方是甲板'), ((80, 120, 200), '…下方是泊位坪'), ((150, 110, 80), '…下方是岩体'), ((140, 140, 140), '…下方是箱区底板'), ((230, 120, 20), '…下方是可落钩的顶层箱')):
    for i in range(3): d.line([(lx + i * 14, ly + 8), (lx + i * 14 + 9, ly + 8)], fill=col, width=3)
    d.text((lx + 48, ly), lab, fill=(20, 20, 20), font=FS); ly += 20
for i in range(5): d.line([(lx + i * 9, ly + 8), (lx + i * 9 + 4, ly + 8)], fill=(180, 180, 180), width=1)
d.text((lx + 48, ly), '臂尖回转外缘 r ≈ 59.7 m（假设）', fill=(20, 20, 20), font=FS); ly += 20
d.line([(lx, ly + 8), (lx + 14, ly + 8)], fill=(30, 30, 200), width=4); d.line([(lx + 20, ly + 8), (lx + 34, ly + 8)], fill=(30, 30, 200), width=4); d.text((lx + 48, ly), '选用取放路径（顺时针回转）', fill=(20, 20, 20), font=FS); ly += 20
d.line([(lx + 5, ly + 3), (lx + 15, ly + 13)], fill=(200, 40, 40), width=2); d.line([(lx + 5, ly + 13), (lx + 15, ly + 3)], fill=(200, 40, 40), width=2); d.text((lx + 48, ly), '现装钩高（底 36.15）回转会碰横梁', fill=(20, 20, 20), font=FS); ly += 34
notes = ['动作假设：只让现有主臂绕转座竖轴回转，',
         '吊绳竖直升降；无变幅、无小车。',
         '吊钩只能落在 r 58.0 m 的圆上。',
         '钩可升至钩顶 46.82（臂下 0.5 m），',
         '吊索 1.0 m，矿斗 2×2×2 m（假设件）。',
         '',
         '可落钩箱位：只有南排顶层 W1（−123°…−110°）',
         '与 E1（−106.5°…−93.5°）；E1 因压梁扇区',
         '实际只剩 −106.5°…−98°。下两层被上层压住。',
         '',
         '矿料进出：只能从西侧甲板 008 经 x −68 横梁',
         '上方（吊高位）进出箱区；东侧被第一处限制挡住，',
         '北面要绕过泊位坪，不取。',
         '',
         '选用组合：西侧甲板 −150° 取 → 提到高位 →',
         '顺时针 34.3° → W1 顶 −115.7° 放。',
         '最小净距：',
         '  回转全程 %.2f m（臂根对 x −32 横梁，%.2f°）' % (MV['slewMinClearM']['m'], MV['slewMinClearM']['atAz']),
         '  越 x −68 横梁竖向 %.2f m' % CL['crossbeamWestCrossing']['verticalClearM'],
         '  落放时离 W2 箱 %.2f m；起吊时离西横梁 %.2f m' % (CL['placeSideClearM']['m'], CL['pickSideClearM']['m']),
         '',
         '未含 MAIN701 冻结件：其下弦根固定在立柱上，',
         '主臂一转就会脱开，需改挂转座才能回转。']
for t in notes: d.text((lx, ly), t, fill=(150, 30, 20) if t.startswith(('选用', '最小', '  ', '未含')) else (40, 40, 40), font=FS); ly += 19
d.text((ML, 14), '砾环南堆场吊机作业范围（平面）· belt_mine/reuse02 现装主臂 · 站点米制坐标', fill=(20, 20, 20), font=FB)
d.line([pt(30, -140), pt(50, -140)], fill=(0, 0, 0), width=3); d.text(pt(30, -141.5), '20 m', fill=(0, 0, 0), font=FS)
im.save(OUT); print('PLAN_OK', im.size)
