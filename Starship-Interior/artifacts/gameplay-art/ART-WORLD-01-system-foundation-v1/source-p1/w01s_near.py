# ART-WORLD-01-P1 (Claude, MAIN257): Blender near layer of the Qinghe approach slice + its editable scene. Frozen assets are LINKED by path
# (read only) into a source collection in the agri_surface site frame (surface005: Blender metres, x right, y forward, z up, origin = port
# origin) and instanced through one empty placed at -ship (float64 subtraction first), so the camera / ship stay near the Blender origin
# even 399 km up:
#   005 pad (fix main159 blend) WITHOUT SM_AGP005_VistaGround / VistaHills (replaced by Qinghe per the 006C manifest);
#   006C far pack: collection AGP006C_TerrainComplete_36chunks (all 36 chunks) + its non-terrain LOD0 (viaducts, river, wind turbines);
#   006C near-r2: non-terrain LOD0 facilities; FLIGHT-01 buoys at the surface approach slots (+-40 m, 100 / 200 / 300 m back, 120 m up;
#   left amber at -x, right teal at +x for a ship flying +y); the K-01 current-import reference.
# Lights (CPU approximation): the sun from the MAIN257 star direction; light linking keeps two sun lamps apart - ground objects get the
# star colour x atmospheric transmittance at the port, the ship gets the transmittance at its own height; the world colour is the sky
# irradiance at the port (0 above the atmosphere). Each job renders beauty (RGBA, film transparent) and a depth pass (emission = camera ray
# length, 1 sample, glass hidden), both saved as numpy arrays for the compositor.
# Usage: blender -b --factory-startup --python w01s_near.py -- <source dir> <游戏 root> <work dir> <build | shots | probes | seq> [first last]
import bpy, sys, os, json, math
import numpy as np
from mathutils import Matrix, Vector
argv = sys.argv[sys.argv.index('--') + 1:]; SRC, ROOT, WORK, MODE = argv[:4]
RANGE = (int(argv[4]), int(argv[5])) if len(argv) > 5 else None
ONLY = set(argv[4].split(',')) if MODE == 'shots' and len(argv) == 5 else None          # optional subset of shot ids
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import w01_common as C, w01s_atmo as A
GA = os.path.join(ROOT, *C.GA.strip('/').split('/'))
PADB = os.path.join(GA, 'ART-GP-005-fix-main159', 'staging', 'source', 'ART-GP-005_port.blend')
FARB = os.path.join(GA, 'ART-GP-006C-qinghe', 'staging-far', 'source', 'ART-GP-006C_qinghe.blend')
NEARB = os.path.join(GA, 'ART-GP-006C-qinghe', 'staging-near-r2', 'source', 'ART-GP-006C_qinghe.blend')
BUOY = os.path.join(ROOT, *C.FLIGHT01.split('/'), 'fbx', 'SM_MK_NavBuoy_LOD0.fbx')
MARK = C.load_json(ROOT, C.FLIGHT01, 'markers.json'); ATM = C.load_json(ROOT, C.FLIGHT01, 'atmosphere.json')['bodies']['agri_world']
SH = json.load(open(os.path.join(WORK, 'data', 'slice-shots.json'), encoding='utf-8'))
K = C.load_json(ROOT, C.AC, 'ART-WORLD-01-system-layers-main257.json')
P0 = os.path.join(ROOT, C.GA + 'ART-WORLD-01-system-foundation-v1/staging-p0'); LAY = C.load_json(P0, 'data', 'system-layout.json')
LOC = {l['id']: l for l in LAY['baseline']['snapshot']['locations']}; FR_ = LOC['agri_surface']['frame']
O = np.array(FR_['origin']); RV, UV, BV = (np.array(FR_[k]) for k in ('right', 'up', 'back')); FV = -BV
STAR = np.array(K['fixedEpoch']['primaryStar']['centerMetres']); AGRI = np.array(next(b for b in LAY['proposed']['bodies'] if b['id'] == 'agri_world')['centerMetres'])
SUNCOL = np.array(K['fixedEpoch']['primaryStar']['colorLinear'])
ATMO = A.Atmo(ATM)
OUT = os.path.join(WORK, 'near'); os.makedirs(OUT, exist_ok=True); os.makedirs(os.path.join(WORK, 'reports'), exist_ok=True)
REP = {'generator': 'w01s_near.py', 'mode': MODE, 'linked': {}, 'jobs': []}
bpy.context.preferences.filepaths.save_version = 0
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
SC = bpy.context.scene; SC.unit_settings.system = 'METRIC'


def site(v):
    """system vector -> site axes (x right, y forward, z up)"""
    v = np.asarray(v, float); return np.array([v @ RV, v @ FV, v @ UV])


def coll(name, parent=None):
    c = bpy.data.collections.new(name); (parent or SC.collection).children.link(c); return c


src = coll('W01S sources (linked, instanced)'); site_src = bpy.data.collections.new('SITE_agri_surface (surface005)'); src.children.link(site_src)
ground_c = bpy.data.collections.new('GROUND (lit by the ground sun)'); site_src.children.link(ground_c)


def link(path, cname, pick=None, coll_name=None):
    with bpy.data.libraries.load(path, link=True) as (s, d):
        if coll_name:
            d.collections = [coll_name]
        else:
            d.objects = [n for n in s.objects if pick(n)]
    objs = list(d.collections[0].objects) if coll_name else [o for o in d.objects if o]
    for o in objs:
        if o.name not in ground_c.objects:
            ground_c.objects.link(o)
    REP['linked'][cname] = {'path': os.path.relpath(path, ROOT).replace('\\', '/'), 'sha256': C.sha(path), 'objects': len(objs),
                            'triangles': sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs if o.type == 'MESH')}
    return objs


PAD_KEEP = ('SM_AGP005_Floor', 'SM_AGP005_PadMarkings', 'SM_AGP005_CargoGuide', 'SM_AGP005_WalkGuide', 'SM_AGP005_Fence', 'SM_AGP005_ServiceDesk', 'SM_AGP005_VistaFarm')
link(PADB, 'pad_005_fix_without_VistaGround_VistaHills', pick=lambda n: n in PAD_KEEP)
link(FARB, 'qinghe_terrain_36chunks', coll_name='AGP006C_TerrainComplete_36chunks')
with bpy.data.libraries.load(FARB, link=True) as (s, d):
    d.collections = ['AGP006C_LOD0']
far_extra = [o for o in d.collections[0].objects if 'Terrain' not in o.name]
for o in far_extra:
    ground_c.objects.link(o)
REP['linked']['qinghe_far_nonterrain_LOD0'] = {'path': os.path.relpath(FARB, ROOT).replace('\\', '/'), 'sha256': C.sha(FARB), 'objects': len(far_extra)}
with bpy.data.libraries.load(NEARB, link=True) as (s, d):
    d.collections = ['AGP006C_LOD0']
near_fac = [o for o in d.collections[0].objects if 'Terrain' not in o.name]
for o in near_fac:
    ground_c.objects.link(o)
REP['linked']['qinghe_near_r2_facilities_LOD0'] = {'path': os.path.relpath(NEARB, ROOT).replace('\\', '/'), 'sha256': C.sha(NEARB), 'objects': len(near_fac)}


def buoy(side, rgb, x):
    before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=BUOY); new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        for u in list(o.users_collection):
            u.objects.unlink(o)
        if o.type == 'MESH':
            m = bpy.data.materials.new('W01S_buoy_%s_%s' % (side, o.name.rsplit('_', 1)[-1])); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; part = o.name.rsplit('_', 1)[-1]
            col = rgb if part in ('band', 'beacon') else (0.55, 0.55, 0.55) if part == 'reflectors' else (0.09, 0.095, 0.1)
            b.inputs['Base Color'].default_value = (*col, 1)
            if part == 'beacon':
                b.inputs['Emission Color'].default_value = (*rgb, 1); b.inputs['Emission Strength'].default_value = MARK['identification']['beaconEmissive']
            o.data.materials.clear(); o.data.materials.append(m)
    return new


bsrc = bpy.data.collections.new('SRC_buoy'); src.children.link(bsrc)
for side, rgb, x in (('left', MARK['identification']['portSideLinear'], -40.0), ('right', MARK['identification']['starboardSideLinear'], 40.0)):
    objs = buoy(side, rgb, x); c = bpy.data.collections.new('SRC_buoy_' + side); bsrc.children.link(c)
    for o in objs:
        c.objects.link(o)
    for i in (1, 2, 3):
        e = bpy.data.objects.new('buoy_%s_%d' % (side, i), None); e.instance_type = 'COLLECTION'; e.instance_collection = c; ground_c.objects.link(e)
        e.location = (x, -100.0 * i, 120.0)
REP['linked']['buoys_flight01'] = {'path': os.path.relpath(BUOY, ROOT).replace('\\', '/'), 'sha256': C.sha(BUOY), 'objects': 6}
bpy.context.view_layer.layer_collection.children[src.name].exclude = True
site_inst = bpy.data.objects.new('SITE_instance (placed at -ship)', None); site_inst.instance_type = 'COLLECTION'; site_inst.instance_collection = site_src
SC.collection.objects.link(site_inst)
# ---------------------------------------------------------------- K-01 (current import reference)
Z = np.load(os.path.join(WORK, 'data', 'ship-current-B.npz')); T = Z['tris'].astype(np.float32) / 100.0; names = [str(n) for n in Z['names']]; obj = Z['obj']
GLASS = {i for i, n in enumerate(names) if n.split(' ', 1)[-1] in ('CanopyStarboard', 'CanopyWindshield', 'CanopyPort')}; isg = np.array([o in GLASS for o in obj])
ship_c = coll('SHIP K-01 (current import reference)')


def soup(name, tris, mat):
    me = bpy.data.meshes.new(name); n = len(tris)
    me.vertices.add(n * 3); me.vertices.foreach_set('co', tris.reshape(-1)); me.loops.add(n * 3); me.loops.foreach_set('vertex_index', np.arange(n * 3, dtype=np.int32))
    me.polygons.add(n); me.polygons.foreach_set('loop_start', np.arange(0, n * 3, 3, dtype=np.int32)); me.update(calc_edges=True); me.validate(verbose=False); me.materials.append(mat)
    ob = bpy.data.objects.new(name, me); ship_c.objects.link(ob); return ob


hm = bpy.data.materials.new('W01S_K01_neutral'); hm.use_nodes = True; hb = hm.node_tree.nodes['Principled BSDF']
hb.inputs['Base Color'].default_value = (0.34, 0.36, 0.39, 1); hb.inputs['Roughness'].default_value = 0.55; hb.inputs['Metallic'].default_value = 0.15
gm = bpy.data.materials.new('W01S_K01_glass'); gm.use_nodes = True; nt = gm.node_tree; nt.nodes.clear()
o_ = nt.nodes.new('ShaderNodeOutputMaterial'); mx = nt.nodes.new('ShaderNodeMixShader'); tr = nt.nodes.new('ShaderNodeBsdfTransparent'); gl = nt.nodes.new('ShaderNodeBsdfGlossy')
gl.inputs['Roughness'].default_value = 0.04; mx.inputs['Fac'].default_value = 0.08
nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(gl.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], o_.inputs['Surface'])
ship = soup('K01_current_import', T[~isg], hm); glass = soup('K01_canopy_glass', T[isg], gm); glass.parent = ship
# ---------------------------------------------------------------- lights (two linked suns), world, camera, depth override
def sun(name, receivers):
    d = bpy.data.lights.new(name, 'SUN'); ob = bpy.data.objects.new(name, d); SC.collection.objects.link(ob)
    ob.light_linking.receiver_collection = receivers; return d, ob


sun_g, sun_g_ob = sun('W01S_SUN_ground (star x T at the port)', site_src)
sun_s, sun_s_ob = sun('W01S_SUN_ship (star x T at the ship)', ship_c)
cab_d = bpy.data.lights.new('W01S_CABIN_FILL_cpu_approx', 'POINT'); cab_d.energy = 6.0; cab_d.color = (0.85, 0.92, 1.0); cab_d.shadow_soft_size = 0.5
cab = bpy.data.objects.new('W01S_CABIN_FILL_cpu_approx', cab_d); SC.collection.objects.link(cab); cab.light_linking.receiver_collection = ship_c
cam_d = bpy.data.cameras.new('W01S_CAM'); cam_d.sensor_fit = 'HORIZONTAL'; cam_d.clip_start = 0.05; cam_d.clip_end = 6.5e5
cam = bpy.data.objects.new('W01S_CAM', cam_d); SC.collection.objects.link(cam); SC.camera = cam
w = bpy.data.worlds.new('W01S_world_sky_irradiance'); w.use_nodes = True; bg = w.node_tree.nodes['Background']; SC.world = w
dm = bpy.data.materials.new('W01S_DEPTH_ray_length'); dm.use_nodes = True; dn = dm.node_tree; dn.nodes.clear()
lp = dn.nodes.new('ShaderNodeLightPath'); em = dn.nodes.new('ShaderNodeEmission'); do = dn.nodes.new('ShaderNodeOutputMaterial')
dn.links.new(lp.outputs['Ray Length'], em.inputs['Strength']); em.inputs['Color'].default_value = (1, 1, 1, 1); dn.links.new(em.outputs[0], do.inputs['Surface'])
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.resolution_x, SC.render.resolution_y, SC.render.resolution_percentage = 1280, 720, 100
SC.view_settings.view_transform = 'Standard'; SC.view_settings.look = 'None'; SC.cycles.max_bounces = 4
SC.render.image_settings.file_format = 'OPEN_EXR'; SC.render.image_settings.color_depth = '32'; SC.render.image_settings.color_mode = 'RGBA'


def m_from(cols, loc):
    m = Matrix.Identity(4)
    for j in range(3):
        for i in range(3):
            m[i][j] = float(cols[j][i])
        m[j][3] = float(loc[j])
    return m


def sun_T(p_sys):
    x = (np.asarray(p_sys) - AGRI) / 1000.0; s = C.unit(STAR - np.asarray(p_sys)); return ATMO.sun_T(x[None], s)[0]


SKY_PORT = None


def sky_irradiance_port():
    """sky irradiance at the port: cosine-weighted average of the in-scattered sky radiance over the upper hemisphere (x pi)"""
    global SKY_PORT
    if SKY_PORT is None:
        cam_km = (O - AGRI) / 1000.0; up = C.unit(O - AGRI); s = C.unit(STAR - O); rng = np.random.default_rng(7); v = rng.normal(size=(1500, 3)); v /= np.linalg.norm(v, axis=1, keepdims=True)
        v = np.where((v @ up)[:, None] < 0, v - 2 * (v @ up)[:, None] * up, v)
        dist, L, TT, tend = ATMO.ap_lut(cam_km, v, s, nb=48); SKY_PORT = (L[:, -1] * (2 * (v @ up))[:, None]).mean(0)
    return SKY_PORT


def place(ps, camd, view):
    anchor_site = site(np.array(ps['position']) - O)
    site_inst.matrix_world = Matrix.Translation(Vector((-anchor_site).tolist()))
    f, r, u = (site(np.array(ps[k])) for k in ('forward', 'right', 'up'))
    ship.matrix_world = m_from([f, -r, u], (0, 0, 0))
    rot = np.array(camd['rotation']); eye = site(np.array(camd['position']) - np.array(ps['position']))
    cam.matrix_world = m_from([site(rot[0]), site(rot[1]), -site(rot[2])], eye); cam_d.angle = math.radians(camd['fovHDeg'])
    d = site(C.unit(STAR - O))
    for ob in (sun_g_ob, sun_s_ob):
        ob.rotation_mode = 'QUATERNION'; ob.rotation_quaternion = Vector(d.tolist()).to_track_quat('Z', 'Y')
    tg, ts = sun_T(O), sun_T(np.array(ps['position'])); ang = math.radians(C.angular_diameter_deg(431334000.0, np.linalg.norm(STAR - O)))
    for dd, tt in ((sun_g, tg), (sun_s, ts)):
        c = SUNCOL * tt; dd.energy = math.pi * float(max(c)); dd.color = tuple((c / max(max(c), 1e-9)).tolist()); dd.angle = ang
    alt = np.linalg.norm(np.array(ps['position']) - AGRI) - 6.0e6
    sky = sky_irradiance_port() if alt < 60000.0 else np.zeros(3)
    bg.inputs['Color'].default_value = (*(sky / max(float(sky.max()), 1e-9)).tolist(), 1); bg.inputs['Strength'].default_value = float(sky.max())
    cab.hide_render = view != 'cockpit'; cab.location = Vector((eye + 0.6 * u - 0.3 * f).tolist())
    return {'anchorSite': anchor_site.tolist(), 'sunTransmittancePort': tg.round(5).tolist(), 'sunTransmittanceShip': ts.round(5).tolist(), 'skyIrradiance': sky.round(5).tolist()}


def render(tag, ps, camd, view, samples):
    info = place(ps, camd, view)
    SC.render.film_transparent = True; SC.cycles.samples = samples; SC.cycles.use_denoising = True; SC.cycles.filter_width = 1.5
    bpy.context.view_layer.material_override = None; glass.hide_render = False
    exr = os.path.join(OUT, tag + '.exr'); SC.render.filepath = exr; bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(exr); buf = np.empty(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(buf)
    rgba = buf.reshape(im.size[1], im.size[0], 4)[::-1].copy(); bpy.data.images.remove(im); os.remove(exr)   # copy: buf is reused for the depth pass
    SC.cycles.samples = 1; SC.cycles.use_denoising = False; SC.cycles.filter_width = 0.01; bpy.context.view_layer.material_override = dm; glass.hide_render = True
    sv_bg = bg.inputs['Strength'].default_value; bg.inputs['Strength'].default_value = 0.0
    exr = os.path.join(OUT, tag + '_depth.exr'); SC.render.filepath = exr; bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(exr); im.pixels.foreach_get(buf); depth = buf.reshape(im.size[1], im.size[0], 4)[::-1][..., 0].copy(); bpy.data.images.remove(im); os.remove(exr)
    bg.inputs['Strength'].default_value = sv_bg; bpy.context.view_layer.material_override = None; glass.hide_render = False
    np.save(os.path.join(OUT, tag + '.npy'), rgba.astype(np.float16)); np.save(os.path.join(OUT, tag + '_depth.npy'), depth.astype(np.float32))
    REP['jobs'].append(dict(info, tag=tag, view=view, samples=samples, alphaCover=round(float((rgba[..., 3] > 0.5).mean()), 4),
                            depthRange=[round(float(depth[depth > 0].min()), 3) if (depth > 0).any() else None, round(float(depth.max()), 1)]))
    print('W01S_NEAR', tag, REP['jobs'][-1]['alphaCover'], REP['jobs'][-1]['depthRange'], flush=True)


if MODE == 'build':
    s0 = next(s for s in SH['shots'] if s['id'] == 'HND-ext'); place(s0['ship'], s0['camera'], 'external')
    for s in SH['shots']:
        c2 = bpy.data.objects.new('CAM_' + s['id'], cam_d.copy()); c2.data.angle = math.radians(s['camera']['fovHDeg']); SC.collection.objects.link(c2)
        rot = np.array(s['camera']['rotation']); eye = site(np.array(s['camera']['position']) - np.array(s['ship']['position']))
        c2.matrix_world = m_from([site(rot[0]), site(rot[1]), -site(rot[2])], eye); c2['note'] = 'valid when the site instance is placed at -ship of this shot (w01s_near.place)'
        c2['shipSitePosition'] = json.dumps(s['ship']['sitePosition'])
    SC['w01s_axes'] = 'agri_surface site metres (x right, y forward, z up); SITE_instance at -ship keeps the camera near the origin'
    os.makedirs(os.path.join(WORK, 'blend'), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, 'blend', 'W01S_qinghe_approach_scene.blend'), relative_remap=True)
elif MODE == 'shots':
    for s in SH['shots']:
        if ONLY is None or s['id'] in ONLY:
            render(s['id'], s['ship'], s['camera'], s['camera']['view'], 24)
elif MODE == 'probes':
    for s in SH['probes']:
        render(s['id'], s['ship'], s['camera'], 'external', 24)
elif MODE == 'seq':
    fr = SH['sequence']['frames'][RANGE[0]:RANGE[1] + 1] if RANGE else SH['sequence']['frames']
    for f_ in fr:
        for view in ('cockpit', 'external'):
            render('SEQ_%s_%03d' % (view[:3], f_['frame']), f_['ship'], f_[view], view, 10)
json.dump(REP, open(os.path.join(WORK, 'reports', 'near-%s%s.json' % (MODE, ('-%d-%d' % RANGE) if RANGE else ('-subset' if ONLY else ''))), 'w'), indent=1)
print('W01S_NEAR_OK', MODE, len(REP['jobs']), flush=True)
