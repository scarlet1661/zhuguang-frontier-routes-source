# TL26 roof covers study (Claude): framing test for the close-up / side cameras: raster candidate cameras (cf_ras) at 640 x 360 and print the pixel share of
# the cover lids, bases (plinth / skirt / deck / ramp / seam), fittings (pulls / hinges), hull skin, radiators and nozzles. Usage: python -B rc_cam.py <pieces.npz> <out prefix> <cam list json>
import sys, os, json
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from cf_ras import raster
from PIL import Image
P, OUT = sys.argv[1:3]
CAMS = json.load(open(sys.argv[3], encoding='utf-8'))
for c in CAMS:
    r = raster(P, c['eye'], c['target'], c['hfov'], 640, 360); FB = r['FB']; vis = FB >= 0; piece = r['piece']; part = r['part']
    key = np.where(vis, piece[np.maximum(FB, 0)], '')
    groups = {'lid': 0, 'base': 0, 'fittings': 0, 'hull': 0, 'radiator': 0, 'nozzle': 0}
    for k in np.unique(key[vis]):
        m = int((key == k).sum())
        if k.startswith('rc_') and k.endswith('lid'): groups['lid'] += m
        elif k.startswith('rc_') and any(s in k for s in ('plinth', 'skirt', 'deck', 'seam', 'gasket')): groups['base'] += m
        elif k.startswith('rc_'): groups['fittings'] += m
        elif k.startswith('rad_'): groups['radiator'] += m
        elif 'nozzle' in k or 'thruster' in k: groups['nozzle'] += m
        elif k == 'shell': groups['hull'] += m
    # bbox of the cover pixels in the frame (per cent of width / height)
    mk = np.char.startswith(key.astype(str), 'rc_'); ys, xs = np.nonzero(mk)
    bb = [round(100 * xs.min() / 640), round(100 * xs.max() / 640), round(100 * ys.min() / 360), round(100 * ys.max() / 360)] if len(xs) else None
    n, off, Pp = r['n'], r['off'], r['P']; NF = np.zeros((len(n), 3))
    for f in np.unique(FB[vis]):
        V = Pp[off[f]:off[f + 1]]; v = sum(np.cross(V[i], V[(i + 1) % len(V)]) for i in range(len(V))); NF[f] = v / max(np.linalg.norm(v), 1e-12)
    Ld = np.array([-0.6, -0.3, 0.7]); Ld /= np.linalg.norm(Ld); sh = np.where(vis, 40 + 190 * np.abs(NF[np.maximum(FB, 0)] @ Ld), 10.0)
    sh = np.where(mk, np.minimum(sh + 60, 255), sh)
    Image.fromarray(np.clip(np.repeat(sh[..., None], 3, -1), 0, 255).astype(np.uint8)).save('%s_%s.png' % (OUT, c['name']))
    print(c['name'], c['eye'], c['target'], c['hfov'], {k: round(v / 2304, 1) for k, v in groups.items()}, '% of frame; cover bbox % x0 x1 y0 y1', bb)
