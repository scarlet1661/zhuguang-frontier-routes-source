"""R28 checks with exact lap rules, a listing-completeness test and a recheck of the R27 parts.

Rules are per part: each may touch only the partners named here. Anything else fails.
"""
import json
from pathlib import Path
import sys

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import r26_check as base

room, stock = base.room, base.stock
OUT = room.OUT.parent / "R28"
PORT = "R24 | port bulkhead liner with service aperture and toe draw"
STARBOARD = "R24 | starboard bulkhead liner with service aperture and toe draw"
MOUNTS = {  # the only R27 parts allowed to touch a retained surface, and which one
    "R27 | port sill switch panel | bevelled carrier plate": "Sidewall | folded deck return.006",
    "R27 | starboard sill stowage | deep-drawn bin with rolled lip and felt liner": "Sidewall | folded deck return.001",
    "R27 | starboard sill stowage | mounting ears and screws": "Sidewall | folded deck return.001",
    "R27 | door-side extinguisher | bracket backplate, foot shelf and screws": PORT,
}
ROUNDS = ("R26 |", "R27 |", "R28 |")


def allowed(name):
    if name.startswith("R27 | "):
        assembly = " | ".join(name.split(" | ")[:2]) + " | "
        return lambda other: other.startswith(assembly) or other == MOUNTS.get(name)
    liner = PORT if " port " in name else STARBOARD
    if name.endswith(" fastener slot"):
        # R26 set the four outboard fasteners 1 cm from the liner edge, so their slot bars meet its
        # turned edge. Add-only rounds cannot move them; the lap is permitted here and reported.
        edge = liner if " outboard " in name else None
        return lambda other: other in (name[:-len(" slot")], edge)
    body = name.replace("R28 | ", "R26 | ")[:-len(" well floor")]
    return lambda other: other in (body, body + " slot", liner)


def verify():
    if Path(bpy.data.filepath).resolve() != (OUT / "K01-R28.blend").resolve():
        raise ValueError("Open the saved R28 scene")
    room.preview.select_visor(False)
    graph = bpy.context.evaluated_depsgraph_get()
    changes = room.read_json(OUT / "changes-r28.json")
    if changes["sha256"] != room.preview.digest(OUT / "K01-R28.blend"):
        raise ValueError("Change list belongs to another scene")
    added = [r["object"] for r in changes["changes"]]
    if any(r["action"] != "add" for r in changes["changes"]):
        raise ValueError("R28 only adds parts")
    installed = {o["object"] for o in room.read_json(
        room.preview.EVIDENCE / "K01HelmIntegration/native-r27/source-map.json")["objects"]}
    if installed & set(added):
        raise ValueError("A listed part is already installed")
    authored = {o.name for o in bpy.context.scene.objects
                if o.type == "MESH" and len(o.data.polygons) and not o.hide_render and o.visible_camera
                and any(c.name.startswith(ROUNDS) for c in o.users_collection)}
    unlisted = sorted(authored - installed - set(added))
    if unlisted:
        raise ValueError(("Renderable round parts missing from the native listing", unlisted))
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

    subjects = added + sorted(n for n in tris if n.startswith("R27 | "))
    laps, bad = {}, {}
    for name in subjects:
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
    for name in subjects:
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
    for name in subjects:
        lo, hi = tris[name].min(1), tris[name].max(1)
        nearest = 1e9
        for x in xs:
            for z in (3.0 + radius, 3.0 + half, 3.0 + 2 * half - radius):
                centre = np.array([x, 0.0, z])
                gap = np.maximum(np.maximum(lo - centre, centre - hi), 0)
                nearest = min(nearest, float(np.min(np.linalg.norm(gap, axis=1))))
        margin[name] = round(nearest - radius, 3)
    result = dict(
        modelSHA256=changes["sha256"], materialOnlyEdits=0, newParts=added,
        recheckedR27Parts=subjects[len(added):], unlistedRoundParts=unlisted, permittedLaps=laps,
        newPartContacts={n: bad.get(n, {}) for n in subjects}, doorSweepHits=door_hits,
        capsuleSurfaceMarginCm=margin,
        knownLimitation=("The four R26 outboard fasteners sit 1 cm from the liner edge and overlap its turned "
                         "edge; they can only move in a round rebuilt from the R25 native base."),
        walkingCapsuleClearanceCm={n: round(v + radius, 3) for n, v in margin.items()}, capsuleRadiusCm=radius,
        scope=("Open R28 source in Blender cm. Triangle-triangle intersection only: full containment, floating "
               "parts, support and penetration depth are not tested. Door leaves at 0/47.5/95 cm. Capsule margin "
               "is the triangle-box distance to three spheres on the straight entry line y=0 minus the radius; "
               "no other route, no cooked collision, no pixels."))
    room.save_json(OUT / "check.json", result)
    print("BAD", json.dumps(bad, ensure_ascii=False))
    print("LAPS", json.dumps(laps, ensure_ascii=False))
    print("DOORS", door_hits, "MARGIN_MIN", min(margin.values()), "SUBJECTS", len(subjects))
    if bad or door_hits or min(margin.values()) < 0:
        raise ValueError("R28 or R27 part breaks its lap rule, a door sweep or the walking capsule")


if __name__ == "__main__":
    verify()
