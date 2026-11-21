# grey look-dev (single grey, star lambert + ambient, no shadows) of a rock at the three review cameras and two turnaround views; side by side with
# the same render of the 721 base. Usage: python r7_grey.py <before tris npz> <after tris npz> <out prefix>
import os, sys
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import r1_cams as R
S = R.scene(); names = list(S); KR = names.index('foundation574/rock00'); SD = np.array([0.925, -0.163, 0.342]); SD /= np.linalg.norm(SD)
def lookat(eye, tgt):
    f = np.array(tgt, float) - eye; f /= np.linalg.norm(f); u0 = np.array([0, 0, 1.0]); rt = np.cross(u0, f); rt /= np.linalg.norm(rt); u = np.cross(f, rt); return dict(eye=np.array(eye, float), basis=np.array([f, rt, u]), fov=52.0)
C = R.cameras(); C['top-oblique'] = lookat([300, -1100, 900], [0, 0, 0]); C['under'] = lookat([150, 900, -1100], [0, 0, 0])
def render(cam, T):
    S2 = dict(S); S2['foundation574/rock00'] = T; depth, oid, tri = R.raster(cam, [S2[k] for k in names]); img = np.full((720, 1280, 3), 12, np.uint8)
    for k in np.unique(oid[oid >= 0]):
        m = oid == k; TT = S2[names[k]][tri[m]]; n = np.cross(TT[:, 1] - TT[:, 0], TT[:, 2] - TT[:, 0]); n /= np.linalg.norm(n, axis=1)[:, None]
        n *= np.sign(((cam['eye'] - TT.mean(1)) * n).sum(1))[:, None]; l = 0.22 + 0.78 * np.maximum(0, n @ SD) * 0.7 + 0.3 * np.maximum(0, n @ np.array([0, 0, 1.0])) * 0.4
        base = np.array([190, 190, 186]) if k == KR else np.array([200, 160, 90]); img[m] = (np.clip(l, 0, 1.2)[:, None] * base).clip(0, 255).astype(np.uint8)
    return img
A = np.load(sys.argv[1])['T']; Bt = np.load(sys.argv[2])['T']
for nm, cam in C.items():
    a = render(cam, A); b = render(cam, Bt); o = np.full((720, 1280 * 2 + 8, 3), 0, np.uint8); o[:, :1280] = a; o[:, 1288:] = b
    Image.fromarray(o).resize((1284, 360)).save(sys.argv[3] + '_%s.png' % nm)
print('ok')
