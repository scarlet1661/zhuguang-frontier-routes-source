# ART-SHIP-TL26 TL26-BATCH-02 (Claude): shape helpers on top of tl_geo (UE cm; every polygon's visible side by the right-hand rule in UE coordinates).
# All emitters take the FBX part name first. Hidden contact faces are left out instead of being drawn coplanar with their neighbour.
import math
import numpy as np
import tl_geo as G
X, Y, Z = np.eye(3)
def F(part, piece, zone, pts, hint):
    """polygon whose visible side faces hint"""
    pts = np.array(pts, float); G.face(part, piece, zone, pts, pts.mean(0) - 1000.0 * np.asarray(hint, float))
def capfan(part, piece, zone, pts, anchor, hint):
    """polygon as triangles fanned from pts[anchor] (where a neighbour's corner lies on an edge: no T-junction, no sliver)"""
    n = len(pts)
    for k in range(1, n - 1): F(part, piece, zone, [pts[anchor], pts[(anchor + k) % n], pts[(anchor + k + 1) % n]], hint)
def box(part, piece, zone, lo, hi, omit=(), zones=None): G.box(part, piece, zone, lo, hi, omit, zones)
def cyl(part, piece, zone, p0, p1, r, seg=16, caps=(True, True), r1=None, inward=False): G.cyl(part, piece, zone, p0, p1, r, seg, caps, r1, inward)
def ring(p, ax, r, seg, phase=0.0):
    ax = np.asarray(ax, float); ax = ax / np.linalg.norm(ax); u = np.cross(ax, [0, 0, 1.0]); u = u / np.linalg.norm(u) if np.linalg.norm(u) > 1e-6 else np.array([1.0, 0, 0]); v = np.cross(ax, u)
    return [np.asarray(p, float) + r * (math.cos(2 * math.pi * k / seg + phase) * u + math.sin(2 * math.pi * k / seg + phase) * v) for k in range(seg)]
def annulus(part, piece, zone, p, ax, r0, r1, seg, hint, phase=0.0):
    """flat ring between radii r0 < r1 as quads (same angular division on both loops)"""
    a, b = ring(p, ax, r0, seg, phase), ring(p, ax, r1, seg, phase)
    for k in range(seg): F(part, piece, zone, [a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]], hint)
def cone(part, piece, zone, p0, r0, p1, r1, seg, inward=False, phase=0.0):
    """open surface of revolution between two rings (no caps), facing outward or inward"""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float); ax = p1 - p0; a, b = ring(p0, ax, r0, seg, phase), ring(p1, ax, r1, seg, phase); c = (p0 + p1) / 2
    for k in range(seg): G.face(part, piece, zone, [a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]], c, not inward)
def tube(part, piece, zone, p0, p1, r_out, r_in, seg=16):
    """hollow sleeve: outer wall, bore wall and the two end rings"""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float); ax = (p1 - p0) / np.linalg.norm(p1 - p0); cone(part, piece, zone, p0, r_out, p1, r_out, seg); cone(part, piece, zone, p0, r_in, p1, r_in, seg, inward=True)
    annulus(part, piece, zone, p0, ax, r_in, r_out, seg, -ax); annulus(part, piece, zone, p1, ax, r_in, r_out, seg, ax)
def bolt(part, piece, p, ax, r=1.0, h=0.7, zone='gasket'):
    p = np.asarray(p, float); ax = np.asarray(ax, float); cyl(part, piece, zone, p, p + h * ax, r, 6, (False, True))
def prism(part, piece, zone, prof, o, u, v, w, w0, w1, skip=(), caps=(True, True), zones=None, concave_caps=None):
    """profile [(p, q)] in the plane (u, v) through o, extruded along w from w0 to w1. Convex profiles get centroid-fan caps; for a concave profile
    pass concave_caps = list of convex index lists."""
    o, u, v, w = [np.asarray(a, float) for a in (o, u, v, w)]; P = lambda pq, t: o + pq[0] * u + pq[1] * v + t * w; n = len(prof); c = P((np.mean([p[0] for p in prof]), np.mean([p[1] for p in prof])), (w0 + w1) / 2)
    for k in range(n):
        if k in skip: continue
        a, b = prof[k], prof[(k + 1) % n]; e = np.array([b[0] - a[0], b[1] - a[1]]); nrm = np.array([e[1], -e[0]]); mid = (np.array(a) + np.array(b)) / 2
        area = sum(prof[i][0] * prof[(i + 1) % n][1] - prof[(i + 1) % n][0] * prof[i][1] for i in range(n)); nrm = nrm if area > 0 else -nrm            # outward normal of the edge in the profile plane
        F(part, piece, (zones or {}).get(k, zone), [P(a, w0), P(b, w0), P(b, w1), P(a, w1)], nrm[0] * u + nrm[1] * v)
    for t, on, sgn in ((w0, caps[0], -1.0), (w1, caps[1], 1.0)):
        if not on: continue
        for idx in (concave_caps or [list(range(n))]):
            pts = [P(prof[i], t) for i in idx]; cc = np.mean(pts, 0)
            for i in range(len(pts)): F(part, piece, zone, [cc, pts[i], pts[(i + 1) % len(pts)]], sgn * w)
def frame4(part, piece, zone, outer, inner, pt, hint):
    """flat frame between two rectangles given as 4 corner parameter pairs each (same order), mitred: pt(u, v) -> 3D"""
    for k in range(4): F(part, piece, zone, [pt(*outer[k]), pt(*outer[(k + 1) % 4]), pt(*inner[(k + 1) % 4]), pt(*inner[k])], hint)
def rim4(part, piece, zone, rect_o, rect_i, z0, z1, top_zone=None):
    """raised rectangular rim on a level surface: rect = (x0, y0, x1, y1); outer walls, inner walls and the mitred top (open underneath)"""
    def cor(r): return [(r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3])]
    O, I = cor(rect_o), cor(rect_i); c = np.array([(rect_o[0] + rect_o[2]) / 2, (rect_o[1] + rect_o[3]) / 2, 0.0])
    for k in range(4):
        a, b = O[k], O[(k + 1) % 4]; m = np.array([(a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0.0]); F(part, piece, zone, [(*a, z0), (*b, z0), (*b, z1), (*a, z1)], m - c)
        a, b = I[k], I[(k + 1) % 4]; m = np.array([(a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0.0]); F(part, piece, zone, [(*a, z0), (*b, z0), (*b, z1), (*a, z1)], c - m)
        F(part, piece, top_zone or zone, [(*O[k], z1), (*O[(k + 1) % 4], z1), (*I[(k + 1) % 4], z1), (*I[k], z1)], Z)
class Frame:
    """local frame of a posed part: p(a, b, c) = origin + a x + b n + c k (4x4 with columns x, n, k, origin)"""
    def __init__(s, M): M = np.asarray(M, float); s.o = M[:3, 3]; s.x, s.n, s.k = M[:3, 0], M[:3, 1], M[:3, 2]
    def p(s, a, b, c): return s.o + a * s.x + b * s.n + c * s.k
    def box(s, part, piece, zone, lo, hi, omit=()): G.frame_box(part, piece, zone, s.o, (s.x, s.n, s.k), lo, hi, omit)
