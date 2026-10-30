# ART-GP-010-P0 collision fix (Claude): 3D convex hull (incremental, float64) and point-in-convex tests, numpy only.
# hull(P) returns (vertex indices used, triangles (m, 3) into P with outward winding, plane normals n, offsets d) with n.p <= d inside.
# The topology is built on a deterministic joggle of 1e-5 x scale (as qhull 'QJ'): exactly coplanar cap rings and collinear points would
# otherwise leave near-zero faces whose visibility flips inside the tolerance. Each face plane is then pushed out to the farthest ORIGINAL point
# along its normal, so every original point is inside by construction; the region exceeds the true hull by at most the joggle.
import numpy as np

JOGGLE, EPS = 1e-5, 1e-10


def _build(P, e):
    n = len(P)
    i0 = 0; i1 = int(np.argmax(np.linalg.norm(P - P[i0], axis=1)))
    d01 = P[i1] - P[i0]
    i2 = int(np.argmax(np.linalg.norm(np.cross(P - P[i0], d01), axis=1)))
    nrm = np.cross(d01, P[i2] - P[i0])
    i3 = int(np.argmax(np.abs((P - P[i0]) @ nrm)))
    assert abs((P[i3] - P[i0]) @ nrm) > e * np.linalg.norm(nrm), 'degenerate (flat) point set'
    faces = []; cen = P[[i0, i1, i2, i3]].mean(0)
    for a, b, c in ((i0, i1, i2), (i0, i1, i3), (i0, i2, i3), (i1, i2, i3)):
        if (cen - P[a]) @ np.cross(P[b] - P[a], P[c] - P[a]) > 0:
            a, b = b, a
        faces.append([a, b, c])
    for k in range(n):
        if k in (i0, i1, i2, i3):
            continue
        p = P[k]; vis = []
        for fi, (a, b, c) in enumerate(faces):
            nn = np.cross(P[b] - P[a], P[c] - P[a]); L = np.linalg.norm(nn)
            if L > 0 and (p - P[a]) @ nn / L > e:
                vis.append(fi)
        if not vis:
            continue
        edges = set()
        for fi in vis:
            a, b, c = faces[fi]; edges |= {(a, b), (b, c), (c, a)}
        horizon = [(u, v) for (u, v) in edges if (v, u) not in edges]
        vs = set(vis); faces = [f for i, f in enumerate(faces) if i not in vs] + [[u, v, k] for u, v in horizon]   # same winding as the removed faces
    return np.array(faces, int)


def hull(P, eps=EPS):
    P0 = np.asarray(P, float); scale = max(1.0, float(np.abs(P0).max()))
    for seed in range(20261030, 20261040):
        Pj = P0 + np.random.default_rng(seed).uniform(-1.0, 1.0, P0.shape) * JOGGLE * scale
        F = _build(Pj, eps * scale)
        N = np.cross(Pj[F[:, 1]] - Pj[F[:, 0]], Pj[F[:, 2]] - Pj[F[:, 0]]); L = np.linalg.norm(N, axis=1)
        if (L <= 1e-12).any():
            continue
        N = N / L[:, None]
        if (Pj @ N.T - (N * Pj[F[:, 0]]).sum(1)).max() > 1e-8 * scale:  # the joggled build itself must be a hull
            continue
        E = {}
        for a, b, c in F:
            for u, v in ((a, b), (b, c), (c, a)):
                E[(u, v)] = E.get((u, v), 0) + 1
        if not all(c == 1 and E.get((v, u)) == 1 for (u, v), c in E.items()):
            continue
        D = (P0 @ N.T).max(0)                                            # push each plane out to the farthest original point
        return np.unique(F), F, N, D
    raise AssertionError('convex hull failed for every joggle seed')


def inside(Q, N, D, tol=1e-4):
    """points Q (k, 3) inside the convex N.x <= D (+ tol)"""
    return (np.asarray(Q, float) @ N.T - D <= tol).all(1)


def volume(P, F):
    T = P[F]
    return float(np.einsum('ij,ij->i', T[:, 0], np.cross(T[:, 1], T[:, 2])).sum() / 6.0)
