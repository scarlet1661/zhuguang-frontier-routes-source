# 砾环 drift composition (Claude): which candidate positions behind the equipment receive the existing light (star with scene shadows,
# installed lamps) - a back wall in permanent shadow cannot read without adding light.
# Star toward-light from the MAIN714 berth-frame fit (az -10, el 20; berth site root = identity) rotated by the approach-near site root.
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import g1_scene as G
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'bin011')); import b3_fit as B3
S = G.scene(); allt = np.concatenate([S[k] for k in S])
FIT = json.load(open(os.path.join(os.path.dirname(HERE), 'bin011', 'lightfit3.json'))); sdir = np.array(FIT['star']['toward'])
print('star toward', sdir.round(3), 'coef', FIT['coef'])
# validation: the near frame's lit vs dark rock should follow star visibility; sample visible mother-rock pixels
C = G.cameras(); cam = C['approach-near']; b = np.load(os.path.join(HERE, 'buf_approach-near.npz')); oid, depth = b['oid'], b['depth']; names = json.loads(str(b['names']))
F = 640 / np.tan(np.radians(26)); E, Bm = cam['eye'], cam['basis']
img = np.asarray(Image.open(cam['image']).convert('RGB'), float); lum = img @ [.2126, .7152, .0722]
k = names.index('foundation574/rock00'); ys, xs = np.nonzero((oid == k) & (depth > 500)); sel = np.arange(0, len(xs), 37); ys, xs = ys[sel], xs[sel]
d = Bm[0][None] + Bm[1][None] * ((xs[:, None] + .5 - 640) / F) - Bm[2][None] * ((ys[:, None] + .5 - 360) / F); d /= np.linalg.norm(d, axis=1)[:, None]
P = E + d * (depth[ys, xs] / (d @ Bm[0]))[:, None]
vis = B3.shadow_map(allt, sdir, P - d * 0.3, res=0.5, bias=1.0)
print('far rock samples', len(P), 'star-visible frac', vis.mean().round(3), 'lum median visible / shadowed', np.median(lum[ys, xs][vis > 0.5]) if (vis > 0.5).any() else None, np.median(lum[ys, xs][vis < 0.5]))
# candidate grid in the hole volume: star visibility at faces facing +x
grid = []
for x in (-60, -100, -150, -200, -250, -300):
    for y in range(-80, 101, 20):
        for z in (0, 15, 30, 50):
            grid.append([x, y, z])
grid = np.array(grid, float); gv = B3.shadow_map(allt, sdir, grid + np.array([2.0, 0, 0]), res=0.5, bias=1.0)
out = {}
for x in (-60, -100, -150, -200, -250, -300):
    m = grid[:, 0] == x; out[x] = round(float(gv[m].mean()), 3); print('x=%4d star-lit fraction %.3f' % (x, gv[m].mean()), 'lit points y/z:', grid[m & (gv > 0.5)][:, 1:].astype(int).tolist()[:12])
# lamps: L2 north (30,73,33.45)->(-8,108,14) 7500 cd 17/35 deg R 82 m; side light (-95.5,111,17.85)->(-174,111.5,2) 4000 cd 6/10 deg R 120 m
lamps = [dict(n='L2', m=np.array([30, 73, 33.45]), t=np.array([-8, 108, 14]), cd=7500, i=17, o=35, r=82), dict(n='side', m=np.array([-95.5, 111, 17.85]), t=np.array([-174, 111.5, 2]), cd=4000, i=6, o=10, r=120),
         dict(n='L1', m=np.array([100, -122, 84.94]), t=np.array([74, -91, 25]), cd=30000, i=18, o=32, r=114)]
for L in lamps:
    ax = (L['t'] - L['m']) / np.linalg.norm(L['t'] - L['m']); lv = L['m'] - grid; dd = np.linalg.norm(lv, axis=1); ct = (-lv / dd[:, None]) @ ax
    inside = (ct > np.cos(np.radians(L['o']))) & (dd < L['r']); print(L['n'], 'grid points inside cone+range', int(inside.sum()), grid[inside][:6].astype(int).tolist())
json.dump(dict(star=sdir.tolist(), starLitFractionByX=out), open(os.path.join(HERE, 'light_probe.json'), 'w'), indent=1)
