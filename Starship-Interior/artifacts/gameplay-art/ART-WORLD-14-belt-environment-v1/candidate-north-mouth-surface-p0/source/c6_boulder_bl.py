# MAIN622 backup (Claude): is the small rock belt_mine/019 seated, and how much of the conveyor truss (reuse01) does it hide at the 734 m approach?
# Engineering scene (Transfer622/clear/MineMouth.blend, read-only, not saved), camera approach-near of Rim621/comparison.json. Blender axes = site (x, -y, z).
# Usage: run_bl.ps1 -Blend <MineMouth.blend> -Script c6_boulder_bl.py -ScriptArgs "<comparison.json>|<out json>|<out mask npz>"
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view
A = sys.argv[sys.argv.index('--') + 1:]; CAMJ, OUTJ, OUTM = A[:3]; B = lambda v: (float(v[0]), -float(v[1]), float(v[2])); S = lambda v: (float(v[0]), -float(v[1]), float(v[2]))
SC = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
def world_tris(o):
    e = o.evaluated_get(dg); me = e.to_mesh(); me.calc_loop_triangles(); M = o.matrix_world; V = [M @ v.co for v in me.vertices]; T = [tuple(t.vertices) for t in me.loop_triangles]; e.to_mesh_clear(); return V, T
OBJS = {o.name: o for o in bpy.data.objects if o.type == 'MESH' and not o.hide_render}; TREES = {}; VERTS = {}
for n, o in OBJS.items(): V, T = world_tris(o); TREES[n] = BVHTree.FromPolygons(V, T, epsilon=0.0); VERTS[n] = V
# ---- 1. seating of 019
V19 = np.array([tuple(v) for v in VERTS['019']]); zmin = V19[:, 2].min(); low = V19[V19[:, 2] < zmin + 0.6]
sup = {}
for n, t in TREES.items():
    if n == '019': continue
    gaps = []
    for p in low:
        h = t.ray_cast(Vector(p) + Vector((0, 0, 3.0)), Vector((0, 0, -1)), 30.0)       # from 3 m above each low vertex straight down
        if h[0] is not None: gaps.append(float(p[2] - h[0].z))                              # > 0: vertex above the surface (gap), < 0: below it (embedded)
    if gaps: sup[n] = {'lowVerticesOverIt': len(gaps), 'gapM': {'min': round(min(gaps), 3), 'max': round(max(gaps), 3), 'median': round(float(np.median(gaps)), 3)}}
inside = {}
for n in ('009', '008', 'foundation574/rock00', 'North wall - quarry to mouth', 'pad577/baseN', 'berth'):
    if n not in TREES: continue
    cnt = 0
    for p in V19:
        hits = 0; o = Vector(p); d = Vector((0.31, 0.27, 0.91)).normalized()
        while True:
            h = TREES[n].ray_cast(o, d, 5000.0)
            if h[0] is None: break
            hits += 1; o = h[0] + d * 1e-4
            if hits > 50: break
        cnt += hits % 2
    inside[n] = cnt
# ---- 2. what the 734 m camera sees
c = json.load(open(CAMJ, encoding='utf-8-sig'))['cameras']['approach-near']; fw, rt, up = [Vector(B(x)).normalized() for x in c['basis']]; eye = Vector(B(c['eye'])); f = 640 / math.tan(math.radians(c['fov'] / 2))
def proj(p):
    d = Vector(p) - eye; z = d.dot(fw); return (640 + f * d.dot(rt) / z, 360 - f * d.dot(up) / z)
def box(n):
    q = np.array([proj(v) for v in VERTS[n]]); return q.min(0), q.max(0)
b19, b01 = box('019'), box('reuse01'); x0, y0 = np.floor(np.minimum(b19[0], b01[0])).astype(int) - 4; x1, y1 = np.ceil(np.maximum(b19[1], b01[1])).astype(int) + 4; x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, 1279), min(y1, 719)
names = list(TREES); first = np.full((y1 - y0 + 1, x1 - x0 + 1), -1, np.int16); behind = np.full_like(first, -1)
def cast(o, d, skip=None):
    best = (1e18, None, None)
    for i, n in enumerate(names):
        if n == skip: continue
        h = TREES[n].ray_cast(o, d, 20000.0)
        if h[0] is not None and h[3] < best[0]: best = (h[3], i, h[0])
    return best
for j in range(y1 - y0 + 1):
    for i in range(x1 - x0 + 1):
        u, v = x0 + i + 0.5 - 640, y0 + j + 0.5 - 360; d = (fw * f + rt * u - up * v).normalized(); dist, k, hp = cast(eye, d)
        if k is None: continue
        first[j, i] = k
        if names[k] == '019': d2, k2, _ = cast(eye, d, skip='019'); behind[j, i] = -1 if k2 is None else k2
i19, i01 = names.index('019'), names.index('reuse01')
vis01 = int((first == i01).sum()); hid01 = int(((first == i19) & (behind == i01)).sum()); vis19 = int((first == i19).sum())
np.savez_compressed(OUTM, first=first, behind=behind, origin=np.array([x0, y0]), names=np.array(names))
rec = {'scene': 'Transfer622/clear/MineMouth.blend (read only)', 'camera': {'key': 'approach-near', 'eyeSiteM': c['eye'], 'fov': c['fov']},
       'rock019': {'boundsSiteM': [S(V19.min(0)), S(V19.max(0))], 'lowestZ': round(float(zmin), 3), 'lowVerticesTested': int(len(low)), 'surfacesBelowTheLowVertices': sup, 'verticesInsideOtherSolids': inside},
       'screen': {'window': [int(x0), int(y0), int(x1), int(y1)], 'rock019Box': [round(float(x), 1) for x in list(b19[0]) + list(b19[1])], 'trussBox': [round(float(x), 1) for x in list(b01[0]) + list(b01[1])],
                  'pixelsRock019Visible': vis19, 'pixelsTrussVisible': vis01, 'pixelsTrussHiddenByRock019': hid01, 'shareOfTrussHidden': round(hid01 / max(vis01 + hid01, 1), 3)}}
json.dump(rec, open(OUTJ, 'w', encoding='utf-8', newline='\n'), indent=1); print('C6', json.dumps(rec)[:900])
