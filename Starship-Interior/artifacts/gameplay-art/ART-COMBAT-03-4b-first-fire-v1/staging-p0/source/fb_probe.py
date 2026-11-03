# ART-COMBAT-03 (Claude): read-only probe of the frozen ART-COMBAT-01 P1 scene for 4B - where the K-01 hull blocks the T2 dorsal turret.
# For every aim (yaw, elevation) on a grid inside the mechanical limits, both muzzles of the socket-fixed T2 are posed (k01d_design) and the
# line of fire toward a target 2 km out is cast against the K-01 hull (BVH). Also the hull top profile along x and the K-01 extents.
# Writes JSON; saves nothing.
# Usage: blender -b <C01_encounter_preview.blend> --python fb_probe.py -- <C01 source dir> <GP010 source dir> <out json>
import bpy, sys, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--') + 1:]; C01SRC, GP10SRC, OUT = argv[:3]
sys.path.insert(0, C01SRC); sys.path.insert(1, GP10SRC); sys.dont_write_bytecode = True
import c01_common as C
import k01d_design as D
ship = bpy.data.objects['K01_current_import']; dg = bpy.context.evaluated_depsgraph_get(); BVH = BVHTree.FromObject(ship, dg)
B = lambda p: Vector(np.asarray(p, float) * [1, -1, 1])
V = np.array([ship.matrix_world @ v.co for v in ship.data.vertices]) * [1, -1, 1]
rep = {'hullUe': {'min': V.min(0).tolist(), 'max': V.max(0).tolist()}}
prof = []
for x0 in range(-1250, 1101, 50):
    s = V[(V[:, 0] >= x0 - 25) & (V[:, 0] < x0 + 25)]
    if len(s):
        prof.append({'x': x0, 'topZ': float(s[:, 2].max()), 'botZ': float(s[:, 2].min()), 'halfY': float(np.abs(s[:, 1]).max())})
rep['profile'] = prof
O2 = np.array(C.T2_ORIGIN_UE)


def muzzles(yaw, el):
    J = D.stow_joints(0.0, (yaw, el)); W = D.world(J); Rb, tb = W['barrels']
    return {n: (O2 + (Rb @ p + tb) * C.UE, (Rb @ np.array([1.0, 0, 0])) * C.UE) for n, p in D.muzzles().items()}


grid = []
for yaw in list(range(-175, 176, 5)):
    for el in (-5, -4, -3, -2, -1, 0, 1, 2, 3, 5, 8, 12):
        rec = {'yaw': yaw, 'el': el, 'muzzles': {}}
        for n, (p, d) in muzzles(yaw, el).items():
            d = d / np.linalg.norm(d); h = BVH.ray_cast(B(p), B(d), 200000.0)
            rec['muzzles'][n] = {'p': p.tolist(), 'blocked': h[0] is not None, 'hitUe': (np.array(h[0]) * [1, -1, 1]).tolist() if h[0] else None,
                                 'dist': h[3] if h[0] else None}
        rec['blocked'] = any(m['blocked'] for m in rec['muzzles'].values()); grid.append(rec)
rep['grid'] = grid
# for every yaw: the highest elevation at which the hull still blocks (None: clear down to -5)
edge = {}
for yaw in sorted({g['yaw'] for g in grid}):
    b = [g['el'] for g in grid if g['yaw'] == yaw and g['blocked']]; edge[yaw] = max(b) if b else None
rep['blockedUpToEl'] = edge
json.dump(rep, open(OUT, 'w', encoding='utf-8'), indent=1)
print('FB_PROBE_OK', {y: e for y, e in edge.items() if e is not None}, flush=True)
