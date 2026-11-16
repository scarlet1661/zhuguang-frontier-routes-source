# ART-WORLD-14 candidate-pad-supports-p0 (Claude, MAIN577 stage 3 main; adapted from the MAIN577 backup j5_render.py): the one same-camera CPU before / after pair at the
# MAIN576 r3 near-exterior camera on the +X approach (Surface577/views.json: eye / forward / up / FOV verbatim) under the contract sunSite. Both states = the installed site
# with the MAIN576 mother rock (frozen candidate-foundation-p0 FBX parsed), the 61 MAIN571 rocks, the current MAIN577 equipment (j5 members of belt_mine/001 and /002, installed
# at MAIN577 r2), the runtime pad box and the reference ship box at the recorded approach pose; "after" adds the two p7 pad side foundations on the installed T_W11 page
# (MI_W11_MineFrame). Light: sun 3.4 from sunSite + sky 0.035, AgX, exposure 0 in both states.
# Usage: run_bl.ps1 -Script p7_render.py -ScriptArgs "<m1 dir>|<c1 dir>|<t3 dir>|<d3 dir>|<dir with source-render.npz>|<W13 tex dir>|<W11 tex dir>|<W04 rock tex dir>|<W10 deck tex dir>|<out dir>|<views csv>|<j5 build dir>|<p7 build dir>[|<percent>]"
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix
A = sys.argv[sys.argv.index('--') + 1:]; M1, C1, T3, D3, LD, T13, T11, T04, T10, OUT = A[:10]; VIEWS = A[10].split(','); J5 = A[11]; P7 = A[12]
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene; os.makedirs(OUT, exist_ok=True)
Z = np.load(os.path.join(M1, 'scene', 'scene.npz'), allow_pickle=True); SJ = json.load(open(os.path.join(M1, 'scene', 'scene.json'), encoding='utf-8'))
C = np.load(os.path.join(C1, 'candidate-render.npz'), allow_pickle=True); T = np.load(os.path.join(T3, 'candidate-render.npz'), allow_pickle=True); Dk = np.load(os.path.join(D3, 'candidate-render.npz'), allow_pickle=True)
GAME = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
CT = json.load(open(os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-14-surface-readability-main577.json'), encoding='utf-8-sig')); SRCS = {os.path.basename(s['path']): s['path'] for s in CT['sources']}
EX = json.load(open(os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-14-mother-rock-main574.json'), encoding='utf-8-sig')); SRCS.update({os.path.basename(s['path']): s['path'] for s in EX['sources'] if os.path.basename(s['path']) not in SRCS})
ROWS = {r['id']: r for r in json.load(open(SRCS['existing-scene.json'], encoding='utf-8-sig'))['pieces']}; LAY = json.load(open(SRCS['environment571.json'], encoding='utf-8-sig')); JN = np.load(os.path.join(J5, 'candidate-render.npz')); PN = np.load(os.path.join(P7, 'candidate-render.npz'))
VJ = json.load(open(CT['views']['path'], encoding='utf-8-sig')); RAWC = {}
for smp in json.load(open(VJ['views'][0]['sourceReceipt']['path'], encoding='utf-16'))['presentationMetrics']['samples']: RAWC.setdefault(smp['file'][:-len('-before.png')] if smp['file'].endswith('-before.png') else smp['file'][:-len('-after.png')], smp)
P3 = lambda s: np.array([float(z.split('=')[1]) for z in s.split()])
def wbasis(rot):
    p, y = math.radians(rot[0]), math.radians(rot[1]); return np.array([math.cos(p) * math.cos(y), math.cos(p) * math.sin(y), math.sin(p)]), np.array([-math.sin(y), math.cos(y), 0.0]), np.array([-math.sin(p) * math.cos(y), -math.sin(p) * math.sin(y), math.cos(p)])
CAMS = {}
for v in VJ['views']:
    if v['height'] != 720: continue
    vid = v['name'][:-len('-after.png')]; f, r, u = (np.array(v[k]) for k in ('siteForward', 'siteRight', 'siteUp')); c = {'eyeUeCm': v['siteEyeCm'], 'forward': f.tolist(), 'up': u.tolist(), 'right': r.tolist(), 'fovH': v['horizontalFov'], 'shipSiteCm': None, 'source': 'Surface577/views.json'}
    smp = RAWC[vid]; wf, wr, wu = wbasis(P3(smp['rotation'])); R = np.stack([f, r, u], 1) @ np.stack([wf, wr, wu], 1).T
    if smp['siteRoot'].split('|')[1] != '0.000000,0.000000,0.000000':                                        # flight frame: ship root = world origin -> site
        ship = np.array(v['siteEyeCm']) - R @ P3(smp['camera']); c['shipSiteCm'] = ship.tolist(); c['shipToSite'] = R.tolist(); c['basisResidual'] = float(np.abs(R @ R.T - np.eye(3)).max())
    CAMS[vid] = c
SUNS = VJ['sunSite']
GREY = {'MI_W04_GreyStructure': (0.42, 0.44, 0.46), 'MI_W04_GreyDark': (0.13, 0.14, 0.16), 'MI_W04_GreyGlass': (0.62, 0.70, 0.74), 'MI_W04_GreyRock': (0.30, 0.27, 0.24), 'MI_W04_GreyPanel': (0.56, 0.57, 0.60),
        'REUSE': (0.42, 0.44, 0.46), 'REF_Pad': (0.20, 0.21, 0.22), 'REF_Ship': (0.75, 0.74, 0.70)}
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
W13 = {'MI_W13_RockMass': (1.0, 1.0, 1.0), 'MI_W13_RockLoose': (0.92, 0.90, 0.88)}
w13 = lambda mi: pbr(mi, T13, 'T_W13_BeltRock_BC.png', 'T_W13_BeltRock_ORM.png', 'T_W13_BeltRock_N.png', W13[mi], 1.0, False)
def mesh(name, tris, mat, uv=None, nrm=None):
    me = bpy.data.meshes.new(name); me.from_pydata([B(p) for t in tris for p in t], [], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(tris))]); me.update()
    if uv is not None:
        L = me.uv_layers.new(name='UVMap'); U = uv.reshape(-1, 2)
        for i, lp in enumerate(me.loops): L.data[i].uv = (float(U[lp.vertex_index][0]), float(U[lp.vertex_index][1]))
    if nrm is not None:
        Nn = nrm.reshape(-1, 3); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.normals_split_custom_set([(float(Nn[lp.vertex_index][0]), -float(Nn[lp.vertex_index][1]), float(Nn[lp.vertex_index][2])) for lp in me.loops])
    ob = bpy.data.objects.new(name, me); SC.collection.objects.link(ob); ob.data.materials.append(mat); return ob
def basis(row): return np.array([row['xAxisUe'], row['yAxisUe'], row['zAxisUe']]).T
def place(tris, row): return tris @ basis(row).T * row.get('scale', 1.0) + np.array(row['locationUeCm'])
ROCKROWS = {'belt_mine/005': 'SM_W04_Mine_RockC', 'belt_mine/006': 'SM_W04_Mine_RockB', 'belt_mine/007': 'SM_W04_Mine_RockMain'}
ROCKROWS.update({'belt_mine/%03d' % i: 'SM_W04_Mine_Boulder' for i in range(13, 20)}); DECKROWS = {'belt_mine/008': 'SM_W04_Mine_DeckSouth', 'belt_mine/009': 'SM_W04_Mine_DeckNorth'}
W11ROWS = set(Z['a_inst'].tolist()); CUT = 'belt_mine/004'; bt, bs, bi = Z['b_tris'], Z['b_slot'], Z['b_inst']
for key in sorted(set(zip(bi.tolist(), bs.tolist()))):                                                   # installed rows still flat grey
    if key[0] in W11ROWS or key[0] == CUT or key[0] in ROCKROWS or key[0] in DECKROWS: continue
    sel = (bi == key[0]) & (bs == key[1]); mesh('I_%s_%s' % key, bt[sel], flat(key[1]))
for s in sorted(set(Z['a_slot'].tolist())):
    sel = Z['a_slot'] == s; mesh('W11_' + s, Z['a_tris'][sel], pbr('W11', T11, 'T_W11_MineWorksite_BC.png', 'T_W11_MineWorksite_ORM.png', 'T_W11_MineWorksite_N.png', (1, 1, 1), 1.0, True) if s.startswith('W11:') else flat(s), Z['a_uv'][sel] if s.startswith('W11:') else None)
mesh('CUT', place(C['tris'], ROWS[CUT]), pbr('CUT', T04, 'T_W04_Rock_BC.png', 'T_W04_Rock_ORM.png', 'T_W04_Rock_N.png', (1.64, 1.48, 1.31), 1.0, False), C['uv'])
for iid, name in ROCKROWS.items():
    sel = T['piece'] == name; W = place(T['tris'][sel], ROWS[iid]); assert np.abs(W - bt[bi == iid]).max() < 1e-3, iid
    mesh('R_' + iid, W, w13('MI_W13_RockLoose' if name.endswith('Boulder') else 'MI_W13_RockMass'), T['uv'][sel], T['nrm'][sel] @ basis(ROWS[iid]).T)
for iid, name in DECKROWS.items():
    sel = Dk['piece'] == name; mesh('K_' + iid, place(Dk['tris'][sel], ROWS[iid]), pbr('DECK', T10, 'T_W10_Deck_BC.png', 'T_W10_Deck_ORM.png', '', (1.38, 1.27, 1.12), 1.1, False), Dk['uv'][sel])
for it in LAY['instances']:                                                                                     # the 61 installed MAIN571 rocks: both states
    sel = T['piece'] == 'SM_W04_Mine_' + it['mesh']; mesh('L_' + it['id'], place(T['tris'][sel], it), w13(it['material'].rsplit('/', 1)[1]), T['uv'][sel], T['nrm'][sel] @ basis(it).T)
SRCR = np.load(os.path.join(LD, 'source-render.npz')); CUTM = pbr('CUT', T04, 'T_W04_Rock_BC.png', 'T_W04_Rock_ORM.png', 'T_W04_Rock_N.png', (1.64, 1.48, 1.31), 1.0, False)
W2 = [0, 2, 1]   # the rock npz triangles wind outward in UE; B() mirrors y, so reverse them (the scene rows already carry the mirrored raw winding). Without this the
                 # geometric normal faces inward and Cycles flips the shading normal: the rock renders black - the cause of the dark rock in the MAIN574 f4 previews
old, new = [], []                                                                                               # both states: MAIN576 rock + MAIN577 equipment; after: + p7 bases
for sl, mat in ((0, w13('MI_W13_RockMass')), (1, CUTM)):
    sel = SRCR['slot'] == sl; old.append(mesh('MOTHER576_%d' % sl, SRCR['tris'][sel][:, W2], mat, SRCR['uv'][sel][:, W2], SRCR['nrm'][sel][:, W2]))
for r in ('belt_mine_001', 'belt_mine_002'):                                                                          # j5 members wind outward in UE: reversed like the rock (B() mirrors y)
    old.append(mesh('J5_' + r, JN[r + '_tris'][:, W2], pbr('W11', T11, 'T_W11_MineWorksite_BC.png', 'T_W11_MineWorksite_ORM.png', 'T_W11_MineWorksite_N.png', (1, 1, 1), 1.0, True), JN[r + '_uv'][:, W2]))
for iid in sorted(set(PN['inst'].tolist())):                                                                   # p7 bases wind outward in UE: reversed like the rock
    sel = PN['inst'] == iid; new.append(mesh('P7_' + iid.replace('/', '_'), PN['tris'][sel][:, W2], pbr('W11', T11, 'T_W11_MineWorksite_BC.png', 'T_W11_MineWorksite_ORM.png', 'T_W11_MineWorksite_N.png', (1, 1, 1), 1.0, True), PN['uv'][sel][:, W2]))
SHIP = [o for o in bpy.data.objects if o.name.startswith('I_REF_Ship')]                                       # berth reference ship box (root = site origin, nose +X)
SHIPV = {vid: mesh('SHIPV_' + vid, bt[bi == 'REF_Ship'] @ np.array(cv['shipToSite']).T + np.array(cv['shipSiteCm']), flat('REF_Ship')) for vid, cv in CAMS.items() if cv['shipSiteCm'] is not None}   # same box at the approach pose
wd = bpy.data.worlds.new('w'); wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = (0.035, 0.04, 0.05, 1); wd.node_tree.nodes['Background'].inputs[1].default_value = 1.0; SC.world = wd
sd = bpy.data.lights.new('SUN', 'SUN'); sd.energy = 3.4; sd.angle = math.radians(2.0); so = bpy.data.objects.new('SUN', sd); SC.collection.objects.link(so); sf = SUNS
so.rotation_mode = 'QUATERNION'; so.rotation_quaternion = Vector((sf[0], -sf[1], sf[2])).normalized().to_track_quat('Z', 'Y')
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); cam.data.sensor_fit = 'HORIZONTAL'; cam.data.clip_start = 0.5; cam.data.clip_end = 20000; SC.collection.objects.link(cam); SC.camera = cam
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.threads_mode = 'FIXED'; SC.render.threads = 4; SC.cycles.samples = 32; SC.cycles.use_denoising = True; SC.cycles.max_bounces = 4
SC.render.resolution_x, SC.render.resolution_y = 1280, 720; SC.view_settings.view_transform = 'AgX'; SC.view_settings.exposure = 0.0; SC.render.image_settings.file_format = 'PNG'
if len(A) > 13: SC.render.resolution_percentage = int(A[13]); SC.cycles.samples = 12
for vid in VIEWS:
    cv = CAMS[vid]; cam.data.angle = math.radians(cv['fovH']); cam.location = B(cv['eyeUeCm'])
    fb, ub = Vector((cv['forward'][0], -cv['forward'][1], cv['forward'][2])), Vector((cv['up'][0], -cv['up'][1], cv['up'][2]))   # UE -> Blender (y flip); right = f x u
    cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = Matrix((fb.cross(ub), ub, -fb)).transposed().to_quaternion()
    assert (cam.rotation_quaternion @ Vector((0, 0, -1)) - fb).length < 1e-6 and (cam.rotation_quaternion @ Vector((0, 1, 0)) - ub).length < 1e-6, vid
    for state in ('before', 'after'):
        for o in new: o.hide_render = state == 'before'
        for o in old: o.hide_render = False                                                                           # MAIN576 rock + MAIN577 equipment in both states
        for o in SHIP: o.hide_render = CAMS[vid]['shipSiteCm'] is not None
        for k, o in SHIPV.items(): o.hide_render = k != vid
        SC.render.filepath = os.path.join(OUT, 'P7M_%s_%s.png' % (vid, state)); bpy.ops.render.render(write_still=True); print('P7_RENDER', vid, state)
json.dump({'views': {v: CAMS[v] for v in VIEWS}, 'sunSite': SUNS, 'size': [1280, 720], 'percent': SC.render.resolution_percentage, 'threads': 4, 'samples': SC.cycles.samples, 'denoise': True, 'view': 'AgX, exposure 0 (both states)', 'clipEndMetres': 20000,
           'light': 'sun 3.4 from the contract sunSite (Surface577/views.json) + sky 0.035, the same in both states', 'installedState': 'MAIN570: W11 worksite, cut face, W13 rocks with smooth normals, W13 decks; the rest flat grey',
           'bothStates': 'installed site + MAIN576 mother rock + MAIN577 equipment (j5 members of belt_mine/001 and /002) + 61 MAIN571 rocks', 'after': 'plus the two p7 pad side foundations (MI_W11_MineFrame on the installed T_W11 page)', 'alsoBothStates': 'runtime pad (reference box); the reference ship box moved rigidly to the recorded approach ship pose', 'cpuOnly': True}, open(os.path.join(OUT, 'render-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1)
print('P7_RENDER_DONE')
