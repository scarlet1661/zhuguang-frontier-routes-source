"""One-off: turn the copied r30_check.py into r31_check.py."""
import sys
from pathlib import Path

path = Path(sys.argv[1])
t = path.read_text(encoding="utf8")


def swap(a, b):
    global t
    if t.count(a) != 1:
        raise SystemExit(("unexpected occurrences", a[:70], t.count(a)))
    t = t.replace(a, b)


doc_end = t.index('"""', 3) + 3
t = '''"""R31 checks: the r30_check.py scope, a support chain as in r29b_check.py, and side-window sight lines.

* exact per-part lap rules: a new part may only intersect its own assembly or the mounting surfaces
  written for it in changes-r31.json ("mounts", taken from the build's ray measurements);
* support chain: every new part must reach a retained mounting surface through recorded laps;
* the renderable parts of the R31 collection equal the change list;
* both sliding door leaves at 0 / 47.5 / 95 cm;
* surface margin to the walking capsule on the straight entry line;
* sight: the four seated eye points to the four displays, the three glass sheets, and a direction
  grid classified by which glass sheet (front centre, front outer, port side, starboard side) it reaches.

Run on the saved K01-R31.blend with no arguments. Reads Starship-Unreal-Lab, writes only check.json here.
"""''' + t[doc_end:]

swap('CANDIDATE = PACKAGE / "K01-R30.blend"', 'CANDIDATE = PACKAGE / "K01-R31.blend"')
swap('    """Seated sight lines against the new parts only (they are the only difference from R29)."""',
     '    """Seated sight lines against the new parts only (they are the only difference from R29b)."""')
swap('''    glass = {}
    for key, pane in fit["windows"].items():
        sheet = BVHTree.FromPolygons([author(v) for v in pane["vertices"]], pane["triangles"], all_triangles=True)
        glass[key] = sorted({names[i] for i, _ in tree.overlap(sheet)})
''', '''    glass, sheets = {}, {}
    for key, pane in fit["windows"].items():
        sheet = BVHTree.FromPolygons([author(v) for v in pane["vertices"]], pane["triangles"], all_triangles=True)
        glass[key] = sorted({names[i] for i, _ in tree.overlap(sheet)})
        # fit.json is in the Unreal frame: its "starboard" sheet lies at +y here, which is the port side
        side = {"front": "front", "starboard": "port side window", "port": "starboard side window"}[key]
        if key != "front" and (sum(author(v).y for v in pane["vertices"]) > 0) != (side == "port side window"):
            raise ValueError(("Side window sheet is not where expected", key))
        sheets[side] = sheet
''')
a = t.index("    outside = {}\n")
b = t.index("    return glass, displays, outside")
t = t[:a] + '''    outside = {}
    zone_names = ("front centre light", "front outer lights", "port side window", "starboard side window")
    for xyz in EYES:
        eye = Vector(xyz)
        zones = {z: dict(openInR29b=0, lostInR31=0, lostBy={}, lostElevationDeg=None) for z in zone_names}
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
                    row["lostInR31"] += 1
                    row["lostBy"][blockers[0]] = row["lostBy"].get(blockers[0], 0) + 1
                    lo, hi = row["lostElevationDeg"] or (ie / 2, ie / 2)
                    row["lostElevationDeg"] = (min(lo, ie / 2), max(hi, ie / 2))
        for row in zones.values():
            row["lostPercent"] = round(100 * row["lostInR31"] / max(row["openInR29b"], 1), 3)
        outside[str(xyz)] = zones
''' + t[b:]
swap('''    scene, graph = bpy.context.scene, bpy.context.evaluated_depsgraph_get()
    new = set(added)
''', '''    scene, graph = bpy.context.scene, bpy.context.evaluated_depsgraph_get()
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
''')
swap('changes = read(PACKAGE / "changes-r30.json")', 'changes = read(PACKAGE / "changes-r31.json")')
swap('''    if changes["authorship"]["r30_detail"] != digest(HERE / "r30_detail.py"):
        raise ValueError("r30_detail.py changed after the scene was built")
    if changes["baseSourceSHA256"] != digest(EVIDENCE / "K01HelmOffline/R29/K01-R29.blend"):
        raise ValueError("The frozen R29 scene is not the recorded baseline")''',
     '''    if changes["authorship"]["r31_detail"] != digest(HERE / "r31_detail.py"):
        raise ValueError("r31_detail.py changed after the scene was built")
    if changes["baseSourceSHA256"] != digest(EVIDENCE / "K01HelmOffline/R29b/K01-R29b.blend"):
        raise ValueError("The R29b scene is not the recorded baseline")''')
swap('raise ValueError("R30 only adds parts")', 'raise ValueError("R31 only adds parts")')
swap('earlier = {r["object"] for r in read(EVIDENCE / "K01HelmOffline/R29/changes-r29.json")["changes"]}',
     'earlier = {r["object"] for r in read(EVIDENCE / "K01HelmOffline/R29b/changes-r29b.json")["changes"]}\n'
     '    earlier |= {r["object"] for r in read(PACKAGE.parent / "candidate-r30-windscreen-deck/changes-r30.json")["changes"]}')
swap('raise ValueError("A new part reuses an installed or R29 name")',
     'raise ValueError("A new part reuses an installed, R29b or R30 name")')
swap('and any(c.name.startswith("R30 |") for c in o.users_collection)}',
     'and any(c.name.startswith("R31 |") for c in o.users_collection)}')
swap('raise ValueError(("R30 collection and change list differ", unlisted))',
     'raise ValueError(("R31 collection and change list differ", unlisted))')
swap('''    unsupported = sorted(n for n in added if mounts[n] and not any(m in laps.get(n, {}) for m in mounts[n]))
''', '''    unsupported = sorted(n for n in added if mounts[n] and not any(m in laps.get(n, {}) for m in mounts[n]))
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
''')
swap('''        mountedPartsWithoutContact=unsupported, doorSweepHits=door_hits,''',
     '''        mountedPartsWithoutContact=unsupported, partsWithoutSupportChain=loose,
        supportChainRoots=sorted(n for n in added if any(o not in added for o in laps.get(n, {}))),
        doorSweepHits=door_hits,''')
swap('centre_lost = sum(views["front centre light"]["lostInR30"] for views in outside.values())',
     'centre_lost = sum(views["front centre light"]["lostInR31"] for views in outside.values())')
swap('''        scope=("Open R30 source in Blender cm. Triangle-triangle intersection only: full containment, floating "
               "parts, support and penetration depth are not tested. Door leaves at 0/47.5/95 cm. Capsule margin "''',
     '''        scope=("Open R31 source in Blender cm. Triangle-triangle intersection only: full containment and "
               "penetration depth are not tested; support is a chain of recorded triangle laps to a retained "
               "mounting surface, not a structural check. Door leaves at 0/47.5/95 cm. Capsule margin "''')
swap('''"from four fixed seated eye points against the new parts only: a direction counts as lost when "
               "it reached glass in R29 and now meets a new part first; head movement, the deployed visor, "
               "reflections and the client camera are not tested. mountedPartsWithoutContact lists parts that "''',
     '''"from four fixed seated eye points against the new parts only: a direction counts as lost when "
               "it reached a fitted glass sheet (front, port side, starboard side; R23 fit.json) in R29b and "
               "now meets a new part first; head movement, the deployed visor, "
               "reflections and the client camera are not tested. mountedPartsWithoutContact lists parts that "''')
swap('print("UNSUPPORTED", unsupported)', 'print("UNSUPPORTED", unsupported, "LOOSE", loose)')
swap('    if bad or door_hits or min(margin.values()) < 0 or unsupported or any(glass.values()) or display_hits \\\n'
     '            or centre_lost or result["triangleDelta"] > 25000:',
     '    if bad or door_hits or min(margin.values()) < 0 or unsupported or loose or any(glass.values()) \\\n'
     '            or display_hits or centre_lost or result["triangleDelta"] > 26000 \\\n'
     '            or max(deck_rise.values()) > 0.6 + 0.115:')
swap('raise ValueError("An R30 part breaks a lap rule, a door sweep, the walking capsule, a sight line or the budget")',
     'raise ValueError("An R31 part breaks a lap rule, its support, a door sweep, the capsule, a sight line or the budget")')
swap('print("R30 CHECK PASSED")', 'print("R31 CHECK PASSED")')
swap('''            if obj.name not in new:
                return obj.name, p, passed
            if obj.name not in passed:
                passed.append(obj.name)
''', '''            if obj.name.startswith("Transparency |"):   # modelled glass is not an obstruction
                origin = p + direction * 0.02
                continue
            if obj.name not in new:
                return obj.name, p, passed
            if obj.name not in passed:
                passed.append(obj.name)
''')
swap('''            or max(deck_rise.values()) > 0.6 + 0.115:''',
     '''            or max(v for n, v in deck_rise.items() if "deck seam" in n) > 0.6:''')
swap('raise ValueError("Open the saved R30 scene")', 'raise ValueError("Open the saved R31 scene")')
path.write_text(t, encoding="utf8", newline="\n")
print("patched", len(t))
