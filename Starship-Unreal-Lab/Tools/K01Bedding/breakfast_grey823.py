"""Render the breakfast meshes together and with their existing bowl removed."""
import sys
from pathlib import Path


LAB = Path(__file__).resolve().parents[2]
ROOT = LAB / "Automation/Evidence/K01Breakfast823"


def render(source, out):
    import bpy
    from mathutils import Vector

    bpy.ops.wm.open_mainfile(filepath=str(source.resolve(strict=True)))
    scene = bpy.context.scene
    bowl = scene.objects["Stoneware-bowl-and-breakfast"]
    food = [obj for obj in scene.objects if obj.name.startswith("Breakfast-") and obj.type == "MESH"]
    assert len(food) >= 5
    material = bpy.data.materials.new("Food geometry clay")
    material.use_nodes = True
    bsdf = next(node for node in material.node_tree.nodes if node.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (.29, .29, .29, 1)
    bsdf.inputs["Roughness"].default_value = .72
    for obj in scene.objects:
        obj.hide_render = obj not in food and obj != bowl
        if not obj.hide_render and obj.type == "MESH":
            for slot in obj.material_slots:
                slot.link, slot.material = "OBJECT", material
    scene.world = bpy.data.worlds.new("Neutral review studio")
    scene.world.color = (.19, .19, .19)
    points = [bowl.matrix_world @ v.co for v in bowl.data.vertices]
    low = Vector(min(p[i] for p in points) for i in range(3))
    high = Vector(max(p[i] for p in points) for i in range(3))
    centre, width = (low + high) * .5, high.x - low.x
    for pos, strength, size in [((.8, -.3, .85), 29, .6), ((-.6, .7, .8), 8, .8)]:
        lamp = bpy.data.lights.new("Food studio", "AREA")
        lamp.size, lamp.energy = size * width, strength * width**2
        obj = bpy.data.objects.new(lamp.name, lamp)
        scene.collection.objects.link(obj)
        obj.location = centre + Vector(pos) * width
        obj.rotation_euler = (centre - obj.location).to_track_quat("-Z", "Y").to_euler()
    cam = bpy.data.objects.new("Review camera", bpy.data.cameras.new("Orthographic"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.data.type, cam.data.clip_start, cam.data.clip_end = "ORTHO", width*.001, width*12
    cam.data.ortho_scale = width * 1.54
    scene.render.engine, scene.cycles.device, scene.cycles.samples = "CYCLES", "CPU", 12
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = 840, 610
    scene.render.resolution_percentage = 100
    out.mkdir(parents=True, exist_ok=True)
    for name, direction, hide_bowl in [("assembled", (-.25, .85, 1.4), False),
                                        ("isolated", (-.25, .85, 1.4), True),
                                        ("reverse", (.6, -.75, 1.05), True)]:
        bowl.hide_render = hide_bowl
        cam.location = centre + width * 2 * Vector(direction).normalized()
        cam.rotation_euler = (centre - cam.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = str(out / (name + ".png"))
        bpy.ops.render.render(write_still=True)


def sheet(out):
    from PIL import Image, ImageDraw, ImageFont
    board = Image.new("RGB", (1824, 502), "#222526")
    draw = ImageDraw.Draw(board)
    font = ImageFont.truetype(str(LAB / "SourceData/FreightArt132/fonts/HarmonyOS_Sans_SC/HarmonyOS_Sans_SC_Regular.ttf"), 24)
    for idx, (name, caption) in enumerate([("assembled", "装碗 · 船员一侧"),
                                           ("isolated", "同角度 · 移开陶碗"),
                                           ("reverse", "另一侧 · 米饭与配菜")]):
        x = 608 * idx
        with Image.open(out / (name + ".png")) as im:
            board.paste(im.convert("RGB").resize((600, 436), Image.Resampling.LANCZOS), (x, 0))
        draw.text((x + 18, 451), caption, font=font, fill="#e6e7e1")
    board.save(out / "breakfast-grey.jpg", quality=94)


if __name__ == "__main__":
    if "--sheet" in sys.argv:
        sheet(Path(sys.argv[-1]).resolve())
    else:
        source, destination = sys.argv[sys.argv.index("--") + 1:]
        render(Path(source), Path(destination).resolve())
