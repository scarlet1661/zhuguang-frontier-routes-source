"""C01 checks. Run on the saved K01-HOLD-C01.blend:  blender K01-HOLD-C01.blend --background --python c01_check.py
Reads Starship-Unreal-Lab (manifest, capsule size) and the H02 package (its change list) without writing there;
writes check.json in the package.

* base: every base object against the boxes of import-manifest.json, and against the fingerprint taken from
  K01-HOLD-BASE.blend by the build;
* change list equals the C01 collection; instances share their kit mesh; finishes are finishes of the hold;
* keep-out: no triangle of a fixed new part reaches into a client keep-out box (replaced parts, cargo slots, load paths,
  upgrade kits, service spaces, runtime signs); crate-borne parts are exempt from the cargo, load-path and upgrade boxes only;
* crossings: an edge of one part passing through a face of another by more than 0.02 cm on both sides
  (new against base, new against new, crate-borne against the cargo stand-ins); touching a face is not a crossing;
* support: every new part touches (within 0.02 cm) a support named for it and reaches a base part through such
  contacts; a fixed part may not be held by a stand-in or by a crate-borne part;
* doors: the hold has two open portals without leaves; nothing new may stand in either opening;
* walking capsule along the aisle through both doors, clear width and headroom, before and after, empty and loaded;
* deck parts in the aisle: rise above the deck; lights: sight rays from standing eye points, runtime lamp positions;
* the boxes of the H02 habitat parts against the C01 boxes (the two packages meet at the forward bulkhead).
"""
import hashlib
import json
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
import base_print as printer

NEW, STAND, EPS, STEP_Z = "C01 |", "C01 stand-in |", 0.02, 4.5
CARGO_ZONE = "crate-borne securing"
CARGO_BOXES = ("zone | cargo", "zone | load path", "zone | upgrade")
TICKET = "ZG-K01-HOLD-C01-FULL-DENSITY"
# door openings (measured in the base: jamb faces |Y| 89, headers Z 250): nothing new above the step height may stand in them
PORTALS = {"service door (aft)": ((-726.0, -88.5, STEP_Z), (-712.0, 88.5, 249.5)),
           "habitat door (forward)": ((-218.0, -88.5, STEP_Z), (-204.0, 88.5, 249.5))}
RUNTIME_LIGHTS = {"spot fwd": (-250.0, 0.0, 266.0), "spot aft": (-550.0, 0.0, 266.0), "omni": (-470.0, 0.0, 235.0)}


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding="utf8"))


def ship(points):
    return np.asarray(points, dtype="f8") * [1, -1, 1]


def world_triangles(obj):
    mesh = obj.data
    mesh.calc_loop_triangles()
    co = np.empty(len(mesh.vertices) * 3, dtype="f4")
    mesh.vertices.foreach_get("co", co)
    idx = np.empty(len(mesh.loop_triangles) * 3, dtype="i4")
    mesh.loop_triangles.foreach_get("vertices", idx)
    m = np.array(obj.matrix_world)
    pts = co.reshape(-1, 3).astype("f8") @ m[:3, :3].T + m[:3, 3]
    return ship(pts)[idx].reshape(-1, 3, 3)


def tree_of(tris):
    return BVHTree.FromPolygons([Vector(p) for p in tris.reshape(-1, 3)],
                                [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(tris))], all_triangles=True)


def bounds(tris):
    p = tris.reshape(-1, 3)
    return np.array([p.min(0), p.max(0)])


def apart(a, b):
    return float(np.max(np.maximum(a[0] - b[1], b[0] - a[1])))


def edges(tris, box=None):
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
    best = 1e9
    for p in np.unique(tris_a.reshape(-1, 3).round(4), axis=0):
        found = tree_b.find_nearest(Vector(p), limit)
        if found[0] is not None:
            best = min(best, found[3])
    return best


def verify():
    model = PKG / "K01-HOLD-C01.blend"
    if Path(bpy.data.filepath).resolve() != model.resolve():
        raise ValueError("Open the saved C01 scene")
    changes = read(PKG / "changes.json")
    if changes["modelSHA256"] != digest(model) or changes["baseSHA256"] != digest(PKG / "K01-HOLD-BASE.blend"):
        raise ValueError("Change list belongs to another scene or base")
    rows = {r["object"]: r for r in changes["changes"]}
    added = list(rows)
    if any(r["action"] != "add" or not r["object"].startswith(NEW) for r in rows.values()):
        raise ValueError("C01 only adds parts named C01 | ...")
    in_scene = sorted(o.name for o in bpy.data.objects if o.name.startswith(NEW))
    stand_ins = sorted(o.name for o in bpy.data.objects if o.name.startswith(STAND))
    cargo = [n for n in added if rows[n]["zone"] == CARGO_ZONE]
    fixed = [n for n in added if rows[n]["zone"] != CARGO_ZONE]
    if any(not rows[n].get("movesWith") for n in cargo) or any(rows[n].get("movesWith") for n in fixed):
        raise ValueError("movesWith belongs to the crate-borne rows and only to them")
    if in_scene != sorted(added):
        raise ValueError(("Collection and change list differ", sorted(set(in_scene) ^ set(added))[:10]))
    mesh_of = {n: bpy.data.objects[n].data.name for n in added}
    instance_errors = [n for n in added if rows[n]["instanceOf"] and mesh_of[n] != f"C01 kit | {rows[n]['instanceOf']}"]
    shared = {}
    for n in added:
        shared.setdefault(mesh_of[n], []).append(n)
    unique_meshes = len(shared)
    unique_tris = sum(rows[v[0]]["triangles"] for v in shared.values())
    own_but_shared = [k for k, v in shared.items() if len(v) > 1 and not rows[v[0]]["instanceOf"]]

    # ---- base against the manifest and against the base scene
    stored = read(PKG / "base-fingerprints.json")
    now, now_mats = printer.fingerprint(), printer.materials_print()
    base_changed = sorted(k for k in set(stored["objects"]) | set(now) if stored["objects"].get(k) != now.get(k))
    mats_changed = sorted(k for k in set(stored["materials"]) | set(now_mats) if stored["materials"].get(k) != now_mats.get(k))
    doc = ship_source.manifest()
    by_id = {r["id"]: r for kind in ("parts", "labels") for r in doc[kind]}
    keep_objs = [o for o in bpy.data.objects if o.get("client_keep_out")]
    base_objects = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith((NEW, STAND)) and not o.get("client_keep_out")]
    worst = (0.0, None)
    for obj in base_objects:
        row = by_id[obj["ship_id"]]
        co = np.empty(len(obj.data.vertices) * 3, dtype="f4")
        obj.data.vertices.foreach_get("co", co)
        pts = ship(co.reshape(-1, 3))
        diff = float(max(np.abs(pts.min(0) - row["boundsMin"]).max(), np.abs(pts.max(0) - row["boundsMax"]).max()))
        if diff > worst[0]:
            worst = (diff, obj.name)

    # ---- geometry
    solid = [o for o in bpy.data.objects if o.type == "MESH" and len(o.data.polygons) and not o.get("client_keep_out")]
    tris = {o.name: world_triangles(o) for o in solid}
    boxes = {n: bounds(t) for n, t in tris.items()}
    names = list(tris)
    lo_all, hi_all = np.array([boxes[n][0] for n in names]), np.array([boxes[n][1] for n in names])
    trees, norms = {}, {}

    def tree(name):
        if name not in trees:
            trees[name], norms[name] = tree_of(tris[name]), face_normals(tris[name])
        return trees[name]

    def near(box, pad=EPS):
        hit = np.all(lo_all <= box[1] + pad, axis=1) & np.all(hi_all >= box[0] - pad, axis=1)
        return [names[i] for i in np.nonzero(hit)[0]]

    # keep-out boxes
    keep = {}
    for o in keep_objs:
        p = ship(np.array([list(o.matrix_world @ Vector(c)) for c in o.bound_box]))
        keep[o.name] = (p.min(0), p.max(0))
    keep_hits = {}
    for n in added:
        tlo, thi = tris[n].min(1), tris[n].max(1)
        for k, (a, b) in keep.items():
            if n in cargo and any(c in k for c in CARGO_BOXES):
                continue
            if np.any(np.all(tlo < b - 0.01, axis=1) & np.all(thi > a + 0.01, axis=1)):
                keep_hits.setdefault(n, []).append(k)
    replaced = {o.name: o["ship_client_state"] for o in bpy.data.objects if o.get("ship_client_state")}
    on_replaced = {n: [s for s in rows[n]["support"] if s in replaced] for n in added}
    on_replaced = {n: v for n, v in on_replaced.items() if v}
    touching_replaced = {}

    leaf_of = {o.name: o["ship_pose_leaf"] for o in bpy.data.objects if o.get("ship_pose_leaf")}
    bad, touch = {}, {}
    for name in added:
        mine = edges(tris[name])
        for other in near(boxes[name]):
            if other == name:
                continue
            tree(name), tree(other)
            n = crossings(mine, trees[other], norms[other]) + crossings(edges(tris[other], boxes[name]), trees[name], norms[name])
            if n:
                bad.setdefault(name, {})[other] = n
            close = tris[other][np.all(tris[other].max(1) >= boxes[name][0] - 1, axis=1) & np.all(tris[other].min(1) <= boxes[name][1] + 1, axis=1)]
            gap = min(nearest_gap(tris[name], trees[other]), nearest_gap(close, trees[name]) if len(close) else 1e9)
            if gap <= EPS:
                touch.setdefault(name, []).append(other)
                if other in replaced:
                    touching_replaced.setdefault(name, []).append(f"{other} ({replaced[other]})")
    unsupported = sorted(n for n in added if not any(m in touch.get(n, []) for m in rows[n]["support"]))
    partly = {n: [m for m in rows[n]["support"] if m not in touch.get(n, [])] for n in added}
    partly = {n: v for n, v in partly.items() if v and n not in unsupported}
    undeclared = {n: sorted(o for o in touch.get(n, []) if o not in rows[n]["support"] and n not in rows.get(o, {}).get("support", []))
                  for n in added}
    undeclared = {n: v for n, v in undeclared.items() if v}
    # roots of the support chains: base parts; for crate-borne parts also the cargo stand-ins they ride on
    held = {n for n in added if any((not m.startswith((NEW, STAND)) or (n in cargo and m.startswith(STAND))) and m in touch.get(n, [])
                                    for m in rows[n]["support"])}
    grew = True
    while grew:
        grew = False
        for n in added:
            if n not in held and any(m in held and m in touch.get(n, []) for m in rows[n]["support"]):
                held.add(n)
                grew = True
    loose = sorted(set(added) - held)
    fixed_on_cargo = {n: [m for m in rows[n]["support"] if m.startswith(STAND) or m in cargo] for n in fixed}
    fixed_on_cargo = {n: v for n, v in fixed_on_cargo.items() if v}
    fixed_touching_cargo = {n: [m for m in touch.get(n, []) if m.startswith(STAND)] for n in fixed}
    fixed_touching_cargo = {n: v for n, v in fixed_touching_cargo.items() if v}

    # ---- door openings (no leaves at either hold door in the base)
    leaves_in_hold = sorted(n for n in leaf_of if n in boxes and boxes[n][1][0] > -760 and boxes[n][0][0] < -200)
    in_portal = {}
    for label, (a, b) in PORTALS.items():
        a, b = np.array(a), np.array(b)
        for n in added:
            tlo, thi = tris[n].min(1), tris[n].max(1)
            if np.any(np.all(tlo < b - 0.01, axis=1) & np.all(thi > a + 0.01, axis=1)):
                in_portal.setdefault(label, []).append(n)
    door = dict(openings={k: dict(boxMin=list(v[0]), boxMax=list(v[1])) for k, v in PORTALS.items()}, newPartsInOpenings=in_portal,
                doorLeavesInTheHoldBase=leaves_in_hold,
                note="both hold doors are open portals in the import manifest (jambs, header, threshold, no leaf objects between X -760 and -200); "
                     "the test is that no triangle of a new part lies in either opening above the step height. Door guards, architraves and "
                     "handles stand on the jamb and bulkhead faces outside these boxes.")

    # ---- walking capsule, clear width, headroom
    route = read(LAB / "Automation/Evidence/K01HelmIntegration/fit/entry-clearance.json")
    radius, half = route["realCapsule"]["radius"], route["realCapsule"]["halfHeight"]
    route_doors = set()

    def obstacle(which):
        soup = np.concatenate([tris[n] for n in which if n not in route_doors])
        return soup[soup.max(1)[:, 2] > STEP_Z]

    base_names = [n for n in tris if not n.startswith((NEW, STAND))]
    before_tree, after_tree = tree_of(obstacle(base_names)), tree_of(obstacle(base_names + fixed))
    loaded_before, loaded_after = tree_of(obstacle(base_names + stand_ins)), tree_of(obstacle(base_names + stand_ins + added))
    floor_tree = tree_of(np.concatenate([tris[n] for n in base_names]))
    new_tree_all = tree_of(np.concatenate([tris[n] for n in added]))

    def profile(tr, stations, across):
        out = []
        for x, y in stations:
            hit = floor_tree.ray_cast(Vector((x, y, 60.0)), Vector((0, 0, -1)), 80)
            floor = hit[0].z if hit[0] is not None else 1.72
            best = 1e9
            for z in np.arange(floor + radius, floor + 2 * half - radius + 0.01, 4.0):
                found = tr.find_nearest(Vector((x, y, z)), 400)
                if found[0] is not None:
                    best = min(best, found[3])
            up = tr.ray_cast(Vector((x, y, 100.0)), Vector((0, 0, 1)), 400)
            a = tr.ray_cast(Vector((x, y, 100.0)), Vector(across), 600)
            b = tr.ray_cast(Vector((x, y, 100.0)), -Vector(across), 600)
            out.append(dict(x=float(x), y=float(y), floorZ=round(floor, 3), gap=round(best - radius, 3),
                            headroomZ=round(up[0].z, 3) if up[0] is not None else None,
                            clearWidthAtZ100=round((a[3] if a[0] is not None else 600) + (b[3] if b[0] is not None else 600), 3)))
        return out

    def least(rows_, key):
        row = min((r for r in rows_ if r[key] is not None), key=lambda r: r[key])
        return dict(value=row[key], atX=row["x"], atY=row["y"])

    def summary(label, stations, across, ignored, trees_=None):
        t0, t1 = trees_ or (before_tree, after_tree)
        before, after = profile(t0, stations, across), profile(t1, stations, across)
        return dict(
            line=label, ignored=ignored,
            minGapBeforeCm=least(before, "gap"), minGapAfterCm=least(after, "gap"),
            minHeadroomZBefore=least(before, "headroomZ"), minHeadroomZAfter=least(after, "headroomZ"),
            minClearWidthBeforeCm=least(before, "clearWidthAtZ100"), minClearWidthAfterCm=least(after, "clearWidthAtZ100"),
            stationsWithSmallerGap=[[a["x"], a["y"], round(b["gap"] - a["gap"], 3)] for a, b in zip(after, before) if a["gap"] < b["gap"]],
            stationsWithLessClearWidth=[[a["x"], a["y"], round(b["clearWidthAtZ100"] - a["clearWidthAtZ100"], 3)]
                                        for a, b in zip(after, before) if a["clearWidthAtZ100"] < b["clearWidthAtZ100"]],
            largestLocalCeilingDropCm=round(max([(b["headroomZ"] or 0) - (a["headroomZ"] or 0) for a, b in zip(after, before)]), 3),
            negativeGapStationsBefore=[dict(x=r["x"], y=r["y"], gap=r["gap"]) for r in before if r["gap"] < 0],
            negativeGapStationsAfter=[dict(x=r["x"], y=r["y"], gap=r["gap"]) for r in after if r["gap"] < 0],
            profileBefore=before, profileAfter=after)
    ignored = f"surfaces wholly below z {STEP_Z} (the deck and what is stepped on)"
    stations = [(x, 0.0) for x in np.arange(-760.0, -169.99, 5.0)]
    aisle = summary("aisle, hold empty: Y 0, X -760..-170 every 5 cm (through both doors); fixed parts only", stations, (0, 1, 0), ignored)
    loaded = summary("aisle, drawn load state: the same line with the cargo stand-ins before, and stand-ins plus every new part after",
                     stations, (0, 1, 0), ignored, (loaded_before, loaded_after))
    side = {}
    for label, y in (("port", -100.0), ("starboard", 100.0)):
        side[label] = summary(f"{label} edge of the aisle: Y {y:.0f}, X -680..-250 every 5 cm (one capsule radius and more off both bulkheads)", [(x, y) for x in np.arange(-680.0, -249.99, 5.0)],
                              (0, 1, 0), ignored)
        for key in ("profileBefore", "profileAfter"):
            side[label].pop(key)
    capsule = dict(radiusCm=radius, halfHeightCm=half, source="Starship-Unreal-Lab/Automation/Evidence/K01HelmIntegration/fit/entry-clearance.json realCapsule",
                   aisle=aisle, aisleLoaded=loaded, aisleEdges=side,
                   localCeilingNote="where a beam, raceway or fitting lies over the line the surface overhead comes down locally; "
                                    "the lowest point over the line (door headers, Z 250) is unchanged")

    # ---- deck parts in the aisle (between the plinths, |Y| < 134): rise above the deck under them
    deck_rise = {}
    for n in fixed:
        lo, hi = boxes[n]
        if lo[2] > 12.0 or hi[1] < -134.0 or lo[1] > 134.0 or hi[0] < -716.0 or lo[0] > -214.0:
            continue
        lowest = 1e9
        for x in np.linspace(lo[0] + 0.2, hi[0] - 0.2, 5):
            for y in np.linspace(lo[1] + 0.2, hi[1] - 0.2, 5):
                hit = floor_tree.ray_cast(Vector((x, y, 18.0)), Vector((0, 0, -1)), 40)
                if hit[0] is not None and hit[0].z < 6.0:
                    lowest = min(lowest, hit[0].z)
        if lowest < 1e8:
            deck_rise[n] = round(float(hi[2]) - lowest, 3)
    worst_rise = max(deck_rise, key=deck_rise.get) if deck_rise else None

    # ---- ceiling lights
    def lit(obj):
        slots = [i for i, m in enumerate(obj.data.materials) if m and m.get("ship_emission") and max(m["ship_emission"]) > 0]
        if not slots:
            return np.zeros((0, 3, 3))
        index = np.empty(len(obj.data.loop_triangles), dtype="i4")
        obj.data.loop_triangles.foreach_get("material_index", index)
        return tris[obj.name][np.isin(index, slots)]
    lit_tris = {o.name: lit(o) for o in base_objects if o.name in tris and boxes[o.name][1][2] > 200
                and boxes[o.name][1][0] > -721 and boxes[o.name][0][0] < -209}
    lit_tris = {n: t for n, t in lit_tris.items() if len(t)}
    eyes = [(x, y, 165.0) for x in (-690, -620, -550, -480, -410, -340, -270, -230) for y in (-110, -50, 0, 50, 110)]
    rays = blocked = 0
    blockers = {}
    for name, t in lit_tris.items():
        cents = t.mean(1)
        for c in cents[:: max(1, len(cents) // 24)]:
            for eye in eyes:
                e, target = Vector(eye), Vector(c)
                d = target - e
                if before_tree.ray_cast(e, d.normalized(), d.length - 0.3)[0] is not None:
                    continue
                rays += 1
                if new_tree_all.ray_cast(e, d.normalized(), d.length - 0.05)[0] is not None:
                    blocked += 1
                    blockers[name] = blockers.get(name, 0) + 1

    lamp = {}
    for label, at in RUNTIME_LIGHTS.items():
        found = new_tree_all.find_nearest(Vector(at), 400)
        down = sum(1 for x in np.arange(at[0] - 120, at[0] + 121, 30) for y in (-100, -50, 0, 50, 100)
                   if new_tree_all.ray_cast(Vector(at), (Vector((x, y, 2.0)) - Vector(at)).normalized(), 400)[0] is not None
                   and before_tree.ray_cast(Vector(at), (Vector((x, y, 2.0)) - Vector(at)).normalized(), 400)[0] is not None
                   and new_tree_all.ray_cast(Vector(at), (Vector((x, y, 2.0)) - Vector(at)).normalized(), 400)[3]
                   < before_tree.ray_cast(Vector(at), (Vector((x, y, 2.0)) - Vector(at)).normalized(), 400)[3] - 30.0)
        lamp[label] = dict(at=list(at), nearestNewSurfaceCm=round(found[3], 2) if found[0] is not None else None,
                           raysToTheAisleDeckMetByANewPartMoreThan30cmEarly=down, raysTried=45)

    # ---- the H02 habitat package next door
    h02_file = PKG.parent / "candidate-h02-habitat-full/changes.json"
    h02_overlap = []
    if h02_file.exists():
        for r in read(h02_file)["changes"]:
            a, b = np.array(r["boundsMin"]), np.array(r["boundsMax"])
            if b[0] < -230:
                continue
            for n in added:
                if np.all(boxes[n][0] < b - 0.01) and np.all(boxes[n][1] > a + 0.01):
                    h02_overlap.append([n, r["object"]])

    # ---- finishes
    used = {}
    for n in added:
        for k, v in rows[n]["finishTriangles"].items():
            used.setdefault(rows[n]["zone"], {}).setdefault(k, 0)
            used[rows[n]["zone"]][k] += v
    finish_base_users = {}
    for o in base_objects:
        if o.name not in boxes or boxes[o.name][1][0] < -725 or boxes[o.name][0][0] > -205:
            continue
        for m in o.data.materials:
            if m:
                finish_base_users[m.name] = finish_base_users.get(m.name, 0) + 1
    all_used = sorted({k for z in used.values() for k in z})
    not_in_habitat = [k for k in all_used if not finish_base_users.get(k)]
    emissive_new = sorted({m.name for n in added for m in bpy.data.objects[n].data.materials if m and m.get("ship_emission") and max(m["ship_emission"]) > 0})
    tri_total = int(sum(len(tris[n]) for n in added))
    listed_total = sum(r["triangles"] for r in rows.values())
    high = {n: float(boxes[n][0][2]) for n in added if boxes[n][0][2] > 200}

    result = dict(
        ticket=TICKET, modelSHA256=changes["modelSHA256"], baseSHA256=changes["baseSHA256"], frame="ship cm, +X nose, +Y starboard, Z up",
        base=dict(manifest="Starship-Unreal-Lab/SourceData/import-manifest.json", manifestVersion=doc.get("version"),
                  objectsCompared=len(base_objects), largestBoxDifferenceCm=round(worst[0], 5), largestBoxDifferenceObject=worst[1],
                  objectsChangedAgainstBaseScene=base_changed, materialsChangedAgainstBaseScene=mats_changed,
                  keepOutBoxes=len(keep), partsMarkedReplacedHiddenOrRetired=len(replaced)),
        newParts=len(added), triangleDelta=tri_total, uniqueMeshes=unique_meshes, uniqueMeshTriangles=unique_tris,
        instancedPlacements=sum(1 for n in added if rows[n]["instanceOf"]), instanceMeshMismatch=instance_errors,
        partsFixed=len(fixed), partsCrateBorne=len(cargo), trianglesFixed=int(sum(len(tris[n]) for n in fixed)),
        trianglesCrateBorne=int(sum(len(tris[n]) for n in cargo)), standIns=len(stand_ins),
        trianglesByZone={z: sum(v.values()) for z, v in used.items()}, partsByZone={z: sum(1 for r in rows.values() if r["zone"] == z) for z in used},
        finishUse=used, finishHoldBaseUsers={k: finish_base_users.get(k, 0) for k in all_used}, newFinishes=0, emissiveFinishesOnNewParts=emissive_new,
        keepOut=dict(newPartsReachingIntoKeepOutBoxes=keep_hits, newPartsNamingAReplacedPartAsSupport=on_replaced,
                     newPartsTouchingAPartMarkedInClientState=touching_replaced,
                     note="keep-out boxes: every part whose mesh a later install replaced or hid (client-state.json) and the zones of "
                          "source/zones.json (cargo slots at their fullest, upper slots, upgrade racks and cassettes, load paths, service "
                          "spaces, the terminal sight line, runtime signs and widgets). Tested per triangle box, 0.01 cm tolerance. "
                          "Crate-borne parts are not tested against the cargo, load-path and upgrade boxes: they live inside them."),
        fixedPartsNamingCargoAsSupport=fixed_on_cargo, fixedPartsTouchingAStandIn=fixed_touching_cargo, h02BoxOverlaps=h02_overlap,
        crossings=bad, partsWithoutSupportContact=unsupported, partsWithoutSupportChain=loose, declaredSupportsNotTouched=partly,
        contactsNotDeclared=undeclared, contacts=touch, door=door, walkingCapsule=capsule,
        deckPartRise=dict(parts=len(deck_rise), byPart=deck_rise, maxRiseCm=deck_rise[worst_rise] if worst_rise else 0.0, maxRisePart=worst_rise,
                          limitCm=STEP_Z, note="parts between the plinths that start within 12 cm of the deck; the limit is the step height"),
        ceiling=dict(lowestNewPointZ=round(min(high.values()), 2), lowestNewPart=min(high, key=high.get),
                     lowestBaseOverheadOnTheAisle="door headers z 250; cable trays z 285.2; soffits z 287.6",
                     lightSightRays=rays, lightSightRaysBlockedByNewParts=blocked, blockedByLight=blockers,
                     eyes="40 standing eye points z 165: X -690..-230, Y -110 -50 0 50 110", lightsTested=sorted(lit_tris),
                     runtimeLamps=lamp, runtimeLampSource="positions read from the Unreal sources by the author's reading agent; not measured in the client"),
        scope=("Author-side geometry checks on the open scene. A crossing is an edge passing through a face by more than 0.02 cm on both "
               "sides; a part wholly inside another is not detected by that test (the keep-out test and the support contacts cover the "
               "client parts and the mounting faces). Support is contact within 0.02 cm with a declared support, not a structural "
               "check. The base is the import manifest; parts the client replaced are keep-out boxes only. The cargo stand-ins are the "
               "author's boxes built from dimensions read in the Unreal sources, not the client's meshes. Capsule: distance from points "
               "on the capsule axis to the nearest surface minus the radius; no cooked collision, no client run, no pixels."))
    (PKG / "check.json").write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    print("BAD", json.dumps(bad, ensure_ascii=False))
    print("UNSUPPORTED", unsupported, "LOOSE", loose)
    print("PARTLY", json.dumps(partly, ensure_ascii=False))
    print("UNDECLARED", json.dumps(undeclared, ensure_ascii=False))
    print("KEEP", json.dumps(keep_hits, ensure_ascii=False), "ON_REPLACED", on_replaced, "TOUCH_REPLACED", json.dumps(touching_replaced, ensure_ascii=False))
    print("PORTAL", in_portal, "LEAVES", leaves_in_hold, "FIXED_ON_CARGO", fixed_on_cargo, "FIXED_TOUCH_STANDIN", fixed_touching_cargo)
    print("H02_OVERLAP", h02_overlap, "LAMPS", json.dumps(lamp))
    for label, c in (("AISLE", aisle), ("LOADED", loaded), ("PORT_EDGE", side["port"]), ("STBD_EDGE", side["starboard"])):
        print(label, json.dumps({k: v for k, v in c.items() if k.startswith(("min", "stations", "largest"))}, ensure_ascii=False))
    print("DECK_RISE", result["deckPartRise"]["maxRiseCm"], worst_rise, "CEILING_LOW", result["ceiling"]["lowestNewPointZ"], result["ceiling"]["lowestNewPart"])
    print("LIGHT_RAYS", rays, "BLOCKED", blocked, blockers, "LIGHTS", len(lit_tris))
    print("BASE", len(base_objects), "worst", worst, "changed", base_changed[:5], mats_changed[:5])
    print("TRIS", tri_total, listed_total, "UNIQUE", unique_meshes, unique_tris, changes["uniqueMeshes"], "INSTANCE_ERR", instance_errors, own_but_shared)
    print("FINISH", json.dumps(used), "NOT_IN_HOLD", not_in_habitat, "EMISSIVE", emissive_new)

    def worse(c):
        """The smallest capsule gap of the line must not shrink, nor its narrowest point; nothing new may hang below
        z 250 over it (the lowest existing overhead on the aisle, the door headers)."""
        narrower = c["minClearWidthAfterCm"]["value"] < c["minClearWidthBeforeCm"]["value"] and c["minClearWidthAfterCm"]["value"] < 300
        return c["minGapAfterCm"]["value"] < c["minGapBeforeCm"]["value"] or c["minHeadroomZAfter"]["value"] < min(249.9, c["minHeadroomZBefore"]["value"]) or narrower
    fail = dict(bad=bool(bad), unsupported=bool(unsupported), loose=bool(loose), portal=bool(in_portal), keep=bool(keep_hits or on_replaced),
                cargo=bool(fixed_on_cargo or fixed_touching_cargo), neighbour=bool(h02_overlap),
                capsule=worse(aisle) or worse(loaded) or worse(side["port"]) or worse(side["starboard"]),
                deck=bool(worst_rise) and deck_rise[worst_rise] > STEP_Z, lights=bool(blocked),
                base=bool(base_changed or mats_changed) or worst[0] > 0.01,
                count=tri_total != listed_total or tri_total != changes["triangleDelta"] or unique_meshes != changes["uniqueMeshes"]
                or bool(instance_errors or own_but_shared), finish=bool(not_in_habitat or emissive_new))
    result["failed"] = {k: v for k, v in fail.items() if v}
    (PKG / "check.json").write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    if any(fail.values()):
        raise ValueError(("C01 check failed", result["failed"]))
    print("C01 CHECK PASSED")


verify()
