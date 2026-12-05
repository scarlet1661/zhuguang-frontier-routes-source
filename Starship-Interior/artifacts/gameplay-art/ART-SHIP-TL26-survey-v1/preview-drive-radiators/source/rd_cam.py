# TL26 drive radiator study (Claude): framing test for the root oblique: raster a few candidate cameras (cf_ras) at 640 x 360 and print the pixel share of
# the radiator pieces, the struts / legs / feet and the hull skin. Usage: python -B rd_cam.py <pieces.npz> <out prefix> [cam list json]
import sys, os, json
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from cf_ras import raster
from PIL import Image
P, OUT = sys.argv[1:3]
CAMS = json.load(open(sys.argv[3], encoding='utf-8')) if len(sys.argv) > 3 else [
    {'name': 'c1', 'eye': [-1120, -600, 230], 'target': [-760, -455, 80], 'hfov': 50},
    {'name': 'c2', 'eye': [-1180, -640, 150], 'target': [-700, -460, 85], 'hfov': 46},
    {'name': 'c3', 'eye': [-1060, -700, 60], 'target': [-700, -462, 85], 'hfov': 52}]
for c in CAMS:
    r = raster(P, c['eye'], c['target'], c['hfov'], 640, 360); FB = r['FB']; vis = FB >= 0; piece = r['piece']; part = r['part']
    key = np.where(vis, piece[np.maximum(FB, 0)], '')
    tot = int(vis.sum()); groups = {'panel': 0, 'support': 0, 'feet': 0, 'hull': 0, 'feed': 0}
    for k in np.unique(key[vis]):
        m = int((key == k).sum())
        if any(s in k for s in ('sheet', 'fin', 'channel', 'fold', 'header', 'radiator_port', 'radiator_rib', 'spine', 'collar')): groups['panel'] += m
        elif any(s in k for s in ('strut', 'leg', 'root', 'pad')): groups['support'] += m
        elif 'foot' in k: groups['feet'] += m
        elif any(s in k for s in ('pipe', 'bellows', 'feed')): groups['feed'] += m
        elif k == 'shell': groups['hull'] += m
    n, off, Pp = r['n'], r['off'], r['P']; NF = np.zeros((len(n), 3))
    for f in np.unique(FB[vis]):
        V = Pp[off[f]:off[f + 1]]; v = sum(np.cross(V[i], V[(i + 1) % len(V)]) for i in range(len(V))); NF[f] = v / max(np.linalg.norm(v), 1e-12)
    Ld = np.array([-0.6, -0.3, 0.7]); Ld /= np.linalg.norm(Ld); sh = np.where(vis, 40 + 190 * np.abs(NF[np.maximum(FB, 0)] @ Ld), 10.0)
    Image.fromarray(np.clip(np.repeat(sh[..., None], 3, -1), 0, 255).astype(np.uint8)).save('%s_%s.png' % (OUT, c['name']))
    print(c['name'], c['eye'], c['target'], c['hfov'], {k: round(v / 2304, 1) for k, v in groups.items()}, '% of frame; px', {k: v for k, v in groups.items()})
