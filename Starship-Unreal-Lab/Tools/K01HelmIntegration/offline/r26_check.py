"""R26 checks: material-only collar edits, new fasteners and welt against the scene,
door sweep and walking capsule. Base mode records R25 fingerprints for comparison."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "fit"))
import door_glass_clearance as stock
import r24_cabin as room

R25 = room.OUT.parent / "R25"
OUT = room.OUT.parent / "R26"
LINER = {"port": "R24 | port bulkhead liner with service aperture and toe draw",
         "starboard": "R24 | starboard bulkhead liner with service aperture and toe draw"}
WELT = "R26 | seat cushion piped front welt"
CUSHION = "Upholstery | waterfall seat and formed thigh rolls"


def digest_mesh(obj, graph):
    ev = obj.evaluated_get(graph)
    mesh = ev.to_mesh()
    try:
        mesh.calc_loop_triangles()
        h = hashlib.sha256()
        co = np.empty(len(mesh.vertices) * 3, dtype="f8")
        mesh.vertices.foreach_get("co", co)
        h.update(np.round(co.reshape(-1, 3), 5).tobytes())
        if len(mesh.uv_layers):
            uv = np.empty(len(mesh.loops) * 2, dtype="f8")
            mesh.uv_layers[0].data.foreach_get("uv", uv)
            h.update(np.round(uv.reshape(-1, 2), 5).tobytes())
        else:
            h.update(b"no-uv")
        return h.hexdigest()
    finally:
        ev.to_mesh_clear()


def fingerprints():
    graph = bpy.context.evaluated_depsgraph_get()
    base = Path(bpy.data.filepath).resolve() == (R25 / "K01-R25.blend").resolve()
    changes = room.read_json(OUT / "changes-r26.json")["changes"]
    rows = {}
    for row in changes:
        obj = bpy.data.objects.get(row["object"])
        if obj is None:
            continue
        rows[row["object"]] = digest_mesh(obj, graph)
    tag = "r25" if base else "r26"
    room.save_json(OUT / f"geometry-{tag}.json", rows)
    print("FINGERPRINTS", tag, len(rows))


def triangles(obj, graph):
    ev = obj.evaluated_get(graph)
    mesh = ev.to_mesh()
    try:
        mesh.calc_loop_triangles()
        xyz = np.empty(len(mesh.vertices) * 3, dtype="f4")
        mesh.vertices.foreach_get("co", xyz)
        ix = np.empty(len(mesh.loop_triangles) * 3, dtype="i4")
        mesh.loop_triangles.foreach_get("vertices", ix)
        m = np.asarray(ev.matrix_world, dtype="f4")
        pos = (xyz.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3])
        return pos[ix.reshape(-1, 3)]
    finally:
        ev.to_mesh_clear()


def verify():
    if Path(bpy.data.filepath).resolve() != (OUT / "K01-R26.blend").resolve():
        raise ValueError("Open the saved R26 scene")
    room.preview.select_visor(False)
    graph = bpy.context.evaluated_depsgraph_get()
    changes = room.read_json(OUT / "changes-r26.json")
    added = [r["object"] for r in changes["changes"] if r["action"] == "add"]
    edited = [r["object"] for r in changes["changes"] if r["action"] == "edit"]
    before = room.read_json(OUT / "geometry-r25.json")
    after = room.read_json(OUT / "geometry-r26.json")
    moved = [n for n in edited if before.get(n) != after.get(n)]
    if moved:
        raise ValueError(("Collar pass changed geometry", moved))
    scene = [o for o in bpy.context.scene.objects
             if o.type == "MESH" and not o.hide_render and not all(c.hide_render for c in o.users_collection)]
    trees = {}
    def tree_of(name):
        if name not in trees:
            trees[name] = stock.tree(triangles(bpy.data.objects[name], graph))
        return trees[name]
    contacts, designed = {}, []
    for name in added:
        mesh = tree_of(name)
        box = stock.bounds(triangles(bpy.data.objects[name], graph))
        hits = {}
        parent = None
        for key, liner in LINER.items():
            if name.startswith(f"R26 | {key} bulkhead"):
                parent = liner
        if name == WELT:
            parent = CUSHION
        for other in scene:
            if other.name == name or not len(other.data.polygons):
                continue
            ob = stock.bounds(triangles(other, graph))
            if stock.box_distance(box, ob) > .02:
                continue
            pairs = mesh.overlap(tree_of(other.name))
            if not pairs:
                continue
            if other.name == parent or other.name == name + " slot":
                designed.append((name, other.name, len(pairs)))
            else:
                hits[other.name] = len(pairs)
        contacts[name] = hits
    # Door sweep and walking capsule from the published route.
    source = room.read_json(stock.SOURCE / "import-manifest.json")["parts"]
    door_tris = stock.native_triangles([r for r in source if r["id"] in
                                        sum(stock.DOORS.values(), [])])
    door_tris = {k: a * [1, -1, 1] for k, a in door_tris.items()}
    door_hits = {}
    for name in added:
        mesh = tree_of(name)
        box = stock.bounds(triangles(bpy.data.objects[name], graph))
        for sign, side in ((1, "positive"), (-1, "negative")):
            tris = np.concatenate([door_tris[n] for n in stock.DOORS[side]])
            for travel in (0., 95.):
                moved_t = tris + [0, sign * travel, 0]
                if stock.box_distance(box, stock.bounds(moved_t)) > .02:
                    continue
                n = len(mesh.overlap(stock.tree(moved_t)))
                if n:
                    door_hits[f"{name} / {side} @{travel:.0f}"] = n
    route = room.read_json(room.preview.EVIDENCE / "K01HelmIntegration/fit/entry-clearance.json")
    radius = route["realCapsule"]["radius"]
    half = route["realCapsule"]["halfHeight"]
    xs = np.linspace(route["approach"][0][0], route["approach"][1][0], 41)
    capsule = {}
    for name in added:
        tris = triangles(bpy.data.objects[name], graph)
        lowest = 1e9
        for x in xs:
            for z in (3.0 + radius, 3.0 + half, 3.0 + 2 * half - radius):
                centre = np.array([x, 0.0, z])
                lo, hi = tris.min(1), tris.max(1)
                gap = np.maximum(np.maximum(lo - centre, centre - hi), 0)
                lowest = min(lowest, float(np.min(np.linalg.norm(gap, axis=1))))
        capsule[name] = round(lowest, 3)
    result = dict(modelSHA256=changes["sha256"], materialOnlyEdits=len(edited),
                  newParts=added, designedParentLaps=designed,
                  newPartContacts=contacts, doorSweepHits=door_hits,
                  walkingCapsuleClearanceCm=capsule,
                  scope="Open R26 source in Blender cm; triangles, not cooked collision or pixels.")
    room.save_json(OUT / "check.json", result)
    bad = {n: h for n, h in contacts.items() if h}
    print("NEW_CONTACTS", json.dumps(bad, ensure_ascii=False))
    print("DOORS", door_hits, "CAPSULE", capsule, "LAPS", len(designed))
    if bad or door_hits or any(v < radius for v in capsule.values()):
        raise ValueError("R26 detail reaches a neighbour, a door sweep or the walking capsule")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("fingerprints", "verify"))
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    fingerprints() if args.mode == "fingerprints" else verify()
