# ART-GP-007-P2 (Claude): CPU evidence renders (Cycles, device CPU, no window).  One fixed light rig and exposure for every image, so the
# P1 grey "before" (frozen P1 meshes and grey slots, rendered from a copy of the P1 .blend) and the P2 "after" are comparable.
# Views reuse the P1 sheet directions: A = from the starboard bow above (1, -1.25, 0.75), B = from the starboard bow below (0.8, -1, -0.9)
# (Blender frame, toward the viewer).  P2 renders the closed pose and the open proposal (doors 90 deg about their hinge, barrels +99.83 cm),
# and the full craft at projected lengths of about 600 / 200 / 60 px for LOD0, LOD1 and LOD2.  Transparent film; sheets composed in PIL.
# Usage: blender -b <blend> --python p2_preview.py -- <mode p1|p2> <renders dir> <P1 assembly.json>
import bpy, sys, os, json, math
from mathutils import Vector, Matrix
argv = sys.argv[sys.argv.index("--") + 1:]; MODE, RD, ASM = argv[0], argv[1], argv[2]; os.makedirs(RD, exist_ok=True)
SC = bpy.context.scene; A = json.load(open(ASM, encoding="utf-8"))
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.cycles.samples = 48; SC.cycles.use_denoising = True
try: SC.cycles.denoiser = 'OPENIMAGEDENOISE'
except Exception: pass
SC.render.film_transparent = True; SC.view_settings.view_transform = 'Standard'; SC.view_settings.look = 'None'; SC.view_settings.exposure = 0.0
SC.render.image_settings.file_format = 'PNG'; SC.render.image_settings.color_mode = 'RGBA'
W = bpy.data.worlds.new("GP007_preview_world"); SC.world = W; W.use_nodes = True if W.node_tree is None else W.use_nodes
bg = W.node_tree.nodes.get("Background"); bg.inputs["Color"].default_value = (0.32, 0.33, 0.35, 1); bg.inputs["Strength"].default_value = 0.9
for o in list(bpy.data.objects):
    if o.type in ('LIGHT', 'CAMERA'): bpy.data.objects.remove(o, do_unlink=True)
def light(name, rot, energy):
    l = bpy.data.lights.new(name, 'SUN'); l.energy = energy; l.angle = math.radians(2.0); o = bpy.data.objects.new(name, l); SC.collection.objects.link(o)
    o.rotation_euler = rot
light("key", (math.radians(40), math.radians(-25), math.radians(-35)), 3.2); light("fill", (math.radians(110), math.radians(30), math.radians(150)), 0.8)
cam_d = bpy.data.cameras.new("cam"); cam_d.type = 'ORTHO'; cam = bpy.data.objects.new("cam", cam_d); SC.collection.objects.link(cam); SC.camera = cam; cam_d.clip_end = 100000
def aim(t):
    t = Vector(t).normalized(); cam.location = t * 5000.0; cam.rotation_euler = (-t).to_track_quat('-Z', 'Y').to_euler(); bpy.context.view_layer.update()
FRAMED = {}; cam_d.sensor_fit = 'HORIZONTAL'
def frame(t, length_px, margin=1.12, fixed=False):                 # fixed: same frame for P1 / P2 / open (closed P1 AABB); else visible mesh -> length_px wide
    aim(t); R = cam.matrix_world.to_3x3().inverted(); pts = []
    if fixed: pts = [R @ Vector((x, y, z)) for x in (-600, 600) for y in (-333, 333) for z in (-152.3, 128.65)]
    for o in bpy.data.objects:
        if not fixed and o.type == 'MESH' and not o.hide_render: mw = o.matrix_world; pts += [R @ (mw @ v.co) for v in o.data.vertices]
    w = max(p.x for p in pts) - min(p.x for p in pts); h = max(p.y for p in pts) - min(p.y for p in pts); cx = (max(p.x for p in pts) + min(p.x for p in pts)) / 2
    cy = (max(p.y for p in pts) + min(p.y for p in pts)) / 2; cam.location = cam.location + cam.matrix_world.to_3x3() @ Vector((cx, cy, 0)); bpy.context.view_layer.update()
    W_ = int(round(length_px * margin)); H_ = int(round(W_ * h / w + length_px * (margin - 1))) + 2; cam_d.ortho_scale = w * margin
    SC.render.resolution_x, SC.render.resolution_y = W_, max(H_, 8); SC.render.resolution_percentage = 100; FRAMED["px_per_cm"] = length_px / w
def show(names):
    for o in bpy.data.objects:
        if o.type == 'MESH': o.hide_render = o.name not in names
def pose(open_):                                                    # P2 objects only: open proposal about the frozen P1 hinges / slide
    for cid, sgn in (("weapon_door_l", 1), ("weapon_door_r", -1)):
        for lod in range(3):
            o = bpy.data.objects.get("SM_GP007_%s_LOD%d" % (cid, lod))
            if o: o.rotation_euler = (math.radians(90 * sgn) if open_ else 0.0, 0, 0)
    t = A["components"]["weapon_barrels"]["localTransform"]["translationCm"]; d = A["hinges"]["weapon_barrels"]["rangeCm"][1] if open_ else 0.0
    for lod in range(3):
        o = bpy.data.objects.get("SM_GP007_weapon_barrels_LOD%d" % lod)
        if o: o.location = (t[0] + d, -t[1], t[2])
    bpy.context.view_layer.update()
VIEWS = {"A": (1.0, -1.25, 0.75), "B": (0.8, -1.0, -0.9)}
LOG = {}
def shot(name, view, length_px, samples=48, fixed=False, reframe=True):
    SC.cycles.samples = samples
    if reframe: frame(VIEWS[view], length_px, fixed=fixed)
    SC.render.filepath = os.path.join(RD, name + ".png"); bpy.ops.render.render(write_still=True)
    LOG[name] = {"view": view, "resolution": [SC.render.resolution_x, SC.render.resolution_y], "orthoScaleCm": cam_d.ortho_scale, "pxPerCm": SC.render.resolution_x / cam_d.ortho_scale,
                 "fixedFrame": fixed, "samples": samples}; print("RENDER", name, flush=True)
IDS = list(A["components"])
if MODE == "p1":
    show({"SM_GP007_" + c for c in IDS})
    for v in VIEWS: shot("p1_%s_closed" % v, v, 1500, fixed=True)
else:
    lod0 = {"SM_GP007_%s_LOD0" % c for c in IDS}; show(lod0)
    for v in VIEWS:
        pose(False); shot("p2_%s_closed" % v, v, 1500, fixed=True); pose(True); shot("p2_%s_open" % v, v, 1500, fixed=True)
    pose(False)
    for px in (600, 200, 60):                                       # one camera per size, framed on LOD0, reused for LOD1 / LOD2 (pixel-comparable)
        for lod in range(3):
            show({"SM_GP007_%s_LOD%d" % (c, lod) for c in IDS}); shot("p2_lod%d_%dpx" % (lod, px), "A", px, 64 if px < 300 else 48, reframe=(lod == 0))
json.dump(LOG, open(os.path.join(RD, "renders-%s.json" % MODE), "w", encoding="utf-8"), indent=1)
print("P2_PREVIEW_OK", MODE, flush=True)
