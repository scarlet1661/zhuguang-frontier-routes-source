# TL26 canopy inner frame study (Claude): CPU z-buffer of the pieces from one camera (same camera maths as r4_build_bl look(): horizontal fov, z up,
# UE left-handed so right = up x forward). Glass does not occlude. Writes a flat-shaded image, a false-colour piece image and per-piece pixel counts.
# Usage: python -B cf_ras.py <pieces.npz> <eye x,y,z> <target x,y,z> <hfov> <W> <H> <out prefix> [hide parts comma list] [xf json: {part: 4x4}]
import sys, json, hashlib
import numpy as np
sys.dont_write_bytecode = True
def raster(PIECES, E, T, HFOV, W, H, hide=(), xf=None, keep_glass=False):
    D = np.load(PIECES); n = D['n']; off = np.r_[0, np.cumsum(n)]; P = D['pts'].astype(float); part = D['part'].astype(str); piece = D['piece'].astype(str)
    if xf:
        for pt, M in xf.items():
            M = np.asarray(M, float)
            for f in np.flatnonzero(part == pt): P[off[f]:off[f + 1]] = P[off[f]:off[f + 1]] @ M[:3, :3].T + M[:3, 3]
    E, T = np.asarray(E, float), np.asarray(T, float)
    F = (T - E) / np.linalg.norm(T - E); R = np.cross([0.0, 0.0, 1.0], F); R /= np.linalg.norm(R); U = np.cross(F, R)
    FX = (W / 2) / np.tan(np.radians(HFOV) / 2); NEAR = 1.0
    def clip(poly):
        out = []
        for i in range(len(poly)):
            a, b = poly[i], poly[(i + 1) % len(poly)]; da, db = (a - E) @ F - NEAR, (b - E) @ F - NEAR
            if da >= 0: out.append(a)
            if (da >= 0) != (db >= 0): out.append(a + (b - a) * (da / (da - db)))
        return out
    ZB = np.full((H, W), np.inf); FB = np.full((H, W), -1, int)
    cam = lambda Q: np.stack([(Q - E) @ R, (Q - E) @ U, (Q - E) @ F], -1)
    for f in range(len(n)):
        if (part[f] == 'SM_TL26_Glass' and not keep_glass) or part[f] in hide: continue
        V = P[off[f]:off[f + 1]]; C = cam(V)
        if C[:, 2].max() < NEAR: continue
        sx, sy = W / 2 + C[:, 0] / np.maximum(C[:, 2], 1e-3) * FX, H / 2 - C[:, 1] / np.maximum(C[:, 2], 1e-3) * FX
        if C[:, 2].min() >= NEAR and (sx.max() < 0 or sx.min() >= W or sy.max() < 0 or sy.min() >= H): continue
        for i in range(1, len(V) - 1):
            tri = clip([V[0], V[i], V[i + 1]])
            if len(tri) < 3: continue
            for k in range(1, len(tri) - 1):
                Q = np.array([tri[0], tri[k], tri[k + 1]]); C = cam(Q); z = C[:, 2]
                x, y = W / 2 + C[:, 0] / z * FX, H / 2 - C[:, 1] / z * FX
                x0, x1 = max(int(np.floor(x.min())), 0), min(int(np.ceil(x.max())), W - 1); y0, y1 = max(int(np.floor(y.min())), 0), min(int(np.ceil(y.max())), H - 1)
                if x0 > x1 or y0 > y1: continue
                den = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
                if abs(den) < 1e-12: continue
                gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
                l0 = ((y[1] - y[2]) * (gx - x[2]) + (x[2] - x[1]) * (gy - y[2])) / den; l1 = ((y[2] - y[0]) * (gx - x[2]) + (x[0] - x[2]) * (gy - y[2])) / den; l2 = 1 - l0 - l1
                m = (l0 >= 0) & (l1 >= 0) & (l2 >= 0)
                if not m.any(): continue
                iz = l0 / z[0] + l1 / z[1] + l2 / z[2]; dz = np.where(m, 1.0 / np.where(m, iz, 1.0), np.inf)
                sub = ZB[y0:y1 + 1, x0:x1 + 1]; w = dz < sub; sub[w] = dz[w]; FB[y0:y1 + 1, x0:x1 + 1][w] = f
    gx, gy = np.meshgrid(np.arange(W) + 0.5, np.arange(H) + 0.5)
    dirs = F[None, None] + ((gx - W / 2) / FX)[..., None] * R + (-(gy - H / 2) / FX)[..., None] * U
    X = E + dirs * np.where(np.isfinite(ZB), ZB, 0.0)[..., None]
    return dict(FB=FB, ZB=ZB, X=X, n=n, off=off, P=P, part=part, piece=piece)
if __name__ == '__main__':
    from PIL import Image
    a = sys.argv[1:]; PIECES = a[0]; E = [float(v) for v in a[1].split(',')]; T = [float(v) for v in a[2].split(',')]; HF = float(a[3]); W, H = int(a[4]), int(a[5]); OUT = a[6]
    hide = tuple(a[7].split(',')) if len(a) > 7 and a[7] != '-' else (); xf = json.load(open(a[8], encoding='utf-8')) if len(a) > 8 else None
    r = raster(PIECES, E, T, HF, W, H, hide, xf); FB = r['FB']; vis = FB >= 0; piece = r['piece']; part = r['part']; n, off, P = r['n'], r['off'], r['P']
    NF = np.zeros((len(n), 3))
    for f in np.unique(FB[vis]):
        V = P[off[f]:off[f + 1]]; v = sum(np.cross(V[i], V[(i + 1) % len(V)]) for i in range(len(V))); NF[f] = v / max(np.linalg.norm(v), 1e-12)
    Ld = np.array([-0.6, -0.3, 0.7]); Ld /= np.linalg.norm(Ld); sh = np.where(vis, 40 + 190 * np.abs(NF[np.maximum(FB, 0)] @ Ld), 10.0)
    Image.fromarray(np.clip(np.repeat(sh[..., None], 3, -1), 0, 255).astype(np.uint8)).save(OUT + '_flat.png')
    key = np.where(vis, np.char.add(np.char.add(part[np.maximum(FB, 0)], '/'), piece[np.maximum(FB, 0)]), '')
    col = np.zeros((FB.shape[0], FB.shape[1], 3))
    cnt = {}
    for k in np.unique(key[vis]):
        m = key == k; h = hashlib.md5(k.encode()).digest(); col[m] = np.array([h[0], h[1], h[2]]) * 0.6 + 60; col[m] *= (sh[m] / 230.0)[:, None] * 1.3
        ys, xs = np.nonzero(m); cnt[str(k)] = [int(m.sum()), int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]
    Image.fromarray(np.clip(col, 0, 255).astype(np.uint8)).save(OUT + '_ids.png')
    json.dump(dict(sorted(cnt.items(), key=lambda kv: -kv[1][0])), open(OUT + '_px.json', 'w', encoding='utf-8'), indent=0)
    for k, v in sorted(cnt.items(), key=lambda kv: -kv[1][0])[:40]: print(v, k)
