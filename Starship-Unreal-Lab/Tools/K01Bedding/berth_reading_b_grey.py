"""Clay views of the actual assembled candidate FBXs with the existing header in place."""
from pathlib import Path
import json
import sys
import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import berth_fold_clearance as mesh

OUT = mesh.STUDY / "berth-reading-zone-b"


def ship(xyz):
    x, y, z = xyz
    return Vector((x / 100, -y / 100, z / 100))


def aim(obj, xyz, at):
    obj.location = ship(xyz)
    obj.rotation_euler = (ship(at) - obj.location).to_track_quat("-Z", "Y").to_euler()


def main():
    addon = next(Path(bpy.app.binary_path).parent.glob("*/scripts/addons_core/io_scene_fbx/fbx2json.py"))
    sys.path.insert(0, str(addon.parent))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    rows = {r["id"]: r for r in mesh.read(mesh.ROOT / "SourceData/import-manifest.json")["parts"]}
    scene = bpy.context.scene
    def clay(name, value, roughness):
        material = bpy.data.materials.new(name)
        material.use_nodes = True
        shader = material.node_tree.nodes.get("Principled BSDF")
        shader.inputs["Base Color"].default_value = (value, value, value, 1)
        shader.inputs["Roughness"].default_value = roughness
        return material
    light_metal = clay("Painted steel clay", .28, .52)
    textile = clay("Upholstery clay", .19, .88)
    backing = clay("Backing clay", .12, .72)
    for folder in (mesh.STUDY / "berth-header-fabric-continuous", OUT):
        for path in sorted((folder / "fbx").glob("*.fbx")):
            (name, (verts, faces)), = list(mesh.raw_fbx(path, rows))
            data = bpy.data.meshes.new(name)
            data.from_pydata([ship(v) for v in verts], [], [list(f) for f in faces])
            data.update()
            obj = bpy.data.objects.new(name, data)
            scene.collection.objects.link(obj)
            data.materials.append(textile if name in ("part_00153", "part_00009") else
                                  backing if name == "part_01301" else light_metal)
    cam = bpy.data.cameras.new("Wall form")
    cam.type = "ORTHO"
    camera = bpy.data.objects.new("Wall form", cam)
    scene.collection.objects.link(camera)
    scene.camera = camera
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 12
    scene.cycles.use_denoising = True
    scene.world = bpy.data.worlds.new("Studio")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    if not bg:
        bg = scene.world.node_tree.nodes.new("ShaderNodeBackground")
        output = scene.world.node_tree.nodes.new("ShaderNodeOutputWorld")
        scene.world.node_tree.links.new(bg.outputs[0], output.inputs[0])
    bg.inputs["Color"].default_value = (.21, .22, .225, 1)
    bg.inputs["Strength"].default_value = .38
    for label, eye, target, power in (("Key", (75, -115, 310), (207, -299, 145), 190),
                                      ("Edge", (403, -143, 220), (283, -282, 135), 60)):
        light = bpy.data.lights.new(label, "AREA")
        light.energy, light.size = power, 2
        obj = bpy.data.objects.new(label, light)
        scene.collection.objects.link(obj)
        aim(obj, eye, target)
    scene.render.resolution_x, scene.render.resolution_y = 1056, 576
    scene.render.resolution_percentage = 100
    (OUT / "grey").mkdir(exist_ok=True)
    for name, eye, target, width in (
        ("wall", (174, 98, 199), (230, -298, 146), 3.50),
        ("niche", (236, -136, 167), (326, -286, 122), 1.26),
        ("column", (205, -148, 190), (119, -300, 141), 1.70),
    ):
        aim(camera, eye, target)
        cam.ortho_scale = width
        scene.render.filepath = str(OUT / "grey" / (name + ".png"))
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
