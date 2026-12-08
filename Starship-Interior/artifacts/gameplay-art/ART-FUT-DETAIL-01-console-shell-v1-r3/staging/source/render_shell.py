# ART-FUT-DETAIL-01 console-shell-v1 (Claude): same-camera / same-exposure CPU previews of the ConsoleBridge shell.
# Cycles on CPU only (wireframe and normal views are Cycles emission materials too: no Workbench / EEVEE, so no GPU context).
# Context parts (inserts, returns, screen frame) are grey, read-only references from batch_000.fbx and are not exported.
# Usage: blender --background --factory-startup <ConsoleShell_v1.blend> --python render_shell.py -- <out dir> [--quick] [--lods <prefix>]
# r1: --lods renders only B LOD0 / LOD1 (beauty on every camera, wireframe and normal views), file names prefixed, so the frozen v1 .blend
#     (opened read-only, never saved) and the r1 .blend give same-camera, same-light, same-exposure pairs.
# r3: --sites adds the two repaired corners as close cameras (beauty, wireframe and normal views), for the frozen r1 / r2 and the r3 .blend.
import bpy, sys, os, json, math, time
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]; OUT = argv[0]; QUICK = "--quick" in argv; os.makedirs(OUT, exist_ok=True)
SC = bpy.context.scene; T0 = time.time(); LOG = {"quick": QUICK, "renders": []}
bpy.context.preferences.addons["cycles"].preferences.compute_device_type = 'NONE'
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.threads_mode = 'FIXED'; SC.render.threads = max(2, (os.cpu_count() or 4) // 2)
SC.cycles.use_denoising = True; SC.cycles.denoiser = 'OPENIMAGEDENOISE'; SC.cycles.denoising_use_gpu = False
SC.cycles.max_bounces = 4; SC.render.film_transparent = False
SC.view_settings.view_transform = 'AgX'; SC.view_settings.look = 'None'; SC.view_settings.exposure = 0.0; SC.view_settings.gamma = 1.0
SC.render.image_settings.file_format = 'PNG'; SC.render.image_settings.color_mode = 'RGB'
def B(ue): return Vector((ue[0] / 100.0, -ue[1] / 100.0, ue[2] / 100.0))
OB = {o.name: o for o in SC.objects}
A, L0, L1, L2 = OB["SM_ConsoleShell_A"], OB["SM_ConsoleShell_B_LOD0"], OB["SM_ConsoleShell_B_LOD1"], OB["SM_ConsoleShell_B_LOD2"]
ORIG = OB["REF_part_00076_ConsoleBridge_original"]; HP = [o for o in SC.objects if o.name.startswith("HP_")]
CTX = [o for o in SC.objects if o.name.startswith("REF_") and o is not ORIG]
SHELLS = [A, L0, L1, L2, ORIG]
# ---------------------------------------------------------------- lights (fixed for every render)
for o in [o for o in SC.objects if o.type in ('LIGHT', 'CAMERA')]: bpy.data.objects.remove(o, do_unlink=True)
w = SC.world or bpy.data.worlds.new("World"); SC.world = w; w.use_nodes = True
bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (0.030, 0.034, 0.040, 1); bg.inputs[1].default_value = 1.0
def area(name, ue, target_ue, size, power, color=(1, 1, 1)):
    ld = bpy.data.lights.new(name, 'AREA'); ld.shape = 'RECTANGLE'; ld.size, ld.size_y = size; ld.energy = power; ld.color = color
    o = bpy.data.objects.new(name, ld); SC.collection.objects.link(o); o.location = B(ue)
    o.rotation_euler = (B(target_ue) - o.location).to_track_quat('-Z', 'Y').to_euler(); return o
area("L_ceiling", (790, 0, 235), (820, 0, 95), (1.6, 0.9), 70.0, (1.0, 0.97, 0.92))
area("L_pilot_fill", (690, 40, 150), (800, -40, 95), (0.8, 0.6), 22.0, (0.85, 0.92, 1.0))
area("L_screen_rim", (900, 0, 140), (790, 0, 100), (1.2, 0.3), 14.0, (0.7, 0.85, 1.0))
LOG["lights"] = "ceiling area 70 W, pilot-side fill 22 W, screen-side rim 14 W, world 0.03; AgX, exposure 0 (same for every render)"
# ---------------------------------------------------------------- cameras (Unreal cm; horizontal FOV)
def cam(name, eye_ue, target_ue, hfov_deg):
    cd = bpy.data.cameras.new(name); cd.sensor_fit = 'HORIZONTAL'; cd.angle = math.radians(hfov_deg); cd.clip_start = 0.02; cd.clip_end = 50
    o = bpy.data.objects.new(name, cd); SC.collection.objects.link(o); o.location = B(eye_ue)
    o.rotation_euler = (B(target_ue) - o.location).to_track_quat('-Z', 'Y').to_euler(); return o
CAMS = {"seat": cam("CAM_seat", (725, 0, 187), (800, 0, 92), 76.0),                  # ArtRequests seat eye, aimed down at the console
        "seatLeft": cam("CAM_seatLeft", (725, 0, 187), (790, -130, 98), 76.0),         # same eye, head turned to the left wing
        "wingL34": cam("CAM_wingL34", (712, -70, 128), (770, -135, 94), 50.0),          # left wing front, three-quarter close view
        "centre": cam("CAM_centre", (745, 12, 112), (799, -10, 90), 45.0)}              # centre front panel and transition slope
# r3: --sites adds two close cameras (3 cm away, 10 deg) on the repaired corners, along their mean outward normal
SITES = {}
if "--sites" in argv:
    for nm, at, out in (("site_corner_y-182", (842.0, -181.98, 101.796), (0.73, -0.66, 0.2)), ("site_cut_x878.5", (878.495, 65.04, 93.998), (0.38, 0.07, 0.92))):
        o = Vector(out).normalized(); SITES[nm] = cam("CAM_" + nm, tuple(a + 3.0 * b for a, b in zip(at, o)), at, 10.0); SITES[nm].data.clip_start = 0.002
    CAMS.update(SITES)
LOG["cameras"] = {k: {"eyeUE": [round(v, 2) for v in (c.location.x * 100, -c.location.y * 100, c.location.z * 100)], "hfovDeg": round(math.degrees(c.data.angle), 1)} for k, c in CAMS.items()}
# ---------------------------------------------------------------- utility materials (wireframe, normal view)
def mat_wire():
    m = bpy.data.materials.new("VIEW_wire"); m.use_nodes = True; nt = m.node_tree; [nt.nodes.remove(n) for n in list(nt.nodes)]
    out = nt.nodes.new("ShaderNodeOutputMaterial"); wf = nt.nodes.new("ShaderNodeWireframe"); wf.use_pixel_size = True; wf.inputs[0].default_value = 1.0
    d = nt.nodes.new("ShaderNodeBsdfDiffuse"); d.inputs[0].default_value = (0.32, 0.34, 0.36, 1)
    e = nt.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = (1.0, 0.55, 0.1, 1); e.inputs[1].default_value = 3.0
    mx = nt.nodes.new("ShaderNodeMixShader"); nt.links.new(wf.outputs[0], mx.inputs[0]); nt.links.new(d.outputs[0], mx.inputs[1]); nt.links.new(e.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs[0]); return m
def mat_normal(src):
    # world-space shading normal as the material sees it (vertex normals + the variant's baked normal map), shown as 0.5 + 0.5 n
    m = src.copy(); m.name = "VIEW_normal_" + src.name; nt = m.node_tree
    bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    lk = bs.inputs["Normal"].links; nsrc = lk[0].from_socket if lk else nt.nodes.new("ShaderNodeNewGeometry").outputs["Normal"]
    vm = nt.nodes.new("ShaderNodeVectorMath"); vm.operation = 'MULTIPLY_ADD'; nt.links.new(nsrc, vm.inputs[0]); vm.inputs[1].default_value = (0.5, 0.5, 0.5); vm.inputs[2].default_value = (0.5, 0.5, 0.5)
    e = nt.nodes.new("ShaderNodeEmission"); nt.links.new(vm.outputs[0], e.inputs[0]); nt.links.new(e.outputs[0], out.inputs["Surface"]); return m
WIRE = mat_wire(); PREVMAT = {o.name: o.data.materials[0] for o in SHELLS}
NORMMAT = {o.name: mat_normal(PREVMAT[o.name]) for o in SHELLS}
def show(only, mode="beauty", context=True):
    for o in SHELLS + HP: o.hide_render = o is not only
    for o in CTX: o.hide_render = not context
    only.data.materials[0] = {"beauty": PREVMAT, "normal": NORMMAT}.get(mode, {}).get(only.name, WIRE)
    SC.world.node_tree.nodes[bg.name].inputs[1].default_value = 0.0 if mode == "normal" else 1.0
    for L in [o for o in SC.objects if o.type == 'LIGHT']: L.hide_render = mode == "normal"
def render(name, camname, obj, mode, samples, res):
    show(obj, mode, context=(mode == "beauty")); SC.camera = CAMS[camname]; SC.cycles.samples = samples
    SC.cycles.use_denoising = mode != "normal"
    SC.render.resolution_x, SC.render.resolution_y = res; SC.render.resolution_percentage = 100
    SC.render.filepath = os.path.join(OUT, name + ".png"); t = time.time(); bpy.ops.render.render(write_still=True)
    obj.data.materials[0] = PREVMAT[obj.name]
    LOG["renders"].append({"file": name + ".png", "camera": camname, "object": obj.name, "mode": mode, "samples": samples, "res": list(res), "seconds": round(time.time() - t, 1)})
    print("RENDER", name, round(time.time() - t, 1), flush=True)
S = 16 if QUICK else 128; R = (800, 450) if QUICK else (1600, 900); RW = (800, 450) if QUICK else (1280, 720)
LODS = argv[argv.index("--lods") + 1] if "--lods" in argv else None       # r1: only B LOD0 / LOD1, file names prefixed (v1 / r1), same cameras and lights
if LODS:
    LOG["mode"] = "B LOD0 / LOD1 only, prefix " + LODS
    for camname in SITES:
        for tag, obj in (("LOD0", L0), ("LOD1", L1)):
            render("wire_%s_%s_%s" % (camname, LODS, tag), camname, obj, "wire", 8 if QUICK else 16, RW)
            render("normal_%s_%s_%s" % (camname, LODS, tag), camname, obj, "normal", 4 if QUICK else 16, RW)
    for camname in CAMS:
        for tag, obj in (("LOD0", L0), ("LOD1", L1)): render("beauty_%s_%s_%s" % (camname, LODS, tag), camname, obj, "beauty", S, R)
    for tag, obj in (("LOD0", L0), ("LOD1", L1)):
        render("wire_wingL34_%s_%s" % (LODS, tag), "wingL34", obj, "wire", 8 if QUICK else 16, RW)
        render("wire_centre_%s_%s" % (LODS, tag), "centre", obj, "wire", 8 if QUICK else 16, RW)
        render("normal_wingL34_%s_%s" % (LODS, tag), "wingL34", obj, "normal", 4 if QUICK else 16, RW)
for camname in (CAMS if not LODS else ()):
    for tag, obj in (("original", ORIG), ("A", A), ("B", L0)): render("beauty_%s_%s" % (camname, tag), camname, obj, "beauty", S, R)
for tag, obj in ((("A", A), ("B_LOD0", L0), ("B_LOD1", L1), ("B_LOD2", L2)) if not LODS else ()):
    render("wire_wingL34_%s" % tag, "wingL34", obj, "wire", 8 if QUICK else 16, RW)
for tag, obj in ((("original", ORIG), ("A", A), ("B", L0)) if not LODS else ()):
    render("normal_wingL34_%s" % tag, "wingL34", obj, "normal", 4 if QUICK else 16, RW)
LOG["seconds"] = round(time.time() - T0, 1)
json.dump(LOG, open(os.path.join(OUT, "render-log.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("RENDER_SHELL_OK", LOG["seconds"], flush=True)
