# TL26-B9 archive cores, formal version A (Claude): checks of the two reissued FBX and the texture set.
#   fbxMeta    model name / properties, global settings, UV layers equal to the g1 file; one slot MI_TL26_ArchiveCore
#   envelope   every vertex inside the g1 part's bounding box and inside the drilled radius (so the nest, press, carrier and cradle clearances of B3 stay or grow)
#   closed     every edge shared by two polygons, each direction once; volume > 0; no triangle near the UE degenerate drop (|cross|^2 >= 1e-6, UE drops < 1e-8)
#   nest       drilled cylinder area below the insert guides (w < 1.2 cm) against the g1 part
#   deviation  low against the preview A high mesh: distance from each low vertex to the nearest high vertex (high spacing ~0.1-0.2 cm)
#   uv0        inside 0..1, no texel centre covered by two polygons (2048 raster), every polygon wound the same way
#   textures   three 2048 RGB PNGs, normals unit length with z > 0
# Usage: python k2_check.py <g1 package> <ship pieces.npz> <k1 cores dir> <work dir>
import sys, os, json, hashlib, collections
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as K
G1, NPZ, HD, W = sys.argv[1:5]; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); R = {}; OK = {}
D = np.load(NPZ); part = D['part'].astype(str); piece = D['piece'].astype(str); n_ = D['n']; off = np.r_[0, np.cumsum(n_)]; pts = D['pts']
CJ = json.load(open(os.path.join(HD, 'cores.json'), encoding='utf-8')); RAD = CJ['radius']; CY, CZ = CJ['centreYZ']
PARTS = {'main': 'SM_TL26_SampleMain', 'control': 'SM_TL26_SampleControl'}; keys = ['modelName', 'modelProps', 'uvLayers', 'global', 'materialMapping']
eq = lambda a, b: bool(np.array_equal(a, b)) if isinstance(a, np.ndarray) else bool(a == b)
def area(Q): return 0.5 * float(np.linalg.norm(sum(np.cross(Q[i] - Q[0], Q[i + 1] - Q[0]) for i in range(1, len(Q) - 1))))
ALLUV = []
for core, prt in PARTS.items():
    fa, fb = os.path.join(G1, 'fbx', prt + '.fbx'), os.path.join(W, 'fbx', prt + '.fbx'); pa, ma, Va = K.read_fbx(fa); pb, mb, Vb = K.read_fbx(fb); r = {}
    r['base'] = {'file': 'candidate-b3-g1-core-and-cradle/fbx/%s.fbx' % prt, 'sha256': sha(fa), 'polygons': len(pa), 'triangles': int(sum(len(p) - 2 for p in pa))}
    r['candidate'] = {'sha256': sha(fb), 'polygons': len(pb), 'triangles': int(sum(len(p) - 2 for p in pb))}
    r['metaEqualToG1'] = {k: eq(ma[k], mb[k]) for k in keys}; r['slot'] = mb['materialName'].split(b'\x00')[0].decode(); r['uvLayers'] = mb['uvLayers']
    old = np.concatenate([p[:, 0:3] for p in pa]) * [1, -1, 1]; new = np.concatenate([p[:, 0:3] for p in pb]) * [1, -1, 1]           # raw FBX = build frame (x, -y, z)
    r['beyondG1BoxCm'] = round(float(max((old.min(0) - new.min(0)).max(), (new.max(0) - old.max(0)).max(), 0.0)), 5); r['maxRadiusCm'] = round(float(np.hypot(new[:, 1] - CY, new[:, 2] - CZ).max()), 5); r['g1RadiusCm'] = round(float(np.hypot(old[:, 1] - CY, old[:, 2] - CZ).max()), 5)
    E = collections.Counter(); Dd = collections.Counter(); vol = 0.0; key = lambda p: tuple(np.round(p, 4))
    for p in pb:
        P = p[:, 0:3] * [1, -1, 1]; ks = [key(x) for x in P]
        for a, b in zip(ks, ks[1:] + ks[:1]): E[(min(a, b), max(a, b))] += 1; Dd[(a, b)] += 1
        for i in range(1, len(P) - 1): vol += np.dot(P[0], np.cross(P[i], P[i + 1])) / 6
    mc = min(float(np.sum(np.cross(p[i, 0:3] - p[0, 0:3], p[i + 1, 0:3] - p[0, 0:3]) ** 2)) for p in pb for i in range(1, len(p) - 1))
    r['closed'] = {'edgesNotTwo': sum(1 for v in E.values() if v != 2), 'edgesSameDirection': sum(1 for v in Dd.values() if v != 1), 'volumeCm3': round(float(-vol), 1), 'minTriangleCross2': mc, 'ueDropLimit': 1e-8}       # build frame mirrors: outward = negative signed volume
    newc = sum(area(p[:, 0:3]) for p in pb if (p[:, 2].mean() - CZ) < 1.2 and abs(np.hypot(p[:, 1].mean() + CY, p[:, 2].mean() - CZ) - RAD) < 0.05)
    oldc = sum(area(pts[off[f]:off[f + 1]]) for f in np.flatnonzero(part == prt) if ('_arc' in piece[f] or piece[f].endswith('_band_rnd')) and pts[off[f]:off[f + 1], 2].mean() - CZ < 1.2)
    r['nestContactCm2'] = {'g1': round(oldc, 1), 'candidate': round(newc, 1)}
    H = np.load(os.path.join(HD, CJ['cores']['A_' + core]['npz']))['verts']; d = []
    for v in new[::1]: d.append(float(np.sqrt(((H - v) ** 2).sum(1)).min()))
    d = np.array(d); r['deviationToHighCm'] = {'max': round(float(d.max()), 3), 'p95': round(float(np.percentile(d, 95)), 3), 'note': 'nearest high vertex; high spacing 0.1-0.2 cm, so this over-reads by up to ~0.1'}
    ok = all(r['metaEqualToG1'][k] for k in keys if k != 'materialMapping') and r['slot'] == 'MI_TL26_ArchiveCore' and mb['uvLayers'] == ['UVMap', 'UV1'] and r['beyondG1BoxCm'] <= 1e-4 and r['maxRadiusCm'] <= r['g1RadiusCm'] + 1e-4 \
        and r['closed']['edgesNotTwo'] == 0 and r['closed']['edgesSameDirection'] == 0 and r['closed']['volumeCm3'] > 0 and mc >= 1e-6 and newc >= 0.97 * oldc
    R[core] = r; OK[core] = bool(ok); ALLUV += [p[:, 6:8] for p in pb]
# uv0 across both cores (one atlas)
RES = 2048; own = np.full((RES, RES), -1, np.int32); multi = 0; neg = 0; allu = np.concatenate(ALLUV)
for pi, u in enumerate(ALLUV):
    a = 0.5 * sum(u[i, 0] * u[(i + 1) % len(u), 1] - u[(i + 1) % len(u), 0] * u[i, 1] for i in range(len(u))); neg += int(a < 0); P = u * RES
    for k in range(1, len(P) - 1):
        T = np.array([P[0], P[k], P[k + 1]]); lo = np.clip(np.floor(T.min(0) - 0.5).astype(int), 0, RES - 1); hi = np.clip(np.ceil(T.max(0) + 0.5).astype(int), 0, RES - 1)
        xs, ys = np.meshgrid(np.arange(lo[0], hi[0] + 1) + 0.5, np.arange(lo[1], hi[1] + 1) + 0.5); (x0, y0), (x1, y1), (x2, y2) = T; dd = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if abs(dd) < 1e-12: continue
        l0 = ((y1 - y2) * (xs - x2) + (x2 - x1) * (ys - y2)) / dd; l1 = ((y2 - y0) * (xs - x2) + (x0 - x2) * (ys - y2)) / dd; ins = (l0 > 1e-6) & (l1 > 1e-6) & (1 - l0 - l1 > 1e-6)
        cy = (ys[ins] - 0.5).astype(int); cx = (xs[ins] - 0.5).astype(int); o = own[cy, cx]; multi += int(((o >= 0) & (o != pi)).sum()); own[cy, cx] = pi
R['uv0'] = {'min': allu.min(0).tolist(), 'max': allu.max(0).tolist(), 'texelsCoveredByTwoPolygons': multi, 'negativeWound': neg, 'coveredFraction': round(float((own >= 0).mean()), 4)}
OK['uv0'] = bool(allu.min() >= 0 and allu.max() <= 1 and multi == 0 and neg in (0, len(ALLUV)))
TX = {}
for k in ('BC', 'ORM', 'N'):
    p = os.path.join(W, 'textures', 'T_TL26_ArchiveCore_%s.png' % k); im = Image.open(p); TX[k] = {'size': list(im.size), 'mode': im.mode, 'sha256': sha(p)}
nn = np.asarray(Image.open(os.path.join(W, 'textures', 'T_TL26_ArchiveCore_N.png'))).astype(float) / 255 * 2 - 1; ln = np.linalg.norm(nn, axis=2)
R['textures'] = {'files': TX, 'normalLength': [round(float(ln.min()), 3), round(float(ln.max()), 3)], 'normalZMin': round(float(nn[..., 2].min()), 3), 'stats': json.load(open(os.path.join(W, 'data', 'texture-stats.json'), encoding='utf-8'))}
OK['textures'] = bool(all(v['size'] == [2048, 2048] and v['mode'] == 'RGB' for v in TX.values()) and nn[..., 2].min() > 0 and 0.97 <= ln.min() and ln.max() <= 1.03)
OK = {k: bool(v) for k, v in OK.items()}; R['ok'] = OK; R['allPassed'] = all(OK.values())
json.dump(R, open(os.path.join(W, 'data', 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o)); print(json.dumps(OK), 'ALL', R['allPassed'])
for core in PARTS: print(core, json.dumps({k: R[core][k] for k in ('candidate', 'beyondG1BoxCm', 'maxRadiusCm', 'g1RadiusCm', 'closed', 'nestContactCm2', 'deviationToHighCm', 'metaEqualToG1')}))
print(json.dumps(R['uv0']))
