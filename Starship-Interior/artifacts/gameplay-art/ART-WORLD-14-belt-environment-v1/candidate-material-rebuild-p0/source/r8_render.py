# ART-WORLD-14 candidate-material-rebuild-p0 (Claude, MAIN578): the two same-camera CPU before / after pairs at the r11 ordinary BEFORE poses of RockMaterial578/views.json
# (near-exterior, berth-wide; eye / forward / up / FOV verbatim; ship placed rigidly from the r11 receipt) under the fixed source sun (Surface577/views.json sunSite).
# Both states = the installed site (MAIN563 worksite, cut face, MAIN568 rocks / decks, 61 MAIN571 rocks, MAIN577 equipment members, the two installed pad side bases from the
# frozen candidate-pad-supports-p0-r1 FBX, pad box, ship); the mother rock is the 9920-triangle mesh in both: before = installed UV0 + MI_W13_RockMass (T_W13 atlas) on slot 0,
# after = the r8 FBX (new slot-0 UV0) + the two-scale private material built from data/material-recipe.json; slot 1 MI_W11_CutFace unchanged in both.
# Light: sun 3.4 from sunSite + sky 0.035, AgX, exposure 0, identical in both states. Cycles CPU - a design comparison, not native / GPU evidence.
# Usage: run_bl.ps1 -Script r8_render.py -ScriptArgs "<m1>|<c1>|<t3>|<d3>|<j5>|<W13 tex>|<W11 tex>|<W04 tex>|<W10 tex>|<out dir>|<views csv>|<r8 build dir>|<tag>[|<percent>]"
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix
A = sys.argv[sys.argv.index('--') + 1:]; M1, C1, T3, D3, J5, T13, T11, T04, T10, OUT = A[:10]; VIEWS = A[10].split(','); R8 = A[11]; TAG = A[12]
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as F
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene; os.makedirs(OUT, exist_ok=True)
Z = np.load(os.path.join(M1, 'scene', 'scene.npz'), allow_pickle=True)
C = np.load(os.path.join(C1, 'candidate-render.npz'), allow_pickle=True); T = np.load(os.path.join(T3, 'candidate-render.npz'), allow_pickle=True); Dk = np.load(os.path.join(D3, 'candidate-render.npz'), allow_pickle=True); JN = np.load(os.path.join(J5, 'candidate-render.npz'))
GAME = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab'); GA = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art')
jl = lambda p: json.load(open(p, encoding='utf-8-sig'))
CT = jl(os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-14-rock-material-main578.json')); OLD = jl(os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-14-surface-readability-main577.json'))
SRCS = {os.path.basename(s['path']): s['path'] for s in OLD['sources']}; EX = jl(os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-14-mother-rock-main574.json')); SRCS.update({os.path.basename(s['path']): s['path'] for s in EX['sources'] if os.path.basename(s['path']) not in SRCS})
ROWS = {r['id']: r for r in jl(SRCS['existing-scene.json'])['pieces']}; LAY = jl(SRCS['environment571.json'])
VJ = jl(CT['views']['path']); SUNS = jl(VJ['lightingReference']['path'])['sunSite']; RECIPE = jl(os.path.join(R8, 'data', 'material-recipe.json'))
def receipt(path):
    for enc in ('utf-16', 'utf-8-sig'):
        try: return json.load(open(path, encoding=enc))
        except Exception: pass
    raise RuntimeError(path)
P3 = lambda s: np.array([float(z.split('=')[1]) for z in s.split()])
def wbasis(rot):
    p, y = math.radians(rot[0]), math.radians(rot[1]); return np.array([math.cos(p) * math.cos(y), math.cos(p) * math.sin(y), math.sin(p)]), np.array([-math.sin(y), math.cos(y), 0.0]), np.array([-math.sin(p) * math.cos(y), -math.sin(p) * math.sin(y), math.cos(p)])
CAMS = {}
for v in VJ['views']:
    if v['height'] != 720: continue
    vid = v['name']; f, r, u = (np.array(v[k]) for k in ('siteForward', 'siteRight', 'siteUp')); c = {'eyeUeCm': v['siteEyeCm'], 'forward': f.tolist(), 'up': u.tolist(), 'right': r.tolist(), 'fovH': v['horizontalFov'], 'shipSiteCm': None}
    smp = [s for s in receipt(v['sourceReceipt']['path'])['presentationMetrics']['samples'] if s['file'] == vid + '-before.png'][0]; wf, wr, wu = wbasis(P3(smp['rotation'])); R = np.stack([f, r, u], 1) @ np.stack([wf, wr, wu], 1).T
    if smp['siteRoot'].split('|')[1] != '0.000000,0.000000,0.000000': c['shipSiteCm'] = (np.array(v['siteEyeCm']) - R @ P3(smp['camera'])).tolist(); c['shipToSite'] = R.tolist()
    CAMS[vid] = c
GREY = {'MI_W04_GreyStructure': (0.42, 0.44, 0.46), 'MI_W04_GreyDark': (0.13, 0.14, 0.16), 'MI_W04_GreyGlass': (0.62, 0.70, 0.74), 'MI_W04_GreyRock': (0.30, 0.27, 0.24), 'MI_W04_GreyPanel': (0.56, 0.57, 0.60), 'REUSE': (0.42, 0.44, 0.46), 'REF_Pad': (0.20, 0.21, 0.22), 'REF_Ship': (0.75, 0.74, 0.70)}
B = lambda p: Vector((p[0] / 100.0, -p[1] / 100.0, p[2] / 100.0)); mats = {}
def flat(name):
    if name not in mats:
        m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*GREY.get(name, (0.5, 0.5, 0.5)), 1); b.inputs['Roughness'].default_value = 0.6; mats[name] = m
    return mats[name]
def pbr(key, d, bc, orm, nf, tint, rs, metal):
    if key in mats: return mats[key]
    m = bpy.data.materials.new(key); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; uv = nt.nodes.new('ShaderNodeUVMap'); uv.uv_map = 'UVMap'
    def img(f, cs): t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(d, f)); t.image.colorspace_settings.name = cs; nt.links.new(uv.outputs['UV'], t.inputs['Vector']); return t
    tb, to = img(bc, 'sRGB'), img(orm, 'Non-Color'); mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1.0
    nt.links.new(tb.outputs['Color'], mul.inputs['A']); mul.inputs['B'].default_value = (*tint, 1); nt.links.new(mul.outputs['Result'], b.inputs['Base Color'])
    sp = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(to.outputs['Color'], sp.inputs['Color']); rm = nt.nodes.new('ShaderNodeMath'); rm.operation = 'MULTIPLY'; rm.use_clamp = True; rm.inputs[1].default_value = rs
    nt.links.new(sp.outputs['Green'], rm.inputs[0]); nt.links.new(rm.outputs['Value'], b.inputs['Roughness'])
    if metal: nt.links.new(sp.outputs['Blue'], b.inputs['Metallic'])
    else: b.inputs['Metallic'].default_value = 0.0
    if nf:
        tn = img(nf, 'Non-Color'); sn = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(tn.outputs['Color'], sn.inputs['Color']); inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; nt.links.new(sn.outputs['Green'], inv.inputs[1])
        cn = nt.nodes.new('ShaderNodeCombineColor'); nt.links.new(sn.outputs['Red'], cn.inputs['Red']); nt.links.new(inv.outputs['Value'], cn.inputs['Green']); nt.links.new(sn.outputs['Blue'], cn.inputs['Blue'])
        nm = nt.nodes.new('ShaderNodeNormalMap'); nm.uv_map = 'UVMap'; nt.links.new(cn.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    mats[key] = m; return m
def two_scale(key, d, rc):                                                                # the private parent of data/material-recipe.json, node for node
    if key in mats: return mats[key]
    pr = rc['parameters']; m = bpy.data.materials.new(key); m.use_nodes = True; nt = m.node_tree; N_, L_ = nt.nodes, nt.links; bsdf = N_['Principled BSDF']
    uv = N_.new('ShaderNodeUVMap'); uv.uv_map = 'UVMap'
    def mapping(scale, rot=0.0, off=(0, 0)):
        mp = N_.new('ShaderNodeMapping'); mp.vector_type = 'POINT'; L_.new(uv.outputs['UV'], mp.inputs['Vector']); mp.inputs['Scale'].default_value = (scale, scale, 1); mp.inputs['Rotation'].default_value = (0, 0, math.radians(rot)); mp.inputs['Location'].default_value = (off[0], off[1], 0); return mp.outputs['Vector']
    def img(f, cs, vec, ext='REPEAT'):
        t = N_.new('ShaderNodeTexImage'); t.image = bpy.data.images.get(f) or bpy.data.images.load(os.path.join(d, f)); t.image.colorspace_settings.name = cs; t.extension = ext; L_.new(vec, t.inputs['Vector']); return t
    def math_(op, a, b=None, clamp=False):
        n = N_.new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
        for i, x in enumerate((a, b)):
            if x is None: continue
            if isinstance(x, (int, float)): n.inputs[i].default_value = x
            else: L_.new(x, n.inputs[i])
        return n.outputs[0]
    def sep(col): s = N_.new('ShaderNodeSeparateColor'); L_.new(col, s.inputs['Color']); return s.outputs
    uvP, uvS, uvM = mapping(pr['DetailTiling']), mapping(pr['SecondTiling'], pr['SecondRotationDeg'], pr['SecondOffset']), uv.outputs['UV']
    mac = img('T_W14_RockMacro_M.png', 'Non-Color', uvM, 'EXTEND'); mac.image.alpha_mode = 'CHANNEL_PACKED'; ms = sep(mac.outputs['Color']); mA = mac.outputs['Alpha']; mR, mG, mB = ms[0], ms[1], ms[2]
    bcP, bcS = img('T_W14_RockPhoto_BC.png', 'sRGB', uvP), img('T_W14_RockPhoto_BC.png', 'sRGB', uvS); DETAIL.extend([(bcP, 'BC', 'P'), (bcS, 'BC', 'S')])
    mix = N_.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.inputs['Factor'].default_value = pr['SecondWeight']; L_.new(bcP.outputs['Color'], mix.inputs['A']); L_.new(bcS.outputs['Color'], mix.inputs['B'])
    fac = math_('MULTIPLY', math_('ADD', 1.0, math_('MULTIPLY', math_('SUBTRACT', mB, 0.5), 2 * pr['ToneAmount'])), math_('SUBTRACT', 1.0, math_('MULTIPLY', mA, pr['CrackDarken'])))
    sc = N_.new('ShaderNodeVectorMath'); sc.operation = 'SCALE'; L_.new(mix.outputs['Result'], sc.inputs[0]); L_.new(fac, sc.inputs['Scale']); L_.new(sc.outputs[0], bsdf.inputs['Base Color'])
    oP, oS = img('T_W14_RockPhoto_ORM.png', 'Non-Color', uvP), img('T_W14_RockPhoto_ORM.png', 'Non-Color', uvS); DETAIL.extend([(oP, 'ORM', 'P'), (oS, 'ORM', 'S')]); orP, orS = sep(oP.outputs['Color']), sep(oS.outputs['Color'])
    rough = math_('MINIMUM', math_('MAXIMUM', math_('ADD', math_('ADD', math_('MULTIPLY', orP[1], 1 - pr['SecondWeight']), math_('MULTIPLY', orS[1], pr['SecondWeight'])), math_('MULTIPLY', mA, pr['CrackRough'])), 0.6), 0.98)
    L_.new(rough, bsdf.inputs['Roughness']); bsdf.inputs['Metallic'].default_value = 0.0
    tP, tS = img('T_W14_RockPhoto_N.png', 'Non-Color', uvP), img('T_W14_RockPhoto_N.png', 'Non-Color', uvS); DETAIL.extend([(tP, 'N', 'P'), (tS, 'N', 'S')]); nP, nS = sep(tP.outputs['Color']), sep(tS.outputs['Color'])
    dec = lambda c: math_('SUBTRACT', math_('MULTIPLY', c, 2.0), 1.0)
    pxP, pyP = dec(nP[0]), math_('MULTIPLY', dec(nP[1]), -1.0)                            # DirectX green -> tangent +Y (Blender / OpenGL)
    pxS, pyS = dec(nS[0]), math_('MULTIPLY', dec(nS[1]), -1.0)
    mxM, myM = math_('MULTIPLY', dec(mR), pr['MacroNormal']), math_('MULTIPLY', math_('MULTIPLY', dec(mG), -1.0), pr['MacroNormal'])
    kP = math_('ADD', pr['DetailNormal'], math_('MULTIPLY', mA, pr['DetailNormalCrack']))
    th = math.radians(-pr['SecondRotationDeg']); cth, sth = math.cos(th), math.sin(th)       # rotate the secondary sample's xy back by -rotation
    rxS = math_('SUBTRACT', math_('MULTIPLY', pxS, cth), math_('MULTIPLY', pyS, sth)); ryS = math_('ADD', math_('MULTIPLY', pxS, sth), math_('MULTIPLY', pyS, cth))
    X = math_('ADD', mxM, math_('ADD', math_('MULTIPLY', pxP, kP), math_('MULTIPLY', rxS, pr['SecondNormal']))); Y = math_('ADD', myM, math_('ADD', math_('MULTIPLY', pyP, kP), math_('MULTIPLY', ryS, pr['SecondNormal'])))
    cmb = N_.new('ShaderNodeCombineXYZ'); L_.new(X, cmb.inputs['X']); L_.new(Y, cmb.inputs['Y']); cmb.inputs['Z'].default_value = 1.0
    nrm = N_.new('ShaderNodeVectorMath'); nrm.operation = 'NORMALIZE'; L_.new(cmb.outputs[0], nrm.inputs[0])
    enc = N_.new('ShaderNodeVectorMath'); enc.operation = 'MULTIPLY_ADD'; L_.new(nrm.outputs[0], enc.inputs[0]); enc.inputs[1].default_value = (0.5, 0.5, 0.5); enc.inputs[2].default_value = (0.5, 0.5, 0.5)
    nmap = N_.new('ShaderNodeNormalMap'); nmap.space = 'TANGENT'; nmap.uv_map = 'UVMap'; L_.new(enc.outputs[0], nmap.inputs['Color']); L_.new(nmap.outputs['Normal'], bsdf.inputs['Normal'])
    mats[key] = m; return m
DETAIL = []                                                                              # (image node, map, sample P/S) of the photo detail: swapped per view for a mip-level stand-in
MIPV = {}
def mip_variant(base_img, size, srgb):                                                   # Cycles samples without mips: the box-reduced copy (r8_mips.py) at the level the game would pick
    key = (base_img.name, size)
    if key in MIPV: return MIPV[key]
    if size >= 1024: MIPV[key] = base_img; return base_img
    im = bpy.data.images.load(os.path.join(R8, 'preview_mips', '%s_mip%d.png' % (os.path.splitext(base_img.name)[0], size))); im.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'
    MIPV[key] = im; return im
W13 = {'MI_W13_RockMass': (1.0, 1.0, 1.0), 'MI_W13_RockLoose': (0.92, 0.90, 0.88)}
w13 = lambda mi: pbr(mi, T13, 'T_W13_BeltRock_BC.png', 'T_W13_BeltRock_ORM.png', 'T_W13_BeltRock_N.png', W13[mi], 1.0, False)
def mesh(name, tris, mat, uv=None, nrm=None):
    me = bpy.data.meshes.new(name); me.from_pydata([B(p) for t in tris for p in t], [], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(tris))]); me.update()
    if uv is not None:
        L = me.uv_layers.new(name='UVMap'); U = np.asarray(uv).reshape(-1, 2)
        for i, lp in enumerate(me.loops): L.data[i].uv = (float(U[lp.vertex_index][0]), float(U[lp.vertex_index][1]))
    if nrm is not None:
        Nn = np.asarray(nrm).reshape(-1, 3); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.normals_split_custom_set([(float(Nn[lp.vertex_index][0]), -float(Nn[lp.vertex_index][1]), float(Nn[lp.vertex_index][2])) for lp in me.loops])
    ob = bpy.data.objects.new(name, me); SC.collection.objects.link(ob); ob.data.materials.append(mat); return ob
def basis(row): return np.array([row['xAxisUe'], row['yAxisUe'], row['zAxisUe']]).T
def place(tris, row): return tris @ basis(row).T * row.get('scale', 1.0) + np.array(row['locationUeCm'])
ROCKROWS = {'belt_mine/005': 'SM_W04_Mine_RockC', 'belt_mine/006': 'SM_W04_Mine_RockB', 'belt_mine/007': 'SM_W04_Mine_RockMain'}
ROCKROWS.update({'belt_mine/%03d' % i: 'SM_W04_Mine_Boulder' for i in range(13, 20)}); DECKROWS = {'belt_mine/008': 'SM_W04_Mine_DeckSouth', 'belt_mine/009': 'SM_W04_Mine_DeckNorth'}
W11ROWS = set(Z['a_inst'].tolist()); CUTROW = 'belt_mine/004'; bt, bs, bi = Z['b_tris'], Z['b_slot'], Z['b_inst']
for key in sorted(set(zip(bi.tolist(), bs.tolist()))):
    if key[0] in W11ROWS or key[0] == CUTROW or key[0] in ROCKROWS or key[0] in DECKROWS: continue
    sel = (bi == key[0]) & (bs == key[1]); mesh('I_%s_%s' % key, bt[sel], flat(key[1]))
W11M = lambda: pbr('W11', T11, 'T_W11_MineWorksite_BC.png', 'T_W11_MineWorksite_ORM.png', 'T_W11_MineWorksite_N.png', (1, 1, 1), 1.0, True)
for s in sorted(set(Z['a_slot'].tolist())):
    sel = Z['a_slot'] == s; mesh('W11_' + s, Z['a_tris'][sel], W11M() if s.startswith('W11:') else flat(s), Z['a_uv'][sel] if s.startswith('W11:') else None)
CUTM = pbr('CUT', T04, 'T_W04_Rock_BC.png', 'T_W04_Rock_ORM.png', 'T_W04_Rock_N.png', (1.64, 1.48, 1.31), 1.0, False)
mesh('CUT', place(C['tris'], ROWS[CUTROW]), CUTM, C['uv'])
for iid, name in ROCKROWS.items():
    sel = T['piece'] == name; mesh('R_' + iid, place(T['tris'][sel], ROWS[iid]), w13('MI_W13_RockLoose' if name.endswith('Boulder') else 'MI_W13_RockMass'), T['uv'][sel], T['nrm'][sel] @ basis(ROWS[iid]).T)
for iid, name in DECKROWS.items():
    sel = Dk['piece'] == name; mesh('K_' + iid, place(Dk['tris'][sel], ROWS[iid]), pbr('DECK', T10, 'T_W10_Deck_BC.png', 'T_W10_Deck_ORM.png', '', (1.38, 1.27, 1.12), 1.1, False), Dk['uv'][sel])
for it in LAY['instances']:
    sel = T['piece'] == 'SM_W04_Mine_' + it['mesh']; mesh('L_' + it['id'], place(T['tris'][sel], it), w13(it['material'].rsplit('/', 1)[1]), T['uv'][sel], T['nrm'][sel] @ basis(it).T)
W2 = [0, 2, 1]                                                                           # npz / FBX triangles wind outward in UE; B() mirrors y -> reverse (MAIN577 lesson)
for r in ('belt_mine_001', 'belt_mine_002'): mesh('J5_' + r, JN[r + '_tris'][:, W2], W11M(), JN[r + '_uv'][:, W2])
PADPKG = os.path.join(GA, 'ART-WORLD-14-belt-environment-v1', 'candidate-pad-supports-p0-r1')
for row in jl(os.path.join(PADPKG, 'assembly.json'))['rows']:                            # installed pad side bases (frozen r1 FBX, identity rows)
    g = [n for n in [n for n in F.read(os.path.join(PADPKG, row['fbx']))['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]; ar = lambda nd: F.value(nd.props[0])
    V = ar(g.one('Vertices')).reshape(-1, 3); Pi = ar(g.one('PolygonVertexIndex')).copy(); Pi[2::3] = -Pi[2::3] - 1; U = g.one('LayerElementUV'); UVc = ar(U.one('UV')).reshape(-1, 2)[ar(U.one('UVIndex'))].reshape(-1, 3, 2)
    Tw = V[:, [1, 0, 2]][Pi].reshape(-1, 3, 3) + np.array(row['locationUeCm']); nrm_ = np.cross(Tw[:, 1] - Tw[:, 0], Tw[:, 2] - Tw[:, 0]); out = (nrm_[:, 2] * 0 + 1) > 0
    mesh('PAD_' + row['id'].replace('/', '_'), Tw[:, W2], W11M(), UVc[:, W2])
def rock(path):
    g = [n for n in [n for n in F.read(path)['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]; ar = lambda nd: F.value(nd.props[0])
    VR = ar(g.one('Vertices')).reshape(-1, 3); PVI = ar(g.one('PolygonVertexIndex')).copy(); IDX = PVI.copy(); IDX[2::3] = -IDX[2::3] - 1; IDX = IDX.reshape(-1, 3)
    ln = g.one('LayerElementNormal'); NR = ar(ln.one('Normals')).reshape(-1, 3)[ar(ln.one('NormalsIndex'))].reshape(-1, 3, 3); lu = g.one('LayerElementUV'); UV = ar(lu.one('UV')).reshape(-1, 2)[ar(lu.one('UVIndex'))].reshape(-1, 3, 2)
    MAT = ar(g.one('LayerElementMaterial').one('Materials')); SW = [1, 0, 2]; PU = VR[:, SW]; TR = PU[IDX]; NC = NR[:, :, SW]
    fn = np.cross(TR[:, 1] - TR[:, 0], TR[:, 2] - TR[:, 0]); o = np.einsum('ij,ij->i', fn, NC.mean(1)) > 0
    IDXU = np.where(o[:, None], IDX, IDX[:, [0, 2, 1]]); return PU[IDXU], np.where(o[:, None, None], UV, UV[:, [0, 2, 1]]), np.where(o[:, None, None], NC, NC[:, [0, 2, 1]]), MAT
SRCF = CT['main']['source']['path']; old, new = [], []
t_, u_, n_, m_ = rock(SRCF)
for sl, mat in ((0, w13('MI_W13_RockMass')), (1, CUTM)): sel = m_ == sl; old.append(mesh('ROCK_OLD_%d' % sl, t_[sel][:, W2], mat, u_[sel][:, W2], n_[sel][:, W2]))
t2, u2, n2, m2 = rock(os.path.join(R8, 'fbx', 'SM_W14_MotherRock.fbx'))
for sl, mat in ((0, two_scale('ROCKPHOTO', os.path.join(R8, 'textures'), RECIPE)), (1, CUTM)): sel = m2 == sl; new.append(mesh('ROCK_NEW_%d' % sl, t2[sel][:, W2], mat, u2[sel][:, W2], n2[sel][:, W2]))
SHIP = [o for o in bpy.data.objects if o.name.startswith('I_REF_Ship')]
SHIPV = {vid: mesh('SHIPV_' + vid, bt[bi == 'REF_Ship'] @ np.array(cv['shipToSite']).T + np.array(cv['shipSiteCm']), flat('REF_Ship')) for vid, cv in CAMS.items() if cv['shipSiteCm'] is not None}
wd = bpy.data.worlds.new('w'); wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = (0.035, 0.04, 0.05, 1); wd.node_tree.nodes['Background'].inputs[1].default_value = 1.0; SC.world = wd
sd = bpy.data.lights.new('SUN', 'SUN'); sd.energy = 3.4; sd.angle = math.radians(2.0); so = bpy.data.objects.new('SUN', sd); SC.collection.objects.link(so); sf = SUNS
so.rotation_mode = 'QUATERNION'; so.rotation_quaternion = Vector((sf[0], -sf[1], sf[2])).normalized().to_track_quat('Z', 'Y')
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); cam.data.sensor_fit = 'HORIZONTAL'; cam.data.clip_start = 0.5; cam.data.clip_end = 20000; SC.collection.objects.link(cam); SC.camera = cam
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.threads_mode = 'FIXED'; SC.render.threads = 4; SC.cycles.samples = 32; SC.cycles.use_denoising = True; SC.cycles.max_bounces = 4
SC.render.resolution_x, SC.render.resolution_y = 1280, 720; SC.view_settings.view_transform = 'AgX'; SC.view_settings.exposure = 0.0; SC.render.image_settings.file_format = 'PNG'
if len(A) > 13: SC.render.resolution_percentage = int(A[13]); SC.cycles.samples = 12
BASEIMG = {n: n.image for n, _, _ in DETAIL}; MIPLOG = {}
PXM_VIEW = {v['name']: v['nominalPixelsPerMetre'] for v in VJ['views'] if v['height'] == 720}
for vid in VIEWS:
    cv = CAMS[vid]; cam.data.angle = math.radians(cv['fovH']); cam.location = B(cv['eyeUeCm'])
    for n, mp_, smp_ in ([] if os.environ.get('R8_NOMIP') else DETAIL):                 # mip level the game would select at this view's nominal density
        per_m = RECIPE['parameters']['DetailTiling' if smp_ == 'P' else 'SecondTiling'] / RECIPE['uvMetresPerUnit'] * 2048; ratio = per_m / PXM_VIEW[vid]
        size = int(max(4, min(2048, 2 ** round(math.log2(2048 / max(ratio, 1.0)))))); n.image = mip_variant(BASEIMG[n], size, mp_ == 'BC'); MIPLOG.setdefault(vid, {})[mp_ + smp_] = size
    fb, ub = Vector((cv['forward'][0], -cv['forward'][1], cv['forward'][2])), Vector((cv['up'][0], -cv['up'][1], cv['up'][2]))
    cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = Matrix((fb.cross(ub), ub, -fb)).transposed().to_quaternion()
    for state in ('before', 'after'):
        for o in new: o.hide_render = state == 'before'
        for o in old: o.hide_render = state == 'after'
        for o in SHIP: o.hide_render = CAMS[vid]['shipSiteCm'] is not None
        for k, o in SHIPV.items(): o.hide_render = k != vid
        SC.render.filepath = os.path.join(OUT, '%s_%s_%s.png' % (TAG, vid, state)); bpy.ops.render.render(write_still=True); print('R8_RENDER', vid, state, flush=True)
json.dump({'views': {v: CAMS[v] for v in VIEWS}, 'sunSite': SUNS, 'size': [1280, 720], 'percent': SC.render.resolution_percentage, 'samples': SC.cycles.samples, 'denoise': True, 'view': 'AgX, exposure 0 (both states)',
           'detailMipStandIn': {'sizesPx': MIPLOG, 'rule': 'Cycles has no mip selection; each photo-detail sample uses a box-reduced copy at the level the game would pick: 2048 / 2^round(log2(texels per metre / nominal screen pixels per metre)) (approximation, per view, not per pixel)'},
           'bothStates': 'installed site incl. MAIN577 equipment and the two pad side bases, ship at the r11 pose; mother rock slot 1 cut faces unchanged', 'before': 'installed UV0 + MI_W13_RockMass (T_W13 atlas, its N + ORM)', 'after': 'r8 UV0 + the material-recipe two-scale private material',
           'cpuOnly': True}, open(os.path.join(OUT, '%s-render-report.json' % TAG), 'w', encoding='utf-8', newline='\n'), indent=1)
print('R8_RENDER_DONE')
