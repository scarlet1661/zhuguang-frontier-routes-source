# ART-WORLD-14 candidate-layout-p0 (Claude, MAIN571 main): the labelled top-down plan (site UE X right, Y up) with scale bars. Left: the middle zone (+-2.6 km)
# with the original protected areas (300 m scenery buffer around the transit axis, approach / pad keep-clear boxes, the installed site footprint), the new
# rocks as their transformed AABB footprints by group, and the cameras (1 = incoming-positive-x, the ordinary +X navigation side; 2 = arrival, the OLD fixed
# -X camera; 3 = berth-north). Right: the far band to 12 km. Author diagram only (not a player image). Usage: python e4_plan.py <layout dir> <out png>
import sys, os, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True
LD, OUTP = sys.argv[1], sys.argv[2]; LAY = json.load(open(os.path.join(LD, 'layout.json'), encoding='utf-8'))
GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..'))
CT = json.load(open(os.path.join(GAME, *LAY['contract']['path'].split('/')), encoding='utf-8-sig')); PROT = json.load(open(os.path.join(CT['sourcePack'], 'protection.json'), encoding='utf-8-sig'))
SKY = json.load(open(os.path.join(CT['sourcePack'], 'sky-reference.json'), encoding='utf-8-sig')); VIEWS = {v['id']: v for v in CT['main']['views']}
FONT = 'C:/Windows/Fonts/msyh.ttc'; f = lambda n: ImageFont.truetype(FONT, n)
BG, GRID, TXT = (18, 22, 28), (34, 40, 50), (225, 230, 238)
GC = {'A': (235, 120, 105), 'B': (120, 205, 120), 'C': (120, 155, 235), 'E': (200, 130, 225), 'D': (235, 200, 110)}
CAMS = [('incoming-positive-x', (120, 220, 255), '1'), ('arrival', (255, 160, 90), '2'), ('berth-north', (255, 235, 140), '3')]
def panel(size, half_m, layers, cams, labels):
    im = Image.new('RGB', (size, size), BG); d = ImageDraw.Draw(im); s = size / (2 * half_m); P = lambda xm, ym: (size / 2 + xm * s, size / 2 - ym * s)
    step = 500 if half_m < 4000 else 2000
    for g in range(-int(half_m // step) * step, int(half_m) + 1, step): d.line([P(g, -half_m), P(g, half_m)], fill=GRID); d.line([P(-half_m, g), P(half_m, g)], fill=GRID)
    r = PROT['addedSceneryOnly']['radiusCm'] / 100.0; d.rectangle([P(-half_m, r), P(half_m, -r)], fill=(38, 54, 44))
    for bb in PROT['originalAssemblyBounds']:
        lo, hi = bb['boundsUeCm']; d.rectangle([P(lo[0] / 100, hi[1] / 100), P(hi[0] / 100, lo[1] / 100)], fill=(120, 122, 128))
    for k in ('approach', 'pad'):
        bb = PROT['originalKeepClearCm'][k]; d.rectangle([P(bb['min'][0] / 100, bb['max'][1] / 100), P(bb['max'][0] / 100, bb['min'][1] / 100)], outline=(230, 190, 90), width=2)
    for it in LAY['instances']:
        if it['layer'] not in layers: continue
        lo, hi = it['boundsUeCm']; a = P(lo[0] / 100, hi[1] / 100); b = P(hi[0] / 100, lo[1] / 100)
        if b[0] - a[0] < 5: c = P(it['locationUeCm'][0] / 100, it['locationUeCm'][1] / 100); a = (c[0] - 2.5, c[1] - 2.5); b = (c[0] + 2.5, c[1] + 2.5)
        d.ellipse([a, b], fill=GC[it['id'][0]], outline=(15, 15, 15))
    for vid, col, num in cams:
        v = VIEWS[vid]; e = np.array(v['eyeUeCm'][:2]) / 100.0; t = np.array(v['targetUeCm'][:2]) / 100.0; u = (t - e) / np.linalg.norm(t - e); h = math.radians(v['fovH'] / 2); L = half_m * 0.45
        for sg in (-1, 1):
            c, sn = math.cos(sg * h), math.sin(sg * h); rr = np.array([u[0] * c - u[1] * sn, u[0] * sn + u[1] * c]); d.line([P(*e), P(*(e + rr * L))], fill=col, width=2)
        pe = P(*e); d.ellipse([pe[0] - 13, pe[1] - 13, pe[0] + 13, pe[1] + 13], fill=col); d.text((pe[0] - 6, pe[1] - 16), num, font=f(20), fill=(10, 10, 10))
    for txt, pos, col in labels: d.text(P(*pos), txt, font=f(24), fill=col)
    bar = 1000 if half_m < 4000 else 5000; y = size - 50; d.line([(30, y), (30 + bar * s, y)], fill=TXT, width=4)
    for x in (30, 30 + bar * s): d.line([(x, y - 9), (x, y + 9)], fill=TXT, width=3)
    d.text((30, y + 10), '%d km' % (bar // 1000), font=f(22), fill=TXT); return im, P, s, d
W, H = 2460, 1330; img = Image.new('RGB', (W, H), BG); D = ImageDraw.Draw(img)
D.text((50, 24), 'MAIN571 砾环周边岩群推荐布局 · 俯视（X 向右，自动航路从右侧 +X 进入；Y 向北 = 母岩方向）', font=f(32), fill=TXT)
left, P1, s1, d1 = panel(1100, 2600, ('middle', 'far'), CAMS, [('A 北侧岩群（密）', (420, 1230), GC['A']), ('B 南侧拖尾（疏）', (-200, -1180), GC['B']), ('C 基地后方岩群', (-1700, 1320), GC['C']), ('E 北侧天际线', (-350, 2050), GC['E'])])
a = P1(2550, 0); b = P1(1900, 0); d1.line([a, b], fill=(120, 220, 255), width=5); d1.polygon([b, (b[0] + 18, b[1] - 10), (b[0] + 18, b[1] + 10)], fill=(120, 220, 255))
right, P2, s2, d2 = panel(1100, 12500, ('far', 'middle'), [], [])
c = P2(0, 0)
for rm, lab in ((2000, '2 km'), (12000, '12 km')): r = rm * s2; d2.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], outline=(80, 90, 105)); d2.text((c[0] + r * 0.71 + 4, c[1] - r * 0.71 - 28), lab, font=f(20), fill=(150, 160, 175))
sd = np.array(SKY['siteDirectionToStar'][:2]); sd /= np.linalg.norm(sd); a = P2(*(sd * 8000)); b = P2(*(sd * 11800)); d2.line([a, b], fill=(255, 220, 120), width=3)
d2.text((b[0] - 330, b[1] + 10), '恒星方向（来源推算，水平投影）', font=f(20), fill=(255, 220, 120))
img.paste(left, (50, 90)); img.paste(right, (1210, 90)); D.text((50 + 6, 90 + 6), '中景 ±2.6 km', font=f(24), fill=(170, 178, 190)); D.text((1210 + 6, 90 + 6), '远景带 ±12.5 km（同一坐标）', font=f(24), fill=(170, 178, 190))
x0 = 2330; y = 100; D.text((x0 - 10, y), '图例', font=f(24), fill=TXT); y += 40
for gid, t in (('A', 'A 中景'), ('B', 'B 中景'), ('C', 'C 中景'), ('E', 'E 中景'), ('D', 'D 远景')):
    D.ellipse([x0, y + 6, x0 + 18, y + 24], fill=GC[gid]); D.text((x0 + 26, y), t, font=f(20), fill=TXT); y += 34
leg = ['① incoming-positive-x：普通航行进近一侧（+X，航路弦上 2 km 处，来源推算的构图机位，非实测驾驶镜头）。',
       '② arrival：旧固定 −X 材质对照机位，仅作参考，不是普通航行方向。   ③ berth-north：正常泊位机位。',
       '灰 = 现装站点外包（不移动）；黄框 = 原进近 / 泊位保留盒；绿带 = 航路两侧 300 m 新增岩体禁入带（作者缓冲，不是飞行碰撞）；彩色 = 新增实例外包，按组着色。',
       '%d 个新实例，LOD0 共 %d 三角，只复用 WORLD13 四种已装岩体，无新网格、贴图或材质。CPU 布局提案，不代表实机。' % (LAY['budget']['instances'], LAY['budget']['lod0Triangles'])]
for i, t in enumerate(leg): D.text((50, 1205 + i * 30), t, font=f(21), fill=(195, 202, 214))
img.save(OUTP); print('PLAN', OUTP)
