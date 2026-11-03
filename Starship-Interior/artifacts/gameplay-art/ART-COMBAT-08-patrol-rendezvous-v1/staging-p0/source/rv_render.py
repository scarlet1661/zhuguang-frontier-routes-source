# ART-COMBAT-08 (Claude, MAIN331 · 巡逻接应区识别): the drill's rendezvous beacons seen from the seat and from a chase camera on the
# installed 推进舱抢修 run (rv_sim.py branch A: trim + dispatch, enters the zone at 47.72 s like Shipping 767e3c72 / f7840875).
#   zone      Field.Patrol (4600, 0, 0) m, PatrolRadius 38 m (WayfarerPursuit.cpp FPractice "patch"); the installed refuge pair sits at
#             Patrol + (0, -/+38, 0) m (WayfarerInterceptor317.inl, slots 4 / 5 as range/patrol/0/left|right), the lane pairs (slots 0..3)
#             are the gates at or behind the ship and never reach these frames.
#   beacon    the frozen ART-FLIGHT-01 buoy (SM_MK_NavBuoy_LOD0 / LOD1 FBX, 600 cm) and its far card (camera-facing 400 cm card of
#             T_MK_BeaconHalo, screen size clamp(400 / cm-per-px, min, 14) px); LOD by eye distance 400 / 1500 / 6000 m
#             (WayfarerFlightVisuals.cpp PlaceBuoys). Lamp and halo are Tint x Intensity; nothing here is a new mesh.
#   variants  A 现装  amber left / teal right, single 0.18 s flash per 1 s at the slot-4/5 phase (+0.75 s), base 1 / flash 6, far min 3 px;
#                     the drill clock stops at the result, so the lamps freeze in the phase they had.
#             B 节奏  same two buoys and colours; both lamps in step, 长亮短灭 (1.2 s period, dark the first 0.3 s), lit 6, far min 6 px;
#                     after the entry the lamps stay lit.
#             C 三灯  B's rhythm on three buoys, left / right / top at the zone radius (a triangle), white lamp and band.
#   moments   远处辨认 17.60 s (2.98 km), 接近边界 46.70 s (150 m, ~1 s before the edge), 进入接应 47.72 s (the Patrol result). Each still is taken where A shows its
#             common dark phase (82 % of the time) and B / C their common lit phase (75 %); the rhythm sheet shows the other phases.
#   cameras   seat   = ART-COMBAT-01 seated camera (eye (725, 0, 187) cm, level along the heading, 76 deg) - beacons only, for the
#                      seat capture's window (rv_compose.py); the hull is hidden because the eye is inside it.
#             chase  = candidate tail chase, eye 40 m behind and 11 m above the ship along the heading, 9 deg down, 64 deg (the drill's FOV).
#                      The installed drill camera (eye fixed at (-35, -32, 15.5) m, aimed at the ship) is checked against the Shipping
#                      captures in rv_compose.py; it looks 41 deg right of the zone.
#             calib  = the installed drill camera at the arrival, for the buoy brightness check against patch-arrival.png.
#   ship      K-01 hull, stowed GP010 turret, twin plumes and fan glow as ART-COMBAT-07 dd_render.py (O = Order x min(port, starboard) when
#             trimmed; the result stops the drive: Order 0, fan idle), and ART-COMBAT-07's breach decal on the port fan in every frame.
# Frozen sources are opened read-only; nothing is saved. Writes work/renders/<cam>-<moment>-<variant>-<720|1080>.png and work/data/beacons.json.
# Usage: blender -b <frozen C01 blend> --python rv_render.py -- <C01 source dir> <GP010 source dir> <游戏 root> <work dir> [all|resume|tests|calib|extras]
import bpy, sys, os, json, math
import numpy as np
from mathutils import Matrix, Vector
from bpy_extras.object_utils import world_to_camera_view
argv = sys.argv[sys.argv.index('--') + 1:]; C01SRC, GP10SRC, ROOT, WORK = argv[:4]; MODE = argv[4] if len(argv) > 4 else 'all'
sys.path.insert(0, C01SRC); sys.path.insert(1, GP10SRC); sys.dont_write_bytecode = True
import c01_common as C
import k01d_design as D
SC = bpy.context.scene; B = lambda p: Vector(np.asarray(p, float) * [1, -1, 1])
GA = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'gameplay-art')
GP8 = os.path.join(ROOT, C.PKG['GP008-P1']); EF = json.load(open(os.path.join(GP8, 'effects.json'), encoding='utf-8'))['effects']['thrust']
FL1 = os.path.join(GA, 'ART-FLIGHT-01-flight-visuals-v1', 'staging-p1'); C07 = os.path.join(GA, 'ART-COMBAT-07-drive-pod-damage-v1', 'staging-p0')
for c in bpy.data.collections:
    if c.name.startswith(('Beat_', 'FX_')): c.hide_render = True
SIM = json.load(open(os.path.join(WORK, 'data', 'sim.json'), encoding='utf-8')); GATE = np.array(SIM['gate']['centre']); GATE_R = SIM['gate']['radius']
SAMPLES = SIM['samples']['A']

# ---------------------------------------------------------------- beacons
AMBER, TEAL, WHITE = (1.0, 0.62, 0.18), (0.25, 0.85, 0.8), (1.0, 1.0, 1.0)
VARIANTS = {'A': {'name': '现装', 'lamps': [('left', (0, -1, 0), AMBER), ('right', (0, 1, 0), TEAL)], 'rhythm': 'installed', 'farMinPx': 3},
            'B': {'name': '节奏', 'lamps': [('left', (0, -1, 0), AMBER), ('right', (0, 1, 0), TEAL)], 'rhythm': 'occulting', 'farMinPx': 6},
            'C': {'name': '三灯', 'lamps': [('left', (0, -1, 0), WHITE), ('right', (0, 1, 0), WHITE), ('top', (0, 0, 1), WHITE)], 'rhythm': 'occulting', 'farMinPx': 6}}
RHYTHM = {'installed': {'periodS': 1.0, 'onS': 0.18, 'phaseS': 0.75, 'lit': 6.0, 'base': 1.0, 'source': 'PlaceBuoys: T = fmod(Clock + Gate x .25, 1), Gate = slot / 2 + 1 = 3'},
          'occulting': {'periodS': 1.2, 'darkS': 0.3, 'phaseS': 0.0, 'lit': 6.0, 'dark': 0.0, 'entered': 'steady 6'}}
LOD = {'lod0MaxM': 400.0, 'lod1MaxM': 1500.0, 'farMaxM': 6000.0, 'fadeStartM': 5000.0, 'farMaxPx': 14.0, 'cardCm': 400.0}
K_LAMP, K_FAR, K_BAND = 3.0, 3.0, 0.5                      # emission per unit Intensity (Cycles, AgX, exposure 0); set from the calib render
#   calib (installed camera, arrival, base intensity 1) against patch-arrival.png: lamp sRGB 173 / 219 / 218 in Unreal, 166 / 190 / 189 at
#   K 2.4; the band reads saturated teal (75 / 147 / 154) in Unreal, so it carries Tint x Intensity x 0.5; body and panels darker than C01 grey.
MOMENTS = [('far', '远处辨认', 17.60), ('near', '接近边界', 46.70), ('enter', '进入接应', 47.72)]


def intensity(var, t, entered):
    R = RHYTHM[VARIANTS[var]['rhythm']]
    if VARIANTS[var]['rhythm'] == 'installed':
        T = math.fmod(t + R['phaseS'] + 1000.0, 1.0); return R['lit'] if T < R['onS'] else R['base']
    if entered: return R['lit']
    return R['dark'] if math.fmod(t + R['phaseS'], R['periodS']) < R['darkS'] else R['lit']


def sample(t):
    return min(SAMPLES, key=lambda s: abs(s['t'] - t))


def rotm(yaw, pitch=0.0):
    cy, sy, cp, sp = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)), math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
    return np.array([[cy, -sy, 0], [sy, cy, 0], [0, 0, 1.0]]) @ np.array([[cp, 0, -sp], [0, 1.0, 0], [sp, 0, cp]])


# ---------------------------------------------------------------- cameras (UE cm, ship-local)
P9 = math.radians(9.0)
CAMS = {'seat': dict(C.cam_seated()), 'chase': {'view': 'chase', 'eyeUe': [-4000.0, 0.0, 1100.0], 'lookUe': [-4000.0 + 1000 * math.cos(P9), 0.0, 1100.0 - 1000 * math.sin(P9)],
                                                'fovHDeg': 64.0, 'roll': 0.0}}
INSTALLED = {'eyeInertialCm': [-3500.0, -3200.0, 1550.0], 'focusInertialCm': [180.0, 0.0, 120.0], 'fovHDeg': 64.0}
SIZES = [(1280, 720), (1920, 1080)]

# ---------------------------------------------------------------- ship (ART-COMBAT-07 dd_render.py)
NOZ = {'port': np.array([-1197.2, -470.0, 78.0]), 'stbd': np.array([-1197.2, 470.0, 78.0])}; EXH = np.array([-1.0, 0.0, 0.0])
FAN = {'rIn': 12.0, 'rOut': 54.0, 'aft': 0.3, 'rgb': (0.86, 0.94, 1.0), 'strength100': 3.0, 'idle': 0.15}
POD = json.load(open(os.path.join(GA, 'ART-COMBAT-06-drive-repair-v1', 'staging-p0', 'data', 'pod.json'), encoding='utf-8'))
HIT = np.array(POD['hit']['pointUe']); NRM = np.array(POD['hit']['normalUe'])
DECAL = {'sizeCm': 96.0, 'aftCm': 40.0, 'intoCm': 4.0, 'liftCm': 0.08, 'textures': ['T_K01_DriveBreach_BC.png', 'T_K01_DriveBreach_N.png', 'T_K01_DriveBreach_ORM.png']}
SCALE = 108.0 / 62.0; TINT = (0.72, 0.86, 1.0); I100 = 3.5; CELL = 5
TEX = os.path.join(C07, 'textures')
REP = {'generator': 'rv_render.py', 'gate': {'centre': GATE.tolist(), 'radius': GATE_R}, 'variants': VARIANTS, 'rhythm': RHYTHM, 'lod': LOD,
       'kLamp': K_LAMP, 'kFar': K_FAR, 'cameras': CAMS, 'installedCamera': INSTALLED, 'sizes': SIZES, 'buoyFbx': 'ART-FLIGHT-01 staging-p1/fbx', 'frames': {}}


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


def surface_mat(name, rgb, rough, metal, emit_rgb=None, emit=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; bs = m.node_tree.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value = (*rgb, 1.0); bs.inputs['Roughness'].default_value = rough; bs.inputs['Metallic'].default_value = metal
    if emit > 0: bs.inputs['Emission Color'].default_value = (*(emit_rgb or rgb), 1.0); bs.inputs['Emission Strength'].default_value = emit
    return m


THRUST_IMG = bpy.data.images.load(os.path.join(GP8, EF['files']['standard'])); THRUST_IMG.alpha_mode = 'STRAIGHT'
HALO_IMG = bpy.data.images.load(os.path.join(FL1, 'textures', 'T_MK_BeaconHalo.png')); HALO_IMG.colorspace_settings.name = 'Non-Color'


def additive_mat(name, img, rgb, strength, alpha_from=True):
    """additive card: texture mask x rgb x strength over a fully transparent surface (GP008 plume / M_MK_FarSprite)"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
    o_ = nt.nodes.new('ShaderNodeOutputMaterial'); add = nt.nodes.new('ShaderNodeAddShader'); tr = nt.nodes.new('ShaderNodeBsdfTransparent'); em = nt.nodes.new('ShaderNodeEmission')
    tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = img; tx.extension = 'CLIP'; tx.interpolation = 'Linear'
    mul = nt.nodes.new('ShaderNodeMixRGB'); mul.blend_type = 'MULTIPLY'; mul.inputs['Fac'].default_value = 1.0; mul.inputs['Color2'].default_value = (*rgb, 1.0)
    st = nt.nodes.new('ShaderNodeMath'); st.operation = 'MULTIPLY'; st.inputs[1].default_value = strength
    L(tx.outputs['Color'], mul.inputs['Color1']); L(mul.outputs['Color'], em.inputs['Color'])
    L(tx.outputs['Alpha' if alpha_from else 'Color'], st.inputs[0]); L(st.outputs[0], em.inputs['Strength'])
    L(tr.outputs[0], add.inputs[0]); L(em.outputs[0], add.inputs[1]); L(add.outputs[0], o_.inputs['Surface']); return m


def cell_uv(u, v):
    cx, ry = CELL % 4, CELL // 4; return ((cx + u) / 4.0, 1.0 - (ry + 1.0 - v) / 4.0)


def sprite(name, p, d, eye, Lcm, Wcm, mat, c):
    pu, pv = EF['pivotNormalized']; x = d / np.linalg.norm(d); v = np.asarray(eye) - p; n = v - x * (v @ x); n /= np.linalg.norm(n); y = np.cross(n, x)
    V = [p + x * ((u - pu) * Lcm) + y * ((w - pv) * Wcm) for u, w in ((0, 0), (1, 0), (1, 1), (0, 1))]
    return mesh(name, V, [(0, 1, 2, 3)], c, mat, [cell_uv(u, 1 - w) for u, w in ((0, 0), (1, 0), (1, 1), (0, 1))])


def cone(name, p, d, Lf, Wf, mat, c):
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
DMAT = None


def decal_mesh(name, V, F, c):
    global DMAT
    DMAT = DMAT or decal_mat('RV_breach_decal')
    V = np.asarray(V, float); uvs = [((p[1] - HIT[1]) / S_ + 0.5, (p[2] - HIT[2]) / S_ + 0.5) for p in V]
    return mesh(name, [p + [-DECAL['liftCm'], 0.0, 0.0] for p in V], F, c, DMAT, uvs)


TPL = {pid: next(o for o in bpy.data.objects if o.name.startswith('SM_K01Def_%s' % pid) and o.type == 'MESH') for pid in D.ORDER}


def turret(c):
    J = D.stow_joints(0.0, (0.0, 0.0)); W = D.world(J); O2b = B(C.T2_ORIGIN_UE)
    for pid in D.ORDER:
        Rb, tb = W[pid]; m = Matrix.Identity(4)
        for i in range(3):
            for j in range(3): m[i][j] = Rb[i, j]
            m[i][3] = tb[i] + O2b[i]
        ob = bpy.data.objects.new('RV_T2_%s' % pid, TPL[pid].data); c.objects.link(ob); ob.matrix_world = m @ TPL[pid].matrix_world


# ---------------------------------------------------------------- buoy meshes (FBX as delivered), sized to the 600 cm spec
def import_buoy(lod):
    """FBX parts in the buoy's own frame (origin = buoy centre, +Z = axis), scaled to cm by the 55 cm core radius"""
    before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=os.path.join(FL1, 'fbx', 'SM_MK_NavBuoy_%s.fbx' % lod)); new = [o for o in bpy.data.objects if o not in before]
    parts = [o for o in new if o.type == 'MESH']; roots = [o for o in new if o.type == 'EMPTY' and o.parent is None]; bpy.context.view_layer.update()
    inv = roots[0].matrix_world.inverted() if roots else Matrix.Identity(4)
    core = next(o for o in parts if o.name.split('.')[0].endswith('_core')); Pc = np.array([tuple(inv @ core.matrix_world @ v.co) for v in core.data.vertices])
    k = 55.0 / float(np.hypot(Pc[:, 0], Pc[:, 1]).max()); out = []
    for o in parts:
        me = o.data.copy(); me.transform(inv @ o.matrix_world); me.transform(Matrix.Scale(k, 4)); me.update()
        slot = (o.material_slots[0].material.name.split('.')[0] if o.material_slots and o.material_slots[0].material else 'M_MK_Body')
        out.append((o.name.split('.')[0].replace('SM_MK_NavBuoy_%s_' % lod, ''), me, slot))
    P = np.array([tuple(v.co) for _, me, _ in out for v in me.vertices])
    for o in new: bpy.data.objects.remove(o, do_unlink=True)
    return out, {'scaleToCm': k, 'zRangeCm': [float(P[:, 2].min()), float(P[:, 2].max())], 'radiusCm': float(np.hypot(P[:, 0], P[:, 1]).max()),
                 'triangles': int(sum(sum(len(p.vertices) - 2 for p in me.polygons) for _, me, _ in out)), 'parts': [(n, s) for n, _, s in out]}


BUOY = {}
for lod in ('LOD0', 'LOD1'):
    BUOY[lod], REP.setdefault('buoyImport', {})[lod] = import_buoy(lod)
MATS = {}


def buoy_mats(rgb, inten):
    key = (tuple(rgb), round(inten, 3))
    if key not in MATS:
        MATS[key] = {'M_MK_Body': surface_mat('RV_body', (0.07, 0.08, 0.09), 0.6, 0.3), 'M_MK_Band': surface_mat('RV_band', tuple(rgb), 0.5, 0.0, rgb, K_BAND * inten),
                     'M_MK_Reflector': surface_mat('RV_refl', (0.36, 0.39, 0.43), 0.35, 0.5), 'M_MK_Emissive': emission_mat('RV_lamp', tuple(rgb), K_LAMP * inten)}
    return MATS[key]


def place_buoy(name, lod, pos_ue, rgb, inten, c):
    mats = buoy_mats(rgb, inten)
    for part, me, slot in BUOY[lod]:
        m2 = me.copy(); m2.materials.clear(); m2.materials.append(mats.get(slot, mats['M_MK_Body']))
        ob = bpy.data.objects.new('%s_%s' % (name, part), m2); c.objects.link(ob); ob.location = B(pos_ue)


def far_card(name, pos_ue, eye_ue, size_cm, rgb, inten, c):
    d = np.asarray(eye_ue, float) - pos_ue; d /= np.linalg.norm(d); up = np.array([0, 0, 1.0]); r = np.cross(up, d); r /= np.linalg.norm(r); u = np.cross(d, r); h = size_cm / 2
    V = [pos_ue + (-r - u) * h, pos_ue + (r - u) * h, pos_ue + (r + u) * h, pos_ue + (-r + u) * h]
    return mesh(name, V, [(0, 1, 2, 3)], c, additive_mat(name + '_m', HALO_IMG, rgb, K_FAR * inten, alpha_from=False), [(0, 0), (1, 0), (1, 1), (0, 1)])


# ---------------------------------------------------------------- scene
base = coll('RV_base'); turret(base)
wld = SC.world or bpy.data.worlds.new('RV_world'); SC.world = wld; wld.use_nodes = True
wld.node_tree.nodes['Background'].inputs[0].default_value = (0.012, 0.014, 0.018, 1); wld.node_tree.nodes['Background'].inputs[1].default_value = 1.0
cam = bpy.data.objects.new('RV_cam', bpy.data.cameras.new('RV_cam')); SC.collection.objects.link(cam); SC.camera = cam; cam.data.clip_start = 10.0; cam.data.clip_end = 1.0e6
cam.data.sensor_fit = 'HORIZONTAL'; cam.data.sensor_width = 36.0
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.cycles.samples = 48; SC.cycles.use_denoising = True
SC.render.resolution_x, SC.render.resolution_y, SC.render.resolution_percentage = 1280, 720, 100; SC.render.film_transparent = True
SC.view_settings.view_transform = 'AgX'; SC.view_settings.look = 'None'; SC.view_settings.exposure = 0.0; SC.render.image_settings.file_format = 'PNG'
SC.render.image_settings.color_mode = 'RGBA'
SHIP_OBJS = [o for o in bpy.data.objects if o.type == 'MESH']             # everything of the C01 scene (the seat eye sits inside the hull)


def place(cd):
    e = Vector(B(cd['eyeUe'])); cam.location = e; cam.rotation_euler = (B(cd['lookUe']) - e).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = 18.0 / math.tan(math.radians(cd['fovHDeg']) / 2)


def screen(p):
    v = world_to_camera_view(SC, cam, B(p)); return [v.x * SC.render.resolution_x, (1 - v.y) * SC.render.resolution_y, v.z]


def lod_of(dist_m):
    return 'LOD0' if dist_m <= LOD['lod0MaxM'] else 'LOD1' if dist_m <= LOD['lod1MaxM'] else 'far' if dist_m <= LOD['farMaxM'] else None


def ship_layer(key, o_port, o_stbd, eye, c):
    """fan glow + plumes (ART-COMBAT-07) at the drill's actual outputs; the breach decal stays (damaged since 6.28 s)"""
    drawn = []
    for side, o in (('port', o_port), ('stbd', o_stbd)):
        glow = FAN['idle'] + (1 - FAN['idle']) * o
        mesh('RV_%s_fan_%s' % (key, side), *disc_geom(NOZ[side]), c, emission_mat('RV_%s_fan_%s_m' % (key, side), FAN['rgb'], FAN['strength100'] * glow)); drawn.append('%s fan %.3f' % (side, glow))
        if o > 1e-4:
            Lf, Wf = 0.45 + 0.55 * o, 0.8 + 0.2 * o; mat = additive_mat('RV_%s_plume_%s_m' % (key, side), THRUST_IMG, TINT, I100 * o); p = NOZ[side] + EXH * 1.5
            sprite('RV_%s_sprite_%s' % (key, side), p, EXH, eye, 300.0 * SCALE * Lf, 110.0 * SCALE * Wf, mat, c); cone('RV_%s_cone_%s' % (key, side), p, EXH, Lf, Wf, mat, c)
            drawn.append('%s plume %.3f' % (side, o))
    decal_mesh('RV_%s_decal_hull' % key, DV, DF, c); dv, df = disc_geom(NOZ['port']); decal_mesh('RV_%s_decal_glow' % key, dv, df, c); drawn.append('breach decal')
    return drawn


def frame_state(t, key):
    s = sample(t); entered = s['result'] == 'Patrol'; R = rotm(s['yaw'], s['pitch']); order = 0.0 if s['result'] != 'Pursuing' else 1.0
    o = order * (min(s['port'], s['stbd']) if s['balanced'] else 1.0)
    o_port = o if s['balanced'] else order * s['port']; o_stbd = o if s['balanced'] else order * s['stbd']
    return s, entered, R, o_port, o_stbd


def lamps_for(var, s, R, entered, t):
    out = []
    for side, off, rgb in VARIANTS[var]['lamps']:
        world = GATE + np.array(off, float) * GATE_R; local = R.T @ (world - np.array(s['hp'])) * 100.0
        out.append({'side': side, 'id': 'range/patrol/0/%s' % side, 'worldM': world.tolist(), 'shipLocalCm': local.tolist(), 'rgb': rgb, 'intensity': intensity(var, t, entered)})
    return out


def build_beacons(name, var, lamps, cd, size, c):
    """LOD per eye distance, far card at its clamped screen size for this camera and resolution"""
    info = []
    for L in lamps:
        p = np.array(L['shipLocalCm']); dist = float(np.linalg.norm(p - cd['eyeUe'])) / 100.0; lod = lod_of(dist); px = None
        fade = 1.0 if dist <= LOD['fadeStartM'] else max(0.0, (LOD['farMaxM'] - dist) / (LOD['farMaxM'] - LOD['fadeStartM'])); inten = L['intensity'] * fade
        if lod in ('LOD0', 'LOD1'): place_buoy('%s_%s' % (name, L['side']), lod, p, L['rgb'], inten, c)
        elif lod == 'far':
            wpp = 2.0 * dist * 100.0 * math.tan(math.radians(cd['fovHDeg']) / 2) / size[0]; px = min(max(LOD['cardCm'] / wpp, VARIANTS[var]['farMinPx']), LOD['farMaxPx'])
            if inten > 0: far_card('%s_%s_far' % (name, L['side']), p, cd['eyeUe'], px * wpp, L['rgb'], inten, c)
        info.append({**L, 'eyeDistM': dist, 'lod': lod, 'farPx': px, 'shownIntensity': inten})
    return info


ORIG_HIDE = {o.name: o.hide_render for o in SHIP_OBJS}


def set_ship_visible(on):
    for o in SHIP_OBJS: o.hide_render = ORIG_HIDE[o.name] if on else True


def render(path, size):
    SC.render.resolution_x, SC.render.resolution_y = size; SC.render.filepath = path; bpy.ops.render.render(write_still=True)


os.makedirs(os.path.join(WORK, 'renders'), exist_ok=True)
# ---------------------------------------------------------------- calibration: installed drill camera at the arrival vs patch-arrival.png
if MODE == 'calib':
    s, entered, R, o_port, o_stbd = frame_state(47.72, 'enter')
    eye = R.T @ np.array(INSTALLED['eyeInertialCm']); look = R.T @ np.array(INSTALLED['focusInertialCm'])
    cd = {'eyeUe': eye.tolist(), 'lookUe': look.tolist(), 'fovHDeg': 64.0}; c = coll('RV_calib'); ship_layer('calib', o_port, o_stbd, cd['eyeUe'], c)
    lamps = lamps_for('A', s, R, entered, 47.72); place(cd); set_ship_visible(True)
    info = build_beacons('RV_calib_A', 'A', lamps, cd, (1920, 1080), c); bpy.context.view_layer.update(); SC.render.resolution_x, SC.render.resolution_y = 1920, 1080
    REP['calib'] = {'t': 47.72, 'camera': cd, 'lamps': info, 'screens': {L['side']: screen(np.array(L['shipLocalCm']) + [0, 0, 276.0]) for L in lamps}}
    render(os.path.join(WORK, 'renders', 'calib-installed-enter-A-1080.png'), (1920, 1080))
    json.dump(REP, open(os.path.join(WORK, 'data', 'beacons-calib.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=float); print('RV_CALIB_OK', REP['calib']['screens'], flush=True); sys.exit(0)

if MODE == 'extras':
    # the other phases and a lane pair at the same range, seat camera only (no hull): rhythm and confusion sheet in rv_sheets.py
    #   A-lit  the installed flash (6); B-dark / C-dark the 0.3 s eclipse (0); lane-dim / lane-lit an installed lane gate (±52 m, -12 m;
    #   amber / teal, base 1 / flash 6, far min 3 px) standing where the zone is - the campaign approach gates look like this.
    EXTRA = {'A-lit': ('A', 6.0), 'B-dark': ('B', 0.0), 'C-dark': ('C', 0.0), 'lane-dim': ('A', 1.0), 'lane-lit': ('A', 6.0)}; cd = CAMS['seat']; place(cd); set_ship_visible(False)
    REP['extras'] = {}
    for key, label, t in MOMENTS[:2]:
        s, entered, R, o_port, o_stbd = frame_state(t, key)
        for ek, (var, inten) in EXTRA.items():
            lamps = lamps_for(var, s, R, entered, t)
            if ek.startswith('lane'):
                lamps = [{**L, 'id': 'range/lane/%s' % L['side'], 'shipLocalCm': (R.T @ (GATE + np.array([0.0, (-52.0 if L['side'] == 'left' else 52.0), -12.0]) - np.array(s['hp'])) * 100.0).tolist()}
                         for L in lamps]
            lamps = [{**L, 'intensity': inten} for L in lamps]
            for size in SIZES:
                c = coll('RV_x_%s_%s_%d' % (key, ek, size[1]))
                for c2 in bpy.data.collections:
                    if c2.name.startswith('RV_') and c2.name not in ('RV_base', c.name): c2.hide_render = True
                info = build_beacons(c.name, var, lamps, cd, size, c); c.hide_render = False; SC.render.resolution_x, SC.render.resolution_y = size; bpy.context.view_layer.update()
                name = 'seat-%s-x%s-%d.png' % (key, ek, size[1]); scr = [screen(np.array(L['shipLocalCm']) + [0, 0, 276.0]) for L in lamps]
                REP['extras'][name] = {'moment': key, 't': s['t'], 'kind': ek, 'variant': var, 'size': list(size), 'lamps': [{**i, 'lampPx': p} for i, p in zip(info, scr)]}
                render(os.path.join(WORK, 'renders', name), size); print('RV_EXTRA', name, [(i['side'], i['lod'], i['farPx'], i['shownIntensity']) for i in info], flush=True)
                c.hide_render = True
    json.dump(REP, open(os.path.join(WORK, 'data', 'beacons-extras.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=float); print('RV_EXTRAS_OK', flush=True); sys.exit(0)

for key, label, t in MOMENTS:
    s, entered, R, o_port, o_stbd = frame_state(t, key)
    for cn, cd in CAMS.items():
        place(cd); set_ship_visible(cn == 'chase')
        sh = coll('RV_%s_%s_ship' % (cn, key)) if cn == 'chase' else None
        drawn = ship_layer('%s_%s' % (cn, key), o_port, o_stbd, cd['eyeUe'], sh) if sh else []
        for var in VARIANTS:
            lamps = lamps_for(var, s, R, entered, t)
            for size in SIZES:
                c = coll('RV_%s_%s_%s_%d' % (cn, key, var, size[1]))
                for c2 in bpy.data.collections:
                    if c2.name.startswith('RV_') and c2.name not in ('RV_base', c.name) and not (sh and c2.name == sh.name): c2.hide_render = True
                info = build_beacons(c.name, var, lamps, cd, size, c); c.hide_render = False
                if sh: sh.hide_render = False
                SC.render.resolution_x, SC.render.resolution_y = size; bpy.context.view_layer.update()
                scr = [screen(np.array(L['shipLocalCm']) + [0, 0, 276.0]) for L in lamps]; zc = screen(R.T @ (GATE - np.array(s['hp'])) * 100.0)
                name = '%s-%s-%s-%d.png' % (cn, key, var, size[1])
                REP['frames'][name] = {'camera': cn, 'moment': key, 'label': label, 't': s['t'], 'variant': var, 'size': list(size), 'entered': entered, 'stage': s['stage'],
                                       'speed': s['speed'], 'outputs': [o_port, o_stbd], 'zoneDistanceM': float(np.linalg.norm(GATE - np.array(s['hp']))), 'zoneCentrePx': zc,
                                       'lamps': [{**i, 'lampPx': p} for i, p in zip(info, scr)], 'ship': drawn}
                if MODE == 'all' or (MODE == 'resume' and not os.path.exists(os.path.join(WORK, 'renders', name))):     # resume: keep frames already rendered
                    render(os.path.join(WORK, 'renders', name), size); print('RV_RENDER', name, [(i['side'], i['lod'], i['farPx'], i['shownIntensity']) for i in info], flush=True)
                c.hide_render = True
        if sh: sh.hide_render = True
json.dump(REP, open(os.path.join(WORK, 'data', 'beacons.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=float)
print('RV_RENDER_OK', len(REP['frames']), flush=True)
