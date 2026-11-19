# MAIN687 plan + section sheet (Claude, annotated). Plan (UE x right, y down = towards the berth camera): hull plan profile, near-side front / rear gears,
# boarding walk zone, the six spot lights (high-bay: blocked paths dashed red; low 00700 / 00701: attenuation circles), the fallback service lamp and
# its beam. Sections: vertical planes through the nearest high-bay light and each gear (hull / floor cut), and through the lamp and the front gear.
# Bottom: table per light x gear and the runtime state read from source. Usage: python c1_sheet.py <lp dir> <lamp dir> <out png> <out json>
import sys, os, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
LP, LM, OUTP, OUTJ = sys.argv[1:5]
J = json.load(open(os.path.join(LP, 'lightpaths.json'), encoding='utf-8')); SEC = json.load(open(os.path.join(LP, 'sections.json'))); HP = json.load(open(os.path.join(LP, 'hullplan.json')))['hullPlanProfile']
LJ = json.load(open(os.path.join(LM, 'lamp.json'))); LSEG = json.load(open(os.path.join(LM, 'lamp-section.json')))
F = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 22); FS = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 16); FT = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 15)
W, H = 1900, 1330; ROOT = Image.new('RGB', (W, H), (250, 250, 248)); d = ImageDraw.Draw(ROOT)
d.text((20, 10), 'MAIN687 启明港红隼停机工位侧向来光 · 平面 + 剖面（源数据换算，非渲染；标注仅供审阅）', fill=(20, 20, 20), font=F)
# ---------------- plan
PL = Image.new('RGB', (902, 762), (250, 250, 248)); d = ImageDraw.Draw(PL); px0, py0, pw, ph = 0, 0, 900, 760; x0, x1, y0, y1 = -2300.0, 2300.0, -1400.0, 2900.0; sc = min(pw / (x1 - x0), ph / (y1 - y0))
P = lambda x, y: (px0 + (x - x0) * sc, py0 + (y - y0) * sc)
d.rectangle([px0, py0, px0 + (x1 - x0) * sc, py0 + (y1 - y0) * sc], outline=(180, 180, 180)); d.text((px0 + 6, py0 + 4), '平面（x 向右，y 向下 = 朝泊位相机；网格 5 m）', fill=(60, 60, 60), font=FS)
for gx in np.arange(-2000, 2300, 500): d.line([P(gx, y0), P(gx, y1)], fill=(235, 235, 235))
for gy in np.arange(-1000, 2900, 500): d.line([P(x0, gy), P(x1, gy)], fill=(235, 235, 235))
d.line([P(x0, 2400), P(x1, 2400)], fill=(150, 150, 150), width=2); d.text(P(x0 + 50, 2420), '机库地面边 y 2400', fill=(120, 120, 120), font=FT)
top = [P(x, ymin) for x, ymin, ymax in HP]; bot = [P(x, ymax) for x, ymin, ymax in HP][::-1]; d.polygon(top + bot, outline=(80, 80, 80), fill=(225, 228, 230)); d.text(P(-300, -100), '红隼船体平面', fill=(60, 60, 60), font=FS)
wz = LJ['walkZoneXY']; d.rectangle([P(wz[0], wz[2]), P(wz[1], wz[3])], outline=(60, 140, 220), width=2); d.text(P(wz[0] + 10, wz[3] - 120), '登船平台 / 楼梯 / 通行区', fill=(60, 140, 220), font=FT)
gears = {g: J['targets'][g]['centroidUeCm'] for g in ('front', 'rear')}
for g, c in gears.items():
    x, y = P(c[0], c[1]); d.ellipse([x - 7, y - 7, x + 7, y + 7], fill=(230, 120, 0)); d.text((x + 9, y - 22), {'front': '前起落架（近侧）', 'rear': '后起落架（近侧）'}[g], fill=(200, 90, 0), font=FS)
for L in J['lights']:
    lx, ly, lz = L['posUeCm']; x, y = P(lx, ly); hi = L['id'] in ('wpart_00454', 'wpart_00461', 'wpart_00488', 'wpart_00495')
    if hi:
        d.polygon([(x, y - 9), (x - 8, y + 6), (x + 8, y + 6)], fill=(40, 40, 40)); fw = L['forward']; d.line([(x, y), (x + fw[0] * 40, y + fw[1] * 40)], fill=(40, 40, 40), width=2)
        for g, c in gears.items():
            a, b = (x, y), P(c[0], c[1]); n = 14
            for k in range(0, n, 2): d.line([(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n), (a[0] + (b[0] - a[0]) * (k + 1) / n, a[1] + (b[1] - a[1]) * (k + 1) / n)], fill=(220, 60, 60), width=1)
    else:
        r = L['rangeCm'] * sc; d.ellipse([x - r, y - r, x + r, y + r], outline=(150, 100, 220), width=2); d.rectangle([x - 6, y - 6, x + 6, y + 6], fill=(150, 100, 220))
    d.text((x + 8, y + 6), L['id'].replace('wpart_', ''), fill=(40, 40, 40), font=FT)
cx, cy = P(1266.193, 2310.751); d.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], outline=(0, 0, 0), width=2); d.line([(cx, cy), (cx - 0.51 * 60, cy - 0.86 * 60)], fill=(0, 0, 0), width=2); d.text((cx + 8, cy), '泊位相机', fill=(0, 0, 0), font=FT)
b = LJ['best']; lx, ly = P(b['x'], b['y']); g = gears['front']; gx, gy = P(g[0], g[1]); d.rectangle([lx - 7, ly - 7, lx + 7, ly + 7], fill=(0, 160, 80)); d.line([(lx, ly), (gx, gy)], fill=(0, 160, 80), width=3)
d.text((lx + 10, ly - 4), '备用检修灯工位', fill=(0, 130, 60), font=FS)
ROOT.paste(PL, (20, 50)); im = ROOT; d = ImageDraw.Draw(ROOT)
# ---------------- sections
def section(box, sec, segs, lightpos, gear, title, extra=None):
    bx0, by0, bw, bh = box; o = np.array(sec['origin']); ax = np.array(sec['axis'])
    S = lambda p: (float((np.array(p) - o) @ ax), float(p[2]))
    pts = [S(q) for s in segs for q in s] + [S(lightpos), S(gear)]; us = [p[0] for p in pts]; zs = [p[1] for p in pts]
    u0, u1 = min(S(lightpos)[0], S(gear)[0]) - 300, max(S(lightpos)[0], S(gear)[0]) + 500; z0, z1 = -200, max(S(lightpos)[1], 450) + 100
    s2 = min(bw / (u1 - u0), (bh - 30) / (z1 - z0)); Q = lambda u, z: (bx0 + (u - u0) * s2, by0 + 26 + (z1 - z) * s2)
    d.rectangle([bx0, by0, bx0 + bw, by0 + bh], outline=(190, 190, 190)); d.text((bx0 + 6, by0 + 4), title, fill=(40, 40, 40), font=FS)
    for s in segs:
        a, c = S(s[0]), S(s[1])
        if u0 - 50 <= a[0] <= u1 + 50 and z0 - 50 <= a[1] <= z1: d.line([Q(*a), Q(*c)], fill=(110, 110, 110), width=1)
    d.line([Q(u0, -163), Q(u1, -163)], fill=(160, 160, 160), width=2)
    lp, gp = S(lightpos), S(gear); d.ellipse([Q(*lp)[0] - 6, Q(*lp)[1] - 6, Q(*lp)[0] + 6, Q(*lp)[1] + 6], fill=(40, 40, 40) if extra is None else (0, 160, 80)); d.ellipse([Q(*gp)[0] - 6, Q(*gp)[1] - 6, Q(*gp)[0] + 6, Q(*gp)[1] + 6], fill=(230, 120, 0))
    d.line([Q(*lp), Q(*gp)], fill=(220, 60, 60) if extra is None else (0, 160, 80), width=2)
    if extra: d.text((bx0 + 6, by0 + bh - 22), extra, fill=(0, 120, 60), font=FT)
LMAP = {L['id']: L for L in J['lights']}
section((940, 50, 940, 330), SEC['front'], SEC['front']['segs'], LMAP[SEC['front']['light']]['posUeCm'], gears['front'], '剖面 A：高位灯 %s → 前起落架（灰 = 船体剖线；红 = 光路，首遇船体）' % SEC['front']['light'].replace('wpart_', ''))
section((940, 395, 940, 330), SEC['rear'], SEC['rear']['segs'], LMAP[SEC['rear']['light']]['posUeCm'], gears['rear'], '剖面 B：高位灯 %s → 后起落架（红 = 光路，首遇发动机罩 / 主壳）' % SEC['rear']['light'].replace('wpart_', ''))
section((940, 740, 940, 290), LJ['section'], LSEG, [b['x'], b['y'], -163 + b['headAboveFloorCm']], gears['front'], '剖面 C：备用检修灯 → 前起落架（绿）', extra='灯头离地 %d cm，距前起落架 %.1f m，离船体 ≥ %.1f m，直射可达 %d/%d 个朝灯采样面，需半锥角约 %.0f°' % (b['headAboveFloorCm'], b['distToGearCm'] / 100, b['hullClearanceCm'] / 100, b['clear'], b['facing'], LJ['coneHalfAngleToCoverDeg']))
# ---------------- table
ty = 1050; d.text((20, ty), '逐灯核对（采样 = 朝泊位相机的支柱外套 / 脚座上壳面中心；前 %d 个、后 %d 个）' % (J['targets']['front']['samples'], J['targets']['rear']['samples']), fill=(20, 20, 20), font=FS); ty += 26
hdr = ['灯源', '位置 UE cm', '离地 m', '有效距 m', '半锥角', '前：距离内/锥内/直达', '前：首个遮挡', '后：距离内/锥内/直达', '后：首个遮挡']; xs = [20, 120, 330, 400, 480, 555, 760, 1010, 1215]
for x, t in zip(xs, hdr): d.text((x, ty), t, fill=(60, 60, 60), font=FT)
ty += 22; table = []
for L in J['lights']:
    f = J['targets']['front']['lights'][L['id']]; r = J['targets']['rear']['lights'][L['id']]
    occ = lambda v: (v['firstOccluders'][0][1] if v['firstOccluders'] else '—')
    row = [L['id'].replace('wpart_', ''), '(%.0f, %.0f, %.0f)' % tuple(L['posUeCm']), '%.1f' % (L['heightAboveFloorCm'] / 100), '%.0f' % (L['rangeCm'] / 100), '%.0f°' % L['halfAngleDeg'],
           '%d/%d/%d' % (f['inRange'], f['inCone'], f['unblocked']), occ(f), '%d/%d/%d' % (r['inRange'], r['inCone'], r['unblocked']), occ(r)]
    for x, t in zip(xs, row): d.text((x, ty), t, fill=(30, 30, 30), font=FT)
    table.append(dict(zip(['id', 'pos', 'heightM', 'rangeM', 'halfAngle', 'front', 'frontOccluder', 'rear', 'rearOccluder'], row))); ty += 21
ty += 8
R = ['源码推断的运行状态（单列，实机强度由工程验）：install_runtime_world.py — 衰减半径 = range×100 cm，内 / 外锥 = innerSpotAngle/2、spotAngle/2，阴影开，可移动；',
     'WayfarerLighting.cpp — 运行时 Candela = 源强度 × 缩放、平方反比衰减；DefaultGame.ini：高位四灯 HangarCeilingIntensityScale 512 → 约 2150 cd，00700 / 00701 用 StationIntensityScale 64 → 128 / 109 cd；工位灯锥角加宽只作用于舱内灯。',
     '结论：四盏高位灯在距离与锥内但光路全被船体挡住；两盏低位灯朝向对但距起落架 21–26 m，超出 17 / 8 m 有效距离（00701 另被机库件 00358 挡住）→ 前后两处都缺有效侧光，按备用给一盏检修灯工位（只对前起落架）。']
for i, t in enumerate(R): d.text((20, ty + i * 24), t, fill=(150, 30, 20), font=FT)
im.save(OUTP)
json.dump({'table': table, 'lamp': LJ['best'], 'lampAimDir': LJ['aimDir'], 'lampConeHalfAngleDeg': LJ['coneHalfAngleToCoverDeg'], 'gearCentroids': gears}, open(OUTJ, 'w', encoding='utf-8'), indent=1, ensure_ascii=False); print('SHEET_OK')
