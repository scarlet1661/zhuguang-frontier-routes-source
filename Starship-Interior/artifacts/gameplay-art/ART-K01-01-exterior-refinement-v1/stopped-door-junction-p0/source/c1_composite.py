# MAIN680 ratio composite (Claude): after = real x render_after / render_before per pixel and channel (linear) inside the rendered door window
# (540..670 x 300..430); everything else is the real frame. Renders: b1_corbel_bl.py (neutral grey, four high-bay lights + dim world, Cycles CPU 96 spp).
# Usage: python c1_composite.py <trial dir> <real png> <out dir>
import sys, os, json
import numpy as np
from PIL import Image
TR, REAL, OUT = sys.argv[1:4]; os.makedirs(OUT, exist_ok=True)
lin = lambda c: np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4); srgb = lambda l: np.where(l <= 0.0031308, l * 12.92, 1.055 * np.power(np.clip(l, 0, None), 1 / 2.4) - 0.055)
rb = np.load(os.path.join(TR, 'r_before.npy')); ra = np.load(os.path.join(TR, 'r_after.npy')); R = lin(np.asarray(Image.open(REAL).convert('RGB'), float) / 255)
X0, Y0, X1, Y1 = 540, 300, 670, 430; eps = 1e-4
rat = np.ones_like(rb); win = (slice(Y0, Y1), slice(X0, X1)); rat[win] = (ra[win] + eps) / (rb[win] + eps)
rat = np.clip(rat, 0.05, 4.0); A = R.copy(); A[win] = np.clip(R[win] * rat[win], 0, 1)
a8 = np.round(srgb(A) * 255).astype(np.uint8); b8 = np.round(srgb(R) * 255).astype(np.uint8)
Image.fromarray(b8).save(os.path.join(OUT, 'haven-glass_before_720.png')); Image.fromarray(a8).save(os.path.join(OUT, 'haven-glass_after_720.png'))
cor = np.load(os.path.join(TR, 'corbel_px.npy')); L = lambda im: im.astype(float) @ [0.2126, 0.7152, 0.0722]
d = np.abs(L(a8) - L(b8)); m = np.zeros(d.shape, bool); m[win] = cor
res = {'changedOver6': int((d > 6).sum()), 'changedOver15': int((d > 15).sum()), 'corbelPx': int(cor.sum()), 'corbelMeanLumBefore': round(float(L(b8)[m].mean()), 1), 'corbelMeanLumAfter': round(float(L(a8)[m].mean()), 1),
       'corbelMedianAbsChange': round(float(np.median(d[m])), 1)}
json.dump(res, open(os.path.join(OUT, 'composite.json'), 'w'), indent=1); print(json.dumps(res))
box = (548, 308, 608, 368); w, h = box[2] - box[0], box[3] - box[1]; Z = 8; sh = Image.new('RGB', (2 * w * Z + 20 + 2 * w + 20, h * Z), (90, 90, 90))
for j, im in enumerate((Image.fromarray(b8), Image.fromarray(a8))): c = im.crop(box); sh.paste(c.resize((w * Z, h * Z), Image.NEAREST), (j * (w * Z + 20), 0)); sh.paste(c, (2 * (w * Z + 20) + j * (w + 10), 0))
sh.save(os.path.join(OUT, 'chk.png'))
