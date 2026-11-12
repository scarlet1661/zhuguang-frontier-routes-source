# ART-MODULE-02 jump-core preview model candidate-preview-p0 (Claude, MAIN493): SM_JumpCore, the jump core as the manufacturing page shows it.
# Preview only: no ship mount, collision, animation, markers or LOD. One mesh, three installed slots (mat_0028 coat / mat_0000 dark / mat_0003 metal),
# no texture, <= 4,000 triangles, <= 160 x 100 x 100 cm.
# Read at a glance: an open protective frame (square tubes, rear X-brace, top bars), inside it a horizontal core vessel whose middle is a recessed
# dark core cavity crossed by six tie rods, and a front power interface (panel + two round sockets with pins) fed by a conduit from the vessel.
# Design frame = UE local cm, +X front, +Y right, +Z up, origin at the bounding-box centre. Build frame (x, -y, z) with faces reversed, exported
# as UI-16 SM_ColdChainComponent / GP-011 / GP-012 / K-01 (axis_forward -Y, axis_up Z: node Lcl Rotation (0,0,180), UnitScaleFactor 1), so
# UE = (file x, -file y, file z) = the design coordinates. Two UV layers, box projection in metres (installed M_Industrial reads UV1).
# Blender 5.2, background, CPU only. Usage: run_bl.ps1 -Script jc_build.py -ScriptArgs "<work dir>|<attempt tag>|render"
import bpy, bmesh, sys, os, json, math
ARGS = sys.argv[sys.argv.index('--') + 1:]; WORK, TAG = ARGS[0], ARGS[1]; RENDER = 'render' in ARGS[2:]; NAME = 'SM_JumpCore'
SLOTS = ['mat_0028', 'mat_0000', 'mat_0003']; COAT, DARK, METAL = 0, 1, 2
STAND = {'mat_0028': ((0.278, 0.341, 0.369), 0.66, 0.0), 'mat_0000': ((0.094, 0.141, 0.157), 0.58, 0.0), 'mat_0003': ((0.53, 0.55, 0.55), 0.45, 1.0)}   # sRGB stand-ins used by every earlier CPU view
PARTS = []
def part(name, group, slot, vs, fs, smooth=()):
    c = [sum(v[i] for v in vs) / len(vs) for i in range(3)]; out = []
    for f in fs:
        a, b, d = vs[f[0]], vs[f[1]], vs[f[2]]; n = [(b[1] - a[1]) * (d[2] - a[2]) - (b[2] - a[2]) * (d[1] - a[1]), (b[2] - a[2]) * (d[0] - a[0]) - (b[0] - a[0]) * (d[2] - a[2]), (b[0] - a[0]) * (d[1] - a[1]) - (b[1] - a[1]) * (d[0] - a[0])]
        m = [sum(vs[i][k] for i in f) / len(f) for k in range(3)]; out.append(list(f) if sum(n[k] * (m[k] - c[k]) for k in range(3)) > 0 else list(reversed(f)))
    PARTS.append({'name': name, 'group': group, 'slot': slot, 'V': [tuple(v) for v in vs], 'F': out, 'smooth': set(smooth)})
BOXF = [(0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)]
def box(name, group, slot, x0, x1, y0, y1, z0, z1): part(name, group, slot, [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)], BOXF)
def obox(name, group, slot, p0, p1, w, h, side):
    """oriented box from p0 to p1, cross-section w (along `side`) x h"""
    a = [p1[i] - p0[i] for i in range(3)]; L = math.sqrt(sum(x * x for x in a)); a = [x / L for x in a]; u = list(side); d = sum(u[i] * a[i] for i in range(3)); u = [u[i] - d * a[i] for i in range(3)]; ul = math.sqrt(sum(x * x for x in u)); u = [x / ul for x in u]
    v = [a[1] * u[2] - a[2] * u[1], a[2] * u[0] - a[0] * u[2], a[0] * u[1] - a[1] * u[0]]; vs = []
    for p in (p0, p1):
        for sv in (-h / 2, h / 2):
            for su in (-w / 2, w / 2): vs.append(tuple(p[i] + u[i] * su + v[i] * sv for i in range(3)))
    part(name, group, slot, vs, BOXF)
def cyl(name, group, slot, axis, c0, c1, a0, a1, r, n=16, phase=0.5):
    put = {'x': lambda t, p: (t, p[0], p[1]), 'y': lambda t, p: (p[1], t, p[0]), 'z': lambda t, p: (p[0], p[1], t)}[axis]
    ring = [(c0 + r * math.cos(2 * math.pi * (i + phase) / n), c1 + r * math.sin(2 * math.pi * (i + phase) / n)) for i in range(n)]
    vs = [put(a0, p) for p in ring] + [put(a1, p) for p in ring]; fs = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n)), tuple(range(n, 2 * n))]
    part(name, group, slot, vs, fs, range(n))
# ------------------------------------------------------------------ design (z = 0 at the floor). Attached parts sink 0.3-0.5 cm into their parent and
# never share a face plane with it (UI-16 lesson: crossing members get different sections).
DES = {   # attempt 1: metal flanges / rods / rims and a dark panel read black in the preview scene (no sky, no reflections) and the panel hid the vessel front
 'attempt-1': {'drumR': 33.0, 'coreR': 21.0, 'flangeR': 36.5, 'socketR': 8.5, 'socketZ': 40.0, 'cavity': 16.5, 'flangeSlot': METAL, 'rodSlot': METAL, 'panelSlot': DARK, 'rimSlot': METAL, 'panelZ': (14, 64), 'conduitZ': None},
 'attempt-2': {'drumR': 33.0, 'coreR': 21.0, 'flangeR': 36.5, 'socketR': 8.5, 'socketZ': 29.0, 'cavity': 22.5, 'flangeSlot': COAT, 'rodSlot': COAT, 'panelSlot': COAT, 'rimSlot': DARK, 'panelZ': (12, 46), 'conduitZ': 29.0}}[TAG]
ZC = 49.0                                                                                  # vessel axis height
# protective frame (coat): four corner posts on dark pads, bottom and top rails, two bottom cross members, two top bars, rear X-brace
for i, (x, y) in enumerate(((-72, -44), (-72, 44), (72, -44), (72, 44))):
    box('frame_pad_%d' % i, 'frame', DARK, x - 5, x + 5, y - 5, y + 5, 0, 3); box('frame_post_%d' % i, 'frame', COAT, x - 3, x + 3, y - 3, y + 3, 2.5, 94)
for i, y in enumerate((-44, 44)):
    box('frame_rail_bottom_x_%d' % i, 'frame', COAT, -69.5, 69.5, y - 2.8, y + 2.8, 4.0, 9.6); box('frame_rail_top_x_%d' % i, 'frame', COAT, -69.5, 69.5, y - 2.8, y + 2.8, 88.0, 93.6)
for i, x in enumerate((-72, 72)):
    box('frame_rail_bottom_y_%d' % i, 'frame', COAT, x - 2.8, x + 2.8, -41.5, 41.5, 4.2, 9.8); box('frame_rail_top_y_%d' % i, 'frame', COAT, x - 2.8, x + 2.8, -41.5, 41.5, 87.8, 93.4)
for i, x in enumerate((-40, 40)):
    box('frame_cross_bottom_%d' % i, 'frame', COAT, x - 3, x + 3, -41.5, 41.5, 4.4, 10.0); box('frame_bar_top_%d' % i, 'frame', COAT, x - 2.5, x + 2.5, -41.5, 41.5, 88.6, 93.0)
obox('frame_brace_rear_a', 'frame', COAT, (-72, -41.6, 9.0), (-72, 41.6, 88.6), 4.0, 3.2, (1, 0, 0)); obox('frame_brace_rear_b', 'frame', COAT, (-72, 41.6, 9.0), (-72, -41.6, 88.6), 3.4, 3.0, (1, 0, 0))
# core vessel: two coat drums, metal flanges, saddles on the cross members; the cavity between the inner flanges shows the dark core and six metal tie rods
R, RC, RF = DES['drumR'], DES['coreR'], DES['flangeR']
CV = DES['cavity']
for i, (a0, a1) in enumerate(((-61, -CV - 2.5), (CV + 2.5, 61))): cyl('vessel_drum_%d' % i, 'vessel', COAT, 'x', 0, ZC, a0, a1, R, 32)
for i, (a0, a1) in enumerate(((-63, -58.5), (-CV - 4.5, -CV), (CV, CV + 4.5), (58.5, 63))): cyl('vessel_flange_%d' % i, 'vessel', DES['flangeSlot'], 'x', 0, ZC, a0, a1, RF, 32, 0.0)
cyl('core_cavity_core', 'cavity', DARK, 'x', 0, ZC, -CV - 1.5, CV + 1.5, RC, 32, 0.25)
for k in range(6):
    a = math.radians(30 + 60 * k); cyl('core_cavity_rod_%d' % k, 'cavity', DES['rodSlot'], 'x', 29 * math.cos(a), ZC + 29 * math.sin(a), -CV - 1.0, CV + 1.0, 1.8, 8)
top_at = lambda y: ZC - math.sqrt(R * R - y * y)
for i, x in enumerate((-40, 40)): box('vessel_saddle_%d' % i, 'vessel', DARK, x - 3.6, x + 3.6, -18, 18, 9.5, top_at(18) + 0.5)
# power interface (front): dark panel between the front posts, two sockets (metal rim, dark housing, three metal pins), conduit from the vessel
box('power_panel', 'power', DES['panelSlot'], 70.6, 73.4, -41.5, 41.5, *DES['panelZ'])
cyl('power_conduit', 'power', DARK, 'x', 0, DES['conduitZ'] if DES['conduitZ'] is not None else ZC, 62.5, 71.0, 7.0 if DES['conduitZ'] is None else 6.0, 16)
for i, y in enumerate((-17.0, 17.0)):
    zc = DES['socketZ']; cyl('power_socket_rim_%d' % i, 'power', DES['rimSlot'], 'x', y, zc, 72.9, 75.4, DES['socketR'] + 1.6, 24); cyl('power_socket_body_%d' % i, 'power', DARK, 'x', y, zc, 74.9, 79.6, DES['socketR'], 24)
    for k in range(3):
        a = math.radians(90 + 120 * k); cyl('power_socket_pin_%d_%d' % (i, k), 'power', METAL, 'x', y + 3.6 * math.cos(a), zc + 3.6 * math.sin(a), 79.2, 81.5, 1.3, 8)
# ------------------------------------------------------------------ centre the bounding box on the origin
ALL = [v for p in PARTS for v in p['V']]; LO = [min(v[i] for v in ALL) for i in range(3)]; HI = [max(v[i] for v in ALL) for i in range(3)]; CEN = [(LO[i] + HI[i]) / 2 for i in range(3)]
for p in PARTS: p['V'] = [tuple(round(v[i] - CEN[i], 4) for i in range(3)) for v in p['V']]
EXT = [round(HI[i] - LO[i], 4) for i in range(3)]; TRIS = sum(len(f) - 2 for p in PARTS for f in p['F']); assert TRIS <= 4000, TRIS; assert all(e <= m for e, m in zip(EXT, (160, 100, 100))), EXT
# ------------------------------------------------------------------ Blender mesh in the build frame (x, -y, z), faces reversed
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene; SC.unit_settings.system = 'METRIC'; SC.unit_settings.scale_length = 0.01; SC.unit_settings.length_unit = 'CENTIMETERS'
V, F, SM, MI = [], [], [], []
for p in PARTS:
    b = len(V); V += [(x, -y, z) for x, y, z in p['V']]
    for i, f in enumerate(p['F']): F.append([b + k for k in reversed(f)]); SM.append(i in p['smooth']); MI.append(p['slot'])
me = bpy.data.meshes.new(NAME); me.from_pydata(V, [], F); me.update()
for poly, s, m in zip(me.polygons, SM, MI): poly.use_smooth = s; poly.material_index = m
bm = bmesh.new(); bm.from_mesh(me)
for e in bm.edges: e.smooth = len(e.link_faces) == 2 and all(f.smooth for f in e.link_faces)
bm.to_mesh(me); bm.free(); me.update()
for nm in ('UVMap', 'UV1'):
    uv = me.uv_layers.new(name=nm)
    for poly in me.polygons:
        n = poly.normal; ax = max(range(3), key=lambda i: abs(n[i]))
        for li in poly.loop_indices: co = me.vertices[me.loops[li].vertex_index].co; pr = [(co[1], co[2]), (co[0], co[2]), (co[0], co[1])][ax]; uv.data[li].uv = (pr[0] / 100.0, pr[1] / 100.0)
for s in SLOTS:
    col, rough, metal = STAND[s]; lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in col]
    mt = bpy.data.materials.new(s); mt.use_nodes = True; bs = mt.node_tree.nodes['Principled BSDF']; bs.inputs['Base Color'].default_value = (*lin, 1); bs.inputs['Roughness'].default_value = rough; bs.inputs['Metallic'].default_value = metal; me.materials.append(mt)
ob = bpy.data.objects.new(NAME, me); SC.collection.objects.link(ob)
k = 0
for p in PARTS:
    c = [sum(v[i] for v in p['V']) / len(p['V']) for i in range(3)]; c = (c[0], -c[1], c[2])
    for _ in p['F']: poly = me.polygons[k]; assert sum(poly.normal[i] * (poly.center[i] - c[i]) for i in range(3)) > 0, (p['name'], k); k += 1
for d in ('fbx', 'blend', 'data'): os.makedirs(os.path.join(WORK, d), exist_ok=True)
import io_scene_fbx.export_fbx_bin as fbx_export
fbx_export.units_blender_to_fbx_factor = lambda scene: 1.0
ob.select_set(True); bpy.context.view_layer.objects.active = ob
bpy.ops.export_scene.fbx(filepath=os.path.join(WORK, 'fbx', NAME + '.fbx'), use_selection=True, use_active_collection=False, global_scale=1.0, apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Y', axis_up='Z',
                         use_space_transform=True, bake_space_transform=False, object_types={'MESH'}, use_mesh_modifiers=True, mesh_smooth_type='OFF', add_leaf_bones=False, bake_anim=False, path_mode='STRIP')
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, 'blend', NAME + '.blend'), compress=True)
tris = []; pv = []; tslot = []
for p in PARTS:
    b = len(pv); pv += [list(v) for v in p['V']]
    for f in p['F']: tris += [[b + f[0], b + f[i], b + f[i + 1]] for i in range(1, len(f) - 1)]; tslot += [p['slot']] * (len(f) - 2)
groups = {}
for p in PARTS: g = groups.setdefault(p['group'], {'parts': 0, 'triangles': 0, 'slots': set()}); g['parts'] += 1; g['triangles'] += sum(len(f) - 2 for f in p['F']); g['slots'].add(SLOTS[p['slot']])
for g in groups.values(): g['slots'] = sorted(g['slots'])
json.dump({'name': NAME, 'frame': 'UE local cm: +X front, +Y right, +Z up; origin at the bounding-box centre', 'slots': SLOTS, 'vertices': pv, 'triangles': tris, 'triangleSlot': tslot}, open(os.path.join(WORK, 'data', 'preview-mesh.json'), 'w', encoding='utf-8', newline='\n'), separators=(',', ':'))
json.dump({'name': NAME, 'attempt': TAG, 'design': DES, 'triangles': TRIS, 'polygons': len(F), 'vertices': len(V), 'parts': len(PARTS), 'groups': groups, 'extentCm': EXT, 'boundsCm': {'min': [round(-e / 2, 4) for e in EXT], 'max': [round(e / 2, 4) for e in EXT]},
           'floorZ': round(-EXT[2] / 2, 4), 'designOffsetCm': [round(c, 4) for c in CEN], 'slots': SLOTS, 'trianglesPerSlot': {s: sum(1 for t in tslot if t == i) for i, s in enumerate(SLOTS)}, 'smoothFaces': sum(SM), 'blender': bpy.app.version_string,
           'partList': [{'name': p['name'], 'group': p['group'], 'slot': SLOTS[p['slot']], 'triangles': sum(len(f) - 2 for f in p['F'])} for p in PARTS]},
          open(os.path.join(WORK, 'data', 'build-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1)
print('JC_BUILD', NAME, TAG, 'tris', TRIS, 'parts', len(PARTS), 'extent', EXT)
# ------------------------------------------------------------------ two CPU views at the page's own framing (512 x 384, horizontal FOV 35, sphere fit x1.1)
# lights as SWayfarerModelPreview: FPreviewScene light (-40, -67.5) 1.8 + fills (-35, 140) 1.0 and (30, -65) 0.65, no shadows, no sky, no GI;
# background = the render target clear colour (0.018, 0.028, 0.034). Direct light only (0 bounces). Stand-in colours, not the engine materials.
if RENDER:
    import mathutils
    SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.cycles.samples = 32; SC.cycles.use_denoising = False; SC.cycles.max_bounces = 0; SC.render.resolution_x, SC.render.resolution_y = 512, 384
    SC.render.image_settings.file_format = 'PNG'; SC.view_settings.view_transform = 'Standard'; SC.render.film_transparent = False
    try: bpy.context.preferences.addons['cycles'].preferences.compute_device_type = 'NONE'
    except Exception: pass
    w = bpy.data.worlds.new('w'); w.use_nodes = True; nt = w.node_tree; bg = nt.nodes['Background']; bg.inputs[0].default_value = (0.018, 0.028, 0.034, 1); bg.inputs[1].default_value = 1.0
    lp = nt.nodes.new('ShaderNodeLightPath'); mx = nt.nodes.new('ShaderNodeMixShader'); out = nt.nodes['World Output']; blk = nt.nodes.new('ShaderNodeBackground'); blk.inputs[1].default_value = 0.0
    nt.links.new(lp.outputs['Is Camera Ray'], mx.inputs[0]); nt.links.new(blk.outputs[0], mx.inputs[1]); nt.links.new(bg.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs[0]); SC.world = w
    def ue_vec(pitch, yaw):
        p, y = math.radians(pitch), math.radians(yaw); return (math.cos(p) * math.cos(y), math.cos(p) * math.sin(y), math.sin(p))
    for nm_, (pt, yw, it) in (('scene', (-40, -67.5, 1.8)), ('fill_a', (-35, 140, 1.0)), ('fill_b', (30, -65, 0.65))):
        d = ue_vec(pt, yw); db = mathutils.Vector((d[0], -d[1], d[2])); L = bpy.data.lights.new(nm_, 'SUN'); L.energy = it; L.use_shadow = False; L.angle = 0.0
        o = bpy.data.objects.new(nm_, L); o.rotation_euler = db.to_track_quat('-Z', 'Y').to_euler(); SC.collection.objects.link(o)
    RAD = max(math.sqrt(sum(c * c for c in v)) for p in PARTS for v in p['V'])                # bounds sphere about the box centre (= mesh origin)
    VH = math.atan(math.tan(math.radians(17.5)) * 0.75); DIST = RAD / math.sin(VH) * 1.1
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); cam.data.sensor_fit = 'HORIZONTAL'; cam.data.angle = math.radians(35); cam.data.clip_start = 5; cam.data.clip_end = 5000; SC.collection.objects.link(cam); SC.camera = cam
    os.makedirs(os.path.join(WORK, 'views'), exist_ok=True); VIEWS = {}
    for nm_, (pt, yw) in (('preview-default-yaw-35-pitch18', (18, -35)), ('preview-rear-yaw145-pitch18', (18, 145))):
        d = ue_vec(pt, yw); e = mathutils.Vector((d[0] * DIST, -d[1] * DIST, d[2] * DIST)); cam.location = e; cam.rotation_euler = (-e).to_track_quat('-Z', 'Y').to_euler()
        SC.render.filepath = os.path.join(WORK, 'views', nm_ + '.png'); bpy.ops.render.render(write_still=True); VIEWS[nm_] = {'pitch': pt, 'yaw': yw, 'distanceCm': round(DIST, 2)}; print('JC_RENDER', nm_)
    json.dump({'sphereRadiusCm': round(RAD, 3), 'verticalHalfDeg': round(math.degrees(VH), 4), 'distanceZoom1Cm': round(DIST, 2), 'views': VIEWS, 'size': [512, 384], 'samples': 32, 'bounces': 0,
               'lights': 'FPreviewScene (-40,-67.5) 1.8; (-35,140) 1.0; (30,-65) 0.65; no shadows, no sky', 'background': [0.018, 0.028, 0.034]}, open(os.path.join(WORK, 'data', 'view-setup.json'), 'w', encoding='utf-8', newline='\n'), indent=1)
