# ART-SHIP-C03 candidate-p28-cooling-a-service (Claude): same-camera before / after CPU previews (Blender Cycles CPU), P16 author views aisle / service.
# Scene = the P16 render scene: the latest frozen context meshes with flat slot stand-ins, P8 Deck, the installed P16 Interior + Cooling_B with the
# P8 texture set (Interior slot mat_0003 = protected screens on the flat stand-in), the same P8 CPU cabin lights, exposure, samples, view transform.
# before = installed P16 SM_C03_Cooling_A with the P8 instances; after = the p28 SM_C03_Cooling_A with ONE private material (T_C03_CoolingA_*) on both
# of its slots. Only A changes between the two states. Usage: run_bl.ps1 -Script p28_render.py -ScriptArgs "<work>|<ship dir>|preview|final"
import bpy, sys, os, json, math
from mathutils import Vector
ARGS = sys.argv[sys.argv.index('--') + 1:]; WORK, SHIP, MODE = ARGS[0], ARGS[1], ARGS[2]
CTX = {'candidate-p4-windshield': ['SM_C03_Hull'], 'staging-p0': ['SM_C03_AirlockInnerDoor', 'SM_C03_AirlockStair', 'SM_C03_AirlockStair_Lower', 'SM_C03_CargoDoor_Aft', 'SM_C03_CargoDoor_Fore', 'SM_C03_CargoLift_Platform', 'SM_C03_Glass'],
       'candidate-p1-mechanisms': ['SM_C03_CargoLift_RampAft', 'SM_C03_CargoLift_RampFore', 'SM_C03_CargoLift_RampGround'], 'candidate-p2-lift-support-r1': ['SM_C03_CargoLift_Carriage']}
P8 = os.path.join(SHIP, 'candidate-p8-interior-material'); P16 = os.path.join(SHIP, 'candidate-p16-coldchain-detail')
SLOTS = {'mat_0028': ((0.278, 0.341, 0.369), 0.66, 0.0), 'mat_0004': ((0.612, 0.651, 0.624), 0.72, 0.0), 'mat_0000': ((0.094, 0.141, 0.157), 0.58, 0.0), 'mat_0003': ((0.53, 0.55, 0.55), 0.45, 1.0), 'M_Glass_TwoSided': ((0.03, 0.05, 0.065), 0.06, 0.0)}
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene; lin = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
STAND = {}
for n, (rgb, rough, metal) in SLOTS.items():
    m = bpy.data.materials.new('stand_' + n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*[lin(c) for c in rgb], 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if n == 'M_Glass_TwoSided': b.inputs['Alpha'].default_value = 0.15
    STAND[n] = m
def texmat(name, folder, prefix):
    def img(fn, cs):
        i = bpy.data.images.load(os.path.join(folder, fn), check_existing=True); i.colorspace_settings.name = cs; return i
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'UVMap'
    tb = nt.nodes.new('ShaderNodeTexImage'); tb.image = img(prefix + '_BC.png', 'sRGB'); tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = img(prefix + '_N.png', 'Non-Color'); to = nt.nodes.new('ShaderNodeTexImage'); to.image = img(prefix + '_ORM.png', 'Non-Color')
    for t in (tb, tn, to): t.interpolation = 'Linear'; nt.links.new(uvn.outputs['UV'], t.inputs['Vector'])
    nt.links.new(tb.outputs['Color'], b.inputs['Base Color']); so = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(to.outputs['Color'], so.inputs['Color']); nt.links.new(so.outputs['Green'], b.inputs['Roughness']); nt.links.new(so.outputs['Blue'], b.inputs['Metallic'])
    sn = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(tn.outputs['Color'], sn.inputs['Color']); inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; nt.links.new(sn.outputs['Green'], inv.inputs[1])
    cn = nt.nodes.new('ShaderNodeCombineColor'); nt.links.new(sn.outputs['Red'], cn.inputs['Red']); nt.links.new(inv.outputs[0], cn.inputs['Green']); nt.links.new(sn.outputs['Blue'], cn.inputs['Blue'])
    nm = nt.nodes.new('ShaderNodeNormalMap'); nm.space = 'TANGENT'; nm.uv_map = 'UVMap'; nt.links.new(cn.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal']); return m
P8M = {n: texmat('MI_C03_Interior_' + n, os.path.join(P8, 'textures'), 'T_C03_Interior') for n in ('mat_0028', 'mat_0000', 'mat_0004', 'mat_0003')}
PRIV = texmat('MI_C03_CoolingA', os.path.join(WORK, 'textures'), 'T_C03_CoolingA')
def imp(path, tag):
    before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=path); new = [o for o in bpy.data.objects if o not in before and o.type == 'MESH']; assert len(new) == 1, (path, len(new)); o = new[0]; o.name = tag; return o
def assign(o, table, protect=False, private=None):
    for s in o.material_slots:
        base = s.material.name.split('.')[0]; s.material = private if private else (STAND[base] if (protect and base == 'mat_0003') else table[base])
REP = {'parts': {}, 'threads': 4}
for pkg, names in CTX.items():
    for nm_ in names: o = imp(os.path.join(SHIP, pkg, 'fbx', nm_ + '.fbx'), 'ctx_' + nm_); assign(o, STAND); REP['parts'][nm_] = pkg
o = imp(os.path.join(P8, 'fbx', 'SM_C03_Deck.fbx'), 'ctx_SM_C03_Deck'); assign(o, P8M); REP['parts']['SM_C03_Deck'] = 'candidate-p8-interior-material'
o = imp(os.path.join(P16, 'fbx', 'SM_C03_Interior.fbx'), 'ctx_SM_C03_Interior'); assign(o, P8M, protect=True); REP['parts']['SM_C03_Interior'] = 'candidate-p16-coldchain-detail (installed)'
o = imp(os.path.join(P16, 'fbx', 'SM_C03_Cooling_B.fbx'), 'ctx_SM_C03_Cooling_B'); assign(o, P8M); REP['parts']['SM_C03_Cooling_B'] = 'candidate-p16-coldchain-detail (installed, unchanged)'
OBJ = {'before': imp(os.path.join(P16, 'fbx', 'SM_C03_Cooling_A.fbx'), 'before_A'), 'after': imp(os.path.join(WORK, 'fbx', 'SM_C03_Cooling_A.fbx'), 'after_A')}
assign(OBJ['before'], P8M); assign(OBJ['after'], P8M, private=PRIV)
REP['parts']['SM_C03_Cooling_A'] = {k: sum(len(p.vertices) - 2 for p in o.data.polygons) for k, o in OBJ.items()}
H = bpy.data.objects['ctx_SM_C03_Hull']; MW = H.matrix_world.copy(); W = lambda p: MW @ Vector((p[0], -p[1], p[2])); s = (W((100, 0, 0)) - W((0, 0, 0))).length / 100; um = s * 100
w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.55, 0.60, 0.68, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.8; SC.world = w
LIGHTS = [((x, y, 330), 140.0, 1.2) for x in (-1250, -950, -650, -350, -50) for y in (200, -285)] + [((150, 0, 330), 140.0, 1.2), ((450, 0, 330), 140.0, 1.2), ((780, 0, 330), 90.0, 1.0)]   # P8 / P16 CPU cabin lights
for k, (pos, e, size) in enumerate(LIGHTS):
    L = bpy.data.lights.new('cabin%d' % k, 'AREA'); L.energy = e * um * um; L.size = size * um; L.color = (1.0, 0.95, 0.88); ob = bpy.data.objects.new('cabin%d' % k, L); ob.location = W(pos); SC.collection.objects.link(ob)
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.threads_mode = 'FIXED'; SC.render.threads = 4
try: bpy.context.preferences.addons['cycles'].preferences.compute_device_type = 'NONE'
except Exception: pass
final = MODE == 'final'; SC.cycles.samples = 48 if final else 12; SC.cycles.use_adaptive_sampling = True; SC.cycles.use_denoising = True; SC.cycles.max_bounces = 6
SC.render.resolution_x, SC.render.resolution_y = (1280, 720) if final else (640, 360); SC.render.image_settings.file_format = 'PNG'; SC.view_settings.view_transform = 'AgX'; SC.view_settings.look = 'None'; SC.view_settings.exposure = 0.0
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); cam.data.sensor_fit = 'HORIZONTAL'; cam.data.angle = math.radians(76); cam.data.clip_start = 2 * s; cam.data.clip_end = 30000 * s; SC.collection.objects.link(cam); SC.camera = cam
VIEWS = json.load(open(os.path.join(P16, 'data', 'views.json'), encoding='utf-8'))
def aim(eye, tgt): cam.location = W(eye); cam.rotation_euler = (W(tgt) - cam.location).to_track_quat('-Z', 'Y').to_euler()
out = os.path.join(WORK, 'views' if final else 'preview'); os.makedirs(out, exist_ok=True)
only = ARGS[3].split(',') if len(ARGS) > 3 else list(VIEWS)
for vn in only:
    v = VIEWS[vn]; aim(v['eye'], v['target'])
    for state in ('before', 'after'):
        for k, o in OBJ.items(): o.hide_render = (k != state)
        SC.render.filepath = os.path.join(out, 'C03P28_%s_%s.png' % (vn, state)); bpy.ops.render.render(write_still=True); print('P28_RENDER', vn, state)
REP['views'] = VIEWS; REP['samples'] = SC.cycles.samples; REP['resolution'] = [SC.render.resolution_x, SC.render.resolution_y]
json.dump(REP, open(os.path.join(WORK, 'render-report-%s.json' % MODE), 'w', encoding='utf-8', newline='\n'), indent=1)
print('P28_RENDER_DONE')
