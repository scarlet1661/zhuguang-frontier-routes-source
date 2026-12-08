# ART-GP-008-P1 (Claude): optional open cone for the thrust plume (end-on / chase views, where a plane billboard collapses to a line).
# No collision, no animation, one material, <= 256 triangles; pivot = nozzle exit centre, +X along the exhaust.  UVs map straight into
# one cell of the thrust flipbook: U = pivotU + x / cellLength (same placement as the sprite), V spans only the centre band 0.47-0.53, so
# the vertically symmetric frames wrap round the cone without a seam.  Native cm export as the P1 / P2 FBX (UnitScaleFactor 1,
# Blender -Y-forward axis convention, UE = file x (1, -1, 1)).
# Usage: blender --background --factory-startup --python gp008_cone.py -- <params json> <out dir>
import bpy, bmesh, sys, os, json, math
argv = sys.argv[sys.argv.index("--") + 1:]; PRM, OUT = argv[0], argv[1]
for d in ("fbx", "source"): os.makedirs(os.path.join(OUT, d), exist_ok=True)
bpy.context.preferences.filepaths.save_version = 0
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
SC = bpy.context.scene; SC.unit_settings.system = 'METRIC'; SC.unit_settings.scale_length = 0.01; SC.unit_settings.length_unit = 'CENTIMETERS'
E = json.load(open(PRM, encoding="utf-8"))["effects"]["thrust"]; C = E["coneMesh"]; n = C["segments"]; pu = E["pivot"][0]; L = E["cellLengthCm"]; v0, v1 = C["bandV"]
bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap"); rings = []
for x, r in zip(C["ringsXCm"], C["ringsRadiusCm"]):
    rings.append([bm.verts.new((x, r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n))) for i in range(n)])
for a, b in zip(range(len(rings) - 1), range(1, len(rings))):
    for i in range(n):
        j = (i + 1) % n; f = bm.faces.new((rings[a][i], rings[a][j], rings[b][j], rings[b][i])); f.smooth = True     # outward winding
        xs = (C["ringsXCm"][a], C["ringsXCm"][a], C["ringsXCm"][b], C["ringsXCm"][b]); vs = (v0 + (v1 - v0) * i / n, v0 + (v1 - v0) * (i + 1) / n) * 2
        for lp, x, v in zip(f.loops, xs, (vs[0], vs[1], vs[1], vs[0])): lp[uvl].uv = (pu + x / L, v)
me = bpy.data.meshes.new("SM_GP008_ThrustCone"); bm.to_mesh(me); bm.free(); me.update()
mat = bpy.data.materials.new("M_GP008_ThrustCone"); me.materials.append(mat)
ob = bpy.data.objects.new("SM_GP008_ThrustCone", me); SC.collection.objects.link(ob)
import io_scene_fbx.export_fbx_bin as fbx_export
fbx_export.units_blender_to_fbx_factor = lambda scene: 1.0
for x in SC.objects: x.select_set(False)
ob.select_set(True); bpy.context.view_layer.objects.active = ob
bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, "fbx", "SM_GP008_ThrustCone.fbx"), use_selection=True, object_types={'MESH'}, global_scale=1.0, apply_unit_scale=True,
                         apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Y', axis_up='Z', use_space_transform=True, bake_space_transform=False, use_mesh_modifiers=False,
                         mesh_smooth_type='FACE', use_tspace=False, use_triangles=True, add_leaf_bones=False, bake_anim=False, path_mode='STRIP', embed_textures=False)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "source", "GP008_thrust_cone.blend"), compress=True)
me.calc_loop_triangles(); print("GP008_CONE_OK triangles", len(me.loop_triangles), flush=True)
