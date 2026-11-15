# ART-WORLD-08 candidate-floor-p0 (Claude, MAIN556 backup): the 1024 tileable floor page - T_W08_HavenFloor_BC (sRGB) + T_W08_HavenFloor_ORM (linear
# R AO, G roughness, B metallic 0). One tile = 900 cm = 3 x 3 load slabs of 300 cm. Layers: slab surface (installed wmat_0012 linear colour, per-slab
# tone +-3 %, roughness 0.86 +- 0.03), broad periodic traffic polish (lower roughness, slightly lighter, 1-4 cycles per tile), very soft 60-150 cm
# mottle (+-1.2 %), and the seams: 2 cm darker / rougher core with a 1.2 cm lighter worn arris either side. No fine grain, no baked light, no
# lines or markings (the painted-line actors stay on top). Periodic in both axes by construction (integer frequencies). Usage: python f8_tex.py <out>
import sys, os, json
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
LAY = json.load(open(os.path.join(HERE, 'f8_layout.json'), encoding='utf-8')); N = LAY['page']; T = float(LAY['tileCm']); S = float(LAY['slabCm']); SE = LAY['seam']; SL = LAY['slab']
px = T / N; c = (np.arange(N) + .5) * px; U, V = np.meshgrid(c, T - c)                                   # U: along u (cols), V: along v (rows top-down -> v = 1 - row / N)
def periodic(freqs, seed):
    r = np.random.default_rng(seed); f = np.zeros((N, N))
    for kx, ky in freqs: a = r.uniform(.5, 1.0) / np.hypot(kx, ky); ph = r.uniform(0, 2 * np.pi); f += a * np.cos(2 * np.pi * (kx * U + ky * V) / T + ph)
    return f / np.abs(f).max()
low = [(kx, ky) for kx in range(-4, 5) for ky in range(0, 5) if (kx, ky) != (0, 0) and np.hypot(kx, ky) <= 4.2 and not (ky == 0 and kx < 0)]
mid = [(kx, ky) for kx in range(-15, 16) for ky in range(0, 16) if 6 <= np.hypot(kx, ky) <= 15 and not (ky == 0 and kx < 0)]
wear = np.clip(periodic(low, 11), 0, None) ** 1.5; mott = periodic(mid, 12)
sid = (np.floor(U / S).astype(int) % 3) * 3 + (np.floor(V / S).astype(int) % 3); r = np.random.default_rng(556)
stone = 1 + SL['toneSpread'] * r.uniform(-1, 1, 9); srough = SL['roughBase'] + SL['roughSpread'] * r.uniform(-1, 1, 9)
base = np.array(LAY['colourLinear']['wmat_0012'])
tone = stone[sid] * (1 + SL['wearTone'] * wear) * (1 + SL['mottleTone'] * mott); rough = srough[sid] + SL['wearRough'] * wear
dU = np.abs(((U + S / 2) % S) - S / 2); dV = np.abs(((V + S / 2) % S) - S / 2); d = np.minimum(dU, dV)
cov = lambda edge: np.clip((edge - d) / px + .5, 0, 1)                                                   # antialiased coverage of d < edge
core = cov(SE['coreCm'] / 2); arris = cov(SE['coreCm'] / 2 + SE['edgeCm']) - core
tone = tone * (1 - core + core * SE['coreTone']) * (1 + arris * (SE['edgeTone'] - 1)); rough = rough * (1 - core) + core * SE['coreRoughness'] - 0.03 * arris; ao = 1 - core * (1 - SE['coreAO'])
A = base[None, None, :] * tone[..., None]
srgb = lambda l: np.where(l <= .0031308, l * 12.92, 1.055 * np.power(np.clip(l, 0, None), 1 / 2.4) - .055)
BC = np.clip(np.rint(srgb(np.clip(A, 0, 1)) * 255), 0, 255).astype(np.uint8); ORM = np.clip(np.rint(np.dstack([ao, np.clip(rough, .05, 1), np.zeros_like(ao)]) * 255), 0, 255).astype(np.uint8)
names = {'BC': 'T_W08_HavenFloor_BC.png', 'ORM': 'T_W08_HavenFloor_ORM.png'}
Image.fromarray(BC).save(os.path.join(OUT, names['BC'])); Image.fromarray(ORM).save(os.path.join(OUT, names['ORM']))
tile_err = {k: int(np.abs(im[:, :1].astype(int) - im[:, -1:].astype(int)).max()) for k, im in (('BC', BC), ('ORM', ORM))}
rep = {'schema': 'f8-tex/1', 'size': N, 'tileCm': T, 'cmPerPx': round(px, 4), 'files': names, 'encoding': {'BC': 'sRGB from the linear manifest colour (encoded once); import sRGB on, Default (DXT1)', 'ORM': 'linear R AO, G roughness, B metallic 0; import sRGB off, Masks (DXT1)'},
       'approxGpuMiBWithMips': round(N * N * (0.5 + 0.5) * 4 / 3 / 2 ** 20, 2), 'medianSrgb': np.median(BC.reshape(-1, 3), 0).astype(int).tolist(), 'roughness': {'median': round(float(np.median(rough)), 3), 'p5': round(float(np.percentile(rough, 5)), 3), 'p95': round(float(np.percentile(rough, 95)), 3)},
       'edgeWrapMaxStep': tile_err, 'normal': 'none - the private MI keeps the installed FlatNormal'}
json.dump(rep, open(os.path.join(OUT, 'tex-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1)
print('FTEX', json.dumps(rep))
