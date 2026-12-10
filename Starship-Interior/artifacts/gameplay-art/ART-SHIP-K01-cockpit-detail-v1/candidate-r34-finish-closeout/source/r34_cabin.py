"""Build R34 on the revised R29b scene and record its change list; fingerprint R33; photograph R33 / R34.

Fingerprint: blender K01-R33.blend --python r34_cabin.py -- fingerprint     (writes r33-fingerprints.json)
Build:       blender K01-R29b.blend --python r34_cabin.py
Render:      blender <K01-R33.blend | K01-R34.blend> --python r34_cabin.py -- <camera> [<camera> ...]
Nothing is written under Starship-Unreal-Lab or into earlier packages: every output goes to this package.
Renders are author previews on the CPU (Cycles, 48 samples, denoised, 1920x1080), not client frames.
"""
import hashlib
import importlib
import json
import math
import os
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
PACKAGE = HERE.parent
LAB = Path(os.environ.get("K01_LAB", HERE.parents[5] / "Starship-Unreal-Lab"))
sys.path.insert(0, str(HERE))
sys.path.insert(1, str(LAB / "Tools/K01HelmIntegration/offline"))
import r24_cabin as room  # read-only: camera table and the A/B instrument shade selector

SOURCE = LAB / "Automation/Evidence/K01HelmOffline/R29b/K01-R29b.blend"
PREVIOUS = PACKAGE.parent / "candidate-r33-overhead-bulkhead-deck/K01-R33.blend"  # the round being replaced
PREVIOUS_SHA = "44ed38027f8e59c8b30c9996ab6aeaffc9d3183482e497663b45935da4791e6a"
BASE_SHA = "335531a4aea11830892d9eeb262a0b6e5e49fdbc9dbdfd558d0ad9a51466e3b1"
CANDIDATE = PACKAGE / "K01-R34.blend"
PRINTS = PACKAGE / "r33-fingerprints.json"
BUDGET = 62000
CAMERAS = dict(room.CAMERAS)
CAMERAS.update({  # the R32 author views
    "visor": ((752, 30, 196), (792, 4, 250), 70),
    "compass": ((742, 30, 196), (822, 86, 218), 42),
    "lamp": ((742, -30, 196), (822, -84, 216), 42),
    "deck-aft": ((640, 40, 168), (530, 130, 2), 78),
    "cover": ((600, 120, 95), (556, 176, 2), 62),
    "seam": ((660, -60, 120), (628, -120, 2), 70),
    "visor-edge": ((738, -34, 214), (776, 4, 247), 60),
    "strip-low": ((668, -40, 9), (630, -92, 1.9), 40),
    "fascia-port": ((648, 105, 118), (575, 229, 36), 68),
    "fascia-starboard": ((648, -105, 118), (575, -229, 36), 68),
    "footwell-wall": ((792, -22, 84), (868, -55, 58), 48),
})
CAMERAS.update({  # the R33 author views
    "overhead-seat": ((725, 0, 187), (655, 8, 243), 88),
    "overhead-entry": ((500, 0, 172), (630, 0, 243), 88),
    "rear-port": ((590, 30, 150), (454, 135, 125), 62),
    "rear-starboard": ((590, -30, 150), (454, -135, 130), 62),
    "wall-starboard": ((600, -95, 158), (548, -221, 158), 80),
    "deck-tread": ((560, 40, 150), (488, 0, 2), 60),
    "axe-close": ((598, -190, 95), (573, -222, 79), 26),
})
CARD_VIEW = PACKAGE / "close-views.json"                     # written by the build from the measured part centres
if CARD_VIEW.is_file():
    for _name, _view in json.loads(CARD_VIEW.read_text(encoding="utf8")).items():
        CAMERAS[_name] = (tuple(_view["eye"]), tuple(_view["aim"]), _view["fov"])

DELIVERED_VIEWS = ("pilot", "whole", "rear", "feet", "windscreen", "visor", "compass", "lamp", "deck-aft", "cover",
                   "visor-edge", "strip-low", "fascia-port", "fascia-starboard", "footwell-wall", "card", "lamp-close",
                   "overhead", "wall", "door-low", "overhead-seat", "overhead-entry", "rear-port",
                   "rear-starboard", "wall-starboard", "deck-tread", "axe-close")
CLOSEOUT_VIEWS = ("card", "compass", "strip-low", "deck-aft", "lamp-close", "lamp")   # the only views rendered here


def digest(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def save_json(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf8")


def geometry(graph):
    """Per mesh object: (full fingerprint, triangle count, shape-only fingerprint).

    Full: world-space vertices, triangle indices, material slot per polygon, transform and finish names
    (the R32/R33 definition). Shape-only leaves the finish names out."""
    rows = {}
    for obj in bpy.data.objects:
        if obj.type != "MESH":
            continue
        ev = obj.evaluated_get(graph)
        mesh = ev.to_mesh()
        try:
            mesh.calc_loop_triangles()
            h = hashlib.sha256()
            co = np.empty(len(mesh.vertices) * 3, dtype="f8")
            mesh.vertices.foreach_get("co", co)
            h.update(np.round(co, 5).tobytes())
            ix = np.empty(len(mesh.loop_triangles) * 3, dtype="i4")
            mesh.loop_triangles.foreach_get("vertices", ix)
            h.update(ix.tobytes())
            g = h.copy()
            g.update(np.round(np.asarray(ev.matrix_world, dtype="f8"), 6).tobytes())
            shape = g.hexdigest()               # vertices, triangles and transform only
            slots = np.empty(len(mesh.polygons), dtype="i4")
            mesh.polygons.foreach_get("material_index", slots)
            h.update(slots.tobytes())
            h.update(np.round(np.asarray(ev.matrix_world, dtype="f8"), 6).tobytes())
            h.update("|".join(m.name if m else "" for m in mesh.materials).encode("utf8"))
            rows[obj.name] = (h.hexdigest(), len(mesh.loop_triangles), shape)
        finally:
            ev.to_mesh_clear()
    return rows


def fingerprint():
    """Fingerprints of the 73 delivered R33-round parts, read from the delivered K01-R33.blend."""
    if Path(bpy.data.filepath).resolve() != PREVIOUS.resolve() or digest(PREVIOUS) != PREVIOUS_SHA:
        raise ValueError("Open the delivered K01-R33.blend")
    rows = {n: v for n, v in geometry(bpy.context.evaluated_depsgraph_get()).items() if n.startswith(("R32 |", "R33 |"))}
    if len(rows) != 73:
        raise ValueError(("Expected the 73 parts of the R33 round", len(rows)))
    finishes = {n: [m.name for m in bpy.data.objects[n].data.materials] for n in rows}
    save_json(PRINTS, dict(sourceSHA256=PREVIOUS_SHA, parts={
        n: dict(sha256=h, triangles=t, shapeSHA256=s, finishes=finishes[n]) for n, (h, t, s) in rows.items()}))
    print("FINGERPRINTS", len(rows))


def compare(after, delivered, detail):
    """Every part against the delivered R33 one; only the three named changes may differ, and only as named."""
    names = [n for n in after if n.startswith(("R32 |", "R33 |"))]
    if set(names) != set(delivered["parts"]):
        raise ValueError(("Part list differs from R33", sorted(set(names) ^ set(delivered["parts"]))[:5]))
    differs = sorted(n for n in names if after[n][0] != delivered["parts"][n]["sha256"])
    expected = sorted([detail.CARD, detail.LAMP] + [n for n in names if n.startswith(detail.STRIPS)])
    if differs != expected:
        raise ValueError(("Parts differing from R33 are not exactly the three named changes",
                          sorted(set(differs) ^ set(expected))))
    rows = []
    for n in differs:
        was, now = delivered["parts"][n], after[n]
        finishes = [m.name for m in bpy.data.objects[n].data.materials]
        same_shape = now[2] == was["shapeSHA256"]
        if n != detail.LAMP and not same_shape:
            raise ValueError(("Geometry changed where only a finish may change", n))
        if n == detail.LAMP and now[1] - was["triangles"] != 92:
            raise ValueError(("Map light gained something other than the backing disc", now[1] - was["triangles"]))
        rows.append(dict(object=n, geometryIdentical=same_shape, trianglesWas=was["triangles"], trianglesNow=now[1],
                         finishesWas=was["finishes"], finishesNow=finishes))
    return rows, len(names) - len(differs)


def build():
    if Path(bpy.data.filepath).resolve() != SOURCE.resolve():
        raise ValueError("R34 requires the revised R29b scene")
    if digest(SOURCE) != BASE_SHA:
        raise ValueError("R29b baseline differs from the recorded revision")
    delivered = json.loads(PRINTS.read_text(encoding="utf8"))
    if delivered["sourceSHA256"] != PREVIOUS_SHA:
        raise ValueError("R33 fingerprints belong to another scene")
    previous = json.loads((PREVIOUS.parent / "changes-r33.json").read_text(encoding="utf8"))
    room.preview.select_visor(False)
    detail = importlib.import_module("r34_detail")
    r33, old = detail.r33, detail.d
    graph = bpy.context.evaluated_depsgraph_get()
    before = geometry(graph)
    finishes_before = sorted(m.name for m in bpy.data.materials)
    rows32, rows33 = detail.build()
    rows = rows32 + rows33
    bpy.context.view_layer.update()
    centre = Vector(old.MEASURED["deviation card"]["centre"])
    eye = centre + (Vector(CAMERAS["compass"][0]) - centre).normalized() * 34.0
    front = old.MEASURED["map light front"]
    views = {"card": dict(eye=[round(v, 3) for v in eye], aim=[round(v, 3) for v in centre], fov=20),
             "lamp-close": dict(eye=front["closeViewEye"], aim=front["lensCentre"], fov=16)}
    save_json(CARD_VIEW, views)
    for name, view in views.items():
        CAMERAS[name] = (tuple(view["eye"]), tuple(view["aim"]), view["fov"])
    graph = bpy.context.evaluated_depsgraph_get()
    after = geometry(graph)
    added = [r["object"] for r in rows]
    if len(set(added)) != len(added) or set(added) & set(before):
        raise ValueError("New part names collide")
    changed = sorted(n for n in before if after.get(n) != before[n])
    if changed or set(after) - set(before) != set(added):
        raise ValueError(("An existing object changed", changed[:5]))
    if sorted(m.name for m in bpy.data.materials) != finishes_before:
        raise ValueError("A finish was created")
    if rows != previous["changes"]:
        raise ValueError("Part names, modules or order differ from changes-r33.json")
    parts_changed, identical = compare(after, delivered, detail)
    triangles = {n: after[n][1] for n in added}
    by_module = {module: sorted({m.name for r in rows if r["module"] == module
                                 for m in bpy.data.objects[r["object"]].data.materials})
                 for module in sorted({r["module"] for r in rows})}
    import r34_use
    use = r34_use.finish_use(previous, by_module)   # the R33 keys per module plus an "r34" before/after row
    bpy.context.preferences.filepaths.save_version = 0
    temporary = CANDIDATE.with_name("new-K01-R34.blend")
    if temporary.exists() or CANDIDATE.exists():
        raise ValueError("A saved R34 scene is already here; move it away before rebuilding")
    bpy.ops.wm.save_as_mainfile(filepath=str(temporary), compress=True, copy=True)
    os.replace(temporary, CANDIDATE)
    ident = digest(CANDIDATE)
    names32 = [r["object"] for r in rows32]
    save_json(PACKAGE / "changes-r34.json", dict(
        source="K01-R34.blend", sha256=ident,
        baseSource="Starship-Unreal-Lab/Automation/Evidence/K01HelmOffline/R29b/K01-R29b.blend",
        baseSourceSHA256=BASE_SHA, collection=r33.GROUP, collections=[old.GROUP, r33.GROUP],
        changes=rows, slots={},
        mounts=old.MOUNTS, measured=old.MEASURED, triangles=triangles,
        triangleDelta=sum(triangles.values()),
        triangleDeltaR32Parts=sum(triangles[n] for n in names32),
        triangleDeltaR33Parts=sum(triangles[r["object"]] for r in rows33),
        finishesUsed=sorted({m.name for n in added for m in bpy.data.objects[n].data.materials}), newFinishes=0,
        finishesByModule=by_module, finishUseByModule=use, finishesMerged=old.MERGED,
        finishesChanged=detail.FINISHES_CHANGED,
        partsChangedFromR33=parts_changed,
        r32PartsUnchanged=dict(value=False, partsCompared=len(names32),
                               deliveredSourceSHA256=PREVIOUS_SHA,
                               note="R34 changes R32 parts on purpose: see partsChangedFromR33. Every other R32 part "
                                    "and every R33 part equals its fingerprint in the delivered K01-R33.blend"),
        r33RoundPartsUnchanged=dict(identical=identical, changed=len(parts_changed), deliveredSourceSHA256=PREVIOUS_SHA,
                                    note="full fingerprint (vertices, triangles, material slots, transform, finish "
                                         "names) against r33-fingerprints.json; changed parts keep their shape "
                                         "fingerprint except the map light head, which gains the 92-triangle disc"),
        retainedGeometry=dict(objectsCompared=len(before), changed=changed,
                              note="vertex, triangle, material-slot and transform fingerprints of every "
                                   "R29b mesh object are identical before and after the build in this session"),
        authorship={k: digest(HERE / (k + ".py")) for k in ("r32_detail", "r33_detail", "r34_detail")}))
    save_json(PACKAGE / "cameras.json", dict(sourceSHA256=ident, frames={
        name: dict(eye=list(CAMERAS[name][0]), aim=list(CAMERAS[name][1]), fov=CAMERAS[name][2])
        for name in DELIVERED_VIEWS}))
    print("R34", ident, len(rows32), len(rows33), sum(triangles.values()), "IDENTICAL", identical, "CHANGED", len(parts_changed))
    print("USE", json.dumps(use, ensure_ascii=False))
    print("CHANGED", json.dumps(parts_changed, ensure_ascii=False))
    print("R34 BUILD DONE")


def photograph(names):
    opened = Path(bpy.data.filepath).resolve()
    if opened == PREVIOUS.resolve():
        label, ident = "r33-before", PREVIOUS_SHA
        if digest(PREVIOUS) != PREVIOUS_SHA:
            raise ValueError("R33 scene differs from the delivered one")
    elif opened == CANDIDATE.resolve():
        label, ident = "r34-after", digest(CANDIDATE)
    else:
        raise ValueError("Photograph the delivered R33 or the saved R34 scene")
    destination = PACKAGE / "renders" / label
    destination.mkdir(parents=True, exist_ok=True)
    receipt = destination / "frames.json"
    record = json.loads(receipt.read_text(encoding="utf8")) if receipt.is_file() else dict(sourceSHA256=ident, frames={})
    if record["sourceSHA256"] != ident:
        raise ValueError("Keep images of different sources separate")
    record["renderer"] = "author offline preview: Blender Cycles, CPU, 48 samples, denoised, 1920x1080"
    scene = room.preview.render_setup()
    scene.cycles.device = "CPU"
    room.preview.select_visor(False)
    cam = bpy.data.cameras.new("R34 review camera")
    obj = bpy.data.objects.new(cam.name, cam)
    scene.collection.objects.link(obj)
    cam.sensor_fit = "HORIZONTAL"
    cam.clip_start, cam.clip_end = .15, 9000
    scene.camera = obj
    for name in names:
        path = destination / (name + ".png")
        if path.is_file() and name in record["frames"]:
            continue
        eye, aim, angle = CAMERAS[name]
        obj.location = eye
        obj.rotation_euler = (Vector(aim) - obj.location).to_track_quat("-Z", "Y").to_euler()
        cam.angle = math.radians(angle)
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        record["frames"][name] = dict(sha256=digest(path), eye=eye, aim=aim, fov=angle, activeShade="A")
        save_json(receipt, record)
        print("FRAME", label, name, flush=True)
    print("PHOTOGRAPH DONE")


if __name__ == "__main__":
    rest = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if rest == ["fingerprint"]:
        fingerprint()
    elif rest:
        photograph(rest)
    else:
        build()
