# TL26 rest cabin bunk study (Claude): small geometry kit. Faces are lists of 3D points, outward by the right-hand rule (as the P0 kit).
# Profiles live in the (y, z) plane and are counter-clockwise with y to the right and z up; prisms / lofts run along +x.
import math
import numpy as np
F_ = []
def face(P, pc, zn, pt): F_.append((np.asarray(P, float), pc, zn, pt))
def box(x0, x1, y0, y1, z0, z1, pc, zn, pt, skip=()):
    S = {'-x': [(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)], '+x': [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)],
         '-y': [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], '+y': [(x0, y1, z0), (x0, y1, z1), (x1, y1, z1), (x1, y1, z0)],
         '-z': [(x0, y0, z0), (x0, y1, z0), (x1, y1, z0), (x1, y0, z0)], '+z': [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]}
    for k, P in S.items():
        if k not in skip: face(P, pc, zn, pt)
def area2(P):
    return 0.5 * sum(P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1] for i in range(len(P)))
def earclip(P):
    """triangles (index triples) of a simple CCW polygon"""
    idx = list(range(len(P))); T = []; P = [np.asarray(p, float) for p in P]
    def inside(p, a, b, c):
        d = lambda u, v, w: (v[0] - u[0]) * (w[1] - u[1]) - (v[1] - u[1]) * (w[0] - u[0])
        return d(a, b, p) >= -1e-12 and d(b, c, p) >= -1e-12 and d(c, a, p) >= -1e-12
    guard = 0
    while len(idx) > 3 and guard < 10000:
        guard += 1
        for k in range(len(idx)):
            i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]; a, b, c = P[i0], P[i1], P[i2]
            if (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) <= 1e-12: continue
            if any(inside(P[j], a, b, c) for j in idx if j not in (i0, i1, i2)): continue
            T.append((i0, i1, i2)); idx.pop(k); break
        else: raise RuntimeError('earclip failed')
    T.append(tuple(idx)); return T
def convex(P):
    n = len(P)
    for i in range(n):
        a, b, c = P[i - 1], P[i], P[(i + 1) % n]
        if (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0]) < -1e-9: return False
    return True
def cap(Y, x, pc, zn, pt, flip):
    """end cap of a profile at x; flip = the -x end"""
    P3 = [(x, p[0], p[1]) for p in Y]
    if convex(Y): face(P3[::-1] if flip else P3, pc, zn, pt); return
    for t in earclip(Y):
        q = [P3[i] for i in t]; face(q[::-1] if flip else q, pc, zn, pt)
def loft(xs, profs, pc, zn, pt, caps=(True, True), tri=None):
    """sections at xs (increasing) with matching CCW profiles; quads split into triangles where not planar"""
    for i in range(len(xs) - 1):
        A, B = profs[i], profs[i + 1]; n = len(A)
        for k in range(n):
            q = [(xs[i], *A[k]), (xs[i], *A[(k + 1) % n]), (xs[i + 1], *B[(k + 1) % n]), (xs[i + 1], *B[k])]; q = np.array(q, float)
            nr = np.cross(q[1] - q[0], q[2] - q[0]); pl = abs(np.dot(q[3] - q[0], nr / (np.linalg.norm(nr) + 1e-12)))
            if np.linalg.norm(q[0] - q[3]) < 1e-9 and np.linalg.norm(q[1] - q[2]) < 1e-9: continue
            if (tri if tri is not None else pl > 1e-4): face(q[[0, 1, 2]], pc, zn, pt); face(q[[0, 2, 3]], pc, zn, pt)
            else: face(q, pc, zn, pt)
    if caps[0]: cap(profs[0], xs[0], pc, zn, pt, True)
    if caps[1]: cap(profs[-1], xs[-1], pc, zn, pt, False)
def prism(x0, x1, prof, pc, zn, pt, caps=(True, True)): loft([x0, x1], [prof, prof], pc, zn, pt, caps)
def inset(C, d):
    """CCW polygon C moved inward by d (lines offset, neighbours intersected)"""
    C = [np.asarray(c, float) for c in C]; n = len(C); L = []
    for i in range(n):
        a, b = C[i], C[(i + 1) % n]; t = (b - a) / np.linalg.norm(b - a); L.append((a + np.array([-t[1], t[0]]) * d, t))
    out = []
    for i in range(n):
        (p, u), (q, v) = L[i - 1], L[i]; M = np.array([u, -v]).T; s = np.linalg.solve(M, q - p); out.append(p + u * s[0])
    return out
def fillet(C, R, k):
    """rounded CCW convex polygon: corner i rounded with radius R[i] by k segments (k + 1 points per corner)"""
    C = [np.asarray(c, float) for c in C]; n = len(C); out = []
    for i in range(n):
        P, A, B = C[i], C[i - 1], C[(i + 1) % n]; u = (A - P) / np.linalg.norm(A - P); v = (B - P) / np.linalg.norm(B - P)
        ang = math.acos(max(-1.0, min(1.0, float(u @ v)))); r = max(R[i], 0.02); t = r / math.tan(ang / 2); bis = (u + v) / np.linalg.norm(u + v); c = P + bis * (r / math.sin(ang / 2))
        p1, p2 = P + u * t, P + v * t; a1 = math.atan2(*(p1 - c)[::-1]); a2 = math.atan2(*(p2 - c)[::-1]); d = (a2 - a1 + math.pi) % (2 * math.pi) - math.pi
        for j in range(k + 1): a = a1 + d * j / k; out.append(c + r * np.array([math.cos(a), math.sin(a)]))
    return out
def rounded_solid(x0, x1, corners, radii, re, pc, zn, pt, k=4, ke=4, warp=None, dens=6.0):
    """box-like solid along x: the CCW corner polygon rounded in section (radii) and at both x ends (radius re, ke steps); warp(y, z, d) -> z moves top points
    (used for the mattress sag); every section has the same point count"""
    xs, prof = [], []
    phis = [math.pi / 2 * j / ke for j in range(ke + 1)]
    seq = [(x0 + re * (1 - math.sin(p)), re * (1 - math.cos(p))) for p in phis[::-1]] + [(x1 - re * (1 - math.sin(p)), re * (1 - math.cos(p))) for p in phis]
    cnt = None
    for x, d in seq:
        Q = fillet(inset(corners, d), [max(r - d, 0.02) for r in radii], k)
        if warp:                                                            # straight runs between the corner arcs get extra points (same count in every section) so the warp shows
            if cnt is None: cnt = [max(0, int(np.linalg.norm(Q[(i + 1) % len(Q)] - Q[i]) // dens)) if (i % (k + 1)) == k else 0 for i in range(len(Q))]
            R2 = []
            for i, q in enumerate(Q):
                R2.append(q); nx = Q[(i + 1) % len(Q)]
                for j in range(1, cnt[i] + 1): R2.append(q + (nx - q) * j / (cnt[i] + 1))
            Q = [np.array([q[0], warp(q[0], q[1], d)]) for q in R2]
        xs.append(x); prof.append(Q)
    loft(xs, prof, pc, zn, pt, tri=True)
def offset_polyline(P, o):
    """polyline P (list of (y, z)) offset by o to its LEFT (walking along P), mitred"""
    P = [np.asarray(p, float) for p in P]; n = len(P); N = []
    for i in range(n - 1):
        t = (P[i + 1] - P[i]) / np.linalg.norm(P[i + 1] - P[i]); N.append(np.array([-t[1], t[0]]))
    out = []
    for i in range(n):
        if i == 0: m = N[0]
        elif i == n - 1: m = N[-1]
        else: m = N[i - 1] + N[i]; m = m / np.linalg.norm(m); m = m / max(float(m @ N[i]), 1e-6)
        out.append(P[i] + m * o)
    return out
def sweep(path, r, seg, pc, zn, pt, B=(0.0, 1.0, 0.0), caps=(True, True)):
    """tube of a regular seg-gon (radius r) along a planar polyline whose plane normal is B; mitred corners"""
    path = [np.asarray(p, float) for p in path]; B = np.asarray(B, float); n = len(path); T = [(path[i + 1] - path[i]) / np.linalg.norm(path[i + 1] - path[i]) for i in range(n - 1)]
    rings = []
    for i in range(n):
        if i == 0: t = T[0]; m = np.cross(B, t); s = 1.0
        elif i == n - 1: t = T[-1]; m = np.cross(B, t); s = 1.0
        else:
            m1, m2 = np.cross(B, T[i - 1]), np.cross(B, T[i]); m = m1 + m2; m = m / np.linalg.norm(m); s = 1.0 / max(float(m @ m1), 1e-6)
        rings.append([path[i] + r * (math.cos(2 * math.pi * (j + 0.5) / seg) * m * s + math.sin(2 * math.pi * (j + 0.5) / seg) * B) for j in range(seg)])
    for i in range(n - 1):
        for j in range(seg):
            a, b, c, d = rings[i][j], rings[i][(j + 1) % seg], rings[i + 1][(j + 1) % seg], rings[i + 1][j]; q = [a, b, c, d]
            nr = np.cross(b - a, c - b); ctr = path[i] + path[i + 1]; ctr = ctr / 2
            if np.dot(nr, (a + c) / 2 - ctr) < 0: q = q[::-1]
            face(q, pc, zn, pt)
    for i, end in ((0, caps[0]), (n - 1, caps[1])):
        if not end: continue
        q = rings[i]; out = -T[0] if i == 0 else T[-1]; nr = np.cross(q[1] - q[0], q[2] - q[1])
        face(q if np.dot(nr, out) > 0 else q[::-1], pc, zn, pt)
