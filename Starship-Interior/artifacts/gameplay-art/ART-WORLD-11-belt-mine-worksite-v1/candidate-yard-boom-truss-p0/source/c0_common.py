# MAIN701 (Claude): shared reader / camera for the 砾环 yard crane boom (belt_mine/reuse02 = WORLD-02 staging-p1 SM_W02_Meadow_StorageYard_LOD2)
# and the Beacon666 mouth (雪鸮 seat, 180 m) capture. Raw FBX cm -> row-local (raw.y, raw.x, raw.z); site m = (location + local) / 100.
import os, sys, json, math, hashlib
import numpy as np
sys.dont_write_bytecode = True
GAME = r'C:\Users\A\Documents\ChatGPT\游戏'; LAB = os.path.join(GAME, 'Starship-Unreal-Lab'); EV = os.path.join(LAB, 'Automation', 'Evidence'); GA = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art')
sys.path.insert(1, os.path.join(GA, 'ART-WORLD-14-belt-environment-v1', 'source-material-rebuild-p0')); import k6_fbxio as K
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig'))
SCOPE = jl(os.path.join(EV, 'YardBoom701', 'scope.json')); SRC = SCOPE['lods']['2']['file']; BOOM = np.array(SCOPE['lods']['2']['faces']); LOC = np.array(SCOPE['row']['locationUeCm'])
PHOTO = SCOPE['reference']
ar = lambda nd: K.value(nd.props[0])
def geometry(doc): return [n for n in [n for n in doc['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]
class Yard:
    def __init__(self, path=SRC):
        self.doc = K.read(path); g = self.g = geometry(self.doc); self.VR = np.asarray(ar(g.one('Vertices'))).reshape(-1, 3); P = np.asarray(ar(g.one('PolygonVertexIndex'))).copy(); P[2::3] = -P[2::3] - 1; self.TRI = P.reshape(-1, 3)
        self.MAT = np.asarray(ar(g.one('LayerElementMaterial').one('Materials'))); self.V = (LOC + self.VR[:, [1, 0, 2]]) / 100.0; self.P = self.V[self.TRI]
def axes(p, y, r):
    p, y, r = (math.radians(a) for a in (p, y, r)); cp, sp, cy, sy, cr, sr_ = math.cos(p), math.sin(p), math.cos(y), math.sin(y), math.cos(r), math.sin(r)
    return np.array([[cp * cy, cp * sy, sp], [sr_ * sp * cy - cr * sy, sr_ * sp * sy + cr * cy, -sr_ * cp], [-(cr * sp * cy + sr_ * sy), cy * sr_ - cr * sp * sy, cr * cp]])
def mouth_camera():
    c = SCOPE['camera']; P3 = lambda s: np.array([float(z.split('=')[1]) for z in s.split()]); rot = [float(x) for x in c['siteRoot'].split('|')[1].split(',')]; A = axes(*rot); R = axes(*P3(c['rotation']))
    return {'eye': P3(c['siteCameraCm']) / 100.0, 'fw': A @ R[0], 'rt': A @ R[1], 'up': A @ R[2], 'fov': float(c['fov'])}
def project(cam, P, w=1280, h=720):
    d = np.asarray(P) - cam['eye']; z = d @ cam['fw']; f = (w / 2) / math.tan(math.radians(cam['fov'] / 2)); return np.stack([w / 2 + f * (d @ cam['rt']) / z, h / 2 - f * (d @ cam['up']) / z], -1), z
if __name__ == '__main__':
    assert sha(SRC) == SCOPE['lods']['2']['sha256']; Y = Yard(); cam = mouth_camera()
    S = np.load(os.path.join(EV, 'Mouth620', 'bench', 'site.npz'))['reuse02']; print('npz vs fbx max diff m', float(np.abs(S - Y.P).max()))
    B = Y.P[BOOM].reshape(-1, 3); U = np.unique(B.round(4), axis=0); print('boom verts', len(U)); print(U)
    q, z = project(cam, U); print('proj', q.round(1).tolist()); print('depth', z.round(1).tolist())
    print('materials boom', np.unique(Y.MAT[BOOM]))
    # nearby parts: triangles within 12 m of the boom segment (heel / tip / below)
    h, t = np.array(SCOPE['heelAndTipSiteM'][0]), np.array(SCOPE['heelAndTipSiteM'][1]); c = Y.P.mean(1)
    def segd(p):
        ab = t - h; s = np.clip(((p - h) @ ab) / (ab @ ab), 0, 1); return np.linalg.norm(h + s[:, None] * ab - p, axis=1), s
    d, s = segd(c); near = np.where((d < 14) & ~np.isin(np.arange(len(c)), BOOM))[0]
    for i in near: print(i, Y.MAT[i], c[i].round(2), 'd', round(float(d[i]), 2), 's', round(float(s[i]), 2), 'zmin', Y.P[i][:, 2].min().round(2), 'zmax', Y.P[i][:, 2].max().round(2))
