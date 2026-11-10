# ART-K01-01 starboard fore hull (Claude, MAIN416): texture composer for the private material MI_K01StarboardHullFore (numpy only).
# Copied from the frozen composer source-starboard/k4_tex.py (itself the port composer k2_tex.py). The role maths (albedo x broad variation,
# roughness + variation, metalness, AO in ORM.R only, never multiplied into BC) and the look values (k6_look.json = k2_look.json, the values the
# installed T_K01Port page was made from) are unchanged, so the starboard plate and band continue the installed port hull. MAIN416 changes:
#   - one part, one 1K page; names, page size and the dilation width come from the params (atlas.dilatePx);
#   - the AO bake is read from data/ao_bake.png (the package ships two textures only);
#   - a triangle that covers no texel centre (sub-texel slivers) still gets the texel under its centroid when no other triangle owns it,
#     so its island is filled with its own role and not with the page fill.
# Usage: python k6_tex.py <work dir> <look json> <params json>
import sys, os, json
import numpy as np
from PIL import Image
CAND, LOOKP, PARAMS = sys.argv[1:4]
LOOK = json.load(open(LOOKP, encoding='utf-8')); RL = LOOK['roles']; ROLES = LOOK['roleOrder']; PR = json.load(open(PARAMS, encoding='utf-8')); PID = PR['part']; DIL = PR['atlas']['dilatePx']
Z = np.load(os.path.join(CAND, 'data', 'atlas.npz'))
ao = np.asarray(Image.open(os.path.join(CAND, 'data', 'ao_bake.png')).convert('L'), np.float32) / 255.0; S = ao.shape[0]
assert S == PR['atlas']['size'], (S, PR['atlas']['size'])
def vnoise(P, seed):
    i = np.floor(P).astype(np.int64); f = P - i; f = f * f * f * (f * (f * 6 - 15) + 10)
    def h(a, b, c):
        x = (a * 73856093) ^ (b * 19349663) ^ (c * 83492791) ^ (seed * 2654435761)
        x = (x ^ (x >> 13)) * 1274126177; x = x ^ (x >> 16); return ((x & 0xFFFF).astype(np.float64) / 65535.0) * 2 - 1
    out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2]); out = out + w * h(i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz)
    return out
ROLE = np.full((S, S), -1, np.int16); POS = np.zeros((S, S, 3), np.float32)
uv, pos, role = Z[PID + '__uv'], Z[PID + '__pos'], Z[PID + '__role']; px = uv[..., 0] * S - 0.5; py = (1.0 - uv[..., 1]) * S - 0.5; covered = np.zeros(len(uv), bool)
for t in range(len(uv)):
    x0, x1 = max(int(np.floor(px[t].min())), 0), min(int(np.ceil(px[t].max())), S - 1); y0, y1 = max(int(np.floor(py[t].min())), 0), min(int(np.ceil(py[t].max())), S - 1)
    if x1 < x0 or y1 < y0: continue
    X, Y = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1)); X = X.ravel(); Y = Y.ravel()
    (ax, ay), (bx, by), (cx, cy) = zip(px[t], py[t]); dd = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
    if abs(dd) < 1e-12: continue
    l1 = ((by - cy) * (X - cx) + (cx - bx) * (Y - cy)) / dd; l2 = ((cy - ay) * (X - cx) + (ax - cx) * (Y - cy)) / dd; l3 = 1 - l1 - l2
    m = (l1 >= -1e-6) & (l2 >= -1e-6) & (l3 >= -1e-6)
    if not m.any(): continue
    X, Y, l1, l2, l3 = X[m], Y[m], l1[m], l2[m], l3[m]
    ROLE[Y, X] = int(role[t]); POS[Y, X] = l1[:, None] * pos[t, 0] + l2[:, None] * pos[t, 1] + l3[:, None] * pos[t, 2]; covered[t] = True
orphans = 0
for t in np.nonzero(~covered)[0]:                                                        # no texel centre inside: the texel under the centroid, if it is free
    x = int(np.clip(np.rint(px[t].mean()), 0, S - 1)); y = int(np.clip(np.rint(py[t].mean()), 0, S - 1))
    if ROLE[y, x] < 0: ROLE[y, x] = int(role[t]); POS[y, x] = pos[t].mean(0); orphans += 1
ISLAND = ROLE >= 0                                                                       # texels covered by a triangle
for _ in range(DIL):                                                                     # grow roles / positions into the gutter
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        src = np.roll(np.roll(ROLE, dy, 0), dx, 1); sp = np.roll(np.roll(POS, dy, 0), dx, 1); m = (ROLE < 0) & (src >= 0)
        ROLE[m] = src[m]; POS[m] = sp[m]
BAND = ROLE >= 0                                                                         # islands + their own dilation band
idx = np.nonzero(BAND); P = POS[idx].astype(np.float64); r = ROLE[idx]
alb = np.array([RL[ROLES[k]]['albedo'] for k in range(len(ROLES))], np.float64); rough = np.array([RL[ROLES[k]]['rough'] for k in range(len(ROLES))])
metal = np.array([RL[ROLES[k]]['metal'] for k in range(len(ROLES))]); broad = np.array([RL[ROLES[k]].get('broad', 0.0) for k in range(len(ROLES))])
rvar = np.array([RL[ROLES[k]].get('roughVar', 0.0) for k in range(len(ROLES))])
nb = 0.65 * vnoise(P / LOOK['broadScaleCm'], 11) + 0.35 * vnoise(P / (LOOK['broadScaleCm'] * 0.37), 12)
nr = vnoise(P / LOOK['roughScaleCm'], 21)
BC = np.zeros((S, S, 3), np.float64); ORM = np.zeros((S, S, 3), np.float64)
BC[idx] = alb[r] * (1.0 + broad[r][:, None] * nb[:, None])
ORM[idx[0], idx[1], 1] = np.clip(rough[r] + rvar[r] * nr, 0.05, 1.0); ORM[idx[0], idx[1], 2] = metal[r]
AOV = ISLAND | (BAND & (ao > 1.0 / 255.0))                                               # baked AO: islands, and the bake margin inside the band
ORM[..., 0] = np.where(AOV, np.clip(ao, LOOK['aoFloor'], 1.0), 0.0)
def pushpull(img, mask):
    """fill the texels outside mask from the coverage-weighted pyramid of the texels inside it (coarser level wins only where nothing is near)"""
    pyr = [(img * mask[..., None], mask.astype(np.float64))]
    while pyr[-1][1].shape[0] > 1:
        I, W = pyr[-1]; h = I.shape[0] // 2
        pyr.append((I.reshape(h, 2, h, 2, -1).sum((1, 3)), W.reshape(h, 2, h, 2).sum((1, 3))))
    I, W = pyr[-1]; avg = I / np.maximum(W[..., None], 1e-12)
    for lvl in range(len(pyr) - 2, -1, -1):
        I, W = pyr[lvl]; up = np.repeat(np.repeat(avg, 2, 0), 2, 1)
        avg = np.where(W[..., None] > 0, I / np.maximum(W[..., None], 1e-12), up)
    return np.where(mask[..., None], img, avg)
BC = pushpull(BC, BAND); ORM[..., 1:] = pushpull(ORM[..., 1:], BAND); ORM[..., :1] = pushpull(ORM[..., :1], AOV)
def srgb(x): return np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.power(np.clip(x, 0, None), 1 / 2.4) - 0.055)
B8 = (np.clip(srgb(BC), 0, 1) * 255 + 0.5).astype(np.uint8); O8 = (np.clip(ORM, 0, 1) * 255 + 0.5).astype(np.uint8)
os.makedirs(os.path.join(CAND, 'textures'), exist_ok=True)
Image.fromarray(B8, 'RGB').save(os.path.join(CAND, 'textures', PR['material']['bc'])); Image.fromarray(O8, 'RGB').save(os.path.join(CAND, 'textures', PR['material']['orm']))
RS = {}
for k, name in enumerate(ROLES):
    m = ISLAND & (ROLE == k)
    if not m.any(): continue
    RS[name] = {'texels': int(m.sum()), 'bcMedianSrgb8': [int(np.median(B8[..., c][m])) for c in range(3)],
                'bcP5P95Srgb8': [[int(np.percentile(B8[..., c][m], 5)), int(np.percentile(B8[..., c][m], 95))] for c in range(3)],
                'roughMedian8': int(np.median(O8[..., 1][m])), 'roughP5P95_8': [int(np.percentile(O8[..., 1][m], 5)), int(np.percentile(O8[..., 1][m], 95))],
                'metalMedian8': int(np.median(O8[..., 2][m])), 'aoMedian8': int(np.median(O8[..., 0][m])), 'aoP5_8': int(np.percentile(O8[..., 0][m], 5))}
json.dump({'size': S, 'islandTexels': int(ISLAND.sum()), 'islandShare': round(float(ISLAND.mean()), 4), 'bandShare': round(float(BAND.mean()), 4),
           'trianglesWithoutATexelCentre': int((~covered).sum()), 'centroidTexelsGiven': orphans,
           'emptyAfterFill': int((~np.isfinite(BC)).any(axis=2).sum()), 'perRole': RS, 'look': LOOK,
           'colourSpace': {PR['material']['bc']: 'sRGB (8 bit RGB; UE: sRGB on, TC_Default)', PR['material']['orm']: 'linear (8 bit RGB; R = AO, G = roughness, B = metallic; UE: sRGB off, TC_Masks)'},
           'padding': 'dilate %d px from each island (nearest role / position), then push-pull fill of the rest of the page' % DIL},
          open(os.path.join(CAND, 'data', 'textures-log.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('K6_TEX', {k: v['texels'] for k, v in RS.items()}, 'island share', round(float(ISLAND.mean()), 4), 'no-centre triangles', int((~covered).sum()), 'centroid texels', orphans)
