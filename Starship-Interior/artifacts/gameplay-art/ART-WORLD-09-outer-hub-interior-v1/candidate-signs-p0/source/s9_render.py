# ART-WORLD-09 candidate-signs-p0 (Claude, MAIN559 backup): ONE same-camera CPU before / after pair. Scene = the INSTALLED 北辰 interior (the "before" set of
# source-main-p0/o9_scene.py: 24 assembly rows, flat P0 greys) - the main candidate is NOT in either image, the backup stands alone. Before = the three signs
# as installed (blank warm GreyAccent panel); after = the three UV0 variants with their rows of T_W09_Signs_BC (MI: BaseColor atlas, roughness 0.6,
# metallic 0, FlatNormal, no emission); the blade keeps MI_W05_GreyDark. Lights / exposure / camera as the main previews (contract four points, 350 W).
# Usage: run_bl.ps1 -Script s9_render.py -ScriptArgs "<scene dir>|<signs work dir>|<assembly.json>|<out dir>|<view>"
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]; SCN, WORK, ASP, OUT, VIEW = A[0], A[1], A[2], A[3], A[4]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True; import k6_fbxio as K
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene; os.makedirs(OUT, exist_ok=True)
Z = np.load(os.path.join(SCN, 'scene.npz'), allow_pickle=True); SJ = json.load(open(os.path.join(SCN, 'scene.json'), encoding='utf-8')); AS = json.load(open(ASP, encoding='utf-8-sig'))
BR = json.load(open(os.path.join(WORK, 'build-report.json'), encoding='utf-8'))
GREY = {'MI_W05_GreyAccent': (0.78, 0.62, 0.3), 'MI_W05_GreyDark': (0.14, 0.15, 0.17), 'MI_W05_GreyFloor': (0.33, 0.34, 0.35), 'MI_W05_GreyWall': (0.55, 0.57, 0.58)}
B = lambda p: Vector((p[0] / 100.0, -p[1] / 100.0, p[2] / 100.0)); mats = {}
def flat(name):
    if name not in mats:
        m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*GREY[name], 1); b.inputs['Roughness'].default_value = 0.7; mats[name] = m
    return mats[name]
def signmat():
    if 'SIGN' in mats: return mats['SIGN']
    m = bpy.data.materials.new('MI_W09_Sign'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; uv = nt.nodes.new('ShaderNodeUVMap'); uv.uv_map = 'UVMap'
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(WORK, 'textures', 'T_W09_Signs_BC.png')); t.image.colorspace_settings.name = 'sRGB'; nt.links.new(uv.outputs['UV'], t.inputs['Vector'])
    nt.links.new(t.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.6; b.inputs['Metallic'].default_value = 0.0; mats['SIGN'] = m; return m
def mesh(name, tris, mat, uv=None):
    me = bpy.data.meshes.new(name); me.from_pydata([B(p) for t in tris for p in t], [], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(tris))]); me.update()
    if uv is not None:
        L = me.uv_layers.new(name='UVMap'); U = uv.reshape(-1, 2)
        for i, lp in enumerate(me.loops): L.data[i].uv = (float(U[lp.vertex_index][0]), float(U[lp.vertex_index][1]))
    ob = bpy.data.objects.new(name, me); SC.collection.objects.link(ob); ob.data.materials.append(mat); return ob
bt, bs, bi = Z['b_tris'], Z['b_slot'], Z['b_inst']; SIGNS = set(BR['pieces']); before, after = [], []
for key in sorted(set(zip(bi.tolist(), bs.tolist()))):
    sel = (bi == key[0]) & (bs == key[1]); ob = mesh('B_%s_%s' % key, bt[sel], flat(key[1]))
    if key[0] in SIGNS and key[1] == 'MI_W05_GreyAccent': before.append(ob)
for sid, p in BR['pieces'].items():
    d = K.read(os.path.join(WORK, 'fbx', p['variant'] + '.fbx')); g = [n for n in d['top'] if n.name == 'Objects'][0].one('Geometry'); V = K.value(g.one('Vertices').props[0]).reshape(-1, 3)
    P = K.value(g.one('PolygonVertexIndex').props[0]); c = np.where(P < 0, -P - 1, P); mi = K.value(g.one('LayerElementMaterial').one('Materials').props[0]).astype(int)
    L = g.one('LayerElementUV'); uv = K.value(L.one('UV').props[0]).reshape(-1, 2)[K.value(L.one('UVIndex').props[0])].reshape(-1, 3, 2); T = V[c].reshape(-1, 3, 3)[:, :, [1, 0, 2]]
    row = [r for r in AS['pieces'] if r['id'] == sid][0]; Rm = np.array([row['xAxisUe'], row['yAxisUe'], row['zAxisUe']]).T; Wt = T @ Rm.T + np.array(row['locationUeCm'])
    acc = mi == p['slots'].index('MI_W05_GreyAccent'); after.append(mesh('A_' + sid, Wt[acc], signmat(), uv[acc]))
wd = bpy.data.worlds.new('w'); wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = (0.03, 0.033, 0.04, 1); wd.node_tree.nodes['Background'].inputs[1].default_value = 1.0; SC.world = wd
LT = SJ['lights']
for k, pnt in enumerate(LT['pointsUeCm']):
    Lg = bpy.data.lights.new('P%d' % k, 'POINT'); Lg.energy = 350.0; Lg.shadow_soft_size = LT['sourceRadiusCm'] / 100.0; Lg.color = tuple(LT['colorLinear']); Lg.use_shadow = bool(LT['castShadows'])
    o = bpy.data.objects.new('P%d' % k, Lg); o.location = B(pnt); SC.collection.objects.link(o)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); cam.data.sensor_fit = 'HORIZONTAL'; cam.data.clip_start = 0.05; cam.data.clip_end = 500; SC.collection.objects.link(cam); SC.camera = cam
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.threads_mode = 'FIXED'; SC.render.threads = 4; SC.cycles.samples = 32; SC.cycles.use_denoising = True; SC.cycles.max_bounces = 4
SC.render.resolution_x, SC.render.resolution_y = 1280, 720; SC.view_settings.view_transform = 'AgX'; SC.view_settings.exposure = 0.0; SC.render.image_settings.file_format = 'PNG'
cv = SJ['cameras'][VIEW]; cam.data.angle = math.radians(cv['fovH']); e, t = B(cv['eyeUeCm']), B(cv['targetUeCm']); cam.location = e; cam.rotation_euler = (t - e).to_track_quat('-Z', 'Y').to_euler()
for state in ('before', 'after'):
    for o in before: o.hide_render = state == 'after'
    for o in after: o.hide_render = state == 'before'
    SC.render.filepath = os.path.join(OUT, 'O9S_%s_%s.png' % (VIEW, state)); bpy.ops.render.render(write_still=True); print('S9_RENDER', VIEW, state)
json.dump({'view': {VIEW: cv}, 'size': [1280, 720], 'threads': 4, 'samples': 32, 'view_transform': 'AgX, exposure 0', 'lights': 'contract four points, 350 W Blender each, no shadows (same as the main previews)',
           'scene': 'installed P0 interior (main candidate not shown)', 'cpuOnly': True}, open(os.path.join(OUT, 'render-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1)
print('S9_RENDER_DONE')
