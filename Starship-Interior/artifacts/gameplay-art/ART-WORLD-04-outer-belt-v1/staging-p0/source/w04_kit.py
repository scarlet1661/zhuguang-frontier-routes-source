# ART-WORLD-04 outer belt P0 (Claude, MAIN425): greybox geometry kit, numpy only.
# FRAMES. Every number a caller passes is in the contract's site-local frame: Unreal centimetres, +X ship forward, +Y right, +Z up, origin at the docked ship
# origin ("UE"). Internally vertices are kept in the right-handed author frame S = (UE.y, UE.x, UE.z) (x right, y forward, z up): this is what the FBX holds, the
# same convention as the accepted 006A / 006B / WORLD-02 station pieces (UE offset = (raw.y, raw.x, raw.z)). Faces are wound outward in S.
# Rotations are plain numeric matrices on UE coordinates (ue' = M @ ue); M has determinant +1, so the same turn is proper in S (P M P, P = swap of x and y).
import math
import numpy as np

P = np.array([[0.0, 1, 0], [1, 0, 0], [0, 0, 1]])                                   # UE <-> S (its own inverse)
BOXF = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]   # outward quads of a right-handed box, corners in (sx, sy, sz) loop order


def rot(axis, deg):
    """numeric rotation matrix about `axis` (UE numbers), right-hand rule in those numbers"""
    a = np.asarray(axis, float); a = a / np.linalg.norm(a); t = math.radians(deg); K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + math.sin(t) * K + (1 - math.cos(t)) * (K @ K)


def turn(*steps):
    """compose rotations given as (axis, degrees), applied in the order written"""
    M = np.eye(3)
    for ax, d in steps: M = rot(ax, d) @ M
    return M


class Piece:
    def __init__(self, name, slots, pivot=(0, 0, 0), what=''):
        self.name, self.slots, self.pivot, self.what = name, list(slots), np.asarray(pivot, float), what; self.V, self.F, self.S = [], [], []; self.n = 0

    def add(self, Vs, F, slot):
        Vs = np.asarray(Vs, float); F = np.asarray(F, int); vol = float(np.einsum('ij,ij->i', Vs[F[:, 0]] - Vs.mean(0), np.cross(Vs[F[:, 1]] - Vs.mean(0), Vs[F[:, 2]] - Vs.mean(0))).sum())
        assert vol > 0, (self.name, 'a primitive is wound inwards')
        self.V.append(Vs); self.F.append(F + self.n); self.S.append(np.full(len(F), self.slots.index(slot))); self.n += len(Vs)

    # ---- primitives; all arguments in UE cm
    def box(self, c, size, slot, M=None):
        c = P @ np.asarray(c, float); h = (P @ np.asarray(size, float)) / 2; A = np.eye(3) if M is None else P @ np.asarray(M, float) @ P
        V = [c + A @ (np.array([sx, sy, sz]) * h) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]; self.add(V, [t for q in BOXF for t in ((q[0], q[1], q[2]), (q[0], q[2], q[3]))], slot)

    def span(self, lo, hi, slot):
        lo, hi = np.asarray(lo, float), np.asarray(hi, float); self.box((lo + hi) / 2, hi - lo, slot)

    def beam(self, a, b, w, h, slot, up=(0, 0, 1), ext=0.0):
        a, b = P @ np.asarray(a, float), P @ np.asarray(b, float); d = b - a; L = np.linalg.norm(d); d = d / L; u = P @ np.asarray(up, float); s = np.cross(d, u)
        if np.linalg.norm(s) < 1e-6: s = np.cross(d, [1.0, 0, 0])
        s = s / np.linalg.norm(s); u = np.cross(s, d); A = np.stack([d, s, u], 1); c = (a + b) / 2; hh = np.array([L / 2 + ext, w / 2, h / 2])
        if np.linalg.det(A) < 0: A[:, 1] = -A[:, 1]
        V = [c + A @ (np.array([sx, sy, sz]) * hh) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]; self.add(V, [t for q in BOXF for t in ((q[0], q[1], q[2]), (q[0], q[2], q[3]))], slot)

    def prism(self, base, axis, r0, r1, height, n, slot, phase=0.0):
        """n-gon frustum from `base` along `axis`: radius r0 at the base, r1 at the top (r1 = 0 gives a cone); capped"""
        o = P @ np.asarray(base, float); ax = P @ np.asarray(axis, float); ax = ax / np.linalg.norm(ax); u = np.cross(ax, [0, 0, 1.0])
        if np.linalg.norm(u) < 1e-6: u = np.cross(ax, [1.0, 0, 0])
        u = u / np.linalg.norm(u); w = np.cross(ax, u); ang = phase + np.arange(n) * 2 * math.pi / n; ring = lambda r, t: [o + ax * t + r * (math.cos(a) * u + math.sin(a) * w) for a in ang]
        V = ring(r0, 0.0) + (ring(r1, height) if r1 > 0 else [o + ax * height]) + [o]; F = []; top = 2 * n if r1 > 0 else n; cb = len(V) - 1
        for i in range(n):
            j = (i + 1) % n
            if r1 > 0: F += [(i, j, n + j), (i, n + j, n + i)]
            else: F += [(i, j, n)]
            F.append((cb, j, i))
        if r1 > 0:
            V.append(o + ax * height); ct = len(V) - 1; F += [(ct, n + i, n + (i + 1) % n) for i in range(n)]
        self.add(V, F, slot)

    def rock(self, c, radii, seed, sub, slot, M=None, amp=0.28):
        """lumpy body: subdivided icosahedron pushed in and out by a few low-frequency lobes (deterministic for a seed); the radius stays within 1 +- amp"""
        t = (1 + 5 ** 0.5) / 2; V = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]
        F = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
        V = [np.array(v, float) / np.linalg.norm(v) for v in V]
        for _ in range(sub):
            mid = {}; F2 = []
            def m(a, b):
                k = (min(a, b), max(a, b))
                if k not in mid: v = V[a] + V[b]; V.append(v / np.linalg.norm(v)); mid[k] = len(V) - 1
                return mid[k]
            for a, b, c_ in F: ab, bc, ca = m(a, b), m(b, c_), m(c_, a); F2 += [(a, ab, ca), (b, bc, ab), (c_, ca, bc), (ab, bc, ca)]
            F = F2
        V = np.array(V); rng = np.random.default_rng(seed); k = np.ones(len(V))
        for _ in range(7): d = rng.normal(size=3); d /= np.linalg.norm(d); k += rng.uniform(0.10, 0.22) * np.cos(rng.uniform(1.5, 3.2) * np.arccos(np.clip(V @ d, -1, 1)))
        k += rng.uniform(-0.05, 0.05, len(V)); k = 1 + (k - 1) / np.abs(k - 1).max() * amp; A = np.eye(3) if M is None else P @ np.asarray(M, float) @ P
        self.add((P @ np.asarray(c, float)) + (V * k[:, None] * (P @ np.asarray(radii, float))) @ A.T, F, slot)

    # ---- results (author frame S, cm)
    def arrays(self):
        V = np.concatenate(self.V); F = np.concatenate(self.F); S = np.concatenate(self.S); return V - P @ self.pivot, F, S

    def tris_ue(self):
        V, F, S = self.arrays(); return (V[F] @ P.T) + self.pivot                    # (n, 3, 3) UE cm at the piece's own pivot placement
