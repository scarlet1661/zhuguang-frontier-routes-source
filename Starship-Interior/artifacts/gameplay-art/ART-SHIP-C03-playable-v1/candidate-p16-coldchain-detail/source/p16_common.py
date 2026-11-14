# ART-SHIP-C03 candidate-p16-coldchain-detail (Claude, MAIN509): shared paths, contract / baseline locks, raw reader of the installed P8 sources,
# and the flat swatches of the frozen P8 atlas T_C03_Interior_* that the new faces reuse (no new texture, no new material instance).
import os, json, hashlib
import numpy as np
import k6_fbxio as K
HERE = os.path.dirname(os.path.abspath(__file__)); SHIP = os.path.dirname(HERE)
GAME = os.path.abspath(os.path.join(SHIP, '..', '..', '..', '..'))                 # ...\游戏
LAB = os.path.join(GAME, 'Starship-Unreal-Lab'); P8 = os.path.join(SHIP, 'candidate-p8-interior-material')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8'))
CONTRACT = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-SHIP-C03-coldchain-detail-main509.json'); CT = jl(CONTRACT)
CONTRACT_SHA = 'bb977746cfa012c1a1fa4211bb40587c3b9564c47bde71afa558f955a5c7160c'    # read 2026-11-14 00:09
assert sha(CONTRACT) == CONTRACT_SHA, 'MAIN509 contract changed: read it again'
assert CT['task'] == 'MAIN509' and CT['stageNetAddedLOD0Limit'] == 8000 and CT['material']['maxNewPrivateInstances'] == 4
BASE = CT['baseline']['path']; assert sha(BASE) == CT['baseline']['sha256'], 'Detail509 baseline changed'; BL = jl(BASE)
assert sha(os.path.join(P8, 'SHA256SUMS.txt')) == 'a940ab58fe019fe6f80643555c0b21d04bd5ae06a58f6cc21b84492155f6ee5b', 'P8 must stay frozen'
SRC = {k: v['path'] for k, v in CT['sourceMeshes'].items()}
for k, v in CT['sourceMeshes'].items(): assert sha(v['path']) == v['sha256'], k
EDITABLE = set(CT['editableInteriorPieces']) | {'cooling_a_cabinet', 'cooling_a_service_panel', 'cooling_b_cabinet', 'cooling_b_service_panel'}
TEXDIR = os.path.join(P8, 'textures'); ATLAS = 2048
# flat swatches in the frozen P8 atlas: centre texel (row, col) and the half size (texels) over which BC, N and ORM are uniform (verified by swatch_check)
SWATCH = {'equip': (1716, 1778, 19), 'bay': (1893, 2024, 22), 'baypanel': (217, 244, 12), 'metal': (1223, 1604, 21), 'pad': (949, 1917, 24), 'deck': (1439, 1279, 28)}
SWATCH_TOL = 3                                                                       # max channel deviation (of 255) inside a swatch square, AO >= 252
DENSITY = 0.04                                                                       # texel per cm, one value for every new face (no per-face stretch)
SLOTS = {'SM_C03_Cooling_A': {'cooling_a_cabinet': 'mat_0028', 'cooling_a_service_panel': 'mat_0003'}, 'SM_C03_Cooling_B': {'cooling_b_cabinet': 'mat_0028', 'cooling_b_service_panel': 'mat_0003'}}
def slot_for(mesh, piece): return SLOTS[mesh][piece] if mesh in SLOTS else 'mat_0004'      # all cold_ pieces were on mat_0004 (checked by fbx step)
def pieces_of(name):
    if name == 'SM_C03_Interior': return jl(os.path.join(SHIP, 'candidate-p5-window-liner', 'data', 'p5.json'))['interiorPieces']
    return [p for p in jl(os.path.join(SHIP, 'staging-p0', 'data', 'layout.json'))['pieces'] if p['file'] == name]
def slot_names(doc):
    top = {n.name: n for n in doc['top']}; objs = top['Objects']
    mats = {K.value(m.props[0]): K.value(m.props[1]).split(b'\x00')[0].decode() for m in objs.find('Material')}; mid = K.value(objs.find('Model')[0].props[0])
    return [mats[K.value(c.props[1])] for c in top['Connections'].find('C') if K.value(c.props[1]) in mats and K.value(c.props[2]) == mid]
def uvlayer(g, name): return [k for k in g.kids if k.name == 'LayerElementUV' and K.value(k.one('Name').props[0]) == name][0]
def load(name, path=None):
    """per-corner view of one FBX: raw positions, normals, UV0, UV1, per-face slot index and original piece name (piece order = p5 / layout order)"""
    doc = K.read(path or SRC[name]); g = [n for n in doc['top'] if n.name == 'Objects'][0].one('Geometry')
    V = K.value(g.one('Vertices').props[0]).reshape(-1, 3); PVI = K.value(g.one('PolygonVertexIndex').props[0]); corner = np.where(PVI < 0, -PVI - 1, PVI)
    ends = np.where(PVI < 0)[0]; starts = np.r_[0, ends[:-1] + 1]
    ln = g.one('LayerElementNormal'); NC = K.value(ln.one('Normals').props[0]).reshape(-1, 3)[K.value(ln.one('NormalsIndex').props[0])]
    lm = g.one('LayerElementMaterial'); MI = K.value(lm.one('Materials').props[0])
    U0 = uvlayer(g, b'UVMap'); U1 = uvlayer(g, b'UV1')
    uv0 = K.value(U0.one('UV').props[0]).reshape(-1, 2)[K.value(U0.one('UVIndex').props[0])]; uv1 = K.value(U1.one('UV').props[0]).reshape(-1, 2)[K.value(U1.one('UVIndex').props[0])]
    pf = []
    if path is None:                                                                 # source files: piece of every face from the frozen piece lists
        for p in pieces_of(name): pf += [p['name']] * len(p['F'])
        assert len(pf) == len(ends), (name, len(pf), len(ends))
    return {'name': name, 'doc': doc, 'g': g, 'V': V, 'corner': corner, 'starts': starts, 'ends': ends, 'NC': NC, 'uv0': uv0, 'uv1': uv1, 'mat': MI, 'slots': slot_names(doc), 'piece': pf, 'edges': K.value(g.one('Edges').props[0])}
def textures():
    from PIL import Image
    rd = lambda f: np.asarray(Image.open(os.path.join(TEXDIR, f)).convert('RGB')).astype(int)
    return rd('T_C03_Interior_BC.png'), rd('T_C03_Interior_N.png'), rd('T_C03_Interior_ORM.png')
def swatch_check(BC, N, O):
    rep = {}
    for k, (r, c, h) in SWATCH.items():
        X = np.concatenate([BC, N, O], -1)[r - h:r + h + 1, c - h:c + h + 1]; dev = int(np.abs(X - X[h, h]).max()); ok = bool(dev <= SWATCH_TOL and X[..., 6].min() >= 252)
        rep[k] = {'centre': [r, c], 'uniformHalfSize': h, 'BC': X[h, h, :3].tolist(), 'N': X[h, h, 3:6].tolist(), 'ORM': X[h, h, 6:].tolist(), 'maxDeviation': dev, 'uniform': ok}
        assert ok, (k, dev)
    return rep
def uv_of(role, P, n):
    """UV0 for one new face: planar, one global density, centred on its swatch; returns (uv per corner, max texel offset)"""
    r, c, h = SWATCH[role]; P = np.array(P, float); cen = P.mean(0); t1 = P[1] - P[0]; t1 /= np.linalg.norm(t1); t2 = np.cross(n, t1); t2 /= np.linalg.norm(t2)
    du = (P - cen) @ t1 * DENSITY; dv = (P - cen) @ t2 * DENSITY; col = c + 0.5 + du; row = r + 0.5 + dv
    return np.c_[col / ATLAS, 1.0 - row / ATLAS], float(max(np.abs(du).max(), np.abs(dv).max()))
def uv1_of(Praw, nraw):
    """UV1 rule of the source files (measured): drop the dominant axis of the raw normal, keep the other two raw axes in order, metres"""
    ax = int(np.argmax(np.abs(nraw))); keep = [a for a in range(3) if a != ax]; return np.array(Praw, float)[:, keep] / 100.0
