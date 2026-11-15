# ART-SHIP-C03 candidate-p25-cockpit-lighting (Claude, MAIN523): read-only inventory of the real mounting surfaces between X 500 and 940
# (installed P22 Interior, P24 closure, P8 deck, P18r1 hull, glass). Exact ray / triangle tests (two-sided), first hit per probe.
# Usage: python p25_surfaces.py <out json>
import sys, os, json, math, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as K
OUT = sys.argv[1]; SHIP = os.path.dirname(HERE)
FR = json.load(open(os.path.join(SHIP, 'candidate-p17-cockpit-detail', 'reports', 'fbx-report.json'), encoding='utf-8'))['pieces']; IP = {}
for p, r in FR.items():
    for f in range(r['new']['faceStart'], r['new']['faceStart'] + r['new']['faceCount']): IP[f] = p
SRC = {'Interior': ('candidate-p22-cockpit-surfaces', 'SM_C03_Interior'), 'Closure': ('candidate-p24-cockpit-joints', 'SM_C03_CockpitClosure'), 'Deck': ('candidate-p8-interior-material', 'SM_C03_Deck'),
       'Hull': ('candidate-p18-hull-nozzles-r1', 'SM_C03_Hull'), 'Glass': ('staging-p0', 'SM_C03_Glass')}
T, OWN = [], []
for nm, (pkg, mesh) in SRC.items():
    doc = K.read(os.path.join(SHIP, pkg, 'fbx', mesh + '.fbx')); g = [n for n in doc['top'] if n.name == 'Objects'][0].one('Geometry')
    V = K.value(g.one('Vertices').props[0]).reshape(-1, 3) * [1, -1, 1]; PVI = K.value(g.one('PolygonVertexIndex').props[0]); cor = np.where(PVI < 0, -PVI - 1, PVI); ends = np.where(PVI < 0)[0]; starts = np.r_[0, ends[:-1] + 1]
    for f, (s, e) in enumerate(zip(starts, ends)):
        c = cor[s:e + 1]
        for k in range(1, len(c) - 1): T.append(V[[c[0], c[k], c[k + 1]]]); OWN.append((nm, IP.get(f, '') if nm == 'Interior' else ''))
T = np.array(T); E1 = T[:, 1] - T[:, 0]; E2 = T[:, 2] - T[:, 0]; N = -np.cross(E1, E2); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)   # outward (mirror)
def ray(o, d):
    o = np.asarray(o, float); d = np.asarray(d, float); d = d / np.linalg.norm(d); p = np.cross(d, E2); det = (E1 * p).sum(1); ok = np.abs(det) > 1e-12; inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
    s = o - T[:, 0]; u = (s * p).sum(1) * inv; q = np.cross(s, E1); v = (q @ d) * inv; t = (E2 * q).sum(1) * inv; hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-4)
    if not hit.any(): return None
    i = np.nonzero(hit)[0][np.argmin(t[hit])]; n = N[i] if N[i] @ d < 0 else -N[i]
    return {'t': round(float(t[i]), 2), 'p': np.round(o + t[i] * d, 1).tolist(), 'mesh': OWN[i][0], 'piece': OWN[i][1], 'normalTowardProbe': np.round(n, 3).tolist(), 'faceFacesProbe': bool(N[i] @ d < 0)}
R = {'up': {}, 'side': {}}
for x in range(500, 945, 20):
    for y in (0, -100, -180, -240, 100, 180, 240):
        R['up']['%d,%d' % (x, y)] = ray((x, y, 230.0), (0, 0, 1))
    for z in (130, 180, 230, 280):
        for sgn in (-1, 1): R['side']['%d,%d,%d' % (x, z, sgn)] = ray((x, 0, z), (0, sgn, 0))
json.dump(R, open(OUT, 'w', encoding='utf-8', newline='\n'), indent=0)
for x in range(500, 945, 20):
    row = []
    for y in (0, -180, 180):
        h = R['up']['%d,%d' % (x, y)]; row.append('%s:%s' % (y, ('%s/%s z%.0f n%s' % (h['mesh'], h['piece'][:10], h['p'][2], h['normalTowardProbe'])) if h else '-'))
    print(x, ' | '.join(row))
print('--- side (z, -Y / +Y)')
for x in range(500, 945, 40):
    print(x, ' '.join('z%d:%s/%s|%s/%s' % (z, *(lambda a, b: ((a['mesh'][:5] + ' y%.0f' % a['p'][1]) if a else '-', (a['piece'][:8] if a else ''), (b['mesh'][:5] + ' y%.0f' % b['p'][1]) if b else '-', (b['piece'][:8] if b else '')))(R['side']['%d,%d,-1' % (x, z)], R['side']['%d,%d,1' % (x, z)])) for z in (130, 180, 230, 280)))
