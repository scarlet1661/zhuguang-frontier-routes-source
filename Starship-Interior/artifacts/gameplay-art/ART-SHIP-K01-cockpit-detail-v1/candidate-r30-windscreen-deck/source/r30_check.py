"""R30 checks in the r29_check.py scope, plus the seated sight lines.

* exact per-part lap rules: a new part may only intersect its own assembly or the mounting surfaces
  written for it in changes-r30.json ("mounts", taken from the build's ray measurements);
* the renderable parts of the R30 collection equal the change list;
* both sliding door leaves at 0 / 47.5 / 95 cm;
* surface margin to the walking capsule on the straight entry line;
* sight: the four seated eye points to the four displays, the three glass sheets, and a direction
  grid through the windscreen.

Run on the saved K01-R30.blend with no arguments. Reads Starship-Unreal-Lab, writes only check.json here.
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
PACKAGE = HERE.parent
LAB = Path(os.environ.get("K01_LAB", HERE.parents[5] / "Starship-Unreal-Lab"))
sys.path.insert(0, str(HERE))
sys.path.insert(1, str(LAB / "Tools/K01HelmIntegration/offline"))
import r26_check as base  # read-only: triangles(), and the door / box / BVH helpers it loads

room, stock = base.room, base.stock
EVIDENCE = LAB / "Automation/Evidence"
CANDIDATE = PACKAGE / "K01-R30.blend"
EYES = ((725, 0, 187), (735, 0, 193), (725, 8, 187), (725, -8, 187))
BOW_INNER_Y = 73.0  # the centre light of the windscreen lies between the two bows


def digest(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding="utf8"))


def sight(added, tris):
    """Seated sight lines against the new parts only (they are the only difference from R29)."""
    names, soup = [], []
    for name in added:
        soup.append(tris[name])
        names += [name] * len(tris[name])
    soup = np.concatenate(soup).astype("f8")
    tree = BVHTree.FromPolygons([Vector(p) for p in soup.reshape(-1, 3)],
                                [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(soup))], all_triangles=True)
    fit = read(EVIDENCE / "K01HelmOffline/R23/fit.json")

    def author(xyz):
        return Vector((xyz[0], -xyz[1], xyz[2]))

    glass = {}
    for key, pane in fit["windows"].items():
        sheet = BVHTree.FromPolygons([author(v) for v in pane["vertices"]], pane["triangles"], all_triangles=True)
        glass[key] = sorted({names[i] for i, _ in tree.overlap(sheet)})
    displays = {}
    for xyz in EYES:
        eye, report = Vector(xyz), {}
        for key, screen in fit["screens"].items():
            a, b, _, d = map(author, screen["lcdCornersUV00_10_11_01"])
            blocked = {}
            for i in range(81):
                for j in range(41):
                    point = a + (b - a) * (.005 + .99 * i / 80) + (d - a) * (.005 + .99 * j / 40)
                    direction = point - eye
                    hit = tree.ray_cast(eye, direction.normalized(), direction.length)
                    if hit[2] is not None:
                        blocked[names[hit[2]]] = blocked.get(names[hit[2]], 0) + 1
            report[key] = blocked
        displays[str(xyz)] = report

    scene, graph = bpy.context.scene, bpy.context.evaluated_depsgraph_get()
    new = set(added)

    def beyond(eye, direction):
        """First retained surface along a ray, and the new parts passed on the way."""
        origin, passed = eye.copy(), []
        for _ in range(40):
            hit, p, _, _, obj, _ = scene.ray_cast(graph, origin, direction, distance=600)
            if not hit:
                return None, None, passed
            if obj.name not in new:
                return obj.name, p, passed
            if obj.name not in passed:
                passed.append(obj.name)
            origin = p + direction * 0.02
        return None, None, passed

    outside = {}
    for xyz in EYES:
        eye = Vector(xyz)
        zones = {z: dict(openInR29=0, lostInR30=0, lostBy={}, lostElevationDeg=None)
                 for z in ("front centre light", "front outer lights", "other glazing")}
        for ia in range(-190, 191):          # azimuth -95..95 deg, 0.5 deg steps (positive to port)
            for ie in range(-60, 141):       # elevation -30..70 deg
                az, el = math.radians(ia / 2), math.radians(ie / 2)
                direction = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))
                name, p, passed = beyond(eye, direction)
                if name is None or not name.startswith("Transparency |"):
                    continue
                if name == "Transparency | front laminated pane":
                    zone = "front centre light" if abs(p.y) < BOW_INNER_Y else "front outer lights"
                else:
                    zone = "other glazing"
                row = zones[zone]
                row["openInR29"] += 1
                if passed:
                    row["lostInR30"] += 1
                    row["lostBy"][passed[0]] = row["lostBy"].get(passed[0], 0) + 1
                    lo, hi = row["lostElevationDeg"] or (ie / 2, ie / 2)
                    row["lostElevationDeg"] = (min(lo, ie / 2), max(hi, ie / 2))
        for row in zones.values():
            row["lostPercent"] = round(100 * row["lostInR30"] / max(row["openInR29"], 1), 3)
        outside[str(xyz)] = zones
    return glass, displays, outside


def verify():
    if Path(bpy.data.filepath).resolve() != CANDIDATE.resolve():
        raise ValueError("Open the saved R30 scene")
    room.preview.select_visor(False)
    graph = bpy.context.evaluated_depsgraph_get()
    changes = read(PACKAGE / "changes-r30.json")
    if changes["sha256"] != digest(CANDIDATE):
        raise ValueError("Change list belongs to another scene")
    if changes["authorship"]["r30_detail"] != digest(HERE / "r30_detail.py"):
        raise ValueError("r30_detail.py changed after the scene was built")
    if changes["baseSourceSHA256"] != digest(EVIDENCE / "K01HelmOffline/R29/K01-R29.blend"):
        raise ValueError("The frozen R29 scene is not the recorded baseline")
    added = [r["object"] for r in changes["changes"]]
    if any(r["action"] != "add" for r in changes["changes"]) or len(set(added)) != len(added):
        raise ValueError("R30 only adds parts")
    installed = {o["object"] for o in read(EVIDENCE / "K01HelmIntegration/native-r25/source-map.json")["objects"]}
    earlier = {r["object"] for r in read(EVIDENCE / "K01HelmOffline/R29/changes-r29.json")["changes"]}
    if (installed | earlier) & set(added):
        raise ValueError("A new part reuses an installed or R29 name")
    modules = {o["object"]: o["module"] for o in read(
        EVIDENCE / "K01HelmIntegration/native-r25/source-map.json")["objects"]}
    known = set(modules.values())
    if any(r["module"] not in known for r in changes["changes"]):
        raise ValueError("A change row names a module that is not installed")
    authored = {o.name for o in bpy.context.scene.objects
                if o.type == "MESH" and len(o.data.polygons) and not o.hide_render and o.visible_camera
                and any(c.name.startswith("R30 |") for c in o.users_collection)}
    unlisted = sorted(authored ^ set(added))
    if unlisted:
        raise ValueError(("R30 collection and change list differ", unlisted))
    finishes = set(read(EVIDENCE / "K01HelmIntegration/native-r25/materials-source.json"))
    used = {m.name for n in added for m in bpy.data.objects[n].data.materials}
    if not used <= finishes:
        raise ValueError(("Finish outside the installed list", sorted(used - finishes)))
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

    mounts = changes["mounts"]

    def allowed(name):
        assembly = " | ".join(name.split(" | ")[:2]) + " | "
        return lambda other: other.startswith(assembly) or other in mounts[name]

    laps, bad = {}, {}
    for name in added:
        rule = allowed(name)
        for other in boxes:
            if other == name or stock.box_distance(boxes[name], boxes[other]) > .02:
                continue
            pairs = len(tree(name).overlap(tree(other)))
            if pairs:
                (laps if rule(other) else bad).setdefault(name, {})[other] = pairs
    unsupported = sorted(n for n in added if mounts[n] and not any(m in laps.get(n, {}) for m in mounts[n]))
    source = read(stock.SOURCE / "import-manifest.json")["parts"]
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
    route = read(EVIDENCE / "K01HelmIntegration/fit/entry-clearance.json")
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
    deck_top = changes["measured"]["deck top"]
    deck_rise = {name: round(extents[name][1][2] - deck_top, 3) for name in added if name.startswith("R30 | deck")}
    glass, displays, outside = sight(added, tris)
    display_hits = sum(sum(b.values()) for views in displays.values() for b in views.values())
    centre_lost = sum(views["front centre light"]["lostInR30"] for views in outside.values())
    result = dict(
        modelSHA256=changes["sha256"], baseSHA256=changes["baseSourceSHA256"], newParts=added,
        newPartTriangles={name: int(len(tris[name])) for name in added},
        triangleDelta=int(sum(len(tris[name]) for name in added)), newPartBounds=extents,
        permittedLaps=laps, newPartContacts={n: bad.get(n, {}) for n in added},
        mountedPartsWithoutContact=unsupported, doorSweepHits=door_hits,
        capsuleSurfaceMarginCm=margin,
        walkingCapsuleClearanceCm={n: round(v + radius, 3) for n, v in margin.items()}, capsuleRadiusCm=radius,
        deckPartRiseAboveDeckCm=deck_rise,
        sight=dict(eyes=[list(e) for e in EYES], glassSheetIntersections=glass, eyeToLCDObstructions=displays,
                   samplesPerDisplayPerEye=3321, outsideView=outside,
                   directionGrid="azimuth -95..95 deg, elevation -30..70 deg, 0.5 deg steps, per eye",
                   mainViewZone=f"front pane between the two bows (|y| < {BOW_INNER_Y:g} cm at the glass), "
                                "every elevation from sill to crown",
                   displaySamplesBlocked=display_hits, mainViewDirectionsLost=centre_lost),
        scope=("Open R30 source in Blender cm. Triangle-triangle intersection only: full containment, floating "
               "parts, support and penetration depth are not tested. Door leaves at 0/47.5/95 cm. Capsule margin "
               "is the triangle-box distance to three spheres on the straight entry line y=0 minus the radius; "
               "no other route, no seated reach, no cooked collision, no pixels. Sight lines are straight rays "
               "from four fixed seated eye points against the new parts only: a direction counts as lost when "
               "it reached glass in R29 and now meets a new part first; head movement, the deployed visor, "
               "reflections and the client camera are not tested. mountedPartsWithoutContact lists parts that "
               "have a declared mounting surface but no triangle crossing it."))
    Path(PACKAGE / "check.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    print("BAD", json.dumps(bad, ensure_ascii=False))
    print("LAPS", json.dumps({k: sorted(v) for k, v in laps.items()}, ensure_ascii=False))
    print("UNSUPPORTED", unsupported)
    print("DOORS", door_hits, "MARGIN_MIN", min(margin.values()), "PARTS", len(added),
          "TRIS", result["triangleDelta"], "DECK_RISE_MAX", max(deck_rise.values()))
    print("GLASS", glass, "DISPLAY_HITS", display_hits, "CENTRE_LOST", centre_lost)
    print("OUTSIDE", json.dumps(outside["(725, 0, 187)"], ensure_ascii=False))
    if bad or door_hits or min(margin.values()) < 0 or unsupported or any(glass.values()) or display_hits \
            or centre_lost or result["triangleDelta"] > 25000:
        raise ValueError("An R30 part breaks a lap rule, a door sweep, the walking capsule, a sight line or the budget")
    print("R30 CHECK PASSED")


if __name__ == "__main__":
    verify()
