# ART-COMBAT-03 (Claude): annotated review sheets for the 4B seat keyframes (never player images).
#   fb-01-对照.png   the two branches on one time grid, 1080p frames at 0.3, captions above the frames
#   fb-02-趋势.png   range over time for both branches, and where the GP007 sits across the windshield in branch B (two charts, one axis
#                    each; series colours = validated dark categorical slots 1 / 2 of the dataviz reference palette on #1a1a19)
#   fb-03-工程对照.png  MAIN318's engineering comparison: hauler-relative tracks with both bursts, the near miss in the target plane,
#                    the T2 line of fire on the K-01 side profile, and the fire-control state over time with the events
# Usage: python fb_sheets.py <work dir>
import sys, os, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import fb_sim as FS
W = sys.argv[1]; D = json.load(open(os.path.join(W, 'data', 'compose.json'), encoding='utf-8')); SIM = json.load(open(os.path.join(W, 'data', 'sim.json'), encoding='utf-8'))
FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC')
F = lambda px, w='Regular': ImageFont.truetype(os.path.join(FONTS, 'HarmonyOS_Sans_SC_%s.ttf' % w), px)
BG, SURF, T1, T2, MUTED, GRID = (14, 14, 13), (26, 26, 25), (240, 239, 236), (195, 194, 183), (140, 139, 132), (56, 56, 53)
SER = {'A': (57, 135, 229), 'B': (217, 89, 38)}                          # #3987e5, #d95926 (validate_palette.js --mode dark: all pass)
NAME = {'A': '直飞', 'B': '侧转让出背炮射界'}
img = lambda k: Image.open(os.path.join(W, 'player', '%s-1080.png' % k)).convert('RGB')
I = {v['key']: v for n, v in D['images'].items() if v['size'] == '1080'}
# ---------------------------------------------------------------- fb-01: the grid
cols = [('K0', 'K0'), ('A1', 'B1'), (None, 'B2'), ('A2', 'B3'), (None, 'B4')]
tw, th = 576, 324; gx, gy = 18, 64; left = 200; top = 96
S = Image.new('RGB', (left + len(cols) * (tw + gx), top + 2 * (th + gy) + 20), BG); dr = ImageDraw.Draw(S)
dr.text((24, 22), '4B 首轮无盾自卫 · 驾驶座关键帧对照（同一满载红隼、同一 GP007、同一起点；t 为起点后秒数）', fill=T1, font=F(30, 'Medium'))
WHAT = {'K0': '决定时刻：自卫已许可，背炮被艉部挡住', 'A1': '直飞：追兵仍在船后低处，不开火', 'A2': '被截住：GP007 稳定射击，弹道从窗边掠过',
        'B1': '右转 152°、机头下压后背炮射界畅通，点射', 'B2': '六发全部近失（最近 12 m），不画命中', 'B3': 'GP007 中断攻击、转开，距离开始拉开',
        'B4': '同一船姿下 GP007 横移 322 px，2.3 km 拉开'}
for r, b in enumerate(('A', 'B')):
    y = top + r * (th + gy); dr.rectangle([24, y + 30, 32, y + 30 + th], fill=SER[b]); dr.multiline_text((44, y + 30 + th / 2 - 40), NAME[b].replace('让出', '\n让出'), fill=T1, font=F(22, 'Medium'), spacing=8)
    for c, pair in enumerate(cols):
        k = pair[r]; x = left + c * (tw + gx)
        if k is None:
            msg = '与 16.8 s 相同：读数逼近，仍不开火' if c == 2 else '演练以「被截住」结束（MAIN318 规则）'
            dr.rectangle([x, y + 30, x + tw, y + 30 + th], outline=GRID, width=1); dr.text((x + 20, y + 30 + th / 2 - 12), msg, fill=MUTED, font=F(20)); continue
        v = I[k]; S.paste(img(k).resize((tw, th), Image.LANCZOS), (x, y + 30))
        dr.text((x, y), '%s · t %.1f s · %s　%s' % (k, v['t'], v['labels'][0], v['labels'][1]), fill=T1, font=F(20, 'Medium'))
        dr.text((x, y + 32 + th), WHAT[k], fill=T2, font=F(18))
S.save(os.path.join(W, 'fb-01-对照.png'))


# ---------------------------------------------------------------- fb-02: two charts
def chart(dr, box, xr, yr, xt, yt, xlab, ylab, fmt):
    x0, y0, x1, y1 = box; dr.rectangle(box, fill=SURF)
    px = lambda x: x0 + 70 + (x - xr[0]) / (xr[1] - xr[0]) * (x1 - x0 - 100); py = lambda y: y1 - 50 - (y - yr[0]) / (yr[1] - yr[0]) * (y1 - y0 - 100)
    for v in yt:
        dr.line([(px(xr[0]), py(v)), (px(xr[1]), py(v))], fill=GRID, width=1); dr.text((x0 + 12, py(v) - 10), fmt(v), fill=MUTED, font=F(16))
    for v in xt:
        dr.text((px(v) - 10, y1 - 40), '%g' % v, fill=MUTED, font=F(16))
    dr.text((px(xr[1]) - 60, y1 - 22), xlab, fill=MUTED, font=F(16)); dr.text((x0 + 12, y0 + 12), ylab, fill=T2, font=F(18, 'Medium'))
    return px, py


def line(dr, pts, col):
    dr.line(pts, fill=col, width=2, joint='curve')


def marker(dr, p, col, label=None, dy=-30):
    x, y = p; dr.ellipse([x - 5, y - 5, x + 5, y + 5], fill=col, outline=SURF, width=2)
    if label: dr.text((x - 12, y + dy), label, fill=T1, font=F(16, 'Medium'))


S = Image.new('RGB', (1500, 1010), BG); dr = ImageDraw.Draw(S)
dr.text((24, 20), '距离趋势与风挡横移（模拟：MAIN318 追逐积分器 + 4B 提案）', fill=T1, font=F(28, 'Medium'))
for i, b in enumerate(('A', 'B')):
    dr.rectangle([24 + i * 260, 70, 40 + i * 260, 86], fill=SER[b]); dr.text((48 + i * 260, 64), NAME[b], fill=T2, font=F(18))
px, py = chart(dr, (24, 100, 1476, 560), (0, 34), (2.05, 2.45), range(0, 35, 5), np.arange(2.1, 2.45, 0.1), '时间 s', '距离 km', lambda v: '%.1f' % v)
for b in ('A', 'B'):
    s = SIM['branches'][b]['samples'][::5]; line(dr, [(px(q['t']), py(q['rangeM'] / 1000)) for q in s], SER[b])
    e = s[-1]; dr.text((px(e['t']) + 10, py(e['rangeM'] / 1000) + (-10 if b == 'B' else 4)), NAME[b][:2], fill=T1, font=F(16, 'Medium'))
for k, v in I.items():
    b = 'B' if k.startswith('B') else 'A'; marker(dr, (px(v['t']), py(v['rangeM'] / 1000)), SER[b], k + ('（共同）' if k == 'K0' else ''), dy=(-30 if b == 'B' else 10))
ev = {e['kind']: e['t'] for b in ('A', 'B') for e in SIM['branches'][b]['events'] if e['kind'] in ('TurretBurst', 'RaiderSuppressed', 'RaiderSolutionStable')}
for j, (kind, txt) in enumerate((('TurretBurst', '侧转：点射'), ('RaiderSuppressed', '侧转：近失，GP007 中断攻击'), ('RaiderSolutionStable', '直飞：稳定射击解（被截住）'))):
    x = px(ev[kind]); dr.line([(x, 146 + 24 * j), (x, 510)], fill=GRID, width=1); dr.text((x + 4, 140 + 24 * j), '%s %.1f s' % (txt, ev[kind]), fill=T2, font=F(16))
dr.text((px(6.5), py(2.075)),'18 s 前两条重合：都在逼近；直飞在 2.15 km 内保持两秒即被截住', fill=MUTED, font=F(16))
px2, py2 = chart(dr, (24, 590, 1476, 990), (0, 34), (1100, 1600), range(0, 35, 5), range(1100, 1601, 100), '时间 s', '侧转：GP007 在风挡中的横向位置（1080p 像素）', lambda v: '%d' % v)
pos = []
for q in SIM['branches']['B']['samples'][::5]:                          # continuous seat projection once the turn is finished
    if q['yaw'] < FS.TURN['yawDeg'] or q['pitch'] > FS.TURN['pitchDeg']: continue
    p = FS.seat_px(FS.rot(q['yaw'], q['pitch']), np.array(q['hp']), q['rp'])
    if p: pos.append((q['t'], p[0]))
line(dr, [(px2(t), py2(x)) for t, x in pos], SER['B'])
for k, v in I.items():
    if k.startswith('B'): marker(dr, (px2(v['t']), py2(v['marker']['centre'][0])), SER['B'], k)
dr.text((px2(1), py2(1560)), '直飞：GP007 一直在船后低处，不进风挡（右缘箭头）；侧转 6 s 起，约 16 s 进入风挡', fill=MUTED, font=F(16))
S.save(os.path.join(W, 'fb-02-趋势.png'))

# ---------------------------------------------------------------- fb-03: trajectories, occlusion and relative tracks (engineering)
KEYS = SIM['keys']; HULL = json.load(open(os.path.join(W, 'data', 'hull.json'), encoding='utf-8')); PROBE = json.load(open(os.path.join(W, 'probe.json'), encoding='utf-8'))
S = Image.new('RGB', (1800, 1196), BG); dr = ImageDraw.Draw(S)
dr.text((24, 18), '弹道、遮挡与相对航迹（俯视以红隼为原点、起点航向向右；侧视为 K-01 船体坐标）', fill=T1, font=F(28, 'Medium'))
for i, b in enumerate(('A', 'B')):
    dr.rectangle([24 + i * 260, 66, 40 + i * 260, 82], fill=SER[b]); dr.text((48 + i * 260, 60), NAME[b], fill=T2, font=F(18))
# panel 1: relative tracks, top view (x right = start heading, y down = starboard), metres
bx0, by0, bx1, by1 = 24, 100, 1004, 760; dr.rectangle([bx0, by0, bx1, by1], fill=SURF)
X0, X1, Y0, Y1 = -2700.0, 300.0, -350.0, 1500.0; sc = min((bx1 - bx0 - 40) / (X1 - X0), (by1 - by0 - 60) / (Y1 - Y0))
tp = lambda x, y: (bx0 + 20 + (x - X0) * sc, by0 + 40 + (y - Y0) * sc)
for gx_ in range(-2500, 301, 500):
    dr.line([tp(gx_, Y0), tp(gx_, Y1)], fill=GRID); dr.text((tp(gx_, Y1)[0] - 18, by1 - 22), '%d' % gx_, fill=MUTED, font=F(14))
for gy_ in range(0, 1001, 500):
    dr.line([tp(X0, gy_), tp(X1, gy_)], fill=GRID); dr.text((bx0 + 4, tp(X0, gy_)[1] - 18), '%d' % gy_, fill=MUTED, font=F(14))
dr.text((bx0 + 12, by0 + 10), '相对航迹（米）：GP007 相对红隼的位置，0.1 秒一点', fill=T2, font=F(18, 'Medium'))
for b in ('A', 'B'):
    s = SIM['branches'][b]['samples'][::5]; dr.line([tp(*(np.array(q['rp']) - q['hp'])[:2]) for q in s], fill=SER[b], width=2)
for k, v in I.items():
    if k == 'A1': continue                                                 # same instant and place as B1
    b = 'B' if k.startswith('B') else 'A'; q = FS.at(SIM['branches'][b], v['t']); p = tp(*(np.array(q['rp']) - q['hp'])[:2])
    marker(dr, p, SER[b], {'B1': 'A1 / B1'}.get(k, k), dy={'B1': 6, 'B2': -26, 'A2': 8, 'K0': 8}.get(k, -28));
for rd in SIM['branches']['B']['rounds']:                                 # own rounds, hauler-relative straight paths up to the near miss
    q0 = FS.at(SIM['branches']['B'], rd['t0']); a = np.array(rd['p0']) - q0['hp']; vrel = np.array(rd['v']) - q0['hv']
    tc = rd['tClosest'] - rd['t0']; dr.line([tp(*a[:2]), tp(*(a + vrel * tc)[:2])], fill=T1, width=1)
for rd in SIM['branches']['A']['enemyRounds']:                            # enemy rounds up to their closest pass of the hauler
    q0 = FS.at(SIM['branches']['A'], rd['t0']); a = np.array(rd['p0']) - q0['hp']; vrel = np.array(rd['v']) - q0['hv']; tc = -(a @ vrel) / (vrel @ vrel)
    dr.line([tp(*a[:2]), tp(*(a + vrel * tc)[:2])], fill=(255, 180, 106), width=1)
for j, (b, yaw, txt) in enumerate((('A', 0.0, '直飞：机首沿航向'), ('B', FS.TURN['yawDeg'], '侧转：机首右转 %d°、下压 %d°' % (FS.TURN['yawDeg'], -FS.TURN['pitchDeg'])))):
    o = np.array(tp(0, 0)); d = np.array([np.cos(np.radians(yaw)), np.sin(np.radians(yaw))]); e = o + d * 46
    dr.line([tuple(o), tuple(e)], fill=SER[b], width=4); n = np.array([-d[1], d[0]])
    dr.polygon([tuple(e + d * 12), tuple(e + n * 7), tuple(e - n * 7)], fill=SER[b])
    dr.text((bx1 - 300, by1 - 120 + 24 * j), ('→ ' if b == 'A' else '↙ ') + txt, fill=SER[b], font=F(16, 'Medium'))
dr.text((bx1 - 300, by1 - 72), '红隼在原点；GP007 从右后方逼近', fill=T2, font=F(16))
dr.text((bx0 + 40, by1 - 52), '白线：侧转点射的 6 发（到最近点）；橙线：直飞时追兵的 4 发（到最接近红隼处）', fill=T2, font=F(16))
# inset: the near miss in the target plane (perpendicular to the incoming rounds, GP007 at the centre, true miss distances)
ix0, iy0, ix1, iy1 = 1030, 100, 1376, 446; dr.rectangle([ix0, iy0, ix1, iy1], fill=SURF); cx_, cy_ = (ix0 + ix1) / 2, (iy0 + iy1) / 2 + 10; isc = 3.4
dr.text((ix0 + 12, iy0 + 10), '近失放大：迎弹平面（米）', fill=T2, font=F(18, 'Medium'))
sB = SIM['branches']['B']; vm = np.zeros(3)
for rd in sB['rounds']:
    qc = FS.at(sB, rd['tClosest']); vm += np.array(rd['v']) - np.array(qc['rv'])
u = vm / np.linalg.norm(vm); e1 = np.cross(u, [0, 0, 1.0]); e1 /= np.linalg.norm(e1); e2 = np.cross(e1, u)
for rr in (7.03, 40.0):
    dr.ellipse([cx_ - rr * isc, cy_ - rr * isc, cx_ + rr * isc, cy_ + rr * isc], outline=(GRID if rr > 10 else T2), width=1)
dr.text((cx_ + 40 * isc * 0.7, cy_ - 40 * isc * 0.75 - 16), '压制 40 m', fill=MUTED, font=F(14))
dr.ellipse([cx_ - 3, cy_ - 3, cx_ + 3, cy_ + 3], fill=T2)
for rd in sB['rounds']:
    c = np.array(rd['closestRel']); p = (cx_ + (c @ e1) * isc, cy_ - (c @ e2) * isc)
    dr.ellipse([p[0] - 4, p[1] - 4, p[0] + 4, p[1] + 4], fill=SER['B']); dr.text((p[0] + 6, p[1] - 9), '%.0f' % rd['closestM'], fill=T1, font=F(14))
dr.text((ix0 + 12, iy1 - 26), '6 发近失 %.0f–%.0f m（小圆：GP007 外接球 7 m），第 %d 发触发改向' % (min(r['closestM'] for r in sB['rounds']), max(r['closestM'] for r in sB['rounds']),
        next(e for e in sB['events'] if e['kind'] == 'RaiderSuppressed')['byRound'] + 1), fill=T2, font=F(16))
# panel 2: side profile and the two lines of fire
sx0, sy0, sx1, sy1 = 1030, 470, 1776, 810; dr.rectangle([sx0, sy0, sx1, sy1], fill=SURF)
dr.text((sx0 + 12, sy0 + 10), '遮挡：T2 转轴到追兵的连线（侧视，厘米；左为艉）', fill=T2, font=F(18, 'Medium'))
ssc = (sx1 - sx0 - 60) / 2600.0; sp = lambda x, z: (sx0 + 30 + (x + 1400) * ssc, sy1 - 80 - (z + 200) * ssc)
prof = PROBE['profile']; top = [sp(p['x'], p['topZ']) for p in prof]; bot = [sp(p['x'], p['botZ']) for p in prof[::-1]]
dr.polygon(top + bot, fill=(70, 72, 70), outline=(110, 112, 108))
piv = np.array([-300.0, 0, 473.0]); dr.ellipse([sp(*piv[[0, 2]])[0] - 5, sp(*piv[[0, 2]])[1] - 5, sp(*piv[[0, 2]])[0] + 5, sp(*piv[[0, 2]])[1] + 5], fill=T1)
dr.text((sp(-300, 473)[0] + 6, sp(-300, 473)[1] + 4), 'T2', fill=T1, font=F(14, 'Medium'))
rA = min(HULL['fireControl']['A'], key=lambda r: abs(r['t'] - KEYS['A1'])); hA = np.array(rA['hullHitUe'])
d = np.array([np.cos(np.radians(rA['aimDeg'][1])) * np.cos(np.radians(rA['aimDeg'][0])), 0, np.sin(np.radians(rA['aimDeg'][1]))])
end = piv + d / np.linalg.norm(d[[0, 2]]) * 1300; dr.line([sp(*piv[[0, 2]]), sp(*hA[[0, 2]])], fill=SER['A'], width=3)
dr.line([sp(*hA[[0, 2]]), sp(*end[[0, 2]])], fill=SER['A'], width=1)
dr.ellipse([sp(*hA[[0, 2]])[0] - 5, sp(*hA[[0, 2]])[1] - 5, sp(*hA[[0, 2]])[0] + 5, sp(*hA[[0, 2]])[1] + 5], outline=T1, width=2)
dr.text((sx0 + 16, sy1 - 58), '直飞：俯 %.1f°（方位 %.0f°），在 x %.0f、z %.0f 穿入艉部 → 船体遮挡' % (-rA['aimDeg'][1], rA['aimDeg'][0], hA[0], hA[2]), fill=T2, font=F(15))
rB = min(HULL['fireControl']['B'], key=lambda r: abs(r['t'] - KEYS['B1'])); el = np.radians(rB['aimDeg'][1]); az = np.radians(rB['aimDeg'][0])
endB = piv + np.array([np.cos(el) * np.cos(az), 0, np.sin(el)]) * 1500; dr.line([sp(*piv[[0, 2]]), sp(*endB[[0, 2]])], fill=SER['B'], width=3)
dr.text((sx0 + 16, sy1 - 32), '侧转后：仰 %.1f°（方位右 %.1f°），越过船头，畅通 → 点射' % (rB['aimDeg'][1], rB['aimDeg'][0]), fill=T2, font=F(15))
# panel 3: fire-control state over time
tx0, ty0, tx1, ty1 = 24, 834, 1776, 1176; dr.rectangle([tx0, ty0, tx1, ty1], fill=SURF)
dr.text((tx0 + 12, ty0 + 10), '炮控状态（冻结船体逐 0.1 秒射线）与事件', fill=T2, font=F(18, 'Medium'))
tt = lambda t: tx0 + 160 + t / 34.0 * (tx1 - tx0 - 200)
STATE = {'HullOcclusion': ((96, 96, 92), '瞄准失效：船体遮挡'), 'OutOfArc': ((66, 66, 63), '瞄准失效：超出射界'), None: (None, '射线畅通')}
for j, b in enumerate(('A', 'B')):
    y = ty0 + 60 + j * 90; dr.text((tx0 + 16, y + 6), NAME[b][:2], fill=T1, font=F(18, 'Medium')); rows_ = HULL['fireControl'][b]; i0 = 0
    for i in range(1, len(rows_) + 1):
        if i == len(rows_) or rows_[i]['reason'] != rows_[i0]['reason']:
            col, txt = STATE[rows_[i0]['reason']]; a_, b2 = tt(rows_[i0]['t'] - 0.05), tt(rows_[min(i, len(rows_) - 1)]['t'])
            dr.rectangle([a_, y, b2, y + 34], fill=col if col else SURF, outline=SER[b] if col is None else None, width=2)
            if b2 - a_ > 150: dr.text((a_ + 8, y + 7), txt, fill=T1, font=F(15))
            i0 = i
for t_, txt, b in ((KEYS['K0'], '自卫许可', None), (ev['TurretBurst'], '实际出膛 6 发', 'B'), (ev['RaiderSuppressed'], '近失 → 敌方改向', 'B'),
                   (ev['RaiderSolutionStable'], '追兵稳定射击解（被截住）', 'A')):
    j = ['自卫许可', '实际出膛 6 发', '近失 → 敌方改向', '追兵稳定射击解（被截住）'].index(txt); yl = ty0 + 262 + 18 * (j % 2 if j else 0) + (18 if j == 3 else 0)
    x = tt(t_); dr.line([(x, ty0 + 52), (x, yl)], fill=(T2 if b is None else SER[b]), width=1); dr.text((x + 4, yl - 2), '%s %.1f s' % (txt, t_), fill=T2, font=F(15))
for t_ in range(0, 35, 5):
    dr.text((tt(t_) - 6, ty0 + 236), '%d' % t_, fill=MUTED, font=F(14))
dr.text((tx0 + 16, ty0 + 236), '时间 s（起点后）', fill=MUTED, font=F(14))
S.save(os.path.join(W, 'fb-03-工程对照.png'))
print('FB_SHEETS', S.size)
