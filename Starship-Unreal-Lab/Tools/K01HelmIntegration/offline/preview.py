"""Render the K-01 offline fitting from the R22 ship-centimetre assembly."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector


HERE = Path(__file__).resolve().parent
LAB = HERE.parents[2]
EVIDENCE = LAB / "Automation/Evidence"
OUT = EVIDENCE / "K01HelmOffline/R23"
FINAL = OUT / "final"
R22 = EVIDENCE / "K01HelmIntegration/craft-r22/assembly.json"
CAMERAS = EVIDENCE / "K01HelmClayOptions/k01-line-cockpit/day/cameras.json"
VIEWS = ("pilot","entry","rack","station","hand","threshold","pull")
A = "R23 instrument | A - split workshop shade"
B = "R23 instrument | B - deep touring shade"


def select_visor(deep):
    for name, hidden in ((A,deep),(B,not deep)):
        group = bpy.data.collections[name]
        group.hide_render = hidden
        group.hide_viewport = hidden
        # The native exporter checks the object flag; it doesn't inherit
        # collection visibility. Keep the inactive pressing out of that path.
        for obj in group.objects:
            obj.hide_render = hidden
            obj.hide_viewport = hidden
    bpy.context.view_layer.update()


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def camera_for(name):
    book = json.loads(CAMERAS.read_bytes())
    cam = bpy.data.cameras.new("R23 review | " + name)
    obj = bpy.data.objects.new(cam.name, cam)
    bpy.context.scene.collection.objects.link(obj)
    cam.sensor_fit = "HORIZONTAL"
    cam.clip_start, cam.clip_end = .12, 9000
    if name in ("pilot","station"):
        record = book["pilot-workspace" if name == "pilot" else "over-shoulder"]
        obj.matrix_world = Matrix(record["matrix"])
        fov = record["horizontalFov"]
    else:
        eye, look, fov = {
            "entry": ((577, 56, 174), (817, 0, 131), 83),
            "threshold": ((470, 44, 167), (809, -8, 140), 92),
            "rack": ((775, 72, 159), (861, 8, 114), 72),
            "pull": ((814,131,150), (859,84,117), 56),
            "hand": ((726,-9,167), (780,-96,122), 75),
        }[name]
        obj.location = eye
        obj.rotation_euler = (Vector(look) - obj.location).to_track_quat("-Z", "Y").to_euler()
    cam.angle = math.radians(fov)
    return obj


def render_setup():
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    if any(device.type == "OPTIX" for device in prefs.get_devices_for_type("OPTIX")):
        prefs.compute_device_type = "OPTIX"
        for device in prefs.devices:
            device.use = device.type == "OPTIX"
        scene.cycles.device = "GPU"
    else:
        scene.cycles.device = "CPU"
    scene.cycles.samples = 48
    scene.cycles.use_denoising = True
    scene.render.use_border = False
    scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    return scene


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["baseline", "build", "render"])
    parser.add_argument("views", nargs="*", metavar="VIEW")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    OUT.mkdir(parents=True, exist_ok=True)
    source = Path(bpy.data.filepath)
    FINAL.mkdir(parents=True,exist_ok=True)
    candidate = FINAL / "K01-R23.blend"
    if args.action != "render":
        source_record = json.loads(R22.read_bytes())
        if source.resolve() != Path(source_record["source"]).resolve() or digest(source) != source_record["sha256"]:
            raise ValueError("Expected the exact R22 editable flight deck")
    elif source.resolve() != candidate.resolve():
        raise ValueError("Render must reopen the saved candidate")
    unbound = [im.name for im in bpy.data.images if im.source == "FILE" and im.users and not im.packed_file
               and not Path(bpy.path.abspath(im.filepath)).is_file()]
    if unbound:
        raise ValueError(("Missing source images", unbound))
    scene = render_setup()
    if args.action == "build":
        sys.path.insert(0, str(HERE))
        import center_carrier
        import wing_service
        import seat_shell
        center_carrier.build()
        wing_service.build()
        seat_shell.build()
        bpy.context.view_layer.update()
        for name in VIEWS:
            camera_for(name)
        scene.camera = bpy.data.objects["R23 review | pilot"]
        # The source contains both pressings. A opens by default, only one is displayed at a time.
        select_visor(False)
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(candidate), compress=True)
    destination = OUT if args.action == "baseline" else FINAL / "renders"
    destination.mkdir(exist_ok=True)
    if args.action == "render" and args.views:
        path = destination / "frames.json"
        source_hash = digest(source)
        previous = json.loads(path.read_bytes()) if path.exists() else {"modelSHA256":source_hash,"frames":{}}
        if previous["modelSHA256"] != source_hash:
            raise ValueError("Preview directory contains another model revision")
    for shot in args.views:
        name = shot.removeprefix("B-")
        if name not in VIEWS:
            raise ValueError(("Unknown camera",name))
        if args.action != "baseline":
            select_visor(name != shot)
        scene.camera = bpy.data.objects.get("R23 review | "+name) or camera_for(name)
        prefix = "R22-" if args.action == "baseline" else ""
        scene.render.filepath = str(destination / (prefix + shot + ".png"))
        bpy.ops.render.render(write_still=True)
    if args.action == "render" and args.views:
        previous["frames"].update({shot: digest(destination / (shot+".png")) for shot in args.views})
        path.write_text(json.dumps(previous,indent=2),encoding="utf8")


if __name__ == "__main__":
    main()
