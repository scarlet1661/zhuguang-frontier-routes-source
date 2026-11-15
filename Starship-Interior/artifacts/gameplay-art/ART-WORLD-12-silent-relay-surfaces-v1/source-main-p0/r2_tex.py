# ART-WORLD-12 candidate-main-p0 (Claude, MAIN565): the 2048 page for 寂静中继 - T_W12_Relay_BC (sRGB) / _N (DirectX) / _ORM. LINEAR albedo + height + roughness +
# metallic, encoded once. Abandoned-but-legible: bleached chalky structure paint with peeled patches, faded dark frames, a WORN array plate (4 x 8 bleached cells,
# dead cells, grime runs, scorched peel along the tear) and a RESTORED plate (deep serviceable cells, three replaced ones a shade different, clean) - the
# only difference between them is which region the mesh maps to. No emission, light, text or new states. Usage: python r2_tex.py <out dir>
import sys, os, json
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
LAY = json.load(open(os.path.join(HERE, 'r2_layout.json'), encoding='utf-8')); N = LAY['page']; ST = LAY['strips']; CL = {k: np.array(v) for k, v in LAY['colourLinear'].items()}
A = np.zeros((N, N, 3)); H = np.zeros((N, N)); R = np.full((N, N), .6); M = np.zeros((N, N)); AO = np.ones((N, N)); CPX = np.ones((N, N)); RPX = np.ones((N, N))
def wave(h, w, cy, cx, amp, seed, kmax=3):
    r = np.random.default_rng(seed); yy = np.linspace(0, 1, h)[:, None]; xx = np.linspace(0, 1, w, endpoint=False)[None, :]; f = np.zeros((h, w))
    for k in range(1, kmax + 1): f += r.uniform(.4, 1) / k * np.cos(2 * np.pi * (k * cx * xx) + r.uniform(0, 6.28)) * np.cos(np.pi * r.uniform(.5, cy) * yy + r.uniform(0, 6.28))
    return f / (np.abs(f).max() + 1e-9) * amp
groove = lambda d, w: np.clip(1 - d / w, 0, 1)
def put(sl, alb, h, rough, met, ao, cpx, rpx):
    A[sl] = alb; H[sl] = h; R[sl] = rough; M[sl] = met; AO[sl] = ao; CPX[sl] = cpx; RPX[sl] = rpx
rows = lambda key: slice(ST[key]['rows'][0], ST[key]['rows'][1] + 1)
# ---------------- S: chalky structure paint (u along the member, period 16 m; v across the face)
hh = ST['S']['rows'][1] - ST['S']['rows'][0] + 1; peel = np.clip(wave(hh, N, 4, 9, 1.0, 1) + 0.6 * wave(hh, N, 7, 23, 1.0, 2) - 0.75, 0, 1) * 4; peel = np.clip(peel, 0, 1)
t = (np.arange(hh) + .5) / hh; Tt = np.broadcast_to(t[:, None], (hh, N)); stain = np.clip((Tt - 0.7) / 0.3, 0, 1) * np.clip(wave(hh, N, 2, 13, 1.0, 3) * .5 + .5, 0, 1) * 0.5
alb = CL['paint'] * (1 + wave(hh, N, 3, 5, 0.08, 4))[..., None]; alb = alb * (1 - peel)[..., None] + CL['primer'] * peel[..., None]; alb = alb * (1 - stain)[..., None] + CL['rust'] * stain[..., None]
put(rows('S'), alb, -0.3 * peel, 0.75 + 0.1 * peel, 0.0, 1 - 0.15 * peel, ST['S']['periodCm'] / N, 20.0 / hh)
# ---------------- D / M
hh = ST['D']['rows'][1] - ST['D']['rows'][0] + 1; t = (np.arange(hh) + .5) / hh; Tt = np.broadcast_to(t[:, None], (hh, N)); ed = np.minimum(Tt, 1 - Tt); e = np.clip(1 - ed / 0.15, 0, 1)
put(rows('D'), np.broadcast_to(CL['dark'], (hh, N, 3)) * (1 + 1.4 * e + wave(hh, N, 2, 7, 0.15, 5))[..., None], 0.3 * np.clip(ed / 0.15, 0, 1), 0.7 - 0.1 * e, 0.15 + 0.2 * e, 1.0, ST['D']['periodCm'] / N, 10.0 / hh)
hh = ST['M']['rows'][1] - ST['M']['rows'][0] + 1
put(rows('M'), np.broadcast_to(CL['metal'], (hh, N, 3)) * (1 + wave(hh, N, 1, 3, 0.06, 6))[..., None], 0.0, 0.5, 0.7, 1.0, ST['M']['periodCm'] / N, 1.0)
# ---------------- array plates (WORN / REST), 4 x 8 cells over 3100 x 6000 cm
def plate(key, worn):
    R_ = ST[key]; c0, c1 = R_['cols']; r0, r1 = R_['rows']; W, Hh = c1 - c0 + 1, r1 - r0 + 1; cx, cz = R_['widthCm'] / W, R_['heightCm'] / Hh
    x = -R_['widthCm'] / 2 + (np.arange(W) + .5) * cx; z = R_['heightCm'] / 2 - (np.arange(Hh) + .5) * cz; X, Zz = np.meshgrid(x, z)
    ci = np.clip(((X + 1550) // 775).astype(int), 0, 3); cj = np.clip(((3000 - Zz) // 750).astype(int), 0, 7); cell = ci + 4 * cj
    dx = np.abs(((X + 1550 + 387.5) % 775) - 387.5); dz = np.abs(((3000 - Zz + 375) % 750) - 375); d = np.minimum(dx, dz); border = groove(d, 18.0)
    rng = np.random.default_rng(11 if worn else 12)
    if worn:
        tone = 1 + 0.25 * rng.uniform(-1, 1, 32); dead = np.isin(np.arange(32), rng.choice(32, 6, replace=False)); bleach = np.clip((Zz + 3000) / 6000, 0, 1) * 0.5
        alb = CL['cellWorn'] * (tone[cell] * (1 + bleach))[..., None]; alb[dead[cell]] = CL['cellDead']
        runs = np.clip(wave(Hh, W, 1, 17, 1.0, 13) * .5 + .5, 0, 1) ** 4 * 0.6; alb = alb * (1 - runs)[..., None] + CL['grime'] * runs[..., None]
        miss = (X > -300) & (Zz > 1200); dist = np.where(Zz > 1200, np.abs(X + 300), np.hypot(np.clip(-300 - X, 0, None), Zz - 1200)); dist = np.where((X > -300) & (Zz <= 1200), 1200 - Zz, dist)
        sc = np.clip(1 - dist / 160.0, 0, 1) * ~miss; alb = alb * (1 - sc)[..., None] + CL['scorch'] * sc[..., None]
        alb = alb * (1 - border)[..., None] + CL['borderOld'] * border[..., None]; rough = 0.55 + 0.25 * runs + 0.3 * sc; met = 0.25 - 0.2 * sc; h = -0.4 * border - 0.6 * sc
    else:
        swap = np.isin(np.arange(32), [6, 13, 27]); alb = np.broadcast_to(CL['cellNew'], (Hh, W, 3)).copy(); alb[swap[cell]] = CL['cellSwap']; alb *= (1 + 0.04 * np.sin(cell * 1.7))[..., None]
        alb = alb * (1 - border)[..., None] + CL['borderNew'] * border[..., None]; rough = 0.3 + 0.1 * border; met = 0.3 + 0.3 * border; h = 0.4 * border
    sl = (slice(r0, r1 + 1), slice(c0, c1 + 1)); A[sl] = alb; H[sl] = h; R[sl] = rough; M[sl] = met; AO[sl] = 1 - 0.25 * border; CPX[sl] = cx; RPX[sl] = cz
plate('WORN', True); plate('REST', False)
# ---------------- CORE: casing around the 10-sided core (u = angle, v = height)
R_ = ST['CORE']; c0, c1 = R_['cols']; r0, r1 = R_['rows']; W, Hh = c1 - c0 + 1, r1 - r0 + 1; uu = (np.arange(W) + .5) / W; vv = (np.arange(Hh) + .5) / Hh; U2, V2 = np.meshgrid(uu, vv)
band = (np.abs(V2 - 0.25) < 0.04) | (np.abs(V2 - 0.78) < 0.05); pan = groove(np.abs(((U2 * 6) % 1) - 0.5) * 2 - 0.0, 0.03) * (V2 > 0.32) * (V2 < 0.72)
edgeP = groove(np.abs(np.abs(((U2 * 6) % 1) - 0.5) - 0.42), 0.012) * (V2 > 0.32) * (V2 < 0.72)
alb = np.broadcast_to(CL['core'], (Hh, W, 3)).copy(); alb[band] *= 0.55; alb *= (1 - 0.3 * edgeP)[..., None]; alb *= (1 + wave(Hh, W, 2, 3, 0.08, 14))[..., None]
sl = (slice(r0, r1 + 1), slice(c0, c1 + 1)); A[sl] = alb; H[sl] = -0.5 * edgeP + 0.3 * band; R[sl] = np.where(band, 0.45, 0.6); M[sl] = np.where(band, 0.5, 0.2); AO[sl] = 1 - 0.2 * edgeP; CPX[sl] = 1633.0 / W; RPX[sl] = 620.0 / Hh
# ---------------- swatches + padding
sr0, sr1 = LAY['swatchRow']; sw = LAY['swatchWidth']
SW = {'paint': (CL['paint'], .75, 0), 'dark': (CL['dark'], .7, .15), 'metal': (CL['metal'], .5, .7), 'arrayedge': (CL['borderOld'], .6, .3), 'core': (CL['core'], .6, .2)}
for k, (c, rr, mm) in SW.items():
    c0 = LAY['swatches'][k]; A[sr0:sr1 + 1, c0:c0 + sw] = c; R[sr0:sr1 + 1, c0:c0 + sw] = rr; M[sr0:sr1 + 1, c0:c0 + sw] = mm
e0 = max(LAY['swatches'].values()) + sw
for arr in (A, R, M): arr[sr0:sr1 + 1, e0:] = arr[sr0:sr1 + 1, e0 - 1:e0]
cr0 = ST['CORE']['rows'][1] + 1                                                             # right half below CORE (rows 864..1375, cols 1024+) unused: extend CORE's last row first
for arr in (A, R, M, AO, CPX, RPX, H): arr[cr0:ST['WORN']['rows'][1] + 1, 1024:] = arr[cr0 - 1:cr0, 1024:]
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
names = {'BC': 'T_W12_Relay_BC.png', 'N': 'T_W12_Relay_N.png', 'ORM': 'T_W12_Relay_ORM.png'}
for k, im in (('BC', BC), ('N', NM), ('ORM', ORM)): Image.fromarray(im).save(os.path.join(OUT, names[k]))
wrap = {k: int(np.abs(im[:ST['M']['rows'][1] + 1, :1].astype(int) - im[:ST['M']['rows'][1] + 1, -1:].astype(int)).max()) for k, im in (('BC', BC), ('ORM', ORM))}
med = lambda key: np.median(BC[ST[key]['rows'][0]:ST[key]['rows'][1] + 1, (ST[key].get('cols') or [0, N - 1])[0]:(ST[key].get('cols') or [0, N - 1])[1] + 1].reshape(-1, 3), 0).astype(int).tolist()
rep = {'schema': 'r2-tex/1', 'size': N, 'files': names, 'encoding': {'BC': 'sRGB (linear encoded once); sRGB on, Default (DXT1)', 'N': 'DirectX; Normalmap (BC5), no green flip', 'ORM': 'linear R AO, G roughness, B metallic; Masks (DXT1)'},
       'approxGpuMiBWithMips': round(N * N * 2.0 * 4 / 3 / 2 ** 20, 2), 'uWrapMaxStepTilingStrips': wrap, 'medianSrgb': {k: med(k) for k in ST}}
json.dump(rep, open(os.path.join(OUT, 'tex-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1)
print('TEX', json.dumps(rep['medianSrgb']), 'MiB', rep['approxGpuMiBWithMips'], 'wrap', wrap)
