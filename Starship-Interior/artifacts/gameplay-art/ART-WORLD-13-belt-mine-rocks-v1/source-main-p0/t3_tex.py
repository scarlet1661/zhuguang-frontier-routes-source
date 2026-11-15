# ART-WORLD-13 candidate-rocks-p0 (Claude, MAIN568 main): bakes the 2048 page T_W13_BeltRock (BC / N / ORM) for the unique UV0 of t3_build.py.
# Every texel takes the piece-local UE position (metres) and the interpolated authored normal of its triangle and evaluates 3D fields there, so the content is
# continuous across chart edges and scales with the instance:
#   lithology   bedding bands along a tilted plane (thickness ~2.5-13 m on the rock bodies, ~0.8-3.7 m on the boulder), warped by low-frequency noise; four
#               classes (tan / grey / umber / buff, linear luminance ~0.13-0.41) so the zones still read in greyscale; plus 50-100 m weathering zones (+-25 %);
#               no metal, no glow; page mean albedo kept at the installed rock grey (~0.30 / 0.27 / 0.24)
#   fracture    two directional joint families across the bedding (70 degrees apart, irregular spacing ~6-35 m on the bodies) that fade in and out along their run;
#               every (joint, joint, bed) block gets its own tone (+-10 %) and height offset; the joints themselves are wide soft grooves (>= 4 texels), only 8 %
#               darker - the read comes from the blocks, never from drawn black lines
#   reuse       the MAIN429 T_W04_Rock BC x the accepted MAIN566 cut-face tint is the colour start: the page mean is set to 0.875 x that mean luminance (weathered
#               bodies a little below the fresh cut = the installed rock grey); the W04 image itself is not tiled into the page (its 8 m repeat read as a dot grid)
#   dust        only on the three rock bodies (upright instances): a little pale regolith on up-facing ground, broken by noise; the tumbling boulders get none
#   no sun      nothing depends on a light direction; AO is only a mild groove term
# Height -> normal: central differences of the 3D height along the per-texel tangent frame (T = image right, B = image down, both orthogonal to the interpolated
# normal, B = +-N x T as the engine's MikkTSpace builds it), stored DirectX (green = image-down component), no green flip. BC sRGB-encoded once; ORM linear.
# Usage: python t3_tex.py <build dir> <out dir>
import sys, os, json, hashlib, math
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True
WORK, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig'))
CT = jl(os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-13-belt-mine-rocks-main568.json')); BR = jl(os.path.join(WORK, 'build-report.json')); N = BR['page']
W04BC = [r for r in CT['reuse'] if r['path'].endswith('T_W04_Rock_BC.png')][0]; assert sha(W04BC['path']) == W04BC['sha256']
lin = lambda c: np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4); srgb = lambda l: np.where(l <= .0031308, l * 12.92, 1.055 * np.power(np.clip(l, 0, None), 1 / 2.4) - .055)
LUMW = np.array([0.2126, 0.7152, 0.0722])
CUTTINT = np.array([1.64, 1.48, 1.31])                                                                         # the accepted MAIN566 cut face: T_W04_Rock BC x this tint
CUTMEAN = lin(np.asarray(Image.open(W04BC['path']).convert('RGB'), dtype=np.float64) / 255.0).reshape(-1, 3).mean(0) * CUTTINT
TARGET_LUM = 0.875 * float(CUTMEAN @ LUMW)                                                                      # weathered bodies a little below the fresh cut (= the installed rock grey)
# ------------------------------------------------------------------ noise
M64 = np.uint64
def hsh(ix, iy, iz, salt):
    x = (ix.astype(np.int64).astype(M64) * M64(0x9E3779B97F4A7C15)) ^ (iy.astype(np.int64).astype(M64) * M64(0xC2B2AE3D27D4EB4F)) ^ (iz.astype(np.int64).astype(M64) * M64(0x165667B19E3779F9)) ^ M64(salt * 0x27D4EB2F165667C5 & 0xFFFFFFFFFFFFFFFF)
    x ^= x >> M64(31); x *= M64(0x7FB5D329728EA185); x ^= x >> M64(27); x *= M64(0x81DADEF4BC2DD44D); x ^= x >> M64(33)
    return (x >> M64(11)).astype(np.float64) / float(1 << 53)
def vnoise(p, salt):
    b = np.floor(p); f = p - b; f = f * f * (3 - 2 * f); b = b.astype(np.int64); out = 0.0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2]); out = out + w * hsh(b[:, 0] + dx, b[:, 1] + dy, b[:, 2] + dz, salt)
    return out
def fbm(p, salt, oct=4):
    a, s, t = 0.5, 1.0, 0.0
    for o in range(oct): t = t + a * vnoise(p * s + 17.3 * o, salt + 101 * o); s *= 2.03; a *= 0.5
    return t / (1 - 0.5 ** oct)
sst = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def seq(rng, mean, lo=-160.0, hi=160.0):
    b = [lo]
    while b[-1] < hi: b.append(b[-1] + mean * (0.35 + 1.3 * rng.random()))
    return np.array(b)
# ------------------------------------------------------------------ look
CLS = {'tan': ((0.340, 0.295, 0.245), 0.86, 0.10, 0.37), 'grey': ((0.250, 0.245, 0.235), 0.82, 0.0, 0.25), 'umber': ((0.150, 0.122, 0.100), 0.90, -0.12, 0.18), 'buff': ((0.440, 0.410, 0.360), 0.92, 0.15, 0.20)}
DUST = np.array([0.375, 0.345, 0.305])
P = {'SM_W04_Mine_RockMain': dict(seed=11, bed=(0.20, 0.30, 1.0), band=8.0, warp=(35.0, 4.0), joint=(19.0, 27.0), jwarp=(25.0, 1.5), jmask=45.0, crack=1.20, fine=2.5, dust=True, hs=1.0),
     'SM_W04_Mine_RockB': dict(seed=23, bed=(-0.35, 0.10, 1.0), band=7.0, warp=(30.0, 3.5), joint=(16.0, 23.0), jwarp=(22.0, 1.3), jmask=40.0, crack=1.20, fine=2.5, dust=True, hs=1.0),
     'SM_W04_Mine_RockC': dict(seed=37, bed=(0.10, -0.40, 1.0), band=7.0, warp=(30.0, 3.5), joint=(16.0, 23.0), jwarp=(22.0, 1.3), jmask=40.0, crack=1.20, fine=2.5, dust=True, hs=1.0),
     'SM_W04_Mine_Boulder': dict(seed=53, bed=(0.50, 0.20, 1.0), band=2.2, warp=(10.0, 1.0), joint=(4.5, 6.5), jwarp=(6.0, 0.4), jmask=11.0, crack=0.45, fine=0.9, dust=False, hs=0.35)}
class Look:
    def __init__(s, k):
        s.k = k; d = np.array(k['bed']) / np.linalg.norm(k['bed']); e1 = np.cross(d, [0, 0, 1.0]); e1 /= np.linalg.norm(e1); e2 = np.cross(d, e1); s.frame = [e1, e2, d]
        a = math.radians(70.0); s.jn = [e1, math.cos(a) * e1 + math.sin(a) * e2]                                  # two joint families across the bedding, 70 degrees apart
        rng = np.random.default_rng(k['seed']); s.lo = -160.0; s.res = 0.01; names = list(CLS); wts = np.array([CLS[n][3] for n in names])
        bounds = seq(rng, k['band']); cl = rng.choice(len(names), size=len(bounds), p=wts / wts.sum()); x = s.lo + s.res * np.arange(int(320.0 / s.res) + 1); idx = np.clip(np.searchsorted(bounds, x, 'right') - 1, 0, len(cl) - 1)
        col = np.array([CLS[names[c]][0] for c in cl])[idx]; rough = np.array([CLS[names[c]][1] for c in cl])[idx]; hard = np.array([CLS[names[c]][2] for c in cl])[idx]
        sg = 0.12 * k['band'] / 4.5; ker = np.exp(-0.5 * (np.arange(-int(4 * sg / s.res), int(4 * sg / s.res) + 1) * s.res / sg) ** 2); ker /= ker.sum()
        sm = lambda a: np.convolve(np.pad(a, len(ker) // 2, mode='edge'), ker, 'valid')
        s.col = np.stack([sm(col[:, i]) for i in range(3)], 1); s.rough = sm(rough); s.hard = sm(hard); s.bidx = idx.astype(np.int64)
        def dist(bd): j = np.clip(np.searchsorted(bd, x), 1, len(bd) - 1); return np.minimum(np.abs(x - bd[j - 1]), np.abs(bd[j] - x))
        s.bdist = dist(bounds); s.jd, s.ji = [], []
        s.jointCounts = []
        for m in k['joint']: jb = seq(rng, m); s.jd.append(dist(jb)); s.ji.append(np.clip(np.searchsorted(jb, x, 'right') - 1, 0, len(jb) - 1).astype(np.int64)); s.jointCounts.append(len(jb))
        s.classes = {names[c]: int((cl == c).sum()) for c in range(len(names))}
    def lut(s, a, sv): i = np.clip((sv - s.lo) / s.res, 0, len(a) - 1.001); i0 = i.astype(int); t = i - i0; return a[i0] * (1 - t)[..., None] + a[i0 + 1] * t[..., None] if a.ndim > 1 else a[i0] * (1 - t) + a[i0 + 1] * t
    def near(s, a, sv): return a[np.clip(np.rint((sv - s.lo) / s.res).astype(np.int64), 0, len(a) - 1)]
    def strata(s, p): k = s.k; return p @ s.frame[2] + k['warp'][1] * 2 * (fbm(p / k['warp'][0], k['seed'] + 1) - 0.5)
    def joints(s, p, sv):
        """two directional joint families: soft grooves that fade in and out along their run; block id from (joint, joint, bed) indices"""
        k = s.k; w = k['crack']; crack = 0.0; att = 1.0; ids = []
        for j in range(2):
            t = p @ s.jn[j] + k['jwarp'][1] * 2 * (fbm(p / k['jwarp'][0], k['seed'] + 31 + j, 3) - 0.5); dj = s.lut(s.jd[j], t); ids.append(s.near(s.ji[j], t))
            mask = sst(0.46, 0.62, fbm(p / k['jmask'], k['seed'] + 41 + j, 3)); crack = np.maximum(crack, (1 - sst(0, w, dj)) * mask); att = att * sst(0, 1.2 * w, dj)
        bid = hsh(ids[0], ids[1], s.near(s.bidx, sv), k['seed'] + 7)
        return crack, att, bid, ids
    def height(s, p, n):
        k = s.k; sv = s.strata(p); crack, att, bid, ids = s.joints(p, sv); bcr = 1 - sst(0, 0.5 * k['crack'], s.lut(s.bdist, sv))
        blk = ((bid - 0.5) * 0.6 + 0.5 * (fbm(p / 8.0 + 13.0 * bid[:, None], k['seed'] + 9, 2) - 0.5)) * att                    # each joint block its own offset and undulation
        h = s.lut(s.hard, sv) + blk - 0.22 * crack - 0.10 * bcr + 0.10 * (fbm(p / k['fine'], k['seed'] + 5, 3) - 0.5)
        return h * k['hs'], (sv, bid, crack, bcr)
    def shade(s, p, n):
        k = s.k; h, (sv, bid, crack, bcr) = s.height(p, n); col = s.lut(s.col, sv)
        hue = fbm(p / 60.0, k['seed'] + 13, 3); warm = np.array([1.04, 1.0, 0.94]); cool = np.array([0.96, 1.0, 1.05]); col = col * (warm + (cool - warm) * hue[:, None])
        f = (1 + 0.50 * (fbm(p / 70.0, k['seed'] + 29, 3) - 0.5)) * (1 + 0.16 * (fbm(p / 14.0, k['seed'] + 17) - 0.5)) * (1 + 0.20 * (bid - 0.5)) * (1 + 0.10 * (fbm(p / k['fine'], k['seed'] + 5, 3) - 0.5)) * (1 - 0.08 * crack) * (1 - 0.10 * bcr)
        col = col * f[:, None]; rough = s.lut(s.rough, sv) + 0.05 * (fbm(p / 9.0, k['seed'] + 19, 3) - 0.5); rough = rough + (0.95 - rough) * crack
        if k['dust']:
            m = sst(0.35, 0.85, n[:, 2]) * (0.55 + 0.45 * fbm(p / 9.0, k['seed'] + 23, 3)) * 0.45 * (1 - crack); col = col * (1 - m)[:, None] + DUST * m[:, None]; rough = rough + (0.95 - rough) * m
        ao = 1 - 0.30 * crack - 0.12 * bcr
        return col, rough, ao
# ------------------------------------------------------------------ raster + bake
Z = np.load(os.path.join(WORK, 'bake-input.npz')); A = np.zeros((N, N, 3)); R = np.zeros((N, N)); AO = np.ones((N, N)); NM = np.zeros((N, N, 3)); NM[..., 2] = 1; HAVE = np.zeros((N, N), bool)
SEL = {}; REP = {'schema': 't3-tex/1', 'page': N, 'w04ToneSource': {'path': os.path.relpath(W04BC['path'], GAME).replace(os.sep, '/'), 'sha256': W04BC['sha256'], 'use': 'colour start only: its mean x the MAIN566 cut-face tint anchors the page mean (not tiled into the page)'}, 'pieces': {}}
for name, k in P.items():
    pos = Z[name + '|pos'] / 100.0; nrm = Z[name + '|nrm']; px = Z[name + '|px']; L = Look(k); nt = len(pos); best = np.full((N, N), -1e9); tri = np.full((N, N), -1, np.int64)
    for t in range(nt):
        q = px[t]; x0, y0 = np.floor(q.min(0) - 1).astype(int); x1, y1 = np.ceil(q.max(0) + 1).astype(int); xs, ys = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1)); c = np.stack([xs + 0.5, ys + 0.5], -1)
        D = np.array([q[1] - q[0], q[2] - q[0]]).T; bc = np.linalg.solve(D, (c - q[0]).reshape(-1, 2).T).T; b = np.c_[1 - bc.sum(1), bc]; alt = 2 * abs(np.linalg.det(D)) / np.max([np.linalg.norm(q[i] - q[(i + 1) % 3]) for i in range(3)])
        sc = b.min(1) * alt; ok = sc > -1.0; yy, xx = ys.reshape(-1)[ok], xs.reshape(-1)[ok]; ok2 = sc[ok] > best[yy, xx]; best[yy[ok2], xx[ok2]] = sc[ok][ok2]; tri[yy[ok2], xx[ok2]] = t
    ys, xs = np.nonzero(tri >= 0); tt = tri[ys, xs]; c = np.stack([xs + 0.5, ys + 0.5], 1); q = px[tt]; D = np.stack([q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]], 2)
    bc = np.linalg.solve(D, (c - q[:, 0])[..., None])[..., 0]; b = np.c_[1 - bc.sum(1), bc]; P3 = (pos[tt] * b[..., None]).sum(1); Nn = (nrm[tt] * b[..., None]).sum(1); Nn /= np.linalg.norm(Nn, axis=1, keepdims=True)
    E = np.stack([pos[tt, 1] - pos[tt, 0], pos[tt, 2] - pos[tt, 0]], 2); J = E @ np.linalg.inv(D); Tr = J[:, :, 0]; Bd = J[:, :, 1]                     # dP/dx (image right), dP/dy (image down)
    T = Tr - (Tr * Nn).sum(1, keepdims=True) * Nn; T /= np.linalg.norm(T, axis=1, keepdims=True); Bx = np.cross(Nn, T); Bx *= np.sign((Bx * Bd).sum(1))[:, None]
    texm = np.median(np.linalg.norm(Tr, axis=1)); eps = 0.5 * texm; CH = 150000; cols, rgh, aos, nts = [], [], [], []
    for i in range(0, len(P3), CH):
        p, n, tg, bt = P3[i:i + CH], Nn[i:i + CH], T[i:i + CH], Bx[i:i + CH]; col, r, ao = L.shade(p, n)
        dt = (L.height(p + eps * tg, n)[0] - L.height(p - eps * tg, n)[0]) / (2 * eps); db = (L.height(p + eps * bt, n)[0] - L.height(p - eps * bt, n)[0]) / (2 * eps)
        v = np.stack([-0.8 * dt, -0.8 * db, np.ones(len(p))], 1); v /= np.linalg.norm(v, axis=1, keepdims=True); cols.append(col); rgh.append(r); aos.append(ao); nts.append(v)
    A[ys, xs] = np.concatenate(cols); R[ys, xs] = np.concatenate(rgh); AO[ys, xs] = np.concatenate(aos); NM[ys, xs] = np.concatenate(nts); HAVE[ys, xs] = True
    SEL[name] = (ys[best[ys, xs] >= 0], xs[best[ys, xs] >= 0]); REP['pieces'][name] = {'texels': int(len(ys)), 'look': {kk: (list(v) if isinstance(v, tuple) else v) for kk, v in k.items()}, 'beddingBands': L.classes, 'jointLines': L.jointCounts, 'cmPerTexel': round(float(texm * 100), 2)}
# one page-wide factor: the mean albedo of the covered texels -> TARGET_LUM (the installed weathered rock grey, below the accepted fresh cut face)
GAIN = TARGET_LUM / float(A[HAVE].mean(0) @ LUMW); A *= GAIN; REP['albedoAnchor'] = {'cutFaceMeanLinear': CUTMEAN.round(4).tolist(), 'targetLuminance': round(TARGET_LUM, 4), 'gain': round(GAIN, 4)}
for name, (ys, xs) in SEL.items():
    al = A[ys, xs]; lum = al @ LUMW; tilt = np.degrees(np.arccos(np.clip(NM[ys, xs][:, 2], -1, 1)))
    REP['pieces'][name].update({'meanAlbedoLinear': al.mean(0).round(4).tolist(), 'luminanceP5P50P95': np.percentile(lum, [5, 50, 95]).round(4).tolist(), 'roughnessP5P95': np.percentile(R[ys, xs], [5, 95]).round(3).tolist(),
                                'normalTiltDegP50P95': np.percentile(tilt, [50, 95]).round(2).tolist()})
    print(name, len(ys), 'albedo', REP['pieces'][name]['meanAlbedoLinear'], 'lum', REP['pieces'][name]['luminanceP5P50P95'], 'tilt', REP['pieces'][name]['normalTiltDegP50P95'], REP['pieces'][name]['beddingBands'])
# ------------------------------------------------------------------ gutters: 8 dilation steps, then push-pull for the empty rest
def fill(arrs, have):
    have = have.copy()
    for _ in range(8):
        acc = [np.zeros_like(a) for a in arrs]; cnt = np.zeros(have.shape)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dx == dy == 0: continue
                hv = np.roll(np.roll(have, dy, 0), dx, 1); cnt += hv
                for a, s in zip(arrs, acc): s += np.roll(np.roll(a, dy, 0), dx, 1) * (hv[..., None] if a.ndim == 3 else hv)
        new = (~have) & (cnt > 0)
        for a, s in zip(arrs, acc): a[new] = (s[new] / (cnt[new][:, None] if a.ndim == 3 else cnt[new]))
        have |= new
    levels = [(arrs, have)]
    while levels[-1][1].shape[0] > 1:
        a0, h0 = levels[-1]; hw = h0.reshape(h0.shape[0] // 2, 2, h0.shape[1] // 2, 2).astype(float); w = hw.sum((1, 3))
        a1 = [((a * (h0[..., None] if a.ndim == 3 else h0)).reshape(h0.shape[0] // 2, 2, h0.shape[1] // 2, 2, *a.shape[2:]).sum((1, 3)) / np.maximum(w, 1e-9)[(...,) + ((None,) if a.ndim == 3 else ())]) for a in a0]
        levels.append((a1, w > 0))
    for lv in range(len(levels) - 2, -1, -1):
        a0, h0 = levels[lv]; a1, _ = levels[lv + 1]
        for a, b in zip(a0, a1): up = np.repeat(np.repeat(b, 2, 0), 2, 1); a[~h0] = up[~h0]
        levels[lv] = (a0, np.ones_like(h0))
    return arrs
fill([A, R, AO, NM], HAVE); NM /= np.linalg.norm(NM, axis=2, keepdims=True)
BC = np.clip(np.rint(srgb(np.clip(A, 0, 1)) * 255), 0, 255).astype(np.uint8); NMi = np.clip(np.rint((NM * .5 + .5) * 255), 0, 255).astype(np.uint8)
ORM = np.clip(np.rint(np.dstack([np.clip(AO, 0, 1), np.clip(R, .05, 1), np.zeros((N, N))]) * 255), 0, 255).astype(np.uint8)
names = {'BC': 'T_W13_BeltRock_BC.png', 'N': 'T_W13_BeltRock_N.png', 'ORM': 'T_W13_BeltRock_ORM.png'}
for kk, im in (('BC', BC), ('N', NMi), ('ORM', ORM)): Image.fromarray(im).save(os.path.join(OUT, names[kk]))
REP.update({'files': {kk: {'file': v, 'sha256': sha(os.path.join(OUT, v))} for kk, v in names.items()}, 'encoding': {'BC': 'sRGB (linear encoded once); sRGB on, Default (DXT1)', 'N': 'DirectX (green = image-down); Normalmap (BC5), no green flip', 'ORM': 'linear R AO, G roughness, B metallic 0; Masks (DXT1)'},
            'approxGpuMiBWithMips': round(N * N * (0.5 + 1.0 + 0.5) * 4 / 3 / 2 ** 20, 2), 'metallicMax': int(ORM[..., 2].max()), 'coveredTexels': int(HAVE.sum()), 'gutter': '8 dilation steps then push-pull fill of the whole page (mip-safe)'})
json.dump(REP, open(os.path.join(OUT, 'tex-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('TEX', REP['approxGpuMiBWithMips'], 'MiB', REP['coveredTexels'])
