"""Author views, round 2: same model, same lamps, same exposure; "before" binds the 63A maps, "after" this package's Coat1035 and Glaze1035 (Basin1032 stays 63A).

blender <58A .blend> --python finish_photo.py -- <package> <63A maps folder> <width> <height> <samples> [views|all] [before|after|both]

Every other surface is one grey. The ORM red channel (occlusion) is not used by this preview.
"after" binds this package's maps (and the shipped BaseColor where a family exports none). The lamps are author lamps:
this is an offline Cycles preview, not the game's lighting. The baseline is read, never saved.
"""
import hashlib
import json
import math
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import bpy
from mathutils import Vector

FAMILY = {"Coat1035": "coat", "Basin1032": "basin", "Glaze1035": "glaze"}


def digest(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main():
    rest = sys.argv[sys.argv.index("--") + 1:]
    package, shipped = Path(rest[0]).resolve(), Path(rest[1]).resolve()
    width, height, samples = int(rest[2]), int(rest[3]), int(rest[4])
    only = set(rest[5].split(",")) if len(rest) > 5 and rest[5] != "all" else None
    modes = ["before", "after"] if len(rest) < 7 or rest[6] == "both" else [rest[6]]
    source = Path(bpy.data.filepath)
    retire = set(json.loads(source.with_name("changes.json").read_bytes())["retire"])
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
    shader.inputs["Base Color"].default_value = (0.36, 0.36, 0.36, 1)
    shader.inputs["Roughness"].default_value = 0.65
    finish, images = {}, {}
    for key in FAMILY:
        mat = bpy.data.materials.new("author " + key)
        mat.use_nodes = True
        tree = mat.node_tree
        bsdf = tree.nodes["Principled BSDF"]
        tex = {}
        for chan in ("BaseColor", "ORM", "Normal"):
            node = tree.nodes.new("ShaderNodeTexImage")
            node.interpolation = "Cubic"
            tex[chan] = node
        split = tree.nodes.new("ShaderNodeSeparateColor")
        bump = tree.nodes.new("ShaderNodeNormalMap")
        tree.links.new(tex["BaseColor"].outputs["Color"], bsdf.inputs["Base Color"])
        tree.links.new(tex["ORM"].outputs["Color"], split.inputs["Color"])
        tree.links.new(split.outputs["Green"], bsdf.inputs["Roughness"])
        tree.links.new(split.outputs["Blue"], bsdf.inputs["Metallic"])
        tree.links.new(tex["Normal"].outputs["Color"], bump.inputs["Color"])
        tree.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
        finish[key], images[key] = mat, tex
    used = {k: 0 for k in FAMILY}
    for obj in bpy.data.objects:
        if obj.type != "MESH":
            continue
        obj.hide_render = False
        for slot in obj.material_slots:
            name = slot.material.name.split(".")[0] if slot.material else ""
            slot.material = finish.get(name, grey)
            if name in FAMILY:
                used[name] += 1
    print("SLOTS", used)

    def bind(mode):
        bound = {}
        for key, family in FAMILY.items():
            for chan, node in images[key].items():
                path = package / family / f"T_{key}_{chan}.png"
                if mode == "before" or not path.exists():
                    path = shipped / f"T_{key}_{chan}.png"
                img = bpy.data.images.load(str(path), check_existing=True)
                img.colorspace_settings.name = "sRGB" if chan == "BaseColor" else "Non-Color"
                node.image = img
                bound[f"{key}.{chan}"] = dict(file=str(path.relative_to(package)) if package in path.parents else "63A/" + path.name, sha256=digest(path))
        return bound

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
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.58, 0.60, 1)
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
    record.update(renderer="author offline preview: Blender Cycles, CPU, denoised, Standard view transform, exposure 0; every surface other than the three finishes is one grey; author lamps", baseline=source.name, baselineSHA256=digest(source))
    ship = lambda p: Vector((p[0], -p[1], p[2]))
    for mode in modes:
        bound = bind(mode)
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
            path = out / f"{name}-{mode}.png"
            scene.render.filepath = str(path)
            bpy.ops.render.render(write_still=True)
            for holder in holders:
                data = holder.data
                bpy.data.objects.remove(holder, do_unlink=True)
                bpy.data.lights.remove(data)
            record["frames"][path.name] = dict(sha256=digest(path), view=name, mode=mode, eye=view["eye"], aim=view["aim"], fov=view["fov"], lamps=view["lamps"], sky=view.get("sky", 0.1),
                                               size=[width, height], samples=samples, maps=bound, note=view.get("note", ""))
            print("FRAME", path.name, flush=True)
    frames_path.write_text(json.dumps(record, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    assert digest(source) == record["baselineSHA256"]
    print("PHOTO", len(record["frames"]), "frames")


if __name__ == "__main__":
    main()
