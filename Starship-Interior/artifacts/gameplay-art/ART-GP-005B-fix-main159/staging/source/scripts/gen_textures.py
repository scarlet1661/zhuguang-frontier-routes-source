# ART-GP-005B (Claude): procedural tileable textures for the mine surface port (石脊矿港, mine_surface). Same recipe as the
# ART-GP-005 farm port (periodic FFT noise + stamped features, no downloaded or scanned sources) with mine-site settings:
# a darker, harder-worked slab with more exposed aggregate, chipped joints and fine ore grit, and floor paint worn further.
#   T_AGP005B_Concrete_BC   2048, sRGB      one 4 m x 4 m cast slab, sawcut joint on all four edges (joint centred on the wrap)
#   T_AGP005B_Concrete_N    2048, linear    tangent-space normal, DirectX / Unreal convention (green = -dH/dv)
#   T_AGP005B_Concrete_ORM  2048, linear    R ambient occlusion, G roughness, B metallic (0)
#   T_AGP005B_PaintMask     1024, linear    one 2 m x 2 m tile for floor paint: R paint coverage (1 paint, 0 worn to concrete),
#                                           G grime multiplier, B paint roughness
# Big-scale grime, scorch and ore dust are NOT in the tile (they would repeat every 4 m); they ride on the floor mesh's vertex
# colours (see build_agp005b.py).
# Usage: python gen_textures.py <out dir> <check json>
import os, sys, json
import numpy as np
from PIL import Image
OUT, CHECK = sys.argv[1:3]; os.makedirs(OUT, exist_ok=True)
S0 = 100                                                                    # seed offset: a different slab from the farm port
def fnoise(n, lo, hi, seed, beta=1.0, aniso=None):
    """Zero-mean, unit-std periodic noise; band [lo, hi] in cycles per tile. aniso=(ax, ay) stretches the spectrum."""
    rng = np.random.default_rng(seed + S0)
    f = np.fft.fftfreq(n) * n; fx, fy = np.meshgrid(f, f)
    if aniso: fx, fy = fx * aniso[0], fy * aniso[1]
    r = np.hypot(fx, fy); amp = np.where((r >= lo) & (r <= hi), np.maximum(r, 1e-6) ** -beta, 0.0)
    spec = np.fft.fft2(rng.standard_normal((n, n))) * amp
    out = np.real(np.fft.ifft2(spec)); out -= out.mean(); s = out.std()
    return out / s if s > 0 else out
def stamp(n, count, radius, seed, profile="cone"):
    """Periodic field of `count` round features of the given pixel radius (convolution on the torus)."""
    rng = np.random.default_rng(seed + S0); imp = np.zeros((n, n))
    ys, xs = rng.integers(0, n, count), rng.integers(0, n, count); np.add.at(imp, (ys, xs), rng.uniform(.5, 1.0, count))
    k = int(np.ceil(radius * 2)) + 1; yy, xx = np.mgrid[-k:k + 1, -k:k + 1]; d = np.hypot(xx, yy) / radius
    ker = np.clip(1 - d, 0, 1) if profile == "cone" else np.exp(-d * d * 2.5)
    K = np.zeros((n, n)); K[np.ix_(np.arange(-k, k + 1) % n, np.arange(-k, k + 1) % n)] = ker
    return np.real(np.fft.ifft2(np.fft.fft2(imp) * np.fft.fft2(K)))
def save(a, name, mode="RGB"):
    p = os.path.join(OUT, name); Image.fromarray(np.clip(np.round(a * 255), 0, 255).astype(np.uint8), mode).save(p, optimize=True); return p
def blur(a, s):
    n = a.shape[0]; f = np.fft.fftfreq(n); fx, fy = np.meshgrid(f, f)
    return np.real(np.fft.ifft2(np.fft.fft2(a) * np.exp(-2 * (np.pi * s) ** 2 * (fx * fx + fy * fy))))
# ------------------------------------------------------------------------------------------------ concrete, 4 m / 2048 px
N = 2048; MM = 4000.0 / N                                                   # 1.953 mm per pixel
i = np.arange(N) + .5; ex = np.minimum(i, N - i)                             # distance (px) to the slab edge, wraps across tiles
D = np.minimum(ex[None, :], ex[:, None])
along = np.where(ex[None, :] < ex[:, None], np.arange(N)[:, None] * np.ones((1, N)), np.ones((N, 1)) * np.arange(N)[None, :])
spall_line = fnoise(N, 3, 90, 11, 1.2)                                       # chipped arris: 1D-ish noise sampled along each joint
sp = np.clip(spall_line[0][along.astype(int)] * 2.2 - .7, 0, None)          # more and wider chips than the farm port
H = (fnoise(N, 1, 8, 1, 1.0) * .45 + fnoise(N, 40, 600, 2, .5) * .06        # mm: undulation + fine grain
     + fnoise(N, 2, 300, 3, .3, aniso=(6.0, .5)) * .02)                      # broom finish mostly worn away
pores = stamp(N, 5200, 1.3, 4) + stamp(N, 1400, 2.6, 5)
H -= np.clip(pores, 0, 1) * .6
agg = stamp(N, 3200, 3.4, 6, "gauss"); agg_sign = np.sign(fnoise(N, 60, 400, 7))    # traffic has exposed more aggregate
H += np.clip(agg, 0, 1) * .16
grit = np.clip(stamp(N, 2600, 1.1, 14), 0, 1)                                # fine ore grit lodged in the surface
joint = np.clip(2.6 - D, 0, 1)                                               # 5 px (~1 cm) sawcut centred on the wrap
chip = np.clip(2.6 + sp - D, 0, 1) * (1 - joint)
H -= joint * 6.0 + chip * 2.0
mott = fnoise(N, 3, 24, 8, 1.0) * .014 + fnoise(N, 24, 90, 9, .8) * .012     # weak: a strong cloud would repeat every 4 m
warm = fnoise(N, 2, 8, 10, 1.0) * .005
base = .432 + mott + fnoise(N, 120, 900, 12, .2) * .016
bc = np.stack([base + warm + .010, base + .002, base - warm - .012], -1)       # grey with a faint warm (dusty) cast
bc += (np.clip(agg, 0, 1) * agg_sign * .065)[..., None]
bc -= (np.clip(pores, 0, 1) * .11)[..., None]
bc = bc * (1 - grit[..., None] * .55) + np.array([.24, .17, .13]) * grit[..., None] * .55
bc = bc * (1 - chip[..., None]) + (bc + .04) * chip[..., None]               # fresh broken concrete on chipped arrises
bc = bc * (1 - joint[..., None]) + np.array([.10, .095, .09]) * joint[..., None]   # dark, dust-packed joints
rough = .88 + fnoise(N, 4, 200, 13, .6) * .025 + np.clip(pores, 0, 1) * .05 - np.clip(agg, 0, 1) * .05
rough = rough * (1 - joint) + .93 * joint
cav = np.clip(blur(H, 3.0) - H, 0, None); ao = np.clip(1 - cav * .14, .45, 1.0)
gx = (np.roll(H, -1, 1) - np.roll(H, 1, 1)) / (2 * MM); gy = (np.roll(H, -1, 0) - np.roll(H, 1, 0)) / (2 * MM)   # periodic, mm per mm
nx, ny_down, nz = -gx, -gy, np.ones_like(H)                                  # image rows run down the V axis
L = np.sqrt(nx * nx + ny_down * ny_down + nz * nz)
nrm = np.stack([nx / L, ny_down / L, nz / L], -1)                            # DirectX: +G points down the image (UE convention)
files = {}
files["T_AGP005B_Concrete_BC.png"] = save(np.clip(bc, 0, 1), "T_AGP005B_Concrete_BC.png")
files["T_AGP005B_Concrete_N.png"] = save(nrm * .5 + .5, "T_AGP005B_Concrete_N.png")
files["T_AGP005B_Concrete_ORM.png"] = save(np.stack([ao, np.clip(rough, 0, 1), np.zeros_like(ao)], -1), "T_AGP005B_Concrete_ORM.png")
# ------------------------------------------------------------------------------------------------ floor paint mask, 2 m / 1024 px
P = 1024
wear = fnoise(P, 3, 40, 21, 1.1) + .45 * fnoise(P, 40, 220, 22, .7)
t = np.quantile(wear, .86)                                                   # ~14 % of the paint worn through (heavier traffic)
cov = np.clip((t - wear) * 6 + .5, 0, 1)
micro = np.clip(stamp(P, 2600, 1.2, 23), 0, 1); cov = np.clip(cov - micro * .9, 0, 1)
grime = .80 + .16 * np.clip(fnoise(P, 2, 30, 24, 1.0) * .5 + .5, 0, 1) - (1 - cov) * .05
prough = .64 + fnoise(P, 4, 120, 25, .8) * .04
files["T_AGP005B_PaintMask.png"] = save(np.stack([cov, np.clip(grime, 0, 1), np.clip(prough, 0, 1)], -1), "T_AGP005B_PaintMask.png")
# ------------------------------------------------------------------------------------------------ checks: wrap continuity
rep = {}
for name in files:
    a = np.asarray(Image.open(os.path.join(OUT, name))).astype(float)
    inner = np.abs(np.diff(a, axis=1)).mean(); wrap = np.abs(a[:, 0] - a[:, -1]).mean()
    innv = np.abs(np.diff(a, axis=0)).mean(); wrapv = np.abs(a[0] - a[-1]).mean()
    rep[name] = {"size": list(a.shape[:2]), "meanAdjacentDiff": round(inner, 3), "wrapDiffU": round(wrap, 3), "meanAdjacentDiffV": round(innv, 3), "wrapDiffV": round(wrapv, 3),
                 "mean": [round(float(c), 2) for c in a.reshape(-1, a.shape[-1]).mean(0)]}
rep["paintWornFraction"] = round(float((cov < .5).mean()), 4)
rep["jointWidthMm"] = round(float((joint[N // 2] > .5).sum() * MM), 2)       # across the wrap, mid-slab row
json.dump(rep, open(CHECK, "w"), indent=1)
print("TEX_OK", json.dumps(rep, ensure_ascii=False))
