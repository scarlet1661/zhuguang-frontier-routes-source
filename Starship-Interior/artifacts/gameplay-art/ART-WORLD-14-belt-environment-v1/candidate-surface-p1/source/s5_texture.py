# ART-WORLD-14 candidate-surface-p1 (Claude, MAIN577 main): the one new tileable texture set for the natural slot (MI_W14_RockFace), 2048 x 2048, one tile = 40 m
# of rock face (51.2 px/m). Reuse checked first: T_W04_Rock is the installed CUT-face texture (using it would erase the natural / cut distinction) and the
# T_W13_BeltRock page is a non-tiling atlas (the 624 x 312 px island that MAIN577 replaces), so a new set is made procedurally, periodic on the torus:
#   block faces: two anisotropic Voronoi sets (~11 m / ~4.5 m) give each block its own tone and a softened tilted face (no grooves on their edges);
#   joints: three periodic families of roughly parallel fractures (7.4 m, 7.4 m at ~70 deg, sparse 17.9 m major) that terminate along their length; bedding: warped strata on an integer wave vector (~4.7 m), light / dark; grain: low-amplitude
#   periodic fbm at 0.15-1.2 m (never the main signal). Height -> DirectX normal (green = -dh/dv), ORM = (cavity AO 0.6-1, roughness 0.70-0.93, metal 0).
# No lighting or shadow is baked: AO only darkens the joint grooves and never goes below 0.6. BC is sRGB, N and ORM linear.
# Usage: python s5_texture.py <out dir>
import sys, os, json, math
import numpy as np
from PIL import Image
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True); N = 2048; TILE_M = 40.0; rng = np.random.default_rng(5771)
y, x = np.mgrid[0:N, 0:N].astype(np.float32) / N                                           # torus coordinates in [0, 1)
def pnoise(res, oct_, seed, pers=0.5):                                                    # periodic value noise via random lattice + cosine interpolation (wraps)
    r = np.random.default_rng(seed); out = np.zeros((N, N), np.float32); amp, tot = 1.0, 0.0
    for o in range(oct_):
        g = res * 2 ** o; L = r.random((g, g)).astype(np.float32); fx, fy = x * g, y * g; ix, iy = np.floor(fx).astype(int), np.floor(fy).astype(int); tx, ty = fx - ix, fy - iy
        tx, ty = (1 - np.cos(tx * np.pi)) / 2, (1 - np.cos(ty * np.pi)) / 2; a, b = L[iy % g, ix % g], L[iy % g, (ix + 1) % g]; c, d = L[(iy + 1) % g, ix % g], L[(iy + 1) % g, (ix + 1) % g]
        out += amp * ((a * (1 - tx) + b * tx) * (1 - ty) + (c * (1 - tx) + d * tx) * ty); tot += amp; amp *= pers
    return out / tot
BED = 0.38                                                                                  # bedding direction (rad) in the tile
cu, su = math.cos(BED), math.sin(BED)
def voronoi(n, stretch, seed):
    r = np.random.default_rng(seed); S = r.random((n, 2)).astype(np.float32); F1 = np.full((N, N), 9.0, np.float32); F2 = F1.copy(); ID = np.zeros((N, N), np.int32); DX = np.zeros((N, N), np.float32); DY = DX.copy()
    wx = 0.012 * (pnoise(4, 3, seed + 1) - 0.5); wy = 0.012 * (pnoise(4, 3, seed + 2) - 0.5)                        # slightly wavy joints
    for i, (sx, sy), (ox, oy) in ((i, s, (p, q)) for i, s in enumerate(S) for p in (-1, 0, 1) for q in (-1, 0, 1)):
        dx = (x + wx - sx + 0.5) % 1.0 - 0.5 + ox; dy = (y + wy - sy + 0.5) % 1.0 - 0.5 + oy                          # all 9 periodic images: under the rotated
        a = dx * cu + dy * su; b = -dx * su + dy * cu; d = np.sqrt((a / stretch) ** 2 + b ** 2)   # anisotropic metric the per-axis nearest image is not always nearest
        m1 = d < F1; F2 = np.where(m1, F1, np.minimum(F2, d)); F1 = np.where(m1, d, F1); ID = np.where(m1, i, ID); DX = np.where(m1, dx, DX); DY = np.where(m1, dy, DY)
    return F1, F2, ID, S, DX, DY
F1a, F2a, IDa, Sa, DXa, DYa = voronoi(14, 1.7, 11)                                                   # ~11 m blocks
F1b, F2b, IDb, Sb, DXb, DYb = voronoi(80, 1.7, 23)                                                   # ~4.5 m blocks
px_m = N / TILE_M
def joint(F1, F2, width_m, chamfer_m):                                                     # groove depth profile across a joint (0 = block face, 1 = joint centre)
    e = (F2 - F1) * N / 2.0 / px_m                                                          # ~distance to the joint in metres (half the F2-F1 gap)
    g = np.clip(1 - e / (width_m / 2), 0, 1); c = np.clip(1 - e / chamfer_m, 0, 1); return g, c
def jset(k, warp_amp, seed, width_m, chamfer_m, keep):                                     # a family of parallel joints on an integer wave vector, interrupted
    ph = k[0] * x + k[1] * y + warp_amp * (pnoise(3, 3, seed) - 0.5); sp = TILE_M / math.hypot(*k); e = np.abs(ph - np.round(ph)) * sp   # metres to the nearest joint
    m = np.clip((pnoise(4, 2, seed + 7) - (1 - keep)) / 0.12, 0, 1)                            # joints terminate: only ~keep of each line exists
    return np.clip(1 - e / (width_m / 2), 0, 1) * m, np.clip(1 - e / chamfer_m, 0, 1) * m, sp
ga, ca, spA = jset((2, 5), 0.25, 81, 0.35, 0.9, 0.62); gb, cb, spB = jset((-5, 2), 0.25, 83, 0.30, 0.8, 0.55); gc, cc_, spC = jset((1, -2), 0.12, 85, 0.55, 1.6, 0.75)
# per-block tone / tilt
ra = np.random.default_rng(31); tone_a = ra.normal(0, 0.08, len(Sa)); tilt_a = ra.normal(0, 0.10, (len(Sa), 2))
rb = np.random.default_rng(37); tone_b = rb.normal(0, 0.035, len(Sb)); tilt_b = rb.normal(0, 0.05, (len(Sb), 2))
def tilt(ID, DX, DY, T):                                                                    # planar face per block, from the winning seed's own periodic offset (no wrap fold)
    return (T[ID, 0] * DX + T[ID, 1] * DY) * TILE_M
# bedding strata: integer wave vector (-3, 8) per tile (periodic; ~21 deg, 8.5 bands, 4.7 m), warped, a second harmonic varies the band thickness
warp = 0.30 * (pnoise(3, 3, 41) - 0.5); phase = -3 * x + 8 * y + warp
band = np.sin(2 * np.pi * phase) * 0.5 + 0.5; ltone = 0.05 * np.sin(2 * np.pi * (2 * phase) + 4 * (pnoise(2, 2, 43) - 0.5))
grain = pnoise(64, 4, 51) - 0.5                                                            # 0.6 m cells and finer
mott = pnoise(3, 3, 61) - 0.5                                                              # 13 m tonal mottling
# height (metres)
TL = tilt(IDa, DXa, DYa, tilt_a) + 0.4 * tilt(IDb, DXb, DYb, tilt_b)
for _ in range(6): TL = (TL + np.roll(TL, 1, 0) + np.roll(TL, -1, 0) + np.roll(TL, 1, 1) + np.roll(TL, -1, 1)) / 5   # soften the block-to-block steps
H = TL - 0.12 * ga - 0.10 * ca ** 2 - 0.10 * gb - 0.08 * cb ** 2 - 0.20 * gc - 0.16 * cc_ ** 2 + 0.05 * band + 0.02 * grain
H -= H.mean()
# albedo (linear -> sRGB)
base = np.array([0.329, 0.297, 0.254], np.float32)                                          # matched to the mean of the replaced T_W13 RockMain island (linear 0.335 / 0.302 / 0.259):
                                                                                            # the change must come from structure, not from a darker average
TONE = tone_a[IDa] + 0.5 * tone_b[IDb]
fq = np.fft.fftfreq(N); G2 = np.exp(-2 * (np.pi * 60.0) ** 2 * (fq[:, None] ** 2 + fq[None, :] ** 2)); TONE = np.real(np.fft.ifft2(np.fft.fft2(TONE) * G2)).astype(np.float32)   # periodic Gaussian, sigma 60 px (1.2 m): weathering patches, no hard cell edges
lum = 1.0 + TONE + ltone + 0.10 * (band - 0.5) + 0.18 * mott + 0.05 * grain - 0.14 * ga - 0.12 * gb - 0.25 * gc - 0.04 * (ca ** 2 + cb ** 2) - 0.08 * cc_ ** 2
warm = 0.03 * (pnoise(5, 2, 71) - 0.5) + 0.02 * tone_a[IDa]
BC = np.stack([base[0] * lum * (1 + warm), base[1] * lum, base[2] * lum * (1 - warm)], -1)
BC = np.clip(BC, 0.02, 0.8); srgb = np.where(BC <= 0.0031308, BC * 12.92, 1.055 * np.power(BC, 1 / 2.4) - 0.055)
# normal (DirectX): metres per pixel = 1/px_m
dhu = (np.roll(H, -1, 1) - np.roll(H, 1, 1)) / 2 * px_m; dhr = (np.roll(H, -1, 0) - np.roll(H, 1, 0)) / 2 * px_m
n = np.stack([-dhu, -dhr, np.ones_like(H)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)  # (OpenGL G = +dhr since v = -row; DirectX flips it -> -dhr)
# ORM
def blur(a, k):
    for _ in range(k): a = (a + np.roll(a, 1, 0) + np.roll(a, -1, 0) + np.roll(a, 1, 1) + np.roll(a, -1, 1)) / 5
    return a
cav = np.clip(blur(H.copy(), 12) - H, 0, None); ao = np.clip(1 - 2.2 * cav, 0.6, 1.0)
rough = np.clip(0.80 + 0.06 * (ga + gb) + 0.08 * gc + 0.04 * grain - 0.04 * (band - 0.5), 0.70, 0.93)
ORM = np.stack([ao, rough, np.zeros_like(ao)], -1)
q8 = lambda a: np.clip(np.round(a * 255), 0, 255).astype(np.uint8)
Image.fromarray(q8(srgb)).save(os.path.join(OUT, 'T_W14_RockFace_BC.png')); Image.fromarray(q8(n * 0.5 + 0.5)).save(os.path.join(OUT, 'T_W14_RockFace_N.png')); Image.fromarray(q8(ORM)).save(os.path.join(OUT, 'T_W14_RockFace_ORM.png'))
seam = {k: float(np.abs(a[:, 0].astype(float) - a[:, -1].astype(float)).mean() / max(1e-6, np.abs(np.diff(a.astype(float), axis=1)).mean())) for k, a in (('height', H), ('lum', lum))}
mips = lambda bpp: int(sum((N >> k) ** 2 for k in range(12)) * bpp)
rep = {'set': 'T_W14_RockFace', 'size': [N, N], 'tileMetres': TILE_M, 'pxPerMetre': px_m, 'layers': {'blockFacesM': [round(TILE_M / math.sqrt(14), 1), round(TILE_M / math.sqrt(80), 1)], 'jointSetsSpacingM': [round(spA, 1), round(spB, 1), round(spC, 1)],
       'jointWidthM': [0.35, 0.30, 0.55], 'jointPresentShare': [0.62, 0.55, 0.75], 'strataWaveVectorPerTile': [-3, 8], 'strataThicknessM': round(TILE_M / math.hypot(3, 8), 2), 'grainM': '0.15-1.2', 'mottlingM': round(TILE_M / 3, 1)},
       'colourSpace': {'BC': 'sRGB', 'N': 'linear, DirectX (green = -dh/dv)', 'ORM': 'linear (R AO, G roughness, B metallic)'},
       'stats': {'bcMeanLinear': BC.reshape(-1, 3).mean(0).round(4).tolist(), 'replacedIslandMeanLinear': [0.3352, 0.3024, 0.2591], 'aoMin': round(float(ao.min()), 3), 'roughRange': [round(float(rough.min()), 3), round(float(rough.max()), 3)],
                 'maxNormalTiltDeg': round(float(np.degrees(np.arccos(n[..., 2].min()))), 1), 'p95NormalTiltDeg': round(float(np.degrees(np.arccos(np.percentile(n[..., 2], 5)))), 1)},
       'wrapSeamRatio': {k: round(v_, 3) for k, v_ in seam.items()},
       'memoryBytesWithMips': {'BC (BC1 / DXT1, sRGB)': mips(0.5), 'N (BC5)': mips(1.0), 'ORM (Masks, BC1)': mips(0.5), 'total': mips(0.5) * 2 + mips(1.0)},
       'reuseChecked': {'T_W04_Rock': 'installed cut-face texture; would make natural = cut', 'T_W13_BeltRock': 'atlas page, not tileable (the 624 x 312 island MAIN577 replaces)'}}
json.dump(rep, open(os.path.join(OUT, 'texture-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False); print('S5_TEXTURE', json.dumps(rep['stats']), rep['wrapSeamRatio'], rep['memoryBytesWithMips']['total'])
