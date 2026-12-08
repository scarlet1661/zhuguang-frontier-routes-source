# ART-FUT-DETAIL-01 console-shell-v1-r3 (Claude, MAIN-199): plan a local re-topology of a few named micro triangles and their bevel ends.
# Pure numpy (no Blender), so the same planner runs on raw FBX values (analysis) and inside patch_r3.py (the edit itself).
# A site = the named triangles plus every vertex joined to them by edges <= REACH (0.7 mm): the corner patch where bevel strips end.
# Moves are edge collapses between site vertices (a vertex goes onto an existing neighbour: no new positions, no deleted surface).
# Every collapse set is checked as a whole:
#   - closed: each edge of the neighbourhood keeps exactly two faces, no duplicate face, 2 faces removed per collapsed vertex
#   - floor: every face of the neighbourhood ends with area >= MIN_AREA (Codex's MAIN-195 micro limit; not a claimed engine threshold)
#   - planes: a face on a plane of the original solid (top / chamfer / side planes, supports) keeps that plane within PLANE_TOL (r1 rule)
#   - no fold: a changed face keeps its side (normal against its old normal, or against the nearest original face for old micro faces)
#   - envelope: corners, centre and edge midpoints of changed faces not more than 0.005 cm outside the original solid (builder guard)
# The plan with the fewest collapses wins, then the smallest vertex move, then the largest smallest area.
# Usage (analysis): python local_repair.py <out json> <batch_000.fbx> <label>=<fbx>|<tri,tri,..> ...
import sys, os, json, math, itertools
import numpy as np
MIN_AREA = 1e-8          # m^2 = 0.01 mm^2
PLANE_TOL = 5e-6         # m
OUT_TOL = 5e-5           # m (0.005 cm)
REACH = 7e-4             # m
MAX_COLLAPSES = 4
def area(P): return 0.5 * float(np.linalg.norm(np.cross(P[1] - P[0], P[2] - P[0])))
def normal(P):
    c = np.cross(P[1] - P[0], P[2] - P[0]); l = np.linalg.norm(c); return c / l if l > 0 else c
def edges_of(t): return [tuple(sorted((t[i], t[(i + 1) % 3]))) for i in range(3)]
def winding(P, T):
    a, b, c = (T[None, :, k, :] - P[:, None, :] for k in range(3)); la, lb, lc = (np.linalg.norm(x, axis=2) for x in (a, b, c))
    det = np.einsum("ijk,ijk->ij", a, np.cross(b, c)); div = la * lb * lc + np.einsum("ijk,ijk->ij", a, b) * lc + np.einsum("ijk,ijk->ij", b, c) * la + np.einsum("ijk,ijk->ij", c, a) * lb
    return (2 * np.arctan2(det, div)).sum(1) / (4 * math.pi)
def closest_on_tris(P, T):                                # Ericson; per point: distance and index of the nearest triangle
    A, Bv, C = T[None, :, 0], T[None, :, 1], T[None, :, 2]; p = P[:, None, :]
    ab, ac, ap = Bv - A, C - A, p - A; d1, d2 = (ab * ap).sum(-1), (ac * ap).sum(-1)
    bp = p - Bv; d3, d4 = (ab * bp).sum(-1), (ac * bp).sum(-1); cp = p - C; d5, d6 = (ab * cp).sum(-1), (ac * cp).sum(-1)
    va = d3 * d6 - d5 * d4; vb = d5 * d2 - d1 * d6; vc = d1 * d4 - d3 * d2
    den = va + vb + vc; den = np.where(np.abs(den) < 1e-30, 1e-30, den); v = vb / den; w = vc / den
    q = A + ab * v[..., None] + ac * w[..., None]
    def safe(n, d): return np.where(np.abs(d) < 1e-30, 0, n / np.where(np.abs(d) < 1e-30, 1, d))
    t_ab, t_ac, t_bc = safe(d1, d1 - d3), safe(d2, d2 - d6), safe(d4 - d3, (d4 - d3) + (d5 - d6))
    for mask, val in (((va <= 0) & ((d4 - d3) >= 0) & ((d5 - d6) >= 0), Bv + (C - Bv) * t_bc[..., None]), ((vb <= 0) & (d2 >= 0) & (d6 <= 0), A + ac * t_ac[..., None]),
                      ((vc <= 0) & (d1 >= 0) & (d3 <= 0), A + ab * t_ab[..., None]), ((d6 >= 0) & (d5 <= d6), np.broadcast_to(C, q.shape)),
                      ((d3 >= 0) & (d4 <= d3), np.broadcast_to(Bv, q.shape)), ((d1 <= 0) & (d2 <= 0), np.broadcast_to(A, q.shape))):
        q = np.where(mask[..., None], val, q)
    dist = np.linalg.norm(q - p, axis=2); return dist.min(1), dist.argmin(1)
class Solid:                                              # the original part_00076 (welded), for envelope and fold tests
    def __init__(self, V, T):
        self.T = np.asarray(V, float)[np.asarray(T)]; self.N = np.array([normal(t) for t in self.T])
        self.sign = 1.0 if winding(np.array([[8.30, 1.30, 0.90]]), self.T)[0] > 0 else -1.0       # a point inside the shell (Unreal (830, -130, 90) cm)
    def outside(self, P):
        P = np.atleast_2d(P); d, _ = closest_on_tris(P, self.T); w = self.sign * winding(P, self.T); return np.where(w < 0.5, d, 0.0)
    def near_normal(self, P): _, i = closest_on_tris(np.atleast_2d(P), self.T); return self.N[i]
def plane_faces(V, T, solid):
    """faces lying on a plane of the original solid (top, chamfer, side, front and support planes): they must keep that plane.
    Bevel strips and corner patches are not on an original plane; they may tilt with a moved end (reported per face)."""
    planes = []
    for t, n in zip(solid.T, solid.N):
        if not any(n.dot(m) > 0.99999 and abs(n.dot(t[0]) - d) < 1e-6 for m, d in planes): planes.append((n, float(n.dot(t[0]))))
    out = set()
    for i, t in enumerate(T):
        P = V[list(t)]; n = normal(P)
        if area(P) > 0 and any(n.dot(m) > 0.99999 and max(abs(m.dot(p) - d) for p in P) < 1e-6 for m, d in planes): out.add(i)
    return out
def plan_site(V, T, seeds, solid, planes, reach=REACH, max_collapses=MAX_COLLAPSES):
    V = np.asarray(V, float); T = [tuple(int(x) for x in t) for t in T]
    vf = {}
    for i, t in enumerate(T):
        for v in t: vf.setdefault(v, []).append(i)
    site = {v for s in seeds for v in T[s]}; grow = True
    while grow:
        grow = False
        for v in list(site):
            for i in vf[v]:
                for u in T[i]:
                    if u not in site and np.linalg.norm(V[u] - V[v]) <= reach: site.add(u); grow = True
    local = sorted({i for v in site for i in vf[v]})                       # every face touching a site vertex
    old = {i: T[i] for i in local}
    def apply(m):
        def r(v):
            while v in m: v = m[v]
            return v
        return {i: tuple(r(v) for v in t) for i, t in old.items()}
    def nbrs(F, v): return {x for t in F.values() if v in t for x in t} - {v}
    why = {}
    def no(reason): why[reason] = why.get(reason, 0) + 1
    def check(m):
        F = apply(m); alive = {i: t for i, t in F.items() if len(set(t)) == 3}
        if len(F) - len(alive) != 2 * len(m): return no("topology")
        if len({frozenset(t) for t in alive.values()}) != len(alive): return no("duplicate face")
        ec = {}
        for i, t in alive.items():
            for e in edges_of(t): ec[e] = ec.get(e, 0) + 1
        if any(c != 2 for e, c in ec.items() if e[0] in site or e[1] in site): return no("open edge")
        rows, worst = [], float("inf")
        for i, t in alive.items():
            P = V[list(t)]; a = area(P); worst = min(worst, a)
            if a < MIN_AREA: return no("area floor (face %d)" % i)
            if t == old[i]: continue
            P0 = V[list(old[i])]; n0, n1 = normal(P0), normal(P)
            if i in planes:
                if max(abs((p - P0[0]).dot(n0)) for p in P) > PLANE_TOL: return no("plane kept (face %d)" % i)
            ref = n0 if area(P0) >= MIN_AREA else solid.near_normal(P.mean(0))[0]
            if n1.dot(ref) <= (0.5 if area(P0) >= MIN_AREA else 0.0): return no("fold (face %d)" % i)
            pts = np.vstack([P, P.mean(0), (P + np.roll(P, -1, 0)) / 2])
            if solid.outside(pts).max() > OUT_TOL: return no("outside (face %d)" % i)
            rows.append(i)
        move = max((np.linalg.norm(V[v] - V[u]) for v, u in m.items()), default=0.0)
        return {"alive": alive, "changed": rows, "minArea": worst, "maxMove": move}
    best, seen, frontier = None, set(), [dict()]
    base = check({}); base_min = min(area(V[list(t)]) for t in old.values())
    for depth in range(max_collapses + 1):
        nxt = []
        for m in frontier:
            key = frozenset(m.items())
            if key in seen: continue
            seen.add(key); res = check(m) if m else None
            if res is not None:
                cand = (len(m), res["maxMove"], -res["minArea"])
                if best is None or cand < best[0]: best = (cand, dict(m), res)
            if depth == max_collapses: continue
            F = {i: t for i, t in apply(m).items() if len(set(t)) == 3}
            live = {v for t in F.values() for v in t} & site
            for t in F.values():
                for a_, b_ in itertools.permutations(t, 2):
                    if a_ in live and b_ in live and a_ not in m and np.linalg.norm(V[a_] - V[b_]) <= reach:
                        opp = {x for t2 in F.values() if a_ in t2 and b_ in t2 for x in t2} - {a_, b_}
                        if nbrs(F, a_) & nbrs(F, b_) - opp: continue        # link condition
                        mm = dict(m); mm[a_] = b_; nxt.append(mm)
        if best is not None and best[0][0] <= depth: break                   # fewest collapses first
        frontier = nxt
    out = {"siteVertices": sorted(site), "localFaces": local, "seedFaces": list(seeds), "baseMinAreaMm2": base_min * 1e6, "statesTried": len(seen),
           "rejections": dict(sorted(why.items(), key=lambda x: -x[1]))}
    if best is None: out["plan"] = None; return out
    (n, mv, negmin), m, res = best
    out["plan"] = {"collapses": [[int(v), int(u)] for v, u in m.items()], "removedFaces": sorted(i for i in old if i not in res["alive"]),
                   "changedFaces": {int(i): [int(x) for x in res["alive"][i]] for i in res["changed"]}, "minAreaMm2": -negmin * 1e6, "maxMoveMm": mv * 1e3}
    return out
if __name__ == "__main__":
    sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from fbx_raw import model_mesh
    OUTP, BATCH = sys.argv[1:3]
    o = model_mesh(BATCH, "part_00076"); OV = np.array(o["vertices"], float)
    uniq, inv = np.unique(np.round(OV, 6), axis=0, return_inverse=True)       # weld (the original is stored split per face)
    solid = Solid(uniq, inv.reshape(-1)[np.array(o["polygons"])])
    rep = {}
    for spec in sys.argv[3:]:
        label, rest = spec.split("=", 1); path, seeds = rest.split("|"); seeds = [int(x) for x in seeds.split(",")]
        m = model_mesh(path, os.path.splitext(os.path.basename(path))[0]); V = np.array(m["vertices"], float); T = [tuple(p) for p in m["polygons"]]
        planes = plane_faces(V, T, solid); res = plan_site(V, T, seeds, solid, planes)
        ue = lambda v: [round(V[v][0] * 100, 5), round(-V[v][1] * 100, 5), round(V[v][2] * 100, 5)]
        res["siteVerticesUE"] = {int(v): ue(v) for v in res["siteVertices"]}; res["planeFacesInSite"] = sorted(set(res["localFaces"]) & planes)
        rep[label] = res; print(label, json.dumps(res["plan"]), "tried", res["statesTried"], "base min mm2 %.5f" % res["baseMinAreaMm2"], list(res["rejections"].items())[:8], flush=True)
    json.dump(rep, open(OUTP, "w", encoding="utf-8"), indent=1)
