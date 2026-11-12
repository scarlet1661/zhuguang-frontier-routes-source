# ART-SHIP-C03 candidate-p13-boarding-material (Claude): ONE same-camera before / after pair at a normal boarding distance (720p, Cycles CPU).
# Landed: stair at the frozen deployed pose (mechanisms.json airlock_stair t1), gear down with its doors open (m1.json t 0.00, read through the
# frozen P9 source), the installed P7 hull / cargo doors with the P7 maps, everything else with the old flat slot stand-ins. Before = the stair
# parts with their stand-ins, after = the p13 FBX with BC + ORM (flat normal). Same camera, lights (P7 rig), AgX, exposure 0. NOT engine pictures.
# Usage: run_bl.ps1 -Script p13_render.py -ScriptArgs "<work>|<source dir>|preview|final"
import bpy, sys, os, math
import numpy as np
from mathutils import Vector, Matrix
ARGS = sys.argv[sys.argv.index('--') + 1:]; WORK, SRCDIR, MODE = ARGS[0], ARGS[1], ARGS[2]
sys.dont_write_bytecode = True; sys.path.insert(0, SRCDIR); import p13_common as C
SHIP = C.SHIP; sys.path.insert(0, os.path.join(SHIP, 'source-p9-gear-material')); import p9_common as G9            # the P9 source folder (read only): gear poses from m1.json
P7 = os.path.join(SHIP, 'candidate-p7-exterior-material')
SLOTS = {'mat_0028': ((0.278, 0.341, 0.369), 0.66, 0.0), 'mat_0004': ((0.612, 0.651, 0.624), 0.72, 0.0), 'mat_0000': ((0.094, 0.141, 0.157), 0.58, 0.0), 'mat_0003': ((0.53, 0.55, 0.55), 0.45, 1.0), 'M_Glass_TwoSided': ((0.03, 0.05, 0.065), 0.06, 0.0)}
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene; lin = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4; STAND = {}
for n, (rgb, rough, metal) in SLOTS.items():
    m = bpy.data.materials.new('stand_' + n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*[lin(c) for c in rgb], 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal; STAND[n] = m
def texmat(name, bc, orm, nrm=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'UVMap'; T = []
    for path, cs in [(bc, 'sRGB'), (orm, 'Non-Color')] + ([(nrm, 'Non-Color')] if nrm else []):
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(path, check_existing=True); t.image.colorspace_settings.name = cs; nt.links.new(uvn.outputs['UV'], t.inputs['Vector']); T.append(t)
    nt.links.new(T[0].outputs['Color'], b.inputs['Base Color']); so = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(T[1].outputs['Color'], so.inputs['Color']); nt.links.new(so.outputs['Green'], b.inputs['Roughness']); nt.links.new(so.outputs['Blue'], b.inputs['Metallic'])
    if nrm:
        sn = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(T[2].outputs['Color'], sn.inputs['Color']); inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; nt.links.new(sn.outputs['Green'], inv.inputs[1])
        cn = nt.nodes.new('ShaderNodeCombineColor'); nt.links.new(sn.outputs['Red'], cn.inputs['Red']); nt.links.new(inv.outputs[0], cn.inputs['Green']); nt.links.new(sn.outputs['Blue'], cn.inputs['Blue'])
        nm = nt.nodes.new('ShaderNodeNormalMap'); nm.space = 'TANGENT'; nm.uv_map = 'UVMap'; nt.links.new(cn.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    return m
P7M = texmat('P7', os.path.join(P7, 'textures', 'T_C03_Exterior_BC.png'), os.path.join(P7, 'textures', 'T_C03_Exterior_ORM.png'), os.path.join(P7, 'textures', 'T_C03_Exterior_N.png'))
STM = texmat('MI_C03_Stair', os.path.join(WORK, 'textures', 'T_C03_Stair_BC.png'), os.path.join(WORK, 'textures', 'T_C03_Stair_ORM.png'))
def imp(path, tag, table=None, pose=None):
    before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=path); o = [x for x in bpy.data.objects if x not in before and x.type == 'MESH'][0]; o.name = tag
    for s in o.material_slots: s.material = table if isinstance(table, bpy.types.Material) else STAND[s.material.name.split('.')[0]]
    if pose is not None: o.matrix_world = o.matrix_world @ Matrix(pose.tolist())
    return o
for nm in ('SM_C03_Hull', 'SM_C03_CargoDoor_Fore', 'SM_C03_CargoDoor_Aft'): imp(os.path.join(P7, 'fbx', nm + '.fbx'), nm, P7M)
for pkg, nms in (('staging-p0', ['SM_C03_Glass', 'SM_C03_AirlockInnerDoor', 'SM_C03_Deck']), ('candidate-p5-window-liner', ['SM_C03_Interior'])):
    for nm in nms: imp(os.path.join(SHIP, pkg, 'fbx', nm + '.fbx'), nm)
for nm, p in G9.SRC.items(): imp(p, nm)
for nm, p in G9.DOORS.items(): imp(p, nm, pose=G9.raw_matrix(nm, '0.00'))
OBJ = {}
for nm, p in C.SRC.items():
    OBJ['before_' + nm] = imp(p, 'before_' + nm, pose=C.raw_matrix(nm, 't1')); OBJ['after_' + nm] = imp(os.path.join(WORK, 'fbx', nm + '.fbx'), 'after_' + nm, STM, pose=C.raw_matrix(nm, 't1'))
H = bpy.data.objects['SM_C03_Hull']; MW = H.matrix_world.copy(); W = lambda p: MW @ Vector((p[0], -p[1], p[2])); um = (W((100, 0, 0)) - W((0, 0, 0))).length; G = 20000 * um / 100; gz = W((0, 0, -260)).z
gm = bpy.data.meshes.new('ground'); gm.from_pydata([(-G, -G, gz), (G, -G, gz), (G, G, gz), (-G, G, gz)], [], [[0, 1, 2, 3]]); gmat = bpy.data.materials.new('ground'); gmat.use_nodes = True
gmat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.20, 0.205, 0.21, 1); gm.materials.append(gmat); SC.collection.objects.link(bpy.data.objects.new('ground', gm))
w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.42, 0.44, 0.46, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.45; SC.world = w
for k, (pos, e, size) in enumerate((((600, -900, 2400), 3.0e4, 15.0), ((-1800, 1400, 1500), 1.0e4, 20.0), ((2200, 600, 900), 0.8e4, 12.0))):   # the P7 exterior rig
    L = bpy.data.lights.new('L%d' % k, 'AREA'); L.energy = e * um * um; L.size = size * um; o = bpy.data.objects.new('L%d' % k, L); o.location = W(pos); o.rotation_euler = (W((-300, 0, 0)) - o.location).to_track_quat('-Z', 'Y').to_euler(); SC.collection.objects.link(o)
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'
try: bpy.context.preferences.addons['cycles'].preferences.compute_device_type = 'NONE'
except Exception: pass
final = MODE == 'final'; SC.cycles.samples = 64 if final else 8; SC.cycles.use_denoising = True; SC.render.resolution_x, SC.render.resolution_y = (1280, 720) if final else (320, 180); SC.render.image_settings.file_format = 'PNG'; SC.view_settings.view_transform = 'AgX'
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); cam.data.lens = 30; cam.data.clip_start = 0.05; cam.data.clip_end = 500; SC.collection.objects.link(cam); SC.camera = cam
cam.location = W((-260, 1020, -100)); cam.rotation_euler = (W((170, 560, -110)) - cam.location).to_track_quat('-Z', 'Y').to_euler()   # standing on the ground (eye 160 cm), about 6 m from the stair foot
out = os.path.join(WORK, 'views' if final else 'preview'); os.makedirs(out, exist_ok=True)
for state in ('before', 'after'):
    for k, o in OBJ.items(): o.hide_render = not k.startswith(state)
    SC.render.filepath = os.path.join(out, 'C03P13_boarding_%s_CPU.png' % state); bpy.ops.render.render(write_still=True); print('P13_RENDER', state)
if final:
    for i in bpy.data.images:
        if i.name.startswith('T_C03_Stair_'): i.filepath = '//../textures/' + i.name
    os.makedirs(os.path.join(WORK, 'blend'), exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, 'blend', 'C03_p13_airstair_material.blend'), compress=True, relative_remap=False)
