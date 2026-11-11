# ART-UI-16 preview model candidate-preview-p0 (Claude, MAIN446): SM_ColdChainComponent, a cold-chain unit shown ONLY on the manufacturing page.
# One mesh, one material slot (mat_0028 = the installed cabinet coat of the K-01 cargo-bay cold housing), no texture, under 5,000 triangles.
# It is the thing being manufactured, drawn for a turntable: no ship mount, no collision, no animation, no interior.
# Design frame = UE local centimetres, +X forward, +Y right, +Z up, origin at the centre of the bounding box. The Blender build frame is that with
# y negated and faces reversed, exported as GP-011 / GP-012 / K-01 (axis_forward -Y, axis_up Z: node Lcl Rotation (0,0,180), UnitScaleFactor 1),
# so UE = (file x, -file y, file z) = these design coordinates.
# Blender 5.2, background, CPU only. Usage: run_bl.ps1 -Script cc_build.py -ScriptArgs "<work dir>|render"   (omit "render" to skip the two views)
import bpy, bmesh, sys, os, json, math
ARGS = sys.argv[sys.argv.index('--') + 1:]; WORK = ARGS[0]; RENDER = 'render' in ARGS[1:]; NAME = 'SM_ColdChainComponent'; SLOT = 'mat_0028'
PARTS = []                                                                 # (name, group, verts, faces, smoothFaces): every part is convex
def part(name, group, vs, fs, smooth=()):
    c = [sum(v[i] for v in vs) / len(vs) for i in range(3)]; out = []
    for f in fs:                                                           # wind every face so that its right-handed normal points away from the part centre
        a, b, d = vs[f[0]], vs[f[1]], vs[f[2]]; n = [(b[1] - a[1]) * (d[2] - a[2]) - (b[2] - a[2]) * (d[1] - a[1]), (b[2] - a[2]) * (d[0] - a[0]) - (b[0] - a[0]) * (d[2] - a[2]), (b[0] - a[0]) * (d[1] - a[1]) - (b[1] - a[1]) * (d[0] - a[0])]
        m = [sum(vs[i][k] for i in f) / len(f) for k in range(3)]; out.append(list(f) if sum(n[k] * (m[k] - c[k]) for k in range(3)) > 0 else list(reversed(f)))
    PARTS.append({'name': name, 'group': group, 'V': [tuple(v) for v in vs], 'F': out, 'smooth': set(smooth)})
def box(name, group, x0, x1, y0, y1, z0, z1):
    vs = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]; part(name, group, vs, [(0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)])
def prism(name, group, ring, axis, a0, a1, smooth=False):
    # ring: 2D points in the two axes that follow `axis` cyclically (x: y,z; y: z,x; z: x,y)
    put = {'x': lambda t, p: (t, p[0], p[1]), 'y': lambda t, p: (p[1], t, p[0]), 'z': lambda t, p: (p[0], p[1], t)}[axis]; n = len(ring)
    vs = [put(a0, p) for p in ring] + [put(a1, p) for p in ring]; fs = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n)), tuple(range(n, 2 * n))]
    part(name, group, vs, fs, range(n) if smooth else ())
def cyl(name, group, axis, c0, c1, a0, a1, r, n=16): prism(name, group, [(c0 + r * math.cos(2 * math.pi * (i + .5) / n), c1 + r * math.sin(2 * math.pi * (i + .5) / n)) for i in range(n)], axis, a0, a1, True)
def chamfer(x0, x1, y0, y1, c): return [(x0 + c, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1 - c), (x1 - c, y1), (x0 + c, y1), (x0, y1 - c), (x0, y0 + c)]
# ------------------------------------------------------------------ the unit, on its skid, z = 0 at the floor. Attached parts sink 0.5 cm into
# their parent and never share a face plane with it, so there is no coplanar overlap and no open seam.
box('skid_rail_L', 'skid', -76, 76, -33, -25, 0, 8.5); box('skid_rail_R', 'skid', -76, 76, 25, 33, 0, 8.5)
for i, x in enumerate((-62, 0, 62)): box('skid_cross_%d' % i, 'skid', x - 3, x + 3, -25.5, 25.5, 1.5, 7)
for i, (x, y) in enumerate(((-70, -29), (-70, 29), (70, -29), (70, 29))): box('skid_fork_%d' % i, 'skid', x - 5, x + 5, y - 5.5, y + 5.5, 7.5, 10.5)
# insulated cabinet (rear): chamfered body, plinth, roof cap, door on the right side, ribs on the left, two coolant ports on the back
prism('cabinet_plinth', 'cabinet', chamfer(-72, 18, -36, 36, 3), 'z', 8, 12.5); prism('cabinet_body', 'cabinet', chamfer(-74, 20, -38, 38, 6), 'z', 12, 90); prism('cabinet_roof', 'cabinet', chamfer(-68, 14, -32, 32, 4), 'z', 89.5, 94)
box('door_panel', 'cabinet', -62, 8, 37.5, 40, 18, 84); box('door_latch_bar', 'cabinet', -1, 2, 39.5, 42, 24, 78); box('door_latch_grip', 'cabinet', -6, 2.5, 41.5, 44, 48, 54)
for i, z in enumerate((26, 51, 76)): box('door_hinge_%d' % i, 'cabinet', -66, -61.5, 37.6, 41, z - 3, z + 3)
for i, z in enumerate((30, 51, 72)): box('side_rib_%d' % i, 'cabinet', -64, 10, -40, -37.5, z - 2, z + 2)
for i, y in enumerate((-16, 16)): cyl('port_flange_%d' % i, 'cabinet', 'x', y, 68, -78, -73.5, 8, 16); cyl('port_stub_%d' % i, 'cabinet', 'x', y, 68, -83, -77.5, 5, 12)
for i, (x, y) in enumerate(((-66, -30), (-66, 30), (12, -30), (12, 30))): box('lift_lug_%d' % i, 'cabinet', x - 3, x + 3, y - 1.5, y + 1.5, 93.5, 100)
# machinery deck (front): plate, compressor on saddles, receiver, condenser with slats and a fan ring, control box, pipes
box('deck_plate', 'machinery', 19.5, 78, -35, 35, 8, 13)
cyl('compressor_shell', 'machinery', 'y', 31, 40, -27, 9, 13, 20); cyl('compressor_cap_L', 'machinery', 'y', 31, 40, -31, -26.5, 9, 16); cyl('compressor_cap_R', 'machinery', 'y', 31, 40, 8.5, 13, 9, 16)
for i, y in enumerate((-20, 2)): box('compressor_saddle_%d' % i, 'machinery', 31, 49, y - 2.5, y + 2.5, 12.5, 22)
cyl('receiver_tank', 'machinery', 'z', 64, 24, 12.5, 52, 8, 16); cyl('receiver_cap', 'machinery', 'z', 64, 24, 51.5, 55, 5, 12)
for i, (x, y) in enumerate(((25, -31), (25, 31), (73, -31), (73, 31))): box('condenser_post_%d' % i, 'machinery', x - 2, x + 2, y - 2, y + 2, 12.5, 62.5)
box('condenser_frame', 'machinery', 22, 76, -34, 34, 62, 90)
for i in range(7): z = 65.5 + i * 3.4; box('condenser_slat_%d' % i, 'machinery', 75.5, 78, -30, 30, z, z + 1.8)
cyl('fan_ring', 'machinery', 'z', 49, 0, 89.5, 95, 23, 24); cyl('fan_hub', 'machinery', 'z', 49, 0, 94.5, 98, 6, 12)
for i in range(4):
    a = math.pi / 4 + i * math.pi / 2; ca, sa = math.cos(a), math.sin(a); w = 3.2; ring = [(49 + ca * 5 - sa * w, 0 + sa * 5 + ca * w), (49 + ca * 20 - sa * w, sa * 20 + ca * w), (49 + ca * 20 + sa * w, sa * 20 - ca * w), (49 + ca * 5 + sa * w, sa * 5 - ca * w)]
    prism('fan_blade_%d' % i, 'machinery', ring, 'z', 94.6, 96.4)
box('control_box', 'machinery', 56, 77, -32.2, -15, 12.3, 40); box('control_face', 'machinery', 76.5, 79, -30.5, -17.5, 20, 36)
# pipes: straight eight-sided runs that overlap at the corners, with a collar on each joint
cyl('pipe_suction_up', 'pipes', 'z', 40, -9, 43, 63, 2.4, 8); cyl('pipe_liquid_up', 'pipes', 'z', 64, 24, 54.5, 63, 2.0, 8)
cyl('pipe_cabinet_run', 'pipes', 'x', 20, 46, 19.5, 40, 2.5, 8); cyl('pipe_cabinet_drop', 'pipes', 'z', 40, 20, 40, 48, 2.3, 8); cyl('pipe_cabinet_in', 'pipes', 'y', 44.5, 40, 6, 22, 2.1, 8)
cyl('collar_suction', 'pipes', 'z', 40, -9, 59, 62.5, 3.6, 10); cyl('collar_liquid', 'pipes', 'z', 64, 24, 58, 61.5, 3.2, 10); cyl('collar_cabinet', 'pipes', 'x', 20, 46, 19.6, 23, 3.8, 10)
# ------------------------------------------------------------------ centre the bounding box on the origin
ALL = [v for p in PARTS for v in p['V']]; LO = [min(v[i] for v in ALL) for i in range(3)]; HI = [max(v[i] for v in ALL) for i in range(3)]; CEN = [(LO[i] + HI[i]) / 2 for i in range(3)]
for p in PARTS: p['V'] = [tuple(round(v[i] - CEN[i], 4) for i in range(3)) for v in p['V']]
EXT = [round(HI[i] - LO[i], 4) for i in range(3)]; TRIS = sum(len(f) - 2 for p in PARTS for f in p['F']); assert TRIS <= 5000, TRIS
# ------------------------------------------------------------------ Blender mesh: build frame (x, -y, z), faces reversed; smooth cylinder sides with sharp rims
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene; SC.unit_settings.system = 'METRIC'; SC.unit_settings.scale_length = 0.01; SC.unit_settings.length_unit = 'CENTIMETERS'
V, F, SM = [], [], []
for p in PARTS:
    b = len(V); V += [(x, -y, z) for x, y, z in p['V']]
    for i, f in enumerate(p['F']): F.append([b + k for k in reversed(f)]); SM.append(i in p['smooth'])
me = bpy.data.meshes.new(NAME); me.from_pydata(V, [], F); me.update()
for poly, s in zip(me.polygons, SM): poly.use_smooth = s
bm = bmesh.new(); bm.from_mesh(me)
for e in bm.edges: e.smooth = len(e.link_faces) == 2 and all(f.smooth for f in e.link_faces)
bm.to_mesh(me); bm.free(); me.update()
# two UV channels, both a box projection in metres: the installed M_Industrial reads TexCoord[1] in metres
for nm in ('UVMap', 'UV1'):
    uv = me.uv_layers.new(name=nm)
    for poly in me.polygons:
        n = poly.normal; ax = max(range(3), key=lambda i: abs(n[i]))
        for li in poly.loop_indices: co = me.vertices[me.loops[li].vertex_index].co; uv.data[li].uv = [(co[1], co[2]), (co[0], co[2]), (co[0], co[1])][ax][0] / 100.0, [(co[1], co[2]), (co[0], co[2]), (co[0], co[1])][ax][1] / 100.0
srgb = (0.278, 0.341, 0.369); lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in srgb]
mt = bpy.data.materials.new(SLOT); mt.use_nodes = True; bs = mt.node_tree.nodes['Principled BSDF']; bs.inputs['Base Color'].default_value = (*lin, 1); bs.inputs['Roughness'].default_value = 0.66; bs.inputs['Metallic'].default_value = 0.0
me.materials.append(mt); ob = bpy.data.objects.new(NAME, me); SC.collection.objects.link(ob)
# outward check in the build frame: every face normal points away from its part centre
k = 0
for p in PARTS:
    c = [sum(v[i] for v in p['V']) / len(p['V']) for i in range(3)]; c = (c[0], -c[1], c[2])
    for _ in p['F']: poly = me.polygons[k]; assert sum(poly.normal[i] * (poly.center[i] - c[i]) for i in range(3)) > 0, (p['name'], k); k += 1
os.makedirs(os.path.join(WORK, 'fbx'), exist_ok=True); os.makedirs(os.path.join(WORK, 'blend'), exist_ok=True); os.makedirs(os.path.join(WORK, 'data'), exist_ok=True)
import io_scene_fbx.export_fbx_bin as fbx_export
fbx_export.units_blender_to_fbx_factor = lambda scene: 1.0
ob.select_set(True); bpy.context.view_layer.objects.active = ob
bpy.ops.export_scene.fbx(filepath=os.path.join(WORK, 'fbx', NAME + '.fbx'), use_selection=True, use_active_collection=False, global_scale=1.0, apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Y', axis_up='Z',
                         use_space_transform=True, bake_space_transform=False, object_types={'MESH'}, use_mesh_modifiers=True, mesh_smooth_type='OFF', add_leaf_bones=False, bake_anim=False, path_mode='STRIP')
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, 'blend', NAME + '.blend'), compress=True)
# ------------------------------------------------------------------ data: design-frame mesh for the page preview and the report
tris = []; pv = []
for p in PARTS:
    b = len(pv); pv += [list(v) for v in p['V']]
    for f in p['F']: tris += [[b + f[0], b + f[i], b + f[i + 1]] for i in range(1, len(f) - 1)]
groups = {}
for p in PARTS: groups.setdefault(p['group'], {'parts': 0, 'triangles': 0}); groups[p['group']]['parts'] += 1; groups[p['group']]['triangles'] += sum(len(f) - 2 for f in p['F'])
json.dump({'name': NAME, 'frame': 'UE local cm: +X forward, +Y right, +Z up; origin at the bounding-box centre', 'vertices': pv, 'triangles': tris}, open(os.path.join(WORK, 'data', 'preview-mesh.json'), 'w', encoding='utf-8', newline='\n'), separators=(',', ':'))
json.dump({'name': NAME, 'triangles': TRIS, 'polygons': len(F), 'vertices': len(V), 'parts': len(PARTS), 'groups': groups, 'extentCm': EXT, 'boundsCm': {'min': [round(-e / 2, 4) for e in EXT], 'max': [round(e / 2, 4) for e in EXT]},
           'floorZ': round(-EXT[2] / 2, 4), 'materialSlot': SLOT, 'smoothFaces': sum(SM), 'blender': bpy.app.version_string, 'partList': [{'name': p['name'], 'group': p['group'], 'triangles': sum(len(f) - 2 for f in p['F'])} for p in PARTS]},
          open(os.path.join(WORK, 'data', 'build-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1)
print('CC_BUILD', NAME, 'tris', TRIS, 'parts', len(PARTS), 'extent', EXT)
# ------------------------------------------------------------------ two CPU inspection views (Cycles, CPU device), plain coat colour, no texture
if RENDER:
    SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.cycles.samples = 48; SC.cycles.use_adaptive_sampling = True; SC.cycles.use_denoising = True; SC.render.resolution_x, SC.render.resolution_y = 1280, 960; SC.render.image_settings.file_format = 'PNG'
    try: bpy.context.preferences.addons['cycles'].preferences.compute_device_type = 'NONE'
    except Exception: pass
    w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.20, 0.22, 0.24, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.9; SC.world = w
    gm = bpy.data.meshes.new('ground'); z = -EXT[2] / 2; gm.from_pydata([(-900, -900, z), (900, -900, z), (900, 900, z), (-900, 900, z)], [], [[0, 1, 2, 3]]); g = bpy.data.objects.new('ground', gm); SC.collection.objects.link(g)
    gmat = bpy.data.materials.new('ground'); gmat.use_nodes = True; gmat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.045, 0.05, 0.055, 1); gmat.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.9; gm.materials.append(gmat)
    def light(kind, loc, energy, size=None):
        d = bpy.data.lights.new(kind, kind); d.energy = energy
        if size: d.size = size
        o = bpy.data.objects.new(kind, d); o.location = loc; SC.collection.objects.link(o); return o
    def aim(o, target=(0, 0, 0)):
        import mathutils; o.rotation_euler = (mathutils.Vector(target) - o.location).to_track_quat('-Z', 'Y').to_euler()
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); cam.data.lens = 60; cam.data.clip_start = 5; cam.data.clip_end = 5000; SC.collection.objects.link(cam); SC.camera = cam
    os.makedirs(os.path.join(WORK, 'views'), exist_ok=True)
    # design eye (x, y, z) -> build frame (x, -y, z)
    for nm, eye in (('view-front-right', (330, 290, 150)), ('view-rear-left', (-330, -290, 170))):
        for o in [o for o in SC.objects if o.type == 'LIGHT']: bpy.data.objects.remove(o)
        e = (eye[0], -eye[1], eye[2]); cam.location = e; aim(cam, (0, 0, -4))
        k1 = light('AREA', (e[0] * .6 - e[1] * .5, e[1] * .6 + e[0] * .5, 330), 5.5e6, 260); aim(k1); k2 = light('AREA', (e[0] * .7 + e[1] * .6, e[1] * .7 - e[0] * .6, 120), 1.6e6, 300); aim(k2); k3 = light('AREA', (-e[0] * .8, -e[1] * .8, 260), 2.2e6, 200); aim(k3)
        SC.render.filepath = os.path.join(WORK, 'views', nm + '.png'); bpy.ops.render.render(write_still=True); print('CC_RENDER', nm)
