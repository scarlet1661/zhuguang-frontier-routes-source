# ART-SHIP-C03 playable greybox staging-p0 (Claude, MAIN449): Blender step. Reads layout.json (UE cm) and builds one object per FBX part, every
# node at the ship origin with identity transform (assembly positions are final UE cm, converted once). Build frame = (ue_x, -ue_y, ue_z): a
# quarter turn of the concept frame, so the concept winding is kept. Export as GP-011 / GP-012 / K-01 (axis_forward -Y, axis_up Z, unit scale 1).
# Slots are names of installed material instances; no texture. Optional: up to four CPU inspection views (Cycles, CPU device).
# Blender 5.2, background. Usage: run_bl.ps1 -Script c3_build.py -ScriptArgs "<work dir>|render"
import bpy, bmesh, sys, os, json, math
from mathutils import Vector, Matrix
ARGS = sys.argv[sys.argv.index('--') + 1:]; WORK = ARGS[0]; RENDER = 'render' in ARGS[1:]; D = json.load(open(os.path.join(WORK, 'layout.json'), encoding='utf-8'))
SLOTS = {'mat_0028': ((0.278, 0.341, 0.369), 0.66, 0.0), 'mat_0004': ((0.612, 0.651, 0.624), 0.72, 0.0), 'mat_0000': ((0.094, 0.141, 0.157), 0.58, 0.0), 'mat_0003': ((0.53, 0.55, 0.55), 0.45, 1.0), 'M_Glass_TwoSided': ((0.03, 0.05, 0.065), 0.06, 0.0)}
def slot_of(file, name):
    if file == 'SM_C03_Glass': return 'M_Glass_TwoSided'
    if name.endswith('_insulation') or name.startswith('cold_'): return 'mat_0004'
    if name.endswith('_dark') or (name.startswith(('radiator', 'nozzle_lip', 'canopy', 'main_deck', 'flight_deck', 'stair_', 'robot_home', 'gear_')) and not name.endswith('_strut')): return 'mat_0000'
    if name.startswith(('louvre', 'nozzle_', 'aux_exhaust', 'lift_', 'airstair_lower', 'instrument_')) or name.endswith(('_strut', '_service_panel')) or '_frame_' in name: return 'mat_0003'
    return 'mat_0028'
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene; SC.unit_settings.system = 'METRIC'; SC.unit_settings.scale_length = 0.01; SC.unit_settings.length_unit = 'CENTIMETERS'
lin = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4; MATS = {}
for n, (rgb, rough, metal) in SLOTS.items():
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*[lin(c) for c in rgb], 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal; MATS[n] = m
FILES = {}
for p in D['pieces']: FILES.setdefault(p['file'], []).append(p)
OBJ = {}; REP = {}
for fname, pieces in sorted(FILES.items()):
    V, F, MI, SM, used, weld = [], [], [], [], [], set()
    for p in pieces:
        b = len(V); V += [(x, -y, z) for x, y, z in p['V']]; s = slot_of(fname, p['name'])
        if s not in used: used.append(s)
        for i, f in enumerate(p['F']): F.append([b + k for k in f]); MI.append(used.index(s)); SM.append(i in p['smooth'] or p['name'].startswith(('hull_shell', 'inner_liner')))
        if p['name'].startswith(('hull_shell', 'inner_liner')): weld.update(range(b, len(V)))
    me = bpy.data.meshes.new(fname); me.from_pydata(V, [], F); me.update()
    for poly, mi, s in zip(me.polygons, MI, SM): poly.material_index = mi; poly.use_smooth = s
    for s in used: me.materials.append(MATS[s])
    bm = bmesh.new(); bm.from_mesh(me)
    if weld: bm.verts.ensure_lookup_table(); bmesh.ops.remove_doubles(bm, verts=[bm.verts[i] for i in sorted(weld)], dist=0.01)
    for e in bm.edges:                                                     # smooth only between two smooth faces that meet at less than 15 degrees
        e.smooth = len(e.link_faces) == 2 and all(f.smooth for f in e.link_faces) and e.calc_face_angle(0) < math.radians(15)
    bm.to_mesh(me); bm.free(); me.update()
    for nm in ('UVMap', 'UV1'):                                             # box projection in metres on both channels (the installed M_Industrial reads the second)
        uv = me.uv_layers.new(name=nm)
        for poly in me.polygons:
            n = poly.normal; ax = max(range(3), key=lambda i: abs(n[i]))
            for li in poly.loop_indices: co = me.vertices[me.loops[li].vertex_index].co; pr = [(co[1], co[2]), (co[0], co[2]), (co[0], co[1])][ax]; uv.data[li].uv = (pr[0] / 100.0, pr[1] / 100.0)
    ob = bpy.data.objects.new(fname, me); SC.collection.objects.link(ob); OBJ[fname] = ob
    REP[fname] = {'pieces': len(pieces), 'triangles': sum(len(p.vertices) - 2 for p in me.polygons), 'vertices': len(me.vertices), 'slots': used, 'openPieces': sorted(p['name'] for p in pieces if p['open'])}
# outward check for convex pieces (build frame): every face normal points away from its piece centre. Loft pieces are checked against the hull axis in c3_check.py.
os.makedirs(os.path.join(WORK, 'fbx'), exist_ok=True); os.makedirs(os.path.join(WORK, 'blend'), exist_ok=True)
import io_scene_fbx.export_fbx_bin as fbx_export
fbx_export.units_blender_to_fbx_factor = lambda scene: 1.0
for fname, ob in OBJ.items():
    for o2 in bpy.data.objects: o2.select_set(False)
    ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=os.path.join(WORK, 'fbx', fname + '.fbx'), use_selection=True, use_active_collection=False, global_scale=1.0, apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Y', axis_up='Z',
                             use_space_transform=True, bake_space_transform=False, object_types={'MESH'}, use_mesh_modifiers=True, mesh_smooth_type='OFF', add_leaf_bones=False, bake_anim=False, path_mode='STRIP')
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, 'blend', 'C03_playable_greybox.blend'), compress=True)
json.dump({'blender': bpy.app.version_string, 'files': REP, 'totalTriangles': sum(r['triangles'] for r in REP.values()), 'slots': sorted({s for r in REP.values() for s in r['slots']})}, open(os.path.join(WORK, 'build-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1)
print('C3_BUILD files', len(REP), 'tris', sum(r['triangles'] for r in REP.values()), 'slots', sorted({s for r in REP.values() for s in r['slots']}))
# ------------------------------------------------------------------ four CPU inspection views
if RENDER:
    M = json.load(open(os.path.join(WORK, 'data', 'mechanisms.json'), encoding='utf-8'))['mechanisms']                 # written by c3_check.py; run it before rendering
    SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.cycles.samples = 40; SC.cycles.use_adaptive_sampling = True; SC.cycles.use_denoising = True; SC.render.resolution_x, SC.render.resolution_y = 1600, 900; SC.render.image_settings.file_format = 'PNG'
    try: bpy.context.preferences.addons['cycles'].preferences.compute_device_type = 'NONE'
    except Exception: pass
    w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.21, 0.23, 0.25, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 1.0; SC.world = w
    def plain(name, rgb, rough=.8, alpha=1.0):
        m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Alpha'].default_value = alpha; return m
    GM = plain('ground', (0.05, 0.055, 0.06), .9); CHK = plain('checker', (0.85, 0.42, 0.08), .6); CAP = plain('capsule', (0.1, 0.62, 0.58), .6)
    gz = D['levels']['groundZ']; gm = bpy.data.meshes.new('ground'); gm.from_pydata([(-9000, -9000, gz), (9000, -9000, gz), (9000, 9000, gz), (-9000, 9000, gz)], [], [[0, 1, 2, 3]]); gm.materials.append(GM); ground = bpy.data.objects.new('ground', gm); SC.collection.objects.link(ground)
    def bf(p): return (p[0], -p[1], p[2])                                   # UE cm -> build frame
    def cube(name, lo, hi, mat):
        me = bpy.data.meshes.new(name); xs = (lo[0], hi[0]); ys = (-hi[1], -lo[1]); zs = (lo[2], hi[2]); V = [(x, y, z) for z in zs for y in ys for x in xs]
        me.from_pydata(V, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]); me.materials.append(mat); o = bpy.data.objects.new(name, me); SC.collection.objects.link(o); return o
    def capsule(name, p, mat=CAP, r=32, hh=89):
        me = bpy.data.meshes.new(name); bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=8, radius=r)
        for v in bm.verts: v.co.z += (hh - r) if v.co.z > 0 else -(hh - r)
        bm.to_mesh(me); bm.free(); me.materials.append(mat); o = bpy.data.objects.new(name, me); o.location = bf((p[0], p[1], p[2] + hh)); SC.collection.objects.link(o); return o
    def pose(t_by_id):
        for m in M:
            t = t_by_id.get(m['id'], 0.0)
            for part, key in m['partTransforms'].items():
                a, b = key['t0'], key['t1']; mid = key.get('tMid'); tm = key.get('midAt', .5)
                def lerpm(A, B, s): return [[A[i][j] + (B[i][j] - A[i][j]) * s for j in range(4)] for i in range(4)]
                if key.get('exact') and 0 < t < 1: mat = key['exact']['%.2f' % t] if '%.2f' % t in key['exact'] else (b if t > .5 else a)
                else: mat = a if t <= 0 else b if t >= 1 else (lerpm(a, mid, t / tm) if mid and t <= tm else lerpm(mid, b, (t - tm) / (1 - tm)) if mid else lerpm(a, b, t))
                U = Matrix(mat); C = Matrix(((1, 0, 0, 0), (0, -1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1))); OBJ[part].matrix_world = C @ U @ C
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); cam.data.clip_start = 20; cam.data.clip_end = 30000; SC.collection.objects.link(cam); SC.camera = cam
    def look(eye, target, lens=45):
        cam.data.lens = lens; cam.location = bf(eye); cam.rotation_euler = (Vector(bf(target)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    def lights(eye):
        for o in [o for o in SC.objects if o.type == 'LIGHT']: bpy.data.objects.remove(o)
        for k, (dx, dy, dz, e, s) in enumerate(((.5, -.7, 1800, 2.2e8, 2500), (.9, .6, 700, 6e7, 3000), (-.8, -.4, 1500, 9e7, 2500))):
            d = bpy.data.lights.new('L%d' % k, 'AREA'); d.energy = e; d.size = s; o = bpy.data.objects.new('L%d' % k, d); o.location = bf((eye[0] * dx - eye[1] * dy * .3, eye[1] * dx + eye[0] * dy * .3, dz)); o.rotation_euler = (Vector((0, 0, 100)) - o.location).to_track_quat('-Z', 'Y').to_euler(); SC.collection.objects.link(o)
    os.makedirs(os.path.join(WORK, 'views'), exist_ok=True); extra = []
    def shot(name, eye, target, lens, poses, hide=(), props=()):
        pose(poses)
        for n, o in OBJ.items(): o.hide_render = n in hide
        for o in extra: bpy.data.objects.remove(o)
        extra.clear(); extra.extend(p() for p in props); lights(eye); look(eye, target, lens); SC.render.filepath = os.path.join(WORK, 'views', name + '.png'); bpy.ops.render.render(write_still=True); print('C3_RENDER', name)
    ALLUP = {'gear_nose': 1.0, 'gear_main_left': 1.0, 'gear_main_right': 1.0}; LANDED = {}
    Lf = D['layout']['lift']; mk = D['markers']; PE = (200, 180, 200)
    shot('view-1-whole-ship-flight', (2600, -2300, 1300), (-250, 0, 120), 50, ALLUP, hide=('SM_C03_Gear_Nose', 'SM_C03_Gear_MainLeft', 'SM_C03_Gear_MainRight'))
    ground.hide_render = True
    shot('view-2-cutaway-access', (300, 600, 3300), (-250, 60, 0), 38, LANDED, hide=('SM_C03_Hull', 'SM_C03_Glass', 'SM_C03_CargoDoor_Aft', 'SM_C03_CargoDoor_Fore', 'SM_C03_AirlockStair', 'SM_C03_AirlockStair_Lower', 'SM_C03_Gear_Nose', 'SM_C03_Gear_MainLeft', 'SM_C03_Gear_MainRight'),
         props=[lambda n=n: capsule('cap_' + n, mk[n]['position']) for n in ('repair_cooling_a', 'repair_cooling_b', 'repair_drive_left', 'robot_home', 'airlock_inside')] + [lambda: cube('env_aisle', (-560 - PE[0] / 2, -285 - PE[1] / 2, D['levels']['deckZ']), (-560 + PE[0] / 2, -285 + PE[1] / 2, D['levels']['deckZ'] + PE[2]), CHK)])
    ground.hide_render = False
    gl = mk['cargo_lift_ground']['position']
    shot('view-3-landed-cargo', (-1500, -2600, 500), (-650, -500, -60), 40, {'cargo_door_aft': 1.0, 'cargo_door_fore': 1.0, 'cargo_lift': 1.0}, props=[lambda: cube('env_lift', (gl[0] - 100, gl[1] - 90, gl[2]), (gl[0] + 100, gl[1] + 90, gl[2] + 200), CHK), lambda: capsule('cap_ground', (gl[0] + 330, gl[1] - 60, gz))])
    ao = mk['airlock_outside']['position']
    shot('view-4-boarding', (1500, 2500, 300), (160, 520, -60), 40, {'airlock_stair': 1.0, 'airlock_inner_door': 1.0}, props=[lambda: capsule('cap_out', (ao[0], ao[1], gz)), lambda: capsule('cap_in', mk['airlock_inside']['position'])])
