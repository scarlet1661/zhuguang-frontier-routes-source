"""R33 checks: the r32_check.py scope, applied to the 45 rebuilt R32 parts and the new R33 parts together
(lap rules, support chain, doors, capsule, sight lines) plus the pedal sweep and leg space for the
footwell parts.

* exact per-part lap rules: a new part may only intersect its own assembly or the mounting surfaces
  written for it in changes-r33.json ("mounts", taken from the build's ray measurements);
* support chain: every new part must reach a retained mounting surface through recorded laps;
* the renderable parts of the R32 and R33 collections equal the change list;
* both sliding door leaves at 0 / 47.5 / 95 cm;
* surface margin to the walking capsule on the straight entry line;
* sight: the four seated eye points to the four displays, the three glass sheets, and a direction
  grid classified by which glass sheet (front centre, front outer, port side, starboard side) it reaches.

* pedal sweep: every moving pedal part (children of the yaw and toe levers) is turned through the
  design travel of the pedal fit (upper arm -3..3 deg about the fulcrum shaft, toe plate up to 5 deg
  about the lower pin, both signs taken) and intersected with the new footwell parts; the leg space
  aft of the swept footplates must hold no new part at all.

R33 additions: the rebuilt R32 parts are compared with the fingerprints read from the delivered
K01-R32.blend; new deck parts may stand at most 0.5 cm above the deck; nearest-vertex clearances from the new parts
to the extinguisher, headset, interphone, twin vent, lamps and visor rail are reported.

Run on the saved K01-R33.blend with no arguments. Reads Starship-Unreal-Lab, writes only check.json here.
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
CANDIDATE = PACKAGE / "K01-R34.blend"
BUDGET = 62000
EYES = ((725, 0, 187), (735, 0, 193), (725, 8, 187), (725, -8, 187))
BOW_INNER_Y = 73.0  # the centre light of the windscreen lies between the two bows


def digest(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding="utf8"))


def sight(added, tris):
    """Seated sight lines against the new parts only (they are the only difference from R29b)."""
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

    glass, sheets = {}, {}
    for key, pane in fit["windows"].items():
        sheet = BVHTree.FromPolygons([author(v) for v in pane["vertices"]], pane["triangles"], all_triangles=True)
        glass[key] = sorted({names[i] for i, _ in tree.overlap(sheet)})
        # fit.json is in the Unreal frame; after the y flip its "port" sheet lies at +y here (port)
        side = {"front": "front", "port": "port side window", "starboard": "starboard side window"}[key]
        if key != "front" and (sum(author(v).y for v in pane["vertices"]) > 0) != (side == "port side window"):
            raise ValueError(("Side window sheet is not where expected", key))
        sheets[side] = sheet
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

    def tree_distance(eye, direction, name):
        """Distance along the ray to the first triangle of one named new part."""
        origin, travelled = eye.copy(), 0.0
        for _ in range(40):
            p, _, index, d = tree.ray_cast(origin, direction, 600)
            if p is None:
                return 1e9
            travelled += d
            if names[index] == name:
                return travelled
            origin = p + direction * 0.02
            travelled += 0.02
        return 1e9

    def beyond(eye, direction):
        """First retained surface along a ray, and the new parts passed on the way."""
        origin, passed = eye.copy(), []
        for _ in range(40):
            hit, p, _, _, obj, _ = scene.ray_cast(graph, origin, direction, distance=600)
            if not hit:
                return None, None, passed
            if obj.name.startswith("Transparency |"):   # modelled glass is not an obstruction
                origin = p + direction * 0.02
                continue
            if obj.name not in new:
                return obj.name, p, passed
            if obj.name not in passed:
                passed.append(obj.name)
            origin = p + direction * 0.02
        return None, None, passed

    outside = {}
    zone_names = ("front centre light", "front outer lights", "port side window", "starboard side window")
    for xyz in EYES:
        eye = Vector(xyz)
        zones = {z: dict(openInR29b=0, lostInR32=0, lostBy={}, lostElevationDeg=None) for z in zone_names}
        for ia in range(-190, 191):          # azimuth -95..95 deg, 0.5 deg steps (positive to port)
            for ie in range(-60, 141):       # elevation -30..70 deg
                az, el = math.radians(ia / 2), math.radians(ie / 2)
                direction = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))
                nearest = None               # the glass sheet this direction meets first
                for side, sheet in sheets.items():
                    p, _, _, d = sheet.ray_cast(eye, direction, 600)
                    if p is not None and (nearest is None or d < nearest[1]):
                        nearest = (side, d, p)
                if nearest is None:
                    continue
                name, hit, passed = beyond(eye, direction)
                # open in R29b: nothing retained stands in front of the glass sheet (1 cm tolerance for
                # the modelled pane, which lies on or just behind the fitted sheet)
                if hit is not None and (hit - eye).length < nearest[1] - 1.0:
                    continue
                zone = nearest[0]
                if zone == "front":
                    zone = "front centre light" if abs(nearest[2].y) < BOW_INNER_Y else "front outer lights"
                row = zones[zone]
                row["openInR29b"] += 1
                blockers = [n for n in passed if tree_distance(eye, direction, n) < nearest[1]]
                if blockers:
                    row["lostInR32"] += 1
                    row["lostBy"][blockers[0]] = row["lostBy"].get(blockers[0], 0) + 1
                    lo, hi = row["lostElevationDeg"] or (ie / 2, ie / 2)
                    row["lostElevationDeg"] = (min(lo, ie / 2), max(hi, ie / 2))
        for row in zones.values():
            row["lostPercent"] = round(100 * row["lostInR32"] / max(row["openInR29b"], 1), 3)
        outside[str(xyz)] = zones
    return glass, displays, outside


def pedal_sweep(added, tris):
    """Footwell parts against the pedals over their travel, and against the pilot's lower-leg space."""
    spec = read(EVIDENCE / "K01HelmClayOptions/k01-line-cockpit/pedals/fit.json")
    arm_lo, arm_hi = spec["upperArmExcursionDegrees"]
    toe_max = max(abs(v) for v in spec["toeDegrees"])
    upper, lower = np.array([860.45, 72.30]), np.array([823.00, 53.70])   # k01_line_pedals.py UPPER / LOWER
    foot = [n for n in added if n.startswith("R32 | footwell")]
    soup = np.concatenate([tris[n] for n in foot]).astype("f8")
    target = stock.tree(soup)
    flo, fhi = soup.reshape(-1, 3).min(0), soup.reshape(-1, 3).max(0)

    def turn(points, centre, degrees):
        a = math.radians(degrees)
        out = points.copy()
        dx, dz = points[..., 0] - centre[0], points[..., 2] - centre[1]
        out[..., 0] = centre[0] + dx * math.cos(a) - dz * math.sin(a)
        out[..., 2] = centre[1] + dx * math.sin(a) + dz * math.cos(a)
        return out

    hits, poses, forward, lateral, nearest, moving_count = {}, 0, -1e9, 1e9, 1e9, {}
    for side in (-1, 1):
        arm, toe = f"K01 pedals | yaw lever {side}", f"K01 pedals | toe lever {side}"
        moving = {n: bpy.data.objects[n].parent.name for n in tris
                  if bpy.data.objects[n].parent and bpy.data.objects[n].parent.name in (arm, toe)}
        if len(moving) < 25:
            raise ValueError(("Missing articulated pedal assembly", side, len(moving)))
        moving_count[str(side)] = len(moving)
        for a in np.linspace(arm_lo, arm_hi, 7):
            pin = turn(np.array([[lower[0], 0.0, lower[1]]]), upper, a)[0][[0, 2]]
            for t in np.linspace(-toe_max, toe_max, 5):
                poses += 1
                parts = []
                for n, parent in moving.items():
                    p = tris[n].astype("f8")
                    if parent == toe:
                        p = turn(turn(p, upper, a), pin, t)   # carried by the arm, then about the moved pin
                    else:
                        p = turn(p, upper, a)
                    parts.append(p)
                swept = np.concatenate(parts)
                lo, hi = swept.reshape(-1, 3).min(0), swept.reshape(-1, 3).max(0)
                forward = max(forward, float(hi[0]))
                lateral = min(lateral, float(max(flo[1] - hi[1], lo[1] - fhi[1])))
                gap = np.maximum(np.maximum(flo - hi, lo - fhi), 0)
                nearest = min(nearest, float(np.linalg.norm(gap)))
                n = len(target.overlap(stock.tree(swept)))
                if n:
                    hits[f"side {side} arm {a:+.1f} toe {t:+.1f}"] = n
    plates = [n for n in tris if n.startswith("K01 pedals | flanged footplate")]
    plate_x = max(float(tris[n].reshape(-1, 3)[:, 0].max()) for n in plates)
    box = np.array([[690.0, -45.0, 37.0], [forward, 45.0, 110.0]])    # seat front to the swept pedals, both legs
    inside = sorted(n for n in added
                    if np.all(tris[n].reshape(-1, 3).max(0) > box[0]) and np.all(tris[n].reshape(-1, 3).min(0) < box[1]))
    return dict(travelSource="Starship-Unreal-Lab/Automation/Evidence/K01HelmClayOptions/k01-line-cockpit/pedals/fit.json",
                upperArmDegrees=[arm_lo, arm_hi], toeDegreesTested=[-toe_max, toe_max], pivotsXZCm=dict(
                    fulcrum=upper.tolist(), lowerPin=lower.tolist()),
                movingObjectsPerSide=moving_count, poses=poses, hits=hits,
                footwellParts=foot, footwellBoundsCm=np.round([flo, fhi], 2).tolist(),
                sweptPedalForwardMostXCm=round(forward, 2), restFootplateForwardMostXCm=round(plate_x, 2),
                boxGapToSweptPedalsCm=round(nearest, 2), lateralGapToSweptPedalsCm=round(lateral, 2),
                legSpace=dict(boxCm=np.round(box, 2).tolist(), partsInside=inside,
                              note="seat front to the forward-most swept pedal point, |y| <= 45, floor to 110 cm"))


def r32_unchanged(added, graph):
    """Every part against the fingerprint read from the delivered K01-R33.blend.

    R34 changes three things in R32 parts on purpose, so `value` is true when the parts that differ are
    exactly those named in r34_detail (card holder, map light head, deck seam strips), the card holder and
    the strips keep their shape (vertices, triangles, transform) and the map light head gains only the
    92-triangle backing disc."""
    import r34_cabin as cab
    import r34_detail as detail
    delivered = read(PACKAGE / "r33-fingerprints.json")
    now = cab.geometry(graph)
    parts = delivered["parts"]
    differs = sorted(n for n in set(added) | set(parts)
                     if n not in now or n not in parts or now[n][0] != parts[n]["sha256"])
    expected = sorted([detail.CARD, detail.LAMP] + [n for n in added if n.startswith(detail.STRIPS)])
    reshaped = sorted(n for n in differs if n in now and n in parts and now[n][2] != parts[n]["shapeSHA256"])
    lamp_gain = now[detail.LAMP][1] - parts[detail.LAMP]["triangles"]
    ok = differs == expected and reshaped == [detail.LAMP] and lamp_gain == 92 and len(added) == 73
    return dict(value=ok, comparedWith="K01-R33.blend", partsCompared=len(added),
                identical=len(added) - len(differs), differing=differs, expectedDiffering=expected,
                shapeChanged=reshaped, mapLightTrianglesGained=lamp_gain,
                r32PartsIdentical=sum(1 for n in added if n.startswith("R32 |") and n not in differs),
                r33PartsIdentical=sum(1 for n in added if n.startswith("R33 |") and n not in differs),
                deliveredSourceSHA256=delivered["sourceSHA256"])


def access_clearance(added, boxes, tris):
    """Smallest vertex-to-surface distance from any R33 part to things the crew must still reach or that must stay open."""
    groups = {"extinguisher": ("R29 | door-side extinguisher",), "headset": ("Crew headset", "Headset dock"),
              "interphone": ("Interphone",), "twin vent": ("Inboard | pierced twin-vent", "Inboard | Cabin air", "Cabin air"),
              "overhead lamps": ("Port light", "Starboard light", "Port lamp", "Starboard lamp", "Headliner | frosted lens",
                                 "Lens | diffuser"),
              "visor and its rail": ("R32 | sun visor", "R24 windscreen | crown rail"),
              "first-aid and axe clips": ("R29 | starboard first-aid", "R29 | starboard crash axe | clips")}
    new = [n for n in added if n.startswith("R33 |")]
    out = {}
    for label, prefixes in groups.items():
        nearest = (1e9, None, None)
        for other in boxes:
            if not other.startswith(prefixes):
                continue
            theirs = np.unique(tris[other].reshape(-1, 3).astype("f8"), axis=0)
            their_tree = stock.tree(tris[other])
            for name in new:
                if float(stock.box_distance(boxes[name], boxes[other])) > 60:
                    continue
                mine = np.unique(tris[name].reshape(-1, 3).astype("f8"), axis=0)
                my_tree = stock.tree(tris[name])
                # vertex-to-surface both ways (misses only an edge crossing an edge without a vertex nearby)
                gap = min(min(their_tree.find_nearest(Vector(p))[3] for p in mine),
                          min(my_tree.find_nearest(Vector(p))[3] for p in theirs))
                if gap < nearest[0]:
                    nearest = (gap, name, other)
        out[label] = dict(gapCm=round(nearest[0], 2), r33Part=nearest[1], retained=nearest[2]) if nearest[1] else None
    return out


def verify():
    if Path(bpy.data.filepath).resolve() != CANDIDATE.resolve():
        raise ValueError("Open the saved R34 scene")
    room.preview.select_visor(False)
    graph = bpy.context.evaluated_depsgraph_get()
    changes = read(PACKAGE / "changes-r34.json")
    if changes["sha256"] != digest(CANDIDATE):
        raise ValueError("Change list belongs to another scene")
    if changes["slots"] or changes["newFinishes"]:
        raise ValueError("R34 neither rebinds a slot nor adds a finish")
    if any(changes["authorship"][k] != digest(HERE / (k + ".py")) for k in ("r32_detail", "r33_detail", "r34_detail")):
        raise ValueError("A generator changed after the scene was built")
    if changes["baseSourceSHA256"] != digest(EVIDENCE / "K01HelmOffline/R29b/K01-R29b.blend"):
        raise ValueError("The R29b scene is not the recorded baseline")
    added = [r["object"] for r in changes["changes"]]
    if any(r["action"] != "add" for r in changes["changes"]) or len(set(added)) != len(added):
        raise ValueError("R33 only adds parts")
    installed = {o["object"] for o in read(EVIDENCE / "K01HelmIntegration/native-r25/source-map.json")["objects"]}
    earlier = {r["object"] for r in read(EVIDENCE / "K01HelmOffline/R29b/changes-r29b.json")["changes"]}
    earlier |= {r["object"] for r in read(PACKAGE.parent / "candidate-r30-windscreen-deck/changes-r30.json")["changes"]}
    earlier |= {r["object"] for r in read(PACKAGE.parent / "candidate-r31-windscreen-deck-rework/changes-r31.json")["changes"]}
    if (installed | earlier) & set(added):
        raise ValueError("A new part reuses an installed, R29b, R30 or R31 name")
    modules = {o["object"]: o["module"] for o in read(
        EVIDENCE / "K01HelmIntegration/native-r25/source-map.json")["objects"]}
    known = set(modules.values())
    if any(r["module"] not in known for r in changes["changes"]):
        raise ValueError("A change row names a module that is not installed")
    authored = {o.name for o in bpy.context.scene.objects
                if o.type == "MESH" and len(o.data.polygons) and not o.hide_render and o.visible_camera
                and any(c.name.startswith(("R32 |", "R33 |")) for c in o.users_collection)}
    unlisted = sorted(authored ^ set(added))
    if unlisted:
        raise ValueError(("R32 / R33 collections and change list differ", unlisted))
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
    # Support chain (as r29b_check.py): every part must reach a retained mounting surface through recorded laps.
    held = {name for name in added if any(other not in added for other in laps.get(name, {}))}
    grew = True
    while grew:
        grew = False
        for name in added:
            if name not in held and any(other in held for other in added
                                        if other in laps.get(name, {}) or name in laps.get(other, {})):
                held.add(name)
                grew = True
    loose = [name for name in added if name not in held]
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
    deck_rise = {name: round(extents[name][1][2] - deck_top, 3) for name in added
                 if name.startswith(("R32 | deck", "R33 | deck"))}
    unchanged, access = r32_unchanged(added, graph), access_clearance(added, boxes, tris)
    pedals = pedal_sweep(added, tris)
    glass, displays, outside = sight(added, tris)
    display_hits = sum(sum(b.values()) for views in displays.values() for b in views.values())
    centre_lost = sum(views["front centre light"]["lostInR32"] for views in outside.values())
    result = dict(
        modelSHA256=changes["sha256"], baseSHA256=changes["baseSourceSHA256"], newParts=added,
        newPartTriangles={name: int(len(tris[name])) for name in added},
        triangleDelta=int(sum(len(tris[name]) for name in added)), newPartBounds=extents,
        permittedLaps=laps, newPartContacts={n: bad.get(n, {}) for n in added},
        mountedPartsWithoutContact=unsupported, partsWithoutSupportChain=loose,
        supportChainRoots=sorted(n for n in added if any(o not in added for o in laps.get(n, {}))),
        doorSweepHits=door_hits,
        capsuleSurfaceMarginCm=margin,
        walkingCapsuleClearanceCm={n: round(v + radius, 3) for n, v in margin.items()}, capsuleRadiusCm=radius,
        deckPartRiseAboveDeckCm=deck_rise, pedalSweep=pedals, r32PartsUnchanged=unchanged,
        accessClearanceCm=access, triangleBudget=BUDGET,
        sight=dict(eyes=[list(e) for e in EYES], glassSheetIntersections=glass, eyeToLCDObstructions=displays,
                   samplesPerDisplayPerEye=3321, outsideView=outside,
                   directionGrid="azimuth -95..95 deg, elevation -30..70 deg, 0.5 deg steps, per eye",
                   mainViewZone=f"front pane between the two bows (|y| < {BOW_INNER_Y:g} cm at the glass), "
                                "every elevation from sill to crown",
                   displaySamplesBlocked=display_hits, mainViewDirectionsLost=centre_lost),
        scope=("Open R34 source in Blender cm; newParts are the 45 rebuilt R32 parts plus the R33 parts, and the "
               "keys named ...InR32 keep their R32 spelling but count both. r32PartsUnchanged keeps its R33 key "
               "name but in R34 compares all 73 parts with the delivered K01-R33.blend and is true when only the "
               "three ordered finish changes differ (see its fields). accessClearanceCm is the nearest "
               "vertex-to-surface distance taken both ways (parts further than 60 cm by box are skipped), not a reach test. Triangle-triangle intersection only: full containment and "
               "penetration depth are not tested; support is a chain of recorded triangle laps to a retained "
               "mounting surface, not a structural check. Door leaves at 0/47.5/95 cm. Capsule margin "
               "is the triangle-box distance to three spheres on the straight entry line y=0 minus the radius; "
               "no other route, no seated reach, no cooked collision, no pixels. Pedal sweep: rigid rotation of the "
               "modelled pedal parts through the design travel in the pedal fit.json (not bound to gameplay), "
               "against the footwell parts only; leg space is an axis-aligned box. Sight lines are straight rays "
               "from four fixed seated eye points against the new parts only: a direction counts as lost when "
               "it reached a fitted glass sheet (front, port side, starboard side; R23 fit.json) in R29b and "
               "now meets a new part first; head movement, the deployed visor, "
               "reflections and the client camera are not tested. mountedPartsWithoutContact lists parts that "
               "have a declared mounting surface but no triangle crossing it."))
    Path(PACKAGE / "check.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    print("BAD", json.dumps(bad, ensure_ascii=False))
    print("LAPS", json.dumps({k: sorted(v) for k, v in laps.items()}, ensure_ascii=False))
    print("UNSUPPORTED", unsupported, "LOOSE", loose)
    print("DOORS", door_hits, "MARGIN_MIN", min(margin.values()), "PARTS", len(added),
          "TRIS", result["triangleDelta"], "DECK_RISE_MAX", max(deck_rise.values()),
          "R33_DECK_RISE_MAX", max(v for n, v in deck_rise.items() if n.startswith("R33 |")),
          "R32_UNCHANGED", json.dumps(unchanged, ensure_ascii=False))
    print("ACCESS", json.dumps(access, ensure_ascii=False))
    print("PEDALS", json.dumps(pedals, ensure_ascii=False))
    print("GLASS", glass, "DISPLAY_HITS", display_hits, "CENTRE_LOST", centre_lost)
    print("OUTSIDE", json.dumps(outside["(725, 0, 187)"], ensure_ascii=False))
    if bad or door_hits or min(margin.values()) < 0 or unsupported or loose or any(glass.values()) \
            or display_hits or centre_lost or result["triangleDelta"] > BUDGET or not unchanged["value"] \
            or pedals["hits"] or pedals["legSpace"]["partsInside"] \
            or max(v for n, v in deck_rise.items() if "deck seam" in n) > 0.6 \
            or max(v for n, v in deck_rise.items() if n.startswith("R33 |")) > 0.5:
        raise ValueError("An R32 or R33 part breaks a lap rule, its support, a door sweep, the capsule, a sight line, the pedal sweep or the budget")
    print("R34 CHECK PASSED")


if __name__ == "__main__":
    verify()
