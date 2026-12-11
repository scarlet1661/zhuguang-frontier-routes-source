"""Author grey previews: the baseline as it is ("before"), with this package's libraries ("after"), and with both side hatches hung open ("open").

blender <baseline .blend> --background --python alcove_photo.py -- <package dir> <width> <height> <samples> [view,view...|all] [before,after,open]
(the baseline is read, never saved)

Every surface carries one grey, except that factory lamp faces (baseline materials with emission) and this package's
diffusers are shown as a dim self-lit white so that the lit opening can be told from its surround. Retired factory
parts and keep-out boxes are left out. Cameras are in cameras.json; those marked "client" repeat the eye, direction and
field of view of the flange67 and strip65 client photos, the others are author close-ups. Lights are the author's. Nothing here
says how the client will shade or light it. Images go to renders/clay/<view>-<mode>.png with renders/clay/frames.json.
"""
import hashlib
import json
import math
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import bpy
from mathutils import Vector


def digest(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def emits(mat):
    if not mat or not mat.node_tree:
        return False
    for node in mat.node_tree.nodes:
        if node.type == "BSDF_PRINCIPLED" and node.inputs["Emission Strength"].default_value > 0 and max(node.inputs["Emission Color"].default_value[:3]) > 0:
            return True
    return False


def main():
    rest = sys.argv[sys.argv.index("--") + 1:]
    package, width, height, samples = Path(rest[0]).resolve(), int(rest[1]), int(rest[2]), int(rest[3])
    only = set(rest[4].split(",")) if len(rest) > 4 and rest[4] != "all" else None
    modes = ["before", "after"] if len(rest) < 6 else rest[5].split(",")
    source = Path(bpy.data.filepath)
    base = json.loads(source.with_name("changes.json").read_bytes())
    views = json.loads((package / "cameras.json").read_text(encoding="utf8"))["frames"]
    change_files = sorted(package.glob("changes-*.json"))
    out = package / "renders/clay"
    out.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    retire = set(base["retire"])
    for obj in list(bpy.data.objects):
        if obj.type != "MESH" or obj.name.startswith("keep-out") or obj.name.split(" | ")[0] in retire:
            bpy.data.objects.remove(obj, do_unlink=True)
    clay = bpy.data.materials.new("author clay")
    clay.use_nodes = True
    shader = clay.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = (0.42, 0.42, 0.42, 1)
    shader.inputs["Roughness"].default_value = 0.7
    glow = bpy.data.materials.new("author lamp face")
    glow.use_nodes = True
    shader = glow.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = (0.8, 0.8, 0.8, 1)
    shader.inputs["Emission Color"].default_value = (1, 1, 1, 1)
    shader.inputs["Emission Strength"].default_value = 1.6

    def dress(objects):
        for obj in objects:
            obj.hide_render = False
            for slot in obj.material_slots:
                lit = emits(slot.material) or (slot.material and slot.material.name.startswith("Frost"))
                slot.material = glow if lit and not obj.name.startswith("text_") else clay

    dress([o for o in bpy.data.objects if o.type == "MESH"])
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.seed = 7
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = width, height, 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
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
    frames_path = out / "frames.json"
    record = json.loads(frames_path.read_text(encoding="utf8")) if frames_path.exists() else dict(frames={})
    record.update(renderer=f"author offline preview: Blender Cycles, CPU, denoised, one grey for every surface, lamp faces and diffusers self-lit white, author lights",
                  baseline=source.name, baselineSHA256=digest(source), libraries={p.name: json.loads(p.read_text(encoding="utf8"))["librarySHA256"] for p in change_files})

    def shoot(mode):
        for name, view in views.items():
            if only and name not in only:
                continue
            eye = Vector((view["eye"][0], -view["eye"][1], view["eye"][2]))
            if "aim" in view:
                aim = Vector((view["aim"][0], -view["aim"][1], view["aim"][2]))
            else:
                p, y = math.radians(view["pitch"]), math.radians(view["yaw"])
                aim = eye + 100 * Vector((math.cos(p) * math.cos(y), -math.cos(p) * math.sin(y), math.sin(p)))
            cam.angle = math.radians(view["fov"])
            node.location = eye
            node.rotation_euler = (aim - eye).to_track_quat("-Z", "Y").to_euler()
            world.node_tree.nodes["Background"].inputs["Strength"].default_value = view.get("sky", 0.25)
            holders = []
            for k, spec in enumerate(view["lamps"]):
                lamp = bpy.data.lights.new(f"author lamp {k}", "AREA")
                lamp.shape, lamp.size = "SQUARE", spec["size"]
                lamp.energy = spec["watts"] * 1.0e4               # centimetres read as metres
                holder = bpy.data.objects.new(lamp.name, lamp)
                at = Vector((spec["at"][0], -spec["at"][1], spec["at"][2]))
                to = Vector((spec["to"][0], -spec["to"][1], spec["to"][2]))
                holder.location = at
                holder.rotation_euler = (to - at).to_track_quat("-Z", "Y").to_euler()
                scene.collection.objects.link(holder)
                holders.append(holder)
            path = out / f"{name}-{mode}.png"
            scene.render.filepath = str(path)
            bpy.ops.render.render(write_still=True)
            for holder in holders:
                data = holder.data
                bpy.data.objects.remove(holder, do_unlink=True)
                bpy.data.lights.remove(data)
            record["frames"][path.name] = dict(sha256=digest(path), view=name, mode=mode, camera="client camera " + view["client"] if view.get("client") else "author close-up",
                                               eye=view["eye"], fov=view["fov"], **{k: view[k] for k in ("aim", "pitch", "yaw") if k in view}, lamps=view["lamps"], sky=view.get("sky", 0.25),
                                               size=[width, height], samples=samples)
            print("FRAME", path.name, flush=True)

    for light in [o for o in bpy.data.objects if o.type != "MESH" and o is not node]:
        bpy.data.objects.remove(light, do_unlink=True)
    if "before" in modes:
        shoot("before")
    if "after" in modes or "open" in modes:
        loaded = []
        for path in change_files:
            changes = json.loads(path.read_text(encoding="utf8"))
            for row in changes["delete"]:
                bpy.data.objects.remove(bpy.data.objects[row["object"]], do_unlink=True)
            with bpy.data.libraries.load(str(path.parent / changes["library"]), link=False) as (src, dst):
                dst.objects = list(src.objects)
            for obj in dst.objects:
                scene.collection.objects.link(obj)
            dress(dst.objects)
            loaded.append(changes)
        if "after" in modes:
            shoot("after")
        if "open" in modes:
            # both side hatches hung open: everything that swings is turned about its hinge line, what must come off first is left out
            for changes in loaded:
                for row in changes["changes"]:
                    obj = bpy.data.objects[row["object"]]
                    if row.get("removeBeforeOpening"):
                        bpy.data.objects.remove(obj, do_unlink=True)
                    elif "hinge" in row:
                        (ax, ay, az), t = row["hinge"]["axisPoint"], math.radians(row["hinge"]["openDeg"])
                        for v in obj.data.vertices:
                            y, z = -v.co.y - ay, v.co.z - az
                            v.co.y, v.co.z = -(ay + y * math.cos(t) - z * math.sin(t)), az + y * math.sin(t) + z * math.cos(t)
                        obj.data.update()
            shoot("open")
    frames_path.write_text(json.dumps(record, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    assert digest(source) == record["baselineSHA256"], "baseline changed"
    print("PHOTO", len(record["frames"]), "frames")


if __name__ == "__main__":
    main()
