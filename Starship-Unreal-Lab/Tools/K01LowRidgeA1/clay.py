"""Studio review of A1 from fixed physical cameras. Run in Blender background mode."""
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector


LAB = Path(__file__).resolve().parents[2]
OUT = LAB / "Automation/Evidence/K01LowRidgeA1"
FBX = OUT / "model/fbx/part_02484.fbx"
BASE = LAB / "Automation/Evidence/K01FacetedShell828/stern-r1/fbx/part_02484.fbx"
sys.path.insert(0, str(LAB / "Tools/K01FacetedShell828"))
from review_model import fbx, load, tri_data


def mesh_object(key, part, origin, palette):
    faces, corners = tri_data(part)
    positions = part["V"] + np.asarray(origin) * [.01, -.01, .01]
    mesh = bpy.data.meshes.new(key)
    mesh.from_pydata(positions, [], faces)
    mesh.update()
    slots = np.repeat(part["mat"], part["sizes"]-2)
    for sl in part["slots"]:
        if sl in {"mat_k01stern", "mat_0237", "mat_0238", "mat_0240"}:
            tone = 0
        elif "Shoulder" in key or key in {"part_02487", "part_02488", "part_02478", "part_02479"}:
            tone = 1
        elif key == "part_02484" or sl == "mat_0239":
            tone = 3
        else:
            tone = 2
        mesh.materials.append(palette[tone])
    mesh.polygons.foreach_set("material_index", slots.astype("int32"))
    if part["N"] is not None:
        mesh.polygons.foreach_set("use_smooth", np.ones(len(faces), dtype=bool))
        mesh.normals_split_custom_set(part["N"][corners].reshape(-1, 3).tolist())
    ob = bpy.data.objects.new(key, mesh)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def setup(path):
    sys.argv.append("--stern-r1")
    rows, parts, *_ = load()
    batches = defaultdict(set)
    prefixes = ("Kestrel/ExteriorP2/", "Kestrel/LandingMechanisms/",
                "Kestrel/BoardingPressureDoor/", "Kestrel/HullArmor/",
                "Kestrel/ShipBoarding/", "Kestrel/DrivesP4a/")
    for key, row in rows.items():
        if key not in parts and row["kind"] == "visual" and row["sourcePath"].startswith(prefixes):
            batches[row["fbx"]].add(key)
    for batch, keys in batches.items():
        parts.update(fbx.batch_models(LAB/"SourceData/FBX"/batch, keys))
    for p in (LAB/"Tools/K01ShoulderD2/geometry/r2/fbx").glob("*.fbx"):
        parts.update(fbx.batch_models(p, {p.stem}))
    if path == BASE:
        parts.update(fbx.batch_models(path, {"part_02484"}))
    else:
        for replacement in sorted(path.parent.glob("*.fbx")):
            parts.update(fbx.batch_models(replacement, {replacement.stem}))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    palette = []
    for value in (.105, .30, .36, .48):
        m = bpy.data.materials.new("Neutral mould " + str(value))
        m.use_nodes = True
        bs = m.node_tree.nodes["Principled BSDF"]
        bs.inputs["Base Color"].default_value = (value, value, value, 1)
        bs.inputs["Roughness"].default_value = .58
        palette.append(m)
    for key, part in parts.items():
        mesh_object(key, part, rows[key]["origin"], palette)
    scene.world = bpy.data.worlds.new("Studio environment")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (.11,.13,.15,1)
    bg.inputs["Strength"].default_value = .62
    for pos, power, size in (((-11,3,19),9300,10), ((3,-13,10),4200,9), ((16,6,12),3400,7)):
        lamp = bpy.data.lights.new("Softbox", "AREA")
        lamp.energy, lamp.size = power, size
        ob = bpy.data.objects.new("Softbox",lamp)
        scene.collection.objects.link(ob)
        ob.location = pos
        ob.rotation_euler = (Vector((0,0,1.9))-ob.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 9
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = 1200, 780
    scene.render.resolution_percentage = 100
    camera = bpy.data.objects.new("Review camera", bpy.data.cameras.new("Review optics"))
    camera.data.sensor_fit = "HORIZONTAL"
    scene.collection.objects.link(camera)
    scene.camera = camera
    return scene, camera


def render():
    if "--before" in sys.argv:
        variant, path = "before", BASE
    elif "--" in sys.argv and len(sys.argv)>sys.argv.index("--")+1:
        revision = sys.argv[sys.argv.index("--")+1].removeprefix("--")
        variant, path = "after-"+revision, OUT/("model-"+revision)/"fbx/part_02484.fbx"
    else:
        variant, path = "after", FBX
    scene, cam = setup(path)
    # Source cameras are the ordinary Shipping view transforms, in UE centimetres.
    views = {
        "side": ((1266.193,2310.751,515.188), (-8.435337,-120.825222), 76),
        "stern": ((-3000,2100,1000), (-13.810273,-35.246130), 64),
        "top": ((-80,0,3800), (-90,0), None),
    }
    folder = OUT/"clay"/variant
    folder.mkdir(exist_ok=True, parents=True)
    record = {"fbx":str(path), "sha256":hashlib.sha256(path.read_bytes()).hexdigest(), "cameras":{}}
    for name, (eye, angles, fov) in views.items():
        cam.location = np.asarray(eye)*[.01,-.01,.01]
        if fov:
            scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
            cam.data.type = "PERSP"
            cam.data.angle = np.deg2rad(fov)
            pitch, yaw = np.deg2rad(angles)
            direction = Vector((np.cos(pitch)*np.cos(yaw), -np.cos(pitch)*np.sin(yaw), np.sin(pitch)))
            cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        else:
            scene.render.resolution_x, scene.render.resolution_y = 1200, 780
            cam.data.type = "ORTHO"
            cam.data.ortho_scale = 27.8
            cam.rotation_euler = (0,0,0)
        record["cameras"][name] = {"eyeUEcm":eye,"pitchYaw":angles,"horizontalFovDegrees":fov,
                                   "orthographicWidthMetres":None if fov else cam.data.ortho_scale}
        scene.render.filepath = str(folder/(name+".png"))
        bpy.ops.render.render(write_still=True)
    (folder/"cameras.json").write_text(json.dumps(record, indent=2),encoding="utf8")


if __name__ == "__main__":
    render()
