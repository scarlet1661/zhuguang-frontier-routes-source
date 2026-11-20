# MAIN713 C02 shoulder (Claude): working wireframe of a C02 site mesh at the approach-far camera, 6x zoom, painter order, grey light model.
# Usage: python k11_wire.py <mesh npz V,F> <out png> [x0 y0 x1 y1]
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
S = json.load(open(os.path.join(os.path.dirname(HERE), 'r5', 'survey.json'), encoding='utf-8')); cam = S['camera']; E = np.array(cam['eyeCm']) / 100.0; BAS = np.array(cam['basis'])
SD = np.array(S['light']['towardsLightUe']); SD /= np.linalg.norm(SD)
z = np.load(sys.argv[1]); V, F = z['V'], z['F']; OUTP = sys.argv[2]
x0, y0, x1, y1 = [float(a) for a in sys.argv[3:7]] if len(sys.argv) > 6 else (280, 50, 420, 145); K = 6
f = 640 / np.tan(np.radians(cam['fov'] / 2))
c = (V - E) @ BAS.T; P = np.stack([640 + f * c[:, 1] / c[:, 0], 360 - f * c[:, 2] / c[:, 0]], -1)
fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); fn /= np.maximum(np.linalg.norm(fn, axis=1), 1e-12)[:, None]
cen = V[F].mean(1); tc = E - cen
vol = np.einsum('ij,ij->i', V[F[:, 0]], np.cross(V[F[:, 1]], V[F[:, 2]])).sum()
if vol < 0: fn = -fn          # outward
front = (fn * tc).sum(1) > 0
im = Image.new('RGB', (int((x1 - x0) * K), int((y1 - y0) * K)), (0, 0, 0)); d = ImageDraw.Draw(im)
order = np.argsort(-np.linalg.norm(tc, axis=1))
S2 = lambda p: ((p[0] - x0) * K, (p[1] - y0) * K)
for i in order:
    if not front[i]: continue
    L = int(27 + 147.5 * max(0, fn[i] @ SD)); d.polygon([S2(P[v]) for v in F[i]], fill=(L, L, L), outline=(200, 120, 0))
for i in order:
    if not front[i]: continue
    cx, cy = S2(P[F[i]].mean(0)); d.text((cx - 6, cy - 5), str(i), fill=(0, 90, 255))
im.save(OUTP); print('saved', OUTP)
