# MAIN685 / MAIN686 one-version trial (Claude): wall-mounted shore-power cable reel on the haven FreightHangar wall wpart_00281 (inner face y = -2400,
# normal +y), inside the MAIN686 patch X 1050..1440, Z -135..65 (world cm; local floor z -163.5). Reel axis normal to the wall, centre (1250, z -40):
# dark back plate, back flange, hub, dark cable coil with concentric front turns, open ochre front flange (rim + 4 spokes + hub cap), a cable lead along
# the wall to a dark plug holster at x 1390 with an ochre plug whose grip sits 115 cm above the floor. Reused hangar materials: wmat_0011 (ochre),
# wmat_0002 (cable), wmat_0009 (dark steel). Scene = hangar parts + K-01 parts near the bow in their manifest colours; four high-bay point lights at
# (+-1800, +-1100, 2112) + dim world; Cycles CPU border render before / after (ratio) + id map + clash checks. Writes parts.npz (world cm triangles).
# Usage: run_bl.ps1 -Script b1_reel_bl.py -ScriptArgs "<src dir>|<game root>|<out dir>"
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; SRC, G, OUT = A[:3]; os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, SRC); sys.dont_write_bytecode = True; import k1_fbx
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
SC = bpy.context.scene; B = lambda ue: Vector((ue[0] / 100.0, -ue[1] / 100.0, ue[2] / 100.0)); MC = {}
def colmat(key, rgb):
    if key not in MC:
        m = bpy.data.materials.new(key); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = 0.7; MC[key] = m
    return MC[key]
OBJ = {}
def load(SD, lo, hi):
    MAN = json.load(open(os.path.join(SD, 'import-manifest.json'), encoding='utf-8-sig')); COL = {m['id']: (m['color']['r'], m['color']['g'], m['color']['b']) for m in MAN['materials']}; byfbx = {}
    for p in MAN['parts']:
        if p.get('fbx') and p.get('slots') and np.all(np.array(p['boundsMax']) >= lo) and np.all(np.array(p['boundsMin']) <= hi): byfbx.setdefault(p['fbx'], []).append(p)
    for fb, plist in sorted(byfbx.items()):
        models = k1_fbx.batch_models(os.path.join(SD, 'FBX', fb), wanted={p['id'] for p in plist})
        for p in plist:
            mm = models.get(p['id'])
            if mm is None: continue
            me = bpy.data.meshes.new(p['id']); V = mm['V']; me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype(np.float32).ravel())
            me.loops.add(len(mm['corners'])); me.loops.foreach_set('vertex_index', mm['corners'].astype(np.int32)); me.polygons.add(len(mm['starts'])); me.polygons.foreach_set('loop_start', mm['starts'].astype(np.int32))
            me.update(calc_edges=True); me.validate(verbose=False)
            for s in mm['slots']: me.materials.append(colmat(s, COL.get(s, (0.5, 0.5, 0.5))))
            me.polygons.foreach_set('material_index', mm['mat'].astype(np.int32)); o = bpy.data.objects.new(p['id'], me); SC.collection.objects.link(o); o.location = B(p['origin']); OBJ[p['id']] = o
SDW = os.path.join(G, 'Starship-Unreal-Lab', 'SourceData', 'RuntimeWorld'); SDK = os.path.join(G, 'Starship-Unreal-Lab', 'SourceData')
load(SDW, np.array([-2500.0, -2700.0, -400.0]), np.array([5000.0, 2600.0, 2400.0])); load(SDK, np.array([400.0, -900.0, -300.0]), np.array([2000.0, 900.0, 800.0]))
WM = json.load(open(os.path.join(SDW, 'import-manifest.json'), encoding='utf-8-sig')); WC = {m['id']: (m['color']['r'], m['color']['g'], m['color']['b']) for m in WM['materials']}
OCH, CAB, DRK = colmat('wmat_0011', WC['wmat_0011']), colmat('wmat_0002', WC['wmat_0002']), colmat('wmat_0009', WC['wmat_0009'])
# ---------------------------------------------------------------- the reel set (world cm), built with bmesh, one object per role
WY, CX, CZ = -2400.0, 1250.0, -40.0; FLOOR = -163.5; PARTS = []
def obj(name, bm, mat, role):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(mat); o = bpy.data.objects.new(name, me); SC.collection.objects.link(o); PARTS.append((o, role)); return o
def cyl_y(y0, y1, r, segs=24, cx=CX, cz=CZ):              # cylinder along +y (into the hangar) from wall depth y0 to y1
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r / 100, radius2=r / 100, depth=abs(y1 - y0) / 100)
    bmesh.ops.transform(bm, matrix=Matrix.Rotation(math.radians(90), 4, 'X'), verts=bm.verts); bmesh.ops.translate(bm, vec=B([cx, (y0 + y1) / 2, cz]), verts=bm.verts); return bm
def torus_y(y, R, r, segs=28, cx=CX, cz=CZ):
    bm = bmesh.new(); vs = []; n2 = 6
    for i in range(segs):
        a = 2 * math.pi * i / segs
        for j in range(n2):
            b = 2 * math.pi * j / n2; rr = R + r * math.cos(b); vs.append(bm.verts.new(B([cx + rr * math.cos(a), y + r * math.sin(b), cz + rr * math.sin(a)])))
    for i in range(segs):
        for j in range(n2): bm.faces.new([vs[i * n2 + j], vs[((i + 1) % segs) * n2 + j], vs[((i + 1) % segs) * n2 + (j + 1) % n2], vs[i * n2 + (j + 1) % n2]])
    return bm
def box(x0, x1, y0, y1, z0, z1):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=((x1 - x0) / 100, abs(y1 - y0) / 100, (z1 - z0) / 100), verts=bm.verts); bmesh.ops.translate(bm, vec=B([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2]), verts=bm.verts); return bm
def tube(pts, r, segs=10):
    bm = bmesh.new(); P = [np.array(p, float) for p in pts]; rings = []
    for k, p in enumerate(P):
        t = (P[min(k + 1, len(P) - 1)] - P[max(k - 1, 0)]); t /= np.linalg.norm(t); a = np.array([0, 1.0, 0]) if abs(t[1]) < 0.9 else np.array([1.0, 0, 0]); u = np.cross(t, a); u /= np.linalg.norm(u); w = np.cross(t, u)
        rings.append([bm.verts.new(B(p + r * (math.cos(2 * math.pi * j / segs) * u + math.sin(2 * math.pi * j / segs) * w))) for j in range(segs)])
    for k in range(len(rings) - 1):
        for j in range(segs): bm.faces.new([rings[k][j], rings[k][(j + 1) % segs], rings[k + 1][(j + 1) % segs], rings[k + 1][j]])
    for rg, rev in ((rings[0], True), (rings[-1], False)): bm.faces.new(rg[::-1] if rev else rg)
    return bm
obj('backplate', box(1215, 1285, WY + 0.5, WY + 6, -95, 15), DRK, 'backplate')                                   # small bracket behind the back flange (0.5 cm off the wall: no coplanar face)
obj('axle', cyl_y(WY + 6, WY + 58, 6, 16), DRK, 'hub')
obj('flangeBack', cyl_y(WY + 8, WY + 11, 60), OCH, 'flange')
obj('hub', cyl_y(WY + 11, WY + 51, 22), DRK, 'hub')
obj('coil', cyl_y(WY + 12, WY + 50, 47), CAB, 'cable')
for yy in (WY + 38.0, WY + 44.0, WY + 50.0): obj('wrap', torus_y(yy, 47, 3.2), CAB, 'cable')                       # outer turns seen from the side
for R in (27, 33, 39, 45): obj('turn', torus_y(WY + 50.5, R, 3.0), CAB, 'cable')                                  # front turns (concentric) seen through the open flange
rim = bmesh.new(); bm1 = torus_y(WY + 54, 57, 3.5); obj('rim', bm1, OCH, 'flange'); rim.free()
for k in range(3):
    a = math.radians(90 + 120 * k); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=(0.42, 0.035, 0.05), verts=bm.verts)
    bmesh.ops.translate(bm, vec=(0.21 + 0.12, 0, 0), verts=bm.verts); bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(-a, 4, 'Y'), verts=bm.verts); bmesh.ops.translate(bm, vec=B([CX, WY + 54, CZ]), verts=bm.verts); obj('spoke', bm, OCH, 'flange')
obj('hubcap', cyl_y(WY + 51, WY + 57, 13), OCH, 'flange')
obj('lead', tube([[CX + 10, WY + 40, CZ - 47], [CX + 20, WY + 22, CZ - 68], [CX + 55, WY + 10, CZ - 80], [CX + 100, WY + 8, CZ - 76], [CX + 132, WY + 8, CZ - 50], [CX + 140, WY + 10, -66]], 4.0), CAB, 'cable')
obj('holster', box(1374, 1406, WY + 0.5, WY + 14, -78, -38), DRK, 'holster')
obj('plug', cyl_y(WY + 14, WY + 26, 7, 16, cx=1390, cz=-58), OCH, 'plug')
obj('plugGrip', box(1384, 1396, WY + 12, WY + 22, -54, -38), OCH, 'plug')
bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
def tris_of(o):
    m = o.evaluated_get(dg).to_mesh(); M = o.matrix_world; V = np.array([tuple(M @ v.co) for v in m.vertices]); T = []
    for p in m.polygons:
        vv = list(p.vertices)
        for k in range(1, len(vv) - 1): T.append([vv[0], vv[k], vv[k + 1]])
    o.evaluated_get(dg).to_mesh_clear(); V = V * [100, -100, 100]; return V[np.array(T)]
allT = []; roles = []
for o, r in PARTS: t = tris_of(o); allT.append(t); roles += [r] * len(t)
allT = np.concatenate(allT); np.savez_compressed(os.path.join(OUT, 'parts.npz'), T=allT, ROLE=np.array(roles))
def bvh(o):
    m = o.evaluated_get(dg).to_mesh(); M = o.matrix_world; t = BVHTree.FromPolygons([tuple(M @ v.co) for v in m.vertices], [tuple(p.vertices) for p in m.polygons]); o.evaluated_get(dg).to_mesh_clear(); return t
clash = {}
for o, r in PARTS:
    tb = bvh(o)
    for k, ob in OBJ.items():
        n = len(tb.overlap(bvh(ob)))
        if n: clash.setdefault(r, {})[k] = clash.get(r, {}).get(k, 0) + n
env = {'xCm': [round(float(allT[..., 0].min()), 1), round(float(allT[..., 0].max()), 1)], 'yCm': [round(float(allT[..., 1].min()), 1), round(float(allT[..., 1].max()), 1)], 'zCm': [round(float(allT[..., 2].min()), 1), round(float(allT[..., 2].max()), 1)]}
# ---------------------------------------------------------------- lights / camera / render
w0 = SC.world or bpy.data.worlds.new('W'); SC.world = w0; w0.use_nodes = True; bg = next(n for n in w0.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (0.06, 0.06, 0.06, 1); bg.inputs[1].default_value = 1.0
for sx in (-1, 1):
    for sy in (-1, 1):
        ld = bpy.data.lights.new('bay', 'POINT'); ld.energy = 6.0e5; ld.shadow_soft_size = 1.0; lo_ = bpy.data.objects.new('bay', ld); SC.collection.objects.link(lo_); lo_.location = B([sx * 1800, sy * 1100, 2112])
E = [1266.193, 2310.751, 515.188]; P_, Y_ = math.radians(-8.435337), math.radians(-120.825222)
fw = Vector((math.cos(P_) * math.cos(Y_), -math.cos(P_) * math.sin(Y_), math.sin(P_)))
cd = bpy.data.cameras.new('cam'); cd.sensor_fit = 'HORIZONTAL'; cd.angle = math.radians(76); cd.clip_start = 0.05; cd.clip_end = 400; cam = bpy.data.objects.new('cam', cd); SC.collection.objects.link(cam); cam.location = B(E); cam.rotation_euler = fw.to_track_quat('-Z', 'Y').to_euler(); SC.camera = cam
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.threads_mode = 'FIXED'; SC.render.threads = 4; SC.cycles.samples = 128; SC.cycles.use_denoising = True
SC.render.resolution_x, SC.render.resolution_y, SC.render.resolution_percentage = 1280, 720, 100; SC.render.use_border = True; SC.render.use_crop_to_border = False
SC.render.border_min_x, SC.render.border_max_x = 1040 / 1280, 1210 / 1280; SC.render.border_min_y, SC.render.border_max_y = 1 - 400 / 720, 1 - 300 / 720
SC.view_settings.view_transform = 'Standard'; SC.render.image_settings.file_format = 'OPEN_EXR'; SC.render.image_settings.color_depth = '32'
for st in ('before', 'after'):
    for o, r in PARTS: o.hide_render = st == 'before'
    SC.render.filepath = os.path.join(OUT, 'r_%s.exr' % st); bpy.ops.render.render(write_still=True); print('FRAME', st, flush=True)
def save_np(p):
    im = bpy.data.images.load(p); w, h = im.size; a = np.array(im.pixels[:], np.float32).reshape(h, w, 4)[::-1, :, :3]; np.save(p[:-4] + '.npy', a)
save_np(os.path.join(OUT, 'r_before.exr')); save_np(os.path.join(OUT, 'r_after.exr'))
# id map (pixel centres): roles of the new set
Yr = math.radians(-120.825222); FWn = np.array([fw.x, -fw.y, fw.z]); RT = np.array([-math.sin(Yr), math.cos(Yr), 0.0]); UP = np.array([-math.sin(P_) * math.cos(Yr), -math.sin(P_) * math.sin(Yr), math.cos(P_)]); FPX = 640 / math.tan(math.radians(38))
for o, r in PARTS: o.hide_render = False
bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); X0, Y0, X1, Y1 = 1040, 300, 1210, 400; R = np.full((Y1 - Y0, X1 - X0), '', dtype=object); rolemap = {o.name: r for o, r in PARTS}
for y in range(Y0, Y1):
    for x in range(X0, X1):
        dr = FWn + RT * ((x + 0.5 - 640) / FPX) - UP * ((y + 0.5 - 360) / FPX); dr /= np.linalg.norm(dr); h = SC.ray_cast(dg, B(E), Vector((dr[0], -dr[1], dr[2])), distance=200.0)
        if h[0] and h[4].name in rolemap: R[y - Y0, x - X0] = rolemap[h[4].name]
np.save(os.path.join(OUT, 'rolemap.npy'), R.astype(str)); cnt = {r: int((R == r).sum()) for r in set(rolemap.values())}
json.dump({'triangles': int(len(allT)), 'byRole': {r: roles.count(r) for r in sorted(set(roles))}, 'envelopeWorldCm': env, 'clashes': clash, 'visiblePx': cnt, 'plugGripAboveFloorCm': round(-46.0 - FLOOR, 1)}, open(os.path.join(OUT, 'trial.json'), 'w'), indent=1)
print('TRIAL_OK', json.dumps({'tris': int(len(allT)), 'env': env, 'clash': clash, 'px': cnt}))
# ---------------------------------------------------------------- deliverable: one joined object, pivot at the reel centre on the wall face, slots named
# after the reused hangar manifest materials; FBX (Blender exporter, Z up, -Y forward, unit scale) + editable .blend of the set only
if len(A) > 3 and A[3] == 'export':
    PIV = [CX, WY, CZ]; bpy.ops.object.select_all(action='DESELECT'); cps = []
    for o, r in PARTS:
        c = o.copy(); c.data = o.data.copy(); SC.collection.objects.link(c); cps.append(c)
    for c in cps: c.select_set(True)
    bpy.context.view_layer.objects.active = cps[0]; bpy.ops.object.join(); J = bpy.context.view_layer.objects.active; J.name = 'SM_W08_ShorePowerReel'; J.data.name = 'SM_W08_ShorePowerReel'
    pv = B(PIV); J.data.transform(Matrix.Translation(-pv)); J.location = (0, 0, 0)
    for i, m in enumerate(J.data.materials): pass
    for p in J.data.polygons: p.use_smooth = False
    bpy.ops.object.select_all(action='DESELECT'); J.select_set(True)
    fbx = os.path.join(OUT, 'SM_W08_ShorePowerReel.fbx'); bpy.ops.export_scene.fbx(filepath=fbx, use_selection=True, object_types={'MESH'}, axis_forward='-Y', axis_up='Z', apply_unit_scale=True, global_scale=1.0, mesh_smooth_type='FACE', use_tspace=False, add_leaf_bones=False, bake_anim=False)
    for o in list(bpy.data.objects):
        if o is not J: bpy.data.objects.remove(o, do_unlink=True)
    J.location = pv; bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'ShorePowerReel_source.blend'), compress=True)
    print('EXPORT_OK', fbx, len(J.data.polygons), [m.name for m in J.data.materials])
