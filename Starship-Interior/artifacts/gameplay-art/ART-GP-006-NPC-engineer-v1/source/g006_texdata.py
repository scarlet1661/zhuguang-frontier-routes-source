# ART-GP-006-NPC engineer v1 (Claude): texture inputs from the model blend - LOD0 triangles with UVs, rest positions (UE cm), smooth loop
# normals, material zone / part per face and the bone segments (npz), plus an ambient-occlusion bake of LOD0 in the bind pose (Cycles CPU).
# Usage: blender -b Engineer_model.blend --python g006_texdata.py -- <out dir> [ao samples]
import bpy, sys, os, math
import numpy as np
argv = sys.argv[sys.argv.index("--") + 1:]; OUT = argv[0]; AOS = int(argv[1]) if len(argv) > 1 else 64
os.makedirs(OUT, exist_ok=True); SC = bpy.context.scene
ob = bpy.data.objects["SK_Engineer_LOD0"]; me = ob.data; me.calc_loop_triangles()
V = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get("co", V); V = V.reshape(-1, 3) * [100.0, -100.0, 100.0]
T = np.zeros(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get("vertices", T); T = T.reshape(-1, 3)
TL = np.zeros(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get("loops", TL); TL = TL.reshape(-1, 3)
TP = np.zeros(len(me.loop_triangles), int); me.loop_triangles.foreach_get("polygon_index", TP)
UV = np.zeros(len(me.loops) * 2); me.uv_layers["UVMap"].data.foreach_get("uv", UV); UV = UV.reshape(-1, 2)
LN = np.zeros(len(me.loops) * 3); me.corner_normals.foreach_get("vector", LN); LN = LN.reshape(-1, 3) * [1.0, -1.0, 1.0]
ZN = np.zeros(len(me.polygons), int); me.attributes["zone"].data.foreach_get("value", ZN); SH = np.zeros(len(me.polygons), int); me.attributes["shell"].data.foreach_get("value", SH)
arm = bpy.data.objects["SK_Engineer"]; BN = [b.name for b in arm.data.bones]
BH = np.array([np.array(b.head_local) * [100, -100, 100] for b in arm.data.bones]); BT = np.array([np.array(b.tail_local) * [100, -100, 100] for b in arm.data.bones])
np.savez_compressed(os.path.join(OUT, "texdata.npz"), V=V, T=T, TL=TL, UV=UV, LN=LN, ZONE=ZN[TP], SHELL=SH[TP], BN=np.array(BN), BH=BH, BT=BT)
# ---------------------------------------------------------------- AO bake (bind pose, LOD0 only, 2048, linear)
bpy.context.preferences.addons["cycles"].preferences.compute_device_type = 'NONE'
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.threads_mode = 'FIXED'; SC.render.threads = max(2, (os.cpu_count() or 4) // 2); SC.cycles.samples = AOS
for o in SC.objects:
    if o.type == 'MESH': o.hide_render = (o.name != ob.name)
for m in list(ob.modifiers):
    if m.type == 'ARMATURE': m.show_render = False             # bake the bind pose exactly
img = bpy.data.images.new("AO", 2048, 2048, alpha=False, float_buffer=True); img.colorspace_settings.name = 'Non-Color'
mat = ob.data.materials[0]; nt = mat.node_tree; tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = img; nt.nodes.active = tn; tn.select = True
for x in SC.objects: x.select_set(False)
ob.hide_viewport = False; ob.select_set(True); bpy.context.view_layer.objects.active = ob
SC.world = SC.world or bpy.data.worlds.new("w")
bpy.ops.object.bake(type='AO', margin=16, margin_type='EXTEND', use_clear=True)
px = np.array(img.pixels[:]).reshape(2048, 2048, 4)[::-1, :, 0]   # row 0 = top (v = 1)
np.save(os.path.join(OUT, "ao.npy"), px.astype(np.float32))
print("G006_TEXDATA_OK", len(T), "tris", "ao mean", float(px.mean()), flush=True)
