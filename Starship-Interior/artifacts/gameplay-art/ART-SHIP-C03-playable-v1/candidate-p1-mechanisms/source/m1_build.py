# ART-SHIP-C03 mechanisms increment candidate-p1 (Claude, MAIN452): Blender step. Builds and exports ONLY the changed or new parts from m1.json:
# the hull with three belly openings, five parts per landing gear, three lift ramp flaps. The untouched staging-p0 parts are rebuilt from the
# frozen layout.json for context and for the views, and are not exported again. Same conventions as staging-p0: UE cm, every node at the ship
# origin, build frame (ue_x, -ue_y, ue_z), export axis_forward -Y / axis_up Z / unit scale 1, installed slot names, two UV channels in metres.
# Blender 5.2, background, CPU. Usage: run_bl.ps1 -Script m1_build.py -ScriptArgs "<work dir>|<staging-p0 dir>|render"
import bpy, bmesh, sys, os, json, math
from mathutils import Vector, Matrix
ARGS = sys.argv[sys.argv.index('--') + 1:]; WORK, P0 = ARGS[0], ARGS[1]; RENDER = 'render' in ARGS[2:]; D = json.load(open(os.path.join(WORK, 'm1.json'), encoding='utf-8')); L0 = json.load(open(os.path.join(P0, 'data', 'layout.json'), encoding='utf-8')); M0 = json.load(open(os.path.join(P0, 'data', 'mechanisms.json'), encoding='utf-8'))['mechanisms']
SLOTS = {'mat_0028': ((0.278, 0.341, 0.369), 0.66, 0.0), 'mat_0004': ((0.612, 0.651, 0.624), 0.72, 0.0), 'mat_0000': ((0.094, 0.141, 0.157), 0.58, 0.0), 'mat_0003': ((0.53, 0.55, 0.55), 0.45, 1.0), 'M_Glass_TwoSided': ((0.03, 0.05, 0.065), 0.06, 0.0)}
def slot_of(file, name):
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
def make(fname, pieces, keep=None):
    V, F, MI, SM, used, weld = [], [], [], [], [], set()
    for p in pieces:
        b = len(V); V += [(x, -y, z) for x, y, z in p['V']]; s = slot_of(fname, p['name'])
        if s not in used: used.append(s)
        loft = p.get('loft') or p['name'].startswith(('hull_shell', 'inner_liner'))
        for i, f in enumerate(p['F']):
            if keep and not keep(p, f): continue
            F.append([b + k for k in f]); MI.append(used.index(s)); SM.append(i in p.get('smooth', []) or loft)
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
NEW['SM_C03_Hull'] = D['hull']['pieces']; OBJ = {}; REP = {}
for fname, pieces in sorted(NEW.items()): OBJ[fname], REP[fname] = make(fname, pieces)
os.makedirs(os.path.join(WORK, 'fbx'), exist_ok=True); os.makedirs(os.path.join(WORK, 'blend'), exist_ok=True)
import io_scene_fbx.export_fbx_bin as fbx_export
fbx_export.units_blender_to_fbx_factor = lambda scene: 1.0
for fname, ob in OBJ.items():
    for o2 in bpy.data.objects: o2.select_set(False)
    ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=os.path.join(WORK, 'fbx', fname + '.fbx'), use_selection=True, use_active_collection=False, global_scale=1.0, apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Y', axis_up='Z',
                             use_space_transform=True, bake_space_transform=False, object_types={'MESH'}, use_mesh_modifiers=True, mesh_smooth_type='OFF', add_leaf_bones=False, bake_anim=False, path_mode='STRIP')
# context: the untouched staging-p0 parts, for the editable file and the views only
OLD = {}
for p in L0['pieces']:
    if p['file'] != 'SM_C03_Hull' and not p['file'].startswith('SM_C03_Gear_'): OLD.setdefault(p['file'], []).append(p)
CTX = bpy.data.collections.new('staging_p0_context_not_exported'); SC.collection.children.link(CTX)
for fname, pieces in sorted(OLD.items()): ob, _ = make(fname, pieces); SC.collection.objects.unlink(ob); CTX.objects.link(ob); OBJ[fname] = ob
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, 'blend', 'C03_mechanisms_p1.blend'), compress=True)
json.dump({'blender': bpy.app.version_string, 'exported': REP, 'exportedTriangles': sum(r['triangles'] for r in REP.values()), 'contextNotExported': sorted(OLD)}, open(os.path.join(WORK, 'build-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1)
print('M1_BUILD exported', len(REP), 'tris', sum(r['triangles'] for r in REP.values()))
# ------------------------------------------------------------------ three CPU inspection views
if RENDER:
    SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.cycles.samples = 40; SC.cycles.use_adaptive_sampling = True; SC.cycles.use_denoising = True; SC.render.resolution_x, SC.render.resolution_y = 1600, 900; SC.render.image_settings.file_format = 'PNG'
    try: bpy.context.preferences.addons['cycles'].preferences.compute_device_type = 'NONE'
    except Exception: pass
    w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.21, 0.23, 0.25, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 1.0; SC.world = w
    def plain(name, rgb, rough=.8):
        m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough; return m
    GM = plain('ground', (0.05, 0.055, 0.06), .9); CHK = plain('checker', (0.85, 0.42, 0.08), .6); CAP = plain('capsule', (0.1, 0.62, 0.58), .6); LOW = plain('low_headroom', (0.75, 0.12, 0.08), .7)
    gz = -260.0; gm = bpy.data.meshes.new('ground'); gm.from_pydata([(-9000, -9000, gz), (9000, -9000, gz), (9000, 9000, gz), (-9000, 9000, gz)], [], [[0, 1, 2, 3]]); gm.materials.append(GM); ground = bpy.data.objects.new('ground', gm); SC.collection.objects.link(ground)
    bf = lambda p: (p[0], -p[1], p[2]); C = Matrix(((1, 0, 0, 0), (0, -1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))
    def setm(name, mat): OBJ[name].matrix_world = C @ Matrix(mat) @ C
    def cube(name, lo, hi, mat):
        me = bpy.data.meshes.new(name); xs = (lo[0], hi[0]); ys = (-hi[1], -lo[1]); zs = (lo[2], hi[2]); V = [(x, y, z) for z in zs for y in ys for x in xs]
        me.from_pydata(V, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]); me.materials.append(mat); o = bpy.data.objects.new(name, me); SC.collection.objects.link(o); return o
    def capsule(name, p, r=32, hh=89):
        me = bpy.data.meshes.new(name); bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=8, radius=r)
        for v in bm.verts: v.co.z += (hh - r) if v.co.z > 0 else -(hh - r)
        bm.to_mesh(me); bm.free(); me.materials.append(CAP); o = bpy.data.objects.new(name, me); o.location = bf((p[0], p[1], p[2] + hh)); SC.collection.objects.link(o); return o
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); cam.data.clip_start = 20; cam.data.clip_end = 30000; SC.collection.objects.link(cam); SC.camera = cam
    def look(eye, target, lens, up='Y'): cam.data.lens = lens; cam.location = bf(eye); cam.rotation_euler = (Vector(bf(target)) - cam.location).to_track_quat('-Z', up).to_euler()
    def lights(eye, zs=(1800, 700, 1500)):
        for o in [o for o in SC.objects if o.type == 'LIGHT']: bpy.data.objects.remove(o)
        for k, (dx, dy, dz, e, s) in enumerate(((.5, -.7, zs[0], 2.2e8, 2500), (.9, .6, zs[1], 6e7, 3000), (-.8, -.4, zs[2], 9e7, 2500))):
            d = bpy.data.lights.new('L%d' % k, 'AREA'); d.energy = e; d.size = s; o = bpy.data.objects.new('L%d' % k, d); o.location = bf((eye[0] * dx - eye[1] * dy * .3, eye[1] * dx + eye[0] * dy * .3, dz)); o.rotation_euler = (Vector((0, 0, 0)) - o.location).to_track_quat('-Z', 'Y').to_euler(); SC.collection.objects.link(o)
    I4 = [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]]; P0T = {p: m['partTransforms'][p] for m in M0 for p in m['movingParts']}
    def reset():
        for o in OBJ.values(): o.matrix_world = Matrix(I4); o.hide_render = False
    def gear(t):
        for g in D['gear'].values():
            for part, ms in g['shipSpace'].items(): setm(part, ms['%.2f' % t])
    def ramps(deck_t, ground_t, lift_t):
        tr = Matrix.Translation((0, -260.0 * min(lift_t / .5, 1), 0)); low = Matrix.Translation((0, 0, -230.0 * max(0, (lift_t - .5) / .5)))
        for name, r in D['liftRamps']['ramps'].items():
            t = ground_t if name.endswith('ground') else deck_t; loc = Matrix(r['localToParent']['%.2f' % t]); par = (low @ tr) if name.endswith('ground') else tr; OBJ[r['file']].matrix_world = C @ par @ loc @ C
    os.makedirs(os.path.join(WORK, 'views'), exist_ok=True); extra = []
    def shot(name, eye, target, lens, props=(), up='Y', zs=(1800, 700, 1500)):
        for o in extra: bpy.data.objects.remove(o)
        extra.clear(); extra.extend(p() for p in props); lights(eye, zs); look(eye, target, lens, up); SC.render.filepath = os.path.join(WORK, 'views', name + '.png'); bpy.ops.render.render(write_still=True); print('M1_RENDER', name)
    MK = json.load(open(os.path.join(P0, 'data', 'markers.json'), encoding='utf-8'))['markers']
    # view 1 (backup): a real cutaway. Hull, glass, doors, gear and the upper liner are left out; the liner is kept only below 60 cm above the deck as a low outline.
    reset(); gear(0.0); ramps(1.0, 0.0, 0.0)
    for n in ('SM_C03_Hull', 'SM_C03_Glass', 'SM_C03_CargoDoor_Aft', 'SM_C03_CargoDoor_Fore', 'SM_C03_AirlockStair', 'SM_C03_AirlockStair_Lower', 'SM_C03_Interior') + tuple(n for n in OBJ if n.startswith('SM_C03_Gear_')): OBJ[n].hide_render = True
    cut, _ = make('cutaway_interior', OLD['SM_C03_Interior'], keep=lambda p, f: p['name'] != 'inner_liner' or max(p['V'][i][2] for i in f) <= 30.0); OBJ['cutaway_interior'] = cut; setm('SM_C03_AirlockInnerDoor', P0T['SM_C03_AirlockInnerDoor']['t1']); ground.hide_render = True
    low_cells = [(r['x'], -250 + 10 * j) for r in D['headroomMap']['rows'] for j, h in enumerate(r['headroomCm']) if h is not None and h < 178 and r['x'] <= 925 and abs(-250 + 10 * j) <= 200 and r['x'] >= 700]
    props = [lambda c=c: cube('low_%d_%d' % c, (c[0] - 5, c[1] - 5, 100.5), (c[0] + 5, c[1] + 5, 102.0), LOW) for c in low_cells]
    props += [lambda n=n: capsule('cap_' + n, MK[n]['position']) for n in ('airlock_inside', 'robot_home', 'repair_cooling_a', 'repair_cooling_b', 'repair_drive_left', 'repair_drive_right')] + [lambda: capsule('cap_seat_ingress', D['seatAndHeadroom']['ingress']['standingPoint']), lambda: cube('env_aisle', (-460 - 100, -285 - 90, -30), (-460 + 100, -285 + 90, 170), CHK)]
    shot('view-1-cutaway-interior', (-270, 250, 3900), (-270, 0, 0), 47, props, up='Y', zs=(3200, 2600, 3000))
    bpy.data.objects.remove(cut); del OBJ['cutaway_interior']; ground.hide_render = False
    # view 2: the three legs swung into their bays, doors still open (t = 0.85), seen from straight below (nose to the right, port at the bottom); the ground is left out
    reset(); gear(0.85); ramps(0.0, 0.0, 0.0); ground.hide_render = True
    shot('view-2-gear-stowed-doors-open', (-250, -60, -2500), (-250, 0, -100), 27, up='Y', zs=(-2200, -1800, -2000))
    ground.hide_render = False
    # view 3: landed, aft cargo door open, lift on the ground with its ground ramp down; the two deck ramps stand upright on the carriage
    reset(); gear(0.0); ramps(0.0, 1.0, 1.0)
    for p in ('SM_C03_CargoDoor_Aft', 'SM_C03_CargoDoor_Fore', 'SM_C03_CargoLift_Carriage', 'SM_C03_CargoLift_Platform'): setm(p, P0T[p]['t1'])
    gl = MK['cargo_lift_ground']['position']
    shot('view-3-lift-ground-ramp', (-1250, -1700, 120), (-760, -560, -150), 50, [lambda: cube('env_lift', (gl[0] - 100, gl[1] - 90, gl[2]), (gl[0] + 100, gl[1] + 90, gl[2] + 200), CHK)])
