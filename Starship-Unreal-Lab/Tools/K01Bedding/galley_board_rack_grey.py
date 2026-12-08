"""Record the actual B rack in its galley context, isolated, and with the tall board removed."""
import hashlib
import json
import sys
from pathlib import Path


LAB = Path(__file__).resolve().parents[2]
STUDY = LAB / "Automation/Evidence/K01BeddingStudy/galley-berth-pocket-c"
GALLEY = LAB / "Automation/Evidence/K01GalleySinkStudy/lower-cabinets"
MODEL = STUDY / "board-rack-b/model/K01-Galley-Board-Rack-B.blend"
OUT = STUDY / "board-rack-b/grey"
RACK = ["B-Rack", "B-Board-Tall", "B-Board-Short", "B-Keeper", "B-Board-Saddles"]
VIEWS = [("installed", "装配正面 · 台底、左舱壁与柜门"),
         ("isolated", "同机位单件 · 两块砧板和止脱横扣"),
         ("slot", "斜上视角 · 移开高板看槽内")]


def render():
    import bpy
    from mathutils import Matrix, Vector

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 14
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = 670, 760
    scene.render.resolution_percentage = 100
    world = bpy.data.worlds.new("Grey study")
    world.color = (.22, .22, .22)
    scene.world = world
    camera = bpy.data.cameras.new("Galley asset inspection")
    camera.type = "ORTHO"
    camera.clip_start = .005
    cam = bpy.data.objects.new("Model camera", camera)
    scene.collection.objects.link(cam)
    scene.camera = cam
    meshes, sources, materials = {}, {}, {}

    def grey(value):
        if value not in materials:
            mat = bpy.data.materials.new("Gray " + str(value))
            mat.use_nodes = True
            bsdf = mat.node_tree.nodes.get("Principled BSDF")
            bsdf.inputs["Base Color"].default_value = (value, value, value, 1)
            bsdf.inputs["Roughness"].default_value = .65
            materials[value] = mat
        return materials[value]

    def append(file, name_values):
        sources[str(file.relative_to(LAB))] = hashlib.sha256(file.read_bytes()).hexdigest()
        with bpy.data.libraries.load(str(file), link=False) as (src, dst):
            assert set(name_values) <= set(src.objects), (file, list(src.objects))
            dst.objects = list(name_values)
        for (name, value), obj in zip(name_values.items(), dst.objects, strict=True):
            scene.collection.objects.link(obj)
            obj.matrix_world = Matrix.Scale(.01, 4) @ obj.matrix_world
            for slot in obj.material_slots:
                slot.link = "OBJECT"
                slot.material = grey(value)
            meshes[name] = obj

    model_groups = json.loads((MODEL.parent / "geometry.json").read_bytes())["components"]
    assert set(RACK) == {name for name in model_groups if name.startswith("B-")}
    append(MODEL, dict(zip(RACK, (.29, .49, .37, .19, .21), strict=True)))
    fitted = STUDY / "fitted/model/K01-Galley-Berth-Pocket-C.blend"
    append(fitted, {"C-Splash": .29, "part_00199": .19})
    append(GALLEY / "unified-worktop/K01-Galley-Unified-Worktop.blend", {"part_00167": .33})
    append(GALLEY / "inset-a/narrow-reveal/K01-Galley-Inset-A-Narrow.blend",
           {"part_00162": .25, "part_00169": .23, "part_00171": .23})
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from berth_fold_clearance import raw_fbx
    addon = next(Path(bpy.app.binary_path).parent.glob("*/scripts/addons_core/io_scene_fbx/fbx2json.py"))
    sys.path.insert(0, str(addon.parent))
    manifest = json.loads((LAB / "SourceData/import-manifest.json").read_bytes())
    neighbors = {"part_00738", "part_01003", "part_02247", "part_02302", "part_02419",
                 "part_02288","part_02304"}
    parts = {p["id"]:p for p in manifest["parts"] if p["id"] in neighbors}
    for source_file in sorted({p["fbx"] for p in parts.values()}):
        file = LAB / "SourceData/FBX" / source_file
        sources[str(file.relative_to(LAB))] = hashlib.sha256(file.read_bytes()).hexdigest()
        for name, (points, faces) in raw_fbx(file, parts):
            mesh = bpy.data.meshes.new(name)
            mesh.from_pydata([(x/100, -y/100, z/100) for x,y,z in points], [], faces)
            mesh.update()
            obj = bpy.data.objects.new(name, mesh)
            scene.collection.objects.link(obj)
            mesh.materials.append(grey(.18))
            meshes[name] = obj
    lights = []
    for k in range(3):
        lamp = bpy.data.lights.new("Softbox " + str(k), "AREA")
        lamp.shape = "DISK"
        light = bpy.data.objects.new(lamp.name, lamp)
        scene.collection.objects.link(light)
        lights.append(light)

    def shoot(name, focus, visible, offset):
        for key, obj in meshes.items():
            obj.hide_render = key not in visible
        bpy.context.view_layer.update()
        pts = [meshes[k].matrix_world @ v.co for k in focus for v in meshes[k].data.vertices]
        axis = Vector(offset).normalized()
        rot = (-axis).to_track_quat("-Z", "Y")
        frame = (rot @ Vector((1,0,0)), rot @ Vector((0,1,0)), axis)
        ranges = [(min(pt.dot(v) for pt in pts), max(pt.dot(v) for pt in pts)) for v in frame]
        target = sum((v*((low+high)*.5) for v,(low,high) in zip(frame, ranges)), Vector())
        # Blender fits orthographic scale to the longest output dimension.
        scale = 1.27 * max((ranges[0][1]-ranges[0][0])*760/670, ranges[1][1]-ranges[1][0])
        camera.ortho_scale = scale
        cam.location = target + axis * (scale*2)
        cam.rotation_euler = rot.to_euler()
        for light, direction, watts, diameter in zip(
            lights, ((.75, -1.8, 1.15),(-.5,-1.2,.38),(-.7,.3,1.25)),
            (160, 67, 65), (.95, .75, .70), strict=True):
            light.location = target + Vector(direction)*scale
            light.rotation_euler = (target-light.location).to_track_quat("-Z","Y").to_euler()
            light.data.energy, light.data.size = watts*scale*scale, diameter*scale
        scene.render.filepath = str(OUT / (name + ".png"))
        bpy.ops.render.render(write_still=True)
        return {"parts":sorted(visible), "direction":list(axis), "frameMeters":scale}

    OUT.mkdir(parents=True, exist_ok=True)
    direction = (.28,-1,.16)
    records = {
        "installed": shoot("installed", RACK, meshes, direction),
        "isolated": shoot("isolated", RACK, RACK, direction),
        "slot": shoot("slot", RACK, set(RACK)-{"B-Board-Tall"}, (-.40,-1,.52))}
    (OUT/"sources.json").write_text(json.dumps({"sourceSHA256":sources, "views":records,
        "renderer":"Blender Cycles CPU with neutral inspection materials"}, indent=2), encoding="utf-8")


def sheet():
    from PIL import Image, ImageDraw, ImageFont
    font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 17)
    bold = ImageFont.truetype("C:/Windows/Fonts/msyhbd.ttc", 24)
    width, height = 407, 462
    result = Image.new("RGB", (3 * width + 32, height + 85), "#202527")
    label = ImageDraw.Draw(result)
    label.text((8, 6), "厨房台下砧板槽　·　模型灰模", font=bold, fill="#eceeea")
    for i, (name, caption) in enumerate(VIEWS):
        x = 8 + (width + 8)*i
        with Image.open(OUT/(name+".png")) as im:
            result.paste(im.convert("RGB").resize((width,height),Image.Resampling.LANCZOS),(x,44))
        label.text((x, height + 51), caption, font=font, fill="#d4d8d6")
    result.save(OUT/"boards.jpg", quality=94, subsampling=0)


if __name__ == "__main__":
    if "--sheet" in sys.argv:
        sheet()
    else:
        render()
