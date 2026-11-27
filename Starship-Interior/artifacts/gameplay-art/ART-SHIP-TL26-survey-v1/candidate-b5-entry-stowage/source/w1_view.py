# ART-SHIP-TL26 TL26-BATCH-04 group 1c (Claude): the engineering camera as rays and as a coverage raster. Pure numpy.
# Convention (calibrated on Evidence/TL26Batch04RampG1b/review/sill-rays.json: the 30 "before" distances are reproduced to 1e-4 cm):
# horizontal field of view, up = +Z, pixel (i, j) looks through its centre (i + 0.5, j + 0.5), i to the right, j downwards.
import math
import numpy as np
class Cam:
    def __init__(s, eye, target, hfov, W, H):
        s.eye = np.asarray(eye, float); f = np.asarray(target, float) - s.eye; s.f = f / np.linalg.norm(f); r = np.cross([0, 0, 1.0], s.f); s.r = r / np.linalg.norm(r); s.u = np.cross(s.f, s.r); s.W, s.H = W, H; s.k = (W / 2) / math.tan(math.radians(hfov / 2))
    def ray(s, px, py, centre=True):
        o = 0.5 if centre else 0.0; d = s.f * s.k + ((px + o) - s.W / 2) * s.r - ((py + o) - s.H / 2) * s.u; return d / np.linalg.norm(d)
    def rays(s, px, py):
        d = s.f[None] * s.k + (np.asarray(px, float)[:, None] - s.W / 2) * s.r[None] - (np.asarray(py, float)[:, None] - s.H / 2) * s.u[None]; return d / np.linalg.norm(d, axis=1)[:, None]
    def project(s, P):
        Q = np.asarray(P, float) - s.eye; z = Q @ s.f; return np.c_[s.W / 2 + (Q @ s.r) / z * s.k, s.H / 2 - (Q @ s.u) / z * s.k], z
def first_hit(o, d, T):
    """two-sided first hit of the ray o + t d on the triangles T: (t, index) or (None, None); edges count as hits"""
    e1 = T[:, 1] - T[:, 0]; e2 = T[:, 2] - T[:, 0]; p = np.cross(d, e2); det = (e1 * p).sum(1); ok = np.abs(det) > 1e-12; inv = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)
    s = o - T[:, 0]; u = (s * p).sum(1) * inv; q = np.cross(s, e1); v = (q @ d) * inv; t = (e2 * q).sum(1) * inv; hit = ok & (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9) & (t > 1e-6)
    if not hit.any(): return None, None
    k = np.flatnonzero(hit)[np.argmin(t[hit])]; return float(t[k]), int(k)
def _clip_near(P, zn):
    out = []
    for i in range(len(P)):
        a, b = P[i], P[(i + 1) % len(P)]
        if a[2] >= zn: out.append(a)
        if (a[2] - zn) * (b[2] - zn) < 0: out.append(a + (b - a) * (zn - a[2]) / (b[2] - a[2]))
    return out
def raster(cam, T, ids, ss=1, znear=0.5, window=None, init=None):
    """nearest triangle per sample: (id buffer, -1 = nothing hit; buffer of 1 / depth along the view axis). ss = samples per pixel side; window = (i0, j0, i1, j1) in pixels;
    init = buffers of an earlier call to draw on top of (they are copied). A sample exactly on an edge counts as covered (the same rule as first_hit)."""
    i0, j0, i1, j1 = window or (0, 0, cam.W, cam.H); nx, ny = (i1 - i0) * ss, (j1 - j0) * ss
    idb, zb = (init[0].copy(), init[1].copy()) if init is not None else (np.full((ny, nx), -1, np.int32), np.zeros((ny, nx), np.float32))                                       # zb holds 1 / z, 0 = empty
    Q = T - cam.eye; C = np.stack([Q @ cam.r, Q @ cam.u, Q @ cam.f], -1)
    for tri, tid in zip(C, ids):
        if tri[:, 2].max() < znear: continue
        poly = _clip_near(list(tri), znear) if tri[:, 2].min() < znear else list(tri)
        if len(poly) < 3: continue
        poly = np.array(poly); sx = ((cam.W / 2 + poly[:, 0] / poly[:, 2] * cam.k) - i0) * ss; sy = ((cam.H / 2 - poly[:, 1] / poly[:, 2] * cam.k) - j0) * ss; iz = 1.0 / poly[:, 2]
        if sx.max() < 0 or sx.min() > nx or sy.max() < 0 or sy.min() > ny: continue
        for k in range(1, len(poly) - 1):
            ax, ay, bx, by, cx, cy = sx[0], sy[0], sx[k], sy[k], sx[k + 1], sy[k + 1]; area = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
            if abs(area) < 1e-12: continue
            x0 = max(int(math.floor(min(ax, bx, cx) - 0.5)), 0); x1 = min(int(math.ceil(max(ax, bx, cx) + 0.5)), nx); y0 = max(int(math.floor(min(ay, by, cy) - 0.5)), 0); y1 = min(int(math.ceil(max(ay, by, cy) + 0.5)), ny)
            if x1 <= x0 or y1 <= y0: continue
            X = (np.arange(x0, x1) + 0.5)[None, :]; Y = (np.arange(y0, y1) + 0.5)[:, None]
            w0 = ((bx - X) * (cy - Y) - (by - Y) * (cx - X)) / area; w1 = ((cx - X) * (ay - Y) - (cy - Y) * (ax - X)) / area; w2 = 1.0 - w0 - w1; m = (w0 >= -1e-9) & (w1 >= -1e-9) & (w2 >= -1e-9)
            if not m.any(): continue
            z = (w0 * iz[0] + w1 * iz[k] + w2 * iz[k + 1]).astype(np.float32); sub = zb[y0:y1, x0:x1]; m &= z > sub; sub[m] = z[m]; idb[y0:y1, x0:x1][m] = tid
    return idb, zb
