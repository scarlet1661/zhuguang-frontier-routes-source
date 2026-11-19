# 北辰 east docking head: (1) editable .blend (one object per part, W04 author frame cm) + one FBX exported with the WORLD-04 exporter settings;
# (2) same-camera CPU before / after at 720p (installed station greybox; after + docking head). Light = WORLD-04 preview sun 3.4 + sky 0.035, AgX 0.
# Cameras (site m): arrival = the Outer564 / Hangar646 game camera (eye (-260, -26, 24), P -1.335295, Y 15.054317, fov 62); deck = a person 1.60 m above the
# deck on the walkway west of the head, fov 76 (new, CPU only); overview = the Outer564 overview game camera.
# Usage: run_bl.ps1 -Script b1_export_render_bl.py -ScriptArgs "<scene dir>|<head dir>|<out dir>"
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]; SCN, HD, OUT = A[0], A[1], A[2]
for d_ in ('fbx', 'blend', 'rnd'): os.makedirs(os.path.join(OUT, d_), exist_ok=True)
L = json.load(open(os.path.join(HD, 'layout.json'), encoding='utf-8')); SLOTS = L['slots']; HP = np.load(os.path.join(HD, 'parts.npz')); names = sorted({k.split('__')[0] for k in HP.files})
GREY = {'MI_W04_GreyStructure': (0.42, 0.44, 0.46), 'MI_W04_GreyDark': (0.13, 0.14, 0.16), 'MI_W04_GreyGlass': (0.62, 0.70, 0.74), 'MI_W04_GreyRock': (0.30, 0.27, 0.24), 'MI_W04_GreyPanel': (0.56, 0.57, 0.60),
        'REUSE': (0.42, 0.44, 0.46), 'REF_Pad': (0.20, 0.21, 0.22), 'REF_Ship': (0.75, 0.74, 0.70)}
# ---------------------------------------------------------------- (1) .blend + FBX
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.preferences.filepaths.save_version = 0; SC = bpy.context.scene
SC.unit_settings.system = 'METRIC'; SC.unit_settings.scale_length = 0.01; SC.unit_settings.length_unit = 'CENTIMETERS'
def material(n):
    m = bpy.data.materials.get(n)
    if m: return m
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*GREY[n], 1); b.inputs['Roughness'].default_value = 0.72; return m
def wmesh(name, V, F, S):
    me = bpy.data.meshes.new(name); me.from_pydata(np.asarray(V, float).tolist(), [], np.asarray(F, int).tolist()); me.update()
    for s in SLOTS: me.materials.append(material(s))
    me.polygons.foreach_set('material_index', np.asarray(S, np.int32)); T = np.asarray(V, float)[np.asarray(F, int)]; n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); ax = np.abs(n).argmax(1)
    uv = np.where((ax == 0)[:, None, None], T[:, :, [1, 2]], np.where((ax == 1)[:, None, None], T[:, :, [0, 2]], T[:, :, [0, 1]])) / 400.0
    me.uv_layers.new(name='UV0').data.foreach_set('uv', uv.astype(np.float32).reshape(-1)); me.polygons.foreach_set('use_smooth', np.ones(len(F), bool)); me.set_sharp_from_angle(angle=math.radians(35.0)); me.update(); return me
col = bpy.data.collections.new('EastDockHead_parts'); SC.collection.children.link(col); Vs, Fs, Ss, n0 = [], [], [], 0
for n in names:
    ob = bpy.data.objects.new('DH_' + n, wmesh('DH_' + n, HP[n + '__V'], HP[n + '__F'], HP[n + '__S'])); col.objects.link(ob); Vs.append(HP[n + '__V']); Fs.append(HP[n + '__F'] + n0); Ss.append(HP[n + '__S']); n0 += len(HP[n + '__V'])
NAME = 'SM_W10_EastDockHead_Grey'; jo = bpy.data.objects.new(NAME, wmesh(NAME, np.concatenate(Vs), np.concatenate(Fs), np.concatenate(Ss))); SC.collection.objects.link(jo)
import io_scene_fbx.export_fbx_bin as fbx_export
fbx_export.units_blender_to_fbx_factor = lambda scene: 1.0
KW = dict(use_selection=True, use_active_collection=False, global_scale=1.0, apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Y', axis_up='Z', use_space_transform=True, bake_space_transform=False,
          object_types={'MESH'}, use_mesh_modifiers=False, mesh_smooth_type='FACE', use_tspace=True, use_triangles=True, add_leaf_bones=False, path_mode='STRIP', embed_textures=False, use_custom_props=False, bake_anim=False, colors_type='NONE')
for o in SC.objects: o.select_set(False)
jo.select_set(True); bpy.context.view_layer.objects.active = jo; bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, 'fbx', NAME + '.fbx'), **KW); SC.collection.objects.unlink(jo); bpy.data.objects.remove(jo)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'blend', 'EastDockHead_Grey.blend'), compress=True); print('EXPORT_DONE', flush=True)
# ---------------------------------------------------------------- (2) renders (fresh scene in site metres)
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene
Z = np.load(os.path.join(SCN, 'scene.npz'), allow_pickle=True); SJ = json.load(open(os.path.join(SCN, 'scene.json'), encoding='utf-8')); B = lambda p: (p[0], -p[1], p[2]); mats = {}
def flat(n):
    if n not in mats:
        m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*GREY.get(n, (0.5, 0.5, 0.5)), 1); b.inputs['Roughness'].default_value = 0.6; mats[n] = m
    return mats[n]
def mesh(name, tris, mat):
    me = bpy.data.meshes.new(name); me.from_pydata([B(p) for t in tris for p in t], [], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(tris))]); me.update(); ob = bpy.data.objects.new(name, me); SC.collection.objects.link(ob); ob.data.materials.append(mat); return ob
bt, bs, bi = Z['b_tris'] / 100.0, Z['b_slot'], Z['b_inst']
for key in sorted(set(zip(bi.tolist(), bs.tolist()))):
    sel = (bi == key[0]) & (bs == key[1]); mesh('B_%s_%s' % key, bt[sel], flat(key[1]))
P = np.array([[0.0, 1, 0], [1, 0, 0], [0, 0, 1]]); pv = np.array(L['pivotSiteM']); after = []
for si, sname in enumerate(SLOTS):
    T = []
    for n in names:
        V, F, S = HP[n + '__V'], HP[n + '__F'], HP[n + '__S']; sel = S == si
        if sel.any(): T.append((V[F[sel]] @ P.T) / 100.0 + pv)
    if T: after.append(mesh('H_' + sname, np.concatenate(T), flat(sname)))
wd = bpy.data.worlds.new('w'); wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = (0.035, 0.04, 0.05, 1); SC.world = wd
sd = bpy.data.lights.new('SUN', 'SUN'); sd.energy = 3.4; sd.angle = math.radians(2.0); so = bpy.data.objects.new('SUN', sd); SC.collection.objects.link(so); sf = SJ['sunFromUe']
so.rotation_mode = 'QUATERNION'; so.rotation_quaternion = Vector((sf[0], -sf[1], sf[2])).normalized().to_track_quat('Z', 'Y')
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); cam.data.sensor_fit = 'HORIZONTAL'; cam.data.clip_start = 0.1; cam.data.clip_end = 3000; SC.collection.objects.link(cam); SC.camera = cam
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.threads_mode = 'FIXED'; SC.render.threads = 4; SC.cycles.samples = 32; SC.cycles.use_denoising = True; SC.cycles.max_bounces = 4
SC.render.resolution_x, SC.render.resolution_y = 1280, 720; SC.view_settings.view_transform = 'AgX'; SC.view_settings.exposure = 0.0; SC.render.image_settings.file_format = 'PNG'
def ypr(y, p): y, p = math.radians(y), math.radians(p); return (math.cos(p) * math.cos(y), math.cos(p) * math.sin(y), math.sin(p))
CAMS = {'arrival': {'eye': (-260.0, -26.0, 24.0), 'dir': ypr(15.054317, -1.335295), 'fov': 62, 'source': 'game camera Outer564 arrival (Hangar646 originals: eye X=-26000 Y=-2600 Z=2400, rot P=-1.335295 Y=15.054317, fov 62)'},
        'deck': {'eye': (105.5, 116.5, -2.05 + 1.60), 'target': (111.0, 134.0, -0.2), 'fov': 76, 'source': 'new CPU view: a person 1.60 m above the deck at the south end of the 4.3 m alley between the storage-yard block (x <= 104 at walking height) and the head, looking at the station door'},
        'berth-back': {'eye': (-12.028, -40.380, 9.591), 'dir': (0.2797, 0.9391, -0.1998), 'fov': 52, 'source': 'game external view Hub645 berth-orbit-toward-hall (Automation/Evidence/Hub645/views-for-claude.json; MAIN650 review: station end in frustum at pixel (178.8, 170.3))'},
        'approach-east': {'eye': (299.8898, -7.2492, 1.87), 'target': (116.0, 135.0, 0.0), 'fov': 76, 'source': 'eye = Hub645 actual-flight seat-300 sample (relay-side route, 300 m out; Automation/Evidence/Hub645/views-for-claude.json); direction changed to look at the east dock (new)'},
        'overview': {'eye': (-250.0, -310.0, 210.0), 'target': (8.0, 70.0, 26.0), 'fov': 50, 'source': 'game camera Outer564 overview'}}
for vid, cv in CAMS.items():
    cam.data.angle = math.radians(cv['fov']); e = Vector(B(cv['eye'])); t = (e + Vector(B(cv['dir'])) * 100.0) if 'dir' in cv else Vector(B(cv['target'])); cam.location = e; cam.rotation_euler = (t - e).to_track_quat('-Z', 'Y').to_euler()
    for state in ('before', 'after'):
        for o in after: o.hide_render = state == 'before'
        SC.render.filepath = os.path.join(OUT, 'rnd', 'DH_%s_%s.png' % (vid, state)); bpy.ops.render.render(write_still=True); print('DH_RENDER', vid, state, flush=True)
json.dump({'views': CAMS, 'size': [1280, 720], 'threads': 4, 'samples': 32, 'view': 'AgX, exposure 0 (both states)', 'light': 'WORLD-04 preview sun 3.4 from sunFromUe %s + sky 0.035' % sf, 'station': 'installed outer_hub rows as greybox; skipped rows: %s' % [r['id'] for r in SJ.get('skippedRows', [])], 'cpuOnly': True},
          open(os.path.join(OUT, 'rnd', 'render-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1)
print('DH_DONE')
