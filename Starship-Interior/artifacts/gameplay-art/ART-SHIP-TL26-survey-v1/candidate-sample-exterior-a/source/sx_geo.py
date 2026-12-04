# TL26 sample-module exterior study (Claude): geometry kit for parts that hug the faceted sample hull.
# The hull is a 28-sided polygon (same vertex angles at every station) revolved about the axis (Y 330, Z 105):
# cylinder R 250 up to X 672, three conical dome rings, flat bow face at X 758.6 (R 125).
# Surface parameters: m = distance along the profile (0 at X 672, negative aft on the cylinder, m_rim at the face rim,
# growing inwards on the face) and phi = angle about the axis in degrees (0 = +Y, 90 = +Z, 180 = -Y).
import math
import numpy as np

Y0, Z0 = 330.0, 105.0


class Hull:
    def __init__(self, P):
        """P: vertices of the Hull_Sample 'shell' piece (to read the exact stations and vertex angles)."""
        r = np.hypot(P[:, 1] - Y0, P[:, 2] - Z0)
        st = []
        for x in (672.0, 706.2, 736.3, 758.6):
            m = np.abs(P[:, 0] - x) < 0.06
            st.append((float(P[m, 0].mean()), float(r[m].max())))
        self.st = st
        m = (np.abs(P[:, 0] - 300.0) < 0.06) & (r > 249.0)
        a = np.degrees(np.arctan2(P[m, 2] - Z0, P[m, 1] - Y0))
        V = np.unique(np.round(a, 4))
        self.V = np.concatenate([V, [V[0] + 360.0]])
        L = [0.0]
        for (x0, r0), (x1, r1) in zip(st, st[1:]):
            L.append(L[-1] + math.hypot(x1 - x0, r1 - r0))
        self.mk = L                      # m at the stations; L[-1] = m_rim
        self.m_rim = L[-1]

    def prof(self, m):
        st, mk = self.st, self.mk
        if m <= 0.0:
            return st[0][0] + m, st[0][1], 'cyl'
        if m >= self.m_rim:
            return st[-1][0], st[-1][1] - (m - self.m_rim), 'face'
        for k in range(3):
            if m <= mk[k + 1]:
                t = (m - mk[k]) / (mk[k + 1] - mk[k])
                return st[k][0] + t * (st[k + 1][0] - st[k][0]), st[k][1] + t * (st[k + 1][1] - st[k][1]), k
        raise ValueError(m)

    def col(self, phi):
        p = (phi - self.V[0]) % 360.0 + self.V[0]
        j = int(np.searchsorted(self.V, p, side='right') - 1)
        j = min(max(j, 0), len(self.V) - 2)
        a0, a1 = self.V[j], self.V[j + 1]
        return j, 0.5 * (a0 + a1), 0.5 * (a1 - a0)

    def rho(self, m, phi):
        x, R, seg = self.prof(m)
        j, mid, h = self.col(phi)
        return x, R * math.cos(math.radians(h)) / math.cos(math.radians(phi - mid))

    def S(self, m, phi):
        x, rh = self.rho(m, phi)
        a = math.radians(phi)
        return np.array([x, Y0 + rh * math.cos(a), Z0 + rh * math.sin(a)])

    def N(self, m, phi):
        x, R, seg = self.prof(m)
        if seg == 'face':
            return np.array([1.0, 0.0, 0.0])
        j, mid, h = self.col(phi)
        a0, a1 = self.V[j], self.V[j + 1]
        if seg == 'cyl':
            m0, m1 = m - 10.0, m + 10.0
        else:
            m0, m1 = self.mk[seg], self.mk[seg + 1]
        A = self.S(m0 + 1e-6, a0 + 1e-6); B = self.S(m0 + 1e-6, a1 - 1e-6); C = self.S(m1 - 1e-6, a0 + 1e-6)
        n = np.cross(B - A, C - A); n /= np.linalg.norm(n)
        rad = np.array([0.0, math.cos(math.radians(mid)), math.sin(math.radians(mid))])
        if n @ rad + n[0] * 1e-3 < 0:
            n = -n
        return n

    def face_to_param(self, y, z):
        """(y, z) on the bow face -> (m, phi)."""
        phi = math.degrees(math.atan2(z - Z0, y - Y0))
        j, mid, h = self.col(phi)
        rr = math.hypot(y - Y0, z - Z0) * math.cos(math.radians(phi - mid)) / math.cos(math.radians(h))
        return self.m_rim + (self.st[-1][1] - rr), phi

    def metric_rho(self, m, phi):
        return self.rho(m, phi)[1]

    def P(self, m, phi, hgt):
        """surface point offset by hgt along the facet normal"""
        return self.S(m, phi) + hgt * self.N(m, phi)


def resample(pts, step):
    """pts: list of (m, phi) with phi in degrees; resample by metric arc length (needs a hull for rho) -> done by caller"""
    raise NotImplementedError


def strip(H, cl, halfw, top, base=-0.3, nac=6):
    """A solid band on the hull. cl: (n, 2) array of (m, phi) centreline samples; halfw, top: per-sample half width and
    top height (cm above the skin); base: bottom height (negative = let into the skin). Returns a list of triangles (3x3)."""
    cl = np.asarray(cl, float); n = len(cl)
    halfw = np.broadcast_to(np.asarray(halfw, float), (n,)); top = np.broadcast_to(np.asarray(top, float), (n,))
    base = np.broadcast_to(np.asarray(base, float), (n,))
    rh = np.array([H.metric_rho(m, p) for m, p in cl])
    # metric coordinates (cm): u = m, v = rho * phi(rad)
    T = np.zeros((n, 2))
    for i in range(n):
        a, b = max(i - 1, 0), min(i + 1, n - 1)
        dm = cl[b, 0] - cl[a, 0]; dv = rh[i] * math.radians(cl[b, 1] - cl[a, 1])
        L = math.hypot(dm, dv); T[i] = (dm / L, dv / L)
    Nrm = np.stack([-T[:, 1], T[:, 0]], 1)           # across direction (metric)
    acr = np.linspace(-1.0, 1.0, nac + 1)
    Bt = np.zeros((n, nac + 1, 3)); Tp = np.zeros((n, nac + 1, 3))
    for i in range(n):
        for k, s in enumerate(acr):
            a = s * halfw[i]
            m = cl[i, 0] + a * Nrm[i, 0]; ph = cl[i, 1] + math.degrees(a * Nrm[i, 1] / rh[i])
            S = H.S(m, ph); Nn = H.N(m, ph)
            Bt[i, k] = S + base[i] * Nn; Tp[i, k] = S + top[i] * Nn
    tris = []
    def quad(a, b, c, d):
        tris.append(np.array([a, b, c])); tris.append(np.array([a, c, d]))
    for i in range(n - 1):
        for k in range(nac):
            quad(Tp[i, k], Tp[i + 1, k], Tp[i + 1, k + 1], Tp[i, k + 1])
            quad(Bt[i, k], Bt[i, k + 1], Bt[i + 1, k + 1], Bt[i + 1, k])
        quad(Bt[i, 0], Bt[i + 1, 0], Tp[i + 1, 0], Tp[i, 0])
        quad(Bt[i, nac], Tp[i, nac], Tp[i + 1, nac], Bt[i + 1, nac])
    for k in range(nac):
        quad(Bt[0, k], Tp[0, k], Tp[0, k + 1], Bt[0, k + 1])
        quad(Bt[-1, k], Bt[-1, k + 1], Tp[-1, k + 1], Tp[-1, k])
    return orient(tris)


def orient(tris):
    """the builders wind every closed solid consistently; flip the whole solid if its signed volume is negative and
    drop degenerate triangles"""
    vol = sum(float(t[0] @ np.cross(t[1], t[2])) for t in tris) / 6.0
    out = []
    for t in tris:
        if vol < 0:
            t = t[::-1]
        if np.linalg.norm(np.cross(t[1] - t[0], t[2] - t[0])) > 1e-7:
            out.append(t)
    return out


def flat_ring(outer, inner, x0, x1):
    """Closed ring plate on the plane X: outer / inner loops (k, 2) of (y, z) with matching point counts,
    both counter-clockwise seen from +X. Base at x0, top at x1. Returns triangles."""
    o = np.asarray(outer, float); q = np.asarray(inner, float); k = len(o)
    P = lambda yz, x: np.array([x, yz[0], yz[1]])
    tris = []
    def quad(a, b, c, d):
        tris.append(np.array([a, b, c])); tris.append(np.array([a, c, d]))
    for i in range(k):
        j = (i + 1) % k
        quad(P(o[i], x1), P(o[j], x1), P(q[j], x1), P(q[i], x1))      # top
        quad(P(o[i], x0), P(q[i], x0), P(q[j], x0), P(o[j], x0))      # base
        quad(P(o[i], x0), P(o[j], x0), P(o[j], x1), P(o[i], x1))      # outer wall
        quad(P(q[i], x0), P(q[i], x1), P(q[j], x1), P(q[j], x0))      # inner wall
    return orient(tris)


def box(o, u, v, w, a, b, c):
    """box from origin o along unit axes u, v, w with extents a=(u0,u1), b=(v0,v1), c=(w0,w1); quads as triangles"""
    o, u, v, w = (np.asarray(t, float) for t in (o, u, v, w))
    C = lambda i, j, k: o + u * a[i] + v * b[j] + w * c[k]
    F = [((0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0)), ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)),
         ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)), ((0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0)),
         ((0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0)), ((1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1))]
    out = []
    hand = np.dot(np.cross(u, v), w)
    for f in F:
        p = [C(*c) for c in f]
        if hand < 0:
            p = p[::-1]
        out.append(np.array([p[0], p[1], p[2]])); out.append(np.array([p[0], p[2], p[3]]))
    return orient(out)


def cyl(c, axis, r, h0, h1, nseg=8, phase=0.0):
    """closed cylinder along axis from h0 to h1 (relative to c)"""
    c = np.asarray(c, float); ax = np.asarray(axis, float); ax = ax / np.linalg.norm(ax)
    t = np.cross(ax, [0.0, 0.0, 1.0])
    if np.linalg.norm(t) < 1e-6:
        t = np.cross(ax, [0.0, 1.0, 0.0])
    t /= np.linalg.norm(t); s = np.cross(ax, t)
    ring = lambda hh: [c + ax * hh + r * (math.cos(phase + 2 * math.pi * i / nseg) * t + math.sin(phase + 2 * math.pi * i / nseg) * s) for i in range(nseg)]
    A, B = ring(h0), ring(h1); out = []
    for i in range(nseg):
        j = (i + 1) % nseg
        out.append(np.array([A[i], A[j], B[j]])); out.append(np.array([A[i], B[j], B[i]]))
    ca, cb = c + ax * h0, c + ax * h1
    for i in range(nseg):
        j = (i + 1) % nseg
        out.append(np.array([ca, A[j], A[i]])); out.append(np.array([cb, B[i], B[j]]))
    return orient(out)
