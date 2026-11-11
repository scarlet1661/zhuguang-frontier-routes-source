# ART-SHIP-C03 windshield aperture candidate-p4-windshield (Claude, MAIN459): Blender step.
#   1  exports ONLY SM_C03_Hull and SM_C03_Interior from p4.json;
#   2  glass-ray coverage from the fixed pilot eye at head yaw 0 / -30.5 / +30.5, before and after, every face treated as opaque from both
#      sides (no back-face culling, no hidden part): for each ray that meets a pane, what stands before the glass, by group;
#   3  four small CPU renders from the pilot camera (before / after at yaw 0 and yaw -30.5), drawn two-sided; p4_check.py pairs them into two images.
# Conventions as before: UE cm, node at the ship origin, build frame (ue_x, -ue_y, ue_z), export axis_forward -Y / axis_up Z / unit scale 1.
# Blender 5.2, background, CPU. Usage: run_bl.ps1 -Script p4_build.py -ScriptArgs "<work dir>|<ART-SHIP-C03-playable-v1 dir>|render"
import bpy, bmesh, sys, os, json, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ARGS = sys.argv[sys.argv.index('--') + 1:]; WORK, SHIP = ARGS[0], ARGS[1]; RENDER = 'render' in ARGS[2:]; jl = lambda p: json.load(open(p, encoding='utf-8'))
D = jl(os.path.join(WORK, 'p4.json')); L0 = jl(os.path.join(SHIP, 'staging-p0', 'data', 'layout.json')); M1 = jl(os.path.join(SHIP, 'candidate-p1-mechanisms', 'data', 'm1.json')); P3 = jl(os.path.join(SHIP, 'candidate-p3-cockpit-r1', 'data', 'p3.json'))
SLOTS = {'mat_0028': ((0.278, 0.341, 0.369), 0.66, 0.0), 'mat_0004': ((0.612, 0.651, 0.624), 0.72, 0.0), 'mat_0000': ((0.094, 0.141, 0.157), 0.58, 0.0), 'mat_0003': ((0.53, 0.55, 0.55), 0.45, 1.0), 'M_Glass_TwoSided': ((0.03, 0.05, 0.065), 0.06, 0.0)}
def slot_of(file, name):                                                      # the rule of c3_build.py, unchanged
    if file == 'SM_C03_Glass': return 'M_Glass_TwoSided'
    if name.startswith('gear_'): return 'mat_0000' if ('_pad' in name and 'lug' not in name) or '_door' in name else 'mat_0003'
    if name.endswith('_insulation') or name.startswith('cold_'): return 'mat_0004'
    if name.endswith('_dark') or name.startswith(('radiator', 'nozzle_lip', 'canopy', 'main_deck', 'flight_deck', 'stair_', 'robot_home')): return 'mat_0000'
    if name.startswith(('louvre', 'nozzle_', 'aux_exhaust', 'lift_', 'airstair_lower', 'instrument_')) and name != 'instrument_console' or name.endswith('_service_panel') or '_frame_' in name: return 'mat_0003'
    return 'mat_0028'
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene; SC.unit_settings.system = 'METRIC'; SC.unit_settings.scale_length = 0.01; SC.unit_settings.length_unit = 'CENTIMETERS'
lin = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4; MATS = {}
for n, (rgb, rough, metal) in SLOTS.items():
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*[lin(c) for c in rgb], 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if n == 'M_Glass_TwoSided': b.inputs['Alpha'].default_value = 0.15
    MATS[n] = m
def make(fname, pieces, objname=None):
    V, F, MI, SM, used, weld = [], [], [], [], [], set()
    for p in pieces:
        b = len(V); V += [(x, -y, z) for x, y, z in p['V']]; s = slot_of(fname, p['name']); rev = p.get('woundOutwardIn') == 'UE'
        if s not in used: used.append(s)
        loft = bool(p.get('loft')) or p['name'].startswith(('hull_shell', 'inner_liner'))
        for i, f in enumerate(p['F']): F.append([b + k for k in (f[::-1] if rev else f)]); MI.append(used.index(s)); SM.append(i in p.get('smooth', []) or loft)
        if loft: weld.update(range(b, len(V)))
    me = bpy.data.meshes.new(objname or fname); me.from_pydata(V, [], F); me.update()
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
    ob = bpy.data.objects.new(objname or fname, me); SC.collection.objects.link(ob); return ob, {'pieces': len(pieces), 'triangles': sum(len(p.vertices) - 2 for p in me.polygons), 'vertices': len(me.vertices), 'slots': used}
NEWO = {}; REP = {}
for fname, pieces in (('SM_C03_Hull', D['hullPieces']), ('SM_C03_Interior', D['interiorPieces'])): NEWO[fname], REP[fname] = make(fname, pieces)
os.makedirs(os.path.join(WORK, 'fbx'), exist_ok=True); os.makedirs(os.path.join(WORK, 'blend'), exist_ok=True)
import io_scene_fbx.export_fbx_bin as fbx_export
fbx_export.units_blender_to_fbx_factor = lambda scene: 1.0
for fname, ob in NEWO.items():
    for o2 in bpy.data.objects: o2.select_set(False)
    ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=os.path.join(WORK, 'fbx', fname + '.fbx'), use_selection=True, use_active_collection=False, global_scale=1.0, apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Y', axis_up='Z',
                             use_space_transform=True, bake_space_transform=False, object_types={'MESH'}, use_mesh_modifiers=True, mesh_smooth_type='OFF', add_leaf_bones=False, bake_anim=False, path_mode='STRIP')
CTXP = {}
for p in L0['pieces']:
    if p['file'] not in ('SM_C03_Hull', 'SM_C03_Interior') and not p['file'].startswith('SM_C03_Gear_'): CTXP.setdefault(p['file'], []).append(p)
CTX = bpy.data.collections.new('frozen_context_not_exported'); SC.collection.children.link(CTX)
for fname, pieces in sorted(CTXP.items()): o, _ = make(fname, pieces); SC.collection.objects.unlink(o); CTX.objects.link(o)
OLDC = bpy.data.collections.new('before_hull_and_interior_not_exported'); SC.collection.children.link(OLDC); OLDO = {}
for fname, pieces in (('SM_C03_Hull', M1['hull']['pieces']), ('SM_C03_Interior', P3['interiorPieces'])): o, _ = make(fname, pieces, 'before_' + fname); SC.collection.objects.unlink(o); OLDC.objects.link(o); o.hide_render = True; OLDO[fname] = o
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, 'blend', 'C03_windshield_p4.blend'), compress=True)
# ------------------------------------------------------------------ glass-ray coverage (two-sided, nothing hidden)
def group(fn, name, tag):
    if name.startswith('hull_shell'): return 'hull shell' if tag == 'skin' else 'hull strip between or beside the panes (kept border)'
    if name == 'inner_liner': return 'inner liner' if tag == 'skin' else 'liner strip between or beside the panes (kept border)'
    if name == 'windshield_reveal': return 'opening reveal wall'
    if name.startswith('canopy_'): return 'window frame (brow, mullion)'
    if name.startswith('instrument_') and name != 'instrument_console': return 'cockpit screens'
    if name == 'instrument_console': return 'console'
    return 'other (%s)' % fn
def bvh(lists):
    V, F, OWN = [], [], []
    for fn, pcs, tags in lists:
        for p in pcs:
            b = len(V); V += [tuple(v) for v in p['V']]; tg = (tags or {}).get(p['name'])
            for k, fc in enumerate(p['F']):
                for i in range(1, len(fc) - 1): F.append((b + fc[0], b + fc[i], b + fc[i + 1])); OWN.append(group(fn, p['name'], tg[k] if tg else 'skin'))
    return BVHTree.FromPolygons(V, F, epsilon=0.0), OWN
REST = [(fn, pcs, None) for fn, pcs in CTXP.items() if fn != 'SM_C03_Glass']; GL_T, _ = bvh([('SM_C03_Glass', CTXP['SM_C03_Glass'], None)])
SCN = {'before': bvh(REST + [('SM_C03_Hull', M1['hull']['pieces'], None), ('SM_C03_Interior', P3['interiorPieces'], None)]), 'after': bvh(REST + [('SM_C03_Hull', D['hullPieces'], D['hullFaceTags']), ('SM_C03_Interior', D['interiorPieces'], {'inner_liner': D['linerFaceTags']})])}
EYE = Vector(D['camera']['cm']); TH = math.tan(math.radians(D['camera']['horizontalFov'] / 2)); TV = TH * 9 / 16; NX, NY = 240, 135; COV = {}
for yaw in D['camera']['headYaws']:
    y = math.radians(yaw); f = Vector((math.cos(y), math.sin(y), 0)); r = Vector((-math.sin(y), math.cos(y), 0)); u = Vector((0, 0, 1)); row = {'raysInView': NX * NY, 'raysMeetingGlass': 0, 'before': {'clear': 0, 'blockedBy': {}}, 'after': {'clear': 0, 'blockedBy': {}}}
    for j in range(NY):
        for i in range(NX):
            d = (f + r * ((i + .5) / NX * 2 - 1) * TH - u * ((j + .5) / NY * 2 - 1) * TV).normalized(); g = GL_T.ray_cast(EYE, d, 5000.0)
            if g[0] is None: continue
            row['raysMeetingGlass'] += 1
            for key, (T_, O_) in SCN.items():
                h = T_.ray_cast(EYE, d, g[3] - 0.001)
                if h[0] is None: row[key]['clear'] += 1
                else: row[key]['blockedBy'][O_[h[2]]] = row[key]['blockedBy'].get(O_[h[2]], 0) + 1
    for key in ('before', 'after'): row[key]['clearFractionOfGlassRays'] = round(row[key]['clear'] / max(1, row['raysMeetingGlass']), 4); row[key]['blockedBy'] = dict(sorted(row[key]['blockedBy'].items(), key=lambda kv: -kv[1]))
    COV['%g' % yaw] = row
json.dump({'blender': bpy.app.version_string, 'exported': REP, 'glassRayCoverage': COV, 'coverageMethod': 'two-sided: every opaque face blocks from either side; glass is the frozen SM_C03_Glass; %d x %d rays per head yaw' % (NX, NY)}, open(os.path.join(WORK, 'build-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('P4_BUILD', {k: v['triangles'] for k, v in REP.items()}); [print('  yaw', k, 'glass rays', v['raysMeetingGlass'], '| before clear', v['before']['clearFractionOfGlassRays'], v['before']['blockedBy'], '| after clear', v['after']['clearFractionOfGlassRays'], v['after']['blockedBy']) for k, v in COV.items()]
# ------------------------------------------------------------------ four small CPU renders, drawn two-sided
if RENDER:
    SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.cycles.samples = 40; SC.cycles.use_adaptive_sampling = True; SC.cycles.use_denoising = True; SC.render.resolution_x, SC.render.resolution_y = 800, 450; SC.render.image_settings.file_format = 'PNG'; SC.cycles.transparent_max_bounces = 16
    try: bpy.context.preferences.addons['cycles'].preferences.compute_device_type = 'NONE'
    except Exception: pass
    w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.45, 0.55, 0.68, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 1.6; SC.world = w
    scr = bpy.data.materials.new('view_prop_screen_face'); scr.use_nodes = True; b = scr.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (0.004, 0.02, 0.03, 1); b.inputs['Emission Color'].default_value = (0.08, 0.55, 0.60, 1); b.inputs['Emission Strength'].default_value = 1.2
    bf = lambda p: (p[0], -p[1], p[2])
    for sid, s in P3['screens'].items():
        C = Vector(s['centerCm']); n = Vector(s['normal']); uu = Vector(s['up']); rr = Vector(s['right']); w_, h_ = s['validSizeCm']; P = [C + n * 0.1 + rr * w_ / 2 * a + uu * h_ / 2 * b_ for a, b_ in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        me = bpy.data.meshes.new('prop_' + sid); me.from_pydata([bf(p) for p in P], [], [[0, 3, 2, 1]]); me.materials.append(scr); SC.collection.objects.link(bpy.data.objects.new('prop_' + sid, me))
    cam = bpy.data.objects.new('pilot_camera', bpy.data.cameras.new('pilot_camera')); cam.data.sensor_fit = 'HORIZONTAL'; cam.data.angle = math.radians(D['camera']['horizontalFov']); cam.data.clip_start = 2; cam.data.clip_end = 30000; SC.collection.objects.link(cam); SC.camera = cam; cam.location = bf(D['camera']['cm'])
    lt = bpy.data.lights.new('cabin_fill', 'POINT'); lt.energy = 2.5e5; lt.shadow_soft_size = 40; lo = bpy.data.objects.new('cabin_fill', lt); lo.location = bf((800, 0, 300)); SC.collection.objects.link(lo); os.makedirs(os.path.join(WORK, 'tmp-renders'), exist_ok=True)
    for yaw, tag in ((0.0, 'yaw0'), (-30.5, 'yaw-30.5')):
        y = math.radians(yaw); cam.rotation_euler = Vector(bf((math.cos(y), math.sin(y), 0))).to_track_quat('-Z', 'Y').to_euler()
        for state in ('before', 'after'):
            for fn in NEWO: NEWO[fn].hide_render = state == 'before'; OLDO[fn].hide_render = state == 'after'
            SC.render.filepath = os.path.join(WORK, 'tmp-renders', '%s-%s.png' % (tag, state)); bpy.ops.render.render(write_still=True); print('P4_RENDER', tag, state)
