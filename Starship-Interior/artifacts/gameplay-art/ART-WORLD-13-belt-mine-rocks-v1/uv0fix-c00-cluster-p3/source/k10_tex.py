# ART-WORLD-13 texture read of reshape-c00-cluster-p1 (Claude): CPU render with the installed rock material at the MAIN713 approach-far camera.
# Material facts (Tools/Vessel471/native.py M_C03_Exterior): BC / N / ORM sampled with TexCoord[0] (UV0, wrap), BaseColor = BC x Tint;
# MI_W13_RockMass (Tint 1) on RockMain / RockB / RockC, MI_W13_RockLoose (Tint 0.92 / 0.90 / 0.88) on Boulder (candidate-rocks-p0 binding).
# Real inputs: T_W13_BeltRock_BC.png (sRGB, 2048 page), the meshes' authored normals and UV0 (installed FBX; reshaped = the delivered P1 FBX).
# Approximations: one directional key light fitted on the real frame (MAIN669) with gain / ambient fitted here on the installed rocks of the
# real frame (linear lstsq); no normal map, no ORM (AO / roughness / specular), no shadows, no AgX (display = linear^(1/2.2)); trilinear mip
# by per-triangle texel density; 2x2 supersampling.
# Usage: python k10_tex.py <survey.json> <p1 package dir | -> <fit json | fit> <out dir> <tag> [uvfix dir]
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image
from pathlib import Path
SVJ, P1, FIT, OUT, TAG = sys.argv[1:6]; FIX = sys.argv[6] if len(sys.argv) > 6 else None; os.makedirs(OUT, exist_ok=True)
LAB = Path(r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab'); GA = LAB.parent / 'Starship-Interior/artifacts/gameplay-art/ART-WORLD-13-belt-mine-rocks-v1'
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import k8_attr as KA
S = json.load(open(SVJ, encoding='utf-8')); cam = S['camera']; E = np.array(cam['eyeCm']) / 100.0; BAS = np.array(cam['basis']); LT = S['light']
SD = np.array(LT['towardsLightUe']); SD /= np.linalg.norm(SD)
layout = json.load(open(LAB / 'Content/World428/Data/environment571.json', encoding='utf-8-sig'))['instances']
SRC = {k: GA / ('candidate-rocks-p0/fbx/SM_W04_Mine_%s.fbx' % k) for k in ('RockMain', 'RockB', 'RockC', 'Boulder')}
NOTCH = GA / 'candidate-c00-rim-notch-p0/fbx/SM_W04_Mine_RockMain_C00Notch.fbx'
TINT = {'RockMain': (1, 1, 1), 'RockB': (1, 1, 1), 'RockC': (1, 1, 1), 'Boulder': (0.92, 0.90, 0.88)}
repl = {}
if P1 != '-':
    M = json.load(open(os.path.join(P1, 'data', 'mapping.json'), encoding='utf-8'))
    for iid, r in M['instances'].items(): repl[iid] = os.path.join(P1, r['proposedDisplay']['fbx'])
if FIX:
    for f in os.listdir(os.path.join(FIX, 'fbx')):
        iid = next(k for k, v in repl.items() if os.path.basename(v)[:-4] in f or f.startswith(os.path.basename(v)[:-4]))
        repl[iid] = os.path.join(FIX, 'fbx', f)
# texture pyramid (linear)
bc = np.asarray(Image.open(GA / 'candidate-rocks-p0/textures/T_W13_BeltRock_BC.png').convert('RGB'), np.float32) / 255.0
lin = np.where(bc <= 0.04045, bc / 12.92, ((bc + 0.055) / 1.055) ** 2.4)
PYR = [lin]
while PYR[-1].shape[0] > 1: a = PYR[-1]; PYR.append(a.reshape(a.shape[0] // 2, 2, a.shape[1] // 2, 2, 3).mean((1, 3)))
def bilinear(img, u, v):
    h, w = img.shape[:2]; x = u * w - .5; y = v * h - .5; x0 = np.floor(x).astype(int); y0 = np.floor(y).astype(int); fx = (x - x0)[:, None]; fy = (y - y0)[:, None]
    g = lambda yy, xx: img[yy % h, xx % w]
    return (g(y0, x0) * (1 - fx) + g(y0, x0 + 1) * fx) * (1 - fy) + (g(y0 + 1, x0) * (1 - fx) + g(y0 + 1, x0 + 1) * fx) * fy
def sample(u, v, lod):
    lod = np.clip(lod, 0, len(PYR) - 1); l0 = np.floor(lod).astype(int); t = (lod - l0)[:, None]; out = np.zeros((len(u), 3), np.float32)
    for L in np.unique(l0):
        m = l0 == L; a = bilinear(PYR[L], u[m], v[m]); b = bilinear(PYR[min(L + 1, len(PYR) - 1)], u[m], v[m]); out[m] = a * (1 - t[m]) + b * t[m]
    return out
SS = 2; Wd, Ht = 1280 * SS, 720 * SS; FOC = Wd / 2 / np.tan(np.radians(cam['fov'] / 2))
depth = np.full((Ht, Wd), np.inf); nrm = np.zeros((Ht, Wd, 3), np.float32); uvb = np.zeros((Ht, Wd, 2), np.float32); lodb = np.zeros((Ht, Wd), np.float32)
oid = np.full((Ht, Wd), -1, np.int16); tri = np.full((Ht, Wd), -1, np.int32)
def draw(T, N, U, k):
    cs = (T - E) @ BAS.T; z = cs[..., 0]; ok = (z > 1).all(1); idx = np.flatnonzero(ok)
    cs, N, U = cs[ok], N[ok], U[ok]; z = cs[..., 0]
    xy = np.stack([Wd / 2 + FOC * cs[..., 1] / z, Ht / 2 - FOC * cs[..., 2] / z], -1)
    lo = np.maximum(0, np.ceil(xy.min(1) - .5).astype(int)); hi = np.minimum([Wd - 1, Ht - 1], np.floor(xy.max(1) - .5).astype(int))
    for i in np.flatnonzero((hi >= lo).all(1)):
        x0, y0 = lo[i]; x1, y1 = hi[i] + 1; a, b, c = xy[i]; u, v = b - a, c - a; det = u[0] * v[1] - u[1] * v[0]
        if abs(det) < 1e-12: continue
        yy, xx = np.mgrid[y0:y1, x0:x1]; px, py = xx + .5 - a[0], yy + .5 - a[1]
        s = (px * v[1] - py * v[0]) / det; t = (u[0] * py - u[1] * px) / det; ins = (s >= 0) & (t >= 0) & (s + t <= 1)
        if not ins.any(): continue
        w0, w1, w2 = (1 - s - t) / z[i, 0], s / z[i, 1], t / z[i, 2]; inv = w0 + w1 + w2; d = np.where(ins, 1 / inv, np.inf)
        cur = depth[y0:y1, x0:x1]; win = d < cur
        if not win.any(): continue
        n = (w0[..., None] * N[i, 0] + w1[..., None] * N[i, 1] + w2[..., None] * N[i, 2]) / inv[..., None]
        uv = (w0[..., None] * U[i, 0] + w1[..., None] * U[i, 1] + w2[..., None] * U[i, 2]) / inv[..., None]
        auv = abs((U[i, 1, 0] - U[i, 0, 0]) * (U[i, 2, 1] - U[i, 0, 1]) - (U[i, 2, 0] - U[i, 0, 0]) * (U[i, 1, 1] - U[i, 0, 1])) * 2048 * 2048
        lod = 0.5 * np.log2(max(auv / max(abs(det), 1e-9), 1e-9))
        cur[win] = d[win]; nrm[y0:y1, x0:x1][win] = n[win]; uvb[y0:y1, x0:x1][win] = uv[win]; lodb[y0:y1, x0:x1][win] = lod; oid[y0:y1, x0:x1][win] = k; tri[y0:y1, x0:x1][win] = idx[i]
names, tints = [], []
for k, row in enumerate(layout):
    names.append(row['id']); kind = row['asset'].split('_')[-1]; tints.append(TINT[kind])
    path = repl.get(row['id']) or (NOTCH if row.get('visualAsset', '').endswith('C00Notch') else SRC[kind])
    m = KA.unpack(str(path)); AX = np.array([row[q + 'AxisUe'] for q in 'xyz'])
    V = (np.array(row['locationUeCm']) + m['vertices'][:, [1, 0, 2]] * row['scale'] @ AX) / 100.0
    N = m['normals'][..., [1, 0, 2]] @ AX; N /= np.linalg.norm(N, axis=-1)[..., None]
    draw(V[m['indices']], N, m['uv'], k)
hit = np.isfinite(depth); n = nrm / np.maximum(np.linalg.norm(nrm, axis=-1), 1e-9)[..., None]; ndl = np.maximum(0, n @ SD)
alb = np.zeros((Ht, Wd, 3), np.float32); hy, hx = np.nonzero(hit); u, v = uvb[hy, hx, 0], 1 - uvb[hy, hx, 1]
alb[hy, hx] = sample(u, v, lodb[hy, hx] - np.log2(SS) * 0) * np.array(tints)[oid[hy, hx]]
real = np.asarray(Image.open(cam['image']).convert('RGB'), np.float32)
def down(a): return a.reshape(720, SS, 1280, SS, *a.shape[2:]).mean((1, 3))
if FIT == 'fit':
    # fit linear radiance = alb * (A + B ndl) to the real frame's installed rock pixels in the cluster window (full coverage only, HUD excluded)
    cov = down(hit.astype(np.float32)); A1 = down(alb); B1 = down(alb * ndl[..., None])
    m = (cov == 1); m[:, :240] = m[:, 480:] = False; m[200:] = False; m[12:50, 15:295] = False
    rl = (real / 255.0) ** 2.2
    X = np.stack([A1[m].ravel(), B1[m].ravel()], 1); y = rl[m].ravel(); co, res, *_ = np.linalg.lstsq(X, y, rcond=None)
    pred = X @ co; r2 = 1 - ((pred - y) ** 2).mean() / y.var()
    fit = dict(A=float(co[0]), B=float(co[1]), r2=float(r2), pixels=int(m.sum()), note='linear radiance = BC_lin * Tint * (A + B max(0, n.s)); display = 255 linear^(1/2.2)')
    json.dump(fit, open(os.path.join(OUT, 'fit.json'), 'w'), indent=1); print('fit', fit)
else: fit = json.load(open(FIT))
rad = alb * (fit['A'] + fit['B'] * ndl[..., None]); disp = 255 * np.clip(rad, 0, 1) ** (1 / 2.2)
np.savez_compressed(os.path.join(OUT, TAG + '_tex.npz'), oid=oid, tri=tri, disp=disp.astype(np.float32), depth=np.where(hit, depth, -1).astype(np.float32), names=np.array(json.dumps(names)))
cov = down(hit.astype(np.float32)); g = down(np.where(hit[..., None], disp, 0))
sky = np.median(real[(cov == 0) & (real.sum(2) < 30)], 0)
WIN = np.zeros((720, 1280), bool); WIN[0:200, 240:480] = True; HUD = np.zeros((720, 1280), bool); HUD[12:50, 15:295] = True; USE = WIN & ~HUD
out = np.where(USE[..., None], np.clip(g + (1 - cov)[..., None] * sky, 0, 255), real).round().astype(np.uint8)
Image.fromarray(out).save(os.path.join(OUT, 'approach-far_tex_%s_720.png' % TAG)); print('rendered', TAG)
