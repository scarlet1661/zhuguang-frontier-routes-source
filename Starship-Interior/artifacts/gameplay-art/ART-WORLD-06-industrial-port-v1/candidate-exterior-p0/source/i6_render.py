# ART-WORLD-06 industrial port (Claude, MAIN495 item 1): CPU before / after of the industrial port (= the 北辰 layout the runtime copies).
# Scene and look copied from WORLD-04 material-p1 w07_blend.py: the frozen staging-p0 assembly (34 author instances + 7 reused WORLD-02 LOD2
# units), reference pad and ship boxes, sun / world / AgX / samples of the frozen staging-p0 arrival frame. Before = every piece in the flat grey
# preview colours of staging-p0 (the installed grey M_Industrial instances show light grey in MAIN492 industrial-port.png); after = the six private
# variants with the new set (BaseColor x tint, ORM roughness, DirectX normal), everything else unchanged. Two groups:
#   approach - the frozen staging-p0 arrival camera (eye (-26000, -2600, 2400) -> (3000, 5200, 1700), 62 deg);
#   berth    - a raised view over the docked ship toward terminal / tower / cargo bays, framed after MAIN492 industrial-port.png (no camera record exists).
# Usage: run_bl.ps1 -Script i6_render.py -ScriptArgs "<work>|<source dir>|<attempt tag>|preview|final"
import bpy, sys, os, json, math, time
import numpy as np
from mathutils import Matrix, Vector
ARGS = sys.argv[sys.argv.index('--') + 1:]; WORK, SRCDIR, TAG, MODE = ARGS[:4]; sys.dont_write_bytecode = True; sys.path.insert(0, SRCDIR); import i6_common as C
T0 = time.time(); EXP0 = C.jl(os.path.join(C.W4, 'data', 'export.json')); V0 = next(f for f in EXP0['frames'] if f['view'] == 'arrival' and f.get('site', 'outer_hub') == 'outer_hub')
CAMS = {'approach': (V0['eyeUeCm'], V0['targetUeCm'], V0['fovH']), 'berth': ([-9000, -2500, 5500], [500, 10500, 1200], 60)}
VARIANT = {p: 'SM_W06_Industrial_' + p.split('_')[-1] for p in C.PIECES}
PS = Matrix(((0, 1, 0), (1, 0, 0), (0, 0, 1)))
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
def imp(path):
    before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=path); new = [o for o in bpy.data.objects if o not in before and o.type == 'MESH']; assert len(new) == 1; me = new[0].data
    for o in [o for o in bpy.data.objects if o not in before]: bpy.data.objects.remove(o)
    for i, m in enumerate(list(me.materials)):
        base = m.name.split('.')[0]; c = bpy.data.materials.get(base)
        if c is None: m.name = base
        elif c is not m: me.materials[i] = c
    return me
def lin(c): return [((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c]
def flat(name, col):
    m = bpy.data.materials.get(name)
    if not m: m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = 0.72
    return m
IMG = {}
def img(fn, cs):
    if fn not in IMG: IMG[fn] = bpy.data.images.load(os.path.join(WORK, 'textures', fn)); IMG[fn].colorspace_settings.name = cs
    return IMG[fn]
def textured(name, tint=(1, 1, 1), rough_scale=1.0, nstrength=1.0):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; uv = nt.nodes.new('ShaderNodeUVMap')
    def tex(fn, cs): n = nt.nodes.new('ShaderNodeTexImage'); n.image = img(fn, cs); nt.links.new(uv.outputs['UV'], n.inputs['Vector']); return n
    bc = tex('T_W06_Industrial_BC.png', 'sRGB'); mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1.0; nt.links.new(bc.outputs['Color'], mul.inputs['A']); mul.inputs['B'].default_value = (*lin(tint), 1)
    nt.links.new(mul.outputs['Result'], b.inputs['Base Color']); orm = tex('T_W06_Industrial_ORM.png', 'Non-Color'); sep = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(orm.outputs['Color'], sep.inputs['Color'])
    rm = nt.nodes.new('ShaderNodeMath'); rm.operation = 'MULTIPLY'; rm.use_clamp = True; rm.inputs[1].default_value = rough_scale; nt.links.new(sep.outputs['Green'], rm.inputs[0]); nt.links.new(rm.outputs['Value'], b.inputs['Roughness']); b.inputs['Metallic'].default_value = 0.0
    nm = tex('T_W06_Industrial_N.png', 'Non-Color'); sp = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(nm.outputs['Color'], sp.inputs['Color']); inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; nt.links.new(sp.outputs['Green'], inv.inputs[1])
    cm = nt.nodes.new('ShaderNodeCombineColor'); nt.links.new(sp.outputs['Red'], cm.inputs['Red']); nt.links.new(inv.outputs['Value'], cm.inputs['Green']); nt.links.new(sp.outputs['Blue'], cm.inputs['Blue'])
    nn = nt.nodes.new('ShaderNodeNormalMap'); nn.inputs['Strength'].default_value = nstrength; nt.links.new(cm.outputs['Color'], nn.inputs['Color']); nt.links.new(nn.outputs['Normal'], b.inputs['Normal']); return m
def place(ob, e):
    R = PS @ Matrix((e['xAxisUe'], e['yAxisUe'], e['zAxisUe'])).transposed() @ PS; Mx = R.to_4x4() @ Matrix.Diagonal((e.get('scale', 1.0),) * 3).to_4x4(); Mx.translation = PS @ Vector(e['locationUeCm']); ob.matrix_world = Mx
def boxmesh(name, lo, hi, mat):
    lo, hi = PS @ Vector(lo), PS @ Vector(hi); lo, hi = Vector(map(min, lo, hi)), Vector(map(max, lo, hi)); V = [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
    F = [t for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)) for t in ((q[0], q[1], q[2]), (q[0], q[2], q[3]))]; me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.materials.append(mat); return me
GREY = C.GREY; SITE = C.SITE; ME = {}; MEV = {}; RM = {}
for p in SITE['pieces']:
    ME[p['piece']] = imp(os.path.join(C.W4, 'fbx', p['piece'] + '.fbx'))
    if p['piece'] in VARIANT: MEV[p['piece']] = imp(os.path.join(WORK, 'fbx', VARIANT[p['piece']] + '.fbx'))
MI_OF = {'MI_W04_GreyStructure': 'MI_W06_Industrial_Hull', 'MI_W04_GreyDark': 'MI_W06_Industrial_Frame'}            # glass keeps the shared MI_W04_GreyGlass
def build(scene_name, after):
    sc = bpy.data.scenes.new(scene_name); sc.unit_settings.system = 'METRIC'; sc.unit_settings.scale_length = 0.01
    for e in SITE['instances']:
        src = MEV if (after and e['piece'] in MEV) else ME; me = src[e['piece']].copy(); slots = next(p['slots'] for p in SITE['pieces'] if p['piece'] == e['piece'])
        for i, sl in enumerate(slots): me.materials[i] = textured(MI_OF[sl]) if (after and e['piece'] in MEV and sl in MI_OF) else flat('KEEP_' + sl, GREY.get(sl, (0.42, 0.44, 0.46)))
        ob = bpy.data.objects.new(e['id'].replace('/', '_'), me); sc.collection.objects.link(ob); place(ob, e)
    for e in SITE['reuse']:
        if e['unit'] not in RM: RM[e['unit']] = imp(os.path.join(C.GAME, e['fbx']))
        me = RM[e['unit']].copy(); g0 = GREY[SITE['greySlots'][0]]
        for i in range(len(me.materials)): me.materials[i] = flat('KEEP_reuse', g0)
        ob = bpy.data.objects.new(e['id'].replace('/', '_'), me); sc.collection.objects.link(ob); place(ob, e)
    sc.collection.objects.link(bpy.data.objects.new('REF_Pad_' + scene_name, boxmesh('REF_Pad_' + scene_name, (-7000, -6000, -215), (7000, 6000, -165), flat('REF_Pad', (0.20, 0.21, 0.22)))))
    sc.collection.objects.link(bpy.data.objects.new('REF_Ship_' + scene_name, boxmesh('REF_Ship_' + scene_name, (-900, -362, -165), (905, 362, 284), flat('REF_Ship', (0.75, 0.74, 0.70)))))
    d = bpy.data.lights.new('SUN_' + scene_name, 'SUN'); d.energy = 3.4; d.angle = math.radians(2.0); so = bpy.data.objects.new('SUN_' + scene_name, d); sc.collection.objects.link(so); so.rotation_mode = 'QUATERNION'
    so.rotation_quaternion = (PS @ Vector(EXP0['render']['sunFromUe'])).normalized().to_track_quat('Z', 'Y')
    w = bpy.data.worlds.new('W_' + scene_name); w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.035, 0.04, 0.05, 1); sc.world = w
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'; sc.cycles.max_bounces = 4; sc.view_settings.view_transform = 'AgX'
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'; return sc
os.makedirs(os.path.join(WORK, 'views'), exist_ok=True); OUT = []
for after in ((True,) if MODE == 'preview' else (False, True)):
    sc = build('after' if after else 'before', after)
    for cam, (eye, tgt, fov) in CAMS.items():
        if MODE == 'preview' and cam != 'berth': continue
        cd = bpy.data.cameras.new(cam); cd.sensor_fit = 'HORIZONTAL'; cd.angle = math.radians(fov); cd.clip_start = 50; cd.clip_end = 2.0e6; co = bpy.data.objects.new('CAM_' + cam + str(after), cd); sc.collection.objects.link(co)
        co.location = PS @ Vector(eye); co.rotation_mode = 'QUATERNION'; co.rotation_quaternion = (PS @ (Vector(tgt) - Vector(eye))).normalized().to_track_quat('-Z', 'Y'); sc.camera = co
        sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = (480, 270, 100) if MODE == 'preview' else (1280, 720, 100); sc.cycles.samples = 8 if MODE == 'preview' else EXP0['render']['samples']
        fn = ('W06I_%s_%s_%s_CPU.png' % (cam, 'after' if after else 'before', TAG)) if MODE == 'final' else 'preview_berth.png'; sc.render.filepath = os.path.join(WORK, 'views', fn); bpy.ops.render.render(write_still=True, scene=sc.name)
        OUT.append({'file': fn, 'camera': cam, 'eyeUeCm': eye, 'targetUeCm': tgt, 'fovH': fov, 'after': after}); print('I6_RENDER', fn, flush=True)
if MODE == 'final': bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, 'W06_industrial_port_preview.blend'), compress=True)
C.jd({'tag': TAG, 'mode': MODE, 'views': OUT, 'render': dict(EXP0['render'], note='sun / world / AgX / samples of the frozen staging-p0 arrival frame; before = staging-p0 flat grey preview colours, after = six variants with the new set; reused units flat grey in both'),
      'blender': bpy.app.version_string, 'seconds': round(time.time() - T0, 1)}, os.path.join(WORK, 'render-%s.json' % MODE))
