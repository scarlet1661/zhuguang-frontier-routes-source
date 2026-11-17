# ART-WORLD-14 candidate-cut-channel-p0 (Claude, MAIN612): shared paths, the mother rock reader, the two cameras and the recipe constants.
# Frames: the mother rock row sits at the site origin with identity axes (assembly.json belt_mine/foundation574/rock00), so mesh-local UE cm =
# site cm. Raw FBX vertices are (y, x, z) of that frame.
import os, sys, json, math, hashlib
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
GAME = r'C:\Users\A\Documents\ChatGPT\游戏'; LAB = os.path.join(GAME, 'Starship-Unreal-Lab'); GA = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art'); W14 = os.path.join(GA, 'ART-WORLD-14-belt-environment-v1'); W11 = os.path.join(GA, 'ART-WORLD-11-belt-mine-worksite-v1')
R8 = os.path.join(W14, 'candidate-material-rebuild-p0'); T04 = os.path.join(GA, 'ART-WORLD-04-outer-belt-v1', 'candidate-material-p1', 'textures')
sys.path.insert(0, HERE); sys.path.insert(1, os.path.join(W14, 'source-material-rebuild-p0')); import k6_fbxio as K
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig'))
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-14-cut-channel-main612.json'); CON = jl(CONP); SRC = CON['mesh']['path']; assert sha(SRC) == CON['mesh']['sha256']
BIND = jl(CON['existingBinding']['path']); assert sha(CON['existingBinding']['path']) == CON['existingBinding']['sha256']; OLD_TINT = BIND['materialInstance']['scalars']['Tint (linear)']
RECIPE578 = jl(os.path.join(R8, 'data', 'material-recipe.json')); REP578 = jl(os.path.join(R8, 'reports', 'render-report.json')); SUN_SITE = np.array(REP578['sunSite'])
# ---- the recipe of this candidate (all lengths in mesh-local UE cm)
REC = {'layout': {'x0': -28800.0, 'y0': -16800.0, 'lx': 57600.0, 'ly': 33600.0},            # layout channels R, B: one copy over the whole cut terrace, clamped
       'fine': {'px': 4800.0, 'py': 1200.0},                                                 # fine channel G: tiles, 48 m along the cut, 12 m across
       'detail': {'uvMetresPerUnit': 16.0, 'DetailTiling': 16.0 / 3.0, 'SecondTiling': 16.0 / 7.5, 'SecondRotationDeg': RECIPE578['parameters']['SecondRotationDeg'], 'SecondOffset': RECIPE578['parameters']['SecondOffset'],
                  'SecondWeight': RECIPE578['parameters']['SecondWeight'], 'DetailNormal': RECIPE578['parameters']['DetailNormal'], 'SecondNormal': RECIPE578['parameters']['SecondNormal']},
       'LaneTone': 0.30, 'ScoreDarken': 0.35, 'DustDarken': 0.22, 'ScoreRough': 0.05, 'DustRough': 0.06, 'RoughClamp': [0.6, 0.98], 'cutAxis': '+X of the mesh (the approach chord)'}
def rock(path=SRC):
    """site cm triangles wound outward, per-corner UV0 and normals (site axes), slot per triangle"""
    g = [n for n in [n for n in K.read(path)['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]; ar = lambda nd: K.value(nd.props[0])
    VR = ar(g.one('Vertices')).reshape(-1, 3); IDX = ar(g.one('PolygonVertexIndex')).copy(); IDX[2::3] = -IDX[2::3] - 1; IDX = IDX.reshape(-1, 3)
    ln = g.one('LayerElementNormal'); NR = ar(ln.one('Normals')).reshape(-1, 3)[ar(ln.one('NormalsIndex'))].reshape(-1, 3, 3); lu = g.one('LayerElementUV'); UV = ar(lu.one('UV')).reshape(-1, 2)[ar(lu.one('UVIndex'))].reshape(-1, 3, 2)
    MAT = np.asarray(ar(g.one('LayerElementMaterial').one('Materials'))); SW = [1, 0, 2]; PU = VR[:, SW]; TR = PU[IDX]; NC = NR[:, :, SW]
    fn = np.cross(TR[:, 1] - TR[:, 0], TR[:, 2] - TR[:, 0]); o = np.einsum('ij,ij->i', fn, NC.mean(1)) > 0
    return PU[np.where(o[:, None], IDX, IDX[:, [0, 2, 1]])], np.where(o[:, None, None], UV, UV[:, [0, 2, 1]]), np.where(o[:, None, None], NC, NC[:, [0, 2, 1]]), MAT
def fbx_corners(path):
    """generic single-mesh FBX: UE-local cm triangles, normals, UV0, slot name per triangle"""
    d = K.read(path); o = [n for n in d['top'] if n.name == 'Objects'][0]; g = [x for x in o.kids if x.name == 'Geometry'][0]; ar = lambda nd: K.value(nd.props[0]); names = [K.value(x.props[1]).split(b'\x00')[0].decode() for x in o.kids if x.name == 'Material']
    VR = ar(g.one('Vertices')).reshape(-1, 3); IDX = ar(g.one('PolygonVertexIndex')).copy(); assert np.all(IDX[2::3] < 0); IDX[2::3] = -IDX[2::3] - 1; IDX = IDX.reshape(-1, 3)
    ln = g.one('LayerElementNormal'); NR = ar(ln.one('Normals')).reshape(-1, 3)[ar(ln.one('NormalsIndex'))].reshape(-1, 3, 3); lu = g.one('LayerElementUV'); UV = ar(lu.one('UV')).reshape(-1, 2)[ar(lu.one('UVIndex'))].reshape(-1, 3, 2)
    return VR[IDX][..., [1, 0, 2]], NR[..., [1, 0, 2]], UV, np.asarray(ar(g.one('LayerElementMaterial').one('Materials'))), names
def cameras():
    s6 = jl(os.path.join(LAB, 'Automation', 'Evidence', 'Scarp610', 'scope.json')); c = s6['cameras'][0]; assert c['view'] == 'near-exterior-after'; b = np.array(c['basis'])
    o6 = jl(os.path.join(LAB, 'Automation', 'Evidence', 'OreBin611', 'scope.json'))['camera']
    return {'near-exterior': {'eye': np.array(c['eyeCm']), 'fw': b[0], 'rt': b[1], 'up': b[2], 'fov': float(c['horizontalFov']), 'source': 'Scarp610/scope.json cameras[0] (site frame)'},
            'berth-wide': {'eye': np.array(o6['siteEyeCm']), 'fw': np.array(o6['siteForward']), 'rt': np.array(o6['siteRight']), 'up': np.array(o6['siteUp']), 'fov': float(o6['horizontalFov']), 'source': 'OreBin611/scope.json camera (site frame)'}}
def probe_samples():
    p = CON['camera']['path']; assert sha(p) == CON['camera']['sha256']
    for enc in ('utf-8-sig', 'utf-16'):
        try: return {s['file']: s for s in json.load(open(p, encoding=enc))['presentationMetrics']['samples']}
        except Exception as ex: last = ex
    raise last
def camera_check():
    """the probe receipt of the contract gives camera position / rotation in the ship (near) or site (berth) frame; show they are the poses used here"""
    S = probe_samples(); C = cameras(); P3 = lambda s: np.array([float(z.split('=')[1]) for z in s.split()]); out = {}
    def fwd(rot): p, y = math.radians(rot[0]), math.radians(rot[1]); return np.array([math.cos(p) * math.cos(y), math.cos(p) * math.sin(y), math.sin(p)])
    v = REP578['views']['near-exterior']; M = np.array(v['shipToSite']); ship = np.array(v['shipSiteCm']); s = S['near-exterior-before.png']; eye = ship + M @ P3(s['camera']); f = M @ fwd(P3(s['rotation']))
    out['near-exterior'] = {'eyeDifferenceCm': float(np.abs(eye - C['near-exterior']['eye']).max()), 'forwardDifference': float(np.abs(f - C['near-exterior']['fw']).max()), 'fov': s['fov'], 'via': 'ship-to-site of the MAIN578 render report (r11 receipt)'}
    s = S['berth-wide-before.png']; out['berth-wide'] = {'eyeDifferenceCm': float(np.abs(P3(s['camera']) - C['berth-wide']['eye']).max()), 'forwardDifference': float(np.abs(fwd(P3(s['rotation'])) - C['berth-wide']['fw']).max()), 'fov': s['fov'], 'via': 'the berth camera is already in site cm'}
    return out
def project(cam, P_site, w=1280, h=720):
    d = np.asarray(P_site) - cam['eye']; z = d @ cam['fw']; f = (w / 2) / math.tan(math.radians(cam['fov'] / 2)); return np.stack([w / 2 + f * (d @ cam['rt']) / z, h / 2 - f * (d @ cam['up']) / z], -1), z
if __name__ == '__main__': print(json.dumps(camera_check(), indent=1))
