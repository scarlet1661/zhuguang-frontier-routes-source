# ART-WORLD-03 P1 terrain r2 (Claude): what a candidate run changed against a reference run (read-only). Per chunk and LOD:
# identical mesh arrays or not; if not, triangle / vertex counts, material slot counts, and the surface difference on a plan raster
# (near 1 m, far 8 m) split into inside / outside the ramp-top fade zone (s in [L + 4, L + 6 + fade], |l| <= 100 m: the fade plus 1 m,
# which also holds the reference run's step strip at L + 5 +- 0.3 m).
# Usage: python w03p1_diff_runs.py <reference work dir> <candidate work dir> <staging-p0> <fade m> <report json>
import sys, os, json, math
import numpy as np
REF, CAN, P0, FADE, REP = sys.argv[1], sys.argv[2], os.path.realpath(sys.argv[3]), float(sys.argv[4]), sys.argv[5]
sys.path.insert(0, os.path.join(P0, 'source')); sys.dont_write_bytecode = True
import w03_kit as K, w03_verify as VF
R = K.DUMP_RAMP; a, b = np.array(R['a']), np.array(R['b']); L = float(np.linalg.norm(b - a)); u = (b - a) / L; nv = np.array([-u[1], u[0]]); out = {}
for lod in (0, 1, 2):
    for fn in sorted(os.listdir(os.path.join(CAN, 'lod%d' % lod, 'mesh'))):
        za, zb = np.load(os.path.join(REF, 'lod%d' % lod, 'mesh', fn)), np.load(os.path.join(CAN, 'lod%d' % lod, 'mesh', fn)); n = fn[:-4]
        same = all(k in zb.files and za[k].shape == zb[k].shape and np.array_equal(za[k], zb[k]) for k in ('V', 'F', 'UV', 'N'))
        ja = json.load(open(os.path.join(REF, 'lod%d' % lod, 'data', 'build.json'), encoding='utf-8')); jb = json.load(open(os.path.join(CAN, 'lod%d' % lod, 'data', 'build.json'), encoding='utf-8'))
        sa = next(x['slots'] for x in ja['units'] if x['unit'] == n); sb = next(x['slots'] for x in jb['units'] if x['unit'] == n)
        slots = lambda z, s: {s[k]: int((z['S'] == k).sum()) for k in range(len(s))}
        row = {'identical': bool(same and np.array_equal(za['S'], zb['S']) and sa == sb), 'geometryIdentical': bool(same), 'triangles': [int(len(za['F'])), int(len(zb['F']))],
               'slots': [slots(za, sa), slots(zb, sb)]}
        if not same:
            near = 'Near' in n; half, cell = (K.NEAR, 1.0) if near else (K.FAR, 8.0); g = 'nearTerrain' if near else 'farTerrain'
            U = lambda z: {n: {'rec': {'unit': n, 'group': g, 'slots': ['t']}, 'V': z['V'], 'F': z['F'], 'S': np.zeros(len(z['F']), int)}}
            Sa, Sb = VF.Surface(U(za), half=half, cell=cell, groups=(g,)), VF.Surface(U(zb), half=half, cell=cell, groups=(g,)); d = np.abs(Sb.z - Sa.z)
            c = (np.arange(Sa.n) + 0.5) * cell - half; X, Y = np.meshgrid(c, c); P = np.c_[X.ravel(), Y.ravel()]; s = (P - a) @ u; l = (P - a) @ nv
            fz = ((s >= L + 4) & (s <= L + 6 + FADE) & (np.abs(l) <= 100)).reshape(X.shape); fin = np.isfinite(d)    # fade + 1 m: run-09's step strip sat at L + 5 +- 0.3 m
            row['surfaceDiffM'] = {'fadeZoneMax': round(float(d[fin & fz].max()), 3) if (fin & fz).any() else None, 'elsewhereMax': round(float(d[fin & ~fz].max()), 3),
                                   'elsewhereP99': round(float(np.percentile(d[fin & ~fz], 99)), 3), 'cellsChangedOver5cm': int((fin & (d > 0.05)).sum())}
        out['%s_LOD%d' % (n, lod)] = row
        print('%-22s LOD%d %s' % (n, lod, json.dumps(row, ensure_ascii=False)[:240]), flush=True)
json.dump({'reference': os.path.basename(os.path.realpath(REF)), 'candidate': os.path.basename(os.path.realpath(CAN)), 'fadeM': FADE, 'meshes': out},
          open(REP, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
