# ART-GP-010-P0 (Claude, MAIN244): Blender build of the K-01 self-defence turret greybox - part meshes from k01d_design.py (the same numpy
# geometry the motion study and checker use), FBX per part, and the editable .blend with both candidate sites assembled on a local ship
# reference, joint / muzzle / collision empties and a stow + stop / reverse demo action. CPU only, no render.
# Scene in native cm (unit scale 0.01) like the accepted GP007-P1 export: FBX UnitScaleFactor 1, file values cm, file axes -Y forward / Z up,
# UE = file x (1, -1, 1). Each part FBX holds one mesh at the scene origin with vertices relative to its pivot; assembly.json rebuilds it.
# Usage: blender --background --factory-startup --python k01d_build.py -- <source dir> <work dir>
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix
argv = sys.argv[sys.argv.index('--') + 1:]; SRC, WORK = argv[0], argv[1]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import k01d_design as D
for d in ('fbx', 'blend', 'data'):
    os.makedirs(os.path.join(WORK, d), exist_ok=True)
bpy.context.preferences.filepaths.save_version = 0
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
for m in list(bpy.data.meshes):
    bpy.data.meshes.remove(m)
SC = bpy.context.scene; UN = SC.unit_settings; UN.system = 'METRIC'; UN.scale_length = 0.01; UN.length_unit = 'CENTIMETERS'
SITES = json.load(open(os.path.join(WORK, 'data', 'sites.json'), encoding='utf-8'))
RGB = ((0.50, 0.51, 0.52), (0.07, 0.07, 0.08))
MATS = []
for name, rgb in zip(D.MAT, RGB):
    m = bpy.data.materials.new(name); m.diffuse_color = (*rgb, 1.0); m.use_backface_culling = True
    if m.node_tree is None:
        m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF') if m.node_tree else None
    if b:
        b.inputs['Base Color'].default_value = (*rgb, 1.0); b.inputs['Roughness'].default_value = 0.65; b.inputs['Metallic'].default_value = 0.0
    MATS.append(m)
GEOM = {'base_T1': D.parts(SITES['T1']['plinth']['bottomVertexZSiteCm'])['base'], 'base_T2': D.parts(SITES['T2']['plinth']['bottomVertexZSiteCm'])['base']}
_common = D.parts()
for pid in ('yaw', 'arm', 'carrier', 'barrels'):
    GEOM[pid] = _common[pid]
PIDS = list(GEOM)


def make_mesh(name, shells):
    V, F, M = [], [], []
    for s in shells:
        o = len(V); V += [tuple(p) for p in s.V]; F += [tuple(i + o for i in f) for f in s.F]; M += s.M
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.update()
    for m in MATS:
        me.materials.append(m)
    me.polygons.foreach_set('material_index', M); me.update()
    bm = bmesh.new(); bm.from_mesh(me); bm.normal_update(); uv = bm.loops.layers.uv.new('UVMap')
    for f in bm.faces:                                                    # box UVs in metres; smooth faces, sharp edges above 35 degrees
        n = f.normal; a = (abs(n.x), abs(n.y), abs(n.z)); ax = a.index(max(a)); f.smooth = True
        for lp in f.loops:
            w = lp.vert.co; p = [(w.y, w.z), (w.x, w.z), (w.x, w.y)][ax]; lp[uv].uv = (p[0] / 100.0, p[1] / 100.0)
    for e in bm.edges:
        e.smooth = len(e.link_faces) == 2 and e.calc_face_angle(math.pi) < math.radians(35.0)
    bm.to_mesh(me); bm.free(); me.update()
    return me


MESH = {pid: make_mesh('SM_K01Def_' + pid, GEOM[pid]) for pid in PIDS}
DES, REP = {}, {'generator': 'k01d_build.py', 'parts': {}}
for pid, me in MESH.items():
    co = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co)
    ls = np.zeros(len(me.polygons), np.int64); lt = np.zeros(len(me.polygons), np.int64); lv = np.zeros(len(me.loops), np.int64); mi = np.zeros(len(me.polygons), np.int64)
    me.polygons.foreach_get('loop_start', ls); me.polygons.foreach_get('loop_total', lt); me.loops.foreach_get('vertex_index', lv); me.polygons.foreach_get('material_index', mi)
    DES[pid + '_V'] = co.reshape(-1, 3).astype(np.float64); DES[pid + '_loopStart'] = ls; DES[pid + '_loopTotal'] = lt; DES[pid + '_loopVert'] = lv; DES[pid + '_mat'] = mi
    REP['parts'][pid] = {'vertices': len(me.vertices), 'polygons': len(me.polygons), 'triangles': int((lt - 2).sum()), 'shells': len(GEOM[pid]),
                         'materials': {D.MAT[k]: int((mi == k).sum()) for k in range(2)}}
np.savez(os.path.join(WORK, 'data', 'design.npz'), **DES)
# ---------------------------------------------------------------- FBX per part (object at the origin, identity)
import io_scene_fbx.export_fbx_bin as fbx_export
fbx_export.units_blender_to_fbx_factor = lambda scene: 1.0             # native-cm scene: UnitScaleFactor exactly 1 (as GP007-P1)
EXP = {}
for pid, me in MESH.items():
    ob = bpy.data.objects.new('SM_K01Def_' + pid, me); SC.collection.objects.link(ob); EXP[pid] = ob
for pid, ob in EXP.items():
    for x in SC.objects:
        x.select_set(False)
    ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=os.path.join(WORK, 'fbx', 'SM_K01Def_%s.fbx' % pid), use_selection=True, use_active_collection=False, object_types={'MESH'},
                             global_scale=1.0, apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Y', axis_up='Z', use_space_transform=True,
                             bake_space_transform=False, use_mesh_modifiers=False, mesh_smooth_type='EDGE', use_tspace=False, use_triangles=True, use_custom_props=False,
                             add_leaf_bones=False, bake_anim=False, path_mode='STRIP', embed_textures=False)
# ---------------------------------------------------------------- editable .blend: both sites assembled on the local ship reference
def coll(name, parent=None):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    p = parent or SC.collection
    if c.name not in p.children:
        p.children.link(c)
    return c


cparts = coll('K01Def_Parts (export source, at origin)')
for ob in EXP.values():
    for c in list(ob.users_collection):
        c.objects.unlink(ob)
    cparts.objects.link(ob)
cparts.hide_render = True
S_AIM = {'T1': (40.0, 25.0), 'T2': (-35.0, 20.0)}
SR = [0.0] * 6 + [round(0.02 * k, 4) for k in range(1, 32)] + [0.62] * 8 + [round(0.62 - 0.02 * k, 4) for k in range(1, 22)] + [0.2] * 6 + \
     [round(0.2 + 0.02 * k, 4) for k in range(1, 41)] + [1.0] * 8                    # stow, stop at 0.62, reverse to 0.2, pause, stow to 1
ASM = {}
for key in ('T1', 'T2'):
    c = coll('K01Def_%s_assembly' % key); o = SITES[key]['originUeCm']; objs = {}
    for pid in D.ORDER:
        mesh = MESH['base_' + key] if pid == 'base' else MESH[pid]
        ob = bpy.data.objects.new('K01Def_%s_%s' % (key, pid), mesh); c.objects.link(ob); objs[pid] = ob
        if D.PARENT[pid]:
            ob.parent = objs[D.PARENT[pid]]
        ob.location = Vector(D.OFFSET[pid]) if pid != 'base' else Vector((o[0], -o[1], o[2]))
        ob.rotation_mode = 'XYZ'
    ob = objs['base']; ob['siteOriginUeCm'] = o; ob['note'] = 'site origin = mounting plane centre; ship B frame = UE with y negated'
    for name, p in D.muzzles().items():
        e = bpy.data.objects.new('MK_%s_%s' % (key, name), None); e.empty_display_type = 'SINGLE_ARROW'; e.empty_display_size = 25.0
        e.parent = objs['barrels']; e.location = Vector(p); e.rotation_euler = (0.0, math.radians(90.0), 0.0); c.objects.link(e)   # empty +Z -> barrel +X
    for pid, axis in (('yaw', (0, 0, 1)), ('arm', (0, 1, 0)), ('carrier', (0, 1, 0))):
        e = bpy.data.objects.new('JOINT_%s_%s' % (key, pid), None); e.empty_display_type = 'SINGLE_ARROW'; e.empty_display_size = 40.0
        e.parent = objs[pid]; e.location = (0, 0, 0); e.rotation_euler = Vector((0, 0, 1)).rotation_difference(Vector(axis)).to_euler(); c.objects.link(e)
    act_frames = []
    for f, S in enumerate(SR, start=1):
        j = D.stow_joints(S, S_AIM[key])
        objs['yaw'].rotation_euler = (0, 0, math.radians(-j['yaw'])); objs['arm'].rotation_euler = (0, math.radians(-j['arm']), 0)
        objs['carrier'].rotation_euler = (0, math.radians(-j['pitch']), 0)
        for pid in ('yaw', 'arm', 'carrier'):
            objs[pid].keyframe_insert('rotation_euler', frame=f)
        act_frames.append(S)
    for pid in ('yaw', 'arm', 'carrier'):
        ad = objs[pid].animation_data
        if ad and ad.action:
            ad.action.name = 'K01Def_%s_%s_stow_stop_reverse' % (key, pid)
    ASM[key] = objs
SC.frame_start, SC.frame_end = 1, len(SR); SC.frame_set(1)
# local ship reference (current-import triangles within 3.6 m of each site axis), not exported
Z = np.load(os.path.join(WORK, 'data', 'ship-current-B.npz')); T = Z['tris'].astype(np.float64)
cref = coll('K01_Reference_local (current import, do not export)')
for key in ('T1', 'T2'):
    o = SITES[key]['originUeCm']; c = T.mean(1); m = (np.hypot(c[:, 0] - o[0], c[:, 1] + o[1]) < 360) & (c[:, 2] > o[2] - 160)
    Vt = T[m].reshape(-1, 3); me = bpy.data.meshes.new('K01_ref_%s' % key); me.from_pydata([tuple(v) for v in Vt], [], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(int(m.sum()))])
    me.update(); ob = bpy.data.objects.new('K01_ref_near_%s' % key, me); cref.objects.link(ob); ob.display_type = 'SOLID'
    REP.setdefault('referenceLocal', {})[key] = int(m.sum())
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, 'blend', 'K01Def_grey_P0.blend'), compress=True, relative_remap=True)
REP['demoFrames'] = {'frames': len(SR), 'S': SR, 'aim': S_AIM}
REP['totals'] = {'triangles': sum(v['triangles'] for v in REP['parts'].values()),
                 'perSiteAssembly': {k: REP['parts']['base_' + k]['triangles'] + sum(REP['parts'][p]['triangles'] for p in ('yaw', 'arm', 'carrier', 'barrels')) for k in ('T1', 'T2')}}
json.dump(REP, open(os.path.join(WORK, 'data', 'build-report.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('K01D_BUILD_OK', REP['totals'], flush=True)
