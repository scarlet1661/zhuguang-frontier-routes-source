# MAIN700 (Claude): single-grey full frames before / after, same-exposure ratio composite on the real approach-near frame, diff stats.
# Usage: python c1_views.py <frames.npz> <photo.png> <out dir>
import sys, os, json
import numpy as np
from PIL import Image
FR, PH, OUT = sys.argv[1:4]; M = np.load(FR); GB, GA, HIT, RB, RA = M['GB'], M['GA'], M['HIT'], M['RB'], M['RA']; x0, y0, x1, y1 = M['win']
def grey(G):
    g = np.where(HIT, 30 + 200 * G, 8); return Image.fromarray(np.clip(g, 0, 255).astype(np.uint8)).convert('RGB')
grey(GB).save(os.path.join(OUT, 'approach-near_grey_before_720.png')); grey(GA).save(os.path.join(OUT, 'approach-near_grey_after_720.png'))
ph = np.asarray(Image.open(PH).convert('RGB')).astype(np.float64) / 255.0
lin = lambda c: np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4); srgb = lambda l: np.where(l <= 0.0031308, l * 12.92, 1.055 * np.clip(l, 0, None) ** (1 / 2.4) - 0.055)
ratio = np.where(RB > 1e-6, RA / np.maximum(RB, 1e-6), 1.0); L = lin(ph) * ratio[..., None]; out = np.clip(srgb(L), 0, 1)
Image.fromarray((out * 255 + 0.5).astype(np.uint8)).save(os.path.join(OUT, 'approach-near_real-ratio_after_720.png'))
g0 = 30 + 200 * GB; g1 = 30 + 200 * GA; dg = np.abs(g1 - g0); d8 = np.abs(np.round(out * 255) - np.round(ph * 255)).max(-1)
lum = lambda a: a @ [0.2126, 0.7152, 0.0722]
dl = lum(np.round(out * 255)) - lum(np.round(ph * 255))
rep = {'greyChangedPx>8': int((dg > 8).sum()), 'greyChangedPx>20': int((dg > 20).sum()), 'realChangedPx>8': int((d8 > 8).sum()), 'realChangedPx>20': int((d8 > 20).sum()),
       'realDarkerPx>20': int((dl < -20).sum()), 'realLighterPx>20': int((dl > 20).sum()), 'shadowPxInWindowAfter': int(((RA < 0.19) & (RB >= 0.19)).sum()),
       'window': [int(x0), int(y0), int(x1), int(y1)], 'photoLumWindowMedian': float(np.median(lum(np.round(ph[y0:y1, x0:x1] * 255))))}
json.dump(rep, open(os.path.join(OUT, 'views.json'), 'w'), indent=1); print('VIEWS_OK', rep)
