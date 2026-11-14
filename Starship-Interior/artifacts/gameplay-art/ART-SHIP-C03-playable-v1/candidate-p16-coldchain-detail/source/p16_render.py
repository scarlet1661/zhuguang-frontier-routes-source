# ART-SHIP-C03 candidate-p16-coldchain-detail (Claude, MAIN509): step 3 - two same-camera before / after CPU pairs at 720p (contract views).
# Before = the installed P8 FBX (Cooling_A / B, Interior, Deck) with the P8 texture set; after = the p16 FBX for the three changed meshes + the same
# P8 Deck, the same texture set and the same material stand-in (BaseColor, DirectX normal with green flipped back, ORM G / B). The protected Interior
# slot mat_0003 (three screens + supports) keeps the flat stand-in in both states, exactly as the P8 renders. Everything else = the latest frozen FBX
# with the P8 slot stand-ins in both states. Same lights, exposure, samples, view transform. Cycles CPU, 4 threads.
# Also: one ray per pixel at 320 x 180 from each camera in the after state -> what is hit (changed mesh faces / other), eye clearance.
# Usage: run_bl.ps1 -Script p16_render.py -ScriptArgs "<work>|<ship dir>|preview|final"
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector
ARGS = sys.argv[sys.argv.index('--') + 1:]; WORK, SHIP, MODE = ARGS[0], ARGS[1], ARGS[2]
CTX = {'candidate-p4-windshield': ['SM_C03_Hull'], 'staging-p0': ['SM_C03_AirlockInnerDoor', 'SM_C03_AirlockStair', 'SM_C03_AirlockStair_Lower', 'SM_C03_CargoDoor_Aft', 'SM_C03_CargoDoor_Fore', 'SM_C03_CargoLift_Platform', 'SM_C03_Glass'],
       'candidate-p1-mechanisms': ['SM_C03_CargoLift_RampAft', 'SM_C03_CargoLift_RampFore', 'SM_C03_CargoLift_RampGround'], 'candidate-p2-lift-support-r1': ['SM_C03_CargoLift_Carriage']}
P8 = os.path.join(SHIP, 'candidate-p8-interior-material'); CHG = ['SM_C03_Cooling_A', 'SM_C03_Cooling_B', 'SM_C03_Interior']
SLOTS = {'mat_0028': ((0.278, 0.341, 0.369), 0.66, 0.0), 'mat_0004': ((0.612, 0.651, 0.624), 0.72, 0.0), 'mat_0000': ((0.094, 0.141, 0.157), 0.58, 0.0), 'mat_0003': ((0.53, 0.55, 0.55), 0.45, 1.0), 'M_Glass_TwoSided': ((0.03, 0.05, 0.065), 0.06, 0.0)}
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene; lin = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
STAND = {}
for n, (rgb, rough, metal) in SLOTS.items():
    m = bpy.data.materials.new('stand_' + n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*[lin(c) for c in rgb], 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if n == 'M_Glass_TwoSided': b.inputs['Alpha'].default_value = 0.15
    STAND[n] = m
TEX = os.path.join(P8, 'textures'); P8M = {}
def img(fn, cs):
    i = bpy.data.images.load(os.path.join(TEX, fn), check_existing=True); i.colorspace_settings.name = cs; return i
for n in ('mat_0028', 'mat_0000', 'mat_0004', 'mat_0003'):
    m = bpy.data.materials.new('MI_C03_Interior_' + n); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'UVMap'
    tb = nt.nodes.new('ShaderNodeTexImage'); tb.image = img('T_C03_Interior_BC.png', 'sRGB'); tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = img('T_C03_Interior_N.png', 'Non-Color'); to = nt.nodes.new('ShaderNodeTexImage'); to.image = img('T_C03_Interior_ORM.png', 'Non-Color')
    for t in (tb, tn, to): t.interpolation = 'Linear'; nt.links.new(uvn.outputs['UV'], t.inputs['Vector'])
    nt.links.new(tb.outputs['Color'], b.inputs['Base Color']); so = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(to.outputs['Color'], so.inputs['Color']); nt.links.new(so.outputs['Green'], b.inputs['Roughness']); nt.links.new(so.outputs['Blue'], b.inputs['Metallic'])
    sn = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(tn.outputs['Color'], sn.inputs['Color']); inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; nt.links.new(sn.outputs['Green'], inv.inputs[1])
    cn = nt.nodes.new('ShaderNodeCombineColor'); nt.links.new(sn.outputs['Red'], cn.inputs['Red']); nt.links.new(inv.outputs[0], cn.inputs['Green']); nt.links.new(sn.outputs['Blue'], cn.inputs['Blue'])
    nm = nt.nodes.new('ShaderNodeNormalMap'); nm.space = 'TANGENT'; nm.uv_map = 'UVMap'; nt.links.new(cn.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal']); P8M[n] = m
def imp(path, tag):
    before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=path); new = [o for o in bpy.data.objects if o not in before and o.type == 'MESH']; assert len(new) == 1, (path, len(new)); o = new[0]; o.name = tag; return o
def assign(o, table, protect=False):
    for s in o.material_slots:
        base = s.material.name.split('.')[0]; s.material = STAND[base] if (protect and base == 'mat_0003') else table[base]
OBJ = {}; REP = {'parts': {}, 'threads': 4}
for pkg, names in CTX.items():
    for nm_ in names: o = imp(os.path.join(SHIP, pkg, 'fbx', nm_ + '.fbx'), 'ctx_' + nm_); assign(o, STAND); REP['parts'][nm_] = pkg
o = imp(os.path.join(P8, 'fbx', 'SM_C03_Deck.fbx'), 'ctx_SM_C03_Deck'); assign(o, P8M); REP['parts']['SM_C03_Deck'] = 'candidate-p8-interior-material (both states)'
for k in CHG:
    o = imp(os.path.join(P8, 'fbx', k + '.fbx'), 'before_' + k); assign(o, P8M, protect=(k == 'SM_C03_Interior')); OBJ['before_' + k] = o
    o = imp(os.path.join(WORK, 'fbx', k + '.fbx'), 'after_' + k); assign(o, P8M, protect=(k == 'SM_C03_Interior')); OBJ['after_' + k] = o
    REP['parts'][k] = {'beforeTris': sum(len(p.vertices) - 2 for p in OBJ['before_' + k].data.polygons), 'afterTris': sum(len(p.vertices) - 2 for p in o.data.polygons)}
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
VIEWS = json.load(open(os.path.join(WORK, 'views.json'), encoding='utf-8'))
def aim(eye, tgt): cam.location = W(eye); cam.rotation_euler = (W(tgt) - cam.location).to_track_quat('-Z', 'Y').to_euler()
out = os.path.join(WORK, 'views' if final else 'preview'); os.makedirs(out, exist_ok=True)
for k, o in OBJ.items(): o.hide_render = o.hide_viewport = not k.startswith('after')
bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); cov = {}
for vn, v in VIEWS.items():
    aim(v['eye'], v['target']); bpy.context.view_layer.update(); mw = cam.matrix_world; th = math.tan(cam.data.angle / 2); tv = th * 9 / 16; cnt = {}; mask = np.zeros((180, 320), np.int8)
    near = min((SC.ray_cast(dg, cam.location, Vector(d))[1] - cam.location).length / s for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)) if SC.ray_cast(dg, cam.location, Vector(d))[0])
    for j in range(180):
        for i in range(320):
            d = (mw.to_3x3() @ Vector((((i + .5) / 320 * 2 - 1) * th, -(((j + .5) / 180 * 2 - 1) * tv), -1))).normalized()
            hit, loc, nrm, fi, ob, _ = SC.ray_cast(dg, cam.location, d); key = ob.name[6:] if hit and ob.name.startswith('after_') else ('other' if hit else 'nothing')
            cnt[key] = cnt.get(key, 0) + 1; mask[j, i] = 1 + CHG.index(key) if key in CHG else 0
    np.save(os.path.join(WORK, 'mask-%s.npy' % vn), mask); cov[vn] = {'pixels320x180': cnt, 'nearestSurfaceFromEyeCm': round(near, 1)}
REP['coverage'] = cov
for vn, v in VIEWS.items():
    aim(v['eye'], v['target'])
    for state in ('before', 'after'):
        for k, o in OBJ.items(): o.hide_render = not k.startswith(state)
        SC.render.filepath = os.path.join(out, 'C03P16_%s_%s.png' % (vn, state)); bpy.ops.render.render(write_still=True); print('P16_RENDER', vn, state)
for k, o in OBJ.items(): o.hide_viewport = False
if final:
    os.makedirs(os.path.join(WORK, 'blend'), exist_ok=True)
    for i in bpy.data.images:
        if i.name.startswith('T_C03_Interior_'): i.filepath = '//../../candidate-p8-interior-material/textures/' + i.name
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, 'blend', 'C03_p16_coldchain_detail.blend'), compress=True, relative_remap=False)
json.dump(REP, open(os.path.join(WORK, 'render-report-%s.json' % MODE), 'w', encoding='utf-8', newline='\n'), indent=1)
print('P16_RENDER_DONE', json.dumps(REP['coverage']))
