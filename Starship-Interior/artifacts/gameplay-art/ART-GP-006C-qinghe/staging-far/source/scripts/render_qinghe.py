# ART-GP-006C (Claude): CPU (Cycles, CPU device) design previews of a Qinghe pack in the context of the DELIVERED ART-GP-005 port scene.
# Opens the 005-fix port .blend read-only (never saved), hides the two pieces this terrain replaces (SM_AGP005_VistaGround / VistaHills)
# and appends the LOD0 (or LOD1) objects of the pack's editable .blend - several packs separated by ';' (far previews load the locked
# near pack too, so the whole site is seen). Near views: human eye at the airlock, the service desk and the pad edge (eye 1.6 m over
# the pad top -1.655), approach / chase of the r2/r3 concept boards, oblique overview, LOD1 view. Far views: the same approach, chase
# and overview, a high overview of the valley, eye views toward the viaduct and the ridge turbines, and two low views straddling the
# +-650 m near / far border (rise and valley side) for the seam. The actual camera, film, colour management, world and light values of
# every image are read from the scene right after it renders, into <out dir>/render-params.json. Blender previews, not Unreal frames.
# Usage: blender -b <005 port .blend> --python render_qinghe.py -- <pack staging>[;<pack staging> ...] <out dir>
import bpy, sys, os, math, json
from mathutils import Vector
A = sys.argv[sys.argv.index("--") + 1:]; STS = [os.path.abspath(p) for p in A[0].split(";")]; OUT = os.path.abspath(A[1]); os.makedirs(OUT, exist_ok=True)
FAR = any(os.path.basename(s) == "staging-far" for s in STS)
scn = bpy.context.scene
for o in scn.objects:
    if o.name.startswith(("SM_AGP005_VistaGround", "SM_AGP005_VistaHills")): o.hide_render = True; o.hide_viewport = True
cols = {"LOD0": [], "LOD1": []}
for ST in STS:
    with bpy.data.libraries.load(os.path.join(ST, "source", "ART-GP-006C_qinghe.blend"), link=False) as (src, dst): dst.collections = [c for c in src.collections if c.endswith(("LOD0", "LOD1"))]
    for c in dst.collections:
        if c: scn.collection.children.link(c); cols["LOD1" if "LOD1" in c.name else "LOD0"].append(c)
for c in cols["LOD1"]: c.hide_render = True
scn.render.engine = "CYCLES"; scn.cycles.device = "CPU"; scn.cycles.samples = 48; scn.cycles.use_denoising = True
scn.render.resolution_x, scn.render.resolution_y = 1600, 900; scn.render.image_settings.file_format = "PNG"
try: scn.view_settings.view_transform = "AgX"; scn.view_settings.look = "AgX - Medium High Contrast"
except Exception: pass
scn.render.film_transparent = False
w = scn.world or bpy.data.worlds.new("W"); scn.world = w; w.use_nodes = True; bg = w.node_tree.nodes.get("Background")
if bg: bg.inputs[0].default_value = (.55, .62, .70, 1); bg.inputs[1].default_value = .9
if not any(o.type == "LIGHT" and o.data.type == "SUN" for o in scn.objects):
    sd = bpy.data.lights.new("Sun006C", "SUN"); sd.energy = 3.2; so = bpy.data.objects.new("Sun006C", sd); scn.collection.objects.link(so); so.rotation_euler = (math.radians(50), 0, math.radians(35))
cam_d = bpy.data.cameras.new("Cam006C"); cam = bpy.data.objects.new("Cam006C", cam_d); scn.collection.objects.link(cam); scn.camera = cam; cam_d.clip_end = 30000
EYE = -1.655 + 1.6
def gz(x, y):                                                                             # ground height under (x, y): ray straight down onto the scene meshes
    hit, loc, *_ = scn.ray_cast(bpy.context.evaluated_depsgraph_get(), Vector((x, y, 6000.0)), Vector((0, 0, -1))); assert hit, (x, y); return round(loc.z, 3)
REC = []
def shoot(name, loc, tgt, fov):
    cam.location = loc; d = Vector(tgt) - Vector(loc); cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler(); cam_d.angle = math.radians(fov)
    scn.render.filepath = os.path.join(OUT, name + ".png"); bpy.ops.render.render(write_still=True); print("RENDER", name)
    vs = scn.view_settings
    lights = [{"name": o.name, "type": o.data.type, "energy": o.data.energy, "colour": list(o.data.color), "rotationEulerDeg": [round(math.degrees(v), 4) for v in o.rotation_euler],
               **({"angleDeg": round(math.degrees(o.data.angle), 4)} if o.data.type == "SUN" else {})} for o in scn.objects if o.type == "LIGHT" and not o.hide_render]
    REC.append({"file": name + ".png", "cameraSiteM": [round(v, 3) for v in loc], "targetSiteM": [round(v, 3) for v in tgt], "horizontalFovDeg": fov, "sensorFit": cam_d.sensor_fit,
                "cameraRotationEulerDeg": [round(math.degrees(v), 4) for v in cam.rotation_euler], "clipEndM": cam_d.clip_end, "resolution": [scn.render.resolution_x, scn.render.resolution_y],
                "engine": scn.render.engine, "device": scn.cycles.device, "samples": scn.cycles.samples, "denoise": scn.cycles.use_denoising, "viewTransform": vs.view_transform, "look": vs.look,
                "exposure": vs.exposure, "gamma": vs.gamma, "world": {"colour": list(bg.inputs[0].default_value), "strength": bg.inputs[1].default_value} if bg else None, "lights": lights,
                "lod1Shown": any(not c.hide_render for c in cols["LOD1"])})
if not FAR:
    VIEWS = [("eye_airlock", (10.0, 1.0, EYE), (-300.0, 180.0, 8.0), 62), ("eye_service", (6.5, 12.0, EYE), (150.0, 22.0, 24.0), 62), ("eye_pad_edge", (-48.0, 52.0, EYE), (-261.0, 150.0, 6.0), 62),
             ("approach", (0.0, -430.0, 150.0), (0.0, 0.0, 0.0), 55), ("chase", (0.0, -36.0, 8.5), (0.0, 200.0, 4.0), 70), ("overview", (420.0, -620.0, 420.0), (-60.0, 120.0, 0.0), 50)]
else:
    # first far render: the pad-edge eye view of the viaduct was blocked by the delivered pad railing, and the low valley seam view showed
    # only flat floor - the viaduct eye now stands on the plain outside the pad, the valley seam view looks from 45 m across x = +650 to the river,
    # the rise seam view faces where the third riser (r 830-865) crosses x = -650
    VIEWS = [("approach", (0.0, -430.0, 150.0), (0.0, 0.0, 0.0), 55), ("chase", (0.0, -36.0, 8.5), (0.0, 200.0, 4.0), 70), ("overview", (420.0, -620.0, 420.0), (-60.0, 120.0, 0.0), 50),
             ("high_overview", (2600.0, -5200.0, 2600.0), (200.0, 900.0, 0.0), 50), ("eye_viaduct", (230.0, 60.0, gz(230.0, 60.0) + 1.6), (1296.0, 1118.0, -30.0), 50),
             ("eye_turbines", (-60.0, 40.0, EYE), (-1450.0, 650.0, gz(-1450.0, 650.0) + 60), 45),
             ("seam_rise", (-520.0, 380.0, gz(-520.0, 380.0) + 14.0), (-760.0, 640.0, gz(-760.0, 640.0)), 60),
             ("seam_valley", (520.0, -120.0, gz(520.0, -120.0) + 45.0), (1150.0, 260.0, gz(1150.0, 260.0)), 55)]
for v in VIEWS: shoot(*v)
if not FAR:
    for c in cols["LOD1"]: c.hide_render = False                                          # LOD1 view: pieces that have a LOD1 swap to it
    lod1_names = {o.name.replace("_LOD1", "") for c in cols["LOD1"] for o in c.objects}
    for c in cols["LOD0"]:
        for o in c.objects:
            if o.name.replace("_LOD0", "") in lod1_names: o.hide_render = True
    shoot("overview_lod1", (420.0, -620.0, 420.0), (-60.0, 120.0, 0.0), 50)
json.dump({"note": "values read from the live scene right after each render; Blender Cycles CPU design previews, not Unreal frames", "packs": [os.path.basename(s) for s in STS],
           "scene": "ART-GP-005-fix port .blend opened read-only (never saved); SM_AGP005_VistaGround / VistaHills hidden",
           "hiddenFromRender": sorted(o.name for o in scn.objects if o.hide_render and o.name.startswith("SM_AGP005")), "views": REC},
          open(os.path.join(OUT, "render-params.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("RENDER_DONE")
