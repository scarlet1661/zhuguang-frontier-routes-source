# 砾环 011 bin wall fold (Claude): full light fit of the 011 shell walls on the real berth-wide frame.
# Terms: L1 ServiceLamp (computed, shadowed) + map star DirectionalLight_0 + map fill DirectionalLight_1 (P -30 / Y -130), both shadowed by an
# orthographic shadow raster of the whole known scene (site.npz rows + ladder691 + bridge637), + constant.
#   lum_lin = a*E_L1 + b*max(0,n.s)*vis_s + c*max(0,n.f)*vis_f + d          (Rec.709 luminance of display^2.2)
# The star direction is searched on a grid around the approach-far fit rotated by that sample's site root; best r2 kept.
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import b1_survey as B, b2_light as B2
def dirv(az, el): a, e = np.radians(az), np.radians(el); return np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])
FILL = -dirv(-130, -30)            # toward the fill light: forward of rotator (P -30, Y -130) reversed
def shadow_map(tris, d, Pts, res=0.05, bias=0.08):
    """visibility (1 lit / 0 shadowed) of Pts for toward-light direction d, by orthographic raster of tris along d (max depth wins)."""
    u = np.cross(d, [0, 0, 1.0]); u /= np.linalg.norm(u); w = np.cross(d, u)
    pu, pw, pd = Pts @ u, Pts @ w, Pts @ d; x0, y0 = pu.min() - 1, pw.min() - 1; W = int((pu.max() + 1 - x0) / res) + 1; H = int((pw.max() + 1 - y0) / res) + 1
    tu, tw, td = tris @ u, tris @ w, tris @ d
    keep = (td.max(1) > pd.min() + bias) & (tu.max(1) >= x0) & (tu.min(1) <= x0 + W * res) & (tw.max(1) >= y0) & (tw.min(1) <= y0 + H * res)
    dep = np.full((H, W), -np.inf)
    for i in np.flatnonzero(keep):
        X = (tu[i] - x0) / res; Yy = (tw[i] - y0) / res; Z = td[i]
        lo = np.maximum(0, np.floor([X.min(), Yy.min()]).astype(int)); hi = np.minimum([W - 1, H - 1], np.ceil([X.max(), Yy.max()]).astype(int))
        if (hi < lo).any(): continue
        yy, xx = np.mgrid[lo[1]:hi[1] + 1, lo[0]:hi[0] + 1]; px, py = xx + .5 - X[0], yy + .5 - Yy[0]
        a_, b_ = np.array([X[1] - X[0], Yy[1] - Yy[0]]), np.array([X[2] - X[0], Yy[2] - Yy[0]]); det = a_[0] * b_[1] - a_[1] * b_[0]
        if abs(det) < 1e-9: continue
        s = (px * b_[1] - py * b_[0]) / det; t = (a_[0] * py - a_[1] * px) / det; ins = (s >= -0.02) & (t >= -0.02) & (s + t <= 1.02)
        z = Z[0] + s * (Z[1] - Z[0]) + t * (Z[2] - Z[0]); cur = dep[yy, xx]; dep[yy, xx] = np.where(ins & (z > cur), z, cur)
    ix = np.clip(((pu - x0) / res).astype(int), 0, W - 1); iy = np.clip(((pw - y0) / res).astype(int), 0, H - 1)
    return (dep[iy, ix] <= pd + bias).astype(float)
def samples(step=2):
    objs = B.scene(); ib = np.load(os.path.join(HERE, 'idbuf.npz')); names = json.loads(str(ib['names'])); oid, tri = ib['oid'], ib['tri']
    T = objs['011']; fn = -np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); fn /= np.linalg.norm(fn, axis=1)[:, None]
    walls = [i for i in range(len(T)) if abs(fn[i, 2]) < 1e-6 and T[i][:, 2].min() < 4 and T[i][:, 2].max() > 25]
    k = names.index('011'); m = (oid == k) & np.isin(tri, walls)
    inner = m.copy(); inner[1:] &= tri[1:] == tri[:-1]; inner[:-1] &= tri[:-1] == tri[1:]; inner[:, 1:] &= tri[:, 1:] == tri[:, :-1]; inner[:, :-1] &= tri[:, :-1] == tri[:, 1:]
    inner[616:693, 415:866] = False
    ys, xs = np.nonzero(inner); sel = (ys % step == 0) & (xs % step == 0); ys, xs = ys[sel], xs[sel]; F = tri[ys, xs]
    r = B2.ray(xs + .5, ys + .5); n = fn[F]; p0 = T[F, 0]; t = ((p0 - B.EYE) * n).sum(1) / (r * n).sum(1); Pts = B.EYE + r * t[:, None]
    allt = np.concatenate([objs[k_] for k_ in objs])
    return objs, T, fn, xs, ys, F, n, Pts, allt
if __name__ == '__main__':
    objs, T, fn, xs, ys, F, n, Pts, allt = samples()
    occl = np.concatenate([T, objs['ladder691'], objs['bridge637']])
    E = B2.irr(Pts, n, B2.shadow(Pts, occl))
    img = np.asarray(Image.open(B.IMG).convert('RGB'), np.float64) / 255.0; Lin = (img ** 2.2)[ys, xs]; lum = Lin @ np.array([0.2126, 0.7152, 0.0722])
    visf = shadow_map(allt, FILL, Pts); nf = np.maximum(0, n @ FILL) * visf
    best = None; grid = []
    for az in range(-50, 31, 10):
        for el in range(10, 71, 10):
            s = dirv(az, el); vs = shadow_map(allt, s, Pts); ns = np.maximum(0, n @ s) * vs
            X = np.stack([E, ns, nf, np.ones_like(E)], 1); co, *_ = np.linalg.lstsq(X, lum, rcond=None); r2 = 1 - ((X @ co - lum) ** 2).mean() / lum.var()
            grid.append((az, el, round(float(r2), 4), np.round(co, 4).tolist()))
            if best is None or r2 > best[2]: best = (az, el, r2, co, vs)
    az, el, r2, co, vs = best; print('best star az %d el %d r2 %.3f coef' % (az, el, r2), np.round(co, 4))
    for gq in sorted(grid, key=lambda q: -q[2])[:8]: print(gq)
    s = dirv(az, el); X = np.stack([E, np.maximum(0, n @ s) * vs, nf, np.ones_like(E)], 1); pred = X @ co
    per = {}
    for f_ in sorted(set(F.tolist())):
        q = F == f_; per[int(f_)] = dict(az=round(float(np.degrees(np.arctan2(fn[f_, 1], fn[f_, 0]))), 1), n=int(q.sum()), lum=round(float(lum[q].mean()), 4), pred=round(float(pred[q].mean()), 4),
                                        starLitFrac=round(float(vs[q].mean()), 3), fillLitFrac=round(float(visf[q].mean()), 3))
    print(json.dumps(per))
    chan = [np.linalg.lstsq(X, Lin[:, c], rcond=None)[0].tolist() for c in range(3)]
    json.dump(dict(model='lum_lin = a*E_L1 + b*max(0,n.s)*vis_s + c*max(0,n.f)*vis_f + d', star=dict(az=az, el=el, toward=s.tolist()), fill=dict(toward=FILL.tolist(), rotator='P -30 Y -130'),
                   coef=dict(a=float(co[0]), b=float(co[1]), c=float(co[2]), d=float(co[3])), r2=float(r2), samples=int(len(E)), perFace=per, channelCoef=chan, grid=grid),
              open(os.path.join(HERE, 'lightfit3.json'), 'w'), indent=1)
