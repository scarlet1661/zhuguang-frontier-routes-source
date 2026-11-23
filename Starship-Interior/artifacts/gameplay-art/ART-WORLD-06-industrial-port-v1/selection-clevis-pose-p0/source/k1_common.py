# ART-WORLD-06 sample cassette B, clevis pose selection (Claude): shared camera / raster / appearance helpers.
# Cameras: the fixed observers of IndustrialSample739/720/captures.json (= Counter716), horizontal FOV 76, 1280 x 720 (c1_cam.py convention, UE left-handed:
# right = up x forward). Raster: numpy triangle rasteriser with 3 x 3 supersampling that also keeps the barycentric coordinates (smooth normals).
# Appearance: per material zone, linear RGB = SH2(normal) . c + d * (x + 316) / 100, fitted on the REAL frames of the installed rack (IndustrialSample739),
# i.e. a camera-fixed lit-sphere of each installed material under the client's own lights, exposure and reflections (metal included).
import os, sys, json
sys.dont_write_bytecode = True
import numpy as np
LAB = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab'; EV = LAB + r'\Automation\Evidence\IndustrialSample739'
CAP720 = EV + r'\720'; FOV = 76.0; SS = 3; W0, H0 = 1280, 720
def xyz(s): return tuple(float(p.split('=')[1]) for p in s.split())
CAPS = json.load(open(os.path.join(CAP720, 'captures.json'), encoding='utf-8'))
VIEWS = {('entry' if 'entry' in s['file'] else 'counter'): dict(file=s['file'], eye=np.array(xyz(s['eye'])), target=np.array(xyz(s['target'])), stock=('entry-stock.png' if 'entry' in s['file'] else 'counter-stock.png'))
         for s in CAPS['samples'] if s['file'] in ('industrial-hall-entry.png', 'industrial-hall-counter.png')}
HUD = np.zeros((H0, W0), bool); HUD[10:56, :] = True; HUD[612:696, 410:870] = True
ZONES = ['dark', 'trim', 'metal', 'plate']
def basis(eye, tgt):
    f = np.asarray(tgt, float) - eye; f /= np.linalg.norm(f); r = np.cross([0, 0, 1.0], f); r /= np.linalg.norm(r); u = np.cross(f, r); return f, r, u
def raster(objs, eye, tgt, ss=SS, off=(0.0, 0.0)):
    """objs: list of (T (n,3,3) UE cm). Returns depth, object id, triangle id, barycentrics s, t (per subsample). off = image offset in output pixels (dx, dy)."""
    W, H = W0 * ss, H0 * ss; f, r, u = basis(eye, tgt); FO = (640 / np.tan(np.radians(FOV / 2))) * ss
    depth = np.full((H, W), np.inf); oid = np.full((H, W), -1, np.int16); tri = np.full((H, W), -1, np.int32); BS = np.zeros((H, W), np.float32); BT = np.zeros((H, W), np.float32)
    for k, T in enumerate(objs):
        c = T - eye; z = c @ f; ok = (z > 1).all(1); idx = np.flatnonzero(ok); c, z = c[ok], z[ok]
        xy = np.stack([W / 2 + off[0] * ss + FO * (c @ r) / z, H / 2 + off[1] * ss - FO * (c @ u) / z], -1)
        lo = np.maximum(0, np.ceil(xy.min(1) - .5).astype(int)); hi = np.minimum([W - 1, H - 1], np.floor(xy.max(1) - .5).astype(int))
        for i in np.flatnonzero((hi >= lo).all(1)):
            x0, y0 = lo[i]; x1, y1 = hi[i] + 1; a, b, cc = xy[i]; uu, vv = b - a, cc - a; det = uu[0] * vv[1] - uu[1] * vv[0]
            if abs(det) < 1e-12: continue
            yy, xx = np.mgrid[y0:y1, x0:x1]; px, py = xx + .5 - a[0], yy + .5 - a[1]
            s = (px * vv[1] - py * vv[0]) / det; t = (uu[0] * py - uu[1] * px) / det; ins = (s >= 0) & (t >= 0) & (s + t <= 1)
            if not ins.any(): continue
            w0, w1, w2 = (1 - s - t) / z[i, 0], s / z[i, 1], t / z[i, 2]; den = w0 + w1 + w2
            dd = np.where(ins, 1 / den, np.inf); cur = depth[y0:y1, x0:x1]; win = dd < cur
            cur[win] = dd[win]; oid[y0:y1, x0:x1][win] = k; tri[y0:y1, x0:x1][win] = idx[i]
            BS[y0:y1, x0:x1][win] = (w1 / den)[win]; BT[y0:y1, x0:x1][win] = (w2 / den)[win]    # perspective-correct barycentrics
    return depth, oid, tri, BS, BT, (f, r, u, FO, W, H)
def points(depth, cam, eye, off=(0.0, 0.0)):
    f, r, u, FO, W, H = cam; ss = W // W0; yy, xx = np.mgrid[0:H, 0:W]; d = f[None, None] + r[None, None] * ((xx + .5 - W / 2 - off[0] * ss) / FO)[..., None] - u[None, None] * ((yy + .5 - H / 2 - off[1] * ss) / FO)[..., None]
    return eye + d * (depth / (d @ f))[..., None]
def shade_normals(NC, tri, BS, BT, mask):
    """smooth normal per subsample from corner normals NC (n,3,3)"""
    N = np.zeros(tri.shape + (3,), np.float32); t = tri[mask]; s_ = BS[mask][:, None]; t_ = BT[mask][:, None]
    n = NC[t, 0] * (1 - s_ - t_) + NC[t, 1] * s_ + NC[t, 2] * t_; n /= np.linalg.norm(n, axis=1)[:, None]; N[mask] = n; return N
def sh2(N):
    x, y, z = N[..., 0], N[..., 1], N[..., 2]
    return np.stack([np.ones_like(x), x, y, z, x * y, y * z, x * z, x * x - y * y, 3 * z * z - 1], -1)
def feats(N, P):
    return np.concatenate([sh2(N), ((P[..., 0:1] + 316.0) / 100.0)], -1)
def down(a, ss=SS): return a.reshape(H0, ss, W0, ss, *a.shape[2:]).mean((1, 3))
def up(a, ss=SS): return np.repeat(np.repeat(a, ss, 0), ss, 1)
def lin(img8): return (np.asarray(img8, float) / 255.0) ** 2.2
def disp(L): return (np.clip(L, 0, 1) ** (1 / 2.2) * 255).round().astype(np.uint8)
