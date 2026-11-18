# ART-WORLD-14 candidate-cavern-station-p0 (Claude, MAIN613): same-camera CPU frames of the belt mine site, 1280 x 720 full frame.
# Views (site frame, verbatim): far = Foundation574/native-camera-basis.json approach-exterior (about 2.0 km out on the ordinary route),
# near = Scarp610/scope.json cameras[0] (about 734 m, the pose of the contract's nearCamera receipt), berth = OreBin611/scope.json camera.
# before = the installed scene: the MAIN578 mother rock and every belt_mine row of assembly.json that has an FBX source (old rocks included);
# after  = the candidate rock from data/mesh.npz with the rows named in <removed csv> left out and row 007 (old RockMain, kept) shown cut by the
#          engineering drift operand (a preview boolean made here); everything else identical.
# Look: grey model. Rock natural / cut slots two flat greys, old rocks the natural grey, decks, pad and bases flat greys; the MAIN563 machines
# and bins keep their page so they can be recognised. NOT loaded: the 61 MAIN571 environment rocks, the real ship (reference box at the berth),
# the HUD, the game lights. Light: the fixed source sun of the MAIN578 previews (sunSite, 3.4) + sky 0.035, AgX, exposure 0. Cycles CPU, 4 threads.
# Usage: run_bl.ps1 -Script g1_render.py -ScriptArgs "<work dir>|<out dir>|<tag>|<views csv>|<states csv>|<removed rows csv>[|<samples>]"
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix
A = sys.argv[sys.argv.index('--') + 1:]; WORK, OUT, TAG = A[:3]; VIEWS = A[3].split(','); STATES = A[4].split(','); REMOVED = [x for x in A[5].split(',') if x]; SAMPLES = int(A[6]) if len(A) > 6 else 32; sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from g1_design import *
sys.path.insert(1, os.path.join(W14, 'source-material-rebuild-p0')); import k6_fbxio as K
W11 = os.path.join(GA, 'ART-WORLD-11-belt-mine-worksite-v1'); W13 = os.path.join(GA, 'ART-WORLD-13-belt-mine-rocks-v1'); W04 = os.path.join(GA, 'ART-WORLD-04-outer-belt-v1', 'staging-p0', 'fbx'); W02 = os.path.join(GA, 'ART-WORLD-02-near-stations-v1', 'staging-p1', 'fbx')
SRCF = {'SM_W04_Mine_LoaderGantry': os.path.join(W11, 'candidate-main-p0', 'fbx'), 'SM_W04_Mine_Conveyor': os.path.join(W11, 'candidate-main-p0', 'fbx'), 'SM_W04_Mine_Crusher': os.path.join(W11, 'candidate-main-p0', 'fbx'), 'SM_W04_Mine_Derrick': os.path.join(W11, 'candidate-main-p0', 'fbx'),
        'SM_W04_Mine_OreBin': os.path.join(W11, 'candidate-main-p0', 'fbx'), 'SM_W04_Mine_CutFace': os.path.join(W11, 'candidate-cutface-p0', 'fbx'), 'SM_W04_Mine_DeckSouth': os.path.join(W13, 'candidate-decks-p0', 'fbx'), 'SM_W04_Mine_DeckNorth': os.path.join(W13, 'candidate-decks-p0', 'fbx'),
        'SM_W04_Mine_RockC': os.path.join(W13, 'candidate-rockc-p1', 'fbx'), 'SM_W04_Mine_RockMain': os.path.join(W13, 'candidate-rockmain-p1', 'fbx'), 'SM_W04_Mine_RockB': os.path.join(W13, 'candidate-rocks-p0', 'fbx'), 'SM_W04_Mine_Boulder': os.path.join(W13, 'candidate-rocks-p0', 'fbx'),
        'SM_W04_ApproachBuoy': W04, 'SM_W14_PadBaseN': os.path.join(W14, 'candidate-pad-supports-p0-r1', 'fbx'), 'SM_W14_PadBaseS': os.path.join(W14, 'candidate-pad-supports-p0-r1', 'fbx')}
PAGE_PIECES = {'SM_W04_Mine_LoaderGantry', 'SM_W04_Mine_Conveyor', 'SM_W04_Mine_Crusher', 'SM_W04_Mine_Derrick', 'SM_W04_Mine_OreBin'}; TEX = os.path.join(W11, 'candidate-main-p0', 'textures')
GREY = {'ROCK_NATURAL': (0.33, 0.31, 0.28), 'ROCK_CUT': (0.46, 0.44, 0.40), 'DECK': (0.20, 0.21, 0.22), 'PAD': (0.20, 0.21, 0.22), 'BASE': (0.13, 0.14, 0.16), 'SHIP': (0.75, 0.74, 0.70), 'OTHER': (0.42, 0.44, 0.46), 'BUOY': (0.80, 0.45, 0.15)}
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene; os.makedirs(OUT, exist_ok=True); mats = {}
B = lambda p: Vector((p[0], -p[1], p[2])); BD = lambda d: Vector((d[0], -d[1], d[2]))                 # site metres -> Blender
def flat(name):
    if name not in mats:
        m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*GREY[name], 1); b.inputs['Roughness'].default_value = 0.85; mats[name] = m
    return mats[name]
def page():
    if 'PAGE' in mats: return mats['PAGE']
    m = bpy.data.materials.new('MI_W11'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; uv = nt.nodes.new('ShaderNodeUVMap'); uv.uv_map = 'UVMap'
    def img(f, cs): t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(TEX, f)); t.image.colorspace_settings.name = cs; nt.links.new(uv.outputs['UV'], t.inputs['Vector']); return t
    tb, to = img('T_W11_MineWorksite_BC.png', 'sRGB'), img('T_W11_MineWorksite_ORM.png', 'Non-Color'); sp = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(to.outputs['Color'], sp.inputs['Color'])
    nt.links.new(tb.outputs['Color'], b.inputs['Base Color']); nt.links.new(sp.outputs['Green'], b.inputs['Roughness']); nt.links.new(sp.outputs['Blue'], b.inputs['Metallic']); mats['PAGE'] = m; return m
def read_fbx(path):
    """triangles in piece-local UE metres (fan triangulation), slot index per triangle, per-corner UV0 or None"""
    d = K.read(path); o = [n for n in d['top'] if n.name == 'Objects'][0]; g = [x for x in o.kids if x.name == 'Geometry'][0]; ar = lambda nd: K.value(nd.props[0])
    V = ar(g.one('Vertices')).reshape(-1, 3); P = np.asarray(ar(g.one('PolygonVertexIndex'))); ends = np.where(P < 0)[0]; starts = np.r_[0, ends[:-1] + 1]; c = np.where(P < 0, -P - 1, P); T = []; CI = []; PI = []
    for k, (s, e) in enumerate(zip(starts, ends)):
        for j in range(s + 1, e): T.append([c[s], c[j], c[j + 1]]); CI.append([s, j, j + 1]); PI.append(k)
    lm = g.one('LayerElementMaterial'); mi = np.asarray(ar(lm.one('Materials'))).astype(int); mi = np.zeros(len(starts), int) if K.value(lm.one('MappingInformationType').props[0]) == b'AllSame' else mi
    lu = g.one('LayerElementUV'); UV = None
    if lu is not None and K.value(lu.one('MappingInformationType').props[0]) == b'ByPolygonVertex': UT = ar(lu.one('UV')).reshape(-1, 2); UI = np.asarray(ar(lu.one('UVIndex'))); UV = UT[UI][np.array(CI)]
    return V[np.array(T)][:, :, [1, 0, 2]] / 100.0, mi[np.array(PI)], UV
def add_mesh(name, tris, mat, uv=None, nrm=None):
    me = bpy.data.meshes.new(name); me.from_pydata([B(p) for t in tris for p in t], [], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(tris))]); me.update()
    if uv is not None: L = me.uv_layers.new(name='UVMap'); L.data.foreach_set('uv', np.asarray(uv, np.float32).reshape(-1))
    if nrm is not None:
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
        if hasattr(me, 'use_auto_smooth'): me.use_auto_smooth = True
        me.normals_split_custom_set([tuple(BD(n).normalized()) for n in np.asarray(nrm).reshape(-1, 3)]); me.update()
    ob = bpy.data.objects.new(name, me); SC.collection.objects.link(ob); ob.data.materials.append(mat); return ob
def place(T, row): Rm = np.array([row['xAxisUe'], row['yAxisUe'], row['zAxisUe']]).T; return T @ Rm.T * row.get('scale', 1.0) + np.array(row['locationUeCm']) / 100.0
REUSE = {}
try:
    for r in jl(os.path.join(GA, 'ART-WORLD-04-outer-belt-v1', 'staging-p0', 'data', 'assembly.json'))['sites']['belt_mine']['reuse']: REUSE[r['id']] = os.path.join(GAME, *r['fbx'].split('/'))
except Exception as ex: print('reuse table not read:', repr(ex)[:100])
ROWOBJ = {}; skipped = {}; cache = {}
for rid, row in ROWS.items():
    name = row['asset'].rsplit('/', 1)[1]
    if 'foundation574' in rid: continue
    path = os.path.join(SRCF[name], name + '.fbx') if name in SRCF else REUSE.get(rid)
    if not path or not os.path.exists(path): skipped[rid] = name; continue
    if path not in cache: cache[path] = read_fbx(path)
    T, MI, UV = cache[path]; W = place(T.reshape(-1, 3), row).reshape(-1, 3, 3)
    if name in PAGE_PIECES and UV is not None: ob = add_mesh(rid, W, page(), UV)
    else: ob = add_mesh(rid, W, flat('ROCK_NATURAL' if 'Rock' in name or 'Boulder' in name else 'ROCK_CUT' if 'CutFace' in name else 'DECK' if 'Deck' in name else 'BASE' if 'PadBase' in name else 'BUOY' if 'Buoy' in name else 'OTHER'))
    ROWOBJ[rid] = ob
def boxob(name, lo, hi, mat):
    Vv = [B((x, y, z)) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]; Q = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    me = bpy.data.meshes.new(name); me.from_pydata(Vv, [], Q); me.update(); ob = bpy.data.objects.new(name, me); SC.collection.objects.link(ob); ob.data.materials.append(flat(mat)); return ob
boxob('REF_Pad', KEEP['runtimePad'][0], KEEP['runtimePad'][1], 'PAD'); boxob('REF_Ship', (-9.0, -3.62, -1.65), (9.05, 3.62, 2.84), 'SHIP')
# rocks
OLD = read_fbx(gp(CON['baselineMesh']['path'])); before = [add_mesh('OLD_ROCK_%d' % s_, OLD[0][OLD[1] == s_], flat('ROCK_NATURAL' if s_ == 0 else 'ROCK_CUT')) for s_ in (0, 1)]
Z = np.load(os.path.join(WORK, 'data', 'mesh.npz'), allow_pickle=True); NT_ = Z['v'][Z['tri']][:, [0, 2, 1]]; NN_ = Z['nrm'][:, [0, 2, 1]]               # outward in site axes; the mirror to Blender needs the corners reversed
after = [add_mesh('NEW_ROCK_%d' % s_, NT_[Z['slot'] == s_], flat('ROCK_NATURAL' if s_ == 0 else 'ROCK_CUT'), None, NN_[Z['slot'] == s_]) for s_ in (0, 1)]
# row 007 (old RockMain) stays; in the after states it is shown cut by the engineering drift operand. This cut is a PREVIEW made here with a
# Blender boolean so the drift can be seen; the real cut of 007 (display and query) is engineering's
import bmesh
def welded(name, tris, mat):
    ob = add_mesh(name, tris, mat); bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(ob.data); bm.free(); return ob
CV = []; CF_ = []
for ln in open(os.path.join(EV, 'RockStation613', 'north-drift-cutter-metres.obj'), encoding='utf-8'):
    p = ln.split()
    if p and p[0] == 'v': CV.append([float(x) for x in p[1:4]])
    elif p and p[0] == 'f': CF_.append([int(x) - 1 for x in p[1:4]])
CUTTER = welded('DRIFT_CUTTER', np.array(CV)[np.array(CF_)], flat('OTHER')); CUTTER.hide_render = True; CUTTER.display_type = 'WIRE'; R7 = MESH_T = None
if 'belt_mine/007' in ROWOBJ:
    T7 = np.array([[list(ROWOBJ['belt_mine/007'].data.vertices[i].co) for i in pl.vertices] for pl in ROWOBJ['belt_mine/007'].data.polygons]); T7[..., 1] *= -1.0; R7 = welded('belt_mine/007_cut', T7, flat('ROCK_NATURAL'))
    mod = R7.modifiers.new('drift', 'BOOLEAN'); mod.operation = 'DIFFERENCE'; mod.object = CUTTER; mod.solver = 'EXACT'
wd = bpy.data.worlds.new('w'); wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = (0.035, 0.04, 0.05, 1); wd.node_tree.nodes['Background'].inputs[1].default_value = 1.0; SC.world = wd
SUN = np.array(jl(os.path.join(W14, 'candidate-material-rebuild-p0', 'reports', 'render-report.json'))['sunSite']); sd = bpy.data.lights.new('SUN', 'SUN'); sd.energy = 3.4; sd.angle = math.radians(2.0); so = bpy.data.objects.new('SUN', sd); SC.collection.objects.link(so)
so.rotation_mode = 'QUATERNION'; so.rotation_quaternion = BD(SUN).normalized().to_track_quat('Z', 'Y')
nb = jl(os.path.join(EV, 'Foundation574', 'native-camera-basis.json'))['views'][1]; s6 = jl(os.path.join(EV, 'Scarp610', 'scope.json'))['cameras'][0]; o6 = jl(os.path.join(EV, 'OreBin611', 'scope.json'))['camera']; assert 'approach-exterior' in nb['image']['path'] and nb['height'] == 720
CAMS = {'far': (nb['eyeSiteCm'], nb['forwardSite'], nb['upSite'], nb['horizontalFov']), 'near': (s6['eyeCm'], s6['basis'][0], s6['basis'][2], s6['horizontalFov']), 'berth': (o6['siteEyeCm'], o6['siteForward'], o6['siteUp'], o6['horizontalFov'])}
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); cam.data.sensor_fit = 'HORIZONTAL'; cam.data.clip_start = 0.5; cam.data.clip_end = 30000; SC.collection.objects.link(cam); SC.camera = cam
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.threads_mode = 'FIXED'; SC.render.threads = 4; SC.cycles.samples = SAMPLES; SC.cycles.use_denoising = True; SC.cycles.max_bounces = 4
SC.render.resolution_x, SC.render.resolution_y = 1280, 720; SC.render.resolution_percentage = 100; SC.view_settings.view_transform = 'AgX'; SC.view_settings.exposure = 0.0; SC.render.image_settings.file_format = 'PNG'; files = {}
for view in VIEWS:
    eye, fw, up, fov = CAMS[view]; cam.data.angle = math.radians(fov); fb, ub = BD(fw).normalized(), BD(up).normalized(); M = Matrix((fb.cross(ub).normalized(), ub, -fb)).transposed().to_4x4(); M.translation = B(np.array(eye) / 100.0); cam.matrix_world = M
    for st in STATES:                                            # 'after-inspect' = the after state under a raised even sky, for looking at the cave walls only (NOT the comparison light)
        wd.node_tree.nodes['Background'].inputs[1].default_value = 14.0 if st == 'after-inspect' else 1.0
        for o in before: o.hide_render = st != 'before'
        for o in after: o.hide_render = st == 'before'
        for rid, o in ROWOBJ.items(): o.hide_render = st != 'before' and (rid in REMOVED or (rid == 'belt_mine/007' and R7 is not None))
        if R7 is not None: R7.hide_render = st == 'before'
        fn = '%s_%s_%s_720.png' % (TAG, view, st); SC.render.filepath = os.path.join(OUT, fn); bpy.ops.render.render(write_still=True); files['%s/%s' % (view, st)] = fn; print('G1_RENDER', fn, flush=True)
json.dump({'views': {v: {'eyeSiteCm': list(CAMS[v][0]), 'forward': list(CAMS[v][1]), 'up': list(CAMS[v][2]), 'fovH': CAMS[v][3]} for v in VIEWS}, 'size': [1280, 720], 'samples': SAMPLES, 'denoise': True, 'threads': 4, 'viewTransform': 'AgX, exposure 0 (all frames)',
           'sunSite': SUN.tolist(), 'sun': 'strength 3.4, angle 2 deg (the fixed source sun of the MAIN578 previews)', 'sky': [0.035, 0.04, 0.05], 'look': 'grey model: flat greys on rock (natural / cut), old rocks, decks, pad, bases; the MAIN563 machines and bins with their page',
           'rowsLoaded': sorted(ROWOBJ), 'rowsWithoutASource': skipped, 'rowsLeftOutInTheAfterState': REMOVED, 'row007InTheAfterState': 'kept; shown cut by RockStation613/north-drift-cutter-metres.obj with a Blender boolean (preview of the engineering cut, not a delivered mesh)', 'notLoaded': 'the 61 MAIN571 environment rocks, the real ship (a reference box stands at the berth), the HUD, the game lights', 'files': files, 'cpuOnly': True},
          open(os.path.join(OUT, TAG + '-render-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('G1_RENDER_DONE')
