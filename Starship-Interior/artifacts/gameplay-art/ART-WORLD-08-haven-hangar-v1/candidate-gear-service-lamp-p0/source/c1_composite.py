# MAIN690 ratio composite (Claude): after = real x render_after / render_before per pixel and channel (linear) inside the rendered window
# (700..880 x 430..610); everything else is the real frame. Usage: python c1_composite.py <trial dir> <real png> <out dir>
import sys, os, json
import numpy as np
from PIL import Image
TR, REAL, OUT = sys.argv[1:4]; os.makedirs(OUT, exist_ok=True); X0, Y0, X1, Y1 = 700, 430, 880, 610
lin = lambda c: np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4); srgb = lambda l: np.where(l <= 0.0031308, l * 12.92, 1.055 * np.power(np.clip(l, 0, None), 1 / 2.4) - 0.055)
rb = np.load(os.path.join(TR, 'r_before.npy')); ra = np.load(os.path.join(TR, 'r_after.npy')); R = lin(np.asarray(Image.open(REAL).convert('RGB'), float) / 255)
win = (slice(Y0, Y1), slice(X0, X1)); rat = np.ones_like(rb); rat[win] = np.clip((ra[win] + 1e-4) / (rb[win] + 1e-4), 0.03, 6.0)
A = R.copy(); A[win] = np.clip(R[win] * rat[win], 0, 1); a8 = np.round(srgb(A) * 255).astype(np.uint8); b8 = np.round(srgb(R) * 255).astype(np.uint8)
Image.fromarray(b8).save(os.path.join(OUT, 'gear-stock_before_720.png')); Image.fromarray(a8).save(os.path.join(OUT, 'gear-stock_after_720.png'))
RM = np.load(os.path.join(TR, 'rolemap.npy')); L = lambda im: im.astype(float) @ [0.2126, 0.7152, 0.0722]; La, Lb = L(a8)[win], L(b8)[win]
res = {r: {'px': int((RM == r).sum()), 'lumAfter': round(float(La[RM == r].mean()), 1)} for r in np.unique(RM) if r}
res['floorAround'] = round(float(Lb[(RM == '') & (np.arange(Y1 - Y0)[:, None] > 80)].mean()), 1); res['changedOver15'] = int((np.abs(La - Lb) > 15).sum())
json.dump(res, open(os.path.join(OUT, 'composite.json'), 'w'), indent=1); print(json.dumps(res))
box = (740, 440, 840, 590); w, h = box[2] - box[0], box[3] - box[1]; Z = 4; sh = Image.new('RGB', (2 * (w * Z + w + 30), h * Z), (90, 90, 90))
for j, im in enumerate((Image.fromarray(b8), Image.fromarray(a8))): c = im.crop(box); x = j * (w * Z + w + 30); sh.paste(c, (x, 0)); sh.paste(c.resize((w * Z, h * Z), Image.NEAREST), (x + w + 10, 0))
sh.save(os.path.join(OUT, 'chk.png'))
