# ART-WORLD-03 P0 (Claude): Blender stage (background, CPU only; launched through freight-art-v132/run_bl.ps1).
#   scene   builds the editable blend work/blend/W03_P0.blend: collection Current_Installed (the nine installed AGP005B pieces rebuilt
#           from their raw FBX geometry, read-only), Proposed_W03 (the ten W03 units from work/mesh), Protection (the six keepout boxes,
#           wire, not rendered), Views (keyframe + diagnostic cameras), the MAIN257 sun (preview light only); then exports one FBX per
#           W03 unit to work/fbx/ with the build_agp005b.py convention (mesh rotated RZ(-90), axis_forward -Y, up Z, FBX_SCALE_UNITS,
#           normals only) so it imports exactly like the installed pieces (pivot 0, rotation 0)
#   render  opens that blend, adds the K-01 reference hull at each keyframe pose and renders current / proposed pairs (Cycles CPU)
# Usage: blender -b [W03_P0.blend] --python w03_blender.py -- scene|render <source dir> <游戏 root> <work dir> [samples percent ids]
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix
argv = sys.argv[sys.argv.index('--') + 1:]; MODE, SRC, ROOT, WORK = argv[:4]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import w03_kit as K
srgb = lambda c: [((x / 255.0 + 0.055) / 1.055) ** 2.4 if x / 255.0 > 0.04045 else x / 255.0 / 12.92 for x in c]
CAND = {'MI_W01_MoonRegolith': {'baseColorLinear': [0.2307, 0.1812, 0.1221], 'roughness': 0.97, 'note': 'candidate (N-mine-terrain); preview = installed VGround colour'},
        'MI_W01_MinePitRock': {'baseColorLinear': [0.105, 0.092, 0.082], 'roughness': 0.93, 'note': 'candidate (N-mine-terrain); preview flat colour'}}


def material(name, plan):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; d = plan.get(name, CAND.get(name, {}))
    col = d.get('baseColorLinear') or d.get('tintLinear') or (srgb([112.25, 110.21, 106.65]) if 'Concrete' in name else [0.5, 0.5, 0.5])
    b.inputs['Base Color'].default_value = (*col[:3], 1.0); b.inputs['Roughness'].default_value = d.get('roughness', 0.85); b.inputs['Metallic'].default_value = d.get('metallic', 0.0)
    if d.get('emissionLinear'):
        b.inputs['Emission Color'].default_value = (*d['emissionLinear'], 1.0); b.inputs['Emission Strength'].default_value = 2.0
    return m


def mesh_obj(name, V, polys, pslot, slots, coll, plan, N=None, UV=None):
    me = bpy.data.meshes.new(name); V = np.asarray(V, np.float64)
    me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel().astype(np.float32))
    sizes = np.array([len(p) for p in polys], np.int32); loops = np.concatenate([np.asarray(p, np.int32) for p in polys])
    me.loops.add(len(loops)); me.loops.foreach_set('vertex_index', loops); me.polygons.add(len(polys))
    me.polygons.foreach_set('loop_start', np.r_[0, np.cumsum(sizes)[:-1]].astype(np.int32))
    for s in slots:
        me.materials.append(material(s, plan))
    me.polygons.foreach_set('material_index', np.asarray(pslot, np.int32)); me.update(calc_edges=True)
    if UV is not None:
        uvl = me.uv_layers.new(name='UVMap'); uvl.data.foreach_set('uv', np.asarray(UV, np.float32).ravel())
    if N is not None:
        me.polygons.foreach_set('use_smooth', np.ones(len(polys), bool)); me.normals_split_custom_set([tuple(n) for n in np.asarray(N).reshape(-1, 3)])
    ob = bpy.data.objects.new(name, me); coll.objects.link(ob); return ob


def load_unit(rec):
    z = np.load(os.path.join(WORK, rec['npz'])); return z['V'], z['F'], z['S'], z['UV'], z['N']


if MODE == 'scene':
    K.check_pins(ROOT, ['importPlan', 'keepouts', 'sun'])
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    sc = bpy.context.scene; sc.unit_settings.system = 'METRIC'; sc.unit_settings.scale_length = 1.0
    inst, plan, port = K.installed(ROOT); MATS = plan['ports'][[p['id'] for p in plan['ports']].index('mine_surface')]['materials']
    B = json.load(open(os.path.join(WORK, 'data', 'build.json'), encoding='utf-8'))
    colls = {}
    for cn in ('Current_Installed', 'Proposed_W03', 'Protection', 'Views'):
        colls[cn] = bpy.data.collections.new(cn); sc.collection.children.link(colls[cn])
    for q in inst:                                                          # installed pieces, raw geometry, B frame
        r = K.raw_mesh(os.path.join(ROOT, q['sourcePath'])); piv = np.array(q['pivot_ue_cm'], float); V = r['B'] + np.array([piv[1], piv[0], piv[2]]) / 100.0
        ob = mesh_obj(q['name'], V, r['polys'], r['slot'], r['slots'], colls['Current_Installed'], MATS)
        ob['sourcePath'] = q['sourcePath']; ob['sha256'] = q['sha256']; ob['proposedState'] = 'replaced by W03 terrain' if q['name'] in ('SM_AGP005B_VistaGround', 'SM_AGP005B_VistaRidges') else 'kept unchanged'
    for u in B['units']:
        V, F, S, UV, N = load_unit(u); ob = mesh_obj(u['unit'], V, F.tolist(), S, u['slots'], colls['Proposed_W03'], MATS, N=N, UV=UV); ob['group'] = u['group']
    for k, (mn, mx) in K.keepouts(ROOT).items():
        mx = np.minimum(mx, [1e4, 1e4, 600.0]); c = (mn + mx) / 2; h = (mx - mn) / 2
        V = np.array([[c[0] + sx * h[0], c[1] + sy * h[1], c[2] + sz * h[2]] for sz in (-1, 1) for sy in (-1, 1) for sx in (-1, 1)])
        F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        ob = mesh_obj('KEEPOUT_' + k, V, F, [0] * 6, ['KEEPOUT'], colls['Protection'], {}); ob.display_type = 'WIRE'; ob.hide_render = True
    sun, _ = K.sun_dir(ROOT); ld = bpy.data.lights.new('SUN_MAIN257_preview', 'SUN'); ld.energy = 4.0; ld.angle = math.radians(0.53)
    lo = bpy.data.objects.new('SUN_MAIN257_preview', ld); lo.rotation_mode = 'QUATERNION'; lo.rotation_quaternion = Vector(sun).to_track_quat('Z', 'Y'); sc.collection.objects.link(lo)
    KF = json.load(open(os.path.join(WORK, 'data', 'keyframes.json'), encoding='utf-8'))
    for f in KF['keyframes'] + KF['diagnostics']:
        cd = bpy.data.cameras.new('CAM_' + f['id']); cd.sensor_fit = 'HORIZONTAL'; cd.clip_start = 0.05 if f.get('view', '').startswith('first') else 1.0; cd.clip_end = 30000.0
        cam = bpy.data.objects.new('CAM_' + f['id'], cd); colls['Views'].objects.link(cam); cam.rotation_mode = 'QUATERNION'
        if f.get('kind') == 'orthographic plan':
            cd.type = 'ORTHO'; cd.ortho_scale = f['orthoWidthM']; cam.location = Vector(f['centreB']) + Vector((0, 0, 3000)); cam.rotation_quaternion = Vector((0, 0, -1)).to_track_quat('-Z', 'Y')
        else:
            cd.angle = math.radians(f['hfovDeg']); cam.location = Vector(f['cameraB']); cam.rotation_quaternion = (Vector(f['targetB']) - cam.location).to_track_quat('-Z', 'Y')
    w = bpy.data.worlds.new('W03_black'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.0; sc.world = w
    os.makedirs(os.path.join(WORK, 'blend'), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, 'blend', 'W03_P0.blend'), compress=True)
    # ---- FBX: one per W03 unit, build_agp005b.py convention
    fdir = os.path.join(WORK, 'fbx'); os.makedirs(fdir, exist_ok=True); out = []
    for u in B['units']:
        V, F, S, UV, N = load_unit(u); Vr = np.c_[V[:, 1], -V[:, 0], V[:, 2]]; Nr = np.asarray(N).reshape(-1, 3); Nr = np.c_[Nr[:, 1], -Nr[:, 0], Nr[:, 2]]
        tmp = mesh_obj(u['unit'] + '__x', Vr, F.tolist(), S, u['slots'], sc.collection, MATS, N=Nr, UV=UV)
        src = bpy.data.objects[u['unit']]; src.name = u['unit'] + '__src'; tmp.name = u['unit']
        bpy.context.view_layer.update()
        for x in bpy.context.view_layer.objects:
            if x is not None:
                x.select_set(False)
        tmp.select_set(True); bpy.context.view_layer.objects.active = tmp
        path = os.path.join(fdir, u['unit'] + '.fbx')
        bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'}, axis_forward='-Y', axis_up='Z', global_scale=1, apply_unit_scale=True,
                                 apply_scale_options='FBX_SCALE_UNITS', bake_space_transform=False, use_mesh_modifiers=False, mesh_smooth_type='OFF', use_tspace=False,
                                 colors_type='NONE', add_leaf_bones=False, bake_anim=False, path_mode='AUTO')
        me = tmp.data; bpy.data.objects.remove(tmp, do_unlink=True); bpy.data.meshes.remove(me); src.name = u['unit']; out.append(path)
    print('W03_SCENE_OK', len(out), flush=True)

if MODE == 'render':
    SAMPLES, PCT = int(argv[4]), int(argv[5]); IDS = argv[6].split(',') if len(argv) > 6 and argv[6] != 'all' else None
    sc = bpy.context.scene; KF = json.load(open(os.path.join(WORK, 'data', 'keyframes.json'), encoding='utf-8'))
    Z = np.load(os.path.join(ROOT, K.PINS['ship'][0])); names = [str(n) for n in Z['names']]
    glass = {i for i, n in enumerate(names) if n.split(' ', 1)[-1] in ('CanopyStarboard', 'CanopyWindshield', 'CanopyPort')}
    T = Z['tris'].astype(np.float64)[:, :, [1, 0, 2]] / 100.0; T = T[~np.isin(Z['obj'], list(glass))]; n = len(T)
    me = bpy.data.meshes.new('K01_reference'); me.vertices.add(n * 3); me.vertices.foreach_set('co', T.reshape(-1).astype(np.float32))
    me.loops.add(n * 3); me.loops.foreach_set('vertex_index', np.arange(n * 3, dtype=np.int32)); me.polygons.add(n)
    me.polygons.foreach_set('loop_start', np.arange(0, n * 3, 3, dtype=np.int32)); me.update(calc_edges=True)
    hm = bpy.data.materials.new('K01_reference'); hm.use_nodes = True; hm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.62, 0.6, 0.56, 1); me.materials.append(hm)
    ship = bpy.data.objects.new('K01_reference', me); sc.collection.objects.link(ship)
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1600, 900, PCT
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = float(argv[7]) if len(argv) > 7 else 0.0; sc.render.film_transparent = False
    sc.cycles.max_bounces = 6; sc.cycles.diffuse_bounces = 3
    cur, pro = bpy.data.collections['Current_Installed'], bpy.data.collections['Proposed_W03']
    replaced = [bpy.data.objects[n] for n in ('SM_AGP005B_VistaGround', 'SM_AGP005B_VistaRidges')]
    PRE, DIA = os.path.join(WORK, 'previews'), os.path.join(WORK, 'diagnostic'); os.makedirs(PRE, exist_ok=True); os.makedirs(DIA, exist_ok=True)

    def state(s):
        pro.hide_render = s == 'current'
        for o in replaced:
            o.hide_render = s == 'proposed'
    for f in KF['keyframes'] + KF['diagnostics']:
        if IDS and f['id'] not in IDS:
            continue
        ship.location = Vector(f.get('shipB', [0, 0, 0])); ship.rotation_euler = (0, 0, -f.get('yawRad', 0.0)); sc.camera = bpy.data.objects['CAM_' + f['id']]
        for s in ('current', 'proposed'):
            state(s); sc.render.filepath = os.path.join(PRE if 'shipB' in f else DIA, '%s_%s.png' % (f['id'], s))
            bpy.ops.render.render(write_still=True); print('W03_RENDER', f['id'], s, flush=True)
    print('W03_RENDER_OK', flush=True)
