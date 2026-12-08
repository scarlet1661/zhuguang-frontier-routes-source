# MAIN-132 art (Claude). Background Cycles renders of fixed evidence cameras for a v132 scene (before or after).
# Same cameras, lights, exposure (0.5), look (AgX High Contrast), samples and denoiser for every scene: before/after
# pairs differ only in the sign geometry/visibility. Nothing is saved back to the .blend. No post-processing.
# Usage: blender -b <scene.blend> --python render_set.py -- <out dir> <prefix> <samples> <percent> <cam,cam,...|all>
import bpy, sys, math, os
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]
OUT, PREFIX, SAMPLES, PCT, WHICH = a[0], a[1], int(a[2]), int(a[3]), a[4]
os.makedirs(OUT, exist_ok=True)
scn = bpy.context.scene

def look_at(name, loc, target, hfov=76.0, ortho=None, clip=(.02, 100)):
    cd = bpy.data.cameras.new(name); cd.sensor_fit = "HORIZONTAL"; cd.angle = math.radians(hfov)
    cd.clip_start, cd.clip_end = clip
    if ortho: cd.type = "ORTHO"; cd.ortho_scale = ortho
    ob = bpy.data.objects.new(name, cd); scn.collection.objects.link(ob)
    ob.location = Vector(loc); ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return ob
E = 1.65                                                     # standing eye height (capsule 89 cm half height + camera 76 cm)
CAMS = {
    "UE_phase8_cargo": None, "UE_phase7_corridor": None,     # exact Unreal F12 poses (already in the scene)
    "SVC_eye_5m": ((0, -2.16, E), (0, -7.17, 2.30)),
    "SVC_eye_3m": ((0, -4.16, E), (0, -7.17, 2.45)),
    "SVC_back": ((0.25, -8.70, E), (0, -7.40, 2.55)),
    "PWR_eye_2m": ((0, -7.46, E), (0, -9.47, 1.24)),
    "PWR_eye_1m": ((-0.30, -8.46, E), (-0.43, -9.47, 1.20)),
    "CARGO_eye_5m": ((0, 3.14, E), (0, -1.86, 2.35)),
    "CARGO_eye_3m": ((0, 1.14, E), (0, -1.86, 2.50)),
    "CARGO_near_1.5m": ((0, -0.36, E), (0, -1.86, 2.58)),
    "CARGO_back_3m": ((0, -4.86, E), (0, -1.90, 2.45)),
    "CARGO_section": ((2.6, -1.62, 2.45), (0, -1.62, 2.45), 0, 1.60, (2.30, 10)),   # ortho side cut at x = +0.30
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
    # ART-REQ-004 (Codex MAIN-142): PERSONAL drawer sign from standing eye 1.65 m, square to the drawer front at 0.7 / 1.0 /
    # 1.5 m, Codex's exact 1.0 m pose (UE (180, -75.85, 165)), and a low side view showing the plate seated on the front.
    "PER_stand_0.7m": ((-1.0585, 1.72, E), (-1.7585, 1.72, .40), 45),
    "PER_stand_1.0m": ((-0.7585, 1.72, E), (-1.7585, 1.72, .40), 45),
    "PER_stand_1.5m": ((-0.2585, 1.72, E), (-1.7585, 1.72, .40), 45),
    "PER_codex_1.0m": ((-0.7585, 1.80, E), (-1.7585, 1.72, .40), 45),
    "PER_side": ((-1.43, 2.30, .62), (-1.7585, 1.72, .40), 45),
    # ART-UI-01 b3: the console labels as the pilot reads them (WayfarerCharacter::ToggleSeat eye, 76 degree view, turned to each label)
    "SEATED_console_R": ((0, 7.25, 1.87), (1.30, 8.022, 1.0695)),
    "SEATED_console_L": ((0, 7.25, 1.87), (-1.30, 8.140, 1.0695)),
}
import json as _json, os as _os
_x = _os.path.join(_os.environ["UI01_V132"], "work", "extra-cams.json")      # ART-UI-01 b3: cameras read from the v132 work folder
if _os.path.exists(_x): CAMS.update({k: tuple(tuple(p) for p in v) for k, v in _json.load(open(_x, encoding="utf-8")).items()})   # auto cameras (wave 3)
for k, v in CAMS.items():
    if v is None or k in bpy.data.objects: continue
    if len(v) == 2: look_at("CAM_" + k, v[0], v[1])
    elif len(v) == 3: look_at("CAM_" + k, v[0], v[1], hfov=v[2])
    else: look_at("CAM_" + k, v[0], v[1], ortho=v[3], clip=v[4])
pref = bpy.context.preferences.addons["cycles"].preferences
dev = "CPU"
# CPU by default: Codex's Unreal acceptance waits for the GPU to be idle (MAIN-140 16:12 waited on these renders).
# GPU only when explicitly asked (V132_GPU=1).
for kind in (("OPTIX", "CUDA") if os.environ.get("V132_GPU") == "1" else ()):
    try:
        pref.compute_device_type = kind; pref.get_devices()
        if any(d.type == kind for d in pref.devices):
            for d in pref.devices: d.use = d.type == kind
            dev = kind; break
    except Exception: pass
scn.cycles.device = "GPU" if dev != "CPU" else "CPU"
scn.cycles.samples = SAMPLES; scn.cycles.use_adaptive_sampling = True; scn.cycles.use_denoising = True
scn.cycles.denoiser = "OPENIMAGEDENOISE"; scn.cycles.max_bounces = 6
if hasattr(scn.cycles, "denoising_use_gpu"): scn.cycles.denoising_use_gpu = dev != "CPU"
scn.render.resolution_x, scn.render.resolution_y, scn.render.resolution_percentage = 1600, 900, PCT
scn.view_settings.view_transform = "AgX"; scn.view_settings.look = "AgX - High Contrast"; scn.view_settings.exposure = 0.5
scn.render.image_settings.file_format = "PNG"
names = list(CAMS) if WHICH == "all" else WHICH.split(",")
for k in names:
    scn.camera = bpy.data.objects["CAM_" + k]
    scn.render.filepath = os.path.join(OUT, "%s_%s.png" % (PREFIX, k))
    bpy.ops.render.render(write_still=True)
    print("V132_RENDER", k, dev)
