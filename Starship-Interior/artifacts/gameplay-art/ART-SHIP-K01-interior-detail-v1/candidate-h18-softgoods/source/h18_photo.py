"""One author CPU preview per run: the berth with the baseline soft goods ("before") or with the H18 library.

blender --python h18_photo.py -- <package dir> <cameras.json> <out root> <width> <height> <samples> <mode> <view> [variant]

mode   before   client readback parts kept by the baseline + every baseline object in the berth box
       after    the same, minus the four objects changes-h18.json deletes, plus the H18 library (appended)
       clay     as "after", every surface one grey material: form and contact only
variant  optional "sheet=<finish>" to preview the fitted sheet in another existing finish

Cameras are the client tour's (eye, aim, horizontal fov in ship cm) or closer author views. The three cloth
finishes read the baseline's own T_<finish>_*.png (read only, located through context/baseline.json); every
other surface is a flat author colour. Lights are the author's. Nothing here says how the client will light it.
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

FLAT = {"part_00147": (0.74, 0.74, 0.71), "part_01411": (0.6, 0.6, 0.58), "part_00146": (0.60, 0.63, 0.65), "part_00150": (0.62, 0.65, 0.67),
        "part_00153": (0.30, 0.31, 0.19), "part_00156": (0.33, 0.29, 0.25), "part_00199": (0.70, 0.69, 0.65), "part_00155": (0.72, 0.72, 0.70),
        "part_01301": (0.68, 0.67, 0.62)}
FINISH_FLAT = {"Anodic1036": (0.10, 0.13, 0.14), "Satin1033": (0.55, 0.56, 0.56), "mat_0012": (0.55, 0.45, 0.3), "graphite": (0.06, 0.13, 0.19),
               "mat_0003": (0.5, 0.5, 0.5), "mat_0234": (0.66, 0.66, 0.62), "mat_0233": (0.12, 0.13, 0.14), "weave": (0.16, 0.19, 0.2)}


def digest(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def flat(name, colour, rough=0.7):
    mat = bpy.data.materials.get("author flat " + name)
    if mat:
        return mat
    mat = bpy.data.materials.new("author flat " + name)
    mat.use_nodes = True
    shader = mat.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = (*colour, 1)
    shader.inputs["Roughness"].default_value = rough
    return mat


def cloth(finish, folder):
    mat = bpy.data.materials.get("author " + finish)
    if mat:
        return mat
    mat = bpy.data.materials.new("author " + finish)
    mat.use_nodes = True
    tree = mat.node_tree
    shader = tree.nodes["Principled BSDF"]
    coords = tree.nodes.new("ShaderNodeUVMap")
    coords.uv_map = "Surface"

    def image(channel, colour):
        node = tree.nodes.new("ShaderNodeTexImage")
        node.image = bpy.data.images.load(str(folder / f"T_{finish}_{channel}.png"), check_existing=True)
        node.image.colorspace_settings.name = "sRGB" if colour else "Non-Color"
        tree.links.new(coords.outputs["UV"], node.inputs["Vector"])
        return node

    tree.links.new(image("BaseColor", True).outputs["Color"], shader.inputs["Base Color"])
    split = tree.nodes.new("ShaderNodeSeparateColor")
    tree.links.new(image("ORM", False).outputs["Color"], split.inputs["Color"])
    tree.links.new(split.outputs["Green"], shader.inputs["Roughness"])
    bump = tree.nodes.new("ShaderNodeNormalMap")
    bump.uv_map = "Surface"
    bump.inputs["Strength"].default_value = 0.6
    tree.links.new(image("Normal", False).outputs["Color"], bump.inputs["Color"])
    tree.links.new(bump.outputs["Normal"], shader.inputs["Normal"])
    return mat


def add(name, verts, tris, material, uv=None, smooth=True):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata((np.asarray(verts, dtype=float) * [1, -1, 1]).tolist(), [], np.asarray(tris).tolist())
    mesh.update()
    if uv is not None:
        layer = mesh.uv_layers.new(name="Surface")
        layer.data.foreach_set("uv", np.asarray(uv, dtype=np.float32).reshape(-1))
    if smooth:
        for poly in mesh.polygons:
            poly.use_smooth = True
    mesh.materials.append(material)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def main():
    rest = sys.argv[sys.argv.index("--") + 1:]
    package, table, root = Path(rest[0]).resolve(), Path(rest[1]), Path(rest[2]).resolve()
    width, height, samples, mode, name = int(rest[3]), int(rest[4]), int(rest[5]), rest[6], rest[7]
    variant = dict(item.split("=") for item in rest[8:])
    scene = bpy.context.scene
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    library = package / "K01-HAB-H18-softgoods.blend"
    change = json.loads((package / "changes-h18.json").read_text(encoding="utf8"))
    base = json.loads((package / "context/baseline.json").read_text(encoding="utf8"))
    back = json.loads((package / "context/readback.json").read_text(encoding="utf8"))
    ident = digest(library)
    view = json.loads(table.read_text(encoding="utf8"))["frames"][name]
    out = root / mode
    out.mkdir(parents=True, exist_ok=True)
    receipt = out / "frames.json"
    record = json.loads(receipt.read_text(encoding="utf8")) if receipt.is_file() else dict(librarySHA256=ident, frames={})
    if record["librarySHA256"] != ident:
        raise ValueError("Keep images of different libraries in different folders")
    path = out / (name + ".png")
    if path.is_file() and name in record["frames"] and record["frames"][name]["sha256"] == digest(path):
        print("FRAME kept", mode, name)
        return
    lab = Path(__file__).resolve().parents[6] / "Starship-Unreal-Lab"
    textures = lab / "Automation/Evidence/K01Interior1032/H08R3DHab14F"
    record["library"], record["mode"] = library.name, mode
    record["renderer"] = f"author offline preview: Blender Cycles, CPU, {samples} samples, denoised, {width}x{height}, author lights"

    readback = np.load(package / "context/readback.npz")
    for part_id, part in back["parts"].items():
        if part["retired"]:
            continue
        add(part_id, readback[part_id + "_v"], readback[part_id + "_t"], flat(part_id, FLAT.get(part_id, (0.6, 0.6, 0.58))), smooth=False)
    baseline = np.load(package / "context/baseline.npz")
    deleted = {d["object"] for d in change["delete"]}
    for row in base["objects"]:
        if not row["object"].startswith(("H14 | ", "H03 | ")):
            continue                              # base ship copies and keep-out boxes are not pictures of anything
        if mode != "before" and row["object"] in deleted:
            continue
        finish = row["materials"][0]
        key = row["key"]
        uv = baseline[key + "_uv_Surface"] if key + "_uv_Surface" in baseline.files else None
        tris = baseline[key + "_t"]
        verts = baseline[key + "_v"]
        if uv is not None:                        # per-corner UVs: unweld
            verts, tris = verts[tris].reshape(-1, 3), np.arange(len(tris) * 3).reshape(-1, 3)
            material = cloth(finish, textures)
        else:
            material = flat(finish, FINISH_FLAT.get(finish, (0.6, 0.6, 0.58)), 0.5)
        add(row["object"], verts, tris, material, uv)
    if mode != "before":
        with bpy.data.libraries.load(str(library), link=False) as (src, dst):
            dst.objects = list(src.objects)
        for obj in dst.objects:
            scene.collection.objects.link(obj)
            finish = obj.data.materials[0].name.split(".")[0]
            if obj.name.endswith("fitted sheet") and "sheet" in variant:
                finish = variant["sheet"]
            obj.data.materials[0] = cloth(finish, textures)
        mattress = bpy.data.objects.get("part_00147")
    if mode == "clay":
        clay = flat("clay", (0.42, 0.42, 0.42), 0.75)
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
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = view.get("sky", 0.3)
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
                                  sky=view.get("sky", 0.3), variant=variant,
                                  cmPerPixelAtAim=round(2 * distance * math.tan(math.radians(view["fov"]) / 2) / width, 4))
    receipt.write_text(json.dumps(record, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    print("FRAME", mode, name, flush=True)


if __name__ == "__main__":
    main()
