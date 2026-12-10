"""H01 checks. Run on the saved K01-HAB-H01.blend:  blender K01-HAB-H01.blend --background --python h01_check.py
Reads Starship-Unreal-Lab (manifest, capsule size) without writing there; writes check.json in the package.

* base: 16 named base objects (and then all of them) against the boxes of import-manifest.json; every base
  object and material against the fingerprint taken from K01-HAB-BASE.blend by the build;
* change list equals the H01 collection; finishes are base finishes already used by habitat parts;
* crossings: an edge of one part passing through a face of another by more than 0.02 cm on both sides
  (new against base, new against new); touching a face is not a crossing;
* support: every new part touches (within 0.02 cm) a mounting surface named for it, and reaches a base
  part through such contacts;
* door: travel from the client's mechanism, leaf-borne parts swept with their leaf over 0 / 47.5 / 95 cm;
* walking capsule on the centre line X -280..580, clear width and headroom, before and after;
* deck parts: rise above the deck under them; ceiling lights: sight rays from standing eye points.
"""
import hashlib
import json
import math
import os
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
PKG = HERE.parent
LAB = Path(os.environ.get("K01_LAB", HERE.parents[5] / "Starship-Unreal-Lab"))
sys.path.insert(0, str(HERE))
import ship_source

BUDGET, EPS, STEP_Z = 70000, 0.02, 4.5
SAMPLES = ("Ceiling_n00943", "Soffit_n009431", "Soffit_n00943-1", "Tray_n00962", "Tray_n00946", "BoardingJamb-1",
           "BoardingJamb1", "HabitatMesh_1116", "HabitatMesh_1128", "Wall_n00039_panel_lower", "Grip_n00772",
           "Grip_n00774", "Deck_n00772", "HabitatMesh_0765", "HabitatMesh_0766", "CargoMesh_0941")


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding="utf8"))


def ship(points):
    return np.asarray(points, dtype="f8") * [1, -1, 1]


def world_triangles(obj, offset=(0, 0, 0)):
    """(n, 3, 3) triangles of an object in ship cm."""
    mesh = obj.data
    mesh.calc_loop_triangles()
    co = np.empty(len(mesh.vertices) * 3, dtype="f4")
    mesh.vertices.foreach_get("co", co)
    idx = np.empty(len(mesh.loop_triangles) * 3, dtype="i4")
    mesh.loop_triangles.foreach_get("vertices", idx)
    m = np.array(obj.matrix_world)
    pts = co.reshape(-1, 3).astype("f8") @ m[:3, :3].T + m[:3, 3]
    return ship(pts)[idx].reshape(-1, 3, 3) + np.asarray(offset, dtype="f8")


def tree_of(tris):
    return BVHTree.FromPolygons([Vector(p) for p in tris.reshape(-1, 3)],
                                [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(tris))], all_triangles=True)


def bounds(tris):
    p = tris.reshape(-1, 3)
    return np.array([p.min(0), p.max(0)])


def apart(a, b):
    return float(np.max(np.maximum(a[0] - b[1], b[0] - a[1])))


def edges(tris, box=None):
    """Unique edges of the triangles (those touching `box` when given)."""
    if box is not None:
        keep = np.all(tris.max(1) >= box[0] - EPS, axis=1) & np.all(tris.min(1) <= box[1] + EPS, axis=1)
        tris = tris[keep]
    seen = {}
    for t in tris:
        for i in range(3):
            a, b = tuple(np.round(t[i], 4)), tuple(np.round(t[(i + 1) % 3], 4))
            if a != b:
                seen[(a, b) if a < b else (b, a)] = True
    return list(seen)


def crossings(edge_list, tree, normals):
    """Edges that pass through a face of the tree with both ends more than EPS off that face."""
    count = 0
    for a, b in edge_list:
        a, b = Vector(a), Vector(b)
        d = b - a
        length = d.length
        if length < 1e-6:
            continue
        d /= length
        origin, done = a, 0.0
        for _ in range(12):
            p, _, index, dist = tree.ray_cast(origin, d, length - done)
            if p is None:
                break
            n = normals[index]
            da, db = (a - p).dot(n), (b - p).dot(n)
            if da * db < 0 and min(abs(da), abs(db)) > EPS:
                # really through, not sliding along the surface: a little before and a little after the hit
                # the edge must be off the other part's surface (an edge lying in a face stays at distance 0)
                step = min(4 * EPS / max(abs(d.dot(n)), 1e-3), 2.0)
                off = [tree.find_nearest(p + d * s, 1.0) for s in (-step, step)]
                if all(q[0] is None or q[3] > EPS for q in off):
                    count += 1
                    break
            done += dist + 0.01
            if done >= length:
                break
            origin = a + d * done
    return count


def face_normals(tris):
    n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    size = np.linalg.norm(n, axis=1, keepdims=True)
    size[size == 0] = 1
    return [Vector(v) for v in n / size]


def nearest_gap(tris_a, tree_b, limit=5.0):
    """Smallest distance from a vertex of A to the surface of B."""
    best = 1e9
    for p in np.unique(tris_a.reshape(-1, 3).round(4), axis=0):
        hit = tree_b.find_nearest(Vector(p), limit)
        if hit[0] is not None:
            best = min(best, hit[3])
    return best


def verify():
    model = PKG / "K01-HAB-H01.blend"
    if Path(bpy.data.filepath).resolve() != model.resolve():
        raise ValueError("Open the saved H01 scene")
    changes = read(PKG / "changes-h01.json")
    if changes["modelSHA256"] != digest(model) or changes["baseSHA256"] != digest(PKG / "K01-HAB-BASE.blend"):
        raise ValueError("Change list belongs to another scene or base")
    rows = {r["object"]: r for r in changes["changes"]}
    added = list(rows)
    if any(r["action"] != "add" or not r["object"].startswith("H01 | ") for r in rows.values()):
        raise ValueError("H01 only adds parts named H01 | ...")
    in_scene = sorted(o.name for o in bpy.data.objects if o.name.startswith("H01 |"))
    if in_scene != sorted(added):
        raise ValueError(("Collection and change list differ", sorted(set(in_scene) ^ set(added))))

    # ---- base against the manifest and against the base scene
    import h01_build_print as printer
    stored = read(PKG / "base-fingerprints.json")
    now, now_mats = printer.fingerprint(), printer.materials_print()
    base_changed = sorted(k for k in set(stored["objects"]) | set(now) if stored["objects"].get(k) != now.get(k))
    mats_changed = sorted(k for k in set(stored["materials"]) | set(now_mats) if stored["materials"].get(k) != now_mats.get(k))
    doc = ship_source.manifest()
    by_id = {r["id"]: r for kind in ("parts", "labels") for r in doc[kind]}
    box_rows, worst = [], (0.0, None)
    base_objects = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith("H01 |")]
    for obj in base_objects:
        row = by_id[obj["ship_id"]]
        co = np.empty(len(obj.data.vertices) * 3, dtype="f4")
        obj.data.vertices.foreach_get("co", co)
        pts = ship(co.reshape(-1, 3))                    # mesh data: the manifest position (poses are object offsets)
        lo, hi = pts.min(0), pts.max(0)
        diff = float(max(np.abs(lo - row["boundsMin"]).max(), np.abs(hi - row["boundsMax"]).max()))
        if diff > worst[0]:
            worst = (diff, obj.name)
        if obj.get("ship_name") in SAMPLES:
            box_rows.append(dict(object=obj.name, id=row["id"], manifestMin=row["boundsMin"], manifestMax=row["boundsMax"],
                                 baseMin=np.round(lo, 3).tolist(), baseMax=np.round(hi, 3).tolist(),
                                 largestDifferenceCm=round(diff, 5), posed=bool(obj.get("ship_pose_leaf"))))
    if len(box_rows) < 12:
        raise ValueError(("Fewer than 12 sampled boxes", len(box_rows)))

    # ---- geometry
    tris = {o.name: world_triangles(o) for o in bpy.data.objects if o.type == "MESH" and len(o.data.polygons)}
    boxes = {n: bounds(t) for n, t in tris.items()}
    trees, norms, edge_cache = {}, {}, {}

    def tree(name):
        if name not in trees:
            trees[name], norms[name] = tree_of(tris[name]), face_normals(tris[name])
        return trees[name]

    leaf_of = {o.name: o["ship_pose_leaf"] for o in bpy.data.objects if o.get("ship_pose_leaf")}
    bad, touch = {}, {}
    for name in added:
        mine = edges(tris[name])
        for other in boxes:
            if other == name or apart(boxes[name], boxes[other]) > EPS:
                continue
            tree(name), tree(other)
            n = crossings(mine, trees[other], norms[other]) + crossings(edges(tris[other], boxes[name]), trees[name], norms[name])
            if n:
                bad.setdefault(name, {})[other] = n
            gap = min(nearest_gap(tris[name], trees[other]), nearest_gap(tris[other][
                np.all(tris[other].max(1) >= boxes[name][0] - 1, axis=1) & np.all(tris[other].min(1) <= boxes[name][1] + 1, axis=1)],
                trees[name]) if len(tris[other]) else 1e9)
            if gap <= EPS:
                touch.setdefault(name, []).append(other)
    unsupported = sorted(n for n in added if not any(m in touch.get(n, []) for m in rows[n]["mountedOn"]))
    undeclared = {n: sorted(o for o in touch.get(n, []) if o not in rows[n]["mountedOn"] and n not in rows.get(o, {}).get("mountedOn", []))
                  for n in added}
    undeclared = {n: v for n, v in undeclared.items() if v}
    held = {n for n in added if any(not m.startswith("H01 |") and m in touch.get(n, []) for m in rows[n]["mountedOn"])}
    grew = True
    while grew:
        grew = False
        for n in added:
            if n not in held and any(m in held and m in touch.get(n, []) for m in rows[n]["mountedOn"]):
                held.add(n)
                grew = True
    loose = sorted(set(added) - held)

    # ---- door
    poses = read(HERE / "ship_poses.json")
    boarding = {"n01115": -1.0, "n01127": 1.0}          # ship X direction each leaf opens
    riders = {n: rows[n]["movesWith"] for n in added if rows[n].get("movesWith")}
    static_new = [n for n in added if n not in riders]
    sweep_hits, leaf_in_jamb, rider_in_base = {}, {}, {}
    for node, sign in boarding.items():
        leaf_names = [n for n, leaf in leaf_of.items() if leaf == node]
        ride = [n for n, leaf in riders.items() if leaf == node]
        for travel in (0.0, 47.5, 95.0):
            shift = np.array([sign * travel, 0, 0])
            moved = {n: tris[n] + shift for n in leaf_names + ride}
            for n, t in moved.items():
                box, tr, nm, ed = bounds(t), tree_of(t), face_normals(t), edges(t)
                for other in static_new:
                    if apart(box, boxes[other]) > EPS:
                        continue
                    tree(other)
                    c = crossings(ed, trees[other], norms[other]) + crossings(edges(tris[other], box), tr, nm)
                    if c:
                        sweep_hits[f"{n} / {other} @{travel:.1f}"] = c
                if travel == 0.0:
                    continue
                for other in boxes:                       # what the moving things pass through in the base itself
                    if other.startswith("H01 |") or other in leaf_of or apart(box, boxes[other]) > EPS:
                        continue
                    tree(other)
                    c = crossings(ed, trees[other], norms[other]) + crossings(edges(tris[other], box), tr, nm)
                    if c:
                        target = rider_in_base if n in ride else leaf_in_jamb
                        target.setdefault(f"@{travel:.1f}", {}).setdefault(bpy.data.objects[other].get("ship_name", other), 0)
                        target[f"@{travel:.1f}"][bpy.data.objects[other].get("ship_name", other)] += c
    rider_bounds = {n: dict(closed=np.round(boxes[n], 2).tolist(), proudOfLeafFaceCm=round(327.0 - float(boxes[n][0][1]), 2))
                    for n in riders}
    door = dict(
        identity="boarding airlock inner pressure door (Kestrel/BoardingPressureDoor)",
        travelPerLeafCm=95.0, closedOffsetCm=45.0, openOffsetCm=140.0, halfWidthM=0.9,
        travelSource=["Starship-Unreal-Lab/SourceData/runtime-bindings.json motion.doors {id n01114, halfWidth 0.9, panels n01115 n01127}",
                      "Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerMechanisms.cpp: "
                      "offset = +-(Half*.5 + open*(Half+.05))*100 cm -> closed 45, open 140"],
        leaves={node: dict(opensToward="-X (aft)" if sign < 0 else "+X (forward)",
                           closedOffset=[p["closedOffset"] for p in poses["poses"] if p["leaf"] == node][0],
                           openOffset=[p["openOffset"] for p in poses["poses"] if p["leaf"] == node][0],
                           objects=len([n for n, leaf in leaf_of.items() if leaf == node]),
                           riders=[n for n, leaf in riders.items() if leaf == node]) for node, sign in boarding.items()},
        positionsTestedCm=[0.0, 47.5, 95.0], staticNewPartsHitByLeavesOrRiders=sweep_hits,
        baseLeafCrossingsOfBaseWhenMoved=leaf_in_jamb, riderCrossingsOfBaseWhenMoved=rider_in_base, riders=rider_bounds,
        note="The leaf-borne parts are drawn at the closed pose and move with their leaf (movesWith). When the door "
             "opens they pass behind the jamb face (Y 321) with the leaf; baseLeafCrossingsOfBaseWhenMoved shows what the "
             "leaves of the base already pass through there, riderCrossingsOfBaseWhenMoved the same for the new riders.")

    # ---- walking capsule, clear width, headroom
    route = read(LAB / "Automation/Evidence/K01HelmIntegration/fit/entry-clearance.json")
    radius, half = route["realCapsule"]["radius"], route["realCapsule"]["halfHeight"]
    route_doors = set(n for n, leaf in leaf_of.items() if leaf in ("n01101", "n01107"))

    def obstacle(names):
        soup = np.concatenate([tris[n] for n in names if n not in route_doors])
        return soup[soup.max(1)[:, 2] > STEP_Z]

    base_names = [n for n in tris if not n.startswith("H01 |")]
    before_tree, after_tree = tree_of(obstacle(base_names)), tree_of(obstacle(base_names + added))
    floor_tree = tree_of(np.concatenate([tris[n] for n in base_names]))
    new_tree_all = tree_of(np.concatenate([tris[n] for n in added]))

    def profile(tr):
        out = []
        for x in np.arange(-280.0, 580.01, 5.0):
            hit = floor_tree.ray_cast(Vector((x, 0, 60.0)), Vector((0, 0, -1)), 80)
            floor = hit[0].z if hit[0] is not None else 1.72
            best = 1e9
            for z in np.arange(floor + radius, floor + 2 * half - radius + 0.01, 4.0):
                found = tr.find_nearest(Vector((x, 0, z)), 400)
                if found[0] is not None:
                    best = min(best, found[3])
            up = tr.ray_cast(Vector((x, 0, 100.0)), Vector((0, 0, 1)), 400)
            port = tr.ray_cast(Vector((x, 0, 100.0)), Vector((0, -1, 0)), 600)
            star = tr.ray_cast(Vector((x, 0, 100.0)), Vector((0, 1, 0)), 600)
            out.append(dict(x=float(x), floorZ=round(floor, 3), gap=round(best - radius, 3),
                            headroomZ=round(up[0].z, 3) if up[0] is not None else None,
                            clearWidthAtZ100=round((port[3] if port[0] is not None else 600) + (star[3] if star[0] is not None else 600), 3)))
        return out

    before, after = profile(before_tree), profile(after_tree)

    def blocker(x):
        """Base object nearest to the capsule axis at a station (for stations where the base itself is tight)."""
        best = (1e9, None)
        for n in base_names:
            if n in route_doors or boxes[n][1][2] <= STEP_Z or boxes[n][0][0] > x + 40 or boxes[n][1][0] < x - 40 \
                    or boxes[n][0][1] > 40 or boxes[n][1][1] < -40:
                continue
            for z in np.arange(1.72 + radius, 1.72 + 2 * half - radius + 0.01, 8.0):
                found = tree(n).find_nearest(Vector((x, 0, z)), 60)
                if found[0] is not None and found[0].z > STEP_Z and found[3] < best[0]:
                    best = (found[3], n)
        return best[1]

    def least(rows_, key):
        usable = [r for r in rows_ if r[key] is not None]
        row = min(usable, key=lambda r: r[key])
        return dict(value=row[key], atX=row["x"])
    capsule = dict(
        radiusCm=radius, halfHeightCm=half, line="Y 0, X -280..580 every 5 cm, capsule standing on the deck found under it",
        ignored=f"surfaces wholly below z {STEP_Z} (the deck and what is stepped on); the flight-deck door leaves n01101 / n01107 "
                "(the route passes through that door, drawn closed in the base)",
        minGapBeforeCm=least(before, "gap"), minGapAfterCm=least(after, "gap"),
        minHeadroomZBefore=least(before, "headroomZ"), minHeadroomZAfter=least(after, "headroomZ"),
        minClearWidthBeforeCm=least(before, "clearWidthAtZ100"), minClearWidthAfterCm=least(after, "clearWidthAtZ100"),
        stationsWithSmallerGap=[a["x"] for a, b in zip(after, before) if a["gap"] < b["gap"]],
        stationsWithLessClearWidth=[a["x"] for a, b in zip(after, before) if a["clearWidthAtZ100"] < b["clearWidthAtZ100"]],
        stationsWithLowerCeiling=[a["x"] for a, b in zip(after, before) if (a["headroomZ"] or 0) < (b["headroomZ"] or 0)],
        largestLocalCeilingDropCm=round(max([(b["headroomZ"] or 0) - (a["headroomZ"] or 0) for a, b in zip(after, before)]), 3),
        localCeilingNote="where a liner panel lies over the centre line the surface overhead comes down by the panel thickness; "
                         "the lowest point over the centre line of the route is unchanged",
        negativeGapStationsBefore=[dict(x=r["x"], gap=r["gap"], nearest=blocker(r["x"])) for r in before if r["gap"] < 0],
        profileBefore=before, profileAfter=after)

    # ---- deck parts
    deck_rise = {}
    for n in added:
        if rows[n]["zone"] != "deck" and "threshold" not in n:
            continue
        lo, hi = boxes[n]
        lowest = 1e9
        for x in np.linspace(lo[0] + 0.2, hi[0] - 0.2, 9):
            for y in np.linspace(lo[1] + 0.2, hi[1] - 0.2, 9):
                hit = floor_tree.ray_cast(Vector((x, y, 60.0)), Vector((0, 0, -1)), 80)
                if hit[0] is not None and hit[0].z < 4.0:
                    lowest = min(lowest, hit[0].z)
        deck_rise[n] = dict(topZ=round(float(hi[2]), 3), lowestDeckUnderZ=round(lowest, 3), riseCm=round(float(hi[2]) - lowest, 3))

    # ---- ceiling: lowest new point, lights
    ceiling_low = {n: round(float(boxes[n][0][2]), 2) for n in added if rows[n]["zone"] in ("ceiling", "wall") and boxes[n][0][2] > 200}
    def lit(obj):
        """Triangles of an object that carry an emissive material."""
        slots = [i for i, m in enumerate(obj.data.materials) if m and m.get("ship_emission") and max(m["ship_emission"]) > 0]
        if not slots:
            return np.zeros((0, 3, 3))
        index = np.empty(len(obj.data.loop_triangles), dtype="i4")
        obj.data.loop_triangles.foreach_get("material_index", index)
        return tris[obj.name][np.isin(index, slots)]
    lit_tris = {o.name: lit(o) for o in base_objects if o.name in tris and boxes[o.name][1][2] > 200
                and boxes[o.name][1][0] > -150 and boxes[o.name][0][0] < 410}
    lit_tris = {n: t for n, t in lit_tris.items() if len(t)}
    lights = [bpy.data.objects[n] for n in lit_tris]
    eyes = [(x, y, 165.0) for x in (-100, -20, 60, 140, 220, 300, 380) for y in (-150, -60, 0, 60, 150, 250)]
    rays = blocked = 0
    blockers = {}
    for obj in lights:
        cents = lit_tris[obj.name].mean(1)
        for c in cents[:: max(1, len(cents) // 24)]:
            for eye in eyes:
                e, target = Vector(eye), Vector(c)
                d = target - e
                if before_tree.ray_cast(e, d.normalized(), d.length - 0.3)[0] is not None:
                    continue                                  # not visible in the base from here
                rays += 1
                hit = new_tree_all.ray_cast(e, d.normalized(), d.length - 0.05)
                if hit[0] is not None:
                    blocked += 1
                    blockers[obj.name] = blockers.get(obj.name, 0) + 1

    # ---- finishes
    used = {}
    for n in added:
        for k, v in rows[n]["finishTriangles"].items():
            used.setdefault(rows[n]["zone"], {}).setdefault(k, 0)
            used[rows[n]["zone"]][k] += v
    finish_base_users = {}
    for o in base_objects:
        if boxes[o.name][1][0] < -210 or boxes[o.name][0][0] > 430:
            continue
        for m in o.data.materials:
            if m:
                finish_base_users[m.name] = finish_base_users.get(m.name, 0) + 1
    all_used = sorted({k for z in used.values() for k in z})
    not_in_habitat = [k for k in all_used if not finish_base_users.get(k)]
    tri_total = int(sum(len(tris[n]) for n in added))
    listed_total = sum(r["triangles"] for r in rows.values())

    result = dict(
        ticket="ZG-K01-HAB-H01-CEILING-DOOR-DECK", modelSHA256=changes["modelSHA256"], baseSHA256=changes["baseSHA256"],
        frame="ship cm, +X nose, +Y starboard, Z up",
        base=dict(manifest="Starship-Unreal-Lab/SourceData/import-manifest.json", manifestVersion=doc.get("version"),
                  objectsCompared=len(base_objects), largestBoxDifferenceCm=round(worst[0], 5), largestBoxDifferenceObject=worst[1],
                  sampledBoxes=box_rows, objectsChangedAgainstBaseScene=base_changed, materialsChangedAgainstBaseScene=mats_changed,
                  note="boxes are measured on the mesh data in this scene and converted to ship cm; the 21 posed door parts keep "
                       "their manifest position in the mesh data and carry the closed pose as an object offset"),
        newParts=len(added), triangleDelta=tri_total, triangleBudget=BUDGET, trianglesByZone={z: sum(v.values()) for z, v in used.items()},
        finishUse=used, finishHabitatBaseUsers={k: finish_base_users.get(k, 0) for k in all_used}, newFinishes=0,
        crossings=bad, contacts=touch, mountedPartsWithoutContact=unsupported, partsWithoutSupportChain=loose,
        contactsNotDeclared=undeclared, door=door, walkingCapsule=capsule, deckPartRise=deck_rise,
        maxDeckRiseCm=max(v["riseCm"] for v in deck_rise.values()), deckRiseLimitCm=0.5,
        ceiling=dict(lowestPointOfEachHighPartZ=ceiling_low, lowestNewPointZ=min(ceiling_low.values()),
                     lowestBaseCeilingElementInRoom="cove foot z 245.1 at |Y| 321; light strips z 249.8",
                     lightSightRays=rays, lightSightRaysBlockedByNewParts=blocked, blockedByLight=blockers,
                     eyes="42 standing eye points z 165: X -100..380 every 80, Y -150 -60 0 60 150 250",
                     lightsTested=[o.name for o in lights]),
        scope=("Author-side geometry checks on the open scene. A crossing is an edge passing through a face by more than "
               "0.02 cm on both sides; a part wholly inside another is not detected by this test. Support is contact within "
               "0.02 cm with a declared mounting surface, not a structural check. The base is the MAIN-124 import manifest: "
               "the dining wall, galley, bunk and lockers the client shows today are later installs that are not in it, so "
               "nothing here is tested against them. Capsule: distance from points on the capsule axis to the nearest surface "
               "minus the radius; no cooked collision, no client run, no pixels."))
    (PKG / "check.json").write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    print("BAD", json.dumps(bad, ensure_ascii=False))
    print("UNSUPPORTED", unsupported, "LOOSE", loose)
    print("UNDECLARED", json.dumps(undeclared, ensure_ascii=False))
    print("SWEEP", sweep_hits)
    print("LEAF_IN_BASE", json.dumps(leaf_in_jamb, ensure_ascii=False), "RIDER_IN_BASE", json.dumps(rider_in_base, ensure_ascii=False))
    print("CAPSULE", json.dumps({k: v for k, v in capsule.items() if k.startswith(("min", "neg", "stations", "largest"))}, ensure_ascii=False))
    print("DECK_RISE_MAX", result["maxDeckRiseCm"], "CEILING_LOW", result["ceiling"]["lowestNewPointZ"], "LIGHT_RAYS", rays, "BLOCKED", blocked, blockers)
    print("BASE", len(base_objects), "worst", worst, "samples", len(box_rows), "changed", base_changed[:5], mats_changed[:5])
    print("TRIS", tri_total, listed_total, "FINISH", json.dumps(used), "NOT_IN_HABITAT", not_in_habitat)
    fail = dict(bad=bool(bad), unsupported=bool(unsupported), loose=bool(loose), sweep=bool(sweep_hits),
                capsule=capsule["minGapAfterCm"]["value"] < capsule["minGapBeforeCm"]["value"]
                or capsule["minHeadroomZAfter"]["value"] < capsule["minHeadroomZBefore"]["value"]
                or capsule["minClearWidthAfterCm"]["value"] < capsule["minClearWidthBeforeCm"]["value"],
                deck=result["maxDeckRiseCm"] > 0.5, lights=bool(blocked), base=bool(base_changed or mats_changed) or worst[0] > 0.01,
                budget=tri_total > BUDGET or tri_total != listed_total, finish=bool(not_in_habitat))
    if any(fail.values()):
        raise ValueError(("H01 check failed", {k: v for k, v in fail.items() if v}))
    print("H01 CHECK PASSED")


verify()
