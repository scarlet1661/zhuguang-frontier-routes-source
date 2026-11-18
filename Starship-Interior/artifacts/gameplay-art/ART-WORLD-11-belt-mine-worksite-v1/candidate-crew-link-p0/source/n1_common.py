# ART-WORLD-11 candidate-crew-link-p0 (Claude, MAIN617, contract ART-WORLD-11-crew-link-main617.json): shared paths, source readers, frames.
# Frames of the dark link (row belt_mine/reuse03, shared mesh SM_W02_Meadow_HangarLink)
#   raw   FBX vertex table, cm
#   UE    asset-local cm of the imported mesh:  UE = (raw.y, raw.x, raw.z)   (the convention of the WORLD-02 station files)
#   site  belt_mine metres:  site = UE / 100 rotated by the row axes + (-58, 76, 1)  =  (-raw.x / 100 - 58, raw.y / 100 + 76, raw.z / 100 + 1)
#         This map mirrors (site x = -raw x), so a triangle that is counter-clockwise from outside in site axes is clockwise in raw: new faces
#         are wound in RAW against their raw normal, as the source mesh is.
#   S     "station165" metres of the source OBJ:  S = raw / 100 + SORG  (UV0 of the source = box projection of S at 4 m per unit)
import os, sys, json, math, hashlib
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
GAME = r'C:\Users\A\Documents\ChatGPT\游戏'; LAB = os.path.join(GAME, 'Starship-Unreal-Lab'); EV = os.path.join(LAB, 'Automation', 'Evidence'); GA = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art')
W11 = os.path.join(GA, 'ART-WORLD-11-belt-mine-worksite-v1'); W14 = os.path.join(GA, 'ART-WORLD-14-belt-environment-v1'); W13 = os.path.join(GA, 'ART-WORLD-13-belt-mine-rocks-v1'); W02 = os.path.join(GA, 'ART-WORLD-02-near-stations-v1', 'staging-p1'); W04 = os.path.join(GA, 'ART-WORLD-04-outer-belt-v1', 'staging-p0')
sys.path.insert(0, HERE); sys.path.insert(1, os.path.join(W14, 'source-material-rebuild-p0')); import k6_fbxio as K
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); gp = lambda rel: os.path.join(GAME, *rel.replace('\\', '/').split('/')); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-11-crew-link-main617.json'); CON = jl(CONP); S_ = CON['sources']
for k_, v_ in S_.items(): assert sha(gp(v_['path'])) == v_['sha256'], k_
ASM = jl(gp(S_['assembly']['path'])); ROW = [r for r in ASM['pieces'] if r['id'] == CON['row']][0]; MODROW = [r for r in ASM['pieces'] if r['id'] == 'belt_mine/reuse00'][0]
assert ROW['xAxisUe'] == [0.0, 1.0, 0.0] and ROW['yAxisUe'] == [-1.0, 0.0, 0.0] and ROW['zAxisUe'] == [0.0, 0.0, 1.0] and ROW['scale'] == 1.0 and ROW['locationUeCm'] == [-5800.0, 7600.0, 100.0]; LOC = np.array(ROW['locationUeCm']) / 100.0
raw2site = lambda p: np.stack([-np.asarray(p, float)[..., 0] / 100.0 + LOC[0], np.asarray(p, float)[..., 1] / 100.0 + LOC[1], np.asarray(p, float)[..., 2] / 100.0 + LOC[2]], -1)
site2raw = lambda p: np.stack([-(np.asarray(p, float)[..., 0] - LOC[0]) * 100.0, (np.asarray(p, float)[..., 1] - LOC[1]) * 100.0, (np.asarray(p, float)[..., 2] - LOC[2]) * 100.0], -1)
dir2raw = lambda d: np.asarray(d, float) * np.array([-1.0, 1.0, 1.0])                       # directions: site -> raw (and back)
WALL_X, WALL_Y, DECK_TOP = -68.0, 76.0, -2.05                 # east wall of the crew module body, its south end wall, top of the north deck (site metres)
ar = lambda nd: K.value(nd.props[0])
def geometry(doc): return [n for n in [n for n in doc['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]
def read_obj(path):
    V = []; F = []; cur = None; mtl = None
    for l in open(path, encoding='utf-8'):
        p = l.split()
        if not p: continue
        if p[0] == 'v': V.append([float(x) for x in p[1:4]])
        elif p[0] == 'g': cur = p[1]
        elif p[0] == 'usemtl': mtl = p[1]
        elif p[0] == 'f': assert len(p) == 4; F.append(([int(x.split('/')[0]) - 1 for x in p[1:]], cur, mtl))
    return np.array(V), F
class Mesh:
    """one triangle mesh of an FBX written by the station exporter (or by n1_build): raw tables and per-corner layers"""
    def __init__(self, path):
        self.path = path; self.doc = K.read(path); g = self.g = geometry(self.doc); self.VR = ar(g.one('Vertices')).reshape(-1, 3); P = ar(g.one('PolygonVertexIndex')).copy(); assert np.all(P[2::3] < 0); P[2::3] = -P[2::3] - 1; self.TRI = P.reshape(-1, 3)
        ln = g.one('LayerElementNormal'); self.NT = ar(ln.one('Normals')).reshape(-1, 3); self.NI = ar(ln.one('NormalsIndex')).reshape(-1, 3); lu = g.one('LayerElementUV'); self.UT = ar(lu.one('UV')).reshape(-1, 2); self.UI = ar(lu.one('UVIndex')).reshape(-1, 3)
        self.TAN = ar(g.one('LayerElementTangent').one('Tangents')).reshape(-1, 3, 3); self.BIN = ar(g.one('LayerElementBinormal').one('Binormals')).reshape(-1, 3, 3); self.MAT = np.asarray(ar(g.one('LayerElementMaterial').one('Materials'))); self.SMO = np.asarray(ar(g.one('LayerElementSmoothing').one('Smoothing'))); self.EDG = np.asarray(ar(g.one('Edges')))
        self.R = self.VR[self.TRI]; self.N = self.NT[self.NI]; self.UV = self.UT[self.UI]                               # per corner: raw position, normal, UV0
        objs = [n for n in self.doc['top'] if n.name == 'Objects'][0].kids; self.slots = [K.value(n.props[1]).split(b'\x00')[0].decode() for n in objs if n.name == 'Material']; self.model = [K.value(n.props[1]).split(b'\x00')[0].decode() for n in objs if n.name == 'Model'][0]
def source():
    """the shared link LOD2 of the contract with the element name of every triangle (the OBJ g order equals the FBX polygon order), and SORG"""
    M = Mesh(gp(S_['truss']['path'])); V, F = read_obj(gp(S_['elements']['path'])); assert len(F) == len(M.TRI); O = np.array([V[f] for f, g_, m in F]); org = (O - M.R / 100.0).reshape(-1, 3); M.SORG = org.mean(0).round(3); assert np.abs(org - M.SORG).max() < 1e-3
    assert all(M.slots[M.MAT[i]] == F[i][2] for i in range(len(F))); M.group = [g_ for f, g_, m in F]; return M
def read_tris(path):
    """triangles (n, 3, 3) in UE asset metres, slot per triangle, [(material name, diffuse colour)]; polygons are fan-triangulated"""
    d = K.read(path); objs = [n for n in d['top'] if n.name == 'Objects'][0].kids; g = [x for x in objs if x.name == 'Geometry'][0]
    V = ar(g.one('Vertices')).reshape(-1, 3); P = np.asarray(ar(g.one('PolygonVertexIndex'))); ends = np.where(P < 0)[0]; starts = np.r_[0, ends[:-1] + 1]; c = np.where(P < 0, -P - 1, P); T = []; pol = []
    for k, (s, e) in enumerate(zip(starts, ends)):
        for j in range(s + 1, e): T.append([c[s], c[j], c[j + 1]]); pol.append(k)
    lm = g.one('LayerElementMaterial'); M = np.asarray(ar(lm.one('Materials'))) if lm is not None else np.zeros(1, int); M = M[np.array(pol)] if len(M) == len(ends) else np.zeros(len(T), int); mats = []
    for n in [x for x in objs if x.name == 'Material']:
        col = (0.5, 0.5, 0.5)
        for pr in n.one('Properties70').kids:
            if K.value(pr.props[0]) == b'DiffuseColor': col = tuple(float(K.value(x)) for x in pr.props[4:7])
        mats.append((K.value(n.props[1]).split(b'\x00')[0].decode(), col))
    return V[np.array(T)][:, :, [1, 0, 2]] / 100.0, M, mats or [('none', (0.5, 0.5, 0.5))]
def place(row, T): Rm = np.array([row['xAxisUe'], row['yAxisUe'], row['zAxisUe']]).T; return (T.reshape(-1, 3) @ Rm.T * row.get('scale', 1.0) + np.array(row['locationUeCm']) / 100.0).reshape(-1, 3, 3)
def berth_camera():
    """the berth-wide pose of the engineering captures (equal to OreBin611/scope.json camera): eye in site metres, basis in site axes"""
    o6 = jl(os.path.join(EV, 'OreBin611', 'scope.json'))['camera']; return {'eye': np.array(o6['siteEyeCm']) / 100.0, 'fw': np.array(o6['siteForward']), 'rt': np.array(o6['siteRight']), 'up': np.array(o6['siteUp']), 'fov': float(o6['horizontalFov'])}
def project(cam, P, w=1280, h=720):
    d = np.asarray(P) - cam['eye']; z = d @ cam['fw']; f = (w / 2) / math.tan(math.radians(cam['fov'] / 2)); return np.stack([w / 2 + f * (d @ cam['rt']) / z, h / 2 - f * (d @ cam['up']) / z], -1), z
