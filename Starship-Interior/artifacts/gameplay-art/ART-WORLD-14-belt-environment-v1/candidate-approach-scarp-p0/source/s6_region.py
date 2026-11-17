# ART-WORLD-14 candidate-approach-scarp-p0 (Claude, MAIN610): shared reader of the source mother rock and the scoped region.
# Frames: raw FBX vertices are (y, x, z) of the site in cm (scope.json siteAxes); "site" below is metres (x toward the approach, z up).
# Chart: the MAIN578 UV0 of the region is one cylinder side chart; chart metres (cu, cv) = (u, v) x 1260, so one unit is one metre of rock
# surface at the reference radius. The 59 scoped triangles tile a simple polygon in the chart, bounded by the 37 locked edges.
import os, sys, json, hashlib
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
GAME = r'C:\Users\A\Documents\ChatGPT\游戏'; LAB = os.path.join(GAME, 'Starship-Unreal-Lab'); W14 = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art', 'ART-WORLD-14-belt-environment-v1')
sys.path.insert(0, HERE); sys.path.insert(1, os.path.join(W14, 'source-material-rebuild-p0')); import k6_fbxio as F
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-14-approach-scarp-main610.json'); CON = json.load(open(CONP, encoding='utf-8')); SCOPE = json.load(open(CON['scope']['path'], encoding='utf-8'))
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); S_M = 1260.0
SRC = CON['source']['path']; assert sha(SRC) == CON['source']['sha256'] and sha(CON['scope']['path']) == CON['scope']['sha256']
ar = lambda nd: F.value(nd.props[0])
def geometry(doc): return [n for n in [n for n in doc['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]
class Rock:
    def __init__(self, path):
        self.doc = F.read(path); g = self.g = geometry(self.doc); self.VR = ar(g.one('Vertices')).reshape(-1, 3); self.PVI = ar(g.one('PolygonVertexIndex')); assert np.all(self.PVI[2::3] < 0)
        CI = self.PVI.copy(); CI[2::3] = -CI[2::3] - 1; self.TRI = CI.reshape(-1, 3); ln = g.one('LayerElementNormal'); self.NT = ar(ln.one('Normals')).reshape(-1, 3); self.NI = ar(ln.one('NormalsIndex')).reshape(-1, 3)
        lu = g.one('LayerElementUV'); self.UT = ar(lu.one('UV')).reshape(-1, 2); self.UI = ar(lu.one('UVIndex')).reshape(-1, 3); self.TAN = ar(g.one('LayerElementTangent').one('Tangents')).reshape(-1, 3, 3); self.BIN = ar(g.one('LayerElementBinormal').one('Binormals')).reshape(-1, 3, 3)
        self.MAT = ar(g.one('LayerElementMaterial').one('Materials')); self.SMO = ar(g.one('LayerElementSmoothing').one('Smoothing')); self.EDG = ar(g.one('Edges'))
    def site(self, raw): return np.asarray(raw)[..., [1, 0, 2]] / 100.0          # raw cm (y, x, z) -> site metres (also for directions, without the scale: use sdir)
def sdir(raw): return np.asarray(raw)[..., [1, 0, 2]]
FACES = [i for a, b in CON['sourceFaceRangesInclusive'] for i in range(a, b + 1)]; assert len(FACES) == 59 == SCOPE['faceCount']
def boundary_loop(R):
    """the 37 locked edges as one ordered vertex cycle, counter-clockwise in the chart"""
    E = [tuple(e) for e in SCOPE['lockedBoundaryEdges']]; nb = {}
    for a, b in E: nb.setdefault(a, []).append(b); nb.setdefault(b, []).append(a)
    assert all(len(v) == 2 for v in nb.values()) and len(nb) == 37; loop = [E[0][0], E[0][1]]
    while len(loop) < 37: a = loop[-1]; loop.append([x for x in nb[a] if x != loop[-2]][0])
    assert loop[0] in nb[loop[-1]]; c = chart_of_vertices(R); P = np.array([c[v] for v in loop]); area = 0.5 * np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1])
    return loop if area > 0 else loop[::-1]
def chart_of_vertices(R):
    """chart metres of every vertex used by the scoped faces (each has one UV0 in the region: checked)"""
    out = {}
    for f in FACES:
        for j in range(3):
            v = int(R.TRI[f, j]); c = R.UT[R.UI[f, j]] * S_M
            if v in out: assert np.abs(out[v] - c).max() < 1e-9, v
            out[v] = c
    return out
def camera():
    c = SCOPE['cameras'][0]; assert c['view'] == 'near-exterior-after'; B = np.array(c['basis']); return np.array(c['eyeCm']) / 100.0, B[0], B[1], B[2], float(c['horizontalFov'])
def project(P_site, w=1280, h=720):
    eye, fw, rt, up, fov = camera(); d = np.asarray(P_site) - eye; z = d @ fw; f = (w / 2) / np.tan(np.radians(fov / 2)); return np.stack([w / 2 + f * (d @ rt) / z, h / 2 - f * (d @ up) / z], -1), z
if __name__ == '__main__':
    R = Rock(SRC); loop = boundary_loop(R); ch = chart_of_vertices(R); print('verts', len(R.VR), 'tris', len(R.TRI), 'region verts', len(ch), 'loop', len(loop))
    c0 = np.array(list(ch.values())); lo, hi = c0.min(0), c0.max(0); print('chart box m', lo.round(2), hi.round(2), 'size', (hi - lo).round(2))
    print('smoothing of scoped faces', sorted(set(R.SMO[FACES].tolist())), '| normals per vertex in region:', sorted(set(len(set(R.NI[f, j] for f in FACES for j in range(3) if R.TRI[f, j] == v)) for v in ch)))
    # is the normal at each locked vertex shared with the faces outside the region?
    out_n = {}
    for f in range(len(R.TRI)):
        if f in FACES: continue
        for j in range(3):
            v = int(R.TRI[f, j])
            if v in ch: out_n.setdefault(v, set()).add(int(R.NI[f, j]))
    in_n = {v: set(int(R.NI[f, j]) for f in FACES for j in range(3) if R.TRI[f, j] == v) for v in ch}
    print('locked vertices whose inside normal index is also used outside:', sum(1 for v in loop if in_n[v] <= out_n.get(v, set())), 'of', len(loop), '| outside slots at locked vertices:', sorted(set(int(R.MAT[f]) for f in range(len(R.TRI)) if f not in FACES and any(int(x) in ch for x in R.TRI[f]))))
    print('loop (id: s = chart u - min, t = max v - chart v | site m | screen px | normal site):')
    for v in loop:
        p = R.site(R.VR[v]); px, z = project(p); n = sdir(R.NT[list(in_n[v])[0]]); print('  %d  s %6.1f t %5.1f | %7.1f %7.1f %7.1f | %6.1f %6.1f d %.0f | n %5.2f %5.2f %5.2f' % (v, ch[v][0] - lo[0], hi[1] - ch[v][1], p[0], p[1], p[2], px[0], px[1], z, n[0], n[1], n[2]))
    print('interior:')
    for v in SCOPE['interiorSourceVertexIds']:
        p = R.site(R.VR[v]); px, z = project(p); print('  %d  s %6.1f t %5.1f | %7.1f %7.1f %7.1f | %6.1f %6.1f' % (v, ch[v][0] - lo[0], hi[1] - ch[v][1], p[0], p[1], p[2], px[0], px[1]))
    eye, fw, rt, up, fov = camera(); sun = np.array([0.8881948004919575, -0.17742915781858118, 0.42382648611765733]); print('sun in camera axes (right, up, toward camera):', round(float(sun @ rt), 3), round(float(sun @ up), 3), round(float(-sun @ fw), 3))
