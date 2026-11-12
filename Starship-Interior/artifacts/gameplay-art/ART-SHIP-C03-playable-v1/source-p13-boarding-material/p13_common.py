# ART-SHIP-C03 candidate-p13-boarding-material (Claude): shared raw reader for the two locked stair parts (staging-p0 SM_C03_AirlockStair and
# SM_C03_AirlockStair_Lower), their frozen mechanism matrices (staging-p0 mechanisms.json airlock_stair, UE cm row-major, t0 stowed / t1 deployed)
# and the occluders used for visibility. Same reading as P8 / P9.
import os, json
import numpy as np
import k6_fbxio as K
HERE = os.path.dirname(os.path.abspath(__file__)); SHIP = os.path.dirname(HERE)
SRC = {'SM_C03_AirlockStair': os.path.join(SHIP, 'staging-p0', 'fbx', 'SM_C03_AirlockStair.fbx'), 'SM_C03_AirlockStair_Lower': os.path.join(SHIP, 'staging-p0', 'fbx', 'SM_C03_AirlockStair_Lower.fbx')}
OCC = {'SM_C03_Hull': os.path.join(SHIP, 'candidate-p7-exterior-material', 'fbx', 'SM_C03_Hull.fbx'), 'SM_C03_Interior': os.path.join(SHIP, 'candidate-p5-window-liner', 'fbx', 'SM_C03_Interior.fbx'),
       'SM_C03_Deck': os.path.join(SHIP, 'staging-p0', 'fbx', 'SM_C03_Deck.fbx')}
L0 = json.load(open(os.path.join(SHIP, 'staging-p0', 'data', 'layout.json'), encoding='utf-8'))
MECH = [m for m in json.load(open(os.path.join(SHIP, 'staging-p0', 'data', 'mechanisms.json'), encoding='utf-8'))['mechanisms'] if m['id'] == 'airlock_stair'][0]
MIR = np.diag([1.0, -1.0, 1.0, 1.0])
def ue_matrix(name, state):
    """frozen pose of a stair part: 't0' stowed (= as drawn) or 't1' deployed, UE cm, applied to UE points of the part as drawn"""
    return np.array(MECH['partTransforms'][name][state], float)
def raw_matrix(name, state): return MIR @ ue_matrix(name, state) @ MIR
def slot_names(doc):
    top = {n.name: n for n in doc['top']}; objs = top['Objects']
    mats = {K.value(m.props[0]): K.value(m.props[1]).split(b'\x00')[0].decode() for m in objs.find('Material')}; mid = K.value(objs.find('Model')[0].props[0])
    return [mats[K.value(c.props[1])] for c in top['Connections'].find('C') if K.value(c.props[1]) in mats and K.value(c.props[2]) == mid]
def raw_mesh(path):
    doc = K.read(path); g = [n for n in doc['top'] if n.name == 'Objects'][0].one('Geometry')
    V = K.value(g.one('Vertices').props[0]).reshape(-1, 3); PVI = K.value(g.one('PolygonVertexIndex').props[0]); corner = np.where(PVI < 0, -PVI - 1, PVI); ends = np.where(PVI < 0)[0]; starts = np.r_[0, ends[:-1] + 1]
    return doc, g, V, corner, starts, ends
def load(name):
    doc, g, V, corner, starts, ends = raw_mesh(SRC[name])
    ln = g.one('LayerElementNormal'); NC = K.value(ln.one('Normals').props[0]).reshape(-1, 3)[K.value(ln.one('NormalsIndex').props[0])]
    lm = g.one('LayerElementMaterial'); mp = K.value(lm.one('MappingInformationType').props[0]); MI = K.value(lm.one('Materials').props[0])
    sl = slot_names(doc); slot = [sl[int(MI[0] if mp == b'AllSame' else MI[f])] for f in range(len(ends))]
    L = [k for k in g.kids if k.name == 'LayerElementUV' and K.value(k.one('Name').props[0]) == b'UVMap'][0]; uv0 = K.value(L.one('UV').props[0]).reshape(-1, 2)[K.value(L.one('UVIndex').props[0])]
    pcs = [p for p in L0['pieces'] if p['file'] == name]; pf = []
    for p in pcs: pf += [p['name']] * len(p['F'])
    assert len(pf) == len(ends), (name, len(pf), len(ends))
    lo = {p['name']: (np.array(p['V'], float) * [1, -1, 1]).min(0) for p in pcs}; hi = {p['name']: (np.array(p['V'], float) * [1, -1, 1]).max(0) for p in pcs}
    for f, (s, e) in enumerate(zip(starts, ends)):
        c = V[corner[s:e + 1]].mean(0); assert (c >= lo[pf[f]] - 0.05).all() and (c <= hi[pf[f]] + 0.05).all(), (name, f, pf[f])
    return {'name': name, 'doc': doc, 'V': V, 'corner': corner, 'starts': starts, 'ends': ends, 'NC': NC, 'slot': slot, 'slotOrder': sl, 'piece': pf, 'uv0': uv0, 'protected': np.zeros(len(ends), bool)}
