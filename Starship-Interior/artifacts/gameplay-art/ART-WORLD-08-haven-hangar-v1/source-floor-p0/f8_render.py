# ART-WORLD-08 candidate-floor-p0 (Claude, MAIN556 backup): same-camera, same-light CPU before/after pairs (720p) for the two floors ONLY - the
# warehouse wall stays in its installed flat state in both images (the backup is independent of candidate-wall-p0). Scene = source-wall-p0
# h8_scene.py output (174 haven parts + approximate flat C-03). Before = HangarFloor / WarehouseFloor in the flat wmat_0012 colour (roughness 0.88);
# after = the same triangles with the new UV0 and MI_W08_HavenFloor (BC sRGB, ORM linear, no normal input = FlatNormal). The installed tex_000 detail
# is in NEITHER state. Lights / exposure / sampling identical to the wall previews. Usage: run_bl.ps1 -Script f8_render.py
# -ScriptArgs "<scene dir>|<candidate dir>|<tex dir>|<import-manifest.json>|<out dir>|<views csv>"
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]; SCN, CAND, TEX, MANP, OUT, VIEWS = A[0], A[1], A[2], A[3], A[4], A[5].split(',')
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene; os.makedirs(OUT, exist_ok=True)
Z = np.load(os.path.join(SCN, 'scene.npz'), allow_pickle=True); TR, OWN, SLOT = Z['tris'], Z['owner'], Z['slot']; SJ = json.load(open(os.path.join(SCN, 'scene.json'), encoding='utf-8'))
C = np.load(os.path.join(CAND, 'candidate-render.npz'), allow_pickle=True); CT_, CUV, COWN = C['tris'], C['uv'], C['owner']; FLOOR = set(COWN.tolist())
MAN = json.load(open(MANP, encoding='utf-8-sig')); MAT = {m['id']: m for m in MAN['materials']}
B = lambda p: Vector((p[0] / 100.0, -p[1] / 100.0, p[2] / 100.0)); mats = {}
def flat(mid):
    if mid in mats: return mats[mid]
    mm = bpy.data.materials.new(mid); mm.use_nodes = True; b = mm.node_tree.nodes['Principled BSDF']
    if mid in MAT:
        m = MAT[mid]; c = m['color']; b.inputs['Base Color'].default_value = (c['r'], c['g'], c['b'], 1); b.inputs['Roughness'].default_value = float(m.get('roughness', .6)); b.inputs['Metallic'].default_value = float(m.get('metallic', 0))
        e = m.get('emission', {'r': 0, 'g': 0, 'b': 0}); s = max(e['r'], e['g'], e['b'])
        if s > 0: b.inputs['Emission Color'].default_value = (e['r'] / s, e['g'] / s, e['b'] / s, 1); b.inputs['Emission Strength'].default_value = 4.0 * s
    else:
        col = {'c03_hull': (0.42, 0.45, 0.47), 'c03_glass': (0.03, 0.035, 0.04), 'c03_gear': (0.12, 0.12, 0.12)}.get(mid, (0.5, 0.5, 0.5)); b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = 0.5
    mats[mid] = mm; return mm
def mesh(name, tris, mat, uv=None):
    me = bpy.data.meshes.new(name); verts = [B(p) for t in tris for p in t]; me.from_pydata(verts, [], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(tris))]); me.update()
    if uv is not None:
        L = me.uv_layers.new(name='UVMap'); U = uv.reshape(-1, 2)
        for i, loop in enumerate(me.loops): L.data[i].uv = (float(U[loop.vertex_index][0]), float(U[loop.vertex_index][1]))
    for p in me.polygons: p.use_smooth = False
    ob = bpy.data.objects.new(name, me); SC.collection.objects.link(ob); ob.data.materials.append(mat); return ob
before, after = [], []
for oid in sorted(set(OWN.tolist())):
    sel = OWN == oid; ob = mesh(oid, TR[sel], flat(str(SLOT[sel][0])))
    if oid in FLOOR: before.append(ob)
fm = bpy.data.materials.new('MI_W08_HavenFloor'); fm.use_nodes = True; nt = fm.node_tree; bs = nt.nodes['Principled BSDF']; uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'UVMap'
def img(n, cs):
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(TEX, n)); t.image.colorspace_settings.name = cs; t.interpolation = 'Linear'; nt.links.new(uvn.outputs['UV'], t.inputs['Vector']); return t
tb, to = img('T_W08_HavenFloor_BC.png', 'sRGB'), img('T_W08_HavenFloor_ORM.png', 'Non-Color'); sp = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(to.outputs['Color'], sp.inputs['Color'])
nt.links.new(tb.outputs['Color'], bs.inputs['Base Color']); nt.links.new(sp.outputs['Green'], bs.inputs['Roughness']); nt.links.new(sp.outputs['Blue'], bs.inputs['Metallic'])
for pid in sorted(FLOOR):
    sel = COWN == pid; after.append(mesh('cand_' + pid, CT_[sel], fm, CUV[sel]))
wd = bpy.data.worlds.new('w'); wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = (0.03, 0.033, 0.035, 1); wd.node_tree.nodes['Background'].inputs[1].default_value = 1.0; SC.world = wd
def spot(name, pos, aim, power, ang, inner):
    L = bpy.data.lights.new(name, 'SPOT'); L.energy = power; L.spot_size = math.radians(ang); L.spot_blend = max(0.0, min(1.0, 1 - inner / ang)); L.shadow_soft_size = 0.4
    L.color = (0.894, 0.875, 0.804); o = bpy.data.objects.new(name, L); o.location = B(pos); o.rotation_euler = (B(aim) - B(pos)).to_track_quat('-Z', 'Y').to_euler(); SC.collection.objects.link(o)
for n, x, y in (('wpart_00454', 1800, -1100), ('wpart_00461', 1800, 1100), ('wpart_00488', -1800, -1100), ('wpart_00495', -1800, 1100)):
    spot(n, (x, y, 2100), (x, y, 0), 18000, 124, 21.8)
spot('wpart_00700_assumed', (0, 2150, 1000), (0, 2420, 0), 2500, 110, 30); spot('wpart_00701_assumed', (0, 2725, 600), (0, 2725, -200), 1000, 120, 30)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); cam.data.sensor_fit = 'HORIZONTAL'; cam.data.clip_start = 0.05; cam.data.clip_end = 2000; SC.collection.objects.link(cam); SC.camera = cam
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.threads_mode = 'FIXED'; SC.render.threads = 4; SC.cycles.samples = 32; SC.cycles.use_denoising = True; SC.cycles.max_bounces = 4
SC.render.resolution_x, SC.render.resolution_y = 1280, 720; SC.view_settings.view_transform = 'AgX'; SC.view_settings.exposure = 0.0; SC.render.image_settings.file_format = 'PNG'
if len(A) > 6: SC.render.resolution_percentage = int(A[6]); SC.cycles.samples = 12
for vid in VIEWS:
    cv = SJ['cameras'][vid]; cam.data.angle = math.radians(cv['fovH']); e, t = B(cv['eyeHangarCm']), B(cv['targetHangarCm']); cam.location = e; cam.rotation_euler = (t - e).to_track_quat('-Z', 'Y').to_euler()
    for state in ('before', 'after'):
        for o in before: o.hide_render = state == 'after'
        for o in after: o.hide_render = state == 'before'
        SC.render.filepath = os.path.join(OUT, 'H8F_%s_%s.png' % (vid, state)); bpy.ops.render.render(write_still=True); print('F8_RENDER', vid, state)
json.dump({'views': {v: SJ['cameras'][v] for v in VIEWS}, 'size': [1280, 720], 'threads': 4, 'samples': 32, 'denoise': True, 'view': 'AgX, exposure 0 (both states)',
           'lights': 'same as candidate-wall-p0 previews (four high-bay spots 18 kW Blender, 00700 / 00701 ASSUMED)', 'wall': 'installed flat state in both images', 'ship': 'approximate flat-colour C-03 silhouette (identical)',
           'detailTexture': 'installed tex_000 detail omitted in both states - the installed fine grain is NOT in the before image', 'cpuOnly': True}, open(os.path.join(OUT, 'render-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1)
print('F8_RENDER_DONE')
