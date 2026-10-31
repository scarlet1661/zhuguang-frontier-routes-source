# ART-WORLD-01-P0 (Claude): Blender near layer + the editable combined scene. Everything near is TRUE scale (metres) and placed relative to a
# float64 anchor (the shot's ship position): blender = (x, -z, y) of (system - anchor). Frozen assets are LINKED by path (library, read only)
# and instanced through collections, never copied or re-exported:
#   haven   ART-GP-006A haven near r4 + ART-GP-006B ring r3 LOD0 objects (station165 frame, berth at the origin, +Y outbound);
#   meadow  stellar-concepts-main165-r4 station_meadow.blend collection Module_meadow (concept station, same frame convention);
#   buoys   FLIGHT-01 SM_MK_NavBuoy_LOD0.fbx at the MAIN235 approach slots (+-40 m, 100 / 200 / 300 m), left amber / right teal;
#   K-01    current import reference (frozen GP010 k01d_prep output, canopy panes as clear glass).
# Lights: one sun lamp from the proposed star (angle = its angular diameter, strength pi so a lit Lambert surface reads albedo * cos as in
# the numpy far layer), a planet-shine sun from agri_world (albedo x lit fraction x solid angle) and, in the cockpit, a dim cabin fill
# (CPU approximation of the installed cabin lights). Far / mid layers are NOT rendered here (w01_far, true scale in float64).
# Usage: blender -b --factory-startup --python w01_near.py -- <source dir> <游戏 root> <work dir> <build | shots | seq> [first last]
import bpy, sys, os, json, math, glob
import numpy as np
from mathutils import Matrix, Vector
argv = sys.argv[sys.argv.index('--') + 1:]; SRC, ROOT, WORK, MODE = argv[:4]
RANGE = (int(argv[4]), int(argv[5])) if len(argv) > 5 else None
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import w01_common as C
GA = os.path.join(ROOT, *C.GA.strip('/').split('/'))
HAVEN_A = os.path.join(GA, 'ART-GP-006-main173-closeout', 'staging', 'ART-GP-006A-haven-r4', 'source', 'ART-GP-006A_haven_near.blend')
HAVEN_B = os.path.join(GA, 'ART-GP-006-main173-closeout', 'staging', 'ART-GP-006B-haven-ring-r3', 'source', 'ART-GP-006B_haven_ring.blend')
MEADOW = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'stellar-concepts-main165-r4', 'work', 'stations', 'station_meadow.blend')
BUOY = os.path.join(ROOT, *C.FLIGHT01.split('/'), 'fbx', 'SM_MK_NavBuoy_LOD0.fbx')
MARK = C.load_json(ROOT, C.FLIGHT01, 'markers.json')
LAY = json.load(open(os.path.join(WORK, 'data', 'system-layout.json'), encoding='utf-8')); SNAP = LAY['baseline']['snapshot']
LOC = {l['id']: l for l in SNAP['locations']}; BOD = {b['id']: b for b in LAY['proposed']['bodies']}
STAR = LAY['proposed']['star']; S = np.array(STAR['centerMetres'])
SH = json.load(open(os.path.join(WORK, 'data', 'flight-shots.json'), encoding='utf-8'))
OUT = os.path.join(WORK, 'near'); os.makedirs(OUT, exist_ok=True)
REP = {'generator': 'w01_near.py', 'mode': MODE, 'linked': {}, 'jobs': []}
bpy.context.preferences.filepaths.save_version = 0
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
SC = bpy.context.scene; SC.unit_settings.system = 'METRIC'; SC.unit_settings.scale_length = 1.0


def coll(name, parent=None, exclude=False):
    c = bpy.data.collections.new(name); (parent or SC.collection).children.link(c)
    if exclude:
        bpy.context.view_layer.layer_collection.children[name].exclude = True
    return c


def m_from(cols, loc):
    """4x4 from three blender-space column vectors + location"""
    m = Matrix.Identity(4)
    for j in range(3):
        for i in range(3):
            m[i][j] = float(cols[j][i])
        m[j][3] = float(loc[j])
    return m


def station_matrix(lid, anchor):
    fr = LOC[lid]['frame']; R, U, B = (np.array(fr[k]) for k in ('right', 'up', 'back'))
    return m_from([C.to_blender(R), C.to_blender(-B), C.to_blender(U)], C.to_blender(np.array(fr['origin']) - anchor))


# ---------------------------------------------------------------- linked station sources (excluded from the view layer, instanced)
src_root = coll('W01 sources (linked, instanced)', exclude=False)


def link_objects(path, pick, cname):
    with bpy.data.libraries.load(path, link=True) as (src, dst):
        dst.objects = [n for n in src.objects if pick(n)]
    c = bpy.data.collections.new(cname); src_root.children.link(c)
    for o in dst.objects:
        if o is not None:
            c.objects.link(o)
    REP['linked'][cname] = {'path': os.path.relpath(path, ROOT).replace('\\', '/'), 'sha256': C.sha(path), 'objects': len([o for o in dst.objects if o])}
    return c


c_haven = link_objects(HAVEN_A, lambda n: n.endswith('_LOD0'), 'SRC_haven_006A_LOD0')
c_ring = link_objects(HAVEN_B, lambda n: n.endswith('_LOD0'), 'SRC_haven_006B_LOD0')
with bpy.data.libraries.load(MEADOW, link=True) as (src, dst):
    dst.collections = ['Module_meadow']
c_meadow = dst.collections[0]; src_root.children.link(c_meadow)
REP['linked']['SRC_meadow_Module'] = {'path': os.path.relpath(MEADOW, ROOT).replace('\\', '/'), 'sha256': C.sha(MEADOW), 'objects': len(c_meadow.all_objects),
                                      'status': 'concept station (stellar-concepts-main165-r4), not a production asset'}


def buoy_source(side, rgb):
    before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=BUOY); new = [o for o in bpy.data.objects if o not in before]
    c = bpy.data.collections.new('SRC_buoy_' + side); src_root.children.link(c)
    for o in new:
        for u in list(o.users_collection):
            u.objects.unlink(o)
        c.objects.link(o)
        if o.type == 'MESH':
            m = bpy.data.materials.new('W01_buoy_%s_%s' % (side, o.name.split('_')[-1])); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
            part = o.name.rsplit('_', 1)[-1]
            if part in ('band',):
                b.inputs['Base Color'].default_value = (*rgb, 1)
            elif part == 'beacon':
                b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Emission Color'].default_value = (*rgb, 1)
                b.inputs['Emission Strength'].default_value = MARK['identification']['beaconEmissive']
            elif part == 'reflectors':
                b.inputs['Base Color'].default_value = (0.55, 0.55, 0.55, 1); b.inputs['Roughness'].default_value = 0.3
            else:
                b.inputs['Base Color'].default_value = (0.09, 0.095, 0.1, 1); b.inputs['Metallic'].default_value = 0.6; b.inputs['Roughness'].default_value = 0.45
            o.data.materials.clear(); o.data.materials.append(m)
    REP['linked']['SRC_buoy_' + side] = {'path': os.path.relpath(BUOY, ROOT).replace('\\', '/'), 'sha256': C.sha(BUOY), 'objects': len(new)}
    return c


c_bl = buoy_source('left', MARK['identification']['portSideLinear']); c_br = buoy_source('right', MARK['identification']['starboardSideLinear'])
bpy.context.view_layer.layer_collection.children[src_root.name].exclude = True   # sources excluded; their collection instances still render
# ---------------------------------------------------------------- instances: stations + buoys, one empty per placement
near = coll('W01 NEAR (true scale, placed per shot anchor)')
INST = []


def instance(name, src_c, lid, local_b):
    e = bpy.data.objects.new(name, None); e.instance_type = 'COLLECTION'; e.instance_collection = src_c; near.objects.link(e)
    INST.append((e, lid, local_b)); return e


for lid, srcs in (('haven', (c_haven, c_ring)), ('meadow', (c_meadow,))):
    for c_ in srcs:
        instance('%s_%s' % (lid, c_.name), c_, lid, (0.0, 0.0, 0.0))
    for i in (1, 2, 3):                                                  # approach slots: left (amber) at +right, right (teal) at -right
        instance('%s_buoy_%d_left' % (lid, i), c_bl, lid, (40.0, 100.0 * i, 0.0))
        instance('%s_buoy_%d_right' % (lid, i), c_br, lid, (-40.0, 100.0 * i, 0.0))
# ---------------------------------------------------------------- K-01 (current import reference), B frame (X fwd, Y left, Z up) cm -> m
Z = np.load(os.path.join(WORK, 'data', 'ship-current-B.npz')); T = Z['tris'].astype(np.float32) / 100.0; names = [str(n) for n in Z['names']]; obj = Z['obj']
GLASS = {i for i, n in enumerate(names) if n.split(' ', 1)[-1] in ('CanopyStarboard', 'CanopyWindshield', 'CanopyPort')}; isg = np.array([o in GLASS for o in obj])
cship = coll('W01 SHIP K-01 (current import reference)')


def soup(name, tris, mat):
    me = bpy.data.meshes.new(name); n = len(tris)
    me.vertices.add(n * 3); me.vertices.foreach_set('co', tris.reshape(-1))
    me.loops.add(n * 3); me.loops.foreach_set('vertex_index', np.arange(n * 3, dtype=np.int32))
    me.polygons.add(n); me.polygons.foreach_set('loop_start', np.arange(0, n * 3, 3, dtype=np.int32))
    me.update(calc_edges=True); me.validate(verbose=False); me.materials.append(mat)
    ob = bpy.data.objects.new(name, me); cship.objects.link(ob); return ob


hull_m = bpy.data.materials.new('W01_K01_neutral'); hull_m.use_nodes = True; hb = hull_m.node_tree.nodes['Principled BSDF']
hb.inputs['Base Color'].default_value = (0.34, 0.36, 0.39, 1); hb.inputs['Roughness'].default_value = 0.55; hb.inputs['Metallic'].default_value = 0.15
gm = bpy.data.materials.new('W01_K01_canopy_glass'); gm.use_nodes = True; nt = gm.node_tree; nt.nodes.clear()
o_ = nt.nodes.new('ShaderNodeOutputMaterial'); mix = nt.nodes.new('ShaderNodeMixShader'); tr = nt.nodes.new('ShaderNodeBsdfTransparent'); gl = nt.nodes.new('ShaderNodeBsdfGlossy')
gl.inputs['Roughness'].default_value = 0.04; mix.inputs['Fac'].default_value = 0.08
nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(gl.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], o_.inputs['Surface'])
ship = soup('K01_current_import', T[~isg], hull_m); glass = soup('K01_canopy_glass', T[isg], gm)
glass.parent = ship
REP['ship'] = {'triangles': int((~isg).sum()), 'glassTriangles': int(isg.sum())}
# ---------------------------------------------------------------- lights and camera
sun_d = bpy.data.lights.new('W01_SUN_primary_star', 'SUN'); sun_d.energy = math.pi; sun_d.color = tuple(np.array(STAR['colorLinear']) / max(STAR['colorLinear']))
sun = bpy.data.objects.new('W01_SUN_primary_star', sun_d); SC.collection.objects.link(sun)
ps_d = bpy.data.lights.new('W01_PLANETSHINE_agri_world', 'SUN'); ps_d.color = (0.62, 0.70, 0.62); ps_d.angle = math.radians(60)
pshine = bpy.data.objects.new('W01_PLANETSHINE_agri_world', ps_d); SC.collection.objects.link(pshine)
cab_d = bpy.data.lights.new('W01_CABIN_FILL_cpu_approx', 'POINT'); cab_d.energy = 6.0; cab_d.color = (0.85, 0.92, 1.0); cab_d.shadow_soft_size = 0.5
cab = bpy.data.objects.new('W01_CABIN_FILL_cpu_approx', cab_d); SC.collection.objects.link(cab)
cam_d = bpy.data.cameras.new('W01_CAM'); cam_d.sensor_fit = 'HORIZONTAL'; cam_d.clip_start = 0.05; cam_d.clip_end = 2.0e5
cam = bpy.data.objects.new('W01_CAM', cam_d); SC.collection.objects.link(cam); SC.camera = cam
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.film_transparent = True
SC.render.resolution_x, SC.render.resolution_y, SC.render.resolution_percentage = 1280, 720, 100
SC.view_settings.view_transform = 'Standard'; SC.view_settings.look = 'None'; SC.view_settings.exposure = 0.0
SC.cycles.use_denoising = True; SC.cycles.max_bounces = 4; SC.cycles.transparent_max_bounces = 8
SC.render.image_settings.file_format = 'OPEN_EXR'; SC.render.image_settings.color_depth = '16'; SC.render.image_settings.color_mode = 'RGBA'
w = bpy.data.worlds.new('W01_world_black'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.0; SC.world = w
AGRI = np.array(BOD['agri_world']['centerMetres']); RA = BOD['agri_world']['radiusMetres']


def place(shot_ship, camd, view):
    anchor = np.array(shot_ship['position'])
    for e, lid, lb in INST:
        m = station_matrix(lid, anchor); e.matrix_world = m @ Matrix.Translation(Vector(lb))
        far = bool(np.linalg.norm(np.array(LOC[lid]['frame']['origin']) - anchor) > 2.0e5)
        e.hide_render = far; e.hide_viewport = far
    f, r, u = (np.array(shot_ship[k]) for k in ('forward', 'right', 'up'))
    ship.matrix_world = m_from([C.to_blender(f), C.to_blender(-r), C.to_blender(u)], C.to_blender(np.zeros(3)))
    rot = np.array(camd['rotation']); eye = np.array(camd['position']) - anchor
    cam.matrix_world = m_from([C.to_blender(rot[0]), C.to_blender(rot[1]), C.to_blender(-rot[2])], C.to_blender(eye))
    cam_d.angle = math.radians(camd['fovHDeg'])
    sd = C.unit(S - anchor)                                                # sun lamps shine along their local -Z: +Z points at the source
    sun.rotation_mode = 'QUATERNION'; sun.rotation_quaternion = Vector(C.to_blender(sd)).to_track_quat('Z', 'Y')
    sun_d.angle = math.radians(C.angular_diameter_deg(STAR['radiusMetres'], np.linalg.norm(S - anchor)))
    pd = AGRI - anchor; dist = np.linalg.norm(pd); alpha = math.asin(min(1.0, RA / dist))
    lit = 0.5 * (1 + C.unit(S - AGRI) @ C.unit(anchor - AGRI))
    ps_d.energy = math.pi * 0.16 * lit * math.sin(alpha) ** 2
    pshine.rotation_mode = 'QUATERNION'; pshine.rotation_quaternion = Vector(C.to_blender(C.unit(pd))).to_track_quat('Z', 'Y')
    cab.hide_render = view != 'cockpit'; cab.location = Vector(C.to_blender(eye + 0.6 * u - 0.3 * f))
    return {'anchor': anchor.tolist(), 'sunAngleDeg': round(math.degrees(sun_d.angle), 4), 'planetShineW': round(ps_d.energy, 5), 'litFraction': round(float(lit), 4)}


def render(tag, shot_ship, camd, view, samples):
    info = place(shot_ship, camd, view); SC.cycles.samples = samples
    exr = os.path.join(OUT, tag + '.exr'); SC.render.filepath = exr; bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(exr); buf = np.empty(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(buf)
    arr = buf.reshape(im.size[1], im.size[0], 4)[::-1]; np.save(os.path.join(OUT, tag + '.npy'), arr.astype(np.float16))
    bpy.data.images.remove(im); os.remove(exr)
    REP['jobs'].append(dict(info, tag=tag, view=view, samples=samples, alphaCover=round(float((arr[..., 3] > 0.5).mean()), 4)))
    print('W01_NEAR', tag, REP['jobs'][-1]['alphaCover'], flush=True)


if MODE == 'build':
    s0 = SH['shots'][1]; place(s0['ship'], s0['camera'], s0['camera']['view'])
    for s in SH['shots']:                                                # one camera object per shot for editing (positions valid at that shot's anchor)
        c2 = bpy.data.objects.new('CAM_' + s['id'], cam_d.copy()); c2.data.angle = math.radians(s['camera']['fovHDeg']); SC.collection.objects.link(c2)
        c2['shotAnchorSystemMetres'] = json.dumps(s['ship']['position']); c2['note'] = 'valid only when the scene is placed at this shot anchor (w01_near.place)'
        rot = np.array(s['camera']['rotation']); eye = np.array(s['camera']['position']) - np.array(s['ship']['position'])
        c2.matrix_world = m_from([C.to_blender(rot[0]), C.to_blender(rot[1]), C.to_blender(-rot[2])], C.to_blender(eye))
    SC['w01_anchor_system_metres'] = json.dumps(s0['ship']['position']); SC['w01_axes'] = 'blender = (x, -z, y) of system metres minus the anchor (float64)'
    os.makedirs(os.path.join(WORK, 'blend'), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, 'blend', 'W01_system_near_scene.blend'), relative_remap=True)
elif MODE == 'shots':
    for s in SH['shots']:
        render(s['id'], s['ship'], s['camera'], s['camera']['view'], 32)
elif MODE == 'seq':
    fr = SH['sequence']['frames'][RANGE[0]:RANGE[1] + 1] if RANGE else SH['sequence']['frames']
    for f_ in fr:
        for view in ('cockpit', 'external'):
            render('SEQ_%s_%03d' % (view[:3], f_['frame']), f_['ship'], f_[view], view, 12)
os.makedirs(os.path.join(WORK, 'reports'), exist_ok=True)
json.dump(REP, open(os.path.join(WORK, 'reports', 'near-%s%s.json' % (MODE, '' if not RANGE else '-%d-%d' % RANGE)), 'w'), indent=1)
print('W01_NEAR_OK', MODE, len(REP['jobs']), flush=True)
