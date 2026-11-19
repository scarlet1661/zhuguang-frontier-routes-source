# MAIN667 survey (Claude): C00 = environment571 instance of SM_W04_Mine_RockMain (Finish568 = candidate-rocks-p0 FBX dbf9ee72), placed from the instance
# row (location / axes / scale) and checked against the engineering blend's belt_C00. Per-pixel first hit from the approach-far camera (Rim621
# comparison.json = BerthContact641 / Foreground665 approach-far siteCameraCm) over the C00 window: which object, which C00 face, hit point.
# Usage: run_bl.ps1 -Blend <MineMouth.blend> -Script a1_survey_bl.py -ScriptArgs "<rock fbx>|<comparison.json>|<environment571.json>|<out dir>"
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix
A = sys.argv[sys.argv.index('--') + 1:]; FBX, CAMJ, ENVJ, OUT = A[:4]; os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-WORLD-14-belt-environment-v1\source-material-rebuild-p0'); import k6_fbxio as K
ar = lambda nd: K.value(nd.props[0]); B = lambda v: (float(v[0]), -float(v[1]), float(v[2])); SC = bpy.context.scene
d = K.read(FBX); g = [n for n in [n for n in d['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]; VR = ar(g.one('Vertices')).reshape(-1, 3); P = ar(g.one('PolygonVertexIndex')).copy(); P[2::3] = -P[2::3] - 1; T = P.reshape(-1, 3)
row = [r for r in json.load(open(ENVJ, encoding='utf-8-sig'))['instances'] if r['id'] == 'C00'][0]
L = np.array(row['locationUeCm']); AX = np.stack([row['xAxisUe'], row['yAxisUe'], row['zAxisUe']], 0); s = row['scale']
cands = {}
for nm, f in (('yxz', lambda v: v[:, [1, 0, 2]]), ('xyz', lambda v: v), ('x-yz', lambda v: v * [1, -1, 1])):
    loc = f(VR) * s; W = (L + loc @ AX) / 100.0; cands[nm] = W
blend = bpy.data.objects['belt_C00']; dg = bpy.context.evaluated_depsgraph_get(); me = blend.evaluated_get(dg).to_mesh(); M = np.array(blend.matrix_world); BV = np.array([v.co[:] for v in me.vertices]); BW = (np.c_[BV, np.ones(len(BV))] @ M.T)[:, :3]; BW[:, 1] *= -1
best = None
for nm, W in cands.items():
    dd = np.sqrt(((W[:, None, :] - BW[None, ::7, :]) ** 2).sum(2)).min(0).max(); print('mapping', nm, 'max nearest-vertex gap m', round(float(dd), 3), flush=True)
    if best is None or dd < best[1]: best = (nm, dd)
W = cands[best[0]]
np.savez_compressed(os.path.join(OUT, 'c00.npz'), W=W, T=T, raw=VR, mapping=np.array(best[0]))
# build our C00 and hide the blend one
blend.hide_render = True; blend.hide_viewport = True
mm = bpy.data.meshes.new('C00'); mm.from_pydata([B(v) for v in W], [], [tuple(map(int, t)) for t in T]); mm.update(); ob = bpy.data.objects.new('C00', mm); SC.collection.objects.link(ob); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
cam = json.load(open(CAMJ, encoding='utf-8-sig'))['cameras']['approach-far']; E = np.array(cam['eye']); FW, RT, UP = [np.array(x, float) for x in cam['basis']]; FPX = 640 / math.tan(math.radians(cam['fov'] / 2))
X0, Y0, X1, Y1 = 280, 30, 475, 200; HIT = np.full((Y1 - Y0, X1 - X0), -1, np.int32); NAME = np.full((Y1 - Y0, X1 - X0), '', dtype=object); PT = np.zeros((Y1 - Y0, X1 - X0, 3)); DEP = np.zeros((Y1 - Y0, X1 - X0))
for y in range(Y0, Y1):
    for x in range(X0, X1):
        dr = FW + RT * ((x + 0.5 - 640) / FPX) - UP * ((y + 0.5 - 360) / FPX); dr = dr / np.linalg.norm(dr)
        h = SC.ray_cast(dg, Vector(B(E)), Vector(B(dr)), distance=20000.0)
        if h[0]:
            NAME[y - Y0, x - X0] = h[4].name; p = np.array(B(h[1])); PT[y - Y0, x - X0] = p; DEP[y - Y0, x - X0] = (p - E) @ dr
            if h[4].name == 'C00': HIT[y - Y0, x - X0] = h[3]
np.savez_compressed(os.path.join(OUT, 'idmap.npz'), HIT=HIT, NAME=NAME.astype(str), PT=PT, DEP=DEP, box=np.array([X0, Y0, X1, Y1]))
names, counts = np.unique(NAME.astype(str), return_counts=True)
json.dump({'mapping': best[0], 'gapM': float(best[1]), 'row': {k: row[k] for k in ('locationUeCm', 'xAxisUe', 'yAxisUe', 'zAxisUe', 'scale', 'asset', 'material')}, 'camera': cam, 'window': [X0, Y0, X1, Y1],
           'pixelsByObject': {str(n): int(c) for n, c in zip(names, counts)}, 'c00VisibleFaces': int(len(np.unique(HIT[HIT >= 0]))), 'c00Distance': float(np.linalg.norm(W.mean(0) - E))}, open(os.path.join(OUT, 'survey.json'), 'w'), indent=1)
print('SURVEY_OK', best, {str(n): int(c) for n, c in zip(names, counts)})
