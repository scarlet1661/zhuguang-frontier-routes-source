# ART-GP-006-ROBOT P1 (Claude): pure-Python geometry kernel shared by the Blender model script and the CPU tools (no bpy).
# A part is a list of vertices and faces; every face carries its island key and island-local texture coordinates (s, t) in cm.
#  - plane islands: faces of an axis-aligned solid grouped by (axis, sign, plane coordinate); chamfers / corner patches go to the plane of
#    their dominant normal axis, where they fill the outer band left free by the inset side face (box projection without overlap)
#  - strip islands: lathe segments unrolled (s = angle x reference radius, t = LOD0 arc length along the profile)
#  - disc islands: lathe segments / caps projected along the axis into a square of side 2 R
# Local orientation is the viewer's: t = up, s = right (right = up x outward normal), so stencils read correctly from outside.
# The packer places every LOD0 island once (shelf packing, optional 90 deg turn, uniform texel density x per-island weight); lower LODs
# reuse the LOD0 islands by key, so one texture set serves all three LODs.
import math

def sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def add(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def mul(a, k): return (a[0] * k, a[1] * k, a[2] * k)
def dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def norm(a):
    l = math.sqrt(dot(a, a)); return (a[0] / l, a[1] / l, a[2] / l) if l > 0 else (0.0, 0.0, 0.0)


def newell(P):
    n = [0.0, 0.0, 0.0]
    for i in range(len(P)):
        a, b = P[i], P[(i + 1) % len(P)]
        n[0] += (a[1] - b[1]) * (a[2] + b[2]); n[1] += (a[2] - b[2]) * (a[0] + b[0]); n[2] += (a[0] - b[0]) * (a[1] + b[1])
    return norm(n)


class Geo:
    """vertices V; faces F = dict(v=[vertex ids], isl=key, st=[(s, t)] per corner)"""
    def __init__(self):
        self.V, self.F = [], []

    def face(self, vids, isl, st):
        self.F.append({'v': list(vids), 'isl': isl, 'st': list(st)})


# ---------------------------------------------------------------- plane islands (axis-aligned solids, incl. chamfers)
AXES = ((1, 0, 0), (0, 1, 0), (0, 0, 1))


def plane_st(axis, sign, p):
    """island-local (s, t) of point p on a plane with outward normal sign * axis (viewer conventions)."""
    x, y, z = p
    if axis == 0:
        return (y, z) if sign > 0 else (-y, z)            # up +Z; right +Y (front) / -Y (back)
    if axis == 1:
        return (-x, z) if sign > 0 else (x, z)            # up +Z; right -X (left side) / +X (right side)
    return (-y, x) if sign > 0 else (y, x)                # top: up +X, right -Y; bottom: up +X, right +Y


def plane_key(axis, sign, coord):
    return '%s%s%+.3f' % ('pn'[sign < 0], 'xyz'[axis], coord)


def assign_planes(V, faces, prefer=(0, 1, 2)):
    """faces: lists of vertex ids with outward winding. Returns [(key, st)] per face. A chamfer (normal between two axes) goes to the
    plane of its larger normal component; exact ties follow 'prefer' (the axis listed first wins)."""
    out = []
    rank = {a: i for i, a in enumerate(prefer)}
    for f in faces:
        P = [V[i] for i in f]; n = newell(P)
        a = max(range(3), key=lambda k: (round(abs(n[k]), 6), -rank[k]))
        s = 1 if n[a] > 0 else -1
        c = max(p[a] for p in P) if s > 0 else min(p[a] for p in P)
        out.append((plane_key(a, s, c), [plane_st(a, s, p) for p in P]))
    return out


# ---------------------------------------------------------------- lathe (surfaces of revolution with controlled islands)
def frame(axis):
    a = norm(axis)
    f = sub((1.0, 0.0, 0.0), mul(a, a[0]))
    if math.sqrt(dot(f, f)) < 1e-3:
        f = sub((0.0, 0.0, 1.0), mul(a, a[2]))
    f = norm(f)
    return a, f, cross(a, f)


def lathe(p0, axis, prof, tags, seg, phase_deg=0.0, cap0=None, cap1=None, t_of=None, rref=None, closed=False):
    """Surface of revolution about the line p0 + h * axis. prof = [(r, h)] traversed with the material on the RIGHT in the (h, r) plane
    (h to the right, r up), so the outward normal of a segment has axial part -dr and radial part dh. tags[i] names the island of segment
    i: 's:<name>' strip or 'd:<name>' disc. cap0 / cap1 = disc island names closing the first / last ring (planar n-gon). closed: the
    profile is a loop (last point == first point; the first ring is reused). t_of[i] = LOD0 arc parameter of point i for strips (defaults to
    this profile's own arc length). rref = {strip: reference radius} (default: the largest radius of that strip)."""
    a, f, sd = frame(axis); g = Geo(); V = g.V; n = len(prof)
    if t_of is None:
        t_of = [0.0]
        for i in range(1, n):
            t_of.append(t_of[-1] + math.hypot(prof[i][0] - prof[i - 1][0], prof[i][1] - prof[i - 1][1]))
    given = dict(rref or {}); rref = dict(given)
    for i, tg in enumerate(tags):
        if tg.startswith('s:') and tg not in given:
            rref[tg] = max(rref.get(tg, 0.0), prof[i][0], prof[i + 1][0])
    step = 2 * math.pi / seg; ph = math.radians(phase_deg)
    ring = []
    for i, (r, h) in enumerate(prof):
        if closed and i == n - 1:
            ring.append(ring[0]); continue
        c = add(p0, mul(a, h))
        if r < 1e-9:
            V.append(c); ring.append([len(V) - 1] * seg)
        else:
            ids = []
            for j in range(seg):
                th = ph + step * j
                V.append(add(c, add(mul(f, r * math.cos(th)), mul(sd, r * math.sin(th))))); ids.append(len(V) - 1)
            ring.append(ids)

    def disc_st(p, outward):
        # planar coordinates in the disc island: up = f, right = up x outward (outward = +-axis)
        q = sub(p, add(p0, mul(a, dot(sub(p, p0), a))))
        rgt = cross(f, outward)
        return (dot(q, rgt), dot(q, f))

    for i in range(n - 1):
        (r0, h0), (r1, h1) = prof[i], prof[i + 1]; tg = tags[i]
        nr, nh = (h1 - h0), -(r1 - r0)                         # outward (radial, axial) of this segment
        ax_out = mul(a, 1.0 if nh > 0 else -1.0)
        for j in range(seg):
            j1 = (j + 1) % seg; mid = ph + step * (j + 0.5)
            corners = [(i, j, 0.0), (i, j1, step), (i + 1, j1, step), (i + 1, j, 0.0)]
            quad = [ring[ci][cj] for ci, cj, _ in corners]
            if tg.startswith('s:'):
                st = [((step * j + d) * rref[tg], t_of[ci]) for ci, cj, d in corners]
            else:
                st = [disc_st(V[k], ax_out) for k in quad]
            outn = norm(add(mul(a, nh), add(mul(f, nr * math.cos(mid)), mul(sd, nr * math.sin(mid)))))
            vv, ss = [], []
            for k, s_ in zip(quad, st):                        # a pole ring collapses the quad to a triangle
                if k not in vv:
                    vv.append(k); ss.append(s_)
            if len(vv) < 3:
                continue
            if dot(newell([V[k] for k in vv]), outn) < 0:
                vv, ss = vv[::-1], ss[::-1]
            g.face(vv, tg, ss)

    def axial_sign(seq):
        for (ra, ha), (rb, hb) in seq:
            if abs(hb - ha) > 1e-9:
                return 1.0 if hb > ha else -1.0
        return 1.0
    for which, nm in ((0, cap0), (n - 1, cap1)):
        if nm is None or prof[which][0] < 1e-9:
            continue
        if which == 0:
            outw = mul(a, -axial_sign(list(zip(prof[:-1], prof[1:]))))
        else:
            outw = mul(a, axial_sign(list(zip(prof[::-1][:-1], prof[::-1][1:]))) * -1.0)
        ids = list(ring[which])
        if dot(newell([V[k] for k in ids]), outw) < 0:
            ids = ids[::-1]
        g.face(ids, nm, [disc_st(V[k], outw) for k in ids])
    return g


def subset(prof, idx):
    """lower-LOD profile from LOD0 points (keeps their LOD0 arc parameters for strip islands)"""
    t = [0.0]
    for i in range(1, len(prof)):
        t.append(t[-1] + math.hypot(prof[i][0] - prof[i - 1][0], prof[i][1] - prof[i - 1][1]))
    return [prof[i] for i in idx], [t[i] for i in idx]


# ---------------------------------------------------------------- packing
def shelf_pack(items, size, pad, k):
    """items: [(key, w_cm, h_cm, weight)]. Returns {key: (x0, y0, wpx, hpx, rot)} or None. Each island gets a gutter of 'pad' px."""
    rects = []
    for key, w, h, wt in items:
        pw, ph = max(4, int(math.ceil(w * k * wt))), max(4, int(math.ceil(h * k * wt)))
        rot = ph > pw
        rects.append((key, (ph, pw) if rot else (pw, ph), rot))
    rects.sort(key=lambda r: (-r[1][1], -r[1][0], r[0]))
    out, x, y, shelf = {}, pad, pad, 0
    for key, (pw, ph), rot in rects:
        if x + pw + pad > size:
            x, y = pad, y + shelf + 2 * pad; shelf = 0
        if y + ph + pad > size:
            return None
        out[key] = (x, y, pw, ph, rot); x += pw + 2 * pad; shelf = max(shelf, ph)
    return out


def pack(items, size=2048, pad=6):
    lo, hi = 0.5, 60.0
    best = None
    for _ in range(40):
        mid = (lo + hi) / 2; r = shelf_pack(items, size, pad, mid)
        if r is None:
            hi = mid
        else:
            lo, best = mid, (mid, r)
    return best


def to_uv(rect, w_cm, h_cm, k, s, t, size=2048):
    """island-local cm -> Blender UV (v up). A turned island maps s to -Y and t to +X (orientation preserved)."""
    x0, y0, pw, ph, rot = rect
    s = min(max(s, 0.0), w_cm); t = min(max(t, 0.0), h_cm)
    if rot:
        X, Y = x0 + t * (pw / max(h_cm, 1e-9)), y0 + (w_cm - s) * (ph / max(w_cm, 1e-9))
    else:
        X, Y = x0 + s * (pw / max(w_cm, 1e-9)), y0 + t * (ph / max(h_cm, 1e-9))
    return X / size, Y / size
