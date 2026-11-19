# MAIN659: dump the installed-scene triangles (site metres) of the engineering MineMouth.blend (read only) -> npz, skipping cameras, far asteroids
# (belt_*) and the two objects replaced by their installed FBX (mother rock = rim 619, north wall = MAIN622); those two are added from FBX in a1b.
import bpy, sys
import numpy as np
OUT = sys.argv[sys.argv.index('--') + 1:][0]; dg = bpy.context.evaluated_depsgraph_get(); T, N = [], []
for o in bpy.data.objects:
    if o.type != 'MESH' or o.name.startswith('belt_') or o.name in ('foundation574/rock00', 'North wall - quarry to mouth'): continue
    ev = o.evaluated_get(dg); me = ev.to_mesh(); me.calc_loop_triangles(); M = np.array(o.matrix_world); V = np.array([v.co[:] for v in me.vertices])
    W = (np.c_[V, np.ones(len(V))] @ M.T)[:, :3]; W[:, 1] *= -1; tri = np.array([t.vertices[:] for t in me.loop_triangles]); T.append(W[tri]); N += [o.name] * len(tri); ev.to_mesh_clear()
np.savez_compressed(OUT, tris=np.concatenate(T), names=np.array(N)); print('DUMPED', len(N))
