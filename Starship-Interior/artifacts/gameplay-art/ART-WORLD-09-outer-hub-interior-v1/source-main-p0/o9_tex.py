# ART-WORLD-09 candidate-main-p0 (Claude, MAIN559): the 2048 trim page for 北辰's walls, ceilings, structure, counter and service board -
# T_W09_HubInterior_BC (sRGB), _N (DirectX: +X = +U, green = -dh/drow), _ORM (linear R AO, G roughness, B metallic). Each region is albedo (LINEAR) +
# height (cm) + roughness + metallic, encoded once (albedo -> sRGB; height -> normal through its physical cm per pixel). Quiet broad surfaces: 2 m cold-grey
# painted panels with 1.5 cm seams, a dark wear-resistant lower band with a 3 cm brushed-metal cap, 2 m ceiling panels; detail sits on structure edges
# (worn long edges, bright chamfer metal), the counter front (three panels, scuff band) and the existing warm service board (recessed border, no text).
# Variation is broad and deterministic (integer-frequency, periodic in u). No scratches, rivets, dirt, emissive or baked light. Usage: python o9_tex.py <out dir>
import sys, os, json
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
LAY = json.load(open(os.path.join(HERE, 'o9_layout.json'), encoding='utf-8')); N = LAY['page']; ST = LAY['strips']; CL = {k: np.array(v) for k, v in LAY['colourLinear'].items()}; GEO = LAY['geometry']
A = np.zeros((N, N, 3)); H = np.zeros((N, N)); R = np.full((N, N), .7); M = np.zeros((N, N)); AO = np.ones((N, N)); CPX = np.ones((N, N)); RPX = np.ones((N, N))
def wave(h, w, cy, cx, amp, seed, kmax=3):
    """periodic-in-u broad variation: sum of integer-frequency cosines (u) times smooth v terms"""
    r = np.random.default_rng(seed); yy = np.linspace(0, 1, h)[:, None]; xx = np.linspace(0, 1, w, endpoint=False)[None, :]; f = np.zeros((h, w))
    for k in range(1, kmax + 1):
        f += r.uniform(.4, 1) / k * np.cos(2 * np.pi * (k * cx * xx) + r.uniform(0, 6.28)) * np.cos(np.pi * r.uniform(.5, cy) * yy + r.uniform(0, 6.28))
    return f / (np.abs(f).max() + 1e-9) * amp
groove = lambda d, w: np.clip(1 - d / w, 0, 1)
def put(rows, alb, h, rough, met, ao, cpx, rpx, cols=None):
    r0, r1 = rows; s = (slice(r0, r1 + 1), slice(None) if cols is None else slice(cols[0], cols[1] + 1))
    A[s] = alb; H[s] = h; R[s] = rough; M[s] = met; AO[s] = ao; CPX[s] = cpx; RPX[s] = rpx
# ---------------- W: painted wall, z 292 (row 0) .. -168 (row 1023), u period 1200 cm, seams at s = 100 + 200k (u = 0 is a seam)
W = ST['W']; r0, r1 = W['rows']; hh = r1 - r0 + 1; cz = (W['zTopCm'] - W['zBottomCm']) / hh; cx = W['periodCm'] / N
s = (np.arange(N) + .5) * cx; z = W['zTopCm'] - (np.arange(hh) + .5) * cz; S, Z = np.meshgrid(s, z)
alb = np.broadcast_to(CL['paint'], (hh, N, 3)).copy(); h = np.zeros((hh, N)); rough = np.full((hh, N), 0.72); met = np.zeros((hh, N)); ao = np.ones((hh, N))
pid = np.floor(S / 200.0); row = np.where(Z > 190, 2, np.where(Z > 85, 1, 0)); alb *= (1 + 0.015 * np.sin(pid * 2.1 + row * 1.3))[..., None]
dado = Z < GEO['dadoTopCm']; alb[dado] = CL['dado']; rough[dado] = 0.62; h[dado] = GEO['panelRecessCm']                # the lower band is proud of the recessed panels
cap = (Z >= GEO['dadoTopCm'] - 3) & (Z < GEO['dadoTopCm']); alb[cap] = CL['metal']; rough[cap] = 0.34; met[cap] = 0.85
dv = np.abs(((S + 100) % 200) - 100); sv = groove(dv, 1.5); sh = np.maximum(groove(np.abs(Z - 85), 1.5), groove(np.abs(Z - 190), 1.5)) * ~dado
sd = groove(dv, 1.0) * dado * (Z < GEO['dadoTopCm'] - 3)                                                               # dado plate joints, finer
sm = np.clip(sv * ~dado + sh + sd, 0, 1); h -= 0.6 * sm; ao *= 1 - 0.35 * sm; alb *= (1 - 0.2 * sm)[..., None]
foot = Z < -150; alb[foot] *= 0.85; rough[foot] = 0.7                                                                  # 15 cm scuffed foot of the band
alb *= (1 + wave(hh, N, 3, 1, 0.02, 1))[..., None]; rough += wave(hh, N, 3, 2, 0.03, 2)
put(W['rows'], alb, h, rough, met, ao, cx, cz)
# ---------------- C: ceiling band (one 200 cm Y band = 256 rows), u period 1200 cm, seams at band edges and every 200 cm in x
C = ST['C']; r0, r1 = C['rows']; hh = r1 - r0 + 1; cy = C['bandCm'] / hh; cx = C['periodCm'] / N; s = (np.arange(N) + .5) * cx; y = (np.arange(hh) + .5) * cy; S, Y = np.meshgrid(s, y)
alb = np.broadcast_to(CL['ceiling'], (hh, N, 3)).copy(); pid = np.floor(S / 200.0); alb *= (1 + 0.012 * np.cos(pid * 2.7))[..., None]
dx = np.abs(((S + 100) % 200) - 100); dy = np.minimum(Y, C['bandCm'] - Y); sm = np.clip(groove(dx, 1.2) + groove(dy, 1.2), 0, 1)
h = -0.5 * sm; ao = 1 - 0.3 * sm; alb *= (1 - 0.15 * sm)[..., None]; rough = 0.8 + wave(hh, N, 2, 1, 0.03, 3)
put(C['rows'], alb, h, rough, 0.0, ao, cx, cy)
# ---------------- D / M: dark structure and its chamfer metal (u along the member, period 400 cm; v across the face)
D = ST['D']; r0, r1 = D['rows']; hh = r1 - r0 + 1; t = (np.arange(hh) + .5) / hh; T = np.broadcast_to(t[:, None], (hh, N))
alb = np.broadcast_to(CL['dark'], (hh, N, 3)).copy(); ed = np.minimum(T, 1 - T); e = np.clip(1 - ed / 0.12, 0, 1); alb *= (1 + 0.55 * e)[..., None]
rough = 0.5 - 0.12 * e + wave(hh, N, 2, 2, 0.03, 4); met = 0.25 + 0.3 * e; h = 0.3 * np.clip(ed / 0.12, 0, 1)
put(D['rows'], alb, h, rough, met, 1.0, D['periodCm'] / N, 6.0 / hh)
Mm = ST['M']; r0, r1 = Mm['rows']; hh = r1 - r0 + 1
put(Mm['rows'], np.broadcast_to(CL['metal'], (hh, N, 3)) * (1 + wave(hh, N, 1, 3, 0.04, 5))[..., None], 0.0, 0.34 + wave(hh, N, 1, 2, 0.04, 6), 0.85, 1.0, Mm['periodCm'] / N, 1.0)
# ---------------- K: counter front, z 100 (row 0) .. -3, u period 600 cm (three 200 cm panels; u = 0 at local x = -300)
Kk = ST['K']; r0, r1 = Kk['rows']; hh = r1 - r0 + 1; cz = (Kk['zTopCm'] - Kk['zBottomCm']) / hh; cx = Kk['periodCm'] / N
s = (np.arange(N) + .5) * cx; z = Kk['zTopCm'] - (np.arange(hh) + .5) * cz; S, Z = np.meshgrid(s, z)
alb = np.broadcast_to(CL['counter'], (hh, N, 3)).copy(); rough = np.full((hh, N), 0.6); h = np.zeros((hh, N)); ao = np.ones((hh, N))
band = Z >= GEO['counterPanelTopCm']; alb[band] *= 0.88; h[band] = GEO['counterRecessCm']; scuff = Z < 22; alb[scuff] = CL['dado'] * 1.25; rough[scuff] = 0.6
dv = np.abs(((S + 100) % 200) - 100); sm = np.clip(groove(dv, 1.2) * ~band + groove(np.abs(Z - 22), 1.0), 0, 1); h -= 0.5 * sm; ao *= 1 - 0.3 * sm; alb *= (1 - 0.18 * sm)[..., None]
alb *= (1 + wave(hh, N, 2, 1, 0.015, 7))[..., None]
put(Kk['rows'], alb, h, rough, 0.0, ao, cx, cz)
# ---------------- A: warm service board 960 x 88 cm (no wrap), recessed 4 cm border
Aa = ST['A']; r0, r1 = Aa['rows']; hh = r1 - r0 + 1; cz = (Aa['zTopCm'] - Aa['zBottomCm']) / hh; cx = Aa['widthCm'] / N
s = (np.arange(N) + .5) * cx; z = Aa['zTopCm'] - (np.arange(hh) + .5) * cz; S, Z = np.meshgrid(s, z)
de = np.minimum(np.minimum(S, Aa['widthCm'] - S), np.minimum(Z - Aa['zBottomCm'], Aa['zTopCm'] - Z)); border = de < 4
alb = np.broadcast_to(CL['warm'], (hh, N, 3)).copy(); alb[border] *= 0.82; h = np.where(border, -0.3, 0.0) - 0.4 * groove(np.abs(de - 4), 0.8); rough = np.where(border, 0.5, 0.55)
put(Aa['rows'], alb, h, rough, 0.0, 1 - 0.25 * groove(np.abs(de - 4), 0.8), cx, cz)
# ---------------- swatches
sr0, sr1 = LAY['swatchRow']; sw = LAY['swatchWidth']
SW = {'wallplain': (CL['paint'], .72, 0), 'dado': (CL['dado'], .62, 0), 'ceiling': (CL['ceiling'], .8, 0), 'dark': (CL['dark'], .5, .25), 'metal': (CL['metal'], .34, .85), 'warm': (CL['warm'] * .82, .5, 0), 'counterplain': (CL['counter'], .6, 0)}
for k, (c, rr, mm) in SW.items():
    c0 = LAY['swatches'][k]; A[sr0:sr1 + 1, c0:c0 + sw] = c; R[sr0:sr1 + 1, c0:c0 + sw] = rr; M[sr0:sr1 + 1, c0:c0 + sw] = mm
e0 = max(LAY['swatches'].values()) + sw
for arr in (A, R, M): arr[sr0:sr1 + 1, e0:] = arr[sr0:sr1 + 1, e0 - 1:e0]
# ---------------- padding rows: copy the nearest used row (no strip bleeds into another at mip level 3)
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
# ---------------- encode
srgb = lambda l: np.where(l <= .0031308, l * 12.92, 1.055 * np.power(np.clip(l, 0, None), 1 / 2.4) - .055)
BC = np.clip(np.rint(srgb(np.clip(A, 0, 1)) * 255), 0, 255).astype(np.uint8)
gx = (np.roll(H, -1, 1) - np.roll(H, 1, 1)) / (2 * CPX); gy = (np.roll(H, -1, 0) - np.roll(H, 1, 0)) / (2 * RPX)
nz = np.ones_like(gx); ln = np.sqrt(gx * gx + gy * gy + 1); NM = np.clip(np.rint((np.dstack([-gx / ln, -gy / ln, nz / ln]) * .5 + .5) * 255), 0, 255).astype(np.uint8)
ORM = np.clip(np.rint(np.dstack([np.clip(AO, 0, 1), np.clip(R, .05, 1), np.clip(M, 0, 1)]) * 255), 0, 255).astype(np.uint8)
names = {'BC': 'T_W09_HubInterior_BC.png', 'N': 'T_W09_HubInterior_N.png', 'ORM': 'T_W09_HubInterior_ORM.png'}
for k, im in (('BC', BC), ('N', NM), ('ORM', ORM)): Image.fromarray(im).save(os.path.join(OUT, names[k]))
wrap = {k: int(np.abs(im[ST['W']['rows'][0]:ST['K']['rows'][1] + 1, :1].astype(int) - im[ST['W']['rows'][0]:ST['K']['rows'][1] + 1, -1:].astype(int)).max()) for k, im in (('BC', BC), ('ORM', ORM))}
rep = {'schema': 'o9-tex/1', 'size': N, 'files': names, 'encoding': {'BC': 'sRGB (linear colours encoded once); import sRGB on, Default (DXT1)', 'N': 'DirectX tangent space (+X = +U, +Y = image down); import Normalmap (BC5), no green flip', 'ORM': 'linear R AO, G roughness, B metallic; import sRGB off, Masks (DXT1)'},
       'approxGpuMiBWithMips': round(N * N * (0.5 + 1.0 + 0.5) * 4 / 3 / 2 ** 20, 2), 'uWrapMaxStepTilingStrips': wrap,
       'medianSrgb': {k: np.median(BC[v['rows'][0]:v['rows'][1] + 1].reshape(-1, 3), 0).astype(int).tolist() for k, v in ST.items()}}
json.dump(rep, open(os.path.join(OUT, 'tex-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1)
print('TEX', json.dumps(rep['medianSrgb']), 'MiB', rep['approxGpuMiBWithMips'], 'wrap', wrap)
