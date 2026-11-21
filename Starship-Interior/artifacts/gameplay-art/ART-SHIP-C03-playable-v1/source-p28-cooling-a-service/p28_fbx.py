# ART-SHIP-C03 candidate-p28-cooling-a-service (Claude): SM_C03_Cooling_A written on the installed P16 FBX (not re-exported).
# The P16 file is parsed raw (k6_fbxio); only the geometry arrays are rewritten (Vertices, PolygonVertexIndex, Edges, normals, UVMap + UV1, material
# indices). Every other node keeps its bytes: model, transform, units, the two material nodes and their order (mat_0028 = cabinet, mat_0003 = panel).
# New faces: UE -> raw (x, -y, z), corner order reversed by the mirror; UV0 = p28_tex rule (private atlas); UV1 = the source lightmap rule (dominant raw
# axis dropped, metres, as P8 / P16). Usage: python p28_fbx.py <work dir>
import sys, os, json, hashlib, collections
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE)
import k6_fbxio as K, p28_geo as G, p28_tex as T
SHIP = os.path.dirname(HERE); BASE = os.path.join(SHIP, 'candidate-p16-coldchain-detail', 'fbx', 'SM_C03_Cooling_A.fbx')
BASE_SHA = '2a6233a46116c226801c02402b8c65244a68292b5d9f2f548df72369081fda7f'
sha = lambda b: hashlib.sha256(b).hexdigest()
WORK = sys.argv[1]; os.makedirs(os.path.join(WORK, 'fbx'), exist_ok=True)
doc = K.read(BASE); assert sha(doc['bytes']) == BASE_SHA, 'P16 baseline changed'; assert K.write_bytes(doc) == doc['bytes']
top = {n.name: n for n in doc['top']}; objs = top['Objects']; g0 = objs.one('Geometry')
mats = {K.value(m.props[0]): K.value(m.props[1]).split(b'\x00')[0].decode() for m in objs.find('Material')}; mid = K.value(objs.find('Model')[0].props[0])
SLOTS = [mats[K.value(c.props[1])] for c in top['Connections'].find('C') if K.value(c.props[1]) in mats and K.value(c.props[2]) == mid]
assert SLOTS == ['mat_0028', 'mat_0003'], SLOTS
def uvlayer(g, name): return [k for k in g.kids if k.name == 'LayerElementUV' and K.value(k.one('Name').props[0]) == name][0]
def uv1_of(Praw, nraw):
    ax = int(np.argmax(np.abs(nraw))); keep = [a for a in range(3) if a != ax]; return np.array(Praw, float)[:, keep] / 100.0
def encode(faces):
    def uniq(rows):
        tab, idx = {}, []
        for r in rows:
            k = tuple(float(x) for x in r); idx.append(tab.setdefault(k, len(tab)))
        return np.array(list(tab.keys()), float), np.array(idx, np.int32)
    P = np.concatenate([f[0] for f in faces]); Vt, vi = uniq(P); pvi = vi.copy(); ends = np.cumsum([len(f[0]) for f in faces]) - 1; pvi[ends] = -pvi[ends] - 1
    seen = set(); edges = []; s = 0
    for f in faces:
        n = len(f[0])
        for i in range(n):
            a, b = int(vi[s + i]), int(vi[s + (i + 1) % n]); k = (min(a, b), max(a, b))
            if k not in seen: seen.add(k); edges.append(s + i)
        s += n
    Nt, ni = uniq(np.concatenate([f[1] for f in faces])); U0t, u0i = uniq(np.concatenate([f[2] for f in faces])); U1t, u1i = uniq(np.concatenate([f[3] for f in faces]))
    return {'V': Vt, 'PVI': pvi, 'E': np.array(edges, np.int32), 'N': Nt, 'NI': ni, 'U0': U0t, 'U0I': u0i, 'U1': U1t, 'U1I': u1i, 'M': np.array([f[4] for f in faces], np.int32)}
GEO = G.build()['SM_C03_Cooling_A']; faces = []; book = collections.Counter(); dens = collections.defaultdict(float)
order = sorted(range(len(GEO)), key=lambda k: (GEO[k]['piece'] != 'cooling_a_cabinet', GEO[k]['part'] != 'shell', GEO[k]['part']))
for k in order:
    nf = GEO[k]; P = np.array(nf['P'], float); N = np.array(nf['N'], float); n = np.cross(P[1] - P[0], P[2] - P[0]); n /= np.linalg.norm(n)
    uv0, info = T.uv_of(nf); book[info[0] if info[0] == 'swatch' else '%s_%d' % (info[0], info[1])] += 1
    Pr = (P * [1, -1, 1])[::-1]; Nr = (N * [1, -1, 1])[::-1]; uv0 = uv0[::-1]; nr = n * [1, -1, 1]
    a = np.zeros(3)
    for i in range(len(Pr)): a += np.cross(Pr[i], Pr[(i + 1) % len(Pr)])
    assert a @ nr > 0 and (Nr @ nr > 0.3).all(), (nf['piece'], nf['part'], nf['role'])
    faces.append((Pr, Nr, uv0, uv1_of(Pr, nr), SLOTS.index('mat_0028' if nf['piece'] == 'cooling_a_cabinet' else 'mat_0003')))
ENC = encode(faces)
new = {'version': doc['version'], 'top': [K.clone(n) for n in doc['top']], 'footId': doc['footId']}; g = [n for n in new['top'] if n.name == 'Objects'][0].one('Geometry')
def put(node, t, a): node.props[0] = K.array(t, np.asarray(a).reshape(-1))
put(g.one('Vertices'), 'd', ENC['V']); put(g.one('PolygonVertexIndex'), 'i', ENC['PVI']); put(g.one('Edges'), 'i', ENC['E'])
ln = g.one('LayerElementNormal'); put(ln.one('Normals'), 'd', ENC['N']); put(ln.one('NormalsIndex'), 'i', ENC['NI'])
for nm_, k in ((b'UVMap', 'U0'), (b'UV1', 'U1')): L = uvlayer(g, nm_); put(L.one('UV'), 'd', ENC[k]); put(L.one('UVIndex'), 'i', ENC[k + 'I'])
put(g.one('LayerElementMaterial').one('Materials'), 'i', ENC['M'])
out = K.write_bytes(new); dst = os.path.join(WORK, 'fbx', 'SM_C03_Cooling_A.fbx'); open(dst, 'wb').write(out)
A = K.read(dst); pa = dict(K.walk(doc['top'])); pb = dict(K.walk(A['top'])); assert list(pa) == list(pb), 'node structure changed'
diff = sorted(p for p in pa if pa[p].props != pb[p].props)
allowed = {p for p in pa if p.startswith('Objects[0]/Geometry[0]/') and p.rsplit('/', 1)[1].split('[')[0] in ('Vertices', 'PolygonVertexIndex', 'Edges', 'Normals', 'NormalsIndex', 'UV', 'UVIndex', 'Materials')}
assert set(diff) <= allowed, set(diff) - allowed
gB = [n for n in A['top'] if n.name == 'Objects'][0].one('Geometry'); VB = K.value(gB.one('Vertices').props[0]).reshape(-1, 3)
assert np.array_equal(VB, ENC['V'])
tri0 = 572; tri1 = sum(len(f[0]) - 2 for f in faces)
rep = {'baseline': {'path': os.path.relpath(BASE, SHIP).replace('\\', '/'), 'sha256': BASE_SHA, 'triangles': tri0}, 'fbx': 'fbx/SM_C03_Cooling_A.fbx', 'sha256': sha(out), 'bytes': len(out),
       'faces': len(faces), 'triangles': tri1, 'netTriangles': tri1 - tri0, 'slots': SLOTS, 'slotFaceCounts': dict(collections.Counter(SLOTS[f[4]] for f in faces)),
       'changedNodes': diff, 'unchangedNodes': len(pa) - len(diff), 'uv0Use': dict(book), 'roles': dict(collections.Counter(f['role'] for f in GEO))}
json.dump(rep, open(os.path.join(WORK, 'fbx-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('P28_FBX', rep['sha256'][:12], 'tris', tri0, '->', tri1, 'uv0', dict(book))
