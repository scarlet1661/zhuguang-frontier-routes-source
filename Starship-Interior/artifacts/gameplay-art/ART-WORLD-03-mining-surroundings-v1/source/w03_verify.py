# ART-WORLD-03 P0 (Claude): geometry verification of the built units (work dir npz, B frame metres) - shared by w03_selfcheck.py and
# the package checker. Every function returns (ok, detail) and never writes.
import os, json, math
import numpy as np
import w03_kit as K


def load(work):
    B = json.load(open(os.path.join(work, 'data', 'build.json'), encoding='utf-8')); U = {}
    for u in B['units']:
        z = np.load(os.path.join(work, u['npz'])); U[u['unit']] = {'rec': u, 'V': z['V'], 'F': z['F'], 'S': z['S'], 'G': z['G']}
    return B, U


def terrain(U):
    return {n: u for n, u in U.items() if u['rec']['group'] in ('nearTerrain', 'farTerrain')}


def watertight(U):
    """terrain units together: every edge used by two triangles with opposite directions, except the outer +-8 km border; border nodes
    shared between units are bit-identical (coordinates are the key)"""
    key, ids, edges = {}, [], {}
    for n, u in terrain(U).items():
        g = np.array([key.setdefault(tuple(v), len(key)) for v in u['V'].tolist()]); F = g[u['F']]
        for a, b in np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]).tolist():
            edges[(a, b)] = edges.get((a, b), 0) + 1
    P = np.array(list(key.keys())); bad, outer = [], 0
    for (a, b), c in edges.items():
        r = edges.get((b, a), 0)
        if c == 1 and r == 1:
            continue
        on = abs(abs(P[a][0]) - K.FAR) < 1e-6 and abs(abs(P[b][0]) - K.FAR) < 1e-6 or abs(abs(P[a][1]) - K.FAR) < 1e-6 and abs(abs(P[b][1]) - K.FAR) < 1e-6
        if c == 1 and r == 0 and on:
            outer += 1; continue
        bad.append(((P[a].round(3).tolist(), P[b].round(3).tolist()), c, r))
    return not bad, {'vertices': len(key), 'directedEdges': len(edges), 'outerBorderEdges': outer, 'problems': len(bad), 'first': bad[:4]}


def upward(U):
    out = {}
    for n, u in terrain(U).items():
        T = u['V'][u['F']]; nz = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])[:, 2]; out[n] = int((nz <= 0).sum())
    return all(v == 0 for v in out.values()), out


def ue_degenerate(U):
    """UE drop rule on float32 UE cm: |(P1 - P2) x (P0 - P2)|^2 < 1e-8"""
    out = {}
    for n, u in U.items():
        V = (u['V'][:, [1, 0, 2]] * 100.0).astype(np.float32).astype(np.float64); T = V[u['F']]
        c = np.cross(T[:, 1] - T[:, 2], T[:, 0] - T[:, 2]); out[n] = int(((c * c).sum(1) < 1e-8).sum())
    return all(v == 0 for v in out.values()), out


class Surface:
    """height lookup on the near terrain triangles (plan raster of triangle ids, 1 m cells)"""

    def __init__(self, U, half=K.NEAR, cell=1.0, groups=('nearTerrain',)):
        self.half, self.cell = half, cell; n = int(2 * half / cell); self.n = n; self.tid = np.full((n, n), -1, np.int64); self.T = []
        self.z = np.full((n, n), np.nan); self.slot = np.full((n, n), '', object)
        k = 0
        for nm, u in U.items():
            if u['rec']['group'] not in groups:
                continue
            T = u['V'][u['F']]; self.T.append(T); sk = [u['rec']['slots'][s] for s in u['S']]
            for ti, t in enumerate(T):
                x0, x1 = t[:, 0].min(), t[:, 0].max(); y0, y1 = t[:, 1].min(), t[:, 1].max()
                i0, i1 = int(math.floor((x0 + half) / cell)), int(math.ceil((x1 + half) / cell)); j0, j1 = int(math.floor((y0 + half) / cell)), int(math.ceil((y1 + half) / cell))
                xs = (np.arange(max(i0, 0), min(i1, n)) + 0.5) * cell - half; ys = (np.arange(max(j0, 0), min(j1, n)) + 0.5) * cell - half
                if not len(xs) or not len(ys):
                    k += 1; continue
                X, Y = np.meshgrid(xs, ys); w = self._bary(t, X.ravel(), Y.ravel()); m = (w >= -1e-9).all(0)
                if m.any():
                    ii = ((X.ravel()[m] + half) / cell).astype(int); jj = ((Y.ravel()[m] + half) / cell).astype(int); zz = w[:, m].T @ t[:, 2]
                    up = ~(self.z[jj, ii] >= zz); self.tid[jj[up], ii[up]] = k; self.z[jj[up], ii[up]] = zz[up]; self.slot[jj[up], ii[up]] = sk[ti]
                k += 1
        self.T = np.vstack(self.T)

    @staticmethod
    def _bary(t, x, y):
        (x1, y1), (x2, y2), (x3, y3) = t[0, :2], t[1, :2], t[2, :2]; d = (y2 - y3) * (x1 - x3) + (x3 - x2) * (y1 - y3)
        if abs(d) < 1e-12:                                              # vertical face: no plan footprint
            return np.full((3, len(np.atleast_1d(x))), -1.0)
        a = ((y2 - y3) * (x - x3) + (x3 - x2) * (y - y3)) / d; b = ((y3 - y1) * (x - x3) + (x1 - x3) * (y - y3)) / d; return np.array([a, b, 1 - a - b])

    def height(self, P):
        P = np.asarray(P, float); ii = ((P[:, 0] + self.half) / self.cell).astype(int); jj = ((P[:, 1] + self.half) / self.cell).astype(int)
        out = np.full(len(P), np.nan); ok = (ii >= 0) & (ii < self.n) & (jj >= 0) & (jj < self.n)
        for k in np.nonzero(ok)[0]:
            t = self.tid[jj[k], ii[k]]
            if t < 0:
                continue
            T = self.T[t]; w = self._bary(T, np.array([P[k, 0]]), np.array([P[k, 1]]))[:, 0]
            if (w < -1e-6).any():                                       # cell centre owner differs from this point's triangle: search 3 x 3
                for dj in (-1, 0, 1):
                    for di in (-1, 0, 1):
                        jj2, ii2 = jj[k] + dj, ii[k] + di
                        if 0 <= jj2 < self.n and 0 <= ii2 < self.n and self.tid[jj2, ii2] >= 0:
                            T2 = self.T[self.tid[jj2, ii2]]; w2 = self._bary(T2, np.array([P[k, 0]]), np.array([P[k, 1]]))[:, 0]
                            if (w2 >= -1e-6).all():
                                T, w = T2, w2
            out[k] = w @ T[:, 2]
        return out


def preserved_flat(U, G):
    """every terrain node inside an installed preserved zone (apron, approach corridor footprint, installed vista paint polygons, yard
    footprints) or its 12 m flat margin sits at the installed ground level GG (exactly inside 600 m; beyond, GG minus the curvature drop)"""
    worst, worst_out, n = 0.0, 0.0, 0
    for nm, u in terrain(U).items():
        V = u['V']; r = np.hypot(V[:, 0], V[:, 1]); m = r < 1200
        d = G.zone_distance(V[m, :2], skip=('roads',)); sel = d <= K.FLAT_IN - 1e-6
        if sel.any():
            rr = r[m][sel]; curv = np.maximum(rr - K.CURV0, 0) ** 2 / (2 * K.R_MOON); dev = np.abs(V[m][sel, 2] + curv - K.GG); n += int(sel.sum())
            inner = rr < K.CURV0
            if inner.any():
                worst = max(worst, float(dev[inner].max()))
            if (~inner).any():
                worst_out = max(worst_out, float(dev[~inner].max()))
    return worst == 0.0 and worst_out <= 1e-6, {'nodes': n, 'worstInside600mM': worst, 'worstBeyond600mM (float32 of GG - curvature)': worst_out}


def paint_above(U, S):
    """paint triangles sampled on a 1 m lattice (+ vertices): paint z - terrain z >= 5 mm everywhere it lies on near terrain"""
    u = U['SM_W03_GroundPaint']; T = u['V'][u['F']]; pts = [u['V']]
    for t in T:
        x0, x1 = t[:, 0].min(), t[:, 0].max(); y0, y1 = t[:, 1].min(), t[:, 1].max()
        X, Y = np.meshgrid(np.arange(math.floor(x0), math.ceil(x1) + 1, 1.0), np.arange(math.floor(y0), math.ceil(y1) + 1, 1.0))
        w = Surface._bary(t, X.ravel(), Y.ravel()); m = (w >= 0).all(0)
        if m.any():
            pts.append(np.c_[X.ravel()[m], Y.ravel()[m], w[:, m].T @ t[:, 2]])
    P = np.vstack(pts); inside = (np.abs(P[:, 0]) < K.NEAR) & (np.abs(P[:, 1]) < K.NEAR); P = P[inside]
    h = S.height(P[:, :2]); gap = P[:, 2] - h; ok = np.isfinite(gap); worst = P[ok][np.argmin(gap[ok])]
    good = (gap[ok] >= 0.005 - 1e-9) & (gap[ok] <= 0.05)            # above the ground, and never floating over a cut or a face
    return bool(good.all()), {'samples': int(ok.sum()), 'minGapM': float(gap[ok].min()), 'maxGapM': float(gap[ok].max()), 'outside5to50mm': int((~good).sum()),
                              'worstAtB': worst.round(2).tolist()}


def tri_box(T, mn, mx):
    """SAT triangle vs axis-aligned box (open: touching faces do not count)"""
    c = (mn + mx) / 2; h = (mx - mn) / 2; V = T - c; E = [V[1] - V[0], V[2] - V[1], V[0] - V[2]]; ax = [np.eye(3)[i] for i in range(3)]
    axes = ax + [np.cross(e, a) for e in E for a in ax] + [np.cross(E[0], E[1])]
    for a in axes:
        if np.dot(a, a) < 1e-18:
            continue
        p = V @ a; r = h @ np.abs(a)
        if p.min() >= r - 1e-9 or p.max() <= -r + 1e-9:
            return False
    return True


def keepout_hits(U, boxes, extra=()):
    hits = {k: [] for k in boxes}
    for nm, u in U.items():
        T = u['V'][u['F']]; lo, hi = T.min(1), T.max(1)
        for k, (mn, mx) in boxes.items():
            cand = np.nonzero((hi > mn).all(1) & (lo < mx).all(1))[0]
            for i in cand:
                if tri_box(T[i], mn, mx):
                    hits[k].append((nm, int(i)))
    return all(not v for v in hits.values()), {k: len(v) for k, v in hits.items()}
