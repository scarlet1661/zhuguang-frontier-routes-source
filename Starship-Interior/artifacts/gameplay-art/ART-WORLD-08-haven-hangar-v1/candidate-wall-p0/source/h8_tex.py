# ART-WORLD-08 candidate-wall-p0 (Claude, MAIN556): the 2048 trim page for the 18 warehouse-side parts - T_W08_HavenWall_BC (sRGB),
# T_W08_HavenWall_N (DirectX: +X = +U, green = -dh/drow, i.e. Y down), T_W08_HavenWall_ORM (R AO, G roughness, B metallic, linear).
# Every region is described as albedo (LINEAR, from the installed import-manifest colours) + height (cm) + roughness + metallic and encoded
# once: albedo -> sRGB transfer; height -> normal through its physical cm/px. Layers read at whole-ship distance: painted wall field in large
# 3.0 m panels, a darker impact-resistant kick zone with the installed warm accent as a 4 cm edge line, a darker back plate framing every
# column, protective composite plates in 3.4 m modules with recessed borders and a darker scuff band, structural steel with splice plates and
# lighter worn edges, brushed light metal for the portal frame, and a darker warehouse header with a recessed border. Variation is broad only
# (low-frequency tone / roughness, deterministic); no scratches, bolts, text or decals. Usage: python h8_tex.py <out dir>
import sys, os, json, math
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
LAY = json.load(open(os.path.join(HERE, 'h8_layout.json'), encoding='utf-8')); N = LAY['page']; ST = LAY['strips']; CL = {k: np.array(v) for k, v in LAY['colourLinear'].items()}
A = np.zeros((N, N, 3)); Hh = np.zeros((N, N)); R = np.full((N, N), .7); M = np.zeros((N, N)); AO = np.ones((N, N)); CPX = np.ones((N, N)); RPX = np.ones((N, N))   # cm per px (cols / rows)
rng = np.random.default_rng(556)
def broad(h, w, cells_y, cells_x, amp, seed, wrap_x=False):
    """deterministic low-frequency value noise (bicubic-smoothed lattice), periodic in x when wrap_x"""
    r = np.random.default_rng(seed); g = r.standard_normal((cells_y + 3, cells_x + (0 if wrap_x else 3)))
    ys = np.linspace(1, cells_y + 1, h); xs = np.linspace(0, cells_x, w, endpoint=False) if wrap_x else np.linspace(1, cells_x + 1, w)
    y0 = np.floor(ys).astype(int); x0 = np.floor(xs).astype(int); fy = ys - y0; fx = xs - x0; sy = fy * fy * (3 - 2 * fy); sx = fx * fx * (3 - 2 * fx)
    gx = lambda xx: xx % cells_x if wrap_x else xx
    v = lambda yy, xx: g[yy][:, gx(xx)]
    out = (v(y0, x0) * (1 - sx) + v(y0, x0 + 1) * sx) * (1 - sy)[:, None] + (v(y0 + 1, x0) * (1 - sx) + v(y0 + 1, x0 + 1) * sx) * sy[:, None]
    return out / (np.abs(out).max() + 1e-9) * amp
def groove(d, w):                                                                        # d = distance (cm) to the seam centre line, w = half width
    return np.clip(1 - d / w, 0, 1)
# ---------------- W: painted wall (u tiles over an 18 m bay) ----------------
r0, r1 = ST['W']['rows']; hW = r1 - r0 + 1; cmx = ST['W']['periodCm'] / N; cmz = ST['W']['cmPerPxV']
s = (np.arange(N) + .5) * cmx; z = ST['W']['zTopCm'] - (np.arange(hW) + .5) * cmz; Sg, Zg = np.meshgrid(s, z)
paint = CL['wmat_0001']; kick = CL['wmat_0001'] * np.array([0.60, 0.64, 0.60]); plate = CL['wmat_0001'] * np.array([0.66, 0.69, 0.67]); BPW = 90.0     # back plate half width (cm)
alb = np.broadcast_to(paint, (hW, N, 3)).copy(); h = np.zeros((hW, N)); rough = np.full((hW, N), 0.70); ao = np.ones((hW, N))
dcol = np.minimum(Sg, ST['W']['periodCm'] - Sg)                                          # distance to the column centre line (periodic)
panel_w = ST['W']['panelWidthCm']; pid = np.floor(Sg / panel_w); rowid = np.where(Zg > 1345, 2, np.where(Zg > 900, 1, 0))
tone = 1 + 0.025 * np.sin(pid * 2.3 + rowid * 1.7) * np.cos(pid * 0.7 + 0.4)            # deterministic per-panel tone, +-2.5 %
alb *= tone[..., None]
kz = Zg < 150; alb[kz] = kick; rough[kz] = 0.78; h[kz] = 0.6                              # kick zone stands 6 mm proud
warm = (Zg >= 146) & (Zg < 150); alb[warm] = CL['wmat_0011'] * 0.92; rough[warm] = 0.62
bp = (dcol < BPW) & ~kz; alb[bp] = plate * tone[bp][:, None]; h[bp] = -0.4                 # column back plate, slightly recessed
seam_v = groove(np.abs(((Sg + panel_w / 2) % panel_w) - panel_w / 2), 1.5) * (Zg >= 150) * (dcol >= BPW)   # vertical panel seams every 3.0 m
seam_h = np.maximum(groove(np.abs(Zg - 900), 1.5), groove(np.abs(Zg - 1345), 1.5)) * (dcol >= BPW)
seam_bp = groove(np.abs(dcol - BPW), 1.2) * (Zg >= 150); seam_k = groove(np.abs(Zg - 150), 1.0)
sm = np.clip(seam_v + seam_h + seam_bp, 0, 1); h -= 0.8 * sm; ao *= 1 - 0.32 * np.clip(sm + 0.6 * seam_k, 0, 1); alb *= (1 - 0.18 * sm)[..., None]
top = Zg > 1730; alb[top] *= 0.9                                                            # quiet darker cornice under the shoulder
alb *= (1 + broad(hW, N, 6, 8, 0.03, 1, wrap_x=True))[..., None]; rough += broad(hW, N, 5, 6, 0.04, 2, wrap_x=True)
A[r0:r1 + 1] = alb; Hh[r0:r1 + 1] = h; R[r0:r1 + 1] = rough; AO[r0:r1 + 1] = ao; CPX[r0:r1 + 1] = cmx; RPX[r0:r1 + 1] = cmz
# ---------------- P: protective panel face (1700 x 640 cm) ----------------
r0, r1 = ST['P']['rows']; hP = r1 - r0 + 1; cmx = 1700.0 / N; cmz = ST['P']['cmPerPxV']; s = (np.arange(N) + .5) * cmx; z = ST['P']['zTopCm'] - (np.arange(hP) + .5) * cmz; Sg, Zg = np.meshgrid(s, z)
base = CL['wmat_0010']; mod_w = 340.0; mid = np.floor(Sg / mod_w); alb = np.broadcast_to(base, (hP, N, 3)).copy() * (1 + 0.02 * np.sin(mid * 1.9 + 0.3))[..., None]
h = np.zeros((hP, N)); rough = np.full((hP, N), 0.50); ao = np.ones((hP, N))
dm = np.abs(((Sg + mod_w / 2) % mod_w) - mod_w / 2); dz = np.minimum(Zg - 180, 820 - Zg)
inner = (np.minimum(mod_w / 2 - np.abs(((Sg % mod_w) - mod_w / 2)), dz) > 5)               # inside the 5 cm module border
h[inner] = -0.3; seam = groove(np.minimum(mod_w / 2 - np.abs((Sg % mod_w) - mod_w / 2), 999), 1.2)
rim = groove(np.abs(np.minimum(mod_w / 2 - np.abs((Sg % mod_w) - mod_w / 2), dz) - 5), 0.8) * (dz > 0)
scuff = Zg < 222; alb[scuff] *= 0.80; rough[scuff] = 0.60
cap = Zg > 816; alb[cap] *= 1.08
h -= 0.7 * seam; ao *= 1 - 0.30 * np.clip(seam + 0.5 * rim, 0, 1); alb *= (1 - 0.15 * seam)[..., None]
alb *= (1 + broad(hP, N, 3, 10, 0.025, 3))[..., None]; rough += broad(hP, N, 3, 8, 0.04, 4)
A[r0:r1 + 1] = alb; Hh[r0:r1 + 1] = h; R[r0:r1 + 1] = rough; AO[r0:r1 + 1] = ao; CPX[r0:r1 + 1] = cmx; RPX[r0:r1 + 1] = cmz
# ---------------- S / E: structural steel and its worn chamfer edge ----------------
def member(key, colour, rough0, metal0, edge_light, splice):
    r0, r1 = ST[key]['rows']; hS = r1 - r0 + 1; cmu = ST[key]['lengthCm'] / N; cmv = 45.0 / hS; L = (np.arange(N) + .5) * cmu; t = (np.arange(hS) + .5) / hS; Lg, Tg = np.meshgrid(L, t)
    alb = np.broadcast_to(colour, (hS, N, 3)).copy(); h = np.zeros((hS, N)); rough = np.full((hS, N), rough0); ao = np.ones((hS, N)); met = np.full((hS, N), metal0)
    if edge_light:
        ed = np.minimum(Tg, 1 - Tg); e = np.clip(1 - ed / 0.08, 0, 1); alb *= (1 + 0.14 * e)[..., None]; h += 0.4 * np.clip(ed / 0.08, 0, 1)
    if splice:
        sp = np.abs(((Lg + 243.75) % 487.5) - 243.75) < 12.5; alb[sp] *= 0.88; h[sp] += 0.5; rough[sp] = rough0 + 0.05
        foot = Lg < 60; alb[foot] *= 0.82; rough[foot] = rough0 + 0.08
    alb *= (1 + broad(hS, N, 2, 12, 0.03, {'S': 11, 'E': 12, 'F': 13}[key]))[..., None]; rough += broad(hS, N, 2, 10, 0.03, 7)
    A[r0:r1 + 1] = alb; Hh[r0:r1 + 1] = h; R[r0:r1 + 1] = rough; M[r0:r1 + 1] = met; AO[r0:r1 + 1] = ao; CPX[r0:r1 + 1] = cmu; RPX[r0:r1 + 1] = cmv
member('S', CL['wmat_0009'], 0.74, 0.0, True, True)                                          # manifest wmat_0009 roughness 0.76; wmat_0014 0.52 / metallic 0.8
member('E', CL['wmat_0009'] * 1.9, 0.62, 0.0, False, False)
member('F', CL['wmat_0014'], 0.52, 0.8, True, False)
r0, r1 = ST['F']['rows']; ln = (np.arange(N) * 0.618) % 1                                     # faint brushed streaks along the frame
A[r0:r1 + 1] *= (1 + 0.012 * np.sin(np.arange(r1 - r0 + 1)[:, None] * 2.1 + ln[None, :] * 6.28))[..., None]
# ---------------- K: warehouse header panel (580 x 570 cm) ----------------
r0, r1 = ST['K']['rows']; c0, c1 = ST['K']['cols']; hK, wK = r1 - r0 + 1, c1 - c0 + 1; cm = ST['K']['cmPerPxV']; x = (np.arange(wK) + .5) * (ST['K']['widthCm'] / wK); z = ST['K']['zTopCm'] - (np.arange(hK) + .5) * cm
Xg, Zg = np.meshgrid(x, z); hdr = CL['wmat_0001'] * np.array([0.70, 0.74, 0.71]); alb = np.broadcast_to(hdr, (hK, wK, 3)).copy(); h = np.zeros((hK, wK)); rough = np.full((hK, wK), 0.66); ao = np.ones((hK, wK))
de = np.minimum(np.minimum(Xg, ST['K']['widthCm'] - Xg), np.minimum(Zg - 330, 900 - Zg)); fr = groove(np.abs(de - 10), 1.5); h -= 0.8 * fr; ao *= 1 - 0.3 * fr
band = Zg < 400; alb[band] = CL['wmat_0009'] * 1.05; rough[band] = 0.64; wl = (Zg >= 400) & (Zg < 404); alb[wl] = CL['wmat_0011'] * 0.92
alb *= (1 + broad(hK, wK, 3, 3, 0.02, 9))[..., None]
A[r0:r1 + 1, c0:c1 + 1] = alb; Hh[r0:r1 + 1, c0:c1 + 1] = h; R[r0:r1 + 1, c0:c1 + 1] = rough; AO[r0:r1 + 1, c0:c1 + 1] = ao; CPX[r0:r1 + 1, c0:c1 + 1] = 580.0 / wK; RPX[r0:r1 + 1, c0:c1 + 1] = cm
# ---------------- swatches ----------------
sr0, sr1 = LAY['swatchRow']; SW = {'wallplain': (CL['wmat_0001'], .70, 0), 'wallback': (CL['wmat_0001'] * np.array([.66, .69, .67]), .75, 0), 'steel': (CL['wmat_0009'], .76, 0), 'metal': (CL['wmat_0014'], .52, .8),
                                   'paneledge': (CL['wmat_0010'] * 1.08, .5, 0), 'paneback': (CL['wmat_0010'] * .8, .55, 0), 'portalside': (CL['wmat_0001'] * np.array([.70, .74, .71]), .66, 0), 'kick': (CL['wmat_0001'] * np.array([.60, .64, .60]), .78, 0)}
for k, (c, rr, mm) in SW.items():
    c0 = LAY['swatches'][k]; A[sr0:sr1 + 1, c0:c0 + LAY['swatchWidth']] = c; R[sr0:sr1 + 1, c0:c0 + LAY['swatchWidth']] = rr; M[sr0:sr1 + 1, c0:c0 + LAY['swatchWidth']] = mm
Kc = ST['K']['cols'][1] + 1; kr = slice(ST['K']['rows'][0], ST['K']['rows'][1] + 1)
for arr in (A, R, M, AO, CPX, RPX): arr[kr, Kc:] = arr[kr, Kc - 1:Kc]                          # K region: extend its last column into the unused right part
Hh[kr, Kc:] = 0
swEnd = max(LAY['swatches'].values()) + LAY['swatchWidth']
for arr in (A, R, M): arr[sr0:sr1 + 1, swEnd:] = arr[sr0:sr1 + 1, swEnd - 1:swEnd]               # unused swatch-row tail repeats the last swatch
# ---------------- padding rows between regions: extend the nearest region row (no bleed at mips) ----------------
used = np.zeros(N, bool)
for k, v in ST.items():
    if k != 'K': used[v['rows'][0]:v['rows'][1] + 1] = True
used[ST['K']['rows'][0]:ST['K']['rows'][1] + 1] = True; used[sr0:sr1 + 1] = True
for rr in np.nonzero(~used)[0]:
    up = rr - 1
    while up >= 0 and not used[up]: up -= 1
    dn = rr + 1
    while dn < N and not used[dn]: dn += 1
    src = up if (up >= 0 and (dn >= N or rr - up <= dn - rr)) else dn
    for arr in (A, R, M, AO, CPX, RPX): arr[rr] = arr[src]
    Hh[rr] = Hh[src]
# ---------------- encode ----------------
srgb = lambda l: np.where(l <= .0031308, l * 12.92, 1.055 * np.power(np.clip(l, 0, None), 1 / 2.4) - .055)
BC = np.clip(np.rint(srgb(np.clip(A, 0, 1)) * 255), 0, 255).astype(np.uint8)
gx = (np.roll(Hh, -1, 1) - np.roll(Hh, 1, 1)) / (2 * CPX); gy = (np.roll(Hh, -1, 0) - np.roll(Hh, 1, 0)) / (2 * RPX)
nx, ny = -gx, -gy; nz = np.ones_like(nx); ln_ = np.sqrt(nx * nx + ny * ny + nz * nz); Nn = np.dstack([nx / ln_, ny / ln_, nz / ln_])
NM = np.clip(np.rint((Nn * 0.5 + 0.5) * 255), 0, 255).astype(np.uint8)
ORM = np.dstack([np.clip(AO, 0, 1), np.clip(R, 0.05, 1), np.clip(M, 0, 1)]); ORM = np.clip(np.rint(ORM * 255), 0, 255).astype(np.uint8)
names = {'BC': 'T_W08_HavenWall_BC.png', 'N': 'T_W08_HavenWall_N.png', 'ORM': 'T_W08_HavenWall_ORM.png'}
for k, im in (('BC', BC), ('N', NM), ('ORM', ORM)): Image.fromarray(im).save(os.path.join(OUT, names[k]))
mb = sum(N * N * b for b in (0.5, 1.0, 0.5)) * 4 / 3 / 2 ** 20                                   # BC sRGB = DXT1 0.5 B/px, N = BC5 1 B/px, ORM Masks = DXT1 0.5 B/px, + mips
rep = {'schema': 'h8-tex/1', 'size': N, 'files': names, 'encoding': {'BC': 'sRGB, from linear manifest colours (encoded once)', 'N': 'DirectX tangent space (+X = +U, +Y = image down), 8-bit; import as BC5 normal', 'ORM': 'linear R AO, G roughness, B metallic'},
       'approxGpuMiBWithMips': round(mb, 2), 'medianSrgb': {k: np.median(BC[v['rows'][0]:v['rows'][1] + 1].reshape(-1, 3), 0).astype(int).tolist() for k, v in ST.items() if k != 'K'}}
json.dump(rep, open(os.path.join(OUT, 'tex-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1)
print('TEX', json.dumps(rep['medianSrgb']), 'MiB', rep['approxGpuMiBWithMips'])
