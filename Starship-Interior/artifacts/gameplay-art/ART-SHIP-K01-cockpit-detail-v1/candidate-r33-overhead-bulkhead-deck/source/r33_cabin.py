"""Build R33 on the revised R29b scene and record its change list; fingerprint R32; photograph R32 / R33.

Fingerprint: blender K01-R32.blend --python r33_cabin.py -- fingerprint     (writes r32-fingerprints.json)
Build:       blender K01-R29b.blend --python r33_cabin.py
Render:      blender <K01-R32.blend | K01-R33.blend> --python r33_cabin.py -- <camera> [<camera> ...]
Nothing is written under Starship-Unreal-Lab or into the R32 package: every output goes to this package.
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
PREVIOUS = PACKAGE.parent / "candidate-r32-finish-merge-fascia/K01-R32.blend"  # the round being replaced
PREVIOUS_SHA = "700754ed4ca484a9399ed0886c22577e8615217908d5385b472148b217e41632"
BASE_SHA = "335531a4aea11830892d9eeb262a0b6e5e49fdbc9dbdfd558d0ad9a51466e3b1"
CANDIDATE = PACKAGE / "K01-R33.blend"
PRINTS = PACKAGE / "r32-fingerprints.json"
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
CAMERAS.update({  # added for this round
    "overhead-seat": ((725, 0, 187), (655, 8, 243), 88),        # seated, head tipped back
    "overhead-entry": ((500, 0, 172), (630, 0, 243), 88),       # just inside the door, looking up and forward
    "rear-port": ((590, 30, 150), (454, 135, 125), 62),         # door surround, extinguisher side
    "rear-starboard": ((590, -30, 150), (454, -135, 130), 62),  # door surround, release pull side
    "wall-starboard": ((600, -95, 158), (548, -221, 158), 80),  # standing in the aisle, facing the starboard lining
    "deck-tread": ((560, 40, 150), (488, 0, 2), 60),            # standing aft of the seat, looking at the entry deck
    "axe-close": ((598, -190, 95), (573, -222, 79), 26),        # crouched by the first-aid stowage
})
CARD_VIEW = PACKAGE / "close-views.json"                     # written by the build from the measured part centres
if CARD_VIEW.is_file():
    for _name, _view in json.loads(CARD_VIEW.read_text(encoding="utf8")).items():
        CAMERAS[_name] = (tuple(_view["eye"]), tuple(_view["aim"]), _view["fov"])

R32_VIEWS = ("pilot", "whole", "rear", "feet", "windscreen", "visor", "compass", "lamp", "deck-aft", "cover",
             "visor-edge", "strip-low", "fascia-port", "fascia-starboard", "footwell-wall", "card", "lamp-close")
DELIVERED_VIEWS = R32_VIEWS + ("overhead", "wall", "door-low", "overhead-seat", "overhead-entry", "rear-port",
                               "rear-starboard", "wall-starboard", "deck-tread", "axe-close")


def digest(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def save_json(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf8")


def geometry(graph):
    """Fingerprint of every mesh object: vertices in world space, triangle indices and material slots."""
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
            slots = np.empty(len(mesh.polygons), dtype="i4")
            mesh.polygons.foreach_get("material_index", slots)
            h.update(slots.tobytes())
            h.update(np.round(np.asarray(ev.matrix_world, dtype="f8"), 6).tobytes())
            h.update("|".join(m.name if m else "" for m in mesh.materials).encode("utf8"))
            rows[obj.name] = (h.hexdigest(), len(mesh.loop_triangles))
        finally:
            ev.to_mesh_clear()
    return rows


def fingerprint():
    """Geometry and finish fingerprints of the 45 delivered R32 parts, read from the delivered K01-R32.blend."""
    if Path(bpy.data.filepath).resolve() != PREVIOUS.resolve() or digest(PREVIOUS) != PREVIOUS_SHA:
        raise ValueError("Open the delivered K01-R32.blend")
    rows = {n: v for n, v in geometry(bpy.context.evaluated_depsgraph_get()).items() if n.startswith("R32 |")}
    if len(rows) != 45:
        raise ValueError(("Expected the 45 R32 parts", len(rows)))
    save_json(PRINTS, dict(sourceSHA256=PREVIOUS_SHA, parts={n: dict(sha256=h, triangles=t) for n, (h, t) in rows.items()}))
    print("FINGERPRINTS", len(rows))


def build():
    if Path(bpy.data.filepath).resolve() != SOURCE.resolve():
        raise ValueError("R33 requires the revised R29b scene")
    if digest(SOURCE) != BASE_SHA:
        raise ValueError("R29b baseline differs from the recorded revision")
    delivered = json.loads(PRINTS.read_text(encoding="utf8"))
    if delivered["sourceSHA256"] != PREVIOUS_SHA:
        raise ValueError("R32 fingerprints belong to another scene")
    room.preview.select_visor(False)
    detail = importlib.import_module("r33_detail")
    old = detail.d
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
    names32 = [r["object"] for r in rows32]
    differs = sorted(n for n in set(names32) | set(delivered["parts"])
                     if n not in after or n not in delivered["parts"] or after[n][0] != delivered["parts"][n]["sha256"])
    if differs:
        raise ValueError(("A rebuilt R32 part differs from the delivered one", differs[:5]))
    modules32 = {r["object"]: r["module"] for r in json.loads(
        (PREVIOUS.parent / "changes-r32.json").read_text(encoding="utf8"))["changes"]}
    if modules32 != {r["object"]: r["module"] for r in rows32}:
        raise ValueError("A rebuilt R32 part changed module")
    triangles = {n: after[n][1] for n in added}
    retained = detail.module_finishes()
    use = {}
    for module in sorted({r["module"] for r in rows33}):
        mine = sorted({m.name for r in rows33 if r["module"] == module
                       for m in bpy.data.objects[r["object"]].data.materials})
        r32 = {m.name for r in rows32 if r["module"] == module for m in bpy.data.objects[r["object"]].data.materials}
        use[module] = dict(r33Finishes=mine, r33FinishCount=len(mine),
                           notUsedByRetainedParts=sorted(set(mine) - retained.get(module, set())),
                           notUsedByRetainedOrR32Parts=sorted(set(mine) - retained.get(module, set()) - r32),
                           r33Parts=sum(1 for r in rows33 if r["module"] == module))
    bpy.context.preferences.filepaths.save_version = 0
    temporary = CANDIDATE.with_name("new-K01-R33.blend")
    if temporary.exists() or CANDIDATE.exists():
        raise ValueError("A saved R33 scene is already here; move it away before rebuilding")
    bpy.ops.wm.save_as_mainfile(filepath=str(temporary), compress=True, copy=True)
    os.replace(temporary, CANDIDATE)
    ident = digest(CANDIDATE)
    save_json(PACKAGE / "changes-r33.json", dict(
        source="K01-R33.blend", sha256=ident,
        baseSource="Starship-Unreal-Lab/Automation/Evidence/K01HelmOffline/R29b/K01-R29b.blend",
        baseSourceSHA256=BASE_SHA, collection=detail.GROUP, collections=[old.GROUP, detail.GROUP],
        changes=rows, slots={},
        mounts=old.MOUNTS, measured=old.MEASURED, triangles=triangles,
        triangleDelta=sum(triangles.values()),
        triangleDeltaR32Parts=sum(triangles[n] for n in names32),
        triangleDeltaR33Parts=sum(triangles[r["object"]] for r in rows33),
        finishesUsed=sorted({m.name for n in added for m in bpy.data.objects[n].data.materials}), newFinishes=0,
        finishesByModule={module: sorted({m.name for r in rows if r["module"] == module
                                          for m in bpy.data.objects[r["object"]].data.materials})
                          for module in sorted({r["module"] for r in rows})},
        finishUseByModule=use, finishesMerged=old.MERGED,
        r32PartsUnchanged=dict(value=True, partsCompared=len(names32), deliveredSourceSHA256=PREVIOUS_SHA,
                               note="vertex, triangle, material-slot, transform and finish-name fingerprint of each "
                                    "rebuilt R32 part equals the one read from the delivered K01-R32.blend "
                                    "(r32-fingerprints.json); modules equal changes-r32.json"),
        retainedGeometry=dict(objectsCompared=len(before), changed=changed,
                              note="vertex, triangle, material-slot and transform fingerprints of every "
                                   "R29b mesh object are identical before and after the build in this session"),
        authorship={"r32_detail": digest(HERE / "r32_detail.py"), "r33_detail": digest(HERE / "r33_detail.py")}))
    save_json(PACKAGE / "cameras.json", dict(sourceSHA256=ident, frames={
        name: dict(eye=list(CAMERAS[name][0]), aim=list(CAMERAS[name][1]), fov=CAMERAS[name][2])
        for name in DELIVERED_VIEWS}))
    print("R33", ident, len(rows32), len(rows33), sum(triangles.values()))
    print("USE", json.dumps(use, ensure_ascii=False))
    print("MEASURED", json.dumps({k: v for k, v in old.MEASURED.items() if k in (
        "headliner joints", "headliner strip lengths", "door slide race", "deck fastener rows", "seat rails",
        "crash axe bit", "aisle grab rail")}, ensure_ascii=False))
    print("TRIS", json.dumps({r["object"]: triangles[r["object"]] for r in rows33}, ensure_ascii=False))
    print("R33 BUILD DONE")


def photograph(names):
    opened = Path(bpy.data.filepath).resolve()
    if opened == PREVIOUS.resolve():
        label, ident = "r32-before", PREVIOUS_SHA
        if digest(PREVIOUS) != PREVIOUS_SHA:
            raise ValueError("R32 scene differs from the delivered one")
    elif opened == CANDIDATE.resolve():
        label, ident = "r33-after", digest(CANDIDATE)
    else:
        raise ValueError("Photograph the delivered R32 or the saved R33 scene")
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
    cam = bpy.data.cameras.new("R33 review camera")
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
