# ART-WORLD-11 candidate-ore-bin-roof-p0 (Claude, MAIN611): same-camera CPU before / after at the ordinary berth pose of OreBin611/scope.json
# (berth-wide-after: site eye, forward, up and HFOV verbatim), 1280 x 720 full frame.
# Scene, identical in both states except the three ore bins: the rows of the installed assembly.json for site belt_mine whose mesh exists in the
# frozen MAIN563 package (loading gantry, conveyor, crusher, derrick, the three ore bins) + the flat pad box + the ship reference box.
# NOT loaded: the mother rock, the loose rocks, the deck plates, the MAIN577 equipment, the pad side bases, the real ship, the HUD.
# before = the installed SM_W04_Mine_OreBin.fbx on rows 010 / 011 / 012; after = the candidate FBX on the same three rows.
# Material: the MAIN563 page (BC / ORM / N) on both slots, as in the MAIN563 preview; 'grey' mode paints every bin face one flat grey to judge
# form only. Light: the fixed source sun of the MAIN578 berth preview (sunSite, 3.4) + sky 0.035, AgX, exposure 0. Cycles CPU, 4 threads.
# Also writes a first-hit id map of the after state (object, FBX triangle ordinal) for the pixel statistics.
# Usage: run_bl.ps1 -Script o1_render.py -ScriptArgs "<candidate fbx>|<out dir>|<tag>|<modes csv: tex,grey>[|<samples>]"
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix
A = sys.argv[sys.argv.index('--') + 1:]; CAND, OUT, TAG = A[:3]; MODES = A[3].split(','); SAMPLES = int(A[4]) if len(A) > 4 else 32; sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from o1_common import *
TEX = os.path.join(W11, 'candidate-main-p0', 'textures'); FBXD = os.path.join(W11, 'candidate-main-p0', 'fbx'); ASM = jl(CON['assembly']['path']); assert sha(CON['assembly']['path']) == CON['assembly']['sha256']
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene; os.makedirs(OUT, exist_ok=True); mats = {}
B = lambda p: Vector((p[0] / 100.0, -p[1] / 100.0, p[2] / 100.0)); BD = lambda d: Vector((d[0], -d[1], d[2]))
def flat(name, col):
    if name not in mats:
        m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = 0.6; mats[name] = m
    return mats[name]
def page():
    if 'PAGE' in mats: return mats['PAGE']
    m = bpy.data.materials.new('MI_W11'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; uv = nt.nodes.new('ShaderNodeUVMap'); uv.uv_map = 'UVMap'
    def img(f, cs): t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(TEX, f)); t.image.colorspace_settings.name = cs; nt.links.new(uv.outputs['UV'], t.inputs['Vector']); return t
    tb, to, tn = img('T_W11_MineWorksite_BC.png', 'sRGB'), img('T_W11_MineWorksite_ORM.png', 'Non-Color'), img('T_W11_MineWorksite_N.png', 'Non-Color'); sp = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(to.outputs['Color'], sp.inputs['Color'])
    nt.links.new(tb.outputs['Color'], b.inputs['Base Color']); nt.links.new(sp.outputs['Green'], b.inputs['Roughness']); nt.links.new(sp.outputs['Blue'], b.inputs['Metallic'])
    sn = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(tn.outputs['Color'], sn.inputs['Color']); inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; nt.links.new(sn.outputs['Green'], inv.inputs[1])
    cn = nt.nodes.new('ShaderNodeCombineColor'); nt.links.new(sn.outputs['Red'], cn.inputs['Red']); nt.links.new(inv.outputs['Value'], cn.inputs['Green']); nt.links.new(sn.outputs['Blue'], cn.inputs['Blue'])
    nm = nt.nodes.new('ShaderNodeNormalMap'); nm.uv_map = 'UVMap'; nt.links.new(cn.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal']); mats['PAGE'] = m; return m
CACHE = {}
def fbx(path):
    if path not in CACHE: CACHE[path] = Bin(path).corners()
    return CACHE[path]
def mesh(name, path, row):
    T, Nn, U = fbx(path); Rm = np.array([row['xAxisUe'], row['yAxisUe'], row['zAxisUe']]).T; W = place(T.reshape(-1, 3), row); Nw = Nn.reshape(-1, 3) @ Rm.T
    me = bpy.data.meshes.new(name); me.from_pydata([B(p) for p in W], [], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(T))]); me.update(); L = me.uv_layers.new(name='UVMap'); Uf = U.reshape(-1, 2)
    for i, lp in enumerate(me.loops): L.data[i].uv = (float(Uf[lp.vertex_index][0]), float(Uf[lp.vertex_index][1]))
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    if hasattr(me, 'use_auto_smooth'): me.use_auto_smooth = True
    me.normals_split_custom_set([tuple(BD(Nw[lp.vertex_index]).normalized()) for lp in me.loops]); me.update()
    ob = bpy.data.objects.new(name, me); SC.collection.objects.link(ob); ob.data.materials.append(page()); return ob
def boxob(name, lo, hi, col):
    V = [B((x, y, z)) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]; Q = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], Q); me.update(); ob = bpy.data.objects.new(name, me); SC.collection.objects.link(ob); ob.data.materials.append(flat(name, col)); return ob
before, after, loaded, missing = [], [], [], {}
for row in [r for r in ASM['pieces'] if r['site'] == 'belt_mine']:
    name = row['asset'].rsplit('/', 1)[1]; path = os.path.join(FBXD, name + '.fbx')
    if not os.path.exists(path): missing[name] = missing.get(name, 0) + 1; continue
    loaded.append(row['id'])
    if row['id'] in ROWS:
        assert row['locationUeCm'] == ROWS[row['id']]['locationUeCm']; before.append(mesh('B_' + row['id'], SRC, row)); after.append(mesh('A_' + row['id'], CAND, row))
    else: mesh('S_' + row['id'], path, row)
assert len(before) == 3, loaded
boxob('REF_Pad', (-7000, -6000, -215), (7000, 6000, -165), (0.20, 0.21, 0.22)); boxob('REF_Ship', (-900, -362, -165), (905, 362, 284), (0.75, 0.74, 0.70))
wd = bpy.data.worlds.new('w'); wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = (0.035, 0.04, 0.05, 1); wd.node_tree.nodes['Background'].inputs[1].default_value = 1.0; SC.world = wd
sd = bpy.data.lights.new('SUN', 'SUN'); sd.energy = 3.4; sd.angle = math.radians(2.0); so = bpy.data.objects.new('SUN', sd); SC.collection.objects.link(so); so.rotation_mode = 'QUATERNION'; so.rotation_quaternion = BD(SUN_SITE).normalized().to_track_quat('Z', 'Y')
eye, fw, rt, up, fov = camera(); cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); cam.data.sensor_fit = 'HORIZONTAL'; cam.data.clip_start = 0.5; cam.data.clip_end = 5000; cam.data.angle = math.radians(fov); SC.collection.objects.link(cam); SC.camera = cam
fb, ub = BD(fw).normalized(), BD(up).normalized(); xb = fb.cross(ub).normalized(); M = Matrix((xb, ub, -fb)).transposed().to_4x4(); M.translation = B(eye); cam.matrix_world = M
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.threads_mode = 'FIXED'; SC.render.threads = 4; SC.cycles.samples = SAMPLES; SC.cycles.use_denoising = True; SC.cycles.max_bounces = 4
SC.render.resolution_x, SC.render.resolution_y = 1280, 720; SC.render.resolution_percentage = 100; SC.view_settings.view_transform = 'AgX'; SC.view_settings.exposure = 0.0; SC.render.image_settings.file_format = 'PNG'
GREY = flat('BIN_GREY', (0.42, 0.42, 0.42)); files = {}
for mode in MODES:
    for o in before + after: o.data.materials[0] = GREY if mode == 'grey' else page()
    for state in ('before', 'after'):
        for o in before: o.hide_render = state == 'after'
        for o in after: o.hide_render = state == 'before'
        fn = '%s_berth-wide_%s%s_720.png' % (TAG, 'grey-' if mode == 'grey' else '', state); SC.render.filepath = os.path.join(OUT, fn); bpy.ops.render.render(write_still=True); files['%s/%s' % (mode, state)] = fn; print('O1_RENDER', fn)
# first-hit id map of the after state
for o in before: o.hide_viewport = True
bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); f_px = 640.0 / math.tan(math.radians(fov / 2)); OBJ = np.zeros((720, 1280), np.int16); FACE = np.full((720, 1280), -1, np.int32); ids = {'A_belt_mine/010': 10, 'A_belt_mine/011': 11, 'A_belt_mine/012': 12}; o3 = B(eye)
for y in range(720):
    for x in range(1280):
        d = fw + rt * ((x + 0.5 - 640.0) / f_px) + up * ((360.0 - (y + 0.5)) / f_px); hit, loc, nrm, fi, ob, _ = SC.ray_cast(dg, o3, BD(d).normalized())
        if hit: OBJ[y, x] = ids.get(ob.name, 1); FACE[y, x] = fi
assert (OBJ == 11).sum() > 1000, 'the id map does not see bin 011'
np.savez_compressed(os.path.join(OUT, TAG + '_idmap.npz'), obj=OBJ, face=FACE)
json.dump({'view': 'berth-wide-after (OreBin611/scope.json camera, verbatim)', 'eyeSiteCm': eye.tolist(), 'forward': fw.tolist(), 'right': rt.tolist(), 'up': up.tolist(), 'fovH': fov, 'size': [1280, 720], 'samples': SAMPLES, 'denoise': True, 'threads': 4,
           'viewTransform': 'AgX, exposure 0 (both states)', 'sunSite': SUN_SITE.tolist(), 'sun': 'strength 3.4, angle 2 deg (the fixed source sun of the MAIN578 berth preview)', 'sky': [0.035, 0.04, 0.05],
           'loadedRows': loaded, 'rowsWithoutAMeshInTheMain563Package': missing, 'stateDifference': 'rows belt_mine/010, 011, 012: before = installed FBX, after = candidate FBX; everything else identical',
           'notLoaded': 'mother rock, loose rocks, deck plates, MAIN577 equipment, pad side bases, the real ship (a reference box stands in), HUD', 'material': 'the MAIN563 page on both slots (as in the MAIN563 preview); grey mode: one flat grey on every bin face',
           'files': files, 'idMap': TAG + '_idmap.npz (after state, first hit: bin row number, FBX triangle ordinal)', 'cpuOnly': True}, open(os.path.join(OUT, TAG + '-render-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('O1_RENDER_DONE')
