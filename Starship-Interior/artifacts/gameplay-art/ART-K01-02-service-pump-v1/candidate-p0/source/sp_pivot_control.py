# ART-K01-02 service pump candidate-p0 (Claude, MAIN590): pivot / transform control (ART-FUT-DETAIL-03 d03_pivot_control.py with the
# MAIN590 contract). Each ORIGINAL mesh of the twelve parts is rebuilt in Blender exactly the way sp_build.py writes the new parts
# (vertices relative to the contract origin in float64, one float32 rounding, object at the scene origin) and exported with the same
# export_scene.fbx settings; the raw result must reproduce the original batch FBX model: same vertex positions (float64 file values) and
# the same Lcl Translation / Rotation / Scaling. If it does, the new FBX (same path, same settings) carry the original pivot and parent
# transform. Nothing is written outside <out dir>.
# Usage: run_bl.ps1 -Script sp_pivot_control.py -ScriptArgs "<Starship-Unreal-Lab dir>|<out dir>"
import bpy, sys, os, json
import numpy as np
argv = sys.argv[sys.argv.index("--") + 1:]; LAB, OUT = argv[:2]; os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
from fbx_raw import model_mesh
import sp_config as C
SD = os.path.join(LAB, "SourceData"); CON = json.load(open(os.path.join(LAB, "Docs", "ArtContracts", C.CONTRACT), encoding="utf-8"))
REF = {p["id"]: p for p in CON["parts"]}; MAN = json.load(open(os.path.join(SD, "import-manifest.json"), encoding="utf-8")); PARTS = {p["id"]: p for p in MAN["parts"]}
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
SC = bpy.context.scene; REP = {"method": "original mesh -> sp_build.py vertex convention -> sp_build.py export settings -> raw compare with the batch FBX", "parts": {}}
def lclT(m): return {k: [round(float(x), 6) for x in m["lcl"].get(k, [0, 0, 0] if k != "Lcl Scaling" else [1, 1, 1])] for k in ("Lcl Translation", "Lcl Rotation", "Lcl Scaling")}
def export(o, path):                                         # identical to sp_build.py
    loc = o.location.copy(); o.location = (0, 0, 0)
    for x in list(SC.objects): x.select_set(False)
    o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'}, axis_forward='-Y', axis_up='Z', global_scale=1, apply_unit_scale=True,
                             apply_scale_options='FBX_SCALE_UNITS', bake_space_transform=False, use_mesh_modifiers=True, mesh_smooth_type='EDGE', use_tspace=True,
                             add_leaf_bones=False, bake_anim=False, path_mode='AUTO')
    o.location = loc
ok = True
for pid in CON["main"]["ids"] + CON["backup"]["ids"]:
    p = PARTS[pid]; m = model_mesh(os.path.join(SD, "FBX", p["fbx"]), pid); V = np.array(m["vertices"], float); O = np.array(REF[pid]["origin"])
    W = V * [100, -100, 100] + O                             # world UE cm, as sp_build.py loads the context
    rel = [((w[0] - O[0]) / 100.0, -(w[1] - O[1]) / 100.0, (w[2] - O[2]) / 100.0) for w in W]
    me = bpy.data.meshes.new(pid); me.from_pydata(rel, [], [tuple(t) for t in m["polygons"]]); me.update(); o = bpy.data.objects.new(pid, me); SC.collection.objects.link(o)
    o.location = (O[0] / 100.0, -O[1] / 100.0, O[2] / 100.0); path = os.path.join(OUT, pid + ".fbx"); export(o, path)
    r = model_mesh(path, pid); Vr = np.array(r["vertices"], float); d = float(np.abs(Vr - V).max()) if Vr.shape == V.shape else None
    same = lclT(r) == lclT(m); ok &= d is not None and d * 100 < 1e-4 and same
    REP["parts"][pid] = {"sourceId": REF[pid]["sourceId"], "maxVertexDiffCm": None if d is None else d * 100, "lclReexport": lclT(r), "lclBatch": lclT(m), "lclSame": same}
    os.remove(path); print("PIVOT", pid, REP["parts"][pid]["maxVertexDiffCm"], same, flush=True)
REP["pass"] = bool(ok); json.dump(REP, open(os.path.join(OUT, "pivot-control.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("PIVOT_CONTROL", "PASS" if ok else "FAIL", flush=True)
