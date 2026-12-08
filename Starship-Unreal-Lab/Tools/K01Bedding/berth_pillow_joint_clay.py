"""Player-scale clay inspection of the contact between the head panel, backrest and bedding."""
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector

STUDY = Path(__file__).resolve().parents[2] / "Automation/Evidence/K01BeddingStudy"
BASE = STUDY / "berth-reading-zone-b-joints"
OUT = STUDY / "berth-reading-zone-b-pillow-joint"


def aim(ob, eye, target):
    def placed(p):
        return Vector((p[0], -p[1], p[2])) / 100
    ob.location = placed(eye)
    ob.rotation_euler = (placed(target) - ob.location).to_track_quat("-Z", "Y").to_euler()


def inspection(before=False):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    root = OUT / "grey"
    root.mkdir(parents=True, exist_ok=True)
    digest = {}
    items = {}
    def layer(folder, names, brightness):
        file, = folder.glob("*.blend")
        with bpy.data.libraries.load(str(file), link=False) as (src, dest):
            assert set(names).issubset(src.objects), (file, names, src.objects)
            dest.objects = list(names)
        material = bpy.data.materials.new(names[0] + " neutral clay")
        material.use_nodes = True
        shader = material.node_tree.nodes.get("Principled BSDF")
        shader.inputs["Base Color"].default_value = (brightness,) * 3 + (1.,)
        shader.inputs["Roughness"].default_value = .72
        for key, ob in zip(names, dest.objects, strict=True):
            scene.collection.objects.link(ob)
            assert ob.location.length < .001 and (ob.scale-Vector((1,1,1))).length < .001
            ob.scale *= .01
            for slot in ob.material_slots:
                slot.link = "OBJECT"
                slot.material = material
            items[key] = ob
        digest[file.relative_to(STUDY).as_posix()] = hashlib.sha256(file.read_bytes()).hexdigest()

    layer(BASE / "left/final" if before else OUT / "metal", ["part_00156"], .28)
    layer(BASE / "right" if before else OUT / "soft", ["part_00153"], .18)
    layer(BASE / "backing", ["part_01301"], .22)
    layer(BASE / "left/final", ["part_00158", "part_00159", "part_01314"], .16)
    # The fitted galley liner continues behind the head panel at X 80..97 cm.
    layer(STUDY / "living-service-wall-b/a1-flush-panels", ["part_00198", "part_00199"], .31)
    layer(STUDY / "underbunk-fronts/sliding-e", ["part_00146"], .28)
    layer(STUDY / "turned-back-b/mattress-and-deck-r1", ["part_00147"], .34)
    layer(STUDY / "turned-back-b/pillow-b-finish", ["part_01297"], .43)
    layer(STUDY / "turned-back-b/blanket-wool-finish", ["part_01296"], .27)
    scene.world = bpy.data.worlds.new("Studio")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    if bg is None:
        bg = scene.world.node_tree.nodes.new("ShaderNodeBackground")
        scene.world.node_tree.links.new(bg.outputs[0], scene.world.node_tree.nodes["World Output"].inputs[0])
    bg.inputs[0].default_value = (.20,.20,.20,1)
    bg.inputs[1].default_value = .55
    for label, eye, target, power, size in (
        ("Softbox", (72,-165,204), (142,-275,87), 155, 1.5),
        ("Fill", (246,-194,138), (169,-278,88), 30, 1.3),
    ):
        light = bpy.data.lights.new(label,"AREA")
        light.energy, light.size = power, size
        ob = bpy.data.objects.new(label,light)
        scene.collection.objects.link(ob)
        aim(ob,eye,target)
    camera = bpy.data.cameras.new("Pillow joint inspection")
    camera.type = "ORTHO"
    ob = bpy.data.objects.new("Inspection camera",camera)
    scene.collection.objects.link(ob)
    scene.camera = ob
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 16
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = 1080, 700
    scene.render.resolution_percentage = 100
    key = "before" if before else "after"
    plan = {
        "head-angle": ((56,-144,139), (139,-276,88), 1.28),
        "foot-angle": ((237,-157,126), (139,-282,83), 1.22),
    }
    for name, (eye, target, span) in plan.items():
        aim(ob,eye,target)
        camera.ortho_scale = span
        scene.render.filepath = str(root/f"{key}-{name}.png")
        bpy.ops.render.render(write_still=True)
    items["part_01297"].hide_render = True
    items["part_01296"].hide_render = True
    scene.render.filepath = str(root/f"{key}-foot-angle-without-loose-bedding.png")
    bpy.ops.render.render(write_still=True)
    (root / f"{key}-sources.json").write_text(json.dumps({"blends":digest,"views":plan,
        "lastViewHidden":["part_01297","part_01296"],"renderer":"Blender Cycles CPU"},indent=2),encoding="utf-8")


if __name__ == "__main__":
    inspection("--before" in sys.argv)
