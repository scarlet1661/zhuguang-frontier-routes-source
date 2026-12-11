"""Checks the three alcove libraries against the baseline neighbours and against each other, closed and through the hatch swing.

blender --background --python alcove_check.py -- <package dir>            (opens no baseline: uses context/baseline.npz)

Writes check.json:
  touching / penetrations  every new object against every neighbour and every other new object, closed: pairs whose triangles meet, and for each how deep one goes into the other
  supports       nearest distance from each new object to the part named as its support
  swing          each side hatch turned about its hinge line in 2.5 degree steps to 90: intersections of what swings with everything that does not
  lowest         lowest points, closed and open
"""
import json
import math
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np


def tree(v, t):
    return BVHTree.FromPolygons(v.tolist(), t.tolist(), all_triangles=True)


def nearest(a_v, b_tree):
    return min(b_tree.find_nearest(Vector(p))[3] for p in a_v)


SKEWS = [Vector(d).normalized() for d in ((0.3713, 0.2291, 0.8998), (-0.5127, 0.7411, -0.4339), (0.8243, -0.4172, -0.3829))]


def inside(p, b_tree):
    """Ray parity, two of three skew directions agreeing (a single ray through an edge or a mitre gap can miscount)."""
    votes = 0
    for skew in SKEWS:
        origin, n = Vector(p), 0
        while n < 64:
            hit = b_tree.ray_cast(origin, skew, 2000.0)[0]
            if hit is None:
                break
            n += 1
            origin = hit + skew * 1e-4
        votes += n % 2
    return votes >= 2


def samples(v, t):
    """Vertices, edge midpoints and triangle centres."""
    a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
    return np.concatenate([v, (a + b) / 2, (b + c) / 2, (c + a) / 2, (a + b + c) / 3])


def depth(a, b_tree):
    """Deepest that a sample of solid a lies inside solid b."""
    best = 0.0
    for p in samples(*a):
        d = b_tree.find_nearest(Vector(p))[3]
        if d > max(best, 0.004) and inside(p, b_tree):
            best = d
    return best


def main():
    package = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    ctx = json.loads((package / "context/baseline.json").read_text(encoding="utf8"))
    data = np.load(package / "context/baseline.npz")
    changes = {p.name: json.loads(p.read_text(encoding="utf8")) for p in sorted(package.glob("changes-h24-alcove-*.json"))}
    deleted = {d["object"] for c in changes.values() for d in c["delete"]}
    base = {}
    for row in ctx["objects"]:
        if row["retired"] or row["object"] in deleted:
            continue
        base[row["object"]] = (data[row["key"] + "_v"], data[row["key"] + "_t"])
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    new, row_of = {}, {}
    for c in changes.values():
        with bpy.data.libraries.load(str(package / c["library"]), link=False) as (src, dst):
            dst.objects = list(src.objects)
        assert sorted(o.name for o in dst.objects) == sorted(c["append"]), c["library"]
        for obj in dst.objects:
            obj.data.calc_loop_triangles()
            v = np.array([tuple(p.co) for p in obj.data.vertices], dtype=float) * [1, -1, 1]
            new[obj.name] = (v, np.array([tuple(t.vertices) for t in obj.data.loop_triangles], dtype=np.int32))
        for r in c["changes"]:
            row_of[r["object"]] = r
            assert np.abs(new[r["object"]][0].min(0) - r["boundsMin"]).max() < 2e-3 and np.abs(new[r["object"]][0].max(0) - r["boundsMax"]).max() < 2e-3, r["object"]
    trees = {k: tree(*v) for k, v in {**base, **new}.items()}

    # ---- closed state
    hits = []
    names = sorted(new)
    for i, a in enumerate(names):
        for b in list(base) + names[i + 1:]:
            n = len(trees[a].overlap(trees[b]))
            if n:
                solid_b = new.get(b) or base[b]
                hits.append(dict(a=a, b=b, trianglePairs=n, deepestCm=round(max(depth(new[a], trees[b]), depth(solid_b, trees[a])), 4)))
    supports = []
    for a in names:
        s = row_of[a]["support"]
        both = min(nearest(new[a][0], trees[s]), nearest((new.get(s) or base[s])[0], trees[a]))
        supports.append(dict(object=a, support=s, nearestCm=round(both, 4)))

    # ---- swing
    swing = {}
    for c in changes.values():
        if "hatch" not in c:
            continue
        h = c["hatch"]
        ay, az = h["hinge"]["axisPoint"][1:]
        moving = h["swingsWithDoor"]
        for label, taken_off in (("as designed: what is listed under removeBeforeOpening is taken off first", set(h["removeBeforeOpening"])), ("nothing taken off", set())):
            if label.startswith("nothing") and not h["removeBeforeOpening"]:
                continue
            carried = moving + [n for n in h["removeBeforeOpening"] if n not in taken_off]
            fixed = [k for k in trees if k not in carried and k not in taken_off]
            log, first = [], None
            for step in range(1, 37):
                deg = 2.5 * step
                t = math.radians(deg)
                found = {}
                for name in carried:
                    v = new[name][0].copy()
                    y, z = v[:, 1] - ay, v[:, 2] - az
                    v[:, 1], v[:, 2] = ay + y * math.cos(t) - z * math.sin(t), az + y * math.sin(t) + z * math.cos(t)
                    tr = tree(v, new[name][1])
                    for other in fixed:
                        n = len(tr.overlap(trees[other]))
                        if n:
                            found[f"{name} x {other}"] = n
                    if step == 36:
                        log.append(dict(object=name, openBoundsMin=np.round(v.min(0), 3).tolist(), openBoundsMax=np.round(v.max(0), 3).tolist(),
                                        nearestFixedCm=round(min(nearest(v, trees[o]) for o in fixed if o in base), 3)))
                if found and first is None:
                    first = dict(deg=deg, pairs=found)
            swing.setdefault(c["group"], {})[label] = dict(carried=carried, takenOff=sorted(taken_off), stepsDeg=2.5, firstIntersection=first,
                                                           clear=first is None, open=log if first is None else None)
    low_closed = min(v[:, 2].min() for v, _ in new.values())
    out = dict(
        baseline=ctx["source"], baselineSHA256=ctx["sourceSHA256"], neighbours=len(base), deletedFromBaseline=sorted(deleted), newObjects=len(new),
        newTriangles=int(sum(len(t) for _, t in new.values())), method="pairs whose triangles meet are found by BVH overlap (faces lying on one another count as meeting); for each such pair the vertices, edge midpoints and triangle centres of either solid are tested for lying inside the other (ray parity, two of three directions) and the deepest is reported; over 0.005 cm is a penetration. The swing uses the raw overlap, which is stricter.",
        touchingClosed=hits, penetrationsClosed=[h for h in hits if h["deepestCm"] > 0.005], supports=supports, swing=swing,
        lowest=dict(closedZ=round(float(low_closed), 3), belowCeilingCm=round(276.0 - float(low_closed), 3),
                    openZ=min((min(o["openBoundsMin"][2] for o in s["open"]) for g in swing.values() for s in g.values() if s["open"]), default=None),
                    note="client standing eye in the flange67 cameras is Z 162 to 185"))
    (package / "check.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    print("CHECK closed: touching pairs", len(hits), "penetrations", [h for h in hits if h["deepestCm"] > 0.005])
    print("CHECK supports", [(s["object"].split(" | ")[-1], s["nearestCm"]) for s in supports])
    for g, s in swing.items():
        for label, r in s.items():
            print("CHECK swing", g, "|", label, "| clear", r["clear"], r["firstIntersection"])
            if r["open"]:
                print("   open lowest Z", min(o["openBoundsMin"][2] for o in r["open"]), "max Y", max(o["openBoundsMax"][1] for o in r["open"]), "nearest baseline part", min(o["nearestFixedCm"] for o in r["open"]))
    print("CHECK lowest", out["lowest"])


if __name__ == "__main__":
    main()