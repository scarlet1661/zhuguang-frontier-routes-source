# MAIN654: (1) the two replacement FBX with the WORLD-04 exporter settings (as P0 b1_blend_bl.py / P1 b4_export_bl.py): SM_W10_NeighbourHangar_Grey (P0 parts,
# Wall_Back replaced) and SM_W10_NeighbourHangar_Gallery_Grey (P1 parts without Door_Panel); editable .blend with per-part objects. (2) same-camera CPU pair
# from the short bridge (eye 1.60 m above the deck, looking west into the hangar): before = installed station + P0 + P1, after = installed + P0r1 + P1r1.
# Light / colours / exposure as the P0 / P1 renders (WORLD-04 preview sun 3.4, sky 0.035, AgX 0).
# Usage: run_bl.ps1 -Script b1_export_render_bl.py -ScriptArgs "<scene dir>|<P0 dir>|<P1 dir>|<r1 dir>|<out dir>"
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]; SCN, HG, GL, R1, OUT = A[:5]
for d in ('fbx', 'blend', 'rnd'): os.makedirs(os.path.join(OUT, d), exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.preferences.filepaths.save_version = 0; SC = bpy.context.scene
SC.unit_settings.system = 'METRIC'; SC.unit_settings.scale_length = 0.01; SC.unit_settings.length_unit = 'CENTIMETERS'
L = json.load(open(os.path.join(HG, 'layout.json'), encoding='utf-8')); SLOTS = L['slots']; pv = np.array(L['pivotSiteM'])
GREY = {'MI_W04_GreyStructure': (0.42, 0.44, 0.46), 'MI_W04_GreyDark': (0.13, 0.14, 0.16), 'MI_W04_GreyGlass': (0.62, 0.70, 0.74), 'MI_W04_GreyRock': (0.30, 0.27, 0.24), 'MI_W04_GreyPanel': (0.56, 0.57, 0.60),
        'REUSE': (0.42, 0.44, 0.46), 'REF_Pad': (0.20, 0.21, 0.22), 'REF_Ship': (0.75, 0.74, 0.70)}
def material(n, rough=0.72):
    m = bpy.data.materials.get(n)
    if m: return m
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*GREY.get(n, (0.5, 0.5, 0.5)), 1); b.inputs['Roughness'].default_value = rough; return m
def mesh(name, V, F, S):
    me = bpy.data.meshes.new(name); me.from_pydata(np.asarray(V, float).tolist(), [], np.asarray(F, int).tolist()); me.update()
    for s in SLOTS: me.materials.append(material(s))
    me.polygons.foreach_set('material_index', np.asarray(S, np.int32)); T = np.asarray(V, float)[np.asarray(F, int)]; n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); ax = np.abs(n).argmax(1)
    uv = np.where((ax == 0)[:, None, None], T[:, :, [1, 2]], np.where((ax == 1)[:, None, None], T[:, :, [0, 2]], T[:, :, [0, 1]])) / 400.0
    me.uv_layers.new(name='UV0').data.foreach_set('uv', uv.astype(np.float32).reshape(-1)); me.polygons.foreach_set('use_smooth', np.ones(len(F), bool)); me.set_sharp_from_angle(angle=math.radians(35.0)); me.update(); return me
def load(npz): Z = np.load(npz); return [(n, Z[n + '__V'], Z[n + '__F'], Z[n + '__S']) for n in sorted({k.split('__')[0] for k in Z.files})]
H1, G1 = load(os.path.join(R1, 'hg', 'parts.npz')), load(os.path.join(R1, 'gl', 'parts.npz'))
import io_scene_fbx.export_fbx_bin as fbx_export
fbx_export.units_blender_to_fbx_factor = lambda scene: 1.0
KW = dict(use_selection=True, use_active_collection=False, global_scale=1.0, apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Y', axis_up='Z', use_space_transform=True, bake_space_transform=False,
          object_types={'MESH'}, use_mesh_modifiers=False, mesh_smooth_type='FACE', use_tspace=True, use_triangles=True, add_leaf_bones=False, path_mode='STRIP', embed_textures=False, use_custom_props=False, bake_anim=False, colors_type='NONE')
REP = {}
for NAME, parts, coll, prefix in (('SM_W10_NeighbourHangar_Grey', H1, 'P0r1_hangar_with_back_door', 'NH_'), ('SM_W10_NeighbourHangar_Gallery_Grey', G1, 'P1r1_gallery_without_door_panel', 'NG_')):
    c = bpy.data.collections.new(coll); SC.collection.children.link(c)
    for n, V, F, S in parts: ob = bpy.data.objects.new(prefix + n, mesh(prefix + n, V, F, S)); c.objects.link(ob)
    Vs, Fs, Ss, n0 = [], [], [], 0
    for n, V, F, S in parts: Vs.append(V); Fs.append(F + n0); Ss.append(S); n0 += len(V)
    jo = bpy.data.objects.new(NAME, mesh(NAME, np.concatenate(Vs), np.concatenate(Fs), np.concatenate(Ss))); SC.collection.objects.link(jo)
    for o in SC.objects: o.select_set(False)
    jo.select_set(True); bpy.context.view_layer.objects.active = jo; bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, 'fbx', NAME + '.fbx'), **KW); REP[NAME] = int(sum(len(F) for _, _, F, _ in parts)); SC.collection.objects.unlink(jo); bpy.data.objects.remove(jo)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'blend', 'NeighbourHangar_BackDoor.blend'), compress=True); print('EXPORT_DONE', REP, flush=True)
# ---------------------------------------------------------------- render (fresh scene, site metres, Blender y = -UE y as the P1 render)
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene
Z = np.load(os.path.join(SCN, 'scene.npz'), allow_pickle=True); SJ = json.load(open(os.path.join(SCN, 'scene.json'), encoding='utf-8'))
B = lambda p: (p[0], -p[1], p[2]); mats = {}
def flat(name):
    if name not in mats:
        m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*GREY.get(name, (0.5, 0.5, 0.5)), 1); b.inputs['Roughness'].default_value = 0.6; mats[name] = m
    return mats[name]
def tmesh(name, tris_m, mat):
    me = bpy.data.meshes.new(name); me.from_pydata([B(p) for t in tris_m for p in t], [], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(tris_m))]); me.update()
    ob = bpy.data.objects.new(name, me); SC.collection.objects.link(ob); ob.data.materials.append(mat); return ob
bt, bs, bi = Z['b_tris'] / 100.0, Z['b_slot'], Z['b_inst']
for key in sorted(set(zip(bi.tolist(), bs.tolist()))): sel = (bi == key[0]) & (bs == key[1]); tmesh('B_%s_%s' % key, bt[sel], flat(key[1]))
Pm = np.array([[0.0, 1, 0], [1, 0, 0], [0, 0, 1]])
def parts_mesh(parts, prefix):
    obs = []
    for si, sname in enumerate(SLOTS):
        Tt = [(V[F[S == si]] @ Pm.T) / 100.0 + pv for n, V, F, S in parts if (S == si).any()]
        if Tt: obs.append(tmesh(prefix + sname, np.concatenate(Tt), flat(sname)))
    return obs
before = parts_mesh(load(os.path.join(HG, 'parts.npz')), 'H0_') + parts_mesh(load(os.path.join(GL, 'parts.npz')), 'G0_'); after = parts_mesh(H1, 'H1_') + parts_mesh(G1, 'G1_')
wd = bpy.data.worlds.new('w'); wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = (0.035, 0.04, 0.05, 1); wd.node_tree.nodes['Background'].inputs[1].default_value = 1.0; SC.world = wd
sd = bpy.data.lights.new('SUN', 'SUN'); sd.energy = 3.4; sd.angle = math.radians(2.0); so = bpy.data.objects.new('SUN', sd); SC.collection.objects.link(so); sf = SJ['sunFromUe']
so.rotation_mode = 'QUATERNION'; so.rotation_quaternion = Vector((sf[0], -sf[1], sf[2])).normalized().to_track_quat('Z', 'Y')
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); cam.data.sensor_fit = 'HORIZONTAL'; cam.data.clip_start = 0.1; cam.data.clip_end = 3000; SC.collection.objects.link(cam); SC.camera = cam
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.threads_mode = 'FIXED'; SC.render.threads = 4; SC.cycles.samples = 32; SC.cycles.use_denoising = True; SC.cycles.max_bounces = 4
SC.render.resolution_x, SC.render.resolution_y = 1280, 720; SC.view_settings.view_transform = 'AgX'; SC.view_settings.exposure = 0.0; SC.render.image_settings.file_format = 'PNG'
CAM = {'eye': (-104.5, 65.0, -0.45), 'target': (-140.0, 65.0, 1.4), 'fov': 76, 'source': 'new eye: on the short bridge centre line at its station end (6.5 m east of the back wall), 1.60 m above the deck, looking west along the passage, 3 deg up so the lintel stays in frame'}
cam.data.angle = math.radians(CAM['fov']); e = Vector(B(CAM['eye'])); t = Vector(B(CAM['target'])); cam.location = e; cam.rotation_euler = (t - e).to_track_quat('-Z', 'Y').to_euler()
for state, show, hide in (('before', before, after), ('after', after, before)):
    for o in show: o.hide_render = False
    for o in hide: o.hide_render = True
    SC.render.filepath = os.path.join(OUT, 'rnd', 'BD_bridge-eye_%s.png' % state); bpy.ops.render.render(write_still=True); print('RENDER', state, flush=True)
json.dump({'view': CAM, 'size': [1280, 720], 'threads': 4, 'samples': 32, 'denoise': True, 'colour': 'AgX, exposure 0 (both states)', 'light': 'WORLD-04 preview sun 3.4 from sunFromUe %s + sky 0.035 (same in both)' % sf,
           'before': 'installed station greybox + P0 hangar + P1 gallery (rebuilt bit-identically)', 'after': 'installed + P0r1 (Wall_Back with the opening) + P1r1 (no Door_Panel)', 'cpuOnly': True, 'fbxTriangles': REP},
          open(os.path.join(OUT, 'rnd', 'render-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1)
print('ALL_DONE')
