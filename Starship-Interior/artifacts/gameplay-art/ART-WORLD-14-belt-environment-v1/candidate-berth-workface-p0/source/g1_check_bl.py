# MAIN624 checks that need a BVH (Blender, CPU): (1) no changed triangle crosses any other triangle of the candidate (pairs sharing a vertex are
# neighbours); (2) every changed triangle lies inside or on the base solid (7 sample points each, generalized winding number; ray parity
# miscounted at shared edges and was replaced), i.e.
# rock was only taken away. Site coordinates as numbers; parity does not depend on handedness.
# Usage: run_bl.ps1 -Script g1_check_bl.py -ScriptArgs "<base fbx>|<candidate fbx>|<build-report.json>|<out json>"
import bpy, sys, os, json
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; BASE, CAND, REPP, OUT = A[:4]
sys.path.insert(0, r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-WORLD-14-belt-environment-v1\source-material-rebuild-p0'); import k6_fbxio as K
ar = lambda nd: K.value(nd.props[0])
def load(p):
    d = K.read(p); g = [n for n in [n for n in d['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]; V = ar(g.one('Vertices')).reshape(-1, 3)[:, [1, 0, 2]] / 100.0; P = ar(g.one('PolygonVertexIndex')).copy(); P[2::3] = -P[2::3] - 1; return V, P.reshape(-1, 3)
VB, TB = load(BASE); VC, TC = load(CAND); rep = json.load(open(REPP, encoding='utf-8')); NF0 = rep['base']['triangles']; CH = sorted(set(rep['domain']['faces']) | set(range(NF0, len(TC))))
tree = lambda V, T: BVHTree.FromPolygons([tuple(map(float, v)) for v in V], [tuple(map(int, t)) for t in T], epsilon=0.0)
TBv = tree(VB, TB); TCall = tree(VC, TC); TCch = tree(VC, TC[CH])
cross = [[int(CH[i]), int(j)] for i, j in TCch.overlap(TCall) if CH[i] != j and not (set(map(int, TC[CH[i]])) & set(map(int, TC[j])))]
DIRS = [Vector(d).normalized() for d in ((0.3713, 0.5571, 0.7428), (-0.61, 0.23, 0.76), (0.12, -0.87, 0.47))]
def parity(T, p):
    v = 0
    for d in DIRS:
        o = Vector(p); n = 0
        while n < 200:
            h = T.ray_cast(o, d)
            if h[0] is None: break
            n += 1; o = h[0] + d * 1e-5
        v += n % 2
    return v >= 2
VBn, TBn = np.asarray(VB), np.asarray(TB)
def wn(p):
    a = VBn[TBn[:, 0]] - p; b = VBn[TBn[:, 1]] - p; c = VBn[TBn[:, 2]] - p; la, lb, lc = [np.linalg.norm(x, axis=1) for x in (a, b, c)]
    num = np.einsum('ij,ij->i', a, np.cross(b, c)); den = la * lb * lc + np.einsum('ij,ij->i', a, b) * lc + np.einsum('ij,ij->i', b, c) * la + np.einsum('ij,ij->i', c, a) * lb
    return float(np.sum(2 * np.arctan2(num, den)) / (4 * np.pi))
BAR = [(1 / 3, 1 / 3, 1 / 3), (0.6, 0.2, 0.2), (0.2, 0.6, 0.2), (0.2, 0.2, 0.6), (0.45, 0.45, 0.1), (0.45, 0.1, 0.45), (0.1, 0.45, 0.45)]
outside = []; onSurface = 0; deepest = 0.0
for f in CH:
    P = VC[TC[f]]
    for a, b, c in BAR:
        p = P[0] * a + P[1] * b + P[2] * c; d = TBv.find_nearest(Vector(p))[3]
        if d < 2e-3: onSurface += 1; continue
        if abs(wn(p)) < 0.5: outside.append([int(f), round(float(d), 3)])
        else: deepest = max(deepest, d)
json.dump({'crossings': {'count': len(cross), 'pairs': cross[:20], 'rule': 'BVH overlap of the %d changed triangles against all %d; neighbours sharing a vertex left out' % (len(CH), len(TC))},
           'insideTheBaseSolid': {'samplePoints': 7 * len(CH), 'onTheOldSurface': onSurface, 'outside': outside[:20], 'outsideCount': len(outside), 'deepestBehindTheOldSurfaceM': round(float(deepest), 2), 'rule': 'a sample point more than 2 mm from the old surface must be inside the old solid (generalized winding number, |w| >= 0.5)'}},
          open(OUT, 'w', encoding='utf-8', newline='\n'), indent=1)
print('G1_CHECK_BL crossings', len(cross), 'outside', len(outside), 'on surface', onSurface, 'deepest %.2f' % deepest)
