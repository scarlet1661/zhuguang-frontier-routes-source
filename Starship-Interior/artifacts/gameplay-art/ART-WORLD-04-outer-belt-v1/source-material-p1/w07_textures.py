# ART-WORLD-04 candidate-material-p1 (Claude, MAIN429): the two texture sets, numpy + PIL, deterministic (fixed seeds), all tileable.
#   T_W04_Industrial_{BC,N,ORM}  2048: neutral painted plating, 2 m x 1 m panels in a half-bond, shallow seams, broad value drift, short dirt runs under the
#                                horizontal seams. Neutral grey on purpose: the six instances tint it. Meant for 4 m per UV unit (the UV0 the pieces already have).
#   T_W04_Rock_{BC,N,ORM}        1024: low-frequency lumpy rock, no crack network. Meant for 32 m per UV unit.
# Normal maps are DirectX (green down). ORM = occlusion, roughness, metallic (metallic 0 in both; instances override it where needed).
# Usage: python w07_textures.py <out dir>
import sys, os, json, hashlib
import numpy as np
from PIL import Image
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
def noise(n, seed, beta, lo=1, hi=None):
    """periodic noise with a 1 / f^beta spectrum between the wave numbers lo and hi, scaled to mean 0 and unit standard deviation"""
    rng = np.random.default_rng(seed); f = np.fft.fftfreq(n) * n; r = np.hypot(f[:, None], f[None, :]); amp = np.where((r >= lo) & (r <= (hi or n)), 1.0 / np.maximum(r, 1) ** beta, 0.0)
    x = np.fft.ifft2(amp * np.exp(2j * np.pi * rng.random((n, n)))).real; return (x - x.mean()) / x.std()
def blur(a, r):
    for ax in (0, 1):
        acc = np.zeros_like(a)
        for k in range(-r, r + 1): acc += np.roll(a, k, ax)
        a = acc / (2 * r + 1)
    return a
def normal(h, strength):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * strength; dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * strength; n = np.stack([-dx, dy, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)   # image y runs down: +dy keeps green down
    return np.round((n * 0.5 + 0.5) * 255).astype(np.uint8)
def save(name, a): Image.fromarray(a).save(os.path.join(OUT, name), optimize=True)
def u8(a): return np.round(np.clip(a, 0, 1) * 255).astype(np.uint8)
# ---------------------------------------------------------------- industrial 2048
N = 2048; y, x = np.mgrid[0:N, 0:N]; course = y // 512; xo = (x + (course % 2) * 512) % N; col = xo // 1024
seam = ((y % 512) < 3) | ((xo % 1024) < 3); seam_s = blur(seam.astype(float), 2)
rng = np.random.default_rng(42907); pv = rng.uniform(-0.022, 0.022, (4, 2)); panel = pv[course % 4, col % 2]; drift = blur(noise(N, 7, 2.2, 1, 12), 3) * 0.022
run = np.clip(1 - (y % 512) / 150.0, 0, 1) ** 2 * (0.5 + 0.5 * np.clip(noise(N, 11, 1.2, 8, 64), -1, 1))               # dirt run fading out below each horizontal seam
bc = 0.80 + panel + drift - 0.085 * seam_s - 0.045 * run
save('T_W04_Industrial_BC.png', np.repeat(u8(bc)[..., None], 3, -1))
h = -seam_s + 0.04 * blur(noise(N, 13, 1.6, 4, 40), 2); save('T_W04_Industrial_N.png', normal(h, 1.6))
orm = np.stack([1 - 0.45 * seam_s, 0.55 + 0.06 * blur(noise(N, 17, 2.0, 1, 16), 3) + 0.12 * run, np.zeros((N, N))], -1); save('T_W04_Industrial_ORM.png', u8(orm))
# ---------------------------------------------------------------- rock 1024
M = 1024; H = 0.75 * noise(M, 23, 2.4, 1, 10) + 0.25 * noise(M, 29, 1.7, 6, 60); H = (H - H.min()) / (H.max() - H.min()); tone = noise(M, 31, 2.6, 1, 5)
rb = 0.50 + 0.20 * (H - 0.5) + 0.03 * tone; rock = np.stack([rb * 1.02, rb, rb * 0.97], -1); save('T_W04_Rock_BC.png', u8(rock))
save('T_W04_Rock_N.png', normal(H, 9.0)); cav = np.clip((blur(H, 6) - H) * 4, 0, 1)
save('T_W04_Rock_ORM.png', u8(np.stack([1 - 0.55 * cav, 0.86 + 0.06 * (H - 0.5), np.zeros((M, M))], -1)))
rep = {}
for f in sorted(os.listdir(OUT)):
    if f.endswith('.png'):
        a = np.asarray(Image.open(os.path.join(OUT, f)).convert('RGB')).astype(float); g = a.mean(-1); mips = []; m = g
        while m.shape[0] >= 16: mips.append(round(float(m.std()), 2)); m = m.reshape(m.shape[0] // 2, 2, m.shape[1] // 2, 2).mean((1, 3))
        rep[f] = {'size': list(a.shape[:2]), 'sha256': hashlib.sha256(open(os.path.join(OUT, f), 'rb').read()).hexdigest(), 'bytes': os.path.getsize(os.path.join(OUT, f)), 'meanRgb': [round(float(v), 1) for v in a.mean((0, 1))],
                  'wrapStepRatio': round(float(max(np.abs(g[0] - g[-1]).mean() / max(np.abs(np.diff(g, axis=0)).mean(1).max(), 1e-9), np.abs(g[:, 0] - g[:, -1]).mean() / max(np.abs(np.diff(g, axis=1)).mean(0).max(), 1e-9))), 2), 'greyStdPerMip': mips}
json.dump({'rule': 'wrapStepRatio = mean step across the wrap edge / the strongest mean step between two neighbouring rows or columns inside the image (at most about 1: the edge is no stronger than a seam that is drawn inside; the industrial sheet puts a panel seam on the edge); greyStdPerMip = standard deviation of the grey value after each 2 x 2 box reduction', 'textures': rep},
          open(os.path.join(OUT, 'textures.json'), 'w', encoding='utf-8', newline='\n'), indent=1)
for k, v in rep.items(): print(k, v['size'], v['bytes'], 'wrap', v['wrapStepRatio'], 'std/mip', v['greyStdPerMip'][:7])
