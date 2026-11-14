# ART-SHIP-C03 candidate-p17-cockpit-detail (Claude, MAIN510): shared paths, contract locks, raw reader of the frozen P16 SM_C03_Interior, and the
# flat swatches of the frozen P8 atlas reused by the new faces (no new texture, no new material instance, no new slot).
import os, json, hashlib
import numpy as np
import k6_fbxio as K
HERE = os.path.dirname(os.path.abspath(__file__)); SHIP = os.path.dirname(HERE)
GAME = os.path.abspath(os.path.join(SHIP, '..', '..', '..', '..'))
LAB = os.path.join(GAME, 'Starship-Unreal-Lab'); P8 = os.path.join(SHIP, 'candidate-p8-interior-material'); P16 = os.path.join(SHIP, 'candidate-p16-coldchain-detail')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8'))
CONTRACT = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-SHIP-C03-cockpit-detail-main510.json'); CONTRACT_SHA = '5c81f3f0fc87573af6e3909c0f1b96193133c41eec5c59ca42893932522fcd7e'   # read 2026-11-14 13:14
assert sha(CONTRACT) == CONTRACT_SHA, 'MAIN510 contract changed: read it again'
CT = jl(CONTRACT); assert CT['task'] == 'MAIN510' and CT['netAddedLOD0Limit'] == 3000
for k in ('source', 'proposal', 'partMap'): assert sha(CT[k]['path']) == CT[k]['sha256'], k
assert sha(os.path.join(P16, 'SHA256SUMS.txt')) == '2e8360fb6e9de3986199321a60ad4acba11aebba57b0618eed0c457def4379e1', 'P16 must stay frozen'
assert sha(os.path.join(P8, 'SHA256SUMS.txt')) == 'a940ab58fe019fe6f80643555c0b21d04bd5ae06a58f6cc21b84492155f6ee5b', 'P8 must stay frozen'
SRC = CT['source']['path']; MESH = 'SM_C03_Interior'; EDITABLE = set(CT['editablePieces']); SCREENS = CT['screenProtection']['pieces']
PM = jl(CT['partMap']['path'])['meshes'][MESH]; PROP = jl(CT['proposal']['path'])
P16FR = jl(os.path.join(P16, 'reports', 'fbx-report.json'))['meshes'][MESH]['pieces']          # P16 face ranges of every piece (piece order kept)
BL = jl(jl(os.path.join(P16, 'manifest.json'))['baseline']['path'])                                 # Detail509 baseline (screens, camera, markers)
TEXDIR = os.path.join(P8, 'textures'); ATLAS = 2048
SWATCH = {'riser': (780, 1991, 8), 'metal': (1223, 1604, 21), 'pad': (949, 1917, 24), 'seat': (1684, 1867, 5), 'deck': (1439, 1279, 28)}   # (row, col, uniform half size), P8 atlas
SWATCH_TOL = 3; DENSITY = 0.04
NEW_SLOT = 'mat_0028'                                                                 # console and seat were on mat_0028; the rebuilt supports move from the shared screen slot to it
def slot_names(doc):
    top = {n.name: n for n in doc['top']}; objs = top['Objects']
    mats = {K.value(m.props[0]): K.value(m.props[1]).split(b'\x00')[0].decode() for m in objs.find('Material')}; mid = K.value(objs.find('Model')[0].props[0])
    return [mats[K.value(c.props[1])] for c in top['Connections'].find('C') if K.value(c.props[1]) in mats and K.value(c.props[2]) == mid]
def uvlayer(g, name): return [k for k in g.kids if k.name == 'LayerElementUV' and K.value(k.one('Name').props[0]) == name][0]
def load(path=None):
    doc = K.read(path or SRC); g = [n for n in doc['top'] if n.name == 'Objects'][0].one('Geometry')
    V = K.value(g.one('Vertices').props[0]).reshape(-1, 3); PVI = K.value(g.one('PolygonVertexIndex').props[0]); corner = np.where(PVI < 0, -PVI - 1, PVI)
    ends = np.where(PVI < 0)[0]; starts = np.r_[0, ends[:-1] + 1]
    ln = g.one('LayerElementNormal'); NC = K.value(ln.one('Normals').props[0]).reshape(-1, 3)[K.value(ln.one('NormalsIndex').props[0])]
    MI = K.value(g.one('LayerElementMaterial').one('Materials').props[0]); U0 = uvlayer(g, b'UVMap'); U1 = uvlayer(g, b'UV1')
    uv0 = K.value(U0.one('UV').props[0]).reshape(-1, 2)[K.value(U0.one('UVIndex').props[0])]; uv1 = K.value(U1.one('UV').props[0]).reshape(-1, 2)[K.value(U1.one('UVIndex').props[0])]
    pf = None
    if path is None:
        pf = [None] * len(ends)
        for p, r in P16FR.items():
            for f in range(r['new']['faceStart'], r['new']['faceStart'] + r['new']['faceCount']): pf[f] = p
        assert None not in pf
    return {'doc': doc, 'g': g, 'V': V, 'corner': corner, 'starts': starts, 'ends': ends, 'NC': NC, 'uv0': uv0, 'uv1': uv1, 'mat': MI, 'slots': slot_names(doc), 'piece': pf}
def textures():
    from PIL import Image
    rd = lambda f: np.asarray(Image.open(os.path.join(TEXDIR, f)).convert('RGB')).astype(int)
    return rd('T_C03_Interior_BC.png'), rd('T_C03_Interior_N.png'), rd('T_C03_Interior_ORM.png')
def swatch_check(BC, N, O):
    rep = {}
    for k, (r, c, h) in SWATCH.items():
        X = np.concatenate([BC, N, O], -1)[r - h:r + h + 1, c - h:c + h + 1]; dev = int(np.abs(X - X[h, h]).max()); ok = bool(dev <= SWATCH_TOL and X[..., 6].min() >= 252)
        rep[k] = {'centre': [r, c], 'uniformHalfSize': h, 'BC': X[h, h, :3].tolist(), 'ORM': X[h, h, 6:].tolist(), 'maxDeviation': dev, 'uniform': ok}; assert ok, (k, dev)
    return rep
def uv_of(role, P, n):
    r, c, h = SWATCH[role]; P = np.array(P, float); cen = P.mean(0); t1 = P[1] - P[0]; t1 /= np.linalg.norm(t1); t2 = np.cross(n, t1); t2 /= np.linalg.norm(t2)
    du = (P - cen) @ t1 * DENSITY; dv = (P - cen) @ t2 * DENSITY
    return np.c_[(c + 0.5 + du) / ATLAS, 1.0 - (r + 0.5 + dv) / ATLAS], float(max(np.abs(du).max(), np.abs(dv).max()))
def uv1_of(Praw, nraw):
    ax = int(np.argmax(np.abs(nraw))); keep = [a for a in range(3) if a != ax]; return np.array(Praw, float)[:, keep] / 100.0
