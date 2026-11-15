# ART-WORLD-12 candidate-main-p0 (Claude, MAIN565): same-camera, same-light CPU before / after pairs of 寂静中继 (r2_scene.py), per Online state of row 004.
# Before = installed geometry in the WORLD-04 grey preview colours (linear); after = the scope rows with MI_W12_RelayStructure / Frame / Array (one page: BC sRGB, N
# DirectX -> green flipped for Blender, ORM linear, metallic from ORM.B). State OFF shows the torn 004, state ON the restored 004 (005 / 006 always torn). Reused
# units, debris, deck, pad / ship boxes flat grey in both. WORLD-04 preview sun + dark sky, AgX exposure 0. Site UE cm -> Blender (x, -y, z) / 100.
# Usage: run_bl.ps1 -Script r2_render.py -ScriptArgs "<scene dir>|<tex dir>|<out dir>|<view:STATE csv>[|<percent>]"
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]; SCN, TEX, OUT, VIEWS = A[0], A[1], A[2], A[3].split(',')
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene; os.makedirs(OUT, exist_ok=True)
Z = np.load(os.path.join(SCN, 'scene.npz'), allow_pickle=True); SJ = json.load(open(os.path.join(SCN, 'scene.json'), encoding='utf-8'))
GREY = {'MI_W04_GreyStructure': (0.42, 0.44, 0.46), 'MI_W04_GreyDark': (0.13, 0.14, 0.16), 'MI_W04_GreyPanel': (0.56, 0.57, 0.60), 'MI_W04_GreyGlass': (0.62, 0.70, 0.74), 'MI_W04_GreyRock': (0.30, 0.27, 0.24),
        'REUSE': (0.42, 0.44, 0.46), 'REF_Pad': (0.20, 0.21, 0.22), 'REF_Ship': (0.75, 0.74, 0.70)}
B = lambda p: Vector((p[0] / 100.0, -p[1] / 100.0, p[2] / 100.0)); mats = {}
def flat(name):
    if name not in mats:
        m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*GREY.get(name, (0.5, 0.5, 0.5)), 1); b.inputs['Roughness'].default_value = 0.6; mats[name] = m
    return mats[name]
def page():
    if 'PAGE' in mats: return mats['PAGE']
    m = bpy.data.materials.new('MI_W12'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; uv = nt.nodes.new('ShaderNodeUVMap'); uv.uv_map = 'UVMap'
    def img(f, cs): t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(TEX, f)); t.image.colorspace_settings.name = cs; nt.links.new(uv.outputs['UV'], t.inputs['Vector']); return t
    tb, to, tn = img('T_W12_Relay_BC.png', 'sRGB'), img('T_W12_Relay_ORM.png', 'Non-Color'), img('T_W12_Relay_N.png', 'Non-Color'); sp = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(to.outputs['Color'], sp.inputs['Color'])
    nt.links.new(tb.outputs['Color'], b.inputs['Base Color']); nt.links.new(sp.outputs['Green'], b.inputs['Roughness']); nt.links.new(sp.outputs['Blue'], b.inputs['Metallic'])
    sn = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(tn.outputs['Color'], sn.inputs['Color']); inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; nt.links.new(sn.outputs['Green'], inv.inputs[1])
    cn = nt.nodes.new('ShaderNodeCombineColor'); nt.links.new(sn.outputs['Red'], cn.inputs['Red']); nt.links.new(inv.outputs['Value'], cn.inputs['Green']); nt.links.new(sn.outputs['Blue'], cn.inputs['Blue'])
    nm = nt.nodes.new('ShaderNodeNormalMap'); nm.uv_map = 'UVMap'; nt.links.new(cn.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal']); mats['PAGE'] = m; return m
def mesh(name, tris, mat, uv=None):
    me = bpy.data.meshes.new(name); me.from_pydata([B(p) for t in tris for p in t], [], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(tris))]); me.update()
    if uv is not None:
        L = me.uv_layers.new(name='UVMap'); U = uv.reshape(-1, 2)
        for i, lp in enumerate(me.loops): L.data[i].uv = (float(U[lp.vertex_index][0]), float(U[lp.vertex_index][1]))
    ob = bpy.data.objects.new(name, me); SC.collection.objects.link(ob); ob.data.materials.append(mat); return ob
bt, bs, bi = Z['b_tris'], Z['b_slot'], Z['b_inst']; at, as_, ai, au = Z['a_tris'], Z['a_slot'], Z['a_inst'], Z['a_uv']; changed = set(ai.tolist()); before, after = [], []
for key in sorted(set(zip(bi.tolist(), bs.tolist()))):
    sel = (bi == key[0]) & (bs == key[1]); ob = mesh('B_%s_%s' % key, bt[sel], flat(key[1])); ob['inst'] = key[0]
    if key[0] in changed: before.append(ob)
for key in sorted(set(zip(ai.tolist(), as_.tolist()))):
    sel = (ai == key[0]) & (as_ == key[1]); ob = mesh('A_%s_%s' % key, at[sel], page(), au[sel]); ob['inst'] = key[0]; after.append(ob)
wd = bpy.data.worlds.new('w'); wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = (0.035, 0.04, 0.05, 1); wd.node_tree.nodes['Background'].inputs[1].default_value = 1.0; SC.world = wd
sd = bpy.data.lights.new('SUN', 'SUN'); sd.energy = 3.4; sd.angle = math.radians(2.0); so = bpy.data.objects.new('SUN', sd); SC.collection.objects.link(so); sf = SJ['sunFromUe']
so.rotation_mode = 'QUATERNION'; so.rotation_quaternion = Vector((sf[0], -sf[1], sf[2])).normalized().to_track_quat('Z', 'Y')
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); cam.data.sensor_fit = 'HORIZONTAL'; cam.data.clip_start = 0.5; cam.data.clip_end = 5000; SC.collection.objects.link(cam); SC.camera = cam
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.threads_mode = 'FIXED'; SC.render.threads = 4; SC.cycles.samples = 32; SC.cycles.use_denoising = True; SC.cycles.max_bounces = 4
SC.render.resolution_x, SC.render.resolution_y = 1280, 720; SC.view_settings.view_transform = 'AgX'; SC.view_settings.exposure = 0.0; SC.render.image_settings.file_format = 'PNG'
if len(A) > 4: SC.render.resolution_percentage = int(A[4]); SC.cycles.samples = 12
allobs = [o for o in SC.objects if 'inst' in o.keys()]
for spec in VIEWS:
    vid, st = spec.split(':'); cv = SJ['cameras'][vid]; cam.data.angle = math.radians(cv['fovH']); e, t = B(cv['eyeUeCm']), B(cv['targetUeCm']); cam.location = e; cam.rotation_euler = (t - e).to_track_quat('-Z', 'Y').to_euler()
    other = '004:ON' if st == 'OFF' else '004:OFF'
    for state in ('before', 'after'):
        for o in allobs:
            hidden = o['inst'] == other or (o in before and state == 'after') or (o in after and state == 'before'); o.hide_render = hidden
        SC.render.filepath = os.path.join(OUT, 'R2M_%s-%s_%s.png' % (vid, st.lower(), state)); bpy.ops.render.render(write_still=True); print('R2_RENDER', vid, st, state)
json.dump({'views': {v: SJ['cameras'][v.split(':')[0]] for v in VIEWS}, 'size': [1280, 720], 'threads': 4, 'samples': 32, 'denoise': True, 'view': 'AgX, exposure 0 (both states)', 'light': 'WORLD-04 preview sun 3.4 + sky 0.035',
           'unchanged': 'reused units, debris, deck, pad / ship boxes flat grey; 005 / 006 torn in both Online states', 'cpuOnly': True}, open(os.path.join(OUT, 'render-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1)
print('R2_RENDER_DONE')
