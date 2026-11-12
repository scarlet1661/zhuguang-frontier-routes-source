# ART-SHIP-C03 candidate-p8-interior-material (Claude, MAIN471): Blender step 1 - visibility, the new UV0 atlas, AO bake.
#   * the four locked FBX are rebuilt from their raw arrays (loop k == FBX corner k, asserted) with their ORIGINAL UV0 loaded first;
#   * protected faces (SM_C03_Interior slot mat_0003 = the three instrument screen planes + supports) are never selected: their UV0 stays the source values;
#   * visibility: rays from a grid of standing (160 cm) and crouching (60 cm) eyes over every Deck surface, plus the pilot eye, against all four meshes;
#     faces hit = visible. Visible faces get full texel density, faces never hit get 1/10 (still valid, still in the atlas);
#   * one Smart UV Project per group, hidden islands scaled 0.1, one shared pack; AO baked by Cycles CPU into one 2048 image.
# Blender 5.2, background, CPU. Usage: run_bl.ps1 -Script p8_uv.py -ScriptArgs "<work>|<source dir>|<angle deg>|<margin>|<ao samples>"
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ARGS = sys.argv[sys.argv.index('--') + 1:]; WORK, SRCDIR = ARGS[0], ARGS[1]; ANGLE, MARGIN, AOS = float(ARGS[2]), float(ARGS[3]), int(ARGS[4])
sys.dont_write_bytecode = True; sys.path.insert(0, SRCDIR); import p8_common as C
RES = 2048
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene; SC.unit_settings.system = 'METRIC'; SC.unit_settings.scale_length = 0.01; SC.unit_settings.length_unit = 'CENTIMETERS'
OBJ = {}; M = {}; REP = {'blender': bpy.app.version_string, 'angleLimitDeg': ANGLE, 'packMargin': MARGIN, 'aoSamples': AOS, 'meshes': {}}
for name in C.SRC:
    m = C.load(name); M[name] = m; polys = [m['corner'][s:e + 1].tolist() for s, e in zip(m['starts'], m['ends'])]
    me = bpy.data.meshes.new(name); me.from_pydata(m['V'].tolist(), [], polys); me.update()
    lv = np.zeros(len(me.loops), dtype=np.int64); me.loops.foreach_get('vertex_index', lv); assert (lv == m['corner']).all() and len(me.polygons) == len(polys), name
    uv = me.uv_layers.new(name='UVMap'); uv.data.foreach_set('uv', m['uv0'].reshape(-1).astype(np.float64))
    ob = bpy.data.objects.new(name, me); SC.collection.objects.link(ob); OBJ[name] = ob
# ------------------------------------------------------------------ visibility from walkable eyes (raw frame = (UE x, -UE y, UE z))
V, F, OWN = [], [], []
for name, m in M.items():
    b = len(V); V += m['V'].tolist()
    for f, (s, e) in enumerate(zip(m['starts'], m['ends'])):
        cs = m['corner'][s:e + 1]
        for i in range(1, len(cs) - 1): F.append((b + cs[0], b + cs[i], b + cs[i + 1])); OWN.append((name, f))
T = BVHTree.FromPolygons(V, F, epsilon=0.0)
n_dir = 384; dirs = []
for i in range(n_dir):
    z = 1 - 2 * (i + .5) / n_dir; r = math.sqrt(1 - z * z); a = i * math.pi * (3 - math.sqrt(5)); dirs.append(Vector((r * math.cos(a), r * math.sin(a), z)))
eyes = []
for x in range(-1450, 951, 50):
    for y in range(-425, 426, 50):
        h = T.ray_cast(Vector((x, y, 150)), Vector((0, 0, -1)), 400)               # start below every ceiling, above the flight deck (Z 100)
        if h[0] is None: continue
        nm, f = OWN[h[2]]
        if nm != 'SM_C03_Deck' or abs(h[1].z) < 0.7: continue
        for dz in (60, 160): eyes.append(h[0] + Vector((0, 0, dz)))
HIT = {n: np.zeros(len(m['ends']), np.int64) for n, m in M.items()}
for e in eyes:
    for d in dirs:
        h = T.ray_cast(e, d, 3000)
        if h[0] is not None: nm, f = OWN[h[2]]; HIT[nm][f] += 1
# fixed eyes sampled densely (8192 directions): the seated pilot eye with head offsets, and the aisle view eye (raw frame: y = -UE y)
dense = []
for i in range(8192):
    z = 1 - 2 * (i + .5) / 8192; r = math.sqrt(1 - z * z); a = i * math.pi * (3 - math.sqrt(5)); dense.append(Vector((r * math.cos(a), r * math.sin(a), z)))
FIXED = [Vector((842 + dx, dy, 220 + dz)) for dx in (-15, 0, 15) for dy in (-20, 0, 20) for dz in (-10, 0, 10)] + [Vector((70, -200, 140))]
for e in FIXED:
    for d in dense:
        h = T.ray_cast(e, d, 3000)
        if h[0] is not None: nm, f = OWN[h[2]]; HIT[nm][f] += 1
eyes += FIXED
REP['visibility'] = {'eyes': len(eyes), 'directionsPerEye': n_dir, 'fixedEyes': {'count': len(FIXED), 'directions': 8192, 'what': 'pilot eye (842, 0, 220) +-15 / 20 / 10 cm and the aisle view eye (70, 200, 140), UE'}, 'visibleFaces': {n: int((v > 0).sum()) for n, v in HIT.items()}, 'faces': {n: len(m['ends']) for n, m in M.items()}}
for n, v in HIT.items(): np.save(os.path.join(WORK, 'hits_%s.npy' % n), v)
# ------------------------------------------------------------------ unwrap: visible group, hidden group (scaled 0.1), protected never touched
def select(pred):
    bpy.ops.object.mode_set(mode='OBJECT')
    for n, ob in OBJ.items():
        for p in ob.data.polygons: p.select = bool(pred(n, p.index))
    bpy.ops.object.mode_set(mode='EDIT')
for o in bpy.data.objects: o.select_set(True)
bpy.context.view_layer.objects.active = OBJ['SM_C03_Interior']; bpy.ops.object.mode_set(mode='EDIT'); bpy.context.tool_settings.mesh_select_mode = (False, False, True)
bpy.context.scene.tool_settings.use_uv_select_sync = True
for group in ('visible', 'hidden'):
    select(lambda n, i, g=group: (not M[n]['protected'][i]) and ((HIT[n][i] > 0) == (g == 'visible')))
    bpy.ops.uv.smart_project(angle_limit=math.radians(ANGLE), margin_method='FRACTION', island_margin=0.0, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
    if group == 'hidden':
        bpy.ops.object.mode_set(mode='OBJECT')
        for n, ob in OBJ.items():
            uvl = ob.data.uv_layers['UVMap'].data; idx = [li for p in ob.data.polygons if (not M[n]['protected'][p.index]) and HIT[n][p.index] == 0 for li in p.loop_indices]
            if idx:
                a = np.array([uvl[i].uv[:] for i in idx]) * 0.1
                for i, u in zip(idx, a): uvl[i].uv = u
        bpy.ops.object.mode_set(mode='EDIT')
select(lambda n, i: not M[n]['protected'][i])
bpy.ops.uv.pack_islands(udim_source='CLOSEST_UDIM', rotate=True, rotate_method='ANY', scale=True, merge_overlap=False, margin_method='FRACTION', margin=MARGIN, pin=False, shape_method='CONCAVE')
bpy.ops.object.mode_set(mode='OBJECT')
for name, ob in OBJ.items():
    me = ob.data; uv = np.zeros(len(me.loops) * 2); me.uv_layers['UVMap'].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
    m = M[name]; pc = np.concatenate([np.arange(s, e + 1) for s, e, p in zip(m['starts'], m['ends'], m['protected']) if p]) if m['protected'].any() else np.zeros(0, int)
    assert np.array_equal(uv[pc], m['uv0'][pc].astype(np.float32).astype(np.float64)) or np.abs(uv[pc] - m['uv0'][pc]).max() < 1e-5, 'protected UV0 moved'
    uv[pc] = m['uv0'][pc]                                                          # exact source doubles for the protected corners
    np.save(os.path.join(WORK, 'uv0_%s.npy' % name), uv); free = np.setdiff1d(np.arange(len(uv)), pc)
    REP['meshes'][name] = {'faces': len(m['ends']), 'protectedFaces': int(m['protected'].sum()), 'uvBoundsNonProtected': [uv[free].min(0).tolist(), uv[free].max(0).tolist()]}
# ------------------------------------------------------------------ AO bake over the new UV0
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.cycles.samples = AOS; SC.cycles.use_denoising = False
try: bpy.context.preferences.addons['cycles'].preferences.compute_device_type = 'NONE'
except Exception: pass
w = bpy.data.worlds.new('w'); w.light_settings.distance = 120.0; SC.world = w
img = bpy.data.images.new('C03_p8_ao', RES, RES, float_buffer=True, alpha=False)
dummy = bpy.data.images.new('protected_not_used', 64, 64, float_buffer=True, alpha=False)   # protected faces keep source UV0 (outside 0..1): they bake into this throw-away image
for name, ob in OBJ.items():
    ob.data.materials.clear()
    for tag, im in (('bake_', img), ('bake_protected_', dummy)):
        m = bpy.data.materials.new(tag + name); m.use_nodes = True; n = m.node_tree.nodes.new('ShaderNodeTexImage'); n.image = im; m.node_tree.nodes.active = n; ob.data.materials.append(m)
    for p in ob.data.polygons: p.material_index = 1 if M[name]['protected'][p.index] else 0
for o in bpy.data.objects: o.select_set(True)
SC.render.bake.margin = 16; SC.render.bake.margin_type = 'EXTEND'
bpy.ops.object.bake(type='AO', margin=16, use_clear=True)
px = np.zeros(RES * RES * 4, dtype=np.float32); img.pixels.foreach_get(px); np.save(os.path.join(WORK, 'ao.npy'), px.reshape(RES, RES, 4)[:, :, 0].copy())
for ob in OBJ.values(): ob.data.materials.clear()
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, 'C03_p8_uv.blend'), compress=True)
json.dump(REP, open(os.path.join(WORK, 'uv-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('P8_UV', json.dumps(REP['visibility']), json.dumps({k: v['uvBoundsNonProtected'] for k, v in REP['meshes'].items()}))
