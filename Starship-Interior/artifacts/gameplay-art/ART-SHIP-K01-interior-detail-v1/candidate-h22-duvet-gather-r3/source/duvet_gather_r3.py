"""Duvet head gather, round 3: lay the pinched cloth back out along its own weave. Distances are centimetres.

Increment for 'H18 | Sleep | duvet' only. Topology, UV, materials, sharp edges, the hem, the binding and the
under skin are not touched; only upper-skin vertices inside the head-gather region move.

    blender <cumulative .blend> --background --python duvet_gather_r3.py -- <report.json> [<copy to save .blend>]

The opened file is never saved. With a second argument the result is saved as a new file (which must not exist).
Other scripts may `import duvet_gather_r3` and call `apply()` to get the same result in memory.

What it does
  1. Reads the cloth lattice from the mesh: every upper-skin vertex has two warp and two weft neighbours, and the
     UV spacing to each gives the yarn length between them.
  2. Finds defects by measurement, not by position: lattice edges squeezed to under half their yarn length, and
     folds sharper than 60 degrees on the upper skin.
  3. Round each defect (4 rings) it relaxes vertices to the yarn-weighted mean of their lattice neighbours until
     the patch is the smooth sheet spanned by the undisturbed cloth round it.
  4. Over the whole gather region it runs a few low-pass (Taubin) steps of the same operator, which removes
     vertex-to-vertex zigzag without lowering the folds, so the woven check follows the slope as a curve.
  5. Checks itself: no self intersection, no new contact with the fitted sheet, pillow, pillowcase or curtain.
"""
from collections import defaultdict
import hashlib
import json
import math
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

DUVET = "H18 | Sleep | duvet"
SHEET = "H18 | Sleep | fitted sheet"
NEIGHBOURS = ("H18 | Sleep | pillowcase", "H18 | Sleep | pillow insert", "H22 | Sleep curtain | tied curtain")
MARK = "duvet_gather_r3"
PARAMS = dict(
    regionX=[180.0, 226.0], regionY=[187.0, 254.0], regionFallCm=7.0,   # .blend axes: y = -ship Y
    upperNormalZ=0.25, edgeRings=3,
    pinchBelow=0.5, foldAboveDeg=60.0, defectRings=4, defectSteps=160, defectRate=0.6,
    taubinSteps=10, taubinLambda=0.5, taubinMu=-0.53,
)


def smooth(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def digest(array):
    return hashlib.sha256(np.ascontiguousarray(array).tobytes()).hexdigest()


def file_digest(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


class Cloth:
    def __init__(self, obj):
        me = obj.data
        assert np.allclose(np.asarray(obj.matrix_world), np.identity(4)), "duvet must sit at the origin"
        n = len(me.vertices)
        flat = np.empty(n * 3, dtype=np.float32)
        me.vertices.foreach_get("co", flat)
        self.stored = flat.reshape(-1, 3).copy()
        self.rest = self.stored.astype(float)
        me.vertices.foreach_get("normal", flat)
        self.normal = flat.reshape(-1, 3).astype(float)
        loops = np.empty(len(me.loops), dtype=np.int32)
        me.loops.foreach_get("vertex_index", loops)
        uv = np.empty(len(me.loops) * 2, dtype=np.float32)
        me.uv_layers.active.data.foreach_get("uv", uv)
        sizes = np.empty(len(me.polygons), dtype=np.int32)
        me.polygons.foreach_get("loop_total", sizes)
        starts = np.empty(len(me.polygons), dtype=np.int32)
        me.polygons.foreach_get("loop_start", starts)
        assert (sizes == 4).all() and (starts == np.arange(len(sizes)) * 4).all(), "duvet must be all quads"
        self.quads = loops.reshape(-1, 4)
        self.quv = uv.reshape(-1, 4, 2).astype(float)
        self.topology = digest(self.quads) + ":" + digest(uv)
        edges = np.empty(len(me.edges) * 2, dtype=np.int32)
        me.edges.foreach_get("vertices", edges)
        self.edges = edges.reshape(-1, 2)
        sharp = np.zeros(len(me.edges), dtype=bool)
        me.edges.foreach_get("use_edge_sharp", sharp)
        self.n = n
        self._lattice(sharp)

    def _lattice(self, sharp):
        n, quads, quv = self.n, self.quads, self.quv
        around = defaultdict(list)                       # vertex -> (previous, next, face, corner)
        for f, q in enumerate(quads):
            for c in range(4):
                around[int(q[c])].append((int(q[c - 1]), int(q[(c + 1) % 4]), f, c))
        lo, hi = np.full((n, 2), np.inf), np.full((n, 2), -np.inf)
        np.minimum.at(lo, quads.ravel(), quv.reshape(-1, 2))
        np.maximum.at(hi, quads.ravel(), quv.reshape(-1, 2))
        seam = (hi - lo).max(1) > 1e-5
        self.link = defaultdict(set)
        for a, b in self.edges:
            self.link[int(a)].add(int(b))
            self.link[int(b)].add(int(a))
        on_sharp = np.zeros(n, dtype=bool)
        on_sharp[self.edges[sharp].ravel()] = True
        rows = []
        for v in range(n):
            ring = around[v]
            near = self.link[v]
            if len(near) != 4 or len(ring) != 4:
                continue
            span = {}
            for prev, nxt, f, c in ring:                 # yarn length to each neighbour, from a face holding both
                span[prev] = float(np.linalg.norm(quv[f, c] - quv[f, c - 1]))
                span[nxt] = float(np.linalg.norm(quv[f, c] - quv[f, (c + 1) % 4]))
            pairs, seen = [], set()
            for a in near:
                if a in seen:
                    continue
                beside = {o for prev, nxt, _, _ in ring if a in (prev, nxt) for o in (prev, nxt)}
                across = near - beside - {a}
                if len(across) != 1:
                    break
                b = next(iter(across))
                seen.update((a, b))
                pairs.append((a, b, span[a], span[b]))
            if len(pairs) == 2:
                rows.append((v, *pairs[0], *pairs[1]))
        rows = np.array(rows, dtype=float)
        self.at = rows[:, 0].astype(int)
        self.a1, self.b1, self.a2, self.b2 = (rows[:, k].astype(int) for k in (1, 2, 5, 6))
        self.d1 = rows[:, 3:5]
        self.d2 = rows[:, 7:9]

        def weight(d):
            total = d.sum(1)
            return np.where(total > 1e-9, d[:, 1] / np.maximum(total, 1e-9), 0.5)

        self.w1, self.w2 = weight(self.d1), weight(self.d2)
        has = np.zeros(n, dtype=bool)
        has[self.at] = True
        upper = self.normal[:, 2] > PARAMS["upperNormalZ"]
        self.held = ~upper | on_sharp | seam | ~has
        self.steps = self.rings(np.flatnonzero(self.held), 8)
        x, y = self.rest[:, 0], self.rest[:, 1]
        (x0, x1), (y0, y1), fall = PARAMS["regionX"], PARAMS["regionY"], PARAMS["regionFallCm"]
        region = smooth((x - x0) / fall) * smooth((x1 - x) / fall) * smooth((y - y0) / fall) * smooth((y1 - y) / fall)
        self.free = np.where(self.held, 0.0, smooth(self.steps / PARAMS["edgeRings"]))
        self.mobile = self.free * region

    def rings(self, seeds, limit):
        depth = np.full(self.n, limit, dtype=float)
        depth[seeds] = 0
        front = list(map(int, seeds))
        for step in range(1, limit):
            nxt = []
            for v in front:
                for o in self.link[v]:
                    if depth[o] > step:
                        depth[o] = step
                        nxt.append(o)
            front = nxt
        return depth

    def pull(self, p):
        """Offset from each vertex to the yarn-weighted mean of its warp and weft neighbours."""
        out = np.zeros_like(p)
        t1 = p[self.a1] * self.w1[:, None] + p[self.b1] * (1 - self.w1)[:, None]
        t2 = p[self.a2] * self.w2[:, None] + p[self.b2] * (1 - self.w2)[:, None]
        out[self.at] = 0.5 * (t1 + t2) - p[self.at]
        return out

    # ---- measurements -------------------------------------------------------------------------------------
    def lattice_edges(self):
        v = np.r_[self.at, self.at, self.at, self.at]
        o = np.r_[self.a1, self.b1, self.a2, self.b2]
        d = np.r_[self.d1[:, 0], self.d1[:, 1], self.d2[:, 0], self.d2[:, 1]]
        keep = (v < o) & (d > 1e-6)
        return v[keep], o[keep], d[keep]

    def face_pairs(self):
        if not hasattr(self, "_pairs"):
            owner = defaultdict(list)
            for f, q in enumerate(self.quads):
                for c in range(4):
                    a, b = int(q[c]), int(q[(c + 1) % 4])
                    owner[(min(a, b), max(a, b))].append(f)
            rows = [(k[0], k[1], f[0], f[1]) for k, f in owner.items() if len(f) == 2]
            self._pairs = np.array(rows)
        return self._pairs

    def folds(self, p):
        """Angle between the two faces at every shared edge of the upper skin above the bed."""
        q = self.quads
        fn = np.cross(p[q[:, 2]] - p[q[:, 0]], p[q[:, 3]] - p[q[:, 1]])
        fn /= np.maximum(np.linalg.norm(fn, axis=1), 1e-12)[:, None]
        a, b, f, g = self.face_pairs().T
        angle = np.degrees(np.arccos(np.clip((fn[f] * fn[g]).sum(1), -1, 1)))
        mid = (p[a] + p[b]) / 2
        upper = (fn[f, 2] + fn[g, 2] > 0.2) & (mid[:, 2] > 82.5) & (np.maximum(self.mobile[a], self.mobile[b]) > 0)
        return a[upper], b[upper], angle[upper]

    def measure(self, p):
        a, b, angle = self.folds(p)
        q = self.quads
        live = self.mobile[q].max(1) > 0
        n1 = np.cross(p[q[:, 1]] - p[q[:, 0]], p[q[:, 2]] - p[q[:, 0]])
        n2 = np.cross(p[q[:, 2]] - p[q[:, 0]], p[q[:, 3]] - p[q[:, 0]])
        cosine = (n1 * n2).sum(1) / np.maximum(np.linalg.norm(n1, axis=1) * np.linalg.norm(n2, axis=1), 1e-12)
        warp = np.degrees(np.arccos(np.clip(cosine, -1, 1)))[live]
        v, o, d = self.lattice_edges()
        keep = (self.mobile[v] > 0) | (self.mobile[o] > 0)
        yarn = np.linalg.norm(p[v[keep]] - p[o[keep]], axis=1) / d[keep]
        median = float(np.median(yarn))
        sel = self.mobile[self.at] > 0
        nrm = np.cross(p[self.b1] - p[self.a1], p[self.b2] - p[self.a2])[sel]
        nrm /= np.maximum(np.linalg.norm(nrm, axis=1), 1e-12)[:, None]
        turns = []
        for lo, hi in ((self.a1, self.b1), (self.a2, self.b2)):
            e1, e2 = (p[self.at] - p[lo])[sel], (p[hi] - p[self.at])[sel]
            e1 -= (e1 * nrm).sum(1)[:, None] * nrm
            e2 -= (e2 * nrm).sum(1)[:, None] * nrm
            c = (e1 * e2).sum(1) / np.maximum(np.linalg.norm(e1, axis=1) * np.linalg.norm(e2, axis=1), 1e-12)
            turns.append(np.degrees(np.arccos(np.clip(c, -1, 1))))
        turn = np.concatenate(turns)
        return dict(
            upperEdges=int(len(angle)), foldOver40Deg=int((angle > 40).sum()), foldOver25Deg=int((angle > 25).sum()),
            foldMaxDeg=round(float(angle.max()), 1), foldP99Deg=round(float(np.percentile(angle, 99)), 1),
            quadTwistMaxDeg=round(float(warp.max()), 1), quadTwistOver20Deg=int((warp > 20).sum()),
            yarnCmPerUvMedian=round(median, 2), yarnShortestOfMedian=round(float(yarn.min() / median), 3),
            yarnLongestOfMedian=round(float(yarn.max() / median), 3), yarnUnderHalf=int((yarn < 0.5 * median).sum()),
            checkLineTurnP50Deg=round(float(np.percentile(turn, 50)), 2), checkLineTurnP95Deg=round(float(np.percentile(turn, 95)), 2),
            checkLineTurnMaxDeg=round(float(turn.max()), 1), checkLineTurnOver10Deg=int((turn > 10).sum()),
        )

    def defects(self, p):
        v, o, d = self.lattice_edges()
        keep = (self.mobile[v] > 0) | (self.mobile[o] > 0)
        yarn = np.linalg.norm(p[v] - p[o], axis=1) / d
        short = keep & (yarn < PARAMS["pinchBelow"] * np.median(yarn[keep]))
        a, b, angle = self.folds(p)
        sharp = angle > PARAMS["foldAboveDeg"]
        seeds = np.unique(np.r_[v[short], o[short], a[sharp], b[sharp]])
        return seeds, int(short.sum()), int(sharp.sum())


def bvh(points, quads):
    tris = [t for q in quads.tolist() for t in ((q[0], q[1], q[2]), (q[0], q[2], q[3]))]
    return BVHTree.FromPolygons(points.tolist(), tris, all_triangles=True), tris


def object_tree(name):
    obj = bpy.data.objects.get(name)
    assert obj is not None, name
    mesh = obj.data
    mesh.calc_loop_triangles()
    pts = [tuple(obj.matrix_world @ v.co) for v in mesh.vertices]
    return BVHTree.FromPolygons(pts, [tuple(t.vertices) for t in mesh.loop_triangles], all_triangles=True)


def contacts(points, quads):
    tree, tris = bvh(points, quads)
    sets = [set(t) for t in tris]
    own = sum(1 for i, j in tree.overlap(tree) if i < j and not sets[i] & sets[j])
    out = dict(selfPairs=own, sheetPairs=len(tree.overlap(object_tree(SHEET))))
    for name in NEIGHBOURS:
        out[name] = len(tree.overlap(object_tree(name)))
    return out, tree


def levels(tree, x, y):
    """Heights of every duvet surface met going straight down at (x, y)."""
    from mathutils import Vector
    origin, found = Vector((x, y, 110.0)), []
    while origin.z > 60 and len(found) < 8:
        hit = tree.ray_cast(origin, Vector((0, 0, -1)), origin.z - 60)[0]
        if hit is None:
            break
        found.append(round(hit.z, 2))
        origin = hit + Vector((0, 0, -0.003))
    return found


def apply(report=None):
    """Move the duvet's upper skin in memory. Returns the report dictionary."""
    obj = bpy.data.objects[DUVET]
    assert not obj.get(MARK), "this duvet already carries the round-3 increment"
    cloth = Cloth(obj)
    p = cloth.rest.copy()
    before = cloth.measure(p)
    touch_before, tree_before = contacts(p, cloth.quads)
    seeds, squeezed, sharp = cloth.defects(p)
    ring = cloth.rings(seeds, PARAMS["defectRings"] + 2)
    local = smooth((PARAMS["defectRings"] + 1 - ring) / PARAMS["defectRings"]) * cloth.free
    if len(seeds):
        for _ in range(PARAMS["defectSteps"]):
            p += PARAMS["defectRate"] * local[:, None] * cloth.pull(p)
    for _ in range(PARAMS["taubinSteps"]):
        p += PARAMS["taubinLambda"] * cloth.mobile[:, None] * cloth.pull(p)
        p += PARAMS["taubinMu"] * cloth.mobile[:, None] * cloth.pull(p)
    after = cloth.measure(p)
    touch_after, tree_after = contacts(p, cloth.quads)
    left = cloth.defects(p)
    move = np.linalg.norm(p - cloth.rest, axis=1)
    moved = move > 1e-4
    lengths = lambda q: np.linalg.norm(q[cloth.edges[:, 0]] - q[cloth.edges[:, 1]], axis=1)
    old, new = lengths(cloth.rest), lengths(p)
    live = (moved[cloth.edges[:, 0]] | moved[cloth.edges[:, 1]]) & (old > 0.08)
    change = new[live] / old[live] - 1
    probes = [(191.7, 199.0), (191.5, 196.5), (195.6, 215.1), (208.9, 215.5), (184.0, 225.0), (200.0, 235.0), (215.0, 205.0)]
    result = dict(
        object=DUVET, source=Path(bpy.data.filepath).name, sourceSHA256=file_digest(bpy.data.filepath) if bpy.data.filepath else None,
        parameters=PARAMS, topologyDigest=cloth.topology, vertices=cloth.n, quads=int(len(cloth.quads)),
        positionsBeforeSHA256=digest(cloth.stored), positionsAfterSHA256=digest(p.astype(np.float32)),
        defectsFound=dict(seedVertices=int(len(seeds)), squeezedLatticeEdges=squeezed, foldsOver60Deg=sharp,
                          seedBoundsCm=[np.round(cloth.rest[seeds].min(0), 1).tolist(), np.round(cloth.rest[seeds].max(0), 1).tolist()] if len(seeds) else None),
        defectsLeft=dict(seedVertices=int(len(left[0])), squeezedLatticeEdges=left[1], foldsOver60Deg=left[2]),
        movedVertices=int(moved.sum()), heldVertices=int(cloth.held.sum()), maxMoveCm=round(float(move.max()), 3),
        moveP50P95Cm=[round(float(v), 3) for v in np.percentile(move[moved], [50, 95])] if moved.any() else None,
        maxRiseCm=round(float((p - cloth.rest)[:, 2].max()), 3), maxDropCm=round(float((cloth.rest - p)[:, 2].max()), 3),
        edgeLengthChangeP5P50P95=[round(float(v), 4) for v in np.percentile(change, [5, 50, 95])],
        underSkinMoved=int((moved & (cloth.normal[:, 2] < 0)).sum()), sharpOrSeamMoved=int((moved & cloth.held).sum()),
        measuresBefore=before, measuresAfter=after, contactsBefore=touch_before, contactsAfter=touch_after,
        boundsBlendBefore=[cloth.rest.min(0).round(4).tolist(), cloth.rest.max(0).round(4).tolist()],
        boundsBlendAfter=[p.min(0).round(4).tolist(), p.max(0).round(4).tolist()],
        boundsShipAfter=dict(boundsMin=(p * [1, -1, 1]).min(0).round(4).tolist(), boundsMax=(p * [1, -1, 1]).max(0).round(4).tolist()),
        surfacesDownAt={f"{x},{y}": dict(before=levels(tree_before, x, y), after=levels(tree_after, x, y)) for x, y in probes},
    )
    assert result["underSkinMoved"] == 0 and result["sharpOrSeamMoved"] == 0, result
    assert touch_after["selfPairs"] <= touch_before["selfPairs"] and touch_after["sheetPairs"] <= touch_before["sheetPairs"], (touch_before, touch_after)
    assert all(touch_after[n] <= touch_before[n] for n in NEIGHBOURS), (touch_before, touch_after)
    obj.data.vertices.foreach_set("co", p.astype(np.float32).ravel())
    obj.data.update()
    obj[MARK] = True
    if report is not None:
        Path(report).write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    return result


def main():
    rest = sys.argv[sys.argv.index("--") + 1:]
    report = Path(rest[0]).resolve()
    source = Path(bpy.data.filepath)
    held = file_digest(source)
    result = apply(report)
    print("GATHER R3", json.dumps({k: result[k] for k in ("defectsFound", "defectsLeft", "movedVertices", "maxMoveCm", "measuresBefore", "measuresAfter", "contactsBefore", "contactsAfter")}))
    if len(rest) > 1:
        dest = Path(rest[1]).resolve()
        assert dest != source and not dest.exists(), dest
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(dest), compress=True, copy=True)
        print("SAVED", dest.name, file_digest(dest))
    assert file_digest(source) == held


if __name__ == "__main__":
    main()
