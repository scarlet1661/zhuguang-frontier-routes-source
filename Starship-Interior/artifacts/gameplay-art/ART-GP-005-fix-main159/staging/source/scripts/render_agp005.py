# ART-GP-005 (Claude): Blender preview renders of the first-batch port modules around the real K-01 (Cycles on CPU, daylight
# rig). Design previews only: not Unreal, not Codex's graybox, not a GPU or player acceptance.
# Opens the K-01 exterior scene read-only (never saved), keeps the exterior, gear and the deployed boarding / freight unit,
# appends collection AGP005_Assets from the port .blend.
# Usage: blender -b scene-after-EXT.blend --python render_agp005.py -- <port .blend> <textures dir> <out dir> <samples> <percent> <view,...|all>
import bpy, sys, os, math
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]; PORT, TEX, OUT, SAMPLES, PCT, WHICH = a[0], a[1], a[2], int(a[3]), int(a[4]), a[5]
os.makedirs(OUT, exist_ok=True); scn = bpy.context.scene; GZ = -1.655
KEEP = ("Kestrel/ExteriorP2", "Kestrel/DrivesP4a", "Kestrel/HullArmor", "Kestrel/AirlockCollar", "Kestrel/Boarding", "Kestrel/PortDrive",
        "Kestrel/StarboardDrive", "Kestrel/LandingMechanisms", "Kestrel/ShipBoarding")
for o in list(bpy.data.objects):
    if o.type == "LIGHT": o.hide_render = True; continue
    if o.type != "MESH": continue
    p = str(o.get("path", ""))
    if not (p.startswith(KEEP) or o.name.startswith("EXT_")): bpy.data.objects.remove(o, do_unlink=True)
with bpy.data.libraries.load(PORT, link=False) as (src, dst): dst.collections = ["AGP005_Assets"]
scn.collection.children.link(dst.collections[0])
for im in bpy.data.images:
    if im.name.startswith("T_AGP005"): im.filepath = os.path.join(TEX, im.name if im.name.endswith(".png") else im.name + ".png"); im.reload()
FONT = os.path.join(os.path.dirname(PORT), "..", "..", "..", "..", "freight-art-v132", "fonts", "HarmonyOS_Sans_SC", "HarmonyOS_Sans_SC_Medium.ttf")
if os.path.exists(FONT):                                       # PREVIEW ONLY: stands in for Codex's runtime nameplate text; not in any asset
    cu = bpy.data.curves.new("GP5_PreviewRuntimeText", "FONT"); cu.body = "青禾地表港 · 货运服务"; cu.font = bpy.data.fonts.load(FONT)
    cu.size = .030; cu.align_x = "CENTER"; cu.align_y = "CENTER"
    tm = bpy.data.materials.new("GP5_PreviewText"); tm.use_nodes = True; tb = tm.node_tree.nodes["Principled BSDF"]
    tb.inputs["Base Color"].default_value = (.80, .93, .90, 1); tb.inputs["Emission Color"].default_value = (.80, .93, .90, 1); tb.inputs["Emission Strength"].default_value = .6
    cu.materials.append(tm); t = bpy.data.objects.new("GP5_PreviewRuntimeText", cu); scn.collection.objects.link(t)
    t.location = (12.0, 4.8485, GZ + 1.855); t.rotation_euler = (math.radians(90), 0, 0)
DBG = os.environ.get("GP5_DEBUG", "")                         # isolate floor layers when checking shading artefacts
if DBG:
    nt = bpy.data.materials["MI_AGP005_Concrete"].node_tree; b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    for inp in (("Normal",) if DBG == "nonormal" else ("Base Color",) if DBG == "nobc" else ("Roughness",) if DBG == "norough" else ()):
        for l in list(b.inputs[inp].links): nt.links.remove(l)
    if DBG == "nobc": b.inputs["Base Color"].default_value = (.19, .19, .18, 1)
sun = bpy.data.lights.new("GP5_sun", "SUN"); sun.energy = 4.0; sun.angle = math.radians(2)
so = bpy.data.objects.new("GP5_sun", sun); scn.collection.objects.link(so); so.rotation_euler = (math.radians(50), math.radians(6), math.radians(-128))
w = scn.world or bpy.data.worlds.new("W"); scn.world = w; w.use_nodes = True
bg = w.node_tree.nodes.get("Background") or w.node_tree.nodes.new("ShaderNodeBackground"); bg.inputs[0].default_value = (.46, .56, .68, 1); bg.inputs[1].default_value = .9
def cam(name, eye, tgt, fov=45, ortho=None, rot=None, res=(1600, 900)):
    cd = bpy.data.cameras.new(name); cd.sensor_fit = "HORIZONTAL"; cd.clip_start, cd.clip_end = .05, 6000
    if ortho: cd.type = "ORTHO"; cd.ortho_scale = ortho
    else: cd.angle = math.radians(fov)
    ob = bpy.data.objects.new(name, cd); scn.collection.objects.link(ob); ob.location = Vector(eye); ob["res"] = list(res)
    ob.rotation_euler = rot if rot else (Vector(tgt) - Vector(eye)).to_track_quat("-Z", "Y").to_euler(); return ob
E = GZ + 1.62                                                  # standing eye height
VIEWS = {
 "overview": ((44, -38, 28), (9, 2, GZ), 50),
 "stair_to_desk": ((4.85, 3.95, E), (12.0, 4.7, GZ + .95), 68),
 "desk_front": ((12.0, 3.5, E), (12.0, 5.2, GZ + 1.45), 58),
 "desk_three_quarter": ((9.5, 1.9, GZ + 1.35), (12.0, 5.2, GZ + .95), 50),
 "cargo_lane": ((28.6, -3.4, E), (7.0, .6, GZ + .9), 62),
 "approach_start": ((0, -300, 120), (0, 0, GZ), 34),
 "descent": ((0, -26, 46), (0, 1, GZ), 55),
 "fence_corner": ((-50, 58, E), (-76, 84, GZ + 3.0), 62),
 "top_ortho": ((0, 0, 400), (0, 0, 0), 0, 150, (0, 0, math.radians(90)), (1800, 1500)),
 "top_service": ((2.0, 8.0, 300), (2.0, 8.0, 0), 0, 46, (0, 0, math.radians(90)), (1600, 1100)),
}
for k, v in VIEWS.items(): cam("CAM_" + k, *v)
scn.render.engine = "CYCLES"; scn.cycles.device = "CPU"
scn.cycles.samples = SAMPLES; scn.cycles.use_adaptive_sampling = True; scn.cycles.use_denoising = True; scn.cycles.denoiser = "OPENIMAGEDENOISE"; scn.cycles.max_bounces = 6
if hasattr(scn.cycles, "denoising_use_gpu"): scn.cycles.denoising_use_gpu = False
if DBG == "nodenoise": scn.cycles.use_denoising = False
if DBG == "rgbdenoise": scn.cycles.denoising_input_passes = "RGB"
scn.view_settings.view_transform = "AgX"; scn.view_settings.look = "AgX - Medium High Contrast"; scn.view_settings.exposure = 0.0
scn.render.image_settings.file_format = "PNG"; scn.render.resolution_percentage = PCT
for k in (list(VIEWS) if WHICH == "all" else WHICH.split(",")):
    c = bpy.data.objects["CAM_" + k]; scn.camera = c; scn.render.resolution_x, scn.render.resolution_y = c["res"]
    scn.render.filepath = os.path.join(OUT, "GP5_%s.png" % k); bpy.ops.render.render(write_still=True); print("GP5_RENDER", k)
