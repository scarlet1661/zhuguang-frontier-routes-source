# ART-K01-02 candidate-casing-p1 (Claude, MAIN739, concept C2): same-camera / same-exposure CPU author previews (Blender Cycles, not Unreal / GPU).
# Scene: the pc_build.py blend (MAIN590 editable scene with the installed MAIN592 pump, the DETAIL-03 P1 neighbours, the C-02 socket and cartridge placed
# from WayfarerPumpCorePresentation.cpp). Rig, world and exposure of MAIN590 sp_render.py (sp_config.WORKBAY_RIG, AgX, exposure 0, 96 samples).
# Cameras of MAIN739 (WayfarerPumpCore737Audit.inl): service (-760, -47, 167) -> (-870, -180, 132), 1280 x 720, cartridge seated (pump-ready);
# withdraw (-819, -90, 169) -> (-873, -177, 146), 1920 x 1080, cartridge lifted to Z 158.519, yaw 180 (pump-withdraw of PumpMount739r1 captures.json).
# Variants: before = installed part_01700 (MAIN592), after = C2 candidate LOD0; both on the Codex C2 base (PumpMount739r1 part_01693 LOD0) when given.
# Everything else identical. A first-hit id map per frame counts pixels.
# Usage: run_bl.ps1 -Blend <run>/blend/K0102_PumpCasing_C2.blend -Script pc2_render.py -ScriptArgs "<out>|<source-p0 dir>|[samples]|[cams]|[mount LOD0 fbx]"
import bpy, sys, os, json, math, time
import numpy as np
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]; OUT, SP0 = argv[:2]; SAMPLES = int(argv[2]) if len(argv) > 2 else 96; ONLY = argv[3].split(",") if len(argv) > 3 and argv[3] else None; os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, SP0); sys.dont_write_bytecode = True
import sp_config as C0
SC = bpy.context.scene; LOG = {"renders": [], "note": "Blender Cycles CPU author previews, not Unreal / GPU pictures"}
bpy.context.preferences.addons["cycles"].preferences.compute_device_type = 'NONE'
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.threads_mode = 'FIXED'; SC.render.threads = 4
SC.cycles.denoiser = 'OPENIMAGEDENOISE'; SC.cycles.denoising_use_gpu = False; SC.cycles.max_bounces = 4; SC.cycles.samples = SAMPLES; SC.cycles.use_denoising = True; SC.cycles.seed = 0
SC.view_settings.view_transform = 'AgX'; SC.view_settings.look = 'None'; SC.view_settings.exposure = 0.0; SC.view_settings.gamma = 1.0
SC.render.image_settings.file_format = 'PNG'; SC.render.image_settings.color_mode = 'RGB'
def B(ue): return Vector((ue[0] / 100.0, -ue[1] / 100.0, ue[2] / 100.0))
w = SC.world or bpy.data.worlds.new("World"); SC.world = w; w.use_nodes = True; bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (0.030, 0.034, 0.040, 1)
for nm, ue, tg, sz, pw, col in C0.WORKBAY_RIG:
    ld = bpy.data.lights.new(nm, 'AREA'); ld.shape = 'RECTANGLE'; ld.size, ld.size_y = sz; ld.energy = pw; ld.color = col
    o = bpy.data.objects.new(nm, ld); SC.collection.objects.link(o); o.location = B(ue); o.rotation_euler = (B(tg) - o.location).to_track_quat('-Z', 'Y').to_euler()
# one added soft light over the pump top (identical in every frame): the MAIN590 rig leaves the casing top under the screen black, while the ordinary
# captures (PumpCore738r3) show it lit; without it the seat and lid edge cannot be judged
ld = bpy.data.lights.new("PumpTopFill", 'AREA'); ld.shape = 'DISK'; ld.size = 0.35; ld.energy = 25.0; ld.color = (1.0, 0.97, 0.92)
o = bpy.data.objects.new("PumpTopFill", ld); SC.collection.objects.link(o); o.location = B((-835, -150, 175)); o.rotation_euler = (B((-862, -183, 140)) - o.location).to_track_quat('-Z', 'Y').to_euler()
LOG["addedLight"] = {"name": "PumpTopFill", "ue": [-835, -150, 175], "target": [-862, -183, 140], "disk m": 0.35, "W": 25.0}
CAMS = {"service": ((-760, -47, 167), (-870, -180, 132), (1280, 720), "REF_Core_ready"), "withdraw": ((-819, -90, 169), (-873, -177, 146), (1920, 1080), "REF_Core_lifted")}
LOG["cameras"] = {k: {"eye": v[0], "target": v[1], "resolution": v[2], "hfov": 76, "core": v[3]} for k, v in CAMS.items()}; LOG["rig"] = C0.WORKBAY_RIG
# installed state (desktop MAIN592 / MAIN738): context, labels, the installed main LOD0, the backup originals (backup was not installed), the assembly
SHOWN = {"SRC_Context", "SRC_Labels", "MAIN_LOD0", "SRC_BACKUP_Original", "REF_Assembly", "C2CASING_LOD0"}
for c in bpy.data.collections:
    vis = c.name in SHOWN; c.hide_render = not vis; c.hide_viewport = not vis
    for o in c.objects: o.hide_render = not vis; o.hide_viewport = not vis
LOG["shownCollections"] = sorted(SHOWN)
INST = [o for o in bpy.data.collections["MAIN_LOD0"].objects if "1697" in o.name][0]
NEW = bpy.data.collections["C2CASING_LOD0"].objects[0]
for l in (1, 2):
    for o in bpy.data.collections["C2CASING_LOD%d" % l].objects: o.hide_render = True; o.hide_viewport = True
# Codex C2 base (PumpMount739r1 part_01693 LOD0) replaces the MAIN592 body in BOTH variants: the comparison is "C2 base + installed casing" vs
# "C2 base + C2 casing". Imported with Blender's FBX importer (same axis settings as the export), placed at the part origin, slot = the installed MI.
MOUNT = argv[4] if len(argv) > 4 and argv[4] else None
if MOUNT:
    BODY = [o for o in bpy.data.collections["MAIN_LOD0"].objects if "1690" in o.name][0]; BODY.hide_render = BODY.hide_viewport = True
    before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=MOUNT, axis_forward='-Y', axis_up='Z', use_custom_normals=True)
    MB = [o for o in bpy.data.objects if o not in before and o.type == 'MESH'][0]
    for c in list(MB.users_collection): c.objects.unlink(MB)
    bpy.data.collections["MAIN_LOD0"].objects.link(MB); MB.location = BODY.location.copy(); MB.data.materials.clear(); MB.data.materials.append(BODY.data.materials[0]); MB.name = "C2BASE_part_01693_LOD0"
    bpy.context.view_layer.update(); V = np.array([tuple(MB.matrix_world @ v.co) for v in MB.data.vertices]) * 100; V[:, 1] *= -1
    from mathutils.bvhtree import BVHTree
    def T(o): mw = o.matrix_world; return BVHTree.FromPolygons([mw @ v.co for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons])
    tb = T(MB); ov = {}
    for o in [INST] + [bpy.data.collections["C2CASING_LOD%d" % l].objects[0] for l in range(3)]: ov[o.name] = len(tb.overlap(T(o)))
    LOG["mount"] = {"fbx": MOUNT, "replaces": BODY.name, "ueMin": V.min(0).round(2).tolist(), "ueMax": V.max(0).round(2).tolist(), "overlapTrianglePairs": ov}
    print("PC_MOUNT", json.dumps(LOG["mount"]), flush=True)
# pump-withdraw in the PumpMount739r1 capture holds the cartridge at Z 158.519 (captures.json); the build placed it at Socket + 17 = 161
LIFT = bpy.data.objects["REF_Core_lifted"]; LIFT.location.z += (158.519 - 161.0) / 100.0; LOG["liftedCoreZ"] = 158.519
SOCK = bpy.data.objects["REF_Socket"]
for cname, (eye, tgt, res, core) in CAMS.items():
    if ONLY and cname not in ONLY: continue
    cd = bpy.data.cameras.new(cname); cd.sensor_fit = 'HORIZONTAL'; cd.angle = math.radians(76.0); cd.clip_start = 0.01; cd.clip_end = 60
    cam = bpy.data.objects.new(cname, cd); SC.collection.objects.link(cam); cam.location = B(eye); cam.rotation_euler = (B(tgt) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    for cn in ("REF_Core_ready", "REF_Core_lifted"): o = bpy.data.objects[cn]; o.hide_render = o.hide_viewport = cn != core
    for v in ("before", "after"):
        INST.hide_render = INST.hide_viewport = v == "after"; NEW.hide_render = NEW.hide_viewport = v == "before"
        SC.camera = cam; SC.render.resolution_x, SC.render.resolution_y = res; SC.render.resolution_percentage = 100
        name = "PC_%s_%s_%d" % (cname, v, res[1]); SC.render.filepath = os.path.join(OUT, name + ".png"); t = time.time(); bpy.ops.render.render(write_still=True)
        # id map: first hit per pixel in the casing's screen box (geometry only)
        bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); W, H = res; fr = [cam.matrix_world @ p for p in cam.data.view_frame(scene=SC)]; tr, br, bl, tl = fr; e = cam.matrix_world.translation
        ids = np.full((H // 2, W // 2), -1, np.int32); table = {}
        for y in range(0, H, 2):
            L = tl.lerp(bl, (y + 0.5) / H); R = tr.lerp(br, (y + 0.5) / H)
            for x in range(0, W, 2):
                d = (L.lerp(R, (x + 0.5) / W) - e).normalized(); hit, _, _, _, ob, _ = SC.ray_cast(dg, e, d)
                if hit: ids[y // 2, x // 2] = table.setdefault(ob.name, len(table))
        np.savez_compressed(os.path.join(OUT, name + "_ids.npz"), ids=ids); json.dump({vv: kk for kk, vv in table.items()}, open(os.path.join(OUT, name + "_ids.json"), "w"))
        LOG["renders"].append({"file": name + ".png", "camera": cname, "variant": v, "seconds": round(time.time() - t, 1), "samples": SAMPLES}); print("PC_RENDER", name, flush=True)
json.dump(LOG, open(os.path.join(OUT, "render-log.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1); print("PC_RENDER_OK", flush=True)
