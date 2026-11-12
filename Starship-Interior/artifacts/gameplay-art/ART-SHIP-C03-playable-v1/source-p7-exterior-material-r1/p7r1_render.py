# ART-SHIP-C03 candidate-p7-exterior-material-r1 (Claude): ONE same-camera before / after pair of the two cargo doors (720p, Cycles CPU).
# Geometry = the frozen P7 Hull and doors (unchanged); before = frozen P7 BC / N / ORM, after = r1 BC / ORM + the same frozen N. Same stand-in
# parent as P7 (flat colour from BC, ORM G / B, DirectX normal with green flipped back), the P7 light rig, AgX, exposure 0. NOT engine pictures.
# Usage: run_bl.ps1 -Script p7r1_render.py -ScriptArgs "<work>|<ship dir>|preview|final"
import bpy, sys, os, math
from mathutils import Vector
ARGS = sys.argv[sys.argv.index('--') + 1:]; WORK, SHIP, MODE = ARGS[0], ARGS[1], ARGS[2]; P7 = os.path.join(SHIP, 'candidate-p7-exterior-material')
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene
def mat(name, bc, orm, nrm):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'UVMap'; T = []
    for path, cs in ((bc, 'sRGB'), (orm, 'Non-Color'), (nrm, 'Non-Color')):
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(path); t.image.colorspace_settings.name = cs; t.interpolation = 'Linear'; nt.links.new(uvn.outputs['UV'], t.inputs['Vector']); T.append(t)
    nt.links.new(T[0].outputs['Color'], b.inputs['Base Color']); so = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(T[1].outputs['Color'], so.inputs['Color']); nt.links.new(so.outputs['Green'], b.inputs['Roughness']); nt.links.new(so.outputs['Blue'], b.inputs['Metallic'])
    sn = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(T[2].outputs['Color'], sn.inputs['Color']); inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; nt.links.new(sn.outputs['Green'], inv.inputs[1])
    cn = nt.nodes.new('ShaderNodeCombineColor'); nt.links.new(sn.outputs['Red'], cn.inputs['Red']); nt.links.new(inv.outputs[0], cn.inputs['Green']); nt.links.new(sn.outputs['Blue'], cn.inputs['Blue'])
    nm = nt.nodes.new('ShaderNodeNormalMap'); nm.space = 'TANGENT'; nm.uv_map = 'UVMap'; nt.links.new(cn.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal']); return m
TX = lambda d, f: os.path.join(d, 'textures', f)
MAT = {'before': mat('P7', TX(P7, 'T_C03_Exterior_BC.png'), TX(P7, 'T_C03_Exterior_ORM.png'), TX(P7, 'T_C03_Exterior_N.png')), 'after': mat('P7r1', TX(WORK, 'T_C03_Exterior_BC.png'), TX(WORK, 'T_C03_Exterior_ORM.png'), TX(P7, 'T_C03_Exterior_N.png'))}
OBJ = []
for nm in ('SM_C03_Hull', 'SM_C03_CargoDoor_Fore', 'SM_C03_CargoDoor_Aft'):
    before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=os.path.join(P7, 'fbx', nm + '.fbx')); o = [x for x in bpy.data.objects if x not in before and x.type == 'MESH'][0]; o.name = nm; OBJ.append(o)
stand = bpy.data.materials.new('glass'); stand.use_nodes = True; stand.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.002, 0.004, 0.006, 1)
before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=os.path.join(SHIP, 'staging-p0', 'fbx', 'SM_C03_Glass.fbx')); g = [x for x in bpy.data.objects if x not in before and x.type == 'MESH'][0]; g.material_slots[0].material = stand
MW = OBJ[0].matrix_world.copy(); W = lambda p: MW @ Vector((p[0], -p[1], p[2])); um = (W((100, 0, 0)) - W((0, 0, 0))).length; G = 20000 * um / 100; gz = W((0, 0, -260)).z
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
cam.location = W((-575, -1260, 40)); cam.rotation_euler = (W((-575, -470, 70)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
out = os.path.join(WORK, 'views' if final else 'preview'); os.makedirs(out, exist_ok=True)
for state in ('before', 'after'):
    for o in OBJ:
        for s in o.material_slots: s.material = MAT[state]
    SC.render.filepath = os.path.join(out, 'C03P7r1_doors_%s_CPU.png' % state); bpy.ops.render.render(write_still=True); print('P7R1_RENDER', state)
