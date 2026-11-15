# ART-WORLD-10 candidate-main-p0 (Claude, MAIN561): the 2048 page for 北辰's exterior - T_W10_HubExterior_BC (sRGB) / _N (DirectX) / _ORM (linear AO, roughness,
# metallic). Albedo LINEAR + height (cm) + roughness + metallic per region, encoded once. Read at approach / berth distance: a dark ribbed plinth at the foot of
# every volume, cool-white 4 x 2 m panel courses above with a quiet pilaster every 8 m, mid-grey roof plates, dark structure with worn edges, bright chamfer
# metal, the supply arm's joints / collars / two warm service bands, and the cargo door's slats with a warm/dark sill stripe. Broad variation only, periodic in
# u; no text, arrows, keys, dirt or emission. Usage: python x0_tex.py <out dir>
import sys, os, json
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
LAY = json.load(open(os.path.join(HERE, 'x0_layout.json'), encoding='utf-8')); N = LAY['page']; ST = LAY['strips']; CL = {k: np.array(v) for k, v in LAY['colourLinear'].items()}; GEO = LAY['geometry']
A = np.zeros((N, N, 3)); H = np.zeros((N, N)); R = np.full((N, N), .6); M = np.zeros((N, N)); AO = np.ones((N, N)); CPX = np.ones((N, N)); RPX = np.ones((N, N))
def wave(h, w, cy, cx, amp, seed, kmax=3):
    r = np.random.default_rng(seed); yy = np.linspace(0, 1, h)[:, None]; xx = np.linspace(0, 1, w, endpoint=False)[None, :]; f = np.zeros((h, w))
    for k in range(1, kmax + 1): f += r.uniform(.4, 1) / k * np.cos(2 * np.pi * (k * cx * xx) + r.uniform(0, 6.28)) * np.cos(np.pi * r.uniform(.5, cy) * yy + r.uniform(0, 6.28))
    return f / (np.abs(f).max() + 1e-9) * amp
groove = lambda d, w: np.clip(1 - d / w, 0, 1)
def put(rows, alb, h, rough, met, ao, cpx, rpx):
    s = slice(rows[0], rows[1] + 1); A[s] = alb; H[s] = h; R[s] = rough; M[s] = met; AO[s] = ao; CPX[s] = cpx; RPX[s] = rpx
# ---------------- T: building faces, row 1023 = the component's bottom, 2 cm / px vertical, u period 40 m (a whole number of 4 m panels and 8 m pilasters)
T = ST['T']; hh = T['rows'][1] - T['rows'][0] + 1; cz = T['heightCm'] / hh; cx = T['periodCm'] / N
s = (np.arange(N) + .5) * cx; z = (hh - 1 - np.arange(hh) + .5) * cz; S, Z = np.meshgrid(s, z)
alb = np.broadcast_to(CL['paint'], (hh, N, 3)).copy(); h = np.zeros((hh, N)); rough = np.full((hh, N), 0.55); met = np.zeros((hh, N)); ao = np.ones((hh, N))
pid = np.floor(S / 400.0) + 37 * np.floor(Z / 200.0); alb *= (1 + 0.02 * np.sin(pid * 1.7) * np.cos(pid * 0.61))[..., None]
pil = np.abs(((S + 400) % 800) - 400) < 20; alb[pil] *= 0.92; h[pil] = 0.4                                                        # quiet pilaster every 8 m
pl = Z < GEO['plinthCm']; alb[pl] = CL['plinth']; rough[pl] = 0.62; h[pl] = 0.0; rib = groove(np.abs(((S + 100) % 200) - 100), 6.0) * pl; h += 1.5 * rib * pl
cap = (Z >= GEO['plinthCm'] - 10) & (Z < GEO['plinthCm']); alb[cap] = CL['metal']; rough[cap] = 0.35; met[cap] = 0.8
sv = groove(np.abs(((S + 200) % 400) - 200), 2.0) * ~pl; sh = groove(np.abs(((Z + 100) % 200) - 100), 2.0) * (Z > GEO['plinthCm'] + 5)
sm = np.clip(sv + sh, 0, 1); h -= 0.8 * sm; ao *= 1 - 0.35 * sm; alb *= (1 - 0.18 * sm)[..., None]
alb *= (1 + wave(hh, N, 2, 1, 0.025, 1))[..., None]; rough += wave(hh, N, 2, 2, 0.04, 2)
put(T['rows'], alb, h, rough, met, ao, cx, cz)
# ---------------- R: roofs, 4 m plates, u period 40.96 m, v 20.48 m
Rr = ST['R']; hh = Rr['rows'][1] - Rr['rows'][0] + 1; cy = Rr['heightCm'] / hh; cx = Rr['periodCm'] / N; s = (np.arange(N) + .5) * cx; y = (np.arange(hh) + .5) * cy; S, Y = np.meshgrid(s, y)
alb = np.broadcast_to(CL['roof'], (hh, N, 3)).copy(); pid = np.floor(S / 400) + 13 * np.floor(Y / 400); alb *= (1 + 0.03 * np.sin(pid * 2.3))[..., None]
sm = np.clip(groove(np.abs(((S + 200) % 400) - 200), 3.0) + groove(np.abs(((Y + 200) % 400) - 200), 3.0), 0, 1); h = -0.6 * sm; ao = 1 - 0.3 * sm; alb *= (1 - 0.2 * sm)[..., None]
put(Rr['rows'], alb, h, 0.7 + wave(hh, N, 2, 1, 0.04, 3), 0.0, ao, cx, cy)
# ---------------- D / M
D = ST['D']; hh = D['rows'][1] - D['rows'][0] + 1; t = (np.arange(hh) + .5) / hh; Tt = np.broadcast_to(t[:, None], (hh, N)); ed = np.minimum(Tt, 1 - Tt); e = np.clip(1 - ed / 0.12, 0, 1)
put(D['rows'], np.broadcast_to(CL['dark'], (hh, N, 3)) * (1 + 0.8 * e)[..., None], 0.3 * np.clip(ed / 0.12, 0, 1), 0.5 - 0.12 * e + wave(hh, N, 2, 2, 0.03, 4), 0.3 + 0.3 * e, 1.0, D['periodCm'] / N, 20.0 / hh)
Mm = ST['M']; hh = Mm['rows'][1] - Mm['rows'][0] + 1
put(Mm['rows'], np.broadcast_to(CL['metal'], (hh, N, 3)) * (1 + wave(hh, N, 1, 3, 0.04, 5))[..., None], 0.0, 0.34 + wave(hh, N, 1, 2, 0.04, 6), 0.85, 1.0, Mm['periodCm'] / N, 1.0)
# ---------------- A: supply arm, u = site x over the 87 m arm, v = around the section
Aa = ST['A']; hh = Aa['rows'][1] - Aa['rows'][0] + 1; L = Aa['xMaxCm'] - Aa['xMinCm']; cx = L / N; x = Aa['xMinCm'] + (np.arange(N) + .5) * cx; X = np.broadcast_to(x[None, :], (hh, N))
alb = np.broadcast_to(CL['paint'], (hh, N, 3)).copy(); h = np.zeros((hh, N)); rough = np.full((hh, N), 0.5); met = np.zeros((hh, N)); ao = np.ones((hh, N))
j = np.abs(((X - Aa['xMinCm'] + 725) % 1450) - 725) < 18; alb[j] = CL['dark']; h[j] = -0.8; rough[j] = 0.5; met[j] = 0.3                     # segment joints every 14.5 m
col = (X < Aa['xMinCm'] + 120) | (X > Aa['xMaxCm'] - 120); alb[col] = CL['dark']; met[col] = 0.3
for xc in (-2400.0, 300.0):                                                                                                       # warm service bands at the hose stands
    band = np.abs(X - xc) < 75; alb[band] = CL['warm']; rough[band] = 0.45
    edge = (np.abs(np.abs(X - xc) - 75) < 6); alb[edge] = CL['dark']
alb *= (1 + 0.02 * np.sin(np.floor((X - Aa['xMinCm']) / 1450) * 2.1))[..., None]
put(Aa['rows'], alb, h, rough, met, ao, cx, 30.0 / hh)
# ---------------- O: cargo door 1500 x 1000 cm
O = ST['O']; hh = O['rows'][1] - O['rows'][0] + 1; cz = (O['zTopCm'] - O['zBottomCm']) / hh; cx = O['widthCm'] / N; x = (np.arange(N) + .5) * cx; z = O['zTopCm'] - (np.arange(hh) + .5) * cz; Xg, Zg = np.meshgrid(x, z)
alb = np.broadcast_to(CL['door'], (hh, N, 3)).copy(); h = np.zeros((hh, N)); rough = np.full((hh, N), 0.5); met = np.full((hh, N), 0.35); ao = np.ones((hh, N))
de = np.minimum(np.minimum(Xg, O['widthCm'] - Xg), np.minimum(Zg - O['zBottomCm'], O['zTopCm'] - Zg)); fr = de < 25; alb[fr] = CL['dark']; h[fr] = 0.5
sl = groove(np.abs(((Zg - O['zBottomCm'] + 15) % 30) - 15), 3.0) * ~fr; h -= 0.6 * sl; ao *= 1 - 0.25 * sl
sill = (Zg - O['zBottomCm'] < 70) & ~fr; stripe = (((Xg + (Zg - O['zBottomCm'])) % 120) < 60) & sill; alb[sill] = CL['dark']; alb[stripe] = CL['warm']; rough[sill] = 0.45; met[sill] = 0.1
put(O['rows'], alb, h, rough, met, ao, cx, cz)
# ---------------- swatches
sr0, sr1 = LAY['swatchRow']; sw = LAY['swatchWidth']
SW = {'paintplain': (CL['paint'], .55, 0), 'dark': (CL['dark'], .5, .3), 'roof': (CL['roof'], .7, 0), 'metal': (CL['metal'], .35, .85), 'warm': (CL['warm'], .45, 0), 'plinth': (CL['plinth'], .62, 0)}
for k, (c, rr, mm) in SW.items():
    c0 = LAY['swatches'][k]; A[sr0:sr1 + 1, c0:c0 + sw] = c; R[sr0:sr1 + 1, c0:c0 + sw] = rr; M[sr0:sr1 + 1, c0:c0 + sw] = mm
e0 = max(LAY['swatches'].values()) + sw
for arr in (A, R, M): arr[sr0:sr1 + 1, e0:] = arr[sr0:sr1 + 1, e0 - 1:e0]
used = np.zeros(N, bool)
for v in ST.values(): used[v['rows'][0]:v['rows'][1] + 1] = True
used[sr0:sr1 + 1] = True
for rr in np.nonzero(~used)[0]:
    up = rr - 1
    while up >= 0 and not used[up]: up -= 1
    dn = rr + 1
    while dn < N and not used[dn]: dn += 1
    src = up if (up >= 0 and (dn >= N or rr - up <= dn - rr)) else dn
    for arr in (A, R, M, AO, CPX, RPX, H): arr[rr] = arr[src]
srgb = lambda l: np.where(l <= .0031308, l * 12.92, 1.055 * np.power(np.clip(l, 0, None), 1 / 2.4) - .055)
BC = np.clip(np.rint(srgb(np.clip(A, 0, 1)) * 255), 0, 255).astype(np.uint8)
gx = (np.roll(H, -1, 1) - np.roll(H, 1, 1)) / (2 * CPX); gy = (np.roll(H, -1, 0) - np.roll(H, 1, 0)) / (2 * RPX); ln = np.sqrt(gx * gx + gy * gy + 1)
NM = np.clip(np.rint((np.dstack([-gx / ln, -gy / ln, 1 / ln]) * .5 + .5) * 255), 0, 255).astype(np.uint8)
ORM = np.clip(np.rint(np.dstack([np.clip(AO, 0, 1), np.clip(R, .05, 1), np.clip(M, 0, 1)]) * 255), 0, 255).astype(np.uint8)
names = {'BC': 'T_W10_HubExterior_BC.png', 'N': 'T_W10_HubExterior_N.png', 'ORM': 'T_W10_HubExterior_ORM.png'}
for k, im in (('BC', BC), ('N', NM), ('ORM', ORM)): Image.fromarray(im).save(os.path.join(OUT, names[k]))
wrap = {k: int(np.abs(im[:ST['M']['rows'][1] + 1, :1].astype(int) - im[:ST['M']['rows'][1] + 1, -1:].astype(int)).max()) for k, im in (('BC', BC), ('ORM', ORM))}
rep = {'schema': 'x0-tex/1', 'size': N, 'files': names, 'encoding': {'BC': 'sRGB (linear colours encoded once); import sRGB on, Default (DXT1)', 'N': 'DirectX (+X = +U, +Y = image down); Normalmap (BC5), no green flip', 'ORM': 'linear R AO, G roughness, B metallic; Masks (DXT1)'},
       'approxGpuMiBWithMips': round(N * N * 2.0 * 4 / 3 / 2 ** 20, 2), 'uWrapMaxStepTilingStrips': wrap, 'medianSrgb': {k: np.median(BC[v['rows'][0]:v['rows'][1] + 1].reshape(-1, 3), 0).astype(int).tolist() for k, v in ST.items()}}
json.dump(rep, open(os.path.join(OUT, 'tex-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1)
print('TEX', json.dumps(rep['medianSrgb']), 'MiB', rep['approxGpuMiBWithMips'], 'wrap', wrap)
