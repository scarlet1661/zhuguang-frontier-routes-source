# MAIN675 rock section lines (Claude): MineMouth.blend read only; north wall and floor rock cut by the plane x = X (site m), segments as (y, z).
# X is offset 1.3 cm from -171 so grid vertices that lie exactly on x = -171 do not drop edges. Usage: run_bl.ps1 -Blend MineMouth.blend -Script e1_rocksec_bl.py -ScriptArgs "<out json>|<x>"
import bpy, sys, json
import numpy as np
A = sys.argv[sys.argv.index('--') + 1:]; OUTJ, X = A[0], float(A[1]); B = lambda v: (float(v[0]), -float(v[1]), float(v[2])); dg = bpy.context.evaluated_depsgraph_get(); sec = {}
for nm in ('North wall - quarry to mouth', 'foundation574/rock00'):
    ob = bpy.data.objects[nm]; m = ob.evaluated_get(dg).to_mesh(); M = ob.matrix_world; W_ = np.array([B(M @ v.co) for v in m.vertices]); segs = []
    for p in m.polygons:
        vv = W_[list(p.vertices)]; d = vv[:, 0] - X; pts = [vv[i] + (vv[(i + 1) % len(vv)] - vv[i]) * (d[i] / (d[i] - d[(i + 1) % len(vv)])) for i in range(len(vv)) if d[i] * d[(i + 1) % len(vv)] < 0]
        if len(pts) == 2 and any(80 < q[1] < 140 and -12 < q[2] < 20 for q in pts): segs.append([[float(q[1]), float(q[2])] for q in pts])
    ob.evaluated_get(dg).to_mesh_clear(); sec[nm] = segs
json.dump(sec, open(OUTJ, 'w')); print('ROCKSEC_OK', {k: len(v) for k, v in sec.items()})
