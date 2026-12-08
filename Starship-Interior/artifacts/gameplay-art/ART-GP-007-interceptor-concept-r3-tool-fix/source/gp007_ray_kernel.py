# ART-GP-007 r3-tool-fix (Claude, MAIN-189 item 1): ray / triangle kernels for gp007_r3_rays.py.
#   nearest_watertight - the fix. Watertight ray / triangle test (Woop, Benthin, Wald 2013, "Watertight Ray/Triangle Intersection"), float64,
#                        double-sided, edges and vertices INCLUSIVE. The ray is sheared so it runs along +z of a permuted frame; each edge
#                        function is the 2D cross product X.x*Y.y - X.y*Y.x of two transformed vertices, so an edge shared by two triangles is
#                        evaluated from bit-identical operands in both and only its sign flips (IEEE subtraction is exactly antisymmetric):
#                        a ray through a shared edge or vertex cannot fall between the two triangles. No epsilon, no angle special case.
#                        Zero edge functions count as inside; the paper's higher-precision fallback for exact zeros is not available here
#                        (numpy.longdouble is 64-bit on Windows) - inclusive edges make it unnecessary for the watertight property.
#   nearest_mt         - the r3 kernel (Moller-Trumbore with strict u, v >= 0 and no tolerance), kept ONLY to reproduce the MAIN-189 failure
#                        in the before / after evidence. Each triangle computes its own barycentrics, so at a shared edge both can round
#                        to slightly negative and the ray slips through (T1 -29 / -27 / -26 deg missed Hull_SpineRail).
# Both return (t, triangle index) of the nearest hit with t > tmin, or (None, None).
import numpy as np
class Mesh:
    def __init__(self, tris):
        t = np.asarray(tris, np.float64); self.V0, self.V1, self.V2 = t[:, 0], t[:, 1], t[:, 2]; self.E1, self.E2 = self.V1 - self.V0, self.V2 - self.V0; self.n = len(t)
def nearest_watertight(m, o, d, tmin=1e-9):
    o = np.asarray(o, np.float64); d = np.asarray(d, np.float64)
    kz = int(np.argmax(np.abs(d))); kx = (kz + 1) % 3; ky = (kx + 1) % 3
    if d[kz] < 0: kx, ky = ky, kx                                                     # keep the winding of the permuted frame
    Sx, Sy, Sz = d[kx] / d[kz], d[ky] / d[kz], 1.0 / d[kz]
    A, B, C = m.V0 - o, m.V1 - o, m.V2 - o
    Ax, Ay = A[:, kx] - Sx * A[:, kz], A[:, ky] - Sy * A[:, kz]
    Bx, By = B[:, kx] - Sx * B[:, kz], B[:, ky] - Sy * B[:, kz]
    Cx, Cy = C[:, kx] - Sx * C[:, kz], C[:, ky] - Sy * C[:, kz]
    U = Cx * By - Cy * Bx; V = Ax * Cy - Ay * Cx; W = Bx * Ay - By * Ax
    ok = (((U >= 0) & (V >= 0) & (W >= 0)) | ((U <= 0) & (V <= 0) & (W <= 0)))
    det = U + V + W; ok &= det != 0                                                    # det == 0: ray parallel to (or in) the plane, or a degenerate triangle
    T = U * (Sz * A[:, kz]) + V * (Sz * B[:, kz]) + W * (Sz * C[:, kz])
    t = np.full(m.n, np.inf); t[ok] = T[ok] / det[ok]; ok &= t > tmin
    if not ok.any(): return None, None
    i = int(np.nonzero(ok)[0][np.argmin(t[ok])]); return float(t[i]), i
def nearest_mt(m, o, d, tmin=1e-9):
    o = np.asarray(o, np.float64); d = np.asarray(d, np.float64)
    p = np.cross(d, m.E2); det = (m.E1 * p).sum(1); ok = np.abs(det) > 1e-14; inv = np.zeros_like(det); inv[ok] = 1 / det[ok]; s = o - m.V0
    u = (s * p).sum(1) * inv; q = np.cross(s, m.E1); v = (q @ d) * inv; t = (m.E2 * q).sum(1) * inv
    hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > tmin)
    if not hit.any(): return None, None
    i = int(np.nonzero(hit)[0][np.argmin(t[hit])]); return float(t[i]), i
def exact_hit(tri, o, d):
    """exact rational check of one triangle (inputs taken as their float values): (t, (b0, b1, b2)) as Fractions, or None if parallel"""
    from fractions import Fraction as Fr
    P = [[Fr(float(c)) for c in v] for v in tri]; O = [Fr(float(c)) for c in o]; D = [Fr(float(c)) for c in d]
    sub = lambda a, b: [a[i] - b[i] for i in range(3)]; dot = lambda a, b: sum(a[i] * b[i] for i in range(3))
    cross = lambda a, b: [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
    e1, e2 = sub(P[1], P[0]), sub(P[2], P[0]); n = cross(e1, e2); dn = dot(D, n)
    if dn == 0: return None
    t = dot(sub(P[0], O), n) / dn; X = [O[i] + t * D[i] for i in range(3)]; nn = dot(n, n)
    b1 = dot(cross(sub(X, P[0]), e2), n) / nn; b2 = dot(cross(e1, sub(X, P[0])), n) / nn
    return t, (1 - b1 - b2, b1, b2)
