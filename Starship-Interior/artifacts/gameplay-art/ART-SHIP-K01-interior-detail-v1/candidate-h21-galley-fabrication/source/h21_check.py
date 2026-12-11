"""Independent check of K01-HAB-H21-galley.blend against the K baseline survey in context/.

blender --python h21_check.py -- <package dir>

1. inventory and emit-convention integrity of the library
2. static interference of every H21 object with every baseline object in the galley box, every client readback part
   the baseline keeps, and every other H21 object. H21 parts are seated on existing faces, so the test shrinks the
   H21 mesh 0.006 cm along its normals first: a seated contact disappears, anything deeper is reported
3. sweep of the five doors about the hinges of sweep1034.py, one pose per degree: triangle overlap of the moving
   leaf (author zone objects and the client leaf) with the unshrunk H21 parts, and the smallest distance between
   them in each pose (vertices of each side against the surface of the other: an upper bound of the true gap,
   edge-to-edge approaches between vertices are not sampled)
4. straight draw of the oven rack and pan through the new liner return, dial sleeves against the turning dials
Writes check.json and prints H21 CHECK PASSED or the failures.
"""
import hashlib
import json
import math
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HINGES = {"Oven leaf": ([-101.7, -195.70, 21], 0, -87), "Locker leaf": ([-66.3, -196.95, 21], 2, 88),
          "High left": ([-139.65, -211.65, 164.8], 2, 86), "High right": ([9.65, -211.65, 164.8], 2, -86),
          "Cold leaf": ([-153.7, -196.45, 46.4], 2, -88)}                      # sweep1034.py
CLIENT_LEAF = {"part_00171": "Oven leaf", "part_01335": "Cold leaf"}
UV = {"Satin1033": "Turned steel", "Coat1035": "Powder"}
SHRINK = 0.006
MIN_SWEEP_GAP = 0.05


def digest(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def rotation(axis, degrees):
    t = math.radians(degrees)
    c, s = math.cos(t), math.sin(t)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]]) if axis == 0 else np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def tree(verts, tris):
    return BVHTree.FromPolygons(np.asarray(verts, dtype=float).tolist(), np.asarray(tris).tolist(), all_triangles=True)


def nearest(bvh, points, limit=50.0):
    best, arg = limit, -1
    for k, p in enumerate(points):
        hit = bvh.find_nearest(Vector(p), best)
        if hit[0] is not None and hit[3] < best:
            best, arg = hit[3], k
    return best, arg


def main():
    package = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    library = package / "K01-HAB-H21-galley.blend"
    change = json.loads((package / "changes-h21.json").read_text(encoding="utf8"))
    base = json.loads((package / "context/baseline.json").read_text(encoding="utf8"))
    back = json.loads((package / "context/readback.json").read_text(encoding="utf8"))
    fails = []
    result = dict(ticket=change["ticket"], library=library.name, librarySHA256=digest(library))
    if result["librarySHA256"] != change["librarySHA256"]:
        fails.append("changes-h21.json was written for another library")
    if base["sourceSHA256"] != change["baseline"]["modelSHA256"]:
        fails.append("context and changes name different baselines")

    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for block in (bpy.data.meshes, bpy.data.materials, bpy.data.collections, bpy.data.images, bpy.data.cameras, bpy.data.lights):
        for item in list(block):
            block.remove(item)
    with bpy.data.libraries.load(str(library), link=False) as (src, dst):
        inventory = {name: list(getattr(src, name)) for name in ("objects", "meshes", "materials", "images", "collections", "node_groups", "cameras", "lights", "worlds")}
        dst.objects = list(src.objects)
    result["inventory"] = {k: (len(v) if k in ("objects", "meshes") else v) for k, v in inventory.items()}
    if sorted(inventory["objects"]) != sorted(change["append"]):
        fails.append("library objects and append list differ")
    for kind in ("images", "node_groups", "cameras", "lights", "worlds"):
        if inventory[kind]:
            fails.append(f"library carries {kind}: {inventory[kind]}")
    known = set(base["materials"])
    for name in inventory["materials"]:
        if name not in known:
            fails.append(f"finish {name} does not exist in the baseline")
    if set(inventory["objects"]) & {r["object"] for r in base["objects"]}:
        fails.append("an H21 object name already exists in the baseline")

    rows = {r["object"]: r for r in change["changes"]}
    new, bad = {}, []
    for obj in dst.objects:
        mesh = obj.data
        row = rows[obj.name]
        co = np.array([tuple(v.co) for v in mesh.vertices]) * [1, -1, 1]
        mesh.calc_loop_triangles()
        tris = np.array([t.vertices[:] for t in mesh.loop_triangles])
        edges = {}
        for poly in mesh.polygons:
            for a, b in poly.edge_keys:
                edges[(a, b)] = edges.get((a, b), 0) + 1
        a, b, c = (co[tris[:, k]] for k in range(3))
        volume = float(np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6) * -1      # y was flipped back: handedness too
        normals = np.array([tuple(v.normal) for v in mesh.vertices]) * [1, -1, 1]
        problems = []
        if any(n != 2 for n in edges.values()):
            problems.append("not manifold")
        if volume <= 0:
            problems.append(f"volume {volume}")
        if not np.allclose(np.array(obj.matrix_world), np.eye(4), atol=1e-7):
            problems.append("transform")
        if [m.name for m in mesh.materials] != [row["finish"]]:
            problems.append("material")
        if [l.name for l in mesh.uv_layers] != ([UV[row["finish"]]] if row["finish"] in UV else []):
            problems.append(f"uv layers {[l.name for l in mesh.uv_layers]}")
        if len(tris) != row["triangles"] or not np.allclose(co.min(0), row["boundsMin"], atol=2e-4) or not np.allclose(co.max(0), row["boundsMax"], atol=2e-4):
            problems.append("row does not describe the mesh")
        if obj.name.split(" | ")[0] != "H21" or obj.name.split(" | ")[1] != row["zone"]:
            problems.append("name")
        if problems:
            bad.append((obj.name, problems))
        new[obj.name] = dict(zone=row["zone"], v=co, t=tris, shrunk=co - SHRINK * normals, lo=co.min(0), hi=co.max(0), volume=volume)
    result["integrity"] = dict(objects=len(new), manifoldClosedPositiveVolume=len(new) - len([b for b in bad if "not manifold" in b[1] or any(p.startswith("volume") for p in b[1])]),
                               problems=bad, smallestVolumeCm3=round(min(n["volume"] for n in new.values()), 6),
                               uvRule="Satin1033 -> 'Turned steel', Coat1035 -> 'Powder', other finishes none (as every baseline object of those finishes in the galley box)")
    fails += [f"{name}: {p}" for name, p in bad]
    zones_ok = {r["zone"] for r in base["objects"] if r["zone"]}
    if not {n["zone"] for n in new.values()} <= zones_ok:
        fails.append("an H21 zone is not a zone of the baseline")
    if {n["zone"] for n in new.values()} & set(HINGES):
        fails.append("an H21 part sits in a door zone")

    # ---- the surroundings ------------------------------------------------------------------------------------------
    arrays = np.load(package / "context/baseline.npz")
    readback = np.load(package / "context/readback.npz")
    old = {}
    for row in base["objects"]:
        if row["inChanges"]:
            v = arrays[row["key"] + "_v"].astype(float)
            old[row["object"]] = dict(zone=row["zone"], v=v, t=arrays[row["key"] + "_t"], lo=v.min(0), hi=v.max(0))
    for ident, part in back["parts"].items():
        if not part["retired"]:
            v = readback[ident + "_v"].astype(float)
            old[ident] = dict(zone=CLIENT_LEAF.get(ident, "client"), v=v, t=readback[ident + "_t"], lo=v.min(0), hi=v.max(0))
    result["testedAgainst"] = dict(baselineObjects=sum(1 for k in old if not k.startswith("part_")), clientParts=sum(1 for k in old if k.startswith("part_")),
                                   h21Objects=len(new))

    # ---- 2. static interference --------------------------------------------------------------------------------------
    crossings, pairs = [], 0
    names = list(new)
    for i, name in enumerate(names):
        n = new[name]
        mine = tree(n["shrunk"], n["t"])
        for other, o in old.items():
            if (n["hi"] < o["lo"]).any() or (n["lo"] > o["hi"]).any():
                continue
            pairs += 1
            if "tree" not in o:
                o["tree"] = tree(o["v"], o["t"])
            hit = mine.overlap(o["tree"])
            if hit:
                crossings.append(dict(h21=name, other=other, trianglePairs=len(hit)))
        for other in names[i + 1:]:
            m = new[other]
            if (n["hi"] < m["lo"]).any() or (n["lo"] > m["hi"]).any():
                continue
            pairs += 1
            hit = mine.overlap(tree(m["shrunk"], m["t"]))
            if hit:
                crossings.append(dict(h21=name, other=other, trianglePairs=len(hit)))
    result["static"] = dict(method=f"H21 mesh shrunk {SHRINK} cm along vertex normals, triangle overlap", boxPairsTested=pairs, crossings=crossings)
    if crossings:
        fails.append(f"{len(crossings)} static crossings")

    # ---- 3. door sweeps ----------------------------------------------------------------------------------------------
    sweeps = {}
    for door, (pivot, axis, end) in HINGES.items():
        pivot = np.array(pivot, dtype=float)
        moving = [(k, o) for k, o in old.items() if o["zone"] == door]
        mv = np.concatenate([o["v"] for _, o in moving])
        owner = np.concatenate([np.full(len(o["v"]), j) for j, (_, o) in enumerate(moving)])
        offset, tris = 0, []
        for _, o in moving:
            tris.append(o["t"] + offset)
            offset += len(o["v"])
        leaf_tris = np.concatenate(tris)
        leaf = tree(mv, leaf_tris)
        # everything the leaf can reach: a ball about the hinge line
        reach = np.linalg.norm(np.delete(mv - pivot, axis, axis=1), axis=1).max() + 1.0
        lo_ax, hi_ax = mv[:, axis].min() - 1.0, mv[:, axis].max() + 1.0
        near = []
        for name, n in new.items():
            radial = np.linalg.norm(np.delete(n["v"] - pivot, axis, axis=1), axis=1).min()
            if radial <= reach and n["hi"][axis] >= lo_ax and n["lo"][axis] <= hi_ax:
                near.append(name)
        entry = dict(pivot=pivot.tolist(), axis="xyz"[axis], endDeg=end, poses=abs(end) + 1, movingMeshes=len(moving),
                     h21PartsInReach=len(near), hits={}, closed=None, tightest=None)
        if near:
            nv = np.concatenate([new[k]["v"] for k in near])
            n_owner = np.concatenate([np.full(len(new[k]["v"]), j) for j, k in enumerate(near)])
            offset, tris = 0, []
            for k in near:
                tris.append(new[k]["t"] + offset)
                offset += len(new[k]["v"])
            fixed = tree(nv, np.concatenate(tris))
            best = (1e9, None)
            for ang in range(abs(end) + 1):
                rot = rotation(axis, math.copysign(ang, end))
                moved = (mv - pivot) @ rot.T + pivot
                if tree(moved, leaf_tris).overlap(fixed):
                    entry["hits"][str(ang)] = True
                d1, k1 = nearest(fixed, moved)
                back_pts = (nv - pivot) @ rot + pivot                  # H21 vertices taken into the leaf's own frame
                d2, k2 = nearest(leaf, back_pts)
                if d1 <= d2:
                    hit = fixed.find_nearest(Vector(moved[k1]))
                    where = dict(leafPart=moving[owner[k1]][0], at=[round(float(c), 2) for c in moved[k1]])
                    tri_owner = None
                    if hit[2] is not None:
                        count = 0
                        for k in near:
                            count += len(new[k]["t"])
                            if hit[2] < count:
                                tri_owner = k
                                break
                    where["h21Part"] = tri_owner
                    gap = d1
                else:
                    where = dict(h21Part=near[n_owner[k2]], at=[round(float(c), 2) for c in nv[k2]], leafPart=None)
                    hit = leaf.find_nearest(Vector(back_pts[k2]))
                    if hit[2] is not None:
                        count = 0
                        for key, o in moving:
                            count += len(o["t"])
                            if hit[2] < count:
                                where["leafPart"] = key
                                break
                    gap = d2
                record = dict(gapCm=round(float(gap), 3), atDeg=ang, **where)
                if ang == 0:
                    entry["closed"] = record
                if gap < best[0]:
                    best = (gap, record)
            entry["tightest"] = best[1]
            # closed pose, per kind of H21 part: the gap the leaf keeps to each of them
            table = {}
            for k in near:
                n = new[k]
                box = ((mv > n["lo"] - 3.0) & (mv < n["hi"] + 3.0)).all(axis=1)
                gap = min(nearest(tree(n["v"], n["t"]), mv[box], 3.0)[0] if box.any() else 3.0, nearest(leaf, n["v"], 3.0)[0])
                label = k.split(" | ")[-1].split(".")[0]
                table[label] = round(min(table.get(label, 3.0), float(gap)), 3)
            entry["closedGapByPartCm"] = {k: (v if v < 3.0 else ">3") for k, v in sorted(table.items(), key=lambda kv: kv[1])}
            if entry["hits"]:
                fails.append(f"{door}: overlap with H21 at {sorted(map(int, entry['hits']))[:6]} deg")
            if best[0] < MIN_SWEEP_GAP:
                fails.append(f"{door}: smallest gap {best[0]:.3f} below {MIN_SWEEP_GAP}")
        sweeps[door] = entry
    result["sweeps"] = sweeps
    result["sweepNote"] = ("all H21 parts are stationary; the moving side is every baseline object of the door's zone plus the client leaf "
                           "(part_00171 oven, part_01335 cold). Baseline against baseline is the lab's own sweep.json (0 hits) and is not repeated.")

    # ---- 4. slides and dials -------------------------------------------------------------------------------------------
    liner = new["H21 | Oven liner | liner return"]
    inner = dict(x=[-101.7 - 60.16 / 2 + .45, -101.7 + 60.16 / 2 - .45], z=[46.94 - 41.44 / 2 + .45, 46.94 + 41.44 / 2 - .45])
    drawn = {}
    for label in ("shelf wire", "selvedge", "rack bridge", "deep drawn drip pan", "slide flange"):
        parts = [o for k, o in old.items() if o["zone"] == "Oven liner" and k.split(" | ")[-1].split(".")[0] == label]
        lo, hi = np.min([o["lo"] for o in parts], axis=0), np.max([o["hi"] for o in parts], axis=0)
        drawn[label] = round(float(min(lo[0] - inner["x"][0], inner["x"][1] - hi[0], lo[2] - inner["z"][0], inner["z"][1] - hi[2])), 3)
    result["ovenDraw"] = dict(linerReturnClearOpening=inner, marginCm=drawn,
                              note="rack, pan and their runners drawn straight out along +Y pass inside the liner return by these margins; "
                                   "the baseline does not animate them")
    if min(drawn.values()) < 0.3:
        fails.append("oven rack does not pass the liner return")
    dials = {}
    for x, zone in ((-119.0, "Mode dial"), (-84.4, "Heat dial")):
        sleeve = [n for k, n in new.items() if k.split(" | ")[-1].startswith("dial shaft sleeve") and abs(n["v"][:, 0].mean() - x) < 1][0]
        knob = [o for o in old.values() if o["zone"] == zone]
        gap = min(nearest(tree(o["v"], o["t"]), sleeve["v"])[0] for o in knob)
        back_gap = min(float(o["lo"][1]) for o in knob) - float(sleeve["hi"][1])
        dials[zone] = dict(nearestCm=round(float(gap), 3), axialGapBehindKnobCm=round(back_gap, 3),
                           note="sleeve is a body of revolution on the dial axis, so the gap is the same at every dial position")
        if gap < 0.05:
            fails.append(f"{zone}: sleeve touches the turning dial")
    result["dials"] = dials

    # ---- service room in the sink locker (measured, nothing added) ------------------------------------------------------
    def bounds(zone, label):
        parts = [o for k, o in old.items() if o["zone"] == zone and k.split(" | ")[-1].split(".")[0] == label]
        return np.min([o["lo"] for o in parts], axis=0), np.max([o["hi"] for o in parts], axis=0)

    wheel, basket, trap = bounds("Locker pipework", "valve wheel"), bounds("Locker pipework", "removable basket"), bounds("Locker pipework", "P trap")
    result["serviceRoom"] = dict(
        handDepthValveWheelsToBasketCm=round(float(basket[0][1] - wheel[1][1]), 2),
        valveWheelsAboveBasketRimCm=round(float(wheel[0][2] - basket[1][2]), 2),
        trapBendAboveBasketRimCm=round(float(trap[0][2] - basket[1][2]), 2),
        openingCm=dict(width=round(8.6 + 64.75, 2), height=round(89.12 - 21.41, 2)),
        note="measured on the baseline; H21 adds four hinge screws on the separator face and nothing else in the locker")

    result["triangles"] = change["triangles"]
    result["zones"] = change["zones"]
    result["fails"] = fails
    (package / "check.json").write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    for key in ("inventory", "integrity", "testedAgainst", "static", "ovenDraw", "dials", "serviceRoom", "triangles"):
        print(key, json.dumps(result[key], ensure_ascii=False))
    for door, entry in sweeps.items():
        print("sweep", door, json.dumps({k: entry[k] for k in ("poses", "movingMeshes", "h21PartsInReach", "hits", "closed", "tightest", "closedGapByPartCm") if k in entry}, ensure_ascii=False))
    print("H21 CHECK PASSED" if not fails else "H21 CHECK FAILED " + json.dumps(fails, ensure_ascii=False))


if __name__ == "__main__":
    main()
