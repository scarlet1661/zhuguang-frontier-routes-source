# ART-WORLD-02 (Claude): the editable greybox scheme (.blend) and its CPU views. One scene per station (meadow, relay) plus haven_ref for
# the identity comparison, all in station165 Blender metres:
#   REF_current_hangar   the shared original assembly of that station, LINKED read-only from the MAIN165 current-world.blend (current-state
#                        rebuild, NOT the installed asset) and instanced at -origin; haven_ref adds the frozen 006A r4 / 006B r3 LOD0 (linked)
#   SM_W02_*             one collection per proposed piece, one object per concept part (pivot = proposed pivot), role materials
#   CLEARANCE            StellarEnvironment168 reserves, the straight approach sweep, K-01 at the berth and on the approach, MAIN235 buoys
#   K01_shot             the K-01 reference hull (canopy glass left out) placed at each approach-shots.json pose for the keyframes
#   cameras              DIAGNOSTIC: cockpit eye on the approach line (6 km / 1.5 km / 300 m / 120 m, FOV 76) + plan / side / front orthographic
# render writes the 8 DEFAULT keyframes (2 groups x first / third person per station, approach-shots.json) to previews/ and every other
# view (identity cameras, no-crown variants, orthographic, dragged third person) to diagnostic/.
# Sun = the MAIN257 direction at that station (UE local -> Blender (y, x, z)); one neutral sky fill. Greybox look, not final materials.
# Usage: blender -b --factory-startup --python w02_blend.py -- <source dir> <游戏 root> <work dir> <build | render>
import bpy, sys, os, json, math
import numpy as np
from mathutils import Matrix, Vector
SRC, ROOT, WORK, MODE = sys.argv[sys.argv.index('--') + 1:][:4]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import w02_spec as S
J = lambda *p: json.load(open(os.path.join(*p), encoding='utf-8'))
PIECES = J(WORK, 'data', 'pieces.json'); CL = J(WORK, 'data', 'clearance.json')['stations']
K257 = J(ROOT, 'Starship-Unreal-Lab/Docs/ArtContracts/ART-WORLD-01-system-layers-main257.json')
SUN = {r['locationId']: r['toSunLocalUE'] for r in K257['sun']['ports']}
BLEND = os.path.join(WORK, 'blend', 'ART-WORLD-02_near_stations_greybox.blend'); os.makedirs(os.path.dirname(BLEND), exist_ok=True)
REN = os.path.join(WORK, 'diagnostic'); KEY = os.path.join(WORK, 'previews'); os.makedirs(REN, exist_ok=True); os.makedirs(KEY, exist_ok=True)


def mat(name, rgb, rough=0.6, emit=0.0, alpha=1.0, metal=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*rgb, 1); b.inputs['Emission Strength'].default_value = emit
    if alpha < 1:
        b.inputs['Alpha'].default_value = alpha
    return m


HULL = {}


def hull_mesh(M):
    """one shared K-01 reference mesh (GP010 current-import triangles, UE ship cm -> Blender (y, x, z) metres)"""
    if 'me' not in HULL:
        Z = np.load(os.path.join(WORK, 'ship-current-B.npz')); T = (Z['tris'].astype(np.float64) / 100.0)[:, :, [1, 0, 2]]
        names = [str(n) for n in Z['names']]; glass = {i for i, n in enumerate(names) if n.split(' ', 1)[-1] in ('CanopyStarboard', 'CanopyWindshield', 'CanopyPort')}
        T = T[~np.array([o in glass for o in Z['obj']])]; n = len(T)                 # canopy glass left out so the cockpit view is open
        me = bpy.data.meshes.new('K01_current_import_reference'); me.vertices.add(n * 3); me.vertices.foreach_set('co', T.reshape(-1).astype(np.float32))
        me.loops.add(n * 3); me.loops.foreach_set('vertex_index', np.arange(n * 3, dtype=np.int32)); me.polygons.add(n)
        me.polygons.foreach_set('loop_start', np.arange(0, n * 3, 3, dtype=np.int32)); me.update(calc_edges=True); me.materials.append(M['hull']); HULL['me'] = me
    return HULL['me']


def build():
    bpy.context.preferences.filepaths.save_version = 0                  # no .blend1 backup next to the scheme
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.scenes[0].name = 'meadow'                                    # the factory scene becomes the first station scene
    M = {'solid': mat('GB_solid', (0.42, 0.43, 0.44)), 'decoration': mat('GB_decoration_glass', (0.55, 0.75, 0.62), 0.2, 0.4),
         'existing': mat('GB_existing_hangar_reference', (0.20, 0.21, 0.22), 0.7), 'crown': mat('GB_crown_proposal', (0.62, 0.60, 0.52), 0.5),
         'crown_glaze': mat('GB_crown_glazing_green', (0.30, 0.85, 0.35), 0.25, 1.2), 'beacon_red': mat('GB_beacon_red', (1.0, 0.12, 0.06), 0.4, 8.0),
         'beacon_green': mat('GB_beacon_green', (0.15, 1.0, 0.3), 0.4, 8.0), 'dish': mat('GB_dish_white', (0.72, 0.72, 0.70), 0.4),
         'reserve': mat('CL_reserve_red', (0.9, 0.15, 0.1), 0.5, 0.0, 0.18), 'corridor': mat('CL_corridor_green', (0.1, 0.8, 0.3), 0.5, 0.0, 0.12),
         'sweep': mat('CL_sweep_orange', (1.0, 0.55, 0.1), 0.5, 0.0, 0.25), 'hull': mat('GB_K01_reference', (0.75, 0.55, 0.25), 0.5)}
    with bpy.data.libraries.load(os.path.join(ROOT, S.CURRENT_WORLD), link=True) as (src, dst):
        dst.collections = ['Stations']
    cw = [o for o in dst.collections[0].objects if o.type == 'MESH']
    centre = lambda o: sum((o.matrix_world @ Vector(b) for b in o.bound_box), Vector()) / 8
    groups = S.read_obj_groups
    for scn_name in ('meadow', 'relay', 'haven_ref'):
        st = scn_name.split('_')[0]
        sc = bpy.data.scenes.get(scn_name) or bpy.data.scenes.new(scn_name); sc.unit_settings.system = 'METRIC'
        root = sc.collection
        src_c = bpy.data.collections.new('SRC_current_%s (linked, read-only)' % st)
        org = Vector(S.CURRENT_ORIGINS[st])
        for o in cw:
            if (centre(o) - org).length < 1500:
                src_c.objects.link(o)
        ref = bpy.data.collections.new('REF_current_hangar_%s' % st); root.children.link(ref)
        e = bpy.data.objects.new('REF_current_hangar_%s (MAIN165 current-world, not the installed asset)' % st, None); e.instance_type = 'COLLECTION'
        e.instance_collection = src_c; e.location = -org; ref.objects.link(e)
        if scn_name == 'haven_ref':
            for path, cname in ((S.HAVEN_A + '/source/ART-GP-006A_haven_near.blend', 'SRC_haven_006A_LOD0'), (S.HAVEN_B + '/source/ART-GP-006B_haven_ring.blend', 'SRC_haven_006B_LOD0')):
                with bpy.data.libraries.load(os.path.join(ROOT, path), link=True) as (s2, d2):
                    d2.objects = [n for n in s2.objects if n.endswith('_LOD0')]
                c = bpy.data.collections.new(cname); root.children.link(c)
                for o in d2.objects:
                    if o and o.type == 'MESH':
                        c.objects.link(o)
        else:
            G = groups(os.path.join(WORK, 'obj', 'W02_%s_greybox.obj' % st))
            for p in PIECES['stations'][st]:
                pc = bpy.data.collections.new(p['piece']); root.children.link(pc); piv = Vector(p['proposedPivotSiteM'])
                pc['function'] = p['function']; pc['identity'] = p['identity']; pc['proposal'] = p['proposal']; pc['kit'] = p['kit'] or ''
                for sub, role in p['roles'].items():
                    T = G['%s__%s' % (p['id'], sub)]; n = len(T); me = bpy.data.meshes.new('%s__%s' % (p['piece'], sub))
                    me.vertices.add(n * 3); me.vertices.foreach_set('co', (T.reshape(-1, 3) - np.array(piv)).reshape(-1).astype(np.float32))
                    me.loops.add(n * 3); me.loops.foreach_set('vertex_index', np.arange(n * 3, dtype=np.int32)); me.polygons.add(n)
                    me.polygons.foreach_set('loop_start', np.arange(0, n * 3, 3, dtype=np.int32)); me.update(calc_edges=True); me.validate(verbose=False)
                    key = 'decoration' if role == 'decoration' else 'solid'
                    if p['id'] == 'ApproachCrown':
                        key = {'glazing': 'crown_glaze', 'dishes': 'dish', 'beacons': 'beacon_red'}.get(sub, 'crown')
                    elif 'beacon' in sub:
                        key = 'beacon_green' if st == 'meadow' else 'beacon_red'
                    elif sub.startswith('dish_') and not sub.endswith(('arm', 'feed')):
                        key = 'dish'
                    me.materials.append(M[key]); ob = bpy.data.objects.new(me.name, me); ob.location = piv; pc.objects.link(ob); ob['role'] = role
        # clearance helpers
        cc = bpy.data.collections.new('CLEARANCE'); root.children.link(cc); C = CL['meadow' if st == 'haven' else st]

        def boxob(name, lo, hi, m):
            lo, hi = Vector(lo), Vector(hi); me = bpy.data.meshes.new(name); s_ = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
            me.from_pydata([tuple(lo[a] if f == 0 else hi[a] for a, f in enumerate(t)) for t in s_], [],
                           [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
            me.materials.append(m); ob = bpy.data.objects.new(name, me); cc.objects.link(ob); return ob
        for kind, v in C['reserves'].items():
            mx = list(v['max']); mx[1] = min(mx[1], 1500.0); mn = list(v['min']); mn[1] = max(mn[1], -1500.0)
            boxob('CL_' + kind, mn, mx, M['reserve' if 'preserve' in kind and 'approach' not in kind else 'corridor'])
        boxob('CL_approach_sweep_K01_gate300_to_berth', C['approachSweep']['min'], C['approachSweep']['max'], M['sweep'])
        for name, off, rotz in (('K01_at_berth', (0, 0, 0), 0.0), ('K01_on_approach_y120', (0, 120.0, 0), math.pi), ('K01_shot', (0, 300.0, 0), math.pi)):
            ob = bpy.data.objects.new(name, hull_mesh(M)); ob.location = off; ob.rotation_euler = (0, 0, rotz); root.objects.link(ob)
        before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=os.path.join(ROOT, S.FLIGHT01, 'fbx', 'SM_MK_NavBuoy_LOD0.fbx')); bu = [o for o in bpy.data.objects if o not in before]
        bc = bpy.data.collections.new('SRC_buoy');
        for o in bu:
            for u in list(o.users_collection):
                u.objects.unlink(o)
            bc.objects.link(o)
        for i, b in enumerate(S.BUOYS):
            e = bpy.data.objects.new('buoy_%d_%s' % (i // 2 + 1, 'left' if b[0] < 0 else 'right'), None); e.instance_type = 'COLLECTION'; e.instance_collection = bc
            e.location = b; cc.objects.link(e)
        # light, world, cameras
        d = bpy.data.lights.new('SUN_' + st, 'SUN'); d.energy = 3.2; d.angle = math.radians(1.0); so = bpy.data.objects.new('SUN_' + st, d); root.objects.link(so)
        u = SUN[st]; v = Vector((u[1], u[0], u[2])).normalized(); so.rotation_mode = 'QUATERNION'; so.rotation_quaternion = v.to_track_quat('Z', 'Y')
        w = bpy.data.worlds.new('W_' + st); w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.02, 0.022, 0.03, 1)
        w.node_tree.nodes['Background'].inputs['Strength'].default_value = 1.0; sc.world = w
        for vk, y in S.VIEWS.items():
            cd = bpy.data.cameras.new('CAM_' + vk); cd.sensor_fit = 'HORIZONTAL'; cd.angle = math.radians(S.COCKPIT_FOV); cd.clip_start = 0.5; cd.clip_end = 80000
            co = bpy.data.objects.new('%s:CAM_%s' % (scn_name, vk), cd); co.location = (0, y, S.EYE_Z); co.rotation_euler = (math.pi / 2, 0, math.pi); root.objects.link(co)
        for name, loc, rot, scale in (('CAM_plan', (130, 90, 2000), (0, 0, 0), 800), ('CAM_side', (2500, 100, 110), (math.pi / 2, 0, math.pi / 2), 1160),
                                      ('CAM_front', (130, 2500, 110), (math.pi / 2, 0, math.pi), 1160)):
            cd = bpy.data.cameras.new(name); cd.type = 'ORTHO'; cd.ortho_scale = scale; cd.clip_end = 10000; co = bpy.data.objects.new('%s:%s' % (scn_name, name), cd)
            co.location = loc; co.rotation_euler = rot; root.objects.link(co)
        sc.camera = root.objects['%s:CAM_gate300' % scn_name]
        sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 16; sc.cycles.use_denoising = True
        sc.render.resolution_x, sc.render.resolution_y = 1280, 720; sc.render.film_transparent = True; sc.view_settings.view_transform = 'Standard'
        sc['frame'] = 'station165 Blender metres: x right, y outbound (+Y gate 300 m), z up; origin = berth reference point'
    bpy.ops.wm.save_as_mainfile(filepath=BLEND, relative_remap=True)
    print('W02_BLEND_BUILD', [s.name for s in bpy.data.scenes], flush=True)


def m_from(cols, loc):
    m = Matrix.Identity(4)
    for j in range(3):
        for i in range(3):
            m[i][j] = float(cols[j][i])
        m[j][3] = float(loc[j])
    return m


def keyframes(sc, shots, clear):
    """the 8 DEFAULT keyframes: K-01 at the shot pose, first person (cockpit eye) and default third person, approach-shots.json"""
    ship = next(o for o in sc.objects if o.name.startswith('K01_shot')); out = []
    for o in sc.objects:
        if o.name.startswith('K01_on_approach'):
            o.hide_render = True
    if clear:
        clear.exclude = True
    cd = bpy.data.cameras.new('KEY_CAM'); cd.sensor_fit = 'HORIZONTAL'; cd.clip_start = 0.05; cd.clip_end = 80000
    cam = bpy.data.objects.new('%s:KEY_CAM' % sc.name, cd); sc.collection.objects.link(cam)
    fill_d = bpy.data.lights.new('KEY_CABIN_FILL', 'POINT'); fill_d.energy = 25.0; fill_d.shadow_soft_size = 0.5; fill = bpy.data.objects.new('%s:KEY_CABIN_FILL' % sc.name, fill_d)
    sc.collection.objects.link(fill)
    for g in shots['groups']:
        ship.hide_render = False; ship.location = g['ship']['positionSiteM']; ship.rotation_euler = (0, 0, math.pi)   # inbound: nose -Y
        for key, tag in (('firstPerson', 'cp'), ('thirdPerson', 'ext')):
            c = g['default'][key]; rot = c['rotation']; cam.matrix_world = m_from([rot[0], rot[1], [-v for v in rot[2]]], c['position'])
            cd.angle = math.radians(c['fovHDeg']); fill.hide_render = key != 'firstPerson'; fill.location = (c['position'][0], c['position'][1] + 0.6, c['position'][2] + 0.5)
            sc.camera = cam; sc.render.filepath = os.path.join(KEY, '%s_%s_%s.png' % (sc.name, g['id'], tag)); bpy.ops.render.render(write_still=True, scene=sc.name)
            out.append(os.path.basename(sc.render.filepath))
        c = g['diagnostic']['thirdPersonDragged']; rot = c['rotation']; cam.matrix_world = m_from([rot[0], rot[1], [-v for v in rot[2]]], c['position'])
        cd.angle = math.radians(c['fovHDeg']); fill.hide_render = True
        sc.camera = cam; sc.render.filepath = os.path.join(REN, '%s_%s_dragged.png' % (sc.name, g['id'])); bpy.ops.render.render(write_still=True, scene=sc.name)
        out.append(os.path.basename(sc.render.filepath))
    ship.location = (0, 300.0, 0); bpy.data.objects.remove(cam); bpy.data.objects.remove(fill)
    return out


def render():
    bpy.ops.wm.open_mainfile(filepath=BLEND); out = []; SH = J(WORK, 'data', 'approach-shots.json')['stations']
    for sc in bpy.data.scenes:
        lc = {c.name: c for c in sc.view_layers[0].layer_collection.children}
        clear = next((c for n, c in lc.items() if n.startswith('CLEARANCE')), None); crown = [c for n, c in lc.items() if n.endswith('ApproachCrown')]
        sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
        if sc.name in SH:
            out += keyframes(sc, SH[sc.name], clear)
        for o in sc.objects:
            if o.name.startswith('K01_shot'):
                o.hide_render = True
        for cam in ('CAM_far6km', 'CAM_mid1500', 'CAM_gate300', 'CAM_final120', 'CAM_plan', 'CAM_side', 'CAM_front'):
            ortho = cam in ('CAM_plan', 'CAM_side', 'CAM_front')
            if clear:
                clear.exclude = cam not in ('CAM_plan', 'CAM_side')           # reserves only on the clearance views
            for o in sc.objects:
                if o.name.startswith('K01_on_approach'):
                    o.hide_render = not ortho
            variants = [('', False)] + ([('_nocrown', True)] if crown and cam in ('CAM_gate300', 'CAM_final120', 'CAM_front') else [])
            for suf, hide in variants:
                for c in crown:
                    c.exclude = hide
                sc.camera = sc.objects['%s:%s' % (sc.name, cam)]; sc.render.filepath = os.path.join(REN, '%s_%s%s.png' % (sc.name, cam[4:], suf))
                sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
                bpy.ops.render.render(write_still=True, scene=sc.name); out.append(os.path.basename(sc.render.filepath))
            for c in crown:
                c.exclude = False
    print('W02_BLEND_RENDER', len(out), flush=True)


build() if MODE == 'build' else render()
