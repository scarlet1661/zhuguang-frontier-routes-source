# ART-SHIP-C03 candidate-p14-lift-material (Claude): step 2 - one 1024 set (BaseColor sRGB + ORM, no normal map) for the five lift parts.
# Method copied from P13 p13_tex.py. Each texel is rasterised from UV0 onto the part as drawn and classed by the face normal in its working pose:
#   deck    - the load-bearing faces: platform top (drawn = deck state) and the ramp faces that point up when the ramp is down; the P13 / P8 dark
#             non-slip coating with a fine grit (colour / roughness only);
#   edge    - 4 cm edging (attempt 1 metal, attempt 2 light painted): the whole perimeter of the platform top, and the two side ends of every ramp walking face (the P13 stair edge);
#   carrier - the slide carriage (two channel beams and the bridge plate) and the backs of the ramps, which face outward when they stand upright
#             on the extended carriage: the P7 cargo-door panel grey, so the moving frame reads as part of the door machinery;
#   side / under - the platform and ramp thickness and the platform underside: P8 dark structure.
# No text, no emission, no fake seams, no broad wear. AO channel = 1 (no bake). Usage: python p14_tex.py <work dir> <attempt tag>
import sys, os, json, math
import numpy as np
from PIL import Image
SRCDIR = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, SRCDIR); import p14_common as C
WORK, TAG = sys.argv[1], sys.argv[2]; RES = 1024; ATTEMPT = 2 if TAG.endswith('2') else 1
LOOK = {'deck':    ((0.165, 0.172, 0.180), 0.86, 0.0),   # P13 tread = P8 non-slip coating, a step darker than the cabin deck
        'edge':    ((0.500, 0.510, 0.520), 0.38, 1.0) if ATTEMPT == 1 else ((0.660, 0.680, 0.680), 0.50, 0.0),   # attempt 1: P13 metal edging; attempt 2: P8 light equipment coating (metal mirrored the dark belly outdoors)
        'carrier': ((0.470, 0.490, 0.500), 0.52, 0.0),   # P7 cargo-door leaf grey
        'side':    ((0.190, 0.200, 0.210), 0.70, 0.0),   # P8 riser / P13 side structure
        'under':   ((0.120, 0.130, 0.140), 0.72, 0.0)}   # P8 equipment base / P13 under
EDGE_CM, GRIT = 4.0, 0.04
WORKPOSE = {'SM_C03_CargoLift_Platform': 'deck', 'SM_C03_CargoLift_RampFore': 'deck', 'SM_C03_CargoLift_RampAft': 'deck', 'SM_C03_CargoLift_RampGround': 'ground'}
M = [C.load(n) for n in C.SRC]
for m in M:
    nm = m['name']; m['uv'] = np.load(os.path.join(WORK, 'uv0_%s.npy' % nm)); cls = []; Vu = m['V'] * [1, -1, 1]; m['lo'], m['hi'] = Vu.min(0), Vu.max(0)
    R1 = C.ue_matrix(nm, WORKPOSE[nm])[:3, :3] if nm in WORKPOSE else np.eye(3)
    for f, (s, e) in enumerate(zip(m['starts'], m['ends'])):
        n0 = m['NC'][s:e + 1].mean(0) * [1, -1, 1]; n0 /= np.linalg.norm(n0); n1 = R1 @ n0
        if nm.endswith('Carriage'): cls.append('carrier')
        elif nm.endswith('Platform'): cls.append('deck' if n1[2] > 0.7 else ('under' if n1[2] < -0.7 else 'side'))
        else: cls.append('deck' if n1[2] > 0.7 else ('carrier' if n1[2] < -0.7 else 'side'))
    m['cls'] = cls
    ext = m['hi'] - m['lo']; m['edgeAxes'] = [0, 1] if nm.endswith('Platform') else [int(np.argmax(ext[:2]))]   # platform: all four sides; ramp: the two ends of its width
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
P = np.zeros((n, 3)); CLS = np.empty(n, object); MID = MESH[ys, xs]; GF = FACE[ys, xs]; EDGED = np.full(n, np.inf)
for mi, m in enumerate(M):
    sel = np.nonzero(MID == mi)[0]
    if not len(sel): continue
    tri = TRI[ys[sel], xs[sel]]; bar = BAR[ys[sel], xs[sel]]; Q = (m['V'][m['corner'][tri]] * bar[..., None]).sum(1) * [1, -1, 1]; P[sel] = Q; CLS[sel] = np.array(m['cls'], object)[GF[sel] - m['faceOffset']]
    EDGED[sel] = np.min([np.minimum(Q[:, k] - m['lo'][k], m['hi'][k] - Q[:, k]) for k in m['edgeAxes']], axis=0)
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
ROLE = CLS.copy(); ROLE[(CLS == 'deck') & (EDGED < EDGE_CM)] = 'edge'
BC = lin(np.array([LOOK[r][0] for r in ROLE])); RO = np.array([LOOK[r][1] for r in ROLE]); ME = np.array([LOOK[r][2] for r in ROLE])
g = np.nonzero(ROLE == 'deck')[0]; BC[g] *= (1 + GRIT * (vnoise(P[g], 1.2, 7) * 2 - 1))[:, None]; RO[g] += 0.04 * (vnoise(P[g], 0.9, 9) * 2 - 1)          # fine grit: colour / roughness only
o = np.nonzero(ROLE == 'carrier')[0]; BC[o] *= (1 + 0.015 * (vnoise(P[o], 250.0, 3) * 2 - 1))[:, None]                                              # the P7 broad variation, same scale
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
for fn, arr in (('T_C03_Lift_BC.png', image(bc8)), ('T_C03_Lift_ORM.png', np.round(image(orm) * 255))): Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGB').save(os.path.join(WORK, 'textures', fn), optimize=True)
np.save(os.path.join(WORK, 'face_map.npy'), FACE)
CLSF = {m['name']: {c: int(sum(1 for x in m['cls'] if x == c)) for c in ('deck', 'carrier', 'side', 'under')} for m in M}
json.dump({'tag': TAG, 'covered': n, 'coveredFraction': round(n / RES / RES, 4), 'overlapTexels': overlap, 'facesByClass': CLSF, 'texelsByRole': {r: int((ROLE == r).sum()) for r in LOOK}, 'look': LOOK, 'edgeCm': EDGE_CM, 'grit': GRIT,
           'workPose': WORKPOSE, 'faceClass': {m['name']: m['cls'] for m in M}}, open(os.path.join(WORK, 'tex-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('P14_TEX', TAG, 'covered', n, 'overlap', overlap, CLSF, {r: int((ROLE == r).sum()) for r in LOOK})
