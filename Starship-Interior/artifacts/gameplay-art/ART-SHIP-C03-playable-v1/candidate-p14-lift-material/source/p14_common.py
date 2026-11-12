# ART-SHIP-C03 candidate-p14-lift-material (Claude): shared raw reader for the five locked cargo-lift parts, their frozen poses in the three
# loading states and the occluders used for visibility. Same reading as P8 / P9 / P13 (copied method, nothing imported from frozen packages).
#   sources (MAIN483 contract): Carriage = candidate-p2-lift-support-r1, Platform = staging-p0, RampFore / RampAft / RampGround = candidate-p1-mechanisms
#   poses: staging-p0 mechanisms.json cargo_lift partTransforms (t0 / tMid / t1) and cargo_door_aft; ramps = parent pose x m1.json liftRamps
#          localToParent ('0.00' upright / '1.00' down); the eight supports = candidate-p2-lift-support lift-support.json shipSpace ('0.000' / '0.500' / '1.000')
#   states (candidate-p1-mechanisms-r1 transfer-sequence.json): deck = step 2 (lift t0, fore / aft ramps down), extended = step 4 (lift 0.5, ramps up),
#          ground = step 6 (lift t1, ground ramp down, supports open). The aft cargo door is open (t1) in all three (step 2 allows t0 or t1: the open
#          door is the conservative case for "visible").
import os, json
import numpy as np
import k6_fbxio as K
HERE = os.path.dirname(os.path.abspath(__file__)); SHIP = os.path.dirname(HERE)
P = lambda *a: os.path.join(SHIP, *a)
SRC = {'SM_C03_CargoLift_Carriage': P('candidate-p2-lift-support-r1', 'fbx', 'SM_C03_CargoLift_Carriage.fbx'), 'SM_C03_CargoLift_Platform': P('staging-p0', 'fbx', 'SM_C03_CargoLift_Platform.fbx'),
       'SM_C03_CargoLift_RampFore': P('candidate-p1-mechanisms', 'fbx', 'SM_C03_CargoLift_RampFore.fbx'), 'SM_C03_CargoLift_RampAft': P('candidate-p1-mechanisms', 'fbx', 'SM_C03_CargoLift_RampAft.fbx'),
       'SM_C03_CargoLift_RampGround': P('candidate-p1-mechanisms', 'fbx', 'SM_C03_CargoLift_RampGround.fbx')}
SHA = {'SM_C03_CargoLift_Carriage': '9348172f95fa6cff63a3f58c617142210966cd52fc3a0409a0876dac561fb043', 'SM_C03_CargoLift_Platform': '673d9356b7fa1ab5e68c1baba5a41ba7d2f589e027c48500424e6d8ef393f006',
       'SM_C03_CargoLift_RampFore': '3e288dcf88a99d83681f16226558f53566de4c8111c41fab05eac2586882dc4f', 'SM_C03_CargoLift_RampAft': '3856ebb40cf6235bccd4bfb3622948dba902d87cc6951401843878962079d774',
       'SM_C03_CargoLift_RampGround': 'a323032c104af028fbe48a91509b5837f2df2eec9f7473fd3108b48fa96a2fea'}
OCC = {'SM_C03_Hull': P('candidate-p7-exterior-material', 'fbx', 'SM_C03_Hull.fbx'), 'SM_C03_Interior': P('candidate-p5-window-liner', 'fbx', 'SM_C03_Interior.fbx'), 'SM_C03_Deck': P('staging-p0', 'fbx', 'SM_C03_Deck.fbx')}
DOOR = ('SM_C03_CargoDoor_Aft', P('candidate-p7-exterior-material', 'fbx', 'SM_C03_CargoDoor_Aft.fbx'))
SUP = ['SM_C03_CargoLift_Support' + s for s in ('Arm1A', 'Arm1B', 'Arm2A', 'Arm2B', 'Mount', 'Rail', 'SliderBottom', 'SliderTop')]
SUPF = {n: P('candidate-p2-lift-support', 'fbx', n + '.fbx') for n in SUP}
MECH = {m['id']: m for m in json.load(open(P('staging-p0', 'data', 'mechanisms.json'), encoding='utf-8'))['mechanisms']}
M1 = json.load(open(P('candidate-p1-mechanisms', 'data', 'm1.json'), encoding='utf-8')); RAMPS = {r['file']: r for r in M1['liftRamps']['ramps'].values()}
LS = json.load(open(P('candidate-p2-lift-support', 'data', 'lift-support.json'), encoding='utf-8'))['parts']
STATES = {'deck': {'lift': 't0', 'sup': '0.000', 'ramp': {'SM_C03_CargoLift_RampFore': '1.00', 'SM_C03_CargoLift_RampAft': '1.00', 'SM_C03_CargoLift_RampGround': '0.00'}},
          'extended': {'lift': 'tMid', 'sup': '0.500', 'ramp': {'SM_C03_CargoLift_RampFore': '0.00', 'SM_C03_CargoLift_RampAft': '0.00', 'SM_C03_CargoLift_RampGround': '0.00'}},
          'ground': {'lift': 't1', 'sup': '1.000', 'ramp': {'SM_C03_CargoLift_RampFore': '0.00', 'SM_C03_CargoLift_RampAft': '0.00', 'SM_C03_CargoLift_RampGround': '1.00'}}}
MIR = np.diag([1.0, -1.0, 1.0, 1.0])
def ue_matrix(name, state):
    """frozen ship-space pose (UE cm, row-major, applied to the part as drawn) of a lift part, a support or the aft door in one of the three states"""
    st = STATES[state]
    if name in ('SM_C03_CargoLift_Carriage', 'SM_C03_CargoLift_Platform'): return np.array(MECH['cargo_lift']['partTransforms'][name][st['lift']], float)
    if name in RAMPS:
        par = RAMPS[name]['parent']; return np.array(MECH['cargo_lift']['partTransforms'][par][st['lift']], float) @ np.array(RAMPS[name]['localToParent'][st['ramp'][name]], float)
    if name in LS: return np.array(LS[name]['shipSpace'][st['sup']], float)
    if name == DOOR[0]: return np.array(MECH['cargo_door_aft']['partTransforms'][name]['t1'], float)
    raise KeyError(name)
def raw_matrix(name, state): return MIR @ ue_matrix(name, state) @ MIR
def slot_names(doc):
    top = {n.name: n for n in doc['top']}; objs = top['Objects']
    mats = {K.value(m.props[0]): K.value(m.props[1]).split(b'\x00')[0].decode() for m in objs.find('Material')}; mid = K.value(objs.find('Model')[0].props[0])
    return [mats[K.value(c.props[1])] for c in top['Connections'].find('C') if K.value(c.props[1]) in mats and K.value(c.props[2]) == mid]
def raw_mesh(path):
    doc = K.read(path); g = [n for n in doc['top'] if n.name == 'Objects'][0].one('Geometry')
    V = K.value(g.one('Vertices').props[0]).reshape(-1, 3); PVI = K.value(g.one('PolygonVertexIndex').props[0]); corner = np.where(PVI < 0, -PVI - 1, PVI); ends = np.where(PVI < 0)[0]; starts = np.r_[0, ends[:-1] + 1]
    return doc, g, V, corner, starts, ends
def pieces(name):
    """the design pieces of a part (UE cm) in face order, from the package that froze it"""
    if name == 'SM_C03_CargoLift_Carriage': src = json.load(open(P('candidate-p2-lift-support-r1', 'data', 'c2.json'), encoding='utf-8'))['pieces']
    elif name == 'SM_C03_CargoLift_Platform': src = json.load(open(P('staging-p0', 'data', 'layout.json'), encoding='utf-8'))['pieces']
    else: src = M1['pieces']
    return [p for p in src if p['file'] == name]
def load(name):
    doc, g, V, corner, starts, ends = raw_mesh(SRC[name])
    ln = g.one('LayerElementNormal'); NC = K.value(ln.one('Normals').props[0]).reshape(-1, 3)[K.value(ln.one('NormalsIndex').props[0])]
    lm = g.one('LayerElementMaterial'); mp = K.value(lm.one('MappingInformationType').props[0]); MI = K.value(lm.one('Materials').props[0])
    sl = slot_names(doc); slot = [sl[int(MI[0] if mp == b'AllSame' else MI[f])] for f in range(len(ends))]
    L = [k for k in g.kids if k.name == 'LayerElementUV' and K.value(k.one('Name').props[0]) == b'UVMap'][0]; uv0 = K.value(L.one('UV').props[0]).reshape(-1, 2)[K.value(L.one('UVIndex').props[0])]
    pcs = pieces(name); pf = []
    for p in pcs: pf += [p['name']] * len(p['F'])
    assert len(pf) == len(ends), (name, len(pf), len(ends))
    lo = {p['name']: (np.array(p['V'], float) * [1, -1, 1]).min(0) for p in pcs}; hi = {p['name']: (np.array(p['V'], float) * [1, -1, 1]).max(0) for p in pcs}
    for f, (s, e) in enumerate(zip(starts, ends)):
        c = V[corner[s:e + 1]].mean(0); assert (c >= np.minimum(lo[pf[f]], hi[pf[f]]) - 0.05).all() and (c <= np.maximum(lo[pf[f]], hi[pf[f]]) + 0.05).all(), (name, f, pf[f])
    return {'name': name, 'doc': doc, 'V': V, 'corner': corner, 'starts': starts, 'ends': ends, 'NC': NC, 'slot': slot, 'slotOrder': sl, 'piece': pf, 'uv0': uv0}
