# ART-SHIP-C03 candidate-p18-hull-nozzles-r1 (Claude, user directive after MAIN511): what changed in the two 720p pairs - changed pixels (> 6 / 255) and structure edges
# (Sobel on luminance > 0.08), whole frame and inside the pixels the after-state ray mask gives to the rebuilt pieces. Usage: python r1_diff.py <work>
import sys, os, json
import numpy as np
from PIL import Image
W = sys.argv[1]; V = json.load(open(os.path.join(W, 'views.json'), encoding='utf-8')); rep = {}
lum = lambda a: (0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]) / 255.0
def edges(L):
    gx = np.zeros_like(L); gy = np.zeros_like(L); gx[1:-1, 1:-1] = (L[:-2, 2:] + 2 * L[1:-1, 2:] + L[2:, 2:]) - (L[:-2, :-2] + 2 * L[1:-1, :-2] + L[2:, :-2]); gy[1:-1, 1:-1] = (L[2:, :-2] + 2 * L[2:, 1:-1] + L[2:, 2:]) - (L[:-2, :-2] + 2 * L[:-2, 1:-1] + L[:-2, 2:])
    return np.hypot(gx, gy) > 0.08
for vn in V:
    b = np.asarray(Image.open(os.path.join(W, 'views', 'C03P18r1_%s_before.png' % vn)).convert('RGB')).astype(int); a = np.asarray(Image.open(os.path.join(W, 'views', 'C03P18r1_%s_after.png' % vn)).convert('RGB')).astype(int)
    assert a.shape == b.shape == (720, 1280, 3)
    m = np.load(os.path.join(W, 'mask-%s.npy' % vn)).repeat(4, 0).repeat(4, 1); ch = np.abs(a - b).max(-1) > 6; eb, ea = edges(lum(b)), edges(lum(a)); r = {}
    for name, sel in (('frame', np.ones_like(ch)), ('rebuiltPieces', m == 1)):
        n = int(sel.sum()); r[name] = {'pixels': n, 'changedShare': round(float(ch[sel].mean()), 4) if n else 0.0, 'edgePixelsBefore': int(eb[sel].sum()), 'edgePixelsAfter': int(ea[sel].sum()),
                                        'meanLuminanceBefore': round(float(lum(b)[sel].mean()), 4) if n else None, 'meanLuminanceAfter': round(float(lum(a)[sel].mean()), 4) if n else None}
    r['frame']['maxChannelDifference'] = int(np.abs(a - b).max()); rep[vn] = r
json.dump(rep, open(os.path.join(W, 'visual-diff.json'), 'w', encoding='utf-8', newline='\n'), indent=1)
print('R1_DIFF', json.dumps(rep))
