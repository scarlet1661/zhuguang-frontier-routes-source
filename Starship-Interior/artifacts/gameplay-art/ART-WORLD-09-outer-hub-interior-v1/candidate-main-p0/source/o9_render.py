# ART-WORLD-09 candidate-main-p0 (Claude, MAIN559): same-camera, same-light CPU before / after pairs of the 北辰 interior (o9_scene.py). Before = the installed
# P0 geometry in the flat P0 preview greys (staging-p0 assembly greyPreviewColours, linear). After = the 9 candidate meshes with MI_W09 (trim page: BC sRGB,
# N DirectX -> green flipped for Blender, ORM linear) + the two MAIN430 floor FBX with the T_W05_Floor set (MI_W05P1_Floor parameters: tint 1, roughness x1,
# metallic 0, normal 1); every other row (signs, door leaves, sills, guides, bench, pane) stays flat grey in both. Lights = the contract's four existing
# points (no shadows, radius 30 cm), the same power in both; contract cameras (site UE cm -> Blender (x, -y, z) / 100, unmirrored). Cycles CPU, 4 threads.
# Usage: run_bl.ps1 -Script o9_render.py -ScriptArgs "<scene dir>|<tex dir>|<floor tex dir>|<out dir>|<views csv>[|<percent>]"
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]; SCN, TEX, FTEX, OUT, VIEWS = A[0], A[1], A[2], A[3], A[4].split(',')
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene; os.makedirs(OUT, exist_ok=True)
Z = np.load(os.path.join(SCN, 'scene.npz'), allow_pickle=True); SJ = json.load(open(os.path.join(SCN, 'scene.json'), encoding='utf-8'))
GREY = {'MI_W05_GreyAccent': (0.78, 0.62, 0.3), 'MI_W05_GreyDark': (0.14, 0.15, 0.17), 'MI_W05_GreyFloor': (0.33, 0.34, 0.35), 'MI_W05_GreyWall': (0.55, 0.57, 0.58)}
B = lambda p: Vector((p[0] / 100.0, -p[1] / 100.0, p[2] / 100.0)); mats = {}
def flat(name):
    if name not in mats:
        m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*GREY[name], 1); b.inputs['Roughness'].default_value = 0.7; mats[name] = m
    return mats[name]
def textured(name, bc, orm, nmap, tex_dir):
    if name in mats: return mats[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; uv = nt.nodes.new('ShaderNodeUVMap'); uv.uv_map = 'UVMap'
    def img(f, cs): t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(tex_dir, f)); t.image.colorspace_settings.name = cs; nt.links.new(uv.outputs['UV'], t.inputs['Vector']); return t
    tb, to, tn = img(bc, 'sRGB'), img(orm, 'Non-Color'), img(nmap, 'Non-Color'); sp = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(to.outputs['Color'], sp.inputs['Color'])
    nt.links.new(tb.outputs['Color'], b.inputs['Base Color']); nt.links.new(sp.outputs['Green'], b.inputs['Roughness'])
    if name.startswith('MI_W09'): nt.links.new(sp.outputs['Blue'], b.inputs['Metallic'])
    else: b.inputs['Metallic'].default_value = 0.0
    sn = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(tn.outputs['Color'], sn.inputs['Color']); inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; nt.links.new(sn.outputs['Green'], inv.inputs[1])
    cn = nt.nodes.new('ShaderNodeCombineColor'); nt.links.new(sn.outputs['Red'], cn.inputs['Red']); nt.links.new(inv.outputs['Value'], cn.inputs['Green']); nt.links.new(sn.outputs['Blue'], cn.inputs['Blue'])
    nm = nt.nodes.new('ShaderNodeNormalMap'); nm.uv_map = 'UVMap'; nt.links.new(cn.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal']); mats[name] = m; return m
def mesh(name, tris, mat, uv=None):
    me = bpy.data.meshes.new(name); me.from_pydata([B(p) for t in tris for p in t], [], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(tris))]); me.update()
    if uv is not None:
        L = me.uv_layers.new(name='UVMap'); U = uv.reshape(-1, 2)
        for i, lp in enumerate(me.loops): L.data[i].uv = (float(U[lp.vertex_index][0]), float(U[lp.vertex_index][1]))
    ob = bpy.data.objects.new(name, me); SC.collection.objects.link(ob); ob.data.materials.append(mat); return ob
before, after = [], []
bt, bs, bi = Z['b_tris'], Z['b_slot'], Z['b_inst']; at, as_, ai, au = Z['a_tris'], Z['a_slot'], Z['a_inst'], Z['a_uv']
changed = sorted({i for i, s in zip(ai.tolist(), as_.tolist()) if s.startswith('W09:') or s == 'FLOOR430'})
for key in sorted(set(zip(bi.tolist(), bs.tolist()))):
    sel = (bi == key[0]) & (bs == key[1]); ob = mesh('B_%s_%s' % key, bt[sel], flat(key[1]))
    if key[0] in changed: before.append(ob)
for key in sorted(set(zip(ai.tolist(), as_.tolist()))):
    if key[0] not in changed: continue
    sel = (ai == key[0]) & (as_ == key[1])
    m = textured('MI_W09_HubInterior', 'T_W09_HubInterior_BC.png', 'T_W09_HubInterior_ORM.png', 'T_W09_HubInterior_N.png', TEX) if key[1].startswith('W09:') else textured('MI_W05P1_Floor', 'T_W05_Floor_BC.png', 'T_W05_Floor_ORM.png', 'T_W05_Floor_N.png', FTEX)
    after.append(mesh('A_%s_%s' % key, at[sel], m, au[sel]))
wd = bpy.data.worlds.new('w'); wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = (0.03, 0.033, 0.04, 1); wd.node_tree.nodes['Background'].inputs[1].default_value = 1.0; SC.world = wd
LT = SJ['lights']
for k, p in enumerate(LT['pointsUeCm']):
    L = bpy.data.lights.new('P%d' % k, 'POINT'); L.energy = 350.0; L.shadow_soft_size = LT['sourceRadiusCm'] / 100.0; L.color = tuple(LT['colorLinear']); L.use_shadow = bool(LT['castShadows'])
    o = bpy.data.objects.new('P%d' % k, L); o.location = B(p); SC.collection.objects.link(o)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); cam.data.sensor_fit = 'HORIZONTAL'; cam.data.clip_start = 0.05; cam.data.clip_end = 500; SC.collection.objects.link(cam); SC.camera = cam
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.threads_mode = 'FIXED'; SC.render.threads = 4; SC.cycles.samples = 32; SC.cycles.use_denoising = True; SC.cycles.max_bounces = 4
SC.render.resolution_x, SC.render.resolution_y = 1280, 720; SC.view_settings.view_transform = 'AgX'; SC.view_settings.exposure = 0.0; SC.render.image_settings.file_format = 'PNG'
if len(A) > 5: SC.render.resolution_percentage = int(A[5]); SC.cycles.samples = 12
for vid in VIEWS:
    cv = SJ['cameras'][vid]; cam.data.angle = math.radians(cv['fovH']); e, t = B(cv['eyeUeCm']), B(cv['targetUeCm']); cam.location = e; cam.rotation_euler = (t - e).to_track_quat('-Z', 'Y').to_euler()
    for state in ('before', 'after'):
        for o in before: o.hide_render = state == 'after'
        for o in after: o.hide_render = state == 'before'
        SC.render.filepath = os.path.join(OUT, 'O9M_%s_%s.png' % (vid, state)); bpy.ops.render.render(write_still=True); print('O9_RENDER', vid, state)
json.dump({'views': {v: SJ['cameras'][v] for v in VIEWS}, 'size': [1280, 720], 'threads': 4, 'samples': 32, 'denoise': True, 'view': 'AgX, exposure 0 (both states)',
           'lights': 'the contract four points (no shadows, radius 30 cm), Blender 350 W each in both states - relative only; no attenuation cut-off', 'shell': 'WORLD-04 shell not loaded (view window opens to the dark world)',
           'unchangedRows': 'signs, door leaves, sills, guides, bench, pane: flat P0 greys in both', 'cpuOnly': True}, open(os.path.join(OUT, 'render-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1)
print('O9_RENDER_DONE')
