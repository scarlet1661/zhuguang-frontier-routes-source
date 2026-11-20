# MAIN701 (Claude) backup, read-only: minimum distance from the new lower chord / diagonals to the container tops and to existing crossbeams
# (yard StructureDark parts other than the mast and turret, plus the other installed rows near the yard), sampled every 0.2 m on member surfaces.
# Usage: blender -b -P d1_clear_bl.py -- <work dir> <truss.npz> <out json>
import sys, os, json
import numpy as np
A = sys.argv[sys.argv.index('--') + 1:]; WK, TN, OUT = A[:3]
sys.dont_write_bytecode = True; sys.path.insert(0, WK); import c0_common as C
from mathutils import Vector
from mathutils.bvhtree import BVHTree
Y = C.Yard(); M = np.load(TN); TRI, GRP = M['TRI'], M['GRP']
mk = lambda T_: BVHTree.FromPolygons([tuple(p) for p in T_.reshape(-1, 3)], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(T_))], epsilon=0.0)
excl = set(range(48, 60)) | set(range(444, 468)) | {74, 75} | set(int(i) for i in C.BOOM) | set(range(480, 504))
cont = [i for i in range(len(Y.P)) if Y.MAT[i] in (2, 3) and i not in excl]
beams = [i for i in range(len(Y.P)) if Y.MAT[i] == 0 and i not in excl]
S = np.load(os.path.join(C.EV, 'Mouth620', 'bench', 'site.npz')); rows = {k: S[k].astype(float) for k in S.keys() if k not in ('reuse02', 'foundation574/rock00')}
def samples(T_):
    out = []
    for t in T_:
        a, b, c = t; n = max(1, int(max(np.linalg.norm(b - a), np.linalg.norm(c - a)) / 0.2))
        for i in range(n + 1):
            for j in range(n + 1 - i): out.append(a + (b - a) * i / n + (c - a) * j / n)
    return np.array(out)
SP = samples(TRI); SL = samples(TRI[GRP == 'lower']); res = {}
for tag, PTS in (('', SP), ('lowerChord_', SL)):
    for name, T_ in (('containerTops', Y.P[cont]), ('yardCrossbeams', Y.P[beams])):
        b = mk(T_); best = (1e9, None, None)
        for p in PTS:
            h = b.find_nearest(Vector(p), 1e6)
            if h[0] is not None and h[3] < best[0]: best = (h[3], p.round(2).tolist(), np.array(h[0]).round(2).tolist())
        res[tag + name] = {'minM': round(best[0], 3), 'trussPointSiteM': best[1], 'partPointSiteM': best[2], 'faces': len(T_)}
best = (1e9, None, None, None)
for k, T_ in rows.items():
    b = mk(T_)
    for p in SP[::3]:
        h = b.find_nearest(Vector(p), 1e6)
        if h[0] is not None and h[3] < best[0]: best = (h[3], k, p.round(2).tolist(), np.array(h[0]).round(2).tolist())
res['otherInstalledRows'] = {'minM': round(best[0], 3), 'row': best[1], 'trussPointSiteM': best[2], 'partPointSiteM': best[3]}
res['samplePoints'] = int(len(SP))
json.dump(res, open(OUT, 'w'), indent=1); print('CLEAR_OK', json.dumps(res))
