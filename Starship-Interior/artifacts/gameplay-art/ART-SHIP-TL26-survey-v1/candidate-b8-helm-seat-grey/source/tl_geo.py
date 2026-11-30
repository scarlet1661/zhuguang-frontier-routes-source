# ART-SHIP-TL26 "Tinglan" light survey vessel (Claude): geometry kit. Pure numpy. UE cm, +X forward, +Y starboard, +Z up, deck Z 0.
# Every polygon is stored with its visible side given by the right-hand rule in UE coordinates (the Blender step mirrors Y and reverses the order).
import math
import numpy as np
FACES = []                                                  # dict(part, piece, zone, pts)
def area_n(pts):
    a = np.zeros(3)
    for i in range(len(pts)): a += np.cross(pts[i], pts[(i + 1) % len(pts)])
    return a
def face(part, piece, zone, pts, ref, outward=True):
    """polygon whose normal points away from ref (outward) or towards it"""
    pts = np.array(pts, float); n = area_n(pts)
    if np.linalg.norm(n) < 1e-7: return
    d = n @ (pts.mean(0) - np.asarray(ref, float))
    if (d < 0) == outward: pts = pts[::-1]
    FACES.append({'part': part, 'piece': piece, 'zone': zone, 'pts': pts})
def fan(part, piece, zone, pts, ref, outward=True, centre=None):
    """convex / star polygon as a centroid fan (no T-junction with collinear outline vertices)"""
    pts = [np.array(p, float) for p in pts]; c = np.mean(pts, 0) if centre is None else np.asarray(centre, float)
    for i in range(len(pts)): face(part, piece, zone, [c, pts[i], pts[(i + 1) % len(pts)]], ref, outward)
BOXF = {'-x': (0, 1, 3, 2), '+x': (4, 6, 7, 5), '-y': (0, 4, 5, 1), '+y': (2, 3, 7, 6), '-z': (0, 2, 6, 4), '+z': (1, 5, 7, 3)}
def box(part, piece, zone, lo, hi, omit=(), zones=None):
    V = [np.array([x, y, z], float) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]; c = np.mean(V, 0)
    for k, f in BOXF.items():
        if k in omit: continue
        face(part, piece, (zones or {}).get(k, zone), [V[i] for i in f], c)
def hexa(part, piece, zone, P8, omit=()):
    """8 points ordered like box(): index = 4 * a + 2 * b + c for the three local axes"""
    c = np.mean(P8, 0)
    for k, f in BOXF.items():
        if k in omit: continue
        face(part, piece, zone, [P8[i] for i in f], c)
def frame_box(part, piece, zone, origin, ax, lo, hi, omit=()):
    """box in a local frame: origin + a * ax[0] + b * ax[1] + c * ax[2]"""
    o = np.asarray(origin, float); A = [np.asarray(a, float) for a in ax]
    hexa(part, piece, zone, [o + a * A[0] + b * A[1] + c * A[2] for a in (lo[0], hi[0]) for b in (lo[1], hi[1]) for c in (lo[2], hi[2])], omit)
def cyl(part, piece, zone, p0, p1, r, seg=16, caps=(True, True), r1=None, inward=False):
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float); ax = p1 - p0; L = np.linalg.norm(ax); ax /= L
    u = np.cross(ax, [0, 0, 1.0]); u = u / np.linalg.norm(u) if np.linalg.norm(u) > 1e-6 else np.array([1.0, 0, 0]); v = np.cross(ax, u); r1 = r if r1 is None else r1
    A = [p0 + r * (math.cos(2 * math.pi * k / seg) * u + math.sin(2 * math.pi * k / seg) * v) for k in range(seg)]
    B = [p1 + r1 * (math.cos(2 * math.pi * k / seg) * u + math.sin(2 * math.pi * k / seg) * v) for k in range(seg)]; c = (p0 + p1) / 2
    for k in range(seg): face(part, piece, zone, [A[k], A[(k + 1) % seg], B[(k + 1) % seg], B[k]], c, not inward)
    if caps[0]: fan(part, piece, zone, A, c, not inward, centre=p0)
    if caps[1]: fan(part, piece, zone, B, c, not inward, centre=p1)
def clip(poly, a, b, c):
    """Sutherland-Hodgman: keep a*y + b*z + c >= 0 of a (y, z) polygon"""
    out = []
    for i in range(len(poly)):
        p, q = poly[i], poly[(i + 1) % len(poly)]; sp = a * p[0] + b * p[1] + c; sq = a * q[0] + b * q[1] + c
        if sp >= 0: out.append(p)
        if (sp >= 0) != (sq >= 0): t = sp / (sp - sq); out.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
    return out
def wall_x(part, piece, zone, x0, x1, outline, holes, zones=None, rim_zone='gasket'):
    """flat slab at X x0..x1 with the (y, z) outline (convex) and rectangular holes (y0, y1, z0, z1): two faces as centroid fans of convex strips,
    plus the hole jambs. The outer rim is left open (it sits inside the wall thickness of the shell)."""
    ys = sorted(set([h[0] for h in holes] + [h[1] for h in holes])); cuts = [-1e9] + ys + [1e9]; cx = (x0 + x1) / 2
    for a, b in zip(cuts, cuts[1:]):
        strip = clip(clip(outline, 1, 0, -a), -1, 0, b) if a > -1e8 or b < 1e8 else outline
        if a <= -1e8: strip = clip(outline, -1, 0, b)
        elif b >= 1e8: strip = clip(outline, 1, 0, -a)
        if len(strip) < 3: continue
        hs = [h for h in holes if h[0] <= a + 1e-6 and h[1] >= b - 1e-6]
        parts = [strip]
        if hs:
            parts = []; zs = sorted(set([z for h in hs for z in (h[2], h[3])])); zc = [-1e9] + zs + [1e9]
            for c, d in zip(zc, zc[1:]):
                if any(h[2] <= c + 1e-6 and h[3] >= d - 1e-6 for h in hs): continue
                q = strip
                if c > -1e8: q = clip(q, 0, 1, -c)
                if d < 1e8: q = clip(q, 0, -1, d)
                if len(q) >= 3 and max(p[1] for p in q) > 0.5: parts.append(q)
        for q in parts:
            # add the neighbours' corner points that lie on this polygon's edges (so shared edges match), then fan from the centroid
            extra = [(yy, zz) for h in holes for yy in (h[0], h[1]) for zz in (h[2], h[3])]
            q2 = []
            for i in range(len(q)):
                p, r = q[i], q[(i + 1) % len(q)]; q2.append(p); on = []
                for e in extra:
                    dx, dy = r[0] - p[0], r[1] - p[1]; L2 = dx * dx + dy * dy
                    if L2 < 1e-9: continue
                    t = ((e[0] - p[0]) * dx + (e[1] - p[1]) * dy) / L2
                    if 1e-6 < t < 1 - 1e-6 and abs((e[0] - p[0]) * dy - (e[1] - p[1]) * dx) / math.sqrt(L2) < 1e-6: on.append((t, e))
                q2 += [e for t, e in sorted(on)]
            for xx, out in ((x0, False), (x1, True)):
                fan(part, piece, (zones or {}).get('-x' if xx == x0 else '+x', zone), [(xx, y, z) for y, z in q2], (cx, np.mean([p[0] for p in q2]), np.mean([p[1] for p in q2])), True)
    for (a, b, c, d) in holes:                               # jambs (reveal of the opening); a floor-level hole gets no sill face
        ref = (cx, (a + b) / 2, (c + d) / 2)
        for p, q in (((a, c), (a, d)), ((a, d), (b, d)), ((b, d), (b, c))) + ((((b, c), (a, c)),) if c > 0.5 else ()):
            face(part, piece, rim_zone, [(x0, *p), (x1, *p), (x1, *q), (x0, *q)], ref, False)
def ring_pts(yc, zc, x, r, angles):
    return [np.array([x, yc + r * math.cos(math.radians(a)), zc + r * math.sin(math.radians(a))]) for a in angles]
def shell(part, piece, yc, zc, rings, angles, skip, zone_fn, inward=False, zmin=None):
    """revolved shell through rings [(x, r)], closed in angle; cells in skip (i, j) are left out; cells entirely below zmin are left out."""
    P = [ring_pts(yc, zc, x, r, angles) for x, r in rings]; n = len(angles)
    for i in range(len(rings) - 1):
        for j in range(n):
            if (i, j) in skip: continue
            q = [P[i][j], P[i][(j + 1) % n], P[i + 1][(j + 1) % n], P[i + 1][j]]
            if zmin is not None and max(p[2] for p in q) <= zmin: continue
            ref = np.array([(rings[i][0] + rings[i + 1][0]) / 2, yc, zc]); z = zone_fn(i, j)
            if z is not None: face(part, piece, z, q, ref, not inward)
    return P
def zipper(part, piece, zone, outer, inner, ref, outward=True):
    """annulus between a star-shaped outer loop and an inner loop (both ordered the same way round the inner centre): two-pointer zipper by angle"""
    outer = [np.asarray(p, float) for p in outer]; inner = [np.asarray(p, float) for p in inner]; c = np.mean(inner, 0)
    n = area_n(np.array(inner)); n /= np.linalg.norm(n); u = inner[0] - c; u /= np.linalg.norm(u); v = np.cross(n, u)
    ang = lambda p: math.atan2((p - c) @ v, (p - c) @ u) % (2 * math.pi)
    sub = []                                                 # split outer edges that span more than 30 degrees about the inner centre (a long straight edge would fan across the hole)
    for k in range(len(outer)):
        p, q = outer[k], outer[(k + 1) % len(outer)]; span = (ang(q) - ang(p)) % (2 * math.pi); m = int(math.ceil(span / math.radians(15))) if span > math.radians(30) else 1; sub += [p + (q - p) * s / m for s in range(m)]
    outer = sub; k0 = min(range(len(outer)), key=lambda k: ang(outer[k])); outer = outer[k0:] + outer[:k0]; ao = [ang(p) for p in outer]; ai = [ang(p) for p in inner]
    if ao[1] < ao[0] and len(ao) > 2 and sum(1 for a, b in zip(ao, ao[1:]) if b < a) > 1: outer = [outer[0]] + outer[:0:-1]; ao = [ang(p) for p in outer]
    i = j = 0; no, ni = len(outer), len(inner)
    while i < no or j < ni:
        ai_next = ai[(j + 1) % ni] + (2 * math.pi if j + 1 >= ni else 0); ao_next = ao[(i + 1) % no] + (2 * math.pi if i + 1 >= no else 0)
        if j >= ni or (i < no and ao_next <= ai_next): face(part, piece, zone, [outer[i % no], outer[(i + 1) % no], inner[j % ni]], ref, outward); i += 1
        else: face(part, piece, zone, [inner[j % ni], inner[(j + 1) % ni], outer[i % no]], ref, outward); j += 1
def rot_about(pivot, axis, deg):
    a = np.asarray(axis, float); a /= np.linalg.norm(a); t = math.radians(deg); c, s = math.cos(t), math.sin(t); x, y, z = a
    R = np.array([[c + x * x * (1 - c), x * y * (1 - c) - z * s, x * z * (1 - c) + y * s], [y * x * (1 - c) + z * s, c + y * y * (1 - c), y * z * (1 - c) - x * s], [z * x * (1 - c) - y * s, z * y * (1 - c) + x * s, c + z * z * (1 - c)]])
    M = np.eye(4); M[:3, :3] = R; M[:3, 3] = np.asarray(pivot, float) - R @ np.asarray(pivot, float); return M
def translate(v): M = np.eye(4); M[:3, 3] = v; return M
def apply(M, P): P = np.asarray(P, float); return P @ M[:3, :3].T + M[:3, 3]
