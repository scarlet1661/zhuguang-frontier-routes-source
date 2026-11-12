# ART-SHIP-C03 candidate-p9-gear-material (Claude): step 4 - two before / after CPU pairs, landed: the whole ship at normal distance and a
# mid shot of the main left gear. Imported with Blender's own FBX importer; the six gear doors are posed open with their frozen m1.json t 0.00
# matrices (the drawn doors are closed), gear parts at identity (= deployed). Before = the locked P1 parts with the old flat slot stand-ins;
# after = the p9 FBX with BC + ORM through a stand-in of the suggested private parent (flat normal, AO not applied: Cycles computes its own).
# Everything else (P4 hull, glass, doors, stair, lift) uses the same stand-ins in both states; same cameras, lights, exposure. CPU preview only.
# Usage: run_bl.ps1 -Script p9_render.py -ScriptArgs "<work>|<source dir>|preview|final"
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix
ARGS = sys.argv[sys.argv.index('--') + 1:]; WORK, SRCDIR, MODE = ARGS[0], ARGS[1], ARGS[2]
sys.dont_write_bytecode = True; sys.path.insert(0, SRCDIR); import p9_common as C
SHIP = C.SHIP
CTX = {'candidate-p4-windshield': ['SM_C03_Hull'], 'staging-p0': ['SM_C03_AirlockInnerDoor', 'SM_C03_AirlockStair', 'SM_C03_AirlockStair_Lower', 'SM_C03_CargoDoor_Aft', 'SM_C03_CargoDoor_Fore', 'SM_C03_CargoLift_Platform', 'SM_C03_Glass', 'SM_C03_Deck', 'SM_C03_Cooling_A', 'SM_C03_Cooling_B'],
       'candidate-p5-window-liner': ['SM_C03_Interior'], 'candidate-p1-mechanisms': ['SM_C03_CargoLift_RampAft', 'SM_C03_CargoLift_RampFore', 'SM_C03_CargoLift_RampGround']}
SLOTS = {'mat_0028': ((0.278, 0.341, 0.369), 0.66, 0.0), 'mat_0004': ((0.612, 0.651, 0.624), 0.72, 0.0), 'mat_0000': ((0.094, 0.141, 0.157), 0.58, 0.0), 'mat_0003': ((0.53, 0.55, 0.55), 0.45, 1.0), 'M_Glass_TwoSided': ((0.03, 0.05, 0.065), 0.06, 0.0)}
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene; lin = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
STAND = {}
for n, (rgb, rough, metal) in SLOTS.items():
    m = bpy.data.materials.new('stand_' + n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*[lin(c) for c in rgb], 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if n == 'M_Glass_TwoSided': b.inputs['Alpha'].default_value = 0.15
    STAND[n] = m
TEX = os.path.join(WORK, 'textures'); NEWM = {}
def img(fn, cs):
    i = bpy.data.images.load(os.path.join(TEX, fn), check_existing=True); i.colorspace_settings.name = cs; return i
for inst in ('MI_C03_Gear_Strut', 'MI_C03_Gear_Rod', 'MI_C03_Gear_Pad'):
    m = bpy.data.materials.new(inst); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'UVMap'
    tb = nt.nodes.new('ShaderNodeTexImage'); tb.image = img('T_C03_Gear_BC.png', 'sRGB'); to = nt.nodes.new('ShaderNodeTexImage'); to.image = img('T_C03_Gear_ORM.png', 'Non-Color')
    for t in (tb, to): t.interpolation = 'Linear'; nt.links.new(uvn.outputs['UV'], t.inputs['Vector'])
    nt.links.new(tb.outputs['Color'], b.inputs['Base Color']); so = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(to.outputs['Color'], so.inputs['Color']); nt.links.new(so.outputs['Green'], b.inputs['Roughness']); nt.links.new(so.outputs['Blue'], b.inputs['Metallic']); NEWM[inst] = m
def inst_of(mesh, slot):
    if slot == 'mat_0000': return 'MI_C03_Gear_Pad'
    return 'MI_C03_Gear_Strut' if mesh.endswith('_Outer') else 'MI_C03_Gear_Rod'                  # Inner rod / yoke and the nose pad lug
def imp(path, tag):
    before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=path); new = [o for o in bpy.data.objects if o not in before and o.type == 'MESH']; assert len(new) == 1, (path, len(new)); o = new[0]; o.name = tag; return o
def stand(o):
    for s in o.material_slots: s.material = STAND[s.material.name.split('.')[0]]
REP = {'parts': {}}; OBJ = {}
for pkg, names in CTX.items():
    for nm_ in names: o = imp(os.path.join(SHIP, pkg, 'fbx', nm_ + '.fbx'), 'ctx_' + nm_); stand(o)
for nm_, path in C.DOORS.items():
    o = imp(path, 'ctx_' + nm_); stand(o); o.matrix_world = o.matrix_world @ Matrix(C.raw_matrix(nm_, '0.00').tolist())
for k, path in C.SRC.items():
    o = imp(path, 'before_' + k); stand(o); OBJ['before_' + k] = o
    o = imp(os.path.join(WORK, 'fbx', k + '.fbx'), 'after_' + k)
    for s in o.material_slots: s.material = NEWM[inst_of(k, s.material.name.split('.')[0])]
    OBJ['after_' + k] = o; uv = np.zeros(len(o.data.loops) * 2); o.data.uv_layers['UVMap'].data.foreach_get('uv', uv); ref = np.load(os.path.join(WORK, 'uv0_%s.npy' % k))
    REP['parts'][k] = {'importedLoops': len(o.data.loops), 'uv0MaxDiffVsAtlas': float(np.abs(uv.reshape(-1, 2) - ref).max()) if len(ref) * 2 == len(uv) else 'loop count differs'}
H = bpy.data.objects['ctx_SM_C03_Hull']; MW = H.matrix_world.copy(); W = lambda p: MW @ Vector((p[0], -p[1], p[2])); s = (W((100, 0, 0)) - W((0, 0, 0))).length / 100; um = s * 100; G = 20000 * s; gz = W((0, 0, -260)).z
gm = bpy.data.meshes.new('ground'); gm.from_pydata([(-G, -G, gz), (G, -G, gz), (G, G, gz), (-G, G, gz)], [], [[0, 1, 2, 3]]); gmat = bpy.data.materials.new('ground'); gmat.use_nodes = True
gmat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.20, 0.205, 0.21, 1); gmat.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.8; gm.materials.append(gmat); SC.collection.objects.link(bpy.data.objects.new('ground', gm))
w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.42, 0.44, 0.46, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.45; SC.world = w
for k, (pos, e, size) in enumerate((((600, -900, 2400), 3.0e4, 15.0), ((-1800, 1400, 1500), 1.0e4, 20.0), ((2200, 600, 900), 0.8e4, 12.0))):   # the P7 exterior rig (watts / metres at metre scale)
    L = bpy.data.lights.new('L%d' % k, 'AREA'); L.energy = e * um * um; L.size = size * um; o = bpy.data.objects.new('L%d' % k, L); o.location = W(pos); o.rotation_euler = (W((-300, 0, 0)) - o.location).to_track_quat('-Z', 'Y').to_euler(); SC.collection.objects.link(o)
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'
try: bpy.context.preferences.addons['cycles'].preferences.compute_device_type = 'NONE'
except Exception: pass
final = MODE == 'final'; SC.cycles.samples = 64 if final else 8; SC.cycles.use_adaptive_sampling = True; SC.cycles.use_denoising = True
SC.render.resolution_x, SC.render.resolution_y = (1280, 720) if final else (320, 180); SC.render.image_settings.file_format = 'PNG'; SC.view_settings.view_transform = 'AgX'; SC.view_settings.look = 'None'; SC.view_settings.exposure = 0.0
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); cam.data.clip_start = 0.05; cam.data.clip_end = 500; SC.collection.objects.link(cam); SC.camera = cam
VIEWS = {'whole-ship-landed': ((2300, -2700, 900), (-200, 0, 40), 42), 'main-gear-mid': ((-1020, -880, -170), (-1300, -330, -170), 40)}
out = os.path.join(WORK, 'views' if final else 'preview'); os.makedirs(out, exist_ok=True)
for vn, (eye, tgt, lens) in VIEWS.items():
    cam.data.lens = lens; cam.location = W(eye); cam.rotation_euler = (W(tgt) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    for state in ('before', 'after'):
        for k, o in OBJ.items(): o.hide_render = not k.startswith(state)
        SC.render.filepath = os.path.join(out, 'C03P9_%s_%s.png' % (vn, state)); bpy.ops.render.render(write_still=True); print('P9_RENDER', vn, state)
if final:
    os.makedirs(os.path.join(WORK, 'blend'), exist_ok=True)
    for i in bpy.data.images:
        if i.name.startswith('T_C03_Gear_'): i.filepath = '//../textures/' + i.name
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, 'blend', 'C03_p9_gear_material.blend'), compress=True, relative_remap=False)
json.dump(REP, open(os.path.join(WORK, 'render-report-%s.json' % MODE), 'w', encoding='utf-8', newline='\n'), indent=1)
print('P9_RENDER_DONE', {k: v for k, v in REP['parts'].items()})
