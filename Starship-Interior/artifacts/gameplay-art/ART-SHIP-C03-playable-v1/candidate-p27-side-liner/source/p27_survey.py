# ART-SHIP-C03 candidate-p27-side-liner (Claude, MAIN527): read-only survey of the starboard sections X 920-970 (Y > 200, Z 110-200) of the
# installed P18r1 hull, staging-p0 glass, P22 Interior (by P17 piece), P24 closure. Exact plane / polygon-edge intersection.
# Usage: python p27_survey.py <out json>
import sys, os, json
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as K
OUT = sys.argv[1]; SHIP = os.path.dirname(HERE)
FR = json.load(open(os.path.join(SHIP, 'candidate-p17-cockpit-detail', 'reports', 'fbx-report.json'), encoding='utf-8'))['pieces']; IP = {}
for p, r in FR.items():
    for f in range(r['new']['faceStart'], r['new']['faceStart'] + r['new']['faceCount']): IP[f] = p
SRC = {'Hull': ('candidate-p18-hull-nozzles-r1', 'SM_C03_Hull'), 'Glass': ('staging-p0', 'SM_C03_Glass'), 'Interior': ('candidate-p22-cockpit-surfaces', 'SM_C03_Interior'), 'Closure': ('candidate-p24-cockpit-joints', 'SM_C03_CockpitClosure')}
def load(pkg, mesh):
    doc = K.read(os.path.join(SHIP, pkg, 'fbx', mesh + '.fbx')); g = [n for n in doc['top'] if n.name == 'Objects'][0].one('Geometry')
    V = K.value(g.one('Vertices').props[0]).reshape(-1, 3) * [1, -1, 1]; PVI = K.value(g.one('PolygonVertexIndex').props[0]); c = np.where(PVI < 0, -PVI - 1, PVI); e = np.where(PVI < 0)[0]; s = np.r_[0, e[:-1] + 1]
    return V, [c[a:b + 1] for a, b in zip(s, e)]
MS = {k: load(*v) for k, v in SRC.items()}
R = {}
for X in (925.0, 930.0, 935.0, 940.0, 945.0, 950.0, 955.0, 960.0, 965.0):
    segs = []
    for nm, (V, polys) in MS.items():
        for f, c in enumerate(polys):
            P = V[c]; d = P[:, 0] - X
            if d.min() > 0 or d.max() <= 0 or P[:, 1].max() < 200: continue
            pts = []
            for k in range(len(P)):
                a, b = P[k], P[(k + 1) % len(P)]; da, db = d[k], d[(k + 1) % len(P)]
                if (da <= 0 < db) or (db <= 0 < da): t = da / (da - db); pts.append((a + t * (b - a))[1:])
            if len(pts) >= 2:
                a, b = pts[0], pts[1]
                if max(a[0], b[0]) < 200 or max(a[1], b[1]) < 110 or min(a[1], b[1]) > 200: continue
                segs.append({'mesh': nm, 'piece': IP.get(f, '') if nm == 'Interior' else '', 'face': f, 'a': np.round(a, 2).tolist(), 'b': np.round(b, 2).tolist()})
    R[str(X)] = segs; print('--- X', X)
    for s in sorted(segs, key=lambda s: (s['mesh'], -max(s['a'][1], s['b'][1]))): print('  %-8s %-20s f%-5d (%7.2f,%7.2f) -> (%7.2f,%7.2f)' % (s['mesh'], s['piece'][:20], s['face'], *s['a'], *s['b']))
json.dump(R, open(OUT, 'w', encoding='utf-8', newline='\n'), indent=0)
