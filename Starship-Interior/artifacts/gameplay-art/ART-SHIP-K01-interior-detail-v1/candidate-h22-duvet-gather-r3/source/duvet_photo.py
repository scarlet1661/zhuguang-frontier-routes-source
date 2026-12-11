"""Author views of the duvet increment: same model, same cameras, same lamps; "before" is the opened file, "after" the
same file with duvet_gather_r3.apply() run in memory. The opened file is never saved.

blender <cumulative .blend> --background --python duvet_photo.py -- <package> <zone folder with T_*.png> <width> <height> <samples> [views|all] [grey,cloth]

grey  : every surface one matt grey (form only).
cloth : every material that has T_<name>_{BaseColor,ORM,Normal}.png in the zone folder is bound to them; the rest stay grey.
Offline Cycles preview with author lamps; it is not the game's lighting.
"""
import hashlib
import json
import math
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import duvet_gather_r3


def digest(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main():
    rest = sys.argv[sys.argv.index("--") + 1:]
    package, zone = Path(rest[0]).resolve(), Path(rest[1]).resolve()
    width, height, samples = int(rest[2]), int(rest[3]), int(rest[4])
    only = set(rest[5].split(",")) if len(rest) > 5 and rest[5] != "all" else None
    styles = rest[6].split(",") if len(rest) > 6 else ["grey", "cloth"]
    source = Path(bpy.data.filepath)
    held = digest(source)
    retire = set(json.loads(source.with_name("changes.json").read_bytes()).get("retire", []))
    views = json.loads((package / "cameras.json").read_text(encoding="utf8"))["frames"]
    out = package / "renders/author"
    out.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    for obj in list(bpy.data.objects):
        if obj.type != "MESH" or obj.name.startswith("keep-out") or obj.name.split(" | ")[0] in retire:
            bpy.data.objects.remove(obj, do_unlink=True)
    grey = bpy.data.materials.new("author grey")
    grey.use_nodes = True
    shader = grey.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = (0.42, 0.42, 0.42, 1)
    shader.inputs["Roughness"].default_value = 0.7
    cloth, bound = {}, {}
    slots = []
    for obj in bpy.data.objects:
        obj.hide_render = False
        for slot in obj.material_slots:
            name = slot.material.name.split(".")[0] if slot.material else ""
            if name and name not in cloth and (zone / f"T_{name}_BaseColor.png").exists():
                mat = bpy.data.materials.new("author " + name)
                mat.use_nodes = True
                tree = mat.node_tree
                bsdf = tree.nodes["Principled BSDF"]
                tex = {}
                for chan in ("BaseColor", "ORM", "Normal"):
                    path = zone / f"T_{name}_{chan}.png"
                    node = tree.nodes.new("ShaderNodeTexImage")
                    node.image = bpy.data.images.load(str(path), check_existing=True)
                    node.image.colorspace_settings.name = "sRGB" if chan == "BaseColor" else "Non-Color"
                    tex[chan] = node
                    bound[path.name] = digest(path)
                split = tree.nodes.new("ShaderNodeSeparateColor")
                bump = tree.nodes.new("ShaderNodeNormalMap")
                tree.links.new(tex["BaseColor"].outputs["Color"], bsdf.inputs["Base Color"])
                tree.links.new(tex["ORM"].outputs["Color"], split.inputs["Color"])
                tree.links.new(split.outputs["Green"], bsdf.inputs["Roughness"])
                tree.links.new(split.outputs["Blue"], bsdf.inputs["Metallic"])
                tree.links.new(tex["Normal"].outputs["Color"], bump.inputs["Color"])
                tree.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
                cloth[name] = mat
            slots.append((slot, cloth.get(name, grey)))
    print("BOUND", sorted(cloth))
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.seed = 7
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = width, height, 100
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0
    world = bpy.data.worlds.new("author preview world")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.60, 0.60, 0.58, 1)
    scene.world = world
    cam = bpy.data.cameras.new("author review camera")
    node = bpy.data.objects.new(cam.name, cam)
    scene.collection.objects.link(node)
    cam.sensor_fit = "HORIZONTAL"
    cam.clip_start, cam.clip_end = 1.0, 9000.0
    scene.camera = node
    for light in [o for o in bpy.data.objects if o.type != "MESH" and o is not node]:
        bpy.data.objects.remove(light, do_unlink=True)
    frames_path = out / "frames.json"
    record = json.loads(frames_path.read_text(encoding="utf8")) if frames_path.exists() else dict(frames={})
    record.update(renderer="author offline preview: Blender Cycles, CPU, denoised, Standard view transform, exposure 0; author lamps",
                  baseline=source.name, baselineSHA256=held, textures=bound)
    ship = lambda p: Vector((p[0], -p[1], p[2]))
    for state in ("before", "after"):
        if state == "after":
            result = duvet_gather_r3.apply()
            record["afterPositionsSHA256"] = result["positionsAfterSHA256"]
        for style in styles:
            for slot, mat in slots:
                slot.material = mat if style == "cloth" else grey
            for name, view in views.items():
                if only and name not in only:
                    continue
                eye, aim = ship(view["eye"]), ship(view["aim"])
                cam.angle = math.radians(view["fov"])
                node.location = eye
                node.rotation_euler = (aim - eye).to_track_quat("-Z", "Y").to_euler()
                world.node_tree.nodes["Background"].inputs["Strength"].default_value = view.get("sky", 0.1)
                holders = []
                for k, spec in enumerate(view["lamps"]):
                    lamp = bpy.data.lights.new(f"author lamp {k}", "AREA")
                    lamp.shape, lamp.size = "RECTANGLE", spec["size"][0]
                    lamp.size_y = spec["size"][1]
                    lamp.energy = spec["watts"] * 1.0e4                  # centimetres read as metres
                    holder = bpy.data.objects.new(lamp.name, lamp)
                    holder.location = ship(spec["at"])
                    holder.rotation_euler = (ship(spec["to"]) - ship(spec["at"])).to_track_quat("-Z", "Y").to_euler()
                    scene.collection.objects.link(holder)
                    holders.append(holder)
                path = out / f"{name}-{style}-{state}.png"
                scene.render.filepath = str(path)
                bpy.ops.render.render(write_still=True)
                for holder in holders:
                    data = holder.data
                    bpy.data.objects.remove(holder, do_unlink=True)
                    bpy.data.lights.remove(data)
                record["frames"][path.name] = dict(sha256=digest(path), view=name, style=style, state=state, eye=view["eye"], aim=view["aim"], fov=view["fov"],
                                                   lamps=view["lamps"], sky=view.get("sky", 0.1), size=[width, height], samples=samples)
                print("FRAME", path.name, flush=True)
    frames_path.write_text(json.dumps(record, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    assert digest(source) == held
    print("PHOTO", len(record["frames"]), "frames")


if __name__ == "__main__":
    main()