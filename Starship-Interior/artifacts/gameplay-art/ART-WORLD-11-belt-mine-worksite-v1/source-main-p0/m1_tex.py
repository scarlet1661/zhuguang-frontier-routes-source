# ART-WORLD-11 candidate-main-p0 (Claude, MAIN563): the 2048 page for 砾环's worksite - T_W11_MineWorksite_BC (sRGB) / _N (DirectX) / _ORM (AO, roughness,
# metallic). LINEAR albedo + height + roughness + metallic per region, encoded once. Read at approach / berth distance: ochre machine shells with a grimy
# ore-dust foot and 4 x 2 m panel seams, settled ore dust on every up-facing surface, dark supports with worn edges, bare-steel chamfers, and scraped dark
# wear plates on the transfer points (hopper, chute) - restrained, no bolts, text or moving parts. Periodic in u (40 m / 4 m / 8 m). Usage: python m1_tex.py <out>
import sys, os, json
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
LAY = json.load(open(os.path.join(HERE, 'm1_layout.json'), encoding='utf-8')); N = LAY['page']; ST = LAY['strips']; CL = {k: np.array(v) for k, v in LAY['colourLinear'].items()}
A = np.zeros((N, N, 3)); H = np.zeros((N, N)); R = np.full((N, N), .6); M = np.zeros((N, N)); AO = np.ones((N, N)); CPX = np.ones((N, N)); RPX = np.ones((N, N))
def wave(h, w, cy, cx, amp, seed, kmax=3):
    r = np.random.default_rng(seed); yy = np.linspace(0, 1, h)[:, None]; xx = np.linspace(0, 1, w, endpoint=False)[None, :]; f = np.zeros((h, w))
    for k in range(1, kmax + 1): f += r.uniform(.4, 1) / k * np.cos(2 * np.pi * (k * cx * xx) + r.uniform(0, 6.28)) * np.cos(np.pi * r.uniform(.5, cy) * yy + r.uniform(0, 6.28))
    return f / (np.abs(f).max() + 1e-9) * amp
def streaks(h, w, n, seed):
    """vertical periodic streak field (integer frequencies across u), 0..1"""
    r = np.random.default_rng(seed); xx = np.linspace(0, 1, w, endpoint=False)[None, :]; f = np.zeros((1, w))
    for _ in range(n): k = r.integers(20, 160); f += r.uniform(.3, 1) * np.cos(2 * np.pi * k * xx + r.uniform(0, 6.28))
    f = (f - f.min()) / (np.ptp(f) + 1e-9); return np.repeat(f, h, 0)
groove = lambda d, w: np.clip(1 - d / w, 0, 1)
def put(rows, alb, h, rough, met, ao, cpx, rpx):
    s = slice(rows[0], rows[1] + 1); A[s] = alb; H[s] = h; R[s] = rough; M[s] = met; AO[s] = ao; CPX[s] = cpx; RPX[s] = rpx
# ---------------- S: shells, row 1023 = component bottom, 2.5 cm / px, u period 40 m
S = ST['S']; hh = S['rows'][1] - S['rows'][0] + 1; cz = S['heightCm'] / hh; cx = S['periodCm'] / N
s = (np.arange(N) + .5) * cx; z = (hh - 1 - np.arange(hh) + .5) * cz; Sg, Zg = np.meshgrid(s, z)
pid = np.floor(Sg / 400) + 31 * np.floor(Zg / 200); paint = CL['paint'] * (1 + 0.04 * np.sin(pid * 1.9) * np.cos(pid * 0.7))[..., None]
grime = np.clip(1 - (Zg - 150) / 110, 0, 1) ** 1.3; alb = paint * (1 - grime)[..., None] + CL['dust'] * grime[..., None]
sv = groove(np.abs(((Sg + 200) % 400) - 200), 2.0); sh = groove(np.abs(((Zg + 100) % 200) - 100), 2.0); sm = np.clip(sv + sh, 0, 1)
below = ((Zg % 200) > 150) & ((Zg % 200) < 199); run = streaks(hh, N, 12, 3) * np.clip(1 - ((Zg % 200) - 150) / 50, 0, 1) * (Zg % 200 > 150) * 0.35   # dust settled under each course line
alb = alb * (1 - run)[..., None] + CL['dust'] * run[..., None]; alb *= (1 - 0.2 * sm)[..., None]
h = -0.8 * sm; ao = 1 - 0.35 * sm; rough = 0.58 + 0.22 * grime + 0.1 * run; met = np.zeros((hh, N))
alb *= (1 + wave(hh, N, 2, 1, 0.03, 1))[..., None]; rough += wave(hh, N, 2, 2, 0.04, 2)
put(S['rows'], alb, h, rough, met, ao, cx, cz)
# ---------------- U: settled ore dust on up-facing faces (patchy over the paint)
U = ST['U']; hh = U['rows'][1] - U['rows'][0] + 1; cy = U['heightCm'] / hh; cx = U['periodCm'] / N
cov = np.clip(0.65 + wave(hh, N, 3, 4, 0.35, 5) + 0.15 * wave(hh, N, 6, 11, 1.0, 6), 0, 1)
alb = CL['paint'][None, None, :] * (1 - cov)[..., None] + CL['dust'][None, None, :] * cov[..., None]
put(U['rows'], alb, 0.25 * cov, 0.6 + 0.3 * cov, 0.0, 1.0, cx, cy)
# ---------------- D / M
D = ST['D']; hh = D['rows'][1] - D['rows'][0] + 1; t = (np.arange(hh) + .5) / hh; Tt = np.broadcast_to(t[:, None], (hh, N)); ed = np.minimum(Tt, 1 - Tt); e = np.clip(1 - ed / 0.12, 0, 1); dusty = np.clip((Tt - 0.6) / 0.4, 0, 1) * 0.35
alb = np.broadcast_to(CL['dark'], (hh, N, 3)) * (1 + 1.2 * e)[..., None]; alb = alb * (1 - dusty)[..., None] + CL['dust'] * dusty[..., None]
put(D['rows'], alb, 0.3 * np.clip(ed / 0.12, 0, 1), 0.5 - 0.1 * e + 0.25 * dusty + wave(hh, N, 2, 2, 0.03, 4), 0.3 + 0.3 * e - 0.3 * dusty, 1.0, D['periodCm'] / N, 20.0 / hh)
Mm = ST['M']; hh = Mm['rows'][1] - Mm['rows'][0] + 1
put(Mm['rows'], np.broadcast_to(CL['metal'], (hh, N, 3)) * (1 + wave(hh, N, 1, 3, 0.05, 7))[..., None], 0.0, 0.36 + wave(hh, N, 1, 2, 0.05, 8), 0.85, 1.0, Mm['periodCm'] / N, 1.0)
# ---------------- W: wear plates, scrapes along u
W = ST['W']; hh = W['rows'][1] - W['rows'][0] + 1; t = (np.arange(hh) + .5) / hh; Tt = np.broadcast_to(t[:, None], (hh, N))
r = np.random.default_rng(9); scr = np.zeros((hh, N))
for _ in range(40): row = r.uniform(0.05, 0.95); wdt = r.uniform(0.004, 0.02); scr += r.uniform(.3, 1) * np.exp(-((Tt - row) / wdt) ** 2)
scr = np.clip(scr, 0, 1) * (0.6 + 0.4 * (wave(hh, N, 1, 6, 1.0, 10) * .5 + .5)); dusty = np.clip((Tt - 0.66) / 0.34, 0, 1) * 0.5
alb = CL['wear'][None, None, :] * (1 - scr)[..., None] + CL['scrape'][None, None, :] * scr[..., None]; alb = alb * (1 - dusty)[..., None] + CL['dust'] * dusty[..., None]
put(W['rows'], alb, -0.15 * scr, 0.55 - 0.25 * scr + 0.3 * dusty, 0.4 + 0.45 * scr - 0.4 * dusty, 1.0, W['periodCm'] / N, 40.0 / hh)
# ---------------- swatches + padding
sr0, sr1 = LAY['swatchRow']; sw = LAY['swatchWidth']
SW = {'shellplain': (CL['paint'], .6, 0), 'dark': (CL['dark'], .5, .3), 'dust': (CL['dust'], .85, 0), 'metal': (CL['metal'], .36, .85), 'wear': (CL['wear'], .5, .5)}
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
names = {'BC': 'T_W11_MineWorksite_BC.png', 'N': 'T_W11_MineWorksite_N.png', 'ORM': 'T_W11_MineWorksite_ORM.png'}
for k, im in (('BC', BC), ('N', NM), ('ORM', ORM)): Image.fromarray(im).save(os.path.join(OUT, names[k]))
wrap = {k: int(np.abs(im[:ST['W']['rows'][1] + 1, :1].astype(int) - im[:ST['W']['rows'][1] + 1, -1:].astype(int)).max()) for k, im in (('BC', BC), ('ORM', ORM))}
rep = {'schema': 'm1-tex/1', 'size': N, 'files': names, 'encoding': {'BC': 'sRGB (linear encoded once); sRGB on, Default (DXT1)', 'N': 'DirectX; Normalmap (BC5), no green flip', 'ORM': 'linear R AO, G roughness, B metallic; Masks (DXT1)'},
       'approxGpuMiBWithMips': round(N * N * 2.0 * 4 / 3 / 2 ** 20, 2), 'uWrapMaxStepTilingStrips': wrap, 'medianSrgb': {k: np.median(BC[v['rows'][0]:v['rows'][1] + 1].reshape(-1, 3), 0).astype(int).tolist() for k, v in ST.items()}}
json.dump(rep, open(os.path.join(OUT, 'tex-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1)
print('TEX', json.dumps(rep['medianSrgb']), 'MiB', rep['approxGpuMiBWithMips'], 'wrap', wrap)
