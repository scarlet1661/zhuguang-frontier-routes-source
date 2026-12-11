"""Triangle-level measures shared by seat_analyse.py and seat_check.py (runs inside Blender: needs mathutils).

classify(a, b)   every overlapping triangle pair of two meshes, sorted into
                   coplanar  the two triangles lie in one plane (normals within 0.5 deg, planes within 0.002 cm):
                             a face lying on a face
                   touching  they meet, but one of them stays on one side of the other's plane (within 0.002 cm):
                             an edge or a corner laid on the other surface
                   crossing  each has corners on both sides of the other's plane: one passes through the other;
                             the cut line is measured
depth(a, b)      how far the vertices of a lie inside the closed mesh b (ray parity, then distance to b's surface)
"""
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

PLANE, ANGLE = 0.002, np.cos(np.radians(0.5))


def tree(verts, tris):
    return BVHTree.FromPolygons(np.asarray(verts, dtype=float).tolist(), np.asarray(tris).tolist(), all_triangles=True)


def mesh(verts, tris):
    verts, tris = np.asarray(verts, dtype=float), np.asarray(tris)
    return dict(v=verts, t=tris, lo=verts.min(0), hi=verts.max(0), tree=tree(verts, tris))


def normal(p):
    n = np.cross(p[1] - p[0], p[2] - p[0])
    size = np.linalg.norm(n)
    return n / size if size > 1e-12 else n


def cut(p, q):
    """Segment in which triangles p and q (3 x 3 each) intersect, or None; (kind, length, midpoint)."""
    n1, n2 = normal(p), normal(q)
    d1 = (q - p[0]) @ n1                                   # q's corners against p's plane
    d2 = (p - q[0]) @ n2
    if abs(n1 @ n2) > ANGLE and np.abs(d1).max() < PLANE:
        return "coplanar", 0.0, (p.mean(0) + q.mean(0)) / 2
    if (d1 > 1e-9).all() or (d1 < -1e-9).all() or (d2 > 1e-9).all() or (d2 < -1e-9).all():
        return None
    line = np.cross(n1, n2)
    size = np.linalg.norm(line)
    if size < 1e-12:
        return None
    line /= size

    def span(tri, dist):
        out = []
        for i in range(3):
            a, b = dist[i], dist[(i + 1) % 3]
            if (a > 0) != (b > 0) or a == 0:
                t = a / (a - b) if a != b else 0.0
                out.append((tri[i] + (tri[(i + 1) % 3] - tri[i]) * t) @ line)
        return (min(out), max(out)) if out else None
    s1, s2 = span(p, d2), span(q, d1)
    if s1 is None or s2 is None:
        return None
    lo, hi = max(s1[0], s2[0]), min(s1[1], s2[1])
    if hi < lo - 1e-9:
        return None
    length = max(0.0, hi - lo)
    origin = np.linalg.lstsq(np.array([n1, n2, line]), np.array([p[0] @ n1, q[0] @ n2, (lo + hi) / 2]), rcond=None)[0]
    if length < PLANE:
        return "touching", length, origin
    one_side = (d1 > -PLANE).all() or (d1 < PLANE).all() or (d2 > -PLANE).all() or (d2 < PLANE).all()
    return ("touching" if one_side else "crossing"), length, origin    # an edge or a corner laid on the other face does not pass through it


def classify(a, b, same=False):
    pairs = a["tree"].overlap(b["tree"])
    out = dict(pairs=0, coplanar=0, touching=0, crossing=0, cutLengthCm=0.0, where=[])
    points = []
    for i, j in pairs:
        if same and (i >= j or set(a["t"][i].tolist()) & set(b["t"][j].tolist())):
            continue
        out["pairs"] += 1
        hit = cut(a["v"][a["t"][i]], b["v"][b["t"][j]])
        if hit is None:
            out["touching"] += 1                                     # boxes of the BVH overlap test met, the triangles do not
            continue
        out[hit[0]] += 1
        if hit[0] == "crossing":
            out["cutLengthCm"] += hit[1]
            points.append(hit[2])
    out["cutLengthCm"] = round(out["cutLengthCm"], 3)
    if points:
        pts = np.array(points)
        out["where"] = [np.round(pts.min(0), 2).tolist(), np.round(pts.max(0), 2).tolist()]
    return out


def inside(b, points):
    """Winding number of the closed mesh b about each point (sum of the triangles' solid angles): inside when it is not 0."""
    tri = b["v"][b["t"]]
    result = np.zeros(len(points), dtype=bool)
    for k, p in enumerate(points):
        a, c, d = tri[:, 0] - p, tri[:, 1] - p, tri[:, 2] - p
        la, lc, ld = np.linalg.norm(a, axis=1), np.linalg.norm(c, axis=1), np.linalg.norm(d, axis=1)
        num = np.einsum("ij,ij->i", a, np.cross(c, d))
        den = la * lc * ld + np.einsum("ij,ij->i", a, c) * ld + np.einsum("ij,ij->i", c, d) * la + np.einsum("ij,ij->i", d, a) * lc
        result[k] = abs(2 * np.arctan2(num, den).sum() / (4 * np.pi)) > .5
    return result


def parts(name, m, label):
    """Splits a mesh into its connected shells (welded at 0.001 cm); label(lo, hi, triangles) names each one."""
    key, weld = {}, np.zeros(len(m["v"]), dtype=int)
    for i, p in enumerate(np.round(m["v"], 3).tolist()):
        weld[i] = key.setdefault(tuple(p), i)
    parent = list(range(len(m["v"])))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for tri in weld[m["t"]].tolist():
        root = find(tri[0])
        parent[find(tri[1])] = root
        parent[find(tri[2])] = root
    roots = np.array([find(i) for i in weld[m["t"][:, 0]]])
    out = {}
    for root in sorted(set(roots.tolist())):
        tris = m["t"][roots == root]
        used = np.unique(tris)
        remap = np.zeros(len(m["v"]), dtype=int)
        remap[used] = np.arange(len(used))
        piece = mesh(m["v"][used], remap[tris])
        out[f"{name} [{label(piece['lo'], piece['hi'], len(tris))}]"] = piece
    return out

def depth(a, b, closed=True):
    """Vertices of a inside b: count, deepest distance to b's surface, and where."""
    near = ((a["v"] >= b["lo"] - 1e-6) & (a["v"] <= b["hi"] + 1e-6)).all(1)
    idx = np.where(near)[0]
    if not len(idx) or not closed:
        return dict(verticesInside=0, deepestCm=0.0)
    off = np.array([b["tree"].find_nearest(Vector(p))[3] > .001 for p in a["v"][idx]])      # a vertex lying on the surface is not inside
    idx = idx[off]
    if not len(idx):
        return dict(verticesInside=0, deepestCm=0.0)
    mask = inside(b, a["v"][idx])
    best, where = 0.0, None
    for k in idx[mask]:
        hit = b["tree"].find_nearest(Vector(a["v"][k]))
        if hit[3] > best:
            best, where = hit[3], a["v"][k]
    return dict(verticesInside=int(mask.sum()), deepestCm=round(float(best), 4), at=None if where is None else np.round(where, 2).tolist())


def closed(m):
    """True when every welded edge has exactly two triangles."""
    key, weld = {}, np.zeros(len(m["v"]), dtype=int)
    for i, p in enumerate(np.round(m["v"], 4).tolist()):
        weld[i] = key.setdefault(tuple(p), i)
    edges = {}
    for tri in weld[m["t"]].tolist():
        for a, b in ((tri[0], tri[1]), (tri[1], tri[2]), (tri[2], tri[0])):
            if a != b:
                edges[(min(a, b), max(a, b))] = edges.get((min(a, b), max(a, b)), 0) + 1
    return all(c == 2 for c in edges.values()), sum(1 for c in edges.values() if c == 1), sum(1 for c in edges.values() if c > 2)


def gap(a, b, limit=5.0):
    """Smallest vertex-to-surface distance, both ways (upper bound of the true gap)."""
    best = limit
    for m, n in ((a, b), (b, a)):
        for p in m["v"]:
            hit = n["tree"].find_nearest(Vector(p), best)
            if hit[0] is not None and hit[3] < best:
                best = hit[3]
    return best
