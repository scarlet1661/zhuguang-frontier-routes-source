# ART-SHIP-C03 candidate-p7-exterior-material (Claude, MAIN465): Blender step 1 - the new UV0 atlas and the AO bake.
#   * the three locked FBX are read RAW (k6_fbxio, no importer): each mesh is rebuilt from the file's own Vertices / PolygonVertexIndex, so
#     Blender loop k == FBX polygon-vertex k (checked) and the UV written back maps one-to-one onto the frozen corner order;
#   * Smart UV Project on all three meshes together (one shared space, uniform texel density), then one pack with a fixed gutter;
#   * AO is baked by Cycles on the CPU into one 2048 image over the same UV0 (hull + both doors closed, nothing else).
# Output: <work>/uv0_<mesh>.npy (corners x 2, float64), <work>/ao.npy (2048 x 2048 float32, row 0 = v 0), <work>/uv-report.json, <work>/C03_p7_uv.blend
# Blender 5.2, background, CPU. Usage: run_bl.ps1 -Script p7_uv.py -ScriptArgs "<work dir>|<source dir>|<angle deg>|<margin>|<ao samples>"
import bpy, bmesh, sys, os, json, math
import numpy as np
ARGS = sys.argv[sys.argv.index('--') + 1:]; WORK, SRCDIR = ARGS[0], ARGS[1]; ANGLE, MARGIN, AOS = float(ARGS[2]), float(ARGS[3]), int(ARGS[4])
sys.dont_write_bytecode = True; sys.path.insert(0, SRCDIR); import k6_fbxio as K
SHIP = os.path.dirname(SRCDIR.rstrip('\\/'))
SRC = {'SM_C03_Hull': os.path.join(SHIP, 'candidate-p4-windshield', 'fbx', 'SM_C03_Hull.fbx'), 'SM_C03_CargoDoor_Fore': os.path.join(SHIP, 'staging-p0', 'fbx', 'SM_C03_CargoDoor_Fore.fbx'),
       'SM_C03_CargoDoor_Aft': os.path.join(SHIP, 'staging-p0', 'fbx', 'SM_C03_CargoDoor_Aft.fbx')}
RES = 2048
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene; SC.unit_settings.system = 'METRIC'; SC.unit_settings.scale_length = 0.01; SC.unit_settings.length_unit = 'CENTIMETERS'
OBJ = {}; REP = {'blender': bpy.app.version_string, 'angleLimitDeg': ANGLE, 'packMargin': MARGIN, 'aoSamples': AOS, 'meshes': {}}
for name, path in SRC.items():
    doc = K.read(path); objs = [n for n in doc['top'] if n.name == 'Objects'][0]; g = objs.one('Geometry')
    V = K.value(g.one('Vertices').props[0]).reshape(-1, 3); PVI = K.value(g.one('PolygonVertexIndex').props[0]); corner = np.where(PVI < 0, -PVI - 1, PVI)
    ends = np.where(PVI < 0)[0]; starts = np.r_[0, ends[:-1] + 1]; polys = [corner[s:e + 1].tolist() for s, e in zip(starts, ends)]
    me = bpy.data.meshes.new(name); me.from_pydata(V.tolist(), [], polys); me.update()
    lv = np.zeros(len(me.loops), dtype=np.int64); me.loops.foreach_get('vertex_index', lv); assert len(lv) == len(corner) and (lv == corner).all(), name   # loop k == FBX corner k
    assert len(me.vertices) == len(V) and len(me.polygons) == len(polys), name
    me.uv_layers.new(name='UVMap'); ob = bpy.data.objects.new(name, me); SC.collection.objects.link(ob); OBJ[name] = ob
    REP['meshes'][name] = {'source': path, 'vertices': len(V), 'polygons': len(polys), 'corners': len(corner)}
for o in bpy.data.objects: o.select_set(True)
bpy.context.view_layer.objects.active = OBJ['SM_C03_Hull']; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=math.radians(ANGLE), margin_method='FRACTION', island_margin=0.0, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
bpy.ops.uv.select_all(action='SELECT')
bpy.ops.uv.pack_islands(udim_source='CLOSEST_UDIM', rotate=True, rotate_method='ANY', scale=True, merge_overlap=False, margin_method='FRACTION', margin=MARGIN, pin=False, shape_method='CONCAVE')
bpy.ops.object.mode_set(mode='OBJECT')
for name, ob in OBJ.items():
    me = ob.data; uv = np.zeros(len(me.loops) * 2); me.uv_layers['UVMap'].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
    np.save(os.path.join(WORK, 'uv0_%s.npy' % name), uv); REP['meshes'][name]['uvBounds'] = [uv.min(0).tolist(), uv.max(0).tolist()]
# ------------------------------------------------------------------ AO bake (Cycles, CPU) over the new UV0
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.cycles.samples = AOS; SC.cycles.use_denoising = False
try: bpy.context.preferences.addons['cycles'].preferences.compute_device_type = 'NONE'
except Exception: pass
w = bpy.data.worlds.new('w'); w.light_settings.distance = 120.0; SC.world = w
img = bpy.data.images.new('C03_p7_ao', RES, RES, float_buffer=True, alpha=False)
for name, ob in OBJ.items():
    m = bpy.data.materials.new('bake_' + name); m.use_nodes = True; n = m.node_tree.nodes.new('ShaderNodeTexImage'); n.image = img; m.node_tree.nodes.active = n
    ob.data.materials.clear(); ob.data.materials.append(m)
for o in bpy.data.objects: o.select_set(True)
SC.render.bake.margin = 16; SC.render.bake.margin_type = 'EXTEND'; SC.render.bake.use_clear = True
bpy.ops.object.bake(type='AO', margin=16, use_clear=True)
px = np.zeros(RES * RES * 4, dtype=np.float32); img.pixels.foreach_get(px); ao = px.reshape(RES, RES, 4)[:, :, 0].copy(); np.save(os.path.join(WORK, 'ao.npy'), ao)
REP['ao'] = {'distanceCm': 120.0, 'samples': AOS, 'mean': float(ao.mean()), 'min': float(ao.min())}
for ob in OBJ.values(): ob.data.materials.clear()
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, 'C03_p7_uv.blend'), compress=True)
json.dump(REP, open(os.path.join(WORK, 'uv-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('P7_UV', json.dumps({k: v.get('uvBounds') for k, v in REP['meshes'].items()}), REP['ao'])
