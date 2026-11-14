# ART-SHIP-C03 candidate-p18-hull-nozzles (Claude, MAIN511): paths, contract locks and the raw reader of the installed P7 hull (UE frame helpers).
import os, json, hashlib
import numpy as np
import k6_fbxio as K
HERE = os.path.dirname(os.path.abspath(__file__)); SHIP = os.path.dirname(HERE)
GAME = os.path.abspath(os.path.join(SHIP, '..', '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8'))
CONTRACT = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-SHIP-C03-hull-nozzles-main511.json'); CONTRACT_SHA = 'a57894723d8938da884b0f53bbd02105ecc6aeab8d33544e45ec44503366d43c'   # read 2026-11-14 13:45
assert sha(CONTRACT) == CONTRACT_SHA, 'MAIN511 contract changed: read it again'
CT = jl(CONTRACT); assert CT['task'] == 'MAIN511' and CT['mesh'] == 'SM_C03_Hull' and CT['stageNetAddedLOD0Limit'] == 8000
for k in ('source', 'proposal', 'partMap'): assert sha(CT[k]['path']) == CT[k]['sha256'], k
FROZEN = {'candidate-p7-exterior-material': 'e8c6a4ea0fa2cf99c0f73e234f90a3bb99dad27ab1e2798db67b9988e52678f9', 'candidate-p7-exterior-material-r1': '0d70de1fe62391683968e54674f89f7dfafb25622be7d22c92f31fa6a45f776a',
          'candidate-p16-coldchain-detail': '2e8360fb6e9de3986199321a60ad4acba11aebba57b0618eed0c457def4379e1', 'candidate-p17-cockpit-detail': '88d641170eeb4eb32c9e57a63c43667334a7175339f186fe0272f2634b172e82'}
for k, v in FROZEN.items(): assert sha(os.path.join(SHIP, k, 'SHA256SUMS.txt')) == v, k + ' must stay frozen'
SRC = CT['source']['path']; MESH = 'SM_C03_Hull'; EDITABLE = set(CT['editablePieces']); PROTECTED = set(CT['protectedPieces'])
TEX = {'BC': os.path.join(SHIP, 'candidate-p7-exterior-material-r1', 'textures', 'T_C03_Exterior_BC.png'), 'ORM': os.path.join(SHIP, 'candidate-p7-exterior-material-r1', 'textures', 'T_C03_Exterior_ORM.png'),
       'N': os.path.join(SHIP, 'candidate-p7-exterior-material', 'textures', 'T_C03_Exterior_N.png')}            # the installed set: P7-r1 BC / ORM + P7 normal
PIECES = jl(CT['partMap']['path'])['hullPieces']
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
        pf = []
        for p in PIECES: pf += [p['name']] * len(p['F'])
        assert len(pf) == len(ends), (len(pf), len(ends))
    return {'doc': doc, 'g': g, 'V': V, 'corner': corner, 'starts': starts, 'ends': ends, 'NC': NC, 'uv0': uv0, 'uv1': uv1, 'mat': MI, 'slots': slot_names(doc), 'piece': pf}
UE = lambda a: np.asarray(a, float) * [1, -1, 1]
def outward(P):
    """outward area vector of a polygon given in UE coordinates (raw counter-clockwise becomes UE clockwise after the mirror). Pass UE points only."""
    a = np.zeros(3)
    for i in range(len(P)): a += np.cross(P[i], P[(i + 1) % len(P)])
    return -a / 2
def uv1_of(Praw, nraw):
    ax = int(np.argmax(np.abs(nraw))); keep = [a for a in range(3) if a != ax]; return np.array(Praw, float)[:, keep] / 100.0
