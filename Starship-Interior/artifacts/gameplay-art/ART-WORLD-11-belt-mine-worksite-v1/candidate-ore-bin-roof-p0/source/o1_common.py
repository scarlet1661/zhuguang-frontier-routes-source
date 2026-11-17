# ART-WORLD-11 candidate-ore-bin-roof-p0 (Claude, MAIN611): shared reader of the installed ore bin FBX, the roof pyramid and the berth camera.
# Frames: raw FBX vertices are (y, x, z) of the piece in UE cm (scope.json localAxes); everything below works in piece-local UE cm unless it
# says raw. The roof is a 12-sided pyramid: rim vertices at radius 1010, z 2800, azimuth 30 deg x j; apex (0, 0, 3160). Sector k lies between
# azimuth 30k and 30k + 30 and is one planar facet.
import os, sys, json, math, hashlib
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
GAME = r'C:\Users\A\Documents\ChatGPT\游戏'; LAB = os.path.join(GAME, 'Starship-Unreal-Lab'); W11 = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art', 'ART-WORLD-11-belt-mine-worksite-v1')
sys.path.insert(0, HERE); sys.path.insert(1, os.path.join(W11, 'candidate-main-p0', 'source')); import k6_fbxio as K
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig'))
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-11-ore-bin-roof-main611.json'); CON = jl(CONP); SCOPE = jl(CON['scopeEvidence']['path']); SRC = CON['baseline']['path']
assert sha(SRC) == CON['baseline']['sha256'] and sha(CON['scopeEvidence']['path']) == CON['scopeEvidence']['sha256']
ROOF = list(CON['geometry']['allowedFaces0Based']); RIM_Z, APEX_Z, RIM_R = float(SCOPE['rimLocalZcm']), float(SCOPE['apexLocalZcm']), float(SCOPE['localRoofRadiusCm'])
G = (APEX_Z - RIM_Z) / (RIM_R * math.cos(math.radians(15.0)))                         # fall of a facet per cm along its own mid line
N_PAGE = 2048.0; LAY = jl(os.path.join(W11, 'candidate-main-p0', 'source', 'm1_layout.json'))
ue = lambda a: np.asarray(a)[..., [1, 0, 2]]                                         # raw <-> UE (its own inverse); also for directions
ar = lambda nd: K.value(nd.props[0])
def geometry(doc): return [n for n in [n for n in doc['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]
def slots(doc): return [K.value(x.props[1]).split(b'\x00')[0].decode() for x in [n for n in doc['top'] if n.name == 'Objects'][0].kids if x.name == 'Material']
class Bin:
    def __init__(self, path):
        self.doc = K.read(path); g = self.g = geometry(self.doc); self.VR = ar(g.one('Vertices')).reshape(-1, 3); self.PVI = ar(g.one('PolygonVertexIndex')); assert np.all(self.PVI[2::3] < 0)
        c = self.PVI.copy(); c[2::3] = -c[2::3] - 1; self.TRI = c.reshape(-1, 3); ln = g.one('LayerElementNormal'); self.NT = ar(ln.one('Normals')).reshape(-1, 3); self.NI = ar(ln.one('NormalsIndex')).reshape(-1, 3)
        lu = g.one('LayerElementUV'); self.UT = ar(lu.one('UV')).reshape(-1, 2); self.UI = ar(lu.one('UVIndex')).reshape(-1, 3); self.TAN = ar(g.one('LayerElementTangent').one('Tangents')).reshape(-1, 3, 3); self.BIN = ar(g.one('LayerElementBinormal').one('Binormals')).reshape(-1, 3, 3)
        self.MAT = np.asarray(ar(g.one('LayerElementMaterial').one('Materials'))); self.SMO = np.asarray(ar(g.one('LayerElementSmoothing').one('Smoothing'))); self.EDG = np.asarray(ar(g.one('Edges'))); self.slots = slots(self.doc)
    def corners(self): return ue(self.VR[self.TRI]), ue(self.NT[self.NI]), self.UT[self.UI]                 # UE positions, UE normals, UV per corner
def sector_of(p): return int((math.degrees(math.atan2(p[1], p[0])) % 360.0) // 30.0) % 12
def h_facet(k, p): f = math.radians(30.0 * k + 15.0); return APEX_Z - G * (p[0] * math.cos(f) + p[1] * math.sin(f))
def h_roof(p): return min(h_facet(k, p) for k in range(12))                                                 # the pyramid is the lower envelope of its 12 facet planes
def px(col, row): return np.array([col / N_PAGE, 1.0 - row / N_PAGE])
def camera():
    c = SCOPE['camera']; return np.array(c['siteEyeCm']), np.array(c['siteForward']), np.array(c['siteRight']), np.array(c['siteUp']), float(c['horizontalFov'])
def project(P_site, w=1280, h=720):
    eye, fw, rt, up, fov = camera(); d = np.asarray(P_site) - eye; z = d @ fw; f = (w / 2) / math.tan(math.radians(fov / 2)); return np.stack([w / 2 + f * (d @ rt) / z, h / 2 - f * (d @ up) / z], -1), z
ROWS = {r['id']: r for r in SCOPE['rows']}
def place(P, row): Rm = np.array([row['xAxisUe'], row['yAxisUe'], row['zAxisUe']]).T; return np.asarray(P) @ Rm.T * row.get('scale', 1.0) + np.array(row['locationUeCm'])
SUN_SITE = np.array(jl(os.path.join(W11, '..', 'ART-WORLD-14-belt-environment-v1', 'candidate-material-rebuild-p0', 'reports', 'render-report.json'))['sunSite'])
