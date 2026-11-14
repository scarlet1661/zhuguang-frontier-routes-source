# ART-SHIP-C03 candidate-p18-hull-nozzles-r1 (Claude, user directive after MAIN511): ONE same-camera before / after pair, the front-oblique whole ship (contract camera).
# Before = frozen P18 hull, after = r1 hull (loft joints); both with the installed exterior set (P7-r1 BC / ORM + P7 normal) through the P7 stand-in parent.
# Cargo doors (P7), glass, airlock stair (staging-p0) and the landing gear struts / pads (P1, rest pose = deployed) are the same in both states;
# gear doors are left out in both. P7 exterior light rig + ground at Z -260, AgX, exposure 0, Cycles CPU 4 threads.
# preview mode also writes one close nozzle view (design check only, not delivered). Usage: run_bl.ps1 -Script p18_render.py -ScriptArgs "<work>|<ship>|preview|final"
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector
ARGS = sys.argv[sys.argv.index('--') + 1:]; WORK, SHIP, MODE = ARGS[0], ARGS[1], ARGS[2]
P7 = os.path.join(SHIP, 'candidate-p7-exterior-material'); P7R1 = os.path.join(SHIP, 'candidate-p7-exterior-material-r1')
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene
def mat(name, bc, orm, nrm):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'UVMap'; T = []
    for path, cs in ((bc, 'sRGB'), (orm, 'Non-Color'), (nrm, 'Non-Color')):
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(path, check_existing=True); t.image.colorspace_settings.name = cs; t.interpolation = 'Linear'; nt.links.new(uvn.outputs['UV'], t.inputs['Vector']); T.append(t)
    nt.links.new(T[0].outputs['Color'], b.inputs['Base Color']); so = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(T[1].outputs['Color'], so.inputs['Color']); nt.links.new(so.outputs['Green'], b.inputs['Roughness']); nt.links.new(so.outputs['Blue'], b.inputs['Metallic'])
    sn = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(T[2].outputs['Color'], sn.inputs['Color']); inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; nt.links.new(sn.outputs['Green'], inv.inputs[1])
    cn = nt.nodes.new('ShaderNodeCombineColor'); nt.links.new(sn.outputs['Red'], cn.inputs['Red']); nt.links.new(inv.outputs[0], cn.inputs['Green']); nt.links.new(sn.outputs['Blue'], cn.inputs['Blue'])
    nm = nt.nodes.new('ShaderNodeNormalMap'); nm.space = 'TANGENT'; nm.uv_map = 'UVMap'; nt.links.new(cn.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal']); return m
EXT = mat('exterior_installed', os.path.join(P7R1, 'textures', 'T_C03_Exterior_BC.png'), os.path.join(P7R1, 'textures', 'T_C03_Exterior_ORM.png'), os.path.join(P7, 'textures', 'T_C03_Exterior_N.png'))
GREY = bpy.data.materials.new('gear'); GREY.use_nodes = True; GREY.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.08, 0.085, 0.09, 1); GREY.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.6
GLASS = bpy.data.materials.new('glass'); GLASS.use_nodes = True; GLASS.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.002, 0.004, 0.006, 1)
def imp(path, tag, m):
    before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=path); o = [x for x in bpy.data.objects if x not in before and x.type == 'MESH'][0]; o.name = tag
    for s in o.material_slots: s.material = m
    return o
OBJ = {'before': imp(os.path.join(SHIP, 'candidate-p18-hull-nozzles', 'fbx', 'SM_C03_Hull.fbx'), 'before', EXT), 'after': imp(os.path.join(WORK, 'fbx', 'SM_C03_Hull.fbx'), 'after', EXT)}
for nm in ('SM_C03_CargoDoor_Fore', 'SM_C03_CargoDoor_Aft'): imp(os.path.join(P7, 'fbx', nm + '.fbx'), nm, EXT)
imp(os.path.join(SHIP, 'staging-p0', 'fbx', 'SM_C03_Glass.fbx'), 'glass', GLASS)
for nm in ('SM_C03_AirlockStair', 'SM_C03_AirlockStair_Lower'): imp(os.path.join(SHIP, 'staging-p0', 'fbx', nm + '.fbx'), nm, GREY)
for g in ('Nose', 'MainLeft', 'MainRight'):
    for p in ('Outer', 'Inner', 'Pad'): imp(os.path.join(SHIP, 'candidate-p1-mechanisms', 'fbx', 'SM_C03_Gear_%s_%s.fbx' % (g, p)), g + p, GREY)
MW = OBJ['before'].matrix_world.copy(); W = lambda p: MW @ Vector((p[0], -p[1], p[2])); um = (W((100, 0, 0)) - W((0, 0, 0))).length; G = 40000 * um / 100; gz = W((0, 0, -260)).z
gm = bpy.data.meshes.new('ground'); gm.from_pydata([(-G, -G, gz), (G, -G, gz), (G, G, gz), (-G, G, gz)], [], [[0, 1, 2, 3]]); gmat = bpy.data.materials.new('ground'); gmat.use_nodes = True
gmat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.20, 0.205, 0.21, 1); gm.materials.append(gmat); SC.collection.objects.link(bpy.data.objects.new('ground', gm))
w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.42, 0.44, 0.46, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.45; SC.world = w
for k, (pos, e, size) in enumerate((((600, -900, 2400), 3.0e4, 15.0), ((-1800, 1400, 1500), 1.0e4, 20.0), ((2200, 600, 900), 0.8e4, 12.0))):   # the P7 exterior rig
    L = bpy.data.lights.new('L%d' % k, 'AREA'); L.energy = e * um * um; L.size = size * um; o = bpy.data.objects.new('L%d' % k, L); o.location = W(pos); o.rotation_euler = (W((-300, 0, 0)) - o.location).to_track_quat('-Z', 'Y').to_euler(); SC.collection.objects.link(o)
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.threads_mode = 'FIXED'; SC.render.threads = 4
try: bpy.context.preferences.addons['cycles'].preferences.compute_device_type = 'NONE'
except Exception: pass
final = MODE == 'final'; SC.cycles.samples = 64 if final else 10; SC.cycles.use_denoising = True; SC.render.resolution_x, SC.render.resolution_y = (1280, 720) if final else (640, 360)
SC.render.image_settings.file_format = 'PNG'; SC.view_settings.view_transform = 'AgX'; SC.view_settings.exposure = 0.0
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); cam.data.sensor_fit = 'HORIZONTAL'; cam.data.clip_start = 0.05; cam.data.clip_end = 2000; SC.collection.objects.link(cam); SC.camera = cam
VIEWS = json.load(open(os.path.join(WORK, 'views.json'), encoding='utf-8'))
if not final: VIEWS = dict(VIEWS, **{'joint-check': {'eye': [1100, -1500, 700], 'target': [0, -300, 200], 'horizontalFov': 50}})
FR = json.load(open(os.path.join(WORK, 'fbx-report.json'), encoding='utf-8')); NEWF = set()
for p, r in FR['pieces'].items():
    NEWF |= {r['new']['faceStart'] + i for i in r['insetFaces']} | set(range(r['new']['faceStart'] + r['new']['faceCount'] - r['wallFaces'], r['new']['faceStart'] + r['new']['faceCount']))
out = os.path.join(WORK, 'views' if final else 'preview'); os.makedirs(out, exist_ok=True); REP = {'views': {}}
for vn, v in VIEWS.items():
    cam.data.angle = math.radians(v['horizontalFov']); cam.location = W(v['eye']); cam.rotation_euler = (W(v['target']) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    OBJ['before'].hide_render = OBJ['before'].hide_viewport = True; OBJ['after'].hide_render = OBJ['after'].hide_viewport = False; bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    mw = cam.matrix_world; th = math.tan(cam.data.angle / 2); tv = th * 9 / 16; cnt = {'rebuilt': 0, 'hullOther': 0, 'other': 0, 'nothing': 0}; mask = np.zeros((180, 320), np.int8)
    for j in range(180):
        for i in range(320):
            d = (mw.to_3x3() @ Vector((((i + .5) / 320 * 2 - 1) * th, -(((j + .5) / 180 * 2 - 1) * tv), -1))).normalized(); hit, loc, nrm, fi, ob, _ = SC.ray_cast(dg, cam.location, d)
            if not hit: cnt['nothing'] += 1
            elif ob.name == 'after': k = 'rebuilt' if fi in NEWF else 'hullOther'; cnt[k] += 1; mask[j, i] = 1 if k == 'rebuilt' else 2
            else: cnt['other'] += 1
    np.save(os.path.join(WORK, 'mask-%s.npy' % vn), mask); dist = (W(v['target']) - cam.location).length / um * 100
    REP['views'][vn] = {'eye': v['eye'], 'target': v['target'], 'horizontalFov': v['horizontalFov'], 'eyeToTargetCm': round(dist, 1), 'cmPerPixelAtTarget720p': round(dist * 2 * th / 1280, 2), 'pixels320x180': cnt}
    OBJ['before'].hide_viewport = False
    for state in ('before', 'after'):
        for k, o in OBJ.items(): o.hide_render = k != state
        SC.render.filepath = os.path.join(out, 'C03P18r1_%s_%s.png' % (vn, state)); bpy.ops.render.render(write_still=True); print('R1_RENDER', vn, state)
if final:
    os.makedirs(os.path.join(WORK, 'blend'), exist_ok=True)
    for i in bpy.data.images:
        if i.filepath.startswith(P7R1): i.filepath = '//../../candidate-p7-exterior-material-r1/textures/' + os.path.basename(i.filepath)
        elif i.filepath.startswith(P7): i.filepath = '//../../candidate-p7-exterior-material/textures/' + os.path.basename(i.filepath)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, 'blend', 'C03_p18r1_hull_joints.blend'), compress=True, relative_remap=False)
json.dump(REP, open(os.path.join(WORK, 'render-report-%s.json' % MODE), 'w', encoding='utf-8', newline='\n'), indent=1)
print('R1_RENDER_DONE', json.dumps(REP['views']))
