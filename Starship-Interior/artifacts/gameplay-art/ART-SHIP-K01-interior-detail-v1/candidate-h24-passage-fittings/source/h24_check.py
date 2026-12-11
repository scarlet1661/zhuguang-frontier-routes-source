"""Independent check of K01-HAB-H24-passage.blend against the baseline survey in context/.

blender --python h24_check.py -- <package dir>

1. inventory and emit-convention integrity of the library (every shell closed, outward, positive volume)
2. static interference of every H24 object with: every row the baseline added, every ship part kept in the baseline
   file, every client readback part the baseline keeps (the readback stands for a part where both exist), and every
   other H24 object. H24 parts are seated on existing faces, so the H24 mesh is shrunk 0.006 cm along its normals
   first: a seated contact disappears, anything deeper is reported as a crossing
3. door openings, leaf travel and the baseline's keep-out objects: no H24 object inside
4. per object: what its row says it is seated on, with the measured gap (vertices of each side against the surface
   of the other, an upper bound of the true gap), the nearest other existing surface and the nearest other H24 object
Writes check.json and prints H24 CHECK PASSED or the failures.
"""
import hashlib
import json
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

UV = {"Satin1033": "Turned steel", "Anodic1036": "Surface"}
SHRINK = 0.006
NEAR = 3.0                                     # gaps are searched up to this distance; larger ones are reported as NEAR
ZONES = {
    "flight deck door, clear opening": ([400.2, -90.0, 0.0], [457.8, 90.0, 228.8]),
    "flight deck door, leaf travel": ([415.4, -200.0, 0.0], [440.8, 200.0, 250.0]),
    "hold door, clear opening": ([-212.9, -89.0, 5.0], [-187.1, 89.0, 250.0]),
    "hold door, leaf pockets in the bulkhead": ([-209.0, -200.0, 0.0], [-191.0, 200.0, 250.0]),
}


def digest(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def tree(verts, tris):
    return BVHTree.FromPolygons(np.asarray(verts, dtype=float).tolist(), np.asarray(tris).tolist(), all_triangles=True)


def nearest(bvh, points, limit):
    best = limit
    for p in points:
        hit = bvh.find_nearest(Vector(p), best)
        if hit[0] is not None and hit[3] < best:
            best = hit[3]
    return best


def gap(a, b, limit=NEAR):
    if (a["lo"] - limit > b["hi"]).any() or (b["lo"] - limit > a["hi"]).any():
        return limit
    for m in (a, b):
        if "tree" not in m:
            m["tree"] = tree(m["v"], m["t"])
    d = nearest(b["tree"], a["v"], limit)
    return min(d, nearest(a["tree"], b["v"], d))


def main():
    package = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    library = package / "K01-HAB-H24-passage.blend"
    change = json.loads((package / "changes-h24.json").read_text(encoding="utf8"))
    base = json.loads((package / "context/baseline.json").read_text(encoding="utf8"))
    back = json.loads((package / "context/readback.json").read_text(encoding="utf8"))
    fails = []
    result = dict(ticket=change["ticket"], library=library.name, librarySHA256=digest(library))
    if result["librarySHA256"] != change["librarySHA256"]:
        fails.append("changes-h24.json was written for another library")
    if base["sourceSHA256"] != change["baseline"]["modelSHA256"]:
        fails.append("context and changes name different baselines")
    if change["delete"]:
        fails.append("delete list is not empty")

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
    unknown = sorted(set(inventory["materials"]) - set(base["materials"]))
    result["finishesNotInBaselineFile"] = unknown
    if unknown:
        fails.append(f"unknown finish {unknown}")
    if set(inventory["objects"]) & {r["object"] for r in base["objects"]}:
        fails.append("an H24 object name already exists in the baseline")

    rows = {r["object"]: r for r in change["changes"]}
    new, bad = {}, []
    for obj in dst.objects:
        mesh = obj.data
        row = rows[obj.name]
        co = np.array([tuple(v.co) for v in mesh.vertices]) * [1, -1, 1]
        mesh.calc_loop_triangles()
        tris = np.array([t.vertices[:] for t in mesh.loop_triangles])
        edges, parent = {}, list(range(len(co)))

        def find(a):
            while parent[a] != a:
                parent[a] = parent[parent[a]]
                a = parent[a]
            return a
        for poly in mesh.polygons:
            for a, b in poly.edge_keys:
                edges[(a, b)] = edges.get((a, b), 0) + 1
                parent[find(a)] = find(b)
        a, b, c = (co[tris[:, k]] for k in range(3))
        signed = np.einsum("ij,ij->i", a, np.cross(b, c)) / -6          # y was flipped back: handedness too
        root = np.array([find(i) for i in tris[:, 0].tolist()])
        volumes = [float(signed[root == r].sum()) for r in sorted(set(root.tolist()))]
        normals = np.array([tuple(v.normal) for v in mesh.vertices]) * [1, -1, 1]
        problems = []
        if any(n != 2 for n in edges.values()):
            problems.append("not manifold")
        if min(volumes) <= 0:
            problems.append(f"shell volume {min(volumes)}")
        if len(volumes) != row["shells"]:
            problems.append(f"{len(volumes)} shells, row says {row['shells']}")
        if not np.allclose(np.array(obj.matrix_world), np.eye(4), atol=1e-7):
            problems.append("transform")
        if [m.name for m in mesh.materials] != [row["finish"]]:
            problems.append("material")
        if [l.name for l in mesh.uv_layers] != ([UV[row["finish"]]] if row["finish"] in UV else []) or row["uvLayer"] != UV.get(row["finish"]):
            problems.append(f"uv layers {[l.name for l in mesh.uv_layers]}")
        if len(tris) != row["triangles"] or not np.allclose(co.min(0), row["boundsMin"], atol=2e-4) or not np.allclose(co.max(0), row["boundsMax"], atol=2e-4):
            problems.append("row does not describe the mesh")
        if obj.name.split(" | ")[:2] != ["H24", row["zone"]] or row["action"] != "add":
            problems.append("name, zone or action")
        if problems:
            bad.append((obj.name, problems))
        new[obj.name] = dict(v=co, t=tris, shrunk=co - SHRINK * normals, lo=co.min(0), hi=co.max(0), volumes=volumes, finish=row["finish"], zone=row["zone"])
    result["integrity"] = dict(objects=len(new), shells=sum(len(n["volumes"]) for n in new.values()), problems=bad,
                               smallestShellVolumeCm3=round(min(min(n["volumes"]) for n in new.values()), 6),
                               trianglesByFinish={f: int(sum(len(n["t"]) for n in new.values() if n["finish"] == f)) for f in sorted({n["finish"] for n in new.values()})},
                               objectsByZone={z: sum(1 for n in new.values() if n["zone"] == z) for z in sorted({n["zone"] for n in new.values()})},
                               uvRule="Satin1033 'Turned steel', Anodic1036 'Surface' (the baseline formulas); mat_0233, mat_0238, Frost1037 none, as the baseline rows of those finishes")
    fails += [f"{name}: {p}" for name, p in bad]

    # ---- the surroundings ------------------------------------------------------------------------------------------
    arrays = np.load(package / "context/baseline.npz")
    readback = np.load(package / "context/readback.npz")
    old, keep_out, counts = {}, {}, dict(baselineRows=0, shipPartsFromBaselineFile=0, clientReadbackParts=0, shipPartsStoodInForByReadback=0, labels=0)
    live = {k for k, p in back["parts"].items() if not p["retired"]}
    for ident in live:
        v, t = readback[ident + "_v"].astype(float), readback[ident + "_t"]
        old[ident] = dict(v=v, t=t, lo=v.min(0), hi=v.max(0))
        counts["clientReadbackParts"] += 1
    for row in base["objects"]:
        v = arrays[row["key"] + "_v"].astype(float)
        entry = dict(v=v, t=arrays[row["key"] + "_t"], lo=v.min(0), hi=v.max(0))
        name = row["object"]
        if name.startswith("keep-out"):
            keep_out[name] = entry
        elif row["inChanges"]:
            old[name] = entry
            counts["baselineRows"] += 1
        else:
            ident = re.match(r"(?:text_)?(w?part_\d+)", name)
            key = name.split(" | ")[0]
            if ident and ident.group(1) in live and not name.startswith("text_"):
                counts["shipPartsStoodInForByReadback"] += 1
                continue
            if name.startswith("text_"):
                counts["labels"] += 1
            else:
                counts["shipPartsFromBaselineFile"] += 1
            old[key if key not in old else name] = entry
    result["testedAgainst"] = dict(counts, h24Objects=len(new), keepOutObjects=len(keep_out), box=base["box"])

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
            hits = mine.overlap(o["tree"])
            if hits:
                crossings.append(dict(h24=name, other=other, trianglePairs=len(hits)))
        for other in names[i + 1:]:
            o = new[other]
            if (n["hi"] < o["lo"]).any() or (n["lo"] > o["hi"]).any():
                continue
            pairs += 1
            hits = mine.overlap(tree(o["shrunk"], o["t"]))
            if hits:
                crossings.append(dict(h24=name, other=other, trianglePairs=len(hits)))
    result["static"] = dict(method=f"H24 mesh shrunk {SHRINK} cm along vertex normals, triangle overlap", boxPairsTested=pairs, crossings=crossings)
    if crossings:
        fails.append(f"{len(crossings)} static crossings")

    # ---- 3. doors and keep-outs --------------------------------------------------------------------------------------
    zones = {}
    for label, (lo, hi) in ZONES.items():
        lo, hi = np.array(lo), np.array(hi)
        inside = [k for k, n in new.items() if not ((n["hi"] <= lo).any() or (n["lo"] >= hi).any())]
        zones[label] = dict(box=[lo.tolist(), hi.tolist()], h24ObjectsInside=inside)
        if inside:
            fails.append(f"H24 object in {label}: {inside}")
    for label, k in keep_out.items():
        inside = [m for m, n in new.items() if not ((n["hi"] < k["lo"]).any() or (n["lo"] > k["hi"]).any())]
        zones[label] = dict(box=[np.round(k["lo"], 2).tolist(), np.round(k["hi"], 2).tolist()], h24ObjectsInside=inside)
        if inside:
            fails.append(f"H24 object in {label}: {inside}")
    result["doorsAndKeepOuts"] = {k: v for k, v in zones.items() if not k.startswith("keep-out") or v["h24ObjectsInside"]}
    result["doorsAndKeepOuts"]["keepOutObjectsTested"] = len(keep_out)
    foot = [n for k, n in new.items() if n["zone"] == "Door foot"]
    fwd = [n for n in foot if n["lo"][0] > 0]
    aft = [n for n in foot if n["lo"][0] < 0]
    result["doorClearWidth"] = {
        "flight deck door": dict(clearHalfWidthCm=90.0, innermostH24AbsY=round(float(min(np.abs(n["v"][:, 1]).min() for n in fwd)), 3), foremostH24X=round(float(max(n["hi"][0] for n in fwd)), 3), leafNearFaceX=422.0),
        "hold door": dict(clearHalfWidthCm=89.0, innermostH24AbsY=round(float(min(np.abs(n["v"][:, 1]).min() for n in aft)), 3), aftmostH24X=round(float(min(n["lo"][0] for n in aft)), 3), bulkheadLiningFaceX=-190.8)}
    over = [n for n in new.values() if n["lo"][2] > 200]
    aisle = [n for n in over if n["hi"][0] < 400 and n["lo"][0] > -185]
    result["headroom"] = dict(lowestOverheadH24Z=round(float(min(n["lo"][2] for n in over)), 3), lowestH24OverTheDeckZ=round(float(min(n["lo"][2] for n in aisle)), 3), deckTopZ=1.72,
                              existingLowestInAisle="H02 grab rail underside Z 247.4",
                              note="lowest of all is the cornice leg, which lies .3 cm proud on the forward bulkhead face; over the deck the lowest are the trough glare frames")

    # ---- 4. seats, contacts and clearances -----------------------------------------------------------------------------
    table = []
    everything = dict(old)
    everything.update(new)
    for name, n in new.items():
        row = rows[name]
        seats = []
        for target, limit in row["rests"]:
            if target not in everything:
                fails.append(f"{name}: seat {target} is not in the survey")
                continue
            d = gap(n, everything[target])
            seats.append(dict(on=target, gapCm=round(d, 4), limitCm=limit))
            if d > limit:
                fails.append(f"{name} is not seated on {target}: {d:.4f}")
        claimed = {t for t, _ in row["rests"]}
        others = [(gap(n, o), k) for k, o in old.items() if k not in claimed and not ((n["lo"] - NEAR > o["hi"]).any() or (o["lo"] - NEAR > n["hi"]).any())]
        mine = [(gap(n, o), k.split(" | ", 1)[1]) for k, o in new.items() if k != name and k not in claimed and not ((n["lo"] - NEAR > o["hi"]).any() or (o["lo"] - NEAR > n["hi"]).any())]
        best_old = min(others, default=(NEAR, None))
        best_new = min(mine, default=(NEAR, None))
        touching = sorted(k for d, k in others if d < .011)
        table.append(dict(object=name.split(" | ", 1)[1], seats=seats, alsoTouching=touching, nearestOtherExisting=best_old[1], gapToItCm=round(best_old[0], 4),
                          nearestOtherH24=best_new[1], gapToH24Cm=round(best_new[0], 4), lowestZ=round(float(n["lo"][2]), 4), highestZ=round(float(n["hi"][2]), 4)))
    result["contacts"] = table
    result["contactNote"] = (f"gaps are vertex-to-surface, both ways: an upper bound of the true gap; {NEAR} means {NEAR} cm or more. 'seats' are the surfaces the row "
                             "names; 'alsoTouching' lists every other existing object within .011 cm: a touching face that is not a crossing (see static)")
    result["triangles"] = change["triangles"]
    result["fails"] = fails
    (package / "check.json").write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    for key in ("inventory", "integrity", "testedAgainst", "static", "doorsAndKeepOuts", "doorClearWidth", "headroom", "triangles"):
        print(key, json.dumps(result[key], ensure_ascii=False))
    for entry in table:
        print("contact", json.dumps(entry, ensure_ascii=False))
    print("H24 CHECK PASSED" if not fails else "H24 CHECK FAILED\n" + "\n".join(fails))


if __name__ == "__main__":
    main()
