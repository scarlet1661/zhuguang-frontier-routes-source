# ART-WORLD-14 mouth rim (Claude, MAIN619): shared paths, the installed mother rock reader, the far-approach camera of the ordinary-client capture.
# Frames: raw FBX vertices of the mother rock are (y, x, z) of the site in cm; everything here is site METRES (+X = approach side, +Y = north).
import os, sys, json, math, hashlib
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
GAME = r'C:\Users\A\Documents\ChatGPT\游戏'; LAB = os.path.join(GAME, 'Starship-Unreal-Lab'); EV = os.path.join(LAB, 'Automation', 'Evidence'); GA = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art'); W14 = os.path.join(GA, 'ART-WORLD-14-belt-environment-v1')
sys.path.insert(0, HERE); sys.path.insert(1, os.path.join(W14, 'source-material-rebuild-p0')); import k6_fbxio as K
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
SRC = os.path.join(EV, 'RockStation613', 'author-p0', 'launch-channel', 'SM_W14_MotherRock.fbx')        # the mother rock of desktop MAIN615 / MAIN618 (14272 triangles)
SAMP = os.path.join(EV, 'Approach619', 'rim', 'samples.json'); SAMPLES = jl(SAMP); CAPTURE = SAMPLES['source']; assert sha(CAPTURE) == SAMPLES['sha256']
ar = lambda nd: K.value(nd.props[0]); site = lambda raw: np.asarray(raw)[..., [1, 0, 2]] / 100.0; sdir = lambda raw: np.asarray(raw)[..., [1, 0, 2]]
def geometry(doc): return [n for n in [n for n in doc['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]
class Rock:
    def __init__(self, path):
        self.path = path; self.doc = K.read(path); g = self.g = geometry(self.doc); self.VR = ar(g.one('Vertices')).reshape(-1, 3); P = ar(g.one('PolygonVertexIndex')).copy(); assert np.all(P[2::3] < 0); P[2::3] = -P[2::3] - 1; self.TRI = P.reshape(-1, 3)
        ln = g.one('LayerElementNormal'); self.NT = ar(ln.one('Normals')).reshape(-1, 3); self.NI = ar(ln.one('NormalsIndex')).reshape(-1, 3); lu = g.one('LayerElementUV'); self.UT = ar(lu.one('UV')).reshape(-1, 2); self.UI = ar(lu.one('UVIndex')).reshape(-1, 3)
        self.TAN = ar(g.one('LayerElementTangent').one('Tangents')).reshape(-1, 3, 3); self.BIN = ar(g.one('LayerElementBinormal').one('Binormals')).reshape(-1, 3, 3); self.MAT = np.asarray(ar(g.one('LayerElementMaterial').one('Materials'))); self.SMO = np.asarray(ar(g.one('LayerElementSmoothing').one('Smoothing'))); self.EDG = np.asarray(ar(g.one('Edges')))
        self.V = site(self.VR); self.P = self.V[self.TRI]; self.CN = sdir(self.NT[self.NI]); self.CN = self.CN / np.linalg.norm(self.CN, axis=-1, keepdims=True)                          # per corner: site position, stored shading normal (site axes)
        c = np.cross(self.P[:, 1] - self.P[:, 0], self.P[:, 2] - self.P[:, 0]); self.area = np.linalg.norm(c, axis=1) / 2; g_ = c / np.linalg.norm(c, axis=1)[:, None]; sg = np.sign(np.einsum('ij,ij->i', g_, self.CN.sum(1))); sg[sg == 0] = 1; self.FN = g_ * sg[:, None]      # outward face normal
        e = np.stack([np.linalg.norm(self.P[:, (j + 1) % 3] - self.P[:, j], axis=1) for j in range(3)], 1); self.longest = e.max(1); self.altitude = 2 * self.area / self.longest
def axes(p, y, r):
    """UE rotator (pitch, yaw, roll in degrees) -> rows = world directions of the rotated frame's X (forward), Y (right), Z (up)"""
    p, y, r = (math.radians(a) for a in (p, y, r)); cp, sp, cy, sy, cr, sr_ = math.cos(p), math.sin(p), math.cos(y), math.sin(y), math.cos(r), math.sin(r)
    return np.array([[cp * cy, cp * sy, sp], [sr_ * sp * cy - cr * sy, sr_ * sp * sy + cr * cy, -sr_ * cp], [-(cr * sp * cy + sr_ * sy), cy * sr_ - cr * sp * sy, cr * cp]])
def far_camera():
    """the far-approach pose of the capture: eye in site metres, basis in site axes (world rotator of the camera expressed in the frame of the site root)"""
    c = SAMPLES['camera']; P3 = lambda s: np.array([float(z.split('=')[1]) for z in s.split()]); rot = [float(x) for x in c['siteRoot'].split('|')[1].split(',')]; A = axes(*rot); R = axes(*P3(c['rotation']))
    return {'eye': P3(c['siteCameraCm']) / 100.0, 'fw': A @ R[0], 'rt': A @ R[1], 'up': A @ R[2], 'fov': float(c['fov'])}
SUN = np.array([0.8882, -0.1774, 0.4238]); SUN = SUN / np.linalg.norm(SUN)                                # direction towards the star in site axes (the sun-aligned capture of MAIN614; the site keeps its attitude)
def project(cam, P, w=1280, h=720):
    d = np.asarray(P) - cam['eye']; z = d @ cam['fw']; f = (w / 2) / math.tan(math.radians(cam['fov'] / 2)); return np.stack([w / 2 + f * (d @ cam['rt']) / z, h / 2 - f * (d @ cam['up']) / z], -1), z
if __name__ == '__main__':
    R = Rock(SRC); cam = far_camera(); print('source', sha(SRC)[:12], 'tris', len(R.TRI), 'eye', cam['eye'].round(2), 'fw', cam['fw'].round(4), 'up', cam['up'].round(4)); worst = 0.0
    nb = jl(os.path.join(EV, 'Foundation574', 'native-camera-basis.json'))['views'][1]; print('Foundation574 far view keys', list(nb.keys())[:8])
    for k, s in SAMPLES['triangles'].items():
        px = np.array([float(x) for x in k.split(',')]); q, z = project(cam, np.array(s['xyz'])); i = s['index']; worst = max(worst, float(np.abs(q - px).max()))
        print('  px %-8s tri %5d  projects to %s  dist %.0f  altitude %.2f / %.2f  longest %.2f / %.2f  slot %d  facing eye %+.2f  n.sun %+.2f' % (k, i, q.round(1), z, R.altitude[i], s['triangleAltitudeM'], R.longest[i], s['longestEdgeM'], R.MAT[i], float(R.FN[i] @ (cam['eye'] - R.P[i].mean(0)) / np.linalg.norm(cam['eye'] - R.P[i].mean(0))), float(R.FN[i] @ SUN)))
    print('worst pixel offset of the sample points', round(worst, 2))
