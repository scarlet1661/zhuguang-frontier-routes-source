"""One author CPU preview per run: the dining table with the baseline ("before") or with the H23 library.

blender --python h23_photo.py -- <package dir> <cameras.json> <out root> <width> <height> <samples> <mode> <view>

mode   before   client readback parts kept by the baseline + every baseline object in the dining box
       after    the same, minus the triangles of client parts that changes-h23.json lists under "hide" and the
                objects it lists under "delete", plus the H23 library
       mark     as "after", every H23 object in one orange
       clay     as "after", one grey for everything: form and contact only
Every surface is a flat author colour per finish name. Finishes and lights are not this package's work; nothing
here says how the client will shade it. The client parts carry no per-triangle material in the readback, so each
is one colour, except that the old tableware triangles of part_00180 are tinted by height in "before".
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

COLOUR = {"Coat1035": (0.78, 0.78, 0.74, 0.45), "Satin1033": (0.55, 0.56, 0.56, 0.35), "mat_0003": (0.50, 0.51, 0.52, 0.4),
          "mat_0238": (0.40, 0.42, 0.42, 0.5), "mat_0081": (0.62, 0.64, 0.66, 0.3), "mat_0027": (0.05, 0.055, 0.06, 0.7),
          "mat_0230": (0.03, 0.03, 0.035, 0.5), "mat_0233": (0.30, 0.32, 0.33, 0.5), "mat_0234": (0.70, 0.70, 0.66, 0.5),
          "mat_0012": (0.55, 0.42, 0.24, 0.4), "graphite": (0.10, 0.17, 0.21, 0.5), "fine": (0.80, 0.78, 0.70, 0.5),
          "amber": (0.83, 0.34, 0.03, 0.5), "Glaze1035": (0.70, 0.74, 0.72, 0.25), "Tin1035": (0.35, 0.42, 0.38, 0.4),
          "wood1031": (0.62, 0.42, 0.22, 0.5), "Anodic1036": (0.13, 0.17, 0.18, 0.4), "Deck1036": (0.10, 0.11, 0.11, 0.8),
          "Twill1036": (0.62, 0.60, 0.50, 0.8), "Ivory1036": (0.85, 0.84, 0.80, 0.6), "Canvas1036": (0.40, 0.46, 0.50, 0.8),
          None: (0.62, 0.63, 0.62, 0.6)}
FOOD = {"rice": (0.95, 0.93, 0.86, 0.6), "egg white": (0.90, 0.88, 0.80, 0.35), "yolk": (0.92, 0.55, 0.05, 0.3),
        "greens": (0.12, 0.33, 0.08, 0.5), "meat": (0.30, 0.10, 0.05, 0.5), "drink": (0.16, 0.08, 0.04, 0.08),
        "sauce": (0.25, 0.10, 0.04, 0.2), "crumb": (0.95, 0.93, 0.86, 0.6)}
CLIENT = {"part_00180": (0.60, 0.62, 0.61, 0.5), "part_00197": (0.72, 0.71, 0.66, 0.55), "part_00195": (0.50, 0.55, 0.58, 0.4)}


def digest(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def flat(name, colour, metal=False):
    mat = bpy.data.materials.get("author flat " + str(name))
    if mat:
        return mat
    mat = bpy.data.materials.new("author flat " + str(name))
    mat.use_nodes = True
    shader = mat.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = (*colour[:3], 1)
    shader.inputs["Roughness"].default_value = colour[3]
    if metal or name in ("Satin1033", "mat_0003", "mat_0081", "mat_0238", "mat_0012"):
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
    width, height, samples, mode, name = int(rest[3]), int(rest[4]), int(rest[5]), rest[6], rest[7]
    scene = bpy.context.scene
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    library = package / "K01-HAB-H23-dining.blend"
    base = json.loads((package / "context/baseline.json").read_text(encoding="utf8"))
    back = json.loads((package / "context/readback.json").read_text(encoding="utf8"))
    view = json.loads(table.read_text(encoding="utf8"))["frames"][name]
    ident = digest(library) if mode != "before" else base["sourceSHA256"]
    out = root / mode
    out.mkdir(parents=True, exist_ok=True)
    receipt = out / "frames.json"
    record = json.loads(receipt.read_text(encoding="utf8")) if receipt.is_file() else dict(sourceSHA256=ident, frames={})
    if record["sourceSHA256"] != ident:
        raise ValueError("Keep images of different libraries in different folders")
    path = out / (name + ".png")
    if path.is_file() and name in record["frames"] and record["frames"][name]["sha256"] == digest(path):
        print("FRAME kept", mode, name)
        return
    record["mode"] = mode
    record["source"] = "baseline " + base["source"] if mode == "before" else library.name + " appended to baseline " + base["source"]
    record["renderer"] = f"author offline preview: Blender Cycles, CPU, {samples} samples, denoised, {width}x{height}, flat author colours, author lights"
    deleted, hidden = set(), {}
    change = None
    if mode != "before":
        change = json.loads((package / "changes-h23.json").read_text(encoding="utf8"))
        deleted = {d["object"] for d in change["delete"]}
        for h in change["hide"]:
            hidden.setdefault(h["part"], []).append(h["triangles"])

    readback = np.load(package / "context/readback.npz")
    for part_id, part in back["parts"].items():
        if part["retired"]:
            continue
        verts, tris = readback[part_id + "_v"], readback[part_id + "_t"]
        keep = np.ones(len(tris), dtype=bool)
        for a, b in hidden.get(part_id, []):
            keep[a:b + 1] = False
        if part_id == "part_00180" and mode == "before":
            old = np.zeros(len(tris), dtype=bool)
            old[9874:] = True                                           # fork, bowl, mug, food: see logs/components
            add(part_id + " old tableware", verts, tris[old], flat("old tableware", (0.85, 0.84, 0.80, 0.4)), True)
            keep &= ~old
        add(part_id, verts, tris[keep], flat(part_id, CLIENT.get(part_id, (0.66, 0.67, 0.66, 0.55))), False)
    baseline = np.load(package / "context/baseline.npz")
    for row in base["objects"]:
        if not row["inChanges"] or row["object"] in deleted:
            continue
        add(row["object"], baseline[row["key"] + "_v"], baseline[row["key"] + "_t"],
            flat(row["finish"], COLOUR.get(row["finish"], COLOUR[None])), row["smoothShare"] > 0.5)
    if mode != "before":
        rows = {r["object"]: r for r in change["changes"]}
        with bpy.data.libraries.load(str(library), link=False) as (src, dst):
            dst.objects = list(src.objects)
        for obj in dst.objects:
            scene.collection.objects.link(obj)
            finish = obj.data.materials[0].name.split(".")[0]
            tint = rows[obj.name].get("previewTint")
            colour = FOOD[tint] if tint else COLOUR.get(finish, COLOUR[None])
            obj.data.materials[0] = flat("H23 mark", (0.95, 0.42, 0.05, 0.5)) if mode == "mark" else flat(tint or finish, colour)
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
        lamp.color = spec.get("colour", (1.0, 0.96, 0.90))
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
