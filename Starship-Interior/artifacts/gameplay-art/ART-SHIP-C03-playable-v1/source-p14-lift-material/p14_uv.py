# ART-SHIP-C03 candidate-p14-lift-material (Claude): Blender step 1 - visibility in the three loading states and the new UV0 atlas (no bake).
# Method copied from P13 p13_uv.py:
#   * the five locked FBX are rebuilt from their raw arrays (loop k == FBX corner k, asserted), original UV0 loaded first;
#   * eyes (UE cm, converted to the raw frame): cabin grid round the lift (standing 160 / crouched 90 cm above the deck), the P13 ring round the
#     ship outside the hull box, and a ground grid on the port side where the platform lands (standing / crouched); deck state = cabin + ring,
#     extended and ground = all three;
#   * occluders: P7 hull, P5 interior, P0 deck, the P7 aft cargo door open, the eight frozen supports and the other lift parts in the same state.
# A face hit in any state is visible (full texel density), the others get 1/10. Hit counts per state are kept for the backup tables.
# Usage: run_bl.ps1 -Script p14_uv.py -ScriptArgs "<work>|<source dir>|<angle deg>|<margin>"
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ARGS = sys.argv[sys.argv.index('--') + 1:]; WORK, SRCDIR = ARGS[0], ARGS[1]; ANGLE, MARGIN = float(ARGS[2]), float(ARGS[3])
sys.dont_write_bytecode = True; sys.path.insert(0, SRCDIR); import p14_common as C
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene; SC.unit_settings.system = 'METRIC'; SC.unit_settings.scale_length = 0.01; SC.unit_settings.length_unit = 'CENTIMETERS'
OBJ = {}; M = {}; REP = {'blender': bpy.app.version_string, 'angleLimitDeg': ANGLE, 'packMargin': MARGIN, 'meshes': {}}
for name in C.SRC:
    m = C.load(name); M[name] = m; polys = [m['corner'][s:e + 1].tolist() for s, e in zip(m['starts'], m['ends'])]
    me = bpy.data.meshes.new(name); me.from_pydata(m['V'].tolist(), [], polys); me.update()
    lv = np.zeros(len(me.loops), dtype=np.int64); me.loops.foreach_get('vertex_index', lv); assert (lv == m['corner']).all() and len(me.polygons) == len(polys), name
    me.uv_layers.new(name='UVMap').data.foreach_set('uv', m['uv0'].reshape(-1).astype(np.float64)); ob = bpy.data.objects.new(name, me); SC.collection.objects.link(ob); OBJ[name] = ob
STATIC = [C.raw_mesh(p)[2:] for p in C.OCC.values()]; MOVING = {n: C.raw_mesh(p)[2:] for n, p in list(C.SUPF.items()) + [C.DOOR]}
def tris(V, corner, starts, ends, Mx):
    Vt = (np.c_[V, np.ones(len(V))] @ Mx.T)[:, :3]; F = []
    for s, e in zip(starts, ends):
        cs = corner[s:e + 1]; F += [(cs[0], cs[i], cs[i + 1]) for i in range(1, len(cs) - 1)]
    return Vt, F
def tree(state):
    V, F, OWN = [], [], []
    for name, m in M.items():
        Vt, Ft = tris(m['V'], m['corner'], m['starts'], m['ends'], C.raw_matrix(name, state)); b = len(V); V += Vt.tolist()
        fo = np.repeat(np.arange(len(m['ends'])), [e - s - 1 for s, e in zip(m['starts'], m['ends'])]); F += [(b + a, b + c, b + d) for a, c, d in Ft]; OWN += [(name, int(f)) for f in fo]
    for (Vo, corner, starts, ends), Mx in [(x, np.eye(4)) for x in STATIC] + [(x, C.raw_matrix(n, state)) for n, x in MOVING.items()]:
        Vt, Ft = tris(Vo, corner, starts, ends, Mx); b = len(V); V += Vt.tolist(); F += [(b + a, b + c, b + d) for a, c, d in Ft]; OWN += [None] * len(Ft)
    return BVHTree.FromPolygons(V, F, epsilon=0.0), OWN
dirs = []
for i in range(1024):
    z = 1 - 2 * (i + .5) / 1024; r = math.sqrt(1 - z * z); a = i * math.pi * (3 - math.sqrt(5)); dirs.append(Vector((r * math.cos(a), r * math.sin(a), z)))
R = lambda x, y, z: Vector((x, -y, z))                                                  # UE cm -> raw / build frame
ring = [R(-300 + (2122 + off) * math.cos(2 * math.pi * k / 48), (849 + off) * math.sin(2 * math.pi * k / 48), z) for off in (200, 900) for k in range(48) for z in (-200, -100, 300)]
cabin = [R(x, y, z) for x in range(-1100, -449, 50) for y in range(-420, -99, 40) for z in (60, 130)]
ground = [R(x, y, z) for x in range(-1150, -399, 50) for y in range(-1350, -749, 60) for z in (-200, -100)]
EYES = {'deck': cabin + ring, 'extended': cabin + ring + ground, 'ground': cabin + ring + ground}
HIT = {}
for st in C.STATES:
    T, OWN = tree(st); h_ = {n: np.zeros(len(m['ends']), np.int64) for n, m in M.items()}
    for e in EYES[st]:
        for d in dirs:
            h = T.ray_cast(e, d, 6000)
            if h[0] is not None and OWN[h[2]] is not None: nm, f = OWN[h[2]]; h_[nm][f] += 1
    HIT[st] = h_
    for n in M: np.save(os.path.join(WORK, 'hits_%s_%s.npy' % (st, n)), h_[n])
VIS = {n: np.any([HIT[s][n] > 0 for s in C.STATES], axis=0) for n in M}
REP['visibility'] = {'eyes': {k: len(v) for k, v in EYES.items()}, 'directionsPerEye': 1024, 'faces': {n: len(m['ends']) for n, m in M.items()},
                     'visibleByState': {s: {n: int((HIT[s][n] > 0).sum()) for n in M} for s in C.STATES}, 'visibleAny': {n: int(v.sum()) for n, v in VIS.items()}}
def select(pred):
    bpy.ops.object.mode_set(mode='OBJECT')
    for n, ob in OBJ.items():
        for p in ob.data.polygons: p.select = bool(pred(n, p.index))
    bpy.ops.object.mode_set(mode='EDIT')
for o in bpy.data.objects: o.select_set(True)
bpy.context.view_layer.objects.active = OBJ['SM_C03_CargoLift_Platform']; bpy.ops.object.mode_set(mode='EDIT'); bpy.context.tool_settings.mesh_select_mode = (False, False, True); SC.tool_settings.use_uv_select_sync = True
for group in ('visible', 'hidden'):
    select(lambda n, i, g=group: bool(VIS[n][i]) == (g == 'visible'))
    bpy.ops.uv.smart_project(angle_limit=math.radians(ANGLE), margin_method='FRACTION', island_margin=0.0, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
    if group == 'hidden':
        bpy.ops.object.mode_set(mode='OBJECT')
        for n, ob in OBJ.items():
            uvl = ob.data.uv_layers['UVMap'].data
            for p in ob.data.polygons:
                if not VIS[n][p.index]:
                    for li in p.loop_indices: uvl[li].uv = (uvl[li].uv[0] * 0.1, uvl[li].uv[1] * 0.1)
        bpy.ops.object.mode_set(mode='EDIT')
select(lambda n, i: True)
bpy.ops.uv.pack_islands(udim_source='CLOSEST_UDIM', rotate=True, rotate_method='ANY', scale=True, merge_overlap=False, margin_method='FRACTION', margin=MARGIN, pin=False, shape_method='CONCAVE')
bpy.ops.object.mode_set(mode='OBJECT')
for name, ob in OBJ.items():
    me = ob.data; uv = np.zeros(len(me.loops) * 2); me.uv_layers['UVMap'].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2); np.save(os.path.join(WORK, 'uv0_%s.npy' % name), uv)
    REP['meshes'][name] = {'faces': len(M[name]['ends']), 'uvBounds': [uv.min(0).tolist(), uv.max(0).tolist()]}
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, 'C03_p14_uv.blend'), compress=True)
json.dump(REP, open(os.path.join(WORK, 'uv-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('P14_UV', json.dumps(REP['visibility']))
