# ART-WORLD-02 P1 (Claude, MAIN262 / MAIN264): geometry kit for the meadow / relay near modules. numpy only, float64, site metres
# (station165: x right, y outbound, z up). No Blender: the builder writes triangles, slots, element ids and collision descriptors,
# Blender only turns them into FBX / blend later.
#   frame()      Blender-compatible (mathutils Vector.orthogonal = BLI ortho_v3_v3), so trusses / cylinders keep the r4 orientation
#   Mesh         list of closed shells; every shell carries a slot per face, an element id and its chunk; signed volume fixed outward
#   primitives   box / beam / cbox (chamfered prism) / lathe (profile of revolution, poles at r = 0) / sphere / torus / truss / dish
#   descriptors  each primitive registers what its collision proxy is: exact box, circumscribed lathe bands, hull points, or none
import math
import numpy as np


def nrm(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def ortho(v):
    """BLI ortho_v3_v3 (what mathutils Vector.orthogonal returns, before normalising)"""
    x, y, z = abs(v[0]), abs(v[1]), abs(v[2])
    ax = (0 if x > z else 2) if x > y else (1 if y > z else 2)
    if ax == 0:
        return np.array([-v[1] - v[2], v[0], v[0]])
    if ax == 1:
        return np.array([v[1], -v[0] - v[2], v[1]])
    return np.array([v[2], v[2], -v[0] - v[1]])


def frame(axis):
    ax = nrm(axis); u = nrm(ortho(ax))
    return ax, u, np.cross(ax, u)


class Mesh:
    """closed shells of one piece (all LOD-specific); shells never share vertices"""

    def __init__(self, piece, lod):
        self.piece, self.lod, self.shells, self.elems, self.cur, self.chunk = piece, lod, [], {}, None, 0

    def el(self, eid, role='solid', reason=None, proxy='auto', **kw):
        """start an element: every following shell belongs to it; proxy = auto (from primitives) / none / cover:<other element>"""
        if eid not in self.elems:
            self.elems[eid] = dict(id=eid, role=role, reason=reason, proxy=proxy, descriptors=[], **kw)
        self.cur = eid
        return self

    def shell(self, V, F, slots, closed=True):
        V = np.asarray(V, float); F = [tuple(int(i) for i in f) for f in F]
        slots = list(slots) if isinstance(slots, (list, tuple)) else [slots] * len(F)
        if closed:                                                  # orient outward: positive signed volume
            vol = 0.0
            for f in F:
                for k in range(1, len(f) - 1):
                    vol += np.dot(V[f[0]], np.cross(V[f[k]], V[f[k + 1]]))
            if vol < 0:
                F = [f[::-1] for f in F]
        self.shells.append(dict(V=V, F=F, S=slots, E=self.cur, C=self.chunk, closed=closed))

    def desc(self, kind, **kw):
        self.elems[self.cur]['descriptors'].append(dict(kind=kind, chunk=self.chunk, **kw))

    def mark(self):
        return len(self.shells)

    def obb(self, start, axes):
        """one exact box over the shells added since mark() = start, in the given axes"""
        self.desc('obb', shells=(start, len(self.shells)), axes=np.asarray(axes, float))

    def hullof(self, start, extra=None):
        self.desc('hullof', shells=(start, len(self.shells)), extra=extra)

    def triangles(self):
        """(n,3,3) triangles, slot, element, chunk per triangle; quads / n-gons fan-split from their first corner (all planar convex)"""
        T, S, E, C = [], [], [], []
        for s in self.shells:
            for f, sl in zip(s['F'], s['S']):
                for k in range(1, len(f) - 1):
                    T.append(s['V'][[f[0], f[k], f[k + 1]]]); S.append(sl); E.append(s['E']); C.append(s['C'])
        return np.array(T), S, E, C


# ---------------------------------------------------------------- primitives
BOXF = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]   # outward for a right-handed frame: -x +x -y +y -z +z


def box(M, c, h, axes=None, slot='hull', proxy=True, faces=None):
    """oriented box: centre c, half sizes h along the rows of axes; faces = list of BOXF indices to keep (open seams)"""
    A = np.eye(3) if axes is None else np.asarray(axes, float); c = np.asarray(c, float); h = np.asarray(h, float)
    V = np.array([c + sx * h[0] * A[0] + sy * h[1] * A[1] + sz * h[2] * A[2] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)])
    idx = list(range(6)) if faces is None else list(faces); F = [BOXF[i] for i in idx]
    if faces is not None and np.linalg.det(A) < 0:
        F = [f[::-1] for f in F]
    M.shell(V, F, [slot[i] for i in idx] if isinstance(slot, list) else slot, closed=faces is None)   # slot list: one per face -x +x -y +y -z +z
    if proxy:
        M.desc('box', c=c, h=h, axes=A)
    return V


def beam(M, a, b, w, slot='dark', h=None, ext=0.0, axes=None, proxy=True, faces=None):
    """square (w x h) beam from a to b; r4 orientation (frame of the beam axis) unless axes = (u, v) are given"""
    a, b = np.asarray(a, float), np.asarray(b, float); d = b - a; L = np.linalg.norm(d); ax = d / L
    if axes is None:
        _, u, v = frame(d)
    else:
        u = nrm(axes[0] - np.dot(axes[0], ax) * ax); v = np.cross(ax, u)
    return box(M, (a + b) / 2, (w / 2, (h or w) / 2, L / 2 + ext), np.array([u, v, ax]), slot, proxy, faces)


def cbox(M, c, h, ch, axes=None, slot='hull', proxy=True):
    """box with its four edges along the third axis chamfered by ch (octagonal prism)"""
    A = np.eye(3) if axes is None else np.asarray(axes, float); c = np.asarray(c, float); hx, hy, hz = h
    oct2 = [(hx - ch, -hy), (hx, -hy + ch), (hx, hy - ch), (hx - ch, hy), (-hx + ch, hy), (-hx, hy - ch), (-hx, -hy + ch), (-hx + ch, -hy)]
    V = [c + x * A[0] + y * A[1] + z * A[2] for z in (-hz, hz) for x, y in oct2] + [c - hz * A[2], c + hz * A[2]]
    F = [(i, (i + 1) % 8, 8 + (i + 1) % 8, 8 + i) for i in range(8)] + [(16, (i + 1) % 8, i) for i in range(8)] + [(17, 8 + i, 8 + (i + 1) % 8) for i in range(8)]
    M.shell(np.array(V), F, slot)
    if proxy:
        M.desc('box', c=c, h=np.array(h, float), axes=A)


def ring_pts(o, ax, u, w, r, h, seg, phase=0.0):
    return [o + ax * h + (u * math.cos(phase + 2 * math.pi * k / seg) + w * math.sin(phase + 2 * math.pi * k / seg)) * r for k in range(seg)]


def lathe(M, o, axis, prof, seg, slots, phase=0.0, proxy='bands', bands=None, ref=None):
    """surface of revolution around o + t * axis; prof = [(t, r), ...] from one pole (r = 0) to the other; slots: one per span or one.
    proxy 'bands': circumscribed seg_p-gon prisms over the given (t0, t1) bands (default: the whole profile)"""
    o = np.asarray(o, float)
    if ref is None:
        ax, u, w = frame(axis)
    else:
        ax = nrm(axis); u = nrm(np.asarray(ref, float) - np.dot(ref, ax) * ax); w = np.cross(ax, u)
    V, rid = [], []
    for t, r in prof:
        if r == 0:
            rid.append([len(V)]); V.append(o + ax * t)
        else:
            rid.append(list(range(len(V), len(V) + seg))); V += ring_pts(o, ax, u, w, r, t, seg, phase)
    F, S = [], []
    sl = slots if isinstance(slots, (list, tuple)) else [slots] * (len(prof) - 1)
    for i in range(len(prof) - 1):
        a, b = rid[i], rid[i + 1]
        if len(a) == 1 and len(b) == 1:
            continue
        for k in range(seg):
            if len(a) == 1:
                F.append((a[0], b[(k + 1) % seg], b[k]))
            elif len(b) == 1:
                F.append((a[k], a[(k + 1) % seg], b[0]))
            else:
                F.append((a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]))
            S.append(sl[i])
    closed = prof[0][1] == 0 and prof[-1][1] == 0
    M.shell(np.array(V), F, S, closed=closed)
    if proxy == 'bands':
        M.desc('lathe', o=o, ax=ax, u=u, w=w, prof=[(float(t), float(r)) for t, r in prof], seg=seg, phase=phase,
               bands=bands or [(min(t for t, _ in prof), max(t for t, _ in prof))])
    return ax, u, w


def sphere(M, c, r, seg, rings, slot='hull', axis=(0, 0, 1), band=None, proxy=True):
    """UV sphere as a lathe; band = (half height, radius, slot) replaces the equator zone by a raised belt"""
    prof = [(-r * math.cos(math.pi * j / rings), r * math.sin(math.pi * j / rings)) for j in range(rings + 1)]
    sl = [slot] * rings
    if band:
        hb, rb, sb = band; lo = [p for p in prof if p[0] < -hb]; hi = [p for p in prof if p[0] > hb]; rs = math.sqrt(max(r * r - hb * hb, 0))
        prof = lo + [(-hb, rs), (-hb, rb), (hb, rb), (hb, rs)] + hi; sl = [slot] * len(lo) + [sb, sb, sb] + [slot] * len(hi)
    prof = [(t, 0 if abs(rr) < 1e-9 else rr) for t, rr in prof]
    lathe(M, c, axis, prof, seg, sl, proxy=None)
    if proxy:
        M.desc('sphere', c=np.asarray(c, float), r=max(r, band[1] if band else 0))


def _unit_poly(ns=10, nr=6):
    V = [np.array([0, 0, -1.0])] + [np.array([math.cos(p) * math.cos(t), math.cos(p) * math.sin(t), math.sin(p)])
                                       for p in [-math.pi / 2 + math.pi * j / nr for j in range(1, nr)] for t in [2 * math.pi * k / ns for k in range(ns)]] + [np.array([0, 0, 1.0])]
    V = np.array(V); F = [(0, 1 + (k + 1) % ns, 1 + k) for k in range(ns)]
    for j in range(nr - 2):
        F += [(1 + j * ns + k, 1 + j * ns + (k + 1) % ns, 1 + (j + 1) * ns + (k + 1) % ns, 1 + (j + 1) * ns + k) for k in range(ns)]
    F += [(1 + (nr - 2) * ns + k, 1 + (nr - 2) * ns + (k + 1) % ns, len(V) - 1) for k in range(ns)]
    dmin = min(abs(np.dot(nrm(np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]])), V[f[0]])) for f in F)
    return V / dmin                                                  # every face plane at distance >= 1: contains the unit sphere


UNIT_POLY = _unit_poly()


def torus(M, c, axis, R, r, seg, sseg, slot, proxy='bands'):
    """closed ring: a circle of radius r revolved at distance R (own shell, quads)"""
    c = np.asarray(c, float); ax, u, w = frame(axis); V = []
    for i in range(seg):
        a = 2 * math.pi * i / seg; d = u * math.cos(a) + w * math.sin(a)
        for j in range(sseg):
            b = 2 * math.pi * j / sseg; V.append(c + d * (R + r * math.cos(b)) + ax * (r * math.sin(b)))
    F = [(i * sseg + j, ((i + 1) % seg) * sseg + j, ((i + 1) % seg) * sseg + (j + 1) % sseg, i * sseg + (j + 1) % sseg) for i in range(seg) for j in range(sseg)]
    M.shell(np.array(V), F, slot)
    if proxy == 'bands':
        M.desc('torus', c=c, ax=ax, u=u, w=w, R=R, r=r)


def truss(M, a, b, s, rod, slot_chord, slot_brace, bay=None, lod=0, open_ends=(False, False), node_ends=(True, True), n=None, proxy=True):
    """r4 square truss (corners u * s/2 +- v * s/2 of the axis frame), chords + a batten square at every node + one diagonal per face
    and bay. LOD0 / 1 keep everything; LOD2 keeps chords and every second batten / diagonal. open_ends: chord caps left open (chunk
    seams); node_ends: draw the batten square at the first / last node (a seam node is drawn by one side only)"""
    a, b = np.asarray(a, float), np.asarray(b, float); d = b - a; ax, u, v = frame(d); L = np.linalg.norm(d); bay = bay or s; n = n or max(1, int(L / bay))
    cs = [u * s / 2 + v * s / 2, -u * s / 2 + v * s / 2, -u * s / 2 - v * s / 2, u * s / 2 - v * s / 2]; first = len(M.shells)
    for k in cs:
        faces = [i for i in range(6) if not ((i == 4 and open_ends[0]) or (i == 5 and open_ends[1]))] if any(open_ends) else None
        beam(M, a + k, b + k, rod, slot_chord, axes=(u, v), proxy=False, faces=faces)
    step = 2 if lod >= 2 else 1
    for i in range(0, n + 1):
        p = a + d * (i / n)
        if (i % step == 0 or i == n) and not ((i == 0 and not node_ends[0]) or (i == n and not node_ends[1])):
            for j in range(4):
                beam(M, p + cs[j] * 0.985, p + cs[(j + 1) % 4] * 0.985, rod * .7, slot_brace, proxy=False)
        if i < n and i % step == 0:
            q = a + d * ((i + 1) / n)
            for j in range(4):
                beam(M, p + cs[j] * 0.97, q + cs[(j + 1) % 4] * 0.97, rod * .55, slot_brace, proxy=False)
    if proxy:                                                        # envelope prism: 2D hull of every member's section x axial extent
        M.desc('prism', ax=ax, u=u, v=v, shells=(first, len(M.shells)), note='braced truss envelope (K-01 section cannot pass a braced panel)')
    return ax, u, v, cs


def hull2d(P):
    """monotone-chain convex hull of 2D points (counter-clockwise, no collinear points)"""
    P = sorted(set(map(tuple, np.round(np.asarray(P, float), 12))))
    if len(P) < 3:
        return np.array(P)
    cr = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, hi = [], []
    for p in P:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(P):
        while len(hi) >= 2 and cr(hi[-2], hi[-1], p) <= 0:
            hi.pop()
        hi.append(p)
    return np.array(lo[:-1] + hi[:-1])


def shells_vertices(M, rng):
    return np.vstack([M.shells[i]['V'] for i in range(*rng)])


def sweep_rect(M, path, nvec, hw, hd, slot, proxy=True):
    """rectangular tube along a polyline lying in the plane normal to nvec: half width hw along nvec, half depth hd in the plane
    (mitred joints, capped ends); proxy: one box per straight segment (its own section, exact)"""
    P = [np.asarray(p, float) for p in path]; n = nrm(nvec); perp = []
    for i in range(len(P)):
        ds = []
        if i > 0:
            ds.append(nrm(P[i] - P[i - 1]))
        if i < len(P) - 1:
            ds.append(nrm(P[i + 1] - P[i]))
        q = [nrm(np.cross(n, d)) for d in ds]; m = nrm(sum(q)); perp.append(m / max(np.dot(m, q[0]), 0.2))
    V = []
    for p, m in zip(P, perp):
        V += [p - n * hw - m * hd, p + n * hw - m * hd, p + n * hw + m * hd, p - n * hw + m * hd]
    F = []
    for i in range(len(P) - 1):
        for j in range(4):
            F.append((4 * i + j, 4 * i + (j + 1) % 4, 4 * (i + 1) + (j + 1) % 4, 4 * (i + 1) + j))
    F += [(0, 1, 2, 3), tuple(4 * (len(P) - 1) + j for j in (3, 2, 1, 0))]
    M.shell(np.array(V), F, slot)
    if proxy:                                                       # convex hull of each mitred segment (its 8 section corners)
        for i in range(len(P) - 1):
            M.desc('hull', points=np.array(V[4 * i:4 * i + 8]), note='swept segment')


def dish(M, c, axis, R, depth, t, seg, rings, slot_front, slot_back, slot_rim=None, patches=None):
    """closed paraboloid reflector: front z = depth (rho / R)^2, back = front - t, rim band at rho = R"""
    prof = [(0.0, 0)] + [(depth * (j / rings) ** 2, R * j / rings) for j in range(1, rings + 1)]
    back = [(z - t, r) for z, r in prof[::-1]]
    full = prof + back
    sl = [slot_front] * rings + [slot_rim or slot_back] + [slot_back] * rings
    ax, u, w = lathe(M, c, axis, full, seg, sl, proxy=None)
    M.desc('dish', c=np.asarray(c, float), ax=ax, u=u, w=w, R=R, depth=depth, t=t, rings=rings, **(patches or {}))
    return ax, u, w


# ---------------------------------------------------------------- collision proxies from descriptors (circumscribed, exact numbers)
def circ_ring(o, ax, u, w, r, t, n, phase=0.0):
    """n-gon that circumscribes the circle of radius r at height t (vertices at r / cos(pi / n))"""
    rr = r / math.cos(math.pi / n)
    return [o + ax * t + (u * math.cos(phase + math.pi / n + 2 * math.pi * k / n) + w * math.sin(phase + math.pi / n + 2 * math.pi * k / n)) * rr for k in range(n)]


def proxies(M, npoly=16):
    """element -> list of proxies {shape: box (c, h, axes) | convex (points)}; bands use the max radius inside the band"""
    out = {}
    for eid, e in M.elems.items():
        if e['role'] != 'solid' or e['proxy'] != 'auto':
            continue
        P = []
        for d in e['descriptors']:
            if d['kind'] == 'box':
                P.append(dict(shape='box', c=d['c'], h=d['h'], axes=d['axes'], chunk=d['chunk']))
            elif d['kind'] == 'hull':
                P.append(dict(shape='convex', points=d['points'], chunk=d['chunk']))
            elif d['kind'] == 'lathe':
                prof = d['prof']
                for band in d['bands']:
                    t0, t1 = band[:2]
                    rs = [r for t, r in prof if t0 - 1e-9 <= t <= t1 + 1e-9]
                    for (ta, ra), (tb, rb) in zip(prof[:-1], prof[1:]):     # spans crossing the band edges (linear in t)
                        for te in (t0, t1):
                            if min(ta, tb) < te < max(ta, tb):
                                rs.append(ra + (rb - ra) * (te - ta) / (tb - ta))
                    rmax = max(rs + list(band[2:3]))                         # optional third value: radius of parts riding on the band
                    pts = circ_ring(d['o'], d['ax'], d['u'], d['w'], rmax, t0, npoly) + circ_ring(d['o'], d['ax'], d['u'], d['w'], rmax, t1, npoly)
                    P.append(dict(shape='convex', points=np.array(pts), chunk=d['chunk']))
            elif d['kind'] == 'torus':
                R, r = d['R'], d['r']; n = 12                             # 12 sectors, each the hull of its outer / inner prism corners
                for k in range(n):
                    a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n; pts = []
                    for a in (a0, a1):
                        dd = d['u'] * math.cos(a) + d['w'] * math.sin(a)
                        for rad in ((R + r) / math.cos(math.pi / n), R - r):
                            for z in (-r, r):
                                pts.append(d['c'] + dd * rad + d['ax'] * z)
                    P.append(dict(shape='convex', points=np.array(pts), chunk=d['chunk']))
            elif d['kind'] == 'sphere':
                pts = d['c'] + UNIT_POLY * d['r']
                if d.get('extra') is not None:
                    pts = np.vstack([pts, d['extra']])
                P.append(dict(shape='convex', points=pts, chunk=d['chunk']))
            elif d['kind'] == 'prism':                                       # 2D hull of the section x axial range (exact for members)
                V = shells_vertices(M, d['shells']); t = V @ d['ax']; H = hull2d(np.c_[V @ d['u'], V @ d['v']])
                pts = [d['ax'] * tt + d['u'] * h[0] + d['v'] * h[1] for tt in (t.min(), t.max()) for h in H]
                P.append(dict(shape='convex', points=np.array(pts), chunk=d['chunk']))
            elif d['kind'] == 'obb':                                         # box of the given shells in the given axes (exact)
                V = shells_vertices(M, d['shells']); A = np.asarray(d['axes'], float); q = V @ A.T; lo, hi = q.min(0), q.max(0)
                P.append(dict(shape='box', c=((lo + hi) / 2) @ A, h=(hi - lo) / 2, axes=A, chunk=d['chunk']))
            elif d['kind'] == 'hullof':                                      # convex hull of the given shells' vertices (+ extra points)
                V = shells_vertices(M, d['shells'])
                P.append(dict(shape='convex', points=V if d.get('extra') is None else np.vstack([V, d['extra']]), chunk=d['chunk']))
            elif d['kind'] == 'dish':
                for pts in dish_patches(d, d.get('n_ang', 8), d.get('r_cuts', (0, 5, 10)), d.get('rings', 10)):
                    P.append(dict(shape='convex', points=pts, chunk=d['chunk']))
        out[eid] = P
    return out


def dish_patches(d, n_ang, r_cuts, rings):
    """convex patches of a closed dish: angular sectors x radial bands, from the LOD0 rings. Ring points sit at the circumscribed
    radius rho / cos(pi / n_ang) on every ring, so neighbouring bands share their boundary chord (the strip between that chord and the
    concave inner arc of an outer band lies in the inner band). Front points take the paraboloid height at that radius (the band lid
    stays above the rim and every front vertex), raised by the chord sag of the coarsest LOD (its front chords near a band edge rise
    above the lid otherwise); back points keep the height of the true ring (z(rho) - t) lowered by the chord sag between LOD0 rings
    + 2 mm, so every LOD's back vertices stay above the lower facets. Air: the band sag in front of the bowl (+ that margin)."""
    k_ = d['depth'] / d['R'] ** 2; sc = 1 / math.cos(math.pi / n_ang); m = d['depth'] / (4 * rings * rings) + 0.002; out = []
    mf = d['depth'] * (1 / (4 * d.get('minRings', rings) ** 2) + math.tan(math.pi / d.get('minSeg', 1e9)) ** 2) + 0.002   # radial + angular chord rise
    for k in range(n_ang):
        a0, a1 = 2 * math.pi * k / n_ang, 2 * math.pi * (k + 1) / n_ang
        for j0, j1 in zip(r_cuts[:-1], r_cuts[1:]):
            pts = []
            for j in range(j0, j1 + 1):
                rho = d['R'] * j / rings; rr = rho * sc
                for a in (a0, a1):
                    dd = d['u'] * math.cos(a) + d['w'] * math.sin(a)
                    pts.append(d['c'] + d['ax'] * (k_ * rr * rr + mf) + dd * rr)
                    pts.append(d['c'] + d['ax'] * (k_ * rho * rho - d['t'] - m) + dd * rr)
            out.append(np.array(pts))
    return out
