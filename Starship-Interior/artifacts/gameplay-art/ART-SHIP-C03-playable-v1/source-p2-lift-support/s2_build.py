# ART-SHIP-C03 cargo lift support candidate-p2 (Claude, MAIN455): Blender step. Builds and exports ONLY the eight new support files from s2.json.
# The frozen ship parts are rebuilt from the frozen layout data for the editable file and the two views; they are not exported.
# Conventions as before: UE cm, node at the ship origin, build frame (ue_x, -ue_y, ue_z), export axis_forward -Y / axis_up Z / unit scale 1,
# installed slot names, two UV channels in metres. The support pieces are wound outward in UE, so their faces are reversed for the build frame.
# Blender 5.2, background, CPU. Usage: run_bl.ps1 -Script s2_build.py -ScriptArgs "<work dir>|<ART-SHIP-C03-playable-v1 dir>|render"
import bpy, bmesh, sys, os, json, math
from mathutils import Vector, Matrix
ARGS = sys.argv[sys.argv.index('--') + 1:]; WORK, SHIP = ARGS[0], ARGS[1]; RENDER = 'render' in ARGS[2:]; jl = lambda p: json.load(open(p, encoding='utf-8'))
D = jl(os.path.join(WORK, 's2.json')); L0 = jl(os.path.join(SHIP, 'staging-p0', 'data', 'layout.json')); M0 = jl(os.path.join(SHIP, 'staging-p0', 'data', 'mechanisms.json'))['mechanisms']; M1 = jl(os.path.join(SHIP, 'candidate-p1-mechanisms', 'data', 'm1.json')); MP1 = jl(os.path.join(SHIP, 'candidate-p1-mechanisms', 'data', 'mechanisms-p1.json'))
SLOTS = {'mat_0028': ((0.278, 0.341, 0.369), 0.66, 0.0), 'mat_0004': ((0.612, 0.651, 0.624), 0.72, 0.0), 'mat_0000': ((0.094, 0.141, 0.157), 0.58, 0.0), 'mat_0003': ((0.53, 0.55, 0.55), 0.45, 1.0), 'M_Glass_TwoSided': ((0.03, 0.05, 0.065), 0.06, 0.0)}
def slot_of(file, name):                                                      # the rule of c3_build.py / m1_build.py for the frozen parts; the support files take their slot from s2.json
    if file in D['slots']: return D['slots'][file]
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
        b = len(V); V += [(x, -y, z) for x, y, z in p['V']]; s = slot_of(fname, p['name']); rev = p.get('woundOutwardIn') == 'UE'
        if s not in used: used.append(s)
        loft = bool(p.get('loft')) or p['name'].startswith(('hull_shell', 'inner_liner'))
        for i, f in enumerate(p['F']): F.append([b + k for k in (f[::-1] if rev else f)]); MI.append(used.index(s)); SM.append(i in p.get('smooth', []) or loft)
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
NEW = {}
for p in D['pieces']: NEW.setdefault(p['file'], []).append(p)
OBJ = {}; REP = {}
for fname, pieces in sorted(NEW.items()): OBJ[fname], REP[fname] = make(fname, pieces)
os.makedirs(os.path.join(WORK, 'fbx'), exist_ok=True); os.makedirs(os.path.join(WORK, 'blend'), exist_ok=True)
import io_scene_fbx.export_fbx_bin as fbx_export
fbx_export.units_blender_to_fbx_factor = lambda scene: 1.0
for fname, ob in OBJ.items():
    for o2 in bpy.data.objects: o2.select_set(False)
    ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=os.path.join(WORK, 'fbx', fname + '.fbx'), use_selection=True, use_active_collection=False, global_scale=1.0, apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Y', axis_up='Z',
                             use_space_transform=True, bake_space_transform=False, object_types={'MESH'}, use_mesh_modifiers=True, mesh_smooth_type='OFF', add_leaf_bones=False, bake_anim=False, path_mode='STRIP')
OLD = {}
for p in L0['pieces']:
    if p['file'] != 'SM_C03_Hull' and not p['file'].startswith('SM_C03_Gear_'): OLD.setdefault(p['file'], []).append(p)
for p in M1['pieces']: OLD.setdefault(p['file'], []).append(p)
OLD['SM_C03_Hull'] = M1['hull']['pieces']
CTX = bpy.data.collections.new('frozen_context_not_exported'); SC.collection.children.link(CTX)
for fname, pieces in sorted(OLD.items()): ob, _ = make(fname, pieces); SC.collection.objects.unlink(ob); CTX.objects.link(ob); OBJ[fname] = ob
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, 'blend', 'C03_lift_support_p2.blend'), compress=True)
json.dump({'blender': bpy.app.version_string, 'exported': REP, 'exportedTriangles': sum(r['triangles'] for r in REP.values()), 'contextNotExported': sorted(OLD)}, open(os.path.join(WORK, 'build-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1)
print('S2_BUILD exported', len(REP), 'tris', sum(r['triangles'] for r in REP.values()))
# ------------------------------------------------------------------ two CPU inspection views
if RENDER:
    SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.cycles.samples = 40; SC.cycles.use_adaptive_sampling = True; SC.cycles.use_denoising = True; SC.render.resolution_x, SC.render.resolution_y = 1600, 900; SC.render.image_settings.file_format = 'PNG'
    try: bpy.context.preferences.addons['cycles'].preferences.compute_device_type = 'NONE'
    except Exception: pass
    w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.21, 0.23, 0.25, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 1.0; SC.world = w
    gmat = bpy.data.materials.new('ground'); gmat.use_nodes = True; gmat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.05, 0.055, 0.06, 1); gmat.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .9
    gm = bpy.data.meshes.new('ground'); gm.from_pydata([(-9000, -9000, -260), (9000, -9000, -260), (9000, 9000, -260), (-9000, 9000, -260)], [], [[0, 1, 2, 3]]); gm.materials.append(gmat); SC.collection.objects.link(bpy.data.objects.new('ground', gm))
    bf = lambda p: (p[0], -p[1], p[2]); C = Matrix(((1, 0, 0, 0), (0, -1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))
    def setm(name, mat): OBJ[name].matrix_world = C @ Matrix(mat) @ C
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); cam.data.clip_start = 5; cam.data.clip_end = 30000; SC.collection.objects.link(cam); SC.camera = cam
    def look(eye, target, lens): cam.data.lens = lens; cam.location = bf(eye); cam.rotation_euler = (Vector(bf(target)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    def lights(spec):
        for o in [o for o in SC.objects if o.type == 'LIGHT']: bpy.data.objects.remove(o)
        for k, (pos, tgt, e, s) in enumerate(spec):
            d = bpy.data.lights.new('L%d' % k, 'AREA'); d.energy = e; d.size = s; o = bpy.data.objects.new('L%d' % k, d); o.location = bf(pos); o.rotation_euler = (Vector(bf(tgt)) - o.location).to_track_quat('-Z', 'Y').to_euler(); SC.collection.objects.link(o)
    DOORT = next(m for m in M0 if m['id'] == 'cargo_door_aft')['partTransforms']['SM_C03_CargoDoor_Aft']['t1']; RP = MP1['liftRamps']['ramps']; os.makedirs(os.path.join(WORK, 'views'), exist_ok=True)
    def pose(t, key, ground_ramp):
        u = max(0.0, min(1.0, (t - .5) / .5)); s = 260.0 * max(0.0, min(1.0, t / .5)); Tc = Matrix.Translation((0, -s, 0)); Tp = Matrix.Translation((0, -s, -230.0 * u))
        setm('SM_C03_CargoDoor_Aft', DOORT); OBJ['SM_C03_CargoLift_Carriage'].matrix_world = C @ Tc @ C; OBJ['SM_C03_CargoLift_Platform'].matrix_world = C @ Tp @ C
        for r in RP.values(): OBJ[r['file']].matrix_world = C @ (Tp @ Matrix(r['localToParent']['%.2f' % ground_ramp]) if 'Ground' in r['file'] else Tc) @ C
        for f, p in D['parts'].items(): setm(f, p['shipSpace'][key])
    target = (-880, -620, -140); L3 = [((-1500, -1500, 500), target, 2.6e8, 1500), ((-600, -1900, -60), target, 1.2e8, 1200), ((-1700, -500, -200), target, 6e7, 900)]
    # view 1: platform on the ground (t = 1), ground flap down, support fully open, seen from aft and outboard
    pose(1.0, '1.000', 1.0); lights(L3); look((-1330, -1180, -40), (-800, -610, -150), 42); SC.render.filepath = os.path.join(WORK, 'views', 'view-1-support-open-t1.png'); bpy.ops.render.render(write_still=True); print('S2_RENDER 1')
    # view 2: half way down (t = 0.75), the aft-side scissor seen square-on from aft
    pose(0.75, '0.750', 0.0); lights(L3); look((-1500, -600, -110), (-880, -600, -110), 60); SC.render.filepath = os.path.join(WORK, 'views', 'view-2-support-half-t075.png'); bpy.ops.render.render(write_still=True); print('S2_RENDER 2')
