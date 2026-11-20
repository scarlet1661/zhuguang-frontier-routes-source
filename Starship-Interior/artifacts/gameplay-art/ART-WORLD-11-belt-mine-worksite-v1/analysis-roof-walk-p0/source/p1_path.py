# MAIN698 (Claude): walking path on the 2 cm grid from the ladder top (between the goosenecks, just inside the 011 eave) to the bridge deck,
# with along / cross slope, steps, left / right clear width, head clearance and the turn. Usage: python p1_path.py <walk.npz> <ladder trial.json> <out.json>
import sys, json, math, heapq
import numpy as np
W = np.load(sys.argv[1]); T = json.load(open(sys.argv[2])); OUT = sys.argv[3]
x, y, Z, K, HD, HK = W['x'], W['y'], W['surf'], W['kind'], W['head'], W['hkind']; NY, NX = Z.shape; h = 0.02
HEADMIN = 1.90; STEPMAX = 0.20
free = np.isfinite(Z) & (HD >= HEADMIN)
ix = lambda X: int(round((X - x[0]) / h)); iy = lambda Y: int(round((Y - y[0]) / h))
fp = np.array(T['wallFacePointXY']); ax = (np.array(T['stileCentresXY'][0]) + np.array(T['stileCentresXY'][1])) / 2; inward = (fp - ax) / np.linalg.norm(fp - ax)
start = fp + inward * 0.12; goal = np.array([77.6, -87.0])
s0, g0 = (iy(start[1]), ix(start[0])), (iy(goal[1]), ix(goal[0]))
assert free[s0] and free[g0], (free[s0], free[g0], Z[s0], HD[s0])
D = np.full(Z.shape, np.inf); PR = -np.ones(Z.shape + (2,), int); D[s0] = 0; pq = [(0.0, s0)]
NB = [(dj, di) for dj in (-1, 0, 1) for di in (-1, 0, 1) if dj or di]
while pq:
    d, (j, i) = heapq.heappop(pq)
    if d > D[j, i]: continue
    if (j, i) == g0: break
    for dj, di in NB:
        jj, ii = j + dj, i + di
        if not (0 <= jj < NY and 0 <= ii < NX) or not free[jj, ii]: continue
        dz = Z[jj, ii] - Z[j, i]
        if abs(dz) > STEPMAX: continue
        c = math.sqrt((dj * h) ** 2 + (di * h) ** 2 + dz * dz) + (0.5 if abs(dz) > 0.05 else 0.0)
        if d + c < D[jj, ii]: D[jj, ii] = d + c; PR[jj, ii] = (j, i); heapq.heappush(pq, (d + c, (jj, ii)))
assert np.isfinite(D[g0]), 'no walkable path'
P = [g0]
while P[-1] != s0: P.append(tuple(PR[P[-1]]))
P = P[::-1]; XY = np.array([[x[i], y[j]] for j, i in P]); ZZ = np.array([Z[j, i] for j, i in P]); KK = np.array([K[j, i] for j, i in P]); HH = np.array([HD[j, i] for j, i in P])
seg = np.hypot(*np.diff(XY, axis=0).T); s = np.concatenate([[0], np.cumsum(seg)])
steps = [{'atS': round(float(s[k + 1]), 2), 'xy': XY[k + 1].round(2).tolist(), 'dz': round(float(ZZ[k + 1] - ZZ[k]), 3)} for k in range(len(ZZ) - 1) if abs(ZZ[k + 1] - ZZ[k]) > 0.05]
# resample every 0.10 m along the path; along-slope over 0.30 m; cross slope from the surface gradient (roof cells only)
ss = np.arange(0, s[-1] + 1e-9, 0.10); RX = np.interp(ss, s, XY[:, 0]); RY = np.interp(ss, s, XY[:, 1]); RZ = np.interp(ss, s, ZZ)
gy, gx = np.gradient(np.where(np.isfinite(Z), Z, np.nan), h)
dirv = np.gradient(np.c_[RX, RY], axis=0); dirv /= np.linalg.norm(dirv, axis=1)[:, None] + 1e-12
for k in range(2, len(dirv) - 2): pass
sm = np.array([np.mean(dirv[max(0, k - 3):k + 4], axis=0) for k in range(len(dirv))]); sm /= np.linalg.norm(sm, axis=1)[:, None]
along, cross, lw, rw, hdr, WHY = [], [], [], [], [], []
for k in range(len(ss)):
    j, i = iy(RY[k]), ix(RX[k]); g = np.array([gx[j, i], gy[j, i]]); n = np.array([-sm[k, 1], sm[k, 0]])
    along.append(math.degrees(math.atan(abs(np.dot(g, sm[k]))))); cross.append(math.degrees(math.atan(abs(np.dot(g, n)))) if K[j, i] == 1 else 0.0)
    for side, out in ((1, lw), (-1, rw)):
        dd = 0.0; zp = RZ[k]; why = 'cap 3 m'
        while dd < 3.0:
            q = np.array([RX[k], RY[k]]) + side * n * (dd + h); jj, ii = iy(q[1]), ix(q[0])
            if not (0 <= jj < NY and 0 <= ii < NX): why = 'grid'; break
            if not np.isfinite(Z[jj, ii]): why = 'roof edge'; break
            if HD[jj, ii] < HEADMIN: why = {1: 'bridge part', 2: 'ladder', 3: 'roof overhang', 4: 'other'}.get(int(HK[jj, ii]), 'obstacle'); break
            if abs(Z[jj, ii] - zp) > 0.10: why = 'surface step'; break
            zp = Z[jj, ii]; dd += h
        out.append(round(dd, 2)); WHY.append(why)
    hdr.append(float(HD[j, i]))
along = np.array(along); cross = np.array(cross); width = np.array(lw) + np.array(rw)
ang = np.degrees(np.arctan2(sm[:, 1], sm[:, 0])); dang = np.abs((np.diff(ang) + 180) % 360 - 180)
win = np.array([dang[max(0, k - 5):k + 5].sum() for k in range(len(dang))]); kt = int(np.argmax(win))
onRoof = np.array([K[iy(b), ix(a)] == 1 for a, b in zip(RX, RY)])
first_bridge = int(np.argmax(~onRoof)) if (~onRoof).any() else len(ss) - 1
res = {'start': {'xy': start.round(3).tolist(), 'z': round(float(Z[s0]), 3), 'note': 'roof just inside the 011 eave between the two goosenecks (ladder axis)'},
       'goal': {'xy': goal.tolist(), 'z': round(float(Z[g0]), 3), 'note': 'bridge637 deck between the rails'},
       'pathLengthM': round(float(s[-1]), 2), 'roofPartM': round(float(ss[first_bridge]), 2), 'rampAndDeckPartM': round(float(ss[-1] - ss[first_bridge]), 2),
       'enterBridgeAt': {'xy': [round(float(RX[first_bridge]), 2), round(float(RY[first_bridge]), 2)], 'z': round(float(RZ[first_bridge]), 3)},
       'riseM': {'startToBridgeEntry': round(float(RZ[first_bridge] - RZ[0]), 3), 'startToDeck': round(float(RZ[-1] - RZ[0]), 3)},
       'alongSlopeDeg': {'roofMax': round(float(along[onRoof].max()), 1), 'roofMean': round(float(along[onRoof].mean()), 1), 'bridgeMax': round(float(along[~onRoof].max()), 1) if (~onRoof).any() else None},
       'crossSlopeDegRoofMax': round(float(cross[onRoof].max()), 1),
       'stepsOver5cm': steps, 'clearWidthM': {'roofMin': round(float(width[onRoof].min()), 2), 'roofMinAtXY': [round(float(RX[onRoof][np.argmin(width[onRoof])]), 2), round(float(RY[onRoof][np.argmin(width[onRoof])]), 2)],
                                             'bridgeMin': round(float(width[~onRoof].min()), 2) if (~onRoof).any() else None, 'note': 'walkable surface with >= 1.90 m head room, measured square to the path until a roof edge, a surface step > 10 cm or an obstacle, capped at 3 m a side; roofMin is the ladder exit between the goosenecks (0.43 m clear between the bars)'},
       'headRoomMinM': round(float(np.min(hdr)), 2) if np.isfinite(np.min(hdr)) else 'open',
       'turn': {'atS': round(float(ss[kt]), 2), 'xy': [round(float(RX[kt]), 2), round(float(RY[kt]), 2)], 'z': round(float(RZ[kt]), 3), 'turnDegOver1m': round(float(win[kt]), 1),
                'clearWidthThere': round(float(width[kt]), 2)},
       'profileColumns': ['s', 'x', 'y', 'z', 'onRoof', 'leftClearM', 'leftLimit', 'rightClearM', 'rightLimit', 'eaveDistM'],
       'profile': [[round(float(a), 2), round(float(b), 3), round(float(c), 3), round(float(d), 3), int(e), f, w1, g, w2, round(float(9.659 - max(np.dot([b - 70, c + 90], [math.cos(math.radians(15 + 30 * q)), math.sin(math.radians(15 + 30 * q))]) for q in range(12))), 2)]
                   for a, b, c, d, e, f, g, w1, w2 in zip(ss, RX, RY, RZ, onRoof, lw, rw, WHY[0::2], WHY[1::2])],
       'alongSlopeDegFromProfile': {'roofMax': round(float(max(math.degrees(math.atan2(RZ[min(k + 2, len(ss) - 1)] - RZ[max(k - 1, 0)], ss[min(k + 2, len(ss) - 1)] - ss[max(k - 1, 0)])) for k in range(len(ss)) if onRoof[k])), 1)},
       'limits': {'headMinM': HEADMIN, 'stepMaxM': STEPMAX, 'grid': '2 cm', 'cost': '3D length + 0.5 per step > 5 cm'}}
json.dump(res, open(OUT, 'w'), indent=1); print('PATH_OK', json.dumps({k: v for k, v in res.items() if k != 'profile'}))
