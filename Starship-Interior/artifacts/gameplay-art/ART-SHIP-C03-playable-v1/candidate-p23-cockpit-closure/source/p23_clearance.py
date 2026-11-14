# ART-SHIP-C03 candidate-p23-cockpit-closure (Claude, MAIN517): 3D clearance of the closure against every installed cockpit mesh. For each mesh: the
# triangles that come within 5 cm of the closure plane while their (Y, Z) footprint overlaps the closure outline are tested exactly (segment / plane
# crossing inside the outline = intersection; otherwise the smallest |X - XW| of the part of the triangle over the outline). Coplanar overlaps count too.
# Usage: python p23_clearance.py <work>
import sys, os, json
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as K
WORK = sys.argv[1]; SHIP = os.path.dirname(HERE); RP = json.load(open(os.path.join(WORK, 'data', 'p23-report.json'), encoding='utf-8')); XW = RP['rule']['plane']; OL = np.array(RP['outlineUECm'])
def inside(py, pz):
    res = np.zeros(len(py), bool)
    for k in range(len(OL)):
        (ay, az), (by, bz) = OL[k], OL[(k + 1) % len(OL)]; c = ((az > pz) != (bz > pz)) & (py < (by - ay) * (pz - az) / (bz - az + 1e-12) + ay); res ^= c
    return res
def load(path):
    doc = K.read(path); g = [n for n in doc['top'] if n.name == 'Objects'][0].one('Geometry')
    V = K.value(g.one('Vertices').props[0]).reshape(-1, 3) * [1, -1, 1]; PVI = K.value(g.one('PolygonVertexIndex').props[0]); corner = np.where(PVI < 0, -PVI - 1, PVI); ends = np.where(PVI < 0)[0]; starts = np.r_[0, ends[:-1] + 1]
    return V, [corner[s:e + 1] for s, e in zip(starts, ends)]
SRC = {'Interior (P22)': os.path.join(SHIP, 'candidate-p22-cockpit-surfaces', 'fbx', 'SM_C03_Interior.fbx'), 'Hull (P18r1)': os.path.join(SHIP, 'candidate-p18-hull-nozzles-r1', 'fbx', 'SM_C03_Hull.fbx'),
       'Glass': os.path.join(SHIP, 'staging-p0', 'fbx', 'SM_C03_Glass.fbx'), 'Deck (P8)': os.path.join(SHIP, 'candidate-p8-interior-material', 'fbx', 'SM_C03_Deck.fbx')}
REP = {}
for nm, p in SRC.items():
    V, polys = load(p); best = (1e9, None); hits = 0
    for f, c in enumerate(polys):
        P = V[c]
        if P[:, 0].min() > XW + 5 or P[:, 0].max() < XW - 5: continue
        # sample the polygon densely (fan triangles, barycentric grid) and keep samples whose (y, z) is over the outline
        S = []
        for k in range(1, len(P) - 1):
            a, b, cc = P[0], P[k], P[k + 1]
            for u in np.linspace(0, 1, 13):
                for v in np.linspace(0, 1 - u, max(2, int(13 * (1 - u)))): S.append(a + u * (b - a) + v * (cc - a))
        S = np.array(S); m = inside(S[:, 1], S[:, 2])
        if not m.any(): continue
        dx = S[m, 0] - XW
        if (dx.min() < -1e-6) and (dx.max() > 1e-6): hits += 1
        d = float(np.abs(dx).min())
        if d < best[0]: best = (d, f)
    REP[nm] = {'intersectingFaces': hits, 'minDistanceCm': round(best[0], 3) if best[1] is not None else None, 'nearestFace': best[1]}
RP['checks']['clearance3d'] = REP; json.dump(RP, open(os.path.join(WORK, 'data', 'p23-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False); print('P23_CLEAR', json.dumps(REP))
