# ART-SHIP-C03 candidate-p19-boarding-loading-detail (Claude, MAIN512): three same-camera before / after CPU pairs at 720p (contract cameras).
# Poses are the frozen ones, read through the frozen P13 / P14 source helpers (read only): stair at airlock_stair t1 (deployed); lift in the ground state
# (transfer step 6) for 'lift-ground' and the deck state (step 2) for 'lift-deck'; aft cargo door open; supports at their frozen ship-space poses.
# Before = the contract source FBX of the six changed parts, after = the p19 FBX; the carriage and the eight supports are the installed ones in both.
# Materials: P13 stair BC / ORM, P14 lift BC / ORM, P7-r1 exterior, P8 interior (the installed sets). Lights: exterior = the P7 rig; deck = the P8 CPU
# cabin lights + the two MAIN493 loading lights at their P15 positions (spots, same in both states). Cycles CPU 4 threads, AgX, exposure 0.
# Usage: run_bl.ps1 -Script p19_render.py -ScriptArgs "<work>|<ship dir>|preview|final"
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix
ARGS = sys.argv[sys.argv.index('--') + 1:]; WORK, SHIP, MODE = ARGS[0], ARGS[1], ARGS[2]
for d in ('source-p13-boarding-material', 'source-p14-lift-material'): sys.path.insert(0, os.path.join(SHIP, d))
sys.dont_write_bytecode = True
import p13_common as C13, p14_common as C14
CT = json.load(open(os.path.join(WORK, 'contract.json'), encoding='utf-8')); SRC = {s['name']: s['source']['path'] for s in CT['sources']}
CHANGED = ['SM_C03_AirlockStair', 'SM_C03_AirlockStair_Lower', 'SM_C03_CargoLift_Platform', 'SM_C03_CargoLift_RampFore', 'SM_C03_CargoLift_RampAft', 'SM_C03_CargoLift_RampGround']
P = lambda *a: os.path.join(SHIP, *a)
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene
def texmat(name, bc, orm, nrm=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'UVMap'; T = []
    for path, cs in ((bc, 'sRGB'), (orm, 'Non-Color')) + (((nrm, 'Non-Color'),) if nrm else ()):
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(path, check_existing=True); t.image.colorspace_settings.name = cs; t.interpolation = 'Linear'; nt.links.new(uvn.outputs['UV'], t.inputs['Vector']); T.append(t)
    nt.links.new(T[0].outputs['Color'], b.inputs['Base Color']); so = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(T[1].outputs['Color'], so.inputs['Color']); nt.links.new(so.outputs['Green'], b.inputs['Roughness']); nt.links.new(so.outputs['Blue'], b.inputs['Metallic'])
    if nrm:
        sn = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(T[2].outputs['Color'], sn.inputs['Color']); inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; nt.links.new(sn.outputs['Green'], inv.inputs[1])
        cn = nt.nodes.new('ShaderNodeCombineColor'); nt.links.new(sn.outputs['Red'], cn.inputs['Red']); nt.links.new(inv.outputs[0], cn.inputs['Green']); nt.links.new(sn.outputs['Blue'], cn.inputs['Blue'])
        nm = nt.nodes.new('ShaderNodeNormalMap'); nm.space = 'TANGENT'; nm.uv_map = 'UVMap'; nt.links.new(cn.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    return m
EXT = texmat('exterior', P('candidate-p7-exterior-material-r1', 'textures', 'T_C03_Exterior_BC.png'), P('candidate-p7-exterior-material-r1', 'textures', 'T_C03_Exterior_ORM.png'), P('candidate-p7-exterior-material', 'textures', 'T_C03_Exterior_N.png'))
INT = texmat('interior', P('candidate-p8-interior-material', 'textures', 'T_C03_Interior_BC.png'), P('candidate-p8-interior-material', 'textures', 'T_C03_Interior_ORM.png'), P('candidate-p8-interior-material', 'textures', 'T_C03_Interior_N.png'))
STAIR = texmat('MI_C03_Stair', P('candidate-p13-boarding-material', 'textures', 'T_C03_Stair_BC.png'), P('candidate-p13-boarding-material', 'textures', 'T_C03_Stair_ORM.png'))
LIFT = texmat('MI_C03_Lift', P('candidate-p14-lift-material', 'textures', 'T_C03_Lift_BC.png'), P('candidate-p14-lift-material', 'textures', 'T_C03_Lift_ORM.png'))
def flat(name, rgb, rough, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal; return m
SUPM = flat('support', (0.10, 0.11, 0.12), 0.5, 0.6); GLASS = flat('glass', (0.002, 0.004, 0.006), 0.05); GEAR = flat('gear', (0.08, 0.085, 0.09), 0.6); SCR = flat('screen', (0.05, 0.06, 0.07), 0.4)
def imp(path, tag, m, pose=None, mats=None):
    before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=path); o = [x for x in bpy.data.objects if x not in before and x.type == 'MESH'][0]; o.name = tag
    for s in o.material_slots: s.material = (mats or {}).get(s.material.name.split('.')[0], m)
    if pose is not None: o.matrix_world = o.matrix_world @ Matrix(pose.tolist())
    return o
def pose(name, state):
    if name.startswith('SM_C03_AirlockStair'): return C13.raw_matrix(name, 't1')
    return C14.raw_matrix(name, state)
def build(state):
    """everything of one state; returns {'before': [...], 'after': [...]} for the changed parts"""
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    imp(P('candidate-p7-exterior-material', 'fbx', 'SM_C03_Hull.fbx'), 'SM_C03_Hull', EXT); imp(P('candidate-p7-exterior-material', 'fbx', 'SM_C03_CargoDoor_Fore.fbx'), 'door_fore', EXT)
    imp(C14.DOOR[1], C14.DOOR[0], EXT, pose=C14.raw_matrix(C14.DOOR[0], 'ground')); imp(P('staging-p0', 'fbx', 'SM_C03_Glass.fbx'), 'glass', GLASS)
    for g in ('Nose', 'MainLeft', 'MainRight'):
        for p in ('Outer', 'Inner', 'Pad'): imp(P('candidate-p1-mechanisms', 'fbx', 'SM_C03_Gear_%s_%s.fbx' % (g, p)), g + p, GEAR)
    imp(P('candidate-p17-cockpit-detail', 'fbx', 'SM_C03_Interior.fbx'), 'interior', INT, mats={'mat_0003': SCR}); imp(P('candidate-p8-interior-material', 'fbx', 'SM_C03_Deck.fbx'), 'deck', INT)
    for c in ('A', 'B'): imp(P('candidate-p16-coldchain-detail', 'fbx', 'SM_C03_Cooling_%s.fbx' % c), 'cool' + c, INT)
    imp(SRC['SM_C03_CargoLift_Carriage'], 'carriage', LIFT, pose=C14.raw_matrix('SM_C03_CargoLift_Carriage', state))
    for n in C14.SUP: imp(SRC[n], n, SUPM, pose=C14.raw_matrix(n, state))
    OBJ = {'before': [], 'after': []}
    for n in CHANGED:
        m = STAIR if n.startswith('SM_C03_AirlockStair') else LIFT
        OBJ['before'].append(imp(SRC[n], 'before_' + n, m, pose=pose(n, state))); OBJ['after'].append(imp(os.path.join(WORK, 'fbx', n + '.fbx'), 'after_' + n, m, pose=pose(n, state)))
    return OBJ
H_MW = None
def rig(interior):
    H = bpy.data.objects['SM_C03_Hull']; MW = H.matrix_world.copy(); W = lambda p: MW @ Vector((p[0], -p[1], p[2])); um = (W((100, 0, 0)) - W((0, 0, 0))).length; G = 20000 * um / 100; gz = W((0, 0, -260)).z
    gm = bpy.data.meshes.new('ground'); gm.from_pydata([(-G, -G, gz), (G, -G, gz), (G, G, gz), (-G, G, gz)], [], [[0, 1, 2, 3]]); gm.materials.append(flat('groundm', (0.20, 0.205, 0.21), 0.8)); SC.collection.objects.link(bpy.data.objects.new('ground', gm))
    w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.42, 0.44, 0.46, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.45; SC.world = w
    for k, (pos, e, size) in enumerate((((600, -900, 2400), 3.0e4, 15.0), ((-1800, 1400, 1500), 1.0e4, 20.0), ((2200, 600, 900), 0.8e4, 12.0))):   # the P7 exterior rig
        L = bpy.data.lights.new('L%d' % k, 'AREA'); L.energy = e * um * um; L.size = size * um; o = bpy.data.objects.new('L%d' % k, L); o.location = W(pos); o.rotation_euler = (W((-300, 0, 0)) - o.location).to_track_quat('-Z', 'Y').to_euler(); SC.collection.objects.link(o)
    if interior:
        for k, (pos, e, size) in enumerate([((x, y, 330), 140.0, 1.2) for x in (-1250, -950, -650, -350, -50) for y in (200, -285)]):   # the P8 CPU cabin lights
            L = bpy.data.lights.new('C%d' % k, 'AREA'); L.energy = e * um * um / 1e4 * 1e4; L.size = size * um / 100 * 100; o = bpy.data.objects.new('C%d' % k, L); o.location = W(pos); SC.collection.objects.link(o)
        for k, (pos, tgt) in enumerate((((-769.933, -249.771, 385.04), (-770, -335, -22)), ((-450.086, -249.772, 384.911), (-450.0, -300.0, -22)))):   # MAIN493 loading lights (P15 positions)
            L = bpy.data.lights.new('S%d' % k, 'SPOT'); L.energy = 60.0 * um * um; L.spot_size = math.radians(130); L.spot_blend = 0.4; o = bpy.data.objects.new('S%d' % k, L); o.location = W(pos)
            o.rotation_euler = (W(tgt) - o.location).to_track_quat('-Z', 'Y').to_euler(); SC.collection.objects.link(o)
    return W, um
VIEWS = {v['name']: v for v in CT['views']}; STATE = {'boarding': 'ground', 'lift-ground': 'ground', 'lift-deck': 'deck'}
final = MODE == 'final'; out = os.path.join(WORK, 'views' if final else 'preview'); os.makedirs(out, exist_ok=True); REP = {}
for vn, v in VIEWS.items():
    OBJ = build(STATE[vn]); W, um = rig(vn == 'lift-deck')
    SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.threads_mode = 'FIXED'; SC.render.threads = 4; SC.cycles.samples = 64 if final else 10; SC.cycles.use_denoising = True
    SC.render.resolution_x, SC.render.resolution_y = (1280, 720) if final else (640, 360); SC.render.image_settings.file_format = 'PNG'; SC.view_settings.view_transform = 'AgX'; SC.view_settings.exposure = 0.0
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); cam.data.sensor_fit = 'HORIZONTAL'; cam.data.angle = math.radians(v['horizontalFov']); cam.data.clip_start = 0.05; cam.data.clip_end = 500; SC.collection.objects.link(cam); SC.camera = cam
    eye = v['eye']
    if 'target' in v: tgt = v['target']
    else:
        p_, y_ = math.radians(v['pitch']), math.radians(v['yaw']); tgt = [eye[0] + 300 * math.cos(p_) * math.cos(y_), eye[1] + 300 * math.cos(p_) * math.sin(y_), eye[2] + 300 * math.sin(p_)]
    cam.location = W(eye); cam.rotation_euler = (W(tgt) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    for state in ('before', 'after'):
        for k_, lst in OBJ.items():
            for o in lst: o.hide_render = k_ != state
        SC.render.filepath = os.path.join(out, 'C03P19_%s_%s.png' % (vn, state)); bpy.ops.render.render(write_still=True); print('P19_RENDER', vn, state)
    # pixels of the changed parts in this view (after state), 320 x 180 rays
    for o in OBJ['before']: o.hide_viewport = True
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); mw = cam.matrix_world; th = math.tan(cam.data.angle / 2); tv = th * 9 / 16; mask = np.zeros((180, 320), np.int8); hit_n = 0
    names = {o.name for o in OBJ['after']}
    for j in range(180):
        for i in range(320):
            d = (mw.to_3x3() @ Vector((((i + .5) / 320 * 2 - 1) * th, -(((j + .5) / 180 * 2 - 1) * tv), -1))).normalized(); hit, loc, nrm, fi, ob, _ = SC.ray_cast(dg, cam.location, d)
            if hit and ob.name in names: mask[j, i] = 1; hit_n += 1
    np.save(os.path.join(WORK, 'mask-%s.npy' % vn), mask); REP[vn] = {'eye': eye, 'target': [round(x, 2) for x in tgt], 'horizontalFov': v['horizontalFov'], 'state': STATE[vn], 'changedPartPixels320x180': hit_n}
    if final and vn == 'lift-deck':
        os.makedirs(os.path.join(WORK, 'blend'), exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, 'blend', 'C03_p19_lift_deck.blend'), compress=True, relative_remap=False)
json.dump(REP, open(os.path.join(WORK, 'render-report-%s.json' % MODE), 'w', encoding='utf-8', newline='\n'), indent=1)
print('P19_RENDER_DONE', json.dumps(REP))
