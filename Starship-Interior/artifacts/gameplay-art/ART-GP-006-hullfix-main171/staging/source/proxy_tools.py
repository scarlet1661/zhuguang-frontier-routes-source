# ART-GP-006 r4 (Claude, MAIN-169): per-element collision PROPOSALS and their checks, shared by build_stations.py and
# build_ports.py (Blender). Every generated element is tagged with a collision role (production-handoff.json):
#   solid      - reachable structure; gets its own proxies
#   surface    - terrain; collision is the same triangulated surface (chunked, identical seams), never a height limit / wall
#   decoration - glow strips, lamp lenses, plates: no collision, with a reason; its proud distance from the solids is measured
# and a strategy for its proxies:
#   exact      - one proxy per primitive: boxes / beams / panels -> the box itself (OBB); cylinders, spheres, small tori,
#                domes -> convex (the primitive's own vertices)
#   fit        - one OBB fitted on the element in given axes (a single truss: its convex envelope; a door assembly)
#   sectors    - rings: convex hull of each angular sector of the tube (+ bands), the ring hole stays open
#   patches    - dishes: convex hulls of angular x radial patches of the shell, the bowl stays open
# Proxy rows follow the handoff format (id, partIds, shape box/convex, centre/half/axisX/axisZ or pointsSiteM, units,
# sourceFrame) and keep "name" so Codex's stellar_geometry.obb_basis reads the boxes unchanged.
# MAIN-171 hull fix: convex faces come from exact_hull.py (float64 + exact rational predicates) instead of Blender's float32
# bmesh hull; every number is written at full float64 precision (no 4-decimal rounding, no ceil); each convex row carries its
# hull face indices into pointsSiteM, and the checks use the hull faces themselves (no plane shifted to the outermost point).
import math, json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import exact_hull as eh
K01_MIN_SECTION = (5.748, 12.839)        # K-01 hull envelope: height (z -1.635..4.113) x width (x +-6.42), contract hullBlenderM

class Tracked:
    """Mixin for the generators' Part: element tags and the outermost primitive of every add()."""
    def track_init(self): self.E, self.cur, self.depth, self._open = [], None, 0, None
    def el(self, eid, role="solid", how="exact", reason=None, parent=None, n=None, axes=None):
        assert role in ("solid", "surface", "decoration") and all(e["id"] != eid for e in self.E), eid
        assert role != "decoration" or (reason and parent), eid
        self.cur = {"id": eid, "role": role, "how": how, "reason": reason, "parent": parent, "n": n, "axes": axes, "prims": []}; self.E.append(self.cur)
    def begin(self, kind, **meta):
        self.depth += 1
        if self.depth == 1: self._open = dict(kind=kind, v0=len(self.V), f0=len(self.F), **meta)
    def end(self):
        self.depth -= 1
        if self.depth == 0:
            assert self.cur is not None, "geometry outside an element"
            o = self._open; o["v1"], o["f1"] = len(self.V), len(self.F); self.cur["prims"].append(o)

def _r(x, d=4): return [round(float(v), d) for v in x]                                   # reports only
def _f(x): return [float(v) for v in x]                                                   # full float64 (json writes the shortest exact repr)
def _box_row(pid, part, c, axes, half, frame, **extra):
    X, Y, Z = [np.asarray(a, float) / np.linalg.norm(a) for a in axes]
    assert abs(np.dot(np.cross(Z, X), Y) - 1) < 1e-6, (pid, "axes must be right-handed")
    return dict(id=pid, name=pid, partIds=[part], shape="box", centre=_f(c), half=_f(half), axisX=_f(X), axisZ=_f(Z), units="m", sourceFrame=frame, **extra)
def _convex_row(pid, part, pts, frame, **extra):
    P, faces, st = eh.hull(pts); v = eh.verify(P, faces); assert v["ok"], (pid, v)
    return dict(id=pid, name=pid, partIds=[part], shape="convex", pointsSiteM=P.tolist(), hullFaces=[list(f) for f in faces],
                hullVertexIndices=sorted({i for f in faces for i in f}), hullMethod="exact incremental hull of pointsSiteM (float64, exact rational orientation fallback)",
                hullCheck={k: v[k] for k in ("closed", "euler", "degenerateFaces", "exactConvexAllPointsInside", "exactOutward", "supportResidualM", "minHeightM")},
                units="m", sourceFrame=frame, **extra)

def passability(bay_len, s, rod):
    """Largest K-01 frontal section (height x width) that fits any clear triangular panel of a braced truss: a right triangle
    with legs (bay - rod, s - rod). For a rectangle of height h on a triangle side of length a with altitude t, the widest
    fit is a * (1 - h / t). Both orientations of the K-01 section are tried on all three sides."""
    a, b = max(bay_len - rod, 0.0), max(s - rod, 0.0); c = math.hypot(a, b)
    if a <= 0 or b <= 0: return {"passable": False, "clearLegsM": [a, b]}
    area = a * b / 2; best = 0.0
    for side in (a, b, c):
        t = 2 * area / side
        for h, w in (K01_MIN_SECTION, K01_MIN_SECTION[::-1]):
            if h < t and side * (1 - h / t) >= w: best = max(best, side * (1 - h / t))
    return {"passable": best > 0, "clearLegsM": [round(a, 3), round(b, 3)], "k01SectionM": list(K01_MIN_SECTION),
            "note": "clear braced panel is a right triangle; the K-01 frontal section does not fit in either orientation" if best == 0 else "K-01 section fits"}

def derive(P, frame, sectors_default=24):
    """Proxy rows for every non-decoration element (terrain 'surface' elements are listed separately by the caller)."""
    V = np.asarray(P.V, float); rows = []
    for e in P.E:
        if e["role"] != "solid": continue
        how, pr = e["how"], e["prims"]
        if how == "exact":
            for k, p in enumerate(pr):
                pid = e["id"] if len(pr) == 1 else "%s__%02d" % (e["id"], k)
                if p["kind"] in ("box", "beam", "panel"): rows.append(_box_row(pid, e["id"], p["c"], p["axes"], p["h"], frame))
                else: rows.append(_convex_row(pid, e["id"], V[p["v0"]:p["v1"]], frame))
        elif how == "fit":
            axes = e["axes"] or next(p["axes"] for p in pr if "axes" in p)
            A = np.array([np.asarray(a, float) / np.linalg.norm(a) for a in axes]); idx = np.concatenate([np.arange(p["v0"], p["v1"]) for p in pr])
            L = V[idx] @ A.T; lo, hi = L.min(0), L.max(0); extra = {}
            tr = [p for p in pr if p["kind"] == "truss"]
            if tr: extra["openStructure"] = dict(kind="braced truss", **passability(tr[0]["bayLen"], tr[0]["s"], tr[0]["rod"]))
            rows.append(_box_row(e["id"], e["id"], ((lo + hi) / 2) @ A, A, (hi - lo) / 2, frame, **extra))
        elif how == "sectors":
            t = next(p for p in pr if p["kind"] == "torus"); c, ax = np.asarray(t["c"], float), np.asarray(t["axis"], float) / np.linalg.norm(t["axis"])
            e1 = np.asarray(t["e1"], float); e2 = np.cross(ax, e1); n = e["n"] or sectors_default
            idx = np.concatenate([np.arange(p["v0"], p["v1"]) for p in pr]); W = V[idx] - c
            ang = np.mod(np.arctan2(W @ e2, W @ e1), 2 * math.pi); step = 2 * math.pi / n
            for k in range(n):
                a0, a1 = k * step, (k + 1) * step
                d0 = np.mod(ang - a0 + 1e-6, 2 * math.pi); sel = d0 <= step + 2e-6                                  # sector + both boundary rings
                if sel.sum() < 4 or np.ptp(d0[sel]) < 1e-3: continue                                                 # 006B: an arc piece covers only its own sectors
                rows.append(_convex_row("%s__s%02d" % (e["id"], k), e["id"], V[idx[sel]], frame, sector=[round(math.degrees(a0), 3), round(math.degrees(a1), 3)]))
        elif how == "patches":
            for p in pr:
                for k, ids in enumerate(p["patches"]): rows.append(_convex_row("%s__p%02d" % (e["id"], k), e["id"], V[np.asarray(ids) + p["v0"]], frame))
        elif how == "surface-mesh":                                                        # concave shells (dishes): the visible triangles ARE the collision
            T = np.array([[V[f[0]], V[f[i]], V[f[i + 1]]] for p in pr for f in P.F[p["f0"]:p["f1"]] for i in range(1, len(f) - 1)])
            rows.append(dict(id=e["id"], name=e["id"], partIds=[e["id"]], shape="triangleSurface", source="mesh OBJ group '%s' (same triangles as the visible part)" % e["id"],
                             triangles=int(len(T)), units="m", sourceFrame=frame, ueHint="complex-as-simple collision on this piece only", _tris=T))
        else: raise ValueError(how)
    return rows

# ---------------------------------------------------------------- geometry tests (numpy)
def tri_box_hits(T, c, h, eps=1e-6):
    """Triangle / open-AABB separating-axis test (Akenine-Moller); boundary contact within eps does not count."""
    if not len(T): return np.zeros(0, bool)
    h = np.asarray(h, float) - eps; v = T - np.asarray(c, float); hit = np.ones(len(T), bool)
    for k in range(3): hit &= (v[:, :, k].min(1) <= h[k]) & (v[:, :, k].max(1) >= -h[k])
    e = [v[:, 1] - v[:, 0], v[:, 2] - v[:, 1], v[:, 0] - v[:, 2]]; n = np.cross(e[0], e[1])
    hit &= np.abs((n * v[:, 0]).sum(1)) <= (np.abs(n) * h).sum(1)
    for ei in e:
        for k in range(3):
            ax = np.cross(ei, np.eye(3)[k]); p = np.einsum("nij,nj->ni", v, ax); r = (np.abs(ax) * h).sum(1)
            hit &= (p.min(1) <= r) & (p.max(1) >= -r)
    return hit
def obb_aabb(row, lo, hi, eps=1e-6):
    B = np.array([row["axisX"], np.cross(row["axisZ"], row["axisX"]), row["axisZ"]], float); hb = np.asarray(row["half"], float)
    lo, hi = np.asarray(lo, float), np.asarray(hi, float); ha = (hi - lo) / 2 - eps; T = np.asarray(row["centre"], float) - (lo + hi) / 2
    for L in list(np.eye(3)) + list(B) + [np.cross(a, b) for a in np.eye(3) for b in B]:
        if np.linalg.norm(L) < 1e-9: continue
        if abs(T @ L) > np.abs(L) @ ha + np.abs(B @ L) @ hb: return False
    return True
def box_tris(row):
    B = np.array([row["axisX"], np.cross(row["axisZ"], row["axisX"]), row["axisZ"]], float); h = np.asarray(row["half"], float); c = np.asarray(row["centre"], float)
    V = np.array([c + (sx * h[0]) * B[0] + (sy * h[1]) * B[1] + (sz * h[2]) * B[2] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)])
    Q = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return np.array([[V[q[0]], V[q[i]], V[q[i + 1]]] for q in Q for i in (1, 2)])

class Hulls:
    """Convex proposals: the exact hull faces stored in the row (hullFaces into pointsSiteM). Planes are the face planes
    themselves (d = n . face vertex) - never shifted to the outermost point."""
    def __init__(self, rows):
        self.tris, self.planes = {}, {}
        for r in rows:
            if r["shape"] != "convex": continue
            P = np.asarray(r["pointsSiteM"], float); F = np.asarray(r["hullFaces"], int); T = P[F]
            n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); n /= np.linalg.norm(n, axis=1)[:, None]
            self.tris[r["id"]] = T; self.planes[r["id"]] = (n, (n * T[:, 0]).sum(1))
    def outside(self, rid, X):                                                             # max plane violation (0 inside)
        N, D = self.planes[rid]; return np.maximum((X @ N.T - D).max(1), 0.0)
def outside_box(row, X):
    B = np.array([row["axisX"], np.cross(row["axisZ"], row["axisX"]), row["axisZ"]], float)
    q = np.abs((X - np.asarray(row["centre"], float)) @ B.T) - np.asarray(row["half"], float); return np.linalg.norm(np.maximum(q, 0.0), axis=1)
def outside_surface(r, X):                                                               # 0 on the surface's own vertices, else unknown (inf)
    keys = {tuple(np.round(p, 5)) for p in r["_tris"].reshape(-1, 3)}
    return np.array([0.0 if tuple(np.round(x, 5)) in keys else np.inf for x in X])
def outside_any(rows, hulls, X):
    d = np.full(len(X), np.inf)
    for r in rows:
        if r["shape"] == "box": d = np.minimum(d, outside_box(r, X))
        elif r["shape"] == "convex": d = np.minimum(d, hulls.outside(r["id"], X))
        else: d = np.minimum(d, outside_surface(r, X))
    return d
def proxy_tris(rows, hulls): return {r["id"]: (box_tris(r) if r["shape"] == "box" else hulls.tris[r["id"]] if r["shape"] == "convex" else r["_tris"]) for r in rows}
def public(rows): return [{k: v for k, v in r.items() if not k.startswith("_")} for r in rows]

def face_samples(V, F, step=2.0):
    """Points on every face (fan triangles, barycentric grid with <= step spacing, vertices included)."""
    out = []
    for f in F:
        P = V[list(f)]
        for j in range(1, len(f) - 1):
            A, B, C = P[0], P[j], P[j + 1]; n = max(1, int(math.ceil(max(np.linalg.norm(B - A), np.linalg.norm(C - A), np.linalg.norm(C - B)) / step)))
            i, k = np.meshgrid(np.arange(n + 1), np.arange(n + 1)); m = (i + k) <= n
            out.append(A + np.outer(i[m] / n, B - A) + np.outer(k[m] / n, C - A))
    return np.concatenate(out) if out else np.zeros((0, 3))

def check(P, rows, hulls, frame, keep, step=2.0, void=True):
    """Per-element mapping rows with coverage (face samples of each solid element inside ITS OWN proxies), decoration proud
    distance, keep-out triangle hits of mesh and proxies, and the air share of the non-exact proxies."""
    V = np.asarray(P.V, float); F = P.F; by_part = {}
    for r in rows: by_part.setdefault(r["partIds"][0], []).append(r)
    PT = proxy_tris(rows, hulls); parts = []; allrows = rows
    for e in P.E:
        fr = [(p["f0"], p["f1"]) for p in e["prims"]]; faces = [F[i] for a, b in fr for i in range(a, b)]
        idx = sorted({i for f in faces for i in f}); pv = V[idx] if idx else np.zeros((0, 3))
        row = dict(id=e["id"], collisionRole=e["role"], strategy=e["how"], collisionIds=[r["id"] for r in by_part.get(e["id"], [])],
                   faces=len(faces), boundsSiteM=[_r(pv.min(0), 3), _r(pv.max(0), 3)] if len(pv) else None)
        if e["role"] == "decoration":
            row["noCollisionReason"] = e["reason"]; row["parent"] = e["parent"]
            row["maxProudOfSolidProxiesM"] = round(float(outside_any(allrows, hulls, pv).max()), 3) if len(pv) else 0.0
        elif e["role"] == "solid" and e["how"] == "surface-mesh":
            row["coverage"] = dict(samples=0, outsideOwnProxies=0, maxOutsideM=0.0, note="collision is this part's own visible triangles")
        elif e["role"] == "solid":
            S = face_samples(V, faces, step); d = outside_any(by_part.get(e["id"], []), hulls, S)
            row["coverage"] = dict(samples=int(len(S)), outsideOwnProxies=int((d > 1e-3).sum()), maxOutsideM=round(float(d.max()), 4) if len(S) else 0.0)
        T = np.array([[V[f[0]], V[f[i]], V[f[i + 1]]] for f in faces for i in range(1, len(f) - 1)]) if faces else np.zeros((0, 3, 3))
        row["keepoutTriangleHits"] = {k: int(tri_box_hits(T, (np.add(lo, hi)) / 2, (np.subtract(hi, lo)) / 2).sum()) for k, (lo, hi) in keep.items()}
        parts.append(row)
    for r in rows:
        def inside_pts(lo, hi):
            Q = np.asarray(r["pointsSiteM"]) if r["shape"] == "convex" else r["_tris"].reshape(-1, 3)
            return bool(np.all((Q > np.asarray(lo) + 1e-6) & (Q < np.asarray(hi) - 1e-6), 1).any())
        r["keepoutHits"] = {k: (obb_aabb(r, lo, hi) if r["shape"] == "box" else bool(tri_box_hits(PT[r["id"]], np.add(lo, hi) / 2, np.subtract(hi, lo) / 2).any()) or inside_pts(lo, hi))
                            for k, (lo, hi) in keep.items()}
    if void: air_share(P, rows, hulls)
    return parts, PT

def air_share(P, rows, hulls, n_max=2500):
    """For non-exact proxies only (exact ones ARE the primitive): sampled share of the proxy volume farther than 0.6 m from the
    element's visible surface (thin members) or outside the analytic tube (ring sectors)."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    V = np.asarray(P.V, float); E = {e["id"]: e for e in P.E}; cache = {}
    rng = np.random.default_rng(7)
    for r in rows:
        e = E[r["partIds"][0]]
        if e["how"] in ("exact", "surface-mesh"): continue
        if r["shape"] == "box":
            B = np.array([r["axisX"], np.cross(r["axisZ"], r["axisX"]), r["axisZ"]]); X = np.asarray(r["centre"]) + (rng.uniform(-1, 1, (n_max, 3)) * np.asarray(r["half"])) @ B
        else:
            Pp = np.asarray(r["pointsSiteM"]); lo, hi = Pp.min(0), Pp.max(0); X = rng.uniform(lo, hi, (n_max * 3, 3)); X = X[hulls.outside(r["id"], X) <= 0][:n_max]
        if not len(X): continue
        if e["how"] == "sectors":
            occ = np.zeros(len(X), bool)
            for p in e["prims"]:
                if p["kind"] != "torus": continue
                c, ax = np.asarray(p["c"]), np.asarray(p["axis"]) / np.linalg.norm(p["axis"]); W = X - c; a = W @ ax; rad = np.linalg.norm(W - np.outer(a, ax), axis=1)
                occ |= np.hypot(rad - p["R"], a) <= p["r"]
        else:
            if e["id"] not in cache:
                faces = [P.F[i] for p in e["prims"] for i in range(p["f0"], p["f1"])]
                cache[e["id"]] = BVHTree.FromPolygons([tuple(v) for v in V], faces)
            bvh = cache[e["id"]]; occ = np.array([bvh.find_nearest(Vector(x))[3] <= .6 for x in X])
        r["airShare"] = round(float(1 - occ.mean()), 3)

def write_obj_groups(path, groups, header, full=False):
    """Triangulated OBJ, one 'o' group per id; returns {id: [first triangle, end)} in file order. full=True writes every
    coordinate as its exact float64 repr (proposal OBJs, so the file holds the very values of the JSON); render-mesh review
    OBJs keep the original 4-decimal format so they stay byte-identical to the delivered baseline."""
    rng, t = {}, 0
    with open(path, "w", encoding="utf-8") as f:
        f.write("# %s\n" % header); vbase = 1
        for gid, T in groups:
            f.write("o %s\n" % gid); T = np.asarray(T, float).reshape(-1, 3, 3)
            for tri in T:
                for p in tri: f.write(("v %r %r %r\n" % tuple(float(c) for c in p)) if full else ("v %.4f %.4f %.4f\n" % tuple(p)))
            for i in range(len(T)): f.write("f %d %d %d\n" % (vbase + 3 * i, vbase + 3 * i + 1, vbase + 3 * i + 2))
            vbase += 3 * len(T); rng[gid] = [t, t + len(T)]; t += len(T)
    return rng
