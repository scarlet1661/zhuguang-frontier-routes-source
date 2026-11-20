# MAIN707 (Claude): read-only plan of the deck around the MAIN706 bin. Occupancy at 0.1 m from every installed triangle (site.npz) plus the
# MAIN706 display mesh, clipped to a height band above deck 009 (top -2.05); exact distance to the nearest obstacle cell per free cell.
# Usage: python a1_plan.py <site.npz> <MAIN706 mesh-site.npz> <zlo> <zhi> <out npz> <out png>
import sys, json, math
import numpy as np
from PIL import Image, ImageDraw
NPZ, MZ, ZLO, ZHI, OUTN, OUTP = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), sys.argv[5], sys.argv[6]
X0, X1, Y0, Y1, RES = -115.0, 65.0, 35.0, 140.0, 0.1
W, H = int(round((X1 - X0) / RES)), int(round((Y1 - Y0) / RES))
S = np.load(NPZ); M = np.load(MZ)
parts = {k: S[k].astype(float) for k in S.keys() if not k.startswith(('belt_', 'foundation574'))}
parts['chute706'] = M['NEW'].astype(float)
def clip_band(t):
    """triangle clipped to zlo <= z <= zhi -> polygon (list of 3D points)"""
    poly = [p for p in t]
    for val, keep_ge in ((ZLO, True), (ZHI, False)):
        out = []
        for i in range(len(poly)):
            a, b = poly[i - 1], poly[i]; ia = a[2] >= val if keep_ge else a[2] <= val; ib = b[2] >= val if keep_ge else b[2] <= val
            if ib:
                if not ia: out.append(a + (b - a) * ((val - a[2]) / (b[2] - a[2])))
                out.append(b)
            elif ia: out.append(a + (b - a) * ((val - a[2]) / (b[2] - a[2])))
        poly = out
        if not poly: break
    return poly
px = lambda p: ((p[0] - X0) / RES, (Y1 - p[1]) / RES)                              # image x right = +x, image down = -y
occ = {}; ALL = Image.new('L', (W, H), 0)
for k, T in parts.items():
    im = Image.new('L', (W, H), 0); dr = ImageDraw.Draw(im); hit = False
    for t in T:
        if t[:, 0].max() < X0 or t[:, 0].min() > X1 or t[:, 1].max() < Y0 or t[:, 1].min() > Y1: continue
        poly = clip_band(t)
        if len(poly) < 2: continue
        q = [px(p) for p in poly]; hit = True
        if len(q) >= 3: dr.polygon(q, fill=255, outline=255)
        else: dr.line(q, fill=255, width=1)
    if hit:
        a = np.array(im) > 0
        if a.any(): occ[k] = a; ALL.paste(255, mask=im)
O = np.array(ALL) > 0
# exact Euclidean distance transform (Felzenszwalb) to the nearest occupied cell, metres
def edt1(f):
    n = len(f); d = np.zeros(n); v = np.zeros(n, int); z = np.zeros(n + 1); k = 0; v[0] = 0; z[0] = -1e20; z[1] = 1e20
    for q in range(1, n):
        s = ((f[q] + q * q) - (f[v[k]] + v[k] * v[k])) / (2 * q - 2 * v[k])
        while s <= z[k]:
            k -= 1; s = ((f[q] + q * q) - (f[v[k]] + v[k] * v[k])) / (2 * q - 2 * v[k])
        k += 1; v[k] = q; z[k] = s; z[k + 1] = 1e20
    k = 0
    for q in range(n):
        while z[k + 1] < q: k += 1
        d[q] = (q - v[k]) ** 2 + f[v[k]]
    return d
INF = 1e12; F = np.where(O, 0.0, INF)
D1 = np.array([edt1(F[:, j]) for j in range(W)]).T
D = np.sqrt(np.array([edt1(D1[i]) for i in range(H)])) * RES
owner = np.full(O.shape, '', dtype=object)
np.savez_compressed(OUTN, O=O, D=D, X0=X0, Y1=Y1, RES=RES, names=np.array(list(occ.keys())), **{'occ_' + k.replace('/', '_'): v for k, v in occ.items()})
vis = np.zeros((H, W, 3), np.uint8); vis[:] = (240, 240, 236); vis[O] = (60, 60, 60)
c = np.clip(D / 6.0, 0, 1); free = ~O; vis[free] = (np.stack([240 - 120 * c, 240 - 40 * c, 236 - 120 * c], -1)[free]).astype(np.uint8)
Image.fromarray(vis).save(OUTP); print('PLAN_OK', W, H, {k: int(v.sum()) for k, v in occ.items()})
