# ART-FUT-DETAIL-03 (Claude): greybox review pictures of one group straight from its build .blend (opened read-only, never saved):
# per view the originals in manifest colours, the new LOD0 and LOD2 in one light clay material (form and assembly only, no texture), same
# camera / light rig / exposure (d03_groups.py RIGS / VIEWS; contract cameras from the contract). Blender Cycles CPU quick mode (32
# samples, denoised), then one labelled board per group. Not Unreal / GPU pictures and not a material comparison.
# Usage: blender -b --factory-startup <D03_Workbay_<TAG>.blend> --python d03_grey_render.py -- <Starship-Unreal-Lab dir> <TAG> <out dir>
import bpy, sys, os, json, math, time
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]; LAB, TAG, OUT = argv[:3]; os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
from d03_groups import RIGS, VIEWS
CON = json.load(open(os.path.join(LAB, "Docs", "ArtContracts", "ART-FUT-DETAIL-03-workbay-cargo-equipment.json"), encoding="utf-8"))
SC = bpy.context.scene; T0 = time.time(); LOG = {"renders": [], "note": "Blender Cycles CPU greybox pictures (clay on the new parts), not Unreal / GPU passes"}
bpy.context.preferences.addons["cycles"].preferences.compute_device_type = 'NONE'
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.threads_mode = 'FIXED'; SC.render.threads = max(2, (os.cpu_count() or 4) // 2)
SC.cycles.samples = 32; SC.cycles.use_denoising = True; SC.cycles.denoiser = 'OPENIMAGEDENOISE'; SC.cycles.denoising_use_gpu = False; SC.cycles.max_bounces = 4
SC.view_settings.view_transform = 'AgX'; SC.view_settings.exposure = 0.0; SC.render.image_settings.file_format = 'PNG'; SC.render.image_settings.color_mode = 'RGB'
def B(ue): return Vector((ue[0] / 100.0, -ue[1] / 100.0, ue[2] / 100.0))
w = SC.world or bpy.data.worlds.new("World"); SC.world = w; w.use_nodes = True; bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (0.030, 0.034, 0.040, 1)
for nm, ue, tg, sz, pw, col in RIGS[TAG]:
    ld = bpy.data.lights.new(nm, 'AREA'); ld.shape = 'RECTANGLE'; ld.size, ld.size_y = sz; ld.energy = pw; ld.color = col
    o = bpy.data.objects.new(nm, ld); SC.collection.objects.link(o); o.location = B(ue); o.rotation_euler = (B(tg) - o.location).to_track_quat('-Z', 'Y').to_euler()
names, extra = VIEWS[TAG]; V = {c["name"]: (c["eyeCm"], c["targetCm"], c["fov"], (1600, 900)) for c in CON["cameras"] if c["name"] in names}; V.update(extra)
clay = bpy.data.materials.new("VIEW_clay"); clay.use_nodes = True; bs = clay.node_tree.nodes["Principled BSDF"]; bs.inputs["Base Color"].default_value = (0.55, 0.56, 0.57, 1); bs.inputs["Roughness"].default_value = 0.6
def objs(c): cc = bpy.data.collections.get(c); return list(cc.objects) if cc else []
GROUPS = {k: objs(k) for k in ("SRC_Context", "SRC_%s_Original" % TAG, "%s_LOD0" % TAG, "%s_LOD1" % TAG, "%s_LOD2" % TAG)}
for c in ("%s_LOD1" % TAG, "%s_LOD2" % TAG): bpy.data.collections[c].hide_render = False
for k in ("%s_LOD0" % TAG, "%s_LOD1" % TAG, "%s_LOD2" % TAG):
    for o in GROUPS[k]: o.material_slots[0].material = clay
for name, (eye, tgt, fov, res) in V.items():
    cd = bpy.data.cameras.new(name); cd.sensor_fit = 'HORIZONTAL'; cd.angle = math.radians(fov); cd.clip_start = 0.01; cd.clip_end = 60
    c = bpy.data.objects.new(name, cd); SC.collection.objects.link(c); c.location = B(eye); c.rotation_euler = (B(tgt) - c.location).to_track_quat('-Z', 'Y').to_euler(); SC.camera = c
    SC.render.resolution_x, SC.render.resolution_y = res[0] // 2, res[1] // 2
    for v, key in (("before", "SRC_%s_Original" % TAG), ("LOD0", "%s_LOD0" % TAG), ("LOD2", "%s_LOD2" % TAG)):
        for g, ol in GROUPS.items():
            for o in ol: o.hide_render = g not in ("SRC_Context", key)
        f = "grey_%s_%s.png" % (name, v); SC.render.filepath = os.path.join(OUT, f); t = time.time(); bpy.ops.render.render(write_still=True)
        LOG["renders"].append({"file": f, "camera": name, "variant": v, "seconds": round(time.time() - t, 1)}); print("RENDER", f, round(time.time() - t, 1), flush=True)
    LOG.setdefault("cameras", {})[name] = {"eyeUeCm": eye, "targetUeCm": tgt, "hfovDeg": fov}
LOG["seconds"] = round(time.time() - T0, 1); json.dump(LOG, open(os.path.join(OUT, "grey-render-log.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("D03_GREY_RENDER_OK", len(LOG["renders"]), LOG["seconds"], flush=True)
