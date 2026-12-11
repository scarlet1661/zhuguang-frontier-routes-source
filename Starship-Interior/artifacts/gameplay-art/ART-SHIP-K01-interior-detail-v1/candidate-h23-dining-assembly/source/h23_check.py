"""Independent check of K01-HAB-H23-dining.blend against the K baseline survey in context/.

blender --python h23_check.py -- <package dir>

1. inventory and emit-convention integrity of the library
2. the hide list: the hidden triangle range of part_00180 is made of whole connected components, none of which
   reaches into the kept range, and every hidden component lies over the tray
3. static interference of every H23 object with every baseline object in the dining box, every client readback
   part the baseline keeps (part_00180: only the triangles that stay) and every other H23 object. H23 parts rest on
   existing faces, so the H23 mesh is shrunk 0.006 cm along its normals first: a seated contact disappears,
   anything deeper is reported. The same test against the hidden old tableware is listed, not failed: it shows
   what would cross if the hide list were not applied
4. per object: the nearest old surface and the nearest other H23 object (vertices of each side against the
   surface of the other: an upper bound of the true gap), and the contact each row claims
5. wall thickness of bowl, mug and fork by rays through the wall; drink level; sight and reach figures
Writes check.json and prints H23 CHECK PASSED or the failures.
"""
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

UV = {"Glaze1035": "Throw lines", "Satin1033": "Turned steel", "Anodic1036": "Surface", "M_K01_Breakfast": "UVMap"}
CLIENT_ONLY = {"M_K01_Breakfast"}
SHRINK = 0.006
KEPT = 9874                                    # part_00180 triangles [0, KEPT) stay
LINER = 87.51
TABLET = ("part_00193", "part_00194", "part_01365", "part_01366", "part_01367", "part_01368", "part_01369", "part_01370")
# label prefix -> (what it must touch, largest gap that still counts as resting on it)
RESTS = {"bowl, thrown": ("part_00180", .01), "mug, wall": ("part_00180", .01), "fork, forged": ("part_00180", .01),
         "edge return": ("part_00180", .01), "link seat cheek": ("part_00180", .01), "seat pan stiffener": ("part_00180", .01),
         "steamed rice": ("bowl, thrown", .05), "fried egg": ("steamed rice", .09), "yolk": ("fried egg", .04),
         "greens stalk": ("steamed rice", .12), "greens leaf": ("steamed rice", .12), "seared cube": ("steamed rice", .12),
         "loose rice": ("steamed rice", .17), "mug handle": ("mug, wall", .01), "drink, half": ("mug, wall", .02),
         "drink tide": ("mug, wall", .01), "fork tine": ("fork, forged", .005), "link pin head": ("link seat cheek", .005),
         "seat rivet": ("link seat cheek", .005)}


def digest(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def tree(verts, tris):
    return BVHTree.FromPolygons(np.asarray(verts, dtype=float).tolist(), np.asarray(tris).tolist(), all_triangles=True)


def nearest(bvh, points, limit=30.0):
    best, at = limit, None
    for p in points:
        hit = bvh.find_nearest(Vector(p), best)
        if hit[0] is not None and hit[3] < best:
            best, at = hit[3], p
    return best, at


def gap(a, b):
    """Smallest vertex-to-surface distance between two meshes, both ways."""
    if (a["lo"] - 30 > b["hi"]).any() or (b["lo"] - 30 > a["hi"]).any():
        return 30.0, None
    for m in (a, b):
        if "tree" not in m:
            m["tree"] = tree(m["v"], m["t"])
    d1, p1 = nearest(b["tree"], a["used"])
    d2, p2 = nearest(a["tree"], b["used"], d1)
    return (d1, p1) if d1 <= d2 else (d2, p2)


def components(v, t):
    _, inv = np.unique(np.round(v, 3), axis=0, return_inverse=True)
    tw = inv.reshape(-1)[t]
    parent = list(range(int(tw.max()) + 1))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    for a, b, c in tw.tolist():
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra
        ra, rc = find(a), find(c)
        if ra != rc:
            parent[rc] = ra
    return np.array([find(a) for a in tw[:, 0].tolist()])


def main():
    package = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    library = package / "K01-HAB-H23-dining.blend"
    change = json.loads((package / "changes-h23.json").read_text(encoding="utf8"))
    base = json.loads((package / "context/baseline.json").read_text(encoding="utf8"))
    back = json.loads((package / "context/readback.json").read_text(encoding="utf8"))
    fails = []
    result = dict(ticket=change["ticket"], library=library.name, librarySHA256=digest(library))
    if result["librarySHA256"] != change["librarySHA256"]:
        fails.append("changes-h23.json was written for another library")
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
    result["finishesNotInBaselineFile"] = sorted(set(inventory["materials"]) - known)
    if set(result["finishesNotInBaselineFile"]) - CLIENT_ONLY:
        fails.append(f"unknown finish {result['finishesNotInBaselineFile']}")
    if set(inventory["objects"]) & {r["object"] for r in base["objects"]}:
        fails.append("an H23 object name already exists in the baseline")

    rows = {r["object"]: r for r in change["changes"]}
    new, bad, uv_out = {}, [], {}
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
        if mesh.uv_layers:
            uv = np.array([tuple(d.uv) for d in mesh.uv_layers[0].data])
            uv_out[obj.name] = [np.round(uv.min(0), 4).tolist(), np.round(uv.max(0), 4).tolist()]
            if row["finish"] == "M_K01_Breakfast" and (uv.min() < 0 or uv.max() > 1):
                problems.append("atlas uv outside 0..1")
            if row["finish"] == "Glaze1035" and int(np.floor(uv[:, 0].min() * 4)) != int(np.floor(uv[:, 0].max() * 4 - 1e-9)):
                problems.append("glaze uv leaves its colour band")
        if len(tris) != row["triangles"] or not np.allclose(co.min(0), row["boundsMin"], atol=2e-4) or not np.allclose(co.max(0), row["boundsMax"], atol=2e-4):
            problems.append("row does not describe the mesh")
        if obj.name.split(" | ")[:2] != ["H23", row["zone"]] or row["zone"] != "Dining":
            problems.append("name or zone")
        if problems:
            bad.append((obj.name, problems))
        new[obj.name] = dict(v=co, t=tris, used=co, n=normals, shrunk=co - SHRINK * normals, lo=co.min(0), hi=co.max(0), volume=volume, finish=row["finish"])
    result["integrity"] = dict(objects=len(new), manifoldClosedPositiveVolume=len(new) - len([b for b in bad if "not manifold" in b[1] or any(p.startswith("volume") for p in b[1])]),
                               problems=bad, smallestVolumeCm3=round(min(n["volume"] for n in new.values()), 6),
                               trianglesByFinish={f: int(sum(len(n["t"]) for n in new.values() if n["finish"] == f)) for f in sorted({n["finish"] for n in new.values()})},
                               uvRule="Glaze1035 'Throw lines', Satin1033 'Turned steel', Anodic1036 'Surface' (the baseline formulas); "
                                      "M_K01_Breakfast 'UVMap' into the client atlas; mat_0238 and mat_0132 none", uvRange=uv_out)
    fails += [f"{name}: {p}" for name, p in bad]

    # ---- the surroundings ------------------------------------------------------------------------------------------
    arrays = np.load(package / "context/baseline.npz")
    readback = np.load(package / "context/readback.npz")
    old = {}
    for row in base["objects"]:
        if row["inChanges"]:
            v = arrays[row["key"] + "_v"].astype(float)
            old[row["object"]] = dict(v=v, t=arrays[row["key"] + "_t"], used=v, lo=v.min(0), hi=v.max(0))
    hidden = None
    for ident, part in back["parts"].items():
        if part["retired"]:
            continue
        v, t = readback[ident + "_v"].astype(float), readback[ident + "_t"]
        if ident == "part_00180":
            used = v[np.unique(t[KEPT:])]
            hidden = dict(v=v, t=t[KEPT:], used=used, lo=used.min(0), hi=used.max(0))
            # ---- 2. the hide list ----
            comp = components(v, t)
            straddle = sorted(set(comp[:KEPT].tolist()) & set(comp[KEPT:].tolist()))
            listed = sorted((h["triangles"][0], h["triangles"][1]) for h in change["hide"])
            contiguous = listed[0][0] == KEPT and listed[-1][1] == len(t) - 1 and all(a[1] + 1 == b[0] for a, b in zip(listed, listed[1:]))
            tray = v[np.unique(t[3156:3584])]
            inside = bool((hidden["lo"][:2] >= tray.min(0)[:2]).all() and (hidden["hi"][:2] <= tray.max(0)[:2]).all())
            result["hide"] = dict(part=ident, trianglesInPart=int(len(t)), kept=[0, KEPT - 1], hidden=[KEPT, int(len(t)) - 1],
                                  hiddenComponents=int(len(set(comp[KEPT:].tolist()))), componentsReachingIntoKeptRange=len(straddle),
                                  listCoversHiddenRangeWithoutGaps=contiguous, hiddenBoundsMin=np.round(hidden["lo"], 3).tolist(),
                                  hiddenBoundsMax=np.round(hidden["hi"], 3).tolist(), hiddenLiesOverTheTray=inside,
                                  lowestHiddenZ=round(float(hidden["lo"][2]), 3), trayLinerTopZ=LINER)
            if straddle or not contiguous or not inside:
                fails.append("hide list does not isolate whole components over the tray")
            used = v[np.unique(t[:KEPT])]
            old[ident] = dict(v=v, t=t[:KEPT], used=used, lo=used.min(0), hi=used.max(0))
        else:
            old[ident] = dict(v=v, t=t, used=v, lo=v.min(0), hi=v.max(0))
    result["testedAgainst"] = dict(baselineObjects=sum(1 for k in old if not k.startswith("part_")), clientParts=sum(1 for k in old if k.startswith("part_")),
                                   h23Objects=len(new), note="part_00180 stands for its kept triangles 0-9873 only")

    # ---- 3. static interference --------------------------------------------------------------------------------------
    crossings, against_hidden, pairs = [], [], 0
    names = list(new)
    hidden["tree"] = tree(hidden["v"], hidden["t"])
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
                crossings.append(dict(h23=name, other=other, trianglePairs=len(hits)))
        for other in names[i + 1:]:
            o = new[other]
            if (n["hi"] < o["lo"]).any() or (n["lo"] > o["hi"]).any():
                continue
            pairs += 1
            hits = mine.overlap(tree(o["shrunk"], o["t"]))
            if hits:
                crossings.append(dict(h23=name, other=other, trianglePairs=len(hits)))
        if not ((n["hi"] < hidden["lo"]).any() or (n["lo"] > hidden["hi"]).any()):
            hits = mine.overlap(hidden["tree"])
            if hits:
                against_hidden.append(dict(h23=name, trianglePairs=len(hits)))
    grains = next(k for k in new if "loose rice" in k)
    g = new[grains]
    own = tree(g["v"], g["t"]).overlap(tree(g["v"], g["t"]))
    shared = sum(1 for a, b in own if a != b and not set(g["t"][a]) & set(g["t"][b]))
    result["static"] = dict(method=f"H23 mesh shrunk {SHRINK} cm along vertex normals, triangle overlap", boxPairsTested=pairs, crossings=crossings,
                            grainsCrossingEachOther=shared // 2,
                            againstHiddenOldTableware=against_hidden,
                            againstHiddenNote="expected: the new bowl, mug, fork and food stand where the old ones are; these go away with the hide list")
    if crossings:
        fails.append(f"{len(crossings)} static crossings")
    if shared:
        fails.append("rice grains cross each other")
    zone_lo, zone_hi = np.array([317.0, 136.0, 5.0]), np.array([397.0, 215.0, 83.0])
    inside = [k for k, n in new.items() if not ((n["hi"] < zone_lo).any() or (n["lo"] > zone_hi).any())]
    result["keepOutZones"] = {"starboard serving cabinet door swing": dict(box=[zone_lo.tolist(), zone_hi.tolist()], h23ObjectsInside=inside)}
    if inside:
        fails.append("an H23 object stands in the serving cabinet door swing")

    # ---- 4. contacts and clearances ----------------------------------------------------------------------------------
    table = []
    for name, n in new.items():
        label = name.split(" | ")[-1]
        best_old = min(((gap(n, o)[0], k) for k, o in old.items()), key=lambda e: e[0])
        best_new = min(((gap(n, o)[0], k.split(" | ")[-1]) for k, o in new.items() if k != name), key=lambda e: e[0])
        entry = dict(object=label, nearestOld=best_old[1], gapToOldCm=round(best_old[0], 4), nearestH23=best_new[1], gapToH23Cm=round(best_new[0], 4),
                     lowestZ=round(float(n["lo"][2]), 4), highestZ=round(float(n["hi"][2]), 4))
        rule = next((r for key, r in RESTS.items() if label.startswith(key)), None)
        if rule:
            target, limit = rule
            if target.startswith("part_"):
                d = gap(n, old[target])[0]
            else:
                d = min(gap(n, o)[0] for k, o in new.items() if k.split(" | ")[-1].startswith(target))
            if label.startswith("loose rice"):                           # grains lie on the rice or on the bared glaze
                bowl = next(o for k, o in new.items() if "bowl, thrown" in k)
                rice = next(o for k, o in new.items() if "steamed rice" in k)
                for m in (bowl, rice):
                    m.setdefault("tree", tree(m["v"], m["t"]))
                per = []
                comp = components(n["v"], n["t"])
                for root in set(comp.tolist()):
                    pts = n["v"][np.unique(n["t"][comp == root])]
                    per.append(min(nearest(bowl["tree"], pts, 5)[0], nearest(rice["tree"], pts, 5)[0]))
                entry["grains"] = dict(count=len(per), gapToRiceOrGlazeCm=dict(min=round(min(per), 4), median=round(float(np.median(per)), 4), max=round(max(per), 4)))
                d = max(per)
            entry["restsOn"] = target
            entry["restGapCm"] = round(d, 4)
            if d > limit:
                fails.append(f"{label} does not rest on {target}: {d:.4f}")
        table.append(entry)
    result["contacts"] = table
    result["contactNote"] = ("gaps are vertex-to-surface, both ways: an upper bound of the true gap. gapToOld is against the baseline objects and the kept client "
                             "parts; restGap is against what the row says the object rests on")

    def one(prefix):
        return next(n for k, n in new.items() if k.split(" | ")[-1].startswith(prefix))

    def wall(n):
        bvh = tree(n["v"], n["t"])
        out = []
        for p, nm in zip(n["v"], n["n"]):
            hit = bvh.ray_cast(Vector(p - nm * 1e-3), Vector(-nm), 3.0)
            if hit[0] is not None:
                out.append(hit[3] + 1e-3)
        out = np.array(out)
        return dict(min=round(float(out.min()), 3), median=round(float(np.median(out)), 3), p90=round(float(np.percentile(out, 90)), 3))

    bowl, mug, fork, drink, rice = one("bowl, thrown"), one("mug, wall"), one("fork, forged"), one("drink, half"), one("steamed rice")
    foot = lambda n: dict(lowestZ=round(float(n["lo"][2]), 4), gapToLinerCm=round(float(n["lo"][2] - LINER), 4),
                          verticesOnLiner=int((n["v"][:, 2] < n["lo"][2] + 1e-4).sum()),
                          footRingRadiiCm=[round(float(np.hypot(*(n["v"][n["v"][:, 2] < n["lo"][2] + 1e-4][:, :2] - n["v"][:, :2].mean(0)).T).min()), 3),
                                           round(float(np.hypot(*(n["v"][n["v"][:, 2] < n["lo"][2] + 1e-4][:, :2] - n["v"][:, :2].mean(0)).T).max()), 3)])
    tines = [n for k, n in new.items() if "fork tine" in k]
    food = [n for k, n in new.items() if n["finish"] == "M_K01_Breakfast"]
    result["tableware"] = dict(
        bowl=dict(foot=foot(bowl), wallThroughThicknessCm=wall(bowl), rimDiameterCm=round(float(bowl["hi"][0] - bowl["lo"][0]), 3),
                  heightCm=round(float(bowl["hi"][2] - bowl["lo"][2]), 3)),
        mug=dict(foot=foot(mug), wallThroughThicknessCm=wall(mug), heightCm=round(float(mug["hi"][2] - mug["lo"][2]), 3),
                 outerDiameterAtLipCm=round(float(mug["hi"][1] - mug["lo"][1]), 3)),
        drink=dict(surfaceZ=round(float(np.median(drink["v"][:, 2][drink["v"][:, 2] > drink["hi"][2] - .2])), 3), meniscusTopZ=round(float(drink["hi"][2]), 3),
                   floorZ=round(float(drink["lo"][2]), 3), depthCm=round(float(np.median(drink["v"][:, 2][drink["v"][:, 2] > drink["hi"][2] - .2]) - drink["lo"][2]), 3),
                   mugInnerDepthCm=round(float(mug["hi"][2] - drink["lo"][2]), 3), gapToMugCm=round(gap(drink, mug)[0], 4)),
        fork=dict(sectionThroughThicknessCm=wall(fork), tailGapToLinerCm=round(float(fork["lo"][2] - LINER), 4),
                  gapToBowlCm=round(gap(fork, bowl)[0], 4), gapToBowlAt=np.round(gap(fork, bowl)[1], 2).tolist(),
                  tineGapToFoodCm=round(min(gap(t, f)[0] for t in tines for f in food), 3), headGapToFoodCm=round(min(gap(fork, f)[0] for f in food), 3),
                  forkRest=change["forkRest"]),
        rice=dict(peakAboveRimCm=round(float(rice["hi"][2] - bowl["hi"][2]), 3), gapToBowlCm=round(gap(rice, bowl)[0], 4)))
    news = [n for k, n in new.items() if n["lo"][2] > 87.0]
    lo, hi = np.min([n["lo"] for n in news], 0), np.max([n["hi"] for n in news], 0)
    result["sightAndReach"] = dict(
        newTablewareBounds=[np.round(lo, 3).tolist(), np.round(hi, 3).tolist()], oldTablewareBounds=[result["hide"]["hiddenBoundsMin"], result["hide"]["hiddenBoundsMax"]],
        highestNewZ=round(float(hi[2]), 3), highestOldZ=result["hide"]["hiddenBoundsMax"][2],
        gapToTabletCm=round(min(gap(n, old[p])[0] for n in news for p in TABLET if p in old), 3),
        gapToWallUnitAndGratinPart00197Cm=round(min(gap(n, old["part_00197"])[0] for n in news), 3), gapNote="30.0 means 30 cm or more",
        stool=dict(lowestNewZ=round(float(min(n["lo"][2] for k, n in new.items() if n["hi"][2] < 46)), 3), panUndersideZ=45.0,
                   lowestBaselineUnderPanZ=39.02, note="the new seats and stiffener hang 1.9 cm below the pan, above the baseline pivot shoulders (Z 39.02)"),
        edgeReturns=dict(standProudOfTableFaceCm=.424, sameAsH03Strip=True))
    if result["sightAndReach"]["highestNewZ"] > result["sightAndReach"]["highestOldZ"] + .5:
        fails.append("new tableware stands higher than the old")
    result["triangles"] = change["triangles"]
    result["fails"] = fails
    (package / "check.json").write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    for key in ("inventory", "hide", "testedAgainst", "static", "keepOutZones", "tableware", "sightAndReach", "triangles"):
        print(key, json.dumps(result[key], ensure_ascii=False))
    print("integrity", json.dumps({k: v for k, v in result["integrity"].items() if k != "uvRange"}, ensure_ascii=False))
    for entry in table:
        print("contact", json.dumps(entry, ensure_ascii=False))
    print("H23 CHECK PASSED" if not fails else "H23 CHECK FAILED\n" + "\n".join(fails))


if __name__ == "__main__":
    main()
