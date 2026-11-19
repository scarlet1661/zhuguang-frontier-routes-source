# MAIN680 one-version trial (Claude): a bearing corbel at the head of the -x jamb (BoardingJamb1 part_01121) in the reveal corner, x -111.5..-90.5
# (between the reveal plate BoardingReturn1 at x -112 and the jamb's inner face at x -90.2, i.e. outside the clear width), y 349..414 (in front of the jamb,
# behind the AirlockCollar), top under the BoardingReturn2 soffit with 0.5 cm gap, haunched underside (z 200 at the reveal to z 225 at the inner face).
# Same slot as the jamb (mat_0123), so any read comes from form / shading, not colour. Scene = K-01 manifest parts around the door at their origins
# (ship frame = world at the haven berth), pressure-door leaf hidden (the capture shows it open), four high-bay lights at (+-1800, +-1100, 2100) cm plus a
# dim world, neutral grey materials; Cycles CPU border render of the door window before / after (ratio only) + ray-cast id maps + clash checks.
# Usage: run_bl.ps1 -Script b1_corbel_bl.py -ScriptArgs "<src dir>|<game root>|<out dir>"
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; SRC, G, OUT = A[:3]; os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, SRC); sys.dont_write_bytecode = True; import k1_fbx
SD = os.path.join(G, 'Starship-Unreal-Lab', 'SourceData'); MAN = json.load(open(os.path.join(SD, 'import-manifest.json'), encoding='utf-8'))
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
SC = bpy.context.scene; B = lambda ue: Vector((ue[0] / 100.0, -ue[1] / 100.0, ue[2] / 100.0))
grey = bpy.data.materials.new('grey'); grey.use_nodes = True; grey.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.5, 0.5, 0.5, 1); grey.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.7
lo, hi = np.array([-600.0, -200.0, -150.0]), np.array([600.0, 1200.0, 700.0]); leaf = 'BoardingPressureDoor/Node_1115'
sel = [p for p in MAN['parts'] if p.get('fbx') and p.get('slots') and leaf not in p['sourcePath'] and np.all(np.array(p['boundsMax']) >= lo) and np.all(np.array(p['boundsMin']) <= hi)]
byfbx = {}
for p in sel: byfbx.setdefault(p['fbx'], []).append(p)
OBJ = {}
for fb, plist in sorted(byfbx.items()):
    models = k1_fbx.batch_models(os.path.join(SD, 'FBX', fb), wanted={p['id'] for p in plist})
    for p in plist:
        mm = models.get(p['id'])
        if mm is None: continue
        me = bpy.data.meshes.new(p['id']); V = mm['V']; me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype(np.float32).ravel())
        me.loops.add(len(mm['corners'])); me.loops.foreach_set('vertex_index', mm['corners'].astype(np.int32)); me.polygons.add(len(mm['starts'])); me.polygons.foreach_set('loop_start', mm['starts'].astype(np.int32))
        me.update(calc_edges=True); me.validate(verbose=False); me.materials.append(grey)
        o = bpy.data.objects.new(p['id'], me); SC.collection.objects.link(o); o.location = B(p['origin']); OBJ[p['id']] = o
# --- corbel (UE cm): profile in x-z extruded along y; soffit underside height from BoardingReturn2's -x edge (335,276)->(417,257)
soff = lambda y: 276.0 + (257.0 - 276.0) * (y - 335.0) / (417.0 - 335.0) - 0.5
y0c, y1c = 349.0, 414.0; xa, xb = -111.5, -90.5; zb_a, zb_b = 200.0, 225.0
prof = lambda y: [(xa, zb_a), (xb, zb_b), (xb, soff(y)), (xa, soff(y))]
V = [(x, y, z) for y in (y0c, y1c) for (x, z) in prof(y)]
F = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
cm = bpy.data.meshes.new('corbel'); cm.from_pydata([tuple(B(v)) for v in V], [], F); cm.update(); bm = bmesh.new(); bm.from_mesh(cm); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(cm); bm.free(); cm.materials.append(grey)
COR = bpy.data.objects.new('corbel', cm); SC.collection.objects.link(COR); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
def bvh(o):
    m = o.evaluated_get(dg).to_mesh(); M = o.matrix_world; t = BVHTree.FromPolygons([tuple(M @ v.co) for v in m.vertices], [tuple(p.vertices) for p in m.polygons]); o.evaluated_get(dg).to_mesh_clear(); return t
tc = bvh(COR); clash = {k: len(tc.overlap(bvh(o))) for k, o in OBJ.items()}; clash = {k: v for k, v in clash.items() if v}
# nearest distances to the named neighbours
near = {}
for pid in ('part_01121', 'part_01126', 'part_01127', 'part_01138', 'part_01139', 'part_02477'):
    if pid in OBJ:
        t = bvh(OBJ[pid]); near[pid] = round(min(t.find_nearest(COR.matrix_world @ v.co)[3] for v in COR.data.vertices) * 100, 2)
# --- lights / camera / render
w0 = SC.world or bpy.data.worlds.new('W'); SC.world = w0; w0.use_nodes = True; bg = next(n for n in w0.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (0.05, 0.05, 0.05, 1); bg.inputs[1].default_value = 1.0
for sx in (-1, 1):
    for sy in (-1, 1):
        ld = bpy.data.lights.new('bay', 'POINT'); ld.energy = 4.0e5; ld.shadow_soft_size = 1.0; lo_ = bpy.data.objects.new('bay', ld); SC.collection.objects.link(lo_); lo_.location = B([sx * 1800, sy * 1100, 2100])
E = [1266.193, 2310.751, 515.188]; P_, Y_ = math.radians(-8.435337), math.radians(-120.825222)
fw = Vector((math.cos(P_) * math.cos(Y_), -math.cos(P_) * math.sin(Y_), math.sin(P_)))
cd = bpy.data.cameras.new('cam'); cd.sensor_fit = 'HORIZONTAL'; cd.angle = math.radians(76); cd.clip_start = 0.05; cd.clip_end = 400; cam = bpy.data.objects.new('cam', cd); SC.collection.objects.link(cam)
cam.location = B(E); cam.rotation_euler = fw.to_track_quat('-Z', 'Y').to_euler(); SC.camera = cam
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.threads_mode = 'FIXED'; SC.render.threads = 4; SC.cycles.samples = 96; SC.cycles.use_denoising = True
SC.render.resolution_x, SC.render.resolution_y, SC.render.resolution_percentage = 1280, 720, 100; SC.render.use_border = True; SC.render.use_crop_to_border = False
SC.render.border_min_x, SC.render.border_max_x = 540 / 1280, 670 / 1280; SC.render.border_min_y, SC.render.border_max_y = 1 - 430 / 720, 1 - 300 / 720
SC.view_settings.view_transform = 'Standard'; SC.render.image_settings.file_format = 'OPEN_EXR'; SC.render.image_settings.color_depth = '32'
for st, show in (('before', False), ('after', True)):
    COR.hide_render = not show; SC.render.filepath = os.path.join(OUT, 'r_%s.exr' % st); bpy.ops.render.render(write_still=True); print('FRAME', st, flush=True)
# --- id map after (pixel centres): corbel pixels and what they cover before
bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); fwn = np.array([fw.x, -fw.y, fw.z])
Yr = math.radians(-120.825222); RT = np.array([-math.sin(Yr), math.cos(Yr), 0.0]); UP = np.array([-math.sin(P_) * math.cos(Yr), -math.sin(P_) * math.sin(Yr), math.cos(P_)]); FPX = 640 / math.tan(math.radians(38))
X0, Y0, X1, Y1 = 540, 300, 670, 430; cor = np.zeros((Y1 - Y0, X1 - X0), bool); under = {}
for y in range(Y0, Y1):
    for x in range(X0, X1):
        dr = fwn + RT * ((x + 0.5 - 640) / FPX) - UP * ((y + 0.5 - 360) / FPX); dr /= np.linalg.norm(dr); h = SC.ray_cast(dg, B(E), Vector((dr[0], -dr[1], dr[2])), distance=100.0)
        if h[0] and h[4].name == 'corbel':
            cor[y - Y0, x - X0] = True; COR.hide_viewport = True; bpy.context.view_layer.update(); h2 = SC.ray_cast(bpy.context.evaluated_depsgraph_get(), B(E), Vector((dr[0], -dr[1], dr[2])), distance=100.0)
            k = h2[4].name if h2[0] else 'none'; under[k] = under.get(k, 0) + 1; COR.hide_viewport = False; bpy.context.view_layer.update()
np.save(os.path.join(OUT, 'corbel_px.npy'), cor)
json.dump({'corbelUeCm': {'x': [xa, xb], 'y': [y0c, y1c], 'zBottom': [zb_a, zb_b], 'zTop': [round(soff(y0c), 2), round(soff(y1c), 2)]}, 'clashes': clash, 'nearestCm': near, 'corbelPixels': int(cor.sum()), 'coversBefore': under,
           'partsLoaded': len(OBJ)}, open(os.path.join(OUT, 'trial.json'), 'w'), indent=1)
print('TRIAL_OK', json.dumps({'clashes': clash, 'near': near, 'px': int(cor.sum()), 'under': under}))
