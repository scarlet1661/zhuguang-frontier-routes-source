# ART-WORLD-13 candidate-rockmain-p1 (Claude, MAIN583, contract ART-WORLD-13-rockmain-material-main583.json): the single RockMain instance belt_mine/007 gets the accepted
# MAIN578 two-scale photo material (same method as the accepted MAIN579 RockC, re-measured on this mesh). Source = candidate-rocks-p0 SM_W04_Mine_RockMain.fbx (dbf9ee72,
# 1280 triangles, 642 vertices, one slot). Only UV0 (UV / UVIndex) and the UV0 tangent / binormal arrays change; every other FBX record keeps its raw property bytes.
#   UV0  : one metric atlas, S metres per UV unit, all charts at the same scale. The rock is elongated (236 x 144 x 138 m), so the cylinder axis is its LONGEST local axis:
#          the side band = ONE cylinder strip about that axis, cut on the face that points away from the ordinary approach camera (u = angle * Rref with the circumference
#          rounded to a multiple of 15 m, so the macro map and the 3 m photo detail continue across the cut), the two end caps = plan projections along the axis;
#          per-triangle class smoothed over neighbours; shelf-packed with gutters. Nothing is copied from the RockC or mother-rock atlases.
#   macro: 1024 RGBA linear, evaluated in 3D (rock-local metres) at each texel's surface point, so charts meet without a content seam; dilated 16 px. Same channel layout as
#          the MAIN578 macro (R,G = macro tangent normal, DirectX; B = broad tone, 0.5 neutral; A = fracture groove). Height field (metres) = warped 3D slabs with tiny tilts
#          (soft blends in quiet rock, crisp scarps only inside the sparse fracture zones) + low undulation + fine grain - shallow grooves on the kept zone scarps.
#          Nothing follows an axis, latitude or the UV directions: no wrapping band, no sinusoid, no uniform crack web, no baked light.
#   detail: the three MAIN578 photo maps, referenced by path / SHA (not copied, not changed). Parent M_W14_RockTwoScale unchanged; one private instance overrides
#          DetailTiling / SecondTiling (metric scale of THIS atlas) and the Macro texture only.
# Usage: python m9_build.py <out dir> [design]
import sys, os, json, hashlib, math
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as F
OUT = sys.argv[1]; DESIGN = sys.argv[2] if len(sys.argv) > 2 else 'v1'
for d_ in ('fbx', 'textures', 'data'): os.makedirs(os.path.join(OUT, d_), exist_ok=True)
GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); shab = lambda b: hashlib.sha256(b).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-13-rockmain-material-main583.json'); CT = jl(CONP); MAIN = CT['main']; MATC = MAIN['material']
REFS = [MAIN['source'], MAIN['native'], MATC['recipe'], MATC['port'], CT['views'], CT['ordinaryBaseline'], CT['identification'], MAIN['sources']['runtime'], MAIN['sources']['sourceBinding'], MAIN['sources']['assembly']] + MATC['photos']
for r_ in REFS: assert sha(r_['path']) == r_['sha256'], r_['path']
SRCP = MAIN['source']['path']; ROW = MAIN['assembly']; PARENT = jl(MATC['recipe']['path']); PP = PARENT['parameters']; FBXNAME = os.path.basename(SRCP); MNAME = 'T_W13_RockMain583_Macro_M'
assert set(MATC['scalarParameters']) == set(PP) - set(MATC['fixedGraphConstants']) and all(PP[k] == v for k, v in MATC['fixedGraphConstants'].items())
assert np.array_equal(np.array([ROW['xAxisUe'], ROW['yAxisUe'], ROW['zAxisUe']]), np.eye(3)) and ROW['scale'] == 1.0
DS = {'v1': {'detailM': 3.0, 'secondM': 7.5, 'gutterM': 4.0, 'seamMultipleM': 15.0, 'slabM': 32.0, 'tiltQuiet': 0.035, 'tiltZone': 0.09, 'blendQuietM': 5.0, 'blendZoneM': 0.9,
            'fracScaleM': 70.0, 'fracLo': 0.47, 'fracHi': 0.62, 'toneScaleM': 28.0, 'toneRange': 0.34, 'toneBase': 0.564, 'grooveW': 1.1, 'grooveDepth': 0.30, 'undulationScaleM': 15.0, 'undulationM': 0.45,
            'grainScaleM': 2.2, 'grainM': 0.06, 'warpScaleM': 20.0, 'warpM': 7.0, 'seed': 2000}}[DESIGN]
if len(sys.argv) > 3: DS['toneBase'] = float(sys.argv[3])                                 # brightness fit only (see README): python m9_build.py <out> v1 <toneBase>
# ------------------------------------------------------------------ source
arr = lambda nd: F.value(nd.props[0]); put = lambda nd, t, a_: nd.props.__setitem__(0, F.array(t, np.asarray(a_).reshape(-1)))
DOC = F.read(SRCP); new = {'version': DOC['version'], 'top': [F.clone(nd) for nd in DOC['top']], 'footId': DOC['footId']}
g = [n for n in [n for n in new['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]; txt = lambda nd, k: F.value(nd.one(k).props[0])
VR = arr(g.one('Vertices')).reshape(-1, 3); PVI = arr(g.one('PolygonVertexIndex')); assert np.all(PVI[2::3] < 0); CI = PVI.copy(); CI[2::3] = -CI[2::3] - 1; TRI = CI.reshape(-1, 3); NF = len(TRI)
assert NF == MAIN['geometry']['triangles'] and len(VR) == MAIN['geometry']['vertices']
ln = g.one('LayerElementNormal'); NMAP = txt(ln, 'MappingInformationType'); Nn = arr(ln.one('Normals')).reshape(-1, 3)
if txt(ln, 'ReferenceInformationType') == b'IndexToDirect': Nn = Nn[arr(ln.one('NormalsIndex'))]
NRM = Nn[CI] if NMAP == b'ByVertice' else Nn; assert NMAP in (b'ByVertice', b'ByPolygonVertex') and len(NRM) == 3 * NF      # per corner, raw frame
UL = g.one('LayerElementUV'); TL = g.one('LayerElementTangent'); BL = g.one('LayerElementBinormal')
for L_, nm in ((UL, b'UV0'), (TL, b'UV0'), (BL, b'UV0')): assert txt(L_, 'Name') == nm and txt(L_, 'MappingInformationType') == b'ByPolygonVertex'
assert txt(UL, 'ReferenceInformationType') == b'IndexToDirect' and txt(TL, 'ReferenceInformationType') == b'Direct' and len(g.find('LayerElementUV')) == 1
SW = [1, 0, 2]; P = VR[:, SW] / 100.0                                                   # rock-local UE metres (row belt_mine/007: identity axes, scale 1)
NC = NRM.reshape(-1, 3, 3)[:, :, SW]; TN = NC.mean(1); TN /= np.linalg.norm(TN, axis=1)[:, None]; ALL = np.arange(NF)
# ------------------------------------------------------------------ chart frame: c = the longest local axis (cylinder axis), a / b = the other two
lo_, hi_ = P.min(0), P.max(0); EXT = hi_ - lo_; KC = int(np.argmax(EXT)); KA, KB = [k for k in range(3) if k != KC]; AXN = 'xyz'
PA, PB, PCc = P[:, KA], P[:, KB], P[:, KC]; CA, CB = (lo_[KA] + hi_[KA]) / 2, (lo_[KB] + hi_[KB]) / 2
cls = {f: ('capPlus' if TN[f, KC] > 0.6 else 'capMinus' if TN[f, KC] < -0.6 else 'side') for f in ALL}
v2f = {}
for f in ALL:
    for v in TRI[f]: v2f.setdefault(int(v), []).append(int(f))
for _ in range(3):                                                                      # majority filter: no single-triangle islands
    upd = {}
    for f in ALL:
        nb = [h for v in TRI[f] for h in v2f[int(v)] if h != f]; cnt = {}
        for h in nb: cnt[cls[h]] = cnt.get(cls[h], 0) + 1
        best = max(cnt, key=cnt.get) if cnt else cls[f]
        if cnt.get(best, 0) > 2 * cnt.get(cls[f], 0): upd[f] = best
    cls.update(upd)
VJ = jl(CT['views']['path']); NEAR = [v for v in VJ['views'] if v['height'] == 720 and v.get('requiredCapture')][0]
ctr = np.zeros(3); ctr[KA], ctr[KB] = CA, CB; toCam = np.array(NEAR['siteEyeCm']) / 100.0 - np.array(ROW['locationUeCm']) / 100.0 - ctr
CAMDEG = math.degrees(math.atan2(toCam[KB], toCam[KA])); CUTDEG = CAMDEG + 180.0; CAMAXIS = float(toCam[KC] / np.linalg.norm(toCam))      # the camera looks mostly along the axis when |CAMAXIS| is near 1
rad = np.hypot(PA - CA, PB - CB); rmed = float(np.median(rad[np.unique(TRI[[f for f in ALL if cls[f] == 'side']])]))
CIRC = round(2 * math.pi * rmed / DS['seamMultipleM']) * DS['seamMultipleM']; RREF = CIRC / (2 * math.pi)       # circumference = whole number of 3 m and 7.5 m periods
def corner_m(f):                                                                         # metric (u, v) of the three corners in the triangle's chart
    c = cls[f]; t = TRI[f]
    if c == 'side':
        a = (np.degrees(np.arctan2(PB[t] - CB, PA[t] - CA)) - CUTDEG) % 360
        if np.ptp(a) > 180: a = np.where(a > 180, a - 360, a) if (a > 180).sum() < 2 else np.where(a < 180, a + 360, a)       # a triangle across the cut stays whole on its majority side
        return np.stack([np.radians(a) * RREF, PCc[t]], -1)
    if c == 'capPlus': return np.stack([PA[t], PB[t]], -1)
    return np.stack([PA[t], -PB[t]], -1)                                                  # minus cap: mirrored plan, same scale
CM = {f: corner_m(f) for f in ALL}; charts = {}
for f in ALL: charts.setdefault(cls[f], []).append(f)
box = {c: (np.min([CM[f].min(0) for f in fs], 0), np.max([CM[f].max(0) for f in fs], 0)) for c, fs in charts.items()}
GUT = DS['gutterM']; order = sorted(box, key=lambda c: -(box[c][1][0] - box[c][0][0]))
def pack(S):
    x = y = rowh = 0.0; pos = {}
    for c in order:
        w, h = box[c][1] - box[c][0]
        if x + w + GUT > S: x = 0.0; y += rowh + GUT; rowh = 0.0
        if w + GUT > S or y + h + GUT > S: return None
        pos[c] = (x + GUT / 2, y + GUT / 2); x += w + GUT; rowh = max(rowh, h)
    return pos
S = 200.0
while pack(S) is None: S += 5.0
POS = pack(S)
def uv_of(f):
    c = cls[f]; q = CM[f] - box[c][0] + np.array(POS[c]); return np.stack([q[:, 0] / S, 1.0 - q[:, 1] / S], -1)    # v up (image rows top-down)
NEWUV = {f: uv_of(f) for f in ALL}
# ------------------------------------------------------------------ UV0 table (one entry per distinct corner value) + index; tangents per (vertex, chart)
cuv = np.array([NEWUV[f][j] for f in ALL for j in range(3)]); UVT2, UVI2 = np.unique(cuv, axis=0, return_inverse=True); UVI2 = np.asarray(UVI2).reshape(-1); assert np.array_equal(UVT2[UVI2], cuv)
RAW = VR[CI].reshape(-1, 3, 3); acc = {}; TAN = np.zeros((3 * NF, 3)); BIN = np.zeros((3 * NF, 3))
def vkey(f, j): return (int(TRI[f, j]), cls[f], int(round(NEWUV[f][j][0] * 1e6)))       # the cut duplicates a vertex inside the side chart: keyed by its u as well
for f in ALL:
    Pr = RAW[f]; U = NEWUV[f]; e1, e2 = Pr[1] - Pr[0], Pr[2] - Pr[0]; d1, d2 = U[1] - U[0], U[2] - U[0]; r_ = d1[0] * d2[1] - d2[0] * d1[1]; assert abs(r_) > 1e-9, f
    Tt = (e1 * d2[1] - e2 * d1[1]) / r_; Bt = (e2 * d1[0] - e1 * d2[0]) / r_
    for j in range(3): a = acc.setdefault(vkey(f, j), [np.zeros(3), np.zeros(3)]); a[0] += Tt; a[1] += Bt
for f in ALL:
    for j in range(3):
        c = 3 * f + j; n = NRM[c] / np.linalg.norm(NRM[c]); Ta, Ba = acc[vkey(f, j)]; t = Ta - n * (Ta @ n); t /= np.linalg.norm(t); sgn = 1.0 if np.cross(n, t) @ Ba >= 0 else -1.0
        TAN[c] = t; BIN[c] = np.cross(n, t) * sgn
put(UL.one('UV'), 'd', UVT2); put(UL.one('UVIndex'), 'i', UVI2.astype(np.int32)); put(TL.one('Tangents'), 'd', TAN); put(BL.one('Binormals'), 'd', BIN)
data = F.write_bytes(new); FBXO = os.path.join(OUT, 'fbx', FBXNAME); open(FBXO, 'wb').write(data)
# ------------------------------------------------------------------ re-read: every FBX record except the four allowed ones keeps its raw property bytes
def walk(nodes, path='', layer=None):
    out = {}; cnt = {}
    for nd in nodes:
        i = cnt.get(nd.name, 0); cnt[nd.name] = i + 1; key = '%s/%s[%d]' % (path, nd.name, i); lay = layer
        if nd.name.startswith('LayerElement'): nm = nd.find('Name'); lay = (nd.name, F.value(nm[0].props[0]).decode() if nm else '')
        out[key] = (shab(b''.join(bytes(p) for p in nd.props)), len(nd.kids), lay); out.update(walk(nd.kids, key, lay))
    return out
D1 = F.read(FBXO); W0, W1 = walk(DOC['top']), walk(D1['top']); assert list(W0) == list(W1) and DOC['version'] == D1['version'] and DOC['footId'] == D1['footId']
ALLOWED = {('LayerElementUV', 'UV0', 'UV'), ('LayerElementUV', 'UV0', 'UVIndex'), ('LayerElementTangent', 'UV0', 'Tangents'), ('LayerElementBinormal', 'UV0', 'Binormals')}
changed = [k for k in W0 if W0[k][0] != W1[k][0]]; assert all(W0[k][1] == W1[k][1] for k in W0)
rec = lambda k: (W0[k][2][0], W0[k][2][1], k.rsplit('/', 1)[1].split('[')[0]) if W0[k][2] else None
assert all(rec(k) in ALLOWED for k in changed) and len(changed) == 4, changed
g1 = [n for n in [n for n in D1['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]; g0 = [n for n in [n for n in DOC['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]
pairs = [('Vertices', g0.one('Vertices'), g1.one('Vertices')), ('PolygonVertexIndex', g0.one('PolygonVertexIndex'), g1.one('PolygonVertexIndex')), ('Edges', g0.one('Edges'), g1.one('Edges')),
         ('Normals', g0.one('LayerElementNormal').one('Normals'), g1.one('LayerElementNormal').one('Normals')), ('Smoothing', g0.one('LayerElementSmoothing').one('Smoothing'), g1.one('LayerElementSmoothing').one('Smoothing')),
         ('Materials', g0.one('LayerElementMaterial').one('Materials'), g1.one('LayerElementMaterial').one('Materials'))]
if g0.one('LayerElementNormal').find('NormalsIndex'): pairs.append(('NormalsIndex', g0.one('LayerElementNormal').one('NormalsIndex'), g1.one('LayerElementNormal').one('NormalsIndex')))
inv = {k: bool(np.array_equal(arr(a), arr(b))) for k, a, b in pairs}
u1 = arr(g1.one('LayerElementUV').one('UV')).reshape(-1, 2)[arr(g1.one('LayerElementUV').one('UVIndex'))].reshape(-1, 3, 2); ua_, ub_ = u1[:, 1] - u1[:, 0], u1[:, 2] - u1[:, 0]; uva = np.abs(ua_[:, 0] * ub_[:, 1] - ua_[:, 1] * ub_[:, 0]) / 2
t1 = arr(g1.one('LayerElementTangent').one('Tangents')).reshape(-1, 3); b1 = arr(g1.one('LayerElementBinormal').one('Binormals')).reshape(-1, 3); nn = NRM / np.linalg.norm(NRM, axis=1)[:, None]
prot = {'recordsWithChangedBytes': sorted(changed), 'everyOtherRecordByteIdentical': True, 'recordCount': len(W0), 'uvInsideUnitSquare': bool(u1.min() >= 0 and u1.max() <= 1), 'minUvTriangleArea': float(uva.min()),
        'tangentUnit': bool(np.allclose(np.linalg.norm(t1, axis=1), 1, atol=1e-9)), 'binormalUnit': bool(np.allclose(np.linalg.norm(b1, axis=1), 1, atol=1e-9)), 'tangentOrthogonalToNormalMaxAbsDot': float(np.abs(np.einsum('ij,ij->i', t1, nn)).max())}
assert all(inv.values()) and prot['uvInsideUnitSquare'] and prot['minUvTriangleArea'] > 1e-9 and prot['tangentUnit'] and prot['binormalUnit']
# ------------------------------------------------------------------ macro map (1024, RGBA) evaluated in 3D
M = 1024; PXM = S / M; SEED = DS['seed']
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
W2 = {}
for f in ALL:
    q = NEWUV[f] * np.array([M, -M]) + np.array([0, M]); x0, y0 = np.floor(q.min(0)).astype(int); x1, y1 = np.ceil(q.max(0)).astype(int)
    xs, ys = np.meshgrid(np.arange(max(x0, 0), min(x1 + 1, M)), np.arange(max(y0, 0), min(y1 + 1, M))); pc = np.stack([xs.ravel() + 0.5, ys.ravel() + 0.5], -1)
    T0 = np.array([[q[1, 0] - q[0, 0], q[2, 0] - q[0, 0]], [q[1, 1] - q[0, 1], q[2, 1] - q[0, 1]]]); bc = np.linalg.solve(T0, (pc - q[0]).T).T; w = np.stack([1 - bc.sum(1), bc[:, 0], bc[:, 1]], -1); ins = np.all(w >= -1e-4, 1)
    if not ins.any(): continue
    W2.setdefault('p', []).append(w[ins] @ P[TRI[f]]); W2.setdefault('xy', []).append(np.stack([xs.ravel()[ins], ys.ravel()[ins]], -1))
pts = np.concatenate(W2['p']); xy = np.concatenate(W2['xy'])
R = smooth(DS['fracLo'], DS['fracHi'], fbm(pts / DS['fracScaleM'] + 11.7, 4, SEED + 101))   # sparse fracture-zone field (drives slab contrast, scarps, grooves)
warp = np.stack([fbm(pts / DS['warpScaleM'] + k * 3.1, 3, SEED + 500 + k) - 0.5 for k in range(3)], -1) * 2 * DS['warpM']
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
pw_ = pts + warp; c1, c2, i1, i2, dbor = slabs(pw_, DS['slabM'], SEED + 707)
tilt = lambda ids: (np.stack([unit_hash(ids, k) for k in range(3)], -1) - 0.5) * 2
mag = DS['tiltQuiet'] + (DS['tiltZone'] - DS['tiltQuiet']) * R
h1 = ((pw_ - c1) * tilt(i1)).sum(1) * mag; h2 = ((pw_ - c2) * tilt(i2)).sum(1) * mag
bw = DS['blendQuietM'] + (DS['blendZoneM'] - DS['blendQuietM']) * R; wsl = 0.5 + 0.5 * smooth(0.0, 1.0, dbor / bw)                 # soft regions in quiet rock, crisp scarps in zones
pair = np.minimum(i1, i2) * 31 + np.maximum(i1, i2); keep = unit_hash(pair, 9); scarp = (keep < 0.15 + 0.75 * R) * R             # discontinuous: only some borders, only inside zones
groove = (1 - smooth(0.0, DS['grooveW'], dbor)) * scarp
H = (wsl * h1 + (1 - wsl) * h2 + DS['undulationM'] * (fbm(pts / DS['undulationScaleM'], 4, SEED + 808) - 0.5) * 2 + DS['grainM'] * (fbm(pts / DS['grainScaleM'], 3, SEED + 909) - 0.5) * 2 - DS['grooveDepth'] * groove)
tone = np.clip(DS['toneBase'] + DS['toneRange'] * (fbm(pts / DS['toneScaleM'] + 5.3, 4, SEED + 202) - 0.5) * 2 + 0.04 * (unit_hash(i1, 3) - 0.5) * R, 0, 1); crack = np.clip(groove, 0, 1)
Hg = np.full((M, M), np.nan); Hg[xy[:, 1], xy[:, 0]] = H; okg = ~np.isnan(Hg)
def dgrad(Hm, ok):                                                                       # central differences inside the chart, one-sided at its border (metres per metre)
    out = []
    for ax, sgn in ((1, 1.0), (0, -1.0)):                                                # +u = +col, +v = -row (UV v is up)
        a = np.roll(Hm, -1, ax); b = np.roll(Hm, 1, ax); oa = np.roll(ok, -1, ax); ob = np.roll(ok, 1, ax)
        d = np.where(oa & ob, (a - b) / (2 * PXM), np.where(oa, (a - Hm) / PXM, np.where(ob, (Hm - b) / PXM, 0.0))); out.append(sgn * np.nan_to_num(d))
    return out
dHu, dHv = dgrad(Hg, okg); nvec = np.stack([-dHu, -dHv, np.ones_like(dHu)], -1); nvec /= np.linalg.norm(nvec, axis=-1, keepdims=True)
NX, NY = nvec[..., 0][xy[:, 1], xy[:, 0]], nvec[..., 1][xy[:, 1], xy[:, 0]]
img = np.zeros((M, M, 4)); filled = np.zeros((M, M), bool)
img[xy[:, 1], xy[:, 0]] = np.stack([NX * 0.5 + 0.5, -NY * 0.5 + 0.5, tone, crack], -1); filled[xy[:, 1], xy[:, 0]] = True     # DirectX green
SLOPE = np.degrees(np.arctan(np.hypot(NX, NY) / np.maximum(nvec[..., 2][xy[:, 1], xy[:, 0]], 1e-6)))
for _ in range(16):                                                                      # gutter dilation
    nb = np.zeros_like(img); cnt = np.zeros((M, M))
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        sh = np.roll(np.roll(filled, dy, 0), dx, 1); nb += np.roll(np.roll(img, dy, 0), dx, 1) * sh[..., None]; cnt += sh
    grow = (~filled) & (cnt > 0); img[grow] = nb[grow] / cnt[grow][:, None]; filled = filled | grow
img[~filled] = (0.5, 0.5, 0.5, 0.0)                                                    # flat normal, neutral tone, no crack outside every chart
MP = os.path.join(OUT, 'textures', MNAME + '.png'); Image.fromarray(np.round(img * 255).astype(np.uint8), 'RGBA').save(MP)
lat = np.degrees(np.arctan2(pts[:, KB] - CB, pts[:, KA] - CA)); dcut = ((lat - CUTDEG + 180) % 360) - 180       # 3D-evaluated content on both sides of the cylinder cut
# ------------------------------------------------------------------ instance recipe
KP, KS = S / DS['detailM'], S / DS['secondM']; over = {'DetailTiling': round(KP, 4), 'SecondTiling': round(KS, 4)}
recipe = {'schema': 'm9-instance-recipe/1', 'uvMetresPerUnit': S, 'parent': MATC['parent'] + ' (accepted MAIN578 parent, graph unchanged)', 'instance': 'MI_W13_RockMain583_Photo (one new private instance, suggested /Game/World428/RockMain583/Materials/)',
          'slot': 'slot 0 (name %s kept)' % MAIN['geometry']['slots'][0], 'parentRecipe': {'path': rel(MATC['recipe']['path']), 'sha256': MATC['recipe']['sha256']}, 'uePort': {'path': rel(MATC['port']['path']), 'sha256': MATC['port']['sha256']},
          'scalarOverrides': over, 'scalarsKeptAtParentDefault': {k: PP[k] for k in sorted(MATC['scalarParameters']) if k not in over}, 'fixedGraphConstants': MATC['fixedGraphConstants'],
          'textureParameters': {'Macro': MNAME + ' (new, 1024 RGBA linear, NO sRGB, BC7 with alpha, clamp; sampled at UV0 x 1)', 'DetailBC': 'T_W14_RockPhoto_BC (MAIN578, unchanged)', 'DetailN': 'T_W14_RockPhoto_N (MAIN578, unchanged)', 'DetailORM': 'T_W14_RockPhoto_ORM (MAIN578, unchanged)'},
          'reusedPhotos': [{'path': rel(p_['path']), 'sha256': p_['sha256'], 'copied': False} for p_ in MATC['photos']],
          'coordinates': {'UV0': 'mesh UV0 (this FBX): 1 UV unit = %.1f m of rock surface, all charts at the same scale (author frame: v up; UE = (u, 1 - v) per the MAIN578 port note)' % S,
                          'macroChannels': 'R,G = macro tangent-space normal X,Y (DirectX green, tangent +U / bitangent +V of UV0), B = broad tone (0.5 neutral), A = fracture groove; same layout as T_W14_RockMacro_M',
                          'tangentBasis': 'FBX UV0 tangents / binormals; MikkTSpace recompute acceptable'},
          'physicalScale': {'measuredOn': 'this mesh, centimetres -> metres (local extent %.1f x %.1f x %.1f m)' % tuple(EXT), 'detailPeriodM': DS['detailM'], 'secondPeriodM': DS['secondM'], 'macroMetresPerTexel': round(PXM, 4), 'photoWidthMetres': 2.7,
                            'notCopiedFromRockC': 'RockC uses 290 m per UV unit (DetailTiling 96.6667 / SecondTiling 38.6667); these values are %.1f m, %.4f / %.4f' % (S, KP, KS)},
          'macroHeightField': {'units': 'metres, evaluated in 3D (rock-local) at each texel surface point', 'slabsM': DS['slabM'], 'tilt': [DS['tiltQuiet'], DS['tiltZone']], 'borderBlendM': [DS['blendQuietM'], DS['blendZoneM']],
                               'groove': {'widthM': DS['grooveW'], 'depthM': DS['grooveDepth']}, 'undulation': {'scaleM': DS['undulationScaleM'], 'amplitudeM': DS['undulationM']}, 'grain': {'scaleM': DS['grainScaleM'], 'amplitudeM': DS['grainM']},
                               'fractureZone': 'smoothstep(%.2f, %.2f, fbm(p / %.0f m))' % (DS['fracLo'], DS['fracHi'], DS['fracScaleM']),
                               'tone': 'B = %.3f + fbm(p / %.0f m) * +-%.2f (base below 0.5 keeps the visible mean brightness of the old RockMain at the approach view: no overall brightening)' % (DS['toneBase'], DS['toneScaleM'], DS['toneRange']),
                               'normal': 'central differences in atlas texel space (u right, v up), one-sided at chart borders, gutters dilated 16 texels'},
          'budget': {'textureObjects': 4, 'textureSamples': 7, 'newTextures': 1, 'newTextureMipChainMiB_BC7': round(M * M * (4 / 3) / 1048576, 3), 'newMaterialInstances': 1, 'newParents': 0, 'addedTriangles': 0},
          'forbidden': 'no change to the parent graph, the three photo maps, MI_W13_RockMass / MI_W13_RockLoose, the accepted mother-rock instance or the accepted RockC instance'}
json.dump(recipe, open(os.path.join(OUT, 'data', 'instance-recipe.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
A3 = 0.5 * np.linalg.norm(np.cross(P[TRI[:, 1]] - P[TRI[:, 0]], P[TRI[:, 2]] - P[TRI[:, 0]]), axis=1); stretch = np.sqrt((uva * S * S) / A3)        # linear atlas scale per triangle (1 = true size)
corr = lambda a: round(float(np.corrcoef(tone, a)[0, 1]), 3)
REP = {'schema': 'm9-build/1', 'design': DESIGN, 'designValues': DS, 'contract': {'path': rel(CONP), 'sha256': sha(CONP)}, 'source': {'path': rel(SRCP), 'sha256': sha(SRCP)}, 'references': [{'path': rel(r_['path']), 'sha256': r_['sha256']} for r_ in REFS],
       'fbx': {'file': 'fbx/' + FBXNAME, 'sha256': shab(data), 'triangles': NF, 'vertices': len(VR), 'slots': MAIN['geometry']['slots'], 'normalMapping': NMAP.decode()},
       'uv0': {'atlasMetresPerUnit': S, 'localExtentM': EXT.round(1).tolist(), 'cylinderAxis': AXN[KC], 'angleAxes': AXN[KA] + AXN[KB], 'centreM': [round(CA, 2), round(CB, 2)], 'cylinderRefRadiusM': round(RREF, 3), 'medianSideRadiusM': round(rmed, 2), 'circumferenceM': CIRC,
               'cameraAzimuthDeg': round(CAMDEG, 1), 'cameraAlongAxis': round(CAMAXIS, 3), 'cutAzimuthDeg': round(((CUTDEG + 180) % 360) - 180, 1),
               'charts': {c: {'triangles': len(fs), 'sizeM': (box[c][1] - box[c][0]).round(1).tolist(), 'originM': list(POS[c])} for c, fs in charts.items()}, 'gutterM': GUT, 'uvTableEntries': int(len(UVT2)),
               'linearScaleP5P50P95': np.percentile(stretch, [5, 50, 95]).round(3).tolist(), 'macroMetresPerTexel': round(PXM, 4), 'macroDilationTexels': 16, 'atlasCoverage': round(float(len(xy)) / (M * M), 3)},
       'changedFaces': {'count': NF, 'list': 'all %d triangles (the single slot): UV0 + its tangent / binormal corners' % NF}, 'invariantArrays': inv, 'protection': prot,
       'macroStats': {'fractureZoneShare>0.5': round(float((R > 0.5).mean()), 3), 'grooveCoverage>0.5': round(float((crack > 0.5).mean()), 3), 'toneStd': round(float(tone.std()), 3), 'toneP1P99': np.percentile(tone, [1, 99]).round(3).tolist(),
                      'macroSlopeDegP50P95P99': np.percentile(SLOPE, [50, 95, 99]).round(2).tolist(), 'heightRangeM': [round(float(H.min()), 2), round(float(H.max()), 2)],
                      'toneVsAxisCorrXYZ': [corr(pts[:, 0]), corr(pts[:, 1]), corr(pts[:, 2])], 'toneAcrossCutAbsDiff': round(float(abs(tone[(dcut > 0) & (dcut < 2)].mean() - tone[(dcut < 0) & (dcut > -2)].mean())), 4)},
       'textures': {MNAME + '.png': {'sha256': sha(MP), 'size': list(Image.open(MP).size)}}}
json.dump(REP, open(os.path.join(OUT, 'build-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('M9_BUILD', REP['fbx']['sha256'][:12], 'S', S, 'axis', AXN[KC], 'Rref', round(RREF, 2), 'cam', round(CAMDEG, 1), round(CAMAXIS, 2), 'charts', {c: (v['triangles'], v['sizeM']) for c, v in REP['uv0']['charts'].items()}, 'scale', REP['uv0']['linearScaleP5P50P95'], 'cover', REP['uv0']['atlasCoverage'])
print('macro', REP['macroStats']); print('changed', len(changed), 'uvtab', len(UVT2), 'minUvArea', prot['minUvTriangleArea'], 'tdot', prot['tangentOrthogonalToNormalMaxAbsDot'], 'toneBase', DS['toneBase'])
