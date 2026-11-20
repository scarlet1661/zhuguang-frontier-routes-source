# MAIN700 (Claude): shared reader / camera for the installed foreground mother rock (Foreground660 SM_MineRock_Foreground.fbx) and the MAIN698
# approach-near capture. Raw FBX vertices are (y, x, z) of the site in cm (as the MAIN619 reader); site metres here.
import os, sys, json, math, hashlib
import numpy as np
sys.dont_write_bytecode = True
GAME = r'C:\Users\A\Documents\ChatGPT\游戏'; LAB = os.path.join(GAME, 'Starship-Unreal-Lab'); EV = os.path.join(LAB, 'Automation', 'Evidence'); GA = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art')
sys.path.insert(1, os.path.join(GA, 'ART-WORLD-14-belt-environment-v1', 'source-material-rebuild-p0')); import k6_fbxio as K
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig'))
SRC = os.path.join(EV, 'Foreground660', 'SM_MineRock_Foreground.fbx'); SCOPE = jl(os.path.join(EV, 'LeftFace699', 'face-scope.json'))
PHOTO = os.path.join(EV, 'Access698', 'normal', 'shipping', '720', 'mine', 'approach-near.png')
ar = lambda nd: K.value(nd.props[0]); site = lambda raw: np.asarray(raw)[..., [1, 0, 2]] / 100.0; sdir = lambda raw: np.asarray(raw)[..., [1, 0, 2]]
def geometry(doc): return [n for n in [n for n in doc['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]
class Rock:
    def __init__(self, path=SRC):
        self.doc = K.read(path); g = self.g = geometry(self.doc); self.VR = ar(g.one('Vertices')).reshape(-1, 3); P = ar(g.one('PolygonVertexIndex')).copy(); assert np.all(P[2::3] < 0); P[2::3] = -P[2::3] - 1; self.TRI = P.reshape(-1, 3)
        ln = g.one('LayerElementNormal'); self.NT = ar(ln.one('Normals')).reshape(-1, 3); self.NI = ar(ln.one('NormalsIndex')).reshape(-1, 3); lu = g.one('LayerElementUV'); self.UT = ar(lu.one('UV')).reshape(-1, 2); self.UI = ar(lu.one('UVIndex')).reshape(-1, 3)
        self.MAT = np.asarray(ar(g.one('LayerElementMaterial').one('Materials')))
        self.V = site(self.VR); self.P = self.V[self.TRI]; self.CN = sdir(self.NT[self.NI]); self.CN = self.CN / np.linalg.norm(self.CN, axis=-1, keepdims=True)
        c = np.cross(self.P[:, 1] - self.P[:, 0], self.P[:, 2] - self.P[:, 0]); self.area = np.linalg.norm(c, axis=1) / 2; g_ = c / np.linalg.norm(c, axis=1)[:, None]; sg = np.sign(np.einsum('ij,ij->i', g_, self.CN.sum(1))); sg[sg == 0] = 1; self.FN = g_ * sg[:, None]
def axes(p, y, r):
    p, y, r = (math.radians(a) for a in (p, y, r)); cp, sp, cy, sy, cr, sr_ = math.cos(p), math.sin(p), math.cos(y), math.sin(y), math.cos(r), math.sin(r)
    return np.array([[cp * cy, cp * sy, sp], [sr_ * sp * cy - cr * sy, sr_ * sp * sy + cr * cy, -sr_ * cp], [-(cr * sp * cy + sr_ * sy), cy * sr_ - cr * sp * sy, cr * cp]])
def near_camera():
    P3 = lambda s: np.array([float(z.split('=')[1]) for z in s.split()])
    c = {'siteCameraCm': 'X=73424.705 Y=-607.231 Z=716.554', 'rotation': 'P=-9.090279 Y=172.913969 R=0.000000', 'siteRoot': '-69189.933694,-1370.492547,-1031.475346|0.853928,1.134748,0.008456|1.000000,1.000000,1.000000', 'fov': 52}
    rot = [float(x) for x in c['siteRoot'].split('|')[1].split(',')]; A = axes(*rot); R = axes(*P3(c['rotation']))
    return {'eye': P3(c['siteCameraCm']) / 100.0, 'fw': A @ R[0], 'rt': A @ R[1], 'up': A @ R[2], 'fov': 52.0}
SUN = np.array([0.8882, -0.1774, 0.4238]); SUN = SUN / np.linalg.norm(SUN)
def project(cam, P, w=1280, h=720):
    d = np.asarray(P) - cam['eye']; z = d @ cam['fw']; f = (w / 2) / math.tan(math.radians(cam['fov'] / 2)); return np.stack([w / 2 + f * (d @ cam['rt']) / z, h / 2 - f * (d @ cam['up']) / z], -1), z
if __name__ == '__main__':
    assert sha(SRC) == SCOPE['sha256']; R = Rock(); cam = near_camera(); E = np.array(SCOPE['editableFaces'])
    print('tris', len(R.TRI), 'eye', cam['eye'].round(2), 'fw', cam['fw'].round(4))
    q, z = project(cam, R.P[E].mean(1)); print('scoped centroids px x', q[:, 0].min().round(1), q[:, 0].max().round(1), 'y', q[:, 1].min().round(1), q[:, 1].max().round(1), 'depth', z.min().round(1), z.max().round(1))
    view = -cam['fw']; print('sun-view angle deg', round(math.degrees(math.acos(float(SUN @ view))), 1))
    fn = R.FN[E]; print('n.sun p10/50/90', np.percentile(fn @ SUN, [10, 50, 90]).round(3), 'n.view', np.percentile(fn @ view, [10, 50, 90]).round(3))
    print('mean normal', (fn * R.area[E][:, None]).sum(0).round(2) / np.linalg.norm((fn * R.area[E][:, None]).sum(0)), 'area m2', R.area[E].sum().round(0), 'materials', np.unique(R.MAT[E]))
    f = 640 / math.tan(math.radians(26)); print('px per m at depth', (f / z.min()).round(2), (f / z.max()).round(2))
