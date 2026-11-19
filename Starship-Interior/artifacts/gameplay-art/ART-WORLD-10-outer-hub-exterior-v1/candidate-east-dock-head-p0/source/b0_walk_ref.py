# 北辰 east off-station dock -> public hall: walking-band occupancy + reachability (Claude, 2026-11-18). Site UE metres.
# Obstacles: every installed outer_hub triangle (current assembly) whose z-range meets the walking band of the deck (deck top -2.05; band -1.95 .. +0.15 =
# 0.10 m step tolerance and 2.20 m headroom) + the installed interior walls / floors (W05 staging-p0 collision proposal = the MAIN559 interior spans) and
# the protected volumes: S0 pad keep-clear (X +-70, Y +-60) and the reserved interior / connector volumes are NOT walkable from the deck. Support: a cell is
# walkable only where a deck-top triangle (top z -2.05 +- 0.06) lies under it. Person capsule radius 0.32 m (W05). Start = the dock airlock landing.
# Usage: python b1_walk.py <scene dir> <out dir>
import os, sys, json, math, hashlib, numpy as np
from collections import deque
from PIL import Image, ImageDraw, ImageFont
SCN, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True); F = lambda s: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', s); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
GA = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art'; W05 = os.path.join(GA, 'ART-WORLD-05-station-interior-v1', 'staging-p0', 'data', 'collision-proposal.json')
Z = np.load(os.path.join(SCN, 'scene.npz'), allow_pickle=True); T = Z['b_tris'] / 100.0; I = Z['b_inst']
CB = json.load(open(W05, encoding='utf-8'))['boxes']
DECK = -2.05; BAND = (DECK + 0.10, DECK + 2.20); R = 0.32; G = 0.25; X0, X1, Y0, Y1 = -45.0, 125.0, 55.0, 215.0
nx, ny = int((X1 - X0) / G), int((Y1 - Y0) / G); xs = X0 + (np.arange(nx) + 0.5) * G; ys = Y0 + (np.arange(ny) + 0.5) * G
def tri_cells(t):
    lo = np.floor((t[:, :2].min(0) - [X0, Y0]) / G).astype(int); hi = np.ceil((t[:, :2].max(0) - [X0, Y0]) / G).astype(int)
    hi = np.maximum(hi, lo + 1); lo = np.clip(lo, 0, [nx, ny]); hi = np.clip(hi, 0, [nx, ny])                     # walls on a grid line keep one cell
    if (hi <= lo).any(): return None
    gx, gy = np.meshgrid(xs[lo[0]:hi[0]], ys[lo[1]:hi[1]], indexing='ij'); P = np.stack([gx, gy], -1); a, b, c = t[:, :2]
    def side(p, q, r): return (q[0] - p[0]) * (r[..., 1] - p[1]) - (q[1] - p[1]) * (r[..., 0] - p[0])
    s1, s2, s3 = side(a, b, P), side(b, c, P), side(c, a, P); inside = ((s1 >= -1e-9) & (s2 >= -1e-9) & (s3 >= -1e-9)) | ((s1 <= 1e-9) & (s2 <= 1e-9) & (s3 <= 1e-9))
    # thin (vertical) triangles: mark the cells their edges pass through
    if np.abs(np.cross(b - a, c - a)) < 1e-6 * max(1.0, np.ptp(t[:, :2], 0).max() ** 2) or inside.sum() == 0:
        m = np.zeros_like(inside)
        for p_, q_ in ((a, b), (b, c), (c, a)):
            n = int(max(2, np.linalg.norm(q_ - p_) / (G / 2)));
            for s in np.linspace(0, 1, n): pt = p_ + (q_ - p_) * s; i, j = int((pt[0] - X0) / G) - lo[0], int((pt[1] - Y0) / G) - lo[1]
            for s in np.linspace(0, 1, n):
                pt = p_ + (q_ - p_) * s; i, j = int((pt[0] - X0) / G) - lo[0], int((pt[1] - Y0) / G) - lo[1]
                if 0 <= i < m.shape[0] and 0 <= j < m.shape[1]: m[i, j] = True
        inside = m
    return lo, hi, inside
OBST = np.zeros((nx, ny), bool); SUPP = np.zeros((nx, ny), bool); WHO = np.full((nx, ny), '', object)
for t, inst in zip(T, I):
    zl, zh = t[:, 2].min(), t[:, 2].max()
    if inst == 'REF_Ship': continue
    if abs(zh - DECK) < 0.06 and abs(zl - DECK) < 0.06:                                     # deck top surface
        r = tri_cells(t)
        if r: lo, hi, m = r; SUPP[lo[0]:hi[0], lo[1]:hi[1]] |= m
        continue
    if zh < BAND[0] or zl > BAND[1]: continue
    r = tri_cells(t)
    if r: lo, hi, m = r; OBST[lo[0]:hi[0], lo[1]:hi[1]] |= m; sub = WHO[lo[0]:hi[0], lo[1]:hi[1]]; sub[m & (sub == '')] = str(inst)
for b in CB:                                                                                 # interior walls / floors (floor top -1.65 -> 0.40 m above the deck = a step)
    lo = np.array(b['minUeCm']) / 100.0; hi = np.array(b['maxUeCm']) / 100.0
    if hi[2] < BAND[0] or lo[2] > BAND[1]: continue
    i0, i1 = int((lo[0] - X0) / G), int(math.ceil((hi[0] - X0) / G)); j0, j1 = int((lo[1] - Y0) / G), int(math.ceil((hi[1] - Y0) / G))
    OBST[max(i0, 0):max(i1, 0), max(j0, 0):max(j1, 0)] = True; sub = WHO[max(i0, 0):max(i1, 0), max(j0, 0):max(j1, 0)]; sub[sub == ''] = 'W05:' + b['piece']
PAD = (np.abs(xs)[:, None] <= 70.0) & (np.abs(ys)[None, :] <= 60.0)                          # S0 pad keep-clear: not a walking area for the dock route
FREE = SUPP & ~OBST & ~PAD
# capsule clearance: erode free space by R (disc)
rr = int(math.ceil(R / G)); off = [(i, j) for i in range(-rr, rr + 1) for j in range(-rr, rr + 1) if (i * G) ** 2 + (j * G) ** 2 <= R * R + 1e-9]
blocked = ~FREE; CLEAR = FREE.copy()
for i, j in off: CLEAR &= ~np.roll(np.roll(blocked, i, 0), j, 1)
START = (112.4, 135.0); si, sj = int((START[0] - X0) / G), int((START[1] - Y0) / G)
assert FREE[si, sj], 'start cell not free'
# allow the start even if the 0.32 clearance clips the deck edge
CLEAR[si, sj] = True
seen = np.full((nx, ny), -1, int); seen[si, sj] = 0; q = deque([(si, sj)])
while q:
    i, j = q.popleft()
    for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
        a, b = i + di, j + dj
        if 0 <= a < nx and 0 <= b < ny and seen[a, b] < 0 and CLEAR[a, b]: seen[a, b] = seen[i, j] + 1; q.append((a, b))
REACH = seen >= 0
# target: the hall interior (x +-10, y 99..112) and the S0 route spaces (connector x +-2.4 y 60..85, airlock, spine); report the reachable cell nearest to them
tx, ty = np.meshgrid(xs, ys, indexing='ij'); dist_hall = np.hypot(np.maximum(0, np.abs(tx) - 10), np.maximum(0, np.maximum(99 - ty, ty - 112)))
dist_conn = np.hypot(np.maximum(0, np.abs(tx) - 2.4), np.maximum(0, np.maximum(60 - ty, ty - 85)))
k = np.argmin(np.where(REACH, dist_hall, 1e9)); ki, kj = np.unravel_index(k, REACH.shape); k2 = np.argmin(np.where(REACH, dist_conn, 1e9)); ci, cj = np.unravel_index(k2, REACH.shape)
def around(i, j, rad=6):
    sub = WHO[max(i - rad, 0):i + rad + 1, max(j - rad, 0):j + rad + 1]; return sorted({w for w in sub.ravel() if w})
RES = {'start': START, 'reachableAreaM2': round(float(REACH.sum() * G * G), 1), 'reachableExtent': [round(float(xs[REACH.any(1)].min()), 2), round(float(xs[REACH.any(1)].max()), 2), round(float(ys[REACH.any(0)].min()), 2), round(float(ys[REACH.any(0)].max()), 2)],
       'nearestToHall': {'at': [round(float(xs[ki]), 2), round(float(ys[kj]), 2)], 'gapToHallM': round(float(dist_hall[ki, kj]), 2), 'blockersNearby': around(ki, kj)},
       'nearestToConnector': {'at': [round(float(xs[ci]), 2), round(float(ys[cj]), 2)], 'gapM': round(float(dist_conn[ci, cj]), 2), 'blockersNearby': around(ci, cj)},
       'grid': {'cellM': G, 'band': BAND, 'capsuleR': R}, 'sources': {'scene': json.load(open(os.path.join(SCN, 'scene.json'), encoding='utf-8'))['assembly'], 'interiorBoxes': {'path': 'Starship-Interior/artifacts/gameplay-art/ART-WORLD-05-station-interior-v1/staging-p0/data/collision-proposal.json', 'sha256': sha(W05)}}}
np.savez_compressed(os.path.join(OUT, 'walk.npz'), OBST=OBST, SUPP=SUPP, PAD=PAD, CLEAR=CLEAR, REACH=REACH, xs=xs, ys=ys, WHO=WHO.astype(str))
json.dump(RES, open(os.path.join(OUT, 'walk.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
S = 5.0; im = Image.new('RGB', (nx * 1 + 0, ny), (0, 0, 0))
A = np.zeros((ny, nx, 3), np.uint8); A[:] = (24, 28, 32); A[SUPP.T] = (70, 74, 80); A[(PAD & SUPP).T] = (60, 60, 90); A[OBST.T] = (170, 110, 70); A[REACH.T] = (60, 200, 110)
img = Image.fromarray(A[::-1] if False else A).resize((nx * 2, ny * 2), Image.NEAREST); d = ImageDraw.Draw(img)
P = lambda x, y: ((x - X0) / G * 2, (y - Y0) / G * 2)
d.ellipse([P(*START)[0] - 5, P(*START)[1] - 5, P(*START)[0] + 5, P(*START)[1] + 5], fill=(255, 120, 200)); d.rectangle([P(-10, 99), P(10, 112)], outline=(255, 255, 255), width=2)
for x in range(-40, 121, 20): d.text(P(x, Y0 + 0.5), str(x), font=F(12), fill=(255, 255, 255))
for y in range(60, 211, 20): d.text(P(X0 + 0.5, y), str(y), font=F(12), fill=(255, 255, 255))
img.save(os.path.join(OUT, 'walk-map.png')); print(json.dumps(RES, ensure_ascii=False))
