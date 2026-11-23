# ART-WORLD-06 candidate-sample-cassette-p1 (Claude): exact triangle-overlap check (Blender BVHTree) of the p1 clevis section against every other
# part, from the arrays written into the FBX. Expected contacts only: clevis base 0.1 cm into the bearing plate, plate on the block (0.1), block
# 0.1 cm into the short cassette floor. For each pair the z range of the overlapping triangles is reported.
# Usage: run_bl.ps1 -Script r5_contacts_bl.py -ScriptArgs "<rack_render.npz>|<out json>"
import sys, json
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index("--") + 1:]; RN, OJ = argv[:2]
z = np.load(RN); T, P = z['T'], z['part']; parts = sorted(set(P.tolist()))
def tree(m):
    Q = T[m]; return BVHTree.FromPolygons([Vector(p) for p in Q.reshape(-1, 3)], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(Q))]), Q
REP = {}
for a in ('clevis', 'riserPlate', 'riserBlock'):
    ta, Qa = tree(P == a); REP[a] = {}
    for b in parts:
        if b == a: continue
        tb, Qb = tree(P == b); hits = ta.overlap(tb)
        if hits:
            za = np.concatenate([Qa[i][:, 2] for i, _ in hits]); zb = np.concatenate([Qb[j][:, 2] for _, j in hits])
            REP[a][b] = dict(pairs=len(hits), zRangeA=[round(float(za.min()), 3), round(float(za.max()), 3)], zRangeB=[round(float(zb.min()), 3), round(float(zb.max()), 3)])
json.dump(REP, open(OJ, 'w'), indent=1); print('R5_OK', json.dumps(REP), flush=True)
