"""One author CPU preview per run: the galley with the baseline ("before") or with the H21 library appended.

blender --python h21_photo.py -- <package dir> <cameras.json> <out root> <width> <height> <samples> <mode> <view>

mode   before   client readback parts kept by the baseline + every baseline object in the galley box
       after    the same, minus what changes-h21.json deletes, plus the H21 library
       mark     as "after", every H21 object in one orange so that the additions can be told from what was there
       clay     as "after", one grey for everything: form and contact only
The view in cameras.json gives eye, aim, fov (ship cm), author lamps and "pose": door zone -> opening angle in
degrees along that door's own sweep direction. Doors turn about the hinges of sweep1034.py.

Every surface is a flat author colour per finish name. Finishes, glass and lights are not this package's work;
nothing here says how the client will shade it.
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

HINGES = {"Oven leaf": ([-101.7, -195.70, 21], 0, -87), "Locker leaf": ([-66.3, -196.95, 21], 2, 88),
          "High left": ([-139.65, -211.65, 164.8], 2, 86), "High right": ([9.65, -211.65, 164.8], 2, -86),
          "Cold leaf": ([-153.7, -196.45, 46.4], 2, -88)}                      # sweep1034.py
CLIENT_LEAF = {"part_00171": "Oven leaf", "part_01335": "Cold leaf"}
COLOUR = {"Coat1035": (0.78, 0.78, 0.74, 0.45), "Enamel1032": (0.78, 0.78, 0.74, 0.45), "Satin1033": (0.55, 0.56, 0.56, 0.35),
          "mat_0003": (0.50, 0.51, 0.52, 0.4), "mat_0238": (0.40, 0.42, 0.42, 0.5), "mat_0081": (0.62, 0.64, 0.66, 0.3),
          "mat_0027": (0.05, 0.055, 0.06, 0.7), "mat_0230": (0.03, 0.03, 0.035, 0.5), "mat_0233": (0.30, 0.32, 0.33, 0.5),
          "mat_0234": (0.70, 0.70, 0.66, 0.5), "mat_0012": (0.55, 0.42, 0.24, 0.4), "graphite": (0.10, 0.17, 0.21, 0.5),
          "fine": (0.80, 0.78, 0.70, 0.5), "amber": (0.83, 0.34, 0.03, 0.5), "Glaze1035": (0.72, 0.73, 0.68, 0.3),
          "Tin1035": (0.35, 0.42, 0.38, 0.4), "Basin1032": (0.45, 0.46, 0.46, 0.35), "wood1031": (0.62, 0.42, 0.22, 0.5),
          "OpalPort1035": (0.9, 0.9, 0.85, 0.4), "OpalStar1035": (0.9, 0.9, 0.85, 0.4), "Anodic1036": (0.12, 0.14, 0.15, 0.4),
          "Liner1037": (0.74, 0.75, 0.72, 0.5), None: (0.62, 0.63, 0.62, 0.6)}
CLIENT = {"part_00171": (0.10, 0.10, 0.11, 0.3), "part_01335": (0.62, 0.65, 0.66, 0.45), "part_00199": (0.72, 0.73, 0.71, 0.6)}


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
    if name in ("Satin1033", "mat_0003", "mat_0081", "mat_0238", "mat_0012"):
        shader.inputs["Metallic"].default_value = 0.85
    return mat


def turned(points, zone, pose):
    if zone not in pose or zone not in HINGES:
        return points
    pivot, axis, end = HINGES[zone]
    t = math.copysign(math.radians(pose[zone]), end)
    c, s = math.cos(t), math.sin(t)
    rot = np.array([[1, 0, 0], [0, c, -s], [0, s, c]]) if axis == 0 else np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
    return (np.asarray(points, dtype=float) - pivot) @ rot.T + pivot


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
    library = package / "K01-HAB-H21-galley.blend"
    base = json.loads((package / "context/baseline.json").read_text(encoding="utf8"))
    back = json.loads((package / "context/readback.json").read_text(encoding="utf8"))
    view = json.loads(table.read_text(encoding="utf8"))["frames"][name]
    pose = view.get("pose", {})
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
    deleted = set()
    if mode != "before":
        deleted = {d["object"] for d in json.loads((package / "changes-h21.json").read_text(encoding="utf8"))["delete"]}

    readback = np.load(package / "context/readback.npz")
    for part_id, part in back["parts"].items():
        if part["retired"]:
            continue
        verts = turned(readback[part_id + "_v"], CLIENT_LEAF.get(part_id), pose)
        add(part_id, verts, readback[part_id + "_t"], flat(part_id, CLIENT.get(part_id, (0.66, 0.67, 0.66, 0.55))), False)
    baseline = np.load(package / "context/baseline.npz")
    for row in base["objects"]:
        if not row["inChanges"] or row["object"] in deleted:
            continue                                                   # base ship copies: the readback parts stand for them
        add(row["object"], turned(baseline[row["key"] + "_v"], row["zone"], pose), baseline[row["key"] + "_t"],
            flat(row["finish"], COLOUR.get(row["finish"], COLOUR[None])), row["smoothShare"] > 0.5)
    if mode != "before":
        zones = {r["object"]: r["zone"] for r in json.loads((package / "changes-h21.json").read_text(encoding="utf8"))["changes"]}
        with bpy.data.libraries.load(str(library), link=False) as (src, dst):
            dst.objects = list(src.objects)
        for obj in dst.objects:
            scene.collection.objects.link(obj)
            finish = obj.data.materials[0].name.split(".")[0]
            obj.data.materials[0] = flat("H21 mark", (0.95, 0.42, 0.05, 0.5)) if mode == "mark" else flat(finish, COLOUR.get(finish, COLOUR[None]))
            zone = zones[obj.name]
            if zone in pose:
                co = np.array([tuple(v.co) for v in obj.data.vertices]) * [1, -1, 1]
                co = turned(co, zone, pose) * [1, -1, 1]
                obj.data.vertices.foreach_set("co", co.reshape(-1))
                obj.data.update()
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
    record["frames"][name] = dict(sha256=digest(path), eye=view["eye"], aim=view["aim"], fov=view["fov"], pose=pose, lamps=view["lamps"],
                                  sky=view.get("sky", 0.25),
                                  cmPerPixelAtAim=round(2 * distance * math.tan(math.radians(view["fov"]) / 2) / width, 4))
    receipt.write_text(json.dumps(record, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    print("FRAME", mode, name, flush=True)


if __name__ == "__main__":
    main()
