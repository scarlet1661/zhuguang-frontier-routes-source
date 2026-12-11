"""One author CPU preview per run of the bedhead book cradle, with the old books ("before") or the H23 library ("after").

blender <baseline .blend> --python reading_photo.py -- <package dir> <cameras.json> <out dir> <width> <height> <samples> <before|after> <clay|colour> <frame>

The baseline is read, never saved. The tray, recess and upholstered back are not in the .blend as meshes; flat
stand-ins are built from the sizes in Tools/K01Bedding/reading_zone_b_niche.py so that the books do not float.
Colours are flat author colours by finish name, not the client's materials. Lamps are author lights.
"""
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import bpy
import numpy as np
from mathutils import Vector

COLOUR = {"mat_0012": (0.17, 0.10, 0.055), "graphite": (0.035, 0.055, 0.085), "Canvas1036": (0.66, 0.61, 0.50), "Anodic1036": (0.06, 0.062, 0.066),
          "Ivory1036": (0.74, 0.72, 0.64), "Satin1033": (0.42, 0.43, 0.44), "Tread1037": (0.025, 0.027, 0.03), None: (0.45, 0.45, 0.45)}
STAND_IN = {"tray in the recess": ((282.9, -305.7, 103.2), (372.8, -284.4, 105.2)), "tray nose": ((287.0, -284.4, 103.83), (349.0, -264.6, 105.2)),
            "recess back": ((282.9, -306.4, 103.2), (372.8, -305.92, 133.8)), "recess roof": ((282.9, -305.92, 133.8), (372.8, -284.4, 134.3)),
            "recess end, aft": ((282.4, -305.92, 103.2), (282.9, -284.4, 133.8)), "recess end, forward": ((372.8, -305.92, 103.2), (373.3, -284.4, 133.8)),
            "back, above": ((240.0, -287.5, 133.8), (378.4, -284.4, 142.0)), "back, below": ((240.0, -287.5, 89.0), (378.4, -284.4, 103.2)),
            "back, aft": ((240.0, -287.5, 103.2), (282.9, -284.4, 133.8)), "back, forward": ((372.8, -287.5, 103.2), (378.4, -284.4, 133.8))}


def digest(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def flat(name, colour, rough=0.6):
    mat = bpy.data.materials.new("preview " + name)
    mat.use_nodes = True
    shader = mat.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = (*colour, 1)
    shader.inputs["Roughness"].default_value = rough
    return mat


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    package, cameras, out = Path(args[0]).resolve(), json.loads(Path(args[1]).read_text(encoding="utf8")), Path(args[2])
    width, height, samples, mode, look, frame = int(args[3]), int(args[4]), int(args[5]), args[6], args[7], args[8]
    source = Path(bpy.data.filepath)
    changes = json.loads((package / "changes-h23-reading.json").read_text(encoding="utf8"))
    scene = bpy.context.scene
    lo, hi = np.array([230.0, -312.0, 85.0]), np.array([385.0, -180.0, 150.0])
    gone = {d["object"] for d in changes["delete"]} if mode == "after" else set()
    for obj in list(bpy.data.objects):
        keep = obj.type == "MESH" and not obj.name.startswith("keep-out") and obj.name not in gone and len(obj.data.vertices)
        if keep:
            m = np.array(obj.matrix_world)
            v = (np.array([tuple(p.co) for p in obj.data.vertices]) @ m[:3, :3].T + m[:3, 3]) * [1, -1, 1]
            keep = not ((v.max(0) < lo).any() or (v.min(0) > hi).any() or (v.max(0) - v.min(0)).max() > 150)
        if not keep:
            bpy.data.objects.remove(obj, do_unlink=True)
    if mode == "after":
        with bpy.data.libraries.load(str(package / changes["library"]), link=False) as (src, dst):
            dst.objects = list(src.objects)
        for obj in dst.objects:
            scene.collection.objects.link(obj)
    cache = {}
    for obj in scene.objects:
        if obj.type != "MESH":
            continue
        for slot in obj.material_slots:
            name = slot.material.name.split(".")[0] if slot.material else None
            key = name if look == "colour" and name in COLOUR else None
            if look == "clay":
                key = "clay"
            if key not in cache:
                cache[key] = flat(str(key), (0.62, 0.62, 0.62) if key == "clay" else COLOUR[key])
            slot.material = cache[key]
    shell = flat("stand-in", (0.62, 0.62, 0.62) if look == "clay" else (0.70, 0.71, 0.70))
    pad = flat("stand-in back", (0.62, 0.62, 0.62) if look == "clay" else (0.25, 0.27, 0.19), 0.9)
    for name, (a, b) in STAND_IN.items():
        verts = [(x, -y, z) for z in (a[2], b[2]) for x, y in ((a[0], a[1]), (b[0], a[1]), (b[0], b[1]), (a[0], b[1]))]
        mesh = bpy.data.meshes.new("stand-in " + name)
        mesh.from_pydata(verts, [], [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
        mesh.materials.append(pad if name.startswith("back,") else shell)
        scene.collection.objects.link(bpy.data.objects.new("stand-in | " + name, mesh))
    view = cameras["frames"][frame]
    cam = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    scene.collection.objects.link(cam)
    eye, aim = Vector((view["eye"][0], -view["eye"][1], view["eye"][2])), Vector((view["aim"][0], -view["aim"][1], view["aim"][2]))
    cam.location = eye
    cam.rotation_euler = (aim - eye).to_track_quat("-Z", "Y").to_euler()
    cam.data.sensor_fit, cam.data.angle = "HORIZONTAL", np.radians(view["fov"])
    cam.data.clip_start, cam.data.clip_end = 1.0, 2000.0
    scene.camera = cam
    for i, lamp in enumerate(view["lamps"]):
        light = bpy.data.objects.new(f"lamp {i}", bpy.data.lights.new(f"lamp {i}", "AREA"))
        scene.collection.objects.link(light)
        at, to = Vector((lamp["at"][0], -lamp["at"][1], lamp["at"][2])), Vector((lamp["to"][0], -lamp["to"][1], lamp["to"][2]))
        light.location = at
        light.rotation_euler = (to - at).to_track_quat("-Z", "Y").to_euler()
        light.data.energy, light.data.size = lamp["watts"] * 10000.0, lamp["size"]
    world = bpy.data.worlds.new("sky")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (view["sky"],) * 3 + (1,)
    scene.world = world
    scene.unit_settings.scale_length = 0.01
    scene.render.engine = "CYCLES"
    scene.cycles.device, scene.cycles.samples, scene.cycles.use_denoising = "CPU", samples, False
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = width, height, 100
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "Standard"
    folder = out / f"{mode}-{look}"
    folder.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(folder / f"{frame}.png")
    bpy.ops.render.render(write_still=True)
    note = dict(frame=frame, mode=mode, look=look, camera=view, engine="Cycles CPU, %d samples, no denoiser" % samples, baseline=source.name, baselineSHA256=digest(source),
                library=changes["library"] if mode == "after" else None, librarySHA256=digest(package / changes["library"]) if mode == "after" else None,
                standIns=sorted(STAND_IN), standInNote="tray, recess and upholstered back are flat boxes from Tools/K01Bedding/reading_zone_b_niche.py sizes; the real back is a shaped cushion",
                colours="flat author colours by finish name" if look == "colour" else "one grey", notAClientPicture=True)
    (folder / f"{frame}.json").write_text(json.dumps(note, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    print("PHOTO", folder / f"{frame}.png")


if __name__ == "__main__":
    main()