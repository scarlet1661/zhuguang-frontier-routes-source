# MAIN690 one-version portable floor service lamp (Claude) for the near-side front gear of K-01 at the haven berth (ship frame = world). MAIN690 /
# MAIN687 numbers: base on HangarFloor (700, 750, -163) cm, emitter centre (700, 750, -73), axis (-0.3576, -0.9327, -0.0468). No installed lamp / stand
# / rack exists to reuse (manifests + art packages searched), so: tripod (one leg back towards the berth camera, two forward-out of the beam), mast,
# dark yoke, tapered dark head housing with rear fins, ochre visor and handle, lens on its own emissive slot. Reused haven materials: wmat_0011 ochre,
# wmat_0009 dark steel, wmat_0008 lamp face (emissive). Checks: self-shadow rays from the lens inside a 13.3 deg cone, clearances to K-01 and the
# boarding walk zone. Scene + four high-bay lights + Cycles ratio frames as MAIN685 (no added lamp light: brightness is engineering's), id map,
# FBX export (pivot = base point) + editable blend. Usage: run_bl.ps1 -Script b1_lamp_bl.py -ScriptArgs "<src dir>|<game root>|<out dir>"
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; SRC, G, OUT = A[:3]; os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, SRC); sys.dont_write_bytecode = True; import k1_fbx
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
SC = bpy.context.scene; B = lambda ue: Vector((ue[0] / 100.0, -ue[1] / 100.0, ue[2] / 100.0)); MC = {}
def colmat(key, rgb, emit=None):
    if key not in MC:
        m = bpy.data.materials.new(key); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = 0.6
        if emit is not None: b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = 1.0
        MC[key] = m
    return MC[key]
OBJ = {}; KV = []
def load(SD, filt, tag):
    MAN = json.load(open(os.path.join(SD, 'import-manifest.json'), encoding='utf-8-sig')); COL = {m['id']: m for m in MAN['materials']}; byfbx = {}
    for p in MAN['parts']:
        if p.get('fbx') and p.get('slots') and filt(p): byfbx.setdefault(p['fbx'], []).append(p)
    for fb, plist in sorted(byfbx.items()):
        models = k1_fbx.batch_models(os.path.join(SD, 'FBX', fb), wanted={p['id'] for p in plist})
        for p in plist:
            mm = models.get(p['id'])
            if mm is None: continue
            me = bpy.data.meshes.new(p['id']); V = mm['V']; me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype(np.float32).ravel())
            me.loops.add(len(mm['corners'])); me.loops.foreach_set('vertex_index', mm['corners'].astype(np.int32)); me.polygons.add(len(mm['starts'])); me.polygons.foreach_set('loop_start', mm['starts'].astype(np.int32))
            me.update(calc_edges=True); me.validate(verbose=False)
            for s in mm['slots']:
                c = COL.get(s, {}).get('color', {'r': .5, 'g': .5, 'b': .5}); me.materials.append(colmat(s, (c['r'], c['g'], c['b'])))
            me.polygons.foreach_set('material_index', mm['mat'].astype(np.int32)); o = bpy.data.objects.new(p['id'], me); SC.collection.objects.link(o); o.location = B(p['origin']); OBJ[p['id']] = o
            if tag == 'k01': KV.append(V * [100, -100, 100] + p['origin'])
SDW = os.path.join(G, 'Starship-Unreal-Lab', 'SourceData', 'RuntimeWorld'); SDK = os.path.join(G, 'Starship-Unreal-Lab', 'SourceData')
load(SDW, lambda p: np.all(np.array(p['boundsMax']) >= [-2500, -2700, -400]) and np.all(np.array(p['boundsMin']) <= [5000, 2600, 2400]), 'hangar'); load(SDK, lambda p: True, 'k01')
WM = json.load(open(os.path.join(SDW, 'import-manifest.json'), encoding='utf-8-sig')); WC = {m['id']: m for m in WM['materials']}
cc = lambda k: (WC[k]['color']['r'], WC[k]['color']['g'], WC[k]['color']['b'])
OCH, DRK = colmat('wmat_0011', cc('wmat_0011')), colmat('wmat_0009', cc('wmat_0009')); e8 = WC['wmat_0008']['emission']; LENS = colmat('wmat_0008', cc('wmat_0008'), (e8['r'], e8['g'], e8['b']))
# ---------------------------------------------------------------- lamp geometry (world cm)
BASE = np.array([700.0, 750.0, -163.0]); HEAD = np.array([700.0, 750.0, -73.0]); AX = np.array([-0.3576, -0.9327, -0.0468]); AX /= np.linalg.norm(AX)
RTv = np.cross(AX, [0, 0, 1.0]); RTv /= np.linalg.norm(RTv); UPv = np.cross(RTv, AX); hz = np.array([AX[0], AX[1], 0]); hz /= np.linalg.norm(hz); side = np.cross(hz, [0, 0, 1.0])
PARTS = []
def mk(name, verts, faces, mat, role):
    bm = bmesh.new(); vs = [bm.verts.new(B(v)) for v in verts]
    for f in faces: bm.faces.new([vs[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(mat)
    o = bpy.data.objects.new(name, me); SC.collection.objects.link(o); PARTS.append((o, role)); return o
def tube(p0, p1, r, mat, role, n=8):
    p0, p1 = np.array(p0, float), np.array(p1, float); t = p1 - p0; t /= np.linalg.norm(t); a = np.array([0, 0, 1.0]) if abs(t[2]) < 0.9 else np.array([1.0, 0, 0]); u = np.cross(t, a); u /= np.linalg.norm(u); w = np.cross(t, u)
    ring = lambda p: [p + r * (math.cos(2 * math.pi * k / n) * u + math.sin(2 * math.pi * k / n) * w) for k in range(n)]
    V = ring(p0) + ring(p1); F = [[k, (k + 1) % n, n + (k + 1) % n, n + k] for k in range(n)] + [list(range(n))[::-1], list(range(n, 2 * n))]
    return mk(role, V, F, mat, role)
def frustum(c, axis, rt, up, w0, h0, w1, h1, depth, mat, role):            # front face (w0, h0) at c, back face (w1, h1) at c - axis * depth
    f = [c + rt * sx * w0 / 2 + up * sy * h0 / 2 for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; b = [c - axis * depth + rt * sx * w1 / 2 + up * sy * h1 / 2 for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    V = f + b; F = [[0, 1, 2, 3], [7, 6, 5, 4], [0, 4, 5, 1], [1, 5, 6, 2], [2, 6, 7, 3], [3, 7, 4, 0]]; return mk(role, V, F, mat, role)
def boxc(c, ex, ey, ez, mat, role):                                        # box from centre and three half-axis vectors
    V = [c + sx * ex + sy * ey + sz * ez for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    F = [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]; return mk(role, V, F, mat, role)
HUB = BASE + [0, 0, 58.0]
for ang in (180.0, 55.0, -55.0):                                           # one leg back (towards the camera), two forward-out
    a = math.radians(ang); d = hz * math.cos(a) + side * math.sin(a); foot = BASE + d * 44.0 + [0, 0, 2.0]
    tube(HUB, foot, 1.6, OCH, 'tripod'); tube(foot - [0, 0, 2.0], foot + [0, 0, 1.0], 4.5, DRK, 'foot', 10)
tube(HUB - [0, 0, 6], HEAD - [0, 0, 22], 2.2, OCH, 'mast'); tube(HUB - [0, 0, 4], HUB + [0, 0, 4], 4.0, DRK, 'hub', 10)
# yoke: base bar under the head along the head's right axis + two arms up to the pivot at head-centre height
yb = HEAD - [0, 0, 22]; boxc(yb, RTv * 24, hz * 2.0, np.array([0, 0, 1.5]), DRK, 'yoke')
for s_ in (-1, 1): boxc(HEAD + RTv * s_ * 23 - [0, 0, 11], RTv * 1.5, hz * 2.0, np.array([0, 0, 11.5]), DRK, 'yoke'); tube(HEAD + RTv * s_ * 20, HEAD + RTv * s_ * 26, 2.6, DRK, 'yoke', 10)
# head: tapered housing (front 36 x 26 at 1 cm behind the lens, back 26 x 18, 18 deep), lens slightly proud of the housing front lip, fins, visor, handle
frustum(HEAD - AX * 1.0, AX, RTv, UPv, 36, 26, 26, 18, 18, DRK, 'housing')
frustum(HEAD - AX * 0.2, AX, RTv, UPv, 31, 21, 31, 21, 0.6, LENS, 'lens')
for k in range(4):
    off = (k - 1.5) * 6.0; boxc(HEAD - AX * 22.5 + RTv * off, RTv * 0.6, AX * 4.5, UPv * 8.0, DRK, 'fins')
boxc(HEAD + UPv * 14.0 + AX * 2.0 - AX * 6.0, RTv * 19.0, AX * 8.0, UPv * 0.8, OCH, 'visor')
for s_ in (-1, 1): tube(HEAD + UPv * 13.5 - AX * 8 + RTv * s_ * 8, HEAD + UPv * 21 - AX * 8 + RTv * s_ * 8, 1.2, OCH, 'handle', 6)
tube(HEAD + UPv * 21 - AX * 8 - RTv * 8, HEAD + UPv * 21 - AX * 8 + RTv * 8, 1.2, OCH, 'handle', 6)
bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
def tris(o):
    m = o.evaluated_get(dg).to_mesh(); M = o.matrix_world; V = np.array([tuple(M @ v.co) for v in m.vertices]); T = []
    for p in m.polygons:
        vv = list(p.vertices)
        for k in range(1, len(vv) - 1): T.append([vv[0], vv[k], vv[k + 1]])
    o.evaluated_get(dg).to_mesh_clear(); return (V * [100, -100, 100])[np.array(T)]
allT = []; roles = []
for o, r in PARTS: t = tris(o); allT.append(t); roles += [r] * len(t)
allT = np.concatenate(allT); env = {'xCm': [round(float(allT[..., 0].min()), 1), round(float(allT[..., 0].max()), 1)], 'yCm': [round(float(allT[..., 1].min()), 1), round(float(allT[..., 1].max()), 1)], 'zCm': [round(float(allT[..., 2].min()), 1), round(float(allT[..., 2].max()), 1)]}
# self-shadow: rays from 25 lens points within a 13.3 deg cone (9 directions each) against the lamp parts only
lamp_bvh = BVHTree.FromPolygons([tuple(B(p)) for t in allT for p in t], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(allT))]); blocked = 0; total = 0
for su in np.linspace(-0.4, 0.4, 5):
    for sv in np.linspace(-0.4, 0.4, 5):
        o_ = HEAD + AX * 0.6 + RTv * su * 31 + UPv * sv * 21
        for th in (0.0, 13.3):
            for ph in ((0.0,) if th == 0 else (0, 45, 90, 135, 180, 225, 270, 315)):
                t_, p_ = math.radians(th), math.radians(ph); dvec = AX * math.cos(t_) + math.sin(t_) * (RTv * math.cos(p_) + UPv * math.sin(p_)); total += 1
                hit = lamp_bvh.ray_cast(B(o_ + dvec * 0.05), Vector((dvec[0], -dvec[1], dvec[2])), 5.0)
                if hit[0] is not None: blocked += 1
KVa = np.concatenate(KV); hullMin = float(np.min(np.linalg.norm(KVa[:, None, :2] - allT.reshape(-1, 3)[None, ::7, :2], axis=2))) if False else float(min(np.linalg.norm(KVa[:, :2] - p[:2], axis=1).min() for p in allT.reshape(-1, 3)[::25]))
WALK = (-150, 330, 300, 1400); walkDist = float(min(max(WALK[0] - x, 0, x - WALK[1]) if not (WALK[2] <= y <= WALK[3]) or True else 0 for x, y in allT.reshape(-1, 3)[:, :2]))
# ---------------------------------------------------------------- render frames (as MAIN685) + id map
w0 = SC.world or bpy.data.worlds.new('W'); SC.world = w0; w0.use_nodes = True; bg = next(n for n in w0.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (0.06, 0.06, 0.06, 1); bg.inputs[1].default_value = 1.0
for sx in (-1, 1):
    for sy in (-1, 1):
        ld = bpy.data.lights.new('bay', 'POINT'); ld.energy = 6.0e5; ld.shadow_soft_size = 1.0; lo_ = bpy.data.objects.new('bay', ld); SC.collection.objects.link(lo_); lo_.location = B([sx * 1800, sy * 1100, 2112])
E = [1266.193, 2310.751, 515.188]; P_, Y_ = math.radians(-8.435337), math.radians(-120.825222)
fw = Vector((math.cos(P_) * math.cos(Y_), -math.cos(P_) * math.sin(Y_), math.sin(P_)))
cd = bpy.data.cameras.new('cam'); cd.sensor_fit = 'HORIZONTAL'; cd.angle = math.radians(76); cd.clip_start = 0.05; cd.clip_end = 400; cam = bpy.data.objects.new('cam', cd); SC.collection.objects.link(cam); cam.location = B(E); cam.rotation_euler = fw.to_track_quat('-Z', 'Y').to_euler(); SC.camera = cam
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.threads_mode = 'FIXED'; SC.render.threads = 4; SC.cycles.samples = 128; SC.cycles.use_denoising = True
SC.render.resolution_x, SC.render.resolution_y, SC.render.resolution_percentage = 1280, 720, 100; SC.render.use_border = True; SC.render.use_crop_to_border = False
X0, Y0, X1, Y1 = 700, 430, 880, 610; SC.render.border_min_x, SC.render.border_max_x = X0 / 1280, X1 / 1280; SC.render.border_min_y, SC.render.border_max_y = 1 - Y1 / 720, 1 - Y0 / 720
SC.view_settings.view_transform = 'Standard'; SC.render.image_settings.file_format = 'OPEN_EXR'; SC.render.image_settings.color_depth = '32'
for st in ('before', 'after'):
    for o, r in PARTS: o.hide_render = st == 'before'
    SC.render.filepath = os.path.join(OUT, 'r_%s.exr' % st); bpy.ops.render.render(write_still=True); print('FRAME', st, flush=True)
for st in ('before', 'after'):
    im = bpy.data.images.load(os.path.join(OUT, 'r_%s.exr' % st)); w, h = im.size; np.save(os.path.join(OUT, 'r_%s.npy' % st), np.array(im.pixels[:], np.float32).reshape(h, w, 4)[::-1, :, :3])
for o, r in PARTS: o.hide_render = False
bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); Yr = math.radians(-120.825222)
FWn = np.array([fw.x, -fw.y, fw.z]); RTn = np.array([-math.sin(Yr), math.cos(Yr), 0.0]); UPn = np.array([-math.sin(P_) * math.cos(Yr), -math.sin(P_) * math.sin(Yr), math.cos(P_)]); FPX = 640 / math.tan(math.radians(38))
RM = np.full((Y1 - Y0, X1 - X0), '', dtype=object); rolemap = {o.name: r for o, r in PARTS}
for y in range(Y0, Y1):
    for x in range(X0, X1):
        dr = FWn + RTn * ((x + 0.5 - 640) / FPX) - UPn * ((y + 0.5 - 360) / FPX); dr /= np.linalg.norm(dr); h = SC.ray_cast(dg, B(E), Vector((dr[0], -dr[1], dr[2])), distance=200.0)
        if h[0] and h[4].name in rolemap: RM[y - Y0, x - X0] = rolemap[h[4].name]
np.save(os.path.join(OUT, 'rolemap.npy'), RM.astype(str)); px = {r: int((RM == r).sum()) for r in sorted(set(rolemap.values()))}
proj = lambda p: (640 + (np.array(p) - E) @ RTn / ((np.array(p) - E) @ FWn) * FPX, 360 - (np.array(p) - E) @ UPn / ((np.array(p) - E) @ FWn) * FPX)
rep = {'triangles': int(len(allT)), 'byRole': {r: roles.count(r) for r in sorted(set(roles))}, 'envelopeWorldCm': env, 'selfShadow': {'rays': total, 'blocked': blocked, 'coneHalfDeg': 13.3},
       'clearance': {'toK01PlanCm': round(hullMin, 1), 'toWalkZoneXCm': round(walkDist, 1), 'walkZoneXY': WALK}, 'visiblePx': px, 'headPx': np.round(proj(HEAD), 1).tolist(), 'basePx': np.round(proj(BASE), 1).tolist(),
       'cameraVsAxisDeg': round(math.degrees(math.acos(float(((HEAD - E) / np.linalg.norm(HEAD - E)) @ AX))), 1)}
json.dump(rep, open(os.path.join(OUT, 'trial.json'), 'w'), indent=1); print('TRIAL_OK', json.dumps(rep))
# ---------------------------------------------------------------- export: joined, pivot = base point
bpy.ops.object.select_all(action='DESELECT'); cps = []
for o, r in PARTS: c = o.copy(); c.data = o.data.copy(); SC.collection.objects.link(c); cps.append(c)
for c in cps: c.select_set(True)
bpy.context.view_layer.objects.active = cps[0]; bpy.ops.object.join(); J = bpy.context.view_layer.objects.active; J.name = 'SM_W08_GearServiceLamp'; J.data.name = 'SM_W08_GearServiceLamp'
pv = B(BASE); J.data.transform(Matrix.Translation(-pv)); J.location = (0, 0, 0)
for p in J.data.polygons: p.use_smooth = False
bpy.ops.object.select_all(action='DESELECT'); J.select_set(True)
bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, 'SM_W08_GearServiceLamp.fbx'), use_selection=True, object_types={'MESH'}, axis_forward='-Y', axis_up='Z', apply_unit_scale=True, global_scale=1.0, mesh_smooth_type='FACE', use_tspace=False, add_leaf_bones=False, bake_anim=False)
for o in list(bpy.data.objects):
    if o is not J: bpy.data.objects.remove(o, do_unlink=True)
J.location = pv; bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'GearServiceLamp_source.blend'), compress=True); print('EXPORT_OK', len(J.data.polygons), [m.name for m in J.data.materials])
