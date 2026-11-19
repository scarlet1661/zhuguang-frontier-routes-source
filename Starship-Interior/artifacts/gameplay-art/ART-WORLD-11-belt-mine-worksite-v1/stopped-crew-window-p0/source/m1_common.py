# ART-WORLD-11 candidate-crew-module-p0 (Claude, MAIN616, contract ART-WORLD-11-crew-module-main616.json): shared paths, source readers, frames.
# Frames
#   S    "station165" metres of the two source OBJ files (the frame the shared service module was authored in); all new geometry is built here
#   raw  FBX vertex table, cm:  raw = (S - (120, -95, 30)) x 100   (no mirror: the winding is the same in S and raw)
#   UE   asset-local cm of the imported mesh:  UE = (raw.y, raw.x, raw.z)   (the convention of the WORLD-02 / WORLD-04 station files)
#   site belt_mine metres:  site = UE / 100 + (-82, 98, -2.15)  (row belt_mine/reuse00 of assembly.json: location (-8200, 9800, -215) cm, identity axes)
import os, sys, json, math, hashlib
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
GAME = r'C:\Users\A\Documents\ChatGPT\游戏'; LAB = os.path.join(GAME, 'Starship-Unreal-Lab'); EV = os.path.join(LAB, 'Automation', 'Evidence'); GA = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art')
W11 = os.path.join(GA, 'ART-WORLD-11-belt-mine-worksite-v1'); W14 = os.path.join(GA, 'ART-WORLD-14-belt-environment-v1'); W13 = os.path.join(GA, 'ART-WORLD-13-belt-mine-rocks-v1'); W02 = os.path.join(GA, 'ART-WORLD-02-near-stations-v1', 'staging-p1'); W04 = os.path.join(GA, 'ART-WORLD-04-outer-belt-v1', 'staging-p0')
sys.path.insert(0, HERE); sys.path.insert(1, os.path.join(W14, 'source-material-rebuild-p0')); import k6_fbxio as K
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); gp = lambda rel: os.path.join(GAME, *rel.replace('\\', '/').split('/')); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-11-crew-module-main616.json'); CON = jl(CONP); S_ = CON['sources']
for k_, v_ in S_.items():
    if k_ != 'assembly': assert sha(gp(v_['path'])) == v_['sha256'], k_     # MAIN681: assembly.json has moved on since MAIN616; the current file is used and its reuse00 row is re-checked
SLOTS = list(CON['materials']); assert SLOTS == ['MI_AGP006_HullPanel', 'MI_AGP006_StructureDark', 'MI_AGP006_WindowWarm', 'MI_W02_SignalRed']; HULL, DARK, WINDOW, RED = 0, 1, 2, 3
ORG = np.array([120.0, -95.0, 30.0]); ROW = [r for r in jl(gp(S_['assembly']['path']))['pieces'] if r['id'] == CON['siteRow']][0]; assert ROW['xAxisUe'] == [1.0, 0.0, 0.0] and ROW['yAxisUe'] == [0.0, 1.0, 0.0] and ROW['scale'] == 1.0; LOC = np.array(ROW['locationUeCm']) / 100.0
s2raw = lambda p: (np.asarray(p, float) - ORG) * 100.0; raw2s = lambda p: np.asarray(p, float) / 100.0 + ORG
s2site = lambda p: (np.asarray(p, float) - ORG)[..., [1, 0, 2]] + LOC; sdir2site = lambda d: np.asarray(d, float)[..., [1, 0, 2]]
AXIS_Y, AXIS_Z = -95.0, 40.0                                   # the tank axis runs along S x through (y, z) = (-95, 40); the tank end that looks at the berth is at x = 88, the body end wall at x = 98
ar = lambda nd: K.value(nd.props[0])
def geometry(doc): return [n for n in [n for n in doc['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]
def read_obj(path):
    """vertices and, per triangle in file order, (vertex ids, group, slot name)"""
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
    """one triangle mesh of an FBX written by the station exporter (or by m1_build): raw tables and per-corner layers"""
    def __init__(self, path):
        self.path = path; self.doc = K.read(path); g = self.g = geometry(self.doc); self.VR = ar(g.one('Vertices')).reshape(-1, 3); P = ar(g.one('PolygonVertexIndex')).copy(); assert np.all(P[2::3] < 0); P[2::3] = -P[2::3] - 1; self.TRI = P.reshape(-1, 3)
        ln = g.one('LayerElementNormal'); self.NT = ar(ln.one('Normals')).reshape(-1, 3); self.NI = ar(ln.one('NormalsIndex')).reshape(-1, 3); lu = g.one('LayerElementUV'); self.UT = ar(lu.one('UV')).reshape(-1, 2); self.UI = ar(lu.one('UVIndex')).reshape(-1, 3)
        self.TAN = ar(g.one('LayerElementTangent').one('Tangents')).reshape(-1, 3, 3); self.BIN = ar(g.one('LayerElementBinormal').one('Binormals')).reshape(-1, 3, 3); self.MAT = np.asarray(ar(g.one('LayerElementMaterial').one('Materials'))); self.SMO = np.asarray(ar(g.one('LayerElementSmoothing').one('Smoothing'))); self.EDG = np.asarray(ar(g.one('Edges')))
        self.P = raw2s(self.VR[self.TRI]); self.N = self.NT[self.NI]; self.UV = self.UT[self.UI]                       # per corner: position (S metres), normal, UV0
        objs = [n for n in self.doc['top'] if n.name == 'Objects'][0].kids; self.slots = [K.value(n.props[1]).split(b'\x00')[0].decode() for n in objs if n.name == 'Material']; self.model = [K.value(n.props[1]).split(b'\x00')[0].decode() for n in objs if n.name == 'Model'][0]
def source(lod):
    """the shared service module LOD of the contract with the element name of every triangle (the OBJ g order equals the FBX polygon order)"""
    M = Mesh(gp(S_['fbx%d' % lod]['path'])); V, F = read_obj(gp(S_['obj%d' % lod]['path'])); assert len(F) == len(M.TRI) and np.abs(np.array([V[f] for f, g_, m in F]) - M.P).max() < 1e-4 and all(SLOTS[M.MAT[i]] == F[i][2] for i in range(len(F))) and M.slots == SLOTS
    M.group = [g_ for f, g_, m in F]; return M
def berth_camera():
    """the berth-wide pose of the contract captures (equal to OreBin611/scope.json camera): eye in site metres, basis in site axes"""
    o6 = jl(os.path.join(EV, 'OreBin611', 'scope.json'))['camera']; cap = [s for s in jl(os.path.join(EV, 'CutFace616', 'service-lod', '720', 'captures.json'))['samples'] if s['file'] == 'berth-wide.png'][0]
    P3 = lambda s: np.array([float(z.split('=')[1]) for z in s.split()]); assert np.abs(P3(cap['siteCameraCm']) - np.array(o6['siteEyeCm'])).max() < 0.01 and cap['fov'] == o6['horizontalFov'] and cap['rotation'].startswith('P=-13.900670 Y=135.000000')
    return {'eye': np.array(o6['siteEyeCm']) / 100.0, 'fw': np.array(o6['siteForward']), 'rt': np.array(o6['siteRight']), 'up': np.array(o6['siteUp']), 'fov': float(o6['horizontalFov'])}
def project(cam, P, w=1280, h=720):
    d = np.asarray(P) - cam['eye']; z = d @ cam['fw']; f = (w / 2) / math.tan(math.radians(cam['fov'] / 2)); return np.stack([w / 2 + f * (d @ cam['rt']) / z, h / 2 - f * (d @ cam['up']) / z], -1), z
