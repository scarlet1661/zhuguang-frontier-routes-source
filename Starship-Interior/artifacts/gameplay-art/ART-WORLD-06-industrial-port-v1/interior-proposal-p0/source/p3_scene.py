# ART-WORLD-06 interior-proposal-p0 (Claude, MAIN495 item 3): Blender side - exports the three new pieces (WORLD-04 FBX convention, two UVs,
# installed Station434 slots), assembles the editable proposal scene (reused WORLD-05 pieces at their installed transforms, the industrial
# port's window-less terminal shell and connector as context, the two props, the new pieces, route ribbon and protection boxes as guides) and
# renders three 640 x 360 CPU views: plan (ortho, ceilings / shell hidden), counter approach, observation bench. Stand-in grey colours.
# Usage: run_bl.ps1 -Script p3_scene.py -ScriptArgs "<work dir>|<source dir>"
import bpy, bmesh, sys, os, json, math
from mathutils import Matrix, Vector
ARGS = sys.argv[sys.argv.index('--') + 1:]; WORK, SRCDIR = ARGS[0], ARGS[1]
W6 = os.path.dirname(SRCDIR); GA = os.path.dirname(W6); W5 = os.path.join(GA, 'ART-WORLD-05-station-interior-v1', 'staging-p0'); W4 = os.path.join(GA, 'ART-WORLD-04-outer-belt-v1', 'staging-p0'); PR = os.path.join(W6, 'props-p0')
PROP = json.load(open(os.path.join(WORK, 'proposal.json'), encoding='utf-8')); GREY5 = json.load(open(os.path.join(W5, 'data', 'assembly.json'), encoding='utf-8'))['greyPreviewColours']
GREY4 = json.load(open(os.path.join(W4, 'data', 'assembly.json'), encoding='utf-8'))['sites']['outer_hub']['greyPreviewColours']
PS = Matrix(((0, 1, 0), (1, 0, 0), (0, 0, 1)))
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene; SC.unit_settings.system = 'METRIC'; SC.unit_settings.scale_length = 0.01; SC.unit_settings.length_unit = 'CENTIMETERS'
import io_scene_fbx.export_fbx_bin as fbx_export
fbx_export.units_blender_to_fbx_factor = lambda scene: 1.0
KW = dict(use_selection=True, use_active_collection=False, global_scale=1.0, apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Y', axis_up='Z', use_space_transform=True, bake_space_transform=False,
          object_types={'MESH'}, use_mesh_modifiers=False, mesh_smooth_type='FACE', use_tspace=True, use_triangles=True, add_leaf_bones=False, path_mode='STRIP', embed_textures=False, use_custom_props=False, bake_anim=False, colors_type='NONE')
def mat(name, col, alpha=1.0, emit=None):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = 0.7
    if alpha < 1: b.inputs['Alpha'].default_value = alpha
    if emit: b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = 3.0
    return m
def imp(path):
    before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=path); new = [o for o in bpy.data.objects if o not in before and o.type == 'MESH']; assert len(new) == 1, path; me = new[0].data
    for o in [o for o in bpy.data.objects if o not in before]: bpy.data.objects.remove(o)
    return me
def place(ob, e):
    R = PS @ Matrix((e['xAxisUe'], e['yAxisUe'], e['zAxisUe'])).transposed() @ PS; M = R.to_4x4(); M.translation = PS @ Vector(e['locationUeCm']); ob.matrix_world = M
COLL = {k: bpy.data.collections.new(k) for k in ('reuse', 'context', 'props', 'new', 'guides')}
for c in COLL.values(): SC.collection.children.link(c)
# ---- new pieces: build in the WORLD author frame (x right = UE y, y forward = UE x), outward winding, UV0 4 m / UV1 metres, export
os.makedirs(os.path.join(WORK, 'fbx'), exist_ok=True); NEWME = {}
for name, spec in PROP['newPieces'].items():
    V, F, MI = [], [], []
    for p in spec['parts']:
        b = len(V); ra = [(v[1], v[0], v[2]) for v in p['V']]; V += ra; c = [sum(v[i] for v in ra) / len(ra) for i in range(3)]
        for f in p['F']:
            a_, b_, d_ = ra[f[0]], ra[f[1]], ra[f[2]]; n = Vector(b_) - Vector(a_); n = n.cross(Vector(d_) - Vector(a_)); m_ = sum((Vector(ra[k]) for k in f), Vector()) / len(f)
            F.append([b + k for k in (f if n.dot(m_ - Vector(c)) > 0 else list(reversed(f)))]); MI.append(p['slot'])
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.update()
    for s in PROP['slots']: me.materials.append(mat(s, GREY5.get(s, (0.4, 0.4, 0.4))))
    for poly, m_ in zip(me.polygons, MI): poly.material_index = m_; poly.use_smooth = False
    for uvn, sc_ in (('UV0', 400.0), ('UV1', 100.0)):
        uv = me.uv_layers.new(name=uvn)
        for poly in me.polygons:
            ax = max(range(3), key=lambda i: abs(poly.normal[i]))
            for li in poly.loop_indices: co = me.vertices[me.loops[li].vertex_index].co; pr = [(co[1], co[2]), (co[0], co[2]), (co[0], co[1])][ax]; uv.data[li].uv = (pr[0] / sc_, pr[1] / sc_)
    ob = bpy.data.objects.new(name, me); SC.collection.objects.link(ob)
    for o in SC.objects: o.select_set(o is ob)
    bpy.context.view_layer.objects.active = ob; bpy.ops.export_scene.fbx(filepath=os.path.join(WORK, 'fbx', name + '.fbx'), **KW); SC.collection.objects.unlink(ob); bpy.data.objects.remove(ob); NEWME[name] = imp(os.path.join(WORK, 'fbx', name + '.fbx'))
# ---- assemble
CACHE = {}
for r in PROP['pieces']:
    name = r['asset'].rsplit('/', 1)[1]
    if r['status'] == 'reuse':
        if name not in CACHE: CACHE[name] = imp(os.path.join(W5, 'fbx', name + '.fbx'))
        me = CACHE[name].copy()
        for i, m in enumerate(list(me.materials)): base = m.name.split('.')[0]; me.materials[i] = mat('V_' + base, (0.10, 0.16, 0.20), 0.25) if name == 'SM_W05_Pane_View' else mat('V_' + base, GREY5.get(base, (0.4, 0.4, 0.4)))
        col = COLL['reuse']
    elif r['status'] == 'proposal-prop':
        if name not in CACHE: CACHE[name] = imp(os.path.join(PR, 'fbx', name + '_LOD0.fbx'))
        me = CACHE[name].copy()
        for i, m in enumerate(list(me.materials)): base = m.name.split('.')[0]; me.materials[i] = mat('P_' + base, GREY4.get(base, (0.53, 0.55, 0.55)))
        col = COLL['props']
    else: me = NEWME[name]; col = COLL['new']
    ob = bpy.data.objects.new(r['id'].replace('/', '_'), me); col.objects.link(ob); place(ob, r)
    if name.startswith('SM_W05_Ceiling'): ob['ceiling'] = True
for cid, (fn, loc) in {'terminal_shell': ('SM_W04_Hub_Terminal', [0.0, 10100.0, -205.0]), 'connector': ('SM_W04_Hub_Connector', [0.0, 6000.0, -205.0])}.items():
    me = imp(os.path.join(W4, 'fbx', fn + '.fbx'))
    for i, m in enumerate(list(me.materials)): base = m.name.split('.')[0]; me.materials[i] = mat('C_' + base, GREY4.get(base, (0.4, 0.4, 0.4)))
    ob = bpy.data.objects.new('CONTEXT_' + cid, me); COLL['context'].objects.link(ob); place(ob, {'locationUeCm': loc, 'xAxisUe': [1, 0, 0], 'yAxisUe': [0, 1, 0], 'zAxisUe': [0, 0, 1]})
def guide_box(name, lo, hi, m):
    lo, hi = PS @ Vector(lo), PS @ Vector(hi); lo, hi = Vector(map(min, lo, hi)), Vector(map(max, lo, hi)); V = [(x, y, z) for z in (lo[2], hi[2]) for y in (lo[1], hi[1]) for x in (lo[0], hi[0])]
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], [(0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)]); me.materials.append(m); ob = bpy.data.objects.new(name, me); COLL['guides'].objects.link(ob); return ob
gR = mat('GUIDE_route', (0.9, 0.55, 0.1), 0.35, (0.9, 0.5, 0.1)); gD = mat('GUIDE_door', (0.2, 0.6, 0.9), 0.35, (0.2, 0.6, 0.9))
for k, (lo, hi) in PROP['route'].items(): guide_box('GUIDE_' + k, lo, hi, gR)
for k, (lo, hi) in PROP['doors'].items(): guide_box('GUIDE_' + k, lo, hi, gD)
for m in (gR, gD): m.surface_render_method = 'BLENDED' if hasattr(m, 'surface_render_method') else None
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, 'W06_interior_proposal.blend'), compress=True)
# ---- three CPU views
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.cycles.samples = 32; SC.cycles.use_denoising = True; SC.render.resolution_x, SC.render.resolution_y = 640, 360; SC.view_settings.view_transform = 'AgX'; SC.render.image_settings.file_format = 'PNG'
w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.05, 0.055, 0.06, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 1.2; SC.world = w
sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 2.6; so = bpy.data.objects.new('sun', sun); so.rotation_euler = Vector((0.3, 0.2, -1.0)).to_track_quat('-Z', 'Y').to_euler(); SC.collection.objects.link(so)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); cam.data.clip_start = 1.0; cam.data.clip_end = 100000.0; SC.collection.objects.link(cam); SC.camera = cam; os.makedirs(os.path.join(WORK, 'views'), exist_ok=True)
def hide(pred):
    for o in SC.objects:
        if o.type == 'MESH': o.hide_render = bool(pred(o))
VIEWS = {}; LAMPS = []
for k, (x, y, z) in enumerate(((-500, 10550, 255), (0, 10550, 255), (500, 10550, 255), (0, 9450, 110), (0, 8750, 110))):   # stand-in interior lamps under the ceilings (perspective views only)
    ld = bpy.data.lights.new('lamp%d' % k, 'AREA'); ld.energy = 1.2e6 if z > 200 else 3.5e5; ld.size = 220; lo_ = bpy.data.objects.new('lamp%d' % k, ld); lo_.location = PS @ Vector((x, y, z)); lo_.rotation_euler = (0, 0, 0); SC.collection.objects.link(lo_); lo_.hide_render = True; LAMPS.append(lo_)
# 1 plan: ortho from above, image right = UE +Y (toward the counter), ceilings and the terminal shell hidden, route / door guides shown
hide(lambda o: o.get('ceiling') or o.name.startswith('CONTEXT_terminal')); cam.data.type = 'ORTHO'; cam.data.ortho_scale = 5800; cam.location = PS @ Vector((60, 8650, 3000)); cam.rotation_euler = (0, 0, 0)
cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = Vector((0, 0, -1)).to_track_quat('-Z', 'X'); SC.render.filepath = os.path.join(WORK, 'views', 'W06IP_plan_CPU.png'); bpy.ops.render.render(write_still=True); VIEWS['plan'] = 'ortho from above, ceilings and shell hidden'
cam.data.type = 'PERSP'; cam.data.sensor_fit = 'HORIZONTAL'; cam.data.angle = math.radians(80); cam.data.clip_start = 5
for vn, eye, tgt in (('counter', (0, 9960, -5), (0, 10950, -40)), ('view_bench', (650, 10245, -10), (650, 9890, 20))):
    hide(lambda o: o.name.startswith('GUIDE_')); so.hide_render = True
    for L_ in LAMPS: L_.hide_render = False
    cam.location = PS @ Vector(eye); cam.rotation_quaternion = (PS @ (Vector(tgt) - Vector(eye))).normalized().to_track_quat('-Z', 'Y')
    SC.render.filepath = os.path.join(WORK, 'views', 'W06IP_%s_CPU.png' % vn); bpy.ops.render.render(write_still=True); VIEWS[vn] = {'eyeUeCm': eye, 'targetUeCm': tgt, 'fovH': 80, 'note': 'ceilings and the window-less terminal shell kept; five stand-in area lamps under the ceilings, no sun'}
json.dump({'views': VIEWS, 'blender': bpy.app.version_string}, open(os.path.join(WORK, 'scene-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1); print('P3_SCENE_OK', list(VIEWS))
