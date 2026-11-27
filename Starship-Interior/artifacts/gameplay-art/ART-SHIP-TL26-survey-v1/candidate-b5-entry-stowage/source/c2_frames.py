# TL26-BATCH-05 (Claude): framing check of a shots file before the Blender batch: every shot of a tag as a flat-shaded coverage raster (numpy), on contact sheets.
# Usage: python c2_frames.py <pieces.npz> <shots.json> <tag> <out prefix> [names,comma]
import sys, os, json, math
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from b2_kit import Pieces
import w1_view as V
from PIL import Image, ImageDraw
NPZ, SHOTS, TAG, OUT = sys.argv[1:5]; ONLY = sys.argv[5].split(',') if len(sys.argv) > 5 else None; S = Pieces(NPZ); SH = json.load(open(SHOTS, encoding='utf-8')); W, H = 640, 360
SW = {'ceramic': 0.63, 'graphite': 0.14, 'alloy': 0.60, 'ring': 0.70, 'gasket': 0.055, 'liner': 0.68, 'liner_tech': 0.44, 'deck': 0.21, 'bulkhead': 0.53, 'door': 0.39, 'console': 0.11, 'screen': 0.09, 'seat': 0.17, 'bunk': 0.43, 'accent': 0.5, 'rail': 0.6, 'probe': 0.85}
DET = {k: np.zeros(len(S.n), bool) for k in SH.get('details', {})}
for k, dd in SH.get('details', {}).items():
    for sel in dd['select']: DET[k] |= (S.part == sel['part']) & np.array([any(p.startswith(q) for q in sel['pieces']) for p in S.piece])
tiles = []
for s in SH['shots']:
    if TAG not in s.get('tags', [TAG]) or s['kind'] != 'grey' or (ONLY and s['name'] not in ONLY): continue
    if s.get('show'): m = np.zeros(len(S.n), bool); [m.__ior__(DET[d]) for d in s['show']]
    else: m = ~np.isin(S.part, ['SM_TL26_Glass'] + s.get('hide', []))
    xf = {p: np.array(M, float) for p, M in (s.get('xf') or {}).items()} if not s.get('show') else None; T, O = S.tris(m, xf); cam = V.Cam(s['eye'], s['target'], s['hfov'], W, H); idb, zb = V.raster(cam, T, O)
    cr = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); nn = cr / np.maximum(np.linalg.norm(cr, axis=1), 1e-12)[:, None]; Lt = np.array([0.35, 0.45, 0.82]); vd = T.mean(1) - cam.eye; vd /= np.linalg.norm(vd, axis=1)[:, None]; nn = np.where(((nn * vd).sum(1) > 0)[:, None], -nn, nn)
    lam = 0.35 + 0.65 * np.clip(nn @ Lt, 0, 1); sh = np.zeros(len(S.n)); ct = np.zeros(len(S.n)); np.add.at(sh, O, lam); np.add.at(ct, O, 1); sh /= np.maximum(ct, 1); alb = np.array([0.35 + 0.5 * SW.get(z, 0.5) for z in S.zone])
    img = np.full((H, W), 0.08); ok = idb >= 0; img[ok] = (alb * sh)[idb[ok]]; im = Image.fromarray((np.clip(img, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)).convert('RGB'); ImageDraw.Draw(im).text((6, 4), s['name'], fill=(255, 220, 90)); tiles.append(im)
n = len(tiles); per = 9
for i in range(0, n, per):
    g = tiles[i:i + per]; sheet = Image.new('RGB', (3 * W + 8, ((len(g) + 2) // 3) * (H + 4)), (0, 0, 0))
    for k, im in enumerate(g): sheet.paste(im, ((k % 3) * (W + 4), (k // 3) * (H + 4)))
    fn = '%s_%d.png' % (OUT, i // per); sheet.save(fn); print('sheet', fn, len(g))
