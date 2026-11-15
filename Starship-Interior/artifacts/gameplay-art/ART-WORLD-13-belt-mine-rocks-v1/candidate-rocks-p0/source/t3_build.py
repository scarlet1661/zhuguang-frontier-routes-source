# ART-WORLD-13 candidate-rocks-p0 (Claude, MAIN568 main): 砾环 rock bodies belt_mine/005-007 (RockC, RockB, RockMain) and the seven boulders 013-019 (one Boulder mesh).
# Zero geometry. The frozen ART-WORLD-04 staging-p0 FBX are copied record by record; ONLY UV (UV0), UVIndex, Tangents and Binormals are replaced (the raw K.walk
# diff is checked to be exactly those four records). Positions, polygon indices, authored normals (RockC keeps ByVertice, the others ByPolygonVertex), smoothing,
# the slot, the node and Lcl transform stay byte-identical.
# New UV0 = a UNIQUE unwrap per mesh on one shared 2048 page, each mesh in its own region (RockMain / RockB / RockC / Boulder):
#   triangles are grouped by the dominant axis of their authored normal (piece-local UE frame = (raw.y, raw.x, raw.z)), every edge-connected group is one chart,
#   projected orthographically onto its axis plane (not mirrored: image right x image up = the outward axis; on side charts image up = UE +Z), and the charts of a
#   mesh are shelf-packed into its region at one density with an 8 px gutter. The texture is then BAKED from 3D fields of the piece-local position (t3_tex.py),
#   so a chart edge carries no content seam and the projection stretch only changes texel density, never the shape of a feature.
# Usage: python t3_build.py <out dir>
import sys, os, json, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as K
OUT = sys.argv[1]; os.makedirs(os.path.join(OUT, 'fbx'), exist_ok=True)
GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig'))
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-13-belt-mine-rocks-main568.json'); CT = jl(CONP); PAGE = 2048; GUT = 8
REGION = {'SM_W04_Mine_RockMain': (0, 0, 2048, 1216), 'SM_W04_Mine_RockB': (0, 1216, 1088, 1920), 'SM_W04_Mine_RockC': (1088, 1216, 2048, 1920), 'SM_W04_Mine_Boulder': (0, 1920, 2048, 2048)}   # x0, y0, x1, y1 px (y down); big rocks by surface area
AX = {0: (np.array([0, 1., 0]), np.array([0, 0, 1.])), 1: (np.array([0, -1., 0]), np.array([0, 0, 1.])), 2: (np.array([-1., 0, 0]), np.array([0, 0, 1.])),       # +X, -X, +Y: (image right, image up)
      3: (np.array([1., 0, 0]), np.array([0, 0, 1.])), 4: (np.array([1., 0, 0]), np.array([0, 1., 0])), 5: (np.array([-1., 0, 0]), np.array([0, 1., 0]))}     # -Y, +Z, -Z
AXN = {0: [1, 0, 0], 1: [-1, 0, 0], 2: [0, 1, 0], 3: [0, -1, 0], 4: [0, 0, 1], 5: [0, 0, -1]}
for k, (a, b) in AX.items(): assert np.allclose(np.cross(a, b), AXN[k]), k
def tangent_corners(V, uv, NC):
    n = len(V) // 3; P = V.reshape(n, 3, 3); U = uv.reshape(n, 3, 2); e1 = P[:, 1] - P[:, 0]; e2 = P[:, 2] - P[:, 0]; d1 = U[:, 1] - U[:, 0]; d2 = U[:, 2] - U[:, 0]
    r = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]; r = np.where(np.abs(r) < 1e-20, 1e-20, r)
    T = (e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) / r[:, None]; Bv = (e2 * d1[:, 0:1] - e1 * d2[:, 0:1]) / r[:, None]
    Nn = NC.reshape(n, 3, 3); Tc = np.repeat(T[:, None], 3, 1); Tc = Tc - (Tc * Nn).sum(-1, keepdims=True) * Nn; Tc /= np.maximum(np.linalg.norm(Tc, axis=-1, keepdims=True), 1e-20)
    sgn = np.sign((np.cross(Nn, Tc) * np.repeat(Bv[:, None], 3, 1)).sum(-1)); sgn[sgn == 0] = 1; Bc = np.cross(Nn, Tc) * sgn[..., None]
    return Tc.reshape(-1, 3), Bc.reshape(-1, 3)
geom = lambda doc: [x for x in [nd for nd in doc['top'] if nd.name == 'Objects'][0].kids if x.name == 'Geometry'][0]
def charts(cor, NUE, nt):
    cls = np.argmax(np.stack([NUE[:, 0], -NUE[:, 0], NUE[:, 1], -NUE[:, 1], NUE[:, 2], -NUE[:, 2]], 1), 1); par = list(range(nt))
    def find(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    edges = {}
    for t in range(nt):
        v = cor[3 * t:3 * t + 3]
        for i in range(3):
            e = tuple(sorted((int(v[i]), int(v[(i + 1) % 3])))); edges.setdefault(e, []).append(t)
    for e, ts in edges.items():
        for t2 in ts[1:]:
            if cls[t2] == cls[ts[0]]: par[find(t2)] = find(ts[0])
    root = np.array([find(t) for t in range(nt)]); ids = {r: i for i, r in enumerate(sorted(set(root.tolist())))}
    return cls, np.array([ids[r] for r in root.tolist()]), sum(len(ts) != 2 for ts in edges.values())
def pack(sizes, W, H, gut):
    """skyline bottom-left packing of (w, h) boxes (px) into W x H, each with a gutter on every side; a box may turn 90 degrees -> [(x, y, turned)] or None"""
    order = sorted(range(len(sizes)), key=lambda i: -max(sizes[i])); sky = np.zeros(W, int); off = [None] * len(sizes)
    for i in order:
        best = None
        for turned in (False, True):
            w, h = (sizes[i][1], sizes[i][0]) if turned else sizes[i]; w += 2 * gut; h += 2 * gut
            if w > W: continue
            tops = np.array([sky[x:x + w].max() for x in range(0, W - w + 1)]); x = int(np.argmin(tops + 1e-6 * np.arange(len(tops)))); top = tops[x] + h
            if top <= H and (best is None or top < best[0]): best = (top, x, int(tops[x]), w, turned)
        if best is None: return None
        top, x, y, w, turned = best; sky[x:x + w] = top; off[i] = (x + gut, y + gut, turned)
    return off
REP = {'schema': 't3-build/1', 'contract': {'path': os.path.relpath(CONP, GAME).replace(os.sep, '/'), 'sha256': sha(CONP)}, 'page': PAGE, 'gutterPx': GUT, 'regions': REGION, 'pieces': {}}
inst = {}
for q in CT['scope']['instances']:
    if q['group'] == 'main': inst.setdefault(q['mesh'], []).append(q['assembly'])
BAKE = {}
for name, rows in inst.items():
    M = CT['scope']['meshes'][name]; src = M['source']['path']; assert sha(src) == M['source']['sha256'], name
    doc = K.read(src); assert K.write_bytes(doc) == doc['bytes']; g = geom(doc)
    V = K.value(g.one('Vertices').props[0]).reshape(-1, 3); PVI = K.value(g.one('PolygonVertexIndex').props[0]); assert (PVI[2::3] < 0).all() and (PVI[0::3] >= 0).all() and (PVI[1::3] >= 0).all()
    cor = np.where(PVI < 0, -PVI - 1, PVI); nt = len(cor) // 3
    ln = g.one('LayerElementNormal'); mp = K.value(ln.one('MappingInformationType').props[0]).decode(); assert mp == M['normalMapping'], (name, mp)
    Nr = K.value(ln.one('Normals').props[0]).reshape(-1, 3); NI = K.value(ln.one('NormalsIndex').props[0]); NC = Nr[NI][cor] if mp == 'ByVertice' else Nr[NI]
    PUE = V[cor][:, [1, 0, 2]].reshape(nt, 3, 3); NUEc = NC[:, [1, 0, 2]].reshape(nt, 3, 3); NUE = NUEc.mean(1); NUE /= np.linalg.norm(NUE, axis=1, keepdims=True)
    cls, cid, open_edges = charts(cor, NUE, nt); assert open_edges == 0, (name, open_edges)
    nch = cid.max() + 1; lo2 = np.zeros((nch, 2)); hi2 = np.zeros((nch, 2)); proj = np.zeros((nt, 3, 2))
    for c in range(nch):
        sel = cid == c; k = int(cls[sel][0]); a, b = AX[k]; pr = np.stack([PUE[sel] @ a, PUE[sel] @ b], -1); proj[sel] = pr; lo2[c] = pr.reshape(-1, 2).min(0); hi2[c] = pr.reshape(-1, 2).max(0)
    x0, y0, x1, y1 = REGION[name]; ext = hi2 - lo2; s_lo, s_hi = 1e-4, 1.0                                     # px per cm
    for _ in range(60):
        s = 0.5 * (s_lo + s_hi); sz = [(int(np.ceil(e[0] * s)) + 1, int(np.ceil(e[1] * s)) + 1) for e in ext]
        if pack(sz, x1 - x0, y1 - y0, GUT) is None: s_hi = s
        else: s_lo = s
    s = s_lo; sz = [(int(np.ceil(e[0] * s)) + 1, int(np.ceil(e[1] * s)) + 1) for e in ext]; off = pack(sz, x1 - x0, y1 - y0, GUT)
    px = np.zeros((nt, 3, 2)); turned = 0                                                                       # x right, y down, in page px
    for c in range(nch):
        sel = cid == c; ox, oy, tn = off[c]; a = (proj[sel, :, 0] - lo2[c, 0]) * s + 0.5; b = (hi2[c, 1] - proj[sel, :, 1]) * s + 0.5      # chart px: a right, b down
        if tn: a, b = (hi2[c, 1] - lo2[c, 1]) * s + 1.0 - b, a; turned += 1                                     # quarter turn (a, b) -> (H - b, a): a rotation, never a mirror
        px[sel, :, 0] = x0 + ox + a; px[sel, :, 1] = y0 + oy + b
    assert px[..., 0].min() >= x0 + GUT - 1e-6 and px[..., 0].max() <= x1 - GUT + 1e-6 and px[..., 1].min() >= y0 + GUT - 1e-6 and px[..., 1].max() <= y1 - GUT + 1e-6, name
    uv = np.stack([px[..., 0] / PAGE, 1.0 - px[..., 1] / PAGE], -1)                                            # FBX v up; UE flips to v' = 1 - v = image row / page
    # orientation: every triangle keeps the sign of its projection (no flipped triangle inside a chart)
    e1 = PUE[:, 1] - PUE[:, 0]; e2 = PUE[:, 2] - PUE[:, 0]; geo_sign = np.sign((np.cross(e1, e2) * NUE).sum(1))
    d1 = uv[:, 1] - uv[:, 0]; d2 = uv[:, 2] - uv[:, 0]; uv_sign = np.sign(d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]); flips = int((uv_sign != uv_sign[0]).sum()); degen = int((uv_sign == 0).sum())
    uvf = uv.reshape(-1, 2); Tn, Bn = tangent_corners(V[cor], uvf, NC)
    new = {'version': doc['version'], 'top': [K.clone(nd) for nd in doc['top']], 'footId': doc['footId']}; g2 = geom(new); L2 = g2.one('LayerElementUV')
    vals, inv = np.unique(uvf, axis=0, return_inverse=True); L2.one('UV').props[0] = K.array(chr(L2.one('UV').props[0][0]), vals.reshape(-1)); L2.one('UVIndex').props[0] = K.array(chr(L2.one('UVIndex').props[0][0]), inv.reshape(-1))
    tg = g2.one('LayerElementTangent').one('Tangents'); bn = g2.one('LayerElementBinormal').one('Binormals'); tg.props[0] = K.array(chr(tg.props[0][0]), Tn.reshape(-1)); bn.props[0] = K.array(chr(bn.props[0][0]), Bn.reshape(-1))
    data = K.write_bytes(new); dst = os.path.join(OUT, 'fbx', name + '.fbx'); open(dst, 'wb').write(data)
    pa = dict(K.walk(doc['top'])); pb = dict(K.walk(K.read(dst)['top'])); assert list(pa) == list(pb)
    diff = sorted(x for x in pa if pa[x].props != pb[x].props); want = sorted(x for x in pa if x.startswith('Objects[0]/Geometry[0]/') and x.rsplit('/', 1)[1] in ('UV[0]', 'UVIndex[0]', 'Tangents[0]', 'Binormals[0]')); assert diff == want and len(want) == 4, (diff, want)
    area = 0.5 * np.linalg.norm(np.cross(e1, e2), axis=1); auv = 0.5 * np.abs(d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]) * PAGE * PAGE; cmpx = np.sqrt(area / np.maximum(auv, 1e-12))
    sc = [r.get('scale', 1.0) for r in rows]
    REP['pieces'][name] = {'instances': [r['id'] for r in rows], 'scales': sc, 'fbx': 'fbx/%s.fbx' % name, 'sha256': hashlib.sha256(data).hexdigest(), 'source': M['source'], 'installed': M['installed'], 'activeAsset': M['activeAsset'],
                           'slots': M['slots'], 'normalMapping': mp, 'triangles': nt, 'charts': int(nch), 'flippedTriangles': flips, 'degenerateUv': degen, 'changedProperties': want, 'unchangedNodes': len(pa) - 4,
                           'region': REGION[name], 'pxPerCm': round(s, 6), 'cmPerTexelPlanar': round(1 / s, 3), 'cmPerTexelOnSurface': {'median': round(float(np.median(cmpx)), 3), 'p95': round(float(np.percentile(cmpx, 95)), 3), 'max': round(float(cmpx.max()), 3)},
                           'uv0Range': [vals.min(0).round(5).tolist(), vals.max(0).round(5).tolist()], 'surfaceM2': round(float(area.sum()) / 1e4, 1), 'uvCoverage': round(float(auv.sum()) / ((REGION[name][2] - REGION[name][0]) * (REGION[name][3] - REGION[name][1])), 4)}
    BAKE[name] = {'pos': PUE, 'nrm': NUEc, 'px': px, 'chart': cid}
    print(name, nt, 'charts', nch, 'cm/px %.2f' % (1 / s), 'surface cm/texel median %.2f max %.2f' % (np.median(cmpx), cmpx.max()), 'flips', flips, 'cov %.3f' % REP['pieces'][name]['uvCoverage'], hashlib.sha256(data).hexdigest()[:12])
np.savez_compressed(os.path.join(OUT, 'bake-input.npz'), **{'%s|%s' % (n, k): v for n, d in BAKE.items() for k, v in d.items()})
np.savez_compressed(os.path.join(OUT, 'candidate-render.npz'), tris=np.concatenate([BAKE[n]['pos'] for n in BAKE]), uv=np.concatenate([np.stack([BAKE[n]['px'][..., 0] / PAGE, 1.0 - BAKE[n]['px'][..., 1] / PAGE], -1) for n in BAKE]),
                    nrm=np.concatenate([BAKE[n]['nrm'] for n in BAKE]), piece=np.array([n for n in BAKE for _ in range(len(BAKE[n]['pos']))]))
json.dump(REP, open(os.path.join(OUT, 'build-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
