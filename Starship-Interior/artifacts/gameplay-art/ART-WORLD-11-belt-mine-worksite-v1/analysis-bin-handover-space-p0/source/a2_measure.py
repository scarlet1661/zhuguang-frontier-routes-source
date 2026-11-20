# MAIN707 (Claude): measurements on the a1 plan. (1) MAIN706 bin / skids / chute facts from its frozen mesh; (2) first obstacle straight south of
# the bin across its width; (3) largest clear rectangle south of the bin front; (4) widest path (bottleneck) from the bin front to the berth-pad
# edge (the rover's working ground) and its narrowest place; (5) parts in / above the band near the route; (6) rover facts and gaps.
# Usage: python a2_measure.py <site.npz> <MAIN706 mesh-site.npz> <MAIN706 params.json> <plan.npz> <out json>
import sys, json, math, heapq
import numpy as np
NPZ, MZ, PJ, PN, OUT = sys.argv[1:6]
S = np.load(NPZ); M = np.load(MZ); NEW, GRP = M['NEW'].astype(float), M['GRP'].astype(str); P = json.load(open(PJ)); Q = np.load(PN, allow_pickle=True)
O, D, X0, Y1, RES = Q['O'], Q['D'], float(Q['X0']), float(Q['Y1']), float(Q['RES']); H, W = O.shape
cell = lambda x, y: (int((Y1 - y) / RES), int((x - X0) / RES)); site = lambda i, j: (X0 + (j + 0.5) * RES, Y1 - (i + 0.5) * RES)
names = [str(n) for n in Q['names']]; OCC = {n: Q['occ_' + n.replace('/', '_')] for n in names}
def who(i, j): return [n for n in names if OCC[n][i, j]]
rep = {}
# (1) bin facts
grp = lambda *g: NEW[np.isin(GRP, g)].reshape(-1, 3)
binp = grp('binWall', 'binFloor', 'binRim', 'skids'); chute = grp('chuteFloor', 'chuteWall', 'chuteTailLip', 'lipPlate', 'legs'); stream = grp('oreStream'); heap = NEW[GRP == 'heap']
bb = [binp.min(0).round(3).tolist(), binp.max(0).round(3).tolist()]
B = P['bin']; sk = [[B['x'][0] + 0.1, B['y'][0] + 0.25, P['deckTop'] - P['embedM']], [B['x'][1] - 0.1, B['y'][0] + 0.55, P['deckTop'] + B['skidH']]]
sk2 = [[B['x'][0] + 0.1, B['y'][1] - 0.55, sk[0][2]], [B['x'][1] - 0.1, B['y'][1] - 0.25, sk[1][2]]]
over = chute[(chute[:, 1] <= bb[1][1] + 0.5)]; tailMinZ = float(over[:, 2].min()) if len(over) else None
legs = grp('legs'); legsBox = [legs.min(0).round(3).tolist(), legs.max(0).round(3).tolist()]
# heap volume above the bin floor top (height field triangles with upward normals)
cr = np.cross(heap[:, 1] - heap[:, 0], heap[:, 2] - heap[:, 0]); up = cr[:, 2] > 1e-9; ztop = B['floorT'] + P['deckTop'] + B['skidH']
vol = float(sum(0.5 * c[2] * (t[:, 2].mean() - ztop) for t, c in zip(heap[up], cr[up])))
rep['bin'] = {'footprintSiteM': bb, 'sizeM': [round(bb[1][0] - bb[0][0], 3), round(bb[1][1] - bb[0][1], 3), round(bb[1][2] - P['deckTop'], 3)], 'rimTopZ': bb[1][2],
              'skids': {'southSkid': sk, 'northSkid': sk2, 'heightAboveDeckM': B['skidH'], 'clearGapUnderFloorM': {'y': [round(sk[1][1], 3), round(sk2[0][1], 3)], 'height': B['skidH'], 'openTowards': '+x / -x (skids run along x); the south side is closed by the south skid'}},
              'chuteTailLowestOverBinZ': round(tailMinZ, 3), 'verticalGapTailToRimM': round(tailMinZ - bb[1][2], 3), 'chuteLegsBox': legsBox,
              'streamLumpsInsideBinVolume': int(len(stream) // 3 // 8), 'heapVolumeM3': round(vol, 2),
              'heapMassT_assumed': {'density_t_per_m3': [1.6, 2.0], 'massT': [round(vol * 1.6, 1), round(vol * 2.0, 1)], 'note': 'density is an assumption; no ore density in the project data read here'},
              'liftPoints': 'none: no lugs, eyes, fork pockets or corner castings were modelled (MAIN706 display mesh)',
              'sameMeshAsChute': True}
# (2) first obstacle straight south of the bin, across its width (band occupancy)
fs = []
for x in np.arange(bb[0][0] + 0.05, bb[1][0], 0.1):
    i0, j = cell(x, bb[0][1] - 0.05)
    for i in range(i0, H):
        if O[i, j] and not (OCC.get('chute706') is not None and OCC['chute706'][i, j]):
            fs.append((site(i, j)[1], round(float(x), 2), who(i, j))); break
fs.sort(key=lambda t: -t[0]); rep['firstObstacleSouth'] = {'nearest': {'y': round(fs[0][0], 2), 'x': fs[0][1], 'parts': fs[0][2], 'distanceFromBinFrontM': round(bb[0][1] - fs[0][0], 2)} if fs else None,
                                                           'acrossWidth': sorted({(round(t[0], 1), tuple(t[2])) for t in fs})}
# (3) largest clear rectangle with the bin front as its north edge part: grow south / west / east while free (band, excluding the chute706 mesh)
F = ~O | OCC['chute706']
i0 = cell(0, bb[0][1] - 0.05)[0]; jw, je = cell(bb[0][0], 0)[1], cell(bb[1][0], 0)[1]
def free_rect(ia, ib, ja, jb): return F[ia:ib + 1, ja:jb + 1].all()
ib = i0
while ib + 1 < H and free_rect(i0, ib + 1, jw, je): ib += 1
ja, jb = jw, je
while ja - 1 >= 0 and free_rect(i0, ib, ja - 1, jb): ja -= 1
while jb + 1 < W and free_rect(i0, ib, ja, jb + 1): jb += 1
rep['clearFieldSouthOfBin'] = {'xM': [round(site(0, ja)[0] - RES / 2, 2), round(site(0, jb)[0] + RES / 2, 2)], 'yM': [round(site(ib, 0)[1] - RES / 2, 2), round(site(i0, 0)[1] + RES / 2, 2)],
                               'sizeM': [round((jb - ja + 1) * RES, 1), round((ib - i0 + 1) * RES, 1)], 'method': 'grow south across the bin width, then west / east, all cells free in the band'}
# (4) route from the bin front strip to the berth-pad edge (the rover's working ground). Drivable = deck 009 footprint (x -102..139, y 60..139)
# minus band obstacles (the MAIN706 bin / chute itself excluded from the clearance field). Widest path first (maximise the minimum clearance),
# then the shortest path that keeps that clearance.
def edt1(f):
    n = len(f); d = np.zeros(n); v = np.zeros(n, int); z = np.zeros(n + 1); k = 0; v[0] = 0; z[0] = -1e20; z[1] = 1e20
    for q in range(1, n):
        s = ((f[q] + q * q) - (f[v[k]] + v[k] * v[k])) / (2 * q - 2 * v[k])
        while s <= z[k]:
            k -= 1; s = ((f[q] + q * q) - (f[v[k]] + v[k] * v[k])) / (2 * q - 2 * v[k])
        k += 1; v[k] = q; z[k] = s; z[k + 1] = 1e20
    k = 0
    for q in range(n):
        while z[k + 1] < q: k += 1
        d[q] = (q - v[k]) ** 2 + f[v[k]]
    return d
ys_ = Y1 - (np.arange(H) + 0.5) * RES; xs_ = X0 + (np.arange(W) + 0.5) * RES
DECK = ((xs_[None, :] >= -102.0) & (xs_[None, :] <= 139.0)) & ((ys_[:, None] >= 60.0) & (ys_[:, None] <= 139.0))
padN = OCC['berth']
OB = ((O & ~OCC['chute706'] & ~padN) | ~DECK) & ~padN                                # obstacles for clearance (the bin is the start, the pad the goal)
Fd = ~OB & ~OCC['chute706'] & ~padN & DECK
G_ = np.where(OB, 0.0, 1e12); D1 = np.array([edt1(G_[:, j]) for j in range(W)]).T; Dx = np.sqrt(np.array([edt1(D1[i]) for i in range(H)])) * RES
padN = OCC['berth']; pi_, pj_ = np.nonzero(padN); top = pi_.min(); tgt = np.zeros_like(O); tgt[top - 1, pj_.min():pj_.max() + 1] = Fd[top - 1, pj_.min():pj_.max() + 1]
src = [(i0, j) for j in range(jw, je + 1) if Fd[i0, j]]
Dm = np.where(Fd, Dx, 0.0); best = np.full(O.shape, -1.0); hq = []
for s in src: best[s] = Dm[s]; heapq.heappush(hq, (-Dm[s], s))
bstar = None
while hq:
    v, (i, j) = heapq.heappop(hq); v = -v
    if v < best[i, j]: continue
    if tgt[i, j]: bstar = v; break
    for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
        a, b = i + di, j + dj
        if 0 <= a < H and 0 <= b < W and Fd[a, b]:
            nv = min(v, Dm[a, b])
            if nv > best[a, b]: best[a, b] = nv; heapq.heappush(hq, (-nv, (a, b)))
# shortest path (8-neighbour Dijkstra) inside D >= bstar, but the start strip is allowed (clearance there is measured from the bin outward)
ok = Fd & (Dm >= bstar - 1e-9); dist = np.full(O.shape, np.inf); prev = {}; hq = []
for s in src: dist[s] = 0.0; heapq.heappush(hq, (0.0, s))
end = None
while hq:
    c, (i, j) = heapq.heappop(hq)
    if c > dist[i, j]: continue
    if tgt[i, j]: end = (i, j); break
    for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
        a, b = i + di, j + dj
        if 0 <= a < H and 0 <= b < W and (ok[a, b] or (a, b) in src):
            nc = c + math.hypot(di, dj)
            if nc < dist[a, b]: dist[a, b] = nc; prev[(a, b)] = (i, j); heapq.heappush(hq, (nc, (a, b)))
path = [end]
while path[-1] in prev: path.append(prev[path[-1]])
path = path[::-1]; dv = np.array([Dm[p] for p in path]); k = int(np.argmin(dv)); pk = path[k]
# the two nearest obstacles around the bottleneck
def nearest_obstacles(i, j, r=8.0):
    R = int(r / RES); a0, a1, b0, b1 = max(0, i - R), min(H, i + R), max(0, j - R), min(W, j + R); out = []
    for n in names:
        if n == 'chute706': continue
        sub = OCC[n][a0:a1, b0:b1]
        if sub.any():
            yy, xx = np.nonzero(sub); dd = np.hypot(yy + a0 - i, xx + b0 - j) * RES; m = int(np.argmin(dd)); out.append((round(float(dd[m]), 2), n, [round(c, 2) for c in site(yy[m] + a0, xx[m] + b0)]))
    return sorted(out)[:3]
rep['routeToBerthPad'] = {'method': 'drivable = deck 009 footprint minus band obstacles; widest path (max of the min clearance), then shortest path keeping it', 'bottleneckHalfWidthM': round(float(dv[k]), 2), 'bottleneckClearWidthM_approx': round(float(2 * dv[k]), 2), 'at': [round(c, 2) for c in site(*pk)], 'nearestObstaclesThere': nearest_obstacles(*pk),
                          'lengthM': round(float(sum(np.hypot(*np.subtract(path[n + 1], path[n])) for n in range(len(path) - 1)) * RES), 1), 'endsAtPadEdge': [round(c, 2) for c in site(*end)],
                          'polyline': [[round(c, 2) for c in site(*p)] for p in path[::40]] + [[round(c, 2) for c in site(*end)]],
                          'padStepM': round(-1.65 - P['deckTop'], 2), 'padStep': 'berth pad top -1.65 over deck 009 top -2.05; the riser at y ~60 faces north; no ramp in the installed scene'}
# straight-south lane of the bin width (x of the bin footprint) down to the pad: lateral gaps to the nearest obstacle on each side, per metre of y
lane = []
for yv in np.arange(bb[0][1] - 0.05, 60.0, -0.1):
    i = cell(0, yv)[0]; row = OB[i]
    w_ = [j for j in range(jw - 1, -1, -1) if row[j]]; e_ = [j for j in range(je + 1, W) if row[j]]
    gw = (site(0, jw)[0] - RES / 2 - (site(0, w_[0])[0] + RES / 2)) if w_ else None; ge = ((site(0, e_[0])[0] - RES / 2) - (site(0, je)[0] + RES / 2)) if e_ else None
    lane.append((round(float(yv), 2), gw, ge, who(i, w_[0]) if w_ else [], who(i, e_[0]) if e_ else []))
mw = min((l for l in lane if l[1] is not None), key=lambda l: l[1]); me = min((l for l in lane if l[2] is not None), key=lambda l: l[2])
# narrowest cross-section of the clear field between the bin front and the pad: per row, the free run containing x = -56 (field centre line)
rows = []
for yv in np.arange(bb[0][1] - 0.05, 60.05, -0.1):
    i = cell(0, yv)[0]; jc = cell(-56.0, 0)[1]; row = OB[i]
    if row[jc]: continue
    a = jc
    while a - 1 >= 0 and not row[a - 1]: a -= 1
    b = jc
    while b + 1 < W and not row[b + 1]: b += 1
    rows.append((round(float(yv), 2), round((b - a + 1) * RES, 2), round(site(0, a)[0] - RES / 2, 2), round(site(0, b)[0] + RES / 2, 2), who(i, a - 1) if a > 0 else [], who(i, b + 1) if b + 1 < W else []))
mn = min(r[1] for r in rows); at = [r for r in rows if r[1] <= mn + 0.05]
rep['narrowestCrossSection'] = {'widthM': mn, 'yRange': [min(r[0] for r in at), max(r[0] for r in at)], 'xFrom': at[0][2], 'xTo': at[0][3], 'westPart': at[0][4], 'eastPart': at[0][5],
                                'method': 'rows every 0.1 m from the bin front to the pad edge; free run through x = -56 in the band (deck 009 only)'}
rep['straightSouthLane'] = {'laneX': [bb[0][0], bb[1][0]], 'westMinGapM': round(mw[1], 2), 'westAtY': mw[0], 'westPart': mw[3], 'eastMinGapM': round(me[2], 2), 'eastAtY': me[0], 'eastPart': me[4],
                            'eastGapRangeY': [min(l[0] for l in lane if l[2] is not None and l[2] <= me[2] + 0.05), max(l[0] for l in lane if l[2] is not None and l[2] <= me[2] + 0.05)],
                            'note': 'gaps from the bin footprint edges (x -47.53 / -44.47) to the nearest band obstacle on each side, scanning y from the bin front to the pad'}
# (5) things above the band near the route (headroom), from site.npz bounds
hr = []
for k_ in S.keys():
    if k_.startswith(('belt_', 'foundation574')): continue
    T = S[k_].astype(float).reshape(-1, 3); lo, hi = T.min(0), T.max(0)
    if lo[0] < -30 and hi[0] > -70 and lo[1] < 120 and hi[1] > 60 and lo[2] > 0.5 and lo[2] < 8: hr.append({'part': k_, 'bottomZ': round(float(lo[2]), 2), 'headroomAboveDeckM': round(float(lo[2] - P['deckTop']), 2), 'x': [round(float(lo[0]), 2), round(float(hi[0]), 2)], 'y': [round(float(lo[1]), 2), round(float(hi[1]), 2)]})
rep['overheadNearRoute'] = hr
# (6) rover
rep['rover'] = {'source': 'SourceData/runtime-cargo-bindings.json + WayfarerCargo.cpp facts recorded at MAIN651', 'chassisM': [1.245, 1.48], 'payloadEnvelopeM': [1.08, 1.18, 1.32], 'forkTinesLateralM': [-0.28, 0.28],
                'yaw': 'body never yaws (PoseRover sets position + tilt only), so there is no turning radius to check', 'halfDiagonalM': round(math.hypot(1.245, 1.48) / 2, 3),
                'fitsBin': False, 'whyNot': 'bin %.2f x %.2f x %.2f m is %.1f x the payload envelope in plan; no fork pockets on the south side; no lift points' % (rep['bin']['sizeM'][0], rep['bin']['sizeM'][1], rep['bin']['sizeM'][2], (rep['bin']['sizeM'][0] * rep['bin']['sizeM'][1]) / (1.08 * 1.18)),
                'gaps': ['rated load (kg) not in the data read', 'chassis height / wheel step capability (the berth pad riser is 0.40 m) not in the data read', 'loaded turning: not applicable in the runtime (no yaw); no real-vehicle turning data', 'whether a rover exists on deck 009 at all: cargo jobs only run it on the berth pad / ship ramp']}
json.dump(rep, open(OUT, 'w', encoding='utf-8'), indent=1, ensure_ascii=False); print('MEASURE_OK', json.dumps(rep, ensure_ascii=False)[:3500])
np.save(OUT.replace('.json', '_path.npy'), np.array([site(*p) for p in path]))
