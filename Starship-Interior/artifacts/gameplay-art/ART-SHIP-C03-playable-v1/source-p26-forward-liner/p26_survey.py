# ART-SHIP-C03 candidate-p26-forward-liner (Claude, MAIN526): read-only survey of the real sections in the nose (X 980-1070) of the installed
# opaque hull (P18r1), glass (staging-p0), P22 Interior (by P17 piece), P8 deck and the P24 closure. Exact plane / polygon-edge intersection.
# Usage: python p26_survey.py <out json>
import sys, os, json, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as K
OUT = sys.argv[1]; SHIP = os.path.dirname(HERE)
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
for k, (V, P) in MS.items():
    sel = V[:, 0] > 975
    print(k, 'verts', len(V), 'X max', round(float(V[:, 0].max()), 2), 'nose verts', int(sel.sum()), 'Y', np.round([V[sel, 1].min(), V[sel, 1].max()], 1).tolist() if sel.any() else '-', 'Z', np.round([V[sel, 2].min(), V[sel, 2].max()], 1).tolist() if sel.any() else '-')
def section(X):
    segs = []
    for nm, (V, polys) in MS.items():
        for f, c in enumerate(polys):
            P = V[c]; d = P[:, 0] - X
            if d.min() > 0 or d.max() <= 0: continue
            pts = []
            for k in range(len(P)):
                a, b = P[k], P[(k + 1) % len(P)]; da, db = d[k], d[(k + 1) % len(P)]
                if (da <= 0 < db) or (db <= 0 < da): t = da / (da - db); pts.append((a + t * (b - a))[1:])
            if len(pts) >= 2: segs.append({'mesh': nm, 'piece': IP.get(f, '') if nm == 'Interior' else '', 'face': f, 'a': np.round(pts[0], 2).tolist(), 'b': np.round(pts[1], 2).tolist()})
    return segs
R = {}
for X in (984.0, 990.0, 1000.0, 1010.0, 1020.0, 1030.0, 1040.0, 1050.0, 1060.0, 1065.0):
    S = section(X); R[str(X)] = S; print('--- X', X, len(S), 'segments')
    by = {}
    for s in S:
        k = s['mesh'] + ('/' + s['piece'] if s['piece'] else ''); ys = [s['a'][0], s['b'][0]]; zs = [s['a'][1], s['b'][1]]
        b = by.setdefault(k, [1e9, -1e9, 1e9, -1e9, 0]); b[0] = min(b[0], *ys); b[1] = max(b[1], *ys); b[2] = min(b[2], *zs); b[3] = max(b[3], *zs); b[4] += 1
    for k, b in by.items(): print('  %-34s n%3d  Y %7.1f..%7.1f  Z %6.1f..%6.1f' % (k, b[4], *b[:4]))
    hs = [s for s in S if s['mesh'] == 'Hull']
    for z in range(90, 230, 15):                                                             # hull crossings at this height, as |y| list
        ys = sorted(round(s['a'][0] + (z - s['a'][1]) / (s['b'][1] - s['a'][1]) * (s['b'][0] - s['a'][0]), 1) for s in hs if (s['a'][1] - z) * (s['b'][1] - z) <= 0 and s['a'][1] != s['b'][1])
        gs = sorted(round(s['a'][0] + (z - s['a'][1]) / (s['b'][1] - s['a'][1]) * (s['b'][0] - s['a'][0]), 1) for s in S if s['mesh'] == 'Glass' and (s['a'][1] - z) * (s['b'][1] - z) <= 0 and s['a'][1] != s['b'][1])
        print('   z%3d hull y %s | glass y %s' % (z, ys, gs))
json.dump(R, open(OUT, 'w', encoding='utf-8', newline='\n'), indent=0)
