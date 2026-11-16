# ART-WORLD-14 candidate-environment-reuse-p0 (Claude, MAIN585): (1) the one same-camera CPU before / after pair at the ordinary approach pose of RockEnvironment585/views.json
# (near-exterior, the MAIN584 capture pose; eye / forward / up / FOV verbatim; ship placed rigidly from that capture's receipt) under the fixed source sun (Surface577 sunSite);
# (2) a full-frame first-hit ray cast (geometry only, no image render) that names the object seen in every pixel, and per environment instance the pixels its mesh would cover
# if nothing stood in front (footprint): visible pixels and real occluders for the 22 bound instances (metrics) and the 39 remaining RockB / Boulder instances (backup).
# Both states = the installed site as accepted at MAIN584: worksite, cut face, decks, MAIN577 equipment / pad bases, ship, the mother rock (MAIN578), RockC belt_mine/005
# (MAIN579) and RockMain belt_mine/007 (MAIN583) with their accepted materials (frozen packages, read only), and the 39 RockB / Boulder environment instances unchanged.
# Only the 22 instances of data/reuse-bindings.json differ:
#   before = the Finish568 source mesh (candidate-rocks-p0 FBX) + MI_W13_RockMass (T_W13 page: the wrapping bands)
#   after  = the accepted private mesh (same shape, its UV0) + the MAIN578 two-scale parent with the accepted macro map of that mesh and the table's DetailTiling / SecondTiling.
# Placement = environment571 rows verbatim (location + scale * axes over piece-local UE vertices). Light: sun 3.4 + sky 0.035, AgX, exposure 0, identical in both states.
# Cycles CPU - a design comparison, not native / GPU evidence.
# Usage: run_bl.ps1 -Script e9_render.py -ScriptArgs "<m1>|<c1>|<t3>|<d3>|<j5>|<W13 tex>|<W11 tex>|<W04 tex>|<W10 tex>|<out dir>|<e9 build dir>|<preview mips dir>|<tag>[|<percent>]"
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; M1, C1, T3, D3, J5, T13, T11, T04, T10, OUT, E9, MIPS, TAG = A[:13]
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as F
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene; os.makedirs(OUT, exist_ok=True)
Z = np.load(os.path.join(M1, 'scene', 'scene.npz'), allow_pickle=True)
C = np.load(os.path.join(C1, 'candidate-render.npz'), allow_pickle=True); T = np.load(os.path.join(T3, 'candidate-render.npz'), allow_pickle=True); Dk = np.load(os.path.join(D3, 'candidate-render.npz'), allow_pickle=True); JN = np.load(os.path.join(J5, 'candidate-render.npz'))
GAME = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab'); GA = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art')
jl = lambda p: json.load(open(p, encoding='utf-8-sig'))
CT = jl(os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-14-environment-material-reuse-main585.json')); C578 = jl(os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-14-rock-material-main578.json'))
OLD = jl(os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-14-surface-readability-main577.json'))
SRCS = {os.path.basename(s['path']): s['path'] for s in OLD['sources']}; EX = jl(os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-14-mother-rock-main574.json')); SRCS.update({os.path.basename(s['path']): s['path'] for s in EX['sources'] if os.path.basename(s['path']) not in SRCS})
ROWS = {r['id']: r for r in jl(SRCS['existing-scene.json'])['pieces']}; RI = jl(CT['inputs']['path']); LAY = jl(RI['layout']['path'])
VJ = jl(CT['views']['path']); V578 = jl(C578['views']['path']); SUNS = jl(V578['lightingReference']['path'])['sunSite']
R8 = os.path.join(GA, 'ART-WORLD-14-belt-environment-v1', 'candidate-material-rebuild-p0'); RECIPE = jl(os.path.join(R8, 'data', 'material-recipe.json'))
PKG = {'RockC': os.path.join(GA, 'ART-WORLD-13-belt-mine-rocks-v1', 'candidate-rockc-p1'), 'RockMain': os.path.join(GA, 'ART-WORLD-13-belt-mine-rocks-v1', 'candidate-rockmain-p1')}       # accepted MAIN579 / MAIN583 (read only)
INSTR = {k: jl(os.path.join(p, 'data', 'instance-recipe.json')) for k, p in PKG.items()}; OLDFBX = {k: os.path.join(GA, 'ART-WORLD-13-belt-mine-rocks-v1', 'candidate-rocks-p0', 'fbx', 'SM_W04_Mine_%s.fbx' % k) for k in PKG}
BIND = {r['id']: r for r in jl(os.path.join(E9, 'data', 'reuse-bindings.json'))['instances']}; assert len(BIND) == 22
def receipt(path):
    for enc in ('utf-16', 'utf-8-sig'):
        try: return json.load(open(path, encoding=enc))
        except Exception: pass
    raise RuntimeError(path)
P3 = lambda s: np.array([float(z.split('=')[1]) for z in s.split()])
def wbasis(rot):
    p, y = math.radians(rot[0]), math.radians(rot[1]); return np.array([math.cos(p) * math.cos(y), math.cos(p) * math.sin(y), math.sin(p)]), np.array([-math.sin(y), math.cos(y), 0.0]), np.array([-math.sin(p) * math.cos(y), -math.sin(p) * math.sin(y), math.cos(p)])
v = [x for x in VJ['views'] if x['height'] == 720][0]; f, r, u = (np.array(v[k]) for k in ('siteForward', 'siteRight', 'siteUp'))
CAM = {'state': v['state'], 'eyeUeCm': v['siteEyeCm'], 'forward': f.tolist(), 'up': u.tolist(), 'right': r.tolist(), 'fovH': v['horizontalFov'], 'shipSiteCm': None}
smp = [s for s in receipt(v['sourceReceipt']['path'])['presentationMetrics']['samples'] if s['file'] == v['state'] + '.png'][0]; wf, wr, wu = wbasis(P3(smp['rotation'])); Rm = np.stack([f, r, u], 1) @ np.stack([wf, wr, wu], 1).T
if smp['siteRoot'].split('|')[1] != '0.000000,0.000000,0.000000': CAM['shipSiteCm'] = (np.array(v['siteEyeCm']) - Rm @ P3(smp['camera'])).tolist(); CAM['shipToSite'] = Rm.tolist()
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
DETAIL = []                                                                              # (image node, map, texels per metre, screen pixels per metre, material key): swapped for a mip-level stand-in
PHOTO = os.path.join(R8, 'textures')
def two_scale(key, macro_path, pr, s_m, pxm):                                            # the MAIN578 parent graph (material-recipe.json math), with one instance's scalar / Macro values; s_m = metres per UV unit on screen
    if key in mats: return mats[key]
    m = bpy.data.materials.new(key); m.use_nodes = True; nt = m.node_tree; N_, L_ = nt.nodes, nt.links; bsdf = N_['Principled BSDF']
    uv = N_.new('ShaderNodeUVMap'); uv.uv_map = 'UVMap'
    def mapping(scale, rot=0.0, off=(0, 0)):
        mp = N_.new('ShaderNodeMapping'); mp.vector_type = 'POINT'; L_.new(uv.outputs['UV'], mp.inputs['Vector']); mp.inputs['Scale'].default_value = (scale, scale, 1); mp.inputs['Rotation'].default_value = (0, 0, math.radians(rot)); mp.inputs['Location'].default_value = (off[0], off[1], 0); return mp.outputs['Vector']
    def img(path, cs, vec, ext='REPEAT'):
        t = N_.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(path, check_existing=True); t.image.colorspace_settings.name = cs; t.extension = ext; L_.new(vec, t.inputs['Vector']); return t
    def math_(op, a, b=None, clamp=False):
        n = N_.new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
        for i, x in enumerate((a, b)):
            if x is None: continue
            if isinstance(x, (int, float)): n.inputs[i].default_value = x
            else: L_.new(x, n.inputs[i])
        return n.outputs[0]
    def sep(col): s = N_.new('ShaderNodeSeparateColor'); L_.new(col, s.inputs['Color']); return s.outputs
    def det(name, cs, vec, mp_, tiling): t = img(os.path.join(PHOTO, name), cs, vec); DETAIL.append((t, mp_, tiling / s_m * 2048, pxm, key)); return t
    uvP, uvS, uvM = mapping(pr['DetailTiling']), mapping(pr['SecondTiling'], pr['SecondRotationDeg'], pr['SecondOffset']), uv.outputs['UV']
    mac = img(macro_path, 'Non-Color', uvM, 'EXTEND'); mac.image.alpha_mode = 'CHANNEL_PACKED'; ms = sep(mac.outputs['Color']); mA = mac.outputs['Alpha']; mR, mG, mB = ms[0], ms[1], ms[2]
    bcP, bcS = det('T_W14_RockPhoto_BC.png', 'sRGB', uvP, 'BC', pr['DetailTiling']), det('T_W14_RockPhoto_BC.png', 'sRGB', uvS, 'BC', pr['SecondTiling'])
    mix = N_.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.inputs['Factor'].default_value = pr['SecondWeight']; L_.new(bcP.outputs['Color'], mix.inputs['A']); L_.new(bcS.outputs['Color'], mix.inputs['B'])
    fac = math_('MULTIPLY', math_('ADD', 1.0, math_('MULTIPLY', math_('SUBTRACT', mB, 0.5), 2 * pr['ToneAmount'])), math_('SUBTRACT', 1.0, math_('MULTIPLY', mA, pr['CrackDarken'])))
    sc = N_.new('ShaderNodeVectorMath'); sc.operation = 'SCALE'; L_.new(mix.outputs['Result'], sc.inputs[0]); L_.new(fac, sc.inputs['Scale']); L_.new(sc.outputs[0], bsdf.inputs['Base Color'])
    oP, oS = det('T_W14_RockPhoto_ORM.png', 'Non-Color', uvP, 'ORM', pr['DetailTiling']), det('T_W14_RockPhoto_ORM.png', 'Non-Color', uvS, 'ORM', pr['SecondTiling']); orP, orS = sep(oP.outputs['Color']), sep(oS.outputs['Color'])
    rough = math_('MINIMUM', math_('MAXIMUM', math_('ADD', math_('ADD', math_('MULTIPLY', orP[1], 1 - pr['SecondWeight']), math_('MULTIPLY', orS[1], pr['SecondWeight'])), math_('MULTIPLY', mA, pr['CrackRough'])), 0.6), 0.98)
    L_.new(rough, bsdf.inputs['Roughness']); bsdf.inputs['Metallic'].default_value = 0.0
    tP, tS = det('T_W14_RockPhoto_N.png', 'Non-Color', uvP, 'N', pr['DetailTiling']), det('T_W14_RockPhoto_N.png', 'Non-Color', uvS, 'N', pr['SecondTiling']); nP, nS = sep(tP.outputs['Color']), sep(tS.outputs['Color'])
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
MIPV = {}
def mip_variant(base_img, size, srgb):                                                   # Cycles samples without mips: the box-reduced copy (e9_mips.py) at the level the game would pick
    key = (base_img.name, size)
    if key in MIPV: return MIPV[key]
    if size >= 1024: MIPV[key] = base_img; return base_img
    im = bpy.data.images.load(os.path.join(MIPS, '%s_mip%d.png' % (os.path.splitext(base_img.name)[0], size))); im.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'
    MIPV[key] = im; return im
W13 = {'MI_W13_RockMass': (1.0, 1.0, 1.0), 'MI_W13_RockLoose': (0.92, 0.90, 0.88)}
w13 = lambda mi: pbr(mi, T13, 'T_W13_BeltRock_BC.png', 'T_W13_BeltRock_ORM.png', 'T_W13_BeltRock_N.png', W13[mi], 1.0, False)
LABEL = {}                                                                               # object name -> what it is (for the occluder lists)
def mesh(name, tris, mat, uv=None, nrm=None, what=None):
    me = bpy.data.meshes.new(name); me.from_pydata([B(p) for t in tris for p in t], [], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(tris))]); me.update()
    if uv is not None:
        L = me.uv_layers.new(name='UVMap'); U = np.asarray(uv).reshape(-1, 2)
        for i, lp in enumerate(me.loops): L.data[i].uv = (float(U[lp.vertex_index][0]), float(U[lp.vertex_index][1]))
    if nrm is not None:
        Nn = np.asarray(nrm).reshape(-1, 3); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.normals_split_custom_set([(float(Nn[lp.vertex_index][0]), -float(Nn[lp.vertex_index][1]), float(Nn[lp.vertex_index][2])) for lp in me.loops])
    ob = bpy.data.objects.new(name, me); SC.collection.objects.link(ob); ob.data.materials.append(mat); LABEL[ob.name] = what or name; return ob
def basis(row): return np.array([row['xAxisUe'], row['yAxisUe'], row['zAxisUe']]).T
def place(tris, row): return tris @ basis(row).T * row.get('scale', 1.0) + np.array(row['locationUeCm'])
SITE = {'belt_mine/005': 'RockC', 'belt_mine/007': 'RockMain'}; ROCKROWS = {'belt_mine/006': 'SM_W04_Mine_RockB'}       # 005 / 007 are loaded from their accepted packages below
ROCKROWS.update({'belt_mine/%03d' % i: 'SM_W04_Mine_Boulder' for i in range(13, 20)}); DECKROWS = {'belt_mine/008': 'SM_W04_Mine_DeckSouth', 'belt_mine/009': 'SM_W04_Mine_DeckNorth'}
W11ROWS = set(Z['a_inst'].tolist()); CUTROW = 'belt_mine/004'; bt, bs, bi = Z['b_tris'], Z['b_slot'], Z['b_inst']
for key in sorted(set(zip(bi.tolist(), bs.tolist()))):
    if key[0] in W11ROWS or key[0] == CUTROW or key[0] in ROCKROWS or key[0] in DECKROWS or key[0] in SITE or key[0] == 'REF_Ship': continue
    sel = (bi == key[0]) & (bs == key[1]); mesh('I_%s_%s' % key, bt[sel], flat(key[1]), what='site piece %s (%s)' % key)
W11M = lambda: pbr('W11', T11, 'T_W11_MineWorksite_BC.png', 'T_W11_MineWorksite_ORM.png', 'T_W11_MineWorksite_N.png', (1, 1, 1), 1.0, True)
for s in sorted(set(Z['a_slot'].tolist())):
    sel = Z['a_slot'] == s; mesh('W11_' + s, Z['a_tris'][sel], W11M() if s.startswith('W11:') else flat(s), Z['a_uv'][sel] if s.startswith('W11:') else None, what='worksite equipment (%s)' % s)
CUTM = pbr('CUT', T04, 'T_W04_Rock_BC.png', 'T_W04_Rock_ORM.png', 'T_W04_Rock_N.png', (1.64, 1.48, 1.31), 1.0, False)
mesh('CUT', place(C['tris'], ROWS[CUTROW]), CUTM, C['uv'], what='belt_mine/004 cut face')
for iid, name in ROCKROWS.items():
    sel = T['piece'] == name; mesh('R_' + iid, place(T['tris'][sel], ROWS[iid]), w13('MI_W13_RockLoose' if name.endswith('Boulder') else 'MI_W13_RockMass'), T['uv'][sel], T['nrm'][sel] @ basis(ROWS[iid]).T, what='site %s %s' % (iid, name[len('SM_W04_Mine_'):]))
for iid, name in DECKROWS.items():
    sel = Dk['piece'] == name; mesh('K_' + iid, place(Dk['tris'][sel], ROWS[iid]), pbr('DECK', T10, 'T_W10_Deck_BC.png', 'T_W10_Deck_ORM.png', '', (1.38, 1.27, 1.12), 1.1, False), Dk['uv'][sel], what='%s deck' % iid)
W2 = [0, 2, 1]                                                                           # npz / FBX triangles wind outward in UE; B() mirrors y -> reverse (MAIN577 lesson)
for r_ in ('belt_mine_001', 'belt_mine_002'): mesh('J5_' + r_, JN[r_ + '_tris'][:, W2], W11M(), JN[r_ + '_uv'][:, W2], what='MAIN577 equipment members ' + r_)
PADPKG = os.path.join(GA, 'ART-WORLD-14-belt-environment-v1', 'candidate-pad-supports-p0-r1')
ar = lambda nd: F.value(nd.props[0])
for row in jl(os.path.join(PADPKG, 'assembly.json'))['rows']:                            # installed pad side bases (frozen r1 FBX, identity rows)
    g = [n for n in [n for n in F.read(os.path.join(PADPKG, row['fbx']))['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]
    V = ar(g.one('Vertices')).reshape(-1, 3); Pi = ar(g.one('PolygonVertexIndex')).copy(); Pi[2::3] = -Pi[2::3] - 1; U = g.one('LayerElementUV'); UVc = ar(U.one('UV')).reshape(-1, 2)[ar(U.one('UVIndex'))].reshape(-1, 3, 2)
    Tw = V[:, [1, 0, 2]][Pi].reshape(-1, 3, 3) + np.array(row['locationUeCm']); mesh('PAD_' + row['id'].replace('/', '_'), Tw[:, W2], W11M(), UVc[:, W2], what='pad side base ' + row['id'])
RCACHE = {}
def rock(path):                                                                          # one FBX reader: per-corner or by-vertex normals, one or two slots; piece-local UE cm
    if path in RCACHE: return RCACHE[path]
    g = [n for n in [n for n in F.read(path)['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]
    VR = ar(g.one('Vertices')).reshape(-1, 3); IDX = ar(g.one('PolygonVertexIndex')).copy(); IDX[2::3] = -IDX[2::3] - 1; IDX = IDX.reshape(-1, 3)
    ln = g.one('LayerElementNormal'); Nn = ar(ln.one('Normals')).reshape(-1, 3)
    if F.value(ln.one('ReferenceInformationType').props[0]) == b'IndexToDirect': Nn = Nn[ar(ln.one('NormalsIndex'))]
    NR = (Nn[IDX.reshape(-1)] if F.value(ln.one('MappingInformationType').props[0]) == b'ByVertice' else Nn).reshape(-1, 3, 3)
    lu = g.one('LayerElementUV'); UV = ar(lu.one('UV')).reshape(-1, 2)[ar(lu.one('UVIndex'))].reshape(-1, 3, 2); lm = g.one('LayerElementMaterial'); MAT = ar(lm.one('Materials'))
    if F.value(lm.one('MappingInformationType').props[0]) == b'AllSame': MAT = np.zeros(len(IDX), int)
    SW = [1, 0, 2]; PU = VR[:, SW]; TR = PU[IDX]; NC = NR[:, :, SW]
    fn = np.cross(TR[:, 1] - TR[:, 0], TR[:, 2] - TR[:, 0]); o = np.einsum('ij,ij->i', fn, NC.mean(1)) > 0
    IDXU = np.where(o[:, None], IDX, IDX[:, [0, 2, 1]]); RCACHE[path] = (PU[IDXU], np.where(o[:, None, None], UV, UV[:, [0, 2, 1]]), np.where(o[:, None, None], NC, NC[:, [0, 2, 1]]), MAT); return RCACHE[path]
EYE = np.array(CAM['eyeUeCm']) / 100.0; pxm_at = lambda p_cm: 1280.0 / (2 * math.tan(math.radians(CAM['fovH'] / 2)) * float(np.linalg.norm(EYE - np.array(p_cm) / 100.0)))
PXM_ROCK = [x['nominalPixelsPerMetre'] for x in V578['views'] if x['height'] == 720 and x['name'] == 'near-exterior'][0]
macro_in = lambda d: os.path.join(d, 'textures', [k for k in os.listdir(os.path.join(d, 'textures')) if k.endswith('_Macro_M.png')][0])
t2, u2, n2, m2 = rock(os.path.join(R8, 'fbx', 'SM_W14_MotherRock.fbx'))                  # accepted MAIN578 mother rock: identical in both states
for sl, mat in ((0, two_scale('ROCKPHOTO', os.path.join(R8, 'textures', 'T_W14_RockMacro_M.png'), RECIPE['parameters'], RECIPE['uvMetresPerUnit'], PXM_ROCK)), (1, CUTM)): sel = m2 == sl; mesh('ROCK_%d' % sl, t2[sel][:, W2], mat, u2[sel][:, W2], n2[sel][:, W2], what='mother rock (%s)' % ('natural face' if sl == 0 else 'cut face'))
def accepted(kind): return rock(os.path.join(PKG[kind], 'fbx', 'SM_W04_Mine_%s.fbx' % kind))
for iid, kind in SITE.items():                                                           # accepted site singles 005 (MAIN579) / 007 (MAIN583): identical in both states
    tc, uc, nc, _ = accepted(kind); row = ROWS[iid]; assert basis(row).tolist() == np.eye(3).tolist() and row['scale'] == 1.0; pr = dict(RECIPE['parameters']); pr.update(INSTR[kind]['scalarOverrides'])
    mesh('SITE_' + kind, (tc + np.array(row['locationUeCm']))[:, W2], two_scale('SITE_%s_PHOTO' % kind, macro_in(PKG[kind]), pr, INSTR[kind]['uvMetresPerUnit'], pxm_at(row['locationUeCm'])), uc[:, W2], nc[:, W2], what='site %s %s (accepted)' % (iid, kind))
ENVOB = {}; old, new = [], []
for it in LAY['instances']:
    what = 'environment %s %s' % (it['id'], it['mesh'])
    if it['id'] in BIND:                                                                 # the 22 bound instances: same shape in both states, old page vs accepted private look with this instance's tiling
        kind = it['mesh']; b_ = BIND[it['id']]; assert b_['mesh'] == kind; Bm = basis(it)
        to, uo, no, _ = rock(OLDFBX[kind]); old.append(mesh('LO_' + it['id'], place(to, it)[:, W2], w13('MI_W13_RockMass'), uo[:, W2], (no @ Bm.T)[:, W2], what=what))
        tn_, un_, nn_, _ = accepted(kind); assert np.array_equal(tn_, to) and np.array_equal(nn_, no)
        pr = dict(RECIPE['parameters']); pr.update({'DetailTiling': b_['DetailTiling'], 'SecondTiling': b_['SecondTiling']}); s_m = INSTR[kind]['uvMetresPerUnit'] * it['scale']
        ob = mesh('LN_' + it['id'], place(tn_, it)[:, W2], two_scale('ENV_' + it['id'], macro_in(PKG[kind]), pr, s_m, pxm_at(it['locationUeCm'])), un_[:, W2], (nn_ @ Bm.T)[:, W2], what=what); new.append(ob); ENVOB[it['id']] = ob
    else:
        sel = T['piece'] == 'SM_W04_Mine_' + it['mesh']; ENVOB[it['id']] = mesh('L_' + it['id'], place(T['tris'][sel], it), w13(it['material'].rsplit('/', 1)[1]), T['uv'][sel], T['nrm'][sel] @ basis(it).T, what=what)
tr_ = bt[bi == 'REF_Ship']; mesh('SHIP', tr_ @ np.array(CAM['shipToSite']).T + np.array(CAM['shipSiteCm']) if CAM['shipSiteCm'] is not None else tr_, flat('REF_Ship'), what='ship')
wd = bpy.data.worlds.new('w'); wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = (0.035, 0.04, 0.05, 1); wd.node_tree.nodes['Background'].inputs[1].default_value = 1.0; SC.world = wd
sd = bpy.data.lights.new('SUN', 'SUN'); sd.energy = 3.4; sd.angle = math.radians(2.0); so = bpy.data.objects.new('SUN', sd); SC.collection.objects.link(so); sf = SUNS
so.rotation_mode = 'QUATERNION'; so.rotation_quaternion = Vector((sf[0], -sf[1], sf[2])).normalized().to_track_quat('Z', 'Y')
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); cam.data.sensor_fit = 'HORIZONTAL'; cam.data.clip_start = 0.5; cam.data.clip_end = 40000; SC.collection.objects.link(cam); SC.camera = cam
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.threads_mode = 'FIXED'; SC.render.threads = 4; SC.cycles.samples = 32; SC.cycles.use_denoising = True; SC.cycles.max_bounces = 4
SC.render.resolution_x, SC.render.resolution_y = 1280, 720; SC.view_settings.view_transform = 'AgX'; SC.view_settings.exposure = 0.0; SC.render.image_settings.file_format = 'PNG'
if len(A) > 13: SC.render.resolution_percentage = int(A[13]); SC.cycles.samples = 12
MIPLOG = {}
for n, mp_, per_m, pxm, mkey in ([] if os.environ.get('E9_NOMIP') else DETAIL):          # mip level the game would select at each object's nominal screen density
    size = int(max(4, min(2048, 2 ** round(math.log2(2048 / max(per_m / pxm, 1.0)))))); n.image = mip_variant(n.image, size, mp_ == 'BC'); MIPLOG.setdefault(mkey, {})['%s %.0f texel/m at %.2f px/m' % (mp_, per_m, pxm)] = size
cam.data.angle = math.radians(CAM['fovH']); cam.location = B(CAM['eyeUeCm'])
fb, ubv = Vector((CAM['forward'][0], -CAM['forward'][1], CAM['forward'][2])), Vector((CAM['up'][0], -CAM['up'][1], CAM['up'][2]))
cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = Matrix((fb.cross(ubv), ubv, -fb)).transposed().to_quaternion()
if not os.environ.get('E9_NORENDER'):
    for state in ('before', 'after'):
        for o in new: o.hide_render = state == 'before'
        for o in old: o.hide_render = state == 'after'
        SC.render.filepath = os.path.join(OUT, '%s_near-exterior_%s.png' % (TAG, state)); bpy.ops.render.render(write_still=True); print('E9_RENDER', state, flush=True)
# ------------------------------------------------------------------ first-hit ray casts (geometry only, no image render)
for o in old: o.hide_viewport = True                                                     # same geometry as the new objects
bpy.context.view_layer.update(); deps = bpy.context.evaluated_depsgraph_get()
eye = B(CAM['eyeUeCm']); f_, r_, u_ = (Vector((CAM[k][0], -CAM[k][1], CAM[k][2])) for k in ('forward', 'right', 'up')); FOC = 640.0 / math.tan(math.radians(CAM['fovH'] / 2))
ray = lambda x, y: (f_ * FOC + r_ * (x + 0.5 - 640) + u_ * (360 - (y + 0.5))).normalized()
NAMES = ['nothing']; NIDX = {'nothing': 0}; IDM = np.zeros((720, 1280), np.int32)       # full-frame id map: what each pixel shows
for y in range(720):
    for x in range(1280):
        hit, loc, nr, idx, hob, mtx = SC.ray_cast(deps, eye, ray(x, y))
        if hit:
            nm = LABEL.get(hob.name, hob.name)
            if nm not in NIDX: NIDX[nm] = len(NAMES); NAMES.append(nm)
            IDM[y, x] = NIDX[nm]
np.save(os.path.join(OUT, '%s_near-exterior_idmap.npy' % TAG), IDM); json.dump(NAMES, open(os.path.join(OUT, '%s_near-exterior_idnames.json' % TAG), 'w', encoding='utf-8'), ensure_ascii=False)
ENVRES = []
for it in LAY['instances']:
    ob = ENVOB[it['id']]; me_ = LABEL[ob.name]; bvh = BVHTree.FromObject(ob, deps); px = []
    for v_ in ob.data.vertices:
        d = v_.co - eye; z = d.dot(f_)
        if z > 1.0: px.append((640 + d.dot(r_) / z * FOC, 360 - d.dot(u_) / z * FOC))
    res = {'id': it['id'], 'mesh': it['mesh'], 'layer': it['layer'], 'scale': it['scale'], 'bound': it['id'] in BIND, 'distanceM': round(float(np.linalg.norm(EYE - np.array(it['locationUeCm']) / 100.0)), 0), 'pixelsPerMetre720': round(pxm_at(it['locationUeCm']), 3),
           'verticesInFront': len(px), 'vertices': len(ob.data.vertices), 'footprintPixels': 0, 'visiblePixels': int((IDM == NIDX.get(me_, -1)).sum()), 'occluderPixels': {}}
    if px:
        P_ = np.array(px); res['projectedVertexBounds'] = [P_.min(0).round(1).tolist(), P_.max(0).round(1).tolist()]
        x0, y0 = max(0, int(math.floor(P_[:, 0].min())) - 1), max(0, int(math.floor(P_[:, 1].min())) - 1); x1, y1 = min(1280, int(math.ceil(P_[:, 0].max())) + 1), min(720, int(math.ceil(P_[:, 1].max())) + 1)
        for y in range(y0, y1):
            for x in range(x0, x1):
                if bvh.ray_cast(eye, ray(x, y))[0] is None: continue
                res['footprintPixels'] += 1; nm = NAMES[IDM[y, x]]
                if nm != me_: res['occluderPixels'][nm] = res['occluderPixels'].get(nm, 0) + 1
    ys, xs = np.where(IDM == NIDX.get(me_, -1)); res['visibleBox'] = [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1] if len(xs) else None; res['idIndex'] = NIDX.get(me_)
    res['occluderPixels'] = dict(sorted(res['occluderPixels'].items(), key=lambda kv: -kv[1])[:5]); ENVRES.append(res)
json.dump({'schema': 'e9-environment-raycast/1', 'view': CAM['state'], 'size': [1280, 720],
           'method': 'one camera ray per pixel of the 1280 x 720 frame; the first hit in the whole CPU scene names what that pixel shows (visiblePixels). footprintPixels = pixels whose ray hits the instance mesh at all; occluderPixels = what is seen instead where the instance is covered. Geometry only, no shading, no image render',
           'instances': ENVRES}, open(os.path.join(OUT, '%s-environment-raycast.json' % TAG), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
json.dump({'view': {CAM['state']: CAM}, 'sunSite': SUNS, 'size': [1280, 720], 'percent': SC.render.resolution_percentage, 'samples': 32 if len(A) <= 13 else 12, 'denoise': True, 'tone': 'AgX, exposure 0 (both states)',
           'detailMipStandIn': {'sizesPx': MIPLOG, 'rule': 'Cycles has no mip selection; each photo-detail sample uses a box-reduced copy at the level the game would pick: 2048 / 2^round(log2(texels per metre / screen pixels per metre)) (approximation, per object, not per pixel)'},
           'bothStates': 'installed site as accepted at MAIN584 (mother rock, RockC 005 and RockMain 007 with their accepted materials, frozen packages read only), MAIN577 equipment / pad bases, ship at the capture pose, 39 RockB / Boulder environment instances unchanged',
           'before': '22 bound instances: Finish568 source mesh + MI_W13_RockMass (T_W13 page)', 'after': '22 bound instances: accepted private mesh + M_W14_RockTwoScale with the accepted macro map and the table DetailTiling / SecondTiling', 'cpuOnly': True},
          open(os.path.join(OUT, '%s-render-report.json' % TAG), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
vis = sorted(((r_['visiblePixels'], r_['id'], r_['mesh'], r_['bound']) for r_ in ENVRES if r_['visiblePixels']), reverse=True)
print('E9_VISIBLE', vis); print('E9_RENDER_DONE')
