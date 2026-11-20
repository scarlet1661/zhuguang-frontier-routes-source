# ART-WORLD-13 greybox-c00-cluster-p0 (Claude): CPU single-grey views at the MAIN713 approach-far camera, 1280 x 720, 2x2 supersampled.
# All 61 placed rocks are drawn with their installed display meshes (raw FBX of candidate-rocks-p0 = Finish568, C00 = published notch display)
# and authored corner normals; the involved instances can be replaced by the cut meshes of k8_cut_bl.py (kept faces: normals / UVs interpolated
# in their parent source triangle; cut faces: flat). One grey under the key light fitted on the real frame (L = a + b max(0, n.s)); no added
# light, outline or colour. Non-rock pixels (ship, station, HUD, stars, sky) come from the real frame, so before and after differ only where
# rock geometry differs.
# Usage: python k8_view.py <survey.json> <cut dir | -> <out dir> <tag>
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image
from pathlib import Path
SVJ, CUT, OUT, TAG = sys.argv[1:5]; os.makedirs(OUT, exist_ok=True)
LAB = Path(r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab'); GA = LAB.parent / 'Starship-Interior/artifacts/gameplay-art/ART-WORLD-13-belt-mine-rocks-v1'
sys.path.insert(0, str(LAB / 'Tools/Outer561')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import k8_attr as KA
unpack = KA.unpack
S = json.load(open(SVJ, encoding='utf-8')); cam = S['camera']; E = np.array(cam['eyeCm']) / 100.0; BAS = np.array(cam['basis']); LT = S['light']
SD = np.array(LT['towardsLightUe']); SD /= np.linalg.norm(SD)
layout = json.load(open(LAB / 'Content/World428/Data/environment571.json', encoding='utf-8-sig'))['instances']
SRC = {k: GA / ('candidate-rocks-p0/fbx/SM_W04_Mine_%s.fbx' % k) for k in ('RockMain', 'RockB', 'RockC', 'Boulder')}
NOTCH = GA / 'candidate-c00-rim-notch-p0/fbx/SM_W04_Mine_RockMain_C00Notch.fbx'
cache = {}
def raw(path):
    if path not in cache: cache[path] = unpack(path)
    return cache[path]
def site_mesh(row, path):
    m = raw(path); AX = np.array([row[k + 'AxisUe'] for k in 'xyz'])
    V = (np.array(row['locationUeCm']) + m['vertices'][:, [1, 0, 2]] * row['scale'] @ AX) / 100.0
    N = m['normals'][..., [1, 0, 2]] @ AX; N /= np.linalg.norm(N, axis=-1)[..., None]
    return V[m['indices']], N
SS = 2; Wd, Ht = 1280 * SS, 720 * SS; FOC = Wd / 2 / np.tan(np.radians(cam['fov'] / 2))
depth = np.full((Ht, Wd), np.inf); nrm = np.zeros((Ht, Wd, 3)); oid = np.full((Ht, Wd), -1, np.int16); lab = np.full((Ht, Wd), -1, np.int16)
names = []
def draw(tris, cn, k, labs):
    """tris (T,3,3) site m, cn (T,3,3) corner normals; z-buffer with perspective-correct normal interpolation"""
    cs = (tris - E) @ BAS.T; z = cs[..., 0]; ok = (z > 1).all(1)
    cs, cn, labs = cs[ok], cn[ok], labs[ok]; z = cs[..., 0]
    xy = np.stack([Wd / 2 + FOC * cs[..., 1] / z, Ht / 2 - FOC * cs[..., 2] / z], -1)
    lo = np.maximum(0, np.ceil(xy.min(1) - .5).astype(int)); hi = np.minimum([Wd - 1, Ht - 1], np.floor(xy.max(1) - .5).astype(int))
    for i in np.flatnonzero((hi >= lo).all(1)):
        x0, y0 = lo[i]; x1, y1 = hi[i] + 1; a, b, c = xy[i]; u, v = b - a, c - a; det = u[0] * v[1] - u[1] * v[0]
        if abs(det) < 1e-12: continue
        yy, xx = np.mgrid[y0:y1, x0:x1]; px, py = xx + .5 - a[0], yy + .5 - a[1]
        s = (px * v[1] - py * v[0]) / det; t = (u[0] * py - u[1] * px) / det; ins = (s >= 0) & (t >= 0) & (s + t <= 1)
        if not ins.any(): continue
        w0, w1, w2 = (1 - s - t) / z[i, 0], s / z[i, 1], t / z[i, 2]; inv = w0 + w1 + w2; d = np.where(ins, 1 / inv, np.inf)
        cur = depth[y0:y1, x0:x1]; win = d < cur
        if not win.any(): continue
        n = (w0[..., None] * cn[i, 0] + w1[..., None] * cn[i, 1] + w2[..., None] * cn[i, 2]) / inv[..., None]
        cur[win] = d[win]; nrm[y0:y1, x0:x1][win] = n[win]; oid[y0:y1, x0:x1][win] = k; lab[y0:y1, x0:x1][win] = labs[i]
cutdir = None if CUT == '-' else Path(CUT)
for k, row in enumerate(layout):
    names.append(row['id']); path = NOTCH if row.get('visualAsset', '').endswith('C00Notch') else SRC[row['asset'].split('_')[-1]]
    if cutdir is not None and (cutdir / (row['id'] + '.npz')).exists():
        V, F, NC, _, L = KA.after_attrs(cutdir / (row['id'] + '.npz'), row, path); draw(V[F], NC, k, L)
    else:
        T, N = site_mesh(row, path); draw(T, N, k, np.zeros(len(T), np.int16))
# shade: one grey; normals facing away from the eye are flipped (closed meshes: only at silhouettes)
n = nrm / np.maximum(np.linalg.norm(nrm, axis=-1), 1e-9)[..., None]
grey = np.clip(LT['a'] + LT['b'] * np.maximum(0, n @ SD), 0, 255); hit = np.isfinite(depth)
real = np.asarray(Image.open(cam['image']).convert('RGB'), float)
# 2x2 -> 1x
def down(a): return a.reshape(720, SS, 1280, SS, *a.shape[2:]).mean((1, 3))
cov = down(hit.astype(float)); g = down(np.where(hit, grey, 0.0)) / np.maximum(cov, 1e-9)
np.savez_compressed(os.path.join(OUT, TAG + '_buf.npz'), depth=np.where(hit, depth, -1).astype(np.float32), oid=oid, lab=lab, grey=grey.astype(np.float32), names=np.array(json.dumps(names)))
Image.fromarray(np.clip(down(np.where(hit, grey, 0.0)), 0, 255).astype(np.uint8)).save(os.path.join(OUT, TAG + '_grey_rocks_only.png'))
print('rendered', TAG, int(hit.sum()))
