# ART-WORLD-10 candidate-decks-p0 attempt 2 (Claude, MAIN561 backup): the one 1024 deck page T_W10_Deck_BC (sRGB) + T_W10_Deck_ORM (linear AO, roughness,
# metallic 0), tileable in both axes. One tile = 2400 cm = 4 x 4 apron plates of 600 cm. Joints are 20 cm wide (dark core 12 cm + 4 cm worn metal lips) so
# they still cover about a pixel at berth / overview distance; plates vary +-5 % in tone and +-0.05 in roughness; a broad periodic wear field. No markings,
# lines, text or baked light (the pad and its markings are not this piece). Colour from the installed GreyStructure value family, darker apron grey.
# Usage: python d0_tex.py <out dir>
import sys, os, json
import numpy as np
from PIL import Image
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True); N = 1024; T = 2400.0; PL = 600.0; px = T / N
c = (np.arange(N) + .5) * px; U, V = np.meshgrid(c, T - c)
base = np.array([0.30, 0.315, 0.335]); joint = np.array([0.075, 0.08, 0.09]); lip = np.array([0.42, 0.43, 0.45])
r = np.random.default_rng(561); pid = (np.floor(U / PL).astype(int) % 4) * 4 + (np.floor(V / PL).astype(int) % 4); tone = 1 + 0.05 * r.uniform(-1, 1, 16); rough = 0.78 + 0.05 * r.uniform(-1, 1, 16)
def periodic(freqs, seed):
    g = np.random.default_rng(seed); f = np.zeros((N, N))
    for kx, ky in freqs: f += g.uniform(.5, 1) / np.hypot(kx, ky) * np.cos(2 * np.pi * (kx * U + ky * V) / T + g.uniform(0, 6.28))
    return f / np.abs(f).max()
wear = np.clip(periodic([(kx, ky) for kx in range(-3, 4) for ky in range(0, 4) if (kx, ky) != (0, 0) and not (ky == 0 and kx < 0)], 7), 0, None)
dU = np.abs(((U + PL / 2) % PL) - PL / 2); dV = np.abs(((V + PL / 2) % PL) - PL / 2); d = np.minimum(dU, dV)
cov = lambda e: np.clip((e - d) / px + .5, 0, 1); core = cov(6.0); lipm = cov(10.0) - core
A = base[None, None, :] * (tone[pid] * (1 + 0.04 * wear))[..., None]; A = A * (1 - core - lipm)[..., None] + joint * core[..., None] + lip * lipm[..., None]
R = rough[pid] - 0.06 * wear; R = R * (1 - core - lipm) + 0.9 * core + 0.45 * lipm; AO = 1 - 0.3 * core
srgb = lambda l: np.where(l <= .0031308, l * 12.92, 1.055 * np.power(np.clip(l, 0, None), 1 / 2.4) - .055)
BC = np.clip(np.rint(srgb(np.clip(A, 0, 1)) * 255), 0, 255).astype(np.uint8); ORM = np.clip(np.rint(np.dstack([AO, np.clip(R, .05, 1), np.zeros_like(AO)]) * 255), 0, 255).astype(np.uint8)
names = {'BC': 'T_W10_Deck_BC.png', 'ORM': 'T_W10_Deck_ORM.png'}; Image.fromarray(BC).save(os.path.join(OUT, names['BC'])); Image.fromarray(ORM).save(os.path.join(OUT, names['ORM']))
rep = {'schema': 'd0-tex/1', 'attempt': 2, 'size': N, 'tileCm': T, 'plateCm': PL, 'jointCm': {'core': 12, 'lipsEach': 4}, 'files': names, 'approxGpuMiBWithMips': round(N * N * 1.0 * 4 / 3 / 2 ** 20, 2),
       'encoding': {'BC': 'sRGB from linear (encoded once); sRGB on, Default (DXT1)', 'ORM': 'linear R AO, G roughness, B 0; Masks (DXT1)'}, 'medianSrgb': np.median(BC.reshape(-1, 3), 0).astype(int).tolist(),
       'medianLinear': [round(float(x), 3) for x in np.median(A.reshape(-1, 3), 0)], 'wrapMaxStep': {'BC': int(np.abs(BC[:, :1].astype(int) - BC[:, -1:].astype(int)).max()), 'BCv': int(np.abs(BC[:1].astype(int) - BC[-1:].astype(int)).max())}}
json.dump(rep, open(os.path.join(OUT, 'tex-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1); print('DTEX', json.dumps(rep))
