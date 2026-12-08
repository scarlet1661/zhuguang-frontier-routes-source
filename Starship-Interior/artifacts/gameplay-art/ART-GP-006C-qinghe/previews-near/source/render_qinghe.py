# ART-GP-006C (Claude): CPU (Cycles, CPU device) design previews of a Qinghe pack in the context of the DELIVERED ART-GP-005 port scene.
# Opens the 005-fix port .blend read-only (never saved), hides the two pieces this terrain replaces (SM_AGP005_VistaGround / VistaHills)
# and appends the LOD0 (or LOD1) objects of the pack's editable .blend. Human-eye views at the airlock, the service desk and the pad edge
# (eye 1.6 m over the pad top -1.655), the approach and chase views of the r2/r3 concept boards, an oblique overview, and a LOD1 view.
# These are Blender previews, not Unreal frames. Usage: blender -b <005 port .blend> --python render_qinghe.py -- <pack staging> <out dir>
import bpy, sys, os, math
from mathutils import Vector
ST, OUT = [os.path.abspath(p) for p in sys.argv[sys.argv.index("--") + 1:][:2]]; os.makedirs(OUT, exist_ok=True)
scn = bpy.context.scene
for o in scn.objects:
    if o.name.startswith(("SM_AGP005_VistaGround", "SM_AGP005_VistaHills")): o.hide_render = True; o.hide_viewport = True
SRC = os.path.join(ST, "source", "ART-GP-006C_qinghe.blend")
with bpy.data.libraries.load(SRC, link=False) as (src, dst): dst.collections = [c for c in src.collections if c.endswith(("LOD0", "LOD1"))]
cols = {}
for c in dst.collections:
    if c: scn.collection.children.link(c); cols["LOD1" if c.name.endswith("LOD1") else "LOD0"] = c
cols["LOD1"].hide_render = True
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
VIEWS = [("eye_airlock", (10.0, 1.0, EYE), (-300.0, 180.0, 8.0), 62), ("eye_service", (6.5, 12.0, EYE), (150.0, 22.0, 24.0), 62), ("eye_pad_edge", (-48.0, 52.0, EYE), (-261.0, 150.0, 6.0), 62),
         ("approach", (0.0, -430.0, 150.0), (0.0, 0.0, 0.0), 55), ("chase", (0.0, -36.0, 8.5), (0.0, 200.0, 4.0), 70), ("overview", (420.0, -620.0, 420.0), (-60.0, 120.0, 0.0), 50)]
def shoot(name, loc, tgt, fov):
    cam.location = loc; d = Vector(tgt) - Vector(loc); cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler(); cam_d.angle = math.radians(fov)
    scn.render.filepath = os.path.join(OUT, name + ".png"); bpy.ops.render.render(write_still=True); print("RENDER", name)
for v in VIEWS: shoot(*v)
cols["LOD1"].hide_render = False                                                         # LOD1 view: pieces that have a LOD1 swap to it
lod1_names = {o.name.replace("_LOD1", "") for o in cols["LOD1"].objects}
for o in cols["LOD0"].objects:
    if o.name.replace("_LOD0", "") in lod1_names: o.hide_render = True
shoot("overview_lod1", (420.0, -620.0, 420.0), (-60.0, 120.0, 0.0), 50)
print("RENDER_DONE")
