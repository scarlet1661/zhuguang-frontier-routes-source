# ART-WORLD-12 candidate-deckwreck-p0 (Claude, MAIN565 backup; adapted from ART-WORLD-11 c1_render.py): ONE same-camera CPU before / after pair. Scene = the INSTALLED
# 寂静中继 (the "before" set of source-main-p0/r2_scene.py, Online OFF); the main candidate is NOT shown. After = the deck wreck with its new UV0 and MI_W12_DeckWreck:
# the MAIN565 main page BC (sRGB) x Tint, roughness = ORM.G, metallic 0, DirectX normal (green flipped for Blender). Sun / sky / exposure as the main previews.
# Usage: run_bl.ps1 -Script w1_render.py -ScriptArgs "<scene dir>|<deck work dir>|<main tex dir>|<assembly.json>|<out dir>|<view>|<tint r,g,b>|<BC file>|<ORM file>[|<N file>]"
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]; SCN, WORK, FTEX, ASP, OUT, VIEW = A[:6]; TINT = [float(x) for x in A[6].split(',')]
BCF, ORMF, NF = A[7], A[8], (A[9] if len(A) > 9 else '')
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene; os.makedirs(OUT, exist_ok=True)
Z = np.load(os.path.join(SCN, 'scene.npz'), allow_pickle=True); SJ = json.load(open(os.path.join(SCN, 'scene.json'), encoding='utf-8')); AS = {r['id']: r for r in json.load(open(ASP, encoding='utf-8-sig'))['pieces']}
C = np.load(os.path.join(WORK, 'candidate-render.npz'), allow_pickle=True); BR = json.load(open(os.path.join(WORK, 'build-report.json'), encoding='utf-8'))
GREY = {'MI_W04_GreyStructure': (0.42, 0.44, 0.46), 'MI_W04_GreyDark': (0.13, 0.14, 0.16), 'MI_W04_GreyGlass': (0.62, 0.70, 0.74), 'MI_W04_GreyRock': (0.30, 0.27, 0.24), 'MI_W04_GreyPanel': (0.56, 0.57, 0.60), 'REUSE': (0.42, 0.44, 0.46), 'REF_Pad': (0.20, 0.21, 0.22), 'REF_Ship': (0.75, 0.74, 0.70)}
B = lambda p: Vector((p[0] / 100.0, -p[1] / 100.0, p[2] / 100.0)); mats = {}
def flat(name):
    if name not in mats:
        m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*GREY.get(name, (0.5, 0.5, 0.5)), 1); b.inputs['Roughness'].default_value = 0.6; mats[name] = m
    return mats[name]
def deck():
    if 'DECK' in mats: return mats['DECK']
    m = bpy.data.materials.new('MI_W12_DeckWreck'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; uv = nt.nodes.new('ShaderNodeUVMap'); uv.uv_map = 'UVMap'
    def img(f, cs): t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(FTEX, f)); t.image.colorspace_settings.name = cs; nt.links.new(uv.outputs['UV'], t.inputs['Vector']); return t
    tb, to = img(BCF, 'sRGB'), img(ORMF, 'Non-Color'); mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1.0
    nt.links.new(tb.outputs['Color'], mul.inputs['A']); mul.inputs['B'].default_value = (*TINT, 1); nt.links.new(mul.outputs['Result'], b.inputs['Base Color'])
    sp = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(to.outputs['Color'], sp.inputs['Color']); nt.links.new(sp.outputs['Green'], b.inputs['Roughness']); b.inputs['Metallic'].default_value = 0.0
    if NF:
        tn = img(NF, 'Non-Color'); sn = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(tn.outputs['Color'], sn.inputs['Color']); inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; nt.links.new(sn.outputs['Green'], inv.inputs[1])
        cn = nt.nodes.new('ShaderNodeCombineColor'); nt.links.new(sn.outputs['Red'], cn.inputs['Red']); nt.links.new(inv.outputs['Value'], cn.inputs['Green']); nt.links.new(sn.outputs['Blue'], cn.inputs['Blue']); nm = nt.nodes.new('ShaderNodeNormalMap'); nm.uv_map = 'UVMap'; nt.links.new(cn.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    mats['DECK'] = m; return m
def mesh(name, tris, mat, uv=None):
    me = bpy.data.meshes.new(name); me.from_pydata([B(p) for t in tris for p in t], [], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(tris))]); me.update()
    if uv is not None:
        L = me.uv_layers.new(name='UVMap'); U = uv.reshape(-1, 2)
        for i, lp in enumerate(me.loops): L.data[i].uv = (float(U[lp.vertex_index][0]), float(U[lp.vertex_index][1]))
    ob = bpy.data.objects.new(name, me); SC.collection.objects.link(ob); ob.data.materials.append(mat); return ob
bt, bs, bi = Z['b_tris'], Z['b_slot'], Z['b_inst']; DECKS = {v['instance']: k for k, v in BR['pieces'].items()}; before, after = [], []          # DECKS = the cut-face row (name kept from d0_render)
for key in sorted(k_ for k_ in set(zip(bi.tolist(), bs.tolist())) if k_[0] != '004:ON'):
    sel = (bi == key[0]) & (bs == key[1]); ob = mesh('B_%s_%s' % key, bt[sel], flat(key[1]))
    if key[0] in DECKS: before.append(ob)
for iid, name in DECKS.items():
    row = AS[iid]; Rm = np.array([row['xAxisUe'], row['yAxisUe'], row['zAxisUe']]).T; sel = C['piece'] == name; W = C['tris'][sel] @ Rm.T + np.array(row['locationUeCm']); after.append(mesh('A_' + iid, W, deck(), C['uv'][sel]))
wd = bpy.data.worlds.new('w'); wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = (0.035, 0.04, 0.05, 1); wd.node_tree.nodes['Background'].inputs[1].default_value = 1.0; SC.world = wd
sd = bpy.data.lights.new('SUN', 'SUN'); sd.energy = 3.4; sd.angle = math.radians(2.0); so = bpy.data.objects.new('SUN', sd); SC.collection.objects.link(so); sf = SJ['sunFromUe']
so.rotation_mode = 'QUATERNION'; so.rotation_quaternion = Vector((sf[0], -sf[1], sf[2])).normalized().to_track_quat('Z', 'Y')
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); cam.data.sensor_fit = 'HORIZONTAL'; cam.data.clip_start = 0.5; cam.data.clip_end = 3000; SC.collection.objects.link(cam); SC.camera = cam
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.threads_mode = 'FIXED'; SC.render.threads = 4; SC.cycles.samples = 32; SC.cycles.use_denoising = True; SC.cycles.max_bounces = 4
SC.render.resolution_x, SC.render.resolution_y = 1280, 720; SC.view_settings.view_transform = 'AgX'; SC.view_settings.exposure = 0.0; SC.render.image_settings.file_format = 'PNG'
cv = SJ['cameras'][VIEW]; cam.data.angle = math.radians(cv['fovH']); e, t = B(cv['eyeUeCm']), B(cv['targetUeCm']); cam.location = e; cam.rotation_euler = (t - e).to_track_quat('-Z', 'Y').to_euler()
for state in ('before', 'after'):
    for o in before: o.hide_render = state == 'after'
    for o in after: o.hide_render = state == 'before'
    SC.render.filepath = os.path.join(OUT, 'W1D_%s_%s.png' % (VIEW, state)); bpy.ops.render.render(write_still=True); print('W1_RENDER', VIEW, state)
json.dump({'view': {VIEW: cv}, 'size': [1280, 720], 'threads': 4, 'samples': 32, 'tintLinear': TINT, 'light': 'WORLD-04 preview sun 3.4 + sky (as the main previews)', 'scene': 'installed exterior; main candidate not shown', 'cpuOnly': True},
          open(os.path.join(OUT, 'render-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1)
print('W1_RENDER_DONE')
