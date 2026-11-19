# MAIN650 backup (footprint only, nothing laid out): an enclosed corridor from the docking-head station door to the S0 connector's east wall (005).
# Grid = the frozen MAIN648 walking grid (proposal-east-dock-passage-p0/source/b1_walk.py, lines up to FREE) with the band raised to the corridor
# height (deck +0.10 .. +3.90 m: 3.6 m tall enclosed corridor incl. roof) and the docking head added as an obstacle. On that grid: Euclidean clearance
# (chamfer 3-4) of every free deck cell, then the WIDEST path (maximise the smallest clearance) from the station door to the connector wall. A 3.4 m wide
# corridor needs clearance >= 1.70 m; the first cell along the widest path below that is the first conflict.  Usage: python c1_backup.py <scene dir> <head dir> <out dir>
import os, sys, json, math, heapq, numpy as np
from PIL import Image, ImageDraw, ImageFont
SCN, HD, OUT = sys.argv[1:4]; os.makedirs(OUT, exist_ok=True); HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, 'b0_walk_ref.py'), encoding='utf-8').read().split('\n'); cut = [i for i, l in enumerate(src) if l.startswith('FREE = ')][0]
code = '\n'.join(src[:cut + 1]).replace("DECK = -2.05; BAND = (DECK + 0.10, DECK + 2.20)", "DECK = -2.05; BAND = (DECK + 0.10, DECK + 3.90)")
assert 'DECK + 3.90' in code
sys.argv = ['b0', SCN, OUT]; g = {'__name__': 'grid'}; exec(compile(code, 'b0_walk_ref', 'exec'), g)
OBST, SUPP, PAD, xs, ys, G, X0, Y0, WHO, tri_cells = g['OBST'], g['SUPP'], g['PAD'], g['xs'], g['ys'], g['G'], g['X0'], g['Y0'], g['WHO'], g['tri_cells']
HT = np.load(os.path.join(HD, 'head_tris_m.npy'))
for t in HT[:0]:                                                                              # the corridor attaches to the head's door: the head is not an obstacle to its own corridor
    if t[:, 2].max() < g['BAND'][0] or t[:, 2].min() > g['BAND'][1]: continue
    r = tri_cells(t)
    if r: lo, hi, m = r; OBST[lo[0]:hi[0], lo[1]:hi[1]] |= m; sub = WHO[lo[0]:hi[0], lo[1]:hi[1]]; sub[m & (sub == '')] = 'docking head'
FREE = SUPP & ~OBST & ~PAD
# chamfer distance (in cells) to the nearest non-free cell
INF = 10 ** 9; Dm = np.where(FREE, INF, 0).astype(np.int64); nx, ny = Dm.shape
for i in range(nx):
    for j in range(ny):
        if Dm[i, j]:
            v = Dm[i, j]
            if i > 0: v = min(v, Dm[i - 1, j] + 3)
            if j > 0: v = min(v, Dm[i, j - 1] + 3)
            if i > 0 and j > 0: v = min(v, Dm[i - 1, j - 1] + 4)
            if i > 0 and j < ny - 1: v = min(v, Dm[i - 1, j + 1] + 4)
            Dm[i, j] = v
for i in range(nx - 1, -1, -1):
    for j in range(ny - 1, -1, -1):
        if Dm[i, j]:
            v = Dm[i, j]
            if i < nx - 1: v = min(v, Dm[i + 1, j] + 3)
            if j < ny - 1: v = min(v, Dm[i, j + 1] + 3)
            if i < nx - 1 and j < ny - 1: v = min(v, Dm[i + 1, j + 1] + 4)
            if i < nx - 1 and j > 0: v = min(v, Dm[i + 1, j - 1] + 4)
            Dm[i, j] = v
CL = Dm / 3.0 * G - G / 2                                                                    # clearance in metres from the cell centre
idx = lambda x, y: (int((x - X0) / G), int((y - Y0) / G))
S0 = idx(107.6, 133.0); GOAL = idx(4.6, 74.0)
assert FREE[S0] and FREE[GOAL], (FREE[S0], FREE[GOAL])
best = {S0: CL[S0]}; par = {S0: None}; h = [(-CL[S0], 0.0, S0)]; plen = {S0: 0.0}
while h:
    nb, L, c = heapq.heappop(h); nb = -nb
    if c == GOAL: break
    if nb < best.get(c, -1) - 1e-9: continue
    for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
        n = (c[0] + di, c[1] + dj)
        if 0 <= n[0] < nx and 0 <= n[1] < ny and FREE[n]:
            b_ = min(nb, CL[n]); nl = L + G * math.hypot(di, dj)
            if b_ > best.get(n, -1) + 1e-9 or (abs(b_ - best.get(n, -1)) < 1e-9 and nl < plen.get(n, 1e18)):
                best[n] = b_; plen[n] = nl; par[n] = c; heapq.heappush(h, (-b_, nl, n))
path = []; c = GOAL
while c is not None: path.append(c); c = par[c]
path = path[::-1]; P = [(float(xs[i]), float(ys[j])) for i, j in path]; C = [float(CL[c]) for c in path]
NEED = 1.70; dpath = np.r_[0, np.cumsum([math.dist(P[k], P[k + 1]) for k in range(len(P) - 1)])]; first = next((k for k, v in enumerate(C) if v < NEED and dpath[k] > 3.0), None); Ltot = float(dpath[-1])   # from 3 m outside the door; Ltot = float(sum(math.dist(P[k], P[k + 1]) for k in range(len(P) - 1)))
def blockers(c, rad=10):
    i, j = c; sub = WHO[max(i - rad, 0):i + rad + 1, max(j - rad, 0):j + rad + 1]; return sorted({str(w) for w in sub.ravel() if w})
# longest straight run (direction within 10 deg) along the widest path
runs, cur = [], [0]
for k in range(1, len(P) - 1):
    a = math.atan2(P[k][1] - P[cur[0]][1], P[k][0] - P[cur[0]][0]) if k > cur[0] else None; b = math.atan2(P[k + 1][1] - P[k][1], P[k + 1][0] - P[k][0])
    if a is not None and abs((math.degrees(b - a) + 180) % 360 - 180) > 10 and math.dist(P[cur[0]], P[k]) > 2: runs.append((cur[0], k)); cur = [k]
runs.append((cur[0], len(P) - 1)); longest = max(runs, key=lambda r: math.dist(P[r[0]], P[r[1]]))
RES = {'corridor': {'outerWidthM': 3.4, 'heightM': 3.6, 'neededClearanceM': NEED, 'band': g['BAND']}, 'start': P[0], 'goal': P[-1], 'widestPathLengthM': round(Ltot, 1), 'minClearanceAlongM': round(float(np.min(np.where(dpath > 3.0, C, 1e9))), 2),
       'firstConflict': None if first is None else {'atSiteM': [round(P[first][0], 2), round(P[first][1], 2)], 'clearanceM': round(C[first], 2), 'distanceFromDoorM': round(sum(math.dist(P[k], P[k + 1]) for k in range(first)), 1), 'nearby': blockers(path[first])},
       'bottleneck': (lambda k: {'atSiteM': [round(P[k][0], 2), round(P[k][1], 2)], 'clearanceM': round(C[k], 2), 'distanceFromDoorM': round(float(dpath[k]), 1), 'nearby': blockers(path[k])})(int(np.argmin(np.where(dpath > 3.0, C, 1e9)))),
       'longestStraightM': round(math.dist(P[longest[0]], P[longest[1]]), 1), 'longestStraightFromTo': [[round(v, 1) for v in P[longest[0]]], [round(v, 1) for v in P[longest[1]]]],
       'footprintAreaM2': round(Ltot * 3.4, 0), 'note': 'footprint only; the corridor is not laid out (MAIN650 backup)'}
simp = [P[0]] + [p for k, p in enumerate(P[1:-1], 1) if k % 8 == 0] + [P[-1]]; RES['pathSiteM'] = [[round(a, 2), round(b, 2)] for a, b in simp]
json.dump(RES, open(os.path.join(OUT, 'corridor-backup.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
np.savez_compressed(os.path.join(OUT, 'corridor.npz'), CL=CL, FREE=FREE, OBST=OBST, SUPP=SUPP, PAD=PAD, xs=xs, ys=ys, path=np.array(P), C=np.array(C))
print(json.dumps({k: v for k, v in RES.items() if k != 'pathSiteM'}, ensure_ascii=False))
