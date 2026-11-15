# ART-WORLD-13 candidate-rocks-p0 (Claude, MAIN568 main; adapted from ART-WORLD-11 m1_render.py / c1_render.py): same-camera, same-light CPU before / after pairs.
# Both states show the site as installed: released MAIN563 worksite (T_W11 page), released cut face (T_W04_Rock x tint 1.64 / 1.48 / 1.31), every other row flat
# WORLD-04 preview grey. Before = the ten rock rows flat MI_W04_GreyRock grey (0.30 / 0.27 / 0.24 linear); after = T_W13_BeltRock (BC sRGB x MI tint, roughness
# ORM.G, metallic 0, DirectX normal -> green flipped for Blender). Light = WORLD-04 preview sun 3.4 from sunFromUe + dark sky, AgX, exposure 0 in both.
# Usage: run_bl.ps1 -Script t3_render.py -ScriptArgs "<scene dir>|<t3 tex dir>|<w11 tex dir>|<w04 rock tex dir>|<out dir>|<views csv>[|<percent>]"
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]; SCN, TEX, W11T, W04T, OUT, VIEWS = A[0], A[1], A[2], A[3], A[4], A[5].split(',')
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene; os.makedirs(OUT, exist_ok=True)
Z = np.load(os.path.join(SCN, 'scene.npz'), allow_pickle=True); SJ = json.load(open(os.path.join(SCN, 'scene.json'), encoding='utf-8'))
GREY = {'MI_W04_GreyStructure': (0.42, 0.44, 0.46), 'MI_W04_GreyDark': (0.13, 0.14, 0.16), 'MI_W04_GreyGlass': (0.62, 0.70, 0.74), 'MI_W04_GreyRock': (0.30, 0.27, 0.24), 'MI_W04_GreyPanel': (0.56, 0.57, 0.60),
        'REUSE': (0.42, 0.44, 0.46), 'REF_Pad': (0.20, 0.21, 0.22), 'REF_Ship': (0.75, 0.74, 0.70)}
TINT = {'MI_W13_RockMass': (1.0, 1.0, 1.0), 'MI_W13_RockLoose': (0.92, 0.90, 0.88), 'CUT': (1.64, 1.48, 1.31), 'W11': (1.0, 1.0, 1.0)}
B = lambda p: Vector((p[0] / 100.0, -p[1] / 100.0, p[2] / 100.0)); mats = {}
def flat(name):
    if name not in mats:
        m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*GREY.get(name, (0.5, 0.5, 0.5)), 1); b.inputs['Roughness'].default_value = 0.6; mats[name] = m
    return mats[name]
def pbr(key, d, bc, orm, nf, metal_from_orm):
    if key in mats: return mats[key]
    m = bpy.data.materials.new(key); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; uv = nt.nodes.new('ShaderNodeUVMap'); uv.uv_map = 'UVMap'
    def img(f, cs): t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(d, f)); t.image.colorspace_settings.name = cs; nt.links.new(uv.outputs['UV'], t.inputs['Vector']); return t
    tb, to, tn = img(bc, 'sRGB'), img(orm, 'Non-Color'), img(nf, 'Non-Color'); mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1.0
    nt.links.new(tb.outputs['Color'], mul.inputs['A']); mul.inputs['B'].default_value = (*TINT[key.split('|')[0]], 1); nt.links.new(mul.outputs['Result'], b.inputs['Base Color'])
    sp = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(to.outputs['Color'], sp.inputs['Color']); nt.links.new(sp.outputs['Green'], b.inputs['Roughness'])
    if metal_from_orm: nt.links.new(sp.outputs['Blue'], b.inputs['Metallic'])
    else: b.inputs['Metallic'].default_value = 0.0
    sn = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(tn.outputs['Color'], sn.inputs['Color']); inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; nt.links.new(sn.outputs['Green'], inv.inputs[1])
    cn = nt.nodes.new('ShaderNodeCombineColor'); nt.links.new(sn.outputs['Red'], cn.inputs['Red']); nt.links.new(inv.outputs['Value'], cn.inputs['Green']); nt.links.new(sn.outputs['Blue'], cn.inputs['Blue'])
    nm = nt.nodes.new('ShaderNodeNormalMap'); nm.uv_map = 'UVMap'; nt.links.new(cn.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal']); mats[key] = m; return m
w13 = lambda mi: pbr(mi, TEX, 'T_W13_BeltRock_BC.png', 'T_W13_BeltRock_ORM.png', 'T_W13_BeltRock_N.png', False)
w11 = lambda: pbr('W11', W11T, 'T_W11_MineWorksite_BC.png', 'T_W11_MineWorksite_ORM.png', 'T_W11_MineWorksite_N.png', True)
cut = lambda: pbr('CUT', W04T, 'T_W04_Rock_BC.png', 'T_W04_Rock_ORM.png', 'T_W04_Rock_N.png', False)
def mesh(name, tris, mat, uv=None, nrm=None):
    me = bpy.data.meshes.new(name); me.from_pydata([B(p) for t in tris for p in t], [], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(tris))]); me.update()
    if uv is not None:
        L = me.uv_layers.new(name='UVMap'); U = uv.reshape(-1, 2)
        for i, lp in enumerate(me.loops): L.data[i].uv = (float(U[lp.vertex_index][0]), float(U[lp.vertex_index][1]))
    if nrm is not None:                                                                                         # the authored smooth normals, mirrored like the positions
        Nn = nrm.reshape(-1, 3); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.normals_split_custom_set([(float(Nn[lp.vertex_index][0]), -float(Nn[lp.vertex_index][1]), float(Nn[lp.vertex_index][2])) for lp in me.loops])
    ob = bpy.data.objects.new(name, me); SC.collection.objects.link(ob); ob.data.materials.append(mat); return ob
for s in sorted(set(Z['fix_slot'].tolist())): mesh('F_' + s, Z['fix_tris'][Z['fix_slot'] == s], flat(s))
for s in sorted(set(Z['w11_slot'].tolist())):
    sel = Z['w11_slot'] == s; mesh('W11_' + s, Z['w11_tris'][sel], w11() if s.startswith('W11:') else flat(s), Z['w11_uv'][sel] if s.startswith('W11:') else None)
mesh('CUT', Z['cut_tris'], cut(), Z['cut_uv'])
RI = Z['rock_inst']; ids = sorted(set(RI.tolist()))
before = [mesh('B_' + i, Z['rock_tris'][RI == i], flat('MI_W04_GreyRock'), None, Z['rock_nrm'][RI == i]) for i in ids]
after = [mesh('A_' + i, Z['rock_tris'][RI == i], w13(Z['aft_mi'][RI == i][0]), Z['aft_uv'][RI == i], Z['rock_nrm'][RI == i]) for i in ids]
wd = bpy.data.worlds.new('w'); wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = (0.035, 0.04, 0.05, 1); wd.node_tree.nodes['Background'].inputs[1].default_value = 1.0; SC.world = wd
sd = bpy.data.lights.new('SUN', 'SUN'); sd.energy = 3.4; sd.angle = math.radians(2.0); so = bpy.data.objects.new('SUN', sd); SC.collection.objects.link(so); sf = SJ['sunFromUe']
so.rotation_mode = 'QUATERNION'; so.rotation_quaternion = Vector((sf[0], -sf[1], sf[2])).normalized().to_track_quat('Z', 'Y')
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); cam.data.sensor_fit = 'HORIZONTAL'; cam.data.clip_start = 0.5; cam.data.clip_end = 3000; SC.collection.objects.link(cam); SC.camera = cam
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.threads_mode = 'FIXED'; SC.render.threads = 4; SC.cycles.samples = 32; SC.cycles.use_denoising = True; SC.cycles.max_bounces = 4
SC.render.resolution_x, SC.render.resolution_y = 1280, 720; SC.view_settings.view_transform = 'AgX'; SC.view_settings.exposure = 0.0; SC.render.image_settings.file_format = 'PNG'
if len(A) > 6: SC.render.resolution_percentage = int(A[6]); SC.cycles.samples = 12
for vid in VIEWS:
    cv = SJ['cameras'][vid]; cam.data.angle = math.radians(cv['fovH']); e, t = B(cv['eyeUeCm']), B(cv['targetUeCm']); cam.location = e; cam.rotation_euler = (t - e).to_track_quat('-Z', 'Y').to_euler()
    for state in ('before', 'after'):
        for o in before: o.hide_render = state == 'after'
        for o in after: o.hide_render = state == 'before'
        SC.render.filepath = os.path.join(OUT, 'T3R_%s_%s.png' % (vid, state)); bpy.ops.render.render(write_still=True); print('T3_RENDER', vid, state)
json.dump({'views': {v: SJ['cameras'][v] for v in VIEWS}, 'size': [1280, 720], 'percent': SC.render.resolution_percentage, 'threads': 4, 'samples': SC.cycles.samples, 'denoise': True, 'view': 'AgX, exposure 0 (both states)',
           'light': 'WORLD-04 preview sun 3.4 from sunFromUe + sky 0.035 (same in both)', 'tints': TINT, 'unchanged': 'released MAIN563 worksite + cut face textured in both states; every other row flat grey in both', 'cpuOnly': True},
          open(os.path.join(OUT, 'render-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1)
print('T3_RENDER_DONE')
