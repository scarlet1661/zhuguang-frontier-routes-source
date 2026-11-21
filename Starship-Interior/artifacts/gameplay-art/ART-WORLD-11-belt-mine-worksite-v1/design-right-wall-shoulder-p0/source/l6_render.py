# 砾环 right wall N1-N3 (Claude): CSG design composite v3. Convex cutters (half-space sets, site m) remove rock from the installed mother rock
# (Foreground660) INSIDE its envelope. Per sample ray the visible point is the first point inside rock and outside every cutter (rock solid behind
# its outer face). New faces = cutter faces the ray exits through, normal = -outward cutter normal.
# Shading fitted on the real frame's rock pixels of the crop: lum_lin = a * max(0, n.s) * vis + b (star toward-light from the MAIN714 fit,
# validated on this frame in MAIN717). vis = ray cast toward the star against (kept original triangles) + (the carved solid: points >= 0.8 m
# inside the original wall heightfield seen from +x and outside every cutter). New surfaces take the rock tint and a texture modulation from
# the frame's lit rock. Unchanged pixels stay bit-identical.
# Usage: python l6_render.py <params.json> <view approach-near|approach-far> <ss> <out png> [crop x0 y0 x1 y1]
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(os.path.dirname(HERE), 'drift'); sys.path.insert(0, D); import g1_scene as G
ARGV = sys.argv[:]; sys.argv = [sys.argv[0]]
PR = json.load(open(ARGV[1])); VIEW = ARGV[2]; SS = int(ARGV[3]); OUT = ARGV[4]; CROP = [int(v) for v in ARGV[5:9]] if len(ARGV) > 8 else [820, 190, 1200, 480]
S = G.scene(); names = list(S); cam = G.cameras()[VIEW]; R = S['foundation574/rock00']; KR = names.index('foundation574/rock00')
SDIR = np.array(json.load(open(os.path.join(D, 'light_probe.json')))['star']); SDIR = SDIR / np.linalg.norm(SDIR)
CUT = [dict(n=np.array([p[:3] for p in c['planes']], float), d=np.array([p[3] for p in c['planes']], float)) for c in PR['cutters']]
for c in CUT: L = np.linalg.norm(c['n'], axis=1); c['n'] /= L[:, None]; c['d'] /= L
def inside(P, eps=1e-6):
    m = np.zeros(len(P), bool)
    for c in CUT: m |= ((P @ c['n'].T) <= c['d'][None] + eps).all(1)
    return m
def interval(O, Dv, c):
    t0 = np.full(len(O), -np.inf); t1 = np.full(len(O), np.inf); exitp = np.full(len(O), -1)
    for k, (n, d) in enumerate(zip(c['n'], c['d'])):
        dn = Dv @ n; on = O @ n
        with np.errstate(divide='ignore', invalid='ignore'):
            t = (d - on) / dn
        ent = dn < 0; ext = dn > 0; par = dn == 0
        t0 = np.where(ent, np.maximum(t0, t), t0)
        upd = ext & (t < t1); t1 = np.where(upd, t, t1); exitp = np.where(upd, k, exitp)
        bad = par & (on > d); t0 = np.where(bad, np.inf, t0)
    return t0, t1, exitp
# --- wall heightfield seen from +x (cached), for the carved-solid shadow test
HF = os.path.join(HERE, 'hf_wall.npz'); GY = np.arange(-110.0, -19.0, 1.0); GZ = np.arange(-75.0, 1.0, 1.0)
if os.path.exists(HF): SX = np.load(HF)['sx']
else:
    import g6_limit as L6
    Y_, Z_ = np.meshgrid(GY, GZ, indexing='ij'); O_ = np.stack([np.full(Y_.size, 700.0), Y_.ravel(), Z_.ravel()], 1)
    tt, _ = L6.first_hit(O_, np.tile([[-1.0, 0, 0]], (len(O_), 1)), R); SX = (700 - tt).reshape(Y_.shape); np.savez(HF, sx=SX)
def solid(Q):
    fy = (Q[:, 1] - GY[0]); fz = (Q[:, 2] - GZ[0]); ok = (fy >= 0) & (fy <= len(GY) - 1.001) & (fz >= 0) & (fz <= len(GZ) - 1.001)
    iy = np.clip(fy.astype(int), 0, len(GY) - 2); iz = np.clip(fz.astype(int), 0, len(GZ) - 2); ay = np.clip(fy - iy, 0, 1); az = np.clip(fz - iz, 0, 1)
    s = SX[iy, iz] * (1 - ay) * (1 - az) + SX[iy + 1, iz] * ay * (1 - az) + SX[iy, iz + 1] * (1 - ay) * az + SX[iy + 1, iz + 1] * ay * az
    return ok & np.isfinite(s) & (Q[:, 0] <= s - 0.8) & ~inside(Q)
# --- raster original scene; rays of rock pixels in the crop
depth, oid, tri = G.raster(cam, [S[k] for k in names], ss=SS)
x0, y0, x1, y1 = CROP; W, H = 1280 * SS, 720 * SS; FO = 640 / np.tan(np.radians(cam['fov'] / 2)) * SS; E, Bm = cam['eye'], cam['basis']
yy, xx = np.mgrid[y0 * SS:y1 * SS, x0 * SS:x1 * SS]; yy, xx = yy.ravel(), xx.ravel(); rock = oid[yy, xx] == KR; yy, xx = yy[rock], xx[rock]
Dv = Bm[0][None] + Bm[1][None] * ((xx[:, None] + .5 - W / 2) / FO) - Bm[2][None] * ((yy[:, None] + .5 - H / 2) / FO)
Dn = Dv / np.linalg.norm(Dv, axis=1)[:, None]; t = depth[yy, xx] * np.linalg.norm(Dv, axis=1)
O = np.repeat(E[None], len(Dn), 0); face = np.full(len(t), -1); which = np.full(len(t), -1)
src_tri = tri[yy, xx].copy(); last_cut = np.zeros(len(t), bool); revealed = np.zeros(len(t), bool)
def sx_at(Q):
    fy = (Q[:, 1] - GY[0]); fz = (Q[:, 2] - GZ[0]); ok = (fy >= 0) & (fy <= len(GY) - 1.001) & (fz >= 0) & (fz <= len(GZ) - 1.001)
    iy = np.clip(fy.astype(int), 0, len(GY) - 2); iz = np.clip(fz.astype(int), 0, len(GZ) - 2); ay = np.clip(fy - iy, 0, 1); az = np.clip(fz - iz, 0, 1)
    s = SX[iy, iz] * (1 - ay) * (1 - az) + SX[iy + 1, iz] * ay * (1 - az) + SX[iy, iz + 1] * (1 - ay) * az + SX[iy + 1, iz + 1] * ay * az
    return np.where(ok & np.isfinite(s), s, np.inf)
cen = R.mean(1); RL_idx = np.flatnonzero((cen[:, 0] > 200) & (cen[:, 0] < 360) & (cen[:, 1] > -120) & (cen[:, 1] < -10) & (cen[:, 2] > -100) & (cen[:, 2] < 10)); RL = R[RL_idx]
def first_tri(Oa, Da):
    best = np.full(len(Oa), np.inf); who = np.full(len(Oa), -1); v0, e1, e2 = RL[:, 0], RL[:, 1] - RL[:, 0], RL[:, 2] - RL[:, 0]
    pv0 = None
    for s in range(0, len(Oa), 200):
        Ob, Db = Oa[s:s + 200], Da[s:s + 200]
        pv = np.cross(Db[:, None], e2[None]); det = (e1[None] * pv).sum(-1); inv = 1 / np.where(np.abs(det) < 1e-12, np.nan, det)
        tv = Ob[:, None] - v0[None]; u = (tv * pv).sum(-1) * inv; qv = np.cross(tv, e1[None]); v = (Db[:, None] * qv).sum(-1) * inv; tt = (e2[None] * qv).sum(-1) * inv
        ok = np.nan_to_num((u >= 0) & (v >= 0) & (u + v <= 1) & (tt > 1e-3), nan=0).astype(bool); tt = np.where(ok, tt, np.inf); j = tt.argmin(1)
        best[s:s + 200] = tt[np.arange(len(Ob)), j]; who[s:s + 200] = np.where(np.isfinite(best[s:s + 200]), RL_idx[j], -1)
    return best, who
for outer in range(5):
    for it in range(8):
        moved = np.zeros(len(t), bool)
        for ci, c in enumerate(CUT):
            a, b, ep = interval(O, Dn, c); m = (a <= t + 1e-6) & (t < b - 1e-6)
            t = np.where(m, b + 1e-4, t); face = np.where(m, ep, face); which = np.where(m, ci, which); moved |= m; last_cut |= m
        if not moved.any(): break
    P = O + Dn * t[:, None]
    air = last_cut & (P[:, 0] > sx_at(P) + 0.3)                 # exit point of a cutter lies in front of the original rock: keep tracing the ray
    print('outer', outer, 'air samples', int(air.sum()))
    if not air.any(): break
    ia = np.flatnonzero(air); t2, w2 = first_tri(P[ia], Dn[ia]); okh = np.isfinite(t2)
    t[ia[okh]] += t2[okh]; src_tri[ia[okh]] = w2[okh]; last_cut[ia[okh]] = False; revealed[ia[okh]] = True
    last_cut[ia[~okh]] = True; print('  rays with no rock behind the cut (kept on the cut face):', int((~okh).sum()))
new = (which >= 0); P = O + Dn * t[:, None]; good = np.isfinite(t)
nn = np.zeros((len(t), 3)); Tsel = R[src_tri]; ng = np.cross(Tsel[:, 1] - Tsel[:, 0], Tsel[:, 2] - Tsel[:, 0]); ng /= np.linalg.norm(ng, axis=1)[:, None]
ng *= np.sign(((E - Tsel.mean(1)) * ng).sum(1))[:, None]; nn[:] = ng
for ci, c in enumerate(CUT):
    m = new & last_cut & (which == ci); nn[m] = -c['n'][face[m]]
which = np.where(new & ~last_cut, len(CUT), which)            # revealed original surface behind a cut
assert good[new].all(), 'ray lost behind a cut'
# --- shadows: new samples + a fixed subset of unchanged samples for the fit
rng = np.random.default_rng(7); fit_idx = np.flatnonzero(~new); fit_idx = fit_idx[rng.permutation(len(fit_idx))[:60000]]
todo = np.concatenate([np.flatnonzero(new), fit_idx]); Pq = P[todo] + nn[todo] * 0.05
allT = np.concatenate([S[k] for k in names]); occT = allT[~inside(allT.mean(1))]
lo = Pq.min(0) - 5; hi = Pq.max(0) + SDIR * 900 + 5; lo2 = np.minimum(lo, hi); hi2 = np.maximum(Pq.max(0) + 5, hi)
occT = occT[(occT.max(1) >= lo2).all(1) & (occT.min(1) <= hi2).all(1)]
def tri_hit(Pp, tris, chunk=3000):
    v0, e1, e2 = tris[:, 0], tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]; out = np.zeros(len(Pp), bool)
    pv = np.cross(SDIR, e2); det = (e1 * pv).sum(1); okd = np.abs(det) > 1e-12; inv = np.where(okd, 1 / np.where(okd, det, 1), 0)
    for s in range(0, len(Pp), 400):
        O_ = Pp[s:s + 400]; hit = np.zeros(len(O_), bool)
        for c in range(0, len(tris), chunk):
            sl = slice(c, c + chunk); tv = O_[:, None] - v0[None, sl]; u = (tv * pv[None, sl]).sum(-1) * inv[None, sl]
            qv = np.cross(tv, e1[None, sl]); v = (qv @ SDIR) * inv[None, sl]; tt = (qv * e2[None, sl]).sum(-1) * inv[None, sl]
            hit |= ((u >= 0) & (v >= 0) & (u + v <= 1) & (tt > 0.05) & okd[None, sl]).any(1)
        out[s:s + 400] = hit
    return out
def march(Pp):
    occ = np.zeros(len(Pp), bool)
    for tt in np.arange(0.4, 120.0, 0.4):
        Q = Pp + SDIR * tt; m = ~occ & (Q[:, 2] < 1.0)
        if not m.any(): break
        occ[m] |= solid(Q[m])
    return occ
nsq = nn[todo] @ SDIR; facing = nsq > 0; vq = np.zeros(len(todo))
fi = np.flatnonzero(facing); occ = tri_hit(Pq[fi], occT) | march(Pq[fi]); vq[fi[~occ]] = 1
ns_q = np.maximum(0, nsq) * vq
img = np.asarray(Image.open(cam['image']).convert('RGB'), float) / 255; LIN = img ** 2.2
lum = LIN[yy // SS, xx // SS] @ [.2126, .7152, .0722]
nnew = int(new.sum()); fq = slice(nnew, None)
A = np.stack([ns_q[fq], np.ones(len(fit_idx))], 1); coef, *_ = np.linalg.lstsq(A, lum[fit_idx], rcond=None)
r2 = 1 - ((A @ coef - lum[fit_idx]) ** 2).mean() / lum[fit_idx].var()
tint = LIN[yy // SS, xx // SS][~new].mean(0); tint = tint / (tint @ [.2126, .7152, .0722])
NEAR = np.asarray(Image.open(G.cameras()['approach-near']['image']).convert('RGB'), float) / 255; patch = (NEAR[330:600, 120:420] ** 2.2) @ [.2126, .7152, .0722]
from numpy.lib.stride_tricks import sliding_window_view as swv
TEX = np.clip(patch / np.maximum(swv(np.pad(patch, 12, mode='reflect'), (25, 25)).mean((-1, -2)), 1e-4), 0.6, 1.5); TS = 1 / 3.0
def tex(Pp, n):
    ax = np.argmax(np.abs(n), 1); u = np.where(ax == 0, Pp[:, 1], Pp[:, 0]); v = np.where(ax == 2, Pp[:, 1], Pp[:, 2])
    return TEX[(np.floor(v / TS) % TEX.shape[0]).astype(int), (np.floor(u / TS) % TEX.shape[1]).astype(int)]
newi = np.flatnonzero(new); Pn_, nn_ = P[newi], nn[newi]
val = np.clip(coef[0] * ns_q[:nnew] + coef[1], 0, None)[:, None] * tint[None] * tex(Pn_, nn_)[:, None]
sub = np.repeat(np.repeat(LIN, SS, 0), SS, 1).copy(); sub[yy[newi], xx[newi]] = val
# unchanged surfaces whose shadow changes (their occluder was cut away, or a new cut face now shades them): ratio relight of the frame pixel
bx0, by0 = xx[newi].min() - 40 * SS, yy[newi].min() - 40 * SS; bx1, by1 = xx[newi].max() + 40 * SS, yy[newi].max() + 40 * SS
oi = np.flatnonzero(~new & (xx >= bx0) & (xx <= bx1) & (yy >= by0) & (yy <= by1)); oi = oi[(nn[oi] @ SDIR) > 0]
Po = P[oi] + nn[oi] * 0.05
occA = allT[(allT.max(1) >= lo2).all(1) & (allT.min(1) <= hi2).all(1)]
vo = ~tri_hit(Po, occA); vn = ~tri_hit(Po, occT); dif = vo != vn   # only occluders that were cut away (shadow -> lit); the heightfield march is not trusted off the wall face
nso = np.maximum(0, nn[oi] @ SDIR); ratio = (coef[0] * nso * vn + coef[1]) / np.maximum(coef[0] * nso * vo + coef[1], 1e-4)
rel = oi[dif]; sub[yy[rel], xx[rel]] = sub[yy[rel], xx[rel]] * ratio[dif][:, None]
print('shadow-changed unchanged samples', int(dif.sum()), 'lit->shadow', int((vo & ~vn).sum()), 'shadow->lit', int((~vo & vn).sum()))
aft = sub.reshape(720, SS, 1280, SS, 3).mean((1, 3)); chg = np.zeros((H, W), bool); chg[yy[newi], xx[newi]] = True; chg[yy[rel], xx[rel]] = True; chg = chg.reshape(720, SS, 1280, SS).any((1, 3))
disp = lambda L: (np.clip(L, 0, 1) ** (1 / 2.2) * 255).round().astype(np.uint8)
A8 = np.where(chg[..., None], disp(aft), np.asarray(Image.open(cam['image']).convert('RGB'))); Image.fromarray(A8).save(OUT)
kinds = {}
for ci, c in enumerate(PR['cutters']):
    for k, nm in enumerate(c.get('faceNames', [])):
        m = (which[newi] == ci) & (face[newi] == k)
        if m.any():
            v = disp(val[m]).astype(float) @ [.2126, .7152, .0722]; kinds.setdefault(nm, []).extend(v.tolist())
m = which[newi] == len(CUT)
if m.any(): kinds['revealed original surface'] = (disp(val[m]).astype(float) @ [.2126, .7152, .0722]).tolist()
lit_ref = disp(LIN[yy // SS, xx // SS][fit_idx][vq[fq] * (nsq[fq] > 0.7) > 0]).astype(float) @ [.2126, .7152, .0722]
rep = dict(view=VIEW, crop=CROP, ss=SS, fit=dict(a=float(coef[0]), b=float(coef[1]), r2=float(r2), samples=len(fit_idx)), changedPx=int(chg.sum()),
           litOriginalFacingLumMedian=round(float(np.median(lit_ref)), 1) if len(lit_ref) else None,
           newShadowedFraction=round(float(1 - vq[:nnew][nsq[:nnew] > 0].mean()), 3) if (nsq[:nnew] > 0).any() else None,
           faces={k: dict(subsamples=len(v), lumMedian=round(float(np.median(v)), 1)) for k, v in kinds.items()})
dd = np.abs(A8.astype(int) - np.asarray(Image.open(cam['image']).convert('RGB')).astype(int)).sum(2); ys_, xs_ = np.nonzero(dd > 0)
rep['bbox'] = [int(xs_.min()), int(ys_.min()), int(xs_.max()), int(ys_.max())] if len(xs_) else None
np.savez_compressed(OUT[:-4] + '_samples.npz', yy=yy[newi], xx=xx[newi], P=Pn_, n=nn_, which=which[newi], face=face[newi], vis=vq[:nnew])
json.dump(rep, open(OUT[:-4] + '.json', 'w'), indent=1); print(json.dumps(rep))
