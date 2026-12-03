# TL26 helm side locker study (Claude): what of the helm side locker a camera actually sees (CPU z-buffer, same camera maths as r4_build_bl look(): 1280 x 720, horizontal fov, z up,
#   UE left-handed so right = up x forward). Glass does not occlude. Regions of the locker envelope x 900..1060, y -446..-412, z -0.6..58:
#   front_aft (y >= -412.2, x < 926), front_seat (x 926..979, behind / under the jump seat mount), front_fore (x > 979), end_fore (x >= 1059.8), end_aft (x <= 900.2), top (z >= 57.8);
#   counted for the locker and every new piece (prefix hl_); plus jump seat pixels (helm_jump_*). Writes counts, bboxes and an overlay (on a render, or a flat-shaded preview with '-').
# Usage: python -B hl_vis.py <pieces.npz> <shots json> <shot name> <render png or -> <out json> <out png or ->
import sys, json
import numpy as np
sys.dont_write_bytecode = True
PIECES, SHOTS, NAME, PNG, OUTJ, OUTP = sys.argv[1:7]
W, H = 1280, 720
D = np.load(PIECES); n = D['n']; off = np.r_[0, np.cumsum(n)]; P = D['pts']; part = D['part'].astype(str); piece = D['piece'].astype(str)
S = [s for s in json.load(open(SHOTS, encoding='utf-8'))['shots'] if s['name'] == NAME][0]
E, T = np.array(S['eye'], float), np.array(S['target'], float)
F = (T - E) / np.linalg.norm(T - E); R = np.cross([0.0, 0.0, 1.0], F); R /= np.linalg.norm(R); U = np.cross(F, R)
FX = (W / 2) / np.tan(np.radians(S['hfov']) / 2); NEAR = 2.0
def clip(poly):
    out = []
    for i in range(len(poly)):
        a, b = poly[i], poly[(i + 1) % len(poly)]; da, db = (a - E) @ F - NEAR, (b - E) @ F - NEAR
        if da >= 0: out.append(a)
        if (da >= 0) != (db >= 0): out.append(a + (b - a) * (da / (da - db)))
    return out
ZB = np.full((H, W), np.inf); FB = np.full((H, W), -1, int)
cam = lambda Q: np.stack([(Q - E) @ R, (Q - E) @ U, (Q - E) @ F], -1)
for f in range(len(n)):
    if part[f] == 'SM_TL26_Glass': continue
    V = P[off[f]:off[f + 1]]; C = cam(V)
    if C[:, 2].max() < NEAR: continue
    sx, sy = W / 2 + C[:, 0] / np.maximum(C[:, 2], 1e-3) * FX, H / 2 - C[:, 1] / np.maximum(C[:, 2], 1e-3) * FX
    if C[:, 2].min() >= NEAR and (sx.max() < 0 or sx.min() >= W or sy.max() < 0 or sy.min() >= H): continue
    for i in range(1, len(V) - 1):
        tri = clip([V[0], V[i], V[i + 1]])
        for k in range(1, len(tri) - 1):
            Q = np.array([tri[0], tri[k], tri[k + 1]]); C = cam(Q); z = C[:, 2]
            x, y = W / 2 + C[:, 0] / z * FX, H / 2 - C[:, 1] / z * FX
            x0, x1 = max(int(np.floor(x.min())), 0), min(int(np.ceil(x.max())), W - 1); y0, y1 = max(int(np.floor(y.min())), 0), min(int(np.ceil(y.max())), H - 1)
            if x0 > x1 or y0 > y1: continue
            den = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
            if abs(den) < 1e-12: continue
            gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            l0 = ((y[1] - y[2]) * (gx - x[2]) + (x[2] - x[1]) * (gy - y[2])) / den; l1 = ((y[2] - y[0]) * (gx - x[2]) + (x[0] - x[2]) * (gy - y[2])) / den; l2 = 1 - l0 - l1
            m = (l0 >= 0) & (l1 >= 0) & (l2 >= 0)
            if not m.any(): continue
            iz = l0 / z[0] + l1 / z[1] + l2 / z[2]; dz = np.where(m, 1.0 / np.where(m, iz, 1.0), np.inf)
            sub = ZB[y0:y1 + 1, x0:x1 + 1]; w = dz < sub; sub[w] = dz[w]; FB[y0:y1 + 1, x0:x1 + 1][w] = f
gx, gy = np.meshgrid(np.arange(W) + 0.5, np.arange(H) + 0.5)
dirs = F[None, None] + ((gx - W / 2) / FX)[..., None] * R + (-(gy - H / 2) / FX)[..., None] * U
X = E + dirs * np.where(np.isfinite(ZB), ZB, 0.0)[..., None]; x, y, z = X[..., 0], X[..., 1], X[..., 2]
vis = FB >= 0; fpc = np.where(vis, piece[np.maximum(FB, 0)], '')
lock = vis & ((fpc == 'helm_side_locker') | np.char.startswith(fpc.astype(str), 'hl_'))
REG = {'top': lock & (z >= 57.8), 'end_fore': lock & (x >= 1059.8) & (z < 57.8), 'end_aft': lock & (x <= 900.2) & (z < 57.8)}
fr = lock & (y >= -412.2) & (z < 57.8) & (x > 900.2) & (x < 1059.8)
REG['front_aft'] = fr & (x < 926); REG['front_seat'] = fr & (x >= 926) & (x <= 979); REG['front_fore'] = fr & (x > 979)
REG['inside_or_other'] = lock & ~(REG['top'] | REG['end_fore'] | REG['end_aft'] | fr)
bb = lambda m: (lambda ys, xs: [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if len(xs) else None)(*np.nonzero(m))
res = {'shot': NAME, 'kind': S['kind'], 'eye': S['eye'], 'target': S['target'], 'hfov': S['hfov'], 'pieces': PIECES,
       'regions': {k: {'px': int(m.sum()), 'bbox': bb(m), 'zRange': [round(float(z[m].min()), 1), round(float(z[m].max()), 1)] if m.any() else None} for k, m in REG.items()},
       'lockerPx': int(lock.sum()), 'jumpSeatPx': int((vis & np.char.startswith(fpc.astype(str), 'helm_jump')).sum()), 'jumpSeatBBox': bb(vis & np.char.startswith(fpc.astype(str), 'helm_jump'))}
res['newPiecesPx'] = {str(p): int(((fpc == p) & vis).sum()) for p in np.unique(fpc[vis]) if str(p).startswith('hl_')}
json.dump(res, open(OUTJ, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
if OUTP != '-':
    from PIL import Image
    if PNG != '-': base = np.asarray(Image.open(PNG).convert('RGB'), float)
    else:
        NF = np.zeros((len(n), 3))
        for f in np.unique(FB[vis]):
            V = P[off[f]:off[f + 1]]; v = sum(np.cross(V[i], V[(i + 1) % len(V)]) for i in range(len(V))); NF[f] = v / max(np.linalg.norm(v), 1e-12)
        Ld = np.array([0.3, -0.5, 0.8]); Ld /= np.linalg.norm(Ld); sh = np.where(vis, 50 + 170 * np.abs(NF[np.maximum(FB, 0)] @ Ld), 20.0); base = np.repeat(sh[..., None], 3, -1)
    COL = {'top': (255, 220, 40), 'end_fore': (60, 255, 80), 'end_aft': (40, 200, 255), 'front_aft': (255, 140, 0), 'front_seat': (255, 40, 40), 'front_fore': (230, 80, 255), 'inside_or_other': (255, 255, 255)}
    O = base * 0.6
    for k, m in REG.items(): O[m] = 0.35 * base[m] + 0.65 * np.array(COL[k])
    js = vis & np.char.startswith(fpc.astype(str), 'helm_jump'); O[js] = 0.6 * base[js] + 0.4 * np.array((80, 160, 255))
    Image.fromarray(np.clip(O, 0, 255).astype(np.uint8)).save(OUTP)
print('HL_VIS', NAME, json.dumps({k: v['px'] for k, v in res['regions'].items()}), 'jump', res['jumpSeatPx'])
