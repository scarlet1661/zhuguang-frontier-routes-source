# full-resolution grey (star lambert + ambient) crop of two rocks at one review camera, stacked side by side for a close look.
# Usage: python r29_greycrop.py <before tris> <after tris> <cam> x0 y0 x1 y1 <out png>
import os, sys
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import r1_cams as R
S = R.scene(); names = list(S); KR = names.index('foundation574/rock00'); SD = np.array([0.925, -0.163, 0.342]); SD /= np.linalg.norm(SD)
cam = R.cameras()[sys.argv[3]]; x0, y0, x1, y1 = map(int, sys.argv[4:8])
def render(T):
    S2 = dict(S); S2['foundation574/rock00'] = T; d, o, t = R.raster(cam, [S2[k] for k in names]); img = np.full((720, 1280, 3), 12, np.uint8)
    for k in np.unique(o[o >= 0]):
        m = o == k; TT = S2[names[k]][t[m]]; n = np.cross(TT[:, 1] - TT[:, 0], TT[:, 2] - TT[:, 0]); n /= np.linalg.norm(n, axis=1)[:, None]
        n *= np.sign(((cam['eye'] - TT.mean(1)) * n).sum(1))[:, None]; l = 0.22 + 0.55 * np.maximum(0, n @ SD) + 0.12 * np.maximum(0, n[:, 2])
        img[m] = (np.clip(l, 0, 1.2)[:, None] * (np.array([190, 190, 186]) if k == KR else np.array([200, 160, 90]))).clip(0, 255).astype(np.uint8)
    return img[y0:y1, x0:x1]
a = render(np.load(sys.argv[1])['T']); b = render(np.load(sys.argv[2])['T']); o = np.full((y1 - y0, 2 * (x1 - x0) + 8, 3), 0, np.uint8); o[:, :x1 - x0] = a; o[:, x1 - x0 + 8:] = b
Image.fromarray(o).save(sys.argv[8]); print('ok')
