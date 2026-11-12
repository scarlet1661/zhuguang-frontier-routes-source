# ART-SHIP-C03 candidate-p13-boarding-material (Claude): Blender step 1 - visibility in both poses and the new UV0 atlas (no bake).
#   * the two locked stair FBX are rebuilt from their raw arrays (loop k == FBX corner k, asserted), original UV0 loaded first;
#   * stowed (t0): eyes round the ship outside the hull box, inside the airlock and in the cabin at the inner door;
#     deployed (t1): the same outside eyes, eyes on the ground around the stair foot, and eyes walking up the ramp (160 cm above its centre line);
#     occluders: P7 hull, P5 interior, deck and the other stair part in the same pose. A face hit in either pose is visible (full texel density),
#     the others get 1/10. The hit counts per pose are kept for the backup tables.
# Usage: run_bl.ps1 -Script p13_uv.py -ScriptArgs "<work>|<source dir>|<angle deg>|<margin>"
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ARGS = sys.argv[sys.argv.index('--') + 1:]; WORK, SRCDIR = ARGS[0], ARGS[1]; ANGLE, MARGIN = float(ARGS[2]), float(ARGS[3])
sys.dont_write_bytecode = True; sys.path.insert(0, SRCDIR); import p13_common as C
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene; SC.unit_settings.system = 'METRIC'; SC.unit_settings.scale_length = 0.01; SC.unit_settings.length_unit = 'CENTIMETERS'
OBJ = {}; M = {}; REP = {'blender': bpy.app.version_string, 'angleLimitDeg': ANGLE, 'packMargin': MARGIN, 'meshes': {}}
for name in C.SRC:
    m = C.load(name); M[name] = m; polys = [m['corner'][s:e + 1].tolist() for s, e in zip(m['starts'], m['ends'])]
    me = bpy.data.meshes.new(name); me.from_pydata(m['V'].tolist(), [], polys); me.update()
    lv = np.zeros(len(me.loops), dtype=np.int64); me.loops.foreach_get('vertex_index', lv); assert (lv == m['corner']).all() and len(me.polygons) == len(polys), name
    me.uv_layers.new(name='UVMap').data.foreach_set('uv', m['uv0'].reshape(-1).astype(np.float64)); ob = bpy.data.objects.new(name, me); SC.collection.objects.link(ob); OBJ[name] = ob
STATIC = [C.raw_mesh(p)[2:] for p in C.OCC.values()]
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
    for Vo, corner, starts, ends in STATIC:
        Vt, Ft = tris(Vo, corner, starts, ends, np.eye(4)); b = len(V); V += Vt.tolist(); F += [(b + a, b + c, b + d) for a, c, d in Ft]; OWN += [None] * len(Ft)
    return BVHTree.FromPolygons(V, F, epsilon=0.0), OWN
dirs = []
for i in range(1024):
    z = 1 - 2 * (i + .5) / 1024; r = math.sqrt(1 - z * z); a = i * math.pi * (3 - math.sqrt(5)); dirs.append(Vector((r * math.cos(a), r * math.sin(a), z)))
R = lambda x, y, z: Vector((x, -y, z))                                                  # UE cm -> raw / build frame
ring = [R(-300 + (2122 + off) * math.cos(2 * math.pi * k / 48), (849 + off) * math.sin(2 * math.pi * k / 48), z) for off in (200, 900) for k in range(48) for z in (-200, -100, 300)]
EYES = {'t0': ring + [R(x, y, z) for x in range(115, 206, 30) for y in range(300, 391, 30) for z in (30, 130)] + [R(x, y, 130) for x in range(100, 221, 40) for y in (200, 250)],
        't1': ring + [R(x, y, z) for x in range(0, 321, 40) for y in range(450, 1101, 50) for z in (-200, -100)] + [R(160 + dx, 438 + 300 * s, -25 - 235 * s + 160) for s in np.linspace(0, 1, 12) for dx in (-30, 0, 30)]}
HIT = {}
for st in ('t0', 't1'):
    T, OWN = tree(st); h_ = {n: np.zeros(len(m['ends']), np.int64) for n, m in M.items()}
    for e in EYES[st]:
        for d in dirs:
            h = T.ray_cast(e, d, 6000)
            if h[0] is not None and OWN[h[2]] is not None: nm, f = OWN[h[2]]; h_[nm][f] += 1
    HIT[st] = h_
for n in M: np.save(os.path.join(WORK, 'hits_t0_%s.npy' % n), HIT['t0'][n]); np.save(os.path.join(WORK, 'hits_t1_%s.npy' % n), HIT['t1'][n])
VIS = {n: (HIT['t0'][n] > 0) | (HIT['t1'][n] > 0) for n in M}
REP['visibility'] = {'eyes': {k: len(v) for k, v in EYES.items()}, 'directionsPerEye': 1024, 'faces': {n: len(m['ends']) for n, m in M.items()}, 'visibleStowed': {n: int((HIT['t0'][n] > 0).sum()) for n in M},
                     'visibleDeployed': {n: int((HIT['t1'][n] > 0).sum()) for n in M}, 'visibleEither': {n: int(v.sum()) for n, v in VIS.items()}}
def select(pred):
    bpy.ops.object.mode_set(mode='OBJECT')
    for n, ob in OBJ.items():
        for p in ob.data.polygons: p.select = bool(pred(n, p.index))
    bpy.ops.object.mode_set(mode='EDIT')
for o in bpy.data.objects: o.select_set(True)
bpy.context.view_layer.objects.active = OBJ['SM_C03_AirlockStair']; bpy.ops.object.mode_set(mode='EDIT'); bpy.context.tool_settings.mesh_select_mode = (False, False, True); SC.tool_settings.use_uv_select_sync = True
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
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, 'C03_p13_uv.blend'), compress=True)
json.dump(REP, open(os.path.join(WORK, 'uv-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('P13_UV', json.dumps(REP['visibility']))
