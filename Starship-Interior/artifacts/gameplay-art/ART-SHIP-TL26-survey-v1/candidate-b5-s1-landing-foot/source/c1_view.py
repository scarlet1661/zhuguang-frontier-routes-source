# ART-SHIP-TL26 TL26-BATCH-05 (Claude): which piece each pixel of an engineering camera shows (coverage raster, numpy; not a render).
# Usage: python c1_view.py <pieces.npz> <inspection-plan.json> <out dir> <tag> <shot,shot,...> [W H]
import sys, os, json, collections
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from b2_kit import Pieces
import w1_view as V
from PIL import Image
NPZ, PLAN, OUT, TAG, SHOTS = sys.argv[1:6]; W, H = (int(sys.argv[6]), int(sys.argv[7])) if len(sys.argv) > 7 else (1280, 720); os.makedirs(OUT, exist_ok=True)
S = Pieces(NPZ); plan = json.load(open(PLAN, encoding='utf-8')); shots = {s['name']: s for s in plan['shots']}
SW = {'enamel': (0.40, 0.45, 0.41), 'enamel_dark': (0.27, 0.31, 0.29), 'ceramic': (0.66, 0.64, 0.58), 'graphite': (0.13, 0.14, 0.15), 'alloy': (0.60, 0.61, 0.60), 'ring': (0.70, 0.70, 0.68), 'gasket': (0.05, 0.055, 0.06), 'engine': (0.23, 0.23, 0.24),
      'engine_dark': (0.04, 0.04, 0.045), 'liner': (0.70, 0.69, 0.65), 'liner_tech': (0.42, 0.44, 0.45), 'liner_lab': (0.84, 0.85, 0.84), 'liner_prep': (0.62, 0.72, 0.70), 'deck': (0.20, 0.21, 0.22), 'bulkhead': (0.52, 0.54, 0.54), 'door': (0.36, 0.40, 0.42),
      'console': (0.10, 0.11, 0.12), 'screen': (0.04, 0.10, 0.14), 'seat': (0.15, 0.17, 0.20), 'bunk': (0.47, 0.43, 0.38), 'accent': (0.84, 0.42, 0.10), 'grating': (0.30, 0.31, 0.32), 'rail': (0.78, 0.62, 0.14), 'probe': (0.85, 0.85, 0.83), 'glass': (0.3, 0.4, 0.45)}
for name in SHOTS.split(','):
    sh = shots[name]; xf = {p: np.vstack([np.array(m, float).reshape(3, 4), [0, 0, 0, 1]]) for p, m in sh.get('transforms', {}).items()}
    mask = ~np.isin(S.part, ['SM_TL26_Glass']); T, O = S.tris(mask, xf); cam = V.Cam(sh['eye'], sh['target'], sh['hfov'], W, H); idb, zb = V.raster(cam, T, O)
    # flat shade: zone colour x (0.35 + 0.65 * |n . view|)
    cr = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); nn = cr / np.maximum(np.linalg.norm(cr, axis=1), 1e-12)[:, None]; cen = T.mean(1); vd = cen - cam.eye; vd /= np.linalg.norm(vd, axis=1)[:, None]; sh_f = 0.35 + 0.65 * np.abs((nn * vd).sum(1))
    shade = np.zeros(len(S.n)); cnt = np.zeros(len(S.n))
    np.add.at(shade, O, sh_f); np.add.at(cnt, O, 1); shade = shade / np.maximum(cnt, 1)
    col = np.array([SW.get(z, (1, 0, 1)) for z in S.zone]) * shade[:, None]; img = np.zeros((H, W, 3)); m = idb >= 0; img[m] = col[idb[m]]; img[~m] = (0.02, 0.02, 0.03)
    Image.fromarray((np.clip(img, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)).save(os.path.join(OUT, '%s_%s.png' % (TAG, name)))
    c = collections.Counter((S.part[i].replace('SM_TL26_', '') + '/' + S.piece[i]) for i in idb[m]); print(name, 'empty', int((~m).sum()), [(k, v) for k, v in c.most_common(16)])
