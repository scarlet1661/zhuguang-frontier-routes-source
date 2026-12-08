# ART-GP-007-P2 (Claude): FBX export of every component LOD (native cm, UnitScaleFactor 1, Blender -Y-forward axis convention exactly as
# P1: UE = file x (1, -1, 1); each mesh at the scene origin with vertices relative to the frozen P1 pivot), lod-mapping.json,
# material-bindings.json, and the editable .blend with the texture set wired into the three slots (relative paths).
# FBX files carry the three slot names but no texture references (bindings come from material-bindings.json).  Moving parts keep the
# P1 mesh: one FBX serves LOD0-2 (explicit reuse).  Layout written to <out>/pkg/{fbx,textures,source}.
# Usage: blender -b <out>/p2_uv_ao.blend --python p2_export.py -- <out dir>|<kit dir>
import bpy, sys, os, json, shutil, hashlib
import numpy as np
from mathutils import Matrix
argv = sys.argv[sys.argv.index("--") + 1:]; OUT, KIT = argv[0], argv[1]; PKG = os.path.join(OUT, "pkg")
for d in ("fbx", "textures", "source"): os.makedirs(os.path.join(PKG, d), exist_ok=True)
bpy.context.preferences.filepaths.save_version = 0; SC = bpy.context.scene
IDS = ["hull", "drive_l", "drive_r", "drive_main", "sensor", "power", "cooling_l", "cooling_r", "weapon_body", "weapon_barrels", "weapon_door_l", "weapon_door_r"]
MOVING = {"weapon_barrels", "weapon_door_l", "weapon_door_r"}; SLOTS = ["M_GP007_Exterior", "M_GP007_Recess", "M_GP007_Exhaust"]
TEX = {"BaseColor": "T_GP007_BaseColor.png", "Normal": "T_GP007_Normal.png", "ORM": "T_GP007_ORM.png", "EmissiveMask": "T_GP007_EmissiveMask.png"}
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
for f in TEX.values(): shutil.copy2(os.path.join(OUT, "textures", f), os.path.join(PKG, "textures", f))
import io_scene_fbx.export_fbx_bin as fbx_export
fbx_export.units_blender_to_fbx_factor = lambda scene: 1.0     # native-cm scene: UnitScaleFactor exactly 1 (as P1 / g006 r2)
def export(ob, path):
    m = ob.matrix_world.copy(); ob.matrix_world = Matrix.Identity(4); bpy.context.view_layer.update()
    for x in SC.objects: x.select_set(False)
    ob.hide_set(False); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, use_active_collection=False, object_types={'MESH'}, global_scale=1.0, apply_unit_scale=True,
                             apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Y', axis_up='Z', use_space_transform=True, bake_space_transform=False,
                             use_mesh_modifiers=False, mesh_smooth_type='EDGE', use_tspace=True, use_triangles=True, use_custom_props=False,
                             add_leaf_bones=False, bake_anim=False, path_mode='STRIP', embed_textures=False)
    ob.matrix_world = m; bpy.context.view_layer.update()
for m in (bpy.data.materials[s] for s in SLOTS):                  # plain slots for the FBX (names only)
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type not in ('BSDF_PRINCIPLED', 'OUTPUT_MATERIAL'): nt.nodes.remove(n)
LM = {"schema": "gp007-lod-mapping/1", "status": "author LODs; screen-size thresholds are NOT set here (Codex verifies GPU transitions)", "components": {}}
for cid in IDS:
    LM["components"][cid] = {}; done = {}
    for lod in range(3):
        ob = bpy.data.objects["SM_GP007_%s_LOD%d" % (cid, lod)]; me = ob.data
        if me.name in done: LM["components"][cid]["LOD%d" % lod] = dict(done[me.name], reuseOf="LOD%d" % done[me.name]["lod"]); continue
        path = os.path.join(PKG, "fbx", "SM_GP007_%s_LOD%d.fbx" % (cid, lod)); export(ob, path)
        me.calc_loop_triangles(); mi = np.zeros(len(me.polygons), np.int64); me.polygons.foreach_get("material_index", mi)
        rec = {"fbx": "fbx/SM_GP007_%s_LOD%d.fbx" % (cid, lod), "sha256": sha(path), "triangles": len(me.loop_triangles), "vertices": len(me.vertices),
               "slots": [SLOTS[k] for k in sorted(set(mi.tolist()))], "lod": lod}
        done[me.name] = rec; LM["components"][cid]["LOD%d" % lod] = dict(rec)
        print("FBX", cid, lod, rec["triangles"], flush=True)
    for v in LM["components"][cid].values(): v.pop("lod", None)
LM["totals"] = {"LOD%d" % n: sum(LM["components"][c]["LOD%d" % n]["triangles"] for c in IDS) for n in range(3)}
LM["reuse"] = {c: [k for k, v in LM["components"][c].items() if "reuseOf" in v] for c in IDS if any("reuseOf" in v for v in LM["components"][c].values())}
json.dump(LM, open(os.path.join(PKG, "lod-mapping.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
# ---------------------------------------------------------------- material bindings (engine-facing contract)
def tex(k): p = os.path.join(PKG, "textures", TEX[k]); return {"path": "textures/" + TEX[k], "sha256": sha(p), "size": [2048, 2048]}
MB = {"schema": "gp007-material-bindings/1", "uv": {"channel": 0, "name": "UVMap", "lightmapUV": "not authored (let the importer generate one)"},
      "textureSets": {"T_GP007": {"BaseColor": dict(tex("BaseColor"), colorSpace="sRGB", ueSuggest={"sRGB": True, "compression": "Default"}),
                                  "Normal": dict(tex("Normal"), colorSpace="linear", convention="DirectX tangent space (green = -Y, UE default)", ueSuggest={"sRGB": False, "compression": "Normalmap"}),
                                  "ORM": dict(tex("ORM"), colorSpace="linear", channels={"R": "ambient occlusion", "G": "roughness", "B": "metallic"}, ueSuggest={"sRGB": False, "compression": "Masks"}),
                                  "EmissiveMask": dict(tex("EmissiveMask"), colorSpace="linear", channels={"L": "exhaust interior mask (0..1)"}, ueSuggest={"sRGB": False, "compression": "Grayscale"},
                                                       usedBy=["M_GP007_Exhaust"])}},
      "slots": {"M_GP007_Exterior": {"textureSet": "T_GP007", "blendMode": "Opaque", "twoSided": False, "scalarDefaults": {"RoughnessScale": 1.0, "MetallicScale": 1.0, "AOStrength": 1.0},
                                     "covers": "all outer surfaces: painted plate, drives, radiators, ID accents, opaque canopy glazing, barrels and bores"},
                "M_GP007_Recess": {"textureSet": "T_GP007", "blendMode": "Opaque", "twoSided": False, "scalarDefaults": {"RoughnessScale": 1.0, "MetallicScale": 1.0, "AOStrength": 1.0},
                                   "covers": "bay cavity, barrel ports, slide-rail pocket, door inner faces, main-drive neck"},
                "M_GP007_Exhaust": {"textureSet": "T_GP007", "blendMode": "Opaque", "twoSided": False, "scalarDefaults": {"RoughnessScale": 1.0, "MetallicScale": 1.0, "AOStrength": 1.0},
                                    "emissive": {"mask": "EmissiveMask", "colorLinear": [1.0, 0.45, 0.15], "gain": 0.0,
                                                 "note": "optional nozzle glow, off by default (gain 0); no particles, lights, distance formulas or gameplay-state authority"},
                                    "covers": "inner walls and throats of the three exhausts"}},
      "mapByName": "map imported slots by name; Unreal drops slots a LOD does not use",
      "components": {c: {k: v["slots"] for k, v in LM["components"][c].items()} for c in IDS},
      "markers": "unchanged P1 markers.json: thrust_*.forward is the exhaust direction, thrust force = -forward"}
json.dump(MB, open(os.path.join(PKG, "material-bindings.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
# ---------------------------------------------------------------- editable .blend: wire the texture set (relative paths), Blender-side green flip for preview
IMG = {k: bpy.data.images.load(os.path.join(PKG, "textures", f), check_existing=True) for k, f in TEX.items()}
for k in ("Normal", "ORM", "EmissiveMask"): IMG[k].colorspace_settings.name = "Non-Color"
for s in SLOTS:
    m = bpy.data.materials[s]; nt = m.node_tree; L = nt.links; bs = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    def node(t, x, y, img=None):
        n = nt.nodes.new(t); n.location = (x, y)
        if img: n.image = img
        return n
    bc, orm, nm = node("ShaderNodeTexImage", -900, 300, IMG["BaseColor"]), node("ShaderNodeTexImage", -900, 0, IMG["ORM"]), node("ShaderNodeTexImage", -900, -300, IMG["Normal"])
    L.new(bc.outputs["Color"], bs.inputs["Base Color"]); so = node("ShaderNodeSeparateColor", -600, 0); L.new(orm.outputs["Color"], so.inputs["Color"])
    L.new(so.outputs["Green"], bs.inputs["Roughness"]); L.new(so.outputs["Blue"], bs.inputs["Metallic"])
    sn = node("ShaderNodeSeparateColor", -600, -300); L.new(nm.outputs["Color"], sn.inputs["Color"]); inv = node("ShaderNodeMath", -420, -300); inv.operation = 'SUBTRACT'
    inv.inputs[0].default_value = 1.0; L.new(sn.outputs["Green"], inv.inputs[1]); cn = node("ShaderNodeCombineColor", -260, -300)
    L.new(sn.outputs["Red"], cn.inputs["Red"]); L.new(inv.outputs[0], cn.inputs["Green"]); L.new(sn.outputs["Blue"], cn.inputs["Blue"])
    nmap = node("ShaderNodeNormalMap", -100, -300); nmap.uv_map = "UVMap"; L.new(cn.outputs["Color"], nmap.inputs["Color"]); L.new(nmap.outputs["Normal"], bs.inputs["Normal"])
    nm.label = "DirectX normal (green flipped here for Blender)"
    if s == "M_GP007_Exhaust":
        em = node("ShaderNodeTexImage", -900, -600, IMG["EmissiveMask"]); L.new(em.outputs["Color"], bs.inputs["Emission Color"]); bs.inputs["Emission Strength"].default_value = 0.0
        em.label = "EmissiveMask (gain 0 = off)"
SRC_BLEND = os.path.join(PKG, "source", "GP007_P2_visual.blend")
bpy.ops.wm.save_as_mainfile(filepath=SRC_BLEND, compress=True, relative_remap=True); bpy.ops.file.make_paths_relative(); bpy.ops.wm.save_mainfile(compress=True)
for im in bpy.data.images: print("IMGPATH", im.name, im.filepath, flush=True)
print("P2_EXPORT_OK", LM["totals"], flush=True)
