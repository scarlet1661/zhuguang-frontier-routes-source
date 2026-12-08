"""Photograph the face and rear support of the assembled tablet in neutral studio light."""
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2] / "Automation/Evidence/K01DutyTablet822"
OUT = ROOT / "grey"


def render(blend):
    import bpy
    from mathutils import Vector

    bpy.ops.wm.open_mainfile(filepath=str(blend.resolve(strict=True)))
    scene = bpy.context.scene
    meshes = [o for o in scene.objects if o.type == "MESH"]
    assert meshes
    coords = [o.matrix_world @ v.co for o in meshes for v in o.data.vertices]
    low = Vector([min(v[i] for v in coords) for i in range(3)])
    high = Vector([max(v[i] for v in coords) for i in range(3)])
    center = (low + high) * .5
    width = high.x - low.x
    scene.world = bpy.data.worlds.new("Tablet neutral light")
    scene.world.color = (.25, .25, .25)
    for mat in bpy.data.materials:
        mat.use_nodes = True
        tree = mat.node_tree
        tree.nodes.clear()
        bsdf = tree.nodes.new("ShaderNodeBsdfPrincipled")
        value = .34
        if "glass" in mat.name.lower() or "screen" in mat.name.lower() or mat.name == "mat_0025":
            value = .19
        bsdf.inputs["Base Color"].default_value = (value, value, value, 1)
        bsdf.inputs["Roughness"].default_value = .55
        tree.links.new(bsdf.outputs[0], tree.nodes.new("ShaderNodeOutputMaterial").inputs["Surface"])
    for direction, watts, size in [((-.55, .65, 1.1), 80, .85), ((.8, .1, .4), 36, .6),
                                    ((-.3, -.85, .55), 52, .72)]:
        light = bpy.data.lights.new("Softbox", "AREA")
        light.size, light.energy = size * width, watts * width**2
        obj = bpy.data.objects.new("Softbox", light)
        scene.collection.objects.link(obj)
        obj.location = center + Vector(direction) * width
        obj.rotation_euler = (center - obj.location).to_track_quat("-Z", "Y").to_euler()
    cam = bpy.data.objects.new("Tablet inspection", bpy.data.cameras.new("Orthographic"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.data.type = "ORTHO"
    cam.data.clip_start, cam.data.clip_end = width * .001, width * 12
    cam.data.ortho_scale = width * 1.22
    scene.render.engine, scene.cycles.device, scene.cycles.samples = "CYCLES", "CPU", 12
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = 880, 540
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    OUT.mkdir(parents=True, exist_ok=True)
    for name, direction in [("front", (-.36, 1., .82)), ("rear", (-.62, -1., .38))]:
        cam.location = center + Vector(direction).normalized() * width * 2
        cam.rotation_euler = (center - cam.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = str(OUT / (name + ".png"))
        bpy.ops.render.render(write_still=True)


def sheet():
    from PIL import Image, ImageDraw, ImageFont

    board = Image.new("RGB", (1772, 607), "#232729")
    label = ImageDraw.Draw(board)
    font = ImageFont.truetype(str(Path(__file__).resolve().parents[2]
        / "SourceData/FreightArt132/fonts/HarmonyOS_Sans_SC/HarmonyOS_Sans_SC_Regular.ttf"), 28)
    for index, (name, caption) in enumerate([("front", "灰模 · 屏面、前止挡与右侧释放扣"),
                                              ("rear", "灰模 · 背壳与充电座")]):
        x = index * 892
        with Image.open(OUT / (name + ".png")) as im:
            board.paste(im.convert("RGB"), (x, 0))
        label.text((x + 20, 551), caption, font=font, fill="#e7e9e8")
    board.save(OUT / "tablet-grey.jpg", quality=94)


if __name__ == "__main__":
    if "--sheet" in sys.argv:
        sheet()
    else:
        render(Path(sys.argv[-1]))
