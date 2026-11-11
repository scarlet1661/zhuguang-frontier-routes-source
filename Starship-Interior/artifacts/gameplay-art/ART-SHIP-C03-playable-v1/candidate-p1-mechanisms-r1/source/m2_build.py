# ART-SHIP-C03 mechanisms repair candidate-p1r1 (Claude): Blender step. Builds and exports ONLY the three changed files from m2.json:
# SM_C03_Interior (liner cut under the gear bays) and SM_C03_Gear_Nose_DoorA / DoorB (inner-face relief). No render.
# Same conventions as staging-p0 and candidate-p1: UE cm, node at the ship origin, build frame (ue_x, -ue_y, ue_z), export axis_forward -Y /
# axis_up Z / unit scale 1, installed slot names, two UV channels in metres.
# Blender 5.2, background, CPU. Usage: run_bl.ps1 -Script m2_build.py -ScriptArgs "<work dir>"
import bpy, bmesh, sys, os, json, math
ARGS = sys.argv[sys.argv.index('--') + 1:]; WORK = ARGS[0]; D = json.load(open(os.path.join(WORK, 'm2.json'), encoding='utf-8'))
SLOTS = {'mat_0028': ((0.278, 0.341, 0.369), 0.66, 0.0), 'mat_0004': ((0.612, 0.651, 0.624), 0.72, 0.0), 'mat_0000': ((0.094, 0.141, 0.157), 0.58, 0.0), 'mat_0003': ((0.53, 0.55, 0.55), 0.45, 1.0), 'M_Glass_TwoSided': ((0.03, 0.05, 0.065), 0.06, 0.0)}
def slot_of(file, name):                                                      # the rule of c3_build.py / m1_build.py, unchanged
    if file == 'SM_C03_Glass': return 'M_Glass_TwoSided'
    if name.startswith('gear_'): return 'mat_0000' if ('_pad' in name and 'lug' not in name) or '_door' in name else 'mat_0003'
    if name.endswith('_insulation') or name.startswith('cold_'): return 'mat_0004'
    if name.endswith('_dark') or name.startswith(('radiator', 'nozzle_lip', 'canopy', 'main_deck', 'flight_deck', 'stair_', 'robot_home')): return 'mat_0000'
    if name.startswith(('louvre', 'nozzle_', 'aux_exhaust', 'lift_', 'airstair_lower', 'instrument_')) or name.endswith('_service_panel') or '_frame_' in name: return 'mat_0003'
    return 'mat_0028'
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene; SC.unit_settings.system = 'METRIC'; SC.unit_settings.scale_length = 0.01; SC.unit_settings.length_unit = 'CENTIMETERS'
lin = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4; MATS = {}
for n, (rgb, rough, metal) in SLOTS.items():
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*[lin(c) for c in rgb], 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal; MATS[n] = m
def make(fname, pieces):
    V, F, MI, SM, used, weld = [], [], [], [], [], set()
    for p in pieces:
        b = len(V); V += [(x, -y, z) for x, y, z in p['V']]; s = slot_of(fname, p['name'])
        if s not in used: used.append(s)
        loft = p['name'].startswith(('hull_shell', 'inner_liner'))
        for i, f in enumerate(p['F']): F.append([b + k for k in f]); MI.append(used.index(s)); SM.append(i in p.get('smooth', []) or loft)
        if loft: weld.update(range(b, len(V)))
    me = bpy.data.meshes.new(fname); me.from_pydata(V, [], F); me.update()
    for poly, mi, s in zip(me.polygons, MI, SM): poly.material_index = mi; poly.use_smooth = s
    for s in used: me.materials.append(MATS[s])
    bm = bmesh.new(); bm.from_mesh(me)
    if weld: bm.verts.ensure_lookup_table(); bmesh.ops.remove_doubles(bm, verts=[bm.verts[i] for i in sorted(weld)], dist=0.01)
    loose = [v for v in bm.verts if not v.link_faces]
    if loose: bmesh.ops.delete(bm, geom=loose, context='VERTS')
    for e in bm.edges: e.smooth = len(e.link_faces) == 2 and all(f.smooth for f in e.link_faces) and e.calc_face_angle(0) < math.radians(15)
    bm.to_mesh(me); bm.free(); me.update()
    for nm in ('UVMap', 'UV1'):
        uv = me.uv_layers.new(name=nm)
        for poly in me.polygons:
            n = poly.normal; ax = max(range(3), key=lambda i: abs(n[i]))
            for li in poly.loop_indices: co = me.vertices[me.loops[li].vertex_index].co; pr = [(co[1], co[2]), (co[0], co[2]), (co[0], co[1])][ax]; uv.data[li].uv = (pr[0] / 100.0, pr[1] / 100.0)
    ob = bpy.data.objects.new(fname, me); SC.collection.objects.link(ob); return ob, {'pieces': len(pieces), 'triangles': sum(len(p.vertices) - 2 for p in me.polygons), 'vertices': len(me.vertices), 'slots': used}
NEW = {'SM_C03_Interior': D['interiorPieces'], **D['doorPieces']}; OBJ = {}; REP = {}
for fname, pieces in sorted(NEW.items()): OBJ[fname], REP[fname] = make(fname, pieces)
os.makedirs(os.path.join(WORK, 'fbx'), exist_ok=True); os.makedirs(os.path.join(WORK, 'blend'), exist_ok=True)
import io_scene_fbx.export_fbx_bin as fbx_export
fbx_export.units_blender_to_fbx_factor = lambda scene: 1.0
for fname, ob in OBJ.items():
    for o2 in bpy.data.objects: o2.select_set(False)
    ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=os.path.join(WORK, 'fbx', fname + '.fbx'), use_selection=True, use_active_collection=False, global_scale=1.0, apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Y', axis_up='Z',
                             use_space_transform=True, bake_space_transform=False, object_types={'MESH'}, use_mesh_modifiers=True, mesh_smooth_type='OFF', add_leaf_bones=False, bake_anim=False, path_mode='STRIP')
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, 'blend', 'C03_mechanisms_p1r1.blend'), compress=True)
json.dump({'blender': bpy.app.version_string, 'exported': REP}, open(os.path.join(WORK, 'build-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1); print('M2_BUILD exported', len(REP), 'tris', sum(r['triangles'] for r in REP.values()))
