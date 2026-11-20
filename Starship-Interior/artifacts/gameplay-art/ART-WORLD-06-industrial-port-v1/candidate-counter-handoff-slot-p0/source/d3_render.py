# Industrial port trade counter slot (Claude): same-light 720p before / after at the two Review502 fixed observers (entry, counter).
# Lighting = the installed industrial interior work lights (WayfarerStationInterior.cpp :92-97): 4 point lights at local (0,8750,105),
# (0,9450,105), (-500,10520,245), (500,10520,245), 60 cd each, inverse square, attenuation radius 1000 cm, no shadows; plus a constant.
# Per class (top steel / ochre panel / dark frame) RGB albedo and the shared constant are fitted on the REAL frame (installed counter pixels).
# After = real frame x M_after / M_before per pixel (3x3 subsamples, linear), M = albedo_class * (E + A): only pixels whose surface changed move.
# Usage: python d3_render.py <out dir of d2> <views dir>
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import c1_cam as C
OUTD, VW = sys.argv[1:3]; os.makedirs(VW, exist_ok=True); FOV = 76.0
LIGHTS = np.array([[0, 8750, 105], [0, 9450, 105], [-500, 10520, 245], [500, 10520, 245]], float)
def classify(slot, uv):
    return np.where(slot == 0, 1, np.where(uv[..., 0] > 0.5, 0, 2))          # 0 top steel, 1 ochre, 2 dark frame
def load_counter(path=None, npz=None):
    if npz is not None:
        z = np.load(npz, allow_pickle=True); V, F, slot, uv, n = z['V'], z['F'], z['slot'], z['uv'], z['n']
    else:
        V, F, d, g = C.readfbx(path); a = lambda nd: C.F_.value(nd.props[0])
        UV = a(g.one('LayerElementUV').one('UV')).reshape(-1, 2); UI = a(g.one('LayerElementUV').one('UVIndex')); uv = UV[UI].reshape(-1, 3, 2)
        NN = a(g.one('LayerElementNormal').one('Normals')).reshape(-1, 3); NI = a(g.one('LayerElementNormal').one('NormalsIndex')); n = NN[NI].reshape(-1, 3, 3)
        slot = a(g.one('LayerElementMaterial').one('Materials'))
    T = C.toue(V, C.ROWS['018'])[F]; N = n.mean(1)[:, [1, 0, 2]]; N /= np.linalg.norm(N, axis=1)[:, None]
    return T, N, classify(np.asarray(slot), np.asarray(uv).mean(1))
def raster(objs, eye, tgt, ss=3):
    W, H = 1280 * ss, 720 * ss; f, r, u = C.basis(eye, tgt); FO = (640 / np.tan(np.radians(FOV / 2))) * ss
    depth = np.full((H, W), np.inf); oid = np.full((H, W), -1, np.int16); tri = np.full((H, W), -1, np.int32)
    for k, T in enumerate(objs):
        c = T - eye; z = c @ f; ok = (z > 1).all(1); idx = np.flatnonzero(ok); c, z = c[ok], z[ok]
        xy = np.stack([W / 2 + FO * (c @ r) / z, H / 2 - FO * (c @ u) / z], -1)
        lo = np.maximum(0, np.ceil(xy.min(1) - .5).astype(int)); hi = np.minimum([W - 1, H - 1], np.floor(xy.max(1) - .5).astype(int))
        for i in np.flatnonzero((hi >= lo).all(1)):
            x0, y0 = lo[i]; x1, y1 = hi[i] + 1; a, b, cc = xy[i]; uu, vv = b - a, cc - a; det = uu[0] * vv[1] - uu[1] * vv[0]
            if abs(det) < 1e-12: continue
            yy, xx = np.mgrid[y0:y1, x0:x1]; px, py = xx + .5 - a[0], yy + .5 - a[1]
            s = (px * vv[1] - py * vv[0]) / det; t = (uu[0] * py - uu[1] * px) / det; ins = (s >= 0) & (t >= 0) & (s + t <= 1)
            if not ins.any(): continue
            dd = np.where(ins, 1 / ((1 - s - t) / z[i, 0] + s / z[i, 1] + t / z[i, 2]), np.inf); cur = depth[y0:y1, x0:x1]; win = dd < cur
            cur[win] = dd[win]; oid[y0:y1, x0:x1][win] = k; tri[y0:y1, x0:x1][win] = idx[i]
    return depth, oid, tri, (f, r, u, FO, W, H)
def points(depth, cam, eye):
    f, r, u, FO, W, H = cam; yy, xx = np.mgrid[0:H, 0:W]; d = f[None, None] + r[None, None] * ((xx + .5 - W / 2) / FO)[..., None] - u[None, None] * ((yy + .5 - H / 2) / FO)[..., None]
    return eye + d * (depth / (d @ f))[..., None]
def irr(P, N):
    E = np.zeros(P.shape[:-1])
    for L in LIGHTS:
        lv = L - P; dm = np.linalg.norm(lv, axis=-1); l = lv / dm[..., None]; win = np.clip(1 - (dm / 1000) ** 4, 0, 1) ** 2
        E += 60 * np.maximum(0, (N * l).sum(-1)) * win / (dm / 100) ** 2
    return E
def view_buffers(name, counter):
    vw = C.VIEWS[name]; eye = np.array(vw['eye'], float); S = C.scene()
    objs = [counter[0], S['019'], S['010']]; depth, oid, tri, cam = raster(objs, eye, vw['target'])
    hit = oid == 0; P = points(np.where(hit, depth, 1.0), cam, eye); N = np.zeros(P.shape); K = np.full(hit.shape, -1)
    N[hit] = counter[1][tri[hit]]; K[hit] = counter[2][tri[hit]]
    E = np.where(hit, irr(P, N), 0); return hit, K, E, tri
if __name__ == '__main__':
    before = load_counter(path=C.CTR); after = load_counter(npz=os.path.join(OUTD, 'counter_after_raw.npz'))
    rep = {}
    for name in ('counter', 'entry'):
        img = np.asarray(Image.open(os.path.join(C.CAP, C.VIEWS[name]['file'])).convert('RGB'), float) / 255; LIN = img ** 2.2
        hb, Kb, Eb, tb = view_buffers(name, before); ha, Ka, Ea, ta = view_buffers(name, after)
        ss = 3; down = lambda a: a.reshape(720, ss, 1280, ss, *a.shape[2:]).mean((1, 3))
        # fit on pixels fully covered by one class of the installed counter (HUD rows excluded)
        fits = {}
        if name == 'counter' or 'fit' not in rep:
            cov = {c: down((hb & (Kb == c)).astype(float)) for c in (0, 1, 2)}; Ed = down(np.where(hb, Eb, 0))
            hud = np.zeros((720, 1280), bool); hud[612:696, 410:870] = True; hud[10:56, :] = True
            best = None
            for A in np.linspace(0, 3, 301):
                res = 0; al = {}
                for c in (0, 1, 2):
                    m = (cov[c] > 0.999) & ~hud
                    if m.sum() < 30: continue
                    x = Ed[m] + A; y = LIN[m]; a_ = (x[:, None] * y).sum(0) / (x ** 2).sum(); al[c] = a_; res += ((x[:, None] * a_ - y) ** 2).sum()
                if best is None or res < best[0]: best = (res, A, al)
            res, A, al = best
            tot = sum(((LIN[(cov[c] > 0.999) & ~hud] - LIN[(cov[c] > 0.999) & ~hud].mean(0)) ** 2).sum() for c in al)
            rep['fit'] = dict(fittedOn=name, A_lux=float(A), albedoLinRGB={str(c): al[c].tolist() for c in al}, r2=float(1 - res / tot), pixels={str(c): int(((cov[c] > 0.999) & ~hud).sum()) for c in al})
            ALB = {c: al[c] for c in al}; AA = A
        def M(h, K, E):
            out = np.zeros(h.shape + (3,))
            for c in ALB: m = h & (K == c); out[m] = ALB[c][None] * (E[m] + AA)[:, None]
            return out
        Mb, Ma = down(M(hb, Kb, Eb)), down(M(ha, Ka, Ea))
        changed = np.abs(Ma - Mb).sum(-1) > 1e-6
        ratio = np.where(changed[..., None], Ma / np.maximum(Mb, 1e-6), 1.0)
        aft = np.where(changed[..., None], np.clip(LIN * ratio, 0, 1), LIN)
        disp = lambda L: (np.clip(L, 0, 1) ** (1 / 2.2) * 255).round().astype(np.uint8)
        Image.fromarray(disp(LIN)).save(os.path.join(VW, 'industrial-hall-%s_before_720.png' % name)); Image.fromarray(disp(aft)).save(os.path.join(VW, 'industrial-hall-%s_after_720.png' % name))
        # grey single-albedo model frames of the counter (diagnostic)
        dd = np.abs(disp(aft).astype(int) - disp(LIN).astype(int)).sum(2); yy, xx = np.nonzero(dd > 3)
        # per new-surface-kind pixel counts (majority over subsamples)
        z = np.load(os.path.join(OUTD, 'counter_after_raw.npz'), allow_pickle=True); clsA = z['cls']
        kind = np.full(ha.shape, 'none', dtype=object); kind[ha] = clsA[ta[ha]]
        ksum = {}
        for kk in ('support', 'fold'):
            frac = down((kind == kk).astype(float)); m = frac > 0.5
            ksum[kk] = dict(px=int(m.sum()), meanDisplayAfter=round(float((disp(aft)[m] @ [.2126, .7152, .0722]).mean()), 1) if m.any() else None,
                            meanDisplayBefore=round(float((disp(LIN)[m] @ [.2126, .7152, .0722]).mean()), 1) if m.any() else None, bbox=[int(np.nonzero(m)[1].min()), int(np.nonzero(m)[0].min()), int(np.nonzero(m)[1].max()), int(np.nonzero(m)[0].max())] if m.any() else None)
        rep[name] = dict(changedPx=int((dd > 3).sum()), bbox=[int(xx.min()), int(yy.min()), int(xx.max()), int(yy.max())] if len(xx) else None, newSurfaces=ksum)
        print(name, json.dumps(rep[name]))
    print('fit', json.dumps(rep['fit']))
    json.dump(rep, open(os.path.join(VW, 'render-report.json'), 'w'), indent=1)
