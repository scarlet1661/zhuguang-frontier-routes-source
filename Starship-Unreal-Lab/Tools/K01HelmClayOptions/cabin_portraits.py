"""Render a matched set of views from inside the K-01 pressure hull."""
import argparse
import json
import math
from pathlib import Path
import sys
import bpy
from mathutils import Vector

parser = argparse.ArgumentParser()
parser.add_argument("--out", required=True, type=Path)
parser.add_argument("--shots", nargs="+", required=True)
parser.add_argument("--width", default=1920, type=int)
parser.add_argument("--samples", default=48, type=int)
parser.add_argument("--camera-record",action="store_true",help="Recover calibrated camera records for existing images")
parser.add_argument("--hangar-evening",action="store_true",help="Use the K-01 berth at dusk with its installed cabin lamps")
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
args.out.mkdir(parents=True, exist_ok=True)
scene = bpy.context.scene
if args.hangar_evening:
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    from k01_working_light import set_hangar_evening
    set_hangar_evening()
specs = {
    "doorway": ((600, -3, 225), (834, 0, 131), 78),
    "at-seat": "K01 normal seated view",
    "look-down": "Pilot | original eye looking down",
    "left-hand": "Port | entire working surface and wrist roll",
    "nav-table": ((723,-54,164),(754,-107,117),61),
    "crew-station": ((701,27,192),(807,-99,125),72),
    "seat": ((789,-100,155),(706,0,104),56),
    "seat-aisle": ((601,-109,178),(714,0,111),83),
    "seat-from-console": ((815,104,167),(715,0,107),82),
    "heels": ((755,-4,108),(825,0,48),62),
    "above-port": ((711,-10,166),(747,155,218),78),
    "entry-quarter": ((619,-108,216),(791,23,126),77),
    "port-lining": ((739,0,187),(654,211,179),74),
    "starboard-lining": ((739,0,187),(655,-215,173),74),
    "crown": ((742,0,186),(707,101,240),82),
    "harness": ((773,-70,166),(712,0,123),49),
    "stowage": ((708,112,178),(638,220,159),46),
    "rear-door": ((681,63,183),(430,0,136),66),
    "door-full": ((687,-72,177),(432,0,123),77),
    "threshold": ((652,-34,174),(444,0,52),65),
    "over-shoulder": ((657,-34,210),(835,10,141),81),
    "interphone-headset": ((623,-145,172),(569,-219,155),65),
    "instrument-cradle": ((747,75,151),(824,55,123),63),
    "standby-gauges": ((752,103,158),(798,123,118),46),
    "cradle-loom": ((794,75,121),(859,103,99),40),
    "bridge-hand": ((744,-12,143),(779,-43,103),44),
    "bridge-mount": ((811,-31,104),(846,-65,80),44),
    "bridge-three-quarter": ((761,-53,156),(864,-9,100),66),
    "button-layout": ((714,0,219),(784,0,110),86),
    "button-port": ((717,48,151),(749,79,119.5),52),
    "button-starboard": ((747,-17,141),(786,-44,105),48),
    "bridge-service": ((809,107,124),(867,40,89),66),
    "wing-handover": ((773,40,150),(870,107,107),49),
    "port-working": ((703,14,158),(768,101,112),57),
    "pilot-workspace": ((725,0,187),(839,0,107),102),
    "knee-service": ((798,12,93),(768,70.65,78),53),
    "demist-service": ((833,105,178),(898,108,141),66),
}
def photo_camera(name):
    spec = specs[name]
    if isinstance(spec,str):
        return bpy.data.objects[spec]
    cam = bpy.data.cameras.new(name)
    obj = bpy.data.objects.new(name, cam)
    scene.collection.objects.link(obj)
    obj.location = spec[0]
    obj.rotation_euler = (Vector(spec[1])-obj.location).to_track_quat("-Z", "Y").to_euler()
    cam.sensor_fit = "HORIZONTAL"
    cam.angle = math.radians(spec[2])
    cam.clip_start = .15
    cam.clip_end = 7500
    return obj

prefs=bpy.context.preferences.addons["cycles"].preferences
if any(d.type=="OPTIX" for d in prefs.get_devices_for_type("OPTIX")):
    prefs.compute_device_type="OPTIX"
    for d in prefs.devices: d.use=d.type=="OPTIX"
    scene.cycles.device="GPU"
scene.render.engine="CYCLES"
scene.render.resolution_x=args.width
scene.render.resolution_y=round(args.width*9/16)
scene.render.resolution_percentage=100
scene.cycles.samples=args.samples
scene.cycles.use_denoising=True
scene.render.image_settings.file_format="PNG"
manifest_path=args.out/"cameras.json"
manifest=json.loads(manifest_path.read_text(encoding="utf8")) if manifest_path.is_file() else {}
for name in args.shots:
    cam=photo_camera(name)
    scene.camera=cam
    scene.render.filepath=str((args.out/(name+".png")).resolve())
    bpy.context.view_layer.update()
    if args.camera_record:
        if not Path(scene.render.filepath).is_file():
            raise FileNotFoundError(scene.render.filepath)
    else:
        bpy.ops.render.render(write_still=True)
    manifest[name]={"eye":list(cam.matrix_world.translation),"matrix":[list(r) for r in cam.matrix_world],
                    "horizontalFov":math.degrees(cam.data.angle),"width":args.width,"samples":args.samples}
manifest_path.write_text(json.dumps(manifest,indent=2),encoding="utf8")
