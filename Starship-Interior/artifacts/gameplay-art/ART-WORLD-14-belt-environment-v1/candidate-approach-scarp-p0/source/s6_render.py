# ART-WORLD-14 candidate-approach-scarp-p0 (Claude, MAIN610): same-camera CPU before / after of the mother rock at the ordinary approach
# pose of Scarp610/scope.json (near-exterior: site eye, basis and HFOV verbatim), 1280 x 720 full frame.
# Scene: the mother rock ALONE in both states (before = the MAIN578 source FBX, after = the candidate FBX). The ship, the pad, the
# equipment and the loose rocks of the site are NOT loaded: the MAIN578 scene caches no longer exist, so this picture compares the rock
# only. Material and light are the MAIN578 preview ones, unchanged: slot 0 = the two-scale recipe of candidate-material-rebuild-p0
# (data/material-recipe.json, its textures by path; photo detail swapped for the box-reduced stand-ins of r8_mips.py at the sizes the
# MAIN578 render used for this view), slot 1 = MI_W11_CutFace stand-in (T_W04 rock, MAIN578 tint); sun 3.4 from the MAIN578 sunSite,
# sky 0.035, AgX, exposure 0. Cycles CPU, 4 threads - a design comparison, not native / GPU evidence.
# Usage: run_bl.ps1 -Script s6_render.py -ScriptArgs "<candidate fbx>|<mip dir>|<out dir>|<tag>"
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix
A = sys.argv[sys.argv.index('--') + 1:]; CAND, MIPS, OUT, TAG = A[:4]; sys.dont_write_bytecode = True
GAME = r'C:\Users\A\Documents\ChatGPT\游戏'; LAB = os.path.join(GAME, 'Starship-Unreal-Lab'); GA = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art'); W14 = os.path.join(GA, 'ART-WORLD-14-belt-environment-v1'); R8 = os.path.join(W14, 'candidate-material-rebuild-p0')
sys.path.insert(0, os.path.join(W14, 'source-material-rebuild-p0')); import k6_fbxio as F
jl = lambda p: json.load(open(p, encoding='utf-8-sig')); CON = jl(os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-14-approach-scarp-main610.json')); SCOPE = jl(CON['scope']['path']); RECIPE = jl(os.path.join(R8, 'data', 'material-recipe.json')); OLDREP = jl(os.path.join(R8, 'reports', 'render-report.json'))
SUN = OLDREP['sunSite']; MIPSIZE = OLDREP['detailMipStandIn']['sizesPx']['near-exterior']; T04 = os.path.join(GA, 'ART-WORLD-04-outer-belt-v1', 'candidate-material-p1', 'textures')
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene; os.makedirs(OUT, exist_ok=True); mats = {}
B = lambda p: Vector((p[0] / 100.0, -p[1] / 100.0, p[2] / 100.0))
def pbr(key, d, bc, orm, nf, tint, rs):
    m = bpy.data.materials.new(key); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; uv = nt.nodes.new('ShaderNodeUVMap'); uv.uv_map = 'UVMap'
    def img(f, cs): t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(d, f)); t.image.colorspace_settings.name = cs; nt.links.new(uv.outputs['UV'], t.inputs['Vector']); return t
    tb, to = img(bc, 'sRGB'), img(orm, 'Non-Color'); mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1.0
    nt.links.new(tb.outputs['Color'], mul.inputs['A']); mul.inputs['B'].default_value = (*tint, 1); nt.links.new(mul.outputs['Result'], b.inputs['Base Color'])
    sp = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(to.outputs['Color'], sp.inputs['Color']); rm = nt.nodes.new('ShaderNodeMath'); rm.operation = 'MULTIPLY'; rm.use_clamp = True; rm.inputs[1].default_value = rs
    nt.links.new(sp.outputs['Green'], rm.inputs[0]); nt.links.new(rm.outputs['Value'], b.inputs['Roughness']); b.inputs['Metallic'].default_value = 0.0
    tn = img(nf, 'Non-Color'); sn = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(tn.outputs['Color'], sn.inputs['Color']); inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; nt.links.new(sn.outputs['Green'], inv.inputs[1])
    cn = nt.nodes.new('ShaderNodeCombineColor'); nt.links.new(sn.outputs['Red'], cn.inputs['Red']); nt.links.new(inv.outputs['Value'], cn.inputs['Green']); nt.links.new(sn.outputs['Blue'], cn.inputs['Blue'])
    nm = nt.nodes.new('ShaderNodeNormalMap'); nm.uv_map = 'UVMap'; nt.links.new(cn.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal']); return m
def mip(name, size, srgb):                                      # the stand-in for the mip level the game would pick at this view (r8_mips.py copies)
    if size >= 1024: im = bpy.data.images.load(os.path.join(R8, 'textures', name + '.png'))
    else: im = bpy.data.images.load(os.path.join(MIPS, '%s_mip%d.png' % (name, size)))
    im.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'; return im
def two_scale(key, d, rc):                                      # r8_render.two_scale node for node (the private parent of data/material-recipe.json)
    pr = rc['parameters']; m = bpy.data.materials.new(key); m.use_nodes = True; nt = m.node_tree; N_, L_ = nt.nodes, nt.links; bsdf = N_['Principled BSDF']
    uv = N_.new('ShaderNodeUVMap'); uv.uv_map = 'UVMap'
    def mapping(scale, rot=0.0, off=(0, 0)):
        mp = N_.new('ShaderNodeMapping'); mp.vector_type = 'POINT'; L_.new(uv.outputs['UV'], mp.inputs['Vector']); mp.inputs['Scale'].default_value = (scale, scale, 1); mp.inputs['Rotation'].default_value = (0, 0, math.radians(rot)); mp.inputs['Location'].default_value = (off[0], off[1], 0); return mp.outputs['Vector']
    def img(image, vec, ext='REPEAT'):
        t = N_.new('ShaderNodeTexImage'); t.image = image; t.extension = ext; L_.new(vec, t.inputs['Vector']); return t
    def math_(op, a, b=None, clamp=False):
        n = N_.new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
        for i, x in enumerate((a, b)):
            if x is None: continue
            if isinstance(x, (int, float)): n.inputs[i].default_value = x
            else: L_.new(x, n.inputs[i])
        return n.outputs[0]
    def sep(col): s = N_.new('ShaderNodeSeparateColor'); L_.new(col, s.inputs['Color']); return s.outputs
    uvP, uvS, uvM = mapping(pr['DetailTiling']), mapping(pr['SecondTiling'], pr['SecondRotationDeg'], pr['SecondOffset']), uv.outputs['UV']
    mi = bpy.data.images.load(os.path.join(d, 'T_W14_RockMacro_M.png')); mi.colorspace_settings.name = 'Non-Color'; mi.alpha_mode = 'CHANNEL_PACKED'; mac = img(mi, uvM, 'EXTEND'); ms = sep(mac.outputs['Color']); mA = mac.outputs['Alpha']; mR, mG, mB = ms[0], ms[1], ms[2]
    bcP, bcS = img(mip('T_W14_RockPhoto_BC', MIPSIZE['BCP'], True), uvP), img(mip('T_W14_RockPhoto_BC', MIPSIZE['BCS'], True), uvS)
    mix = N_.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.inputs['Factor'].default_value = pr['SecondWeight']; L_.new(bcP.outputs['Color'], mix.inputs['A']); L_.new(bcS.outputs['Color'], mix.inputs['B'])
    fac = math_('MULTIPLY', math_('ADD', 1.0, math_('MULTIPLY', math_('SUBTRACT', mB, 0.5), 2 * pr['ToneAmount'])), math_('SUBTRACT', 1.0, math_('MULTIPLY', mA, pr['CrackDarken'])))
    sc = N_.new('ShaderNodeVectorMath'); sc.operation = 'SCALE'; L_.new(mix.outputs['Result'], sc.inputs[0]); L_.new(fac, sc.inputs['Scale']); L_.new(sc.outputs[0], bsdf.inputs['Base Color'])
    oP, oS = img(mip('T_W14_RockPhoto_ORM', MIPSIZE['ORMP'], False), uvP), img(mip('T_W14_RockPhoto_ORM', MIPSIZE['ORMS'], False), uvS); orP, orS = sep(oP.outputs['Color']), sep(oS.outputs['Color'])
    rough = math_('MINIMUM', math_('MAXIMUM', math_('ADD', math_('ADD', math_('MULTIPLY', orP[1], 1 - pr['SecondWeight']), math_('MULTIPLY', orS[1], pr['SecondWeight'])), math_('MULTIPLY', mA, pr['CrackRough'])), 0.6), 0.98)
    L_.new(rough, bsdf.inputs['Roughness']); bsdf.inputs['Metallic'].default_value = 0.0
    tP, tS = img(mip('T_W14_RockPhoto_N', MIPSIZE['NP'], False), uvP), img(mip('T_W14_RockPhoto_N', MIPSIZE['NS'], False), uvS); nP, nS = sep(tP.outputs['Color']), sep(tS.outputs['Color'])
    dec = lambda c: math_('SUBTRACT', math_('MULTIPLY', c, 2.0), 1.0)
    pxP, pyP = dec(nP[0]), math_('MULTIPLY', dec(nP[1]), -1.0); pxS, pyS = dec(nS[0]), math_('MULTIPLY', dec(nS[1]), -1.0)
    mxM, myM = math_('MULTIPLY', dec(mR), pr['MacroNormal']), math_('MULTIPLY', math_('MULTIPLY', dec(mG), -1.0), pr['MacroNormal'])
    kP = math_('ADD', pr['DetailNormal'], math_('MULTIPLY', mA, pr['DetailNormalCrack']))
    th = math.radians(-pr['SecondRotationDeg']); cth, sth = math.cos(th), math.sin(th)
    rxS = math_('SUBTRACT', math_('MULTIPLY', pxS, cth), math_('MULTIPLY', pyS, sth)); ryS = math_('ADD', math_('MULTIPLY', pxS, sth), math_('MULTIPLY', pyS, cth))
    X = math_('ADD', mxM, math_('ADD', math_('MULTIPLY', pxP, kP), math_('MULTIPLY', rxS, pr['SecondNormal']))); Y = math_('ADD', myM, math_('ADD', math_('MULTIPLY', pyP, kP), math_('MULTIPLY', ryS, pr['SecondNormal'])))
    cmb = N_.new('ShaderNodeCombineXYZ'); L_.new(X, cmb.inputs['X']); L_.new(Y, cmb.inputs['Y']); cmb.inputs['Z'].default_value = 1.0
    nrm = N_.new('ShaderNodeVectorMath'); nrm.operation = 'NORMALIZE'; L_.new(cmb.outputs[0], nrm.inputs[0])
    enc = N_.new('ShaderNodeVectorMath'); enc.operation = 'MULTIPLY_ADD'; L_.new(nrm.outputs[0], enc.inputs[0]); enc.inputs[1].default_value = (0.5, 0.5, 0.5); enc.inputs[2].default_value = (0.5, 0.5, 0.5)
    nmap = N_.new('ShaderNodeNormalMap'); nmap.space = 'TANGENT'; nmap.uv_map = 'UVMap'; L_.new(enc.outputs[0], nmap.inputs['Color']); L_.new(nmap.outputs['Normal'], bsdf.inputs['Normal']); return m
def mesh(name, tris, mat, uv, nrm):
    me = bpy.data.meshes.new(name); me.from_pydata([B(p) for t in tris for p in t], [], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(tris))]); me.update()
    L = me.uv_layers.new(name='UVMap'); L.data.foreach_set('uv', np.asarray(uv, np.float32).reshape(-1))
    Nn = np.asarray(nrm).reshape(-1, 3); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.normals_split_custom_set([(float(n[0]), -float(n[1]), float(n[2])) for n in Nn])
    ob = bpy.data.objects.new(name, me); SC.collection.objects.link(ob); ob.data.materials.append(mat); return ob
def rock(path):                                                 # r8_render.rock: site cm triangles wound outward, per-corner UV and normals, slot per triangle
    g = [n for n in [n for n in F.read(path)['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]; ar = lambda nd: F.value(nd.props[0])
    VR = ar(g.one('Vertices')).reshape(-1, 3); PVI = ar(g.one('PolygonVertexIndex')).copy(); IDX = PVI.copy(); IDX[2::3] = -IDX[2::3] - 1; IDX = IDX.reshape(-1, 3)
    ln = g.one('LayerElementNormal'); NR = ar(ln.one('Normals')).reshape(-1, 3)[ar(ln.one('NormalsIndex'))].reshape(-1, 3, 3); lu = g.one('LayerElementUV'); UV = ar(lu.one('UV')).reshape(-1, 2)[ar(lu.one('UVIndex'))].reshape(-1, 3, 2)
    MAT = ar(g.one('LayerElementMaterial').one('Materials')); SW = [1, 0, 2]; PU = VR[:, SW]; TR = PU[IDX]; NC = NR[:, :, SW]
    fn = np.cross(TR[:, 1] - TR[:, 0], TR[:, 2] - TR[:, 0]); o = np.einsum('ij,ij->i', fn, NC.mean(1)) > 0
    IDXU = np.where(o[:, None], IDX, IDX[:, [0, 2, 1]]); return PU[IDXU], np.where(o[:, None, None], UV, UV[:, [0, 2, 1]]), np.where(o[:, None, None], NC, NC[:, [0, 2, 1]]), MAT
W2 = [0, 2, 1]; ROCKM = two_scale('ROCKPHOTO', os.path.join(R8, 'textures'), RECIPE); CUTM = pbr('CUT', T04, 'T_W04_Rock_BC.png', 'T_W04_Rock_ORM.png', 'T_W04_Rock_N.png', (1.64, 1.48, 1.31), 1.0)
STATE = {}
for st, path in (('before', CON['source']['path']), ('after', CAND)):
    t_, u_, n_, m_ = rock(path); STATE[st] = [mesh('ROCK_%s_%d' % (st, sl), t_[m_ == sl][:, W2], mat, u_[m_ == sl][:, W2], n_[m_ == sl][:, W2]) for sl, mat in ((0, ROCKM), (1, CUTM))]
wd = bpy.data.worlds.new('w'); wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = (0.035, 0.04, 0.05, 1); wd.node_tree.nodes['Background'].inputs[1].default_value = 1.0; SC.world = wd
sd = bpy.data.lights.new('SUN', 'SUN'); sd.energy = 3.4; sd.angle = math.radians(2.0); so = bpy.data.objects.new('SUN', sd); SC.collection.objects.link(so)
so.rotation_mode = 'QUATERNION'; so.rotation_quaternion = Vector((SUN[0], -SUN[1], SUN[2])).normalized().to_track_quat('Z', 'Y')
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); cam.data.sensor_fit = 'HORIZONTAL'; cam.data.clip_start = 0.5; cam.data.clip_end = 20000; SC.collection.objects.link(cam); SC.camera = cam
bpy.context.preferences.addons['cycles'].preferences.compute_device_type = 'NONE'
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.threads_mode = 'FIXED'; SC.render.threads = 4; SC.cycles.samples = 32; SC.cycles.use_denoising = True; SC.cycles.denoising_use_gpu = False; SC.cycles.max_bounces = 4
SC.render.resolution_x, SC.render.resolution_y = 1280, 720; SC.render.resolution_percentage = 100; SC.view_settings.view_transform = 'AgX'; SC.view_settings.exposure = 0.0; SC.render.image_settings.file_format = 'PNG'
cv = SCOPE['cameras'][0]; assert cv['view'] == 'near-exterior-after'; fw, rt, up = (np.array(x) for x in cv['basis']); cam.data.angle = math.radians(cv['horizontalFov']); cam.location = B(cv['eyeCm'])
fb, ub = Vector((fw[0], -fw[1], fw[2])), Vector((up[0], -up[1], up[2])); cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = Matrix((fb.cross(ub), ub, -fb)).transposed().to_quaternion()
for st in ('before', 'after'):
    for k, obs in STATE.items():
        for o in obs: o.hide_render = k != st
    SC.render.filepath = os.path.join(OUT, '%s_near-exterior_%s_720.png' % (TAG, st)); bpy.ops.render.render(write_still=True); print('S6_RENDER', st, flush=True)
json.dump({'view': 'near-exterior (Scarp610/scope.json cameras[0])', 'eyeSiteCm': cv['eyeCm'], 'forward': fw.tolist(), 'right': rt.tolist(), 'up': up.tolist(), 'fovH': cv['horizontalFov'], 'size': [1280, 720], 'samples': 32, 'denoise': True, 'viewTransform': 'AgX, exposure 0 (both states)',
           'sunSite': SUN, 'sun': 'strength 3.4, angle 2 deg (MAIN578 preview sun)', 'sky': [0.035, 0.04, 0.05], 'detailMipStandInPx': MIPSIZE, 'scene': 'the mother rock alone in both states; ship, pad, equipment and loose rocks of the site are NOT loaded',
           'before': 'MAIN578 source FBX', 'after': 'candidate FBX', 'material': 'MAIN578 two-scale recipe on slot 0, cut-face stand-in on slot 1; identical in both states', 'cpuOnly': True}, open(os.path.join(OUT, '%s-render-report.json' % TAG), 'w', encoding='utf-8', newline='\n'), indent=1)
print('S6_RENDER_DONE')
