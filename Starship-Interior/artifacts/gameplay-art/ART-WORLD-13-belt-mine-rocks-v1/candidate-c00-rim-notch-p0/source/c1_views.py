# MAIN669 views (Claude) from the full-frame ray casts (b1_notch_bl.py final): before / after at the real approach-far camera, 1280 x 720.
#  silhouette: any hit black, sky white.  grey: single grey albedo under the key light fitted on the real frame (L = a + b*max(0, n.s)), sky black.
#  lit: the real frame; every C00 pixel re-shaded by shade(n_after) / shade(n_before) (albedo kept from the real pixel); new sky = median real sky.
# C00 normals: per-corner normals interpolated at the hit point (before: RockMain FBX; after: after_mesh.npz). Other objects: ray-cast face normal.
# Also measures the notch in the image (sky width / depth along the rim) and writes notch-metrics.json.
# Usage: python c1_views.py <survey dir> <final dir> <rock fbx> <real png> <out dir>
import sys, os, json, math
import numpy as np
from PIL import Image
SV, FD, FBX, REAL, OUT = sys.argv[1:6]; os.makedirs(OUT, exist_ok=True)
sys.dont_write_bytecode = True; sys.path.insert(0, r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-WORLD-14-belt-environment-v1\source-material-rebuild-p0'); import k6_fbxio as K
S = json.load(open(os.path.join(SV, 'survey.json'))); row = S['row']; AX = np.stack([row['xAxisUe'], row['yAxisUe'], row['zAxisUe']], 0); cam = S['camera']; E = np.array(cam['eye'])
FW, RT, UP = [np.array(x, float) for x in cam['basis']]; FPX = 640 / math.tan(math.radians(cam['fov'] / 2))
d = K.read(FBX); g = [n for n in [n for n in d['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]; av = lambda n: K.value(n.props[0]); ln = g.one('LayerElementNormal')
NC0 = av(ln.one('Normals')).reshape(-1, 3)[av(ln.one('NormalsIndex'))][:, [1, 0, 2]] @ AX; NC0 = (NC0 / np.linalg.norm(NC0, axis=1)[:, None]).reshape(-1, 3, 3)
M = np.load(os.path.join(FD, 'after_mesh.npz')); W0, T0, V1, F1, NC1, LAB = M['W0'], M['T0'], M['V'], M['F'], M['NC'], M['LAB']
R = np.load(os.path.join(FD, 'frames.npz'), allow_pickle=True)
def smooth(NM, FI, PT, NN, nameC, Vx, Fx, NCx):
    N = NN.copy(); m = (NM == nameC) & (FI >= 0); f = FI[m]; tri = Vx[Fx[f]]; p = PT[m]
    v0, v1, v2 = tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0], p - tri[:, 0]; d00, d01, d11 = (v0 * v0).sum(1), (v0 * v1).sum(1), (v1 * v1).sum(1); d20, d21 = (v2 * v0).sum(1), (v2 * v1).sum(1); dn = d00 * d11 - d01 * d01
    b = (d11 * d20 - d01 * d21) / dn; c = (d00 * d21 - d01 * d20) / dn; w = np.clip(np.stack([1 - b - c, b, c], 1), 0, 1); n = (NCx[f] * w[..., None]).sum(1); N[m] = n / np.linalg.norm(n, axis=1)[:, None]; return N, m
Nb, Cb = smooth(R['NMb'], R['FIb'], R['PTb'], R['NNb'], 'C00_before', W0, T0, NC0)
Na, Ca = smooth(R['NMa'], R['FIa'], R['PTa'], R['NNa'], 'C00_after', V1, F1, NC1)
IMG = np.asarray(Image.open(REAL).convert('RGB'), float); L = IMG @ [0.2126, 0.7152, 0.0722]
# key light fitted on the real frame's C00 pixels
y = L[Cb]; Nn = Nb[Cb]; best = None
for th in np.radians(np.arange(0, 181, 2)):
    for ph in np.radians(np.arange(0, 360, 2)):
        sd = np.array([np.sin(th) * np.cos(ph), np.sin(th) * np.sin(ph), np.cos(th)]); A_ = np.c_[np.ones(len(Nn)), np.maximum(0, Nn @ sd)]; co = np.linalg.lstsq(A_, y, rcond=None)[0]; r = ((A_ @ co - y) ** 2).mean()
        if best is None or r < best[0]: best = (r, sd, co)
r, SD, CO = best; shade = lambda n: CO[0] + CO[1] * np.maximum(0, n @ SD)
hitb = R['NMb'] != ''; hita = R['NMa'] != ''
sil = lambda h: np.where(h, 0, 255).astype(np.uint8)
Image.fromarray(sil(hitb)).convert('RGB').save(os.path.join(OUT, 'c00_silhouette_before_720.png')); Image.fromarray(sil(hita)).convert('RGB').save(os.path.join(OUT, 'c00_silhouette_after_720.png'))
grey = lambda N, h: np.where(h, np.clip(shade(N), 0, 255), 0).astype(np.uint8)
Image.fromarray(grey(Nb, hitb)).convert('RGB').save(os.path.join(OUT, 'c00_grey_before_720.png')); Image.fromarray(grey(Na, hita)).convert('RGB').save(os.path.join(OUT, 'c00_grey_after_720.png'))
AFT = IMG.copy(); both = Cb & Ca; AFT[both] = np.clip(IMG[both] * (shade(Na[both]) / shade(Nb[both]))[:, None], 0, 255)
skyN = Cb & ~hita; skyref = np.median(IMG[(~hitb) & (np.abs(np.arange(720)[:, None] - 50) < 25) & (np.abs(np.arange(1280)[None, :] - 420) < 40)], 0); AFT[skyN] = skyref
# anti-aliased fringe of the removed rim in the real frame (pixel centre missed before and after): becomes sky when its 3x3 neighbourhood touches the
# new sky and no remaining C00 pixel
pad = lambda m: np.pad(m, 1); nb = lambda m: sum(pad(m)[1 + dy:721 + dy, 1 + dx:1281 + dx] for dy in (-1, 0, 1) for dx in (-1, 0, 1)) > 0
fringe = (~hitb) & (~hita) & nb(skyN) & ~nb(Ca); AFT[fringe] = skyref
other = Cb & hita & ~Ca
Image.fromarray(IMG.astype(np.uint8)).save(os.path.join(OUT, 'c00_approach-far_before_720.png')); Image.fromarray(np.round(AFT).astype(np.uint8)).save(os.path.join(OUT, 'c00_approach-far_after_720.png'))
# labels after: 0 rim/original, 1 A (front, short), 2 B (rear, long)
LBa = np.full(L.shape, -1, np.int8); LBa[Ca] = LAB[R['FIa'][Ca]]
ys, xs = np.where(skyN); ysB, xsB = np.where(LBa == 2)
# notch depth along the image outward direction (rim tangent ~ horizontal here): per column, original top edge vs new top edge
cols = range(int(xs.min()), int(xs.max()) + 1); dep = []
for x in cols:
    c0 = np.where(Cb[:, x])[0]; c1 = np.where(Ca[:, x])[0]; dep.append((x, int(c0.min()), int(c1.min()) if len(c1) else None))
dmax = max(b - a for x, a, b in dep if b is not None)
lumB = float(L[LBa == 2].mean()) if (LBa == 2).any() else None; Laft = np.asarray(Image.fromarray(np.round(AFT).astype(np.uint8)), float) @ [0.2126, 0.7152, 0.0722]
res = {'realFrame': REAL, 'fittedLight': {'towardsLightUe': [round(float(v), 3) for v in SD], 'a': round(float(CO[0]), 1), 'b': round(float(CO[1]), 1), 'r2': round(float(1 - r / y.var()), 3)},
       'skyNewPx': int(skyN.sum()), 'skyBox': [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())], 'notchWidthPx': int(xs.max() - xs.min() + 1), 'notchDepthPxMax': int(dmax),
       'perColumnTopEdge(x, before, after)': dep, 'rearFaceB_px': int((LBa == 2).sum()), 'frontFaceA_px': int((LBa == 1).sum()), 'otherObjectRevealedPx': int(other.sum()),
       'rearFaceBox': [int(xsB.min()), int(ysB.min()), int(xsB.max()), int(ysB.max())] if len(xsB) else None,
       'meanLumAfter': {'rearFaceB': round(float(Laft[LBa == 2].mean()), 1) if len(xsB) else None, 'rimOriginalNearNotch': round(float(Laft[(LBa == 0) & (np.abs(np.arange(720)[:, None] - 55) < 12) & (np.abs(np.arange(1280)[None, :] - 420) < 16)].mean()), 1), 'newSky': [round(float(v), 1) for v in skyref]},
       'changedPixels': int((np.abs(Laft - L) > 8).sum()), 'fringePixelsToSky': int(fringe.sum())}
np.savez_compressed(os.path.join(OUT, 'labels_after.npz'), LBa=LBa, skyN=skyN)
json.dump(res, open(os.path.join(OUT, 'notch-metrics.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False); print(json.dumps({k: v for k, v in res.items() if not k.startswith('perColumn')}, ensure_ascii=False))
# preview crops (work only): silhouette / grey / lit, 1x and 4x
box = (395, 28, 450, 70); tiles = []
for nm in ('silhouette', 'grey', 'approach-far'):
    for st in ('before', 'after'):
        im = Image.open(os.path.join(OUT, 'c00_%s_%s_720.png' % (nm, st))).convert('RGB').crop(box); tiles.append(im)
w_, h_ = box[2] - box[0], box[3] - box[1]; Z = 5; sheet = Image.new('RGB', (2 * (w_ * Z + w_ + 30), 3 * (h_ * Z + 10)), (128, 128, 128))
for i, im in enumerate(tiles):
    r_, c_ = divmod(i, 2); x0 = c_ * (w_ * Z + w_ + 30); y0 = r_ * (h_ * Z + 10); sheet.paste(im, (x0, y0)); sheet.paste(im.resize((w_ * Z, h_ * Z), Image.NEAREST), (x0 + w_ + 10, y0))
sheet.save(os.path.join(os.path.dirname(OUT), 'chk_views.png'))
