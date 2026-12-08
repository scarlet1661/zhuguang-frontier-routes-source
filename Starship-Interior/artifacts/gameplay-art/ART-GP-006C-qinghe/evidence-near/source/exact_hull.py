# ART-GP-006 hull fix (Claude, MAIN-171): exact 3D convex hull of a float64 point cloud, and its verification.
# Why: the earlier proposals took their convex faces from Blender's bmesh.ops.convex_hull, which works in float32 with a
# size-relative epsilon. On the long, nearly cocircular point sets of the ring sectors it returned sliver faces that the
# declared points stick out of by up to 0.042 m (Codex MAIN-171). Here every orientation test is decided exactly: a float64
# determinant with a conservative error bound, falling back to exact rational arithmetic (fractions.Fraction of the very same
# float64 values) when the sign is not certain. The hull is therefore exact for the given points; no plane is shifted.
# Incremental hull: start from a non-degenerate tetrahedron, add points one at a time, replace the faces a point sees by a fan
# over the horizon. Faces are vertex-index triples into the de-duplicated point array, counter-clockwise seen from outside.
import math
from fractions import Fraction
import numpy as np
_ERR = 1e-12                                     # relative bound on the float determinant (Shewchuk's orient3d bound is ~8e-16)
class Exact:
    def __init__(self, P):
        self.P = np.asarray(P, float); self._q = {}
    def q(self, i):
        if i not in self._q: self._q[i] = tuple(Fraction(float(c)) for c in self.P[i])
        return self._q[i]
    def orient_exact(self, a, b, c, d):
        A, B, C, D = self.q(a), self.q(b), self.q(c), self.q(d)
        bx, by, bz = B[0] - A[0], B[1] - A[1], B[2] - A[2]; cx, cy, cz = C[0] - A[0], C[1] - A[1], C[2] - A[2]; dx, dy, dz = D[0] - A[0], D[1] - A[1], D[2] - A[2]
        det = bx * (cy * dz - cz * dy) - by * (cx * dz - cz * dx) + bz * (cx * dy - cy * dx)
        return (det > 0) - (det < 0)
    def orient_many(self, F, d):
        """Sign of det[b-a, c-a, p-a] for faces F (m, 3) and point index d: > 0 = p is outside face (a, b, c)."""
        P = self.P; a, b, c = P[F[:, 0]], P[F[:, 1]], P[F[:, 2]]; p = P[d]
        u, v, w = b - a, c - a, p - a
        det = u[:, 0] * (v[:, 1] * w[:, 2] - v[:, 2] * w[:, 1]) - u[:, 1] * (v[:, 0] * w[:, 2] - v[:, 2] * w[:, 0]) + u[:, 2] * (v[:, 0] * w[:, 1] - v[:, 1] * w[:, 0])
        perm = np.abs(u[:, 0]) * (np.abs(v[:, 1] * w[:, 2]) + np.abs(v[:, 2] * w[:, 1])) + np.abs(u[:, 1]) * (np.abs(v[:, 0] * w[:, 2]) + np.abs(v[:, 2] * w[:, 0])) \
             + np.abs(u[:, 2]) * (np.abs(v[:, 0] * w[:, 1]) + np.abs(v[:, 1] * w[:, 0]))
        s = np.sign(det).astype(int); amb = np.abs(det) <= _ERR * perm
        for k in np.nonzero(amb)[0]: s[k] = self.orient_exact(int(F[k, 0]), int(F[k, 1]), int(F[k, 2]), int(d))
        return s, int(amb.sum())
def hull(points):
    """Exact convex hull. Returns (P unique float64 (n, 3), faces list of (i, j, k), stats)."""
    P = np.unique(np.asarray(points, float), axis=0); n = len(P); X = Exact(P); amb_total = 0
    assert n >= 4, "a convex proxy needs at least 4 distinct points"
    i0 = int(np.argmin(P[:, 0])); i1 = int(np.argmax(np.linalg.norm(P - P[i0], axis=1)))
    ln = (P - P[i0]); t = P[i1] - P[i0]; i2 = int(np.argmax(np.linalg.norm(np.cross(ln, t), axis=1)))
    nrm = np.cross(P[i1] - P[i0], P[i2] - P[i0]); i3 = int(np.argmax(np.abs((P - P[i0]) @ nrm)))
    s = X.orient_exact(i0, i1, i2, i3); assert s != 0, "point cloud is flat"
    if s > 0: i1, i2 = i2, i1                                                           # make (i0, i1, i2) see i3 on its inner side
    faces = [(i0, i1, i2), (i0, i3, i1), (i1, i3, i2), (i2, i3, i0)]
    F = np.array(faces)
    for f in faces:
        rest = [x for x in (i0, i1, i2, i3) if x not in f][0]; assert X.orient_exact(*f, rest) < 0
    done = {i0, i1, i2, i3}
    order = np.argsort(-np.linalg.norm(P - P[[i0, i1, i2, i3]].mean(0), axis=1), kind="stable")
    for d in order:
        d = int(d)
        if d in done: continue
        done.add(d); sg, amb = X.orient_many(F, d); amb_total += amb
        vis = np.nonzero(sg > 0)[0]
        if not len(vis): continue
        visible = set(vis.tolist()); edges = {}
        for k in vis:
            a, b, c = F[k]
            for e in ((a, b), (b, c), (c, a)): edges[(int(e[0]), int(e[1]))] = True
        horizon = [e for e in edges if (e[1], e[0]) not in edges]
        keep = [tuple(int(x) for x in F[k]) for k in range(len(F)) if k not in visible]
        F = np.array(keep + [(u, v, d) for u, v in horizon])
    stats = {"points": n, "ambiguousFloatSigns": amb_total}
    return P, [tuple(int(x) for x in f) for f in F], stats
def verify(P, faces, exact=True):
    """Closure (every directed edge once, its reverse once), Euler V - E + F = 2, outward orientation, exact convexity (no point
    of the cloud strictly outside any face plane), degenerate faces, and the float support-plane residual as Codex measures it."""
    P = np.asarray(P, float); F = np.asarray(faces, int); X = Exact(P); rep = {}
    de = {}
    for a, b, c in F:
        for e in ((a, b), (b, c), (c, a)): de[(int(e[0]), int(e[1]))] = de.get((int(e[0]), int(e[1])), 0) + 1
    rep["closed"] = all(v == 1 for v in de.values()) and all((b, a) in de for a, b in de)
    used = sorted({int(i) for f in F for i in f}); E = len(de) // 2
    rep["vertices"], rep["edges"], rep["faces"] = len(used), E, len(F); rep["euler"] = len(used) - E + len(F); rep["eulerOk"] = rep["euler"] == 2
    cen = P[used].mean(0)
    n = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); A2 = np.linalg.norm(n, axis=1)
    longest = np.max(np.stack([np.linalg.norm(P[F[:, 1]] - P[F[:, 0]], axis=1), np.linalg.norm(P[F[:, 2]] - P[F[:, 1]], axis=1), np.linalg.norm(P[F[:, 0]] - P[F[:, 2]], axis=1)], 1), 1)
    rep["minAreaM2"] = float(A2.min() / 2); rep["minHeightM"] = float((A2 / longest).min()); rep["degenerateFaces"] = int((A2 <= 0).sum())
    nu = n / A2[:, None]; d = (nu * P[F[:, 0]]).sum(1)
    rep["outwardFloat"] = bool(np.all(nu @ cen - d < 0))
    if exact:
        bad = 0; amb = 0
        for p in range(len(P)):
            sg, a_ = X.orient_many(F, p); amb += a_; bad += int((sg > 0).sum())
        rep["exactConvexAllPointsInside"] = bad == 0; rep["exactOutsidePairs"] = bad; rep["exactTieBreaks"] = amb
        rep["exactOutward"] = all(X.orient_exact(*f, used[0] if used[0] not in f else used[1]) <= 0 for f in F)
    rep["supportResidualM"] = float(np.max(P @ nu.T - d))                                # Codex MAIN-171 metric (float)
    rep["ok"] = rep["closed"] and rep["eulerOk"] and rep["degenerateFaces"] == 0 and rep["outwardFloat"] and (not exact or (rep["exactConvexAllPointsInside"] and rep["exactOutward"]))
    return rep
if __name__ == "__main__":                                                               # self-test: cube, coplanar-rich cylinder, near-cocircular arc
    rng = np.random.default_rng(1)
    cube = np.array([(x, y, z) for x in (0, 1) for y in (0, 1) for z in (0, 1)], float) + 1e3
    P, Fc, st = hull(np.vstack([cube, cube[:4] * .5 + cube[4:] * .5])); print("cube", verify(P, Fc), st)
    t = np.linspace(0, 2 * np.pi, 41)[:-1]; cyl = np.array([(1300 + 7 * np.cos(a), 7 * np.sin(a), z) for a in t for z in (0, 4, 8)])
    P, Fc, st = hull(cyl); print("cylinder", verify(P, Fc), st)
    a = np.radians(np.linspace(0, 11.25, 5)); arc = np.array([(1050 + (260 + 20 * np.cos(b)) * np.cos(x), 20 * np.sin(b), 140 + (260 + 20 * np.cos(b)) * np.sin(x)) for x in a for b in np.linspace(0, 2 * np.pi, 15)[:-1]])
    P, Fc, st = hull(arc.astype(np.float32).astype(float)); print("ring arc", verify(P, Fc), st)
