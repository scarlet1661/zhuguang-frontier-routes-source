# TL26 loaded-cart return A formal (Claude): what each planned camera sees BEFORE Blender (CPU z-buffer, same camera maths as the renderer, door leaf slid open): pixel counts at 1280 x 720 + one contact sheet.
# Usage: python -B mrf_views.py <work dir> [shot names comma list]
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from cf_ras import raster
from PIL import Image, ImageDraw
W = sys.argv[1]; j = os.path.join; SH = json.load(open(j(W, 'mrf_shots.json'), encoding='utf-8'))['shots']; ONLY = sys.argv[2].split(',') if len(sys.argv) > 2 else None
PL = json.load(open(j(W, 'data', 'placements.json'), encoding='utf-8')); LO = json.load(open(j(W, 'data', 'layout.json'), encoding='utf-8')); FP = LO['formalParts']; DOOR = 'SM_TL26_DoorMachinery'; MOD = LO['module']['part']
G = {'yoke': (lambda pt, pc: pt == FP['yoke'], (240, 140, 40)), 'floorLock': (lambda pt, pc: pt == FP['floorLock'], (240, 220, 40)), 'castors': (lambda pt, pc: pt in FP['castors'], (60, 200, 90)),
     'sleeve': (lambda pt, pc: pc in ('mr_a_sleeve', 'mr_a_standoff', 'mr_a_pin', 'mr_a_lock_body'), (240, 60, 40)), 'module': (lambda pt, pc: pt == MOD, (120, 150, 190)), 'cart': (lambda pt, pc: pt in LO['cart']['group'], (200, 200, 205)), 'doorLeaf': (lambda pt, pc: pt == DOOR, (90, 60, 60))}
tiles = []; OUT = {}
for s in SH:
    if ONLY and s['name'] not in ONLY: continue
    xf = {DOOR: [[1, 0, 0, 0], [0, 1, 0, -93.0], [0, 0, 1, 0], [0, 0, 0, 1]]}; xf.update(PL['states'][s['xf']])
    r = raster(j(W, 'data', 'pieces.npz'), s['eye'], s['target'], s['hfov'], 1280, 720, xf=xf); FB = r['FB']; vis = FB >= 0; fpt = r['part']; fpc = r['piece']; faces, cnt = np.unique(FB[vis], return_counts=True); px = {}; col = np.full((len(fpt), 3), 120.0)
    for g, (fn, c) in G.items():
        m = np.array([fn(fpt[f], fpc[f]) for f in faces], bool)
        if g != 'cart' or True:
            first = np.array([(col[f] == 120.0).all() for f in faces], bool); col[faces[m & first]] = c
        px[g] = int(cnt[m].sum())
    OUT[s['name']] = px; print(s['name'], json.dumps(px), flush=True)
    n, off, P = r['n'], r['off'], r['P']; a = P[off[:-1]]; b = P[off[:-1] + 1]; c = P[off[:-1] + 2]; N = np.cross(b - a, c - a); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12); sh = 0.35 + 0.65 * np.abs(N @ np.array([0.35, 0.45, 0.82]))
    im = np.zeros(FB.shape + (3,), np.uint8); im[...] = (18, 20, 26); im[vis] = np.clip(col[FB[vis]] * sh[FB[vis]][:, None], 0, 255).astype(np.uint8); t = Image.fromarray(im).resize((480, 270), Image.LANCZOS); ImageDraw.Draw(t).text((6, 4), s['name'] + ' ' + s['xf'], fill=(255, 255, 255)); tiles.append(t)
cols = 4; rows = (len(tiles) + cols - 1) // cols; sheet = Image.new('RGB', (cols * 480, rows * 270), (0, 0, 0))
for k, t in enumerate(tiles): sheet.paste(t, ((k % cols) * 480, (k // cols) * 270))
os.makedirs(j(W, 'views', 'ras'), exist_ok=True); sheet.save(j(W, 'views', 'ras', 'ras_sheet%s.png' % ('' if not ONLY else '_sel')))
json.dump(OUT, open(j(W, 'data', 'views.json'), 'w', encoding='utf-8', newline='\n'), indent=1)
