# ART-SHIP-C03 candidate-p9-gear-material (Claude, MAIN472 dispatch): shared raw reader for the nine gear parts (Outer / Inner / Pad of Nose,
# MainLeft, MainRight in candidate-p1-mechanisms/fbx), the frozen pose matrices (m1.json, UE cm, row-major) and the leg axes.
import os, json
import numpy as np
import k6_fbxio as K
HERE = os.path.dirname(os.path.abspath(__file__)); SHIP = os.path.dirname(HERE); P1 = os.path.join(SHIP, 'candidate-p1-mechanisms')
GEARS = {'Nose': 'gear_nose', 'MainLeft': 'gear_main_left', 'MainRight': 'gear_main_right'}; PARTS = ('Outer', 'Inner', 'Pad')
SRC = {'SM_C03_Gear_%s_%s' % (g, p): os.path.join(P1, 'fbx', 'SM_C03_Gear_%s_%s.fbx' % (g, p)) for g in GEARS for p in PARTS}
DOORS = {'SM_C03_Gear_Nose_DoorA': os.path.join(SHIP, 'candidate-p1-mechanisms-r1', 'fbx', 'SM_C03_Gear_Nose_DoorA.fbx'), 'SM_C03_Gear_Nose_DoorB': os.path.join(SHIP, 'candidate-p1-mechanisms-r1', 'fbx', 'SM_C03_Gear_Nose_DoorB.fbx')}
DOORS.update({'SM_C03_Gear_%s_Door%s' % (g, d): os.path.join(P1, 'fbx', 'SM_C03_Gear_%s_Door%s.fbx' % (g, d)) for g in ('MainLeft', 'MainRight') for d in 'AB'})
HULL = os.path.join(SHIP, 'candidate-p4-windshield', 'fbx', 'SM_C03_Hull.fbx')
M1 = json.load(open(os.path.join(P1, 'data', 'm1.json'), encoding='utf-8'))
MIR = np.diag([1.0, -1.0, 1.0, 1.0])
def gear_of(name): return GEARS[name.split('_')[3]]
def ship_matrix(name, t):
    """frozen ship-space matrix of a gear part / door at normalised t ('0.00' deployed ... '1.00' stowed), UE cm"""
    return np.array(M1['gear'][gear_of(name)]['shipSpace'][name][t], float)
def raw_matrix(name, t): return MIR @ ship_matrix(name, t) @ MIR                       # the same motion in the raw FBX frame (x, -y, z)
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
    pcs = [p for p in M1['pieces'] if p['file'] == name]; pf = []
    for p in pcs: pf += [p['name']] * len(p['F'])
    assert len(pf) == len(ends), (name, len(pf), len(ends))
    lo = {p['name']: (np.array(p['V'], float) * [1, -1, 1]).min(0) for p in pcs}; hi = {p['name']: (np.array(p['V'], float) * [1, -1, 1]).max(0) for p in pcs}
    for f, (s, e) in enumerate(zip(starts, ends)):
        c = V[corner[s:e + 1]].mean(0); assert (c >= lo[pf[f]] - 0.05).all() and (c <= hi[pf[f]] + 0.05).all(), (name, f, pf[f])
    return {'name': name, 'doc': doc, 'V': V, 'corner': corner, 'starts': starts, 'ends': ends, 'NC': NC, 'slot': slot, 'slotOrder': sl, 'piece': pf, 'uv0': uv0, 'protected': np.zeros(len(ends), bool)}
def leg(name):
    """UE hinge, unit axis hinge -> deployed joint, tube data of the gear this part belongs to"""
    g = M1['gear'][gear_of(name)]; h = np.array(g['hingeUECm'], float); j = np.array(g['jointDeployedUECm'], float); return h, (j - h) / np.linalg.norm(j - h), g['tubes'], g['deployedContact']
