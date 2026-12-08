# ART-GP-007-P2 (Claude): put the p2_uv.py atlas UVs and the three P2 material slots on every LOD mesh, set shading (sharp above 35 deg,
# face-area weighted normals on bevelled fixed parts; moving parts keep the P1 mesh untouched), then bake ambient occlusion of the closed
# LOD0 assembly into the 2048 atlas with Cycles on the CPU (no GPU, no window).  Writes <out>/bake/ao.npy (float32, rows bottom-up) and
# <out>/p2_uv_ao.blend.
# Usage: blender -b <out>/p2_lods.blend --python p2_bake.py -- <out dir>
import bpy, bmesh, sys, os, json, math
import numpy as np
OUT = sys.argv[sys.argv.index("--") + 1:][0]; os.makedirs(os.path.join(OUT, "bake"), exist_ok=True)
bpy.context.preferences.filepaths.save_version = 0
SC = bpy.context.scene; UV = np.load(os.path.join(OUT, "uvs.npz"))
IDS = ["hull", "drive_l", "drive_r", "drive_main", "sensor", "power", "cooling_l", "cooling_r", "weapon_body", "weapon_barrels", "weapon_door_l", "weapon_door_r"]
MOVING = {"weapon_barrels", "weapon_door_l", "weapon_door_r"}; SLOTS = ["M_GP007_Exterior", "M_GP007_Recess", "M_GP007_Exhaust"]
AO = bpy.data.images.new("GP007_AO_bake", 2048, 2048, alpha=False, float_buffer=True); AO.colorspace_settings.name = "Non-Color"
MATS = []
for name in SLOTS:
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_backface_culling = True
    if m.node_tree is None: m.use_nodes = True
    nt = m.node_tree; img = nt.nodes.new("ShaderNodeTexImage"); img.name = "BAKE_TARGET"; img.image = AO; nt.nodes.active = img; MATS.append(m)
done = set()
for cid in IDS:
    for lod in range(3):
        ob = bpy.data.objects["SM_GP007_%s_LOD%d" % (cid, lod)]; me = ob.data; k = "%s_L%d" % (cid, lod)
        if me.name in done: continue
        done.add(me.name)
        mi = np.zeros(len(me.polygons), np.int64); me.polygons.foreach_get("material_index", mi)
        a = me.attributes.get("p1_role") or me.attributes.new("p1_role", 'INT', 'FACE'); a.data.foreach_set("value", mi)
        while me.uv_layers: me.uv_layers.remove(me.uv_layers[0])
        uvl = me.uv_layers.new(name="UVMap"); uvl.data.foreach_set("uv", UV[k + "_uv"].astype(np.float32).ravel())
        me.materials.clear()
        for m in MATS: me.materials.append(m)
        me.polygons.foreach_set("material_index", UV[k + "_slot"]); me.update()
        if cid not in MOVING:                                    # bevelled fixed parts: sharp > 35 deg, then face-area weighted normals (keep sharp)
            bm = bmesh.new(); bm.from_mesh(me); bm.normal_update()
            for f in bm.faces: f.smooth = True
            for e in bm.edges: e.smooth = len(e.link_faces) == 2 and e.calc_face_angle(math.pi) < math.radians(35.0)
            bm.to_mesh(me); bm.free(); me.update()
            md = ob.modifiers.new("wn", 'WEIGHTED_NORMAL'); md.mode = 'FACE_AREA'; md.weight = 50; md.keep_sharp = True; md.thresh = 0.01
            dg = bpy.context.evaluated_depsgraph_get(); dg.update(); me2 = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
            ob.modifiers.clear(); name = me.name; ob.data = me2; bpy.data.meshes.remove(me); me2.name = name; done.add(name)
            for m in MATS:
                if m.name not in me2.materials: me2.materials.append(m)
        print("UVSET", cid, lod, flush=True)
# ---------------------------------------------------------------- AO bake of the closed LOD0 assembly (CPU)
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.cycles.samples = 64; SC.cycles.use_denoising = False
W = SC.world or bpy.data.worlds.new("World"); SC.world = W; W.light_settings.distance = 120.0
for ob in bpy.data.objects:
    ob.hide_render = not (ob.type == 'MESH' and ob.name.endswith("_LOD0")); ob.select_set(ob.type == 'MESH' and ob.name.endswith("_LOD0"))
bpy.context.view_layer.objects.active = bpy.data.objects["SM_GP007_hull_LOD0"]
SC.render.bake.margin = 8; SC.render.bake.margin_type = 'EXTEND'; SC.render.bake.use_clear = True
bpy.ops.object.bake(type='AO', margin=8, use_clear=True, target='IMAGE_TEXTURES')
px = np.zeros(2048 * 2048 * 4, np.float32); AO.pixels.foreach_get(px); ao = px.reshape(2048, 2048, 4)[..., 0]
np.save(os.path.join(OUT, "bake", "ao.npy"), ao)
for m in MATS: nt = m.node_tree; nt.nodes.remove(nt.nodes["BAKE_TARGET"])
for ob in bpy.data.objects: ob.hide_render = False; ob.select_set(False)
bpy.data.images.remove(AO)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "p2_uv_ao.blend"), compress=True)
print("P2_BAKE_OK ao mean", float(ao.mean()), "min", float(ao.min()), flush=True)
