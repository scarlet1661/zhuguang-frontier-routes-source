# ART-WORLD-14 candidate-connectors-p1 (Claude, MAIN572 main): author visibility sketch, NOT a render - numpy z-buffer of the installed site (grey) and the new
# connectors (marker colours) from the existing normal cameras, to find where the connections can be seen before spending the two allowed CPU pairs.
# Reports per view the visible pixels of each new instance (after occlusion by the installed site). Usage: python c2_sketch.py <m1 dir> <build dir> <out dir>
import sys, os, json, math
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True
M1, BD, OUT = sys.argv[1:4]; os.makedirs(OUT, exist_ok=True); WID, HEI = 960, 540
GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
Z = np.load(os.path.join(M1, 'scene', 'scene.npz'), allow_pickle=True); C = np.load(os.path.join(BD, 'candidate-render.npz'), allow_pickle=True); SJ = json.load(open(os.path.join(M1, 'scene', 'scene.json'), encoding='utf-8'))
CT571 = json.load(open(os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-14-belt-environment-main571.json'), encoding='utf-8-sig')); VIEWS = {v['id']: v for v in CT571['main']['views']}
old = Z['b_tris']; new = C['tris']; inst = C['inst']; ALL = np.concatenate([old, new]); tag = np.r_[np.full(len(old), ''), inst]
GC = {'s1a': (0.3, 0.9, 0.5), 's1b': (0.3, 0.9, 0.5), 'h': (0.9, 0.9, 0.3), 'n1': (1.0, 0.4, 0.8), 'n2': (1.0, 0.4, 0.8)}
col = np.array([(0.62, 0.62, 0.64) if t == '' else GC.get(t.split('_')[-1], GC['h'] if '_h' in t else (1, 0, 0)) for t in tag]); sun = np.array(SJ['sunFromUe'], float); sun /= np.linalg.norm(sun)
def view(vid):
    v = VIEWS[vid]; e = np.array(v['eyeUeCm'], float); f = np.array(v['targetUeCm'], float) - e; f /= np.linalg.norm(f); up = np.array([0, 0, 1.0]); r = np.cross(up, f); r /= np.linalg.norm(r); u = np.cross(f, r)
    fx = (WID / 2) / math.tan(math.radians(v['fovH']) / 2); P = ALL - e; xc = P @ r; yc = P @ u; zc = P @ f
    zb = np.full((HEI, WID), np.inf); img = np.zeros((HEI, WID, 3)); img[:] = (0.035, 0.04, 0.05); idb = np.full((HEI, WID), -1)
    n = np.cross(ALL[:, 1] - ALL[:, 0], ALL[:, 2] - ALL[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9); lam = 0.15 + 0.85 * np.abs(n @ sun)
    for t in np.nonzero((zc > 50).all(1))[0]:
        sx = WID / 2 + fx * xc[t] / zc[t]; sy = HEI / 2 - fx * yc[t] / zc[t]; x0, x1 = int(max(0, np.floor(sx.min()))), int(min(WID - 1, np.ceil(sx.max()))); y0, y1 = int(max(0, np.floor(sy.min()))), int(min(HEI - 1, np.ceil(sy.max())))
        if x0 > x1 or y0 > y1: continue
        X, Y = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5); D = (sx[1] - sx[0]) * (sy[2] - sy[0]) - (sx[2] - sx[0]) * (sy[1] - sy[0])
        if abs(D) < 1e-12: continue
        w1 = ((X - sx[0]) * (sy[2] - sy[0]) - (sx[2] - sx[0]) * (Y - sy[0])) / D; w2 = ((sx[1] - sx[0]) * (Y - sy[0]) - (X - sx[0]) * (sy[1] - sy[0])) / D; w0 = 1 - w1 - w2
        m = (w0 >= 0) & (w1 >= 0) & (w2 >= 0); zz = w0 * zc[t, 0] + w1 * zc[t, 1] + w2 * zc[t, 2]; sub = zb[y0:y1 + 1, x0:x1 + 1]; m &= zz < sub
        sub[m] = zz[m]; img[y0:y1 + 1, x0:x1 + 1][m] = col[t] * lam[t]; idb[y0:y1 + 1, x0:x1 + 1][m] = t
    Image.fromarray((np.clip(img, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)).save(os.path.join(OUT, 'sketch_%s.png' % vid))
    vis = idb[idb >= len(old)]; names, cnt = np.unique(tag[vis], return_counts=True); return {str(k): int(c) for k, c in zip(names, cnt)}
rep = {v: view(v) for v in VIEWS}; json.dump({'pixelsAt960x540': rep, 'note': 'author sketch only (z-buffer, flat colours) - not a render'}, open(os.path.join(OUT, 'sketch-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1); print(rep)
