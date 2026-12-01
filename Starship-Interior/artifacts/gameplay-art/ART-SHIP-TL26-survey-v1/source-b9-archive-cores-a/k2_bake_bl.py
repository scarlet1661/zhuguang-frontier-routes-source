# TL26-B9 archive cores, formal version A (Claude). Blender step:
#   high = the preview A cores (k1_cores.py meshes, 15,360 faces each) with the preview A rock material (layer stack, grain, side / fracture / end slots, bumps; = k1_build_bl.py)
#   low  = the game meshes of k2_low.py (UV0 from that file, UV1 box projection in metres like every TL-26 part, smooth with sharp edges over 45 deg)
#   bakes into one 2048 atlas, per core selected-to-active (cage 0.5 cm, ray 1.2 cm): base colour (EMIT of the shader colour), roughness (EMIT), tangent normal
#   (NORMAL, OpenGL, includes the high mesh shape and its shader bumps); AO on the low meshes alone (8 cm, 64 samples)
#   exports SM_TL26_SampleMain.fbx / SM_TL26_SampleControl.fbx, one slot MI_TL26_ArchiveCore, the export settings of every TL-26 part (build frame (x, -y, z), order reversed)
# Args after --: <staging-p0> <k1 cores dir> <k2 low dir> <out dir> <k1_shots.json> <res>
import bpy, bmesh, sys, os, json, math, time
import numpy as np
A = sys.argv[sys.argv.index('--') + 1:]; P0, HD, LD, OUT, SHP, RES = A[:6]; RES = int(RES)
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene; SC.unit_settings.system = 'METRIC'; SC.unit_settings.scale_length = 0.01; SC.unit_settings.length_unit = 'CENTIMETERS'
jl = lambda p: json.load(open(p, encoding='utf-8')); CJ = jl(os.path.join(HD, 'cores.json')); ROCK = jl(SHP)['cores']['materials']; VAR = 'A'
PART = {'main': 'SM_TL26_SampleMain', 'control': 'SM_TL26_SampleControl'}
def node(nt, kind, **kw):
    nd = nt.nodes.new(kind)
    for k, v in kw.items(): setattr(nd, k, v)
    return nd
def rockmat(name, cs, slot):                                               # = k1_build_bl rockmat for version A, with the colour and roughness also available to an Emission node
    rk = ROCK[VAR]; sl = rk[slot]; m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; L = nt.links.new; tc = nt.nodes.new('ShaderNodeTexCoord')
    dt = node(nt, 'ShaderNodeVectorMath', operation='DOT_PRODUCT'); dt.inputs[1].default_value = cs['stackBuild']; L(tc.outputs['Object'], dt.inputs[0])
    ma = node(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); ma.inputs[1].default_value = 1.0 / CJ['span']; ma.inputs[2].default_value = cs['stackOffset'] / CJ['span']; L(dt.outputs['Value'], ma.inputs[0])
    cx = nt.nodes.new('ShaderNodeCombineXYZ'); cx.inputs['Y'].default_value = 0.5; L(ma.outputs[0], cx.inputs['X'])
    im = nt.nodes.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(os.path.join(HD, 'stack_%s.png' % VAR), check_existing=True); im.image.colorspace_settings.name = 'sRGB'; im.extension = 'EXTEND'; im.interpolation = 'Linear'; L(cx.outputs[0], im.inputs['Vector'])
    gn = node(nt, 'ShaderNodeTexNoise'); gn.inputs['Scale'].default_value = 1.0 / rk['grainCm']; gn.inputs['Detail'].default_value = 2.0; L(tc.outputs['Object'], gn.inputs['Vector'])
    gm = node(nt, 'ShaderNodeMapRange'); gm.inputs['To Min'].default_value = 1 - rk['grainTone']; gm.inputs['To Max'].default_value = 1 + rk['grainTone']; L(gn.outputs['Fac'], gm.inputs['Value'])
    c1 = node(nt, 'ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); c1.inputs['Factor'].default_value = 1.0; L(im.outputs['Color'], c1.inputs['A']); L(gm.outputs['Result'], c1.inputs['B'])
    c2 = node(nt, 'ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); c2.inputs['Factor'].default_value = 1.0; L(c1.outputs['Result'], c2.inputs['A']); c2.inputs['B'].default_value = (sl['tone'], sl['tone'], sl['tone'], 1); col = c2.outputs['Result']
    L(col, b.inputs['Base Color']); b.inputs['Roughness'].default_value = sl['rough']
    bp = sl['bump']; hs = []
    if bp.get('drillPeriodCm'):
        wv = node(nt, 'ShaderNodeTexWave', wave_type='BANDS', bands_direction='X'); wv.inputs['Scale'].default_value = 2 * math.pi / (20.0 * bp['drillPeriodCm']); wv.inputs['Distortion'].default_value = 1.5; L(tc.outputs['Object'], wv.inputs['Vector']); hs.append((wv.outputs['Fac'], bp['drillStrength']))
    fn = node(nt, 'ShaderNodeTexNoise'); fn.inputs['Scale'].default_value = 1.0 / bp['noiseCm']; fn.inputs['Detail'].default_value = 4.0; fn.inputs['Roughness'].default_value = 0.6; L(tc.outputs['Object'], fn.inputs['Vector']); hs.append((fn.outputs['Fac'], bp['noiseStrength']))
    nrm = None
    for h, st in hs:
        bu = node(nt, 'ShaderNodeBump'); bu.inputs['Strength'].default_value = st; bu.inputs['Distance'].default_value = 0.03; L(h, bu.inputs['Height'])
        if nrm is not None: L(nrm, bu.inputs['Normal'])
        nrm = bu.outputs['Normal']
    L(nrm, b.inputs['Normal'])
    em = nt.nodes.new('ShaderNodeEmission'); rv = nt.nodes.new('ShaderNodeValue'); rv.outputs[0].default_value = sl['rough']; rc = nt.nodes.new('ShaderNodeCombineColor'); [L(rv.outputs[0], rc.inputs[k]) for k in ('Red', 'Green', 'Blue')]
    return {'m': m, 'nt': nt, 'b': b, 'out': nt.nodes['Material Output'], 'em': em, 'col': col, 'rough': rc.outputs[0]}
HIGH, LOW, HM = {}, {}, []
for core in ('main', 'control'):
    cs = CJ['cores']['%s_%s' % (VAR, core)]; Z = np.load(os.path.join(HD, cs['npz'])); Vs = Z['verts'] * [1, -1, 1]; cnt = Z['faces']; ix = Z['idx']; st_ = np.r_[0, np.cumsum(cnt)]
    me = bpy.data.meshes.new('high_' + core); me.from_pydata([tuple(v) for v in Vs], [], [list(ix[st_[k]:st_[k + 1]][::-1]) for k in range(len(cnt))]); me.update()
    for slot in ('side', 'fracture', 'end'): M_ = rockmat('rock_%s_%s' % (core, slot), cs, slot); HM.append(M_); me.materials.append(M_['m'])
    me.polygons.foreach_set('material_index', Z['mat'].astype(np.int32)); me.polygons.foreach_set('use_smooth', np.ones(len(cnt), bool))
    bm = bmesh.new(); bm.from_mesh(me)
    for e in bm.edges: e.smooth = not (len(e.link_faces) == 2 and e.link_faces[0].material_index != e.link_faces[1].material_index and e.calc_face_angle(0) > math.radians(40))
    bm.to_mesh(me); bm.free(); me.update(); ob = bpy.data.objects.new('high_' + core, me); SC.collection.objects.link(ob); HIGH[core] = ob
    Z = np.load(os.path.join(LD, 'low_A_%s.npz' % core)); Vs = Z['verts'] * [1, -1, 1]; cnt = Z['faces']; ix = Z['idx']; uv = Z['uv']; st_ = np.r_[0, np.cumsum(cnt)]
    F = [list(ix[st_[k]:st_[k + 1]][::-1]) for k in range(len(cnt))]; U0 = np.concatenate([uv[st_[k]:st_[k + 1]][::-1] for k in range(len(cnt))])
    me = bpy.data.meshes.new(PART[core]); me.from_pydata([tuple(v) for v in Vs], [], F); me.update(); U1 = []
    for f in F:
        Pb = Vs[f]; nrm = np.zeros(3)
        for i in range(len(Pb)): nrm += np.cross(Pb[i], Pb[(i + 1) % len(Pb)])
        ax = int(np.argmax(np.abs(nrm))); keep = [a for a in range(3) if a != ax]; U1.append(Pb[:, keep] / 100.0)
    for nm, arr in (('UVMap', U0), ('UV1', np.concatenate(U1))):
        lay = me.uv_layers.new(name=nm); lay.data.foreach_set('uv', arr.astype(np.float32).ravel())
    me.uv_layers['UVMap'].active = True; me.uv_layers['UVMap'].active_render = True; me.polygons.foreach_set('use_smooth', np.ones(len(cnt), bool))
    bm = bmesh.new(); bm.from_mesh(me)
    for e in bm.edges: e.smooth = len(e.link_faces) == 2 and e.calc_face_angle(0) < math.radians(45)
    bm.to_mesh(me); bm.free(); me.update(); ob = bpy.data.objects.new(PART[core], me); SC.collection.objects.link(ob); LOW[core] = ob
IMG = bpy.data.images.new('bake', RES, RES, alpha=True, float_buffer=True); IMG.colorspace_settings.name = 'Non-Color'
TM = bpy.data.materials.new('MI_TL26_ArchiveCore'); TM.use_nodes = True; tx = TM.node_tree.nodes.new('ShaderNodeTexImage'); tx.image = IMG; TM.node_tree.nodes.active = tx
for ob in LOW.values(): ob.data.materials.append(TM)
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.threads_mode = 'FIXED'; SC.render.threads = 4; SC.cycles.seed = 3; SC.cycles.use_denoising = False
try: bpy.context.preferences.addons['cycles'].preferences.compute_device_type = 'NONE'
except Exception: pass
w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (1, 1, 1, 1); SC.world = w; w.light_settings.distance = 8.0
bk = SC.render.bake; bk.target = 'IMAGE_TEXTURES'; bk.margin = 16; bk.margin_type = 'EXTEND'; bk.use_clear = False
def link(kind):
    for M_ in HM:
        nt = M_['nt']
        for l in list(M_['out'].inputs['Surface'].links): nt.links.remove(l)
        for l in list(M_['em'].inputs['Color'].links): nt.links.remove(l)
        if kind == 'col': nt.links.new(M_['col'], M_['em'].inputs['Color']); nt.links.new(M_['em'].outputs[0], M_['out'].inputs['Surface'])
        elif kind == 'rough': nt.links.new(M_['rough'], M_['em'].inputs['Color']); nt.links.new(M_['em'].outputs[0], M_['out'].inputs['Surface'])
        else: nt.links.new(M_['b'].outputs[0], M_['out'].inputs['Surface'])
def bake(name, kind, btype, samples, s2a=True, **kw):
    t = time.time(); link(kind); SC.cycles.samples = samples; IMG.pixels.foreach_set(np.zeros(RES * RES * 4, np.float32))
    for core in ('main', 'control'):
        for o in bpy.data.objects: o.select_set(False); o.hide_render = False
        lo, hi = LOW[core], HIGH[core]
        if s2a: hi.select_set(True)
        else:
            for o in HIGH.values(): o.hide_render = True
        lo.select_set(True); bpy.context.view_layer.objects.active = lo
        bpy.ops.object.bake(type=btype, use_selected_to_active=s2a, cage_extrusion=0.5, max_ray_distance=1.2, **kw)
    for o in bpy.data.objects: o.hide_render = False
    px = np.empty(RES * RES * 4, np.float32); IMG.pixels.foreach_get(px); os.makedirs(os.path.join(OUT, 'bake'), exist_ok=True); np.save(os.path.join(OUT, 'bake', name + '.npy'), px.reshape(RES, RES, 4)); print('K2_BAKE', name, round(time.time() - t, 1), flush=True)
bake('colour', 'col', 'EMIT', 16)
bake('rough', 'rough', 'EMIT', 4)
bake('normal', 'shade', 'NORMAL', 16, normal_space='TANGENT', normal_r='POS_X', normal_g='POS_Y', normal_b='POS_Z')
bake('ao', 'shade', 'AO', 64, s2a=False)
# ---------------------------------------------------------------- export
TM.name = 'bake_target'; FM = bpy.data.materials.new('MI_TL26_ArchiveCore'); assert FM.name == 'MI_TL26_ArchiveCore', FM.name          # one plain shared slot material (no .001 name)
for ob in LOW.values(): ob.data.materials.clear(); ob.data.materials.append(FM)
for o in list(HIGH.values()): bpy.data.objects.remove(o, do_unlink=True)
os.makedirs(os.path.join(OUT, 'fbx'), exist_ok=True); os.makedirs(os.path.join(OUT, 'blend'), exist_ok=True); os.makedirs(os.path.join(OUT, 'data'), exist_ok=True)
import io_scene_fbx.export_fbx_bin as fbx_export
fbx_export.units_blender_to_fbx_factor = lambda scene: 1.0
REP = {}
for core, ob in LOW.items():
    for o2 in bpy.data.objects: o2.select_set(False)
    ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, 'fbx', ob.name + '.fbx'), use_selection=True, use_active_collection=False, global_scale=1.0, apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Y', axis_up='Z',
                             use_space_transform=True, bake_space_transform=False, object_types={'MESH'}, use_mesh_modifiers=True, mesh_smooth_type='EDGE', add_leaf_bones=False, bake_anim=False, path_mode='STRIP')
    REP[ob.name] = {'triangles': int(sum(len(p.vertices) - 2 for p in ob.data.polygons)), 'polygons': len(ob.data.polygons), 'slot': ob.data.materials[0].name, 'uv': [l.name for l in ob.data.uv_layers]}
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'blend', 'k2_cores.blend'), compress=True)
json.dump({'blender': bpy.app.version_string, 'files': REP, 'bake': {'resolution': RES, 'cageCm': 0.5, 'rayCm': 1.2, 'aoDistanceCm': 8.0}}, open(os.path.join(OUT, 'data', 'build-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1); print('K2_DONE', REP, flush=True)
