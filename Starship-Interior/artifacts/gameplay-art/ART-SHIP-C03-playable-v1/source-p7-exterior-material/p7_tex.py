# ART-SHIP-C03 candidate-p7-exterior-material (Claude, MAIN465): step 2 - the one 2048 texture set (BaseColor sRGB, DirectX Normal, ORM).
# Every texel is rasterised from the new UV0 back onto the frozen surface, and its value is a function of the 3D point, the frozen slot and the
# frozen piece it lies on - so neighbouring UV islands agree along every seam by construction and nothing repeats. Gutters are filled with the
# nearest island texel (jump flooding). Numbers below are base colours (sRGB) and PBR values; there is no text, decal, dirt or emission.
# Usage: python p7_tex.py <work dir> <attempt tag>
import sys, os, json, math
import numpy as np
from PIL import Image
SRCDIR = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, SRCDIR); import k6_fbxio as K
WORK, TAG = sys.argv[1], sys.argv[2]; SHIP = os.path.dirname(SRCDIR); RES = 2048
SRC = {'SM_C03_Hull': os.path.join(SHIP, 'candidate-p4-windshield', 'fbx', 'SM_C03_Hull.fbx'), 'SM_C03_CargoDoor_Fore': os.path.join(SHIP, 'staging-p0', 'fbx', 'SM_C03_CargoDoor_Fore.fbx'),
       'SM_C03_CargoDoor_Aft': os.path.join(SHIP, 'staging-p0', 'fbx', 'SM_C03_CargoDoor_Aft.fbx')}
SLOTS = ['mat_0028', 'mat_0000', 'mat_0004', 'mat_0003']
P4 = json.load(open(os.path.join(SHIP, 'candidate-p4-windshield', 'data', 'p4.json'), encoding='utf-8')); L0 = json.load(open(os.path.join(SHIP, 'staging-p0', 'data', 'layout.json'), encoding='utf-8'))
HATCH = {h['id']: h for h in L0['layout']['hatches']}
# ------------------------------------------------------------------ the look (sRGB base colour, roughness, metallic) per surface class
ATTEMPT = 2 if TAG.endswith('2') else 1
LOOK = {'coat':     ((0.315, 0.385, 0.425), 0.52, 0.0) if ATTEMPT == 1 else ((0.245, 0.318, 0.365), 0.50, 0.0),   # grey-blue fore / aft coat (attempt 2: v2.1 depth)
        'reefer':   ((0.735, 0.752, 0.740), 0.66, 0.0) if ATTEMPT == 1 else ((0.640, 0.658, 0.648), 0.68, 0.0),   # insulated reefer module: light, matte, not white
        'fairing':  ((0.660, 0.680, 0.675), 0.60, 0.0) if ATTEMPT == 1 else ((0.560, 0.580, 0.580), 0.60, 0.0),   # cooling fairing on the reefer roof
        'belly':    ((0.118, 0.141, 0.158), 0.60, 0.0),   # underside and lower fold
        'tailcap':  ((0.130, 0.142, 0.152), 0.56, 0.0),   # aft face around the nozzles
        'radiator': ((0.085, 0.095, 0.105), 0.42, 0.35),  # radiator panels
        'louvre':   ((0.300, 0.312, 0.322), 0.44, 1.0),   # vent bars, darker bare metal
        'nozzle':   ((0.330, 0.330, 0.340), 0.48, 1.0),   # nozzles and aux exhaust, heat-dulled bare metal
        'lip':      ((0.100, 0.100, 0.110), 0.45, 0.5),   # nozzle lips
        'canopy':   ((0.075, 0.090, 0.100), 0.45, 0.0),   # canopy brow and mullion
        'frame':    ((0.550, 0.560, 0.570), 0.36, 1.0),   # hatch frames: bare metal
        'sill':     ((0.600, 0.610, 0.620), 0.28, 1.0),   # hatch sills: worn bright by cargo handling
        'door':     ((0.600, 0.620, 0.620), 0.55, 0.0) if ATTEMPT == 1 else ((0.470, 0.490, 0.500), 0.52, 0.0),   # cargo door leaves: grey panel, darker than the module
        'seal':     ((0.070, 0.080, 0.090), 0.55, 0.0)}   # thermal seal strip where the reefer module meets the coat
BARE = ((0.560, 0.570, 0.580), 0.32, 1.0); PRIMER = 0.72        # chipped paint: bare metal, with a darker primer halo
RINGS = [-1420.0, -1100.0, -575.0, -150.0, 420.0]                # panel joints, UE X (cm), on the three hull skins only
GROOVE_HALF, GROOVE_DEPTH, SEAL_HALF = 2.2, 0.6, (4.0 if ATTEMPT == 1 else 6.0)
CREASE_HALF, CREASE_DEG = 4.0, 20.0                                  # attempt 2: dark trim along the long creases of the reefer module (v2.1 outline)
TONE = {'coat': 0.025, 'reefer': 0.02 if ATTEMPT == 1 else 0.045, 'belly': 0.02, 'door': 0.015}   # per-panel tone step (fraction of linear base colour)
JOINT_DARK = 0.35 if ATTEMPT == 1 else 0.5
def cat_of(mesh, piece):
    if mesh != 'SM_C03_Hull': return 'door'
    for pre, c in (('hull_shell_coat', 'coat'), ('hull_shell_dark', 'belly'), ('hull_shell_insulation', 'reefer'), ('nose_cap', 'coat'), ('tail_cap', 'tailcap'), ('radiator', 'radiator'),
                   ('louvre', 'louvre'), ('cooling_fairing', 'fairing'), ('nozzle_lip', 'lip'), ('nozzle_', 'nozzle'), ('aux_exhaust', 'nozzle'), ('canopy_', 'canopy')):
        if piece.startswith(pre): return c
    if '_frame_sill' in piece: return 'sill'
    if '_frame_' in piece: return 'frame'
    raise KeyError(piece)
# ------------------------------------------------------------------ frozen meshes, raw
def load(name, path):
    doc = K.read(path); objs = [n for n in doc['top'] if n.name == 'Objects'][0]; g = objs.one('Geometry')
    V = K.value(g.one('Vertices').props[0]).reshape(-1, 3); PVI = K.value(g.one('PolygonVertexIndex').props[0]); corner = np.where(PVI < 0, -PVI - 1, PVI)
    ends = np.where(PVI < 0)[0]; starts = np.r_[0, ends[:-1] + 1]
    ln = g.one('LayerElementNormal'); NR = K.value(ln.one('Normals').props[0]).reshape(-1, 3); NI = K.value(ln.one('NormalsIndex').props[0]); NC = NR[NI]
    lm = g.one('LayerElementMaterial'); mp = K.value(lm.one('MappingInformationType').props[0]); MI = K.value(lm.one('Materials').props[0])
    slot = np.full(len(ends), MI[0]) if mp == b'AllSame' else MI.astype(np.int64)
    pieces = P4['hullPieces'] if name == 'SM_C03_Hull' else [p for p in L0['pieces'] if p['file'] == name]
    pf = []
    for p in pieces: pf += [p['name']] * len(p['F'])
    assert len(pf) == len(ends), (name, len(pf), len(ends))
    cent = np.array([V[corner[s:e + 1]].mean(0) for s, e in zip(starts, ends)]); lo, hi = {}, {}
    for p in pieces: a = np.array(p['V'], float) * [1, -1, 1]; lo[p['name']] = a.min(0); hi[p['name']] = a.max(0)          # UE -> raw (x, -y, z)
    bad = [i for i, n in enumerate(pf) if not ((cent[i] >= lo[n] - 0.05).all() and (cent[i] <= hi[n] + 0.05).all())]
    assert not bad, (name, 'polygon -> piece mapping', bad[:5])
    uv = np.load(os.path.join(WORK, 'uv0_%s.npy' % name)); assert len(uv) == len(corner)
    return {'name': name, 'V': V, 'corner': corner, 'starts': starts, 'ends': ends, 'NC': NC, 'slot': slot, 'piece': pf, 'cat': [cat_of(name, n) for n in pf], 'uv': uv}
M = [load(n, p) for n, p in SRC.items()]
# ------------------------------------------------------------------ rasterise UV0 (pixel centres, row 0 = top = v 1)
FACE = np.full((RES, RES), -1, np.int32); MESH = np.full((RES, RES), -1, np.int8); TRI = np.zeros((RES, RES, 3), np.int64); BAR = np.zeros((RES, RES, 3), np.float64); MINB = np.zeros((RES, RES))
overlap = 0; gface = 0; TRIS = []
for mi, m in enumerate(M):
    for f, (s, e) in enumerate(zip(m['starts'], m['ends'])):
        cs = np.arange(s, e + 1)
        for k in range(1, len(cs) - 1): TRIS.append((mi, gface + f, f, cs[0], cs[k], cs[k + 1]))
    m['faceOffset'] = gface; gface += len(m['ends'])
for (mi, gf, f, a, b, c) in TRIS:
    uv = M[mi]['uv'][[a, b, c]]; px = uv[:, 0] * RES; py = (1 - uv[:, 1]) * RES
    x0, x1 = int(max(0, math.floor(px.min() - .5))), int(min(RES - 1, math.ceil(px.max() + .5))); y0, y1 = int(max(0, math.floor(py.min() - .5))), int(min(RES - 1, math.ceil(py.max() + .5)))
    gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5)
    d = (py[1] - py[2]) * (px[0] - px[2]) + (px[2] - px[1]) * (py[0] - py[2])
    if abs(d) < 1e-12: continue
    l0 = ((py[1] - py[2]) * (gx - px[2]) + (px[2] - px[1]) * (gy - py[2])) / d; l1 = ((py[2] - py[0]) * (gx - px[2]) + (px[0] - px[2]) * (gy - py[2])) / d; l2 = 1 - l0 - l1
    mb = np.minimum(np.minimum(l0, l1), l2); ins = mb >= -1e-9
    if not ins.any(): continue
    sub = (slice(y0, y1 + 1), slice(x0, x1 + 1)); F = FACE[sub]; taken = F >= 0
    overlap += int(((F != gf) & taken & (MINB[sub] > 1e-3) & (mb > 1e-3)).sum())
    w = ins & (~taken | (mb > MINB[sub]))
    F[w] = gf; MESH[sub][w] = mi; MINB[sub][w] = mb[w]
    T = TRI[sub]; T[w] = (a, b, c); B = BAR[sub]; B[w, 0] = l0[w]; B[w, 1] = l1[w]; B[w, 2] = l2[w]
cov = FACE >= 0; ys, xs = np.nonzero(cov); n = len(ys); print('covered texels', n, 'fraction', round(n / RES / RES, 4), 'overlap texels', overlap)
# ------------------------------------------------------------------ per-texel point, normal, frame, class
P = np.zeros((n, 3)); N = np.zeros((n, 3)); TU = np.zeros((n, 3)); TV = np.zeros((n, 3)); CAT = np.empty(n, object); SL = np.zeros(n, np.int64); MID = MESH[ys, xs]; GF = FACE[ys, xs]
for mi, m in enumerate(M):
    sel = np.nonzero(MID == mi)[0]; tri = TRI[ys[sel], xs[sel]]; bar = BAR[ys[sel], xs[sel]]
    Pt = m['V'][m['corner'][tri]]; P[sel] = (Pt * bar[..., None]).sum(1); Nt = m['NC'][tri]; N[sel] = (Nt * bar[..., None]).sum(1)
    U = m['uv'][tri]; e1 = Pt[:, 1] - Pt[:, 0]; e2 = Pt[:, 2] - Pt[:, 0]; d1 = U[:, 1] - U[:, 0]; d2 = U[:, 2] - U[:, 0]; det = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]
    TU[sel] = (e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) / det[:, None]; TV[sel] = (e2 * d1[:, 0:1] - e1 * d2[:, 0:1]) / det[:, None]
    f = GF[sel] - m['faceOffset']; CAT[sel] = np.array(m['cat'], object)[f]; SL[sel] = m['slot'][f]
N /= np.linalg.norm(N, axis=1, keepdims=True)
UE = P * [1, -1, 1]; NUE = N * [1, -1, 1]                                             # raw (build) frame -> UE cm for the semantic rules
# ------------------------------------------------------------------ deterministic 3D value noise
def _h(ix, iy, iz, seed):
    h = (ix.astype(np.int64) * 73856093) ^ (iy.astype(np.int64) * 19349663) ^ (iz.astype(np.int64) * 83492791) ^ (seed * 2654435761)
    h = h & 0xFFFFFFFF; h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF; h = h ^ (h >> 16); return (h & 0xFFFFFF) / float(0x1000000)
def vnoise(Q, scale, seed):
    q = Q / scale; i = np.floor(q); f = q - i; u = f * f * (3 - 2 * f); i = i.astype(np.int64); acc = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (u[:, 0] if dx else 1 - u[:, 0]) * (u[:, 1] if dy else 1 - u[:, 1]) * (u[:, 2] if dz else 1 - u[:, 2]); acc = acc + w * _h(i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz, seed)
    return acc
lin = lambda c: np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4); srgb = lambda c: np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(np.clip(c, 0, None), 1 / 2.4) - 0.055)
base = np.array([LOOK[c][0] for c in CAT]); BC = lin(base); RO = np.array([LOOK[c][1] for c in CAT]); ME = np.array([LOOK[c][2] for c in CAT]); AOF = np.ones(n); H_GRAD = np.zeros((n, 3))
skin = np.isin(CAT, ['coat', 'reefer', 'belly'])
# per-panel tone: panels between the ring joints (and the two sides of the door leaves), one fixed step per panel
panel = np.searchsorted(RINGS, UE[:, 0])
for c, amp in TONE.items():
    s = CAT == c; key = panel[s] * 7 + (UE[s, 1] > 0) * 3 + (UE[s, 2] > 200) + (0 if c != 'door' else (UE[s, 0] < -600) * 11)
    step = (2 * _h(key, key * 0 + 3, key * 0 + 5, 11) - 1) if not (ATTEMPT == 2 and c == 'reefer') else np.where(panel[s] % 2 == 0, 1.0, -1.0)   # attempt 2: insulation bays alternate
    BC[s] *= (1 + amp * step)[:, None]
# broad, quiet variation (2.5 m) on the painted surfaces; roughness drifts slightly
paint = np.isin(CAT, ['coat', 'reefer', 'belly', 'door', 'fairing', 'tailcap']); lf = vnoise(UE[paint], 250.0, 3) * 2 - 1
BC[paint] *= (1 + 0.015 * lf)[:, None]; RO[paint] += 0.03 * (vnoise(UE[paint], 180.0, 5) * 2 - 1)
# panel joints: shallow grooves around the hull at fixed stations (normal + occlusion + a faint dark line)
for xr in RINGS:
    d = np.abs(UE[:, 0] - xr); c = np.clip(1 - d / GROOVE_HALF, 0, 1) * skin
    if not c.any(): continue
    sgn = np.sign(P[:, 0] - xr); H_GRAD[:, 0] += 2 * GROOVE_DEPTH * c / GROOVE_HALF * sgn             # h = -depth c^2, c = 1 - |x - xr| / half  ->  dh/dx = 2 depth c sign(x - xr) / half
    AOF *= 1 - 0.45 * c; BC *= (1 - JOINT_DARK * c)[:, None]
# thermal seal strip on the reefer / coat boundary edges (hull mesh edges shared by a coat-skin face and a reefer-skin face)
H = M[0]; edges = {}
for f, (s, e) in enumerate(zip(H['starts'], H['ends'])):
    cs = H['corner'][s:e + 1]
    for k in range(len(cs)): edges.setdefault(tuple(sorted((int(cs[k]), int(cs[(k + 1) % len(cs)])))), []).append(H['cat'][f])
seg = np.array([[H['V'][a], H['V'][b]] for (a, b), cs in edges.items() if 'coat' in cs and 'reefer' in cs])
SEAL = {'segments': len(seg)}; HALF = np.full(len(seg), SEAL_HALF)
if ATTEMPT == 2:                                                                          # long creases inside the reefer skin: two reefer faces meeting at > 20 deg, edge along X
    fn = []
    for f, (s, e) in enumerate(zip(H['starts'], H['ends'])):
        Q = H['V'][H['corner'][s:e + 1]]; nn = np.cross(Q - Q.mean(0), np.roll(Q, -1, 0) - Q.mean(0)).sum(0); fn.append(nn / max(np.linalg.norm(nn), 1e-12))
    ef = {}
    for f, (s, e) in enumerate(zip(H['starts'], H['ends'])):
        cs = H['corner'][s:e + 1]
        for k in range(len(cs)): ef.setdefault(tuple(sorted((int(cs[k]), int(cs[(k + 1) % len(cs)])))), []).append(f)
    cr = []
    for (a, b), fs in ef.items():
        if len(fs) == 2 and all(H['piece'][f] == 'hull_shell_insulation' for f in fs):
            dv = H['V'][b] - H['V'][a]; ang = math.degrees(math.acos(np.clip(np.dot(fn[fs[0]], fn[fs[1]]), -1, 1)))
            if ang > CREASE_DEG and abs(dv[0]) > 0.8 * np.linalg.norm(dv): cr.append([H['V'][a], H['V'][b]])
    SEAL['creaseSegments'] = len(cr)
    if cr: seg = np.concatenate([seg, np.array(cr)]) if len(seg) else np.array(cr); HALF = np.r_[HALF, np.full(len(cr), CREASE_HALF)]
if len(seg):
    cand = np.nonzero((MID == 0) & np.isin(CAT, ['coat', 'reefer']))[0]; lo = seg.reshape(-1, 3).min(0) - 10; hi = seg.reshape(-1, 3).max(0) + 10
    cand = cand[((P[cand] >= lo) & (P[cand] <= hi)).all(1)]; dist = np.full(len(cand), 1e9); A = seg[:, 0]; D = seg[:, 1] - seg[:, 0]; DD = (D * D).sum(1)
    for k in range(0, len(cand), 20000):
        Q = P[cand[k:k + 20000]][:, None, :]; t = np.clip(((Q - A) * D).sum(2) / DD, 0, 1); dist[k:k + 20000] = (np.linalg.norm(Q - (A + t[..., None] * D), axis=2) - HALF).min(1)   # distance beyond each strip's half width
    c = np.clip((0.75 - dist) / 1.5, 0, 1); i = cand[c > 0]; cc = c[c > 0]
    BC[i] = BC[i] * (1 - cc)[:, None] + lin(np.array(LOOK['seal'][0])) * cc[:, None]; RO[i] = RO[i] * (1 - cc) + LOOK['seal'][1] * cc
    SEAL.update({'texels': int((c > 0).sum()), 'xRangeCm': [float(seg[:, :, 0].min()), float(seg[:, :, 0].max())], 'zRangeCm': [float(seg[:, :, 2].min()), float(seg[:, :, 2].max())]})
# wear: chipped paint only at the cargo-door leaf edges and on the hull just outside the two hatch frames (cargo handling contact)
chip_n = vnoise(UE, 2.4, 21) * 0.7 + vnoise(UE, 0.9, 23) * 0.3; WEAR = {}
door = CAT == 'door'; outer = door & (NUE[:, 1] < -0.5)
for mi in (1, 2):
    s = outer & (MID == mi); lo = M[mi]['V'].min(0); hi = M[mi]['V'].max(0)
    e = np.minimum.reduce([UE[s, 0] - lo[0], hi[0] - UE[s, 0], UE[s, 2] - lo[2], hi[2] - UE[s, 2]]); prob = np.clip((7 - e) / 6, 0, 1) * (1 + 0.8 * (UE[s, 2] - lo[2] < 12)); WEAR.setdefault('doorTexelsInBand', 0); WEAR['doorTexelsInBand'] += int((prob > 0).sum())
    s_idx = np.nonzero(s)[0]; thr = (0.80 if ATTEMPT == 1 else 0.84) - 0.32 * prob; chip = (chip_n[s_idx] > thr) & (prob > 0.05); halo = (chip_n[s_idx] > thr - 0.05) & (prob > 0.05) & ~chip
    BC[s_idx[halo]] *= PRIMER; ci = s_idx[chip]; BC[ci] = lin(np.array(BARE[0])); RO[ci] = BARE[1]; ME[ci] = BARE[2]; WEAR.setdefault('doorChipTexels', 0); WEAR['doorChipTexels'] += int(chip.sum())
hullp = np.nonzero((MID == 0) & np.isin(CAT, ['coat', 'reefer']) & (UE[:, 1] < -400))[0]; WEAR['hullChipTexels'] = 0
for hid, h in HATCH.items():
    x0, x1 = h['x'][0] - 15, h['x'][1] + 15; z0, z1 = -42.0, 221.0; q = UE[hullp]
    dx = np.maximum(np.maximum(x0 - q[:, 0], q[:, 0] - x1), 0); dz = np.maximum(np.maximum(z0 - q[:, 2], q[:, 2] - z1), 0); dd = np.hypot(dx, dz)
    prob = np.clip((10 - dd) / 9, 0, 1) * (dd > 0) * (0.6 + 0.8 * (q[:, 2] < 40)); thr = 0.86 - 0.30 * prob; chip = (chip_n[hullp] > thr) & (prob > 0.05)
    BC[hullp[chip]] = lin(np.array(BARE[0])); RO[hullp[chip]] = BARE[1]; ME[hullp[chip]] = BARE[2]; WEAR['hullChipTexels'] += int(chip.sum())
sill = CAT == 'sill'; RO[sill] += 0.06 * (vnoise(UE[sill], 6.0, 31) * 2 - 1)
# occlusion: Cycles AO bake (32 samples, 120 cm) smoothed inside each island, applied at 80 %, floor 0.35; joints on top
ao_img = np.load(os.path.join(WORK, 'ao.npy'))[::-1]                                      # Blender pixel rows run from v 0 upward
cf = cov.astype(np.float64); acc = np.where(cov, ao_img, 0.0); wsum = cf.copy()
for _ in range(2):
    a2 = acc.copy(); w2 = wsum.copy()
    for sy, sx in ((0, 1), (0, -1), (1, 0), (-1, 0)): a2 += np.roll(np.roll(acc, sy, 0), sx, 1) * np.roll(np.roll(cf, sy, 0), sx, 1) * cf; w2 += np.roll(np.roll(wsum, sy, 0), sx, 1) * np.roll(np.roll(cf, sy, 0), sx, 1) * cf
    acc, wsum = a2, w2
ao_s = np.where(cov, acc / np.maximum(wsum, 1e-9), 1.0)[ys, xs]; AO = np.clip(1 - 0.8 * (1 - ao_s), 0.35, 1) * AOF
# tangent-space normal (MikkTSpace convention: T = dP/du orthogonalised, B = sign * N x T), OpenGL y, then DirectX = green flipped
g = H_GRAD - (H_GRAD * N).sum(1, keepdims=True) * N; NP = N - g; NP /= np.linalg.norm(NP, axis=1, keepdims=True)
T = TU - (TU * N).sum(1, keepdims=True) * N; T /= np.linalg.norm(T, axis=1, keepdims=True); Bx = np.cross(N, T); sgn = np.sign((Bx * TV).sum(1)); sgn[sgn == 0] = 1; Bv = Bx * sgn[:, None]
TS = np.stack([(NP * T).sum(1), (NP * Bv).sum(1), (NP * N).sum(1)], 1)
# ------------------------------------------------------------------ images + gutter fill (jump flooding to the nearest island texel)
def jfa(mask):
    near = np.where(mask[..., None], np.stack(np.nonzero(np.ones_like(mask)), -1).reshape(RES, RES, 2), -1).astype(np.int32); k = RES // 2
    yy, xx = np.mgrid[0:RES, 0:RES]
    while k >= 1:
        best = near.copy(); bd = np.where(best[..., 0] >= 0, (best[..., 0] - yy) ** 2 + (best[..., 1] - xx) ** 2, 1 << 40)
        for dy in (-k, 0, k):
            for dx in (-k, 0, k):
                if dy == 0 and dx == 0: continue
                cand = np.full_like(near, -1); ys0, ye0 = max(0, -dy), RES - max(0, dy); xs0, xe0 = max(0, -dx), RES - max(0, dx)
                cand[ys0:ye0, xs0:xe0] = near[ys0 + dy:ye0 + dy, xs0 + dx:xe0 + dx]
                cd = np.where(cand[..., 0] >= 0, (cand[..., 0] - yy) ** 2 + (cand[..., 1] - xx) ** 2, 1 << 40); b = cd < bd; best[b] = cand[b]; bd[b] = cd[b]
        near = best; k //= 2
    return near
NEAR = jfa(cov)
def image(vals, fill):
    im = np.zeros((RES, RES, vals.shape[1])); im[ys, xs] = vals; return im[NEAR[..., 0], NEAR[..., 1]]
bc8 = np.clip(np.round(srgb(np.clip(BC, 0, 1)) * 255), 0, 255).astype(np.uint8); orm = np.stack([AO, np.clip(RO, 0.04, 1), np.clip(ME, 0, 1)], 1)
nrm = np.stack([TS[:, 0] * .5 + .5, 1 - (TS[:, 1] * .5 + .5), TS[:, 2] * .5 + .5], 1)                 # DirectX: green = 1 - OpenGL green
os.makedirs(os.path.join(WORK, 'textures'), exist_ok=True); OUT = {}
for fn, arr in (('T_C03_Exterior_BC.png', image(bc8.astype(np.float64), 0)), ('T_C03_Exterior_N.png', np.round(image(nrm, 0) * 255)), ('T_C03_Exterior_ORM.png', np.round(image(orm, 0) * 255))):
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGB').save(os.path.join(WORK, 'textures', fn), optimize=True); OUT[fn] = list(arr.shape)
np.save(os.path.join(WORK, 'face_map.npy'), FACE); np.save(os.path.join(WORK, 'mesh_map.npy'), MESH)
cats = {c: int((CAT == c).sum()) for c in LOOK}
json.dump({'tag': TAG, 'covered': n, 'coveredFraction': round(n / RES / RES, 4), 'overlapTexels': overlap, 'texelsByClass': cats, 'seal': SEAL, 'wear': WEAR, 'rings': RINGS, 'look': LOOK,
           'aoMeanCovered': float(AO.mean()), 'normalTiltDegMax': float(np.degrees(np.arccos(np.clip(TS[:, 2], -1, 1))).max()), 'groovedTexels': int((np.abs(H_GRAD).sum(1) > 0).sum()), 'images': OUT},
          open(os.path.join(WORK, 'tex-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('P7_TEX', TAG, 'covered', n, 'overlap', overlap, 'seal', SEAL, 'wear', WEAR)
