# ART-SHIP-C03 candidate-p13-boarding-material (Claude): step 2 - one 1024 set (BaseColor sRGB + ORM, no normal map) for the two stair parts.
# Each texel is rasterised from UV0 to the frozen part as drawn (stowed) and classed by its face normal in BOTH frozen poses:
#   tread  - faces that point up when deployed (t1): the walking surface, P8 non-slip deck coating with a fine grit (colour / roughness only);
#   outer  - upper-flight faces that point outboard when stowed (t0): the closed door skin, the P7 grey-blue coat, with a 1.5 cm dark seal at the
#            door perimeter (the real moving joint against the hull opening);
#   side / under - the slab and drawer thickness and the drawer underside: dark structure;
#   edge   - the two long side edges of every tread, 4 cm: bare metal edging (the real stringer edge of the ramp).
# No steps are drawn, no text, no emission, no broad wear. AO channel = 1 (no bake). Usage: python p13_tex.py <work dir> <attempt tag>
import sys, os, json, math
import numpy as np
from PIL import Image
SRCDIR = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, SRCDIR); import p13_common as C
WORK, TAG = sys.argv[1], sys.argv[2]; RES = 1024; ATTEMPT = 2 if TAG.endswith('2') else 1
LOOK = {'tread': ((0.165, 0.172, 0.180), 0.86, 0.0),   # P8 deck non-slip coating
        'outer': ((0.245, 0.318, 0.365), 0.50, 0.0),   # P7 coat (the hull around the opening)
        'seal':  ((0.070, 0.080, 0.090), 0.60, 0.0),   # P7 seal strip colour
        'side':  ((0.190, 0.200, 0.210), 0.70, 0.0),   # P8 riser / structure
        'under': ((0.120, 0.130, 0.140), 0.72, 0.0),   # P8 equipment base
        'edge':  ((0.500, 0.510, 0.520), 0.38, 1.0)}   # bare metal edging
SEAL_CM, EDGE_CM, GRIT = 1.5, 4.0, 0.04
M = [C.load(n) for n in C.SRC]
for m in M:
    m['uv'] = np.load(os.path.join(WORK, 'uv0_%s.npy' % m['name'])); R1 = C.ue_matrix(m['name'], 't1')[:3, :3]; cls = []
    for f, (s, e) in enumerate(zip(m['starts'], m['ends'])):
        n0 = m['NC'][s:e + 1].mean(0) * [1, -1, 1]; n0 /= np.linalg.norm(n0); n1 = R1 @ n0
        cls.append('tread' if n1[2] > 0.7 else ('outer' if (m['name'].endswith('Stair') and n0[1] > 0.5) else ('under' if n1[2] < -0.7 else 'side')))
    m['cls'] = cls; m['xlo'], m['xhi'] = m['V'][:, 0].min(), m['V'][:, 0].max()
FACE = np.full((RES, RES), -1, np.int32); MESH = np.full((RES, RES), -1, np.int8); TRI = np.zeros((RES, RES, 3), np.int64); BAR = np.zeros((RES, RES, 3)); MINB = np.zeros((RES, RES)); overlap = 0; gface = 0; TRIS = []
for mi, m in enumerate(M):
    for f, (s, e) in enumerate(zip(m['starts'], m['ends'])):
        cs = np.arange(s, e + 1); TRIS += [(mi, gface + f, cs[0], cs[k], cs[k + 1]) for k in range(1, len(cs) - 1)]
    m['faceOffset'] = gface; gface += len(m['ends'])
for (mi, gf, a, b, c) in TRIS:
    uv = M[mi]['uv'][[a, b, c]]; px = uv[:, 0] * RES; py = (1 - uv[:, 1]) * RES
    x0, x1 = int(max(0, math.floor(px.min() - .5))), int(min(RES - 1, math.ceil(px.max() + .5))); y0, y1 = int(max(0, math.floor(py.min() - .5))), int(min(RES - 1, math.ceil(py.max() + .5)))
    if x1 < x0 or y1 < y0: continue
    gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5); d = (py[1] - py[2]) * (px[0] - px[2]) + (px[2] - px[1]) * (py[0] - py[2])
    if abs(d) < 1e-12: continue
    l0 = ((py[1] - py[2]) * (gx - px[2]) + (px[2] - px[1]) * (gy - py[2])) / d; l1 = ((py[2] - py[0]) * (gx - px[2]) + (px[0] - px[2]) * (gy - py[2])) / d; l2 = 1 - l0 - l1
    mb = np.minimum(np.minimum(l0, l1), l2); ins = mb >= -1e-9
    if not ins.any(): continue
    sub = (slice(y0, y1 + 1), slice(x0, x1 + 1)); F = FACE[sub]; taken = F >= 0; overlap += int(((F != gf) & taken & (MINB[sub] > 1e-3) & (mb > 1e-3)).sum())
    w = ins & (~taken | (mb > MINB[sub])); F[w] = gf; MESH[sub][w] = mi; MINB[sub][w] = mb[w]; T = TRI[sub]; T[w] = (a, b, c); B = BAR[sub]; B[w, 0] = l0[w]; B[w, 1] = l1[w]; B[w, 2] = l2[w]
cov = FACE >= 0; ys, xs = np.nonzero(cov); n = len(ys); print('covered texels', n, round(n / RES / RES, 4), 'overlap', overlap)
P = np.zeros((n, 3)); CLS = np.empty(n, object); MID = MESH[ys, xs]; GF = FACE[ys, xs]; XLO = np.zeros(n); XHI = np.zeros(n)
for mi, m in enumerate(M):
    sel = np.nonzero(MID == mi)[0]
    if not len(sel): continue
    tri = TRI[ys[sel], xs[sel]]; bar = BAR[ys[sel], xs[sel]]; P[sel] = (m['V'][m['corner'][tri]] * bar[..., None]).sum(1); CLS[sel] = np.array(m['cls'], object)[GF[sel] - m['faceOffset']]; XLO[sel] = m['xlo']; XHI[sel] = m['xhi']
P *= [1, -1, 1]
def _h(ix, iy, iz, seed):
    hh = (ix.astype(np.int64) * 73856093) ^ (iy.astype(np.int64) * 19349663) ^ (iz.astype(np.int64) * 83492791) ^ (seed * 2654435761)
    hh = hh & 0xFFFFFFFF; hh = ((hh ^ (hh >> 13)) * 1274126177) & 0xFFFFFFFF; hh = hh ^ (hh >> 16); return (hh & 0xFFFFFF) / float(0x1000000)
def vnoise(Q, scale, seed):
    q = Q / scale; i = np.floor(q); f = q - i; u = f * f * (3 - 2 * f); i = i.astype(np.int64); acc = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (u[:, 0] if dx else 1 - u[:, 0]) * (u[:, 1] if dy else 1 - u[:, 1]) * (u[:, 2] if dz else 1 - u[:, 2]); acc = acc + w * _h(i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz, seed)
    return acc
lin = lambda c: np.where(np.asarray(c) <= 0.04045, np.asarray(c) / 12.92, ((np.asarray(c) + 0.055) / 1.055) ** 2.4); srgb = lambda c: np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(np.clip(c, 0, None), 1 / 2.4) - 0.055)
ROLE = CLS.copy()
tr = CLS == 'tread'; ROLE[tr & (np.minimum(P[:, 0] - XLO, XHI - P[:, 0]) < EDGE_CM)] = 'edge'
ou = np.nonzero(CLS == 'outer')[0]; zlo, zhi = P[ou, 2].min(), P[ou, 2].max(); per = np.minimum.reduce([P[ou, 0] - XLO[ou], XHI[ou] - P[ou, 0], P[ou, 2] - zlo, zhi - P[ou, 2]]); ROLE[ou[per < SEAL_CM]] = 'seal'
BC = lin(np.array([LOOK[r][0] for r in ROLE])); RO = np.array([LOOK[r][1] for r in ROLE]); ME = np.array([LOOK[r][2] for r in ROLE])
g = np.nonzero(ROLE == 'tread')[0]; BC[g] *= (1 + GRIT * (vnoise(P[g], 1.2, 7) * 2 - 1))[:, None]; RO[g] += 0.04 * (vnoise(P[g], 0.9, 9) * 2 - 1)        # fine grit: colour / roughness only
o = np.nonzero(ROLE == 'outer')[0]; BC[o] *= (1 + 0.015 * (vnoise(P[o], 250.0, 3) * 2 - 1))[:, None]                                              # the P7 broad variation, same scale
AO = np.ones(n)
def jfa(mask):
    near_ = np.where(mask[..., None], np.stack(np.nonzero(np.ones_like(mask)), -1).reshape(RES, RES, 2), -1).astype(np.int32); k = RES // 2; yy, xx = np.mgrid[0:RES, 0:RES]
    while k >= 1:
        best = near_.copy(); bd = np.where(best[..., 0] >= 0, (best[..., 0] - yy) ** 2 + (best[..., 1] - xx) ** 2, 1 << 40)
        for dy in (-k, 0, k):
            for dx in (-k, 0, k):
                if dy == 0 and dx == 0: continue
                cand = np.full_like(near_, -1); ys0, ye0 = max(0, -dy), RES - max(0, dy); xs0, xe0 = max(0, -dx), RES - max(0, dx); cand[ys0:ye0, xs0:xe0] = near_[ys0 + dy:ye0 + dy, xs0 + dx:xe0 + dx]
                cd = np.where(cand[..., 0] >= 0, (cand[..., 0] - yy) ** 2 + (cand[..., 1] - xx) ** 2, 1 << 40); b = cd < bd; best[b] = cand[b]; bd[b] = cd[b]
        near_ = best; k //= 2
    return near_
NEAR = jfa(cov)
def image(vals):
    im = np.zeros((RES, RES, vals.shape[1])); im[ys, xs] = vals; return im[NEAR[..., 0], NEAR[..., 1]]
bc8 = np.clip(np.round(srgb(np.clip(BC, 0, 1)) * 255), 0, 255); orm = np.stack([AO, np.clip(RO, 0.04, 1), np.clip(ME, 0, 1)], 1)
os.makedirs(os.path.join(WORK, 'textures'), exist_ok=True)
for fn, arr in (('T_C03_Stair_BC.png', image(bc8)), ('T_C03_Stair_ORM.png', np.round(image(orm) * 255))): Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGB').save(os.path.join(WORK, 'textures', fn), optimize=True)
np.save(os.path.join(WORK, 'face_map.npy'), FACE)
CLSF = {m['name']: {c: int(sum(1 for x in m['cls'] if x == c)) for c in ('tread', 'outer', 'side', 'under')} for m in M}
json.dump({'tag': TAG, 'covered': n, 'coveredFraction': round(n / RES / RES, 4), 'overlapTexels': overlap, 'facesByClass': CLSF, 'texelsByRole': {r: int((ROLE == r).sum()) for r in LOOK}, 'look': LOOK, 'sealCm': SEAL_CM, 'edgeCm': EDGE_CM, 'grit': GRIT,
           'faceClass': {m['name']: m['cls'] for m in M}}, open(os.path.join(WORK, 'tex-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('P13_TEX', TAG, 'covered', n, 'overlap', overlap, CLSF, {r: int((ROLE == r).sum()) for r in LOOK})
