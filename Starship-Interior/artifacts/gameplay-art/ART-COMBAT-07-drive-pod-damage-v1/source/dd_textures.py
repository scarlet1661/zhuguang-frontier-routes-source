# ART-COMBAT-07 (Claude): the switchable drive-breach decal texture set, drawn procedurally (numpy, seed 330). The decal plane is the port
# fan face at the ART-COMBAT-06 hit; texture u = UE +Y (inboard for the port nozzle), v = UE +Z (up), centre = the hit, 96 x 96 cm.
#   hole     r < 16 cm (ART-COMBAT-06 size) with a +/-18 % jagged edge: opaque near-black
#   rim      torn metal petals 2-5 cm wide around the hole: bare metal (metallic 1, roughness 0.35), raised in the normal map
#   soot     from the rim out to ~40 cm (+/-12 %), radial streaks, alpha fading to 0; small pits scattered in it; fully clear beyond 46 cm
# Outputs (sRGB base colour + linear data): T_K01_DriveBreach_BC.png (RGBA, A = opacity), T_K01_DriveBreach_N.png (DirectX, G = -Y),
# T_K01_DriveBreach_ORM.png (R AO, G roughness, B metallic), 1024 x 1024, in <work>/textures, and <work>/data/decal-texture.json (radii, coverage).
# Usage: python dd_textures.py <work dir>
import sys, os, json
import numpy as np
from PIL import Image
WK = sys.argv[1]; W = os.path.join(WK, 'textures'); os.makedirs(W, exist_ok=True); N = 1024; S = 96.0; PX = N / S   # px per cm
rng = np.random.default_rng(330)
def ang_noise(k, amp, smooth):                                               # periodic smooth noise over 0..2pi sampled at 3600 steps
    a = rng.normal(size=k); f = np.fft.rfft(a); f[smooth:] = 0; n = np.fft.irfft(f, k); n /= np.abs(n).max(); return amp * n
TH = 3600; jag = ang_noise(TH, 0.18, 9); rimw = 2.5 + 2.0 * (0.5 + 0.5 * ang_noise(TH, 1.0, 14)); soot = ang_noise(TH, 0.12, 6); fine = ang_noise(TH, 1.0, 260)
yy, xx = np.mgrid[0:N, 0:N]; u = (xx + 0.5) / PX - S / 2; v = S / 2 - (yy + 0.5) / PX       # cm, +u right (UE +Y), +v up (UE +Z)
r = np.hypot(u, v); th = np.mod(np.arctan2(v, u), 2 * np.pi); ti = np.minimum((th / (2 * np.pi) * TH).astype(int), TH - 1)
rh = 16.0 * (1 + jag[ti]); rs = 40.0 * (1 + soot[ti])
petal = np.clip(np.sin(9 * th + 1.3 + 0.8 * jag[ti] * 6), 0, 1) ** 2               # nine bent-out petals along the rim
rr = rh + 0.6 + 3.4 * petal * (0.6 + 0.4 * (rimw[ti] - 2.5) / 2.0)               # torn lip: thin between petals, up to ~4 cm on a petal
hole = r < rh; rim = (r >= rh) & (r < rr)
t = np.clip((r - rr) / np.maximum(rs - rr, 1e-3), 0, 1); streak = 0.6 + 0.4 * fine[ti]
dens = np.where(r < rs, (1 - t) ** 0.9 * streak, 0.0)
# pits: 40 small dark dots in the soot band
for _ in range(40):
    pr = rng.uniform(19, 34); pa = rng.uniform(0, 2 * np.pi); ps = rng.uniform(0.25, 0.6); d = np.hypot(u - pr * np.cos(pa), v - pr * np.sin(pa))
    dens = np.maximum(dens, np.where(d < ps, 0.75, 0.0))
lin = np.zeros((N, N, 3)); A = np.zeros((N, N)); R_ = np.full((N, N), 0.9); Mt = np.zeros((N, N)); AO = np.ones((N, N)); H = np.zeros((N, N))
sootc = np.array([0.015, 0.013, 0.012])[None, None] * (1 - t[..., None]) + np.array([0.05, 0.045, 0.04])[None, None] * t[..., None]
lin[:] = sootc; A[:] = np.clip(dens * 1.4, 0, 1)
heat = (r >= rr) & (r < rr + 2.5); f_h = (1 - (r[heat] - rr[heat]) / 2.5)[:, None]; lin[heat] = lin[heat] * (1 - 0.6 * f_h) + np.array([0.12, 0.08, 0.05]) * 0.6 * f_h
metal_n = (0.55 + 0.45 * petal) * (0.85 + 0.15 * fine[ti])                     # petal faces catch more light than the thin lip between them
lin[rim] = (np.array([0.26, 0.24, 0.22])[None] * metal_n[rim][:, None]); A[rim] = 1.0; R_[rim] = 0.4; Mt[rim] = 1.0
H[rim] = np.clip(1 - np.abs(r[rim] - (rh[rim] + rr[rim]) / 2) / np.maximum(rr[rim] - rh[rim], 0.5), 0, 1) * (0.6 + 0.4 * petal[rim])
lin[hole] = 0.010 + 0.004 * fine[ti][hole, None]; A[hole] = 1.0; R_[hole] = 1.0; AO[hole] = 0.2; H[hole] = -1.0
H -= 0.3 * (dens > 0.84)                                                     # pits
A[r > 46.0] = 0.0
srgb = lambda c: np.where(c <= 0.0031308, 12.92 * c, 1.055 * np.power(np.clip(c, 0, 1), 1 / 2.4) - 0.055)
bc = np.dstack([srgb(np.clip(lin, 0, 1)), A]); Image.fromarray((bc * 255 + 0.5).astype(np.uint8), 'RGBA').save(os.path.join(W, 'T_K01_DriveBreach_BC.png'))
gy, gx = np.gradient(H * 0.6)                                                # height in px units -> slope; image y grows downwards
nx, ny = -gx, gy; nz = np.ones_like(nx); L = np.sqrt(nx * nx + ny * ny + nz * nz); nrm = np.dstack([nx / L, ny / L, nz / L])
nrm_dx = nrm * [1, -1, 1]                                                    # DirectX: green = -Y (v down)
Image.fromarray(((nrm_dx * 0.5 + 0.5) * 255 + 0.5).astype(np.uint8), 'RGB').save(os.path.join(W, 'T_K01_DriveBreach_N.png'))
Image.fromarray((np.dstack([AO, R_, Mt]) * 255 + 0.5).astype(np.uint8), 'RGB').save(os.path.join(W, 'T_K01_DriveBreach_ORM.png'))
os.makedirs(os.path.join(WK, 'data'), exist_ok=True)
json.dump({'sizeCm': S, 'px': N, 'pxPerCm': PX, 'seed': 330, 'holeRadiusCm': {'nominal': 16.0, 'min': float(rh.min()), 'max': float(rh.max())},
           'rimOuterCm': {'min': float(rr.min()), 'max': float((rr + 1.6 * petal).max())}, 'sootRadiusCm': {'nominal': 40.0, 'min': float(rs.min()), 'max': float(rs.max())},
           'clearBeyondCm': 46.0, 'coverage': {'opaque': float((A > 0.99).mean()), 'any': float((A > 0.01).mean())},
           'axes': 'u = UE +Y, v = UE +Z on the fan-face plane (decal projects along UE +X into the fan); row 0 = top'},
          open(os.path.join(WK, 'data', 'decal-texture.json'), 'w', encoding='utf-8'), indent=1)
print('DD_TEXTURES', float(rh.min()), float(rh.max()), float(rs.max()), float((A > 0.01).mean()))
