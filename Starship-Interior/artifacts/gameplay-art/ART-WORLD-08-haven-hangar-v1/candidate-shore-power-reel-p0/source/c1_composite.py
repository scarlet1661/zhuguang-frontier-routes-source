# MAIN685 ratio composite (Claude): after = real x render_after / render_before per pixel and channel (linear) inside the rendered window
# (1040..1210 x 300..400); everything else is the real frame. Usage: python c1_composite.py <trial dir> <real png> <out dir> <box x0,y0,x1,y1>
import sys, os, json
import numpy as np
from PIL import Image
TR, REAL, OUT, BX = sys.argv[1:5]; os.makedirs(OUT, exist_ok=True); X0, Y0, X1, Y1 = map(int, BX.split(','))
lin = lambda c: np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4); srgb = lambda l: np.where(l <= 0.0031308, l * 12.92, 1.055 * np.power(np.clip(l, 0, None), 1 / 2.4) - 0.055)
rb = np.load(os.path.join(TR, 'r_before.npy')); ra = np.load(os.path.join(TR, 'r_after.npy')); R = lin(np.asarray(Image.open(REAL).convert('RGB'), float) / 255)
win = (slice(Y0, Y1), slice(X0, X1)); rat = np.ones_like(rb); rat[win] = np.clip((ra[win] + 1e-4) / (rb[win] + 1e-4), 0.03, 6.0)
A = R.copy(); A[win] = np.clip(R[win] * rat[win], 0, 1); a8 = np.round(srgb(A) * 255).astype(np.uint8); b8 = np.round(srgb(R) * 255).astype(np.uint8)
Image.fromarray(b8).save(os.path.join(OUT, 'haven-glass_before_720.png')); Image.fromarray(a8).save(os.path.join(OUT, 'haven-glass_after_720.png'))
RM = np.load(os.path.join(TR, 'rolemap.npy')); L = lambda im: im.astype(float) @ [0.2126, 0.7152, 0.0722]; La, Lb = L(a8)[win], L(b8)[win]
res = {r: {'px': int((RM == r).sum()), 'lumAfter': round(float(La[RM == r].mean()), 1)} for r in np.unique(RM) if r}
res['wallAround'] = round(float(Lb[RM == ''].mean()), 1); res['changedOver15'] = int((np.abs(La - Lb) > 15).sum())
json.dump(res, open(os.path.join(OUT, 'composite.json'), 'w'), indent=1); print(json.dumps(res))
box = (1060, 315, 1180, 385); w, h = box[2] - box[0], box[3] - box[1]; Z = 6; sh = Image.new('RGB', (2 * w * Z + 20, h * Z + h + 20), (90, 90, 90))
for j, im in enumerate((Image.fromarray(b8), Image.fromarray(a8))): c = im.crop(box); sh.paste(c.resize((w * Z, h * Z), Image.NEAREST), (j * (w * Z + 20), 0)); sh.paste(c, (j * (w * Z + 20), h * Z + 10))
sh.save(os.path.join(OUT, 'chk.png'))
