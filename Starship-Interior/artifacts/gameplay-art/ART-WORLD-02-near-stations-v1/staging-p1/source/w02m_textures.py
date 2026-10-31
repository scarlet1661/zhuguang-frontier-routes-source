# ART-WORLD-02 P1 (Claude): the one shared PBR addition - a seamless hull-panel detail set for the MI_AGP006_HullPanel slot (2048 px =
# one 4 m UV tile, the 006A / 006B box-projection scale). The identified gap: 100 - 600 m hull surfaces of both stations read as flat
# parameter colour at near range. Averages keep the approved parameters (base colour sRGB 188 189 186, roughness 0.55, metallic 0),
# so binding the maps does not change the slot's tone. numpy only, deterministic (seed 262).
#   T_W02_HullPanel_BaseColor.png  sRGB 8-bit RGB
#   T_W02_HullPanel_Normal.png     linear 8-bit RGB, DirectX (+Y down): n = (-dh/dx, -dh/drow, 1); self-test on a dome below
#   T_W02_HullPanel_ORM.png        linear 8-bit RGB: R ambient occlusion, G roughness, B metallic
# Usage: python w02m_textures.py <out dir>
import sys, os, json, hashlib
import numpy as np
from PIL import Image
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
N = 2048; PX_PER_M = N / 4.0; rng = np.random.default_rng(262)
BASE_SRGB, ROUGH = np.array([188, 189, 186]) / 255.0, 0.55


def srgb_to_lin(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def lin_to_srgb(c):
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(np.clip(c, 0, None), 1 / 2.4) - 0.055)


def normal_dx(h, strength):
    """DirectX tangent normal from a periodic height field (rows go down = -V)"""
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2 * strength; dr = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2 * strength
    n = np.stack([-dx, -dr, np.ones_like(h)], -1); return n / np.linalg.norm(n, axis=-1, keepdims=True)


# ---- panel layout: 4 x 4 one-metre cells merged into rectangles, wrapping at the tile edge (seamless)
cells = -np.ones((4, 4), int); rects = []
for r in range(4):
    for c in range(4):
        if cells[r, c] >= 0:
            continue
        w = int(rng.integers(1, 3)); h = int(rng.integers(1, 3))
        while w > 1 and any(cells[r, (c + k) % 4] >= 0 for k in range(w)):
            w -= 1
        while h > 1 and any(cells[(r + k) % 4, (c + j) % 4] >= 0 for k in range(h) for j in range(w)):
            h -= 1
        for k in range(h):
            for j in range(w):
                cells[(r + k) % 4, (c + j) % 4] = len(rects)
        rects.append((r, c, h, w))
yy, xx = np.mgrid[0:N, 0:N].astype(np.float32) / PX_PER_M                         # metres inside the tile
pid = cells[(yy.astype(int)) % 4, (xx.astype(int)) % 4]
groove = np.zeros((N, N), np.float32); hw = 0.012                                    # 2.4 cm seams (half width 1.2 cm)
for k, (r, c, h, w) in enumerate(rects):                                             # distance to the panel's own border (wrapped)
    m = pid == k; fy = (yy[m] - r) % 4; fx = (xx[m] - c) % 4; d = np.minimum.reduce([fy, h - fy, fx, w - fx])
    groove[m] = np.exp(-(d / hw) ** 2)
tilt = np.array([rng.normal(0, 1.0) for _ in rects], np.float32)[pid]               # per-panel offsets (height / tone / roughness)
tone = np.array([rng.normal(0, 0.025) for _ in rects], np.float32)[pid]; rgh = np.array([rng.normal(0, 0.035) for _ in rects], np.float32)[pid]
rivet = np.zeros((N, N), np.float32)                                                  # rivet rows 6 cm inside the long seams
for k, (r, c, h, w) in enumerate(rects):
    for (y0, x0, y1, x1) in (((r + 0.06), c, (r + 0.06), c + w), ((r + h - 0.06), c, (r + h - 0.06), c + w)):
        for t in np.arange(0.1, w, 0.2):
            cy, cx = (y0 % 4) * PX_PER_M, ((x0 + t) % 4) * PX_PER_M; ry = 3.0
            y_, x_ = np.ogrid[-6:7, -6:7]; blob = np.exp(-(x_ * x_ + y_ * y_) / (2 * ry * ry)).astype(np.float32)
            iy = (np.arange(-6, 7) + int(round(cy))) % N; ix = (np.arange(-6, 7) + int(round(cx))) % N
            rivet[np.ix_(iy, ix)] = np.maximum(rivet[np.ix_(iy, ix)], blob)
height = -groove * 1.0 + tilt * 0.04 + rivet * 0.35
nrm = normal_dx(height, 3.0)
ao = 1.0 - 0.55 * groove - 0.08 * np.clip(-tilt, 0, None) * 0.5
lin = srgb_to_lin(BASE_SRGB)[None, None, :] * (1 + tone[..., None]) * (1 - 0.35 * groove[..., None])
lin *= srgb_to_lin(BASE_SRGB) / lin.reshape(-1, 3).mean(0)                           # keep the approved average exactly
rough = ROUGH + rgh + 0.15 * groove; rough += ROUGH - rough.mean()
q8 = lambda a: np.clip(np.round(a * 255), 0, 255).astype(np.uint8)
files = {'T_W02_HullPanel_BaseColor.png': q8(lin_to_srgb(lin)), 'T_W02_HullPanel_Normal.png': q8(nrm * 0.5 + 0.5),
         'T_W02_HullPanel_ORM.png': q8(np.stack([ao, np.clip(rough, 0, 1), np.zeros_like(ao)], -1))}
meta = {'tileMetres': 4.0, 'pixels': N, 'uv': 'UV0 box projection, 4 m per UV unit (006A / 006B)', 'slot': 'MI_AGP006_HullPanel', 'files': {}}
for fn, a in files.items():
    p = os.path.join(OUT, fn); Image.fromarray(a, 'RGB').save(p, optimize=True)
    meta['files'][fn] = {'sha256': hashlib.sha256(open(p, 'rb').read()).hexdigest(), 'size': [N, N], 'channels': 'RGB 8-bit',
                         'colorSpace': 'sRGB' if 'BaseColor' in fn else 'linear',
                         'meaning': {'T_W02_HullPanel_BaseColor.png': 'base colour (mean = MI_AGP006_HullPanel 188 189 186)',
                                     'T_W02_HullPanel_Normal.png': 'tangent normal, DirectX (+Y down), UE default; no flip on import',
                                     'T_W02_HullPanel_ORM.png': 'R AO, G roughness (mean 0.55), B metallic (0)'}[fn]}
# self-tests: seamless (edge rows / columns continue), averages, DirectX sign on a dome (bump top is above the centre row: G < 0.5 there)
b = files['T_W02_HullPanel_BaseColor.png'].astype(float); mean_srgb = b.reshape(-1, 3).mean(0)
yy2, xx2 = np.mgrid[0:64, 0:64]; dome = np.exp(-((yy2 - 32) ** 2 + (xx2 - 32) ** 2) / 120.0).astype(np.float32); nd = normal_dx(dome, 4.0)
meta['selfTest'] = {'seamRowsMaxStep': int(np.abs(files['T_W02_HullPanel_Normal.png'][0].astype(int) - files['T_W02_HullPanel_Normal.png'][-1].astype(int)).max()),
                    'baseColorMeanLinear': [round(float(x), 4) for x in lin.reshape(-1, 3).mean(0)], 'targetLinear': [round(float(x), 4) for x in srgb_to_lin(BASE_SRGB)],
                    'roughnessMean': round(float(rough.mean()), 4), 'domeAboveCentreGreen': round(float(nd[24, 32, 1]), 4), 'domeRightOfCentreRed': round(float(nd[32, 40, 0]), 4),
                    'directXExpect': 'above the dome centre the surface faces up-screen: DirectX green < 0 (OpenGL > 0); right of centre red > 0'}
json.dump(meta, open(os.path.join(OUT, 'textures.json'), 'w', encoding='utf-8'), indent=1)
print('W02M_TEXTURES', json.dumps(meta['selfTest']), flush=True)
