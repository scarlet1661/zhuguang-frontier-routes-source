# ART-WORLD-14 candidate-foundation-p0 (Claude, MAIN574): coplanar-overlap check between SM_W14_MotherRock and every installed row of the MAIN570 site
# (m1 scene b_tris, site UE cm, the same placed triangles the protection checks use) plus the runtime pad box. A pair of triangles counts when their planes agree
# (|n1 . n2| > 0.99996, i.e. < 0.5 deg, and plane offsets within 0.5 cm along the rock normal) and the overlap of their projections onto that plane exceeds 1 mm^2
# (Sutherland-Hodgman clip). Any count > 0 blocks the package. Usage: python f4_coplanar.py <f4 build dir> <m1 dir> <out json>
import sys, os, json
import numpy as np
LD, M1, OUTJ = sys.argv[1:4]
R = np.load(os.path.join(LD, 'candidate-render.npz'))['tris'].astype(float); Z = np.load(os.path.join(M1, 'scene', 'scene.npz'), allow_pickle=True)
OT, OI = Z['b_tris'].astype(float), Z['b_inst']
def nrm(T): n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); a = np.linalg.norm(n, axis=1); return n / np.maximum(a, 1e-12)[:, None], a / 2
nr, ar = nrm(R); no, ao = nrm(OT)
def clip(P, Q):                                                       # convex polygon P clipped by convex CCW polygon Q (2D)
    out = P
    for i in range(len(Q)):
        a, b = Q[i], Q[(i + 1) % len(Q)]; inp, out = out, []
        if not inp: break
        side = lambda p: (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
        for j in range(len(inp)):
            p, q = inp[j], inp[(j + 1) % len(inp)]; sp, sq = side(p), side(q)
            if sp >= 0: out.append(p)
            if (sp >= 0) != (sq >= 0): t = sp / (sp - sq); out.append(p + t * (q - p))
    return out
def area(P): return 0.5 * abs(sum(P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1] for i in range(len(P)))) if len(P) >= 3 else 0.0
def ccw(P): return P if area2(P) > 0 else P[::-1]
def area2(P): return sum(P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1] for i in range(len(P)))
lo_o, hi_o = OT.min(1), OT.max(1); hits = []; pairs = 0
for i in range(len(R)):
    if ar[i] < 1e-6: continue
    lo, hi = R[i].min(0) - 0.5, R[i].max(0) + 0.5
    cand = np.where(np.all(lo_o <= hi, 1) & np.all(hi_o >= lo, 1) & (np.abs(no @ nr[i]) > 0.99996) & (np.abs((OT[:, 0] - R[i, 0]) @ nr[i]) < 0.5))[0]
    if not len(cand): continue
    n = nr[i]; u = np.cross(n, [1.0, 0, 0] if abs(n[0]) < 0.9 else [0, 1.0, 0]); u /= np.linalg.norm(u); v = np.cross(n, u)
    P = ccw([np.array([p @ u, p @ v]) for p in R[i]])
    for j in cand:
        pairs += 1; Q = ccw([np.array([p @ u, p @ v]) for p in OT[j]]); a = area(clip(P, Q))
        if a > 0.01: hits.append({'rockTri': int(i), 'row': str(OI[j]), 'overlapCm2': round(a, 3)})
res = {'rule': '|n1.n2| > 0.99996, offset < 0.5 cm, projected overlap > 1 mm^2 (0.01 cm^2)', 'candidatePairsTested': pairs, 'overlapsOver1mm2': len(hits), 'hits': hits[:50],
       'rows': sorted(set(str(x) for x in OI.tolist()))}
json.dump(res, open(OUTJ, 'w', encoding='utf-8', newline='\n'), indent=1); print('F4_COPLANAR pairs', pairs, 'overlaps', len(hits), hits[:5])
