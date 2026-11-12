# ART-SHIP-C03 candidate-p7-exterior-material (Claude, MAIN465): step 4 - before / after CPU views of the whole ship.
# Everything is imported from FBX with Blender's own importer (an independent reader of the raw-edited files). Before = the locked source hull and
# doors with the flat slot stand-in colours every earlier C-03 CPU view used (staging-p0 material-reuse.json); after = the p7 FBX with the p7
# texture set through one stand-in of the suggested private parent (BaseColor x tint, DirectX normal with green flipped back, ORM: roughness = G,
# metallic = B; AO is NOT applied - Cycles computes its own occlusion). Every other part is the latest frozen FBX with the same stand-ins in both.
# Same camera, lights, world, exposure and view transform for each pair. Landed pose = the frozen identity pose (gear down, doors closed).
# Usage: run_bl.ps1 -Script p7_render.py -ScriptArgs "<work dir>|<ship dir>|preview|final"
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector
ARGS = sys.argv[sys.argv.index('--') + 1:]; WORK, SHIP, MODE = ARGS[0], ARGS[1], ARGS[2]
CTX = {'staging-p0': ['SM_C03_AirlockInnerDoor', 'SM_C03_AirlockStair', 'SM_C03_AirlockStair_Lower', 'SM_C03_CargoLift_Platform', 'SM_C03_Cooling_A', 'SM_C03_Cooling_B', 'SM_C03_Deck', 'SM_C03_Glass'],
       'candidate-p1-mechanisms': ['SM_C03_CargoLift_RampAft', 'SM_C03_CargoLift_RampFore', 'SM_C03_CargoLift_RampGround'] + ['SM_C03_Gear_%s_%s' % (g, p) for g in ('MainLeft', 'MainRight') for p in ('DoorA', 'DoorB', 'Inner', 'Outer', 'Pad')] + ['SM_C03_Gear_Nose_%s' % p for p in ('Inner', 'Outer', 'Pad')],
       'candidate-p1-mechanisms-r1': ['SM_C03_Gear_Nose_DoorA', 'SM_C03_Gear_Nose_DoorB'],
       'candidate-p2-lift-support': ['SM_C03_CargoLift_Support' + s for s in ('Arm1A', 'Arm1B', 'Arm2A', 'Arm2B', 'Mount', 'Rail', 'SliderBottom', 'SliderTop')],
       'candidate-p2-lift-support-r1': ['SM_C03_CargoLift_Carriage'], 'candidate-p5-window-liner': ['SM_C03_Interior']}
OLD = {'SM_C03_Hull': ('candidate-p4-windshield', 'SM_C03_Hull'), 'SM_C03_CargoDoor_Fore': ('staging-p0', 'SM_C03_CargoDoor_Fore'), 'SM_C03_CargoDoor_Aft': ('staging-p0', 'SM_C03_CargoDoor_Aft')}
SLOTS = {'mat_0028': ((0.278, 0.341, 0.369), 0.66, 0.0), 'mat_0004': ((0.612, 0.651, 0.624), 0.72, 0.0), 'mat_0000': ((0.094, 0.141, 0.157), 0.58, 0.0), 'mat_0003': ((0.53, 0.55, 0.55), 0.45, 1.0), 'M_Glass_TwoSided': ((0.03, 0.05, 0.065), 0.06, 0.0)}
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene
lin = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
STAND = {}
for n, (rgb, rough, metal) in SLOTS.items():
    m = bpy.data.materials.new('stand_' + n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*[lin(c) for c in rgb], 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal; STAND[n] = m
TEX = os.path.join(WORK, 'textures'); NEWM = {}
def img(fn, cs):
    i = bpy.data.images.load(os.path.join(TEX, fn), check_existing=True); i.colorspace_settings.name = cs; return i
for n in ('mat_0028', 'mat_0000', 'mat_0004', 'mat_0003'):
    m = bpy.data.materials.new('MI_C03_Exterior_' + n); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'UVMap'
    tb = nt.nodes.new('ShaderNodeTexImage'); tb.image = img('T_C03_Exterior_BC.png', 'sRGB'); tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = img('T_C03_Exterior_N.png', 'Non-Color'); to = nt.nodes.new('ShaderNodeTexImage'); to.image = img('T_C03_Exterior_ORM.png', 'Non-Color')
    for t in (tb, tn, to): t.interpolation = 'Linear'; nt.links.new(uvn.outputs['UV'], t.inputs['Vector'])
    nt.links.new(tb.outputs['Color'], b.inputs['Base Color'])
    so = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(to.outputs['Color'], so.inputs['Color']); nt.links.new(so.outputs['Green'], b.inputs['Roughness']); nt.links.new(so.outputs['Blue'], b.inputs['Metallic'])
    sn = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(tn.outputs['Color'], sn.inputs['Color']); inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; nt.links.new(sn.outputs['Green'], inv.inputs[1])
    cn = nt.nodes.new('ShaderNodeCombineColor'); nt.links.new(sn.outputs['Red'], cn.inputs['Red']); nt.links.new(inv.outputs[0], cn.inputs['Green']); nt.links.new(sn.outputs['Blue'], cn.inputs['Blue'])
    nm = nt.nodes.new('ShaderNodeNormalMap'); nm.space = 'TANGENT'; nm.uv_map = 'UVMap'; nt.links.new(cn.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal']); NEWM[n] = m
def imp(path, tag):
    before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=path); new = [o for o in bpy.data.objects if o not in before and o.type == 'MESH']; assert len(new) == 1, (path, len(new)); o = new[0]; o.name = tag; return o
def assign(o, table):
    for s in o.material_slots:
        base = s.material.name.split('.')[0]; s.material = table[base]
OBJ = {}; REP = {'parts': {}}
for pkg, names in CTX.items():
    for nm_ in names: o = imp(os.path.join(SHIP, pkg, 'fbx', nm_ + '.fbx'), 'ctx_' + nm_); assign(o, STAND); REP['parts'][nm_] = pkg
for k, (pkg, fn) in OLD.items():
    o = imp(os.path.join(SHIP, pkg, 'fbx', fn + '.fbx'), 'before_' + k); assign(o, STAND); OBJ['before_' + k] = o
    o = imp(os.path.join(WORK, 'fbx', k + '.fbx'), 'after_' + k); assign(o, NEWM); OBJ['after_' + k] = o
    uv = np.zeros(len(o.data.loops) * 2); o.data.uv_layers['UVMap'].data.foreach_get('uv', uv); ref = np.load(os.path.join(WORK, 'uv0_%s.npy' % k))
    REP['parts'][k] = {'importedLoops': len(o.data.loops), 'uv0MaxDiffVsAtlas': float(np.abs(uv.reshape(-1, 2) - ref).max()) if len(ref) * 2 == len(uv) else 'loop count differs'}
H = OBJ['before_SM_C03_Hull']; MW = H.matrix_world.copy(); W = lambda p: MW @ Vector((p[0], -p[1], p[2]))   # UE cm -> imported world (raw = (x, -y, z), then the importer's own transform)
zs = [(o.matrix_world @ Vector(c)).z for o in bpy.data.objects if o.name.startswith('ctx_SM_C03_Gear') and o.type == 'MESH' for c in o.bound_box]
REP['gearLowestWorldZ'] = min(zs); REP['groundWorldZ'] = W((0, 0, -260)).z; REP['unitPerCm'] = (W((100, 0, 0)) - W((0, 0, 0))).length / 100
gz = W((0, 0, -260)).z; s = REP['unitPerCm']; um = s * 100; G = 20000 * s                       # um = scene units per metre
gm = bpy.data.meshes.new('ground'); gm.from_pydata([(-G, -G, gz), (G, -G, gz), (G, G, gz), (-G, G, gz)], [], [[0, 1, 2, 3]]); gmat = bpy.data.materials.new('ground'); gmat.use_nodes = True
gmat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.20, 0.205, 0.21, 1); gmat.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.8; gm.materials.append(gmat); SC.collection.objects.link(bpy.data.objects.new('ground', gm))
w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.42, 0.44, 0.46, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.45; SC.world = w
for k, (pos, e, size) in enumerate((((600, -900, 2400), 3.0e4, 15.0), ((-1800, 1400, 1500), 1.0e4, 20.0), ((2200, 600, 900), 0.8e4, 12.0))):   # watts and metres at metre scale
    L = bpy.data.lights.new('L%d' % k, 'AREA'); L.energy = e * um * um; L.size = size * um; o = bpy.data.objects.new('L%d' % k, L); o.location = W(pos); o.rotation_euler = (W((-300, 0, 0)) - o.location).to_track_quat('-Z', 'Y').to_euler(); SC.collection.objects.link(o)
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'
try: bpy.context.preferences.addons['cycles'].preferences.compute_device_type = 'NONE'
except Exception: pass
final = MODE == 'final'; SC.cycles.samples = 64 if final else 8; SC.cycles.use_adaptive_sampling = True; SC.cycles.use_denoising = True
SC.render.resolution_x, SC.render.resolution_y = (1280, 720) if final else (320, 180); SC.render.image_settings.file_format = 'PNG'; SC.view_settings.view_transform = 'AgX'; SC.view_settings.look = 'None'; SC.view_settings.exposure = 0.0
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); cam.data.lens = 42; cam.data.clip_start = 0.05; cam.data.clip_end = 500; SC.collection.objects.link(cam); SC.camera = cam
VIEWS = {'front-oblique': ((2300, -2700, 900), (-200, 0, 40)), 'rear-oblique': ((-3000, -2500, 950), (-350, 0, 40))}
out = os.path.join(WORK, 'views' if final else 'preview'); os.makedirs(out, exist_ok=True)
for vn, (eye, tgt) in VIEWS.items():
    cam.location = W(eye); cam.rotation_euler = (W(tgt) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    for state in ('before', 'after'):
        for k, o in OBJ.items(): o.hide_render = not k.startswith(state)
        SC.render.filepath = os.path.join(out, 'C03P7_%s_%s.png' % (vn, state)); bpy.ops.render.render(write_still=True); print('P7_RENDER', vn, state)
if final: bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, 'C03_p7_exterior_material.blend'), compress=True, relative_remap=True)
json.dump(REP, open(os.path.join(WORK, 'render-report-%s.json' % MODE), 'w', encoding='utf-8', newline='\n'), indent=1)
print('P7_RENDER_DONE', json.dumps({k: v for k, v in REP.items() if k != 'parts'}), {k: v for k, v in REP['parts'].items() if isinstance(v, dict)})
