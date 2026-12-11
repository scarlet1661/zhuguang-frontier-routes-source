"""Independent check of K01-HAB-H22-cloth.blend and weights/ against the baseline survey in context/.

blender --python h22_check.py -- <package dir>

1. inventory and emit-convention integrity of the library (every shell closed, outward, positive volume)
2. rest pose: triangle overlap of every H22 object (shrunk 0.006 cm along its normals, so that a touching face is not a
   crossing) with every row the baseline added, every ship part of the baseline file that is not retired, every client
   readback part that is not retired (it stands for the ship part where both exist) and every other H22 object; the
   two baseline objects H22 replaces are left out. Each cloth is also tested against itself
3. keep-out boxes of the baseline: an H22 object may only be in a box that the object it replaces is in as well
4. contacts: the surfaces each row names, with the measured gap (vertex to surface, both ways: an upper bound)
5. cloth: weft and warp lengths re-measured from the mesh, share of flat area
6. limit poses: the curtain foot swung by the delivered weights, the stool cushion pressed and the backrest leaned
   on, each as a deformed mesh against the same surroundings
Writes check.json and prints H22 CHECK PASSED or the failures.
"""
import hashlib
import json
import math
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

UV = {"Satin1033": "Turned steel", "Anodic1036": "Surface", "Twill1036": "Surface", "Linen1032": "Wet fit"}
SHRINK = 0.006
NEAR = 3.0
SWAY_STEPS = [2, 4, 6, 8, 10, 12, 15]
SWAY_LIMIT = 6                                 # degrees, the limit H22 recommends: must pass in all four directions
PRESS_STEPS = [1.0, 2.0, 3.0, 4.0]
PRESS_LIMIT = 3.0
LEAN_STEPS = [1.0, 2.0, 3.0]
LEAN_LIMIT, EDGE_LIMIT = 2.0, 1.0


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


def self_hits(verts, tris):
    """Triangle pairs of one mesh that overlap without sharing a vertex."""
    bvh = tree(verts, tris)
    return sum(1 for a, b in bvh.overlap(bvh) if a < b and not set(tris[a].tolist()) & set(tris[b].tolist()))


def partners(verts, tris, others, skip=()):
    lo, hi = verts.min(0), verts.max(0)
    mine = tree(verts, tris)
    found = {}
    for name, o in others.items():
        if name in skip or (hi < o["lo"]).any() or (lo > o["hi"]).any():
            continue
        if "tree" not in o:
            o["tree"] = tree(o["v"], o["t"])
        hits = mine.overlap(o["tree"])
        if hits:
            found[name] = len(hits)
    return found


def in_box(n, k):
    """Any vertex of n inside the box k, or any triangle of n through its faces."""
    if (n["hi"] < k["lo"]).any() or (n["lo"] > k["hi"]).any():
        return False
    if ((n["v"] > k["lo"]) & (n["v"] < k["hi"])).all(1).any():
        return True
    return bool(tree(n["v"], n["t"]).overlap(tree(k["v"], k["t"])))


def rotate(points, pivot, axis, angles):
    """Each point about the axis ('x' or 'y') through pivot by its own angle (radians)."""
    p = points - pivot
    c, s = np.cos(angles), np.sin(angles)
    out = p.copy()
    if axis == "x":
        out[:, 1], out[:, 2] = p[:, 1] * c - p[:, 2] * s, p[:, 1] * s + p[:, 2] * c
    else:
        out[:, 0], out[:, 2] = p[:, 0] * c + p[:, 2] * s, -p[:, 0] * s + p[:, 2] * c
    return out + pivot


def main():
    package = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    library = package / "K01-HAB-H22-cloth.blend"
    change = json.loads((package / "changes-h22.json").read_text(encoding="utf8"))
    base = json.loads((package / "context/baseline.json").read_text(encoding="utf8"))
    back = json.loads((package / "context/readback.json").read_text(encoding="utf8"))
    fails = []
    result = dict(ticket=change["ticket"], library=library.name, librarySHA256=digest(library))
    if result["librarySHA256"] != change["librarySHA256"]:
        fails.append("changes-h22.json was written for another library")
    if base["sourceSHA256"] != change["baseline"]["modelSHA256"]:
        fails.append("context and changes name different baselines")
    replaced = {d["object"]: d["replacedBy"] for d in change["delete"]}
    base_rows = {r["object"]: r for r in base["objects"]}
    for name in replaced:
        if name not in base_rows or not base_rows[name]["inChanges"]:
            fails.append(f"delete list: {name} is not a row of the baseline")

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
    if set(inventory["objects"]) & set(base_rows):
        fails.append("an H22 object name already exists in the baseline")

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
        uv = np.array([tuple(d.uv) for d in mesh.uv_layers[0].data]) if mesh.uv_layers else np.zeros((0, 2))
        problems = []
        if any(n != 2 for n in edges.values()):
            problems.append("not manifold")
        if min(volumes) <= 0:
            problems.append(f"shell volume {min(volumes)}")
        if len(volumes) != row["shells"]:
            problems.append(f"{len(volumes)} shells, row says {row['shells']}")
        if not np.allclose(np.array(obj.matrix_world), np.eye(4), atol=1e-7):
            problems.append("transform")
        if [m.name for m in mesh.materials] != [row["finish"]] or row["materialSlots"] != [row["finish"]]:
            problems.append("material")
        if [l.name for l in mesh.uv_layers] != [UV[row["finish"]]] or row["uvLayer"] != UV[row["finish"]]:
            problems.append(f"uv layers {[l.name for l in mesh.uv_layers]}")
        if len(tris) != row["triangles"] or not np.allclose(co.min(0), row["boundsMin"], atol=2e-4) or not np.allclose(co.max(0), row["boundsMax"], atol=2e-4):
            problems.append("row does not describe the mesh")
        if obj.name.split(" | ")[:2] != ["H22", row["zone"]] or row["action"] != "add":
            problems.append("name, zone or action")
        if sorted(g.name for g in obj.vertex_groups) != row["vertexGroups"]:
            problems.append("vertex groups")
        if problems:
            bad.append((obj.name, problems))
        groups = {}
        for g in obj.vertex_groups:
            w = np.zeros(len(co))
            for v in mesh.vertices:
                for e in v.groups:
                    if e.group == g.index:
                        w[v.index] = e.weight
            groups[g.name] = w
        new[obj.name] = dict(v=co, t=tris, n=normals, shrunk=co - SHRINK * normals, lo=co.min(0), hi=co.max(0), volumes=volumes, finish=row["finish"], zone=row["zone"],
                             groups=groups, uvSpan=[np.round(uv.min(0), 4).tolist(), np.round(uv.max(0), 4).tolist()])
    result["integrity"] = dict(objects=len(new), shells=sum(len(n["volumes"]) for n in new.values()), problems=bad,
                               smallestShellVolumeCm3=round(min(min(n["volumes"]) for n in new.values()), 6),
                               volumeCm3={k.split(" | ", 1)[1]: round(sum(n["volumes"]), 3) for k, n in new.items()},
                               trianglesByFinish={f: int(sum(len(n["t"]) for n in new.values() if n["finish"] == f)) for f in sorted({n["finish"] for n in new.values()})},
                               uvSpan={k.split(" | ", 1)[1]: n["uvSpan"] for k, n in new.items()},
                               uvRule="Twill1036 'Surface' and Linen1032 'Wet fit' carry developed cloth coordinates like the two baseline objects they replace; "
                                      "Satin1033 'Turned steel' and Anodic1036 'Surface' the baseline formulas")
    fails += [f"{name}: {p}" for name, p in bad]

    # ---- the surroundings ------------------------------------------------------------------------------------------
    arrays = np.load(package / "context/baseline.npz")
    readback = np.load(package / "context/readback.npz")
    retired = set(base["retire"])
    old, keep_out, counts = {}, {}, dict(baselineRows=0, baselineRowsReplacedByH22=0, shipPartsFromBaselineFile=0, retiredShipPartsLeftOut=0, clientReadbackParts=0, shipPartsStoodInForByReadback=0, labels=0)
    live = {k for k, p in back["parts"].items() if not p["retired"]}
    for ident in live:
        v, t = readback[ident + "_v"].astype(float), readback[ident + "_t"]
        old[ident] = dict(v=v, t=t, lo=v.min(0), hi=v.max(0))
        counts["clientReadbackParts"] += 1
    gone = {}
    for row in base["objects"]:
        v = arrays[row["key"] + "_v"].astype(float)
        entry = dict(v=v, t=arrays[row["key"] + "_t"], lo=v.min(0), hi=v.max(0))
        name = row["object"]
        if name.startswith("keep-out"):
            keep_out[name] = entry
        elif name in replaced:
            gone[name] = entry
            counts["baselineRowsReplacedByH22"] += 1
        elif row["inChanges"]:
            old[name] = entry
            counts["baselineRows"] += 1
        else:
            ident = re.match(r"(?:text_)?(w?part_\d+)", name)
            key = name.split(" | ")[0]
            if ident and ident.group(1) in retired:
                counts["retiredShipPartsLeftOut"] += 1
                continue
            if ident and ident.group(1) in live and not name.startswith("text_"):
                counts["shipPartsStoodInForByReadback"] += 1
                continue
            if name.startswith("text_"):
                counts["labels"] += 1
            else:
                counts["shipPartsFromBaselineFile"] += 1
            old[key if key not in old else name] = entry
    result["testedAgainst"] = dict(counts, h22Objects=len(new), keepOutObjects=len(keep_out), box=base["box"])

    # ---- 2. rest pose ------------------------------------------------------------------------------------------------
    crossings, pairs = [], 0
    names = list(new)
    for i, name in enumerate(names):
        n = new[name]
        for other, count in partners(n["shrunk"], n["t"], old).items():
            crossings.append(dict(h22=name, other=other, trianglePairs=count))
        mine = tree(n["shrunk"], n["t"])
        for other in names[i + 1:]:
            o = new[other]
            if (n["hi"] < o["lo"]).any() or (n["lo"] > o["hi"]).any():
                continue
            pairs += 1
            hits = mine.overlap(tree(o["shrunk"], o["t"]))
            if hits:
                crossings.append(dict(h22=name, other=other, trianglePairs=len(hits)))
    cloths = [k for k, r in rows.items() if "cloth" in r]
    own = {k.split(" | ", 1)[1]: self_hits(new[k]["v"], new[k]["t"]) for k in cloths}
    result["rest"] = dict(method=f"H22 mesh shrunk {SHRINK} cm along vertex normals, triangle overlap", h22PairsTested=pairs, crossings=crossings,
                          clothAgainstItself=dict(method="unshrunk mesh against itself, triangle pairs without a common vertex", trianglePairs=own))
    if crossings:
        fails.append(f"{len(crossings)} crossings in the rest pose")
    if any(own.values()):
        fails.append(f"cloth crosses itself: {own}")

    # ---- 3. keep-outs ------------------------------------------------------------------------------------------------
    entered = {}
    for name, n in new.items():
        was = [k for k, r in replaced.items() if r.split(" | ")[1] == n["zone"]]
        for label, k in keep_out.items():
            if not in_box(n, k):
                continue
            before = [g for g in was if in_box(gone[g], k)]
            entered.setdefault(label, dict(box=[np.round(k["lo"], 2).tolist(), np.round(k["hi"], 2).tolist()], h22=[], alsoEnteredByTheReplacedObject=[]))
            entered[label]["h22"].append(name.split(" | ", 1)[1])
            entered[label]["alsoEnteredByTheReplacedObject"] = sorted(set(entered[label]["alsoEnteredByTheReplacedObject"]) | set(before))
            if not before:
                fails.append(f"{name} is in {label}, the object it replaces is not")
    result["keepOuts"] = dict(tested=len(keep_out), rule="a keep-out box is the bounding box of a mesh the client carries in place of a ship part; tested by vertices inside the box and triangles through its faces; H22 may be in a box only where the baseline object it replaces is, "
                                                         "and the real meshes of those parts are in the overlap test of 2", entered=entered)

    # ---- 4. contacts -------------------------------------------------------------------------------------------------
    table = []
    everything = dict(old)
    everything.update(new)
    for name, n in new.items():
        row = rows[name]
        seats = []
        for target, limit in row["rests"]:
            if target not in everything:
                fails.append(f"{name}: {target} is not in the survey")
                continue
            d = gap(n, everything[target])
            seats.append(dict(on=target, gapCm=round(d, 4), limitCm=limit))
            if d > limit:
                fails.append(f"{name} does not touch {target}: {d:.4f}")
        claimed = {t for t, _ in row["rests"]}
        others = [(gap(n, o), k) for k, o in old.items() if k not in claimed and not ((n["lo"] - NEAR > o["hi"]).any() or (o["lo"] - NEAR > n["hi"]).any())]
        others.sort()
        table.append(dict(object=name.split(" | ", 1)[1], contacts=seats, alsoTouching=sorted(k for d, k in others if d < .011),
                          nearestOthers=[dict(object=k, gapCm=round(d, 3)) for d, k in others[:6] if d < NEAR],
                          lowestZ=round(float(n["lo"][2]), 4), highestZ=round(float(n["hi"][2]), 4)))
    result["contacts"] = table
    result["contactNote"] = f"gaps are vertex-to-surface, both ways: an upper bound of the true gap; only gaps under {NEAR} cm are listed. Curved contacts (cloth on the 16- and 24-sided pins and bar) have a limit of .03 cm"

    # ---- 5. cloth ----------------------------------------------------------------------------------------------------
    cloth = {}
    for name in cloths:
        n, row = new[name], rows[name]
        r, c = row["grid"]["rows"], row["grid"]["columns"]
        front, rear = n["v"][:r * c].reshape(r, c, 3), n["v"][r * c:2 * r * c].reshape(r, c, 3)
        mid = (front + rear) / 2
        weft = np.linalg.norm(np.diff(mid, axis=1), axis=2).sum(1)
        warp = np.linalg.norm(np.diff(mid, axis=0), axis=2).sum(0)
        ply = np.linalg.norm(front - rear, axis=2)
        a, b, d = (n["v"][n["t"][:, k]] for k in range(3))
        fn = np.cross(b - a, d - a)
        area = np.linalg.norm(fn, axis=1) / 2
        fn /= np.maximum(2 * area[:, None], 1e-12)
        flat = max(float(area[np.abs(fn @ axis) > math.cos(math.radians(1.0))].sum()) for axis in np.eye(3)) / float(area.sum())
        cloth[name.split(" | ", 1)[1]] = dict(weftLengthCm=[round(float(weft.min()), 3), round(float(weft.max()), 3)], warpLengthCm=[round(float(warp.min()), 3), round(float(warp.max()), 3)],
                                              plyThicknessCm=[round(float(ply.min()), 3), round(float(ply.max()), 3)], areaCm2=round(float(area.sum()) / 2, 1),
                                              largestShareOfAreaWithin1DegOfOneAxisPlane=round(flat, 4))
        if flat > .25:
            fails.append(f"{name}: {flat:.2f} of the area is one flat plane")
    result["cloth"] = cloth
    cur_name = next(k for k in new if k.endswith("tied curtain"))
    cur = new[cur_name]
    want, got = rows[cur_name]["cloth"], cloth[cur_name.split(" | ", 1)[1]]
    if abs(got["weftLengthCm"][0] - want["weftLengthCm"][0]) > .05 or abs(got["warpLengthCm"][1] - want["warpLengthCm"][1]) > .05:
        fails.append("curtain lengths differ from the row")

    # ---- 6. limit poses ----------------------------------------------------------------------------------------------
    spec = change["weights"]
    files = {k: np.load(package / v["file"]) for k, v in spec.items()}
    result["weightFiles"] = {v["file"]: digest(package / v["file"]) for v in spec.values()}
    w = cur["groups"]["sway"]
    if not np.allclose(files["curtain"]["sway"], w, atol=2e-6) or not np.allclose(files["curtain"]["position"], cur["v"], atol=2e-4):
        fails.append("curtain-sway.npz and the vertex group differ")
    pivot = np.array(spec["curtain"]["pivot"])
    if w[cur["v"][:, 2] >= pivot[2] - 1e-4].max() > 0:
        fails.append("sway weight at or above the belt")
    surroundings = dict(old)
    surroundings.update({k: dict(v=n["v"], t=n["t"], lo=n["lo"], hi=n["hi"]) for k, n in new.items() if k != cur_name})
    sway = []
    for axis, label in (("x", "across the ship (rotation about X, foot moves in Y)"), ("y", "along the ship (rotation about Y, foot moves in X)")):
        for sign in (1, -1):
            steps, clear, broken = [], 0, False
            for deg in SWAY_STEPS:
                posed = rotate(cur["shrunk"], pivot, axis, math.radians(sign * deg) * w)
                hits = partners(posed, cur["t"], surroundings)
                selfhit = self_hits(rotate(cur["v"], pivot, axis, math.radians(sign * deg) * w), cur["t"])
                foot = rotate(cur["v"], pivot, axis, math.radians(sign * deg) * w)
                low = foot[foot[:, 2] < foot[:, 2].min() + 3]
                steps.append(dict(degrees=sign * deg, crossings=hits, selfTrianglePairs=selfhit, footShiftCm=[round(float((low - cur["v"][foot[:, 2] < foot[:, 2].min() + 3]).mean(0)[k]), 2) for k in range(3)],
                                  footLowestZ=round(float(foot[:, 2].min()), 3)))
                if hits or selfhit:
                    broken = True
                elif not broken:
                    clear = deg
            limit_pose = dict(v=rotate(cur["v"], pivot, axis, math.radians(sign * SWAY_LIMIT) * w), t=cur["t"])
            limit_pose.update(lo=limit_pose["v"].min(0), hi=limit_pose["v"].max(0))
            near = sorted((gap(limit_pose, o), k) for k, o in old.items() if not ((limit_pose["lo"] - NEAR > o["hi"]).any() or (o["lo"] - NEAR > limit_pose["hi"]).any()))
            sway.append(dict(mode=label, sign=sign, largestClearDegrees=clear, steps=steps,
                             nearestAtLimit=[dict(object=k, gapCm=round(d, 3)) for d, k in near[:5]]))
            if clear < SWAY_LIMIT:
                fails.append(f"curtain sway {label} {sign:+d}: clear only to {clear} deg")
    result["curtainSway"] = dict(recommendedLimitDegrees=SWAY_LIMIT, pivot=pivot.tolist(), formula=spec["curtain"]["formula"],
                                 method="curtain deformed by the weights (shrunk as in 2), triangle overlap with the surroundings and with itself; largestClearDegrees = last step with every smaller step clear",
                                 poses=sway)

    # stool cushion
    cv, ct = arrays[base_rows[spec["cushion"]["target"]]["key"] + "_v"].astype(float), arrays[base_rows[spec["cushion"]["target"]]["key"] + "_t"]
    f = files["cushion"]
    if not np.allclose(f["position"], cv, atol=2e-4):
        fails.append("stool-cushion.npz positions are not the baseline object's")
    cx, cy = spec["cushion"]["centre"]
    seated = np.exp(-((cv[:, 0] - cx) / 15) ** 2 - ((cv[:, 1] - cy) / 13) ** 2)
    rest_hits = partners(cv, ct, old, skip=(spec["cushion"]["target"],))
    top = f["press"] > .999
    presses = []
    for depth in PRESS_STEPS:
        for label, foot in (("uniform", np.ones(len(cv))), ("seated", seated)):
            posed = cv.copy()
            posed[:, 2] -= depth * f["press"] * foot
            posed += f["bulgeDirection"] * (.18 * depth * f["bulge"] * foot.max())[:, None]
            hits = partners(posed, ct, old, skip=(spec["cushion"]["target"],))
            fresh = {k: v for k, v in hits.items() if k not in rest_hits}
            a, b, d = (posed[ct[:, k]] for k in range(3))
            a0, b0, d0 = (cv[ct[:, k]] for k in range(3))
            flipped = int((np.einsum("ij,ij->i", np.cross(b - a, d - a), np.cross(b0 - a0, d0 - a0)) <= 0).sum())
            presses.append(dict(depthCm=depth, footprint=label, newCrossings=fresh, trianglesTurnedOver=flipped, selfTrianglePairs=self_hits(posed, ct),
                                foamLeftOverBoardCm=round(float((posed[top, 2] - spec["cushion"]["boardTopZ"]).min()), 3),
                                sideBulgeCm=round(float(np.linalg.norm((posed - cv)[:, :2], axis=1).max()), 3),
                                boundsMin=np.round(posed.min(0), 3).tolist(), boundsMax=np.round(posed.max(0), 3).tolist()))
            if depth <= PRESS_LIMIT and (fresh or flipped):
                fails.append(f"cushion press {depth} {label}: {fresh} {flipped}")
    rest_self = self_hits(cv, ct)
    result["cushionPress"] = dict(target=spec["cushion"]["target"], recommendedLimitCm=PRESS_LIMIT, formula=spec["cushion"]["formula"],
                                  restPose=dict(touchingOrCrossingInTheBaseline=rest_hits, selfTrianglePairs=rest_self,
                                                note="the cushion as it stands in the baseline, unshrunk: these pairs exist before any load and are not H22's"),
                                  poses=presses)

    # backrest
    bv, bt = readback[spec["backrest"]["target"] + "_v"].astype(float), readback[spec["backrest"]["target"] + "_t"]
    f = files["backrest"]
    if not np.allclose(f["position"], bv, atol=2e-4):
        fails.append("backrest.npz positions are not the readback's")
    rest_hits = partners(bv, bt, old, skip=(spec["backrest"]["target"],))
    me = dict(v=bv, t=bt, lo=bv.min(0), hi=bv.max(0))
    around = sorted((gap(me, o), k) for k, o in old.items() if k != spec["backrest"]["target"] and (k.startswith("H18 | Sleep") or k in ("part_00147", "part_00146", "part_00155", "part_00152", "part_00154"))
                    and not ((me["lo"] - NEAR > o["hi"]).any() or (o["lo"] - NEAR > me["hi"]).any()))
    leans = []
    for depth in LEAN_STEPS:
        for lift in (0.0, EDGE_LIMIT):
            posed = bv.copy()
            posed[:, 1] -= depth * f["lean"]
            posed[:, 2] += lift * f["lowerEdge"]
            hits = partners(posed, bt, old, skip=(spec["backrest"]["target"],))
            fresh = {k: v for k, v in hits.items() if k not in rest_hits}
            a, b, d = (posed[bt[:, k]] for k in range(3))
            a0, b0, d0 = (bv[bt[:, k]] for k in range(3))
            flipped = int((np.einsum("ij,ij->i", np.cross(b - a, d - a), np.cross(b0 - a0, d0 - a0)) <= 0).sum())
            leans.append(dict(leanCm=depth, lowerEdgeLiftCm=lift, newCrossings=fresh, trianglesTurnedOver=flipped,
                              padLeftToTheWallCm=round(float((posed[f["lean"] > .5, 1] - bv[:, 1].min()).min()), 3)))
            if depth <= LEAN_LIMIT and (fresh or flipped):
                fails.append(f"backrest lean {depth} lift {lift}: {fresh} {flipped}")
    result["backrestLean"] = dict(target=spec["backrest"]["target"], recommendedLimitCm=dict(lean=LEAN_LIMIT, lowerEdgeLift=EDGE_LIMIT), formula=spec["backrest"]["formula"],
                                  restPose=dict(touchingOrCrossingInTheBaseline=rest_hits, gapsToBeddingAndBerthCm=[dict(object=k, gapCm=round(d, 3)) for d, k in around],
                                                note="the client mesh as read back, unshrunk, against the baseline: pairs listed here exist today and are not H22's"),
                                  poses=leans)

    result["triangles"] = change["triangles"]
    result["fails"] = fails
    (package / "check.json").write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    for key in ("inventory", "integrity", "testedAgainst", "rest", "keepOuts", "cloth", "triangles"):
        print(key, json.dumps(result[key], ensure_ascii=False))
    for entry in table:
        print("contact", json.dumps(entry, ensure_ascii=False))
    for pose in sway:
        print("sway", pose["mode"][:16], pose["sign"], "clear to", pose["largestClearDegrees"], [(s["degrees"], s["crossings"], s["selfTrianglePairs"], s["footShiftCm"]) for s in pose["steps"]], pose["nearestAtLimit"])
    print("cushion", json.dumps(result["cushionPress"], ensure_ascii=False))
    print("backrest", json.dumps(result["backrestLean"], ensure_ascii=False))
    print("H22 CHECK PASSED" if not fails else "H22 CHECK FAILED\n" + "\n".join(fails))


if __name__ == "__main__":
    main()
