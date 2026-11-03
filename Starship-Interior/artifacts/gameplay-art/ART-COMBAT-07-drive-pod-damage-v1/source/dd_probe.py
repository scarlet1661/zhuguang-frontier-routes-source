# ART-COMBAT-07 (Claude): measures the port nozzle of the frozen K-01 import around the ART-COMBAT-06 hit (read-only; nothing is saved).
#   fan       ray from astern along +X through the hit -> fan-face x and normal
#   duct      radial rays from the exhaust axis at several depths and clock angles -> duct wall radius; where they stop hitting = nozzle exit
#   surface   +X rays on a 2 cm grid over the decal footprint -> every surface a box decal projected along +X would land on (x, normal)
# Usage: blender -b <frozen C01 blend> --python dd_probe.py -- <out json>
import bpy, sys, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
OUT = sys.argv[sys.argv.index('--') + 1]
B = lambda p: Vector(np.asarray(p, float) * [1, -1, 1]); U = lambda v: (np.array(v, float) * [1, -1, 1])
ship = bpy.data.objects['K01_current_import']; dg = bpy.context.evaluated_depsgraph_get(); ev = ship.evaluated_get(dg); me = ev.to_mesh(); M = ev.matrix_world
me.calc_loop_triangles(); BV = BVHTree.FromPolygons([tuple(M @ v.co) for v in me.vertices], [tuple(t.vertices) for t in me.loop_triangles])
def cast(a, d, maxd=1e5):
    d = np.asarray(d, float); d /= np.linalg.norm(d); h = BV.ray_cast(B(a), B(d), maxd)
    return None if h[0] is None else {'p': U(h[0]).round(3).tolist(), 'n': (U(h[1]) / np.linalg.norm(U(h[1]))).round(4).tolist(), 'd': round(h[3], 3)}
HIT = np.array([-1197.2, -471.8063, 125.9413]); AX = np.array([-1197.2, -470.0, 78.0])
R = {'hitAstern': cast(HIT + [-400, 0, 0], [1, 0, 0]), 'axisAstern': cast(AX + [-400, 0, 0], [1, 0, 0])}
R['duct'] = []
for dx in (-0.5, -2, -5, -10, -15, -20, -25, -30, -35, -40, -45, -50, -55, -60, -70):
    row = {'dx': dx}
    for ang in (0, 30, 60, 90, 180, 270, 330):
        a = math.radians(ang); d = [0.0, math.sin(a) * -1.0, math.cos(a)]               # 0 = up, 90 = outboard (port, -y)
        h = cast(AX + [dx, 0, 0], d, 400.0); row[str(ang)] = None if h is None else round(h['d'], 2)
    R['duct'].append(row)
grid = []
for dy in np.arange(-40, 40.1, 2.0):
    for dz in np.arange(-40, 40.1, 2.0):
        h = cast(HIT + [-300, dy, dz], [1, 0, 0], 600.0)
        if h: grid.append([float(dy), float(dz), h['p'][0], *h['n']])
R['grid'] = grid
xs = np.array([g[2] for g in grid]); R['gridSummary'] = {'n': len(grid), 'xMin': float(xs.min()), 'xMax': float(xs.max()), 'xHist': np.histogram(xs, bins=12)[0].tolist(), 'xEdges': np.histogram(xs, bins=12)[1].round(2).tolist()}
json.dump(R, open(OUT, 'w'), indent=0)
print('DD_PROBE', json.dumps({k: R[k] for k in ('hitAstern', 'axisAstern', 'gridSummary')}), flush=True)
for row in R['duct']: print('DUCT', row, flush=True)
