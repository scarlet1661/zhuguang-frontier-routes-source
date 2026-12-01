# TL26 helm seat B8 formal material A (Claude): checks of the reissued SM_TL26_HelmSeat.fbx and its textures.
#   geometry   polygon for polygon against the frozen B8 FBX (candidate-b8-helm-seat-grey): positions, normals and UV1 per corner, same order; only UV0 and the slot name may differ
#   fbx meta   model properties, global settings, UV layer names and order, one slot named MI_TL26_HelmSeat, material mapping
#   uv0        every corner inside 0..1; texels covered by two different polygons at 2048 (pixel-centre test, edges excluded); smallest gap between islands in texels
#   texel      px / cm per group (from the bake report) and the weave period in texels on the fabric
#   textures   three PNGs 2048 x 2048 RGB 8 bit; BC mean per group = the preview A swatch within 3 %; N unit length, z > 0; ORM channels in range
# Usage: python t3_check.py <B8 package> <work dir> <t2_shots.json>
import sys, os, json, hashlib, collections
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as K
B8, W, SH = sys.argv[1:4]; PT = 'SM_TL26_HelmSeat'; R = {}; OK = {}; GORD = ['pad', 'shell', 'arm', 'grip_band', 'metal', 'dark']; MS = json.load(open(SH, encoding='utf-8'))['matsets']['A']
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
fa, fb = os.path.join(B8, 'fbx', PT + '.fbx'), os.path.join(W, 'fbx', PT + '.fbx'); pa, ma, Va = K.read_fbx(fa); pb, mb, Vb = K.read_fbx(fb)
same_n = len(pa) == len(pb); dpos = dnrm = duv1 = 0.0; sizes = True
for a, b in zip(pa, pb):
    if a.shape != b.shape: sizes = False; continue
    dpos = max(dpos, float(np.abs(a[:, 0:3] - b[:, 0:3]).max())); dnrm = max(dnrm, float(np.abs(a[:, 3:6] - b[:, 3:6]).max())); duv1 = max(duv1, float(np.abs(a[:, 8:10] - b[:, 8:10]).max()))
R['geometry'] = {'base': {'file': 'candidate-b8-helm-seat-grey/fbx/%s.fbx' % PT, 'sha256': sha(fa), 'polygons': len(pa), 'triangles': int(sum(len(p) - 2 for p in pa))}, 'candidate': {'sha256': sha(fb), 'polygons': len(pb), 'triangles': int(sum(len(p) - 2 for p in pb))},
                 'samePolygonCountAndOrder': bool(same_n and sizes), 'maxPositionDiffCm': dpos, 'maxNormalDiff': dnrm, 'maxUV1Diff': duv1, 'vertexArrayEqual': bool(Va.shape == Vb.shape and np.array_equal(Va, Vb))}
OK['geometry'] = bool(same_n and sizes and dpos == 0.0 and dnrm < 1e-6 and duv1 == 0.0)
keys = ['modelName', 'modelProps', 'uvLayers', 'global', 'materialMapping']
eq = lambda a, b: bool(np.array_equal(a, b)) if isinstance(a, np.ndarray) else bool(a == b)
R['fbxMeta'] = {'equalToB8': {k: eq(ma[k], mb[k]) for k in keys}, 'slot': mb['materialName'].split(b'\x00')[0].decode(), 'b8Slot': ma['materialName'].split(b'\x00')[0].decode(), 'uvLayers': mb['uvLayers']}
OK['fbxMeta'] = all(R['fbxMeta']['equalToB8'].values()) and R['fbxMeta']['slot'] == 'MI_TL26_HelmSeat' and mb['uvLayers'] == ['UVMap', 'UV1']
# ---------------------------------------------------------------- uv0
UV = [p[:, 6:8] for p in pb]; allu = np.concatenate(UV); RES = 2048
cnt = np.zeros((RES, RES), np.int32); owner = np.full((RES, RES), -1, np.int32); multi = 0
for pi, u in enumerate(UV):
    P = u * RES                                                            # texel centres at (i + 0.5); v up -> row = RES - 1 - floor(v)
    for k in range(1, len(P) - 1):
        T = np.array([P[0], P[k], P[k + 1]]); lo = np.floor(T.min(0) - 0.5).astype(int); hi = np.ceil(T.max(0) + 0.5).astype(int); lo = np.clip(lo, 0, RES - 1); hi = np.clip(hi, 0, RES - 1)
        xs, ys = np.meshgrid(np.arange(lo[0], hi[0] + 1) + 0.5, np.arange(lo[1], hi[1] + 1) + 0.5); x0, y0 = T[0]; x1, y1 = T[1]; x2, y2 = T[2]; d = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if abs(d) < 1e-12: continue
        l0 = ((y1 - y2) * (xs - x2) + (x2 - x1) * (ys - y2)) / d; l1 = ((y2 - y0) * (xs - x2) + (x0 - x2) * (ys - y2)) / d; l2 = 1 - l0 - l1; ins = (l0 > 1e-6) & (l1 > 1e-6) & (l2 > 1e-6)
        if not ins.any(): continue
        cx = (xs[ins] - 0.5).astype(int); cy = (ys[ins] - 0.5).astype(int); o = owner[cy, cx]; multi += int(((o >= 0) & (o != pi)).sum()); owner[cy, cx] = pi; cnt[cy, cx] += 1
# islands: polygons joined by shared UV edges; gap = smallest texel distance between rasters of different islands
par = list(range(len(UV)))
def fnd(i):
    while par[i] != i: par[i] = par[par[i]]; i = par[i]
    return i
E = {}
for pi, (p, u) in enumerate(zip(pb, UV)):
    for k in range(len(p)):
        a = tuple(np.round(np.r_[p[k, 0:3], u[k]], 5)); b = tuple(np.round(np.r_[p[(k + 1) % len(p), 0:3], u[(k + 1) % len(p)]], 5)); key = (a, b) if a < b else (b, a)
        if key in E: par[fnd(pi)] = fnd(E[key])
        else: E[key] = pi
isl = np.array([fnd(i) for i in range(len(UV))]); nis = len(set(isl.tolist())); imap = np.where(owner >= 0, isl[np.maximum(owner, 0)], -1)
gap = None
for r in range(1, 9):                                                      # smallest Chebyshev gap between texels of two different islands, up to 8 texels
    found = False
    for dy in range(-r, r + 1):
        for dx in (-r, r) if abs(dy) < r else range(-r, r + 1):
            sh_ = np.roll(np.roll(imap, dy, 0), dx, 1); bad = (imap >= 0) & (sh_ >= 0) & (sh_ != imap)
            if bad.any(): found = True; break
        if found: break
    if found: gap = r - 1; break
def fan_areas(Q):
    return [0.5 * ((Q[k] - Q[0])[0] * (Q[k + 1] - Q[0])[1] - (Q[k] - Q[0])[1] * (Q[k + 1] - Q[0])[0]) for k in range(1, len(Q) - 1)]
def own_plane(P):
    nrm = sum(np.cross(P[i], P[(i + 1) % len(P)]) for i in range(len(P))); nrm /= np.linalg.norm(nrm); t1 = P[1] - P[0]; t1 -= nrm * (t1 @ nrm); t1 /= np.linalg.norm(t1); t2 = np.cross(nrm, t1); return np.c_[(P - P[0]) @ t1, (P - P[0]) @ t2]
twist3 = [i for i, p in enumerate(pb) if len(p) > 3 and min(fan_areas(own_plane(p[:, 0:3]))) < 0]                      # quads that cross themselves in their own plane (B8 geometry, kept)
flipuv = [i for i, u in enumerate(UV) if min(fan_areas(u)) < 0]
DZ = np.load(os.path.join(B8, 'data', 'pieces.npz')); PCS = DZ['piece'].astype(str)[DZ['part'].astype(str) == PT]; assert len(PCS) == len(pb)
def twist_info(i):
    t = fan_areas(own_plane(pb[i][:, 0:3])); return {'polygon': i, 'piece': str(PCS[i]), 'areaCm2': round(float(sum(abs(x) for x in t)), 4), 'foldedCm2': round(float(-min(t)), 4)}
ovl = []                                                                   # polygons in overlapping pairs
own2 = np.full((RES, RES), -1, np.int32)
for pi, u in enumerate(UV):
    P = u * RES
    for k in range(1, len(P) - 1):
        T = np.array([P[0], P[k], P[k + 1]]); lo = np.clip(np.floor(T.min(0) - 0.5).astype(int), 0, RES - 1); hi = np.clip(np.ceil(T.max(0) + 0.5).astype(int), 0, RES - 1)
        xs, ys = np.meshgrid(np.arange(lo[0], hi[0] + 1) + 0.5, np.arange(lo[1], hi[1] + 1) + 0.5); x0, y0 = T[0]; x1, y1 = T[1]; x2, y2 = T[2]; d = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if abs(d) < 1e-12: continue
        l0 = ((y1 - y2) * (xs - x2) + (x2 - x1) * (ys - y2)) / d; l1 = ((y2 - y0) * (xs - x2) + (x0 - x2) * (ys - y2)) / d; ins = (l0 > 1e-6) & (l1 > 1e-6) & (1 - l0 - l1 > 1e-6)
        cy = (ys[ins] - 0.5).astype(int); cx = (xs[ins] - 0.5).astype(int); o = own2[cy, cx]
        for q in set(o[(o >= 0) & (o != pi)].tolist()): ovl.append((int(q), pi))
        own2[cy, cx] = pi
explained = all(a in twist3 or b in twist3 for a, b in ovl)
R['uv0'] = {'min': allu.min(0).tolist(), 'max': allu.max(0).tolist(), 'islands': nis, 'texelsCoveredByTwoPolygons': multi, 'overlappingPairs': ovl, 'coveredFraction': round(float((cnt > 0).mean()), 4), 'smallestIslandGapTexels': gap if gap is not None else '>= 8',
            'quadsTwistedInOwnPlane': [twist_info(i) for i in twist3], 'polygonsWithFlippedUVTriangle': flipuv, 'flippedOnlyOnTwistedQuads': bool(set(flipuv) <= set(twist3)), 'overlapsOnlyAtTwistedQuads': bool(explained),
            'note': 'pixel-centre raster at 2048; a gap of g texels means two islands come within g + 1 texel centres of each other. The B8 seat has quads that cross themselves in their own plane (kept: the brief keeps the B8 geometry); such a quad has one fan triangle of opposite sign in ANY flat map, so its UV0 folds the same way and may touch a neighbour'}
OK['uv0'] = bool(allu.min() >= 0 and allu.max() <= 1 and explained and set(flipuv) <= set(twist3) and multi <= 4 and (gap is None or gap >= 4))
# ---------------------------------------------------------------- texel density, textures
UR = json.load(open(os.path.join(W, 'data', 'uv-report.json'), encoding='utf-8')); TS = json.load(open(os.path.join(W, 'data', 'texture-stats.json'), encoding='utf-8'))
R['texel'] = {g: UR['groups'][g]['pxPerCm'] for g in GORD}; R['texel']['weavePeriodTexels'] = round(MS['materials']['pad']['bump']['periodCm'] * UR['groups']['pad']['pxPerCm'], 2)
OK['texel'] = R['texel']['weavePeriodTexels'] >= 4.0
TX = {}
for k in ('BC', 'ORM', 'N'):
    p = os.path.join(W, 'textures', 'T_TL26_HelmSeat_%s.png' % k); im = Image.open(p); TX[k] = {'size': list(im.size), 'mode': im.mode, 'sha256': sha(p), 'bytes': os.path.getsize(p)}
n = np.asarray(Image.open(os.path.join(W, 'textures', 'T_TL26_HelmSeat_N.png'))).astype(float) / 255 * 2 - 1; ln = np.linalg.norm(n, axis=2)
bcdev = {g: round(float(np.max(np.abs(np.array(TS['bcMeanSrgb'][g]) - np.array(MS['materials'][g]['srgb'])) / np.maximum(np.array(MS['materials'][g]['srgb']), 0.05))), 4) for g in GORD}
R['textures'] = {'files': TX, 'bcMeanRelDevFromSwatch': bcdev, 'normalLength': [round(float(ln.min()), 3), round(float(ln.max()), 3)], 'normalZMin': round(float(n[..., 2].min()), 3), 'aoMean': TS['aoMean'], 'coveredFraction': TS['coveredFraction']}
OK['textures'] = all(v['size'] == [2048, 2048] and v['mode'] == 'RGB' for v in TX.values()) and max(bcdev.values()) <= 0.03 and n[..., 2].min() > 0 and 0.97 <= ln.min() and ln.max() <= 1.03
OK = {k: bool(v) for k, v in OK.items()}; R['ok'] = OK; R['allPassed'] = all(OK.values())
json.dump(R, open(os.path.join(W, 'data', 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o)); print(json.dumps(OK), 'ALL', R['allPassed']); print(json.dumps({k: R[k] for k in ('geometry', 'fbxMeta', 'uv0', 'texel')}, indent=1, default=str))
