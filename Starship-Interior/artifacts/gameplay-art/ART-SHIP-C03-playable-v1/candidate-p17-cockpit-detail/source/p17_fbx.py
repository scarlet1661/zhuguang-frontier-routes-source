# ART-SHIP-C03 candidate-p17-cockpit-detail (Claude, MAIN510): step 2 - the one changed FBX (SM_C03_Interior), NOT re-exported.
# Source = the frozen P16 Interior. Only the geometry arrays are rewritten; every other node keeps its source bytes. The faces of the six editable
# pieces are replaced in place by the p17_geo faces of the same piece; every other face (incl. the P16 cold-chain area, the 18 screen-box faces,
# the liner and the windshield reveal) keeps its source corner data value for value and in the same order. New faces: UE -> raw (x, -y, z), corner
# order reversed by the mirror, slot mat_0028 (P8 private atlas instance), UV0 = one flat P8 swatch per role, UV1 = the source projection rule.
# Usage: python p17_fbx.py <work dir>
import sys, os, json, hashlib, collections
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE)
import k6_fbxio as K, p17_common as C, p17_geo as G
WORK = sys.argv[1]; os.makedirs(os.path.join(WORK, 'fbx'), exist_ok=True)
BC, NM, ORM = C.textures(); SW = C.swatch_check(BC, NM, ORM); GEO = G.build()[C.MESH]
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
def src_faces(S):
    return [(S['V'][S['corner'][np.arange(a, b + 1)]], S['NC'][np.arange(a, b + 1)], S['uv0'][np.arange(a, b + 1)], S['uv1'][np.arange(a, b + 1)], int(S['mat'][f])) for f, (a, b) in enumerate(zip(S['starts'], S['ends']))]
def new_face(nf, slots):
    P = np.array(nf['P'], float); N = np.array(nf['N'], float); n = np.cross(P[1] - P[0], P[2] - P[0]); n /= np.linalg.norm(n)
    uv0, off = C.uv_of(nf['role'], P, n); assert off + 1.0 <= C.SWATCH[nf['role']][2], (nf['piece'], nf['part'], nf['role'], off)
    Pr = (P * [1, -1, 1])[::-1]; Nr = (N * [1, -1, 1])[::-1]; nr = n * [1, -1, 1]; a = np.zeros(3)
    for i in range(len(Pr)): a += np.cross(Pr[i], Pr[(i + 1) % len(Pr)])
    assert a @ nr > 0 and (Nr @ nr > 0.3).all(), (nf['piece'], nf['part'])
    return (Pr, Nr, uv0[::-1], C.uv1_of(Pr, nr), slots.index(C.NEW_SLOT)), off
S = C.load(); doc = S['doc']; assert K.write_bytes(doc) == doc['bytes']
old = src_faces(S); bypiece = collections.OrderedDict()
for nf in GEO: assert nf['piece'] in C.EDITABLE, nf['piece']; bypiece.setdefault(nf['piece'], []).append(nf)
faces, ranges, offs, keep = [], collections.OrderedDict(), [], []
for p in dict.fromkeys(S['piece']):
    fidx = [f for f in range(len(old)) if S['piece'][f] == p]; f0 = len(faces)
    if p in C.EDITABLE:
        new = sorted(bypiece.pop(p), key=lambda nf: (nf['part'] != 'shell', nf['part']))
        for nf in new: fc, off = new_face(nf, S['slots']); faces.append(fc); offs.append(off)
        parts = collections.OrderedDict()
        for nf in new: parts[nf['part']] = parts.get(nf['part'], 0) + len(nf['P']) - 2
        ranges[p] = {'old': {'faceStart': fidx[0], 'faceCount': len(fidx), 'triangles': sum(len(old[f][0]) - 2 for f in fidx), 'slots': sorted({S['slots'][old[f][4]] for f in fidx})},
                     'new': {'faceStart': f0, 'faceCount': len(new), 'triangles': sum(len(nf['P']) - 2 for nf in new), 'slots': [C.NEW_SLOT]}, 'parts': parts, 'roles': dict(collections.Counter(nf['role'] for nf in new))}
    else:
        for f in fidx: faces.append(old[f]); keep.append((f, len(faces) - 1))
        ranges[p] = {'kept': True, 'old': {'faceStart': fidx[0], 'faceCount': len(fidx)}, 'new': {'faceStart': f0, 'faceCount': len(fidx)}}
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
R = C.load(dst); back = src_faces(R); assert len(back) == len(faces)
for f, (a_, b_) in enumerate(zip(back, faces)):
    for i in range(4): assert np.array_equal(a_[i], b_[i]), (f, i)
    assert a_[4] == b_[4]
for f, nf in keep:
    for i in range(4): assert np.array_equal(back[nf][i], old[f][i]), f
    assert back[nf][4] == old[f][4]
tri0 = sum(len(f[0]) - 2 for f in old); tri1 = sum(len(f[0]) - 2 for f in faces)
REP = {'swatches': SW, 'density': C.DENSITY, 'mesh': C.MESH, 'source': C.SRC, 'sourceSha256': hashlib.sha256(doc['bytes']).hexdigest(), 'sha256': hashlib.sha256(out).hexdigest(), 'bytes': len(out),
       'faces': [len(old), len(faces)], 'triangles': [tri0, tri1], 'netTriangles': tri1 - tri0, 'slots': S['slots'], 'changedNodes': diff, 'unchangedNodes': len(pa) - len(diff), 'keptFacesValueEqual': len(keep),
       'maxTexelOffset': round(max(offs), 3), 'pieces': ranges}
assert REP['netTriangles'] <= C.CT['netAddedLOD0Limit']
json.dump(REP, open(os.path.join(WORK, 'fbx-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('P17_FBX', REP['sha256'][:12], 'tris', REP['triangles'], 'net', REP['netTriangles'], 'kept', len(keep))
