# ART-FLIGHT-02 (Claude, MAIN284 - MAIN289): background Blender (Cycles CPU, launched through freight-art-v132/run_bl.ps1 and its budget)
# objects pass of the clips: K-01 (current import reference, GP010 k01d_prep output ship-current-B.npz; stairs, gear and freight lift
# stowed), the relay station (stellar-concepts-main165-r4 station_relay.blend, LINKED read only, station165 frame: x right, y outbound,
# z up, berth at the origin; drawn only within current.stationDrawnWithinM) and the FLIGHT-01 nav buoys (SM_MK_NavBuoy_LOD0.fbx). The
# scene of every frame comes from fm_frameplan.py, placed relative to a float64 anchor = the ship position: blender = (x, -z, y) of
# (system - anchor) metres. One sun lamp from the WORLD01 primary star, transparent film; per frame RGBA + camera depth go to
# work/objects/<view>/kNNNNN.npz (absolute track frame) with the plan and its fingerprint. Resume rule: a frame file is reused only when
# it reads back whole and its fingerprint equals the current plan; missing, unreadable (interrupted) or changed frames are rendered again,
# frames the plan no longer needs are dropped; files are written to a temporary name and renamed, so an interrupted write never looks done.
#   view chase         the fm_chase.py camera (52 deg), every frame
#   view cockpit       the seat eye of track.json (76 deg), K-01 hidden (the MAIN275 plate holds the cockpit), rendered inside the window
#                      bounding box only; frames with the drawn station or an installed buoy in view
#   view <view>-lane   proposal only: the approachLane buoys (fm_lane.py) nearer than meshWithinM (meshWithinLocalM in the port phases)
#                      with K-01 as holdout; the installed buoys and the station are left out (base pass); frames with a lane buoy in view
# Every run appends its counts (reused / rendered by reason / not needed / dropped) to work/objects/<view>/_runs.jsonl. No .blend is saved.
# Usage: blender -b --factory-startup --python fm_chase_bl.py -- <source dir> <游戏 root> <work dir> <clip id> <chase|cockpit|chase-lane|cockpit-lane> [first last]
import bpy, sys, os, json, math, time
import numpy as np
from mathutils import Matrix, Vector
argv = sys.argv[sys.argv.index('--') + 1:]; SRC, ROOT, WORK, CLIP, VIEW = argv[:5]; RANGE = (int(argv[5]), int(argv[6])) if len(argv) > 6 else None
BASE, LANE = VIEW.split('-')[0], VIEW.endswith('-lane'); sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import fm_lane
import fm_frameplan as FP
P = json.load(open(os.path.join(SRC, 'fm_params.json'), encoding='utf-8')); TR = json.load(open(os.path.join(WORK, 'data', 'track.json'), encoding='utf-8'))
CA = json.load(open(os.path.join(WORK, 'data', 'chase.json'), encoding='utf-8'))['frames']; CH = P['chase']; FPS = TR['fps']
AP = FP.asset_paths(ROOT); DF = {k: np.array(v) for k, v in TR['destinationFrame'].items()}; LN = P['proposal']['approachLane']
LANE_PTS = [p['pos'] for p in fm_lane.lane_points(LN, DF)]; PL = FP.Planner(P, TR, CA, ROOT, WORK, LANE_PTS)
OUT = os.path.join(WORK, 'objects', VIEW); os.makedirs(OUT, exist_ok=True)
for f_ in os.listdir(OUT):                                   # leftovers of an interrupted run: never a finished frame
    if f_.endswith('.partial.npz') or f_.endswith('.exr'):
        os.remove(os.path.join(OUT, f_))
CAMV = {'chase': (CH['fovDeg'], CH['width'], CH['height']), 'cockpit': (P['camera']['hfovDeg'], P['camera']['width'], P['camera']['height'])}[BASE]
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
SC = bpy.context.scene


def to_bl(v):
    v = np.asarray(v, float); return Vector((float(v[0]), float(-v[2]), float(v[1])))


def m_from(cols, loc):
    m = Matrix.Identity(4)
    for j in range(3):
        c = to_bl(cols[j])
        for i in range(3):
            m[i][j] = c[i]
    m[0][3], m[1][3], m[2][3] = to_bl(loc)
    return m


# ---- K-01 (B frame: x forward, y left, z up, cm); flat stand-in finishes by category, read against the MAIN275 external stills
Z = np.load(AP['ship']); T = Z['tris'].astype(np.float32) / 100.0; names = [str(n).split(' ', 1)[-1] for n in Z['names']]; obj = Z['obj']; cat = Z['cat']; cats = [str(c) for c in Z['cats']]
part = np.array([names[o] for o in obj])


def soup(name, tris, mat):
    me = bpy.data.meshes.new(name); n = len(tris); me.vertices.add(n * 3); me.vertices.foreach_set('co', tris.reshape(-1))
    me.loops.add(n * 3); me.loops.foreach_set('vertex_index', np.arange(n * 3, dtype=np.int32)); me.polygons.add(n); me.polygons.foreach_set('loop_start', np.arange(0, n * 3, 3, dtype=np.int32))
    me.update(calc_edges=True); me.validate(verbose=False); me.materials.append(mat); ob = bpy.data.objects.new(name, me); SC.collection.objects.link(ob); return ob


def mat(name, base, rough, metal=0.0, emit=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*base, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*emit[0], 1); b.inputs['Emission Strength'].default_value = emit[1]
    return m


FIN = CH['finishes']; groups = {
    'canopy': np.isin(part, ['CanopyStarboard', 'CanopyWindshield', 'CanopyPort']),
    'glow': np.char.startswith(part, 'Drive_Core'),
    'dark': np.isin(cat, [cats.index('radiator'), cats.index('landing_gear')]),
    'drive': cat == cats.index('drives_rcs')}
groups['drive'] &= ~groups['glow']; groups['dark'] &= ~groups['canopy']; groups['hull'] = ~(groups['canopy'] | groups['glow'] | groups['dark'] | groups['drive'])
stowed = np.isin(cat, [cats.index(c) for c in CH['hiddenShipCategories']])          # flight configuration: stairs, gear and lift stowed
groups = {g: sel & ~stowed for g, sel in groups.items()}
SHIPS = [soup('FM_K01_' + g, T[sel], mat('FM_K01_' + g, FIN[g]['base'], FIN[g]['roughness'], FIN[g].get('metallic', 0.), FIN[g].get('emission'))) for g, sel in groups.items() if sel.any()]
print('FM_CHASE_BL ship groups', {g: int(sel.sum()) for g, sel in groups.items()}, flush=True)
# ---- relay station (linked collection instanced)
with bpy.data.libraries.load(AP['relay'], link=True) as (src, dst):            # build_stations.py: Module_ = OrbitalWorld modules, Super_ = r4 superstructure
    dst.collections = ['Module_relay', 'Super_relay']
ST = []
for rel_c in dst.collections:
    e = bpy.data.objects.new('FM_' + rel_c.name, None); e.instance_type = 'COLLECTION'; e.instance_collection = rel_c; SC.collection.objects.link(e); ST.append(e)
    print('FM_CHASE_BL relay collection', rel_c.name, len(rel_c.all_objects), sum(len(o.data.polygons) for o in rel_c.all_objects if o.type == 'MESH'), flush=True)
# ---- buoys (LOD0 mesh, side colours, beacon emissive off - the flash is drawn in the compositor with the far card rule)
before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=AP['buoy']); parts = [o for o in bpy.data.objects if o not in before]
src_b = bpy.data.collections.new('FM_buoy_src'); SC.collection.children.link(src_b)
for o in parts:
    for u_ in list(o.users_collection):
        u_.objects.unlink(o)
    src_b.objects.link(o)
    if o.type == 'MESH':
        o.data.materials.clear(); o.data.materials.append(mat('FM_buoy_' + o.name, (0.55, 0.55, 0.55) if o.name.rsplit('_', 1)[-1] == 'reflectors' else (0.09, 0.095, 0.1), 0.5, 0.5))
bpy.context.view_layer.layer_collection.children['FM_buoy_src'].exclude = True
buoys = []
for i in range(len(LANE_PTS) if LANE else len(TR['buoys'])):
    e = bpy.data.objects.new('FM_buoy_%d' % i, None); e.instance_type = 'COLLECTION'; e.instance_collection = src_b; SC.collection.objects.link(e); e.hide_render = True; buoys.append(e)
occ = bpy.data.collections.new('FM_occluders'); SC.collection.children.link(occ)        # K-01: holdout in the lane pass
for o in SHIPS:
    for u_ in list(o.users_collection):
        u_.objects.unlink(o)
    occ.objects.link(o); o.is_holdout = LANE
bpy.context.view_layer.layer_collection.children['FM_occluders'].holdout = LANE
# ---- light, world, camera, render
sun_d = bpy.data.lights.new('FM_SUN', 'SUN'); sun_d.energy = CH['sunStrength']; sun_d.angle = math.radians(1.1); sun_d.color = (1.0, 0.86, 0.72)
sun = bpy.data.objects.new('FM_SUN', sun_d); SC.collection.objects.link(sun)
w = bpy.data.worlds.new('FM_W'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = (*CH['ambientLinear'], 1); w.node_tree.nodes['Background'].inputs['Strength'].default_value = 1.0; SC.world = w
cam_d = bpy.data.cameras.new('FM_CAM'); cam_d.sensor_fit = 'HORIZONTAL'; cam_d.angle = math.radians(CAMV[0]); cam_d.clip_start = 0.5; cam_d.clip_end = 2.0e5
cam = bpy.data.objects.new('FM_CAM', cam_d); SC.collection.objects.link(cam); SC.camera = cam
r = SC.render; r.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.cycles.samples = CH.get('samples', 24); SC.cycles.use_denoising = True
r.resolution_x, r.resolution_y, r.resolution_percentage = CAMV[1], CAMV[2], 100; r.film_transparent = True
for s_ in SHIPS:
    s_.hide_render = BASE == 'cockpit'
if BASE == 'cockpit':                                     # only the window can show objects: render its bounding box (same samples / exposure)
    r.use_border = True; r.use_crop_to_border = False; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = PL.box
SC.view_settings.view_transform = 'Standard'; SC.view_settings.look = 'None'; SC.view_settings.exposure = 0.0
SC.view_layers[0].use_pass_z = True
r.image_settings.media_type = 'MULTI_LAYER_IMAGE'; r.image_settings.file_format = 'OPEN_EXR_MULTILAYER'; r.image_settings.color_depth = '32'
import OpenImageIO as oiio
k0, k1 = int(round(P['clips'][CLIP]['t0'] * FPS)), int(round(P['clips'][CLIP]['t1'] * FPS)); idx = list(range(k0, k1))
if RANGE:
    idx = idx[RANGE[0]:RANGE[1]]
count = {'frames': len(idx), 'reused': 0, 'rendered': 0, 'renderedNew': 0, 'renderedChanged': 0, 'renderedUnreadableOrLegacy': 0, 'notNeeded': 0, 'dropped': 0}
for k in idx:
    path_npz = os.path.join(OUT, 'k%05d.npz' % k); spec = PL.plan(VIEW, k); have = os.path.isfile(path_npz)
    if not spec['needed']:
        count['notNeeded'] += 1
        if have:
            os.remove(path_npz); count['dropped'] += 1
        continue
    fp = FP.fingerprint(spec); old = FP.stored_fingerprint(path_npz) if have else None
    if old == fp:
        count['reused'] += 1; continue
    count['renderedNew' if not have else 'renderedUnreadableOrLegacy' if old is None else 'renderedChanged'] += 1
    fr = TR['frames'][k]; anchor = np.array(fr['ship']['position'])
    if spec['ship']:
        f, u = (np.array(v) for v in spec['ship']['pose']); rr = np.cross(f, u)
        for s_ in SHIPS:
            s_.matrix_world = m_from([f, -rr, u], np.zeros(3))
    for st in ST:
        st.hide_render = spec['station'] is None
        if spec['station']:
            ax = spec['station']['axes']; st.matrix_world = m_from([ax[0], -np.array(ax[1]), ax[2]], spec['station']['relM'])
    for e in buoys:
        e.hide_render = True
    if spec['buoys']:
        ax = spec['buoys']['axes']
        for i, *rel in spec['buoys']['drawn']:
            buoys[i].hide_render = False; buoys[i].matrix_world = m_from([ax[0], -np.array(ax[1]), ax[2]], rel)
    sun.rotation_mode = 'QUATERNION'; sun.rotation_quaternion = to_bl(spec['light']['sunDir']).to_track_quat('Z', 'Y')
    cf, cu = np.array(spec['camera']['forward']), np.array(spec['camera']['up']); cam.matrix_world = m_from([np.cross(cf, cu), cu, -cf], spec['camera']['eyeRelM'])
    path = os.path.join(OUT, 'k%05d.exr' % k); r.filepath = path; bpy.ops.render.render(write_still=True)
    im = oiio.ImageInput.open(path); ch = {}; si = 0
    while im.seek_subimage(si, 0):
        sp = im.spec(); px = np.array(im.read_image(si, 0, 0, sp.nchannels, 'float')).reshape(sp.height, sp.width, sp.nchannels)
        ch.update({cn: px[..., ci] for ci, cn in enumerate(sp.channelnames)}); si += 1
    im.close()
    comb = [next((n for n in ch if n.endswith('Combined.' + c)), None) for c in 'RGBA']; dz = next((n for n in ch if '.Depth.' in n), None)
    if None in comb or dz is None:
        raise SystemExit('EXR channels not found: %s' % sorted(ch))
    rgba = np.stack([ch[n] for n in comb], -1); depth = ch[dz]; os.remove(path)
    tmp = os.path.join(OUT, '_k%05d.partial.npz' % k)                      # written whole, then renamed: an interrupted run leaves no "done" file
    np.savez_compressed(tmp, rgba=rgba.astype(np.float16), depth=np.minimum(depth, 6.0e4).astype(np.float32), fingerprint=np.array(fp), plan=np.array(json.dumps(spec)))
    os.replace(tmp, path_npz); count['rendered'] += 1
    print('FM_CHASE_BL', CLIP, VIEW, k, round(fr['t'], 3), 'alpha %.4f' % float(rgba[..., 3].mean()), flush=True)
with open(os.path.join(OUT, '_runs.jsonl'), 'a', encoding='utf-8') as fh:
    fh.write(json.dumps({'at': time.strftime('%Y-%m-%d %H:%M:%S'), 'clip': CLIP, 'range': RANGE, 'recipe': FP.RECIPE[VIEW], **count}) + '\n')
print('FM_CHASE_BL_OK', CLIP, VIEW, json.dumps(count), flush=True)
