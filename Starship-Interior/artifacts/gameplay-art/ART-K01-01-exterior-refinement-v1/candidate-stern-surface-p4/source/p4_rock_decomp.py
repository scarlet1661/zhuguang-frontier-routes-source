# MAIN577 stern-surface backup (Claude, read-only): source decomposition of the rejected WORLD-14 rock P2 normal map (candidate-surface-p2, "uniform brush streaks").
# Inference: each height term of s6_texture.py is re-evaluated in memory with the frozen expressions / seeds (no asset written) -> world wavelength, direction, height
# amplitude and slope (degrees, after the 0.8 normal strength), plus its albedo share. Measurement: 2D FFT of the frozen T_W14_RockFace_N.png (the packaged file, by
# SHA): the strongest directional peaks of the tangent-space slope channels, matched to the terms. Names the one Normal input to neutralise in an engineering diagnostic.
# Usage: python p4_rock_decomp.py <out dir>
import sys, os, json, math, hashlib
import numpy as np
from PIL import Image
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
HERE = os.path.dirname(os.path.abspath(__file__)); GAME = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
CT = json.load(open(os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-K01-01-stern-surface-main577.json'), encoding='utf-8-sig')); BK = CT['backup']
SRC = BK['source']; assert sha(SRC) == [s['sha256'] for s in CT['sources'] if s['path'] == SRC][0]
PKG = os.path.dirname(os.path.dirname(SRC)); NP = os.path.join(PKG, 'textures', 'T_W14_RockFace_N.png'); sums = {l.split()[1].lstrip('*'): l.split()[0] for l in open(os.path.join(PKG, 'SHA256SUMS.txt'), encoding='utf-8') if l.strip()}
assert sha(NP) == sums['textures/T_W14_RockFace_N.png']
code = open(SRC, encoding='utf-8').read().splitlines()
# ---- frozen expressions, re-evaluated in memory (lines 13-41 of s6_texture.py, unchanged maths)
N = 2048; TILE_M = 40.0; px_m = N / TILE_M; NS = 0.8
y, x = np.mgrid[0:N, 0:N].astype(np.float32) / N
def pnoise(res, oct_, seed, pers=0.5):
    r = np.random.default_rng(seed); out = np.zeros((N, N), np.float32); amp, tot = 1.0, 0.0
    for o in range(oct_):
        g = res * 2 ** o; L = r.random((g, g)).astype(np.float32); fx, fy = x * g, y * g; ix, iy = np.floor(fx).astype(int), np.floor(fy).astype(int); tx, ty = fx - ix, fy - iy
        tx, ty = (1 - np.cos(tx * np.pi)) / 2, (1 - np.cos(ty * np.pi)) / 2; a, b = L[iy % g, ix % g], L[iy % g, (ix + 1) % g]; c, d = L[(iy + 1) % g, ix % g], L[(iy + 1) % g, (ix + 1) % g]
        out += amp * ((a * (1 - tx) + b * tx) * (1 - ty) + (c * (1 - tx) + d * tx) * ty); tot += amp; amp *= pers
    return out / tot
def jset(k, warp_amp, seed, width_m, chamfer_m, keep):
    ph = k[0] * x + k[1] * y + warp_amp * (pnoise(3, 3, seed) - 0.5); sp = TILE_M / math.hypot(*k); e = np.abs(ph - np.round(ph)) * sp
    m = np.clip((pnoise(4, 2, seed + 7) - (1 - keep)) / 0.12, 0, 1)
    return np.clip(1 - e / (width_m / 2), 0, 1) * m, np.clip(1 - e / chamfer_m, 0, 1) * m, sp
gc, cc_, spC = jset((1, -2), 0.12, 85, 0.70, 1.2, 0.70); ga, ca, spA = jset((2, 5), 0.25, 81, 0.25, 0.5, 0.35)
warp = 0.30 * (pnoise(3, 3, 41) - 0.5); phase = -3 * x + 8 * y + warp; band = np.sin(2 * np.pi * phase) * 0.5 + 0.5; grain = pnoise(64, 4, 51) - 0.5
TERMS = {'undulation': (0.9 * (pnoise(2, 3, 91) - 0.5) + 0.4 * (pnoise(4, 2, 93) - 0.5), 'line 40: 0.9*(pnoise(2,3,91)-0.5)+0.4*(pnoise(4,2,93)-0.5)', 'value noise, 20 / 10 / 5 m cells (two layers)'),
         'majorJoint': (-0.12 * gc - 0.06 * cc_ ** 2, 'line 41: -0.12*gc - 0.06*cc^2 (jset k=(1,-2), 0.70 m groove, 1.2 m chamfer, 70 % present)', 'interrupted parallel grooves, %.1f m spacing' % spC),
         'secondaryJoint': (-0.04 * ga - 0.02 * ca ** 2, 'line 41: -0.04*ga - 0.02*ca^2 (jset k=(2,5), 0.25 m, 35 % present)', 'interrupted parallel grooves, %.2f m spacing' % spA),
         'strataBand': (0.025 * band, 'line 41: +0.025*band, band = sin(2pi(-3x+8y+warp))*0.5+0.5 (line 38)', 'CONTINUOUS sinusoid over the whole tile, wave vector (-3, 8) per 40 m tile'),
         'grain': (0.008 * grain, 'line 41: +0.008*grain, grain = pnoise(64,4,51)-0.5 (line 39)', 'value noise on a square grid, 0.625 / 0.31 / 0.16 / 0.08 m cells')}
def slope_deg(Hm):
    dhu = (np.roll(Hm, -1, 1) - np.roll(Hm, 1, 1)) / 2 * px_m * NS; dhr = (np.roll(Hm, -1, 0) - np.roll(Hm, 1, 0)) / 2 * px_m * NS; s = np.degrees(np.arctan(np.hypot(dhu, dhr)))
    return float(np.percentile(s, 50)), float(np.percentile(s, 95))
def peak(Hm):
    F = np.abs(np.fft.fft2(Hm - Hm.mean())); F[0, 0] = 0; i = np.unravel_index(np.argmax(F), F.shape); ky, kx = [v if v <= N // 2 else v - N for v in i]
    k = math.hypot(kx, ky); return (round(TILE_M / k, 2) if k else None), [int(kx), int(ky)], round(math.degrees(math.atan2(ky, kx)) % 180, 1)
rows = []
for name, (Hm, expr, what) in TERMS.items():
    s50, s95 = slope_deg(Hm); lam, kv, ang = peak(Hm)
    rows.append({'term': name, 'expression': expr, 'pattern': what, 'heightRangeM': [round(float(Hm.min()), 4), round(float(Hm.max()), 4)], 'dominantWavelengthM': lam, 'waveVectorPerTile': kv, 'directionDegInUV': ang,
                 'slopeDegMedianP95': [round(s50, 2), round(s95, 2)], 'kind': 'inference (source expressions re-evaluated)'})
lumterms = {'strataBand': '0.08*(band-0.5) -> +-4 % luminance, plus ltone 0.03*sin(2pi*2*phase) -> +-3 % at half the wavelength (2.34 m), line 38 / 44', 'grain': '0.03*grain -> +-1.5 % (line 44)',
            'majorJoint': '-0.28*gc - 0.05*cc^2 (line 44)', 'secondaryJoint': '-0.07*ga (line 44)', 'undulation': 'none (height only)'}
for r in rows: r['albedo'] = lumterms[r['term']]
# ---- measurement: FFT of the frozen normal map's slope channels
A = np.asarray(Image.open(NP).convert('RGB'), np.float32) / 255 * 2 - 1; sx, sy = A[..., 0] / np.maximum(A[..., 2], 1e-3), A[..., 1] / np.maximum(A[..., 2], 1e-3)
P = np.abs(np.fft.fft2(sx - sx.mean())) ** 2 + np.abs(np.fft.fft2(sy - sy.mean())) ** 2; P[0, 0] = 0
fy_, fx_ = np.meshgrid(np.fft.fftfreq(N) * N, np.fft.fftfreq(N) * N, indexing='ij'); half = (fy_ > 0) | ((fy_ == 0) & (fx_ > 0))
idx = np.argsort(P[half])[::-1][:12]; KY, KX, PW = fy_[half][idx], fx_[half][idx], P[half][idx]; tot = P[half].sum()
peaks = [{'waveVectorPerTile': [int(a), int(b)], 'wavelengthM': round(TILE_M / math.hypot(a, b), 2), 'directionDegInUV': round(math.degrees(math.atan2(b, a)) % 180, 1), 'shareOfSlopePower': round(float(p / tot), 4)} for a, b, p in zip(KX, KY, PW)]
def band_share(kmin, kmax):
    k = np.hypot(fx_, fy_); return round(float(P[half & (k >= kmin) & (k < kmax)].sum() / tot), 4)
spectrum = {'kPerTile<6 (>6.7 m)': band_share(0.5, 6), '6-12 (6.7-3.3 m)': band_share(6, 12), '12-40 (3.3-1 m)': band_share(12, 40), '40-128 (1-0.31 m)': band_share(40, 128), '>=128 (<0.31 m)': band_share(128, 1e9)}
strata = [p for p in peaks if sorted(map(abs, p['waveVectorPerTile'])) == [3, 8] or sorted(map(abs, p['waveVectorPerTile'])) == [6, 16]]
REP = {'schema': 'p4-rock-p2-decomposition/1', 'task': CT['backup']['task'], 'source': {'path': rel(SRC), 'sha256': sha(SRC)}, 'normalMap': {'path': rel(NP), 'sha256': sha(NP)}, 'evidence': rel(BK['evidence']),
       'tile': {'metres': TILE_M, 'pxPerMetre': px_m, 'normalStrength': NS}, 'terms': rows,
       'measuredNormalSpectrum': {'method': 'FFT of the frozen N map slope channels (x/z, y/z); 12 strongest peaks in the upper half plane; power share per wavelength band', 'peaks': peaks, 'powerShareByBand': spectrum, 'strataPeaksFound': strata},
       'reading': {'inference': 'the only term that is a continuous, unbroken, single-direction periodic pattern over the whole surface is strataBand (sinusoid on wave vector (-3, 8), 4.68 m, +-1.25 cm height; its albedo adds +-4 % at 4.68 m and +-3 % at 2.34 m along the same direction). The joints are interrupted (35-70 % present) and widely spaced; undulation is broad; grain is fine value noise on a square UV grid (axis-aligned) whose 0.6 m cells are sub-pixel at the near view but ~5-7 px at the berth view.',
                   'measurement': 'see measuredNormalSpectrum: whether the (-3, 8) strata peak (and its 2x harmonic) carries the strongest single directional power, versus the grain / joint bands',
                   'notProven': 'which layer produces the in-game streaks is not proven by this table; native shading, mip choice and lighting were not re-run (no render, no asset edit).'},
       'diagnostic': {'neutralise': 'MI_W14_RockFace (/Game/World428/Surface577R1/MI_W14_RockFace) texture parameter Normal = T_W14_RockFace_N: set it to the flat default normal for one engineering diagnostic capture (same camera / exposure), leaving BaseColor and ORM unchanged.',
                      'why': 'it is the single Normal input of the rejected set; if the streaks fade, they come from the height-derived normal (strata / grain terms); if they stay, they are in the albedo (strata luminance bands). No new rock version is implied.'},
       'boundaries': 'read-only: no asset, texture or render change; P2 stays rejected; no third rock version'}
json.dump(REP, open(os.path.join(OUT, 'rock-p2-normal-sources.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
for r in rows: print(r['term'], r['dominantWavelengthM'], r['waveVectorPerTile'], r['directionDegInUV'], r['heightRangeM'], r['slopeDegMedianP95'])
print('peaks', [(p['waveVectorPerTile'], p['wavelengthM'], p['shareOfSlopePower']) for p in peaks[:8]]); print('bands', spectrum); print('strata peaks', strata)
