# ART-WORLD-14 candidate-surface-p2 (Claude, MAIN577 E577-01, attempt 2 of 2): texture-only repair of the natural-rock set T_W14_RockFace (same names, 2048, 40 m tile,
# 51.2 px/m) for the frozen candidate-surface-p1 mesh (FBX, UV0, cut faces, MIs unchanged). Review: normal 720 / 1080 views showed a whole-surface mosaic of small sharp folds.
# Cause found in the p1 s5_texture.py: every Voronoi block (~11 m and ~4.5 m) carried its own tilted plane in the height field, and two dense 7.4 m joint sets were cut
# as grooves; at the near-exterior density (~2-3 px/m) the 4.5 m blocks become ~10 px facets with a crease at every edge (the "crumpled foil" seen in the captures).
# p2: no per-block tilt at all. Height = broad periodic undulation (~20 m / ~10 m, +-0.5 m), ONE major joint family (17.9 m, 70 % present, 0.7 m groove, darker in albedo), a sparse shallow
# secondary set (7.4 m, 35 % present), faint strata relief and very faint grain; normal strength x0.8. Albedo: only the large ~11 m tone patches, blurred to 3 m, strata,
# 13 m mottling, joints slightly darker; mean renormalised to the replaced T_W13 island. AO only in the major joints (>= 0.7). No shadow baked. BC sRGB, N DirectX, ORM linear.
# Also writes fold-metrics.json: share of neighbour normal pairs > 8 deg after box-downsampling p1 and p2 N maps to screen-like densities.
# Usage: python s6_texture.py <out dir> <p1 textures dir>
import sys, os, json, math
import numpy as np
from PIL import Image
OUT, P1 = sys.argv[1:3]; os.makedirs(OUT, exist_ok=True); N = 2048; TILE_M = 40.0; px_m = N / TILE_M
y, x = np.mgrid[0:N, 0:N].astype(np.float32) / N
def pnoise(res, oct_, seed, pers=0.5):                                                    # periodic value noise (as p1)
    r = np.random.default_rng(seed); out = np.zeros((N, N), np.float32); amp, tot = 1.0, 0.0
    for o in range(oct_):
        g = res * 2 ** o; L = r.random((g, g)).astype(np.float32); fx, fy = x * g, y * g; ix, iy = np.floor(fx).astype(int), np.floor(fy).astype(int); tx, ty = fx - ix, fy - iy
        tx, ty = (1 - np.cos(tx * np.pi)) / 2, (1 - np.cos(ty * np.pi)) / 2; a, b = L[iy % g, ix % g], L[iy % g, (ix + 1) % g]; c, d = L[(iy + 1) % g, ix % g], L[(iy + 1) % g, (ix + 1) % g]
        out += amp * ((a * (1 - tx) + b * tx) * (1 - ty) + (c * (1 - tx) + d * tx) * ty); tot += amp; amp *= pers
    return out / tot
BED = 0.38; cu, su = math.cos(BED), math.sin(BED)
def voronoi_id(n, stretch, seed):                                                         # cell id only (tone patches), all 9 periodic images
    r = np.random.default_rng(seed); S = r.random((n, 2)).astype(np.float32); F1 = np.full((N, N), 9.0, np.float32); ID = np.zeros((N, N), np.int32)
    wx = 0.012 * (pnoise(4, 3, seed + 1) - 0.5); wy = 0.012 * (pnoise(4, 3, seed + 2) - 0.5)
    for i, (sx, sy), (ox, oy) in ((i, s, (p, q)) for i, s in enumerate(S) for p in (-1, 0, 1) for q in (-1, 0, 1)):
        dx = (x + wx - sx + 0.5) % 1.0 - 0.5 + ox; dy = (y + wy - sy + 0.5) % 1.0 - 0.5 + oy; a = dx * cu + dy * su; b = -dx * su + dy * cu; d = np.sqrt((a / stretch) ** 2 + b ** 2)
        m1 = d < F1; F1 = np.where(m1, d, F1); ID = np.where(m1, i, ID)
    return ID
def jset(k, warp_amp, seed, width_m, chamfer_m, keep):                                     # (as p1) parallel joints on an integer wave vector, interrupted
    ph = k[0] * x + k[1] * y + warp_amp * (pnoise(3, 3, seed) - 0.5); sp = TILE_M / math.hypot(*k); e = np.abs(ph - np.round(ph)) * sp
    m = np.clip((pnoise(4, 2, seed + 7) - (1 - keep)) / 0.12, 0, 1)
    return np.clip(1 - e / (width_m / 2), 0, 1) * m, np.clip(1 - e / chamfer_m, 0, 1) * m, sp
gc, cc_, spC = jset((1, -2), 0.12, 85, 0.70, 1.2, 0.70)                                     # major family (kept from p1, seed 85); 0.7 m: a line at ~2 px/m
ga, ca, spA = jset((2, 5), 0.25, 81, 0.25, 0.5, 0.35)                                       # sparse shallow secondary set (p1 had 62 % present + a third set)
IDa = voronoi_id(14, 1.7, 11); tone_a = np.random.default_rng(31).normal(0, 0.05, 14)
warp = 0.30 * (pnoise(3, 3, 41) - 0.5); phase = -3 * x + 8 * y + warp
band = np.sin(2 * np.pi * phase) * 0.5 + 0.5; ltone = 0.03 * np.sin(2 * np.pi * (2 * phase) + 4 * (pnoise(2, 2, 43) - 0.5))
grain = pnoise(64, 4, 51) - 0.5; mott = pnoise(3, 3, 61) - 0.5
UND = 0.9 * (pnoise(2, 3, 91) - 0.5) + 0.4 * (pnoise(4, 2, 93) - 0.5)                     # metres: broad, coherent faces (no per-block planes)
H = UND - 0.12 * gc - 0.06 * cc_ ** 2 - 0.04 * ga - 0.02 * ca ** 2 + 0.025 * band + 0.008 * grain; H -= H.mean()
fq = np.fft.fftfreq(N); G2 = np.exp(-2 * (np.pi * 160.0) ** 2 * (fq[:, None] ** 2 + fq[None, :] ** 2))
TONE = np.real(np.fft.ifft2(np.fft.fft2(tone_a[IDa].astype(np.float32)) * G2)).astype(np.float32)          # 3 m blur: patches, never polygons
lum = 1.0 + TONE + ltone + 0.08 * (band - 0.5) + 0.15 * mott + 0.03 * grain - 0.28 * gc - 0.05 * cc_ ** 2 - 0.07 * ga; lum /= lum.mean()
target = np.array([0.3352, 0.3024, 0.2591], np.float32); warm = 0.03 * (pnoise(5, 2, 71) - 0.5)
BC = np.stack([target[0] * lum * (1 + warm), target[1] * lum, target[2] * lum * (1 - warm)], -1); BC = np.clip(BC, 0.02, 0.8)
srgb = np.where(BC <= 0.0031308, BC * 12.92, 1.055 * np.power(BC, 1 / 2.4) - 0.055)
NS = 0.8; dhu = (np.roll(H, -1, 1) - np.roll(H, 1, 1)) / 2 * px_m * NS; dhr = (np.roll(H, -1, 0) - np.roll(H, 1, 0)) / 2 * px_m * NS
n = np.stack([-dhu, -dhr, np.ones_like(H)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)                 # DirectX green = -dh/dv (as p1)
def blur(a, k):
    for _ in range(k): a = (a + np.roll(a, 1, 0) + np.roll(a, -1, 0) + np.roll(a, 1, 1) + np.roll(a, -1, 1)) / 5
    return a
cav = np.clip(blur(H.copy(), 16) - H, 0, None); ao = np.clip(1 - 1.8 * cav, 0.7, 1.0)
rough = np.clip(0.80 + 0.07 * gc + 0.03 * ga + 0.03 * grain - 0.03 * (band - 0.5), 0.70, 0.93)
q8 = lambda a: np.clip(np.round(a * 255), 0, 255).astype(np.uint8)
Image.fromarray(q8(srgb)).save(os.path.join(OUT, 'T_W14_RockFace_BC.png')); Image.fromarray(q8(n * 0.5 + 0.5)).save(os.path.join(OUT, 'T_W14_RockFace_N.png'))
Image.fromarray(q8(np.stack([ao, rough, np.zeros_like(ao)], -1))).save(os.path.join(OUT, 'T_W14_RockFace_ORM.png'))
# ---------------------------------------------------------------- fold metric: p1 vs p2 normal maps at screen-like densities
def folds(path, size):
    a = np.asarray(Image.open(path).convert('RGB'), np.float32) / 255 * 2 - 1; k = N // size; a = a.reshape(size, k, size, k, 3).mean((1, 3)); a /= np.linalg.norm(a, axis=-1, keepdims=True)
    d1 = np.degrees(np.arccos(np.clip((a * np.roll(a, 1, 0)).sum(-1), -1, 1))); d2 = np.degrees(np.arccos(np.clip((a * np.roll(a, 1, 1)).sum(-1), -1, 1)))
    d = np.concatenate([d1.ravel(), d2.ravel()]); tilt = np.degrees(np.arccos(np.clip(a[..., 2], -1, 1)))
    return {'pxPerMetre': round(size / TILE_M, 2), 'neighbourPairsOver8deg': round(float((d > 8).mean()), 4), 'neighbourPairsOver15deg': round(float((d > 15).mean()), 4), 'meanNeighbourDeg': round(float(d.mean()), 2), 'meanTiltDeg': round(float(tilt.mean()), 2)}
FM = {'rule': 'N map box-downsampled to the given size (screen-like texel density), renormalised; angle between neighbouring texel normals',
      'p1': {str(s): folds(os.path.join(P1, 'T_W14_RockFace_N.png'), s) for s in (128, 512)}, 'p2': {str(s): folds(os.path.join(OUT, 'T_W14_RockFace_N.png'), s) for s in (128, 512)}}
json.dump(FM, open(os.path.join(OUT, 'fold-metrics.json'), 'w', encoding='utf-8', newline='\n'), indent=1)
seam = {k: float(np.abs(a[:, 0].astype(float) - a[:, -1].astype(float)).mean() / max(1e-6, np.abs(np.diff(a.astype(float), axis=1)).mean())) for k, a in (('height', H), ('lum', lum))}
mips = lambda bpp: int(sum((N >> k) ** 2 for k in range(12)) * bpp)
rep = {'set': 'T_W14_RockFace (p2, same names / size / tile as p1)', 'size': [N, N], 'tileMetres': TILE_M, 'pxPerMetre': px_m,
       'layers': {'undulationM': [20, 10], 'undulationAmplitudeM': 0.65, 'jointSetsSpacingM': [round(spC, 1), round(spA, 1)], 'jointPresentShare': [0.70, 0.35], 'jointWidthM': [0.70, 0.25],
                  'perBlockTilt': 'removed (p1 had ~11 m and ~4.5 m tilted blocks)', 'toneBlurM': 3.1, 'normalStrength': NS},
       'stats': {'bcMeanLinear': BC.reshape(-1, 3).mean(0).round(4).tolist(), 'targetMeanLinear': target.tolist(), 'aoMin': round(float(ao.min()), 3), 'roughRange': [round(float(rough.min()), 3), round(float(rough.max()), 3)],
                 'p95NormalTiltDeg': round(float(np.degrees(np.arccos(np.percentile(n[..., 2], 5)))), 1)},
       'wrapSeamRatio': {k: round(v_, 3) for k, v_ in seam.items()}, 'memoryBytesWithMips': {'BC1': mips(0.5), 'BC5': mips(1.0), 'Masks BC1': mips(0.5), 'total': mips(0.5) * 2 + mips(1.0), 'deltaVsP1': 0},
       'foldMetrics': FM}
json.dump(rep, open(os.path.join(OUT, 'texture-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('S6_TEXTURE', json.dumps(rep['stats']), rep['wrapSeamRatio']); print(json.dumps(FM, indent=1))
