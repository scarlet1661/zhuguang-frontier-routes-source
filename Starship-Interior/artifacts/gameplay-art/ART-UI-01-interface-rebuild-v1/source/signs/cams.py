# MAIN-132 art (Claude): the fixed evidence cameras (same numbers as render_set.py) for scripts that need them.
import bpy, math
from mathutils import Vector
E = 1.65
CAMS = {
    "SVC_eye_5m": ((0, -2.16, E), (0, -7.17, 2.30)),
    "SVC_eye_3m": ((0, -4.16, E), (0, -7.17, 2.45)),
    "SVC_back": ((0.25, -8.70, E), (0, -7.40, 2.55)),
    "PWR_eye_2m": ((0, -7.46, E), (0, -9.47, 1.24)),
    "PWR_eye_1m": ((-0.30, -8.46, E), (-0.43, -9.47, 1.20)),
    "CARGO_eye_5m": ((0, 3.14, E), (0, -1.86, 2.35)),
    "CARGO_eye_3m": ((0, 1.14, E), (0, -1.86, 2.50)),
    "CARGO_near_1.5m": ((0, -0.36, E), (0, -1.86, 2.58)),
    "CARGO_back_3m": ((0, -4.86, E), (0, -1.90, 2.45)),
    "PILOT_phase6_est": ((0, 5.40, E), (0, 6.83, 1.45)),
    "PILOT_eye_2m": ((0.30, 4.80, E), (0, 6.83, 1.20)),
    "PILOT_oblique": ((0.75, 6.05, 1.35), (0, 6.83, 1.20)),
    "ACC_7": ((-1.40, 2.84, E), (-3.10, 2.84, 1.96)),
    "ACC_24": ((-1.40, 1.241, E), (-3.10, 1.241, 1.96)),
    "ACC_40": ((-1.40, -0.357, E), (-3.10, -0.357, 1.96)),
    "ACC_72": ((-1.40, -3.558, E), (-3.10, -3.558, 1.96)),
    "ACC_104": ((-1.40, -6.758, E), (-3.10, -6.758, 1.96)),
    "ACC_120": ((-0.60, -8.355, E), (-3.10, -8.355, 1.96)),
    "SVC_left_wall": ((0.30, -8.67, 1.55), (-1.95, -8.67, 1.35)),
    "SVC_right_wall": ((-0.30, -8.65, 1.55), (1.95, -8.65, 1.35)),
    "AIRLOCK_outside": ((7.20, 1.10, 2.10), (4.00, 0.0, 2.45)),
    "FLIGHT_door": ((-0.55, 1.20, E), (-1.40, 4.06, 1.98)),    "CU_filterA": ((-1.30, -8.40, 1.75), (-2.00, -8.40, 1.62)),
    "CU_cartridge": ((-1.15, -8.66, 1.20), (-1.86, -8.66, 1.07)),
    "CU_airlock": ((5.20, 0.35, 2.30), (4.02, 0.0, 2.50)),
    "CU_acc72": ((-2.10, -3.40, 1.75), (-3.10, -3.55, 1.90)),    "SEATED_ue": ((0, 7.25, 1.87), (0, 10.0, 1.87)),
    "SEATED_view": ((0, 7.25, 1.87), (0, 9.6, 1.30)),             # same eye, looking down at the consoles (HUD mockup background)               # WayfarerCharacter::ToggleSeat eye, yaw 0
}
import json as _json, os as _os
_x = _os.path.join(_os.environ["UI01_V132"], "work", "extra-cams.json")      # ART-UI-01 b3: cameras read from the v132 work folder
if _os.path.exists(_x): CAMS.update({k: tuple(tuple(p) for p in v) for k, v in _json.load(open(_x, encoding="utf-8")).items()})   # auto cameras (wave 3)
def ensure(scn):
    for k, (loc, tgt) in CAMS.items():
        if "CAM_" + k in bpy.data.objects: continue
        cd = bpy.data.cameras.new("CAM_" + k); cd.sensor_fit = "HORIZONTAL"; cd.angle = math.radians(76); cd.clip_start = .02
        ob = bpy.data.objects.new("CAM_" + k, cd); scn.collection.objects.link(ob)
        ob.location = Vector(loc); ob.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
