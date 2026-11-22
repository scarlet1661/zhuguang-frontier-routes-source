# K-01 cargo hold · representative supplies_S1_secured case (B3 / P03 upper, aisle column, front = engine K 3 / CPU Plan J3, 工程配件):
# +X end face (the face that looks down the aisle) pressed in as a shallow panel between two impact guards. Private display mesh SM_CaseS1_EndPanel_Sample
# replaces, for THIS case only, the shell cpart_00463 (cmat_0002). Prototype-local UE cm (case root). Everything except the +X face band is the installed
# rounded-box shell profile rebuilt exactly (corner centres (+-23.32, +-25.32), r 1.68; rings z 0 / 0.75 / 4.25 / 45.75 / 49.25 / 50).
#   guards      : the +X face keeps the installed plane x = 25 for |y| >= GY (the two vertical impact guards, which run into the rounded corners) and for
#                 the bottom / top ledges z 4.25..6 and 44..45.75 (under the installed rim bands cpart_00464 / 00465, unchanged)
#   panel       : pressed DEPTH cm, framed by 45 deg fold shoulders (mitred corners) from the guard plane into the floor; the lower shoulder faces up
#                 (catches the ceiling light), the shoulder on the -Y guard faces +Y (towards the aisle camera)
#   label land  : the P3 label (30 x 20, centre (25.1, 0, 25), mounted 0.1 proud of x 25) keeps its plane: a land at x 25, 1 cm larger than the label
#                 on every side, with the same 45 deg shoulders down to the floor, so the label is not floating and has a flat margin
# Outline 50 x 54 x 50, stack faces (z 0 / 50), straps (on +-Y and the top), rim bands, +-Y plates and label mounts are untouched.
# UV0 = installed global rule (-rx - ry, rx - rz + 1), UV1 = dominant-axis metres (SourceProjection rule). Smooth normals on the rounded walls only.
# Usage: python face_geom.py <out dir> [depth] [guard y]
import sys, os, json, math
import numpy as np
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
DEPTH = float(sys.argv[2]) if len(sys.argv) > 2 else 1.2; GY = float(sys.argv[3]) if len(sys.argv) > 3 else 21.3
SHELL = 0; SLOTS = ['ORIG_cmat_0002']; SLOT_FBX = ['cmat_0002']
CX, CY, R0, NSEG = 23.32, 25.32, 1.68, 6
V, F, MAT, VN = [], [], [], []; key = {}
def vid(p):
    k = tuple(np.round(p, 6))
    if k not in key: key[k] = len(V); V.append(np.array(p, float))
    return key[k]
def poly(pts, m, apex=0, normals=None):
    ids = [vid(p) for p in pts]; n = len(ids); order = [ids[(apex + i) % n] for i in range(n)]
    nn = None if normals is None else [normals[(apex + i) % n] for i in range(n)]
    for i in range(1, n - 1):
        F.append([order[0], order[i], order[i + 1]]); MAT.append(m); VN.append(None if nn is None else [nn[0], nn[i], nn[i + 1]])
def ring(d):
    # +X side first, split at y -GY / +GY on every ring: segments 0, 1, 2 = +X left guard / middle / right guard
    P = [np.array([CX + R0 - d, -CY]), np.array([CX + R0 - d, -GY]), np.array([CX + R0 - d, GY])]; N = [np.array([1.0, 0.0])] * 3
    for cx, cy, a0 in ((CX, CY, 0.0), (-CX, CY, 90.0), (-CX, -CY, 180.0), (CX, -CY, 270.0)):
        for k in range(NSEG + 1):
            if a0 == 270.0 and k == NSEG: continue
            a = math.radians(a0 + 90.0 * k / NSEG); n = np.array([math.cos(a), math.sin(a)]); P.append(np.array([cx, cy]) + n * (R0 - d)); N.append(n)
    return P, N
def P3(xy, z): return np.array([xy[0], xy[1], z])
def loft(r0, r1, m, smooth, skip=()):
    (z0, d0), (z1, d1) = r0, r1; A, NA = ring(d0); B, NB = ring(d1); n = len(A)
    for i in range(n):
        if i in skip: continue
        j = (i + 1) % n; q = [P3(A[i], z0), P3(A[j], z0), P3(B[j], z1), P3(B[i], z1)]
        poly(q, m, 0, [np.r_[NA[i], 0], np.r_[NA[j], 0], np.r_[NB[j], 0], np.r_[NB[i], 0]] if smooth else None)
def cap(z, d, m, up):
    A, _ = ring(d); pts = [P3(a, z) for a in A]
    if not up: pts = pts[::-1]
    ids = [vid(p) for p in pts]; ic = vid(np.array([0.0, 0.0, z]))
    for i in range(len(ids)): F.append([ic, ids[i], ids[(i + 1) % len(ids)]]); MAT.append(m); VN.append(None)
def wpoly(pts, want, apex=0):
    pts = [np.array(p, float) for p in pts]; n = np.cross(pts[1] - pts[0], pts[2] - pts[0])
    if n @ np.array(want, float) < 0: pts = pts[::-1]; apex = len(pts) - 1 - apex
    poly(pts, SHELL, apex)
SH = [(0.0, 1.0), (0.75, 0.7), (4.25, 0.0), (45.75, 0.0), (49.25, 0.7), (50.0, 1.0)]
cap(0.0, 1.0, SHELL, up=False)
for a, b in zip(SH[:-1], SH[1:]):
    vertical = abs(a[1] - b[1]) < 1e-9
    loft(a, b, SHELL, smooth=vertical, skip=(0, 1, 2) if (a, b) == ((4.25, 0.0), (45.75, 0.0)) else ())
cap(50.0, 1.0, SHELL, up=True)
# ---------------- +X face relief, in (y, z) with x per level
X0 = 25.0; XF = X0 - DEPTH; C = DEPTH                       # 45 deg shoulder: run = depth
ZB, ZT = 6.0, 44.0                                          # recess frame (outer edge, at the guard plane)
LY, LZ0, LZ1 = 16.0, 14.0, 36.0                             # label land top face (label 30 x 20 + 1 cm margin)
o = [(-GY, ZB), (GY, ZB), (GY, ZT), (-GY, ZT)]              # outer frame at X0
fo = [(-GY + C, ZB + C), (GY - C, ZB + C), (GY - C, ZT - C), (-GY + C, ZT - C)]     # floor outer edge at XF
lo = [(-LY - C, LZ0 - C), (LY + C, LZ0 - C), (LY + C, LZ1 + C), (-LY - C, LZ1 + C)]  # land foot at XF
la = [(-LY, LZ0), (LY, LZ0), (LY, LZ1), (-LY, LZ1)]          # land top at X0
def p(x, yz): return (x, yz[0], yz[1])
# guards and ledges at x = X0 (their inner edges carry the frame corners -> no T-junctions with the outer shoulders)
wpoly([(X0, -CY, 4.25), (X0, -GY, 4.25), (X0, -GY, ZB), (X0, -GY, ZT), (X0, -GY, 45.75), (X0, -CY, 45.75)], (1, 0, 0), 0)
wpoly([(X0, GY, 4.25), (X0, CY, 4.25), (X0, CY, 45.75), (X0, GY, 45.75), (X0, GY, ZT), (X0, GY, ZB)], (1, 0, 0), 1)
wpoly([(X0, -GY, 4.25), (X0, GY, 4.25), (X0, GY, ZB), (X0, -GY, ZB)], (1, 0, 0))
wpoly([(X0, -GY, ZT), (X0, GY, ZT), (X0, GY, 45.75), (X0, -GY, 45.75)], (1, 0, 0))
# outer shoulders (mitred): bottom faces up, top faces down, left (-Y guard) faces +Y, right faces -Y
wpoly([p(X0, o[0]), p(X0, o[1]), p(XF, fo[1]), p(XF, (lo[1][0], fo[1][1])), p(XF, (lo[0][0], fo[0][1])), p(XF, fo[0])], (1, 0, 1), 0)
wpoly([p(X0, o[3]), p(XF, fo[3]), p(XF, (lo[3][0], fo[3][1])), p(XF, (lo[2][0], fo[2][1])), p(XF, fo[2]), p(X0, o[2])], (1, 0, -1), 0)
wpoly([p(X0, o[0]), p(XF, fo[0]), p(XF, fo[3]), p(X0, o[3])], (1, 1, 0))
wpoly([p(X0, o[1]), p(X0, o[2]), p(XF, fo[2]), p(XF, fo[1])], (1, -1, 0))
# floor ring (x = XF): left / right strips run full height, bottom / top strips between them
yl, yr = fo[0][0], lo[0][0]
wpoly([(XF, yl, fo[0][1]), (XF, yr, fo[0][1]), (XF, yr, lo[0][1]), (XF, yr, lo[3][1]), (XF, yr, fo[3][1]), (XF, yl, fo[3][1])], (1, 0, 0), 0)
wpoly([(XF, -yr, fo[1][1]), (XF, -yl, fo[1][1]), (XF, -yl, fo[2][1]), (XF, -yr, fo[2][1]), (XF, -yr, lo[2][1]), (XF, -yr, lo[1][1])], (1, 0, 0), 1)
wpoly([(XF, yr, fo[0][1]), (XF, -yr, fo[0][1]), (XF, -yr, lo[0][1]), (XF, yr, lo[0][1])], (1, 0, 0))
wpoly([(XF, yr, lo[3][1]), (XF, -yr, lo[3][1]), (XF, -yr, fo[3][1]), (XF, yr, fo[3][1])], (1, 0, 0))
# land shoulders (mitred) and land top
wpoly([p(XF, lo[0]), p(XF, lo[1]), p(X0, la[1]), p(X0, la[0])], (1, 0, -1))
wpoly([p(XF, lo[3]), p(X0, la[3]), p(X0, la[2]), p(XF, lo[2])], (1, 0, 1))
wpoly([p(XF, lo[0]), p(X0, la[0]), p(X0, la[3]), p(XF, lo[3])], (1, -1, 0))
wpoly([p(XF, lo[1]), p(XF, lo[2]), p(X0, la[2]), p(X0, la[1])], (1, 1, 0))
wpoly([p(X0, la[0]), p(X0, la[1]), p(X0, la[2]), p(X0, la[3])], (1, 0, 0))
V = np.array(V); F = np.array(F); MAT = np.array(MAT)
NC = np.zeros((len(F), 3, 3))
for i, t in enumerate(F):
    n = np.cross(V[t[1]] - V[t[0]], V[t[2]] - V[t[0]]); n = n / np.linalg.norm(n)
    if VN[i] is not None:
        NC[i] = np.array(VN[i])
        if n @ NC[i].mean(0) < 0: F[i] = t[[0, 2, 1]]
    else: NC[i] = n
vol = sum(np.dot(V[a], np.cross(V[b], V[c])) for a, b, c in F) / 6
r = np.array([[q[0], -q[1], q[2]] for q in V]) / 100.0
UV0 = np.stack([np.c_[-r[t, 0] - r[t, 1], r[t, 0] - r[t, 2] + 1] for t in F]); UV1 = []
for i, t in enumerate(F):
    rn = NC[i].mean(0) * [1, -1, 1]; ax = int(np.argmax(np.abs(rn))); rt = r[t]
    UV1.append({0: np.c_[-rt[:, 1], rt[:, 2]], 1: np.c_[rt[:, 0], rt[:, 2]], 2: np.c_[-rt[:, 1], rt[:, 0]]}[ax])
UV1 = np.stack(UV1)
np.savez(os.path.join(OUT, 'SM_CaseS1_EndPanel_Sample.npz'), V=V, F=F, MAT=MAT, N=NC, UV0=UV0, UV1=UV1, SLOTS=np.array(SLOT_FBX))
ROOT = np.array([-553.75, -193.25, 101.5])
np.savez(os.path.join(OUT, 'scene-candidate.npz'), V=V + ROOT, F=F, MAT=MAT, UV0=UV0, UV1=UV1, N=NC, NAMES=np.array(SLOTS), HIDE=np.array(['B3_J3_cpart_00463']))
rep = {'params': {'depth': DEPTH, 'guardInnerY': GY, 'recessZ': [ZB, ZT], 'labelLand': {'y': [-LY, LY], 'z': [LZ0, LZ1]}, 'shoulderDeg': 45}, 'triangles': int(len(F)), 'vertices': int(len(V)),
       'bounds': [V.min(0).round(4).tolist(), V.max(0).round(4).tolist()], 'volume': round(float(vol), 1), 'root': ROOT.tolist(), 'replaces': 'B3 K3 cpart_00463 (shell, cmat_0002, 336 tris)'}
json.dump(rep, open(os.path.join(OUT, 'geom-report.json'), 'w'), indent=1); print('FACE_GEOM', rep)
