# ART-SHIP-C03 candidate-p9-gear-material (Claude): Blender step 1 - visibility (deployed and stowed), the new UV0 atlas, AO bake.
#   * the nine locked gear FBX are rebuilt from their raw arrays (loop k == FBX corner k, asserted), original UV0 loaded first;
#   * occluders: P4 hull and the six gear doors (r1 nose doors), every moving part at the frozen m1.json pose of the state tested;
#   * deployed (t 0.00): rays from 1,536 eyes - three rings round the ship at 9 / 16 / 26 m and 4 heights, plus a grid under the belly at
#     standing height; a gear face hit at least once is visible and gets full texel density, the others 1/10;
#   * stowed (t 1.00): the same eyes and directions; any gear face hit is reported (expected none: doors closed);
#   * AO baked by Cycles CPU into one 1024 image in the deployed pose with the hull and open doors as occluders.
# Usage: run_bl.ps1 -Script p9_uv.py -ScriptArgs "<work>|<source dir>|<angle deg>|<margin>|<ao samples>"
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
ARGS = sys.argv[sys.argv.index('--') + 1:]; WORK, SRCDIR = ARGS[0], ARGS[1]; ANGLE, MARGIN, AOS = float(ARGS[2]), float(ARGS[3]), int(ARGS[4])
sys.dont_write_bytecode = True; sys.path.insert(0, SRCDIR); import p9_common as C
RES = 1024
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene; SC.unit_settings.system = 'METRIC'; SC.unit_settings.scale_length = 0.01; SC.unit_settings.length_unit = 'CENTIMETERS'
OBJ = {}; M = {}; REP = {'blender': bpy.app.version_string, 'angleLimitDeg': ANGLE, 'packMargin': MARGIN, 'aoSamples': AOS, 'meshes': {}}
for name in C.SRC:
    m = C.load(name); M[name] = m; polys = [m['corner'][s:e + 1].tolist() for s, e in zip(m['starts'], m['ends'])]
    me = bpy.data.meshes.new(name); me.from_pydata(m['V'].tolist(), [], polys); me.update()
    lv = np.zeros(len(me.loops), dtype=np.int64); me.loops.foreach_get('vertex_index', lv); assert (lv == m['corner']).all() and len(me.polygons) == len(polys), name
    me.uv_layers.new(name='UVMap').data.foreach_set('uv', m['uv0'].reshape(-1).astype(np.float64)); ob = bpy.data.objects.new(name, me); SC.collection.objects.link(ob); OBJ[name] = ob
OCC = {}
for name, path in list(C.DOORS.items()) + [('SM_C03_Hull', C.HULL)]:
    _, _, V, corner, starts, ends = C.raw_mesh(path); me = bpy.data.meshes.new('occ_' + name); me.from_pydata(V.tolist(), [], [corner[s:e + 1].tolist() for s, e in zip(starts, ends)]); me.update()
    ob = bpy.data.objects.new('occ_' + name, me); SC.collection.objects.link(ob); OCC[name] = (ob, V, corner, starts, ends)
def tris(V, corner, starts, ends, Mx):
    Vt = (np.c_[V, np.ones(len(V))] @ Mx.T)[:, :3]; F = []
    for s, e in zip(starts, ends):
        cs = corner[s:e + 1]; F += [(cs[0], cs[i], cs[i + 1]) for i in range(1, len(cs) - 1)]
    return Vt, F
def scene_tree(t):
    V, F, OWN = [], [], []
    for name, m in M.items():
        Vt, Ft = tris(m['V'], m['corner'], m['starts'], m['ends'], C.raw_matrix(name, t)); b = len(V); V += Vt.tolist()
        fo = np.repeat(np.arange(len(m['ends'])), [e - s - 1 for s, e in zip(m['starts'], m['ends'])])
        F += [(b + a, b + c, b + d) for a, c, d in Ft]; OWN += [(name, int(f)) for f in fo]
    for name, (ob, Vo, corner, starts, ends) in OCC.items():
        Vt, Ft = tris(Vo, corner, starts, ends, C.raw_matrix(name, t) if name != 'SM_C03_Hull' else np.eye(4)); b = len(V); V += Vt.tolist(); F += [(b + a, b + c, b + d) for a, c, d in Ft]; OWN += [None] * len(Ft)
    return BVHTree.FromPolygons(V, F, epsilon=0.0), OWN
n_dir = 1024; dirs = []
for i in range(n_dir):
    z = 1 - 2 * (i + .5) / n_dir; r = math.sqrt(1 - z * z); a = i * math.pi * (3 - math.sqrt(5)); dirs.append(Vector((r * math.cos(a), r * math.sin(a), z)))
eyes = []
for off in (200, 900, 1900):                                                     # ellipses wholly outside the hull box (half extents 1500 x 600 about X -300): a = 1500 sqrt2 + off, b = 600 sqrt2 + off
    for k in range(48):
        a = 2 * math.pi * k / 48
        for z in (-200, -100, 300, 900): eyes.append(Vector((-300 + (2122 + off) * math.cos(a), (849 + off) * math.sin(a), z)))
for x in range(-1600, 1101, 150):                                                # under the belly (bottom Z -130) at crouch height above the ground (-260)
    for y in range(-400, 401, 200): eyes.append(Vector((x, y, -200)))
VIS = {}
for t in ('0.00', '1.00'):
    T, OWN = scene_tree(t); HIT = {n: np.zeros(len(m['ends']), np.int64) for n, m in M.items()}
    for e in eyes:
        for d in dirs:
            h = T.ray_cast(e, d, 6000)
            if h[0] is not None and OWN[h[2]] is not None: nm, f = OWN[h[2]]; HIT[nm][f] += 1
    VIS[t] = HIT
HIT = VIS['0.00']
for n, v in HIT.items(): np.save(os.path.join(WORK, 'hits_%s.npy' % n), v); np.save(os.path.join(WORK, 'stowed_hits_%s.npy' % n), VIS['1.00'][n])
REP['visibility'] = {'eyes': len(eyes), 'directionsPerEye': n_dir, 'deployedVisibleFaces': {n: int((v > 0).sum()) for n, v in HIT.items()}, 'faces': {n: len(m['ends']) for n, m in M.items()},
                     'stowedVisibleFaces': {n: int((v > 0).sum()) for n, v in VIS['1.00'].items()}, 'stowedRayHitsOnGear': int(sum(v.sum() for v in VIS['1.00'].values()))}
# ------------------------------------------------------------------ unwrap: visible group full density, never-seen group x 0.1, one shared pack
def select(pred):
    bpy.ops.object.mode_set(mode='OBJECT')
    for n, ob in OBJ.items():
        for p in ob.data.polygons: p.select = bool(pred(n, p.index))
    bpy.ops.object.mode_set(mode='EDIT')
for o in bpy.data.objects: o.select_set(o.name in OBJ)
bpy.context.view_layer.objects.active = OBJ['SM_C03_Gear_MainLeft_Outer']; bpy.ops.object.mode_set(mode='EDIT'); bpy.context.tool_settings.mesh_select_mode = (False, False, True); SC.tool_settings.use_uv_select_sync = True
for group in ('visible', 'hidden'):
    select(lambda n, i, g=group: (HIT[n][i] > 0) == (g == 'visible'))
    bpy.ops.uv.smart_project(angle_limit=math.radians(ANGLE), margin_method='FRACTION', island_margin=0.0, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
    if group == 'hidden':
        bpy.ops.object.mode_set(mode='OBJECT')
        for n, ob in OBJ.items():
            uvl = ob.data.uv_layers['UVMap'].data
            for p in ob.data.polygons:
                if HIT[n][p.index] == 0:
                    for li in p.loop_indices: uvl[li].uv = (uvl[li].uv[0] * 0.1, uvl[li].uv[1] * 0.1)
        bpy.ops.object.mode_set(mode='EDIT')
select(lambda n, i: True)
bpy.ops.uv.pack_islands(udim_source='CLOSEST_UDIM', rotate=True, rotate_method='ANY', scale=True, merge_overlap=False, margin_method='FRACTION', margin=MARGIN, pin=False, shape_method='CONCAVE')
bpy.ops.object.mode_set(mode='OBJECT')
for name, ob in OBJ.items():
    me = ob.data; uv = np.zeros(len(me.loops) * 2); me.uv_layers['UVMap'].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2); np.save(os.path.join(WORK, 'uv0_%s.npy' % name), uv)
    REP['meshes'][name] = {'faces': len(M[name]['ends']), 'uvBounds': [uv.min(0).tolist(), uv.max(0).tolist()]}
# ------------------------------------------------------------------ AO bake, deployed pose, hull + open doors occlude
for name, (ob, *_r) in OCC.items():
    if name != 'SM_C03_Hull': ob.matrix_world = Matrix(C.raw_matrix(name, '0.00').tolist())
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.cycles.samples = AOS; SC.cycles.use_denoising = False
try: bpy.context.preferences.addons['cycles'].preferences.compute_device_type = 'NONE'
except Exception: pass
w = bpy.data.worlds.new('w'); w.light_settings.distance = 60.0; SC.world = w
img = bpy.data.images.new('C03_p9_ao', RES, RES, float_buffer=True, alpha=False)
for name, ob in OBJ.items():
    m = bpy.data.materials.new('bake_' + name); m.use_nodes = True; n = m.node_tree.nodes.new('ShaderNodeTexImage'); n.image = img; m.node_tree.nodes.active = n; ob.data.materials.clear(); ob.data.materials.append(m)
for o in bpy.data.objects: o.select_set(o.name in OBJ)
bpy.context.view_layer.objects.active = OBJ['SM_C03_Gear_MainLeft_Outer']; SC.render.bake.margin = 8; SC.render.bake.margin_type = 'EXTEND'
bpy.ops.object.bake(type='AO', margin=8, use_clear=True)
px = np.zeros(RES * RES * 4, dtype=np.float32); img.pixels.foreach_get(px); np.save(os.path.join(WORK, 'ao.npy'), px.reshape(RES, RES, 4)[:, :, 0].copy())
for ob in OBJ.values(): ob.data.materials.clear()
for name, (ob, *_r) in OCC.items(): bpy.data.objects.remove(ob)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, 'C03_p9_uv.blend'), compress=True)
json.dump(REP, open(os.path.join(WORK, 'uv-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('P9_UV', json.dumps(REP['visibility']))
