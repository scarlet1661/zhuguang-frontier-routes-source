# TL26 hung suit, cloth revision (Claude): quick numpy look at the form before any Blender render. Nearest surface per pixel at a camera, Lambert from the fitted helm light, no shadows.
# Usage: python s9_peek.py <pieces.npz> <inspection-plan.json> <out png> <x0,y0,x1,y1> <scale> [<eye x,y,z> <target x,y,z> <hfov>]
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import b2_kit as K
import w1_view as V
S = K.Pieces(sys.argv[1]); sh = {s['name']: s for s in json.load(open(sys.argv[2], encoding='utf-8'))['shots']}['r2-entry-locker']; crop = [int(v) for v in sys.argv[4].split(',')]; sc = float(sys.argv[5])
eye, tgt, hf = (sh['eye'], sh['target'], sh['hfov']) if len(sys.argv) < 9 else ([float(v) for v in sys.argv[6].split(',')], [float(v) for v in sys.argv[7].split(',')], float(sys.argv[8]))
xf = {p: np.vstack([np.array(m, float).reshape(3, 4), [0, 0, 0, 1]]) for p, m in sh['transforms'].items()}; near = (S.part == 'SM_TL26_Interior_Crew') & np.array([p.startswith(('suit_', 'bulkhead_duty', 'deck')) for p in S.piece])
T, O = S.tris(near, xf); cam = V.Cam(eye, tgt, hf, 1280, 720); ib, zb = V.raster(cam, T, O); assert ib.shape == (720, 1280), ib.shape; LIGHT = np.array([950.0, -270.0, 210.0])
ALB = {'probe': 0.85, 'liner': 0.7, 'liner_tech': 0.42, 'ring': 0.7, 'rail': 0.62, 'seat': 0.17, 'alloy': 0.6, 'console': 0.1, 'gasket': 0.05, 'bunk': 0.43, 'screen': 0.08, 'bulkhead': 0.53, 'deck': 0.21}
img = np.zeros((720, 1280), float); ys, xs = np.nonzero(ib >= 0); nrm = {}
for y, x in zip(ys, xs):
    i = int(ib[y, x])
    if i not in nrm:
        P = S.pts[S.off[i]:S.off[i + 1]]; n = np.cross(P[1] - P[0], P[2] - P[0]); n /= max(np.linalg.norm(n), 1e-9); c = P.mean(0); l = LIGHT - c; l /= np.linalg.norm(l); v = np.array(eye) - c
        if n @ v < 0: n = -n
        nrm[i] = ALB.get(str(S.zone[i]), 0.5) * (0.06 + max(0.0, float(n @ l)))
    img[y, x] = nrm[i]
print('covered px in crop', int((ib[crop[1]:crop[3], crop[0]:crop[2]] >= 0).sum()), 'mean', round(float(img[crop[1]:crop[3], crop[0]:crop[2]].mean()), 3))
a = np.clip(img[crop[1]:crop[3], crop[0]:crop[2]] ** 0.45 * 255 * 1.1, 0, 255).astype(np.uint8); im = Image.fromarray(a); im.resize((int(im.width * sc), int(im.height * sc)), Image.LANCZOS).save(sys.argv[3]); print('peek', sys.argv[3], im.size)
