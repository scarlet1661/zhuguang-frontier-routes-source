# ART-SHIP-C03 candidate-p22-cockpit-surfaces (Claude, MAIN516): two same-camera before / after CPU pairs at 720p (the P17 approach and seated views).
# Before = installed P17 SM_C03_Interior with the P8 texture set on every slot. After = P22 SM_C03_Interior (only UV0 of the moved faces differs) with
# the private P22 set on mat_0028 and the P8 set on mat_0004 / mat_0000, i.e. the private-instance binding. Interior mat_0003 (the 18 screen-box faces)
# keeps the flat stand-in in both states, as in P8 / P16 / P17. Context: installed P18r1 hull, staging-p0 glass / doors / airlock, P16 cooling, P8 deck.
# P8 CPU cabin lights (incl. the cockpit light), AgX, exposure 0, Cycles CPU 4 threads. Usage: run_bl.ps1 -Script p22_render.py -ScriptArgs "<work>|<ship>|preview|final"
import bpy, sys, os, json, math
from mathutils import Vector
ARGS = sys.argv[sys.argv.index('--') + 1:]; WORK, SHIP, MODE = ARGS[0], ARGS[1], ARGS[2]
CTX = {'candidate-p18-hull-nozzles-r1': ['SM_C03_Hull'], 'staging-p0': ['SM_C03_AirlockInnerDoor', 'SM_C03_AirlockStair', 'SM_C03_AirlockStair_Lower', 'SM_C03_Glass'], 'candidate-p7-exterior-material': ['SM_C03_CargoDoor_Aft', 'SM_C03_CargoDoor_Fore'],
       'candidate-p16-coldchain-detail': ['SM_C03_Cooling_A', 'SM_C03_Cooling_B'], 'candidate-p8-interior-material': ['SM_C03_Deck']}
P8 = os.path.join(SHIP, 'candidate-p8-interior-material'); P17 = os.path.join(SHIP, 'candidate-p17-cockpit-detail')
SLOTS = {'mat_0028': ((0.278, 0.341, 0.369), 0.66, 0.0), 'mat_0004': ((0.612, 0.651, 0.624), 0.72, 0.0), 'mat_0000': ((0.094, 0.141, 0.157), 0.58, 0.0), 'mat_0003': ((0.53, 0.55, 0.55), 0.45, 1.0), 'M_Glass_TwoSided': ((0.03, 0.05, 0.065), 0.06, 0.0)}
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene; lin = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
STAND = {}
for n, (rgb, rough, metal) in SLOTS.items():
    m = bpy.data.materials.new('stand_' + n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*[lin(c) for c in rgb], 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if n == 'M_Glass_TwoSided': b.inputs['Alpha'].default_value = 0.15
    STAND[n] = m
def texmat(name, d):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'UVMap'; T = []
    for fn, cs in (('T_C03_Interior_BC.png', 'sRGB'), ('T_C03_Interior_N.png', 'Non-Color'), ('T_C03_Interior_ORM.png', 'Non-Color')):
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(d, fn), check_existing=True); t.image.colorspace_settings.name = cs; t.interpolation = 'Linear'; nt.links.new(uvn.outputs['UV'], t.inputs['Vector']); T.append(t)
    tb, tn, to = T; nt.links.new(tb.outputs['Color'], b.inputs['Base Color']); so = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(to.outputs['Color'], so.inputs['Color']); nt.links.new(so.outputs['Green'], b.inputs['Roughness']); nt.links.new(so.outputs['Blue'], b.inputs['Metallic'])
    sn = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(tn.outputs['Color'], sn.inputs['Color']); inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; nt.links.new(sn.outputs['Green'], inv.inputs[1])
    cn = nt.nodes.new('ShaderNodeCombineColor'); nt.links.new(sn.outputs['Red'], cn.inputs['Red']); nt.links.new(inv.outputs[0], cn.inputs['Green']); nt.links.new(sn.outputs['Blue'], cn.inputs['Blue'])
    nm = nt.nodes.new('ShaderNodeNormalMap'); nm.space = 'TANGENT'; nm.uv_map = 'UVMap'; nt.links.new(cn.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal']); return m
P8M = texmat('MI_C03_Interior_P8', os.path.join(P8, 'textures')); P22M = texmat('MI_C03_P22_Interior_mat_0028', os.path.join(WORK, 'textures'))
def imp(path, tag):
    before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=path); new = [o for o in bpy.data.objects if o not in before and o.type == 'MESH']; assert len(new) == 1, (path, len(new)); o = new[0]; o.name = tag; return o
def assign(o, fn):
    for s in o.material_slots: s.material = fn(s.material.name.split('.')[0])
for pkg, names in CTX.items():
    for nm_ in names: assign(imp(os.path.join(SHIP, pkg, 'fbx', nm_ + '.fbx'), 'ctx_' + nm_), (lambda b: P8M) if nm_ in ('SM_C03_Cooling_A', 'SM_C03_Cooling_B', 'SM_C03_Deck') else (lambda b: STAND.get(b, STAND['mat_0028'])))
OBJ = {'before': imp(os.path.join(P17, 'fbx', 'SM_C03_Interior.fbx'), 'before'), 'after': imp(os.path.join(WORK, 'fbx', 'SM_C03_Interior.fbx'), 'after')}
assign(OBJ['before'], lambda b: STAND['mat_0003'] if b == 'mat_0003' else P8M)
assign(OBJ['after'], lambda b: STAND['mat_0003'] if b == 'mat_0003' else (P22M if b == 'mat_0028' else P8M))
H = bpy.data.objects['ctx_SM_C03_Hull']; MW = H.matrix_world.copy(); W = lambda p: MW @ Vector((p[0], -p[1], p[2])); s = (W((100, 0, 0)) - W((0, 0, 0))).length / 100; um = s * 100
w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.55, 0.60, 0.68, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.8; SC.world = w
LIGHTS = [((x, y, 330), 140.0, 1.2) for x in (-1250, -950, -650, -350, -50) for y in (200, -285)] + [((150, 0, 330), 140.0, 1.2), ((450, 0, 330), 140.0, 1.2), ((780, 0, 330), 90.0, 1.0)]   # the P8 CPU cabin lights, unchanged
for k, (pos, e, size) in enumerate(LIGHTS):
    L = bpy.data.lights.new('cabin%d' % k, 'AREA'); L.energy = e * um * um; L.size = size * um; L.color = (1.0, 0.95, 0.88); ob = bpy.data.objects.new('cabin%d' % k, L); ob.location = W(pos); ob.rotation_euler = (0, 0, 0); SC.collection.objects.link(ob)
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.threads_mode = 'FIXED'; SC.render.threads = 4
try: bpy.context.preferences.addons['cycles'].preferences.compute_device_type = 'NONE'
except Exception: pass
final = MODE == 'final'; SC.cycles.samples = 96 if final else 12; SC.cycles.use_adaptive_sampling = True; SC.cycles.use_denoising = True; SC.cycles.max_bounces = 6
SC.render.resolution_x, SC.render.resolution_y = (1280, 720) if final else (640, 360); SC.render.image_settings.file_format = 'PNG'; SC.view_settings.view_transform = 'AgX'; SC.view_settings.look = 'None'; SC.view_settings.exposure = 0.0
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); cam.data.sensor_fit = 'HORIZONTAL'; cam.data.angle = math.radians(76); cam.data.clip_start = 2 * s; cam.data.clip_end = 30000 * s; SC.collection.objects.link(cam); SC.camera = cam
VIEWS = json.load(open(os.path.join(WORK, 'views.json'), encoding='utf-8-sig'))
out = os.path.join(WORK, 'views' if final else 'preview'); os.makedirs(out, exist_ok=True)
for vn, v in VIEWS.items():
    cam.location = W(v['eye']); cam.rotation_euler = (W(v['target']) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    for state in ('before', 'after'):
        for k, o in OBJ.items(): o.hide_render = k != state
        SC.render.filepath = os.path.join(out, 'C03P22_%s_%s.png' % (vn, state)); bpy.ops.render.render(write_still=True); print('P22_RENDER', vn, state)
if final:
    os.makedirs(os.path.join(WORK, 'blend'), exist_ok=True)
    for i in bpy.data.images:
        if i.filepath.startswith(P8): i.filepath = '//../../candidate-p8-interior-material/textures/' + os.path.basename(i.filepath)
        elif i.filepath.startswith(WORK): i.filepath = '//../textures/' + os.path.basename(i.filepath)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, 'blend', 'C03_p22_cockpit_surfaces.blend'), compress=True, relative_remap=False)
json.dump({'views': VIEWS, 'threads': 4, 'samples': SC.cycles.samples}, open(os.path.join(WORK, 'render-report-%s.json' % MODE), 'w', encoding='utf-8', newline='\n'), indent=1)
print('P22_RENDER_DONE')
