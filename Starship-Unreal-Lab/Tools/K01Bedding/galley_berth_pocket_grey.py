"""Neutral CPU renders of the C-pocket authoring meshes and neighboring K-01 parts."""
import hashlib
import json
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[2]
STUDY = LAB / "Automation/Evidence/K01BeddingStudy"
GALLEY = LAB / "Automation/Evidence/K01GalleySinkStudy/lower-cabinets"
WORK = STUDY / "galley-berth-pocket-c"
FITTED = "--fitted" in sys.argv
if FITTED:
    WORK = WORK / "fitted"
MODEL = WORK / "model/K01-Galley-Berth-Pocket-C.blend"
OUT = WORK / "grey"


def render():
    import bpy
    from mathutils import Matrix, Vector

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 16
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = 840, 640
    scene.render.resolution_percentage = 100
    world = bpy.data.worlds.new("Soft neutral background")
    world.use_nodes = True
    scene.world = world
    background = world.node_tree.nodes.get("Background")
    if not background:
        background = world.node_tree.nodes.new("ShaderNodeBackground")
        output = next(n for n in world.node_tree.nodes if n.type == "OUTPUT_WORLD")
        world.node_tree.links.new(background.outputs[0], output.inputs[0])
    background.inputs[0].default_value = (.13, .13, .13, 1)
    background.inputs[1].default_value = .65
    camera = bpy.data.cameras.new("Component camera")
    camera.type, camera.clip_start = "ORTHO", .002
    cam = bpy.data.objects.new("Inspection camera", camera)
    scene.collection.objects.link(cam)
    scene.camera = cam

    shades = {}
    sources = {}
    meshes = {}

    def neutral(value):
        if value not in shades:
            material = bpy.data.materials.new("Neutral gray " + str(value))
            material.use_nodes = True
            shader = material.node_tree.nodes.get("Principled BSDF")
            shader.inputs["Base Color"].default_value = (value, value, value, 1)
            shader.inputs["Roughness"].default_value = .65
            shades[value] = material
        return shades[value]

    def append(file, names, default, slot_values=None):
        sources[str(file.relative_to(LAB))] = hashlib.sha256(file.read_bytes()).hexdigest()
        with bpy.data.libraries.load(str(file), link=False) as (source, dest):
            assert set(names) <= set(source.objects), (file, names, source.objects)
            dest.objects = list(names)
        for name, obj in zip(names, dest.objects, strict=True):
            assert name not in meshes
            scene.collection.objects.link(obj)
            obj.matrix_world = Matrix.Scale(.01, 4) @ obj.matrix_world
            obj.hide_render = True
            if not obj.material_slots:
                obj.data.materials.append(neutral(default))
            for slot in obj.material_slots:
                original = slot.material.name.split(".")[0] if slot.material else ""
                slot.link = "OBJECT"
                slot.material = neutral((slot_values or {}).get(original, default))
            meshes[name] = obj

    proposals = ["C-Pocket", "C-Book", "C-Splash", "C-Foot"]
    append(MODEL, ["part_00199"], .18)
    for key, shade in zip(proposals, (.36, .14, .38, .32), strict=True):
        slots = {"mat_0000": .10, "mat_0002": .45}
        if FITTED and key == "C-Pocket":
            slots.update({"mat_0233": .22, "mat_0130": .41})
        append(MODEL, [key], shade, slots)
    extra = set(json.loads((WORK/"model/geometry.json").read_bytes())["components"]) - set(proposals)
    for key in sorted(extra):
        append(MODEL, [key], .25)
    append(next((GALLEY/"unified-worktop").glob("*.blend")), ["part_00167"], .23)
    append(next((GALLEY/"inset-a/narrow-reveal").glob("*.blend")),
           ["part_00169", "part_00171"], .16)
    append(next((STUDY/"underbunk-fronts/sliding-e").glob("*.blend")),
           ["part_00146"], .16)
    append(next((STUDY/"turned-back-b/mattress-and-deck-r1").glob("*.blend")),
           ["part_00147"], .23)
    # The end plates touch two different bulkheads. Import their actual adjacent
    # skin and floor so that the closeups also show the installation interface.
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from berth_fold_clearance import raw_fbx
    addon = next(Path(bpy.app.binary_path).parent.glob("*/scripts/addons_core/io_scene_fbx/fbx2json.py"))
    sys.path.insert(0, str(addon.parent))
    manifest = json.loads((LAB / "SourceData/import-manifest.json").read_bytes())
    neighbors = {"part_00738", "part_01003", "part_02247", "part_02302", "part_02419"}
    if FITTED:
        neighbors.update({"part_02288","part_02304"})
    rows = {p["id"]:p for p in manifest["parts"] if p["id"] in neighbors}
    assert neighbors == rows.keys()
    for fb in {p["fbx"] for p in rows.values()}:
        path = LAB/"SourceData/FBX"/fb
        sources[str(path.relative_to(LAB))] = hashlib.sha256(path.read_bytes()).hexdigest()
        for key, (vertices, faces) in raw_fbx(path, rows):
            data = bpy.data.meshes.new(key + " source")
            data.from_pydata([(x/100,-y/100,z/100) for x,y,z in vertices], [], [list(f) for f in faces])
            data.update()
            obj = bpy.data.objects.new(key + " neighboring structure", data)
            scene.collection.objects.link(obj)
            data.materials.append(neutral(.12 if key == "part_02419" else .18))
            meshes[key] = obj
    bpy.context.view_layer.update()
    lights = []
    for label in ("Upper left", "Open side", "Rim"):
        lamp = bpy.data.lights.new(label, "AREA")
        lamp.shape = "DISK"
        light = bpy.data.objects.new(label, lamp)
        scene.collection.objects.link(light)
        lights.append(light)
    records = {}
    OUT.mkdir(parents=True, exist_ok=True)

    def shoot(name, focus, visible, direction, margin):
        for key, obj in meshes.items():
            obj.hide_render = key not in visible
        points = [meshes[key].matrix_world @ vertex.co for key in focus
                  for vertex in meshes[key].data.vertices]
        low = Vector([min(p[i] for p in points) for i in range(3)])
        high = Vector([max(p[i] for p in points) for i in range(3)])
        target = (low + high) / 2
        axis = Vector(direction).normalized()
        rotation = (-axis).to_track_quat("-Z", "Y")
        right = rotation @ Vector((1,0,0))
        up = rotation @ Vector((0,1,0))
        u = [pt.dot(right) for pt in points]
        v = [pt.dot(up) for pt in points]
        target += right * ((max(u)+min(u))/2 - target.dot(right))
        target += up * ((max(v)+min(v))/2 - target.dot(up))
        width = margin * max(max(u)-min(u), (max(v)-min(v)) * 840/640)
        camera.ortho_scale = width
        cam.location = target + axis * max(1.2, 2.5*width)
        cam.rotation_euler = rotation.to_euler()
        for light, offset, watts, radius in zip(
            lights, ((-1.0,-1.8,2.0),(1.3,-.9,.65),(.5,.3,1.7)),
            (145., 45., 30.), (1.0,.85,.62), strict=True):
            light.location = target + Vector(offset) * width
            light.rotation_euler = (target-light.location).to_track_quat("-Z","Y").to_euler()
            light.data.energy, light.data.size = watts*width**2, radius*width
        scene.render.filepath = str(OUT / (name+".png"))
        bpy.ops.render.render(write_still=True)
        records[name] = {"visible": sorted(visible), "direction": list(axis), "frameWidthM": width}

    all_parts = set(meshes)
    pocket = ["C-Pocket","C-Book"]
    direction = (-.13,-1,.24)
    mounted = pocket + sorted(extra)
    margin = 1.22 if FITTED else 1.60
    shoot("pocket-in-place", mounted, all_parts, direction, margin)
    shoot("pocket-isolated", mounted, mounted, direction, margin)
    if FITTED:
        # Frame the actual ledger and lip in close-up; the outer case is much taller.
        shoot("pocket-empty", ["C-Book"], set(mounted) - {"C-Book"}, (.42,-1,.62), 1.95)
    else:
        shoot("pocket-empty", ["C-Pocket"], ["C-Pocket"], (.65,-1,.43), 1.24)
    shoot("splash-in-place", ["C-Splash"], all_parts, (.95,-1,.50), 1.60)
    shoot("foot-in-place", ["C-Foot"], all_parts, (-1.0,-1.25,.38), 2.55)
    (OUT/"clay-sources.json").write_text(json.dumps(
        {"renderer":"Blender Cycles CPU, neutral material overrides, selected adjoining parts",
         "sourceSHA256":sources, "views":records},indent=2)+"\n",encoding="utf-8")


def sheet():
    from PIL import Image, ImageDraw, ImageFont
    title = ImageFont.truetype("C:/Windows/Fonts/msyhbd.ttc", 26)
    caption = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 18)
    groups = [
        ("pocket-views", "床头浅龛", [
            ("pocket-in-place","装配近景 · 舱壁与地脚" if FITTED else "装配近景"), ("pocket-isolated","同机位单件 · 日志在位"),
            ("pocket-empty","斜侧视图 · 移开日志看内深和挡沿")]),
        ("ends", "两端收边", [
            ("splash-in-place","厨房左端 · 挡水边与台面"), ("foot-in-place","床脚 · 低护板与舱壁")])]
    for filename, subject, cells in groups:
        cell_w, cell_h = 480, 366
        canvas = Image.new("RGB",(len(cells)*cell_w + (len(cells)+1)*12, 464),"#202426")
        draw = ImageDraw.Draw(canvas)
        draw.text((12,9),subject + "　·　模型灰模", font=title, fill="#ebedeb")
        for i,(key,label) in enumerate(cells):
            with Image.open(OUT/(key+".png")) as original:
                image = original.convert("RGB").resize((cell_w,cell_h),Image.Resampling.LANCZOS)
            x = 12+i*(cell_w+12)
            canvas.paste(image, (x,52))
            draw.text((x,427),label,font=caption,fill="#d5d8d6")
        canvas.save(OUT/(filename+".jpg"),quality=93)


if __name__=="__main__":
    if "--sheet" in sys.argv:
        sheet()
    else:
        render()
