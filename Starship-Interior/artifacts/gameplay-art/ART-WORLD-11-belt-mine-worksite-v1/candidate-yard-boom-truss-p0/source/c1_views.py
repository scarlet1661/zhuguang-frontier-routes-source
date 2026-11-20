# MAIN701 (Claude): composite the truss onto the real mouth 720p frame with the boom's own colour at the same position along the boom
# (35th-percentile luma of the boom pixels in each 2 % bin), and contrast stats. Usage: python c1_views.py <cover.npz> <photo.png> <out dir>
import sys, os, json
import numpy as np
from PIL import Image
CV, PH, OUT = sys.argv[1:4]; M = np.load(CV); COV, SPAR, BM, BS = M['COV'], M['SPAR'], M['BOOMM'], M['BOOMS']; x0, y0, x1, y1 = M['win']
ph = np.asarray(Image.open(PH).convert('RGB')).astype(np.float64); lum = ph @ [0.2126, 0.7152, 0.0722]
bins = np.linspace(0, 1, 51); m = BM > 0.75; col = np.zeros((50, 3)); has = np.zeros(50, bool)
for k in range(50):
    sel = m & (BS >= bins[k]) & (BS < bins[k + 1])
    if sel.sum() >= 3:
        L = lum[sel]; t = np.percentile(L, 35); j = np.argmin(np.abs(L - t)); col[k] = ph[sel][j]; has[k] = True
idx = np.arange(50); col = np.stack([np.interp(idx, idx[has], col[has, c]) for c in range(3)], -1)
out = ph.copy(); t = (COV > 0)
kk = np.clip((np.nan_to_num(SPAR) * 50).astype(int), 0, 49)
a = COV[..., None]; out[t] = ph[t] * (1 - a[t]) + col[kk[t]] * a[t]
Image.fromarray(np.clip(out + 0.5, 0, 255).astype(np.uint8)).save(os.path.join(OUT, 'mouth_after_720.png'))
# contrast: truss pixels (cov > 0.5) vs the photo pixels they replace
sel = COV > 0.5; Lo = lum[sel]; La = (out @ [0.2126, 0.7152, 0.0722])[sel]
bg = (~(BM > 0)) & (COV == 0); bg[:y0] = False; bg[y1:] = False; bg[:, :x0] = False; bg[:, x1:] = False
rep = {'trussPxCov50': int(sel.sum()), 'replacedLumMedian': round(float(np.median(Lo)), 1), 'trussLumMedian': round(float(np.median(La)), 1), 'boomLumMedian': round(float(np.median(lum[m])), 1),
       'backgroundLumMedianInWindow': round(float(np.median(lum[bg])), 1), 'colourBins': int(has.sum())}
json.dump(rep, open(os.path.join(OUT, 'views.json'), 'w'), indent=1); print('VIEWS_OK', rep)
