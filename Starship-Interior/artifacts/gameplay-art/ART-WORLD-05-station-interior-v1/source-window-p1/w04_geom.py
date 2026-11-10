# ART-WORLD-02 P1 (Claude): float64 geometry tests shared by the build, the verifier and the read-only checker.
#   tri_tri / piece_dist   exact triangle-triangle distance (copied from the prep tool w02p1_plan.py, same closed-form cases)
#   coplanar_pairs         any-orientation coplanar overlap > 1 mm2 (planes within 1e-6 m, normals within 1e-9), as fl_check / Codex
#   tri_box_hits           exact SAT triangle vs axis-aligned box (13 axes)
#   convex_box_hit         exact SAT convex polyhedron vs axis-aligned box
#   inside_convex          points inside a convex hull given by its outward faces (tolerance in metres)
#   ue_drops               Unreal remove_degenerates reproduction |(P1-P2)x(P0-P2)|^2 < 1e-8 in cm, float32 positions
import numpy as np


def pt_tri(P, A, B, C):
    ab, ac, ap = B - A, C - A, P - A; d1, d2 = (ab * ap).sum(1), (ac * ap).sum(1)
    bp = P - B; d3, d4 = (ab * bp).sum(1), (ac * bp).sum(1); cp = P - C; d5, d6 = (ab * cp).sum(1), (ac * cp).sum(1)
    va = d3 * d6 - d5 * d4; vb = d5 * d2 - d1 * d6; vc = d1 * d4 - d3 * d2
    den = np.where(np.abs(va + vb + vc) < 1e-30, 1e-30, va + vb + vc); v = vb / den; w = vc / den; Q = A + ab * v[:, None] + ac * w[:, None]
    e = np.finfo(float).eps
    with np.errstate(divide='ignore', invalid='ignore'):
        Q = np.where(((vc <= 0) & (d1 >= 0) & (d3 <= 0))[:, None], A + ab * np.clip(d1 / np.where(d1 - d3 == 0, e, d1 - d3), 0, 1)[:, None], Q)
        Q = np.where(((vb <= 0) & (d2 >= 0) & (d6 <= 0))[:, None], A + ac * np.clip(d2 / np.where(d2 - d6 == 0, e, d2 - d6), 0, 1)[:, None], Q)
        Q = np.where(((va <= 0) & ((d4 - d3) >= 0) & ((d5 - d6) >= 0))[:, None],
                     B + (C - B) * np.clip((d4 - d3) / np.where((d4 - d3) + (d5 - d6) == 0, e, (d4 - d3) + (d5 - d6)), 0, 1)[:, None], Q)
    Q = np.where(((d1 <= 0) & (d2 <= 0))[:, None], A, Q); Q = np.where(((d3 >= 0) & (d4 <= d3))[:, None], B, Q); Q = np.where(((d6 >= 0) & (d5 <= d6))[:, None], C, Q)
    return np.linalg.norm(P - Q, axis=1)


def seg_seg(P1, Q1, P2, Q2):
    d1, d2, r = Q1 - P1, Q2 - P2, P1 - P2; a, e, f = (d1 * d1).sum(1), (d2 * d2).sum(1), (d2 * r).sum(1); c, b = (d1 * r).sum(1), (d1 * d2).sum(1)
    den = a * e - b * b
    with np.errstate(divide='ignore', invalid='ignore'):
        s = np.where(den > 1e-18, np.clip((b * f - c * e) / den, 0, 1), 0.0); t = (b * s + f) / np.where(e > 1e-18, e, 1.0)
        s = np.where(t < 0, np.clip(-c / np.where(a > 1e-18, a, 1.0), 0, 1), np.where(t > 1, np.clip((b - c) / np.where(a > 1e-18, a, 1.0), 0, 1), s)); t = np.clip(t, 0, 1)
    return np.linalg.norm((P1 + d1 * s[:, None]) - (P2 + d2 * t[:, None]), axis=1)


def seg_hits_tri(P, Q, A, B, C):
    d = Q - P; e1, e2 = B - A, C - A; h = np.cross(d, e2); a = (e1 * h).sum(1); ok = np.abs(a) > 1e-12; f = 1 / np.where(ok, a, 1.0); s = P - A
    u = f * (s * h).sum(1); q = np.cross(s, e1); v = f * (d * q).sum(1); t = f * (e2 * q).sum(1)
    return ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t >= 0) & (t <= 1)


def tri_tri(TA, TB):
    out = np.full(len(TA), np.inf)
    for i in range(3):
        out = np.minimum(out, pt_tri(TA[:, i], TB[:, 0], TB[:, 1], TB[:, 2])); out = np.minimum(out, pt_tri(TB[:, i], TA[:, 0], TA[:, 1], TA[:, 2]))
        for j in range(3):
            out = np.minimum(out, seg_seg(TA[:, i], TA[:, (i + 1) % 3], TB[:, j], TB[:, (j + 1) % 3]))
        hit = seg_hits_tri(TA[:, i], TA[:, (i + 1) % 3], TB[:, 0], TB[:, 1], TB[:, 2]) | seg_hits_tri(TB[:, i], TB[:, (i + 1) % 3], TA[:, 0], TA[:, 1], TA[:, 2])
        out = np.where(hit, 0.0, out)
    return out


def piece_dist(TA, TB, reach=3.0):
    la, ha, lb, hb = TA.min(1), TA.max(1), TB.min(1), TB.max(1); best = np.inf
    for k in range(0, len(TA), 400):
        g = np.maximum(np.maximum(la[k:k + 400, None] - hb[None], lb[None] - ha[k:k + 400, None]), 0); ia, ib = np.nonzero(np.linalg.norm(g, axis=2) <= min(reach, best))
        if len(ia):
            best = min(best, float(tri_tri(TA[k + ia], TB[ib]).min()))
    return best


# ---------------------------------------------------------------- coplanar overlaps (any orientation)
def _clip(s, c):
    for i in range(3):
        a, q = c[i], c[(i + 1) % 3]; inp, s = s, []
        if not inp:
            break
        for j in range(len(inp)):
            p, r = inp[j], inp[(j + 1) % len(inp)]
            sp = (q[0] - a[0]) * (p[1] - a[1]) - (q[1] - a[1]) * (p[0] - a[0]); sr = (q[0] - a[0]) * (r[1] - a[1]) - (q[1] - a[1]) * (r[0] - a[0])
            if sr >= 0:
                if sp < 0:
                    t = sp / (sp - sr); s.append((p[0] + t * (r[0] - p[0]), p[1] + t * (r[1] - p[1])))
                s.append(r)
            elif sp >= 0:
                t = sp / (sp - sr); s.append((p[0] + t * (r[0] - p[0]), p[1] + t * (r[1] - p[1])))
    return s


def coplanar_pairs(T, owner=None, min_mm2=1.0, dtol=1e-6, ntol=1e-9):
    """T (n,3,3) metres. Pairs on one plane (|n.n'| > 1 - ntol, offsets within dtol, either facing) whose overlap > min_mm2.
    owner: optional label per triangle (reported). Sliding window over the sorted plane offset of the sign-normalised normal."""
    T = np.asarray(T, float); N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); A2 = np.linalg.norm(N, axis=1); ok = A2 > 1e-14
    N[ok] /= A2[ok, None]
    flip = (N[:, 0] < -1e-12) | ((np.abs(N[:, 0]) <= 1e-12) & ((N[:, 1] < -1e-12) | ((np.abs(N[:, 1]) <= 1e-12) & (N[:, 2] < 0))))
    Nc = np.where(flip[:, None], -N, N); d = (Nc * T[:, 0]).sum(1)
    idx = np.nonzero(ok)[0]; idx = idx[np.argsort(d[idx], kind='stable')]; ds = d[idx]; lo, hi = T.min(1), T.max(1); hits = []
    j0 = 0
    for a in range(len(idx)):
        while ds[j0] < ds[a] - dtol:
            j0 += 1
        i = idx[a]
        for b in range(j0, a):
            j = idx[b]
            if abs(np.dot(Nc[i], Nc[j])) < 1 - ntol or np.any(lo[i] > hi[j] + dtol) or np.any(lo[j] > hi[i] + dtol):
                continue
            n = Nc[i]; u = np.cross(n, [1.0, 0, 0] if abs(n[0]) < 0.9 else [0, 1.0, 0]); u /= np.linalg.norm(u); w = np.cross(n, u)
            A_ = [(float(p @ u), float(p @ w)) for p in T[i]]; B_ = [(float(p @ u), float(p @ w)) for p in T[j]]
            A_, B_ = [t if (t[1][0] - t[0][0]) * (t[2][1] - t[0][1]) - (t[1][1] - t[0][1]) * (t[2][0] - t[0][0]) > 0 else [t[0], t[2], t[1]] for t in (A_, B_)]
            s = _clip(list(A_), B_)
            ar = (.5 * abs(sum(s[k][0] * s[k - 1][1] - s[k - 1][0] * s[k][1] for k in range(len(s)))) if len(s) > 2 else 0.0) * 1e6
            if ar > min_mm2:
                hits.append((int(i), int(j), round(ar, 3)) if owner is None else (owner[i], owner[j], int(i), int(j), round(ar, 3)))
    return hits


# ---------------------------------------------------------------- separating-axis tests
def tri_box_hits(T, lo, hi, eps=0.0):
    """exact SAT: does each triangle (n,3,3) intersect the closed box [lo, hi] (grown by eps)? -> bool (n,)"""
    T = np.asarray(T, float); c = (np.asarray(lo, float) + np.asarray(hi, float)) / 2; h = (np.asarray(hi, float) - np.asarray(lo, float)) / 2 + eps
    V = T - c; E = [V[:, 1] - V[:, 0], V[:, 2] - V[:, 1], V[:, 0] - V[:, 2]]; sep = np.zeros(len(T), bool)
    for k in range(3):                                                  # box face normals
        sep |= (V[:, :, k].min(1) > h[k]) | (V[:, :, k].max(1) < -h[k])
    n = np.cross(E[0], E[1]); dn = (n * V[:, 0]).sum(1); r = (np.abs(n) * h).sum(1); sep |= np.abs(dn) > r
    for e in E:                                                          # edge x box axis
        for k in range(3):
            ax = np.cross(np.eye(3)[k], e); p = (V * ax[:, None, :]).sum(2); r = (np.abs(ax) * h).sum(1)
            sep |= (p.min(1) > r) | (p.max(1) < -r)
    return ~sep


def convex_box_hit(P, faces, lo, hi, eps=0.0):
    """exact SAT between a convex polyhedron (points P, outward faces) and the box [lo, hi]; True = they overlap (touching counts)"""
    P = np.asarray(P, float); lo, hi = np.asarray(lo, float) - eps, np.asarray(hi, float) + eps
    B = np.array([(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
    axes = [np.eye(3)[k] for k in range(3)]
    F = np.asarray(faces, int); FN = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); axes += list(FN)
    edges = {tuple(sorted((int(f[i]), int(f[(i + 1) % 3])))) for f in F for i in range(3)}
    for a, b in edges:
        for k in range(3):
            axes.append(np.cross(P[b] - P[a], np.eye(3)[k]))
    for ax in axes:
        if np.linalg.norm(ax) < 1e-12:
            continue
        p, q = P @ ax, B @ ax
        if p.max() < q.min() or q.max() < p.min():
            return False
    return True


def inside_convex(X, P, faces, tol=1e-6):
    """bool per point: inside or within tol of the convex hull (P, outward faces)"""
    P = np.asarray(P, float); F = np.asarray(faces, int); n = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); n /= np.linalg.norm(n, axis=1)[:, None]
    d = (n * P[F[:, 0]]).sum(1)
    return np.all(np.asarray(X, float) @ n.T - d <= tol, axis=1)


def inside_box(X, c, h, axes, tol=1e-6):
    q = (np.asarray(X, float) - np.asarray(c, float)) @ np.asarray(axes, float).T
    return np.all(np.abs(q) <= np.asarray(h, float) + tol, axis=1)


def ue_drops(T_cm32):
    """Unreal remove_degenerates reproduction on float32 cm triangles (n,3,3): |(P1-P2)x(P0-P2)|^2 < 1e-8"""
    T = np.asarray(T_cm32, np.float32).astype(np.float64)
    c = np.cross(T[:, 1] - T[:, 2], T[:, 0] - T[:, 2])
    return np.nonzero((c * c).sum(1) < 1e-8)[0]
