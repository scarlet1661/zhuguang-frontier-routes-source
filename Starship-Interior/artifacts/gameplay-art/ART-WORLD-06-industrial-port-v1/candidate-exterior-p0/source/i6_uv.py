# ART-WORLD-06 industrial port (Claude, MAIN495 item 1): Blender step - visibility and the new shared UV0 atlas of the six hub modules (no bake).
#   * the six frozen FBX are rebuilt from their raw arrays (loop k == FBX corner k, asserted); nothing else is exported from Blender;
#   * visibility: BVH of the whole site as placed by the frozen WORLD-04 assembly (34 author instances + 7 reused WORLD-02 LOD2 units), eyes along
#     the -X approach corridor, on two rings round the station and over the pad (UE site cm); a face hit from any eye in any of its instances is visible;
#   * Smart UV per face (angle limit), islands averaged to one world scale, unseen faces and the glass slot (shared MI_W04_GreyGlass, not textured)
#     shrunk to 1/8, then all six pieces packed into one atlas.
# Usage: run_bl.ps1 -Script i6_uv.py -ScriptArgs "<work>|<source dir>|<angle deg>|<margin>"
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ARGS = sys.argv[sys.argv.index('--') + 1:]; WORK, SRCDIR = ARGS[0], ARGS[1]; ANGLE, MARGIN = float(ARGS[2]), float(ARGS[3])
sys.dont_write_bytecode = True; sys.path.insert(0, SRCDIR); import i6_common as C
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene; SC.unit_settings.system = 'METRIC'; SC.unit_settings.scale_length = 0.01; SC.unit_settings.length_unit = 'CENTIMETERS'
OBJ = {}; M = {}
for name in C.PIECES:
    m = C.load(name); M[name] = m; polys = [m['corner'][s:e + 1].tolist() for s, e in zip(m['starts'], m['ends'])]
    me = bpy.data.meshes.new(name); me.from_pydata(m['V'].tolist(), [], polys); me.update()
    lv = np.zeros(len(me.loops), dtype=np.int64); me.loops.foreach_get('vertex_index', lv); assert (lv == m['corner']).all() and len(me.polygons) == len(polys), name
    me.uv_layers.new(name='UV0').data.foreach_set('uv', m['uv0'].reshape(-1).astype(np.float64)); ob = bpy.data.objects.new(name, me); SC.collection.objects.link(ob); OBJ[name] = ob
T, OWN = C.site_tris(); tree = BVHTree.FromPolygons([tuple(v) for v in T.reshape(-1, 3)], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(T))], epsilon=0.0)
start = {}; k = 0
for i, (iid, key) in enumerate(OWN):
    if iid not in start: start[iid] = i
EYES = [Vector((x, y, z)) for x in (-40000, -30000, -20000, -12000) for y in (-3000, 0, 3000) for z in (500, 1800, 3200)]
EYES += [Vector((R_ * math.cos(2 * math.pi * k / 24), 6000 + R_ * math.sin(2 * math.pi * k / 24), z)) for R_ in (16000, 26000) for k in range(24) for z in (800, 6000)]
EYES += [Vector((x, y, z)) for x in range(-5000, 5001, 2500) for y in (-4000, 0, 4000) for z in (200, 1500)]
# rays aimed at sample points of every face of every instance (centroid + 3 interior points); a front-facing, unoccluded point makes the face visible
HIT = {n: np.zeros(len(M[n]['ends']), np.int64) for n in C.PIECES}
for e_ in C.SITE['instances']:
    n = e_['piece']
    if n not in M: continue
    m = M[n]; R = np.array([e_['xAxisUe'], e_['yAxisUe'], e_['zAxisUe']], float).T * e_.get('scale', 1.0); L0 = np.array(e_['locationUeCm']); base = start[e_['id']]
    P3 = m['UE'][m['corner']].reshape(-1, 3, 3) @ R.T + L0; NF = (m['NC'].reshape(-1, 3, 3).mean(1)[:, [1, 0, 2]]) @ R.T; NF /= np.linalg.norm(NF, axis=1, keepdims=True)
    for f in range(len(P3)):
        a, b, c = P3[f]; pts = [(a + b + c) / 3] + [a * w0 + b * w1 + c * (1 - w0 - w1) for w0, w1 in ((.6, .2), (.2, .6), (.2, .2))]
        for p in pts:
            q = Vector(p + NF[f] * 2.0)
            for ey in EYES:
                d = q - ey
                if d.dot(Vector(NF[f])) >= 0: continue
                h = tree.ray_cast(ey, d.normalized(), d.length + 1.0)
                if h[0] is None or h[2] == base + f or (h[0] - ey).length >= d.length - 5.0: HIT[n][f] += 1; break
            if HIT[n][f]: break
# group coplanar connected faces (what Smart UV turns into one island): a group is visible if any member is
for n, m in M.items():
    nf = len(m['ends']); NF = m['NC'].reshape(-1, 3, 3).mean(1); NF /= np.linalg.norm(NF, axis=1, keepdims=True); D = (m['V'][m['corner']].reshape(-1, 3, 3)[:, 0] * NF).sum(1)
    par = list(range(nf)); vf = {}
    def root(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for f in range(nf):
        for v in m['corner'][3 * f:3 * f + 3]: vf.setdefault(tuple(np.round(m['V'][v], 2)), []).append(f)          # by position: flat faces may not share vertex indices
    for fs in vf.values():
        for i in fs:
            for j in fs:
                if i < j and NF[i] @ NF[j] > 0.9999 and abs(D[i] - D[j]) < 0.05 and m['slot'][i] == m['slot'][j]: par[root(i)] = root(j)
    grp = np.array([root(i) for i in range(nf)]); gv = {g: bool((HIT[n][grp == g] > 0).any()) for g in set(grp)}; HIT[n] = np.where([gv[g] for g in grp], np.maximum(HIT[n], 1), 0); np.save(os.path.join(WORK, 'group_%s.npy' % n), grp)
VIS = {n: HIT[n] > 0 for n in C.PIECES}
GLASS = {n: np.array([C.SLOTS[n][s] == 'MI_W04_GreyGlass' for s in M[n]['slot']]) for n in C.PIECES}
def select(pred):
    bpy.ops.object.mode_set(mode='OBJECT')
    for n, ob in OBJ.items():
        for p in ob.data.polygons: p.select = bool(pred(n, p.index))
    bpy.ops.object.mode_set(mode='EDIT')
for o in bpy.data.objects: o.select_set(True)
bpy.context.view_layer.objects.active = OBJ[C.PIECES[0]]; bpy.ops.object.mode_set(mode='EDIT'); bpy.context.tool_settings.mesh_select_mode = (False, False, True); SC.tool_settings.use_uv_select_sync = True
select(lambda n, i: True)
bpy.ops.uv.smart_project(angle_limit=math.radians(ANGLE), margin_method='FRACTION', island_margin=0.0, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
bpy.ops.uv.average_islands_scale()
bpy.ops.object.mode_set(mode='OBJECT')
SHRINK = {}
for n, ob in OBJ.items():
    uvl = ob.data.uv_layers['UV0'].data; SHRINK[n] = 0
    for p in ob.data.polygons:
        if (not VIS[n][p.index]) or GLASS[n][p.index]:
            SHRINK[n] += 1
            for li in p.loop_indices: uvl[li].uv = (uvl[li].uv[0] * 0.125, uvl[li].uv[1] * 0.125)
bpy.ops.object.mode_set(mode='EDIT'); select(lambda n, i: True)
bpy.ops.uv.pack_islands(udim_source='CLOSEST_UDIM', rotate=True, rotate_method='ANY', scale=True, merge_overlap=False, margin_method='FRACTION', margin=MARGIN, pin=False, shape_method='CONCAVE')
bpy.ops.object.mode_set(mode='OBJECT')
REP = {'blender': bpy.app.version_string, 'angleLimitDeg': ANGLE, 'packMargin': MARGIN, 'eyes': len(EYES), 'samplePointsPerFace': 4, 'siteTriangles': len(T), 'meshes': {}}
for name, ob in OBJ.items():
    me = ob.data; uv = np.zeros(len(me.loops) * 2); me.uv_layers['UV0'].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2); np.save(os.path.join(WORK, 'uv0_%s.npy' % name), uv); np.save(os.path.join(WORK, 'vis_%s.npy' % name), HIT[name])
    REP['meshes'][name] = {'faces': len(M[name]['ends']), 'visibleFaces': int(VIS[name].sum()), 'glassFaces': int(GLASS[name].sum()), 'shrunkFaces': SHRINK[name], 'uvBounds': [uv.min(0).tolist(), uv.max(0).tolist()]}
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, 'W06_industrial_uv.blend'), compress=True)
json.dump(REP, open(os.path.join(WORK, 'uv-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('I6_UV', json.dumps(REP['meshes']))
