"""R29 checks: exact per-part lap rules, listing completeness, door sweeps and the entry capsule."""
import json
from pathlib import Path
import sys

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import r26_check as base
import r29_detail as detail

room, stock = base.room, base.stock
OUT = room.OUT.parent / "R29"


def allowed(name):
    if name.endswith(" quarter-turn fastener"):
        liner = detail.LINERS["port" if " port " in name else "starboard"]
        return lambda other: other == liner
    assembly = " | ".join(name.split(" | ")[:2]) + " | "
    return lambda other: other.startswith(assembly) or other == detail.MOUNTS.get(name)


def verify():
    if Path(bpy.data.filepath).resolve() != (OUT / "K01-R29.blend").resolve():
        raise ValueError("Open the saved R29 scene")
    room.preview.select_visor(False)
    graph = bpy.context.evaluated_depsgraph_get()
    changes = room.read_json(OUT / "changes-r29.json")
    if changes["sha256"] != room.preview.digest(OUT / "K01-R29.blend"):
        raise ValueError("Change list belongs to another scene")
    if changes["authorship"]["r29_detail"] != room.preview.digest(HERE / "r29_detail.py"):
        raise ValueError("r29_detail.py changed after the scene was built")
    added = [r["object"] for r in changes["changes"] if r["action"] == "add"]
    edited = [r["object"] for r in changes["changes"] if r["action"] == "edit"]
    if len(added) + len(edited) != len(changes["changes"]) or set(edited) != set(detail.PULLS):
        raise ValueError("Unexpected change actions")
    installed = {o["object"] for o in room.read_json(
        room.preview.EVIDENCE / "K01HelmIntegration/native-r25/source-map.json")["objects"]}
    if installed & set(added) or not set(edited) <= installed:
        raise ValueError("Change list disagrees with the installed R25 listing")
    if {name: base.digest_mesh(bpy.data.objects[name], graph) for name in edited} != changes["editedGeometryDigests"]:
        raise ValueError("An edited pull no longer has its recorded geometry")
    authored = {o.name for o in bpy.context.scene.objects
                if o.type == "MESH" and len(o.data.polygons) and not o.hide_render and o.visible_camera
                and any(c.name.startswith("R29 |") for c in o.users_collection)}
    unlisted = sorted(authored ^ set(added))
    if unlisted:
        raise ValueError(("R29 collection and change list differ", unlisted))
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

    laps, bad = {}, {}
    for name in added:
        rule = allowed(name)
        for other in boxes:
            if other == name or stock.box_distance(boxes[name], boxes[other]) > .02:
                continue
            pairs = len(tree(name).overlap(tree(other)))
            if pairs:
                (laps if rule(other) else bad).setdefault(name, {})[other] = pairs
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
    margin = {}
    for name in added:
        lo, hi = tris[name].min(1), tris[name].max(1)
        nearest = 1e9
        for x in xs:
            for z in (3.0 + radius, 3.0 + half, 3.0 + 2 * half - radius):
                centre = np.array([x, 0.0, z])
                gap = np.maximum(np.maximum(lo - centre, centre - hi), 0)
                nearest = min(nearest, float(np.min(np.linalg.norm(gap, axis=1))))
        margin[name] = round(nearest - radius, 3)
    extents = {name: np.round([tris[name].reshape(-1, 3).min(0), tris[name].reshape(-1, 3).max(0)], 2).tolist()
               for name in added}
    result = dict(
        modelSHA256=changes["sha256"], materialOnlyEdits=len(edited), editedParts=edited, newParts=added,
        newPartTriangles={name: int(len(tris[name])) for name in added}, newPartBounds=extents,
        permittedLaps=laps, newPartContacts={n: bad.get(n, {}) for n in added}, doorSweepHits=door_hits,
        capsuleSurfaceMarginCm=margin,
        walkingCapsuleClearanceCm={n: round(v + radius, 3) for n, v in margin.items()}, capsuleRadiusCm=radius,
        scope=("Open R29 source in Blender cm. Triangle-triangle intersection only: full containment, floating "
               "parts, support and penetration depth are not tested. Door leaves at 0/47.5/95 cm. Capsule margin "
               "is the triangle-box distance to three spheres on the straight entry line y=0 minus the radius; "
               "no other route, no seated reach, no cooked collision, no pixels."))
    room.save_json(OUT / "check.json", result)
    print("BAD", json.dumps(bad, ensure_ascii=False))
    print("LAPS", json.dumps({k: sorted(v) for k, v in laps.items()}, ensure_ascii=False))
    print("DOORS", door_hits, "MARGIN_MIN", min(margin.values()), "PARTS", len(added),
          "TRIS", sum(len(tris[n]) for n in added))
    if bad or door_hits or min(margin.values()) < 0:
        raise ValueError("An R29 part breaks its lap rule, a door sweep or the walking capsule")


if __name__ == "__main__":
    verify()
