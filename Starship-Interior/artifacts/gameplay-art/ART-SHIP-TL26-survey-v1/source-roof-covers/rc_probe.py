# TL26 roof covers study: what is there now. The roof_unit_drive / roof_unit_aft pieces (+ lids) of SM_TL26_Hull_Crew: faces, bounds, corners; the hull crown facets
# under them (shell triangles with y within 60 of the axis and z above the axis, x in the drive section); anything else within 150 cm of the two units.
import sys, os, json, math
import numpy as np
sys.dont_write_bytecode = True
D = np.load(sys.argv[1]); n = D['n']; off = np.r_[0, np.cumsum(n)]; pts = D['pts']; part = D['part'].astype(str); piece = D['piece'].astype(str); zone = D['zone'].astype(str)
HC = 'SM_TL26_Hull_Crew'; YC, ZC = -270.0, 85.0
for nm in ('roof_unit_drive', 'roof_unit_drive_lid', 'roof_unit_aft', 'roof_unit_aft_lid'):
    I = np.flatnonzero((part == HC) & (piece == nm)); V = np.concatenate([pts[off[i]:off[i + 1]] for i in I])
    print('\n%s faces %d zone %s bounds x %.1f..%.1f y %.1f..%.1f z %.1f..%.1f' % (nm, len(I), ','.join(sorted(set(zone[I]))), *[v for ax in range(3) for v in (V[:, ax].min(), V[:, ax].max())]))
    for i in I:
        F = pts[off[i]:off[i + 1]]; N = sum(np.cross(F[k], F[(k + 1) % len(F)]) for k in range(len(F))); a = np.linalg.norm(N) / 2; N = N / (2 * a)
        print('   n (%.2f %.2f %.2f) ' % tuple(N) + ' '.join('(%.1f,%.1f,%.1f)' % tuple(p) for p in F))
# hull crown facets under the units
sh = np.flatnonzero((part == HC) & (piece == 'shell'))
for xc, hx in ((-520.0, 55.0), (-820.0, 45.0)):
    print('\ncrown facets near x %.0f:' % xc)
    for i in sh:
        F = pts[off[i]:off[i + 1]]
        if F[:, 0].max() >= xc - hx - 80 and F[:, 0].min() <= xc + hx + 80 and F[:, 2].min() > ZC + 100 and np.abs(F[:, 1] - YC).min() < 70:
            print('   face %d verts %d ' % (i, len(F)) + ' '.join('(%.1f,%.1f,%.1f)' % tuple(p) for p in F))
# neighbours within 150 cm of the unit boxes (bbox test), other than the shell
for xc, hx in ((-520.0, 55.0), (-820.0, 45.0)):
    lo = np.array([xc - hx - 150, YC - 44 - 150, ZC + 100]); hi = np.array([xc + hx + 150, YC + 44 + 150, 400.0]); near = set()
    for i in range(len(n)):
        if piece[i] == 'shell' and part[i] == HC: continue
        F = pts[off[i]:off[i + 1]]
        if (F.max(0) >= lo).all() and (F.min(0) <= hi).all(): near.add(part[i] + '/' + piece[i])
    print('\nnear x %.0f:' % xc, sorted(near))
# hull radius at a few x from the crown facets: max z of shell vertices with |y - YC| < 1 per x station
V = np.concatenate([pts[off[i]:off[i + 1]] for i in sh]); m = (np.abs(V[:, 1] - YC) < 1.0) & (V[:, 2] > ZC + 100)
xs = sorted(set(np.round(V[m][:, 0], 1))); print('\ncrown vertices (x, z):', [(x, float(np.round(V[m][np.round(V[m][:, 0], 1) == x][:, 2].max(), 2))) for x in xs if x < 0])
