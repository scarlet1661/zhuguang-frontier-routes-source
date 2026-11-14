# ART-SHIP-C03 candidate-p16-coldchain-detail (Claude, MAIN509): step 2 - the three changed FBX, NOT re-exported.
# Each installed P8 source is parsed raw (k6_fbxio). Only the geometry arrays are rewritten (Vertices, PolygonVertexIndex, Edges, normals, both UV
# layers, material indices); every other node keeps its source bytes (model, transform, units, materials, slot names / order, connections, settings).
# Interior: the faces of the 24 cold_ pieces are replaced in place by the new p16_geo faces of the same piece; every other face keeps its source
# corner data (position, normal, UV0, UV1, slot) value for value and in the same order. Cooling A / B: both pieces are rebuilt.
# New faces: UE -> raw (x, -y, z), corner order reversed by the mirror; UV0 = one flat swatch of the P8 atlas per role at one density; UV1 = the
# source projection rule (dominant raw axis dropped, metres). Usage: python p16_fbx.py <work dir>
import sys, os, json, hashlib, collections
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE)
import k6_fbxio as K, p16_common as C, p16_geo as G
WORK = sys.argv[1]; os.makedirs(os.path.join(WORK, 'fbx'), exist_ok=True)
BC, NM, ORM = C.textures(); SW = C.swatch_check(BC, NM, ORM)
GEO = G.build(); REP = {'swatches': SW, 'density': C.DENSITY, 'meshes': {}}

def encode(faces):
    """faces: [(pos (n,3) raw, nrm (n,3) raw, uv0 (n,2), uv1 (n,2), mat)] -> arrays in the exporter's layout (first-appearance unique tables)"""
    def uniq(rows):
        tab, idx = {}, []
        for r in rows:
            k = tuple(float(x) for x in r); idx.append(tab.setdefault(k, len(tab)))
        return np.array(list(tab.keys()), float), np.array(idx, np.int32)
    P = np.concatenate([f[0] for f in faces]); Vt, vi = uniq(P)
    pvi = vi.copy(); ends = np.cumsum([len(f[0]) for f in faces]) - 1; pvi[ends] = -pvi[ends] - 1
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
    out = []
    for f, (a, b) in enumerate(zip(S['starts'], S['ends'])):
        cs = np.arange(a, b + 1); out.append((S['V'][S['corner'][cs]], S['NC'][cs], S['uv0'][cs], S['uv1'][cs], int(S['mat'][f])))
    return out

def new_face(mesh, nf, slots):
    P = np.array(nf['P'], float); N = np.array(nf['N'], float); n = np.cross(P[1] - P[0], P[2] - P[0]); n /= np.linalg.norm(n)
    uv0, off = C.uv_of(nf['role'], P, n); h = C.SWATCH[nf['role']][2]; assert off + 1.0 <= h, (nf['piece'], nf['part'], nf['role'], off)
    Pr = (P * [1, -1, 1])[::-1]; Nr = (N * [1, -1, 1])[::-1]; uv0 = uv0[::-1]; nr = n * [1, -1, 1]
    a = np.zeros(3)
    for i in range(len(Pr)): a += np.cross(Pr[i], Pr[(i + 1) % len(Pr)])
    assert a @ nr > 0 and (Nr @ nr > 0.3).all(), (nf['piece'], nf['part'])                # raw winding counter-clockwise about the outward normal, corner normals agree
    return (Pr, Nr, uv0, C.uv1_of(Pr, nr), slots.index(C.slot_for(mesh, nf['piece']))), off

ARR = [('Vertices', 'V', None), ('PolygonVertexIndex', 'PVI', None), ('Edges', 'E', None)]
for mesh, path in C.SRC.items():
    S = C.load(mesh); doc = S['doc']; assert K.write_bytes(doc) == doc['bytes'], 'unedited round trip must be byte-identical'
    old = src_faces(S); ENC0 = encode(old); g0 = S['g']
    same_layout = {k: bool(np.array_equal(ENC0[k].reshape(-1), K.value(n.props[0])))
                   for k, n in (('V', g0.one('Vertices')), ('PVI', g0.one('PolygonVertexIndex')), ('E', g0.one('Edges')), ('N', g0.one('LayerElementNormal').one('Normals')),
                                ('NI', g0.one('LayerElementNormal').one('NormalsIndex')), ('U0', C.uvlayer(g0, b'UVMap').one('UV')), ('U0I', C.uvlayer(g0, b'UVMap').one('UVIndex')),
                                ('U1', C.uvlayer(g0, b'UV1').one('UV')), ('U1I', C.uvlayer(g0, b'UV1').one('UVIndex')), ('M', g0.one('LayerElementMaterial').one('Materials')))}
    bypiece = collections.OrderedDict()
    for nf in GEO[mesh]: bypiece.setdefault(nf['piece'], []).append(nf)
    for p in bypiece: assert p in C.EDITABLE, p
    faces, ranges, offs, keep = [], collections.OrderedDict(), [], []
    order = list(dict.fromkeys(S['piece']))
    for p in order:
        fidx = [f for f in range(len(old)) if S['piece'][f] == p]; f0 = len(faces)
        if p in C.EDITABLE:
            assert {S['slots'][old[f][4]] for f in fidx} == {C.slot_for(mesh, p)}, (mesh, p, 'slot of the source piece')
            new = sorted(bypiece.pop(p), key=lambda nf: (nf['part'] != 'shell', nf['part']))
            for nf in new: fc, off = new_face(mesh, nf, S['slots']); faces.append(fc); offs.append(off)
            parts = collections.OrderedDict()
            for nf in new: parts[nf['part']] = parts.get(nf['part'], 0) + len(nf['P']) - 2
            ranges[p] = {'old': {'faceStart': fidx[0], 'faceCount': len(fidx), 'triangles': sum(len(old[f][0]) - 2 for f in fidx)},
                         'new': {'faceStart': f0, 'faceCount': len(new), 'triangles': sum(len(nf['P']) - 2 for nf in new)}, 'parts': parts, 'slot': C.slot_for(mesh, p),
                         'roles': dict(collections.Counter(nf['role'] for nf in new))}
        else:
            for f in fidx: faces.append(old[f]); keep.append((f, len(faces) - 1))
            ranges[p] = {'kept': True, 'old': {'faceStart': fidx[0], 'faceCount': len(fidx)}, 'new': {'faceStart': f0, 'faceCount': len(fidx)}}
    assert not bypiece, list(bypiece)
    ENC = encode(faces)
    new = {'version': doc['version'], 'top': [K.clone(n) for n in doc['top']], 'footId': doc['footId']}; g = [n for n in new['top'] if n.name == 'Objects'][0].one('Geometry')
    def put(node, t, a): node.props[0] = K.array(t, np.asarray(a).reshape(-1))
    put(g.one('Vertices'), 'd', ENC['V']); put(g.one('PolygonVertexIndex'), 'i', ENC['PVI']); put(g.one('Edges'), 'i', ENC['E'])
    ln = g.one('LayerElementNormal'); put(ln.one('Normals'), 'd', ENC['N']); put(ln.one('NormalsIndex'), 'i', ENC['NI'])
    for nm_, k in ((b'UVMap', 'U0'), (b'UV1', 'U1')): L = C.uvlayer(g, nm_); put(L.one('UV'), 'd', ENC[k]); put(L.one('UVIndex'), 'i', ENC[k + 'I'])
    put(g.one('LayerElementMaterial').one('Materials'), 'i', ENC['M'])
    out = K.write_bytes(new); dst = os.path.join(WORK, 'fbx', mesh + '.fbx'); open(dst, 'wb').write(out)
    # ---- read back: structure, untouched nodes, kept faces value for value, new faces as built
    A = K.read(dst); pa = dict(K.walk(doc['top'])); pb = dict(K.walk(A['top'])); assert list(pa) == list(pb), 'node structure changed'
    diff = sorted(p for p in pa if pa[p].props != pb[p].props)
    allowed = {p for p in pa if p.startswith('Objects[0]/Geometry[0]/') and p.rsplit('/', 1)[1].split('[')[0] in ('Vertices', 'PolygonVertexIndex', 'Edges', 'Normals', 'NormalsIndex', 'UV', 'UVIndex', 'Materials')}
    assert set(diff) <= allowed, set(diff) - allowed
    R = C.load(mesh, dst); back = src_faces(R); assert len(back) == len(faces)
    for f, (a_, b_) in enumerate(zip(back, faces)):
        for i in range(4): assert np.array_equal(a_[i], b_[i]), (mesh, f, i)
        assert a_[4] == b_[4]
    for f, nf in keep:
        for i in range(4): assert np.array_equal(back[nf][i], old[f][i]), (mesh, f)
        assert back[nf][4] == old[f][4]
    tri0 = sum(len(f[0]) - 2 for f in old); tri1 = sum(len(f[0]) - 2 for f in faces)
    REP['meshes'][mesh] = {'source': path, 'sourceSha256': hashlib.sha256(doc['bytes']).hexdigest(), 'sha256': hashlib.sha256(out).hexdigest(), 'bytes': len(out),
                           'faces': [len(old), len(faces)], 'triangles': [tri0, tri1], 'netTriangles': tri1 - tri0, 'slots': S['slots'], 'changedNodes': diff, 'unchangedNodes': len(pa) - len(diff),
                           'keptFacesValueEqual': len(keep), 'exporterLayoutReproducedOnSource': same_layout, 'maxTexelOffset': round(max(offs), 3), 'pieces': ranges}
REP['netTriangles'] = sum(m['netTriangles'] for m in REP['meshes'].values())
assert REP['netTriangles'] <= C.CT['stageNetAddedLOD0Limit']
json.dump(REP, open(os.path.join(WORK, 'fbx-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
for k, v in REP['meshes'].items(): print('P16_FBX', k, v['sha256'][:12], 'tris', v['triangles'], 'net', v['netTriangles'], 'kept', v['keptFacesValueEqual'], 'layout', v['exporterLayoutReproducedOnSource'])
print('P16_FBX_NET', REP['netTriangles'])
