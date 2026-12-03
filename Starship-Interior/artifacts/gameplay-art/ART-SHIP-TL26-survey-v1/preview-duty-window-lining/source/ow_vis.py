# TL26 duty observation-window lining study (Claude): what of the window lining behind the duty console the player can actually see.
#   CPU z-buffer of the pieces from a shot's camera (same camera maths as r4_build_bl look(): 1280 x 720, horizontal fov, z up; UE left-handed so right = up x forward).
#   Glass does not occlude (it renders clear). Every visible pixel gets its face, its 3D point and a lining region; counts per region, the lowest visible z on each jamb,
#   and a false-colour overlay on the matching render.
# Usage: python -B ow_vis.py <pieces.npz> <shots json> <shot name> <render png or -> <out json> <out overlay png or ->
import sys, json
import numpy as np
sys.dont_write_bytecode = True
PIECES, SHOTS, NAME, PNG, OUTJ, OUTP = sys.argv[1:7]
W, H = 1280, 720
D = np.load(PIECES); n = D['n']; off = np.r_[0, np.cumsum(n)]; P = D['pts']; part = D['part'].astype(str); piece = D['piece'].astype(str); zone = D['zone'].astype(str)
S = [s for s in json.load(open(SHOTS, encoding='utf-8'))['shots'] if s['name'] == NAME][0]
E, T = np.array(S['eye'], float), np.array(S['target'], float)
F = (T - E) / np.linalg.norm(T - E); R = np.cross([0.0, 0.0, 1.0], F); R /= np.linalg.norm(R); U = np.cross(F, R)
FX = (W / 2) / np.tan(np.radians(S['hfov']) / 2)
hide = set(S.get('hide', []))
NEAR = 2.0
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
    if part[f] == 'SM_TL26_Glass' or part[f] in hide: continue
    V = P[off[f]:off[f + 1]]; C = cam(V)
    if C[:, 2].max() < NEAR: continue
    sx, sy = W / 2 + C[:, 0] / np.maximum(C[:, 2], 1e-3) * FX, H / 2 - C[:, 1] / np.maximum(C[:, 2], 1e-3) * FX
    if C[:, 2].min() >= NEAR and (sx.max() < 0 or sx.min() >= W or sy.max() < 0 or sy.min() >= H): continue
    for i in range(1, len(V) - 1):
        tri = clip([V[0], V[i], V[i + 1]])
        if len(tri) < 3: continue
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
X = E + dirs * np.where(np.isfinite(ZB), ZB, 0.0)[..., None]
vis = FB >= 0; fpc = np.where(vis, piece[np.maximum(FB, 0)], ''); fpt = np.where(vis, part[np.maximum(FB, 0)], '')
# lining regions of the duty window (x 440..600, glass z 32..187); the seam behind the console top (z < 76) is flagged separately
x, y, z = X[..., 0], X[..., 1], X[..., 2]
# inside the hull only (exterior surfaces seen through the glass have y > -60)
win = (x > 395) & (x < 645) & (y > -125) & (y < -59.5) & (z > -1) & (z < 230)
LP = ['liner', 'reveal_duty_starboard'] + [p for p in np.unique(fpc) if p.startswith('ow_')]
lin = vis & win & np.isin(fpc, LP)
rev = lin & (fpc != 'liner')                                            # reveal (now) or the new lining pieces (A / B): the window frame itself
edge = lin & (fpc == 'liner') & (((x > 425) & (x < 615) & (z > 20) & (z < 198)))   # liner within ~15 cm of the opening: the wall junction
REG = {}
REG['sill'] = rev & (z < 40.0)
REG['jamb_aft'] = rev & (x < 470) & (z >= 40.0) & (z < 178)
REG['jamb_fore'] = rev & (x > 570) & (z >= 40.0) & (z < 178)
REG['head'] = rev & (z >= 178)
REG['frame_other'] = rev & ~(REG['sill'] | REG['jamb_aft'] | REG['jamb_fore'] | REG['head'])
REG['wall_junction'] = edge & ~rev
behind = (x > 436) & (x < 604) & (y > -101) & (z < 76.0)
res = {'shot': NAME, 'eye': S['eye'], 'target': S['target'], 'hfov': S['hfov'], 'pieces': PIECES, 'regions': {}}
for k, m in REG.items():
    ys, xs = np.nonzero(m)
    res['regions'][k] = {'px': int(m.sum()), 'behindConsoleTopPx': int((m & behind).sum()), 'bbox': [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if len(xs) else None,
                         'zRange': [round(float(z[m].min()), 1), round(float(z[m].max()), 1)] if m.any() else None}
# what hides the lining behind the console: first visible piece along the lines of sight to sample points on the sill / lower jambs
res['behindConsoleTopVisiblePx'] = int((lin & behind).sum())
newl = vis & np.char.startswith(fpc.astype(str), 'ow_'); low = newl & (z < 76.0) & (x > 425) & (x < 615)
res['newLiningPx'] = int(newl.sum()); res['newLiningBelowTopPx'] = int(low.sum())
res['newLiningBelowTopBBox'] = (lambda ys, xs: [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if len(xs) else None)(*np.nonzero(low))
res['glassVisiblePx'] = None
cnt = {}
for p in np.unique(fpc[vis & win]): cnt[str(p)] = int(((fpc == p) & vis & win).sum())
res['piecesInWindowZonePx'] = dict(sorted(cnt.items(), key=lambda kv: -kv[1])[:30])
json.dump(res, open(OUTJ, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
if OUTP != '-':
    from PIL import Image
    if PNG != '-': base = np.asarray(Image.open(PNG).convert('RGB'), float)
    else:   # no render yet: flat shading by face normal (framing preview only)
        NF = np.zeros((len(n), 3))
        for f in np.unique(FB[vis]):
            V = P[off[f]:off[f + 1]]; v = sum(np.cross(V[i], V[(i + 1) % len(V)]) for i in range(len(V))); NF[f] = v / max(np.linalg.norm(v), 1e-12)
        Ld = np.array([0.3, -0.5, 0.8]); Ld /= np.linalg.norm(Ld); sh = np.where(vis, 50 + 170 * np.abs(NF[np.maximum(FB, 0)] @ Ld), 20.0)
        base = np.repeat(sh[..., None], 3, -1)
    COL = {'sill': (255, 40, 40), 'jamb_aft': (40, 200, 255), 'jamb_fore': (60, 255, 80), 'head': (255, 220, 40), 'frame_other': (255, 140, 0), 'wall_junction': (230, 80, 255)}
    O = base * 0.55
    if PNG == '-': O = base.copy()                                         # framing preview: plain shading, new lining tinted
    if PNG == '-': O[np.char.startswith(fpc.astype(str), 'ow_')] *= np.array([1.0, 0.75, 0.55])
    else:
        for k, m in REG.items(): O[m] = 0.35 * base[m] + 0.65 * np.array(COL[k])
        O[lin & behind] = np.array((255, 255, 255))
    Image.fromarray(np.clip(O, 0, 255).astype(np.uint8)).save(OUTP)
print('OW_VIS', NAME, json.dumps({k: v['px'] for k, v in res['regions'].items()}), 'behindTop', res['behindConsoleTopVisiblePx'])
