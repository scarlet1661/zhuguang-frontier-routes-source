"""Author CPU previews of a bay scene from a camera table given in ship centimetres.

blender <scene.blend> --python ship_photo.py -- <cameras.json> <out dir> <width> <height> <samples> [view ...]

cameras.json: {"frames": {name: {"eye": [X, Y, Z], "aim": [X, Y, Z], "fov": horizontal degrees}}} in ship cm
(the client observer's frame, +Y starboard). The scene stores Blender y = -ship Y, so eye and aim are
converted here. Nothing is saved back into the scene: the preview lights and the camera exist only in
this session. Cycles, CPU only. The lights are the author's, placed under the modelled ceiling light
strips; they are not the client's lighting, so brightness here says nothing about the client.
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


def preview_lights(scene):
    """Dim even fill plus one soft lamp below every emissive strip of the base that faces the cabin."""
    world = bpy.data.worlds.new("author preview world")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.6, 0.62, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.12
    scene.world = world
    count = 0
    # Labels are single-sided in the client; seen from behind they would show mirrored text here.
    for mat in {m for o in scene.objects if o.type == "MESH" and o.get("ship_list") == "labels"
                for m in o.data.materials if m}:
        tree = mat.node_tree
        if tree is None:
            mat.use_nodes = True
            tree = mat.node_tree
            shader = tree.nodes["Principled BSDF"]
            shader.inputs["Base Color"].default_value = (0.75, 0.82, 0.8, 1)
            shader.inputs["Emission Color"].default_value = (0.75, 0.82, 0.8, 1)
            shader.inputs["Emission Strength"].default_value = 0.6
        shader = tree.nodes["Principled BSDF"]
        facing = tree.nodes.new("ShaderNodeNewGeometry")
        flip = tree.nodes.new("ShaderNodeMath")
        flip.operation = "SUBTRACT"
        flip.inputs[0].default_value = 1.0
        tree.links.new(facing.outputs["Backfacing"], flip.inputs[1])
        tree.links.new(flip.outputs[0], shader.inputs["Alpha"])
    for obj in list(scene.objects):
        if obj.type != "MESH" or "ship_id" not in obj or obj.get("ship_list") != "parts":
            continue
        glow = max((max(m.get("ship_emission", [0, 0, 0])) for m in obj.data.materials if m), default=0)
        if glow < 0.15:
            continue
        box = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
        lo = Vector(min(v[i] for v in box) for i in range(3))
        hi = Vector(max(v[i] for v in box) for i in range(3))
        size = hi - lo
        if max(size.x, size.y) < 40 or size.z > 30 or lo.z < 150:
            continue                                          # only ceiling strips; screens and lamps stay as they are
        lamp = bpy.data.lights.new("author preview lamp", "AREA")
        lamp.shape = "RECTANGLE"
        lamp.size, lamp.size_y = max(size.x, 4), max(size.y, 4)
        # scene numbers are centimetres but Blender reads them as metres: energy carries the 1e4 area factor
        lamp.energy = 4.0e5 * max(size.x, 4) * max(size.y, 4) / 700.0
        lamp.color = (1.0, 0.97, 0.92)
        node = bpy.data.objects.new(lamp.name, lamp)
        node.location = ((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z - 0.6)
        scene.collection.objects.link(node)
        count += 1
    return count


def photograph(table, out, width, height, samples, names):
    scene = bpy.context.scene
    source = Path(bpy.data.filepath)
    ident = digest(source)
    frames = json.loads(Path(table).read_text(encoding="utf8"))["frames"]
    out.mkdir(parents=True, exist_ok=True)
    receipt = out / "frames.json"
    record = json.loads(receipt.read_text(encoding="utf8")) if receipt.is_file() else dict(sourceSHA256=ident, frames={})
    if record["sourceSHA256"] != ident:
        raise ValueError("Keep images of different sources in different folders")
    record["source"] = source.name
    record["renderer"] = f"author offline preview: Blender Cycles, CPU, {samples} samples, denoised, {width}x{height}, author lights"
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.seed = 7
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = width, height, 100
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = 0.0
    lamps = preview_lights(scene)
    cam = bpy.data.cameras.new("author review camera")
    node = bpy.data.objects.new(cam.name, cam)
    scene.collection.objects.link(node)
    cam.sensor_fit = "HORIZONTAL"
    cam.clip_start, cam.clip_end = 2.0, 9000.0               # scene numbers are centimetres
    scene.camera = node
    for name in names or sorted(frames):
        view = frames[name]
        path = out / (name + ".png")
        if path.is_file() and name in record["frames"]:
            continue
        opened = set(view.get("openDoors", []))            # door leaves the client would hold open for this camera
        for obj in scene.objects:
            if "ship_pose_leaf" in obj:
                x, y, z = obj["ship_pose_open_offset" if obj["ship_pose_leaf"] in opened else "ship_pose_closed_offset"]
                obj.location = (x, -y, z)
        eye = Vector((view["eye"][0], -view["eye"][1], view["eye"][2]))
        aim = Vector((view["aim"][0], -view["aim"][1], view["aim"][2]))
        node.location = eye
        node.rotation_euler = (aim - eye).to_track_quat("-Z", "Y").to_euler()
        cam.angle = math.radians(view["fov"])
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        record["frames"][name] = dict(sha256=digest(path), eye=view["eye"], aim=view["aim"], fov=view["fov"],
                                      openDoors=sorted(opened), previewLamps=lamps)
        receipt.write_text(json.dumps(record, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
        print("FRAME", out.name, name, flush=True)
    print("PHOTOGRAPH DONE")


if __name__ == "__main__":
    rest = sys.argv[sys.argv.index("--") + 1:]
    photograph(Path(rest[0]), Path(rest[1]).resolve(), int(rest[2]), int(rest[3]), int(rest[4]), rest[5:])
