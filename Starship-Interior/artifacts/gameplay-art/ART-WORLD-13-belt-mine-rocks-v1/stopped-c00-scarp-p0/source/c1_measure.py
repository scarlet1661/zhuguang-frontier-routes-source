# MAIN667 measure: rasterise the carved C00 at the approach-far camera (z-buffer, pixel centres), label every visible pixel by surface
# (cliff C / shelf T / upper riser U / untouched), mask pixels where the survey saw another object in front, then read the native 720p
# before / after renders: pixel counts, per-column projected cliff height, mean luminance per surface, step contrast across the crease.
# Usage: python c1_measure.py <survey dir> <carve dir> <render dir> <out json>
import sys, os, json, math
import numpy as np
from PIL import Image
SV, CV, RD, OUTJ = sys.argv[1:5]
S = json.load(open(os.path.join(SV, 'survey.json'))); cam = S['camera']; E = np.array(cam['eye']); FW, RT, UP = [np.array(x, float) for x in cam['basis']]; FPX = 640 / math.tan(math.radians(cam['fov'] / 2))
ID = np.load(os.path.join(SV, 'idmap.npz'), allow_pickle=True); NAME = ID['NAME']; DEP = ID['DEP']; X0, Y0, X1, Y1 = [int(v) for v in ID['box']]
C = np.load(os.path.join(CV, 'carved.npz')); TS, CUT = C['TS'], C['CUT']; R = json.load(open(os.path.join(CV, 'carve-report.json'))); PL = R['planes']
nc = np.array(PL['cliff']['normal']); nt = np.array(PL['shelf']['normal'])
def proj(P):
    d = P - E; z = d @ FW; return np.stack([640 + (d @ RT) / z * FPX, 360 - (d @ UP) / z * FPX], -1), z
fn = np.cross(TS[:, 1] - TS[:, 0], TS[:, 2] - TS[:, 0]); fn /= np.linalg.norm(fn, axis=1)[:, None]
off = lambda n, k: (TS.mean(1) @ n) - PL[k]['offset']
lab = np.zeros(len(TS), np.int8)
lab[CUT & (np.abs(fn @ nc) > 0.995) & (np.abs(off(nc, 'cliff')) < 0.5)] = 1
lab[CUT & (np.abs(fn @ nt) > 0.995)] = 2
lab[CUT & (np.abs(fn @ nc) > 0.995) & (np.abs(off(nc, 'upperRiser')) < 0.5)] = 3
H, Wd = Y1 - Y0, X1 - X0; ZB = np.full((H, Wd), np.inf); LB = np.full((H, Wd), -1, np.int8)
for i, T in enumerate(TS):
    q, z = proj(T)
    if (z <= 0).any(): continue
    xs = np.arange(max(X0, int(np.floor(q[:, 0].min()))), min(X1, int(np.ceil(q[:, 0].max())) + 1)); ys = np.arange(max(Y0, int(np.floor(q[:, 1].min()))), min(Y1, int(np.ceil(q[:, 1].max())) + 1))
    if not len(xs) or not len(ys): continue
    gx, gy = np.meshgrid(xs + 0.5, ys + 0.5); a, b, c = q; den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
    if abs(den) < 1e-12: continue
    w0 = ((b[1] - c[1]) * (gx - c[0]) + (c[0] - b[0]) * (gy - c[1])) / den; w1 = ((c[1] - a[1]) * (gx - c[0]) + (a[0] - c[0]) * (gy - c[1])) / den; w2 = 1 - w0 - w1
    ins = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
    if not ins.any(): continue
    zz = 1 / (w0 / z[0] + w1 / z[1] + w2 / z[2]); yy, xx = (gy - 0.5 - Y0).astype(int), (gx - 0.5 - X0).astype(int)
    m = ins & (zz < ZB[yy, xx]); ZB[yy[m], xx[m]] = zz[m]; LB[yy[m], xx[m]] = lab[i]
# occlusion: pixel where survey hit another object nearer than our surface (DEP is along-ray, ZB along forward: convert)
gx, gy = np.meshgrid(np.arange(X0, X1) + 0.5, np.arange(Y0, Y1) + 0.5); cosr = 1 / np.sqrt(1 + ((gx - 640) / FPX) ** 2 + ((gy - 360) / FPX) ** 2)
other = (NAME != 'C00') & (NAME != '') & (DEP * cosr < ZB); LB[other] = -2
names = {1: 'cliff', 2: 'shelf', 3: 'upperRiser', 0: 'untouched'}
cnt = {names[k]: int((LB == k).sum()) for k in names}
# per-column projected cliff height (visible px) and shelf height
cols = {}
for k in (1, 2, 3):
    per = (LB == k).sum(0); per = per[per > 0]; cols[names[k]] = {'columns': int(len(per)), 'minPx': int(per.min()) if len(per) else 0, 'medianPx': float(np.median(per)) if len(per) else 0, 'maxPx': int(per.max()) if len(per) else 0}
lum = lambda im: (np.asarray(Image.open(im).convert('RGB'), float) @ [0.2126, 0.7152, 0.0722])[Y0:Y1, X0:X1]
Lb = lum(os.path.join(RD, 'c00_approach-far_before_720.png')); La = lum(os.path.join(RD, 'c00_approach-far_after_720.png'))
lumA = {names[k]: round(float(La[LB == k].mean()), 1) if (LB == k).any() else None for k in names}; lumB = {names[k]: round(float(Lb[LB == k].mean()), 1) if (LB == k).any() else None for k in names}
dif = np.abs(La - Lb); changed = int((dif > 8).sum())
# step contrast across each cliff/shelf boundary pixel pair (vertical neighbours)
st = []
for y in range(H - 1):
    for x in range(Wd):
        if {int(LB[y, x]), int(LB[y + 1, x])} in ({1, 2}, {2, 3}): st.append(abs(La[y, x] - La[y + 1, x]))
# thinnest projection: column of the cliff with fewest pixels, report its x and the actual 3D cliff height there
res = {'pixels': cnt, 'columns': cols, 'meanLumAfter': lumA, 'meanLumBeforeSamePixels': lumB, 'pixelsChangedOver8': changed,
       'creaseStepContrast': {'pairs': len(st), 'median': round(float(np.median(st)), 1) if st else None, 'p90': round(float(np.percentile(st, 90)), 1) if st else None},
       'shelfOffsetM': R['shelfOffsetM'], 'maxPushM': R['maxPushM']}
c1 = (LB == 1).sum(0); xs = np.where(c1 > 0)[0]
if len(xs):
    xi = xs[np.argmin(c1[xs])]; res['thinnestCliffColumn'] = {'x': int(xi + X0), 'px': int(c1[xi])}
np.savez_compressed(os.path.join(os.path.dirname(OUTJ), 'labels.npz'), LB=LB, ZB=ZB, box=np.array([X0, Y0, X1, Y1]))
json.dump(res, open(OUTJ, 'w'), indent=1); print(json.dumps(res))
