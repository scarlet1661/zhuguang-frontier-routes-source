# 砾环 011 bin wall fold (Claude): the -45 deg wall facet of 011 (FBX faces 115/116) at berth-wide: visible z range per column, texture seam
# heights from the real frame (luminance minima along the facet), screen px per metre, ladder distance.
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import b1_survey as B
C = np.array([70.0, -90.0]); A = np.radians(-30); Bz = np.radians(-60)
PA = np.array([C[0] + 10 * np.cos(A), C[1] + 10 * np.sin(A)]); PB = np.array([C[0] + 10 * np.cos(Bz), C[1] + 10 * np.sin(Bz)]); W = np.linalg.norm(PB - PA); tdir = (PB - PA) / W
nrm = np.array([np.cos(np.radians(-45)), np.sin(np.radians(-45)), 0])
def P(s, z): return np.array([PA[0] + tdir[0] * s, PA[1] + tdir[1] * s, z])
img = np.asarray(Image.open(B.IMG).convert('RGB'), np.float64); lum = (img / 255) ** 2.2 @ np.array([.2126, .7152, .0722])
ib = np.load(os.path.join(HERE, 'idbuf.npz')); names = json.loads(str(ib['names'])); oid, tri = ib['oid'], ib['tri']; k = names.index('011')
out = dict(width=W, cornerA=PA.tolist(), cornerB=PB.tolist(), normal=nrm.tolist(), columns={})
for s in (0.3, 1.0, 2.0, 2.588, 3.5, 4.5, 4.9):
    zs = np.arange(26.05, 3.0, -0.01); pts = np.array([P(s, z) for z in zs]); xy, dep = B.proj(pts)
    ok = (xy[:, 1] < 719.5) & (xy[:, 0] < 1279.5)
    xi = np.clip(xy[:, 0].astype(int), 0, 1279); yi = np.clip(xy[:, 1].astype(int), 0, 719)
    vis = ok & (oid[yi, xi] == k) & np.isin(tri[yi, xi], [115, 116])
    zv = zs[vis]; prof = lum[yi[vis], xi[vis]]
    # seams: local minima of luminance (smoothed) deeper than 0.01 below the +-0.4 m median
    mins = []
    for i in range(20, len(prof) - 20):
        w = prof[i - 20:i + 21]
        if prof[i] == w.min() and np.median(w) - prof[i] > 0.012: mins.append(round(float(zv[i]), 2))
    pxm = float(np.linalg.norm(xy[vis][0] - xy[vis][-1]) / max(zv[0] - zv[-1], 1e-6)) if vis.sum() > 2 else 0
    out['columns'][str(s)] = dict(visibleZ=[round(float(zv.min()), 2), round(float(zv.max()), 2)] if vis.any() else None, pxPerMz=round(pxm, 1),
                                  topScreen=np.round(xy[vis][0], 1).tolist() if vis.any() else None, bottomScreen=np.round(xy[vis][-1], 1).tolist() if vis.any() else None, seamZ=mins)
hp = B.proj(np.array([P(0, 23), P(W, 23)]))[0]; out['pxPerMs_at_z23'] = round(float(np.linalg.norm(hp[1] - hp[0]) / W), 1)
lad = B.scene()['ladder691'].reshape(-1, 3); out['ladderMinDistToFacetCornerA'] = round(float(np.linalg.norm(lad[:, :2] - PA, axis=1).min()), 3)
print(json.dumps(out, indent=1)); json.dump(out, open(os.path.join(HERE, 'facet.json'), 'w'), indent=1)
