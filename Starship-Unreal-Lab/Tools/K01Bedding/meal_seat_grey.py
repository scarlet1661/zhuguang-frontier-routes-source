"""Render the actual folded-chair pan and cushion for the B review."""
from pathlib import Path
import sys


STUDY = Path(__file__).resolve().parents[2] / "Automation/Evidence/K01BeddingStudy/galley-dining-b"
OUTPUT = STUDY / "seat-b/grey"
ROUND_OUTPUT = STUDY / "seat-b-round/grey"
MODELS = {
    "before": STUDY / "handle-curve/model/K01-Mess-Continuous-Pull.blend",
    "after": STUDY / "seat-b/model/K01-Mess-Tailored-Seat-B.blend",
}
VIEWS = [
    ("oblique", (181, 89, 127), (228, 173.4, 49.5), .76),
    ("edge", (147, 25, 82), (220, 153, 49.6), .43),
]


def render(version, model=None):
    import bpy
    from mathutils import Matrix, Vector

    def position(cm):
        x, y, z = cm
        return Vector((.01*x, -.01*y, .01*z))

    source = Path(model) if model else MODELS[version]
    output = ROUND_OUTPUT if version == "round" else OUTPUT
    bpy.ops.wm.open_mainfile(filepath=str(source.resolve(strict=True)))
    scene = bpy.context.scene
    part = bpy.data.objects["Seat-pan-and-upholstery"]
    for obj in scene.objects:
        if obj.type == "MESH":
            obj.hide_render = obj != part
    part.matrix_world = Matrix.Scale(.01, 4) @ part.matrix_world

    for material in part.data.materials:
        shade, metal, rough = {
            "mat_0023": (.35, 0, .74),
            "mat_0019": (.24, 0, .67),
            "mat_0233": (.15, .48, .5),
        }.get(material.name, (.27, 0, .7))
        material.use_nodes = True
        material.node_tree.nodes.clear()
        shader = material.node_tree.nodes.new("ShaderNodeBsdfPrincipled")
        shader.inputs["Base Color"].default_value = (shade, shade, shade, 1)
        shader.inputs["Metallic"].default_value = metal
        shader.inputs["Roughness"].default_value = rough
        socket = material.node_tree.nodes.new("ShaderNodeOutputMaterial")
        material.node_tree.links.new(shader.outputs[0], socket.inputs[0])

    scene.world = bpy.data.worlds.new("Seat form background")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (.09, .09, .09, 1)
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 24
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 700
    scene.render.resolution_y = 460
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    center = position((228, 173.4, 50))
    for name, offset, width, watts in [
        ("Broad key", (-.59, .57, .82), .7, 40),
        ("Front fill", (.77, .42, .26), .6, 12),
        ("Rim", (.22, -.68, .76), .65, 26),
    ]:
        light = bpy.data.lights.new(name, "AREA")
        light.size, light.energy = width, watts
        obj = bpy.data.objects.new(name, light)
        scene.collection.objects.link(obj)
        obj.location = center + Vector(offset)
        obj.rotation_euler = (-Vector(offset)).to_track_quat("-Z", "Y").to_euler()
    camera = bpy.data.objects.new("Seat model views", bpy.data.cameras.new("Seat model views"))
    scene.collection.objects.link(camera)
    scene.camera = camera
    camera.data.type = "ORTHO"
    camera.data.clip_start = .005
    output.mkdir(parents=True, exist_ok=True)
    for view, eye, focus, width in VIEWS:
        camera.location = position(eye)
        camera.rotation_euler = (position(focus)-camera.location).to_track_quat("-Z", "Y").to_euler()
        camera.data.ortho_scale = width
        scene.render.filepath = str(output / f"{version}-{view}.png")
        bpy.ops.render.render(write_still=True)


def board(round_comparison=False):
    from PIL import Image, ImageDraw, ImageFont

    font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 22)
    if round_comparison:
        columns = (("首版 B", OUTPUT/"after"), ("新版 B2", ROUND_OUTPUT/"round"))
        destination = ROUND_OUTPUT/"seat-b-round-grey-comparison.png"
    else:
        columns = (("原坐垫", OUTPUT/"before"), ("B 版坐垫", OUTPUT/"after"))
        destination = OUTPUT/"seat-b-grey-comparison.png"
    image = Image.new("RGB", (1424, 1030), (27, 29, 30))
    draw = ImageDraw.Draw(image)
    for y, (view, _, _, _) in enumerate(VIEWS):
        angle = ("斜上全貌", "前缘与座托近景")[y]
        for x, (label, prefix) in enumerate(columns):
            left, top = 8 + 708*x, 8 + 508*y
            draw.text((left+5, top), f"{label}   ·   {angle}   ·   CPU 灰模", fill=(234, 234, 232), font=font)
            with Image.open(prefix.with_name(f"{prefix.name}-{view}.png")) as frame:
                image.paste(frame.convert("RGB"), (left, top+35))
    image.save(destination)


if __name__ == "__main__":
    if "--" in sys.argv:
        render(*sys.argv[sys.argv.index("--")+1:])
    else:
        board("round" in sys.argv[1:])
