# MAIN681 role visibility (Claude): the after crew module (LOD0 minus body faces 2 / 3 plus w1_window parts, glass left out) built per role, ray cast
# at pixel centres over the window box from the berth-wide camera; counts per role. Usage: run_bl.ps1 -Script r2_roles_bl.py -ScriptArgs "<out json>"
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]; OUTJ = A[0]; sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from m1_common import *; import w1_window as WW
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene; B3 = lambda p: Vector((p[0], -p[1], p[2]))
def add(name, T):
    me = bpy.data.meshes.new(name); me.from_pydata([B3(p) for t in T for p in t], [], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(T))]); me.update(); ob = bpy.data.objects.new(name, me); SC.collection.objects.link(ob); return ob
M0 = source(0); TS0 = s2site(M0.P); keep = np.ones(len(TS0), bool); keep[[2, 3]] = False; add('module', TS0[keep])
WT = WW.triangles(WW.build()); roles = sorted({r for _, _, r in WT if r != 'glass'})
for r in roles: add(r, s2site(np.array([t for t, n, rr in WT if rr == r])))
bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); cm = berth_camera(); f = 640 / math.tan(math.radians(cm['fov'] / 2))
X0, Y0, X1, Y1 = 550, 155, 592, 185; cnt = {}; grid = []
for y in range(Y0, Y1):
    row = []
    for x in range(X0, X1):
        dr = cm['fw'] + cm['rt'] * ((x + 0.5 - 640) / f) - cm['up'] * ((y + 0.5 - 360) / f); dr /= np.linalg.norm(dr); h = SC.ray_cast(dg, B3(cm['eye']), Vector((dr[0], -dr[1], dr[2])), distance=2000.0)
        k = h[4].name if h[0] else ''; row.append(k)
        if k: cnt[k] = cnt.get(k, 0) + 1
    grid.append(row)
json.dump({'box': [X0, Y0, X1, Y1], 'pixelsByRole': cnt, 'grid': grid}, open(OUTJ, 'w'), indent=0); print('ROLES_OK', cnt)
