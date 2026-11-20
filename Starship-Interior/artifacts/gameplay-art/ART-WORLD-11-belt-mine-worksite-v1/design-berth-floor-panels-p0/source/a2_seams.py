# MAIN711 floor panels (Claude): find where the installed pad seams actually are. High-pass frame luminance on full pad pixels (maps.npz cnt == 16,
# not masked), back-projected to the pad plane; mean high-pass per bin of x mod P and y mod P (0.1 m bins), for P = 6 and 24.
# Usage: python a2_seams.py <base 720 png> <maps.npz> <out json>
import sys, json, math
import numpy as np
from PIL import Image
sys.dont_write_bytecode = True
BASE, MAPS, OUT = sys.argv[1:4]
a = np.asarray(Image.open(BASE).convert('RGB')).astype(float); L = a @ [0.2126, 0.7152, 0.0722]
M = np.load(MAPS); full = (M['cnt'] >= 16) & ~M['masked']
k = np.zeros_like(L)
for dy in range(-3, 4):
    for dx in range(-3, 4): k += np.roll(np.roll(L, dy, 0), dx, 1)
hp = L - k / 49
E = np.array([109.82372, -109.82372, 39.4383]); P_, Y_ = math.radians(-13.900670), math.radians(135.0)
F_ = np.array([math.cos(P_) * math.cos(Y_), math.cos(P_) * math.sin(Y_), math.sin(P_)]); R_ = np.array([-math.sin(Y_), math.cos(Y_), 0.0]); U_ = np.cross(R_, F_); U_ = -U_ if U_[2] < 0 else U_
f = 640 / math.tan(math.radians(26.0))
ys, xs = np.nonzero(full); d = F_[None] + R_[None] * ((xs + .5 - 640) / f)[:, None] - U_[None] * ((ys + .5 - 360) / f)[:, None]; d /= np.linalg.norm(d, axis=1)[:, None]
t = (-1.65 - E[2]) / d[:, 2]; p = E[None] + d * t[:, None]; h = hp[ys, xs]
# keep only pixels whose footprint is small (near field), so a 0.23 m seam is not averaged away: footprint ~ t / f / sin(grazing)
graz = np.abs(d[:, 2]); foot = t / f / graz; near = foot < 0.6
out = {'pixels': int(len(xs)), 'nearPixels': int(near.sum()), 'footprintM': [float(np.percentile(foot, 5)), float(np.median(foot)), float(np.percentile(foot, 95))]}
for P in (6.0, 24.0):
    for ax, nm in ((0, 'x'), (1, 'y')):
        b = np.floor((p[near, ax] % P) / 0.1).astype(int); s = np.bincount(b, h[near], minlength=int(P / 0.1)); c = np.bincount(b, minlength=int(P / 0.1)); m = s / np.maximum(c, 1)
        order = np.argsort(m)[:5]
        out['%s_mod%d' % (nm, P)] = {'darkestBinsM': [round(float(i * 0.1 + 0.05), 2) for i in order], 'darkestMean': [round(float(m[i]), 2) for i in order], 'median': round(float(np.median(m)), 2)}
json.dump(out, open(OUT, 'w'), indent=1); print(json.dumps(out))
