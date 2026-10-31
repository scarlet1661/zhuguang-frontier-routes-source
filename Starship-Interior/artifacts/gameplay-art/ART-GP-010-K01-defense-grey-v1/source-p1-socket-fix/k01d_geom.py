# ART-GP-010-P0 (Claude): exact triangle-soup geometry in float64 numpy (no sampling): paired point-triangle and segment-segment
# distances (Ericson, Real-Time Collision Detection 5.1.5 / 5.1.9), triangle-triangle overlap by the separating axis theorem (11 axes,
# plus the 6 in-plane axes for coplanar pairs), and soup-to-soup minimum distance with an AABB broad phase. Touching counts as overlap.
import numpy as np

EPS = 1e-12


def _dot(a, b):
    return np.einsum('ij,ij->i', a, b)


def pt_tri(p, a, b, c):
    """distance from points p to triangles (a, b, c), all (N, 3)"""
    ab, ac, ap = b - a, c - a, p - a
    d1, d2 = _dot(ab, ap), _dot(ac, ap)
    bp = p - b; d3, d4 = _dot(ab, bp), _dot(ac, bp)
    cp = p - c; d5, d6 = _dot(ab, cp), _dot(ac, cp)
    va = d3 * d6 - d5 * d4; vb = d5 * d2 - d1 * d6; vc = d1 * d4 - d3 * d2
    den = va + vb + vc; den = np.where(np.abs(den) < EPS, EPS, den)
    v = vb / den; w = vc / den; q = a + ab * v[:, None] + ac * w[:, None]                     # interior; regions below override in reverse priority
    m3 = (va <= 0) & ((d4 - d3) >= 0) & ((d5 - d6) >= 0); t = (d4 - d3) / np.where(np.abs((d4 - d3) + (d5 - d6)) < EPS, EPS, (d4 - d3) + (d5 - d6))
    q = np.where(m3[:, None], b + (c - b) * t[:, None], q)                                    # edge bc
    m2 = (vb <= 0) & (d2 >= 0) & (d6 <= 0); t = d2 / np.where(np.abs(d2 - d6) < EPS, EPS, d2 - d6); q = np.where(m2[:, None], a + ac * t[:, None], q)
    q = np.where(((d6 >= 0) & (d5 <= d6))[:, None], c, q)
    m = (vc <= 0) & (d1 >= 0) & (d3 <= 0); t = d1 / np.where(np.abs(d1 - d3) < EPS, EPS, d1 - d3); q = np.where(m[:, None], a + ab * t[:, None], q)
    q = np.where(((d3 >= 0) & (d4 <= d3))[:, None], b, q)
    q = np.where(((d1 <= 0) & (d2 <= 0))[:, None], a, q)                                     # Ericson's order: a > b > ab > c > ac > bc > interior
    return np.linalg.norm(p - q, axis=1)


def seg_seg(p1, q1, p2, q2):
    """distance between segments p1q1 and p2q2, all (N, 3)"""
    d1, d2, r = q1 - p1, q2 - p2, p1 - p2
    a, e, f = _dot(d1, d1), _dot(d2, d2), _dot(d2, r); c = _dot(d1, r); b = _dot(d1, d2)
    den = a * e - b * b
    s = np.where(den > EPS, np.clip((b * f - c * e) / np.where(den > EPS, den, 1.0), 0, 1), 0.0)
    t = (b * s + f) / np.where(e > EPS, e, 1.0)
    t = np.where(e > EPS, t, 0.0)
    s = np.where(t < 0, np.clip(-c / np.where(a > EPS, a, 1.0), 0, 1), np.where(t > 1, np.clip((b - c) / np.where(a > EPS, a, 1.0), 0, 1), s))
    t = np.clip(t, 0, 1)
    s = np.where(e > EPS, s, np.clip(-c / np.where(a > EPS, a, 1.0), 0, 1))
    s = np.where(a > EPS, s, 0.0)
    return np.linalg.norm((p1 + d1 * s[:, None]) - (p2 + d2 * t[:, None]), axis=1)


def tri_tri_overlap(A, B):
    """A, B (N, 3, 3) paired triangles -> bool overlap (closed sets; touching = True)"""
    ea = [A[:, 1] - A[:, 0], A[:, 2] - A[:, 1], A[:, 0] - A[:, 2]]; eb = [B[:, 1] - B[:, 0], B[:, 2] - B[:, 1], B[:, 0] - B[:, 2]]
    na, nb = np.cross(ea[0], -ea[2]), np.cross(eb[0], -eb[2])
    axes = [na, nb] + [np.cross(x, y) for x in ea for y in eb]
    par = np.linalg.norm(np.cross(na, nb), axis=1) <= 1e-9 * np.linalg.norm(na, axis=1) * np.linalg.norm(nb, axis=1)
    axes += [np.cross(na, x) for x in ea] + [np.cross(nb, y) for y in eb]
    sep = np.zeros(len(A), bool)
    for k, ax in enumerate(axes):
        L = np.linalg.norm(ax, axis=1); use = L > 1e-12
        if k >= 11:
            use &= par                                                     # in-plane axes only for coplanar / parallel pairs
        pa = np.einsum('nij,nj->ni', A, ax); pb = np.einsum('nij,nj->ni', B, ax)
        tol = 1e-9 * np.maximum(L, 1.0)
        sep |= use & ((pa.max(1) < pb.min(1) - tol) | (pb.max(1) < pa.min(1) - tol))
    return ~sep


def tri_tri_dist(A, B):
    d = np.full(len(A), np.inf)
    for i in range(3):
        d = np.minimum(d, pt_tri(A[:, i], B[:, 0], B[:, 1], B[:, 2])); d = np.minimum(d, pt_tri(B[:, i], A[:, 0], A[:, 1], A[:, 2]))
        for j in range(3):
            d = np.minimum(d, seg_seg(A[:, i], A[:, (i + 1) % 3], B[:, j], B[:, (j + 1) % 3]))
    return np.where(tri_tri_overlap(A, B), 0.0, d)


def aabb(T):
    return T.min(1), T.max(1)


def soup(A, B, dmax, chunk=400000):
    """exact minimum distance between soups A (n, 3, 3) and B (m, 3, 3), counted only up to dmax.
    Returns dict: min (None if every pair is farther than dmax by AABB), argmin pair (ia, ib), overlapping pair count and indices (<= 64)."""
    if len(A) == 0 or len(B) == 0:
        return {'min': None, 'pair': None, 'overlaps': 0, 'overlapPairs': []}
    alo, ahi = aabb(A); blo, bhi = aabb(B)
    glo, ghi = alo.min(0) - dmax, ahi.max(0) + dmax
    bi = np.nonzero(np.all(bhi >= glo, 1) & np.all(blo <= ghi, 1))[0]
    if len(bi) == 0:
        return {'min': None, 'pair': None, 'overlaps': 0, 'overlapPairs': []}
    blo, bhi = blo[bi], bhi[bi]
    best, pair, nov, ovp = np.inf, None, 0, []
    step = max(1, chunk // max(1, len(bi)))
    for s in range(0, len(A), step):
        lo, hi = alo[s:s + step], ahi[s:s + step]
        gap = np.maximum(0.0, np.maximum(blo[None] - hi[:, None], lo[:, None] - bhi[None]))
        ok = (gap ** 2).sum(2) <= dmax * dmax
        ia, jb = np.nonzero(ok)
        if len(ia) == 0:
            continue
        ia = ia + s; jb = bi[jb]
        d = tri_tri_dist(A[ia], B[jb])
        k = int(np.argmin(d))
        if d[k] < best:
            best, pair = float(d[k]), (int(ia[k]), int(jb[k]))
        z = d <= 0.0
        nov += int(z.sum())
        if len(ovp) < 64:
            ovp += [(int(a), int(b)) for a, b in zip(ia[z][:64], jb[z][:64])]
    return {'min': None if pair is None else best, 'pair': pair, 'overlaps': nov, 'overlapPairs': ovp[:64]}


def soup_labels(A, B, lab, nlab, dmax, chunk=400000):
    """per-label exact minimum distance from soup A to the labelled soup B (labels 0..nlab-1), counted up to dmax.
    Returns (min (nlab,) with inf where nothing is within dmax, argmin pair per label (ia, ib) or None, overlap count per label)."""
    best = np.full(nlab, np.inf); pair = [None] * nlab; nov = np.zeros(nlab, int)
    if len(A) == 0 or len(B) == 0:
        return best, pair, nov
    alo, ahi = aabb(A); blo, bhi = aabb(B)
    glo, ghi = alo.min(0) - dmax, ahi.max(0) + dmax
    bi = np.nonzero(np.all(bhi >= glo, 1) & np.all(blo <= ghi, 1))[0]
    if len(bi) == 0:
        return best, pair, nov
    blo, bhi = blo[bi], bhi[bi]
    step = max(1, chunk // max(1, len(bi)))
    for s in range(0, len(A), step):
        lo, hi = alo[s:s + step], ahi[s:s + step]
        gap = np.maximum(0.0, np.maximum(blo[None] - hi[:, None], lo[:, None] - bhi[None]))
        ia, jb = np.nonzero((gap ** 2).sum(2) <= dmax * dmax)
        if len(ia) == 0:
            continue
        ia = ia + s; jb = bi[jb]; d = tri_tri_dist(A[ia], B[jb]); L = lab[jb]
        for l in np.unique(L):
            m = np.nonzero(L == l)[0]; k = m[np.argmin(d[m])]
            if d[k] < best[l]:
                best[l] = d[k]; pair[l] = (int(ia[k]), int(jb[k]))
            nov[l] += int((d[m] <= 0).sum())
    return best, pair, nov


def box_tris(lo, hi):
    """closed AABB as 12 triangles (n, 3, 3)"""
    x, y, z = zip(lo, hi); V = np.array([(x[i], y[j], z[k]) for i in (0, 1) for j in (0, 1) for k in (0, 1)], float)
    Q = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return np.array([[V[q[0]], V[q[1]], V[q[2]]] for q in Q] + [[V[q[0]], V[q[2]], V[q[3]]] for q in Q])


def inside_box(P_, lo, hi):
    return bool(np.any(np.all((P_ >= lo) & (P_ <= hi), 1)))
