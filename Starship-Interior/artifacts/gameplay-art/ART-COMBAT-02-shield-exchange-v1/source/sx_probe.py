# ART-COMBAT-02 (Claude): read-only probe of the frozen ART-COMBAT-01 P1 scene - hull extents in the UE ship frame, the stern, the starboard
# shoulder, the T2 turret, the installed default orbit camera, and hull occlusion of candidate interceptor positions. Writes JSON; saves nothing.
# Usage: blender -b <C01_encounter_preview.blend> --python sx_probe.py -- <out json> <candidates json>
import bpy, sys, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--') + 1:]; OUT, CAND = argv[:2]
ship = bpy.data.objects['K01_current_import']
dg = bpy.context.evaluated_depsgraph_get()
bvh = BVHTree.FromObject(ship, dg)
V = np.array([ship.matrix_world @ v.co for v in ship.data.vertices])
U = V * [1, -1, 1]                                                       # B -> UE (y negated)
rep = {'hullUe': {'min': U.min(0).tolist(), 'max': U.max(0).tolist(), 'verts': len(U)}}
xmin = U[:, 0].min(); st = U[U[:, 0] < xmin + 60]
rep['sternUe'] = {'x': float(xmin), 'yRange': [float(st[:, 1].min()), float(st[:, 1].max())], 'zRange': [float(st[:, 2].min()), float(st[:, 2].max())],
                  'centre': st.mean(0).tolist()}
sh = []
for x0 in range(-700, 701, 100):                                         # starboard (+Y) outline per station
    s = U[(U[:, 0] > x0 - 50) & (U[:, 0] < x0 + 50)]
    if len(s):
        i = s[:, 1].argmax(); top = s[:, 2].max()
        sh.append({'x': x0, 'maxY': float(s[i, 1]), 'zAtMaxY': float(s[i, 2]), 'topZ': float(top), 'yAtTop': float(s[s[:, 2].argmax(), 1])})
rep['starboard'] = sh
rep['turret'] = {o.name: (np.array(o.matrix_world.translation) * [1, -1, 1]).tolist() for o in bpy.data.objects if o.name.startswith('K01Def_T2_') and o.name.endswith('_S3')}
cams = {o.name: {'locUe': (np.array(o.location) * [1, -1, 1]).tolist(), 'lens': o.data.lens} for o in bpy.data.objects if o.type == 'CAMERA'}
rep['cameras'] = cams
eye = bpy.data.objects['CAM_S1-ext'].location
res = []
for c in json.load(open(CAND, encoding='utf-8')):
    p = Vector(np.array(c['ue']) * [1, -1, 1]); d = p - eye; L = d.length
    hit = bvh.ray_cast(eye, d.normalized(), L)
    res.append({'id': c['id'], 'ue': c['ue'], 'occludedByHull': hit[0] is not None, 'hitUe': (np.array(hit[0]) * [1, -1, 1]).tolist() if hit[0] else None})
rep['occlusion'] = res
rep['collections'] = [c.name for c in bpy.data.collections]
rep['gp007Templates'] = sorted(o.name for o in bpy.data.objects if o.name.startswith('SM_GP007') or (o.name.startswith('GP007') and o.name.endswith('_S1')))
rep['fxMaterials'] = sorted(m.name for m in bpy.data.materials if m.name.startswith('FX_'))
rep['images'] = sorted((i.name, i.filepath) for i in bpy.data.images)
json.dump(rep, open(OUT, 'w', encoding='utf-8'), indent=1)
print('SX_PROBE_OK', flush=True)
