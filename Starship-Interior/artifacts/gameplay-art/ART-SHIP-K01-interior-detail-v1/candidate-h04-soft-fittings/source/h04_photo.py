"""One author CPU preview of K01-HAB-H04.blend per run.

blender K01-HAB-H04.blend --python h04_photo.py -- <cameras.json> <out root> <width> <height> <samples> <mode> <view>

mode   before   only the client readback parts, including the old towel, its two lines and the old books
       after    the readback parts that stay, plus the H04 delivery
       clay     as "after", every surface one grey material (no textures), for reading form and contact
Images go to <out root>/<mode>/<view>.png with a frames.json beside them. Cameras are in ship cm
(eye, aim, horizontal fov), the client observer's frame. Nothing is saved back into the scene.
Lighting is the author's (a soft key over the camera's shoulder and a grey sky); the context is only the
handful of parts copied from the readback, so walls, floor and ceiling are mostly absent. Brightness and
shadows here say nothing about the client.
"""
import hashlib
import json
import math
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import bpy
from mathutils import Vector


def digest(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main():
    rest = sys.argv[sys.argv.index("--") + 1:]
    table, root, width, height, samples, mode, name = Path(rest[0]), Path(rest[1]).resolve(), int(rest[2]), int(rest[3]), int(rest[4]), rest[5], rest[6]
    scene = bpy.context.scene
    source = Path(bpy.data.filepath)
    ident = digest(source)
    view = json.loads(table.read_text(encoding="utf8"))["frames"][name]
    out = root / mode
    out.mkdir(parents=True, exist_ok=True)
    receipt = out / "frames.json"
    record = json.loads(receipt.read_text(encoding="utf8")) if receipt.is_file() else dict(sourceSHA256=ident, frames={})
    if record["sourceSHA256"] != ident:
        raise ValueError("Keep images of different sources in different folders")
    path = out / (name + ".png")
    if path.is_file() and name in record["frames"] and record["frames"][name]["sha256"] == digest(path):
        print("FRAME kept", mode, name)
        return
    record["source"], record["mode"] = source.name, mode
    record["renderer"] = f"author offline preview: Blender Cycles, CPU, {samples} samples, denoised, {width}x{height}, author lights"

    for obj in scene.objects:
        if obj.type != "MESH":
            continue
        delivered = obj.name.startswith("H04 | ")
        retired = obj.get("h04_role") == "retire"
        if obj.get("ship_id") == "part_00152":
            obj.hide_render = True       # flagged visible in the readback but not seen in the client frames; see README
            continue
        obj.hide_render = delivered if mode == "before" else retired
    if mode == "clay":
        clay = bpy.data.materials.new("author clay")
        clay.use_nodes = True
        shader = clay.node_tree.nodes["Principled BSDF"]
        shader.inputs["Base Color"].default_value = (0.42, 0.42, 0.42, 1)
        shader.inputs["Roughness"].default_value = 0.75
        bpy.context.view_layer.material_override = clay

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
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = view.get("sky", 0.35)
    scene.world = world

    eye = Vector((view["eye"][0], -view["eye"][1], view["eye"][2]))
    aim = Vector((view["aim"][0], -view["aim"][1], view["aim"][2]))
    cam = bpy.data.cameras.new("author review camera")
    node = bpy.data.objects.new(cam.name, cam)
    scene.collection.objects.link(node)
    cam.sensor_fit = "HORIZONTAL"
    cam.clip_start, cam.clip_end = 1.0, 9000.0               # scene numbers are centimetres
    cam.angle = math.radians(view["fov"])
    node.location = eye
    node.rotation_euler = (aim - eye).to_track_quat("-Z", "Y").to_euler()
    scene.camera = node

    for k, lamp_spec in enumerate(view["lamps"]):
        lamp = bpy.data.lights.new(f"author lamp {k}", "AREA")
        lamp.shape = "SQUARE"
        lamp.size = lamp_spec["size"]
        lamp.energy = lamp_spec["watts"] * 1.0e4             # centimetres read as metres: 1e4 on area
        lamp.color = lamp_spec.get("colour", (1.0, 0.96, 0.90))
        holder = bpy.data.objects.new(lamp.name, lamp)
        at = Vector((lamp_spec["at"][0], -lamp_spec["at"][1], lamp_spec["at"][2]))
        to = Vector((lamp_spec["to"][0], -lamp_spec["to"][1], lamp_spec["to"][2]))
        holder.location = at
        holder.rotation_euler = (to - at).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(holder)

    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    distance = (aim - eye).length
    record["frames"][name] = dict(sha256=digest(path), eye=view["eye"], aim=view["aim"], fov=view["fov"],
                                  lamps=view["lamps"], sky=view.get("sky", 0.35),
                                  cmPerPixelAtAim=round(2 * distance * math.tan(math.radians(view["fov"]) / 2) / width, 4))
    receipt.write_text(json.dumps(record, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    print("FRAME", mode, name, flush=True)


if __name__ == "__main__":
    main()
