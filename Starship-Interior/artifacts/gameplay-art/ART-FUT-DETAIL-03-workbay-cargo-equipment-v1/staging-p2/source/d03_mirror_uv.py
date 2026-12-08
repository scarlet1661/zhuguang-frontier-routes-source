# ART-FUT-DETAIL-03 (Claude): P2 starboard cabinet = exact mirror of the frozen P1 sample. P2 reuses atlas WorkbayA (contract: at most two
# 2K texture sets for the suite): every P2 LOD mesh is rebuilt from the same-part / same-LOD staging-p1 FBX, mirrored at y = 0 (vertices
# relative to the P2 contract origin in float64, one float32 rounding), triangle order reversed (the mirror flips handedness; normals stay
# outward), the UVs copied corner by corner: same triangulation and same UV layout as P1, so no island can overlap another. Smooth / sharp
# edges by the build rule (35 deg). Guard: every mirrored vertex must coincide with the P2 build mesh (d03_build.py design) within
# 1e-4 cm both ways, so the geometry is the P2 design, not a substitute. (A first try mapped UVs per triangle onto the P2 build mesh:
# where P2 split a quad on the other diagonal, the per-triangle ring-island cut of P1 made 849 px overlap; replaced by this.)
# Textures: byte copies of staging-p1/textures. Material slot MI_D03_WorkbayA_P2: same three maps; a separate instance only so the engine can
# switch the baked AO off on P2 (atlas A AO was baked in the P1 surroundings, where the pump stands in front of the cabinet; P2 has none).
# Then the FBX are re-exported with the build export settings and the textured .blend is saved.
# Usage: blender -b --factory-startup <p2 run>/blend/D03_Workbay_P2.blend --python d03_mirror_uv.py -- <Starship-Unreal-Lab dir> <fbx_raw dir> <staging-p1 dir> <p2 run dir>
import bpy, bmesh, sys, os, json, shutil, hashlib, math
import numpy as np
argv = sys.argv[sys.argv.index("--") + 1:]; LAB, FBXRAW, P1ST, RUN = argv[:4]
sys.path.insert(0, FBXRAW); sys.dont_write_bytecode = True
from fbx_raw import model_mesh
CON = json.load(open(os.path.join(LAB, "Docs", "ArtContracts", "ART-FUT-DETAIL-03-workbay-cargo-equipment.json"), encoding="utf-8")); REF = {p["id"]: p for p in CON["referenceParts"]}
IDS1, IDS2 = CON["groups"]["P1_port_service_cabinet"], CON["groups"]["P2_starboard_service_cabinet"]   # same contract order (d03_build.cabinet_set)
B1 = json.load(open(os.path.join(P1ST, "data", "build-report.json"), encoding="utf-8"))["parts"]; B2 = json.load(open(os.path.join(RUN, "data", "build-report.json"), encoding="utf-8"))["parts"]
SC = bpy.context.scene; REP = {"method": "see header", "source": "staging-p1 FBX (frozen)", "parts": {}}; SMOOTH = 35
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
MAT = bpy.data.materials["MI_D03_WorkbayA"]; MAT.name = "MI_D03_WorkbayA_P2"
def nn_dist(A, B):                                          # max over A of the distance to the nearest point of B
    out = 0.0
    for i in range(0, len(A), 512): out = max(out, float(np.sqrt(((A[i:i + 512, None] - B[None]) ** 2).sum(-1)).min(1).max()))
    return out
worst = 0.0
for p1, p2 in zip(IDS1, IDS2):
    O1, O2 = np.array(REF[p1]["origin"]), np.array(REF[p2]["origin"])
    for lod in range(3):
        n1, n2 = B1[p1]["lods"]["LOD%d" % lod]["name"], B2[p2]["lods"]["LOD%d" % lod]["name"]
        m = model_mesh(os.path.join(P1ST, "fbx", n1 + ".fbx"), n1); W1 = np.array(m["vertices"], float) * [100, -100, 100] + O1; T1 = np.array(m["polygons"], int)
        UV1 = np.array(m["uvs"]["UVMap"]).reshape(-1, 3, 2); W2 = W1 * [1, -1, 1]   # mirror at y = 0 (UE cm)
        o = bpy.data.objects[n2]; old = o.data; co = np.zeros(len(old.vertices) * 3); old.vertices.foreach_get("co", co)
        Wb = (co.reshape(-1, 3) + np.array(o.location)) * 100.0 * [1, -1, 1]   # the P2 build mesh in UE cm
        dev = max(nn_dist(W2, Wb), nn_dist(Wb, W2)); worst = max(worst, dev)
        if dev > 1e-4 or len(W2) != len(Wb) or len(T1) != len(old.polygons): raise RuntimeError("%s LOD%d: mirrored P1 mesh differs from the P2 build (%.2e cm, %d/%d verts, %d/%d tris)" % (p2, lod, dev, len(W2), len(Wb), len(T1), len(old.polygons)))
        me = bpy.data.meshes.new(n2); me.from_pydata([((w[0] - O2[0]) / 100.0, -(w[1] - O2[1]) / 100.0, (w[2] - O2[2]) / 100.0) for w in W2], [], [tuple(t[::-1]) for t in T1]); me.update()
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", UV1[:, ::-1].reshape(-1)); me.materials.append(MAT)
        bm = bmesh.new(); bm.from_mesh(me); bm.normal_update()
        for e in bm.edges: a = e.calc_face_angle(); e.smooth = a is not None and a < math.radians(SMOOTH)
        for f in bm.faces: f.smooth = True
        bm.to_mesh(me); bm.free(); me.update()
        sp = me.uv_layers.new(name="SourceProjection")      # SourceProjection by the convert_meshes.py rule (Unity axes), as d03_build.py
        for poly in me.polygons:
            nv = poly.normal; a = (abs(nv.y), abs(nv.z), abs(nv.x)); pair = (2, 1) if a[0] > a[1] and a[0] > a[2] else ((0, 1) if a[2] > a[1] else (0, 2))
            for li in poly.loop_indices:
                p = me.vertices[me.loops[li].vertex_index].co + o.location; uu = (-p.y, p.z, p.x); sp.data[li].uv = (uu[pair[0]], uu[pair[1]])
        o.data = me; bpy.data.meshes.remove(old)
        REP["parts"].setdefault(p2, {})["LOD%d" % lod] = {"p1Part": p1, "p1Mesh": n1, "triangles": len(T1), "maxDistanceToP2BuildCm": dev}
        print("MIRROR", n2, "<-", n1, len(T1), "tris, design match %.2e cm" % dev, flush=True)
REP["maxDistanceToP2BuildCm"] = worst
TEX = os.path.join(RUN, "final", "textures"); os.makedirs(TEX, exist_ok=True); REP["textures"] = {}
for f in sorted(os.listdir(os.path.join(P1ST, "textures"))):
    shutil.copy2(os.path.join(P1ST, "textures", f), os.path.join(TEX, f)); REP["textures"][f] = {"sha256": sha(os.path.join(TEX, f)), "sameAsStagingP1": sha(os.path.join(TEX, f)) == sha(os.path.join(P1ST, "textures", f))}
nt_ = MAT.node_tree
for n in list(nt_.nodes):
    if n.type not in ('OUTPUT_MATERIAL', 'BSDF_PRINCIPLED'): nt_.nodes.remove(n)
bs = next(n for n in nt_.nodes if n.type == 'BSDF_PRINCIPLED'); uvn = nt_.nodes.new("ShaderNodeUVMap"); uvn.uv_map = "UVMap"
def tex(key, space):
    im = bpy.data.images.load(os.path.join(TEX, "T_D03_WorkbayA_%s.png" % key)); im.colorspace_settings.name = space; im.filepath = "//../textures/T_D03_WorkbayA_%s.png" % key
    n = nt_.nodes.new("ShaderNodeTexImage"); n.image = im; n.interpolation = 'Linear'; nt_.links.new(uvn.outputs["UV"], n.inputs["Vector"]); return n
tb, tn, to = tex("BaseColor", 'sRGB'), tex("Normal", 'Non-Color'), tex("ORM", 'Non-Color'); nt_.links.new(tb.outputs["Color"], bs.inputs["Base Color"])
so = nt_.nodes.new("ShaderNodeSeparateColor"); nt_.links.new(to.outputs["Color"], so.inputs["Color"]); nt_.links.new(so.outputs[1], bs.inputs["Roughness"]); nt_.links.new(so.outputs[2], bs.inputs["Metallic"])
sn = nt_.nodes.new("ShaderNodeSeparateColor"); nt_.links.new(tn.outputs["Color"], sn.inputs["Color"]); inv = nt_.nodes.new("ShaderNodeMath"); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
nt_.links.new(sn.outputs[1], inv.inputs[1]); cn = nt_.nodes.new("ShaderNodeCombineColor"); nt_.links.new(sn.outputs[0], cn.inputs[0]); nt_.links.new(inv.outputs[0], cn.inputs[1]); nt_.links.new(sn.outputs[2], cn.inputs[2])
nm = nt_.nodes.new("ShaderNodeNormalMap"); nm.space = 'TANGENT'; nm.uv_map = "UVMap"; nt_.links.new(cn.outputs["Color"], nm.inputs["Color"]); nt_.links.new(nm.outputs["Normal"], bs.inputs["Normal"])
def export(o, path):                                        # identical settings to d03_build.py
    loc = o.location.copy(); o.location = (0, 0, 0)
    for x in list(SC.objects): x.select_set(False)
    o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'}, axis_forward='-Y', axis_up='Z', global_scale=1, apply_unit_scale=True,
                             apply_scale_options='FBX_SCALE_UNITS', bake_space_transform=False, use_mesh_modifiers=True, mesh_smooth_type='EDGE', use_tspace=True,
                             add_leaf_bones=False, bake_anim=False, path_mode='AUTO')
    o.location = loc
for p2 in IDS2:
    for lod in range(3): n2 = B2[p2]["lods"]["LOD%d" % lod]["name"]; export(bpy.data.objects[n2], os.path.join(RUN, "fbx", n2 + ".fbx"))
os.makedirs(os.path.join(RUN, "final", "blend"), exist_ok=True); os.makedirs(os.path.join(RUN, "final", "data"), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(RUN, "final", "blend", "D03_Workbay_P2.blend"), compress=True, relative_remap=False)
json.dump(REP, open(os.path.join(RUN, "final", "data", "uv-mirror-report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("D03_MIRROR_UV_OK", "design match %.2e cm" % worst, flush=True)
