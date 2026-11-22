# ART-SHIP-C03 candidate-p29-cargo-door-aft-edge (Claude): CPU before / after at the cargo37 capture camera, labelled 模型预览 / CPU 预览 by the caller.
# Camera: the game's C-03 exterior orbit (WayfarerCharacter.cpp UpdateOrbit: look-at ship (0, 0, 100), horizontal FOV 52) with yaw / elevation / arm solved
# from 8 hatch corners in cargo37-moving.png (views.json). Door poses: 'capture' = the aft door at the angle fitted to the same image (mid-swing),
# 't1' = bindings partTransforms t1 (fully open). Geometry identical in both states except SM_C03_CargoDoor_Aft (before = installed P7 FBX, after = P29).
# Installed exterior look: P18-r1 hull, P20 BC / ORM + P7 normal through a Principled stand-in for the engineering parent; interior parts neutral grey.
# Cycles CPU 4 threads, AgX, exposure 0, same lights / samples / seed for every image.
# Usage: run_bl.ps1 -Script p29_render.py -ScriptArgs "<work>|<ship dir>|<after fbx>|preview|final"
import bpy, sys, os, json, math
from mathutils import Vector, Matrix
ARGS = sys.argv[sys.argv.index('--') + 1:]; WORK, SHIP, AFTER, MODE = ARGS[0], ARGS[1], ARGS[2], ARGS[3]
P7 = os.path.join(SHIP, 'candidate-p7-exterior-material'); P20 = os.path.join(SHIP, 'candidate-p20-exterior-finish')
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene
def mat(name, bc, orm, nrm):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'UVMap'; T = []
    for path, cs in ((bc, 'sRGB'), (orm, 'Non-Color'), (nrm, 'Non-Color')):
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(path, check_existing=True); t.image.colorspace_settings.name = cs; t.interpolation = 'Linear'; nt.links.new(uvn.outputs['UV'], t.inputs['Vector']); T.append(t)
    nt.links.new(T[0].outputs['Color'], b.inputs['Base Color']); so = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(T[1].outputs['Color'], so.inputs['Color']); nt.links.new(so.outputs['Green'], b.inputs['Roughness']); nt.links.new(so.outputs['Blue'], b.inputs['Metallic'])
    sn = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(T[2].outputs['Color'], sn.inputs['Color']); inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; nt.links.new(sn.outputs['Green'], inv.inputs[1])
    cn = nt.nodes.new('ShaderNodeCombineColor'); nt.links.new(sn.outputs['Red'], cn.inputs['Red']); nt.links.new(inv.outputs[0], cn.inputs['Green']); nt.links.new(sn.outputs['Blue'], cn.inputs['Blue'])
    nm = nt.nodes.new('ShaderNodeNormalMap'); nm.space = 'TANGENT'; nm.uv_map = 'UVMap'; nt.links.new(cn.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal']); return m
EXT = mat('exterior_installed_p20', os.path.join(P20, 'textures', 'T_C03_Exterior_BC.png'), os.path.join(P20, 'textures', 'T_C03_Exterior_ORM.png'), os.path.join(P7, 'textures', 'T_C03_Exterior_N.png'))
def flat(name, rgb, rough):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough; return m
GREY = flat('gear', (0.08, 0.085, 0.09), 0.6); INT = flat('interior', (0.30, 0.31, 0.32), 0.7); GLASS = flat('glass', (0.002, 0.004, 0.006), 0.1)
def imp(path, tag, m):
    before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=path); o = [x for x in bpy.data.objects if x not in before and x.type == 'MESH'][0]; o.name = tag
    for s in o.material_slots: s.material = m
    return o
hull = imp(os.path.join(SHIP, 'candidate-p18-hull-nozzles-r1', 'fbx', 'SM_C03_Hull.fbx'), 'hull', EXT)
fore = imp(os.path.join(P7, 'fbx', 'SM_C03_CargoDoor_Fore.fbx'), 'door_fore', EXT)
DOOR = {'before': imp(os.path.join(P7, 'fbx', 'SM_C03_CargoDoor_Aft.fbx'), 'door_aft_before', EXT), 'after': imp(AFTER, 'door_aft_after', EXT)}
imp(os.path.join(SHIP, 'staging-p0', 'fbx', 'SM_C03_Glass.fbx'), 'glass', GLASS)
for nm in ('SM_C03_AirlockStair', 'SM_C03_AirlockStair_Lower'): imp(os.path.join(SHIP, 'staging-p0', 'fbx', nm + '.fbx'), nm, GREY)
for nm in ('SM_C03_Deck', 'SM_C03_Interior', 'SM_C03_Cooling_A', 'SM_C03_Cooling_B'): imp(os.path.join(SHIP, 'staging-p0', 'fbx', nm + '.fbx'), nm, INT)
imp(os.path.join(SHIP, 'candidate-p2-lift-support-r1', 'fbx', 'SM_C03_CargoLift_Carriage.fbx'), 'carriage', INT)
imp(os.path.join(SHIP, 'candidate-p19-boarding-loading-detail', 'fbx', 'SM_C03_CargoLift_Platform.fbx'), 'platform', INT)
for g in ('Nose', 'MainLeft', 'MainRight'):
    for p in ('Outer', 'Inner', 'Pad'): imp(os.path.join(SHIP, 'candidate-p1-mechanisms', 'fbx', 'SM_C03_Gear_%s_%s.fbx' % (g, p)), g + p, GREY)
MW = hull.matrix_world.copy(); Sm = Matrix.Diagonal((1, -1, 1, 1)); Wm = MW @ Sm; Wi = Wm.inverted()
W = lambda p: Wm @ Vector((p[0], p[1], p[2])); um = (W((100, 0, 0)) - W((0, 0, 0))).length; G = 40000 * um / 100; gz = W((0, 0, -260)).z
gm = bpy.data.meshes.new('ground'); gm.from_pydata([(-G, -G, gz), (G, -G, gz), (G, G, gz), (-G, G, gz)], [], [[0, 1, 2, 3]]); gm.materials.append(flat('ground', (0.42, 0.43, 0.43), 0.75)); SC.collection.objects.link(bpy.data.objects.new('ground', gm))
w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.30, 0.31, 0.32, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.35; SC.world = w
for k, (pos, tgt, e, size) in enumerate((((-300, -600, 2600), (-300, 0, 0), 3.2e4, 18.0), ((2600, -2400, 1800), (-300, 0, 0), 0.7e4, 14.0), ((-2600, 1600, 1600), (-300, 0, 0), 0.5e4, 16.0))):
    L = bpy.data.lights.new('L%d' % k, 'AREA'); L.energy = e * um * um; L.size = size * um; o = bpy.data.objects.new('L%d' % k, L); o.location = W(pos); o.rotation_euler = (W(tgt) - o.location).to_track_quat('-Z', 'Y').to_euler(); SC.collection.objects.link(o)
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.threads_mode = 'FIXED'; SC.render.threads = 4; SC.cycles.seed = 7
try: bpy.context.preferences.addons['cycles'].preferences.compute_device_type = 'NONE'
except Exception: pass
final = MODE == 'final'; SC.cycles.samples = 48 if final else 12; SC.cycles.use_denoising = True; SC.render.resolution_x, SC.render.resolution_y = (1280, 720) if final else (640, 360)
SC.render.image_settings.file_format = 'PNG'; SC.view_settings.view_transform = 'AgX'; SC.view_settings.exposure = 0.0
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); cam.data.sensor_fit = 'HORIZONTAL'; cam.data.clip_start = 0.05; cam.data.clip_end = 2000; SC.collection.objects.link(cam); SC.camera = cam
V = json.load(open(os.path.join(WORK, 'views.json'), encoding='utf-8'))
CV = V['close'] if MODE == 'close' else V['camera']                  # 'close' = author design check only (not delivered)
cam.data.angle = math.radians(CV['horizontalFov']); cam.location = W(CV['eye']); cam.rotation_euler = (W(CV['target']) - cam.location).to_track_quat('-Z', 'Y').to_euler()
PIV = V['door']['pivot']
def pose_matrix(deg):
    a = math.radians(-deg); c, s = math.cos(a), math.sin(a)
    T = Matrix.Translation(Vector(PIV)) @ Matrix(((1, 0, 0, 0), (0, c, -s, 0), (0, s, c, 0), (0, 0, 0, 1))) @ Matrix.Translation(-Vector(PIV)); return Wm @ T @ Wi
M0 = {k: o.matrix_world.copy() for k, o in DOOR.items()}
out = os.path.join(WORK, 'views' if final else MODE); os.makedirs(out, exist_ok=True); REP = {'camera': V['camera'], 'renders': []}
for pn, deg in V['door']['poses'].items():
    for state in ('before', 'after'):
        for k, o in DOOR.items():
            o.hide_render = k != state; o.matrix_world = pose_matrix(deg) @ M0[k]
        SC.render.filepath = os.path.join(out, 'C03P29_%s_%s.png' % (pn, state)); bpy.ops.render.render(write_still=True); REP['renders'].append([pn, deg, state, SC.render.filepath]); print('P29_RENDER', pn, state)
if final:
    for k, o in DOOR.items(): o.matrix_world = M0[k]; o.hide_render = False
    os.makedirs(os.path.join(WORK, 'blend'), exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, 'blend', 'C03_p29_render_scene.blend'), compress=True)
json.dump(REP, open(os.path.join(WORK, 'render-report-%s.json' % MODE), 'w', encoding='utf-8', newline='\n'), indent=1)
print('P29_RENDER_DONE')
