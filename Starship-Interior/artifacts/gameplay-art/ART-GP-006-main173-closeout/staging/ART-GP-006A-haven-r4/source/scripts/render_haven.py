# ART-GP-006A (Claude): review renders of the near-zone slice with the ORIGINAL hangar module (r4 station snapshot, read-only)
# and, as grey context only, the r4 concept spine / ring (next slice). Views per production-handoff.json: same-view approach,
# approach chase (the hangar snapshot's doors are shut and unlit, so no inside views), apron eye-height oblique, group-B close,
# side / rear, underside, LOD0 / LOD1 at distance, piece map, collision proposals (sections / plan: compose_006a.py).
# Neutral studio light, Blender CPU preview - not Unreal, not GPU acceptance.
# Usage: blender -b --factory-startup --python render_haven.py -- <staging dir> <station_haven_city.blend> <haven_city_mesh.obj> <out dir> <samples> <percent>
import bpy, sys, os, math, json
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]; STAGE, SB, COBJ, OUT, SAMPLES, PCT = a[0], a[1], a[2], a[3], int(a[4]), int(a[5]); os.makedirs(OUT, exist_ok=True)
scn = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
with bpy.data.libraries.load(os.path.join(STAGE, "source", "ART-GP-006A_haven_near.blend"), link=False) as (src, dst): dst.collections = [c for c in src.collections if c.startswith("AGP006A_")]
for c in dst.collections: scn.collection.children.link(c)
C = {c.name.replace("AGP006A_", ""): c for c in dst.collections}
with bpy.data.libraries.load(SB, link=False) as (src, dst2): dst2.collections = [c for c in src.collections if c.startswith("Module_")]
for c in dst2.collections: scn.collection.children.link(c)
def flat(name, rgb, emit=0.0, alpha=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Roughness"].default_value = .7
    if emit: b.inputs["Emission Color"].default_value = (*rgb, 1); b.inputs["Emission Strength"].default_value = emit
    if alpha is not None:
        nt.nodes.clear(); o = nt.nodes.new("ShaderNodeOutputMaterial"); e = nt.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = (*rgb, 1); e.inputs[1].default_value = 1.2
        t = nt.nodes.new("ShaderNodeBsdfTransparent"); mx = nt.nodes.new("ShaderNodeMixShader"); mx.inputs[0].default_value = alpha
        nt.links.new(t.outputs[0], mx.inputs[1]); nt.links.new(e.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], o.inputs[0])
    return m
# ---- context: r4 concept spine / ring (grey), next slice
CTX = {"spine_upper", "spine_lower", "ring", "ring_hub", "ring_spokes", "ring_habitat", "ring_habitat_windows", "ring_mast", "ring_mast_beacon"}
V, F, cur = [], [], None
for ln in open(COBJ, encoding="utf-8"):
    w = ln.split()
    if not w: continue
    if w[0] == "o": cur = w[1]
    elif w[0] == "v": V.append(tuple(float(x) for x in w[1:4]))
    elif w[0] == "f" and cur in CTX: F.append(tuple(int(x) - 1 for x in w[1:4]))
used = sorted({i for f in F for i in f}); remap = {o: n for n, o in enumerate(used)}
me = bpy.data.meshes.new("Context_SpineRing"); me.from_pydata([V[i] for i in used], [], [tuple(remap[i] for i in f) for f in F]); me.materials.append(flat("Context_grey", (.42, .43, .44)))
ctx = bpy.data.objects.new("Context_SpineRing", me); scn.collection.objects.link(ctx)
# ---- scale references
K01 = flat("K01_proxy", (.95, .42, .08)); HUMAN = flat("Human_proxy", (.95, .9, .2), .6)
def k01(loc):
    w, l, h = 6.4, 11.55, 2.87; Vk = [(-w, -l, -h), (w, -l, -h), (w, l * .55, -h), (-w, l * .55, -h), (-w * .8, -l, h), (w * .8, -l, h), (w * .5, l * .2, h), (-w * .5, l * .2, h), (0, l, -h * .2)]
    Fk = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (3, 7, 4, 0), (2, 6, 8), (6, 7, 8), (7, 3, 8), (3, 2, 8)]
    m_ = bpy.data.meshes.new("k01"); m_.from_pydata(Vk, [], Fk); m_.materials.append(K01); o = bpy.data.objects.new("K01", m_); scn.collection.objects.link(o); o.location = loc; return o
def human(loc):
    bpy.ops.mesh.primitive_cylinder_add(radius=.25, depth=1.4, location=(loc[0], loc[1], loc[2] + .7)); bpy.context.active_object.data.materials.append(HUMAN)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.16, location=(loc[0], loc[1], loc[2] + 1.62)); bpy.context.active_object.data.materials.append(HUMAN)
k01((0, 0, -1.6 + 2.87)); k01((0, 150, 4))
for p in ((6.5, 44, -1.65), (7.8, 44.6, -1.65), (130, 50, 36.3), (131.4, 50.6, 36.3)): human(p)   # mouth apron / on a group-B work platform (row 52, top z 36.3)
# ---- keep-out overlay boxes (contract revision 2, corridors shown to 700 m)
KO = flat("Keepout_overlay", (1.0, .12, .08), alpha=.28); kos = []
for lo, hi in (((-29, -48.85, -12), (131.908, 81, 28.482)), ((-32, 48, -10), (32, 700, 32)), ((-32, -700, -10), (32, -48, 32))):
    bpy.ops.mesh.primitive_cube_add(location=[(l_ + h_) / 2 for l_, h_ in zip(lo, hi)]); o = bpy.context.active_object; o.scale = [(h_ - l_) / 2 for l_, h_ in zip(lo, hi)]
    o.data.materials.append(KO); o.hide_render = True; kos.append(o)
PROXM = flat("Proxy_overlay", (1.0, .2, .1), alpha=.36)
for o in C["Collision"].objects: o.data.materials.clear(); o.data.materials.append(PROXM); o.hide_render = True
for o in C["LOD1"].objects: o.hide_render = True
# ---- light, render
sd = bpy.data.lights.new("Sun", "SUN"); sd.energy = 3.4; sd.angle = math.radians(2); so = bpy.data.objects.new("Sun", sd); scn.collection.objects.link(so)
so.rotation_euler = Vector((.5, .75, -.45)).to_track_quat("-Z", "Y").to_euler()
wd = bpy.data.worlds.new("W"); scn.world = wd; wd.use_nodes = True; wd.node_tree.nodes["Background"].inputs[0].default_value = (.3, .32, .34, 1); wd.node_tree.nodes["Background"].inputs[1].default_value = .85
scn.render.engine = "CYCLES"; scn.cycles.device = "CPU"; scn.cycles.samples = SAMPLES; scn.cycles.use_denoising = True; scn.cycles.denoiser = "OPENIMAGEDENOISE"
if hasattr(scn.cycles, "denoising_use_gpu"): scn.cycles.denoising_use_gpu = False
scn.view_settings.view_transform = "AgX"; scn.view_settings.look = "AgX - Base Contrast"; scn.render.resolution_x, scn.render.resolution_y, scn.render.resolution_percentage = 1600, 900, PCT
def cam(name, eye, tgt, hfov=50, ortho=None, clip=.1, up="Y"):
    cd = bpy.data.cameras.new(name); cd.clip_start = clip; cd.clip_end = 40000
    if ortho: cd.type = "ORTHO"; cd.ortho_scale = ortho
    else: cd.angle = math.radians(hfov)
    ob = bpy.data.objects.new(name, cd); scn.collection.objects.link(ob); ob.location = eye; ob.rotation_euler = (Vector(tgt) - Vector(eye)).to_track_quat("-Z", up).to_euler(); return ob
def shot(key, ob):
    scn.camera = ob; scn.render.filepath = os.path.join(OUT, "%s.png" % key); bpy.ops.render.render(write_still=True); print("RENDER", key)
VIEWS = {"approach": cam("approach", (0, 300, 6), (70, 0, 40), 70), "far_approach": cam("far", (-300, 1400, 260), (260, 0, 60), 55),
         "approach_chase": cam("chase", (0, 196, 10.5), (0, 100, 2), 75), "apron_eye": cam("eye", (-40, 90, 1.75), (120, 40, 30), 80),
         "groupB_close": cam("bclose", (112, 165, 52), (165, 46, 40), 55), "side_rear": cam("rear", (900, -900, 300), (150, 0, 20), 50),
         "underside": cam("under", (150, -500, -700), (150, 0, -60), 55)}
for k, ob in VIEWS.items(): shot(k, ob)
# 1:1 sections and the plan are drawn exactly from the review OBJ slices by compose_006a.py (render cuts show black box interiors)
far = cam("lodcam", (-500, 1100, 240), (140, 0, 40), 30)                                 # LOD0 vs LOD1 at ~1.2 km
shot("lod0_far", far)
for o in C["LOD0"].objects: o.hide_render = True
for o in C["LOD1"].objects: o.hide_render = False
for o in C["LOD0"].objects:
    if o.name.replace("_LOD0", "_LOD1") not in bpy.data.objects: o.hide_render = False    # pieces without LOD1 keep LOD0
shot("lod1_far", far)
for o in C["LOD1"].objects: o.hide_render = True
for o in C["LOD0"].objects: o.hide_render = False
for o in C["Collision"].objects: o.hide_render = False                                    # collision proposals over LOD0
shot("collision_groupB", VIEWS["groupB_close"]); shot("collision_approach", VIEWS["approach"])
for o in C["Collision"].objects: o.hide_render = True
PAL = {"BerthGroupA": (.20, .45, .85), "BerthGroupB": (.95, .55, .12), "BerthGroupC": (.75, .22, .25), "DeckFrame": (.45, .45, .5), "Berth07Marker": (.1, .9, .35),
       "CraneDeck": (.85, .8, .25), "TankFarm": (.35, .75, .8), "RepairCradle": (.6, .35, .75)}
for o in C["LOD0"].objects:
    key = o.name.replace("SM_AGP006_Haven_", "").replace("_LOD0", ""); m = flat("PM_" + key, PAL[key], .25)
    o.data.materials.clear(); o.data.materials.append(m)
for o in bpy.data.collections["Module_haven_city"].objects:
    if o.type == "MESH": o.data.materials.clear(); o.data.materials.append(flat("PM_module", (.12, .12, .14)))
shot("piece_map", VIEWS["approach"]); shot("piece_map_far", VIEWS["far_approach"])
json.dump({"views": list(VIEWS) + ["lod0_far", "lod1_far", "collision_groupB", "collision_approach", "piece_map", "piece_map_far"],
           "drawnFromObj": ["section_x000", "section_x160", "section_x256", "plan_z45"],
           "palette": PAL, "humans": "1.8 m at the +Y mouth apron and on the group-B platform (row 52)", "k01": "12.8 x 23.1 x 5.7 m proxy docked at 07 and on the departure line at y 150"},
          open(os.path.join(OUT, "renders.json"), "w"), indent=1)
print("RENDER_DONE")
