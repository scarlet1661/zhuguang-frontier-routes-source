# TL26 mess table + galley study (Claude): helpers on top of r3_kit (faces go to r3_kit.F_, outward by the right-hand rule).
#   ringsolid  a solid of rounded-rectangle rings (plan x, y) stacked along a profile [(r, z), ...] where r is the outward offset from the base rounded rectangle; the
#              profile runs counter-clockwise in (r, z) (material on its left); the first ring gets a cap facing down and the last a cap facing up (open profile), or the
#              profile closes on itself (closed=True, no caps). Used for trays, tubs, the table top (an inverted tray), columns, plates, cups.
#   slab_hole  an axis-aligned slab with an optional rectangular through hole, watertight, no T-junctions (top / bottom = four trapezoids around the hole)
#   rbar       a straight bar along x or y with a rounded-top section (prism of a filleted rectangle)
import math
import numpy as np
import r3_kit as G
def rrect(x0, x1, y0, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
def fil(C, R, k):
    """G.fillet, but a corner with R < 0.1 stays sharp (one point): a 0.02 mini-arc fans into triangles UE would drop"""
    out = []
    for i, c in enumerate(C):
        if R[i] < 0.1: out.append(np.asarray(c, float)); continue
        n = len(C); out += G.fillet([C[i - 1], c, C[(i + 1) % n]], [0.0, R[i], 0.0], k)[k + 1:2 * k + 2]
    return out
def ring(rect, R, r, k):
    """rounded rectangle offset outward by r (CCW)"""
    return [np.asarray(p, float) for p in G.fillet(G.inset(rect, -r), [max(q + r, 0.02) for q in R], k)]
def ringsolid(rect, R, prof, pc, zn, pt, k=4, closed=False):
    rings = [[np.array([p[0], p[1], z]) for p in ring(rect, R, r, k)] for r, z in prof]
    r0 = rings[0]; keep = [i for i in range(len(r0)) if np.linalg.norm(r0[i] - r0[i - 1]) > 1e-6]          # corner arcs that meet (circles) repeat a point: drop it in every ring
    rings = [[rg[i] for i in keep] for rg in rings]; n = len(rings[0]); c = np.mean([p for p in rings[0]], axis=0)
    segs = list(range(len(prof) - 1)) + ([len(prof) - 1] if closed else [])
    for i in segs:
        A, B = rings[i], rings[(i + 1) % len(prof)]; (r0, z0), (r1, z1) = prof[i], prof[(i + 1) % len(prof)]
        if abs(r0 - r1) < 1e-12 and abs(z0 - z1) < 1e-12: continue
        for kk in range(n):
            q = [A[kk], A[(kk + 1) % n], B[(kk + 1) % n], B[kk]]
            if np.linalg.norm(q[0] - q[3]) < 1e-9 and np.linalg.norm(q[1] - q[2]) < 1e-9: continue
            mid = (q[0] + q[1]) / 2; m = mid[:2] - c[:2]; m = m / (np.linalg.norm(m) + 1e-12)
            exp = np.array([m[0] * (z1 - z0), m[1] * (z1 - z0), -(r1 - r0)])                 # right of travel in (r, z) = outward for a CCW profile
            Q = np.array(q); nr = np.cross(Q[1] - Q[0], Q[2] - Q[0]) + np.cross(Q[2] - Q[0], Q[3] - Q[0])
            if nr @ exp < 0: Q = Q[::-1]
            d = abs(np.dot(Q[3] - Q[0], np.cross(Q[1] - Q[0], Q[2] - Q[0]) / (np.linalg.norm(np.cross(Q[1] - Q[0], Q[2] - Q[0])) + 1e-12)))
            if d > 1e-4: G.face(Q[[0, 1, 2]], pc, zn, pt); G.face(Q[[0, 2, 3]], pc, zn, pt)
            else: G.face(Q, pc, zn, pt)
    if not closed:
        G.face(rings[0][::-1], pc, zn, pt); G.face(rings[-1], pc, zn, pt)
def slab_hole(x0, x1, y0, y1, z0, z1, pc, zn, pt, hole=None):
    if hole is None: G.box(x0, x1, y0, y1, z0, z1, pc, zn, pt); return
    hx0, hx1, hy0, hy1 = hole; O = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]; H = [(hx0, hy0), (hx1, hy0), (hx1, hy1), (hx0, hy1)]
    for i in range(4):
        a, b, c, d = O[i], O[(i + 1) % 4], H[(i + 1) % 4], H[i]
        G.face([(*a, z1), (*b, z1), (*c, z1), (*d, z1)], pc, zn, pt); G.face([(*d, z0), (*c, z0), (*b, z0), (*a, z0)], pc, zn, pt)
        G.face([(*a, z0), (*b, z0), (*b, z1), (*a, z1)], pc, zn, pt)                       # outer side (CCW plan -> outward)
        G.face([(*c, z0), (*d, z0), (*d, z1), (*c, z1)], pc, zn, pt)                       # hole side, facing into the hole
def rbar(axis, a0, a1, c0, c1, z0, z1, rt, pc, zn, pt, k=3):
    """bar along axis 'x' or 'y' from a0 to a1, cross range c0..c1 (the other plan axis), z0..z1, top edges rounded by rt"""
    prof = fil([(c0, z0), (c1, z0), (c1, z1), (c0, z1)], [0.0, 0.0, rt, rt], k)
    i0 = len(G.F_); G.prism(a0, a1, prof, pc, zn, pt)
    if axis == 'y':                                                                         # rebuild: map (x, y, z) -> (y', x', z) with the winding flipped
        for i in range(i0, len(G.F_)):
            P, a, b, c = G.F_[i]; G.F_[i] = (P[:, [1, 0, 2]][::-1].copy(), a, b, c)
def xform_from(i0, M, t):
    """apply p -> M p + t to faces added since index i0 (M proper rotation)"""
    for i in range(i0, len(G.F_)):
        P, a, b, c = G.F_[i]; G.F_[i] = (P @ np.asarray(M, float).T + np.asarray(t, float), a, b, c)
