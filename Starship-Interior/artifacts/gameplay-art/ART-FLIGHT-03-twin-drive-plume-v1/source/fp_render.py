# ART-FLIGHT-03 (Claude, MAIN327 / ArtRequests 待办 · 红隼 K-01 主推进器喷流): the K-01's twin drive plumes from the frozen GP008 thrust
# flipbook and its optional cone, beside the frozen K-01 hull in the C01 scene, under one fixed exposure per camera.
#   nozzles   the two fan faces measured on the frozen hull (ART-COMBAT-06 depth probe): centre UE (-1197.2, -/+470, 78) cm, fan radius 54 cm,
#             exhaust along UE -X (fan-face normal (-1, 0, 0)). These are candidate sockets thrust_l / thrust_r for engineering to confirm.
#   plume     GP008 'thrust' (4 x 4 cells, 300 x 110 cm for a 62 cm nozzle, pivot (0.09, 0.5), +U = exhaust): scaled by the fan diameter ratio
#             1.74; per side, length x (0.45 + 0.55 o), width x (0.8 + 0.2 o), Intensity x o, where o = that side's actual output (0 -> off).
#             A billboard about the exhaust axis (side views) plus the GP008 cone with its UVs moved into the same cell (end-on views).
#             Additive: RGB x A x Tint x Intensity (GP008 README). One fixed flipbook cell (frame 6) for every state.
#   nozzle    the fan glow of ART-COMBAT-06 (emissive disc behind the vanes): running engine 0.15 + 0.85 o (idle glow when coasting),
#             isolated engine 0 (dark); the cold breach decal stays on the port fan in every state after the hit.
#   states    boost 1 / 1; coast 0 / 0 (running); port isolated untrimmed 0 / 1; port isolated trimmed 0 / 0 (starboard running, trimmed
#             to the dead side); bypass limited trimmed .694 / .694; bypass limited untrimmed .694 / 1 (WayfarerPursuit TwinDrive).
#   cameras   chase = straight behind and a little above; rear-side = behind the port quarter. AgX, exposure fixed per camera group.
# Frozen sources are opened read-only; nothing is saved. Writes work/renders/<cam>-<state>.png and work/data/plume.json.
# Usage: blender -b <frozen C01 blend> --python fp_render.py -- <C01 source dir> <GP010 source dir> <游戏 root> <work dir> [tests]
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
BREACH = {'centre': [-1198.1, -471.8, 125.9], 'holeCm': 16.0, 'scorchCm': 34.0}
SCALE = 108.0 / 62.0; TINT = (0.72, 0.86, 1.0); I100 = 3.5; CELL = 5          # 3.5 keeps the full-thrust core below clipping under AgX at exposure 0
STATES = [('boost', '加推', 1.0, 1.0, True, True, False), ('coast', '滑行', 0.0, 0.0, True, True, False), ('iso_free', '左推隔离 · 不配平', 0.0, 1.0, False, True, True),
          ('iso_trim', '左推隔离 · 配平', 0.0, 0.0, False, True, True), ('lim_trim', '旁路限功 · 配平', 0.6941955814313971, 0.6941955814313971, True, True, True),
          ('lim_free', '旁路限功 · 不配平', 0.6941955814313971, 1.0, True, True, True)]
CAMS = {'chase': {'eye': (-4300.0, 0.0, 560.0), 'look': (-1150.0, 0.0, 95.0), 'fov': 40.0, 'exposure': 0.0},
        'rearside': {'eye': (-3300.0, -2700.0, 640.0), 'look': (-1150.0, -60.0, 95.0), 'fov': 40.0, 'exposure': 0.0}}
REP = {'generator': 'fp_render.py', 'gp008': C.PKG['GP008-P1'], 'nozzles': {k: v.tolist() for k, v in NOZ.items()}, 'exhaustUe': EXH.tolist(), 'scale': SCALE, 'tint': TINT,
       'intensity100': I100, 'cell': CELL, 'fan': FAN, 'states': [s[:6] for s in STATES], 'cameras': CAMS}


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


def fan_disc(name, centre, strength, c, cut=None):
    segs, rings = 96, 8; V, F = [], []
    for i in range(rings + 1):
        rr = FAN['rIn'] + (FAN['rOut'] - FAN['rIn']) * i / rings
        for j in range(segs): ph = 2 * math.pi * j / segs; V.append(centre + np.array([-FAN['aft'], rr * math.cos(ph), rr * math.sin(ph)]))
    for i in range(rings):
        for j in range(segs):
            q = (i * segs + j, i * segs + (j + 1) % segs, (i + 1) * segs + (j + 1) % segs, (i + 1) * segs + j)
            if cut is not None and np.linalg.norm(np.mean([V[t] for t in q], axis=0)[1:] - np.asarray(cut)[1:]) < BREACH['holeCm'] * 0.9: continue
            F.append(q)
    return mesh(name, V, F, c, emission_mat(name + '_m', FAN['rgb'], strength))


def breach(name, c):
    BC = np.array(BREACH['centre']); segs, rings = 72, 12; rng = np.random.default_rng(323); jag = 1 + 0.22 * np.convolve(rng.normal(size=segs + 8), np.ones(5) / 5, 'same')[4:segs + 4]
    k = BREACH['holeCm'] / BREACH['scorchCm']; V, F, UV = [], [], []
    for i in range(rings + 1):
        f = i / rings
        for j in range(segs):
            ph = 2 * math.pi * j / segs; rr = BREACH['scorchCm'] * f * (jag[j] if f <= k + 1e-6 else 1 + (jag[j] - 1) * 0.5)
            V.append(BC + np.array([0.0, rr * math.cos(ph), rr * math.sin(ph)])); UV.append((min(1.0, rr / BREACH['scorchCm']), 0.5))
    for i in range(rings):
        for j in range(segs): F.append((i * segs + j, (i + 1) * segs + j, (i + 1) * segs + (j + 1) % segs, i * segs + (j + 1) % segs))
    m = bpy.data.materials.new(name + '_m'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    o_ = nt.nodes.new('ShaderNodeOutputMaterial'); bs = nt.nodes.new('ShaderNodeBsdfPrincipled'); uv = nt.nodes.new('ShaderNodeUVMap'); sp = nt.nodes.new('ShaderNodeSeparateXYZ')
    col = nt.nodes.new('ShaderNodeValToRGB'); r = col.color_ramp; r.elements[0].color = (0.004, 0.004, 0.004, 1); r.elements[1].position = k; r.elements[1].color = (0.01, 0.008, 0.007, 1)
    e2 = r.elements.new(1.0); e2.color = (0.06, 0.05, 0.045, 1); al = nt.nodes.new('ShaderNodeValToRGB'); a = al.color_ramp; a.elements[0].position = k * 1.05; a.elements[1].color = (0, 0, 0, 1)
    nt.links.new(uv.outputs['UV'], sp.inputs[0]); nt.links.new(sp.outputs['X'], col.inputs[0]); nt.links.new(sp.outputs['X'], al.inputs[0])
    nt.links.new(col.outputs['Color'], bs.inputs['Base Color']); nt.links.new(al.outputs['Color'], bs.inputs['Alpha']); bs.inputs['Roughness'].default_value = 0.95; nt.links.new(bs.outputs[0], o_.inputs['Surface'])
    return mesh(name, V, F, c, m, UV)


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
for cn, cd in CAMS.items():
    place(cd); bpy.context.view_layer.update()
    REP['screens'][cn] = {side: {'pivot': screen(NOZ[side]), 'mid': screen(NOZ[side] + EXH * 200.0), 'tip': screen(NOZ[side] + EXH * 300.0 * SCALE)} for side in NOZ}
print('FP_TESTS', json.dumps(REP['screens']), flush=True)
os.makedirs(os.path.join(WORK, 'data'), exist_ok=True)
if TESTS:
    json.dump(REP, open(os.path.join(WORK, 'data', 'plume.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=float); sys.exit(0)
os.makedirs(os.path.join(WORK, 'renders'), exist_ok=True); REP['renders'] = []
for key, name, o_port, o_stbd, run_port, run_stbd, damaged in STATES:
    c = coll('FP_' + key)
    for c2 in bpy.data.collections:
        if c2.name.startswith('FP_') and c2.name not in ('FP_base', 'FP_' + key): c2.hide_render = True
    drawn = []
    for side, o, running in (('port', o_port, run_port), ('stbd', o_stbd, run_stbd)):
        glow = (FAN['idle'] + (1 - FAN['idle']) * o) if running else 0.0
        if glow > 0: fan_disc('FP_%s_fan_%s' % (key, side), NOZ[side], FAN['strength100'] * glow, c, BREACH['centre'] if (side == 'port' and damaged) else None)
        drawn.append('%s fan %.2f' % (side, glow))
        if o > 0:
            Lf, Wf = 0.45 + 0.55 * o, 0.8 + 0.2 * o; mat = plume_mat('FP_%s_plume_%s_m' % (key, side), I100 * o); p = NOZ[side] + EXH * 1.5
            for cn, cd in CAMS.items():
                s = sprite('FP_%s_sprite_%s_%s' % (key, side, cn), p, EXH, cd['eye'], 300.0 * SCALE * Lf, 110.0 * SCALE * Wf, mat, c); s['cam'] = cn
            cone('FP_%s_cone_%s' % (key, side), p, EXH, Lf, Wf, mat, c); drawn.append('%s plume %.3f' % (side, o))
    if damaged: breach('FP_%s_breach' % key, c); drawn.append('breach')
    c.hide_render = False
    for cn, cd in CAMS.items():
        for ob in c.objects:
            if 'cam' in ob.keys(): ob.hide_render = ob['cam'] != cn          # each camera sees the billboard turned to it
        place(cd); path = os.path.join(WORK, 'renders', '%s-%s.png' % (cn, key)); SC.render.filepath = path; bpy.ops.render.render(write_still=True)
        REP['renders'].append({'camera': cn, 'state': key, 'name': name, 'port': o_port, 'stbd': o_stbd, 'portRunning': run_port, 'stbdRunning': run_stbd, 'damaged': damaged,
                               'drawn': drawn, 'file': os.path.basename(path)})
        print('FP_RENDER', cn, key, drawn, flush=True)
json.dump(REP, open(os.path.join(WORK, 'data', 'plume.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=float)
print('FP_RENDER_OK', flush=True)
