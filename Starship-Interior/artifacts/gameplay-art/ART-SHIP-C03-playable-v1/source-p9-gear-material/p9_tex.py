# ART-SHIP-C03 candidate-p9-gear-material (Claude): step 2 - one 1024 texture set (BaseColor sRGB, DirectX Normal, ORM) for the nine gear parts.
# Every texel is rasterised from UV0 back to the frozen part as drawn (t 0, deployed) and coloured by its piece and its position along the frozen
# leg axis (m1.json hinge -> deployed joint, tube lengths). Roles: low-reflectance painted outer strut, bright sliding rod, dark ground pad.
# Wear only where something touches: the seal at the lower end of the outer tube, the pad face and rim against the ground. No seams, buttons,
# text or emission; the normal map is flat (no invented detail). Usage: python p9_tex.py <work dir> <attempt tag>
import sys, os, json, math
import numpy as np
from PIL import Image
SRCDIR = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, SRCDIR); import p9_common as C
WORK, TAG = sys.argv[1], sys.argv[2]; RES = 1024; ATTEMPT = 2 if TAG.endswith('2') else 1
LOOK = {'strut':  ((0.300, 0.315, 0.325), 0.62, 0.0),   # painted outer tube and yoke: low-reflectance grey
        'seal':   ((0.060, 0.065, 0.070), 0.70, 0.0),   # rubber seal band at the lower end of the outer tube
        'rod':    ((0.780, 0.790, 0.800), 0.16, 1.0),   # sliding inner rod: bright metal
        'lug':    ((0.500, 0.510, 0.520), 0.40, 1.0),   # nose pad lug: bare metal fitting
        'pad':    ((0.075, 0.080, 0.085), 0.88, 0.0),   # ground pad: dark
        'scuff':  ((0.150, 0.150, 0.145), 0.95, 0.0)}   # pad face / rim abraded by the ground
SEAL_CM = 4.0; RIM_CM = 3.0
if ATTEMPT == 2: pass
def role_of(piece):
    if piece.endswith('_outer') or piece.endswith('_yoke'): return 'strut'
    if piece.endswith('_rod'): return 'rod'
    if piece.endswith('_lug'): return 'lug'
    if piece.endswith('_pad'): return 'pad'
    raise KeyError(piece)
M = [C.load(n) for n in C.SRC]
for m in M: m['uv'] = np.load(os.path.join(WORK, 'uv0_%s.npy' % m['name']))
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
P = np.zeros((n, 3)); N = np.zeros((n, 3)); ROLE = np.empty(n, object); S_AX = np.zeros(n); LO = np.zeros(n); GZ = np.zeros(n); MID = MESH[ys, xs]; GF = FACE[ys, xs]
for mi, m in enumerate(M):
    sel = np.nonzero(MID == mi)[0]
    if not len(sel): continue
    tri = TRI[ys[sel], xs[sel]]; bar = BAR[ys[sel], xs[sel]]; P[sel] = (m['V'][m['corner'][tri]] * bar[..., None]).sum(1); N[sel] = (m['NC'][tri] * bar[..., None]).sum(1)
    f = GF[sel] - m['faceOffset']; ROLE[sel] = np.array([role_of(p) for p in m['piece']], object)[f]
    h, ax, tubes, contact = C.leg(m['name']); S_AX[sel] = ((P[sel] * [1, -1, 1]) - h) @ ax; LO[sel] = tubes['outerLengthCm']; GZ[sel] = contact['padCentreGroundUECm'][2]
P *= [1, -1, 1]; N *= [1, -1, 1]; N /= np.linalg.norm(N, axis=1, keepdims=True)                         # UE cm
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
# real contact zones
isOuter = np.zeros(n, bool)
for mi, m in enumerate(M): isOuter |= (MID == mi) & m['name'].endswith('_Outer')
seal = isOuter & (S_AX > LO - SEAL_CM) & (S_AX <= LO + 0.5); ROLE[seal] = 'seal'
padr = np.nonzero(ROLE == 'pad')[0]; ground = (N[padr, 2] < -0.7) | (P[padr, 2] < GZ[padr] + RIM_CM); sc = vnoise(P[padr], 6.0, 41); ROLE[padr[ground & (sc > (0.35 if ATTEMPT == 1 else 0.45))]] = 'scuff'
base = np.array([LOOK[r][0] for r in ROLE]); BC = lin(base); RO = np.array([LOOK[r][1] for r in ROLE]); ME = np.array([LOOK[r][2] for r in ROLE])
paint = np.isin(ROLE, ['strut', 'pad']); BC[paint] *= (1 + 0.025 * (vnoise(P[paint], 60.0, 3) * 2 - 1))[:, None]; RO[paint] += 0.03 * (vnoise(P[paint], 40.0, 5) * 2 - 1)
rod = ROLE == 'rod'; RO[rod] += 0.03 * (vnoise(P[rod], 25.0, 7) * 2 - 1)
ao_img = np.load(os.path.join(WORK, 'ao.npy'))[::-1]; cf = cov.astype(np.float64); acc = np.where(cov, ao_img, 0.0); wsum = cf.copy()
for _ in range(2):
    a2 = acc.copy(); w2 = wsum.copy()
    for sy, sx in ((0, 1), (0, -1), (1, 0), (-1, 0)): a2 += np.roll(np.roll(acc, sy, 0), sx, 1) * np.roll(np.roll(cf, sy, 0), sx, 1) * cf; w2 += np.roll(np.roll(wsum, sy, 0), sx, 1) * np.roll(np.roll(cf, sy, 0), sx, 1) * cf
    acc, wsum = a2, w2
AO = np.clip(1 - 0.8 * (1 - np.where(cov, acc / np.maximum(wsum, 1e-9), 1.0)[ys, xs]), 0.35, 1)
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
# no normal map: there is no real relief below the mesh to encode and inventing seams is excluded; the parent's flat default normal applies (saves 1.33 MiB)
os.makedirs(os.path.join(WORK, 'textures'), exist_ok=True)
for fn, arr in (('T_C03_Gear_BC.png', image(bc8)), ('T_C03_Gear_ORM.png', np.round(image(orm) * 255))):
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGB').save(os.path.join(WORK, 'textures', fn), optimize=True)
np.save(os.path.join(WORK, 'face_map.npy'), FACE)
roles = {r: int((ROLE == r).sum()) for r in LOOK}
json.dump({'tag': TAG, 'covered': n, 'coveredFraction': round(n / RES / RES, 4), 'overlapTexels': overlap, 'texelsByRole': roles, 'look': LOOK, 'sealCm': SEAL_CM, 'padRimCm': RIM_CM, 'aoMean': float(AO.mean()), 'normalMap': 'none: no real relief to encode; the flat default normal of the parent applies'},
          open(os.path.join(WORK, 'tex-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('P9_TEX', TAG, 'covered', n, 'overlap', overlap, roles)
