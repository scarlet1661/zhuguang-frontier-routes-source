# 砾环右壁 N1-N3 model (Claude): CPU composite of the DELIVERED FBX over the real Shipping frame. The scene's foundation574/rock00 is replaced by
# the FBX (read back from disk); pixels whose first hit moves (depth change > 2 cm) are re-shaded with the same fitted model as the design
# (lum_lin = a * max(0, n.s) * vis + b, fitted on unchanged rock pixels of the crop; star from the MAIN714 fit; vis = ray cast against the
# model scene); unchanged surfaces whose star shadow is released by the carve are ratio-relit; other pixels stay bit-identical.
# Usage: python m6_render.py <fbx> <view> <ss> <out png> <crop x0 y0 x1 y1>
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(os.path.dirname(HERE), 'drift'); sys.path.insert(0, D); import g1_scene as G
FBX, VIEW, SS, OUT = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]; CROP = [int(v) for v in sys.argv[5:9]]
S0 = G.scene(); names = list(S0); KR = names.index('foundation574/rock00'); S1 = dict(S0); S1['foundation574/rock00'] = G.loadfbx(FBX)
cam = G.cameras()[VIEW]; SDIR = np.array(json.load(open(os.path.join(D, 'light_probe.json')))['star']); SDIR /= np.linalg.norm(SDIR)
d0, o0, t0 = G.raster(cam, [S0[k] for k in names], ss=SS); d1, o1, t1 = G.raster(cam, [S1[k] for k in names], ss=SS)
x0, y0, x1, y1 = CROP; W, H = 1280 * SS, 720 * SS; FO = 640 / np.tan(np.radians(cam['fov'] / 2)) * SS; E, Bm = cam['eye'], cam['basis']
yy, xx = np.mgrid[y0 * SS:y1 * SS, x0 * SS:x1 * SS]; yy, xx = yy.ravel(), xx.ravel(); keep = (o0[yy, xx] == KR) | (o1[yy, xx] == KR); yy, xx = yy[keep], xx[keep]
Dv = Bm[0][None] + Bm[1][None] * ((xx[:, None] + .5 - W / 2) / FO) - Bm[2][None] * ((yy[:, None] + .5 - H / 2) / FO)
chg = (np.abs(d1[yy, xx] - d0[yy, xx]) > 0.02) & (o1[yy, xx] == KR)
P = E + Dv * d1[yy, xx][:, None]; R1 = S1['foundation574/rock00']; R0 = S0['foundation574/rock00']
def fnorm(T):
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); n /= np.linalg.norm(n, axis=1)[:, None]; return n * np.sign(((E - T.mean(1)) * n).sum(1))[:, None]
nn = np.zeros((len(yy), 3)); m1 = o1[yy, xx] == KR; nn[m1] = fnorm(R1[t1[yy, xx][m1]])
P0 = E + Dv * d0[yy, xx][:, None]; n0 = np.zeros((len(yy), 3)); m0 = o0[yy, xx] == KR; n0[m0] = fnorm(R0[t0[yy, xx][m0]])
SDv = SDIR
def tri_hit(Pp, tris, chunk=3000):
    v0, e1, e2 = tris[:, 0], tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]; out = np.zeros(len(Pp), bool)
    pv = np.cross(SDv, e2); det = (e1 * pv).sum(1); okd = np.abs(det) > 1e-12; inv = np.where(okd, 1 / np.where(okd, det, 1), 0)
    for s in range(0, len(Pp), 400):
        O_ = Pp[s:s + 400]; hit = np.zeros(len(O_), bool)
        for c in range(0, len(tris), chunk):
            sl = slice(c, c + chunk); tv = O_[:, None] - v0[None, sl]; u = (tv * pv[None, sl]).sum(-1) * inv[None, sl]
            qv = np.cross(tv, e1[None, sl]); v = (qv @ SDv) * inv[None, sl]; tt = (qv * e2[None, sl]).sum(-1) * inv[None, sl]
            hit |= ((u >= 0) & (v >= 0) & (u + v <= 1) & (tt > 0.05) & okd[None, sl]).any(1)
        out[s:s + 400] = hit
    return out
def corridor(T, Pp):
    lo = Pp.min(0) - 5; hi = Pp.max(0) + SDv * 900 + 5; lo2 = np.minimum(lo, hi); hi2 = np.maximum(Pp.max(0) + 5, hi)
    return T[(T.max(1) >= lo2).all(1) & (T.min(1) <= hi2).all(1)]
ALL1 = np.concatenate([S1[k] for k in names]); ALL0 = np.concatenate([S0[k] for k in names])
rng = np.random.default_rng(7); fit_idx = np.flatnonzero(~chg & m1); fit_idx = fit_idx[rng.permutation(len(fit_idx))[:60000]]; ci = np.flatnonzero(chg)
todo = np.concatenate([ci, fit_idx]); Pq = P[todo] + nn[todo] * 0.05; occ1 = corridor(ALL1, Pq)
nsq = nn[todo] @ SDv; vq = np.zeros(len(todo)); f = np.flatnonzero(nsq > 0); vq[f[~tri_hit(Pq[f], occ1)]] = 1; ns_q = np.maximum(0, nsq) * vq
img = np.asarray(Image.open(cam['image']).convert('RGB'), float) / 255; LIN = img ** 2.2; lum = LIN[yy // SS, xx // SS] @ [.2126, .7152, .0722]
nC = len(ci); A = np.stack([ns_q[nC:], np.ones(len(fit_idx))], 1); coef, *_ = np.linalg.lstsq(A, lum[fit_idx], rcond=None); r2 = 1 - ((A @ coef - lum[fit_idx]) ** 2).mean() / lum[fit_idx].var()
tint = LIN[yy // SS, xx // SS][fit_idx].mean(0); tint /= tint @ [.2126, .7152, .0722]
NEAR = np.asarray(Image.open(G.cameras()['approach-near']['image']).convert('RGB'), float) / 255; patch = (NEAR[330:600, 120:420] ** 2.2) @ [.2126, .7152, .0722]
from numpy.lib.stride_tricks import sliding_window_view as swv
TEX = np.clip(patch / np.maximum(swv(np.pad(patch, 12, mode='reflect'), (25, 25)).mean((-1, -2)), 1e-4), 0.6, 1.5); TS = 1 / 3.0
def tex(Pp, n):
    ax = np.argmax(np.abs(n), 1); u = np.where(ax == 0, Pp[:, 1], Pp[:, 0]); v = np.where(ax == 2, Pp[:, 1], Pp[:, 2])
    return TEX[(np.floor(v / TS) % TEX.shape[0]).astype(int), (np.floor(u / TS) % TEX.shape[1]).astype(int)]
val = np.clip(coef[0] * ns_q[:nC] + coef[1], 0, None)[:, None] * tint[None] * tex(P[ci], nn[ci])[:, None]
sub = np.repeat(np.repeat(LIN, SS, 0), SS, 1).copy(); sub[yy[ci], xx[ci]] = val
# unchanged surfaces: star shadow released by the carve (occluder removed) -> ratio relight
if nC:
    bx0, by0, bx1, by1 = xx[ci].min() - 40 * SS, yy[ci].min() - 40 * SS, xx[ci].max() + 40 * SS, yy[ci].max() + 40 * SS
    oi = np.flatnonzero(~chg & m1 & (xx >= bx0) & (xx <= bx1) & (yy >= by0) & (yy <= by1)); oi = oi[(nn[oi] @ SDv) > 0]; Po = P[oi] + nn[oi] * 0.05
    vo = ~tri_hit(Po, corridor(ALL0, Po)); vn = ~tri_hit(Po, corridor(ALL1, Po)); dif = vo != vn
    nso = np.maximum(0, nn[oi] @ SDv); ratio = (coef[0] * nso * vn + coef[1]) / np.maximum(coef[0] * nso * vo + coef[1], 1e-4)
    rel = oi[dif]; sub[yy[rel], xx[rel]] *= ratio[dif][:, None]
else: rel = np.array([], int); dif = np.array([], bool); vo = vn = dif
aft = sub.reshape(720, SS, 1280, SS, 3).mean((1, 3)); ch = np.zeros((H, W), bool); ch[yy[ci], xx[ci]] = True; ch[yy[rel], xx[rel]] = True; ch = ch.reshape(720, SS, 1280, SS).any((1, 3))
disp = lambda L: (np.clip(L, 0, 1) ** (1 / 2.2) * 255).round().astype(np.uint8); ORIG = np.asarray(Image.open(cam['image']).convert('RGB'))
A8 = np.where(ch[..., None], disp(aft), ORIG); Image.fromarray(A8).save(OUT)
dd = np.abs(A8.astype(int) - ORIG.astype(int)).sum(2); ys_, xs_ = np.nonzero(dd > 0)
lv = disp(val).astype(float) @ [.2126, .7152, .0722] if nC else np.array([0.0])
rep = dict(view=VIEW, fbx=os.path.basename(FBX), crop=CROP, ss=SS, fit=dict(a=float(coef[0]), b=float(coef[1]), r2=float(r2)), changedSubsamples=int(nC), changedPx=int(ch.sum()),
           shadowReleased=int((~vo & vn).sum()) if nC else 0, shadowAdded=int((vo & ~vn).sum()) if nC else 0, newLumMedian=round(float(np.median(lv)), 1),
           bbox=[int(xs_.min()), int(ys_.min()), int(xs_.max()), int(ys_.max())] if len(xs_) else None)
json.dump(rep, open(OUT[:-4] + '.json', 'w'), indent=1); print(json.dumps(rep))
