# ART-WORLD-14 candidate-material-rebuild-p0 (Claude, MAIN578, contract ART-WORLD-14-rock-material-main578.json): measured-photo rock material for the natural slot 0
# (MI_W13_RockMass faces, 5463 triangles) of the installed 9920-triangle SM_W14_MotherRock (candidate-foundation-p0 FBX 4ddf9133, installed r10). Only slot-0 UV0 / UVIndex
# and the UV0 tangent / binormal values change; every vertex, index, normal, smoothing, slot, the cut slot's per-corner UV0 / TBN and the node are copied unchanged.
#   UV0  : one metric atlas, S metres per UV unit: side charts = cylinder about the vertical axis through the rock centre (u = angle * Rref, v = z; two arcs cut at the south
#          and west faces, both away from the two cameras), top chart = plan (x, y), bottom chart = plan at half scale (never seen); per-triangle class smoothed over
#          neighbours (no mosaic); shelf-packed with 10 m gutters. The same UV0 drives the 1K macro map (x1) and the 2K photo detail (xS/3.0 m, plus a rotated xS/7.5 m sample).
#   macro: 1024 RGBA linear, evaluated in 3D at each texel's surface point (seamless across charts), dilated 16 px. A height field (metres) = warped 3D slabs (~60 m) with tiny
#          tilts (soft 8 m blends in quiet rock, crisp 1.2 m scarps where the sparse fracture-zone field fbm(p / 140 m) is high) + 30 m undulation - 0.35 m grooves on the kept
#          zone scarps; its gradient in atlas texel space (u right, v up) gives R,G = macro tangent normal (DirectX), B = broad tone (fbm 55 m, 0.5 neutral, + broken-edge /
#          terrace-rim lightening from smoothed mesh convexity), A = groove (fracture) intensity. Regions, not a uniform crack web; no sinusoid, no per-small-block tilt.
#   detail: Rock Face 03 (Poly Haven, CC0, 2.7 m) referenced by path / SHA: BC = lichen specks replaced by their 8 px surroundings, chroma x0.35 toward a neutral dry grey-brown,
#          tile-scale photo shading flattened (luminance / wrap-blur 256 px), mean matched to the installed T_W13 rock target; N = source DirectX (renormalised, unchanged slopes);
#          ORM = (ARM.R AO, ARM.G roughness, 0 metal). No baked light, no emission, no sinusoid / global band, no uniform crack web.
# Usage: python r8_build.py <out dir> [design]
import sys, os, json, hashlib, math
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as F
OUT = sys.argv[1]; DESIGN = sys.argv[2] if len(sys.argv) > 2 else 'v1'
for d_ in ('fbx', 'textures', 'data'): os.makedirs(os.path.join(OUT, d_), exist_ok=True)
GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); shab = lambda b: hashlib.sha256(b).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-14-rock-material-main578.json'); CT = jl(CONP); MAIN = CT['main']
for s in CT['sources']: assert sha(s['path']) == s['sha256'], s['path']
for k in ('geometry', 'assembly', 'views', 'references', 'photoSource'): assert sha(CT[k]['path']) == CT[k]['sha256'], k
SRCP = MAIN['source']['path']; BASE = jl(CT['geometry']['path']); PHOTO = jl(CT['photoSource']['path'])
for k, m in PHOTO['maps'].items(): assert sha(m['path']) == m['sha256'], k
DS = {'v1': {'S': None, 'detailM': 3.0, 'secondM': 7.5, 'secondRotDeg': 37.0, 'fracScaleM': 140.0, 'fracLo': 0.47, 'fracHi': 0.62, 'toneScaleM': 55.0, 'toneRange': 0.30, 'edgeLight': 0.12,
            'slabM': 60.0, 'tiltQuiet': 0.035, 'tiltZone': 0.085, 'blendQuietM': 8.0, 'blendZoneM': 1.2, 'grooveW': 1.6, 'grooveDepth': 0.35, 'undulationM': 0.8,
            'edgeBreakM': 9.0, 'edgeSmoothIter': 10, 'chroma': 0.35, 'targetLinear': (0.3352, 0.3024, 0.2591)}}[DESIGN]
# ------------------------------------------------------------------ source
arr = lambda nd: F.value(nd.props[0]); put = lambda nd, t, a_: nd.props.__setitem__(0, F.array(t, np.asarray(a_).reshape(-1)))
DOC = F.read(SRCP); new = {'version': DOC['version'], 'top': [F.clone(nd) for nd in DOC['top']], 'footId': DOC['footId']}
g = [n for n in [n for n in new['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]
VR = arr(g.one('Vertices')).reshape(-1, 3); PVI = arr(g.one('PolygonVertexIndex')); assert np.all(PVI[2::3] < 0); CI = PVI.copy(); CI[2::3] = -CI[2::3] - 1; NF = len(CI) // 3; assert NF == BASE['triangles']
ln = g.one('LayerElementNormal'); NRM = arr(ln.one('Normals')).reshape(-1, 3)[arr(ln.one('NormalsIndex'))]
UL = g.one('LayerElementUV'); UVT = arr(UL.one('UV')).reshape(-1, 2); UVI = arr(UL.one('UVIndex')).astype(np.int64); TL = g.one('LayerElementTangent'); BL = g.one('LayerElementBinormal')
TAN = arr(TL.one('Tangents')).reshape(-1, 3).copy(); BIN = arr(BL.one('Binormals')).reshape(-1, 3).copy(); MAT = arr(g.one('LayerElementMaterial').one('Materials')).astype(int)
assert np.bincount(MAT).tolist() == BASE['trianglesBySlot'] and F.value(UL.one('Name').props[0]) == b'UV0'
SW = [1, 0, 2]; P = VR[:, SW] / 100.0                                                   # UE metres (assembly row: origin, identity, scale 1)
NAT = np.where(MAT == 0)[0]; CUT = np.where(MAT == 1)[0]; NC = NRM.reshape(-1, 3, 3)[:, :, SW]; TN = NC.mean(1); TN /= np.linalg.norm(TN, axis=1)[:, None]
TRI = CI.reshape(-1, 3)
# ------------------------------------------------------------------ chart class per natural triangle (smoothed)
cls = {f: ('top' if TN[f, 2] > 0.6 else 'bottom' if TN[f, 2] < -0.6 else 'side') for f in NAT}
v2f = {}
for f in NAT:
    for v in TRI[f]: v2f.setdefault(int(v), []).append(int(f))
for _ in range(3):                                                                      # majority filter: no single-triangle islands
    upd = {}
    for f in NAT:
        nb = [h for v in TRI[f] for h in v2f[int(v)] if h != f]; cnt = {}
        for h in nb: cnt[cls[h]] = cnt.get(cls[h], 0) + 1
        best = max(cnt, key=cnt.get) if cnt else cls[f]
        if cnt.get(best, 0) > 2 * cnt.get(cls[f], 0): upd[f] = best
    cls.update(upd)
lo_, hi_ = P[TRI[NAT]].reshape(-1, 3).min(0), P[TRI[NAT]].reshape(-1, 3).max(0); CX, CY = (lo_[0] + hi_[0]) / 2, (lo_[1] + hi_[1]) / 2
rad = np.hypot(P[:, 0] - CX, P[:, 1] - CY); RREF = float(np.median(rad[np.unique(TRI[[f for f in NAT if cls[f] == 'side']])]))
ang = np.degrees(np.arctan2(P[:, 1] - CY, P[:, 0] - CX))                                 # 0 = +x (approach side)
def side_chart(f):
    a = ang[TRI[f]].mean() if np.ptp(ang[TRI[f]]) < 180 else ((ang[TRI[f]] % 360).mean())
    a = ((a + 90) % 360) - 90                                                            # in [-90, 270)
    return 'sideA' if a < 180 else 'sideB'                                               # A: -90 (south) .. 180 (west), B: 180 .. 270
CH = {f: (side_chart(f) if cls[f] == 'side' else cls[f]) for f in NAT}
def corner_m(f):                                                                         # metric (u, v) of the three corners in the triangle's chart
    c = CH[f]; p = P[TRI[f]]
    if c in ('sideA', 'sideB'):
        a = np.degrees(np.arctan2(p[:, 1] - CY, p[:, 0] - CX)); lo = -90.0 if c == 'sideA' else 180.0; a = (a - lo) % 360
        if np.ptp(a) > 180: a = np.where(a > 180, a - 360, a)
        return np.stack([np.radians(a) * RREF, p[:, 2]], -1)
    if c == 'top': return np.stack([p[:, 0], p[:, 1]], -1)
    return np.stack([p[:, 0], -p[:, 1]], -1) * 0.5                                        # bottom: half scale (unseen)
CM = {f: corner_m(f) for f in NAT}
charts = {}
for f in NAT: charts.setdefault(CH[f], []).append(f)
box = {c: (np.min([CM[f].min(0) for f in fs], 0), np.max([CM[f].max(0) for f in fs], 0)) for c, fs in charts.items()}
GUT = 10.0; order = sorted(box, key=lambda c: -(box[c][1][1] - box[c][0][1]))
def pack(S):
    x = y = rowh = 0.0; pos = {}
    for c in order:
        w, h = box[c][1] - box[c][0]
        if x + w + GUT > S: x = 0.0; y += rowh + GUT; rowh = 0.0
        if w + GUT > S or y + h + GUT > S: return None
        pos[c] = (x + GUT / 2, y + GUT / 2); x += w + GUT; rowh = max(rowh, h)
    return pos
S = 300.0
while pack(S) is None: S += 10.0
POS = pack(S); DS['S'] = S
def uv_of(f):
    c = CH[f]; q = CM[f] - box[c][0] + np.array(POS[c]); return np.stack([q[:, 0] / S, 1.0 - q[:, 1] / S], -1)    # v up (image rows top-down)
NEWUV = {f: uv_of(f) for f in NAT}
# ------------------------------------------------------------------ UV0 table + per-corner index (cut corners untouched)
ncorn = np.array([3 * f + j for f in NAT for j in range(3)]); add = np.array([NEWUV[f][j] for f in NAT for j in range(3)])
UVT2 = np.concatenate([UVT, add]); UVI2 = UVI.copy(); UVI2[ncorn] = len(UVT) + np.arange(len(ncorn))
# tangents: per (vertex, chart) accumulated, then orthonormal to each corner's own normal (raw frame)
RAW = VR[CI].reshape(-1, 3, 3); acc = {}
for f in NAT:
    Pr = RAW[f]; U = NEWUV[f]; e1, e2 = Pr[1] - Pr[0], Pr[2] - Pr[0]; d1, d2 = U[1] - U[0], U[2] - U[0]; r_ = d1[0] * d2[1] - d2[0] * d1[1]; assert abs(r_) > 1e-14, f
    Tt = (e1 * d2[1] - e2 * d1[1]) / r_; Bt = (e2 * d1[0] - e1 * d2[0]) / r_
    for j in range(3): k = (int(TRI[f, j]), CH[f]); a = acc.setdefault(k, [np.zeros(3), np.zeros(3)]); a[0] += Tt; a[1] += Bt
for f in NAT:
    for j in range(3):
        c = 3 * f + j; n = NRM[c] / np.linalg.norm(NRM[c]); Ta, Ba = acc[(int(TRI[f, j]), CH[f])]; t = Ta - n * (Ta @ n); t /= np.linalg.norm(t); sgn = 1.0 if np.cross(n, t) @ Ba >= 0 else -1.0
        TAN[c] = t; BIN[c] = np.cross(n, t) * sgn
put(UL.one('UV'), 'd', UVT2); put(UL.one('UVIndex'), 'i', UVI2.astype(np.int32)); put(TL.one('Tangents'), 'd', TAN); put(BL.one('Binormals'), 'd', BIN)
data = F.write_bytes(new); FBXO = os.path.join(OUT, 'fbx', 'SM_W14_MotherRock.fbx'); open(FBXO, 'wb').write(data)
# ------------------------------------------------------------------ re-read: invariants, whitelist, per-corner protection
def arrays(path):
    d2 = F.read(path); gg = [n for n in [n for n in d2['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]; out = {}
    for k in gg.kids:
        if k.name in ('Vertices', 'PolygonVertexIndex', 'Edges'): out[k.name] = np.asarray(arr(k))
        elif k.name.startswith('LayerElement'):
            nm = F.value(k.one('Name').props[0]).decode() if k.one('Name') is not None else ''
            for c in k.kids:
                if c.props and chr(c.props[0][0]) in 'dfil' and c.name != 'Version': out['%s[%s].%s' % (k.name, nm, c.name)] = np.asarray(arr(c))
    return out
A0, A1 = arrays(SRCP), arrays(FBXO); assert set(A0) == set(A1)
diff = {k: {'sourceSha256': shab(np.ascontiguousarray(A0[k]).tobytes()), 'candidateSha256': shab(np.ascontiguousarray(A1[k]).tobytes()), 'changed': not (A0[k].shape == A1[k].shape and np.array_equal(A0[k], A1[k]))} for k in sorted(A0)}
WL = {'LayerElementUV[UV0].UV', 'LayerElementUV[UV0].UVIndex', 'LayerElementTangent[UV0].Tangents', 'LayerElementBinormal[UV0].Binormals'}
changed = {k for k, v in diff.items() if v['changed']}; assert changed <= WL, changed - WL
cc = np.array([3 * f + j for f in CUT for j in range(3)])
u0, u1 = A0['LayerElementUV[UV0].UV'].reshape(-1, 2), A1['LayerElementUV[UV0].UV'].reshape(-1, 2); i0, i1 = A0['LayerElementUV[UV0].UVIndex'], A1['LayerElementUV[UV0].UVIndex']
cutuv = u1[i1[cc]]; prot = {'cutCornerUV0Identical': bool(np.array_equal(u0[i0[cc]], cutuv)), 'cutCornerUV0SHA256': shab(np.ascontiguousarray(cutuv).tobytes()), 'cutCornerUVIndexIdentical': bool(np.array_equal(i0[cc], i1[cc])),
        'cutTangentsIdentical': bool(np.array_equal(A0['LayerElementTangent[UV0].Tangents'].reshape(-1, 3)[cc], A1['LayerElementTangent[UV0].Tangents'].reshape(-1, 3)[cc])),
        'cutBinormalsIdentical': bool(np.array_equal(A0['LayerElementBinormal[UV0].Binormals'].reshape(-1, 3)[cc], A1['LayerElementBinormal[UV0].Binormals'].reshape(-1, 3)[cc])), 'uvTablePrefixIdentical': bool(np.array_equal(u1[:len(u0)], u0))}
inv = {}; DC = F.read(FBXO)                                                              # engineering baseline convention: sha256 of the node's raw property bytes
for key, want in BASE['invariantNodes'].items():
    nodes = DC['top']; nd = None
    for part in key.split('/'):
        nm, ix = part[:-1].split('['); nd = [n for n in (nodes if nd is None else nd.kids) if n.name == nm][int(ix)]
    inv[key] = shab(bytes(nd.props[0])) == want
assert all(prot.values()) and all(inv.values()), (prot, inv)
# ------------------------------------------------------------------ macro map (1024, RGBA) evaluated in 3D
M = 1024; PXM = S / M
def hash3(ix, iy, iz, seed):
    h = (ix * 73856093) ^ (iy * 19349663) ^ (iz * 83492791) ^ (seed * 2654435761); h = (h ^ (h >> 13)) * 1274126177; return ((h ^ (h >> 16)) & 0xFFFFFF) / float(0xFFFFFF)
def vnoise(p, seed):
    i = np.floor(p).astype(np.int64); t = p - i; t = t * t * (3 - 2 * t); out = 0.0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (t[:, 0] if dx else 1 - t[:, 0]) * (t[:, 1] if dy else 1 - t[:, 1]) * (t[:, 2] if dz else 1 - t[:, 2]); out = out + w * hash3(i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz, seed)
    return out
def fbm(p, oct_, seed):
    s, a, tot = 0.0, 1.0, 0.0
    for o in range(oct_): s = s + a * vnoise(p * (2 ** o) + o * 17.3, seed + o); tot += a; a *= 0.5
    return s / tot
smooth = lambda e0, e1, x: np.clip((x - e0) / (e1 - e0), 0, 1) ** 2 * (3 - 2 * np.clip((x - e0) / (e1 - e0), 0, 1))
def voronoi_cracks(p, cell, seed):                                                      # distance-to-border in a warped 3D Voronoi (metres) + pair id hash
    q = p / cell; i = np.floor(q).astype(np.int64); F1 = np.full(len(p), 9.0); F2 = np.full(len(p), 9.0); I1 = np.zeros(len(p), np.int64); I2 = np.zeros(len(p), np.int64)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                c = i + np.array([dx, dy, dz]); fp = c + np.stack([hash3(c[:, 0], c[:, 1], c[:, 2], seed + k) for k in range(3)], -1); d = np.linalg.norm(q - fp, axis=1); cid = (c[:, 0] * 92837111) ^ (c[:, 1] * 689287499) ^ (c[:, 2] * 283923481)
                m1 = d < F1; F2 = np.where(m1, F1, np.minimum(F2, d)); I2 = np.where(m1, I1, np.where(d < F2, cid, I2)); F1 = np.where(m1, d, F1); I1 = np.where(m1, cid, I1)
    pair = np.minimum(I1, I2) * 31 + np.maximum(I1, I2); keep = ((pair ^ (pair >> 11)) * 2654435761 & 0xFFFF) / 65535.0
    return (F2 - F1) * cell / 2, keep
# per-vertex convexity (natural vertices), cut-rim vertices
VN = np.zeros((len(P), 3)); VC = np.zeros(len(P))
for f in NAT:
    for j in range(3): VN[TRI[f, j]] += NC[f, j]; VC[TRI[f, j]] += 1
VN = VN / np.maximum(np.linalg.norm(VN, axis=1, keepdims=True), 1e-9); cv = np.zeros(len(P)); cn = np.zeros(len(P))
for f in NAT:
    for j in range(3):
        a, b = TRI[f, j], TRI[f, (j + 1) % 3]; e = P[a] - P[b]; L2 = e @ e
        if L2 < 1e-9: continue
        k = (VN[a] - VN[b]) @ e / L2; cv[a] += k; cv[b] += k; cn[a] += 1; cn[b] += 1
cv = cv / np.maximum(cn, 1); rim = np.zeros(len(P)); rim[np.unique(TRI[CUT])] = 1.0
NBR = {}                                                                                 # neighbour-averaged convexity: the ring-built sides alternate per ring, raw values would print vertical stripes
for f in NAT:
    for j in range(3): a, b = int(TRI[f, j]), int(TRI[f, (j + 1) % 3]); NBR.setdefault(a, set()).add(b); NBR.setdefault(b, set()).add(a)
nv = np.array(sorted(NBR)); nl = [np.array(sorted(NBR[v])) for v in nv]
for _ in range(DS['edgeSmoothIter']):
    cv2 = cv.copy()
    for v, nb in zip(nv, nl): cv2[v] = 0.5 * cv[v] + 0.5 * cv[nb].mean()
    cv = cv2
cvn = np.clip(cv / max(np.percentile(cv[VC > 0], 95), 1e-6), -1, 1)
img = np.zeros((M, M, 4)); filled = np.zeros((M, M), bool); W2 = {}
for f in NAT:
    q = NEWUV[f] * np.array([M, -M]) + np.array([0, M]); x0, y0 = np.floor(q.min(0)).astype(int); x1, y1 = np.ceil(q.max(0)).astype(int)
    xs, ys = np.meshgrid(np.arange(max(x0, 0), min(x1 + 1, M)), np.arange(max(y0, 0), min(y1 + 1, M))); pc = np.stack([xs.ravel() + 0.5, ys.ravel() + 0.5], -1)
    if not len(pc): continue
    T0 = np.array([[q[1, 0] - q[0, 0], q[2, 0] - q[0, 0]], [q[1, 1] - q[0, 1], q[2, 1] - q[0, 1]]]); det = np.linalg.det(T0)
    if abs(det) < 1e-12: continue
    bc = np.linalg.solve(T0, (pc - q[0]).T).T; w = np.stack([1 - bc.sum(1), bc[:, 0], bc[:, 1]], -1); ins = np.all(w >= -1e-4, 1)
    if not ins.any(): continue
    w = w[ins]; px, py = xs.ravel()[ins], ys.ravel()[ins]; pts = w @ P[TRI[f]]; W2.setdefault('p', []).append(pts); W2.setdefault('xy', []).append(np.stack([px, py], -1))
    W2.setdefault('cv', []).append(w @ cvn[TRI[f]]); W2.setdefault('rim', []).append(w @ rim[TRI[f]])
pts = np.concatenate(W2['p']); xy = np.concatenate(W2['xy']); cvp = np.concatenate(W2['cv']); rimp = np.concatenate(W2['rim'])
R = smooth(DS['fracLo'], DS['fracHi'], fbm(pts / DS['fracScaleM'], 4, 101))          # fracture-zone density (drives slab contrast, scarps, cracks)
edge = np.clip(smooth(0.25, 0.85, cvp + 0.30 * (fbm(pts / DS['edgeBreakM'], 3, 303) - 0.5)) + 0.8 * smooth(0.35, 1.0, rimp) * smooth(0.3, 0.7, fbm(pts / 6.0, 2, 404)), 0, 1)
warp = np.stack([fbm(pts / 40.0 + k * 3.1, 3, 500 + k) - 0.5 for k in range(3)], -1) * 14.0
def slabs(p, cell, seed):                                                                # nearest / second cell centres + border distance (m), cell ids
    q = p / cell; i = np.floor(q).astype(np.int64); F1 = np.full(len(p), 9.0); F2 = np.full(len(p), 9.0); C1 = np.zeros((len(p), 3)); C2 = np.zeros((len(p), 3)); I1 = np.zeros(len(p), np.int64); I2 = np.zeros(len(p), np.int64)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                c = i + np.array([dx, dy, dz]); fp = c + np.stack([hash3(c[:, 0], c[:, 1], c[:, 2], seed + k) for k in range(3)], -1); d = np.linalg.norm(q - fp, axis=1); cid = (c[:, 0] * 92837111) ^ (c[:, 1] * 689287499) ^ (c[:, 2] * 283923481)
                m1 = d < F1; m2 = (~m1) & (d < F2)
                F2 = np.where(m1, F1, np.where(m2, d, F2)); C2 = np.where(m1[:, None], C1, np.where(m2[:, None], fp, C2)); I2 = np.where(m1, I1, np.where(m2, cid, I2))
                F1 = np.where(m1, d, F1); C1 = np.where(m1[:, None], fp, C1); I1 = np.where(m1, cid, I1)
    return C1 * cell, C2 * cell, I1, I2, (F2 - F1) * cell / 2
def unit_hash(ids, k): return ((ids * (2654435761 + 97 * k)) ^ (ids >> 7)) % 1000003 / 1000003.0
pw_ = pts + warp; c1, c2, i1, i2, dbor = slabs(pw_, DS['slabM'], 707)
tilt = lambda ids: (np.stack([unit_hash(ids, k) for k in range(3)], -1) - 0.5) * 2
mag = DS['tiltQuiet'] + (DS['tiltZone'] - DS['tiltQuiet']) * R
h1 = ((pw_ - c1) * tilt(i1)).sum(1) * mag; h2 = ((pw_ - c2) * tilt(i2)).sum(1) * mag
bw = DS['blendQuietM'] + (DS['blendZoneM'] - DS['blendQuietM']) * R; wsl = 0.5 + 0.5 * smooth(0.0, 1.0, dbor / bw)                 # soft regions in quiet rock, crisp scarps in zones
pair = np.minimum(i1, i2) * 31 + np.maximum(i1, i2); keep = unit_hash(pair, 9); scarp = (keep < 0.15 + 0.75 * R) * R
groove = (1 - smooth(0.0, DS['grooveW'], dbor)) * scarp
H = wsl * h1 + (1 - wsl) * h2 + DS['undulationM'] * (fbm(pts / 30.0, 4, 808) - 0.5) - DS['grooveDepth'] * groove
tone = np.clip(0.5 + DS['toneRange'] * (fbm(pts / DS['toneScaleM'], 4, 202) - 0.5) * 2 + DS['edgeLight'] * edge + 0.04 * (unit_hash(i1, 3) - 0.5) * R, 0, 1)
crack = np.clip(groove, 0, 1)
Hg = np.full((M, M), np.nan); Hg[xy[:, 1], xy[:, 0]] = H; okg = ~np.isnan(Hg)
def dgrad(Hm, ok):                                                                       # central differences inside the chart, one-sided at its border (metres per metre)
    out = []
    for ax, sgn in ((1, 1.0), (0, -1.0)):                                                # +u = +col, +v = -row (UV v is up)
        a = np.roll(Hm, -1, ax); b = np.roll(Hm, 1, ax); oa = np.roll(ok, -1, ax); ob = np.roll(ok, 1, ax)
        d = np.where(oa & ob, (a - b) / (2 * PXM), np.where(oa, (a - Hm) / PXM, np.where(ob, (Hm - b) / PXM, 0.0))); out.append(sgn * np.nan_to_num(d))
    return out
dHu, dHv = dgrad(Hg, okg); nvec = np.stack([-dHu, -dHv, np.ones_like(dHu)], -1); nvec /= np.linalg.norm(nvec, axis=-1, keepdims=True)
NX, NY = nvec[..., 0][xy[:, 1], xy[:, 0]], nvec[..., 1][xy[:, 1], xy[:, 0]]
img[xy[:, 1], xy[:, 0]] = np.stack([NX * 0.5 + 0.5, -NY * 0.5 + 0.5, tone, crack], -1); filled[xy[:, 1], xy[:, 0]] = True     # DirectX green
SLOPE = np.degrees(np.arctan(np.hypot(NX, NY) / np.maximum(nvec[..., 2][xy[:, 1], xy[:, 0]], 1e-6)))
for _ in range(16):                                                                      # gutter dilation
    nb = np.zeros_like(img); cnt = np.zeros((M, M))
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        sh = np.roll(np.roll(filled, dy, 0), dx, 1); nb += np.roll(np.roll(img, dy, 0), dx, 1) * sh[..., None]; cnt += sh
    grow = (~filled) & (cnt > 0); img[grow] = nb[grow] / cnt[grow][:, None]; filled = filled | grow
img[~filled] = (0.5, 0.5, 0.5, 0.0)                                                    # flat normal, neutral tone, no crack outside every chart
MP = os.path.join(OUT, 'textures', 'T_W14_RockMacro_M.png'); Image.fromarray(np.round(img * 255).astype(np.uint8), 'RGBA').save(MP)
# ------------------------------------------------------------------ detail maps (2048) from the referenced photo set
srgb2lin = lambda c: np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4); lin2srgb = lambda c: np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(np.clip(c, 0, None), 1 / 2.4) - 0.055)
def wrapblur(a, s):
    n = a.shape[0]; f = np.fft.fftfreq(n); G = np.exp(-2 * (np.pi * s) ** 2 * (f[:, None] ** 2 + f[None, :] ** 2))
    return np.stack([np.real(np.fft.ifft2(np.fft.fft2(a[..., k]) * G)) for k in range(a.shape[-1])], -1) if a.ndim == 3 else np.real(np.fft.ifft2(np.fft.fft2(a) * G))
dif = np.asarray(Image.open(PHOTO['maps']['Diffuse']['path']).convert('RGB')).astype(np.float64) / 255; lin = srgb2lin(dif)
r_, g_, b_ = lin[..., 0], lin[..., 1], lin[..., 2]; lich = (g_ > 0.92 * r_) & (g_ > 1.12 * b_)                 # green / yellow-green lichen specks
lichen = np.clip(wrapblur(lich.astype(float), 1.5) * 3, 0, 1); lin = lin * (1 - lichen[..., None]) + wrapblur(lin, 8.0) * lichen[..., None]
Y = lin @ np.array([0.2126, 0.7152, 0.0722]); Yf = Y / np.maximum(wrapblur(Y, 256.0), 1e-4) * Y.mean()            # tile-scale photo shading flattened
chroma = lin / np.maximum(Y[..., None], 1e-5); tgt = np.array(DS['targetLinear']); tch = tgt / (tgt @ np.array([0.2126, 0.7152, 0.0722]))
ch2 = tch + DS['chroma'] * (chroma - chroma.reshape(-1, 3).mean(0)); bcl = Yf[..., None] * ch2; bcl *= (tgt @ np.array([0.2126, 0.7152, 0.0722])) / (bcl @ np.array([0.2126, 0.7152, 0.0722])).mean()
BCP = os.path.join(OUT, 'textures', 'T_W14_RockPhoto_BC.png'); Image.fromarray(np.round(np.clip(lin2srgb(np.clip(bcl, 0, 1)), 0, 1) * 255).astype(np.uint8), 'RGB').save(BCP)
nrm = np.asarray(Image.open(PHOTO['maps']['nor_dx']['path']).convert('RGB')).astype(np.float64) / 255 * 2 - 1; nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)
NP_ = os.path.join(OUT, 'textures', 'T_W14_RockPhoto_N.png'); Image.fromarray(np.round((nrm * 0.5 + 0.5) * 255).astype(np.uint8), 'RGB').save(NP_)
armi = np.asarray(Image.open(PHOTO['maps']['arm']['path']).convert('RGB')).astype(np.uint8); orm = np.stack([armi[..., 0], armi[..., 1], np.zeros_like(armi[..., 0])], -1)
OP = os.path.join(OUT, 'textures', 'T_W14_RockPhoto_ORM.png'); Image.fromarray(orm, 'RGB').save(OP)
# ------------------------------------------------------------------ recipe / bindings / identity
KP, KS = S / DS['detailM'], S / DS['secondM']
recipe = {'schema': 'r8-material-recipe/1', 'uvMetresPerUnit': S, 'parent': 'M_W14_RockTwoScale (new private parent; Codex builds it natively)', 'instance': 'MI_W14_RockPhoto', 'slot': 'slot 0 (name MI_W13_RockMass kept), slot 1 MI_W11_CutFace unchanged',
          'coordinates': {'UV0': 'mesh UV0 (this FBX): 1 UV unit = %.1f m of rock surface (metric atlas; bottom chart half scale)' % S, 'tangentBasis': 'mesh UV0 tangents / binormals from the FBX (MikkTSpace recompute acceptable); all normals are tangent-space DirectX (green down), normalFlipGreen false'},
          'textures': {'Macro': 'T_W14_RockMacro_M 1024 RGBA linear, NO sRGB, sampled at UV0 x 1, clamp: R,G = macro tangent-space normal X,Y (DirectX: green = -Y, tangent +U, bitangent +V of UV0), B = broad tone (0.5 neutral; includes broken-edge / terrace-rim lightening), A = fracture groove intensity; keep uncompressed or BC7 (BC5-like quality on RG)',
                       'DetailBC': 'T_W14_RockPhoto_BC 2048 sRGB BC1, wrap', 'DetailN': 'T_W14_RockPhoto_N 2048 Normal BC5 (DirectX), wrap', 'DetailORM': 'T_W14_RockPhoto_ORM 2048 Masks BC1 linear: R AO, G roughness, B metal (0), wrap'},
          'parameters': {'DetailTiling': round(KP, 4), 'SecondTiling': round(KS, 4), 'SecondRotationDeg': DS['secondRotDeg'], 'SecondOffset': [0.37, 0.61], 'SecondWeight': 0.35, 'ToneAmount': 1.0, 'CrackDarken': 0.35,
                         'MacroNormal': 1.0, 'DetailNormal': 0.55, 'DetailNormalCrack': 0.45, 'SecondNormal': 0.45, 'CrackRough': 0.06},
          'math': ['uvP = UV0 * DetailTiling', 'uvS = rotate(UV0 * SecondTiling, SecondRotationDeg) + SecondOffset', 'm = Macro(UV0)',
                   'bc = lerp(DetailBC(uvP), DetailBC(uvS), SecondWeight) * (1 + ToneAmount * 2 * (m.B - 0.5)) * (1 - CrackDarken * m.A)',
                   'nM = (2 m.R - 1, -(2 m.G - 1)) * MacroNormal; nP = decodeDX(DetailN(uvP)).xy * (DetailNormal + DetailNormalCrack * m.A); nS = rotate(decodeDX(DetailN(uvS)).xy, -SecondRotationDeg) * SecondNormal',
                   'N = normalize(float3(nM + nP + nS, 1))   (UDN blend, all in the UV0 tangent space; decodeDX flips green)',
                   'roughness = clamp(lerp(DetailORM(uvP).g, DetailORM(uvS).g, SecondWeight) + CrackRough * m.A, 0.6, 0.98); metallic = 0; AO = DetailORM(uvP).r (indirect only)'],
          'macroHeightField': {'units': 'metres, evaluated in 3D at each texel surface point (seamless across charts)', 'slabsM': DS['slabM'], 'tilt': [DS['tiltQuiet'], DS['tiltZone']], 'borderBlendM': [DS['blendQuietM'], DS['blendZoneM']],
                               'groove': {'widthM': DS['grooveW'], 'depthM': DS['grooveDepth']}, 'undulationM': DS['undulationM'], 'fractureZone': 'smoothstep(%.2f, %.2f, fbm(p / %.0f m))' % (DS['fracLo'], DS['fracHi'], DS['fracScaleM']),
                               'normal': 'central differences in atlas texel space (u right, v up), metres per metre, one-sided at chart borders, gutters dilated 16 texels'},
          'forbidden': 'no WPO / displacement / tessellation / parallax / opacity / emissive / custom HLSL; no change to shared parents',
          'samplerBudget': '4 texture objects, 7 samples (Macro x1, BC x2, N x2, ORM x2)'}
json.dump(recipe, open(os.path.join(OUT, 'data', 'material-recipe.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
REP = {'schema': 'r8-build/1', 'design': DESIGN, 'designValues': DS, 'contract': {'path': rel(CONP), 'sha256': sha(CONP)}, 'source': {'path': rel(SRCP), 'sha256': sha(SRCP)},
       'fbx': {'file': 'fbx/SM_W14_MotherRock.fbx', 'sha256': shab(data), 'triangles': NF, 'slots': BASE['slots'], 'trianglesBySlot': BASE['trianglesBySlot']},
       'uv0': {'atlasMetresPerUnit': S, 'cylinderRefRadiusM': round(RREF, 2), 'centreXYm': [round(CX, 2), round(CY, 2)], 'charts': {c: {'triangles': len(fs), 'sizeM': (box[c][1] - box[c][0]).round(1).tolist(), 'originM': list(POS[c])} for c, fs in charts.items()},
               'gutterM': GUT, 'detailPeriodM': DS['detailM'], 'secondPeriodM': DS['secondM'], 'macroMetresPerTexel': round(PXM, 3), 'macroDilationTexels': 16},
       'changedFaces': {'natural slot 0': len(NAT), 'list': 'every slot-0 triangle (all natural faces); slot-1 cut faces untouched', 'cut slot 1': len(CUT)}, 'arrays': diff, 'changedArrays': sorted(changed), 'protection': prot, 'invariantNodes': inv,
       'macroStats': {'fractureZoneShare>0.5': round(float((R > 0.5).mean()), 3), 'grooveCoverage>0.5': round(float((crack > 0.5).mean()), 3), 'edgeShare>0.5': round(float((edge > 0.5).mean()), 3), 'toneStd': round(float(tone.std()), 3),
                      'macroSlopeDegP50P95P99': np.percentile(SLOPE, [50, 95, 99]).round(2).tolist(), 'heightRangeM': [round(float(H.min()), 2), round(float(H.max()), 2)]},
       'textures': {os.path.basename(p): {'sha256': sha(p), 'size': list(Image.open(p).size)} for p in (MP, BCP, NP_, OP)},
       'detailStats': {'lichenSpeckShare': round(float(lich.mean()), 4), 'bcMeanLinear': bcl.reshape(-1, 3).mean(0).round(4).tolist(), 'targetLinear': list(DS['targetLinear'])},
       'photo': {k: {'path': rel(m['path']), 'sha256': m['sha256']} for k, m in PHOTO['maps'].items()}, 'photoLicense': PHOTO['license'], 'photoAuthors': PHOTO['authors'], 'photoWidthMetres': PHOTO['widthMetres']}
json.dump(REP, open(os.path.join(OUT, 'build-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
np.savez_compressed(os.path.join(OUT, 'data', 'render.npz'), nat_uv=np.stack([NEWUV[f] for f in NAT]), nat=NAT)
print('R8_BUILD', REP['fbx']['sha256'][:12], 'S', S, 'Rref', round(RREF, 1), 'charts', {c: v['sizeM'] for c, v in REP['uv0']['charts'].items()}, 'macro', REP['macroStats'], 'detail', REP['detailStats'], 'changed', sorted(changed))
