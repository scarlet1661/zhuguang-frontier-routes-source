# ART-SHIP-C03 lift carriage repair candidate-p2-lift-support-r1 (Claude, MAIN456): Blender step. Builds and exports ONLY SM_C03_CargoLift_Carriage
# from c2.json (two channel beams + the frozen bridge plate). The eight frozen support meshes are added to the editable file for reference, not exported.
# Conventions as before: UE cm, node at the ship origin, build frame (ue_x, -ue_y, ue_z), export axis_forward -Y / axis_up Z / unit scale 1,
# slot mat_0003 as the original carriage, two UV channels in metres. Pieces wound outward in UE get their faces reversed for the build frame.
# Blender 5.2, background, CPU, no render. Usage: run_bl.ps1 -Script c2_build.py -ScriptArgs "<work dir>|<ART-SHIP-C03-playable-v1 dir>"
import bpy, sys, os, json
ARGS = sys.argv[sys.argv.index('--') + 1:]; WORK, SHIP = ARGS[0], ARGS[1]; jl = lambda p: json.load(open(p, encoding='utf-8')); D = jl(os.path.join(WORK, 'c2.json')); S2 = jl(os.path.join(SHIP, 'candidate-p2-lift-support', 'data', 's2.json'))
SLOTS = {'mat_0000': ((0.094, 0.141, 0.157), 0.58, 0.0), 'mat_0003': ((0.53, 0.55, 0.55), 0.45, 1.0)}
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene; SC.unit_settings.system = 'METRIC'; SC.unit_settings.scale_length = 0.01; SC.unit_settings.length_unit = 'CENTIMETERS'
lin = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4; MATS = {}
for n, (rgb, rough, metal) in SLOTS.items():
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*[lin(c) for c in rgb], 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal; MATS[n] = m
def make(fname, pieces, slot):
    V, F = [], []
    for p in pieces:
        b = len(V); V += [(x, -y, z) for x, y, z in p['V']]; rev = p.get('woundOutwardIn') == 'UE'
        for f in p['F']: F.append([b + k for k in (f[::-1] if rev else f)])
    me = bpy.data.meshes.new(fname); me.from_pydata(V, [], F); me.update(); me.materials.append(MATS[slot])
    for poly in me.polygons: poly.material_index = 0; poly.use_smooth = False
    for nm in ('UVMap', 'UV1'):
        uv = me.uv_layers.new(name=nm)
        for poly in me.polygons:
            n = poly.normal; ax = max(range(3), key=lambda i: abs(n[i]))
            for li in poly.loop_indices: co = me.vertices[me.loops[li].vertex_index].co; pr = [(co[1], co[2]), (co[0], co[2]), (co[0], co[1])][ax]; uv.data[li].uv = (pr[0] / 100.0, pr[1] / 100.0)
    ob = bpy.data.objects.new(fname, me); SC.collection.objects.link(ob); return ob, {'pieces': len(pieces), 'triangles': sum(len(p.vertices) - 2 for p in me.polygons), 'vertices': len(me.vertices), 'slots': [slot]}
ob, rep = make('SM_C03_CargoLift_Carriage', D['pieces'], 'mat_0003')
os.makedirs(os.path.join(WORK, 'fbx'), exist_ok=True); os.makedirs(os.path.join(WORK, 'blend'), exist_ok=True)
import io_scene_fbx.export_fbx_bin as fbx_export
fbx_export.units_blender_to_fbx_factor = lambda scene: 1.0
ob.select_set(True); bpy.context.view_layer.objects.active = ob
bpy.ops.export_scene.fbx(filepath=os.path.join(WORK, 'fbx', 'SM_C03_CargoLift_Carriage.fbx'), use_selection=True, use_active_collection=False, global_scale=1.0, apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Y', axis_up='Z',
                         use_space_transform=True, bake_space_transform=False, object_types={'MESH'}, use_mesh_modifiers=True, mesh_smooth_type='OFF', add_leaf_bones=False, bake_anim=False, path_mode='STRIP')
CTX = bpy.data.collections.new('frozen_support_reference_not_exported'); SC.collection.children.link(CTX); SUP = {}
for p in S2['pieces']: SUP.setdefault(p['file'], []).append(p)
for f, pcs in sorted(SUP.items()): o, _ = make(f, pcs, S2['slots'][f]); SC.collection.objects.unlink(o); CTX.objects.link(o)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, 'blend', 'C03_lift_carriage_p2r1.blend'), compress=True)
json.dump({'blender': bpy.app.version_string, 'exported': {'SM_C03_CargoLift_Carriage': rep}, 'referenceNotExported': sorted(SUP)}, open(os.path.join(WORK, 'build-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1); print('C2_BUILD tris', rep['triangles'])
