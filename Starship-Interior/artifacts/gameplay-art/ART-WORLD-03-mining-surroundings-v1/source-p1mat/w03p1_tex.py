# ART-WORLD-03 P1 material sample (Claude): the two shared 2048 tileable PBR sets of MAIN271 (Regolith, Rock), CPU / numpy only.
# Physical tile 4 m (1.95 mm per pixel). Every map is periodic by construction (spectral noise, wrapped stamps, periodic Worley cells).
#   height (m) -> BaseColor (sRGB, no light, no AO), Normal (DirectX: x = -dH/du, y = -dH/dv with v = image rows downward), ORM
#   (R ambient occlusion from cavities, G roughness, B metallic 0). The 16-bit heights are kept as editable source.
# Usage: python w03p1_tex.py <source dir> <output dir>       (writes textures/*.png, heights/*.png, data/tex_stats.json)
import sys, os, json, math
import numpy as np
from PIL import Image
SRC, OUT = sys.argv[1:3]
P = json.load(open(os.path.join(SRC, 'material_params.json'), encoding='utf-8'))
N = P['texture']['sizePx']; T = P['texture']['tileM']; PX = T / N
for d in ('textures', 'heights', 'data'):
    os.makedirs(os.path.join(OUT, d), exist_ok=True)
k = np.fft.fftfreq(N) * N; KX, KY = np.meshgrid(k, k); KR = np.hypot(KX, KY)


def band(seed, lo, hi, beta=1.0, soft=0.12):
    """periodic noise (unit std) with its energy between wavelengths lo..hi metres, power-law slope beta inside the band"""
    W = np.fft.fft2(np.random.RandomState(seed).standard_normal((N, N)))
    lam = np.where(KR > 0, T / np.maximum(KR, 1e-9), 1e9)
    g = np.where(lam < lo, np.exp(-np.log10(lo / lam) ** 2 / (2 * soft ** 2)), np.where(lam > hi, np.exp(-np.log10(lam / hi) ** 2 / (2 * soft ** 2)), 1.0))
    a = g * np.where(KR > 0, np.maximum(KR, 1e-9) ** -beta, 0.0); o = np.real(np.fft.ifft2(W * a)); return o / o.std()


def blur(A, sigma_px):
    g = np.exp(-2 * (math.pi * sigma_px) ** 2 * ((KX / N) ** 2 + (KY / N) ** 2)); return np.real(np.fft.ifft2(np.fft.fft2(A) * g))


def stamp(H, M, cx, cy, r, prof, mval=None, aniso=1.0, rot=0.0):
    """add a radial profile prof(d / r) around (cx, cy) px with wrap-around; optionally write mval into mask M where inside"""
    R = int(math.ceil(r * max(aniso, 1.0) * 1.6)) + 2; ys = np.arange(int(cy) - R, int(cy) + R + 1); xs = np.arange(int(cx) - R, int(cx) + R + 1)
    Y, X = np.meshgrid(ys - cy, xs - cx, indexing='ij'); c, s = math.cos(rot), math.sin(rot)
    u, v = X * c + Y * s, (-X * s + Y * c) * aniso; d = np.hypot(u, v) / r
    iy, ix = np.ix_(ys % N, xs % N); H[iy, ix] += prof(d)
    if M is not None:
        m = d < 1.0; sub = M[iy, ix]; sub[m] = mval; M[iy, ix] = sub


def worley(seed, nc, ncx=None, xscale=1.0):
    """periodic Worley: F1, F2 (px) and the nearest cell id; nc rows x ncx columns of cells over the tile; distances measured with x
    divided by xscale (xscale > 1 gives blocks elongated along u, i.e. along the bedding)"""
    ncx = ncx or nc; r = np.random.RandomState(seed); ch, cw = N / nc, N / ncx
    Pt = (np.stack(np.meshgrid(np.arange(nc), np.arange(ncx), indexing='ij'), -1) + r.rand(nc, ncx, 2)) * np.array([ch, cw])
    F1 = np.full((N, N), 1e9, np.float32); F2 = np.full((N, N), 1e9, np.float32); ID = np.zeros((N, N), np.int32)
    for y0 in range(0, N, 256):
        yy, xx = np.mgrid[y0:y0 + 256, 0:N]; ci, cj = (yy // ch).astype(int), (xx // cw).astype(int)
        f1 = np.full(yy.shape, 1e9, np.float32); f2 = f1.copy(); idd = np.zeros(yy.shape, np.int32)
        for di in (-1, 0, 1):
            for dj in (-1, 0, 1):
                ii, jj = ci + di, cj + dj; ni, nj = ii % nc, jj % ncx
                py = Pt[ni, nj, 0] + (ii - ni) * ch; px_ = Pt[ni, nj, 1] + (jj - nj) * cw
                d = np.hypot(yy - py, (xx - px_) / xscale).astype(np.float32); nid = (ni * ncx + nj).astype(np.int32)
                lt1 = d < f1; f2 = np.where(lt1, f1, np.minimum(f2, d)); idd = np.where(lt1, nid, idd); f1 = np.where(lt1, d, f1)
        F1[y0:y0 + 256], F2[y0:y0 + 256], ID[y0:y0 + 256] = f1, f2, idd
    return F1, F2, ID, Pt


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def normal_dx(H):
    du = (np.roll(H, -1, 1) - np.roll(H, 1, 1)) / (2 * PX); dv = (np.roll(H, -1, 0) - np.roll(H, 1, 0)) / (2 * PX)
    n = np.dstack([-du, -dv, np.ones_like(H)]); return n / np.linalg.norm(n, axis=2)[..., None]


def ao_cavity(H, depth):
    cav = np.maximum(blur(H, 24) - H, 0) * 0.6 + np.maximum(blur(H, 6) - H, 0); return 1.0 - 0.45 * np.clip(cav / depth, 0, 1)


def to_srgb8(lin):
    lin = np.clip(lin, 0, 1); s = np.where(lin <= 0.0031308, 12.92 * lin, 1.055 * lin ** (1 / 2.4) - 0.055); return np.round(s * 255).astype(np.uint8)


def match_mean(C, target):
    for c in range(3):
        C[..., c] *= target[c] / C[..., c].mean()
    return C


stats = {}
# ---------------------------------------------------------------- Regolith: lunar soil, pebbles, small craters (no tracks: roads are their own material)
RP = P['sets']['Regolith']; rng = np.random.RandomState(271)
H = 0.020 * band(11, 0.4, 1.6, 0.8) + 0.008 * band(12, 0.05, 0.5, 1.0) + 0.0012 * band(13, 0.012, 0.05, 1.2)   # nothing at the 4 m tile scale: no grid at grazing sun
rid = np.zeros((N, N), np.int16)                                    # 0 soil, 1 dark pebble, 2 light pebble, 3 crater bowl
for i in range(26):                                                 # micro craters 6 - 40 cm
    r = math.exp(rng.uniform(math.log(0.06), math.log(0.40))) / PX; D = 0.16 * r * PX
    stamp(H, rid, rng.uniform(0, N), rng.uniform(0, N), r, lambda d, D=D: np.where(d < 1, -D * (1 - d * d), 0.0) + 0.28 * D * np.exp(-((d - 1) / 0.32) ** 2), mval=3)
for i in range(340):                                                # pebbles 1 - 8 cm, half buried
    r = math.exp(rng.uniform(math.log(0.005), math.log(0.04))) / PX; hh = 0.55 * r * PX
    stamp(H, rid, rng.uniform(0, N), rng.uniform(0, N), r, lambda d, hh=hh: np.where(d < 1, hh * np.sqrt(np.clip(1 - d * d, 0, 1)), 0.0),
          mval=1 if rng.rand() < 0.6 else 2, aniso=rng.uniform(1.0, 1.6), rot=rng.uniform(0, math.pi))
for i in range(9):                                                  # a few fist-size fragments 8 - 15 cm
    r = rng.uniform(0.04, 0.075) / PX; hh = 0.5 * r * PX
    stamp(H, rid, rng.uniform(0, N), rng.uniform(0, N), r, lambda d, hh=hh: np.where(d < 1, hh * np.clip(1 - d ** 1.5, 0, 1), 0.0), mval=1, aniso=rng.uniform(1.1, 1.7), rot=rng.uniform(0, math.pi))
mott = band(14, 0.15, 1.0, 0.9); hue = band(15, 0.3, 1.2, 0.7); fine = band(16, 0.01, 0.04, 1.0)
val = 1.0 + 0.075 * mott + 0.018 * fine + np.where(rid == 1, -0.22, 0) + np.where(rid == 2, 0.10, 0) + np.where(rid == 3, 0.05, 0)
C = np.dstack([val * (1 + 0.025 * hue), val, val * (1 - 0.03 * hue)]); C = match_mean(C, RP['baseColorMeanLinear'])
AO = ao_cavity(H, 0.02); RO = np.clip(RP['roughness'] + 0.02 * band(17, 0.1, 1.0) + np.where(rid == 1, -0.06, 0) + np.where(rid == 3, 0.02, 0), 0, 1)
sets = {'Regolith': (H, C, AO, RO)}
# ---------------------------------------------------------------- Rock: cut / blasted rock with horizontal strata (texture rows = world down in side projections)
KP = P['sets']['Rock']; rng = np.random.RandomState(272)
wav = 14 * band(21, 0.3, 2.0, 0.8)                                   # px, strata wobble along u
edges = np.cumsum(rng.uniform(0.15, 0.45, 40) / PX); edges = edges[edges < N - 60]; edges = np.r_[edges, N]
offs = rng.uniform(-0.03, 0.03, len(edges)); tint = rng.choice([0.0, 0.0, 1.0, -1.0, 0.5, -0.5], len(edges))
offs[-1], tint[-1] = offs[0], tint[0]                                  # the band across the wrap is one band: no strata edge on the tile seam
yy = (np.arange(N)[:, None] + wav) % N; Hs = np.zeros((N, N)); band_t = np.zeros((N, N))
prev = 0.0
for e, o, t_ in zip(edges, offs, tint):
    inb = (yy >= prev) & (yy < e); Hs += np.where(inb, o, 0.0); band_t += np.where(inb, t_, 0.0); prev = e
Hs = blur(Hs, 2.0); band_t = blur(band_t, 1.5)                          # ledges, not 1-px steps
F1, F2, ID, Pt = worley(22, 6, 3, xscale=1.6)                          # ~1.3 x 0.7 m blocks elongated along the bedding (smaller read as masonry)
nC = 50; cr = np.random.RandomState(24); sx, sy = cr.uniform(-0.16, 0.16, nC), cr.uniform(-0.12, 0.12, nC)
ys, xs = np.mgrid[0:N, 0:N]; wrap = lambda d: (d + N / 2) % N - N / 2
facet = blur((sx[ID] * wrap(xs - Pt.reshape(-1, 2)[ID, 1]) + sy[ID] * wrap(ys - Pt.reshape(-1, 2)[ID, 0])) * PX, 2.0)
cdep = np.random.RandomState(30).uniform(0.015, 0.045, nC)[ID]       # each block outline has its own crack depth
jm = smoothstep(-0.3, 0.9, band(33, 0.4, 2.0, 0.8))                     # joints open and close along their length (about half closed)
crack1 = blur(1 - smoothstep(0, 5, F2 - F1), 1.2) * jm                  # no fine-cell network: it read as paving close up
H = Hs + facet - cdep * crack1 + 0.005 * band(25, 0.08, 0.5, 1.0) + 0.0006 * band(26, 0.006, 0.03, 1.2)
cellv = blur(np.random.RandomState(27).uniform(-1, 1, nC)[ID].astype(float), 2.5); cellh = blur(np.random.RandomState(28).uniform(-1, 1, nC)[ID].astype(float), 2.5)
val = 1.0 + 0.11 * cellv + 0.04 * band(29, 0.05, 0.6, 1.0) + 0.05 * band(31, 0.08, 0.8, 0.9) + 0.10 * band_t + 0.06 * crack1
C = np.dstack([val * (1 + 0.05 * cellh + 0.12 * np.maximum(band_t, 0)), val * (1 + 0.02 * np.maximum(band_t, 0)), val * (1 - 0.05 * cellh - 0.08 * np.maximum(band_t, 0) + 0.04 * np.maximum(-band_t, 0))])
C = match_mean(C, KP['baseColorMeanLinear'])
AO = ao_cavity(H, 0.03); RO = np.clip(KP['roughness'] + 0.03 * cellv + 0.04 * crack1 - 0.03 * np.abs(facet / 0.02).clip(0, 1), 0, 1)
sets['Rock'] = (H, C, AO, RO)
# ---------------------------------------------------------------- write
for name, (H, C, AO, RO) in sets.items():
    H = blur(H, 0.8)                                                   # anti-alias the stamped edges before the normals
    n = normal_dx(H); Hc = H - H.min(); hs = float(Hc.max()) / 65535.0
    Image.fromarray(to_srgb8(C), 'RGB').save(os.path.join(OUT, 'textures', 'T_W03_%s_BC.png' % name), optimize=True)
    Image.fromarray(np.round((n * 0.5 + 0.5) * 255).astype(np.uint8), 'RGB').save(os.path.join(OUT, 'textures', 'T_W03_%s_N.png' % name), optimize=True)
    Image.fromarray(np.dstack([np.round(AO * 255), np.round(RO * 255), np.zeros_like(AO)]).astype(np.uint8), 'RGB').save(os.path.join(OUT, 'textures', 'T_W03_%s_ORM.png' % name), optimize=True)
    Image.fromarray(np.round(Hc / hs).astype(np.uint16)).save(os.path.join(OUT, 'heights', 'H_W03_%s.png' % name))
    stats[name] = {'heightRangeM': float(Hc.max()), 'heightScaleMPerUnit': hs, 'baseColorMeanLinear': C.reshape(-1, 3).mean(0).round(4).tolist(),
                   'aoRange': [float(AO.min()), float(AO.max())], 'roughnessRange': [float(RO.min()), float(RO.max())],
                   'normalZMin': float(n[..., 2].min())}
json.dump({'tileM': T, 'sizePx': N, 'mmPerPx': round(PX * 1000, 3), 'sets': stats}, open(os.path.join(OUT, 'data', 'tex_stats.json'), 'w'), indent=1)
print('W03P1_TEX', json.dumps(stats)[:600], flush=True)
