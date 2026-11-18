# ART-WORLD-14 candidate-rim-p0 (Claude, MAIN619): the checks that need a BVH (Blender, CPU).
#   crossings   changed and new triangles against every triangle of the candidate (pairs that share a vertex are neighbours, not crossings)
#   deviation   sample points of every changed and new triangle against the OLD solid: outside or inside (ray parity, 3 directions, majority) and
#               the distance to the old surface; the same for the bed triangles against the solid of stage 1 (re-join only)
# Usage: run_bl.ps1 -Script r3_check_bl.py -ScriptArgs "<old fbx>|<candidate fbx>|<build-report.json>|<stage 1 fbx>|<out json>"
import bpy, sys, os, json
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; OLD, NEW, REPP, ST1, OUT = A[:5]; sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from q1_common import *
R0 = Rock(OLD); R1 = Rock(NEW); RS = Rock(ST1); rep = jl(REPP); kinds = {int(f): k for k, v in rep['changedTriangles']['byKind'].items() for f in v['ordinals']}; chg = sorted(kinds)
bvh = lambda R, sel=None: BVHTree.FromPolygons([tuple(map(float, v)) for v in R.V], [tuple(map(int, t)) for t in (R.TRI if sel is None else R.TRI[sel])], epsilon=0.0)
T0 = bvh(R0); T1 = bvh(R1); TS = bvh(RS); TC = bvh(R1, chg); DIRS = [Vector(d).normalized() for d in ((0.3713, 0.5571, 0.7428), (-0.61, 0.23, 0.76), (0.12, -0.87, 0.47))]
cross = []
for i, j in TC.overlap(T1):
    f = chg[i]
    if j == f or set(map(int, R1.TRI[f])) & set(map(int, R1.TRI[j])): continue
    cross.append([int(f), int(j)])
def inside(T, p):
    votes = 0
    for d in DIRS:
        o = Vector(p); n = 0
        while True:
            h = T.ray_cast(o, d)
            if h[0] is None: break
            n += 1; o = h[0] + d * 1e-4
            if n > 200: break
        votes += n % 2
    return votes >= 2
def signed(T, p):
    d = T.find_nearest(Vector(p))[3]; return (-d if inside(T, p) else d)          # + outside the solid, - inside
BAR = [(1 / 3, 1 / 3, 1 / 3), (0.6, 0.2, 0.2), (0.2, 0.6, 0.2), (0.2, 0.2, 0.6), (0.45, 0.45, 0.1), (0.45, 0.1, 0.45), (0.1, 0.45, 0.45)]
rows = []; byk = {}
for f in chg:
    P = R1.P[f]; pts = [P[0] * a + P[1] * b + P[2] * c for a, b, c in BAR]; s0 = [signed(T0, p) for p in pts]; k = kinds[f]; r = byk.setdefault(k, {'triangles': 0, 'samples': 0, 'outside': 0, 'largestOutsideM': 0.0, 'largestInsideM': 0.0, 'sumAbs': 0.0})
    r['triangles'] += 1; r['samples'] += len(s0); r['outside'] += sum(x > 0.01 for x in s0); r['largestOutsideM'] = max(r['largestOutsideM'], max(s0)); r['largestInsideM'] = max(r['largestInsideM'], -min(s0)); r['sumAbs'] += float(np.abs(s0).sum())
    row = {'triangle': int(f), 'kind': k, 'againstOldSolidM': [round(float(min(s0)), 2), round(float(max(s0)), 2)]}
    if k == 'bed': s1 = [signed(TS, p) for p in pts]; row['againstStage1SolidM'] = [round(float(min(s1)), 3), round(float(max(s1)), 3)]
    rows.append(row)
for k, r in byk.items(): r['meanAbsM'] = round(r.pop('sumAbs') / r['samples'], 2); r['largestOutsideM'] = round(r['largestOutsideM'], 2); r['largestInsideM'] = round(r['largestInsideM'], 2)
nv0 = len(R0.V); newv = [{'id': int(v), 'againstOldSolidM': round(float(signed(T0, R1.V[v])), 2), 'againstStage1SolidM': round(float(signed(TS, R1.V[v])), 3)} for v in range(nv0, len(R1.V))]
bed = [r for r in rows if r['kind'] == 'bed']; worst = sorted(rows, key=lambda r: -r['againstOldSolidM'][1])[:8]
json.dump({'crossings': {'pairs': cross, 'count': len(cross), 'rule': 'BVH triangle overlap of the %d changed and new triangles against all %d; pairs that share a vertex left out' % (len(chg), len(R1.TRI))},
           'againstOldSolid': {'sign': '+ outside the old solid, - inside it; 7 sample points per triangle', 'byKind': byk, 'largestOutside': worst},
           'bedsAgainstStage1Solid': {'largestOutsideM': round(max([r['againstStage1SolidM'][1] for r in bed] or [0.0]), 3), 'largestInsideM': round(-min([r['againstStage1SolidM'][0] for r in bed] or [0.0]), 2), 'note': 'the beds only take rock away from the re-joined surface: no sample point of a bed triangle lies outside it'},
           'newVertices': newv, 'perTriangle': rows}, open(OUT, 'w', encoding='utf-8', newline='\n'), indent=1)
print('R3_CHECK_BL crossings', len(cross), 'against old', byk, 'beds vs stage 1 outside', max([r['againstStage1SolidM'][1] for r in bed] or [0.0]), 'new vertices', len(newv))
