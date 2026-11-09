# ART-K01-01 port segment (Claude): texture composer for the private material MI_K01Port (numpy only).
# Rasterises every region triangle of data/atlas.npz into the 2K atlas by its material ROLE, then writes
#   T_K01Port_BC  (sRGB)  = role albedo x (1 + broad world-space variation), no AO multiplied in (UE applies ORM.R to indirect light only);
#   T_K01Port_ORM (linear) R = baked AO (textures/ao_bake.png), G = role roughness + gentle variation, B = role metalness.
# Empty texels are filled from the nearest filled texel (h + w passes) so mips never pull in black.
# Usage: python k2_tex.py <candidate work dir> <look json>
import sys, os, json
import numpy as np
from PIL import Image
CAND, LOOKP = sys.argv[1:3]
LOOK = json.load(open(LOOKP, encoding='utf-8')); RL = LOOK['roles']; ROLES = LOOK['roleOrder']
Z = np.load(os.path.join(CAND, 'data', 'atlas.npz')); IDS = sorted({k.split('__')[0] for k in Z.files})
ao = np.asarray(Image.open(os.path.join(CAND, 'textures', 'ao_bake.png')).convert('L'), np.float32) / 255.0; S = ao.shape[0]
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
ROLE = np.full((S, S), -1, np.int16); POS = np.zeros((S, S, 3), np.float32); stats = {}
for pid in IDS:
    uv, pos, role = Z[pid + '__uv'], Z[pid + '__pos'], Z[pid + '__role']; px = uv[..., 0] * S - 0.5; py = (1.0 - uv[..., 1]) * S - 0.5; n = 0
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
        ROLE[Y, X] = int(role[t]); POS[Y, X] = l1[:, None] * pos[t, 0] + l2[:, None] * pos[t, 1] + l3[:, None] * pos[t, 2]; n += int(m.sum())
    stats[pid] = n
filled = ROLE >= 0
for _ in range(LOOK['dilatePx']):                                                       # grow roles / positions into the gutter
    if filled.all(): break
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        src = np.roll(np.roll(ROLE, dy, 0), dx, 1); sp = np.roll(np.roll(POS, dy, 0), dx, 1); m = (ROLE < 0) & (src >= 0)
        ROLE[m] = src[m]; POS[m] = sp[m]
    filled = ROLE >= 0
idx = np.nonzero(ROLE >= 0); P = POS[idx].astype(np.float64); r = ROLE[idx]
alb = np.array([RL[ROLES[k]]['albedo'] for k in range(len(ROLES))], np.float64); rough = np.array([RL[ROLES[k]]['rough'] for k in range(len(ROLES))])
metal = np.array([RL[ROLES[k]]['metal'] for k in range(len(ROLES))]); broad = np.array([RL[ROLES[k]].get('broad', 0.0) for k in range(len(ROLES))])
rvar = np.array([RL[ROLES[k]].get('roughVar', 0.0) for k in range(len(ROLES))])
nb = 0.65 * vnoise(P / LOOK['broadScaleCm'], 11) + 0.35 * vnoise(P / (LOOK['broadScaleCm'] * 0.37), 12)
nr = vnoise(P / LOOK['roughScaleCm'], 21)
BC = np.zeros((S, S, 3), np.float64); ORM = np.zeros((S, S, 3), np.float64)
BC[idx] = alb[r] * (1.0 + broad[r][:, None] * nb[:, None])
ORM[..., 0] = np.clip(ao, LOOK['aoFloor'], 1.0); ORM[idx[0], idx[1], 1] = np.clip(rough[r] + rvar[r] * nr, 0.05, 1.0); ORM[idx[0], idx[1], 2] = metal[r]
empty = ROLE < 0; BC[empty] = alb[ROLES.index(LOOK['emptyRole'])]; ORM[empty, 1] = RL[LOOK['emptyRole']]['rough']; ORM[empty, 2] = RL[LOOK['emptyRole']]['metal']
def srgb(x): return np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.power(np.clip(x, 0, None), 1 / 2.4) - 0.055)
Image.fromarray((np.clip(srgb(BC), 0, 1) * 255 + 0.5).astype(np.uint8), 'RGB').save(os.path.join(CAND, 'textures', 'T_K01Port_BC.png'))
Image.fromarray((np.clip(ORM, 0, 1) * 255 + 0.5).astype(np.uint8), 'RGB').save(os.path.join(CAND, 'textures', 'T_K01Port_ORM.png'))
cov = {ROLES[k]: int((ROLE == k).sum()) for k in range(len(ROLES))}
json.dump({'size': S, 'texelsPerPart': stats, 'texelsPerRole': cov, 'filledShare': round(float((ROLE >= 0).mean()), 4), 'look': LOOK},
          open(os.path.join(CAND, 'data', 'textures-log.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('K2_TEX', stats, cov)
