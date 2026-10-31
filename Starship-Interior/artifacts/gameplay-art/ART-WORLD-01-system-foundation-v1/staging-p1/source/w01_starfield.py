# ART-WORLD-01-P0 (Claude): the distant star-field direction layer. A deterministic catalogue (seeded) of naked-eye-like stars down to
# V 6.5 plus a faint galactic band (a great circle whose pole is fixed in system space), written as data (direction in system axes,
# magnitude, linear colour) and as an equirect preview texture (system +Y up, longitude from +X toward -Z, same convention as the body maps).
# Stars sit at infinity: their screen position depends on camera attitude only, never on position - no parallax, no speed streaks.
# Usage: python w01_starfield.py <work dir>
import sys, os, json, math
import numpy as np
from PIL import Image
WORK = sys.argv[1]
SEED, N_FIELD, N_BAND, MAG_MIN, MAG_MAX = 2531, 7200, 2400, -1.2, 6.5
BAND_POLE = np.array([0.28, 0.55, 0.787]); BAND_POLE /= np.linalg.norm(BAND_POLE)   # galactic pole in system axes (tilted to the plane)
BAND_SIGMA_DEG = 9.0


def bb_rgb(t):
    """approximate linear sRGB of a blackbody (normalised to max 1) - Tanner Helland fit, then linearised"""
    t = t / 100.0
    r = np.where(t <= 66, 255.0, 329.698727446 * np.power(np.maximum(t - 60, 1e-6), -0.1332047592))
    g = np.where(t <= 66, 99.4708025861 * np.log(t) - 161.1195681661, 288.1221695283 * np.power(np.maximum(t - 60, 1e-6), -0.0755148492))
    b = np.where(t >= 66, 255.0, np.where(t <= 19, 0.0, 138.5177312231 * np.log(np.maximum(t - 10, 1e-6)) - 305.0447927307))
    c = np.clip(np.stack([r, g, b], -1) / 255.0, 0, 1)
    lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return lin / lin.max(-1, keepdims=True)


def mags(rng, n):
    """N(<m) proportional to 10^(0.5 m) between MAG_MIN and MAG_MAX (inverse CDF)"""
    u = rng.random(n); a, b = 10 ** (0.5 * MAG_MIN), 10 ** (0.5 * MAG_MAX)
    return 2.0 * np.log10(a + u * (b - a))


rng = np.random.default_rng(SEED)
d1 = rng.normal(size=(N_FIELD, 3)); d1 /= np.linalg.norm(d1, axis=1, keepdims=True)
e1 = np.cross(BAND_POLE, [1.0, 0, 0]); e1 /= np.linalg.norm(e1); e2 = np.cross(BAND_POLE, e1)
th = rng.random(N_BAND) * 2 * np.pi; lat = np.radians(rng.normal(scale=BAND_SIGMA_DEG, size=N_BAND))
d2 = (np.cos(lat)[:, None] * (np.cos(th)[:, None] * e1 + np.sin(th)[:, None] * e2) + np.sin(lat)[:, None] * BAND_POLE)
d = np.concatenate([d1, d2]); m = np.concatenate([mags(rng, N_FIELD), np.clip(mags(rng, N_BAND) + 1.0, None, MAG_MAX)])
temp = np.clip(rng.lognormal(mean=math.log(5600), sigma=0.32, size=len(d)), 2800, 14000)
col = bb_rgb(temp)
order = np.argsort(m); d, m, temp, col = d[order], m[order], temp[order], col[order]
os.makedirs(os.path.join(WORK, 'data'), exist_ok=True); os.makedirs(os.path.join(WORK, 'textures'), exist_ok=True)
json.dump({'schema': 'world01-starfield/1', 'seed': SEED, 'axes': 'system (metres space, +Y up); directions are unit vectors at infinity',
           'magnitudes': [MAG_MIN, MAG_MAX], 'galacticPole': BAND_POLE.round(6).tolist(), 'bandSigmaDeg': BAND_SIGMA_DEG,
           'rendering': 'attitude only: screen position = camera rotation applied to the direction; no translation, no speed stretching in ordinary flight',
           'flux': 'relative flux = 10^(-0.4 m); preview exposure maps m = 1 to sprite peak 1.0',
           'stars': [{'d': [round(float(x), 6) for x in d[i]], 'm': round(float(m[i]), 3), 'tK': int(temp[i]), 'rgb': [round(float(x), 4) for x in col[i]]}
                     for i in range(len(d))]},
          open(os.path.join(WORK, 'data', 'starfield-catalog.json'), 'w', encoding='utf-8'), separators=(',', ':'))
# ---------------------------------------------------------------- equirect preview (4096 x 2048, sRGB): stars as small gaussians + band glow
W, H = 4096, 2048
img = np.zeros((H, W, 3))
lon = np.arctan2(-d[:, 2], d[:, 0]); la = np.arcsin(np.clip(d[:, 1], -1, 1))
px = (lon + np.pi) / (2 * np.pi) * W; py = (np.pi / 2 - la) / np.pi * H
flux = 10 ** (-0.4 * (m - 1.0))
for x, y, f, c, lat_ in zip(px, py, flux, col, la):
    s = 0.6 + 0.35 * min(3.0, f ** 0.25); sx = s / max(0.08, math.cos(lat_))
    x0, x1 = int(x - 3 * sx - 1), int(x + 3 * sx + 2); y0, y1 = int(y - 3 * s - 1), int(y + 3 * s + 2)
    yy, xx = np.mgrid[max(0, y0):min(H, y1), x0:x1]
    g = np.exp(-0.5 * (((xx + 0.5 - x) / sx) ** 2 + ((yy + 0.5 - y) / s) ** 2)) * f * 0.9
    img[yy, xx % W] += g[..., None] * c
dirs_lon = (np.arange(W) + 0.5) / W * 2 * np.pi - np.pi; dirs_lat = np.pi / 2 - (np.arange(H) + 0.5) / H * np.pi
LO, LA = np.meshgrid(dirs_lon, dirs_lat); P = np.stack([np.cos(LA) * np.cos(LO), np.sin(LA), -np.cos(LA) * np.sin(LO)], -1)
bl = np.degrees(np.arcsin(np.clip(P @ BAND_POLE, -1, 1)))
glow = 0.010 * np.exp(-0.5 * (bl / (BAND_SIGMA_DEG * 1.2)) ** 2)
img += glow[..., None] * np.array([0.85, 0.88, 1.0]) + np.array([0.0012, 0.0014, 0.0022])
srgb = np.where(img <= 0.0031308, img * 12.92, 1.055 * np.power(np.clip(img, 0.0031308, None), 1 / 2.4) - 0.055)
Image.fromarray((np.clip(srgb, 0, 1) * 255 + 0.5).astype(np.uint8)).save(os.path.join(WORK, 'textures', 'T_W01_StarField_equirect.png'), optimize=True)
print('W01_STARFIELD', len(d), 'brightest', round(float(m[0]), 2), flush=True)
