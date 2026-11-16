# ART-WORLD-14 candidate-layout-p0 (Claude, MAIN571 main): author composition sketch, NOT a render - a numpy z-buffer of the installed site (flat grey) plus the
# layout (new rocks in a marker tint) seen from the contract cameras, flat Lambert from the preview sun. Used only to tune the layout cheaply, so the four allowed
# Cycles frames are spent once; also reports the share of each frame the new rocks cover and whether any covers a station pixel.
# Usage: python e4_sketch.py <layout dir> <m1 scene dir> <out dir> [width]
import sys, os, json, math
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as K
LD, M1S, OUT = sys.argv[1:4]; WID = int(sys.argv[4]) if len(sys.argv) > 4 else 640; HEI = WID * 9 // 16; os.makedirs(OUT, exist_ok=True)
LAY = json.load(open(os.path.join(LD, 'layout.json'), encoding='utf-8')); Z = np.load(os.path.join(M1S, 'scene.npz'), allow_pickle=True); SJ = json.load(open(os.path.join(M1S, 'scene.json'), encoding='utf-8'))
GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..'))
CT = json.load(open(os.path.join(GAME, *LAY['contract']['path'].split('/')), encoding='utf-8-sig')); VIEWS = {v['id']: v for v in CT['main']['views']}
FACES = {}
for k, a in LAY['assets'].items():
    d = K.read(os.path.join(GAME, *a['source'].split('/'))); g = [x for x in [t for t in d['top'] if t.name == 'Objects'][0].kids if x.name == 'Geometry'][0]
    V = K.value(g.one('Vertices').props[0]).reshape(-1, 3)[:, [1, 0, 2]]; P = K.value(g.one('PolygonVertexIndex').props[0]); c = np.where(P < 0, -P - 1, P); FACES[k] = V[c].reshape(-1, 3, 3)
new = []
for it in LAY['instances']:
    Rm = np.array([it['xAxisUe'], it['yAxisUe'], it['zAxisUe']]).T; new.append(FACES[it['mesh']] @ Rm.T * it['scale'] + np.array(it['locationUeCm']))
old = Z['b_tris']; ALL = np.concatenate([old] + new); kind = np.r_[np.zeros(len(old), int), np.ones(sum(len(t) for t in new), int)]
GCOL = {'A': (0.95, 0.45, 0.40), 'B': (0.45, 0.85, 0.45), 'C': (0.45, 0.60, 0.95), 'E': (0.80, 0.50, 0.90), 'D': (0.95, 0.80, 0.45)}
tcol = np.concatenate([np.tile([0.62, 0.62, 0.64], (len(old), 1))] + [np.tile(GCOL[it['id'][0]], (len(t), 1)) for it, t in zip(LAY['instances'], new)])
sun = np.array(SJ['sunFromUe'], float); sun /= np.linalg.norm(sun)
def view(vid):
    v = VIEWS[vid]; e = np.array(v['eyeUeCm'], float); f = np.array(v['targetUeCm'], float) - e; f /= np.linalg.norm(f); up = np.array([0, 0, 1.0]); r = np.cross(up, f); r /= np.linalg.norm(r); u = np.cross(f, r)      # UE is left-handed: screen right = up x forward
    fx = (WID / 2) / math.tan(math.radians(v['fovH']) / 2); P = ALL - e; xc = P @ r; yc = P @ u; zc = P @ f
    zb = np.full((HEI, WID), np.inf); col = np.zeros((HEI, WID, 3)); col[:] = (0.035, 0.04, 0.05); idb = np.full((HEI, WID), -1)
    n = np.cross(ALL[:, 1] - ALL[:, 0], ALL[:, 2] - ALL[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9); lam = 0.12 + 0.88 * np.abs(n @ sun)
    for t in np.nonzero((zc > 50).all(1))[0]:
        sx = WID / 2 + fx * xc[t] / zc[t]; sy = HEI / 2 - fx * yc[t] / zc[t]
        x0, x1 = int(max(0, np.floor(sx.min()))), int(min(WID - 1, np.ceil(sx.max()))); y0, y1 = int(max(0, np.floor(sy.min()))), int(min(HEI - 1, np.ceil(sy.max())))
        if x0 > x1 or y0 > y1: continue
        X, Y = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5); D = (sx[1] - sx[0]) * (sy[2] - sy[0]) - (sx[2] - sx[0]) * (sy[1] - sy[0])
        if abs(D) < 1e-12: continue
        w1 = ((X - sx[0]) * (sy[2] - sy[0]) - (sx[2] - sx[0]) * (Y - sy[0])) / D; w2 = ((sx[1] - sx[0]) * (Y - sy[0]) - (X - sx[0]) * (sy[1] - sy[0])) / D; w0 = 1 - w1 - w2
        m = (w0 >= 0) & (w1 >= 0) & (w2 >= 0); zz = w0 * zc[t, 0] + w1 * zc[t, 1] + w2 * zc[t, 2]; sub = zb[y0:y1 + 1, x0:x1 + 1]; m &= zz < sub
        sub[m] = zz[m]; col[y0:y1 + 1, x0:x1 + 1][m] = tcol[t] * lam[t]; idb[y0:y1 + 1, x0:x1 + 1][m] = kind[t]
    Image.fromarray((np.clip(col, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)).save(os.path.join(OUT, 'sketch_%s.png' % vid))
    return {'newRockFrameShare': round(float((idb == 1).mean()), 4), 'stationFrameShare': round(float((idb == 0).mean()), 4)}
rep = {v: view(v) for v in ('incoming-positive-x', 'berth-north', 'arrival')}
json.dump(rep, open(os.path.join(OUT, 'sketch-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1); print(rep)
