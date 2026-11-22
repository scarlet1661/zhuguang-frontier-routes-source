# K-01 service bay, right wall board: spring clip seat for the visible right wrench (handle part_01679 at Y -123), replacing the yellow block
# part_00264 (Kestrel/CabinDetail/ServiceMesh_0291, mat_0012, 8.5 x 6 x 2.5 cm floating 0.4 cm in front of the handle). Private SM_K01_WrenchClip_R.
# Frame: the part-local frame of part_00264 (origin UE (-947.5, -123.0, 113.0)); its batch mesh is world-aligned (raw x (100, -100, 100) + origin =
# manifest bounds), so local = world - origin. Board front face X -955.5 (part_00262); handle X -952.8..-949.2, Y -124.8..-121.2, Z 90..140.
#   foot     : yellow plate on the board (0.03 off its face), 10.6 x 9 cm, two ears with screw heads (mat_0026)
#   arms     : two 0.75 spring leaves from the foot round the handle sides (0.1 gap to the handle), Z 110..116 = the old block height
#   lips     : turned in over the two front corners of the handle (0.05 in front of it); their inner 0.3 cm, the edges that touch the tool, are
#              bare metal (mat_0026 = the wrench / burnished steel); the opening between them (2.4 cm) shows the continuous handle face
#   flares   : the arm tips turn outward in front = the lead-out the handle is pulled through (+X, towards the player)
# Union of axis boxes on one cell grid, one quad per grid rectangle (no T-junctions), closed. UV0 / UV1 by the source batch rule (raw metres).
# Usage: python clip_geom.py <out dir>
import sys, os, json
import numpy as np
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
SLOTS = ['mat_0012', 'mat_0026']; Y_, M_ = 0, 1
ORIGIN = np.array([-947.5000381469727, -123.00000190734863, 112.99999952316284])
def W(x0, x1, y0, y1, z0, z1, m):                                         # world box -> local box
    o = ORIGIN; return ((x0 - o[0], x1 - o[0]), (y0 - o[1], y1 - o[1]), (z0 - o[2], z1 - o[2]), m)
B = []
B.append(W(-955.47, -954.2, -128.3, -117.7, 108.5, 117.5, Y_))           # foot plate (ears beyond the arms)
for y0, y1 in ((-127.6, -126.4), (-119.6, -118.4)): B.append(W(-954.2, -953.7, y0, y1, 112.4, 113.6, M_))   # screw heads
B.append(W(-954.2, -948.9, -125.65, -124.9, 110.0, 116.0, Y_)); B.append(W(-954.2, -948.9, -121.1, -120.35, 110.0, 116.0, Y_))   # arms
B.append(W(-949.15, -948.55, -124.9, -124.3, 110.0, 116.0, Y_)); B.append(W(-949.15, -948.55, -124.3, -124.0, 110.0, 116.0, M_))  # -Y lip + worn edge
B.append(W(-949.15, -948.55, -121.7, -121.1, 110.0, 116.0, Y_)); B.append(W(-949.15, -948.55, -122.0, -121.7, 110.0, 116.0, M_))  # +Y lip + worn edge
B.append(W(-948.9, -948.4, -126.1, -125.3, 110.0, 116.0, Y_)); B.append(W(-948.9, -948.4, -120.7, -119.9, 110.0, 116.0, Y_))   # flares (overlap the arm tip by 0.35 -> face contact, manifold)
def build(boxes):
    xs = sorted({v for b in boxes for v in b[0]}); ys = sorted({v for b in boxes for v in b[1]}); zs = sorted({v for b in boxes for v in b[2]})
    G = [np.array(xs), np.array(ys), np.array(zs)]; N = [len(g) - 1 for g in G]; mid = [(g[1:] + g[:-1]) / 2 for g in G]
    L = -np.ones(N, int)
    for (x0, x1), (y0, y1), (z0, z1), m in boxes: L[np.ix_((mid[0] > x0) & (mid[0] < x1), (mid[1] > y0) & (mid[1] < y1), (mid[2] > z0) & (mid[2] < z1))] = m
    V, F, MAT, NRM = [], [], [], []; key = {}
    for ax in range(3):
        u, v = [a for a in range(3) if a != ax]
        for s in range(N[ax] + 1):
            for sign in (1, -1):
                ins = s - 1 if sign > 0 else s; oth = s if sign > 0 else s - 1
                if ins < 0 or ins >= N[ax]: continue
                A = np.take(L, ins, axis=ax); Bb = np.take(L, oth, axis=ax) if 0 <= oth < N[ax] else -np.ones_like(A)
                for a0, b0 in np.argwhere((A >= 0) & (Bb < 0)):
                    Q = []
                    for ua, vb in ((a0, b0), (a0 + 1, b0), (a0 + 1, b0 + 1), (a0, b0 + 1)):
                        q = [0.0] * 3; q[ax] = G[ax][s]; q[u] = G[u][ua]; q[v] = G[v][vb]; Q.append(np.array(q))
                    if np.cross(Q[1] - Q[0], Q[2] - Q[0])[ax] * sign < 0: Q = Q[::-1]
                    idx = []
                    for p in Q:
                        k = tuple(np.round(p, 6))
                        if k not in key: key[k] = len(V); V.append(p)
                        idx.append(key[k])
                    n = np.zeros(3); n[ax] = sign
                    for t in ((0, 1, 2), (0, 2, 3)): F.append([idx[i] for i in t]); MAT.append(int(A[a0, b0])); NRM.append(n)
    return np.array(V), np.array(F), np.array(MAT), np.array(NRM)
V, F, MAT, NRM = build(B)
r = np.array([[p[0], -p[1], p[2]] for p in V]) / 100.0
UV0 = np.stack([np.c_[-r[t, 0] - r[t, 1], r[t, 0] - r[t, 2] + 1] for t in F]); UV1 = []
for i, t in enumerate(F):
    rn = NRM[i] * [1, -1, 1]; ax = int(np.argmax(np.abs(rn))); rt = r[t]
    UV1.append({0: np.c_[-rt[:, 1], rt[:, 2]], 1: np.c_[rt[:, 0], rt[:, 2]], 2: np.c_[-rt[:, 1], rt[:, 0]]}[ax])
UV1 = np.stack(UV1)
np.savez(os.path.join(OUT, 'SM_K01_WrenchClip_R.npz'), V=V, F=F, MAT=MAT, UV0=UV0, UV1=UV1, SLOTS=np.array(SLOTS))
np.savez(os.path.join(OUT, 'scene-candidate.npz'), V=V + ORIGIN, F=F, MAT=MAT, NAMES=np.array(SLOTS), HIDE=np.array(['part_00264']))
W_ = V + ORIGIN
rep = {'triangles': int(len(F)), 'vertices': int(len(V)), 'boundsLocal': [V.min(0).round(4).tolist(), V.max(0).round(4).tolist()], 'boundsWorld': [W_.min(0).round(3).tolist(), W_.max(0).round(3).tolist()],
       'origin': ORIGIN.tolist(), 'replaces': 'part_00264 (Kestrel/CabinDetail/ServiceMesh_0291, batch_002, mat_0012, 224 tris)', 'slots': SLOTS,
       'openingY': [-124.0, -122.0], 'handleY': [-124.8, -121.2], 'gaps': {'foot-board': 0.03, 'arm-handle side': 0.1, 'lip-handle front': 0.05, 'foot-handle back': 1.4}}
json.dump(rep, open(os.path.join(OUT, 'geom-report.json'), 'w'), indent=1); print('CLIP_GEOM', rep['triangles'], rep['boundsWorld'])
