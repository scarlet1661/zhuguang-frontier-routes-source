# ART-SHIP-C03 candidate-p26-forward-liner (Claude, MAIN526): read-only longitudinal (constant-Y) sections X 900-1080 of the installed hull, glass,
# P22 Interior, P24 closure, deck. Prints the segments of each mesh as (x, z) polylines. Usage: python p26_yslice.py <y> [<y> ...]
import sys, os, json
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as K
SHIP = os.path.dirname(HERE)
FR = json.load(open(os.path.join(SHIP, 'candidate-p17-cockpit-detail', 'reports', 'fbx-report.json'), encoding='utf-8'))['pieces']; IP = {}
for p, r in FR.items():
    for f in range(r['new']['faceStart'], r['new']['faceStart'] + r['new']['faceCount']): IP[f] = p
SRC = {'Hull': ('candidate-p18-hull-nozzles-r1', 'SM_C03_Hull'), 'Glass': ('staging-p0', 'SM_C03_Glass'), 'Interior': ('candidate-p22-cockpit-surfaces', 'SM_C03_Interior'),
       'Deck': ('candidate-p8-interior-material', 'SM_C03_Deck'), 'Closure': ('candidate-p24-cockpit-joints', 'SM_C03_CockpitClosure')}
def load(pkg, mesh):
    doc = K.read(os.path.join(SHIP, pkg, 'fbx', mesh + '.fbx')); g = [n for n in doc['top'] if n.name == 'Objects'][0].one('Geometry')
    V = K.value(g.one('Vertices').props[0]).reshape(-1, 3) * [1, -1, 1]; PVI = K.value(g.one('PolygonVertexIndex').props[0]); c = np.where(PVI < 0, -PVI - 1, PVI); e = np.where(PVI < 0)[0]; s = np.r_[0, e[:-1] + 1]
    return V, [c[a:b + 1] for a, b in zip(s, e)]
MS = {k: load(*v) for k, v in SRC.items()}
for Y in map(float, sys.argv[1:]):
    print('=== Y', Y)
    for nm, (V, polys) in MS.items():
        segs = []
        for f, c in enumerate(polys):
            P = V[c]
            if P[:, 0].max() < 900 or P[:, 0].min() > 1080: continue
            d = P[:, 1] - Y
            if d.min() > 0 or d.max() <= 0: continue
            pts = []
            for k in range(len(P)):
                a, b = P[k], P[(k + 1) % len(P)]; da, db = d[k], d[(k + 1) % len(P)]
                if (da <= 0 < db) or (db <= 0 < da): t = da / (da - db); q = a + t * (b - a); pts.append((round(q[0], 1), round(q[2], 1)))
            if len(pts) >= 2: segs.append((pts[0], pts[1], IP.get(f, '') if nm == 'Interior' else ''))
        segs.sort(key=lambda s: (s[2], min(s[0][0], s[1][0])))
        for a, b, pc in segs: print('  %-8s %-18s (%6.1f,%6.1f) -> (%6.1f,%6.1f)' % (nm, pc[:18], *a, *b))
