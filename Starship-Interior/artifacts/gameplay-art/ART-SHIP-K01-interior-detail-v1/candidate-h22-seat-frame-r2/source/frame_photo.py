"""One author CPU preview per run: the folding stool as in the baseline ("before") or with the H22 seat and frame libraries.

blender --python frame_photo.py -- <package dir> <cameras.json> <out root> <width> <height> <samples> <mode> <load> <view>

mode   before   client readback parts kept by the baseline + every baseline object in the context box
       after    the same, minus what both change lists delete, plus the seat-load and frame libraries, flat author colours
       clay     as "after", one grey for everything: form and contact only
load   0..1     cushion pose from the seat-load package (ignored for "before")
Images go to <out root>/<mode>-<load as percent>. Lights and colours are the author's; nothing here says how the
client will shade it.
"""
import hashlib
import json
import math
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import bpy
import numpy as np
from mathutils import Vector

COLOUR = {"Satin1033": (0.13, 0.20, 0.25, 0.65), "Twill1036": (0.16, 0.23, 0.28, 0.75), "mat_0019": (0.82, 0.82, 0.78, 0.5),
          "mat_0233": (0.30, 0.32, 0.33, 0.5), "mat_0002": (0.62, 0.63, 0.62, 0.5), "mat_0003": (0.50, 0.51, 0.52, 0.4),
          "mat_0027": (0.05, 0.055, 0.06, 0.7), "mat_0012": (0.55, 0.42, 0.24, 0.4), None: (0.60, 0.61, 0.60, 0.6)}
OLD = {"H23 | Table retained | mat_0023": "Satin1033"}                # the baseline cushion carries the same finish


def digest(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def flat(name, colour):
    mat = bpy.data.materials.get("author flat " + str(name))
    if mat:
        return mat
    mat = bpy.data.materials.new("author flat " + str(name))
    mat.use_nodes = True
    shader = mat.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = (*colour[:3], 1)
    shader.inputs["Roughness"].default_value = colour[3]
    if name in ("mat_0003", "mat_0233", "mat_0012"):
        shader.inputs["Metallic"].default_value = 0.85
    return mat


def add(name, verts, tris, material, smooth):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata((np.asarray(verts, dtype=float) * [1, -1, 1]).tolist(), [], np.asarray(tris).tolist())
    mesh.update()
    if smooth:
        for poly in mesh.polygons:
            poly.use_smooth = True
        mesh.set_sharp_from_angle(angle=0.65)
    mesh.materials.append(material)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def main():
    rest = sys.argv[sys.argv.index("--") + 1:]
    package, table, root = Path(rest[0]).resolve(), Path(rest[1]), Path(rest[2]).resolve()
    width, height, samples, mode, load, name = int(rest[3]), int(rest[4]), int(rest[5]), rest[6], float(rest[7]), rest[8]
    scene = bpy.context.scene
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    seat = package.parent / "candidate-h22-seat-load"
    library, frame_library = seat / "K01-HAB-H22-seat.blend", package / "K01-HAB-H22-frame.blend"
    changes = json.loads((seat / "changes-h22-seat.json").read_text(encoding="utf8"))
    frame_changes = json.loads((package / "changes-h22-frame.json").read_text(encoding="utf8"))
    base = json.loads((seat / "context/baseline.json").read_text(encoding="utf8"))
    back = json.loads((seat / "context/readback.json").read_text(encoding="utf8"))
    view = json.loads(table.read_text(encoding="utf8"))["frames"][name]
    if mode == "before":
        load = 0.0
    ident = digest(frame_library) if mode != "before" else base["sourceSHA256"]
    out = root / f"{mode}-{round(load * 100):03d}"
    out.mkdir(parents=True, exist_ok=True)
    receipt = out / "frames.json"
    record = json.loads(receipt.read_text(encoding="utf8")) if receipt.is_file() else dict(sourceSHA256=ident, frames={})
    if record["sourceSHA256"] != ident:
        raise ValueError("Keep images of different libraries in different folders")
    path = out / (name + ".png")
    if path.is_file() and name in record["frames"] and record["frames"][name]["sha256"] == digest(path):
        print("FRAME kept", mode, name)
        return
    record["mode"], record["load"] = mode, load
    record["source"] = "baseline " + base["source"] if mode == "before" else library.name + " and " + frame_library.name + " appended to baseline " + base["source"]
    record["renderer"] = f"author offline preview: Blender Cycles, CPU, {samples} samples, denoised, {width}x{height}, flat author colours, author lights"
    deleted = set() if mode == "before" else {d["object"] for d in changes["delete"] + frame_changes["delete"]}

    readback = np.load(seat / "context/readback.npz")
    for part_id, part in back["parts"].items():
        if not part["retired"]:
            add(part_id, readback[part_id + "_v"], readback[part_id + "_t"], flat(part_id, (0.66, 0.67, 0.66, 0.55)), False)
    baseline = np.load(seat / "context/baseline.npz")
    for row in base["objects"]:
        if not row["inChanges"] or row["object"] in deleted:
            continue
        finish = OLD.get(row["object"], row["finish"])
        add(row["object"], baseline[row["key"] + "_v"], baseline[row["key"] + "_t"],
            flat(finish, COLOUR.get(finish, COLOUR[None])), row["smoothShare"] > 0.5)
    if mode != "before":
        with bpy.data.libraries.load(str(library), link=False) as (src, dst):
            dst.objects = list(src.objects)
        for obj in dst.objects:
            scene.collection.objects.link(obj)
            finish = obj.data.materials[0].name.split(".")[0]
            obj.data.materials[0] = flat(finish, COLOUR.get(finish, COLOUR[None]))
            arrays = np.load(seat / changes["load"]["files"][obj.name])
            co = arrays["position"] + (arrays["loaded"] - arrays["position"]) * load
            obj.data.vertices.foreach_set("co", (co * [1, -1, 1]).reshape(-1))
            obj.data.update()
    if mode != "before":
        with bpy.data.libraries.load(str(frame_library), link=False) as (src, dst):
            dst.objects = list(src.objects)
        for obj in dst.objects:
            scene.collection.objects.link(obj)
            for slot, mat in enumerate(obj.data.materials):
                finish = mat.name.split(".")[0]
                obj.data.materials[slot] = flat(finish, COLOUR.get(finish, COLOUR[None]))
    if mode == "clay":
        bpy.context.view_layer.material_override = flat("clay", (0.42, 0.42, 0.42, 0.75))

    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.seed = 7
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = width, height, 100
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    world = bpy.data.worlds.new("author preview world")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.58, 0.60, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = view.get("sky", 0.25)
    scene.world = world
    eye = Vector((view["eye"][0], -view["eye"][1], view["eye"][2]))
    aim = Vector((view["aim"][0], -view["aim"][1], view["aim"][2]))
    cam = bpy.data.cameras.new("author review camera")
    node = bpy.data.objects.new(cam.name, cam)
    scene.collection.objects.link(node)
    cam.sensor_fit = "HORIZONTAL"
    cam.clip_start, cam.clip_end = 1.0, 9000.0
    cam.angle = math.radians(view["fov"])
    node.location = eye
    node.rotation_euler = (aim - eye).to_track_quat("-Z", "Y").to_euler()
    scene.camera = node
    for k, spec in enumerate(view["lamps"]):
        lamp = bpy.data.lights.new(f"author lamp {k}", "AREA")
        lamp.shape, lamp.size = "SQUARE", spec["size"]
        lamp.energy = spec["watts"] * 1.0e4               # centimetres read as metres
        holder = bpy.data.objects.new(lamp.name, lamp)
        at = Vector((spec["at"][0], -spec["at"][1], spec["at"][2]))
        to = Vector((spec["to"][0], -spec["to"][1], spec["to"][2]))
        holder.location = at
        holder.rotation_euler = (to - at).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(holder)
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    distance = (aim - eye).length
    record["frames"][name] = dict(sha256=digest(path), eye=view["eye"], aim=view["aim"], fov=view["fov"], lamps=view["lamps"],
                                  sky=view.get("sky", 0.25),
                                  cmPerPixelAtAim=round(2 * distance * math.tan(math.radians(view["fov"]) / 2) / width, 4))
    receipt.write_text(json.dumps(record, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    print("FRAME", mode, name, flush=True)


if __name__ == "__main__":
    main()
