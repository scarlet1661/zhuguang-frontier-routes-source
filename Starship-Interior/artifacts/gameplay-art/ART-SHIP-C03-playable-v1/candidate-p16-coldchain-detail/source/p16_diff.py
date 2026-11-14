# ART-SHIP-C03 candidate-p16-coldchain-detail (Claude, MAIN509): step 5 - what changed in the two 720p pairs, measured, not judged by eye only.
# Per view: pixels that changed (> 6 / 255 on any channel) and structure edges (Sobel on luminance > 0.08), whole frame and inside the pixels the ray
# mask gives to the cabinets / to SM_C03_Interior (the Interior mask also holds the unchanged liner, so its share is a lower bound for the bays).
# Same exposure, same lights; no grime or brightening was added (materials are the P8 set). Usage: python p16_diff.py <work dir>
import sys, os, json
import numpy as np
from PIL import Image
W = sys.argv[1]; V = json.load(open(os.path.join(W, 'views.json'), encoding='utf-8')); rep = {}
def lum(a): return (0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]) / 255.0
def edges(L):
    gx = np.zeros_like(L); gy = np.zeros_like(L); gx[1:-1, 1:-1] = (L[:-2, 2:] + 2 * L[1:-1, 2:] + L[2:, 2:]) - (L[:-2, :-2] + 2 * L[1:-1, :-2] + L[2:, :-2]); gy[1:-1, 1:-1] = (L[2:, :-2] + 2 * L[2:, 1:-1] + L[2:, 2:]) - (L[:-2, :-2] + 2 * L[:-2, 1:-1] + L[:-2, 2:])
    return np.hypot(gx, gy) > 0.08
for vn in V:
    b = np.asarray(Image.open(os.path.join(W, 'views', 'C03P16_%s_before.png' % vn)).convert('RGB')).astype(int); a = np.asarray(Image.open(os.path.join(W, 'views', 'C03P16_%s_after.png' % vn)).convert('RGB')).astype(int)
    assert a.shape == b.shape == (720, 1280, 3)
    m = np.load(os.path.join(W, 'mask-%s.npy' % vn)).repeat(4, 0).repeat(4, 1); ch = np.abs(a - b).max(-1) > 6; eb, ea = edges(lum(b)), edges(lum(a)); r = {}
    for name, sel in (('frame', np.ones_like(ch)), ('cabinets', (m == 1) | (m == 2)), ('interiorIncludingLiner', m == 3)):
        n = int(sel.sum()); r[name] = {'pixels': n, 'changedShare': round(float(ch[sel].mean()), 4) if n else None, 'edgePixelsBefore': int(eb[sel].sum()), 'edgePixelsAfter': int(ea[sel].sum()),
                                        'meanLuminanceBefore': round(float(lum(b)[sel].mean()), 4) if n else None, 'meanLuminanceAfter': round(float(lum(a)[sel].mean()), 4) if n else None}
    rep[vn] = r
json.dump(rep, open(os.path.join(W, 'visual-diff.json'), 'w', encoding='utf-8', newline='\n'), indent=1)
print('P16_DIFF', json.dumps(rep))
