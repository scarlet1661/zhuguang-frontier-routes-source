# ART-WORLD-12 candidate-deckwreck-p0 (Claude, MAIN565 backup): silent_relay/001 SM_W04_Relay_DeckWreck (one level slab + one dropped, tilted slab) - zero geometry.
# Main texture first: the slabs sample the MAIN565 main page's S strip (bleached chalky paint with peeled patches and rust staining) through ONE own private MI that
# points at the main page - no new texture. UV-only raw swap: UV, UVIndex, Tangents, Binormals; every other record byte-identical; the broken slab edges and the gap
# stay exactly as they are. Per face: u along the slab's longest in-plane axis (period 16 m, whole-number offset removed per triangle), v across the face over the
# strip rows. Usage: python w1_build.py <out dir> <main layout json>
import sys, os, json, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as K
OUT, LAYP = sys.argv[1], sys.argv[2]; os.makedirs(os.path.join(OUT, 'fbx'), exist_ok=True)
GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig'))
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-12-silent-relay-surfaces-main565.json'); CT = jl(CONP); LAY = jl(LAYP); N = LAY['page']; S = LAY['strips']['S']
def tangent_corners(V, uv, NC):
    n = len(V) // 3; P = V.reshape(n, 3, 3); U = uv.reshape(n, 3, 2); e1 = P[:, 1] - P[:, 0]; e2 = P[:, 2] - P[:, 0]; d1 = U[:, 1] - U[:, 0]; d2 = U[:, 2] - U[:, 0]
    r = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]; r = np.where(np.abs(r) < 1e-20, 1e-20, r)
    T = (e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) / r[:, None]; Bv = (e2 * d1[:, 0:1] - e1 * d2[:, 0:1]) / r[:, None]
    Nn = NC.reshape(n, 3, 3); Tc = np.repeat(T[:, None], 3, 1); Tc = Tc - (Tc * Nn).sum(-1, keepdims=True) * Nn; Tc /= np.maximum(np.linalg.norm(Tc, axis=-1, keepdims=True), 1e-20)
    sgn = np.sign((np.cross(Nn, Tc) * np.repeat(Bv[:, None], 3, 1)).sum(-1)); sgn[sgn == 0] = 1; Bc = np.cross(Nn, Tc) * sgn[..., None]
    return Tc.reshape(-1, 3), Bc.reshape(-1, 3)
geom = lambda doc: [x for x in [nd for nd in doc['top'] if nd.name == 'Objects'][0].kids if x.name == 'Geometry'][0]
q = [q for q in CT['scope']['parts'] if q['group'] == 'backup'][0]; name = q['source']['path'].rsplit('\\', 1)[1][:-4]; assert sha(q['source']['path']) == q['source']['sha256']
doc = K.read(q['source']['path']); assert K.write_bytes(doc) == doc['bytes']; g = geom(doc)
V = K.value(g.one('Vertices').props[0]).reshape(-1, 3); PVI = K.value(g.one('PolygonVertexIndex').props[0]); cor = np.where(PVI < 0, -PVI - 1, PVI); nt = len(cor) // 3
ln = g.one('LayerElementNormal'); NC = K.value(ln.one('Normals').props[0]).reshape(-1, 3)[K.value(ln.one('NormalsIndex').props[0])]
par = list(range(len(V)))
def find(a):
    while par[a] != a: par[a] = par[par[a]]; a = par[a]
    return a
for t in range(nt):
    a, b, c = cor[3 * t:3 * t + 3]; ra = find(a); par[find(b)] = ra; par[find(c)] = ra
comp = np.array([find(cor[3 * t]) for t in range(nt)]); L3 = V[cor].reshape(-1, 3, 3)[:, :, [1, 0, 2]]; Nue = NC.reshape(-1, 3, 3).mean(1)[:, [1, 0, 2]]; uv = np.zeros((nt, 3, 2))
for t in range(nt):
    P = L3[t]; pts = L3[comp == comp[t]].reshape(-1, 3); c0 = pts.mean(0); _, _, Vt = np.linalg.svd(pts - c0); ax = Vt[0]; n = Nue[t] / np.linalg.norm(Nue[t])
    acr = np.cross(n, ax); acr = acr / max(np.linalg.norm(acr), 1e-9)
    if np.linalg.norm(np.cross(n, ax)) < 0.3: ax = Vt[1]; acr = np.cross(n, ax); acr /= np.linalg.norm(acr)            # face perpendicular to the long axis (slab end)
    a_all = (pts - c0) @ acr; t_ = ((P - c0) @ acr - a_all.min()) / max(np.ptp(a_all), 1e-6)
    r0, r1 = S['rows']; uv[t] = np.stack([((P - c0) @ ax) / S['periodCm'], 1.0 - (r0 + 0.5 + np.clip(t_, 0, 1) * (r1 - r0 - 1)) / N], 1)
uv[:, :, 0] -= np.floor(uv[:, :, 0].min(1))[:, None]
uvf = uv.reshape(-1, 2); Tn, Bn = tangent_corners(V[cor], uvf, NC)
new = {'version': doc['version'], 'top': [K.clone(nd) for nd in doc['top']], 'footId': doc['footId']}; g2 = geom(new); L2 = g2.one('LayerElementUV')
vals, inv = np.unique(uvf, axis=0, return_inverse=True); L2.one('UV').props[0] = K.array(chr(L2.one('UV').props[0][0]), vals.reshape(-1)); L2.one('UVIndex').props[0] = K.array(chr(L2.one('UVIndex').props[0][0]), inv.reshape(-1))
tg = g2.one('LayerElementTangent').one('Tangents'); bn = g2.one('LayerElementBinormal').one('Binormals'); tg.props[0] = K.array(chr(tg.props[0][0]), Tn.reshape(-1)); bn.props[0] = K.array(chr(bn.props[0][0]), Bn.reshape(-1))
data = K.write_bytes(new); dst = os.path.join(OUT, 'fbx', name + '.fbx'); open(dst, 'wb').write(data)
pa = dict(K.walk(doc['top'])); pb = dict(K.walk(K.read(dst)['top'])); assert list(pa) == list(pb)
diff = sorted(x for x in pa if pa[x].props != pb[x].props); want = sorted(x for x in pa if x.startswith('Objects[0]/Geometry[0]/') and x.rsplit('/', 1)[1] in ('UV[0]', 'UVIndex[0]', 'Tangents[0]', 'Binormals[0]')); assert diff == want and len(want) == 4, (diff, want)
REP = {'schema': 'w1-build/1', 'contract': sha(CONP), 'mainLayout': {'path': os.path.relpath(LAYP, GAME).replace(os.sep, '/'), 'sha256': sha(LAYP)}, 'pieces': {name: {'instance': q['id'], 'fbx': 'fbx/%s.fbx' % name, 'sha256': hashlib.sha256(data).hexdigest(),
       'source': q['source'], 'installed': q.get('installed'), 'activeAsset': q.get('activeAsset'), 'assembly': q['assembly'], 'slots': q['slots'], 'triangles': nt, 'components': len(set(comp.tolist())), 'changedProperties': want, 'unchangedNodes': len(pa) - 4,
       'uv0Range': [vals.min(0).round(4).tolist(), vals.max(0).round(4).tolist()]}}}
np.savez_compressed(os.path.join(OUT, 'candidate-render.npz'), tris=L3, uv=uv, piece=np.array([name] * nt))
json.dump(REP, open(os.path.join(OUT, 'build-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print(name, want, REP['pieces'][name]['uv0Range'], hashlib.sha256(data).hexdigest()[:12])
