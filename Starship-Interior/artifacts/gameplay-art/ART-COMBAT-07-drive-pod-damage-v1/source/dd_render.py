# ART-COMBAT-07 (Claude, MAIN330 · 推进舱外伤): the port drive pod's exterior damage on the frozen K-01 hull, from ART-FLIGHT-03's
# fp_render.py (plume, fan glow, cameras, exposure and C01 lighting kept byte-for-byte, so the undamaged frames equal its boost frames).
#   hit       ART-COMBAT-06's real hit (pod.json): UE (-1197.2, -471.81, 125.94) cm on the port fan face, normal (-1, 0, 0), 48.0 cm above the
#             exhaust axis. Socket proposal thrust_l_breach.
#   decal     a box decal projecting along UE +X (into the fan) - 96 x 96 cm, from 40 cm aft of the fan face to 4 cm into it - rendered the
#             way a deferred decal lands: the frozen hull's triangles inside the box get the decal texture by planar (y, z) projection,
#             0.08 cm aft. It lands on the fan face, the hub and the inner wall of the nozzle bell above the hit. The fan glow is a separate
#             emissive disc here (as in ART-COMBAT-06), so the decal is laid over it too - in Unreal a DBuffer decal cannot dim emissive, so
#             the glow material needs a breach mask (field gap). Texture set from dd_textures.py.
#   states    受击前 1 / 1; 隔离 0 (isolated) / 0 (starboard running, trimmed); 旁路限功 .694 / .694 (bypass, breach kept); 回港彻修 1 / 1
#             (hull restored: no decal) - ART-COMBAT-06 branch A (配平) and the ART-FLIGHT-03 trimmed frames.
#   cameras   ART-FLIGHT-03 chase and rear-side, AgX exposure 0, at 1280 x 720 (as ART-FLIGHT-03) and 1920 x 1080.
# ART-FLIGHT-03's breach disc never showed: its opacity ramp was black at both ends. This script draws the decal anew.
# Frozen sources are opened read-only; nothing is saved. Writes work/renders/<cam>-<state>-<720|1080>.png and work/data/damage.json.
# Usage: blender -b <frozen C01 blend> --python dd_render.py -- <C01 source dir> <GP010 source dir> <游戏 root> <work dir> [tests]
import bpy, sys, os, json, math
import numpy as np
from mathutils import Matrix, Vector
from bpy_extras.object_utils import world_to_camera_view
argv = sys.argv[sys.argv.index('--') + 1:]; C01SRC, GP10SRC, ROOT, WORK = argv[:4]; TESTS = 'tests' in argv[4:]
sys.path.insert(0, C01SRC); sys.path.insert(1, GP10SRC); sys.dont_write_bytecode = True
import c01_common as C
import k01d_design as D
SC = bpy.context.scene; B = lambda p: Vector(np.asarray(p, float) * [1, -1, 1])
GP8 = os.path.join(ROOT, C.PKG['GP008-P1']); EF = json.load(open(os.path.join(GP8, 'effects.json'), encoding='utf-8'))['effects']['thrust']
for c in bpy.data.collections:
    if c.name.startswith(('Beat_', 'FX_')): c.hide_render = True
NOZ = {'port': np.array([-1197.2, -470.0, 78.0]), 'stbd': np.array([-1197.2, 470.0, 78.0])}; EXH = np.array([-1.0, 0.0, 0.0])
FAN = {'rIn': 12.0, 'rOut': 54.0, 'aft': 0.3, 'rgb': (0.86, 0.94, 1.0), 'strength100': 3.0, 'idle': 0.15}
POD = json.load(open(os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'gameplay-art', 'ART-COMBAT-06-drive-repair-v1', 'staging-p0', 'data', 'pod.json'), encoding='utf-8'))
HIT = np.array(POD['hit']['pointUe']); NRM = np.array(POD['hit']['normalUe'])
DECAL = {'socket': 'thrust_l_breach', 'hitUe': HIT.tolist(), 'normalUe': NRM.tolist(), 'projectUe': (-NRM).tolist(), 'sizeCm': 96.0, 'aftCm': 40.0, 'intoCm': 4.0, 'liftCm': 0.08,
         'textures': ['T_K01_DriveBreach_BC.png', 'T_K01_DriveBreach_N.png', 'T_K01_DriveBreach_ORM.png']}
SCALE = 108.0 / 62.0; TINT = (0.72, 0.86, 1.0); I100 = 3.5; CELL = 5          # 3.5 keeps the full-thrust core below clipping under AgX at exposure 0
LIM = 0.6941955814313971
STATES = [('intact', '受击前', 1.0, 1.0, True, True, False), ('iso', '隔离', 0.0, 0.0, False, True, True), ('limited', '旁路限功', LIM, LIM, True, True, True),
          ('repaired', '回港彻修', 1.0, 1.0, True, True, False)]
CAMS = {'chase': {'eye': (-4300.0, 0.0, 560.0), 'look': (-1150.0, 0.0, 95.0), 'fov': 40.0, 'exposure': 0.0},
        'rearside': {'eye': (-3300.0, -2700.0, 640.0), 'look': (-1150.0, -60.0, 95.0), 'fov': 40.0, 'exposure': 0.0}}
SIZES = [(1280, 720), (1920, 1080)]
REP = {'generator': 'dd_render.py', 'base': 'ART-FLIGHT-03 fp_render.py', 'gp008': C.PKG['GP008-P1'], 'nozzles': {k: v.tolist() for k, v in NOZ.items()}, 'exhaustUe': EXH.tolist(),
       'scale': SCALE, 'tint': TINT, 'intensity100': I100, 'cell': CELL, 'fan': FAN, 'decal': DECAL, 'states': [s[:7] for s in STATES], 'cameras': CAMS, 'sizes': SIZES}
TEX = os.path.join(WORK, 'textures')


def coll(name):
    c = bpy.data.collections.new(name); SC.collection.children.link(c); return c


def mesh(name, V, F, c, mat, uvs=None):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(B(p)) for p in V], [], F); me.update()
    if uvs is not None:
        uv = me.uv_layers.new(name='UVMap')
        for i, lp in enumerate(me.loops): uv.data[i].uv = uvs[lp.vertex_index]
    me.materials.append(mat); ob = bpy.data.objects.new(name, me); c.objects.link(ob); return ob


def emission_mat(name, rgb, strength):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    o_ = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (*rgb, 1.0); em.inputs['Strength'].default_value = strength
    nt.links.new(em.outputs[0], o_.inputs['Surface']); return m


THRUST_IMG = bpy.data.images.load(os.path.join(GP8, EF['files']['standard'])); THRUST_IMG.alpha_mode = 'STRAIGHT'


def plume_mat(name, intensity):
    """GP008 additive: RGB x A x Tint x Intensity over a fully transparent surface"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
    o_ = nt.nodes.new('ShaderNodeOutputMaterial'); add = nt.nodes.new('ShaderNodeAddShader'); tr = nt.nodes.new('ShaderNodeBsdfTransparent'); em = nt.nodes.new('ShaderNodeEmission')
    tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = THRUST_IMG; tx.extension = 'CLIP'; tx.interpolation = 'Linear'
    mul = nt.nodes.new('ShaderNodeMixRGB'); mul.blend_type = 'MULTIPLY'; mul.inputs['Fac'].default_value = 1.0; mul.inputs['Color2'].default_value = (*TINT, 1.0)
    st = nt.nodes.new('ShaderNodeMath'); st.operation = 'MULTIPLY'; st.inputs[1].default_value = intensity
    L(tx.outputs['Color'], mul.inputs['Color1']); L(mul.outputs['Color'], em.inputs['Color']); L(tx.outputs['Alpha'], st.inputs[0]); L(st.outputs[0], em.inputs['Strength'])
    L(tr.outputs[0], add.inputs[0]); L(em.outputs[0], add.inputs[1]); L(add.outputs[0], o_.inputs['Surface']); m.blend_method = 'BLEND' if hasattr(m, 'blend_method') else None; return m


def cell_uv(u, v):
    cx, ry = CELL % 4, CELL // 4; return ((cx + u) / 4.0, 1.0 - (ry + 1.0 - v) / 4.0)


def sprite(name, p, d, eye, Lcm, Wcm, mat, c):
    pu, pv = EF['pivotNormalized']; x = d / np.linalg.norm(d); v = np.asarray(eye) - p; n = v - x * (v @ x); n /= np.linalg.norm(n); y = np.cross(n, x)
    V = [p + x * ((u - pu) * Lcm) + y * ((w - pv) * Wcm) for u, w in ((0, 0), (1, 0), (1, 1), (0, 1))]
    return mesh(name, V, [(0, 1, 2, 3)], c, mat, [cell_uv(u, 1 - w) for u, w in ((0, 0), (1, 0), (1, 1), (0, 1))])


def cone(name, p, d, Lf, Wf, mat, c):
    """GP008 cone rings (x 0..240 cm, radius 24..3) scaled; U = 0.09 + x / 300, V across the 0.47..0.53 band, moved into the atlas cell"""
    rx, rr = EF['optionalMesh']['ringsXCm'], EF['optionalMesh']['ringsRadiusCm']; segs = EF['optionalMesh']['segments']
    x = d / np.linalg.norm(d); a0 = np.array([0, 0, 1.0]); t1 = np.cross(x, a0); t1 /= np.linalg.norm(t1); t2 = np.cross(x, t1); V, UV, F = [], [], []
    for i, (xx, r) in enumerate(zip(rx, rr)):
        for j in range(segs + 1):
            ph = 2 * math.pi * j / segs; V.append(p + x * (xx * SCALE * Lf) + (t1 * math.cos(ph) + t2 * math.sin(ph)) * (r * SCALE * Wf))
            UV.append(cell_uv(0.09 + xx / 300.0, 0.47 + 0.06 * j / segs))
    for i in range(len(rx) - 1):
        for j in range(segs):
            a = i * (segs + 1) + j; F.append((a, a + 1, a + segs + 2, a + segs + 1))
    return mesh(name, V, F, c, mat, UV)


def disc_geom(centre):
    segs, rings = 96, 8; V, F = [], []
    for i in range(rings + 1):
        rr = FAN['rIn'] + (FAN['rOut'] - FAN['rIn']) * i / rings
        for j in range(segs): ph = 2 * math.pi * j / segs; V.append(centre + np.array([-FAN['aft'], rr * math.cos(ph), rr * math.sin(ph)]))
    for i in range(rings):
        for j in range(segs): F.append((i * segs + j, i * segs + (j + 1) % segs, (i + 1) * segs + (j + 1) % segs, (i + 1) * segs + j))
    return V, F


def fan_disc(name, centre, strength, c):
    V, F = disc_geom(centre); return mesh(name, V, F, c, emission_mat(name + '_m', FAN['rgb'], strength))


# ---------------------------------------------------------------- the box decal (projected along +X onto whatever lies in the box)
def decal_mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
    o_ = nt.nodes.new('ShaderNodeOutputMaterial'); bs = nt.nodes.new('ShaderNodeBsdfPrincipled'); uv = nt.nodes.new('ShaderNodeUVMap'); uv.uv_map = 'UVMap'
    def tex(f, srgb):
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(TEX, f), check_existing=True)
        t.image.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'; t.extension = 'CLIP'; t.interpolation = 'Linear'; L(uv.outputs['UV'], t.inputs['Vector']); return t
    bc, nm, orm = (tex(f, i == 0) for i, f in enumerate(DECAL['textures'])); bc.image.alpha_mode = 'STRAIGHT'
    L(bc.outputs['Color'], bs.inputs['Base Color']); L(bc.outputs['Alpha'], bs.inputs['Alpha'])
    so = nt.nodes.new('ShaderNodeSeparateColor'); L(orm.outputs['Color'], so.inputs['Color']); L(so.outputs['Green'], bs.inputs['Roughness']); L(so.outputs['Blue'], bs.inputs['Metallic'])
    sn = nt.nodes.new('ShaderNodeSeparateColor'); L(nm.outputs['Color'], sn.inputs['Color']); iv = nt.nodes.new('ShaderNodeMath'); iv.operation = 'SUBTRACT'; iv.inputs[0].default_value = 1.0
    L(sn.outputs['Green'], iv.inputs[1]); cn = nt.nodes.new('ShaderNodeCombineColor'); L(sn.outputs['Red'], cn.inputs['Red']); L(iv.outputs[0], cn.inputs['Green']); L(sn.outputs['Blue'], cn.inputs['Blue'])
    nn = nt.nodes.new('ShaderNodeNormalMap'); nn.space = 'TANGENT'; nn.uv_map = 'UVMap'; L(cn.outputs['Color'], nn.inputs['Color']); L(nn.outputs['Normal'], bs.inputs['Normal'])
    L(bs.outputs[0], o_.inputs['Surface']); return m


S_ = DECAL['sizeCm']; BOX = (HIT + [-DECAL['aftCm'], -S_ / 2, -S_ / 2], HIT + [DECAL['intoCm'], S_ / 2, S_ / 2])
ship = bpy.data.objects['K01_current_import']; _dg = bpy.context.evaluated_depsgraph_get(); _ev = ship.evaluated_get(_dg); _me = _ev.to_mesh(); _me.calc_loop_triangles()
HV = np.array([tuple(_ev.matrix_world @ v.co) for v in _me.vertices]) * [1, -1, 1]; HT = np.array([t.vertices[:] for t in _me.loop_triangles]); _ev.to_mesh_clear()
_tmin, _tmax = HV[HT].min(axis=1), HV[HT].max(axis=1); SEL = np.all(_tmax >= BOX[0], axis=1) & np.all(_tmin <= BOX[1], axis=1)
_idx = np.unique(HT[SEL]); _re = {int(v): i for i, v in enumerate(_idx)}; DV = HV[_idx]; DF = [tuple(_re[int(v)] for v in t) for t in HT[SEL]]
_n = np.cross(HV[HT[SEL]][:, 1] - HV[HT[SEL]][:, 0], HV[HT[SEL]][:, 2] - HV[HT[SEL]][:, 0]); _a = np.linalg.norm(_n, axis=1); _n = _n / np.maximum(_a, 1e-12)[:, None]
REP['decalTargets'] = {'triangles': int(SEL.sum()), 'xRangeUe': [float(DV[:, 0].min()), float(DV[:, 0].max())], 'boxUe': [BOX[0].tolist(), BOX[1].tolist()],
                       'facingAftTriangles': int((np.abs(_n[:, 0]) > 0.95).sum()), 'slantedTriangles': int((np.abs(_n[:, 0]) <= 0.95).sum())}
DMAT = None


def decal_mesh(name, V, F, c):
    global DMAT
    DMAT = DMAT or decal_mat('DD_breach_decal')
    V = np.asarray(V, float); uvs = [((p[1] - HIT[1]) / S_ + 0.5, (p[2] - HIT[2]) / S_ + 0.5) for p in V]
    return mesh(name, [p + [-DECAL['liftCm'], 0.0, 0.0] for p in V], F, c, DMAT, uvs)


# ---------------------------------------------------------------- clearances on the frozen hull
from mathutils.bvhtree import BVHTree
_bvh = BVHTree.FromPolygons([tuple(B(p)) for p in HV], [tuple(int(i) for i in t) for t in HT])
def _cast(a, d, maxd):
    h = _bvh.ray_cast(B(a), B(np.asarray(d, float) / np.linalg.norm(d)), maxd); return None if h[0] is None else h[3]
_exit = None
for dx in np.arange(-40.0, -60.0, -0.25):                                    # last depth aft of the fan where an upward ray from the axis meets the bell
    if _cast(NOZ['port'] + [dx, 0, 0], [0, 0, 1], 300.0) is not None: _exit = float(dx)
_hub = _cast(NOZ['port'] + [-300.0, 0, 0], [1, 0, 0], 600.0)
_tex = json.load(open(os.path.join(WORK, 'data', 'decal-texture.json'), encoding='utf-8'))
R_HIT = float(np.hypot(*(HIT[1:] - NOZ['port'][1:])))
REP['clearances'] = {'hitToExhaustAxisCm': R_HIT, 'fanRimRadiusCm': FAN['rOut'], 'holeRadiusCm': _tex['holeRadiusCm'], 'sootRadiusCm': _tex['sootRadiusCm'],
                     'holeInnerEdgeToAxisCm': R_HIT - _tex['holeRadiusCm']['max'], 'holeOuterEdgeRadiusCm': R_HIT + _tex['holeRadiusCm']['max'],
                     'holePastFanRimCm': R_HIT + _tex['holeRadiusCm']['max'] - FAN['rOut'], 'nozzleExitAftOfFanCm': -_exit if _exit is not None else None,
                     'decalBoxAftFaceToExitCm': (-_exit - DECAL['aftCm']) if _exit is not None else None, 'hubTipAftOfFanCm': 300.0 - _hub if _hub is not None else None,
                     'plumeRootRadiusCm': {'limited': 24.0 * SCALE * (0.8 + 0.2 * LIM), 'full': 24.0 * SCALE}, 'plumePivotAftOfFanCm': 1.5}
REP['clearances']['decalCentreOutsidePlumeRootCm'] = {k: R_HIT - v for k, v in REP['clearances']['plumeRootRadiusCm'].items()}
print('DD_DECAL', json.dumps(REP['decalTargets']), json.dumps(REP['clearances']), flush=True)


TPL = {pid: next(o for o in bpy.data.objects if o.name.startswith('SM_K01Def_%s' % pid) and o.type == 'MESH') for pid in D.ORDER}


def turret(c):
    J = D.stow_joints(0.0, (0.0, 0.0)); W = D.world(J); O2b = B(C.T2_ORIGIN_UE)
    for pid in D.ORDER:
        Rb, tb = W[pid]; m = Matrix.Identity(4)
        for i in range(3):
            for j in range(3): m[i][j] = Rb[i, j]
            m[i][3] = tb[i] + O2b[i]
        ob = bpy.data.objects.new('FP_T2_%s' % pid, TPL[pid].data); c.objects.link(ob); ob.matrix_world = m @ TPL[pid].matrix_world


base = coll('FP_base'); turret(base)
wld = SC.world or bpy.data.worlds.new('FP_world'); SC.world = wld; wld.use_nodes = True
wld.node_tree.nodes['Background'].inputs[0].default_value = (0.012, 0.014, 0.018, 1); wld.node_tree.nodes['Background'].inputs[1].default_value = 1.0
cam = bpy.data.objects.new('FP_cam', bpy.data.cameras.new('FP_cam')); SC.collection.objects.link(cam); SC.camera = cam; cam.data.clip_start = 10.0; cam.data.clip_end = 1.0e6
cam.data.sensor_fit = 'HORIZONTAL'; cam.data.sensor_width = 36.0
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.cycles.samples = 48; SC.cycles.use_denoising = True
SC.render.resolution_x, SC.render.resolution_y, SC.render.resolution_percentage = 1280, 720, 100; SC.render.film_transparent = False
SC.view_settings.view_transform = 'AgX'; SC.view_settings.look = 'None'; SC.render.image_settings.file_format = 'PNG'


def place(cd):
    e = Vector(B(cd['eye'])); cam.location = e; cam.rotation_euler = (B(cd['look']) - e).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = 18.0 / math.tan(math.radians(cd['fov']) / 2); SC.view_settings.exposure = cd['exposure']


def screen(p):
    v = world_to_camera_view(SC, cam, B(p)); return [v.x * SC.render.resolution_x, (1 - v.y) * SC.render.resolution_y, v.z]


REP['screens'] = {}
for cn, cd in CAMS.items():                                                  # 1280 x 720 pixels (x 1.5 for 1080p)
    place(cd); bpy.context.view_layer.update()
    REP['screens'][cn] = {side: {'pivot': screen(NOZ[side]), 'mid': screen(NOZ[side] + EXH * 200.0), 'tip': screen(NOZ[side] + EXH * 300.0 * SCALE)} for side in NOZ}
    REP['screens'][cn]['hit'] = screen(HIT); REP['screens'][cn]['portRimTop'] = screen(NOZ['port'] + [0, 0, FAN['rOut']]); REP['screens'][cn]['portRimBottom'] = screen(NOZ['port'] - [0, 0, FAN['rOut']])
    REP['screens'][cn]['holePx'] = abs(screen(HIT + [0, 0, 16.0])[1] - screen(HIT - [0, 0, 16.0])[1])
print('DD_TESTS', json.dumps(REP['screens']), flush=True)
os.makedirs(os.path.join(WORK, 'data'), exist_ok=True)
if TESTS:
    json.dump(REP, open(os.path.join(WORK, 'data', 'damage.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=float); sys.exit(0)
os.makedirs(os.path.join(WORK, 'renders'), exist_ok=True); REP['renders'] = []
for key, name, o_port, o_stbd, run_port, run_stbd, damaged in STATES:
    c = coll('FP_' + key)
    for c2 in bpy.data.collections:
        if c2.name.startswith('FP_') and c2.name not in ('FP_base', 'FP_' + key): c2.hide_render = True
    drawn = []
    for side, o, running in (('port', o_port, run_port), ('stbd', o_stbd, run_stbd)):
        glow = (FAN['idle'] + (1 - FAN['idle']) * o) if running else 0.0
        if glow > 0: fan_disc('FP_%s_fan_%s' % (key, side), NOZ[side], FAN['strength100'] * glow, c)
        drawn.append('%s fan %.2f' % (side, glow))
        if o > 0:
            Lf, Wf = 0.45 + 0.55 * o, 0.8 + 0.2 * o; mat = plume_mat('FP_%s_plume_%s_m' % (key, side), I100 * o); p = NOZ[side] + EXH * 1.5
            for cn, cd in CAMS.items():
                s = sprite('FP_%s_sprite_%s_%s' % (key, side, cn), p, EXH, cd['eye'], 300.0 * SCALE * Lf, 110.0 * SCALE * Wf, mat, c); s['cam'] = cn
            cone('FP_%s_cone_%s' % (key, side), p, EXH, Lf, Wf, mat, c); drawn.append('%s plume %.3f' % (side, o))
    if damaged:
        decal_mesh('FP_%s_decal_hull' % key, DV, DF, c); drawn.append('decal on hull (%d tris)' % len(DF))
        if run_port: dv, df = disc_geom(NOZ['port']); decal_mesh('FP_%s_decal_glow' % key, dv, df, c); drawn.append('decal over port glow')
    c.hide_render = False
    for cn, cd in CAMS.items():
        for ob in c.objects:
            if 'cam' in ob.keys(): ob.hide_render = ob['cam'] != cn          # each camera sees the billboard turned to it
        place(cd)
        for w, h in SIZES:
            SC.render.resolution_x, SC.render.resolution_y = w, h
            path = os.path.join(WORK, 'renders', '%s-%s-%d.png' % (cn, key, h)); SC.render.filepath = path; bpy.ops.render.render(write_still=True)
            REP['renders'].append({'camera': cn, 'state': key, 'name': name, 'size': [w, h], 'port': o_port, 'stbd': o_stbd, 'portRunning': run_port, 'stbdRunning': run_stbd,
                                   'damaged': damaged, 'drawn': drawn, 'file': os.path.basename(path)})
            print('DD_RENDER', cn, key, h, drawn, flush=True)
        SC.render.resolution_x, SC.render.resolution_y = SIZES[0]
json.dump(REP, open(os.path.join(WORK, 'data', 'damage.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=float)
print('DD_RENDER_OK', flush=True)
