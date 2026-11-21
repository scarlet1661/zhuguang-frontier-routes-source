# 砾环 drift composition (Claude): where the near-view hole is in 3D, and how bright the real frame shows the mother rock around it.
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import g1_scene as G
S = G.scene(); C = G.cameras(); cam = C['approach-near']; b = np.load(os.path.join(HERE, 'buf_approach-near.npz')); oid, depth, tri = b['oid'], b['depth'], b['tri']; names = json.loads(str(b['names']))
F = 640 / np.tan(np.radians(26)); E, B = cam['eye'], cam['basis']
def ray(x, y):
    x = np.asarray(x, float)[..., None]; y = np.asarray(y, float)[..., None]
    d = B[0] + B[1] * ((x + .5 - 640) / F) - B[2] * ((y + .5 - 360) / F); return d / np.linalg.norm(d, axis=-1)[..., None]
img = np.asarray(Image.open(cam['image']).convert('RGB'), float); lum = img @ [.2126, .7152, .0722]
hole = oid < 0; hole[:60] = False; hole[230:] = False; hole[:, :640] = False; hole[:, 1000:] = False
ys, xs = np.nonzero(hole); print('hole px', len(xs), 'x', xs.min(), xs.max(), 'y', ys.min(), ys.max())
# rim: mother-rock pixels adjacent to the hole
k = names.index('foundation574/rock00'); rimmask = np.zeros_like(hole)
for dy in (-2, 0, 2):
    for dx in (-2, 0, 2): rimmask |= np.roll(np.roll(hole, dy, 0), dx, 1)
rimmask &= (oid == k); ry, rx = np.nonzero(rimmask); P = E + ray(rx, ry) * (depth[ry, rx] / (ray(rx, ry) @ B[0]))[:, None]
print('rim px', len(rx), 'site x', P[:, 0].min().round(1), P[:, 0].max().round(1), 'y', P[:, 1].min().round(1), P[:, 1].max().round(1), 'z', P[:, 2].min().round(1), P[:, 2].max().round(1))
print('rim lum p10/50/90', np.percentile(lum[ry, rx], [10, 50, 90]).round(1))
# rock pixels by depth band: luminance
mr = oid == k; dm = depth
for lo, hi in ((0, 200), (200, 500), (500, 700), (700, 850), (850, 1000), (1000, 3000)):
    m = mr & (dm >= lo) & (dm < hi)
    if m.any(): print('rock depth %4d-%4d px %6d lum p10/50/90' % (lo, hi, m.sum()), np.percentile(lum[m], [10, 50, 90]).round(1))
# rim points in the hole plane: fit plane & centroid; hole outline in site (for the plan section)
rim = dict(points=P.tolist()[::7], screen=np.stack([rx, ry], 1).tolist()[::7])
# straight-line rays through the hole: where do they cross x = -150 .. -300
hy, hx = np.nonzero(hole); R = ray(hx[::25], hy[::25])
for X in (-100, -150, -200, -300):
    t = (X - E[0]) / R[:, 0]; Q = E + R * t[:, None]; print('rays at x=%d: y %.1f..%.1f z %.1f..%.1f' % (X, Q[:, 1].min(), Q[:, 1].max(), Q[:, 2].min(), Q[:, 2].max()))
json.dump(rim, open(os.path.join(HERE, 'hole_rim.json'), 'w'))
