"""Measure ship-local R22 installation geometry without launching Blender or Unreal.

Windows: use Blender 5.2's 5.2/python/bin/python.exe -B measure_r22.py
"""
import hashlib
import importlib
import json
import re
import struct
import sys
from pathlib import Path

import numpy as np


LAB = Path(__file__).resolve().parents[3]
EVIDENCE = LAB / "Automation/Evidence"
HELM = EVIDENCE / "K01HelmIntegration"
NATIVE = HELM / "native-r22"
OUTPUT = EVIDENCE / "K01HelmOffline/R23/fit.json"
SOURCE = LAB / "SourceData"
WINDOWS = {"part_01821": "starboard", "part_01822": "front", "part_01823": "port"}
ANCHORS = {
    "starboardStickMount": "Sidestick | gimbal mounting block",
    "starboardStickGrip": "stick",
    "portPowerPivot": "Quadrant | common transverse pivot",
    "portPowerGrip": "Throttle | thumb shoulder and scalloped elastomer",
    "starboardBerthSelectorAxle": "K01 hand | wheel journal",
    "portPedalPin": "K01 pedals | original footplate pin L",
    "starboardPedalPin": "K01 pedals | original footplate pin R",
    "seatCushion": "Upholstery | waterfall seat and formed thigh rolls",
    "seatPan": "Seat base | formed cushion pan",
}
for prefix, count in (("Seat rail | extruded floor track", 2), ("Seat riser | through-deck anchor pad", 4)):
    for i in range(count):
        ANCHORS[f"{'rail' if count == 2 else 'riserFoot'}{i}"] = prefix + (f".{i:03}" if i else "")


def load(path):
    return json.loads(path.read_bytes())


def sha(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def rnd(a, places=3):
    return np.round(np.asarray(a, dtype=float), places).tolist()


def box(tris):
    v = tris.reshape(-1, 3)
    return np.array([v.min(0), v.max(0)])


def installed_identity():
    receipt_file = EVIDENCE / "IntegratedDeparture/normal-r22/installed.json"
    receipt = load(receipt_file)
    desktop = Path(receipt["target"]) / "WayfarerCandidate/Content"
    manifest = desktop / "Vessels/K01/flightdeck.json"
    cooked = load(NATIVE / "cooked.json")
    assembly = load(HELM / "craft-r22/assembly.json")
    checked = {}
    for path in [manifest] + [desktop / "Paks" / name for name in cooked["patch"]]:
        h = sha(path)
        assert h == receipt["hashes"][(Path("WayfarerCandidate/Content") / path.relative_to(desktop)).as_posix()]
        if path != manifest:
            assert h == cooked["patch"][path.name]["sha256"]
        checked[path.name] = h
    assert sha(NATIVE / "shipping-flightdeck.json") == checked[manifest.name]
    source_hash = sha(Path(assembly["source"]))
    glb_hash = sha(NATIVE / "K01-helm.glb")
    assert source_hash == assembly["sha256"] == cooked["source"] == load(NATIVE / "source-map.json")["sha256"]
    assert glb_hash == cooked["glbSHA256"] == load(NATIVE / "installed-fit.json")["compiledSourceGLB"]
    return load(manifest), {"task": receipt["task"], "installReceipt": receipt_file.relative_to(LAB).as_posix(),
                            "installedFilesActuallyHashed": checked, "blendSHA256": source_hash, "glbSHA256": glb_hash}


def deck_objects(plan):
    # Read final, full GLB. Coordinates are baked; object ownership comes from the author's face ranges.
    path = NATIVE / "K01-helm.glb"
    with path.open("rb") as handle:
        handle.seek(12)
        size, kind = struct.unpack("<I4s", handle.read(8))
        assert kind == b"JSON"
        glb = json.loads(handle.read(size))
        handle.read(8)
        data = np.memmap(path, mode="r", dtype="u1", offset=handle.tell())

    def read(index, width):
        a = glb["accessors"][index]
        view = glb["bufferViews"][a["bufferView"]]
        return np.frombuffer(data, {5126: "<f4", 5125: "<u4"}[a["componentType"]],
                             a["count"] * width, view["byteOffset"] + a.get("byteOffset", 0)).reshape(-1, width)

    modules = {r["asset"].split(".")[-1]: r["name"] for r in plan["modules"]}
    mats = {v["code"]: k for k, v in load(NATIVE / "materials-source.json").items()}
    arrays = {}
    for m in glb["meshes"]:
        for p in m["primitives"]:
            material = mats[glb["materials"][p["material"]]["name"]]
            coords = read(p["attributes"]["POSITION"], 3)[:, [0, 2, 1]].astype(float) * 100
            arrays[modules[m["name"]], material] = coords, read(p["indices"], 1).reshape(-1, 3)
    for r in load(NATIVE / "source-map.json")["objects"]:
        pieces = []
        for mat, start, count in r["primitiveRanges"]:
            v, i = arrays[r["module"], mat]
            pieces.append(v[i[start:start+count]])
        yield r["object"], np.concatenate(pieces), r


def hull_objects(plan):
    # Blender's standalone FBX reader; no scene, no GUI and no dependency on bpy.
    sys.path.insert(0, str(Path(sys.prefix).parent / "scripts/addons_core/io_scene_fbx"))
    import fbx2json

    parts = load(SOURCE / "import-manifest.json")["parts"]
    binding = load(SOURCE / "runtime-bindings.json")
    actors = {r["actor"]: r for r in binding["actors"]}
    door = next(d for d in binding["motion"]["doors"] if d["id"] == "n01100")
    assert door["panels"] == ["n01101", "n01107"] and door["halfWidth"] == .9
    retired = set(plan["retire"])
    rows = {r["id"]: r for r in parts if r["id"] not in retired and
            actors[r["id"]]["kind"] == "visual" and (not actors[r["id"]]["mechanism"] or
            "/FlightPressureDoor/" in r["sourcePath"]) and
            np.all(np.array(r["boundsMax"]) >= [380, -330, -20]) and
            np.all(np.array(r["boundsMin"]) <= [1020, 330, 300])}
    live = load(EVIDENCE / "Cabin608/native/reopen.json")
    for batch in sorted({r["fbx"] for r in rows.values()}):
        # Blender's reader initialises the sentinel size only once per module import.
        importlib.reload(fbx2json)
        tree, _ = fbx2json.parse(str(SOURCE / "FBX" / batch), use_namedtuple=True)
        for obj in next(n for n in tree.elems if n.id == b"Objects").elems:
            if obj.id != b"Geometry":
                continue
            name = obj.props[1].split(b"\0")[0].decode()
            if name not in rows:
                continue
            r = rows[name]
            if name in live:
                lod = live[name]["lods"][0]
                v = np.array(lod["positions"]) + r["origin"]
                indices = np.array(lod["indices"])
            else:
                d = {n.id: n.props[0] for n in obj.elems if n.id in (b"Vertices", b"PolygonVertexIndex")}
                v = np.asarray(d[b"Vertices"]).reshape(-1, 3) * [100, -100, 100] + r["origin"]
                ix = np.asarray(d[b"PolygonVertexIndex"])
                indices = np.where(ix < 0, -1-ix, ix)
            yield name, v[indices.reshape(-1, 3)], r


class Chord:
    """Two-sided intersections with actual triangles; store only the two closest surfaces."""
    def __init__(self, origin, axis, door="closed", accepted=None):
        self.origin = np.array(origin, dtype=float)
        self.axis = axis
        self.cross = [(axis+1) % 3, (axis+2) % 3]
        self.door = door
        self.accepted = accepted
        self.hits = [None, None]

    def measure(self, name, t, bounds):
        if self.accepted and name not in self.accepted:
            return
        j, k = self.cross
        x, y = self.origin[j], self.origin[k]
        if x < bounds[0, j]-.0001 or x > bounds[1, j]+.0001 or y < bounds[0, k]-.0001 or y > bounds[1, k]+.0001:
            return
        # Barycentrics in the orthogonal plane; axis-aligned ray, two-sided triangles.
        a, b, c = t[:, 0], t[:, 1]-t[:, 0], t[:, 2]-t[:, 0]
        denom = b[:, j]*c[:, k]-b[:, k]*c[:, j]
        valid = np.abs(denom) > 1e-10
        dx, dy = x-a[:, j], y-a[:, k]
        safe = np.where(valid, denom, 1)
        u = (dx*c[:, k]-dy*c[:, j])/safe
        v = (b[:, j]*dy-b[:, k]*dx)/safe
        inside = valid & (u >= -1e-8) & (v >= -1e-8) & (u+v <= 1+1e-8)
        value = (a[:, self.axis] + u*b[:, self.axis] + v*c[:, self.axis])[inside]
        for index, sign in enumerate((-1, 1)):
            dist = (value-self.origin[self.axis])*sign
            dist = dist[dist >= 0]
            if len(dist) and (not self.hits[index] or dist.min() < self.hits[index][0]):
                self.hits[index] = (float(dist.min()), name)

    def record(self):
        if not all(self.hits):
            raise ValueError(f"Unbounded chord {self.origin}, {self.axis}: {self.hits}")
        a, b = self.hits
        return {"axis": "XYZ"[self.axis], "through": rnd(self.origin),
                "limits": rnd([self.origin[self.axis]-a[0], self.origin[self.axis]+b[0]]),
                "span": rnd(a[0]+b[0]), "surfaces": [a[1], b[1]]}


def crosses_prism(tris, bounds, prism):
    """Triangle/box separating axes, including all three box axes in the broad phase."""
    lo, hi = prism
    if np.any(bounds[1] < lo) or np.any(bounds[0] > hi):
        return False
    mask = ((tris.max(1) >= lo) & (tris.min(1) <= hi)).all(1)
    t = tris[mask] - (lo+hi)/2
    if not len(t):
        return False
    half = (hi-lo)/2
    edges = np.roll(t, -1, axis=1)-t
    axes = [np.cross(edges[:, 0], edges[:, 1])]
    for i in range(3):
        axes.extend(np.cross(edges[:, i], axis) for axis in np.eye(3))
    overlaps = np.ones(len(t), dtype=bool)
    for axis in axes:
        projected = np.einsum("tvi,ti->tv", t, axis)
        limit = np.abs(axis) @ half
        overlaps &= (projected.min(1) <= limit) & (projected.max(1) >= -limit)
    return bool(overlaps.any())


def main():
    plan, identity = installed_identity()
    sample = load(HELM / "craft-r22/shipping/haven/1080/phase-108.json")
    photo = next(s for s in sample["presentationMetrics"]["samples"] if s["view"] == "pilot-workspace-clean")
    eye = [float(a) for a in re.findall(r"[XYZ]=([-\d.]+)", photo["eye"])]
    assert sample["passed"] and sample["actualPackagedClient"] and photo["seated"] and eye == [725, 0, 187]
    doors = {"part_01075", "part_01078", "part_01079", "part_01081", "part_01084", "part_01085"}
    chords = {f"width_x{x}_z{z}": Chord([x, 0, z], 1)
              for x in (490, 590, 650, 725, 790, 850) for z in (95, 165, 187)}
    chords.update({f"height_x{x}_y{y}": Chord([x, y, 187], 2)
                   for x, y in ((490, 0), (590, 0), (650, 100), (725, 0), (725, 100), (790, 0))})
    chords["depth_through_eye"] = Chord(eye, 0)
    chords["depth_door_skin_to_front_glass_at_eye_level"] = Chord([725, 1, 187], 0, accepted=doors | set(WINDOWS))
    chords.update({f"door_width_x{x}_z{z}": Chord([x, 0, z], 1, "open")
                   for x in (405.5, 430, 449) for z in (35, 125, 220)})
    chords.update({f"door_height_x{x}": Chord([x, 0, 125], 2, "open") for x in (405.5, 430, 449)})
    anchors, windows, leaves, screens = {}, {}, {}, {}
    source_planes = load(NATIVE / "screen-planes.json")
    roles = dict(zip(("flight", "systems", "berth", "nav"), plan["displays"]))
    anchor_names = {v: k for k, v in ANCHORS.items()}
    source_deltas = {}
    envelope = np.array([[np.inf]*3, [-np.inf]*3])
    # Avoid the two 4.25 cm deck ribs and the upper return at the cabin end.
    prism = np.array([[399, -89.99, 4.26], [460, 89.99, 242]])
    intruders = []

    for name, tris, row in deck_objects(plan):
        bb = box(tris)
        envelope[0] = np.minimum(bb[0], envelope[0])
        envelope[1] = np.maximum(bb[1], envelope[1])
        if crosses_prism(tris, bb, prism):
            intruders.append(name)
        authored = np.array(row["nativeBounds"]) * [1, -1, 1]
        expected = np.sort(authored, axis=0)
        source_deltas[name] = float(np.max(np.abs(bb - expected)))
        if name in anchor_names:
            anchors[anchor_names[name]] = {"source": name, "bounds": rnd(bb), "boundsCentre": rnd(bb.mean(0))}
        if row["module"].startswith("Screen "):
            role = row["module"].removeprefix("Screen ")
            corners = np.array(source_planes[role]) * [1, -1, 1]
            points = tris.reshape(-1, 3)
            assert max(np.linalg.norm(points-c, axis=1).min() for c in corners) < .001
            screen = roles[role]
            assert np.linalg.norm(corners.mean(0)-screen["centre"]) < .13
            screens[role] = {"widgetKey": screen["key"], "activeCentre": rnd(screen["centre"]),
                             "activeWH": rnd([screen["width"], screen["height"]]),
                             "normal": rnd(screen["normal"], 6), "up": rnd(screen["up"], 6),
                             "lcdCornersUV00_10_11_01": rnd(corners),
                             "lcdWH": rnd([np.linalg.norm(corners[i]-corners[0]) for i in (1, 3)])}
        for chord in chords.values():
            chord.measure(name, tris, bb)
    assert anchors.keys() == ANCHORS.keys() and screens.keys() == roles.keys()
    for name, tris, row in hull_objects(plan):
        bb = box(tris)
        if name in WINDOWS:
            v, indexes = np.unique(tris.reshape(-1, 3), axis=0, return_inverse=True)
            windows[WINDOWS[name]] = {"part": name, "bounds": rnd(bb), "vertices": rnd(v),
                                      "triangles": indexes.reshape(-1, 3).tolist()}
        if name in doors:
            sign = -1 if "/Node_1101/" in row["sourcePath"] else 1
            closed = np.array([0, sign*45, 0])
            opened = np.array([0, sign*140, 0])
            leaves[name] = {"closedBounds": rnd(bb+closed), "openBounds": rnd(bb+opened)}
            if crosses_prism(tris+opened, bb+opened, prism):
                intruders.append(name)
            for chord in chords.values():
                offset = opened if chord.door == "open" else closed
                chord.measure(name, tris+offset, bb+offset)
        else:
            if crosses_prism(tris, bb, prism):
                intruders.append(name)
            for chord in chords.values():
                chord.measure(name, tris, bb)
    assert set(leaves) == doors and set(windows) == set(WINDOWS.values())
    assert not intruders, intruders
    loose = {n: rnd(d) for n, d in source_deltas.items() if d > .001}
    assert set(loose) == {"Hull lining | CockpitWindowReturnLeft", "Hull lining | CockpitWindowReturnRight"}
    result = {
        "baseline": identity, "units": "cm, UE K01 ship-local; +X forward, +Y starboard, +Z up",
        "origin": {"reference": "Original K01 ship root (not seat, eye, or threshold). Z=0 is a datum, not a level finished floor.",
                   "blenderCmToUE": "[x,-y,z]", "glTFmetresToUE": "100*[x,z,y]",
                   "unityMetresToUE": "100*[z,x,y]", "frameActor": "part_01693",
                   "frameActorOrigin": rnd(plan["anchorOrigin"]), "rackRelativeToFrame": rnd(-np.array(plan["anchorOrigin"]))},
        "eye": {"point": rnd(eye), "seatedPawnCentre": [725, 0, 111], "interactionFeetTarget": [590, 0, 0],
                "source": "craft-r22/shipping/haven/1080/phase-108.json: pilot-workspace-clean; WayfarerCharacter.cpp::ToggleSeat"},
        "chordMethod": "First visible geometry surfaces in both axis directions at the specified station. Includes installed furniture, glazing, retained source hull. Closed door except door_* = fully open. Sections, not maximum empty boxes, pawn clearance, or sweeps. One explicitly filtered structural depth excludes furniture.",
        "exportedInstallModulesEnvelope": {"minMax": rnd(envelope), "widthHeightDepth": rnd((envelope[1]-envelope[0])[[1, 2, 0]]),
                                           "scope": "R22 exported fitting faces only; excludes retained hull, doors and glazing; not interior clearance."},
        "sections": {k: c.record() for k, c in chords.items()},
        "windows": windows, "windowScope": "Laminate geometry incl. hidden edge, not unmasked opening. Use actual vertices/triangles, not AABBs.",
        "door": {"id": "n01100", "leafTravelCm": 95, "leafPositionsFromNeutralY": {"closed": [-45, 45], "open": [-140, 140]},
                 "leaves": leaves, "motionSource": "SourceData/runtime-bindings.json + WayfarerMechanisms.cpp::Apply",
                 "openTestPrism": {"minMax": rnd(prism), "widthHeightDepth": rnd((prism[1]-prism[0])[[1, 2, 0]]),
                                   "intersectingObjects": intruders, "freeOfTestedGeometry": not intruders,
                                   "method": "Continuous triangle/AABB intersection on final GLB and open retained hull surfaces; not a pawn sweep or a maximal rectangle."}},
        "screens": screens, "screenScope": "active = installed widget plane; lcdCorners = physical LCD mesh UV corners",
        "seatAndControls": anchors, "anchorScope": "Rest pose; centres are geometric AABB midpoints of the named bearing, block, grip, or pad, not animated pivots or anatomical seat points.",
        "precision": {"printedCm": .001, "maxAnchorVsNamedSourceBoundsDeltaCm": rnd(max(source_deltas[n] for n in anchor_names), 6),
                      "maxOtherThanTwoCutReturnsVsSourceBoundsCm": rnd(max(d for n, d in source_deltas.items() if n not in loose), 6),
                      "sourceBoundsExceedFaceBoundsCm": loose,
                      "boundsNote": "source-map.nativeBounds includes all mesh vertices; two trimmed window returns have much smaller emitted faces. All measurements here use referenced triangle vertices.",
                      "scope": "No cooked collision sweep, clearance outside sampled lines, or pixel inference. Numerical precision does not bound LOD/collision or animation discrepancies."},
        "sources": ["Automation/Evidence/K01HelmIntegration/craft-r22/assembly.json", "Automation/Evidence/K01HelmIntegration/native-r22/{cooked.json,source-map.json,K01-helm.glb,screen-planes.json}",
                    "SourceData/{import-manifest.json,runtime-bindings.json,FBX/batch_*.fbx}",
                    "Automation/Evidence/Cabin608/native/reopen.json (retained native LOD0 overrides)",
                    "Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerKestrelHelm.cpp"]}
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    tmp = OUTPUT.with_suffix(".tmp")
    tmp.write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    tmp.replace(OUTPUT)
    print(OUTPUT)
    for key, entry in result["sections"].items():
        print(key, entry["limits"], entry["span"], entry["surfaces"])


if __name__ == "__main__":
    main()
