# ART-WORLD-06 props-p0 (Claude, MAIN495 item 2): three reusable industrial props, three LODs each, read by form at normal station distance.
#   SM_W06_Prop_HeatExchanger  closed air-cooled exchanger: skid, enclosed chamfered body, two top fan shrouds, louvred side panels, front pipe header
#   SM_W06_Prop_PowerCabinet   distribution / service cabinet: plinth, double doors with raised panels and handles, side vents, top gland box + conduits
#   SM_W06_Prop_PartsRack      parts turnover rack: four uprights, end bracing, three beam levels with decks, a few bins / crates / a drum on the shelves
# Units cm, origin at the ground centre (bottom of the bounding box at z 0, x / y centred). Design frame = UE local (+X front, +Y right, +Z up);
# the FBX holds the WORLD author frame (x right = UE +Y, y forward = UE +X, z up), exported exactly like WORLD-04 w04_export.py (-Y forward / Z up,
# UnitScaleFactor 1, triangles, tangent space), so piece-local UE = (raw.y, raw.x, raw.z). Two UV layers: UV0 box projection 4 m per unit (WORLD-04),
# UV1 box projection in metres (the installed M_Industrial reads TexCoord[1]). Slots (installed, unchanged): MI_W04_GreyStructure, MI_W04_GreyDark,
# MI_mat_0003 (metal). Attached parts sink 0.3-0.5 cm and never share a face plane (raw-FBX overlap check decides).
# Usage: run_bl.ps1 -Script p2_build.py -ScriptArgs "<work dir>|<attempt tag>|render"
import bpy, sys, os, json, math
ARGS = sys.argv[sys.argv.index('--') + 1:]; WORK, TAG = ARGS[0], ARGS[1]; RENDER = 'render' in ARGS[2:]
SLOTS = ['MI_W04_GreyStructure', 'MI_W04_GreyDark', 'MI_mat_0003']; ST, DK, MT = 0, 1, 2
STAND = {'MI_W04_GreyStructure': ((0.42, 0.44, 0.46), 0.66, 0.0), 'MI_W04_GreyDark': ((0.13, 0.14, 0.16), 0.6, 0.0), 'MI_mat_0003': ((0.53, 0.55, 0.55), 0.45, 1.0)}   # linear stand-ins as the WORLD-04 frames
BOXF = [(0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)]
class Kit:
    def __init__(s): s.P = []
    def part(s, name, slot, vs, fs, smooth=()):
        s.P.append({'name': name, 'slot': slot, 'V': [tuple(v) for v in vs], 'F': [list(f) for f in fs], 'smooth': set(smooth)})
    def box(s, name, slot, x0, x1, y0, y1, z0, z1): s.part(name, slot, [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)], BOXF)
    def obox(s, name, slot, p0, p1, w, h, side):
        a = [p1[i] - p0[i] for i in range(3)]; L = math.sqrt(sum(x * x for x in a)); a = [x / L for x in a]; u = list(side); d = sum(u[i] * a[i] for i in range(3)); u = [u[i] - d * a[i] for i in range(3)]; ul = math.sqrt(sum(x * x for x in u)); u = [x / ul for x in u]
        v = [a[1] * u[2] - a[2] * u[1], a[2] * u[0] - a[0] * u[2], a[0] * u[1] - a[1] * u[0]]; vs = [tuple(p[i] + u[i] * su + v[i] * sv for i in range(3)) for p in (p0, p1) for sv in (-h / 2, h / 2) for su in (-w / 2, w / 2)]; s.part(name, slot, vs, BOXF)
    def prism(s, name, slot, ring, axis, a0, a1, smooth=False):
        put = {'x': lambda t, p: (t, p[0], p[1]), 'y': lambda t, p: (p[1], t, p[0]), 'z': lambda t, p: (p[0], p[1], t)}[axis]; n = len(ring)
        s.part(name, slot, [put(a0, p) for p in ring] + [put(a1, p) for p in ring], [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n)), tuple(range(n, 2 * n))], range(n) if smooth else ())
    def cyl(s, name, slot, axis, c0, c1, a0, a1, r, n=16, phase=0.5): s.prism(name, slot, [(c0 + r * math.cos(2 * math.pi * (i + phase) / n), c1 + r * math.sin(2 * math.pi * (i + phase) / n)) for i in range(n)], axis, a0, a1, True)
def cham(x0, x1, y0, y1, c): return [(x0 + c, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1 - c), (x1 - c, y1), (x0 + c, y1), (x0, y1 - c), (x0, y0 + c)]
def heat(K, lod):
    seg = {0: 24, 1: 12, 2: 8}[lod]
    for i, y in enumerate((-75.0, 75.0)): K.box('skid_rail_%d' % i, DK, -140, 140, y - 5, y + 5, 0, 10)
    if lod < 2:
        for i, x in enumerate((-110.0, 0.0, 110.0)): K.box('skid_cross_%d' % i, DK, x - 4, x + 4, -70.5, 70.5, 1.0, 9.0)
    K.prism('body', ST, cham(-130, 110, -72, 72, 10), 'z', 9.5, 160); K.box('roof_cap', DK, -126, 106, -68, 68, 159.5, 164)
    for i, x in enumerate((-66.0, 44.0)):
        K.cyl('fan_shroud_%d' % i, ST, 'z', x, 0, 163.5, 178, 50, seg); K.cyl('fan_opening_%d' % i, DK, 'z', x, 0, 177.5, 178.8, 44, seg)
        if lod < 2: K.cyl('fan_hub_%d' % i, MT, 'z', x, 0, 178.4, 183.5, 8, max(8, seg // 2))
        if lod == 0: K.box('fan_guard_a_%d' % i, MT, x - 45, x + 45, -1.5, 1.5, 181.0, 183.0); K.box('fan_guard_b_%d' % i, MT, x - 1.2, x + 1.2, -45, 45, 182.6, 184.4)
    for side, sg in (('l', -1.0), ('r', 1.0)):
        for j, x0 in enumerate((-112.0, -42.0, 28.0)):
            x1 = x0 + 62; y0 = sg * 72.0 - (0.5 if sg > 0 else -0.5)
            if lod == 2: continue
            K.box('louvre_frame_%s%d' % (side, j), DK, x0, x1, min(y0, y0 + sg * 2.5), max(y0, y0 + sg * 2.5), 40, 135)
            if lod == 0:
                for k in range(6):
                    z = 50 + k * 14.5; yo = sg * (72.0 + 2.0)
                    K.obox('louvre_slat_%s%d_%d' % (side, j, k), ST, (x0 + 3, yo, z), (x1 - 3, yo, z), 2.0, 11.0, (0, sg * math.sin(math.radians(35)), math.cos(math.radians(35))))
    for i, (y, z) in enumerate(((-36.0, 58.0), (36.0, 118.0))):
        K.cyl('pipe_%d' % i, MT, 'x', y, z, 109.5, 139.5, 10, seg); K.cyl('pipe_flange_%d' % i, MT, 'x', y, z, 126.0, 130.0, 16.5, seg)
        if lod < 2: K.cyl('pipe_blind_%d' % i, DK, 'x', y, z, 139.0, 141.0, 16.0, seg)
    K.box('front_door', DK, 109.5, 111.5, -22, 22, 28, 148)
    if lod < 2: K.box('front_door_handle', MT, 111.0, 114.0, 14, 18, 80, 100)
def cabinet(K, lod):
    K.box('plinth', DK, -31, 31, -53, 53, 0, 10); K.box('body', ST, -30, 30, -55, 55, 9.5, 158); K.box('roof', DK, -33, 33, -57, 57, 157.5, 162)
    K.box('gland_box', DK, -15, 15, -42, -4, 161.5, 168.5)
    if lod < 2:
        for i, y in enumerate((-35.0, -23.0, -11.0)): K.cyl('conduit_%d' % i, MT, 'z', 0, y, 168.0, 179.0, 4.0, {0: 12, 1: 8}[lod])
    for i, (y0, y1) in enumerate(((-53.0, -1.0), (1.0, 53.0))):
        K.box('door_%d' % i, ST, 29.5, 31.5, y0, y1, 14, 154)
        if lod < 2: K.box('door_panel_%d' % i, ST, 31.0, 32.3, y0 + 6, y1 - 6, 24, 144)
        if lod < 2: yh = -6.5 if i == 0 else 6.5; K.box('door_handle_%d' % i, MT, 31.8, 34.6, yh - 1.5, yh + 1.5, 76, 102)
        if lod == 0:
            for k, z in enumerate((34.0, 134.0)): yy = y0 - 1.2 if i == 0 else y1 + 1.2; K.box('hinge_%d_%d' % (i, k), MT, 29.0, 32.0, min(yy, yy + (1.5 if i else -1.5)), max(yy, yy + (1.5 if i else -1.5)), z - 6, z + 6)
    for side, sg in (('l', -1.0), ('r', 1.0)):
        if lod == 2: continue
        for j, (z0, z1) in enumerate(((112.0, 146.0), (26.0, 56.0))):
            y0 = sg * 55.0 - (0.4 * sg); K.box('vent_frame_%s%d' % (side, j), DK, -21, 21, min(y0, y0 + sg * 1.8), max(y0, y0 + sg * 1.8), z0, z1)
            if lod == 0:
                for k in range(4): z = z0 + 5 + k * 7.5; yo = sg * 56.6; K.obox('vent_slat_%s%d_%d' % (side, j, k), ST, (-18, yo, z), (18, yo, z), 1.4, 6.0, (0, sg * math.sin(math.radians(35)), math.cos(math.radians(35))))
def rack(K, lod):
    seg = {0: 16, 1: 10, 2: 8}[lod]
    for i, (x, y) in enumerate(((-51.0, -113.0), (-51.0, 113.0), (51.0, -113.0), (51.0, 113.0))):
        K.box('upright_%d' % i, DK, x - 4, x + 4, y - 4, y + 4, 1.5, 212)
        if lod < 2: K.box('base_plate_%d' % i, DK, x - 7, x + 7, y - 7, y + 7, 0, 2.0)
    for e, y in enumerate((-113.0, 113.0)):
        if lod == 2: continue
        for k, (za, zb) in enumerate(((12.0, 82.0), (82.0, 152.0))): K.obox('brace_%d_%d' % (e, k), DK, (-47.5, y, za), (47.5, y, zb), 3.0 if k == 0 else 2.6, 2.4 + 0.3 * e, (0, 1, 0))
        for k, z in enumerate((6.0, 205.0)): K.box('tie_%d_%d' % (e, k), DK, -47.5, 47.5, y - 1.8, y + 1.8, z - 2.5, z + 2.5)
    for lv, z in enumerate((20.0, 90.0, 160.0)):
        for i, x in enumerate((-48.0, 48.0)): K.box('beam_%d_%d' % (lv, i), ST, x - 2.5, x + 2.5, -109.5, 109.5, z, z + 11)
        K.box('deck_%d' % lv, DK, -47.0, 47.0, -108.5, 108.5, z + 10.6, z + 12.4)          # sinks 1.5 cm into both beams (no shared face plane)
    if lod < 2:
        tops = {0: 32.4, 1: 102.4, 2: 172.4}
        K.box('crate_a', ST, -40, 30, -100, -32, tops[0] + 0.3, tops[0] + 48); K.box('crate_b', DK, -38, 36, -24, 40, tops[0] + 0.3, tops[0] + 42); K.box('crate_c', ST, -30, 26, 50, 98, tops[0] + 0.3, tops[0] + 36)
        K.cyl('drum', MT, 'z', -4, -70, tops[1] + 0.3, tops[1] + 52, 27, seg); K.box('bin_a', ST, -36, 34, -32, 22, tops[1] + 0.3, tops[1] + 30); K.box('bin_b', ST, -32, 32, 32, 92, tops[1] + 0.3, tops[1] + 30)
        K.box('box_a', DK, -30, 22, -96, -48, tops[2] + 0.3, tops[2] + 24); K.box('box_b', ST, -34, 30, -36, 30, tops[2] + 0.3, tops[2] + 28)
    else: K.box('load_low', ST, -38, 34, -100, 98, 32.7, 72); K.box('load_mid', ST, -36, 34, -96, 92, 102.7, 140)
PROPS = {'SM_W06_Prop_HeatExchanger': (heat, (300, 180, 220)), 'SM_W06_Prop_PowerCabinet': (cabinet, (120, 80, 180)), 'SM_W06_Prop_PartsRack': (rack, (240, 120, 220))}
# ------------------------------------------------------------------ Blender
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene; SC.unit_settings.system = 'METRIC'; SC.unit_settings.scale_length = 0.01; SC.unit_settings.length_unit = 'CENTIMETERS'
import io_scene_fbx.export_fbx_bin as fbx_export
fbx_export.units_blender_to_fbx_factor = lambda scene: 1.0
KW = dict(use_selection=True, use_active_collection=False, global_scale=1.0, apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Y', axis_up='Z', use_space_transform=True, bake_space_transform=False,
          object_types={'MESH'}, use_mesh_modifiers=False, mesh_smooth_type='FACE', use_tspace=True, use_triangles=True, add_leaf_bones=False, path_mode='STRIP', embed_textures=False, use_custom_props=False, bake_anim=False, colors_type='NONE')
MATS = {}
for s in SLOTS:
    col, rough, metal = STAND[s]; m = bpy.data.materials.new(s); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal; MATS[s] = m
for d in ('fbx', 'data', 'blend'): os.makedirs(os.path.join(WORK, d), exist_ok=True)
REP = {'attempt': TAG, 'props': {}}; PREVIEW = {}; WIT = {}; WITNESS_PARTS = ('front_door', 'pipe_0', 'fan_shroud_0', 'door_0', 'door_handle_1', 'gland_box', 'upright_0', 'upright_3', 'beam_2_1')
for name, (fn, lim) in PROPS.items():
    REP['props'][name] = {'limitCm': lim, 'lods': {}}
    for lod in (0, 1, 2):
        K = Kit(); fn(K, lod); ALL = [v for p in K.P for v in p['V']]; lo = [min(v[i] for v in ALL) for i in range(3)]; hi = [max(v[i] for v in ALL) for i in range(3)]
        if lod == 0: off = [-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]]                           # ground centre of LOD0; LOD1 / LOD2 share the same pivot
        V, F, SM, MI = [], [], [], []
        for p in K.P:
            b = len(V); vs = [(v[0] + off[0], v[1] + off[1], v[2] + off[2]) for v in p['V']]; ra = [(y, x, z) for x, y, z in vs]; V += ra; c = [sum(v[i] for v in ra) / len(ra) for i in range(3)]
            for i, f in enumerate(p['F']):                                                                  # wind outward in the author frame (reflection of UE)
                a_, b_, d_ = ra[f[0]], ra[f[1]], ra[f[2]]; nrm = [(b_[1] - a_[1]) * (d_[2] - a_[2]) - (b_[2] - a_[2]) * (d_[1] - a_[1]), (b_[2] - a_[2]) * (d_[0] - a_[0]) - (b_[0] - a_[0]) * (d_[2] - a_[2]), (b_[0] - a_[0]) * (d_[1] - a_[1]) - (b_[1] - a_[1]) * (d_[0] - a_[0])]
                m_ = [sum(ra[k][j] for k in f) / len(f) for j in range(3)]; ff = f if sum(nrm[j] * (m_[j] - c[j]) for j in range(3)) > 0 else list(reversed(f)); F.append([b + k for k in ff]); SM.append(i in p['smooth']); MI.append(p['slot'])
        if lod == 0: WIT[name] = [{'part': p['name'], 'ue': [round(p['V'][0][i] + off[i], 4) for i in range(3)], 'raw': [round(p['V'][0][1] + off[1], 4), round(p['V'][0][0] + off[0], 4), round(p['V'][0][2] + off[2], 4)]} for p in K.P if p['name'] in WITNESS_PARTS]
        nm = '%s_LOD%d' % (name, lod); me = bpy.data.meshes.new(nm); me.from_pydata(V, [], F); me.update()
        for s in SLOTS: me.materials.append(MATS[s])
        for poly, sm, mi in zip(me.polygons, SM, MI): poly.use_smooth = sm; poly.material_index = mi
        import bmesh
        bm = bmesh.new(); bm.from_mesh(me)
        for e in bm.edges: e.smooth = len(e.link_faces) == 2 and all(f.smooth for f in e.link_faces)
        bm.to_mesh(me); bm.free(); me.update()
        for uvn, scale in (('UV0', 400.0), ('UV1', 100.0)):
            uv = me.uv_layers.new(name=uvn)
            for poly in me.polygons:
                ax = max(range(3), key=lambda i: abs(poly.normal[i]))
                for li in poly.loop_indices: co = me.vertices[me.loops[li].vertex_index].co; pr = [(co[1], co[2]), (co[0], co[2]), (co[0], co[1])][ax]; uv.data[li].uv = (pr[0] / scale, pr[1] / scale)
        ob = bpy.data.objects.new(nm, me); SC.collection.objects.link(ob)
        for o in SC.objects: o.select_set(o is ob)
        bpy.context.view_layer.objects.active = ob; bpy.ops.export_scene.fbx(filepath=os.path.join(WORK, 'fbx', nm + '.fbx'), **KW)
        tris = sum(len(f) - 2 for f in F); ext = [round(hi[i] - lo[i], 3) for i in range(3)]; assert sorted(ext[:2]) <= sorted(lim[:2]) and all(a <= b for a, b in zip(sorted(ext[:2]), sorted(lim[:2]))) and ext[2] <= lim[2], (nm, ext, lim)   # footprint either way round, height <= limit
        REP['props'][name]['lods'][lod] = {'triangles': tris, 'parts': len(K.P), 'extentCm': ext, 'slotsUsed': sorted({SLOTS[p['slot']] for p in K.P}), 'trianglesPerSlot': {s: sum(len(f) - 2 for f, m_ in zip(F, MI) if m_ == i) for i, s in enumerate(SLOTS)},
                                          'smoothFaces': sum(SM), 'designOffsetCm': [round(o, 3) for o in off], 'partList': [p['name'] for p in K.P]}
        if lod == 0: PREVIEW[name] = ob
        else: SC.collection.objects.unlink(ob)
        print('P2_BUILD', nm, 'tris', tris, 'extent', ext, flush=True)
REP['witness'] = WIT; REP['frame'] = 'design = UE local (+X front, +Y right, +Z up), origin ground centre of LOD0; FBX raw = (UE.y, UE.x, UE.z)'
TOT = {lod: sum(REP['props'][n]['lods'][lod]['triangles'] for n in PROPS) for lod in (0, 1, 2)}; REP['totals'] = TOT; assert TOT[0] <= 6000 and TOT[1] <= 3000 and TOT[2] <= 1200, TOT
json.dump(REP, open(os.path.join(WORK, 'data', 'build-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1)
# overview: the three LOD0 props side by side on a floor at normal station distance (CPU, stand-in colours), with a 180 cm scale post
if RENDER:
    import mathutils
    for o in SC.objects: o.hide_render = o.name not in [p.name for p in PREVIEW.values()]
    place = {'SM_W06_Prop_HeatExchanger': (0, -310), 'SM_W06_Prop_PowerCabinet': (0, 30), 'SM_W06_Prop_PartsRack': (0, 310)}   # UE (x, y) -> author (y, x)
    for n, ob in PREVIEW.items(): ob.location = (place[n][1], place[n][0], 0)
    fm = bpy.data.meshes.new('floor'); fm.from_pydata([(-900, -900, 0), (900, -900, 0), (900, 900, 0), (-900, 900, 0)], [], [[0, 1, 2, 3]]); fo = bpy.data.objects.new('floor', fm); SC.collection.objects.link(fo)
    fmat = bpy.data.materials.new('floor'); fmat.use_nodes = True; fmat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.06, 0.065, 0.07, 1); fm.materials.append(fmat)
    pm = bpy.data.meshes.new('scale_post'); pm.from_pydata([(x, y, z) for z in (0, 180) for y in (-4, 4) for x in (-4, 4)], [], [list(f) for f in BOXF]); po = bpy.data.objects.new('scale_post', pm); po.location = (-560, -150, 0); SC.collection.objects.link(po); pm.materials.append(MATS['MI_mat_0003'])
    SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.cycles.samples = 40; SC.cycles.use_denoising = True; SC.render.resolution_x, SC.render.resolution_y = 1280, 720; SC.view_settings.view_transform = 'AgX'; SC.render.image_settings.file_format = 'PNG'
    w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.05, 0.055, 0.06, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 1.0; SC.world = w
    sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 3.0; so = bpy.data.objects.new('sun', sun); so.rotation_euler = mathutils.Vector((0.55, -0.6, -0.6)).to_track_quat('-Z', 'Y').to_euler(); SC.collection.objects.link(so)
    area = bpy.data.lights.new('fill', 'AREA'); area.energy = 2.0e6; area.size = 400; ao_ = bpy.data.objects.new('fill', area); ao_.location = (-600, 700, 500); ao_.rotation_euler = (mathutils.Vector((0, 0, 80)) - ao_.location).to_track_quat('-Z', 'Y').to_euler(); SC.collection.objects.link(ao_)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); cam.data.lens = 35; SC.collection.objects.link(cam); SC.camera = cam; os.makedirs(os.path.join(WORK, 'views'), exist_ok=True)
    for vn, eye in (('props-overview-front', (900, -160, 300)), ('props-overview-rear-right', (-620, 560, 340))):   # UE eye -> author (y, x, z)
        e = mathutils.Vector((eye[1], eye[0], eye[2])); cam.location = e; cam.rotation_euler = (mathutils.Vector((10, 0, 95)) - e).to_track_quat('-Z', 'Y').to_euler()
        SC.render.filepath = os.path.join(WORK, 'views', vn + '_CPU.png'); bpy.ops.render.render(write_still=True); print('P2_RENDER', vn, flush=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, 'blend', 'W06_props_p0.blend'), compress=True)
print('P2_BUILD_OK', TOT)
