# MAIN680 survey (Claude): K-01 source parts (SourceData import-manifest, batch FBX via k1_fbx) whose bounds touch a box around the boarding door, built
# at their manifest origins (ship frame = world at the haven berth: the engineering points (+-112, 410, 263) project to (633.7, 331.9) / (567.0, 327.4)).
# Per-pixel first hit over the door window from the LiftPlate678 haven-glass camera (eye X=1266.193 Y=2310.751 Z=515.188, P -8.435337, Y -120.825222,
# fov 76): part id, polygon, slot, point (UE cm), normal. Usage: run_bl.ps1 -Script a1_survey_bl.py -ScriptArgs "<src dir>|<game root>|<out dir>|x0,y0,x1,y1"
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]; SRC, G, OUT, BOX = A[:4]; os.makedirs(OUT, exist_ok=True); X0, Y0, X1, Y1 = map(int, BOX.split(','))
sys.path.insert(0, SRC); sys.dont_write_bytecode = True; import k1_fbx
SD = os.path.join(G, 'Starship-Unreal-Lab', 'SourceData'); MAN = json.load(open(os.path.join(SD, 'import-manifest.json'), encoding='utf-8'))
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
SC = bpy.context.scene; B = lambda ue: Vector((ue[0] / 100.0, -ue[1] / 100.0, ue[2] / 100.0))
lo, hi = np.array([-420.0, 200.0, -120.0]), np.array([420.0, 900.0, 480.0])
sel = [p for p in MAN['parts'] if p.get('fbx') and p.get('slots') and np.all(np.array(p['boundsMax']) >= lo) and np.all(np.array(p['boundsMin']) <= hi)]
byfbx = {}
for p in sel: byfbx.setdefault(p['fbx'], []).append(p)
info = {}
for fb, plist in sorted(byfbx.items()):
    models = k1_fbx.batch_models(os.path.join(SD, 'FBX', fb), wanted={p['id'] for p in plist})
    for p in plist:
        mm = models.get(p['id'])
        if mm is None: continue
        me = bpy.data.meshes.new(p['id']); V = mm['V']; me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype(np.float32).ravel())
        me.loops.add(len(mm['corners'])); me.loops.foreach_set('vertex_index', mm['corners'].astype(np.int32)); me.polygons.add(len(mm['starts'])); me.polygons.foreach_set('loop_start', mm['starts'].astype(np.int32))
        me.update(calc_edges=True); me.polygons.foreach_set('material_index', mm['mat'].astype(np.int32)); me.validate(verbose=False)
        o = bpy.data.objects.new(p['id'], me); SC.collection.objects.link(o); o.location = B(p['origin'])
        info[p['id']] = {'name': p['name'], 'sourcePath': p['sourcePath'], 'slots': mm['slots'], 'tris': int((mm['sizes'] - 2).sum()), 'fbx': fb, 'origin': p['origin'], 'boundsMin': p['boundsMin'], 'boundsMax': p['boundsMax']}
bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
E = np.array([1266.193, 2310.751, 515.188]); P_, Y_ = math.radians(-8.435337), math.radians(-120.825222)
FW = np.array([math.cos(P_) * math.cos(Y_), math.cos(P_) * math.sin(Y_), math.sin(P_)]); RT = np.array([-math.sin(Y_), math.cos(Y_), 0.0]); UP = np.array([-math.sin(P_) * math.cos(Y_), -math.sin(P_) * math.sin(Y_), math.cos(P_)])
FPX = 640 / math.tan(math.radians(38.0))
H, W = Y1 - Y0, X1 - X0; NM = np.full((H, W), '', dtype=object); PI = np.full((H, W), -1, np.int32); SL = np.full((H, W), '', dtype=object); PT = np.zeros((H, W, 3)); NN = np.zeros((H, W, 3))
for y in range(Y0, Y1):
    for x in range(X0, X1):
        dr = FW + RT * ((x + 0.5 - 640) / FPX) - UP * ((y + 0.5 - 360) / FPX); dr /= np.linalg.norm(dr)
        h = SC.ray_cast(dg, B(E), Vector((dr[0], -dr[1], dr[2])), distance=100.0)
        if h[0]:
            o = h[4]; NM[y - Y0, x - X0] = o.name; PI[y - Y0, x - X0] = h[3]; PT[y - Y0, x - X0] = (h[1].x * 100, -h[1].y * 100, h[1].z * 100); NN[y - Y0, x - X0] = (h[2].x, -h[2].y, h[2].z)
            mi = o.data.polygons[h[3]].material_index; SL[y - Y0, x - X0] = info[o.name]['slots'][mi] if mi < len(info[o.name]['slots']) else ''
np.savez_compressed(os.path.join(OUT, 'idmap.npz'), NAME=NM.astype(str), POLY=PI, SLOT=SL.astype(str), PT=PT, NN=NN, box=np.array([X0, Y0, X1, Y1]))
names, cnt = np.unique(NM.astype(str), return_counts=True)
json.dump({'camera': {'eye': E.tolist(), 'P': -8.435337, 'Y': -120.825222, 'fovH': 76}, 'window': [X0, Y0, X1, Y1], 'partsLoaded': len(info), 'pixelsByPart': {str(a): int(b) for a, b in zip(names, cnt)},
           'parts': {k: info[k] for k in names if k in info}}, open(os.path.join(OUT, 'survey.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print('SURVEY_OK', len(info), {str(a) + ':' + (info[a]['name'] if a in info else ''): int(b) for a, b in zip(names, cnt)})
