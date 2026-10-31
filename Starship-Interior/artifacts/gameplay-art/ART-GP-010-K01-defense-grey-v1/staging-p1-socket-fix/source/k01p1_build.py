# ART-GP-010-P1-A (Claude, MAIN248): Blender build of the turret P1 production chain - part meshes per LOD from k01p1_design.py with the four
# semantic opaque slots (armour / structure / machined / recess -> K-01 HullPaint / HullGraphite / TrimSteel / Seals, bound by name), muzzle
# sockets on the barrels, one FBX per part and LOD, and the editable .blend (T2 primary assembly, T1 comparison, LOD collections, joints,
# sockets, stow + stop / reverse demo, decal candidates as design-only quads). Export settings are the accepted P0 ones. CPU only, no render.
# CPU sample materials use the flat K-01 parameters (import-manifest colour / metallic / roughness); the engine binds the real MIs by slot name.
# Usage: blender --background --factory-startup --python k01p1_build.py -- <source dir> <work dir> <p0 package dir> <import-manifest.json>
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]; SRC, WORK, P0D, IMPM = argv[:4]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import k01d_design as D, k01p1_design as P
for d in ('fbx', 'blend', 'data'):
    os.makedirs(os.path.join(WORK, d), exist_ok=True)
bpy.context.preferences.filepaths.save_version = 0
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
for m in list(bpy.data.meshes):
    bpy.data.meshes.remove(m)
for m in list(bpy.data.materials):
    bpy.data.materials.remove(m)
SC = bpy.context.scene; UN = SC.unit_settings; UN.system = 'METRIC'; UN.scale_length = 0.01; UN.length_unit = 'CENTIMETERS'
SITES = P.SITES(os.path.join(P0D, 'data', 'sites.json'))
K01 = {'armour': 'mat_0239', 'structure': 'mat_0237', 'machined': 'mat_0238', 'recess': 'mat_0230', 'hazard': 'mat_0242'}
IM = {m['id']: m for m in json.load(open(IMPM, encoding='utf-8'))['materials'] if m.get('id') in K01.values()}
MAT = {}
for slot, mid in K01.items():
    src = IM[mid]; rgb = (src['color']['r'], src['color']['g'], src['color']['b'])
    m = bpy.data.materials.new(slot if slot != 'hazard' else 'decal_candidate_SafetyOrange'); m.diffuse_color = (*rgb, 1.0); m.use_backface_culling = True
    if m.node_tree is None:
        m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (*rgb, 1.0); b.inputs['Metallic'].default_value = src['metallic']; b.inputs['Roughness'].default_value = src['roughness']
    m['k01Name'] = src['name']; m['k01ImportId'] = mid; m['asset'] = '/Game/Wayfarer/Materials/Instances/MI_%s' % mid
    MAT[slot] = m
LOD = {k: P.lod_parts(k) for k in P.LODS}


def make_mesh(name, shells):
    V, F, R = [], [], []
    for s in shells:
        o = len(V); V += [tuple(p) for p in s.V]; F += [tuple(i + o for i in f) for f in s.F]; R += P.face_roles(s)
    used = [r for r in P.SLOTS if r in R]                                # only the slots this part uses, in the fixed slot order
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.update()
    for r in used:
        me.materials.append(MAT[r])
    me.polygons.foreach_set('material_index', [used.index(r) for r in R]); me.update()
    bm = bmesh.new(); bm.from_mesh(me); bm.normal_update(); uv = bm.loops.layers.uv.new('UVMap')
    for f in bm.faces:                                                    # as P0: box UVs in metres; smooth faces, sharp edges above 35 degrees
        n = f.normal; a = (abs(n.x), abs(n.y), abs(n.z)); ax = a.index(max(a)); f.smooth = True
        for lp in f.loops:
            w = lp.vert.co; p = [(w.y, w.z), (w.x, w.z), (w.x, w.y)][ax]; lp[uv].uv = (p[0] / 100.0, p[1] / 100.0)
    for e in bm.edges:
        e.smooth = len(e.link_faces) == 2 and e.calc_face_angle(math.pi) < math.radians(35.0)
    bm.to_mesh(me); bm.free(); me.update()
    return me, used, R


MESH, REP = {}, {'generator': 'k01p1_build.py', 'parts': {}, 'slotsCpuSample': {}}
for slot, m in MAT.items():
    REP['slotsCpuSample'][slot] = {'k01Name': m['k01Name'], 'importId': m['k01ImportId'], 'baseColor': [round(c, 6) for c in m.diffuse_color[:3]],
                                   'metallic': round(IM[K01[slot]]['metallic'], 6), 'roughness': round(IM[K01[slot]]['roughness'], 6)}
for k in P.LODS:
    for pid in P.PIDS:
        me, used, R = make_mesh('SM_K01Def_%s_LOD%d' % (pid, k), LOD[k][pid]); MESH[(pid, k)] = me
        REP['parts'].setdefault(pid, {})['LOD%d' % k] = {
            'vertices': len(me.vertices), 'polygons': len(me.polygons), 'triangles': P.triangles(LOD[k][pid]), 'slots': used,
            'polygonsPerSlot': {r: R.count(r) for r in used}, 'shells': {s.name: P.lod_status(s.name, k) for s in LOD[k][pid]}}
# ---------------------------------------------------------------- FBX per part and LOD (mesh at the origin; barrels carry the muzzle sockets)
import io_scene_fbx.export_fbx_bin as fbx_export
fbx_export.units_blender_to_fbx_factor = lambda scene: 1.0             # native-cm scene: UnitScaleFactor exactly 1 (as P0 / GP007-P1)
EXP, SOCK = {}, {}
for (pid, k), me in MESH.items():
    ob = bpy.data.objects.new(me.name, me); SC.collection.objects.link(ob); EXP[(pid, k)] = ob
    if pid == 'barrels' and k == 0:                                      # sockets are mesh-level: LOD0 file only (LOD imports drop them)
        for name, p in D.muzzles().items():                              # UE static-mesh sockets: SOCKET_ children of the mesh
            e = bpy.data.objects.new('SOCKET_%s' % name, None); e.empty_display_type = 'ARROWS'
            e.empty_display_size = 12.0; e.parent = ob; e.location = Vector(p); SC.collection.objects.link(e); SOCK.setdefault(k, []).append(e)
            e.rotation_euler = (0.0, 0.0, math.pi)                       # MAIN250: cancels the mesh node's Lcl Rotation (0,0,180): native socket +X = barrel +X
REP['sockets'] = {name: {'barrelsFrameB': [float(v) for v in p], 'ue': [float(p[0]), -float(p[1]), float(p[2])],
                         'rotation': 'native identity (socket +X = barrel +X); file Lcl Rotation (0, 0, 180) cancels the mesh node turn (MAIN250)'}
                  for name, p in D.muzzles().items()}
for (pid, k), ob in EXP.items():
    for x in SC.objects:
        x.select_set(False)
    ob.select_set(True)
    for e in SOCK.get(k, []) if pid == 'barrels' else []:
        e.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=os.path.join(WORK, 'fbx', 'SM_K01Def_%s_LOD%d.fbx' % (pid, k)), use_selection=True, use_active_collection=False,
                             object_types={'MESH', 'EMPTY'}, global_scale=1.0, apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Y',
                             axis_up='Z', use_space_transform=True, bake_space_transform=False, use_mesh_modifiers=False, mesh_smooth_type='EDGE', use_tspace=False,
                             use_triangles=True, use_custom_props=False, add_leaf_bones=False, bake_anim=False, path_mode='STRIP', embed_textures=False)
# ---------------------------------------------------------------- editable .blend
def coll(name, parent=None):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    p = parent or SC.collection
    if c.name not in p.children:
        p.children.link(c)
    return c


for k in P.LODS:
    c = coll('K01Def_P1A_Parts_LOD%d (export source, at origin)' % k)
    for (pid, kk), ob in EXP.items():
        if kk == k:
            for cc in list(ob.users_collection):
                cc.objects.unlink(ob)
            c.objects.link(ob)
    for e in SOCK.get(k, []):
        for cc in list(e.users_collection):
            cc.objects.unlink(e)
        c.objects.link(e)
    c.hide_render = True
    if k:
        c.hide_viewport = True
SR = json.load(open(os.path.join(P0D, 'data', 'build-report.json'), encoding='utf-8'))['demoFrames']
S_AIM = {k: tuple(v) for k, v in SR['aim'].items()}
ASM = {}
for key, label in (('T2', 'primary candidate'), ('T1', 'comparison')):
    c = coll('K01Def_%s_assembly (%s, LOD0)' % (key, label)); o = SITES[key]['originUeCm']; objs = {}
    for pid in D.ORDER:
        mesh = MESH[('base_' + key if pid == 'base' else pid, 0)]
        ob = bpy.data.objects.new('K01Def_%s_%s' % (key, pid), mesh); c.objects.link(ob); objs[pid] = ob
        if D.PARENT[pid]:
            ob.parent = objs[D.PARENT[pid]]
        ob.location = Vector(D.OFFSET[pid]) if pid != 'base' else Vector((o[0], -o[1], o[2]))
        ob.rotation_mode = 'XYZ'
    objs['base']['siteOriginUeCm'] = o; objs['base']['candidate'] = label
    for name, p in D.muzzles().items():
        e = bpy.data.objects.new('MK_%s_%s' % (key, name), None); e.empty_display_type = 'SINGLE_ARROW'; e.empty_display_size = 25.0
        e.parent = objs['barrels']; e.location = Vector(p); e.rotation_euler = (0.0, math.radians(90.0), 0.0); c.objects.link(e)
    for pid, axis in (('yaw', (0, 0, 1)), ('arm', (0, 1, 0)), ('carrier', (0, 1, 0))):
        e = bpy.data.objects.new('JOINT_%s_%s' % (key, pid), None); e.empty_display_type = 'SINGLE_ARROW'; e.empty_display_size = 40.0
        e.parent = objs[pid]; e.location = (0, 0, 0); e.rotation_euler = Vector((0, 0, 1)).rotation_difference(Vector(axis)).to_euler(); c.objects.link(e)
    cd = coll('K01Def_%s_decal_candidates (design only, not exported)' % key)
    for dc in P.DECALS:                                                   # thin quads 0.05 cm off the face, parented to the yaw part
        n = Vector(dc['normalB']); cen = Vector(dc['centreB']) + n * 0.05; w, h = dc['sizeCm']
        u = Vector((0, 0, 1)).cross(n).normalized() if abs(n.z) < 0.9 else Vector((1, 0, 0)); v = n.cross(u)
        vs = [cen + u * (sx * w / 2) + v * (sy * h / 2) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        me = bpy.data.meshes.new('%s_%s' % (dc['id'], key)); me.from_pydata([tuple(p) for p in vs], [], [(0, 1, 2, 3)]); me.update()
        uvl = me.uv_layers.new(name='UVMap')
        for i, lp in enumerate(me.loops):
            uvl.data[i].uv = ((0, 0), (w / 10.0, 0), (w / 10.0, h / 10.0), (0, h / 10.0))[lp.vertex_index]
        me.materials.append(MAT['hazard']); ob = bpy.data.objects.new('DECAL_%s_%s' % (key, dc['id']), me); ob.parent = objs['yaw']; cd.objects.link(ob)
    for f, S in enumerate(SR['S'], start=1):
        j = D.stow_joints(S, S_AIM[key])
        objs['yaw'].rotation_euler = (0, 0, math.radians(-j['yaw'])); objs['arm'].rotation_euler = (0, math.radians(-j['arm']), 0)
        objs['carrier'].rotation_euler = (0, math.radians(-j['pitch']), 0)
        for pid in ('yaw', 'arm', 'carrier'):
            objs[pid].keyframe_insert('rotation_euler', frame=f)
    for pid in ('yaw', 'arm', 'carrier'):
        ad = objs[pid].animation_data
        if ad and ad.action:
            ad.action.name = 'K01Def_%s_%s_stow_stop_reverse' % (key, pid)
    ASM[key] = objs
hz = MAT['hazard']; nt = hz.node_tree; b = nt.nodes.get('Principled BSDF')       # stripes for the design quads only (not a slot, not exported)
wave = nt.nodes.new('ShaderNodeTexWave'); wave.wave_type = 'BANDS'; wave.bands_direction = 'DIAGONAL'; wave.inputs['Scale'].default_value = 1.6
ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.interpolation = 'CONSTANT'
ramp.color_ramp.elements[0].color = (*[IM['mat_0242']['color'][c] for c in 'rgb'], 1); ramp.color_ramp.elements[1].position = 0.5
ramp.color_ramp.elements[1].color = (*[IM['mat_0237']['color'][c] for c in 'rgb'], 1)
tc = nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs['UV'], wave.inputs['Vector']); nt.links.new(wave.outputs['Fac'], ramp.inputs['Fac'])
nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
SC.frame_start, SC.frame_end = 1, len(SR['S']); SC.frame_set(1)
Z = np.load(os.path.join(WORK, 'data', 'ship-current-B.npz')); T = Z['tris'].astype(np.float64)
cref = coll('K01_Reference_local (current import, do not export)')
for key in ('T2', 'T1'):
    o = SITES[key]['originUeCm']; c = T.mean(1); m = (np.hypot(c[:, 0] - o[0], c[:, 1] + o[1]) < 360) & (c[:, 2] > o[2] - 160)
    Vt = T[m].reshape(-1, 3); me = bpy.data.meshes.new('K01_ref_%s' % key); me.from_pydata([tuple(v) for v in Vt], [], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(int(m.sum()))])
    me.update(); ob = bpy.data.objects.new('K01_ref_near_%s' % key, me); cref.objects.link(ob); ob.display_type = 'SOLID'
    REP.setdefault('referenceLocal', {})[key] = int(m.sum())
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, 'blend', 'K01Def_P1A.blend'), compress=True, relative_remap=True)
REP['demoFrames'] = SR
REP['totals'] = {'LOD%d' % k: {key: REP['parts']['base_' + key]['LOD%d' % k]['triangles'] + sum(REP['parts'][p]['LOD%d' % k]['triangles'] for p in ('yaw', 'arm', 'carrier', 'barrels'))
                                for key in ('T1', 'T2')} for k in P.LODS}
REP['decals'] = P.DECALS
over = [(k, key, n) for k, lim in zip(P.LODS, (12000, 6000, 2400)) for key, n in REP['totals']['LOD%d' % k].items() if n > lim]
slots = {key: {s for pid in ('base_' + key, 'yaw', 'arm', 'carrier', 'barrels') for k in P.LODS for s in REP['parts'][pid]['LOD%d' % k]['slots']} for key in ('T1', 'T2')}
if over or any(len(v) > 4 for v in slots.values()):                     # fail-stop: G4 triangle budget and four opaque slots per turret
    raise RuntimeError('G4 budget exceeded: %s %s' % (over, slots))
json.dump(REP, open(os.path.join(WORK, 'data', 'build-report-p1.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('K01P1_BUILD_OK', REP['totals'], flush=True)
