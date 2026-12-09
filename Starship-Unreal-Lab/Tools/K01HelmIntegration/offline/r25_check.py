"""R25 checks: material-only edits, new-part neighbours, door sweep and walking capsule."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "fit"))
import door_glass_clearance as stock
import r24_cabin as room

OUT = room.OUT.parent / "R25"
R24 = room.OUT
REMAP = set(room.read_json(R24 / "assembly-A.json")["changes"][i]["object"]
            for i in range(0))  # filled from changes file at run time


def digest_mesh(obj, graph):
    """Geometry only: positions, corner normals and UVs. Material assignment is excluded."""
    ev = obj.evaluated_get(graph)
    mesh = ev.to_mesh()
    try:
        mesh.calc_loop_triangles()
        h = hashlib.sha256()
        for attr, size in (("co", 3),):
            pass
        co = np.empty(len(mesh.vertices) * 3, dtype="f8")
        mesh.vertices.foreach_get("co", co)
        h.update(np.round(co.reshape(-1, 3), 5).tobytes())
        nor = np.empty(len(mesh.corner_normals) * 3, dtype="f8")
        mesh.corner_normals.foreach_get("vector", nor)
        h.update(np.round(nor.reshape(-1, 3), 4).tobytes())
        if len(mesh.uv_layers):
            uv = np.empty(len(mesh.loops) * 2, dtype="f8")
            mesh.uv_layers[0].data.foreach_get("uv", uv)
            h.update(np.round(uv.reshape(-1, 2), 5).tobytes())
        else:
            h.update(b"no-uv")
        idx = np.empty(len(mesh.loop_triangles) * 3, dtype="i8")
        mesh.loop_triangles.foreach_get("vertices", idx)
        h.update(idx.tobytes())
        return h.hexdigest()
    finally:
        ev.to_mesh_clear()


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


def fingerprints():
    graph = bpy.context.evaluated_depsgraph_get()
    changes = room.read_json(OUT / "changes-r25.json")["changes"]
    rows = {}
    for row in changes:
        obj = bpy.data.objects.get(row["object"])
        if obj is None:
            if row["action"] == "add":
                continue
            raise ValueError(("Missing edited part", row["object"]))
        rows[row["object"]] = dict(action=row["action"], digest=digest_mesh(obj, graph))
    tag = "r24" if Path(bpy.data.filepath).resolve() == (R24 / "K01-R24.blend").resolve() else "r25"
    room.save_json(OUT / f"geometry-{tag}.json", dict(source=room.preview.digest(Path(bpy.data.filepath)),
                                                      objects=rows))
    print("FINGERPRINTS", tag, len(rows))


def verify():
    if Path(bpy.data.filepath).resolve() != (OUT / "K01-R25.blend").resolve():
        raise ValueError("Open the saved R25 scene")
    room.preview.select_visor(False)
    graph = bpy.context.evaluated_depsgraph_get()
    changes = room.read_json(OUT / "changes-r25.json")
    added = [r["object"] for r in changes["changes"] if r["action"] == "add"]
    edited = [r["object"] for r in changes["changes"] if r["action"] == "edit"]
    # 1. Every edited part must keep identical geometry against the accepted R24.
    before = room.read_json(OUT / "geometry-r24.json")["objects"]
    after = room.read_json(OUT / "geometry-r25.json")["objects"]
    moved = [n for n in edited if before[n]["digest"] != after[n]["digest"]]
    if moved:
        raise ValueError(("Material pass changed geometry", moved))
    # 2. New parts against every other visible fitting, the retained hull and glass.
    scene = [o for o in bpy.context.scene.objects
             if o.type == "MESH" and not o.hide_render and not all(c.hide_render for c in o.users_collection)]
    trees = {}
    def tree_of(name):
        if name not in trees:
            trees[name] = stock.tree(triangles(bpy.data.objects[name], graph))
        return trees[name]
    source = room.read_json(stock.SOURCE / "import-manifest.json")["parts"]
    glass = {k: a for k, a in stock.native_triangles(
        [r for r in source if r["id"] in stock.WINDSCREENS]).items()}
    contacts = {}
    designed = 0
    for name in added:
        mesh = tree_of(name)
        box = stock.bounds(triangles(bpy.data.objects[name], graph))
        hits = {}
        for other in scene:
            if other.name == name:
                continue
            if not hasattr(other.data, "polygons") or not len(other.data.polygons):
                continue
            # The sill strip's own sunk fixings are a designed lap.
            if (name.startswith("R25 | sill strip captive") and
                    other.name == "R25 | sill tread wear strip") or \
               (other.name.startswith("R25 | sill strip captive") and
                    name == "R25 | sill tread wear strip"):
                designed += 1
                continue
            ob = stock.bounds(triangles(other, graph))
            if stock.box_distance(box, ob) > .02:
                continue
            pairs = mesh.overlap(tree_of(other.name))
            if pairs:
                hits[other.name] = len(pairs)
        contacts[name] = hits
    # 3. Door leaves in the closed and fully open positions.
    leaves = {k: stock.bounds(a * [1, -1, 1]) for k, a in glass.items()}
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
                moved = tris + [0, sign * travel, 0]
                if stock.box_distance(box, stock.bounds(moved)) > .02:
                    continue
                n = len(mesh.overlap(stock.tree(moved)))
                if n:
                    door_hits[f"{name} / {side} @{travel:.0f}"] = n
    # 4. Walking capsule against the new parts, using the published route and size.
    route = room.read_json(room.preview.EVIDENCE / "K01HelmIntegration/fit/entry-clearance.json")
    radius = route["realCapsule"]["radius"]
    half = route["realCapsule"]["halfHeight"]
    start, stop = route["approach"][0], route["approach"][1]
    axis = np.array([p[0] + (p[1] - p[0]) * t / 40 for p in (start, stop) for t in [0]][0]) if False else None
    xs = np.linspace(start[0], stop[0], 41)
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
    # 5. Strip thickness above the original sill and below the walking surface.
    sill = bpy.data.objects["Cockpit sill | rolled guide and flush approach"]
    strip = bpy.data.objects["R25 | sill tread wear strip"]
    sill_top = max((sill.matrix_world @ v.co).z for v in sill.data.vertices)
    strip_top = max((strip.matrix_world @ v.co).z for v in strip.data.vertices)
    result = dict(modelSHA256=changes["sha256"], materialOnlyEdits=len(edited),
                  newParts=added, newPartContacts=contacts, doorSweepHits=door_hits,
                  walkingCapsuleClearanceCm=capsule,
                  sillTopZ=round(sill_top, 3), stripTopZ=round(strip_top, 3),
                  capsuleBottomZ=3.0,
                  scope="Open R25 source in Blender cm; triangles, not cooked collision or pixels.")
    room.save_json(OUT / "check.json", result)
    bad = {n: h for n, h in contacts.items() if h}
    print("NEW_PART_CONTACTS", json.dumps(bad, ensure_ascii=False))
    print("DOORS", door_hits, "CAPSULE", capsule, "SILL", sill_top, strip_top)
    if door_hits or any(v < radius for v in capsule.values()):
        raise ValueError("New part reaches a door sweep or the walking capsule")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("fingerprints", "verify"))
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    fingerprints() if args.mode == "fingerprints" else verify()
