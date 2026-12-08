# ART-GP-006B (Claude): review renders of the spine / ring slice in context: the delivered ART-GP-006A near slice (LOD0,
# read-only) and the ORIGINAL hangar module (r4 station snapshot, read-only). Sections / plan are drawn from the review OBJs by
# compose_006b.py. Neutral studio light, Blender CPU preview - not Unreal, not GPU acceptance.
# Usage: blender -b --factory-startup --python render_ring.py -- <staging dir> <006A staging dir> <station_haven_city.blend> <out dir> <samples> <percent>
import bpy, sys, os, math, json
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]; STAGE, SA, SB, OUT, SAMPLES, PCT = a[0], a[1], a[2], a[3], int(a[4]), int(a[5]); os.makedirs(OUT, exist_ok=True)
scn = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
def load(path, prefix):
    with bpy.data.libraries.load(path, link=False) as (src, dst): dst.collections = [c for c in src.collections if c.startswith(prefix)]
    for c in dst.collections: scn.collection.children.link(c)
    return {c.name: c for c in dst.collections}
C = load(os.path.join(STAGE, "source", "ART-GP-006B_haven_ring.blend"), "AGP006B_"); CA = load(os.path.join(SA, "source", "ART-GP-006A_haven_near.blend"), ("AGP006A_LOD0",))
load(SB, "Module_")
def flat(name, rgb, emit=0.0, alpha=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Roughness"].default_value = .7
    if emit: b.inputs["Emission Color"].default_value = (*rgb, 1); b.inputs["Emission Strength"].default_value = emit
    if alpha is not None:
        nt.nodes.clear(); o = nt.nodes.new("ShaderNodeOutputMaterial"); e = nt.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = (*rgb, 1); e.inputs[1].default_value = 1.2
        t = nt.nodes.new("ShaderNodeBsdfTransparent"); mx = nt.nodes.new("ShaderNodeMixShader"); mx.inputs[0].default_value = alpha
        nt.links.new(t.outputs[0], mx.inputs[1]); nt.links.new(e.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], o.inputs[0])
    return m
K01 = flat("K01_proxy", (.95, .42, .08))
def k01(loc):
    w, l, h = 6.4, 11.55, 2.87; Vk = [(-w, -l, -h), (w, -l, -h), (w, l * .55, -h), (-w, l * .55, -h), (-w * .8, -l, h), (w * .8, -l, h), (w * .5, l * .2, h), (-w * .5, l * .2, h), (0, l, -h * .2)]
    Fk = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (3, 7, 4, 0), (2, 6, 8), (6, 7, 8), (7, 3, 8), (3, 2, 8)]
    m_ = bpy.data.meshes.new("k01"); m_.from_pydata(Vk, [], Fk); m_.materials.append(K01); o = bpy.data.objects.new("K01", m_); scn.collection.objects.link(o); o.location = loc; return o
k01((0, 0, -1.6 + 2.87)); k01((330, 40, 96)); k01((1050, 90, 140))                         # docked at 07 / beside the spine root / in front of the hub
PROXM = flat("Proxy_overlay", (1.0, .2, .1), alpha=.36)
for o in C["AGP006B_Collision"].objects: o.data.materials.clear(); o.data.materials.append(PROXM); o.hide_render = True
for o in C["AGP006B_LOD1"].objects: o.hide_render = True
sd = bpy.data.lights.new("Sun", "SUN"); sd.energy = 3.4; sd.angle = math.radians(2); so = bpy.data.objects.new("Sun", sd); scn.collection.objects.link(so)
so.rotation_euler = Vector((.5, .75, -.45)).to_track_quat("-Z", "Y").to_euler()
wd = bpy.data.worlds.new("W"); scn.world = wd; wd.use_nodes = True; wd.node_tree.nodes["Background"].inputs[0].default_value = (.3, .32, .34, 1); wd.node_tree.nodes["Background"].inputs[1].default_value = .85
scn.render.engine = "CYCLES"; scn.cycles.device = "CPU"; scn.cycles.samples = SAMPLES; scn.cycles.use_denoising = True; scn.cycles.denoiser = "OPENIMAGEDENOISE"
if hasattr(scn.cycles, "denoising_use_gpu"): scn.cycles.denoising_use_gpu = False
scn.view_settings.view_transform = "AgX"; scn.view_settings.look = "AgX - Base Contrast"; scn.render.resolution_x, scn.render.resolution_y, scn.render.resolution_percentage = 1600, 900, PCT
def cam(name, eye, tgt, hfov=50):
    cd = bpy.data.cameras.new(name); cd.clip_start = .1; cd.clip_end = 40000; cd.angle = math.radians(hfov)
    ob = bpy.data.objects.new(name, cd); scn.collection.objects.link(ob); ob.location = eye; ob.rotation_euler = (Vector(tgt) - Vector(eye)).to_track_quat("-Z", "Y").to_euler(); return ob
def shot(key, ob):
    scn.camera = ob; scn.render.filepath = os.path.join(OUT, "%s.png" % key); bpy.ops.render.render(write_still=True); print("RENDER", key)
VIEWS = {"far_station": cam("far", (-600, 1700, 420), (620, 0, 120), 55), "ring_front": cam("rf", (1050, 950, 140), (1050, 0, 140), 60),
         "habitat_close": cam("hc", (1330, 130, 410), (1248, 0, 338), 50), "spine_root": cam("sr", (225, 115, 62), (335, 0, 98), 62),
         "spine_node": cam("sn", (470, 125, 150), (526, 0, 117), 50), "hub_close": cam("hub", (1085, 165, 205), (1050, 0, 140), 55),
         "mast": cam("mast", (1455, 150, 205), (1360, 0, 140), 45), "above": cam("above", (650, -700, 1500), (700, 0, 100), 55),
         "underside": cam("under", (700, -650, -750), (700, 0, 100), 55)}
for k, ob in VIEWS.items(): shot(k, ob)
far = cam("lodcam", (-250, 2100, 520), (820, 0, 140), 34)
shot("lod0_far", far)
for o in C["AGP006B_LOD0"].objects: o.hide_render = o.name.replace("_LOD0", "_LOD1") in bpy.data.objects
for o in C["AGP006B_LOD1"].objects: o.hide_render = False
shot("lod1_far", far)
for o in C["AGP006B_LOD1"].objects: o.hide_render = True
for o in C["AGP006B_LOD0"].objects: o.hide_render = False
for o in C["AGP006B_Collision"].objects: o.hide_render = False
shot("collision_ring", VIEWS["ring_front"]); shot("collision_spine_root", VIEWS["spine_root"])
for o in C["AGP006B_Collision"].objects: o.hide_render = True
PAL = {"SpineInner": (.95, .55, .12), "SpineOuter": (.85, .75, .2), "RingArc_Far": (.2, .45, .85), "RingArc_Top": (.25, .7, .9), "RingArc_Near": (.15, .3, .65),
       "RingArc_Bottom": (.4, .55, .95), "RingHabitat_Far": (.75, .22, .25), "RingHabitat_Top": (.9, .35, .4), "RingHabitat_Near": (.6, .15, .2), "RingHabitat_Bottom": (.95, .5, .55),
       "RingHub": (.35, .75, .45), "RingSpokes": (.6, .35, .75), "RingMast": (.1, .9, .35)}
for o in C["AGP006B_LOD0"].objects:
    key = o.name.replace("SM_AGP006_Haven_", "").replace("_LOD0", ""); m = flat("PM_" + key, PAL[key], .25); o.data.materials.clear(); o.data.materials.append(m)
GREY = flat("PM_context", (.2, .2, .22))
for c in list(CA.values()) + [bpy.data.collections["Module_haven_city"]]:
    for o in c.objects:
        if o.type == "MESH": o.data.materials.clear(); o.data.materials.append(GREY)
shot("piece_map", VIEWS["far_station"]); shot("piece_map_ring", VIEWS["ring_front"])
json.dump({"views": list(VIEWS) + ["lod0_far", "lod1_far", "collision_ring", "collision_spine_root", "piece_map", "piece_map_ring"], "palette": PAL,
           "context": "ART-GP-006A LOD0 and the original hangar module (dark grey on the piece maps), read-only",
           "k01": "12.8 x 23.1 x 5.7 m proxies: docked at 07, beside the spine root (330, 40, 96), in front of the hub (1050, 90, 140)"},
          open(os.path.join(OUT, "renders.json"), "w"), indent=1)
print("RENDER_DONE")
