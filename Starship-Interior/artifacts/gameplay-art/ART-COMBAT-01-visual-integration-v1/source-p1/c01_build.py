# ART-COMBAT-01-P0 (Claude): Blender build of the editable integration preview scene. Frozen assets are imported read-only by path (stock
# FBX importer, scene in cm) and kept as hidden templates; each beat gets linked instances (shared mesh data) posed from data/scenario.json:
# the K-01 T2 turret (GP010-P1 LOD0 parts + the socket-fixed barrels, P0 joint chain), the GP007-P2 interceptor (LOD0, assembly frame, weapon
# doors / barrels posed from the P1 hinge data), the GP008 effect cards per shot (additive emission, one representative flipbook frame,
# rotated about their +X to face that shot's camera), the K-01 current-import reference (neutral grey, canopy panes as clear glass) and one
# camera per shot. Textures stay referenced in their frozen packages (relative paths after save). CPU only, no render.
# Usage: blender -b --factory-startup --python c01_build.py -- <source dir> <游戏 root> <work dir>
import bpy, sys, os, json, math
import numpy as np
from mathutils import Matrix, Vector
argv = sys.argv[sys.argv.index('--') + 1:]; SRC, ROOT, WORK = argv[:3]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import c01_common as C
GP10_SRC = os.path.join(ROOT, C.PKG['GP010-socket'], 'source'); sys.path.insert(1, GP10_SRC)
import k01d_design as D
bpy.context.preferences.filepaths.save_version = 0
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
for m in list(bpy.data.meshes):
    bpy.data.meshes.remove(m)
SC = bpy.context.scene; UN = SC.unit_settings; UN.system = 'METRIC'; UN.scale_length = 0.01; UN.length_unit = 'CENTIMETERS'
SCN = json.load(open(os.path.join(WORK, 'data', 'scenario.json'), encoding='utf-8')); BEATS = {b['id']: b for b in SCN['beats']}
CAMS = json.load(open(os.path.join(WORK, 'data', 'cameras.json'), encoding='utf-8'))['shots']
BIND = json.load(open(os.path.join(ROOT, C.PKG['GP010-P1'], 'data', 'material-binding.json'), encoding='utf-8'))
ASM7 = json.load(open(os.path.join(ROOT, C.PKG['GP007-P1'], 'assembly.json'), encoding='utf-8'))
EFF = json.load(open(os.path.join(ROOT, C.PKG['GP008-P1'], 'effects.json'), encoding='utf-8'))
M_ = np.diag([1.0, -1.0, 1.0])
REP = {'generator': 'c01_build.py', 'templates': {}, 'beats': {}, 'shots': {}}


def coll(name, parent=None, hide=False):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    p = parent or SC.collection
    if c.name not in p.children:
        p.children.link(c)
    c.hide_render = hide
    return c


def mat_B(R_ue, t_ue):
    """UE rotation / translation -> Blender (B frame) 4x4"""
    R = M_ @ np.asarray(R_ue) @ M_; t = M_ @ np.asarray(t_ue, float)
    m = Matrix.Identity(4)
    for i in range(3):
        for j in range(3):
            m[i][j] = R[i, j]
        m[i][3] = t[i]
    return m


def import_fbx(path, into):
    before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        into.objects.link(o)
    return new


def principled(name, base, metal, rough):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    if m.node_tree is None:
        m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (*base, 1.0); b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough
    return m


# ---------------------------------------------------------------- ship reference (current import, B frame)
cship = coll('K01_ship (current import reference, not exported)')
Z = np.load(os.path.join(WORK, 'data', 'ship-current-B.npz')); T = Z['tris'].astype(np.float32); names = [str(n) for n in Z['names']]; obj = Z['obj']
GLASS = {i for i, n in enumerate(names) if n.split(' ', 1)[-1] in ('CanopyStarboard', 'CanopyWindshield', 'CanopyPort')}
isg = np.array([o in GLASS for o in obj])


def soup(name, tris, mat):
    me = bpy.data.meshes.new(name); n = len(tris)
    me.vertices.add(n * 3); me.vertices.foreach_set('co', tris.reshape(-1))
    me.loops.add(n * 3); me.loops.foreach_set('vertex_index', np.arange(n * 3, dtype=np.int32))
    me.polygons.add(n); me.polygons.foreach_set('loop_start', np.arange(0, n * 3, 3, dtype=np.int32))
    me.update(calc_edges=True); me.validate(verbose=False); me.materials.append(mat)
    ob = bpy.data.objects.new(name, me); cship.objects.link(ob); return ob


ship = soup('K01_current_import', T[~isg], principled('K01_ship_neutral', (0.30, 0.33, 0.37), 0.0, 0.6))
gm = bpy.data.materials.new('K01_canopy_glass_preview'); gm.use_nodes = True; nt = gm.node_tree; nt.nodes.clear()
out = nt.nodes.new('ShaderNodeOutputMaterial'); mix = nt.nodes.new('ShaderNodeMixShader'); tr = nt.nodes.new('ShaderNodeBsdfTransparent'); gl = nt.nodes.new('ShaderNodeBsdfGlossy')
gl.inputs['Roughness'].default_value = 0.04; mix.inputs['Fac'].default_value = 0.10
nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(gl.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], out.inputs['Surface'])
glass = soup('K01_canopy_glass', T[isg], gm)
REP['ship'] = {'triangles': int((~isg).sum()), 'glassTriangles': int(isg.sum()), 'glassObjects': sorted(names[i] for i in GLASS)}

# ---------------------------------------------------------------- templates (hidden): GP010 turret parts, GP007 components
ctpl = coll('Templates (frozen imports, hidden)', hide=True)
TUR = {}
for pid, rel in (('base', C.PKG['GP010-P1'] + '/fbx/SM_K01Def_base_T2_LOD0.fbx'), ('yaw', C.PKG['GP010-P1'] + '/fbx/SM_K01Def_yaw_LOD0.fbx'),
                 ('arm', C.PKG['GP010-P1'] + '/fbx/SM_K01Def_arm_LOD0.fbx'), ('carrier', C.PKG['GP010-P1'] + '/fbx/SM_K01Def_carrier_LOD0.fbx'),
                 ('barrels', C.PKG['GP010-socket'] + '/fbx/SM_K01Def_barrels_LOD0.fbx')):
    new = import_fbx(os.path.join(ROOT, rel), ctpl); ms = [o for o in new if o.type == 'MESH']; assert len(ms) == 1, (rel, [o.name for o in new])
    TUR[pid] = ms[0]; REP['templates'][rel] = {'objects': [o.name for o in new], 'triangles': sum(len(p.vertices) - 2 for p in ms[0].data.polygons)}
for s in BIND['slots']:                                                  # K-01 MI candidates: flat CPU-sample parameters (bound by slot name)
    m = bpy.data.materials.get(s['slot'])
    if m:
        c = s['cpuSample']; principled(m.name, c['baseColor'], c['metallic'], c['roughness'])
GP7 = {}
for comp in ASM7['components']:
    rel = C.PKG['GP007-P2'] + '/fbx/SM_GP007_%s_LOD0.fbx' % comp
    new = import_fbx(os.path.join(ROOT, rel), ctpl); ms = [o for o in new if o.type == 'MESH']; assert len(ms) == 1, (rel, [o.name for o in new])
    GP7[comp] = ms[0]; REP['templates'][rel] = {'objects': [o.name for o in new], 'triangles': sum(len(p.vertices) - 2 for p in ms[0].data.polygons)}
TEX = {k: os.path.join(ROOT, C.PKG['GP007-P2'], 'textures', 'T_GP007_%s.png' % k) for k in ('BaseColor', 'Normal', 'ORM', 'EmissiveMask')}
for mname in ('M_GP007_Exterior', 'M_GP007_Recess', 'M_GP007_Exhaust'):     # P2 texture set: BaseColor sRGB, ORM (R AO, G rough, B metal), DirectX normal
    m = bpy.data.materials.get(mname)
    if m is None:
        continue
    if m.node_tree is None:
        m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear(); o_ = nt.nodes.new('ShaderNodeOutputMaterial'); b = nt.nodes.new('ShaderNodeBsdfPrincipled'); nt.links.new(b.outputs[0], o_.inputs['Surface'])
    def img(k, cs):
        n = nt.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(TEX[k], check_existing=True); n.image.colorspace_settings.name = cs; return n
    bc = img('BaseColor', 'sRGB'); nt.links.new(bc.outputs['Color'], b.inputs['Base Color'])
    orm = img('ORM', 'Non-Color'); sp = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(orm.outputs['Color'], sp.inputs['Color'])
    nt.links.new(sp.outputs['Green'], b.inputs['Roughness']); nt.links.new(sp.outputs['Blue'], b.inputs['Metallic'])
    nm = img('Normal', 'Non-Color'); sp2 = nt.nodes.new('ShaderNodeSeparateColor'); cb = nt.nodes.new('ShaderNodeCombineColor'); inv = nt.nodes.new('ShaderNodeMath')
    inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
    nt.links.new(nm.outputs['Color'], sp2.inputs['Color']); nt.links.new(sp2.outputs['Red'], cb.inputs['Red']); nt.links.new(sp2.outputs['Green'], inv.inputs[1])
    nt.links.new(inv.outputs[0], cb.inputs['Green']); nt.links.new(sp2.outputs['Blue'], cb.inputs['Blue'])   # DirectX -> OpenGL green
    nmap = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(cb.outputs['Color'], nmap.inputs['Color']); nt.links.new(nmap.outputs['Normal'], b.inputs['Normal'])

# ---------------------------------------------------------------- per beat: turret + interceptor instances
HINGE = ASM7['hinges']


def inst(tpl, name, c, world):
    ob = bpy.data.objects.new(name, tpl.data); c.objects.link(ob); ob.matrix_world = world @ tpl.matrix_world; return ob


O2 = Vector(np.array(C.T2_ORIGIN_UE) * [1, -1, 1])
for bid, b in BEATS.items():
    cb = coll('Beat_%s %s' % (bid, b['zh']), hide=True); J = b['turret']['joints']
    W = D.world(J); R = {}
    for pid in D.ORDER:                                                  # P0 joint chain in B (site frame) placed at the T2 origin
        Rb, tb = W[pid]; m = Matrix.Identity(4)
        for i in range(3):
            for j in range(3):
                m[i][j] = Rb[i, j]
            m[i][3] = tb[i] + O2[i]
        inst(TUR[pid], 'K01Def_T2_%s_%s' % (pid, bid), cb, m)
    tp = b['target']; Rt = C.rot_yaw_pitch(tp['yawDeg'], tp['pitchDeg']); root = mat_B(Rt, tp['positionUe'])
    for comp, tpl in GP7.items():
        pose = Matrix.Identity(4)
        if tp['weapons'] == 'deployed' and comp in HINGE:
            h = HINGE[comp]; hb = Vector(np.array(h['pointCm']) * [1, -1, 1])
            if h['type'] == 'revolute':                                  # door_l: +angle about +X in B, door_r: -angle (P1 hinge data)
                sign = 1.0 if comp.endswith('_l') else -1.0
                pose = Matrix.Translation(hb) @ Matrix.Rotation(math.radians(90.0 * sign), 4, 'X') @ Matrix.Translation(-hb)
            else:
                pose = Matrix.Translation(Vector((h['rangeCm'][1], 0.0, 0.0)))
        inst(tpl, 'GP007_%s_%s' % (comp, bid), cb, root @ pose)
    REP['beats'][bid] = {'turretJoints': J, 'targetUe': tp['positionUe'], 'weapons': tp['weapons']}

# ---------------------------------------------------------------- GP008 effect materials (additive emission, one frame each)
FXTEX = {k: os.path.join(ROOT, C.PKG['GP008-P1'], 'textures', 'standard', 'T_GP008_%s.png' % k) for k in ('muzzle', 'tracer', 'metal_hit', 'fault_spark', 'thrust')}
INTENSITY = {'muzzle': 6.0, 'tracer': 8.0, 'metal_hit': 5.0, 'fault_spark': 5.0, 'thrust': 3.0}       # preview values; runtime Intensity decides


def hexrgb(h):
    h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def fx_material(effect, side):
    name = 'FX_%s_%s' % (effect, side); m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    o_ = nt.nodes.new('ShaderNodeOutputMaterial'); add = nt.nodes.new('ShaderNodeAddShader'); tr = nt.nodes.new('ShaderNodeBsdfTransparent'); em = nt.nodes.new('ShaderNodeEmission')
    tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(FXTEX[effect], check_existing=True); tx.image.colorspace_settings.name = 'sRGB'
    tx.image.alpha_mode = 'STRAIGHT'; tx.extension = 'CLIP'; tx.interpolation = 'Linear'
    tint = nt.nodes.new('ShaderNodeMix'); tint.data_type = 'RGBA'; tint.blend_type = 'MULTIPLY'; tint.inputs['Factor'].default_value = 1.0
    tint.inputs[7].default_value = (*hexrgb(C.TINT[side]), 1.0)
    st = nt.nodes.new('ShaderNodeMath'); st.operation = 'MULTIPLY'; st.inputs[1].default_value = INTENSITY[effect]
    nt.links.new(tx.outputs['Color'], tint.inputs[6]); nt.links.new(tint.outputs[2], em.inputs['Color'])
    nt.links.new(tx.outputs['Alpha'], st.inputs[0]); nt.links.new(st.outputs[0], em.inputs['Strength'])
    nt.links.new(tr.outputs[0], add.inputs[0]); nt.links.new(em.outputs[0], add.inputs[1]); nt.links.new(add.outputs[0], o_.inputs['Surface'])
    m['k_effect'] = effect; m['k_side'] = side
    return m


def card(name, c, cd, cam_eye_b, eff):
    """a flat card in the plane that contains the effect +X and faces the camera (rotation about +X), pivot / size from effects.json"""
    e = eff[cd['effect']]; L = e['nominalLengthCm'] * cd.get('scale', 1.0); Wd = e['nominalWidthCm'] * cd.get('scale', 1.0); pu, pv = e['pivotNormalized']
    p = Vector(np.array(cd['positionUe']) * [1, -1, 1]); x = Vector(np.array(cd['xAxisUe']) * [1, -1, 1]).normalized()
    v = cam_eye_b - p; n = (v - x * v.dot(x)); n = n.normalized() if n.length > 1e-6 else Vector((0, 0, 1)); y = n.cross(x)
    us = (0.0, 1.0, 1.0, 0.0); vs = (0.0, 0.0, 1.0, 1.0); verts = [p + x * ((u - pu) * L) + y * ((vv - pv) * Wd) for u, vv in zip(us, vs)]
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(q) for q in verts], [], [(0, 1, 2, 3)]); me.update()
    uvl = me.uv_layers.new(name='UVMap'); fr = cd.get('frame'); cols = e.get('columns') or 1; rows = e.get('rows') or 1
    for i, lp in enumerate(me.loops):
        u, vv = us[lp.vertex_index], vs[lp.vertex_index]
        if fr is None:
            uvl.data[i].uv = (u, vv)
        else:
            cx, ry = fr % cols, fr // cols; uvl.data[i].uv = ((cx + u) / cols, 1.0 - (ry + 1 - vv) / rows)
    me.materials.append(fx_material(cd['effect'], cd['side'])); ob = bpy.data.objects.new(name, me); c.objects.link(ob)
    ob['k_effect'] = cd['effect']; ob['k_side'] = cd['side']; ob['k_event'] = json.dumps(cd.get('event')); return ob


EF = {e['id']: e for e in EFF['effects']} if isinstance(EFF.get('effects'), list) else EFF['effects']
ccam = coll('Cameras (one per shot)')
for sh in CAMS:
    if sh['eyeUe'] is None or sh.get('p1', {}).get('renderFrom'):      # P1: terminal (Shipping capture) / same render as another shot
        continue
    b = BEATS[sh['beat']]; cf = coll('FX_%s (shot cards, synthetic events)' % sh['id'], hide=True)
    eye = Vector(np.array(sh['eyeUe']) * [1, -1, 1]); look = Vector(np.array(sh['lookUe']) * [1, -1, 1])
    show = sh['hud']['world']; n = 0
    for cd in b['cards']:
        want = {'muzzle': 'GP008 muzzle', 'tracer': 'GP008 tracer', 'metal_hit': 'GP008 metal_hit'}[cd['effect']]
        own_ok = cd['side'] == 'own' and not sh.get('p1', {}).get('hold')   # G2 (synthetic): no new own cue in a hold (MAIN248 G1 / G2 holds)
        if own_ok or (cd['side'] != 'own' and want in show):             # IF-35 cues only when the UI-04 model presents them
            card('fx_%s_%02d_%s_%s' % (sh['id'], n, cd['effect'], cd['side']), cf, cd, eye, EF); n += 1
    if any(w.startswith('GP008 thrust') for w in show):
        for cd in b['thrustCards']:
            card('fx_%s_%02d_thrust_%s' % (sh['id'], n, cd['nozzle']), cf, cd, eye, EF); n += 1
    cam = bpy.data.objects.new('CAM_%s' % sh['id'], bpy.data.cameras.new('CAM_%s' % sh['id'])); ccam.objects.link(cam)
    cam.location = eye; cam.rotation_euler = (look - eye).to_track_quat('-Z', 'Y').to_euler()
    cam.data.sensor_fit = 'HORIZONTAL'; cam.data.sensor_width = 36.0; cam.data.lens = 18.0 / math.tan(math.radians(sh['fovHDeg']) / 2)
    cam.data.clip_start = 2.0 if sh['view'] == 'seated' else 10.0; cam.data.clip_end = 200000.0
    cam['k_shot'] = sh['id']; cam['k_beat'] = sh['beat']; cam['k_view'] = sh['view']
    REP['shots'][sh['id']] = {'cards': n, 'camera': cam.name}
world = SC.world or bpy.data.worlds.new('W'); SC.world = world; world.use_nodes = True
bg = world.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (0.012, 0.014, 0.018, 1); bg.inputs['Strength'].default_value = 1.0
clt = coll('Lights (P0 board lighting)')
for name, rot, energy, ang in (('Key', (50, 0, 140), 3.2, 4), ('Fill', (70, 0, 30), 0.8, 25), ('Rim', (60, 0, -95), 1.6, 6)):
    dl = bpy.data.lights.new(name, 'SUN'); dl.energy = energy; dl.angle = math.radians(ang)
    o = bpy.data.objects.new(name, dl); o.rotation_euler = [math.radians(a) for a in rot]; clt.objects.link(o)
cfl = coll('Lights_cockpit (preview fill, seated shots only)', hide=True)    # the runtime lights the crew view (WFLighting); a plain fill here
fl = bpy.data.lights.new('Cockpit_fill', 'POINT'); fl.energy = 2.0e5; fl.shadow_soft_size = 40.0; fl.color = (0.85, 0.9, 1.0)   # cm scene: power x 1e4
o = bpy.data.objects.new('Cockpit_fill', fl); o.location = (640.0, 0.0, 250.0); cfl.objects.link(o)
txt = bpy.data.texts.new('README_preview'); txt.write('ART-COMBAT-01-P0 integration preview (synthetic events). Beat_* collections hold the posed turret / '
                                                       'interceptor instances; FX_<shot> hold the effect cards of that shot; render one shot by showing Beat_<beat>, FX_<shot> '
                                                       'and CAM_<shot>. Frozen assets are referenced by path; nothing here is an engine asset.\n')
os.makedirs(os.path.join(WORK, 'blend'), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, 'blend', 'C01_encounter_preview.blend'), compress=True, relative_remap=True)
REP['images'] = sorted(bpy.path.abspath(i.filepath) for i in bpy.data.images if i.filepath)
REP['imagesRelative'] = sorted(i.filepath for i in bpy.data.images if i.filepath)
json.dump(REP, open(os.path.join(WORK, 'data', 'build-report.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('C01_BUILD_OK', {k: v['cards'] for k, v in REP['shots'].items()}, flush=True)
