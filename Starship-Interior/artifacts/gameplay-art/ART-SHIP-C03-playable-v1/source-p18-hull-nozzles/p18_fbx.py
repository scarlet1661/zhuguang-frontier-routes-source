# ART-SHIP-C03 candidate-p18-hull-nozzles (Claude, MAIN511): the one changed FBX (SM_C03_Hull), NOT re-exported.
# Source = the installed P7 hull (P4 geometry + P7 UV0). Only the geometry arrays are rewritten; the faces of the seven rebuilt pieces are replaced in
# place; every other face (incl. the whole loft, windows, brows, radiators, louvres, door frames) keeps its source corner data value for value.
# UV0 of a new face = the exact affine UV map of its source face (P7 UV0 is affine per face, residual < 1e-4 texel), applied to the corner projected
# onto the source plane: 'front' = the piece's front cap, 'side' = the drum side face of the same angular sector, 'plane' = the single cap face.
# So the new faces sample the P7 / P7-r1 painting of the very surface they replace. Slot = the source piece's slot. UV1 = the source rule.
# Usage: python p18_fbx.py <work dir>
import sys, os, json, hashlib, collections, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE)
import k6_fbxio as K, p18_common as C, p18_geo as G
WORK = sys.argv[1]; os.makedirs(os.path.join(WORK, 'fbx'), exist_ok=True)
S = G.S; doc = S['doc']; assert K.write_bytes(doc) == doc['bytes']
GEO, DATA = G.build()
def encode(faces):
    def uniq(rows):
        tab, idx = {}, []
        for r in rows: k = tuple(float(x) for x in r); idx.append(tab.setdefault(k, len(tab)))
        return np.array(list(tab.keys()), float), np.array(idx, np.int32)
    Vt, vi = uniq(np.concatenate([f[0] for f in faces])); pvi = vi.copy(); ends = np.cumsum([len(f[0]) for f in faces]) - 1; pvi[ends] = -pvi[ends] - 1
    seen = set(); edges = []; s = 0
    for f in faces:
        n = len(f[0])
        for i in range(n):
            a, b = int(vi[s + i]), int(vi[s + (i + 1) % n]); k = (min(a, b), max(a, b))
            if k not in seen: seen.add(k); edges.append(s + i)
        s += n
    Nt, ni = uniq(np.concatenate([f[1] for f in faces])); U0t, u0i = uniq(np.concatenate([f[2] for f in faces])); U1t, u1i = uniq(np.concatenate([f[3] for f in faces]))
    return {'V': Vt, 'PVI': pvi, 'E': np.array(edges, np.int32), 'N': Nt, 'NI': ni, 'U0': U0t, 'U0I': u0i, 'U1': U1t, 'U1I': u1i, 'M': np.array([f[4] for f in faces], np.int32)}
old = [(S['V'][S['corner'][np.arange(a, b + 1)]], S['NC'][np.arange(a, b + 1)], S['uv0'][np.arange(a, b + 1)], S['uv1'][np.arange(a, b + 1)], int(S['mat'][f])) for f, (a, b) in enumerate(zip(S['starts'], S['ends']))]
# ---------------------------------------------------------------- source-face UV maps
def plane_map(f):
    P = C.UE(old[f][0]); uv = old[f][2]; n = C.outward(P); n /= np.linalg.norm(n); t1 = P[1] - P[0]; t1 /= np.linalg.norm(t1); t2 = np.cross(n, t1); o = P[0]
    A = np.c_[(P - o) @ t1, (P - o) @ t2, np.ones(len(P))]; X, *_ = np.linalg.lstsq(A, uv, rcond=None); res = float(np.abs(A @ X - uv).max() * 2048)
    return {'o': o, 't1': t1, 't2': t2, 'X': X, 'res': res, 'slot': old[f][4], 'n': n, 'c': P.mean(0)}
MAPS = {}; RES = 0.0
for p in C.EDITABLE:
    fs = G.piece_faces(p); slots = {old[f][4] for f in fs}
    if p.startswith('hull_shell'): continue
    assert len(slots) == 1, (p, slots)
    MAPS[p] = [plane_map(f) for f in fs]; RES = max(RES, max(m['res'] for m in MAPS[p]))
assert RES < 1e-2, RES
AX = {'nozzle_left': DATA['nozzle_left']['centreYZ'], 'nozzle_lip_left': DATA['nozzle_left']['centreYZ'], 'nozzle_right': DATA['nozzle_right']['centreYZ'], 'nozzle_lip_right': DATA['nozzle_right']['centreYZ'], 'aux_exhaust': DATA['aux_exhaust']['centreYZ']}
def source_for(nf):
    ms = MAPS[nf['piece']]; c = np.mean(nf['P'], axis=0)
    if nf['uvsrc'] == 'plane': assert len(ms) == 1; return ms[0]
    caps = [m for m in ms if abs(m['n'][0]) > 0.999]
    if nf['uvsrc'] == 'front': return min(caps, key=lambda m: m['c'][0])
    cy, cz = AX[nf['piece']]; a = math.atan2(c[2] - cz, c[1] - cy)
    sides = [m for m in ms if abs(m['n'][0]) < 0.5]; return min(sides, key=lambda m: abs(math.remainder(math.atan2(m['c'][2] - cz, m['c'][1] - cy) - a, 2 * math.pi)))
def new_face(nf, slots):
    P = np.array(nf['P'], float); N = np.array(nf['N'], float); m = source_for(nf)
    q = P - np.outer((P - m['o']) @ m['n'], m['n']); uv = np.c_[(q - m['o']) @ m['t1'], (q - m['o']) @ m['t2'], np.ones(len(P))] @ m['X']
    Pr = (P * [1, -1, 1])[::-1]; Nr = (N * [1, -1, 1])[::-1]; a = np.zeros(3)                                       # UE -> raw (x, -y, z), order reversed by the mirror
    for i in range(len(Pr)): a += np.cross(Pr[i], Pr[(i + 1) % len(Pr)])
    assert np.linalg.norm(a) > 1e-9 and ((Nr @ (a / np.linalg.norm(a))) > 0.2).all(), (nf['piece'], nf['part'])            # raw counter-clockwise about the outward normal; corner normals agree
    return (Pr, Nr, uv[::-1], C.uv1_of(Pr, a), m['slot']), m
bypiece = collections.OrderedDict()
for nf in GEO: assert nf['piece'] in C.EDITABLE, nf['piece']; bypiece.setdefault(nf['piece'], []).append(nf)
faces, ranges, keep = [], collections.OrderedDict(), []
for p in dict.fromkeys(S['piece']):
    fidx = [f for f in range(len(old)) if S['piece'][f] == p]; f0 = len(faces)
    if p in bypiece:
        new = sorted(bypiece.pop(p), key=lambda nf: nf['part']); parts = collections.OrderedDict(); groups = collections.OrderedDict()
        for nf in new:
            fc, m = new_face(nf, S['slots']); groups.setdefault(nf['part'], []).append(len(faces)); faces.append(fc); parts[nf['part']] = parts.get(nf['part'], 0) + len(nf['P']) - 2
        ranges[p] = {'old': {'faceStart': fidx[0], 'faceCount': len(fidx), 'triangles': sum(len(old[f][0]) - 2 for f in fidx), 'slot': S['slots'][old[fidx[0]][4]]},
                     'new': {'faceStart': f0, 'faceCount': len(new), 'triangles': sum(len(nf['P']) - 2 for nf in new), 'slot': S['slots'][old[fidx[0]][4]]}, 'parts': parts, 'partFaces': {k: [v[0], v[-1]] for k, v in groups.items()}}
    else:
        for f in fidx: faces.append(old[f]); keep.append((f, len(faces) - 1))
        ranges[p] = {'kept': True, 'old': {'faceStart': fidx[0], 'faceCount': len(fidx)}, 'new': {'faceStart': f0, 'faceCount': len(fidx)}, 'editableButUnchanged': p in C.EDITABLE}
assert not bypiece
ENC = encode(faces); new = {'version': doc['version'], 'top': [K.clone(n) for n in doc['top']], 'footId': doc['footId']}; g = [n for n in new['top'] if n.name == 'Objects'][0].one('Geometry')
def put(node, t, a): node.props[0] = K.array(t, np.asarray(a).reshape(-1))
put(g.one('Vertices'), 'd', ENC['V']); put(g.one('PolygonVertexIndex'), 'i', ENC['PVI']); put(g.one('Edges'), 'i', ENC['E'])
ln = g.one('LayerElementNormal'); put(ln.one('Normals'), 'd', ENC['N']); put(ln.one('NormalsIndex'), 'i', ENC['NI'])
for nm_, k in ((b'UVMap', 'U0'), (b'UV1', 'U1')): L = C.uvlayer(g, nm_); put(L.one('UV'), 'd', ENC[k]); put(L.one('UVIndex'), 'i', ENC[k + 'I'])
put(g.one('LayerElementMaterial').one('Materials'), 'i', ENC['M'])
out = K.write_bytes(new); dst = os.path.join(WORK, 'fbx', C.MESH + '.fbx'); open(dst, 'wb').write(out)
A = K.read(dst); pa = dict(K.walk(doc['top'])); pb = dict(K.walk(A['top'])); assert list(pa) == list(pb)
diff = sorted(p for p in pa if pa[p].props != pb[p].props)
assert all(p.startswith('Objects[0]/Geometry[0]/') and p.rsplit('/', 1)[1].split('[')[0] in ('Vertices', 'PolygonVertexIndex', 'Edges', 'Normals', 'NormalsIndex', 'UV', 'UVIndex', 'Materials') for p in diff), diff
R = C.load(dst); back = [(R['V'][R['corner'][np.arange(a, b + 1)]], R['NC'][np.arange(a, b + 1)], R['uv0'][np.arange(a, b + 1)], R['uv1'][np.arange(a, b + 1)], int(R['mat'][f])) for f, (a, b) in enumerate(zip(R['starts'], R['ends']))]
assert len(back) == len(faces)
for f, (a_, b_) in enumerate(zip(back, faces)):
    for i in range(4): assert np.array_equal(a_[i], b_[i]), (f, i)
for f, nf in keep:
    for i in range(4): assert np.array_equal(back[nf][i], old[f][i]), f
    assert back[nf][4] == old[f][4]
tri0 = sum(len(f[0]) - 2 for f in old); tri1 = sum(len(f[0]) - 2 for f in faces)
REP = {'mesh': C.MESH, 'source': C.SRC, 'sourceSha256': hashlib.sha256(doc['bytes']).hexdigest(), 'sha256': hashlib.sha256(out).hexdigest(), 'bytes': len(out), 'faces': [len(old), len(faces)], 'triangles': [tri0, tri1],
       'netTriangles': tri1 - tri0, 'slots': S['slots'], 'changedNodes': diff, 'unchangedNodes': len(pa) - len(diff), 'keptFacesValueEqual': len(keep), 'uvSourceAffineResidualTexel': RES, 'pieces': ranges, 'data': json.loads(json.dumps(DATA, default=float))}
assert REP['netTriangles'] <= C.CT['stageNetAddedLOD0Limit'] and REP['netTriangles'] + C.CT['priorCandidateNet'] <= C.CT['totalGoalNetAddedLOD0Limit']
json.dump(REP, open(os.path.join(WORK, 'fbx-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('P18_FBX', REP['sha256'][:12], 'tris', REP['triangles'], 'net', REP['netTriangles'], 'kept', len(keep), 'uvres', RES)
