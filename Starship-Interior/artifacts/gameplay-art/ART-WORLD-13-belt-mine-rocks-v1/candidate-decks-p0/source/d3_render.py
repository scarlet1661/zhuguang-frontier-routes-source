# ART-WORLD-13 candidate-decks-p0 (Claude, MAIN568 backup; adapted from ART-WORLD-11 c1_render.py): ONE same-camera CPU before / after pair, independent of the main
# item: the site AS INSTALLED (released MAIN563 worksite on the T_W11 page and the released cut face in both states, rocks and every other row flat WORLD-04 grey;
# the main candidate is NOT shown). Before = decks 008 / 009 flat MI_W04_GreyStructure grey; after = the new UV0 with the reused T_W10_Deck BC (sRGB) x the linear
# Tint of MI_W13_MineDeck, roughness = ORM.G x RoughnessScale, metallic 0, flat normal. Sun / sky / exposure as the main previews.
# Usage: run_bl.ps1 -Script d3_render.py -ScriptArgs "<m1 dir>|<c1 dir>|<deck work dir>|<deck tex dir>|<w11 tex dir>|<w04 rock tex dir>|<out dir>|<views csv>|<tint r,g,b>|<roughness scale>[|<percent>]"
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]; M1, C1, WORK, DTEX, W11T, W04T, OUT = A[:7]; VIEWS = A[7].split(','); TINT = [float(x) for x in A[8].split(',')]; RS = float(A[9])
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene; os.makedirs(OUT, exist_ok=True)
Z = np.load(os.path.join(M1, 'scene', 'scene.npz'), allow_pickle=True); SJ = json.load(open(os.path.join(M1, 'scene', 'scene.json'), encoding='utf-8'))
C = np.load(os.path.join(C1, 'candidate-render.npz'), allow_pickle=True); D = np.load(os.path.join(WORK, 'candidate-render.npz'), allow_pickle=True); BR = json.load(open(os.path.join(WORK, 'build-report.json'), encoding='utf-8'))
CTV = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..', '..', 'Starship-Unreal-Lab', 'Docs', 'ArtContracts', 'ART-WORLD-13-belt-mine-rocks-main568.json'), encoding='utf-8-sig'))
CAMS = {v['id']: v for v in CTV['references']['views']}
GREY = {'MI_W04_GreyStructure': (0.42, 0.44, 0.46), 'MI_W04_GreyDark': (0.13, 0.14, 0.16), 'MI_W04_GreyGlass': (0.62, 0.70, 0.74), 'MI_W04_GreyRock': (0.30, 0.27, 0.24), 'MI_W04_GreyPanel': (0.56, 0.57, 0.60),
        'REUSE': (0.42, 0.44, 0.46), 'REF_Pad': (0.20, 0.21, 0.22), 'REF_Ship': (0.75, 0.74, 0.70)}
B = lambda p: Vector((p[0] / 100.0, -p[1] / 100.0, p[2] / 100.0)); mats = {}
def flat(name):
    if name not in mats:
        m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*GREY.get(name, (0.5, 0.5, 0.5)), 1); b.inputs['Roughness'].default_value = 0.6; mats[name] = m
    return mats[name]
def pbr(key, d, bc, orm, nf, tint, rs, metal_from_orm):
    if key in mats: return mats[key]
    m = bpy.data.materials.new(key); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; uv = nt.nodes.new('ShaderNodeUVMap'); uv.uv_map = 'UVMap'
    def img(f, cs): t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(d, f)); t.image.colorspace_settings.name = cs; nt.links.new(uv.outputs['UV'], t.inputs['Vector']); return t
    tb, to = img(bc, 'sRGB'), img(orm, 'Non-Color'); mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1.0
    nt.links.new(tb.outputs['Color'], mul.inputs['A']); mul.inputs['B'].default_value = (*tint, 1); nt.links.new(mul.outputs['Result'], b.inputs['Base Color'])
    sp = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(to.outputs['Color'], sp.inputs['Color']); rm = nt.nodes.new('ShaderNodeMath'); rm.operation = 'MULTIPLY'; rm.use_clamp = True; rm.inputs[1].default_value = rs
    nt.links.new(sp.outputs['Green'], rm.inputs[0]); nt.links.new(rm.outputs['Value'], b.inputs['Roughness'])
    if metal_from_orm: nt.links.new(sp.outputs['Blue'], b.inputs['Metallic'])
    else: b.inputs['Metallic'].default_value = 0.0
    if nf:
        tn = img(nf, 'Non-Color'); sn = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(tn.outputs['Color'], sn.inputs['Color']); inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; nt.links.new(sn.outputs['Green'], inv.inputs[1])
        cn = nt.nodes.new('ShaderNodeCombineColor'); nt.links.new(sn.outputs['Red'], cn.inputs['Red']); nt.links.new(inv.outputs['Value'], cn.inputs['Green']); nt.links.new(sn.outputs['Blue'], cn.inputs['Blue'])
        nm = nt.nodes.new('ShaderNodeNormalMap'); nm.uv_map = 'UVMap'; nt.links.new(cn.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    mats[key] = m; return m
def mesh(name, tris, mat, uv=None):
    me = bpy.data.meshes.new(name); me.from_pydata([B(p) for t in tris for p in t], [], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(tris))]); me.update()
    if uv is not None:
        L = me.uv_layers.new(name='UVMap'); U = uv.reshape(-1, 2)
        for i, lp in enumerate(me.loops): L.data[i].uv = (float(U[lp.vertex_index][0]), float(U[lp.vertex_index][1]))
    ob = bpy.data.objects.new(name, me); SC.collection.objects.link(ob); ob.data.materials.append(mat); return ob
ROWS = {r['id']: r for r in json.load(open(CTV['runtimeSources'][0]['path'], encoding='utf-8-sig'))['pieces']}
def place(tris, row): Rm = np.array([row['xAxisUe'], row['yAxisUe'], row['zAxisUe']]).T; return tris @ Rm.T * row.get('scale', 1.0) + np.array(row['locationUeCm'])
DECKS = {v['instance']: k for k, v in BR['pieces'].items()}; W11ROWS = set(Z['a_inst'].tolist()); CUT = 'belt_mine/004'; bt, bs, bi = Z['b_tris'], Z['b_slot'], Z['b_inst']; before, after = [], []
for key in sorted(set(zip(bi.tolist(), bs.tolist()))):
    if key[0] in W11ROWS or key[0] == CUT: continue
    sel = (bi == key[0]) & (bs == key[1]); ob = mesh('B_%s_%s' % key, bt[sel], flat(key[1]))
    if key[0] in DECKS: before.append(ob)
for s in sorted(set(Z['a_slot'].tolist())):
    sel = Z['a_slot'] == s; mesh('W11_' + s, Z['a_tris'][sel], pbr('W11', W11T, 'T_W11_MineWorksite_BC.png', 'T_W11_MineWorksite_ORM.png', 'T_W11_MineWorksite_N.png', (1, 1, 1), 1.0, True) if s.startswith('W11:') else flat(s), Z['a_uv'][sel] if s.startswith('W11:') else None)
mesh('CUT', place(C['tris'], ROWS[CUT]), pbr('CUT', W04T, 'T_W04_Rock_BC.png', 'T_W04_Rock_ORM.png', 'T_W04_Rock_N.png', (1.64, 1.48, 1.31), 1.0, False), C['uv'])
for iid, name in DECKS.items():
    sel = D['piece'] == name; W = place(D['tris'][sel], ROWS[iid]); assert np.abs(W - bt[bi == iid]).max() < 1e-3, iid
    after.append(mesh('A_' + iid, W, pbr('DECK', DTEX, 'T_W10_Deck_BC.png', 'T_W10_Deck_ORM.png', '', TINT, RS, False), D['uv'][sel]))
wd = bpy.data.worlds.new('w'); wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = (0.035, 0.04, 0.05, 1); wd.node_tree.nodes['Background'].inputs[1].default_value = 1.0; SC.world = wd
sd = bpy.data.lights.new('SUN', 'SUN'); sd.energy = 3.4; sd.angle = math.radians(2.0); so = bpy.data.objects.new('SUN', sd); SC.collection.objects.link(so); sf = SJ['sunFromUe']
so.rotation_mode = 'QUATERNION'; so.rotation_quaternion = Vector((sf[0], -sf[1], sf[2])).normalized().to_track_quat('Z', 'Y')
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); cam.data.sensor_fit = 'HORIZONTAL'; cam.data.clip_start = 0.5; cam.data.clip_end = 3000; SC.collection.objects.link(cam); SC.camera = cam
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.threads_mode = 'FIXED'; SC.render.threads = 4; SC.cycles.samples = 32; SC.cycles.use_denoising = True; SC.cycles.max_bounces = 4
SC.render.resolution_x, SC.render.resolution_y = 1280, 720; SC.view_settings.view_transform = 'AgX'; SC.view_settings.exposure = 0.0; SC.render.image_settings.file_format = 'PNG'
if len(A) > 10: SC.render.resolution_percentage = int(A[10]); SC.cycles.samples = 12
for vid in VIEWS:
    cv = CAMS[vid]; cam.data.angle = math.radians(cv['fovH']); e, t = B(cv['eyeUeCm']), B(cv['targetUeCm']); cam.location = e; cam.rotation_euler = (t - e).to_track_quat('-Z', 'Y').to_euler()
    for state in ('before', 'after'):
        for o in before: o.hide_render = state == 'after'
        for o in after: o.hide_render = state == 'before'
        SC.render.filepath = os.path.join(OUT, 'D3K_%s_%s.png' % (vid, state)); bpy.ops.render.render(write_still=True); print('D3_RENDER', vid, state)
json.dump({'views': {v: CAMS[v] for v in VIEWS}, 'size': [1280, 720], 'percent': SC.render.resolution_percentage, 'threads': 4, 'samples': SC.cycles.samples, 'tintLinear': TINT, 'roughnessScale': RS,
           'light': 'WORLD-04 preview sun 3.4 + sky (as the main previews)', 'scene': 'installed site (released MAIN563 worksite + cut face textured in both states); main candidate not shown', 'cpuOnly': True},
          open(os.path.join(OUT, 'render-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1)
print('D3_RENDER_DONE')
