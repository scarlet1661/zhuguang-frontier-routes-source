# 北辰 east dock -> hall: walking route to the first impassable place and the required openings (proposal only; nothing is modelled or changed).
# Uses the walking grid of b1_walk.py. Route = shortest 8-connected path on the capsule-clear deck from the airlock landing to the apron cell beside the
# connector's east wall (the only real door into the terminal is S0's connector door). Wall data = installed triangles of outer_hub/005 and 006 + W05 boxes.
# Usage: python c1_plan.py <walk dir> <scene dir> <out dir>
import os, sys, json, math, numpy as np
from collections import deque
from PIL import Image, ImageDraw, ImageFont
WK, SCN, OUT = sys.argv[1:4]; os.makedirs(OUT, exist_ok=True); F = lambda s: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', s)
W = np.load(os.path.join(WK, 'walk.npz'), allow_pickle=True); CLEAR, REACH, OBST, SUPP, PAD, xs, ys = W['CLEAR'], W['REACH'], W['OBST'], W['SUPP'], W['PAD'], W['xs'], W['ys']; G = float(xs[1] - xs[0]); X0, Y0 = xs[0] - G / 2, ys[0] - G / 2
idx = lambda x, y: (int((x - X0) / G), int((y - Y0) / G))
START = (112.4, 135.0); GOAL = (3.375, 74.0); s, g = idx(*START), idx(*GOAL); assert REACH[g], 'goal not reachable'
par = {s: None}; q = deque([s]); D8 = [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)]
dist = {s: 0.0}
import heapq
h = [(0.0, s)]
while h:
    dcur, c = heapq.heappop(h)
    if c == g: break
    if dcur > dist[c]: continue
    for di, dj in D8:
        n = (c[0] + di, c[1] + dj)
        if 0 <= n[0] < CLEAR.shape[0] and 0 <= n[1] < CLEAR.shape[1] and CLEAR[n]:
            nd = dcur + G * math.hypot(di, dj)
            if nd < dist.get(n, 1e18): dist[n] = nd; par[n] = c; heapq.heappush(h, (nd, n))
path = []; c = g
while c is not None: path.append((float(xs[c[0]]), float(ys[c[1]]))); c = par[c]
path = path[::-1]; L = dist[g]
# simplify for drawing
simp = [path[0]]
for p in path[1:-1]:
    if math.dist(p, simp[-1]) > 4.0: simp.append(p)
simp.append(path[-1])
FACTS = {
 'firstImpassable': {'what': 'east side wall of the S0 connector (outer_hub/005), a full-height solid wall', 'wallSegmentSiteM': {'x': [2.5, 2.8], 'y': [60.0, 83.1], 'z': [-2.17, 2.30]}, 'posts': 'dark frames at y 64.6-65.4, 71.1-71.9, 77.6-78.4',
                     'standingPointSiteM': GOAL, 'floorDifferenceM': 0.40, 'floors': {'deckTop': -2.05, 'connectorFloorTop(W05)': -1.65}, 'routeLengthFromAirlockM': round(L, 1), 'why': 'the terminal (outer_hub/006) has no other door at walking height: wing walls x +-32 and +-12.1 run y 83-119 from z -2.15 to 9.0; the only opening is the connector door (x +-3.05, head z 2.50, y 83.06-84.86) inside the connector'},
 'optionA_joinS0': {'openings': [{'piece': 'outer_hub/005 SM_W04_Hub_Connector (installed)', 'wall': 'east side wall x 2.5-2.8', 'openingSiteM': {'y': [73.0, 75.0], 'z': [-1.65, 0.85]}, 'clearM': [2.0, 2.5], 'note': 'between the frames at y 71.9 and 77.6; same 2.0 x 2.5 m structural opening as the W05 interior doors'}],
                    'step': {'rise': 0.40, 'risers': 3, 'riserM': 0.133, 'treadM': 0.30, 'landingOutside': 'apron x 2.8-4.0'}, 'then': 'S0 route: connector -> terminal door -> W05 airlock (doors 1.92 x 2.47) -> spine -> hall (48.3 m from the pad edge)', 'cost': 'shares the S0 walkway and its single door; S0 geometry otherwise unchanged'},
 'optionB_independent': {'openings': [{'piece': 'outer_hub/006 SM_W04_Hub_Terminal east wing (installed, solid massing x 12.1-32, y 83-119, z -2.15-9.0)', 'wall': 'east face x 32.0', 'openingSiteM': {'y': [100.0, 102.0], 'z': [-2.05, 0.45]}, 'clearM': [2.0, 2.5]},
                                       {'piece': 'outer_hub/006 east wing', 'wall': 'passage carved through the solid wing x 12.1-32 (19.9 m)', 'openingSiteM': {'y': [100.0, 102.0], 'z': [-2.05, 0.85]}, 'note': 'the wing is a closed box with no interior; a corridor must be cut'},
                                       {'piece': 'W05 / MAIN559 interior hall east wall W05_020 (x 10.0-10.22, y 98.81-103.0)', 'wall': 'east wall south of the supply window', 'openingSiteM': {'y': [100.0, 102.0], 'z': [-1.65, 0.85]}, 'clearM': [2.0, 2.5], 'note': '1.0 m pier to the supply window (y 103.0) and its booth wall W05_025 (y 102.8)'}],
                         'step': {'rise': 0.40, 'where': 'inside the wing before the hall wall'}, 'cost': 'independent of S0 but cuts the installed terminal shell and the installed hall wall'},
 'protected': {'S0pad': 'X +-70, Y +-60 m not walked', 'tanks reuse00 / west hangar / S0 route': 'untouched', 'airlockLanding': {'deckEdgeX': 113.0, 'tubePlanarM': 8.06, 'shipHeading': '-Y'}}}
json.dump({'facts': FACTS, 'routeSiteM': [[round(a, 2), round(b, 2)] for a, b in simp]}, open(os.path.join(OUT, 'passage-proposal.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
# ---------------------------------------------------------------- plan sheet
S = 6.0; PX0, PX1, PY0, PY1 = -40, 125, 55, 142; PW, PH = int((PX1 - PX0) * S), int((PY1 - PY0) * S); P = lambda x, y: ((x - PX0) * S, (y - PY0) * S)
A = np.zeros((len(ys), len(xs), 3), np.uint8); A[:] = (24, 28, 32); A[SUPP.T] = (66, 70, 76); A[(PAD & SUPP).T] = (48, 52, 80); A[OBST.T] = (150, 104, 70); A[(REACH & ~OBST).T] = (52, 120, 80)
base = Image.fromarray(A); sx = int(S * G * len(xs)); sy = int(S * G * len(ys)); base = base.resize((sx, sy), Image.NEAREST)
im = Image.new('RGB', (PW, PH), (24, 28, 32)); im.paste(base, (int((X0 - PX0) * S), int((Y0 - PY0) * S))); d = ImageDraw.Draw(im, 'RGBA')
d.line([P(*p) for p in simp], fill=(255, 230, 90), width=4); d.ellipse([P(*START)[0] - 7, P(*START)[1] - 7, P(*START)[0] + 7, P(*START)[1] + 7], fill=(255, 120, 200))
d.rectangle([P(113, 133), P(120, 137)], fill=(255, 120, 200, 180)); d.text(P(88, 129.0), '东侧气闸落点（平距 8.06 m）', font=F(15), fill=(255, 160, 215))
d.rectangle([P(2.5, 60.0), P(2.8, 83.1)], fill=(255, 70, 70)); d.text(P(4.0, 61.0), '① 第一个走不通：连接廊东墙', font=F(16), fill=(255, 120, 120))
d.rectangle([P(2.4, 73.0), P(3.0, 75.0)], fill=(255, 230, 90)); d.text(P(4.0, 72.0), '方案 A 开口 y 73–75，宽 2.0 高 2.5；外侧 3 级台阶 0.40 m', font=F(14), fill=(255, 230, 120))
for (x0, x1, y0, y1) in ((31.7, 32.3, 100.0, 102.0), (12.1, 32.0, 100.0, 102.0), (9.9, 10.32, 100.0, 102.0)): d.rectangle([P(x0, y0), P(x1, y1)], outline=(120, 200, 255), width=2)
d.text(P(13.0, 103.0), '方案 B：切开东翼实体 19.9 m + 两处 2.0 × 2.5 开口', font=F(14), fill=(140, 210, 255)); d.rectangle([P(-10, 99), P(10, 112)], outline=(255, 255, 255), width=2); d.text(P(-9.5, 105), '公共大厅', font=F(15), fill=(255, 255, 255))
d.text(P(-6.5, 64), 'S0 连接廊', font=F(13), fill=(230, 230, 230)); d.text(P(-38, 56.5), 'S0 泊位坪（保护，不走）', font=F(13), fill=(150, 160, 230))
for x in range(-40, 121, 20): d.text(P(x, PY1 - 3), str(x), font=F(12), fill=(210, 210, 210))
for y in range(60, 141, 20): d.text(P(PX0 + 0.5, y), str(y), font=F(12), fill=(210, 210, 210))
sh = Image.new('RGB', (PW + 700, PH + 90), (18, 24, 28)); e = ImageDraw.Draw(sh); sh.paste(im, (20, 80))
e.text((20, 14), '北辰东侧大型船外接泊位 → 公共大厅：人员通行定位（方案，未建模）', font=F(24), fill=(240, 240, 240))
e.text((20, 50), '俯视，站点 UE 米（x 右，+y 下）；绿 = 从气闸出发人行可达（甲板面 −2.05，净高 2.2 m，人体半径 0.32 m）；褐 = 人行高度内的现装构件；蓝灰 = S0 坪', font=F(14), fill=(170, 180, 186))
x0 = PW + 40; y = 92
def para(t, col=(206, 212, 216), size=15, gap=8):
    global y
    line = ''
    for ch in t:
        line += ch
        if e.textlength(line, font=F(size)) > 630: e.text((x0, y), line, font=F(size), fill=col); y += size + 8; line = ''
    if line: e.text((x0, y), line, font=F(size), fill=col); y += size + 8
    y += gap
para('结论：不改现装外壳走不通，停在方案。', (255, 140, 140), 20, 6)
para('从气闸沿甲板走 %.0f m 能到 S0 连接廊东侧前坪，但这里是第一个走不通的地方：连接廊东墙是整面实墙（x 2.5–2.8，y 60–83.1，z −2.17–2.30），墙里地面高 0.40 m（甲板 −2.05，连接廊 −1.65）。航站楼在人行高度只有连接廊尽头这一个门洞；两翼是实体（x ±12.1–32，y 83–119，到 z 9.0）。' % L, gap=10)
para('方案 A（改动最小，并入 S0）', (255, 230, 120), 18, 2)
para('在连接廊东墙 y 73–75 开 2.0 × 2.5 m 门洞（地面 −1.65 起），位于 y 71.9 与 77.6 两榀门架之间；墙外加 3 级台阶（每级 0.133 m）。之后走 S0 的门、气闸、内廊进大厅。代价：与 S0 共用一扇门和一条连接廊。', gap=10)
para('方案 B（独立通路）', (140, 210, 255), 18, 2)
para('东翼东面 x 32 开 2.0 × 2.5 m 洞（y 100–102），在实体东翼里切 19.9 m 通道，再在大厅东墙 W05_020（x 10.0–10.22）y 100–102 开门，离补给窗 1.0 m；0.40 m 台阶放在翼内。代价：切现装航站楼外壳和现装大厅墙。', gap=10)
para('保留：S0 坪和步行路线、西侧邻库、储罐组 reuse00 都不动；东侧船位仍按 80 × 24 m 假设、最终艏向 −Y、气闸平距 8.06 m。', (170, 180, 186), 14, 0)
sh.save(os.path.join(OUT, 'passage-plan.png')); print(json.dumps({'routeM': round(L, 1), 'goal': GOAL, 'nodes': len(simp)}))
