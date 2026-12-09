"""R27 checks: new equipment against the whole scene, both door sweeps and the walking capsule."""
import json
from pathlib import Path
import sys

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import r26_check as base
import r27_detail as detail

room, stock = base.room, base.stock
OUT = room.OUT.parent / "R27"


def verify():
    if Path(bpy.data.filepath).resolve() != (OUT / "K01-R27.blend").resolve():
        raise ValueError("Open the saved R27 scene")
    room.preview.select_visor(False)
    graph = bpy.context.evaluated_depsgraph_get()
    changes = room.read_json(OUT / "changes-r27.json")
    if changes["sha256"] != room.preview.digest(OUT / "K01-R27.blend"):
        raise ValueError("Change list belongs to another scene")
    added = [r["object"] for r in changes["changes"] if r["action"] == "add"]
    if len(added) != len(changes["changes"]):
        raise ValueError("R27 only adds parts")
    scene = [o for o in bpy.context.scene.objects
             if o.type == "MESH" and len(o.data.polygons) and not o.hide_render
             and not all(c.hide_render for c in o.users_collection)]
    tris = {o.name: base.triangles(o, graph) for o in scene}
    boxes = {name: stock.bounds(t) for name, t in tris.items()}
    trees = {}

    def tree(name):
        if name not in trees:
            trees[name] = stock.tree(tris[name])
        return trees[name]

    contacts, internal, mounted = {}, {}, {}
    for name in added:
        assembly = " | ".join(name.split(" | ")[:2])
        parents = detail.PARENTS[assembly]
        hits = {}
        for other in boxes:
            if other == name or stock.box_distance(boxes[name], boxes[other]) > .02:
                continue
            pairs = len(tree(name).overlap(tree(other)))
            if not pairs:
                continue
            if other.startswith(assembly + " | "):
                internal[name] = internal.get(name, 0) + pairs
            elif other in parents:
                mounted.setdefault(name, {})[other] = pairs
            else:
                hits[other] = pairs
        contacts[name] = hits
    source = room.read_json(stock.SOURCE / "import-manifest.json")["parts"]
    doors = stock.native_triangles([r for r in source if r["id"] in sum(stock.DOORS.values(), [])])
    doors = {k: a * [1, -1, 1] for k, a in doors.items()}
    door_hits = {}
    for name in added:
        for sign, side in ((1, "positive"), (-1, "negative")):
            leaf = np.concatenate([doors[n] for n in stock.DOORS[side]])
            for travel in (0., 47.5, 95.):
                moved = leaf + [0, sign * travel, 0]
                if stock.box_distance(boxes[name], stock.bounds(moved)) > .02:
                    continue
                n = len(tree(name).overlap(stock.tree(moved)))
                if n:
                    door_hits[f"{name} / {side} @{travel:.1f}"] = n
    route = room.read_json(room.preview.EVIDENCE / "K01HelmIntegration/fit/entry-clearance.json")
    radius, half = route["realCapsule"]["radius"], route["realCapsule"]["halfHeight"]
    xs = np.linspace(route["approach"][0][0], route["approach"][1][0], 41)
    capsule = {}
    for name in added:
        lo, hi = tris[name].min(1), tris[name].max(1)
        lowest = 1e9
        for x in xs:
            for z in (3.0 + radius, 3.0 + half, 3.0 + 2 * half - radius):
                centre = np.array([x, 0.0, z])
                gap = np.maximum(np.maximum(lo - centre, centre - hi), 0)
                lowest = min(lowest, float(np.min(np.linalg.norm(gap, axis=1))))
        capsule[name] = round(lowest, 3)
    extents = {name: np.round([tris[name].reshape(-1, 3).min(0), tris[name].reshape(-1, 3).max(0)], 2).tolist()
               for name in added}
    result = dict(modelSHA256=changes["sha256"], materialOnlyEdits=0, newParts=added,
                  newPartTriangles={name: int(len(tris[name])) for name in added}, newPartBounds=extents,
                  designedParentLaps=mounted, sameAssemblyLaps=internal, newPartContacts=contacts,
                  doorSweepHits=door_hits, walkingCapsuleClearanceCm=capsule, capsuleRadiusCm=radius,
                  scope="Open R27 source in Blender cm; triangles, not cooked collision or pixels.")
    room.save_json(OUT / "check.json", result)
    bad = {n: h for n, h in contacts.items() if h}
    print("NEW_CONTACTS", json.dumps(bad, ensure_ascii=False))
    print("MOUNTED", json.dumps(mounted, ensure_ascii=False))
    print("DOORS", door_hits, "CAPSULE_MIN", min(capsule.values()), "TRIS", sum(len(tris[n]) for n in added))
    if bad or door_hits or any(v < radius for v in capsule.values()):
        raise ValueError("R27 equipment reaches a neighbour, a door sweep or the walking capsule")


if __name__ == "__main__":
    verify()
