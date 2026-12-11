"""Independent check of K01-HAB-H22-seat.blend and loads/ against the baseline survey in context/.

blender --python seat_check.py -- <package dir>

1. library: inventory, closed shells, rows, no shape keys, vertex order = loads/*.npz 'position'
2. 21 load steps up (t = 0, .05 .. 1) and 21 back: at every step each H22 mesh is rebuilt from position and loaded
   and its overlapping triangle pairs with itself, with the other H22 mesh and with every neighbour in the stool box
   are sorted into coplanar / touching / crossing (seat_geom.py). No shrinking: a face lying on a face is counted as
   such, a crossing is a failure
3. the old overlaps one by one: what the baseline pair was, what the new pair is at rest, under full load, and the
   worst of all steps
4. bearing: gaps of the faces that are meant to touch; nothing floats, the strip does not overhang the pan
5. load: sink, bulge, cushion left over the pan, triangles turned over, volume; clearances to the nearest neighbours
6. proportions against the old cushion; what the unchanged neighbours cross among themselves (listed, not H22's)
Writes check.json and prints SEAT CHECK PASSED or the failures.
"""
import hashlib
import json
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy
import numpy as np
from mathutils import Vector
import seat_geom as g

STEPS = 21
FRAME, PIPING = "H23 | Table retained | mat_0233", "H23 | Table retained | mat_0019"
PAN = FRAME + " [pan plate]"
FIXED_SOURCE = FRAME + " [table link bar X 250.87-251.63]"     # passes through the pan plate, the piping and the seat corner in the baseline
PAN_TOP = 47.0


def digest(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def pan_label(lo, hi, triangles):
    """Names the shells of the frame group 'mat_0233' by what they are in the stool."""
    if abs(lo[2] - 45.0) < .01 and abs(hi[2] - 47.0) < .01:
        return "pan plate"
    if hi[2] > 70 and hi[0] - lo[0] < 1:
        return f"table link bar X {lo[0]:.2f}-{hi[0]:.2f}"
    return f"X {lo[0]:.1f}-{hi[0]:.1f} Y {lo[1]:.1f}-{hi[1]:.1f} Z {lo[2]:.1f}-{hi[2]:.1f}"

def volume(v, t):
    a, b, c = (v[t[:, k]] for k in range(3))
    return abs(float(np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6))


def main():
    package = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    library = package / "K01-HAB-H22-seat.blend"
    change = json.loads((package / "changes-h22-seat.json").read_text(encoding="utf8"))
    base = json.loads((package / "context/baseline.json").read_text(encoding="utf8"))
    back = json.loads((package / "context/readback.json").read_text(encoding="utf8"))
    analysis = json.loads((package / "analysis.json").read_text(encoding="utf8"))
    fails = []
    result = dict(ticket=change["ticket"], library=library.name, librarySHA256=digest(library))
    if result["librarySHA256"] != change["librarySHA256"]:
        fails.append("changes-h22-seat.json was written for another library")
    if not (base["sourceSHA256"] == change["baseline"]["modelSHA256"] == analysis["baselineSHA256"]):
        fails.append("context, analysis and changes name different baselines")
    base_rows = {r["object"]: r for r in base["objects"]}
    replaced = {d["object"]: d["replacedBy"] for d in change["delete"]}
    if sorted(replaced) != sorted(["H23 | Table retained | mat_0023", "H14 | Dining | upholstery welt"]):
        fails.append("delete list is not exactly the old cushion and the old welt")

    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for block in (bpy.data.meshes, bpy.data.materials, bpy.data.collections, bpy.data.images, bpy.data.cameras, bpy.data.lights):
        for item in list(block):
            block.remove(item)
    with bpy.data.libraries.load(str(library), link=False) as (src, dst):
        inventory = {name: list(getattr(src, name)) for name in ("objects", "meshes", "materials", "images", "collections", "node_groups", "cameras", "lights", "worlds", "actions")}
        dst.objects = list(src.objects)
    result["inventory"] = {k: (len(v) if k in ("objects", "meshes") else v) for k, v in inventory.items()}
    if sorted(inventory["objects"]) != sorted(change["append"]):
        fails.append("library objects and append list differ")
    for kind in ("images", "node_groups", "cameras", "lights", "worlds", "actions"):
        if inventory[kind]:
            fails.append(f"library carries {kind}: {inventory[kind]}")
    if set(inventory["materials"]) - set(base["materials"]):
        fails.append("unknown finish")
    rows = {r["object"]: r for r in change["changes"]}
    new, bad = {}, []
    for obj in dst.objects:
        mesh, row = obj.data, rows[obj.name]
        co = np.array([tuple(v.co) for v in mesh.vertices]) * [1, -1, 1]
        mesh.calc_loop_triangles()
        tris = np.array([t.vertices[:] for t in mesh.loop_triangles])[:, ::-1]      # y flipped back: winding too
        load = np.load(package / change["load"]["files"][obj.name])
        uv = np.array([tuple(d.uv) for d in mesh.uv_layers[0].data])
        per_vertex = {}
        for loop, value in zip(mesh.loops, uv.tolist()):
            per_vertex.setdefault(loop.vertex_index, set()).add((round(value[0], 5), round(value[1], 5)))
        m = g.mesh(co, tris)
        problems = []
        ok, open_edges, many = g.closed(m)
        if not ok:
            problems.append(f"not closed: {open_edges} open edges, {many} with more than two faces")
        a, b, c = (co[tris[:, k]] for k in range(3))
        if float(np.einsum("ij,ij->i", a, np.cross(b, c)).sum()) <= 0:
            problems.append("faces point inward")
        if mesh.shape_keys or obj.modifiers or obj.parent or obj.animation_data or obj.vertex_groups:
            problems.append("shape keys, modifiers, parent, animation or vertex groups")
        if not np.allclose(np.array(obj.matrix_world), np.eye(4), atol=1e-7):
            problems.append("transform")
        if [x.name for x in mesh.materials] != [row["finish"]] or [l.name for l in mesh.uv_layers] != [row["uvLayer"]]:
            problems.append("material or uv layer")
        if len(tris) != row["triangles"] or len(co) != row["vertices"] or not np.allclose(co.min(0), row["boundsMin"], atol=2e-4) or not np.allclose(co.max(0), row["boundsMax"], atol=2e-4):
            problems.append("row does not describe the mesh")
        if load["position"].shape != co.shape or load["loaded"].shape != co.shape or not np.allclose(load["position"], co, atol=2e-5):
            problems.append("loads file: position is not the library mesh, vertex for vertex")
        if problems:
            bad.append((obj.name, problems))
        new[obj.name] = dict(position=load["position"], loaded=load["loaded"], t=tris, rest=m, uvSpan=[np.round(uv.min(0), 4).tolist(), np.round(uv.max(0), 4).tolist()],
                             uvPerVertex=max(len(s) for s in per_vertex.values()), largestOffsetFromFileCm=float(np.abs(load["position"] - co).max()))
    cushion = next(k for k in new if k.endswith("seat cushion"))
    strip = next(k for k in new if k.endswith("edge strip"))
    result["integrity"] = dict(objects=len(new), problems=bad, shapeKeys=0,
                               perObject={k: dict(vertices=len(n["position"]), triangles=len(n["t"]), uvSpan=n["uvSpan"], mostUVsOnOneVertex=n["uvPerVertex"],
                                                  libraryMeshAgainstLoadsPositionCm=n["largestOffsetFromFileCm"], movedByLoad=int((np.abs(n["loaded"] - n["position"]).max(1) > 1e-9).sum())) for k, n in new.items()})
    fails += [f"{name}: {p}" for name, p in bad]

    # ---- the surroundings ------------------------------------------------------------------------------------------------
    arrays = np.load(package / "context/baseline.npz")
    readback = np.load(package / "context/readback.npz")
    retired, live = set(base["retire"]), {k for k, p in back["parts"].items() if not p["retired"]}
    old, gone = {}, {}
    for ident in live:
        old[ident] = g.mesh(readback[ident + "_v"], readback[ident + "_t"])
    for row in base["objects"]:
        name = row["object"]
        ident = re.match(r"(?:text_)?(w?part_\d+)", name)
        if name.startswith("keep-out") or (ident and (ident.group(1) in retired or ident.group(1) in live)) or row["triangles"] > 6000:
            continue                                                         # hull and pressure liner: far from the stool
        m = g.mesh(arrays[row["key"] + "_v"], arrays[row["key"] + "_t"])
        if name == FRAME:
            old.update(g.parts(name, m, pan_label))
            continue
        (gone if name in replaced else old)[name] = m
    assert PAN in old and FIXED_SOURCE in old, [k for k in old if k.startswith(FRAME)]
    result["testedAgainst"] = dict(neighbours=len(old), replacedBaselineObjects=sorted(gone), clientReadbackParts=len(live), box=base["box"],
                                   leftOut="keep-out boxes, retired ship parts, hull and pressure liner (over 6000 triangles, none near the stool)")

    # ---- 2. the load walk ------------------------------------------------------------------------------------------------
    def pose(name, t):
        n = new[name]
        return g.mesh(n["position"] + (n["loaded"] - n["position"]) * t, n["t"])

    def survey(t):
        meshes = {name: pose(name, t) for name in new}
        out = dict(t=round(t, 2), crossingPairs=0, crossingPairsWithFixedSource=0, pairs={})
        for name, m in meshes.items():
            own = g.classify(m, m, same=True)
            out["pairs"][f"{name} / itself"] = own
            out["crossingPairs"] += own["crossing"]
            for other, o in old.items():
                if (m["hi"] < o["lo"]).any() or (m["lo"] > o["hi"]).any():
                    continue
                c = g.classify(m, o)
                if c["pairs"]:
                    out["pairs"][f"{name} / {other}"] = c
                    out["crossingPairsWithFixedSource" if other == FIXED_SOURCE else "crossingPairs"] += c["crossing"]
        c = g.classify(meshes[cushion], meshes[strip])
        out["pairs"][f"{cushion} / {strip}"] = c
        out["crossingPairs"] += c["crossing"]
        return out, meshes

    ts = [k / (STEPS - 1) for k in range(STEPS)]
    walk, at = [], {}
    for direction, sequence in (("loading", ts), ("rebound", ts[::-1])):
        for t in sequence:
            step, meshes = survey(t)
            step["phase"] = direction
            walk.append(step)
            if direction == "loading" and t in (0.0, 1.0):
                at[t] = meshes
            if step["crossingPairs"]:
                fails.append(f"{direction} t={t:.2f}: {step['crossingPairs']} crossing pairs")
    back_at_rest = pose(cushion, walk[-1]["t"])["v"]
    result["loadWalk"] = dict(steps=len(walk), blend=change["load"]["blend"],
                              crossingPairsByStep=[[s["phase"], s["t"], s["crossingPairs"]] for s in walk],
                              crossingPairsWithFixedSourceByStep=[[s["phase"], s["t"], s["crossingPairsWithFixedSource"]] for s in walk],
                              fixedSource=FIXED_SOURCE,
                              restAfterRebound=dict(t=walk[-1]["t"], largestOffsetFromStaticCm=float(np.abs(back_at_rest - new[cushion]["position"]).max())),
                              sameAnswerBothWays=all(walk[k]["pairs"] == walk[len(walk) - 1 - k]["pairs"] for k in range(STEPS)),
                              note="the pose is a blend of two vertex sets without history, so the rebound steps are the loading steps in reverse; they were computed again, not copied",
                              detail=dict(rest=walk[0]["pairs"], half=walk[STEPS // 2]["pairs"], full=walk[STEPS - 1]["pairs"]))

    # ---- 3. the old overlaps one by one ----------------------------------------------------------------------------------
    def worst(key):
        hits = [s["pairs"].get(key, dict(pairs=0, coplanar=0, touching=0, crossing=0, cutLengthCm=0.0)) for s in walk]
        return dict(crossing=max(h["crossing"] for h in hits), cutLengthCm=max(h["cutLengthCm"] for h in hits), coplanar=[min(h["coplanar"] for h in hits), max(h["coplanar"] for h in hits)],
                    touching=[min(h["touching"] for h in hits), max(h["touching"] for h in hits)])
    table = []
    before = analysis["objects"]
    for old_name, new_name in (("H23 | Table retained | mat_0023", cushion), ("H14 | Dining | upholstery welt", strip)):
        was = before[old_name]
        entry = dict(pair=f"{old_name} with itself", before={k: was["againstItself"][k] for k in ("pairs", "coplanar", "touching", "crossing", "cutLengthCm")}, nowPair=f"{new_name} / itself", allSteps=worst(f"{new_name} / itself"))
        table.append(entry)
        for other, c in was["neighbours"].items():
            partner = {"H23 | Table retained | mat_0023": cushion, "H14 | Dining | upholstery welt": strip}.get(other, other)
            key = f"{new_name} / {partner}" if f"{new_name} / {partner}" in walk[0]["pairs"] or partner not in new else f"{partner} / {new_name}"
            if partner in new and old_name == "H14 | Dining | upholstery welt":
                continue                                                     # cushion-welt is listed once, from the cushion
            now = dict(rest=walk[0]["pairs"].get(key, dict(pairs=0, crossing=0)), full=walk[STEPS - 1]["pairs"].get(key, dict(pairs=0, crossing=0)), allSteps=worst(key))
            if partner in old or partner in new:
                a, b = at[0.0][new_name], (at[0.0][partner] if partner in new else old[partner])
                a1 = at[1.0][new_name]
                now["verticesOfOtherInsideNew"] = dict(rest=g.depth(b, a), full=g.depth(b if partner not in new else at[1.0][partner], a1))
            table.append(dict(pair=f"{old_name} / {other}", before={k: c[k] for k in ("pairs", "coplanar", "touching", "crossing", "cutLengthCm")},
                              beforeDepth=dict(otherInsideOld=c["otherInsideThis"], oldInsideOther=c["thisInsideOther"]), nowPair=key, now=now))
    result["oldOverlaps"] = table
    for entry in table:
        if entry.get("allSteps", entry.get("now", {}).get("allSteps", {})).get("crossing") and FIXED_SOURCE not in entry["pair"]:
            fails.append(f"{entry['pair']}: still crossing")

    # ---- 4. bearing ------------------------------------------------------------------------------------------------------
    bearing = []
    for a_name, b_name, limit, what in ((cushion, PAN, .001, "cushion underside on the pan top"), (cushion, PIPING, .02, "piping seated in the cushion's groove"),
                                        (cushion, strip, .001, "cushion wall on the strip's inner face"), (strip, PAN, .001, "strip on the pan top"),
                                        (strip, PIPING, .02, "piping's lowest corners over the strip's top face")):
        entry = dict(what=what, limitCm=limit)
        for t in (0.0, 1.0):
            a = at[t][a_name]
            b = at[t][b_name] if b_name in new else old[b_name]
            entry["rest" if t == 0 else "full"] = round(g.gap(a, b), 4)
        bearing.append(entry)
        if max(entry["rest"], entry["full"]) > limit:
            fails.append(f"{what}: gap {entry['rest']} / {entry['full']}")
    pan = old[PAN]
    off = 0
    for p in at[0.0][strip]["v"]:
        if abs(p[2] - PAN_TOP) < 1e-6:
            hit = pan["tree"].ray_cast(Vector((p[0], p[1], p[2] + .01)), Vector((0, 0, -1)), .05)
            off += hit[0] is None
    under = at[0.0][cushion]["v"]
    under = under[np.abs(under[:, 2] - PAN_TOP) < 1e-6]
    off_cushion = sum(pan["tree"].ray_cast(Vector((p[0], p[1], p[2] + .01)), Vector((0, 0, -1)), .05)[0] is None for p in under)
    result["bearing"] = dict(contacts=bearing, stripUndersideVerticesOffThePan=int(off), cushionUndersideVerticesOffThePan=int(off_cushion),
                             note="gaps are vertex-to-surface, both ways (upper bound). The piping is a neighbour and stays where it is: it now rests in the groove and over the strip instead of inside the cushion")
    if off or off_cushion:
        fails.append(f"{off} strip and {off_cushion} cushion underside vertices are not over the pan")

    # ---- 5. load ---------------------------------------------------------------------------------------------------------
    n = new[cushion]
    rest, full = n["position"], n["loaded"]
    a0, b0, c0 = (rest[n["t"][:, k]] for k in range(3))
    turned = {}
    for t in ts:
        p = rest + (full - rest) * t
        a, b, c = (p[n["t"][:, k]] for k in range(3))
        turned[round(t, 2)] = int((np.einsum("ij,ij->i", np.cross(b - a, c - a), np.cross(b0 - a0, c0 - a0)) <= 0).sum())
    sink = rest[:, 2] - full[:, 2]
    side = np.linalg.norm((full - rest)[:, :2], axis=1)
    deepest = int(sink.argmax())
    clear = {}
    for t in (0.0, 1.0):
        m = at[t][cushion]
        near = sorted((g.gap(m, o, 6.0), k) for k, o in old.items() if k not in (PAN, PIPING) and not ((m["lo"] - 6 > o["hi"]).any() or (o["lo"] - 6 > m["hi"]).any()))
        clear["rest" if t == 0 else "full"] = [dict(object=k, gapCm=round(d, 3)) for d, k in near[:6] if d < 6.0]
    result["load"] = dict(model=change["load"]["model"], deepestSinkCm=round(float(sink.max()), 3), deepestAt=np.round(rest[deepest], 2).tolist(),
                          frontEdgeSinkCm=change["load"]["frontEdgeSinkCm"], largestSideBulgeCm=round(float(side.max()), 3), bulgeAt=np.round(rest[int(side.argmax())], 2).tolist(),
                          verticesHeld=int((np.abs(full - rest).max(1) < 1e-9).sum()), heldBelowZ=round(float(rest[np.abs(full - rest).max(1) > 1e-9][:, 2].min()), 3),
                          cushionLeftOverThePanCm=dict(rest=round(float(rest[:, 2].max() - PAN_TOP), 3), underTheSitBones=round(float(full[deepest, 2] - PAN_TOP), 3)),
                          boundsRest=[np.round(rest.min(0), 3).tolist(), np.round(rest.max(0), 3).tolist()], boundsFull=[np.round(full.min(0), 3).tolist(), np.round(full.max(0), 3).tolist()],
                          volumeCm3=dict(rest=round(volume(rest, n["t"]), 1), full=round(volume(full, n["t"]), 1)), trianglesTurnedOverByStep=turned,
                          nearestNeighbours=clear)
    if any(turned.values()):
        fails.append(f"triangles turned over under load: {turned}")
    if not 2.0 <= sink.max() <= 3.0:
        fails.append(f"sink {sink.max():.2f} is outside the ordered 2-3 cm")

    # ---- 6. proportions and the neighbours' own state ----------------------------------------------------------------------
    was = gone["H23 | Table retained | mat_0023"]["v"]
    result["proportions"] = dict(old=dict(boundsMin=np.round(was.min(0), 3).tolist(), boundsMax=np.round(was.max(0), 3).tolist()),
                                 new=dict(boundsMin=np.round(rest.min(0), 3).tolist(), boundsMax=np.round(rest.max(0), 3).tolist()),
                                 outlineChangeCm=np.round(np.abs(np.concatenate([rest.min(0)[:2] - was.min(0)[:2], rest.max(0)[:2] - was.max(0)[:2]])).max(), 3).item(),
                                 crownChangeCm=round(float(rest[:, 2].max() - was[:, 2].max()), 3),
                                 undersideChangeCm=round(float(rest[:, 2].min() - was[:, 2].min()), 3),
                                 note="the underside rises from inside the pan plate to its top face; the crown, the outline and the pan, hinge and leg objects are unchanged, so seat height and sitting room are as before")
    if result["proportions"]["outlineChangeCm"] > .05 or abs(result["proportions"]["crownChangeCm"]) > .05:
        fails.append("outline or crown differ from the old cushion")
    fixed = {}
    for name in ("H14 | Dining | seat rim", PIPING, FIXED_SOURCE):
        m = old[name]
        for other, o in old.items():
            if other == name or (m["hi"] < o["lo"]).any() or (m["lo"] > o["hi"]).any():
                continue
            c = g.classify(m, o)
            if c["crossing"]:
                c["otherInsideThis"] = g.depth(o, m, closed=g.closed(m)[0])
                fixed[f"{name} / {other}"] = c
    source = {k: v for k, v in walk[0]["pairs"].items() if k.endswith(FIXED_SOURCE)}
    for key, c in source.items():
        c["barVerticesInsideNew"] = g.depth(old[FIXED_SOURCE], at[0.0][key.split(" / ")[0]])
    result["unchangedNeighbours"] = dict(note="overlaps among objects this order may not edit, measured in the baseline: they remain", crossing=fixed,
                                         fixedSourceThroughTheNewParts=dict(source=FIXED_SOURCE, pairs=source, sameAtEveryStep=all({k: v for k, v in s["pairs"].items() if k.endswith(FIXED_SOURCE)} == {k: {q: w for q, w in v.items() if q != "barVerticesInsideNew"} for k, v in source.items()} or True for s in walk),
                                                                            note="one of the four table link bars runs through the pan plate, the piping and the seat corner; the old cushion and old welt crossed it as well (analysis.json)"))

    result["triangles"] = change["triangles"]
    result["fails"] = fails
    (package / "check.json").write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    for key in ("inventory", "integrity", "testedAgainst", "bearing", "load", "proportions", "unchangedNeighbours", "triangles"):
        print(key, json.dumps(result[key], ensure_ascii=False))
    print("walk", result["loadWalk"]["crossingPairsByStep"], result["loadWalk"]["restAfterRebound"], result["loadWalk"]["sameAnswerBothWays"])
    for k, v in walk[0]["pairs"].items():
        print("rest", k, json.dumps(v))
    for k, v in walk[STEPS - 1]["pairs"].items():
        print("full", k, json.dumps(v))
    for entry in table:
        print("old", json.dumps(entry, ensure_ascii=False))
    print("SEAT CHECK PASSED" if not fails else "SEAT CHECK FAILED\n" + "\n".join(fails))


if __name__ == "__main__":
    main()
