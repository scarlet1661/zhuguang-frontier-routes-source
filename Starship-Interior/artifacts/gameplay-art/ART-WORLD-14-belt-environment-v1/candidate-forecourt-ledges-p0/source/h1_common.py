# ART-WORLD-14 candidate-forecourt-ledges-p0 (Claude, MAIN614): shared reader of the base mother rock (the MAIN613 candidate with the engineering
# launch-channel correction), the scoped region and the approach camera / light of the contract.
# Frames: raw FBX vertices are (y, x, z) of the site in cm; everything here is site METRES (+X = approach side, +Y = north).
# Chart of the region: the front view (y, z). The new surface is a height field x = X(y, z) over the polygon the 32 locked edges enclose there.
import os, sys, json, math, hashlib
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
GAME = r'C:\Users\A\Documents\ChatGPT\游戏'; LAB = os.path.join(GAME, 'Starship-Unreal-Lab'); EV = os.path.join(LAB, 'Automation', 'Evidence'); GA = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art'); W14 = os.path.join(GA, 'ART-WORLD-14-belt-environment-v1')
sys.path.insert(0, HERE); sys.path.insert(1, os.path.join(W14, 'source-material-rebuild-p0')); import k6_fbxio as K
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); gp = lambda rel: os.path.join(GAME, *rel.replace('\\', '/').split('/'))
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-14-cavern-forecourt-main614.json'); CON = jl(CONP); S_ = CON['sources']
for k_ in ('baseFBX', 'allowedFacesAndBoundary', 'cameraAndLight', 'approachWithCorrectLight'): assert sha(gp(S_[k_]['path'])) == S_[k_]['sha256'], k_
SRC = gp(S_['baseFBX']['path']); SCOPE = jl(gp(S_['allowedFacesAndBoundary']['path'])); assert SCOPE['source'] == S_['baseFBX']['sha256']; FACES = list(SCOPE['zeroBasedFBXTriangleOrdinals']); LOCK = [tuple(e) for e in SCOPE['lockedBoundaryVertexEdges']]; assert len(FACES) == 70 and len(LOCK) == 32
ar = lambda nd: K.value(nd.props[0]); site = lambda raw: np.asarray(raw)[..., [1, 0, 2]] / 100.0; sdir = lambda raw: np.asarray(raw)[..., [1, 0, 2]]
def geometry(doc): return [n for n in [n for n in doc['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]
class Rock:
    def __init__(self, path):
        self.doc = K.read(path); g = self.g = geometry(self.doc); self.VR = ar(g.one('Vertices')).reshape(-1, 3); P = ar(g.one('PolygonVertexIndex')).copy(); assert np.all(P[2::3] < 0); P[2::3] = -P[2::3] - 1; self.TRI = P.reshape(-1, 3)
        ln = g.one('LayerElementNormal'); self.NT = ar(ln.one('Normals')).reshape(-1, 3); self.NI = ar(ln.one('NormalsIndex')).reshape(-1, 3); lu = g.one('LayerElementUV'); self.UT = ar(lu.one('UV')).reshape(-1, 2); self.UI = ar(lu.one('UVIndex')).reshape(-1, 3)
        self.TAN = ar(g.one('LayerElementTangent').one('Tangents')).reshape(-1, 3, 3); self.BIN = ar(g.one('LayerElementBinormal').one('Binormals')).reshape(-1, 3, 3); self.MAT = np.asarray(ar(g.one('LayerElementMaterial').one('Materials'))); self.SMO = np.asarray(ar(g.one('LayerElementSmoothing').one('Smoothing'))); self.EDG = np.asarray(ar(g.one('Edges')))
        self.V = site(self.VR)                                    # site metres per vertex
        # outward test of the stored winding: raw cross along the raw normal (the convention of this file)
        r = self.VR[self.TRI]; self.sign = np.sign(np.einsum('ij,ij->i', np.cross(r[:, 1] - r[:, 0], r[:, 2] - r[:, 0]), self.NT[self.NI].sum(1)))
    def fnormal(self, f):                                         # outward unit normals (site axes) of triangles f
        r = self.VR[self.TRI[f]]; c = np.cross(r[:, 1] - r[:, 0], r[:, 2] - r[:, 0]) * self.sign[f][:, None]; c = sdir(c); return c / np.linalg.norm(c, axis=1)[:, None]
def boundary_loop(R):
    """the 32 locked edges as one ordered vertex cycle, counter-clockwise in the (y, z) chart seen from +X (y to the left)"""
    nb = {}
    for a, b in LOCK: nb.setdefault(a, []).append(b); nb.setdefault(b, []).append(a)
    assert all(len(v) == 2 for v in nb.values()) and len(nb) == 32; loop = [LOCK[0][0], LOCK[0][1]]
    while len(loop) < 32: a = loop[-1]; loop.append([x for x in nb[a] if x != loop[-2]][0])
    assert loop[0] in nb[loop[-1]]; P = R.V[loop][:, [1, 2]]; area = 0.5 * np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]); return loop if area > 0 else loop[::-1]
def camera():
    s6 = jl(os.path.join(EV, 'Scarp610', 'scope.json'))['cameras'][0]; b = np.array(s6['basis']); cap = [s for s in jl(gp(S_['cameraAndLight']['path']))['samples'] if s['file'] == 'approach-near-sun-aligned.png'][0]
    P3 = lambda s: np.array([float(z.split('=')[1]) for z in s.split()]); assert np.abs(P3(cap['siteCameraCm']) - np.array(s6['eyeCm'])).max() < 0.01 and cap['fov'] == s6['horizontalFov']        # the capture pose is the Scarp610 near pose
    return {'eye': np.array(s6['eyeCm']) / 100.0, 'fw': b[0], 'rt': b[1], 'up': b[2], 'fov': float(s6['horizontalFov']), 'capture': cap}
def sun_site():
    """direction TOWARDS the sun in site axes, from the sun rotator of the sun-aligned capture and the site root rotator of the same sample"""
    cap = camera()['capture']; P3 = lambda s: np.array([float(z.split('=')[1]) for z in s.split()]); sr = P3(cap['sunRot']); rot = [float(x) for x in cap['siteRoot'].split('|')[1].split(',')]
    def axes(p, y, r):                                           # UE rotator (pitch, yaw, roll in degrees) -> world axes of the rotated frame (X forward, Y right, Z up)
        p, y, r = (math.radians(a) for a in (p, y, r)); cp, sp, cy, sy, cr, sr_ = math.cos(p), math.sin(p), math.cos(y), math.sin(y), math.cos(r), math.sin(r)
        return np.array([[cp * cy, cp * sy, sp], [sr_ * sp * cy - cr * sy, sr_ * sp * sy + cr * cy, -sr_ * cp], [-(cr * sp * cy + sr_ * sy), cy * sr_ - cr * sp * sy, cr * cp]])
    fwd = axes(sr[0], sr[1], sr[2])[0]; A = axes(*rot); return -(A @ fwd)                                    # light travels along its forward axis; components in the site frame
def project(cam, P, w=1280, h=720):
    d = np.asarray(P) - cam['eye']; z = d @ cam['fw']; f = (w / 2) / math.tan(math.radians(cam['fov'] / 2)); return np.stack([w / 2 + f * (d @ cam['rt']) / z, h / 2 - f * (d @ cam['up']) / z], -1), z
if __name__ == '__main__':
    R = Rock(SRC); LOOP = boundary_loop(R); T = R.V[R.TRI[FACES]]; N = R.fnormal(np.array(FACES)); A = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) / 2
    print('tris', len(R.TRI), 'verts', len(R.V), 'region slots', sorted(set(R.MAT[FACES].tolist())), 'area m2', round(float(A.sum()), 0), 'box', T.reshape(-1, 3).min(0).round(1), T.reshape(-1, 3).max(0).round(1))
    nm = (N * A[:, None]).sum(0); nm /= np.linalg.norm(nm); print('mean normal', nm.round(3), 'face normal x range', N[:, 0].min().round(2), N[:, 0].max().round(2), 'faces with n.x <= 0.05:', int((N[:, 0] <= 0.05).sum()), 'their area', round(float(A[N[:, 0] <= 0.05].sum()), 0))
    lp = R.V[LOOP]; print('loop (id: x y z):'); [print('  %5d  %7.1f %7.1f %7.1f' % (v, p[0], p[1], p[2])) for v, p in zip(LOOP, lp)]
    # simple polygon in (y, z)?
    Q = lp[:, [1, 2]]; n = len(Q); cross = 0
    def seg(a, b, c, d):
        o = lambda p, q, r: (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0]); return o(a, b, c) * o(a, b, d) < 0 and o(c, d, a) * o(c, d, b) < 0
    for i in range(n):
        for j in range(i + 2, n):
            if (j + 1) % n == i: continue
            cross += seg(Q[i], Q[(i + 1) % n], Q[j], Q[(j + 1) % n])
    print('self crossings of the loop in (y, z):', cross, 'polygon area', round(0.5 * abs(np.sum(Q[:, 0] * np.roll(Q[:, 1], -1) - np.roll(Q[:, 0], -1) * Q[:, 1])), 0))
    cam = camera(); s = sun_site(); print('sun towards (site):', s.round(4), 'elev', round(math.degrees(math.asin(s[2])), 2), 'az', round(math.degrees(math.atan2(s[1], s[0])), 2)); px, z = project(cam, lp); print('loop screen box', px.min(0).round(0), px.max(0).round(0), 'distance', z.min().round(0), z.max().round(0))
    inter = sorted(set(R.TRI[FACES].reshape(-1).tolist()) - set(LOOP)); print('interior source vertices', len(inter), 'region vertices', len(set(R.TRI[FACES].reshape(-1).tolist())))
