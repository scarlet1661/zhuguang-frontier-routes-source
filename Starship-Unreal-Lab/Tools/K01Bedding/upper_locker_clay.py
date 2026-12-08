"""Photograph the actual A locker geometry in neutral studio light."""
from pathlib import Path

import bpy
from mathutils import Vector


ROOT = Path(__file__).resolve().parents[2]
STUDY = ROOT / "Automation/Evidence/K01BeddingStudy/galley-upper-locker-a"
OUT = STUDY / "clay"
IDS = {"part_00172", "part_00173", "part_00174", "part_00175",
       "part_00176", "part_01340", "part_01341"}


def point(ship_cm):
    x, y, z = ship_cm
    return Vector((x / 100, -y / 100, z / 100))


def aim(obj, target):
    obj.rotation_euler = (point(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def main():
    bpy.ops.wm.open_mainfile(filepath=str(STUDY / "K01-Galley-Overhead-A.blend"))
    scene = bpy.context.scene
    meshes = {ob.name: ob for ob in scene.objects if ob.type == "MESH"}
    assert IDS <= meshes.keys(), meshes.keys()
    for ob in meshes.values():
        ob.hide_render = ob.name not in IDS
        ob.scale = tuple(scale * .01 for scale in ob.scale)

    # Keep the front skins, their folded edges and the inset hardware readable
    # against one another in monochrome. All highlights come from the geometry.
    for mat in bpy.data.materials:
        mat.use_nodes = True
        node = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if node is None:
            continue
        value = dict(mat_0001=.39, mat_0018=.25, mat_0000=.11, mat_0002=.50).get(mat.name, .32)
        node.inputs["Base Color"].default_value = (value, value, value, 1)
        node.inputs["Metallic"].default_value = .12
        node.inputs["Roughness"].default_value = .44

    world = bpy.data.worlds.new("Neutral studio")
    scene.world = world
    world.use_nodes = True
    background = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    background.inputs[0].default_value = (.22, .22, .22, 1)
    background.inputs[1].default_value = .42
    for name, pos, energy, size in (
        ("Soft key", (-235, -70, 360), 270, 1.9),
        ("Edge", (140, -80, 246), 135, 1.2),
        ("Lower bounce", (-80, 5, 102), 28, 2.3),
    ):
        data = bpy.data.lights.new(name, "AREA")
        data.energy, data.shape, data.size = energy, "DISK", size
        ob = bpy.data.objects.new(name, data)
        scene.collection.objects.link(ob)
        ob.location = point(pos)
        aim(ob, (-65, -215, 185))
    camera = bpy.data.cameras.new("Review lens")
    camera.type = "ORTHO"
    camera.clip_start = .003
    cam = bpy.data.objects.new("Geometry review", camera)
    scene.collection.objects.link(cam)
    scene.camera = cam
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 16
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = 1250, 600
    scene.render.resolution_percentage = 100
    OUT.mkdir(exist_ok=True)
    for name, pos, target, width in (
        ("front", (-65, 78, 174), (-65, -220, 186), 1.82),
        ("underside-oblique", (52, 5, 117), (-65, -240, 184), 2.40),
        ("left-finger-pull", (-91, -118, 176), (-128, -212, 185), .52),
    ):
        cam.location = point(pos)
        aim(cam, target)
        camera.ortho_scale = width
        scene.render.filepath = str(OUT / (name + ".png"))
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
