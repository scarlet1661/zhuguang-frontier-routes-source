# ART-FUT-DETAIL-03 (Claude): survey pictures of the ORIGINAL parts of one group and their surroundings before modelling (Blender Cycles
# CPU, background, nothing saved). The originals are rebuilt straight from the batch FBX (fbx_raw, world UE cm = file x (100, -100, 100)
# + origin), every part whose box meets the region around the group, except the exterior hull. Each view twice: manifest colours, and
# coded (group targets orange, non-whitelist parts touching them blue, other whitelist groups green, everything else grey).
# Workbay review rig (used for every DETAIL-03 picture): ceiling area light over the service aisle, aisle-side fill, a soft rear rim;
# AgX, exposure 0. Survey only: not a comparison, not Unreal / GPU.
# Usage: blender -b --factory-startup --python d03_survey_render.py -- <Starship-Unreal-Lab dir> <fbx_raw dir> <inventory json> <out dir>
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]; LAB, FBXRAW, INVP, OUT = argv[:4]; os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, FBXRAW); sys.dont_write_bytecode = True
from fbx_raw import model_mesh
SD = os.path.join(LAB, "SourceData"); CON = json.load(open(os.path.join(LAB, "Docs", "ArtContracts", "ART-FUT-DETAIL-03-workbay-cargo-equipment.json"), encoding="utf-8"))
MAN = json.load(open(os.path.join(SD, "import-manifest.json"), encoding="utf-8")); PARTS = {p["id"]: p for p in MAN["parts"]}; MATS = {m["id"]: m for m in MAN["materials"]}
INV = json.load(open(INVP, encoding="utf-8")); TGT = set(INV["parts"]); ALL = {p["id"] for p in CON["referenceParts"]}
TOUCH = {n["with"] for r in INV["parts"].values() for n in r["neighbours"] if n["class"] == "contact" and not n["inWhitelist"]}
SC = bpy.context.scene; bpy.context.preferences.addons["cycles"].preferences.compute_device_type = 'NONE'
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.threads_mode = 'FIXED'; SC.render.threads = max(2, (os.cpu_count() or 4) // 2)
SC.cycles.samples = 24; SC.cycles.use_denoising = True; SC.cycles.denoiser = 'OPENIMAGEDENOISE'; SC.cycles.denoising_use_gpu = False
SC.view_settings.view_transform = 'AgX'; SC.view_settings.exposure = 0.0; SC.render.resolution_x, SC.render.resolution_y = 1280, 720
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
def B(ue): return Vector((ue[0] / 100.0, -ue[1] / 100.0, ue[2] / 100.0))
def srgb2lin(c): return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
lo = np.min([np.array(INV["parts"][p]["boundsMin"]) for p in TGT], 0) - [160, 60, 10]; hi = np.max([np.array(INV["parts"][p]["boundsMax"]) for p in TGT], 0) + [160, 330, 80]
CTX = [q for q, p in PARTS.items() if p.get("kind") != "label" and p.get("fbx") and (np.array(p["boundsMax"]) >= lo).all() and (np.array(p["boundsMin"]) <= hi).all()
       and not p["sourcePath"].startswith(("Kestrel/ExteriorP2", "Kestrel/HullArmor", "Kestrel/Canopy"))]
MC = {}
def srcmat(mid):
    if mid not in MC:
        m = MATS[mid]; mat = bpy.data.materials.new("SRC_" + mid); mat.use_nodes = True; bs = mat.node_tree.nodes["Principled BSDF"]
        bs.inputs["Base Color"].default_value = tuple(srgb2lin(m["color"][k]) for k in "rgb") + (1,); bs.inputs["Metallic"].default_value = m["metallic"]; bs.inputs["Roughness"].default_value = m["roughness"]; MC[mid] = mat
    return MC[mid]
def flat(name, rgb):
    m = bpy.data.materials.new(name); m.use_nodes = True; bs = m.node_tree.nodes["Principled BSDF"]; bs.inputs["Base Color"].default_value = rgb + (1,); bs.inputs["Roughness"].default_value = 0.7; return m
CODE = {"t": flat("CODE_target", (0.9, 0.35, 0.05)), "c": flat("CODE_touching", (0.1, 0.35, 0.9)), "w": flat("CODE_whitelist_other", (0.15, 0.6, 0.2)), "o": flat("CODE_other", (0.35, 0.36, 0.37))}
OBJ = {}
for q in sorted(CTX):
    p = PARTS[q]; m = model_mesh(os.path.join(SD, "FBX", p["fbx"]), q); V = np.array(m["vertices"], float) * [100, -100, 100] + p["origin"]
    me = bpy.data.meshes.new("SRC_%s_%s" % (q, p["name"])); me.from_pydata([tuple(B(v)) for v in V], [], [tuple(t) for t in m["polygons"]]); me.update()
    me.materials.append(srcmat(p["slots"][0]) if p.get("slots") and p["slots"][0] in MATS else CODE["o"]); o = bpy.data.objects.new(me.name, me); SC.collection.objects.link(o)
    OBJ[q] = (o, "t" if q in TGT else "c" if q in TOUCH else "w" if q in ALL else "o")
print("SURVEY context parts", len(CTX), flush=True)
w = SC.world or bpy.data.worlds.new("World"); SC.world = w; w.use_nodes = True; bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (0.030, 0.034, 0.040, 1)
RIG = (("L_aisle_ceiling", (-860, -110, 245), (-865, -205, 100), (2.4, 0.8), 160.0, (1.0, 0.97, 0.92)), ("L_aisle_fill", (-760, 40, 175), (-865, -204, 110), (1.0, 0.6), 45.0, (0.85, 0.92, 1.0)),
       ("L_rear_rim", (-990, -120, 210), (-865, -205, 110), (1.0, 0.4), 30.0, (0.9, 0.95, 1.0)))
for nm, ue, tg, sz, pw, col in RIG:
    ld = bpy.data.lights.new(nm, 'AREA'); ld.shape = 'RECTANGLE'; ld.size, ld.size_y = sz; ld.energy = pw; ld.color = col
    o = bpy.data.objects.new(nm, ld); SC.collection.objects.link(o); o.location = B(ue); o.rotation_euler = (B(tg) - o.location).to_track_quat('-Z', 'Y').to_euler()
VIEWS = {c["name"]: (c["eyeCm"], c["targetCm"], c["fov"]) for c in CON["cameras"]}
VIEWS.update({"walk_front_2m": ((-860, -10, 168), (-865, -205, 105), 60), "walk_oblique_fwd": ((-720, -60, 168), (-860, -205, 110), 60),
              "walk_oblique_aft": ((-1000, -60, 168), (-870, -205, 110), 60), "cylinder_close": ((-835, -120, 140), (-840, -204, 106), 45),
              "lower_bars_close": ((-865, -130, 70), (-865, -205, 40), 50)})
orig = {o.name: [s.material for s in o.material_slots] for o, _ in OBJ.values()}
for name, (eye, tgt, fov) in VIEWS.items():
    cd = bpy.data.cameras.new(name); cd.sensor_fit = 'HORIZONTAL'; cd.angle = math.radians(fov); cd.clip_start = 0.01; cd.clip_end = 60
    c = bpy.data.objects.new(name, cd); SC.collection.objects.link(c); c.location = B(eye); c.rotation_euler = (B(tgt) - c.location).to_track_quat('-Z', 'Y').to_euler(); SC.camera = c
    for coded in (False, True):
        for o, k in OBJ.values():
            for i, s in enumerate(o.material_slots): s.material = CODE[k] if coded else orig[o.name][i]
        SC.render.filepath = os.path.join(OUT, "survey_%s_%s.png" % (name, "coded" if coded else "plain")); bpy.ops.render.render(write_still=True); print("SURVEY", name, coded, flush=True)
json.dump({"views": VIEWS, "rig": RIG, "contextParts": len(CTX), "targets": sorted(TGT), "touchingNonWhitelist": sorted(TOUCH)}, open(os.path.join(OUT, "survey-log.json"), "w"), indent=1)
print("SURVEY_OK", flush=True)
