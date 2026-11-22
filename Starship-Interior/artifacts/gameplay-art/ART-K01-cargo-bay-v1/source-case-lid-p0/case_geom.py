# K-01 cargo hold · one representative supplies_S1_secured case (bay 3, upper level, aisle column, front = engine K 3 / CPU Plan J3, "工程配件"):
# lid lip, pressed seam, corner closure and one inset draw latch. Private display mesh SM_CaseS1_LidLatch_Sample replaces, for THIS case only, the shell
# (cpart_00463, cmat_0002) and the top rim band (cpart_00465, cmat_0000). Prototype-local UE cm (case root), the frame of the RuntimeCargo parts.
#   body shell  : the installed rounded-box profile (corner centres (+-23.32, +-25.32), r 1.68; bottom bevel z 0 / 0.75, top bevel 49.25 / 50) rebuilt,
#                 but stepped in 0.6 cm from z 43.4 up (pressed seam under the lid lip); everything below z 43.4 keeps the installed outline
#   lid lip     : closed rounded ring z 45.0-49.25, outer = the installed outline (+-25 / +-27), 0.45 thick: its lower edge stands 0.5 proud of the
#                 seam floor and wraps the four corners without a break (corner closure); gap to the body 0.05
#   draw latch  : on the +X end face (the face that looks down the aisle at the camera), above the P3 label (z 15-35): a 7 x 6.7 x 0.7 cm pocket
#                 (z 37.5-43.4) open into the seam, dark base plate, metal lever with hinge boss and hook, keeper hung 0.02 under the lip; all inside
#                 x <= 24.95 (flush, outline kept)
# Outline (50 x 54 x 50), stack contact faces (z 0 / 50), straps (x +-14.2..17.7 on +-Y and over the top), label mounts (+-Y z 20.9-29.9, +-X z 15-35),
# dark / tan plates (+-Y) are unchanged. UV0 = installed global rule (-rx - ry, rx - rz + 1), UV1 = dominant-axis metres (SourceProjection rule).
# Usage: python case_geom.py <out dir>
import sys, os, json, math
import numpy as np
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
SLOTS = ['ORIG_cmat_0002', 'ORIG_cmat_0000', 'ORIG_cmat_0001']; SLOT_FBX = ['cmat_0002', 'cmat_0000', 'cmat_0001']; SHELL, METAL, DARK = 0, 1, 2
CX, CY, R0, NSEG = 23.32, 25.32, 1.68, 6
V, F, MAT, VN = [], [], [], []                      # F: triangles; VN: per corner normals (3 x 3) or None
key = {}
def vid(p):
    k = tuple(np.round(p, 6))
    if k not in key: key[k] = len(V); V.append(np.array(p, float))
    return key[k]
def poly(pts, m, apex=0, normals=None):
    """planar polygon (may hold collinear points on an edge): fan from pts[apex], skipping nothing; normals = per point (smooth) or None"""
    ids = [vid(p) for p in pts]; n = len(ids); order = [ids[(apex + i) % n] for i in range(n)]
    nn = None if normals is None else [normals[(apex + i) % n] for i in range(n)]
    for i in range(1, n - 1):
        F.append([order[0], order[i], order[i + 1]]); MAT.append(m); VN.append(None if nn is None else [nn[0], nn[i], nn[i + 1]])
def ring(d):
    """perimeter at inset d, CCW seen from +Z, starting at the +X side's -Y end; returns points (x, y) and outward normals, and the index of the +X side"""
    # +X side first, split at y -3.5 / +3.5 on EVERY ring (the latch column), so all bands share those vertices: segments 0, 1, 2 = +X left / mid / right
    P = [np.array([CX + R0 - d, -CY]), np.array([CX + R0 - d, -3.5]), np.array([CX + R0 - d, 3.5])]; N = [np.array([1.0, 0.0])] * 3
    for cx, cy, a0 in ((CX, CY, 0.0), (-CX, CY, 90.0), (-CX, -CY, 180.0), (CX, -CY, 270.0)):
        for k in range(NSEG + 1):
            if a0 == 270.0 and k == NSEG: continue                                   # = P[0]
            a = math.radians(a0 + 90.0 * k / NSEG); n = np.array([math.cos(a), math.sin(a)]); P.append(np.array([cx, cy]) + n * (R0 - d)); N.append(n)
    return P, N
def P3(xy, z): return np.array([xy[0], xy[1], z])
def loft(r0, r1, m, smooth, skip_xside=False):
    (z0, d0), (z1, d1) = r0, r1; A, NA = ring(d0); B, NB = ring(d1); n = len(A)
    for i in range(n):
        j = (i + 1) % n
        if skip_xside and i in skip_xside: continue
        q = [P3(A[i], z0), P3(A[j], z0), P3(B[j], z1), P3(B[i], z1)]
        if smooth: nrm = [np.r_[NA[i], 0], np.r_[NA[j], 0], np.r_[NB[j], 0], np.r_[NB[i], 0]]
        else: nrm = None
        poly(q, m, 0, nrm)
def cap(z, d, m, up):
    A, _ = ring(d); c = np.array([0.0, 0.0, z]); pts = [P3(a, z) for a in A]
    if not up: pts = pts[::-1]
    ids = [vid(p) for p in pts]; ic = vid(c)
    for i in range(len(ids)): F.append([ic, ids[i], ids[(i + 1) % len(ids)]]); MAT.append(m); VN.append(None)
# ---------------- body shell
ZS, GD = 43.4, 0.6                                   # pressed seam: from z 43.4 up the body steps in 0.6 (attempt 1: 44.2 / 0.5 read as ~1 px)
SH = [(0.0, 1.0), (0.75, 0.7), (4.25, 0.0), (ZS, 0.0), (ZS, GD), (49.25, GD), (49.25, 0.7), (50.0, 1.0)]
cap(0.0, 1.0, SHELL, up=False)
for a, b in zip(SH[:-1], SH[1:]):
    vertical = abs(a[1] - b[1]) < 1e-9 and abs(a[0] - b[0]) > 1e-9
    xs = {((4.25, 0.0), (ZS, 0.0)): (0, 1, 2), ((ZS, 0.0), (ZS, GD)): (1,)}.get((a, b))
    loft(a, b, SHELL, smooth=vertical, skip_xside=xs)
cap(50.0, 1.0, SHELL, up=True)
# +X side of the main band (z 4.25..ZS) with the latch pocket (y -3.5..3.5, z 37.5..ZS, floor x 24.3), and the open middle of the seam shelf.
# Polygons carry the collinear split points on their edges (fan apex chosen off those edges), so every shared edge has the same vertices.
X0, YS, PY, PZ0, PZ1, PF = 25.0, CY, 3.5, 37.5, ZS, 24.3; SW = 25.0 - GD
def xpt(x, y, z): return np.array([x, y, z])
def wpoly(pts, m, want, apex=0):
    n = np.cross(pts[1] - pts[0], pts[2] - pts[0])
    if n @ np.array(want, float) < 0: pts = pts[::-1]; apex = len(pts) - 1 - apex
    poly(pts, m, apex)
wpoly([xpt(X0, -YS, 4.25), xpt(X0, -PY, 4.25), xpt(X0, -PY, PZ0), xpt(X0, -PY, PZ1), xpt(X0, -YS, PZ1)], SHELL, (1, 0, 0), 0)      # +X left
wpoly([xpt(X0, PY, 4.25), xpt(X0, YS, 4.25), xpt(X0, YS, PZ1), xpt(X0, PY, PZ1), xpt(X0, PY, PZ0)], SHELL, (1, 0, 0), 1)            # +X right
wpoly([xpt(X0, -PY, 4.25), xpt(X0, PY, 4.25), xpt(X0, PY, PZ0), xpt(X0, -PY, PZ0)], SHELL, (1, 0, 0))                               # +X middle below the pocket
wpoly([xpt(X0, -PY, PZ0), xpt(X0, PY, PZ0), xpt(PF, PY, PZ0), xpt(PF, -PY, PZ0)], SHELL, (0, 0, 1))                                 # pocket bottom
wpoly([xpt(PF, -PY, PZ0), xpt(PF, PY, PZ0), xpt(PF, PY, PZ1), xpt(PF, -PY, PZ1)], SHELL, (1, 0, 0))                                 # pocket floor
wpoly([xpt(X0, -PY, PZ0), xpt(PF, -PY, PZ0), xpt(PF, -PY, PZ1), xpt(SW, -PY, PZ1), xpt(X0, -PY, PZ1)], SHELL, (0, 1, 0), 1)      # pocket wall y -3.5
wpoly([xpt(PF, PY, PZ0), xpt(X0, PY, PZ0), xpt(X0, PY, PZ1), xpt(SW, PY, PZ1), xpt(PF, PY, PZ1)], SHELL, (0, -1, 0), 0)          # pocket wall y +3.5
wpoly([xpt(PF, -PY, PZ1), xpt(PF, PY, PZ1), xpt(SW, PY, PZ1), xpt(SW, -PY, PZ1)], SHELL, (0, 0, -1))                            # step pocket floor -> seam floor (material above: faces down)
nshell = len(F)
# ---------------- lid lip (closed ring)
LIP = [(45.0, 0.45), (45.0, 0.0), (49.25, 0.0), (49.25, 0.45)]
for a, b in zip(LIP, LIP[1:] + LIP[:1]):
    vertical = abs(a[1] - b[1]) < 1e-9 and abs(a[0] - b[0]) > 1e-9
    loft(a, b, METAL, smooth=False)
nlip = len(F)
# ---------------- latch: union of boxes on a cell grid (closed solids, no merging -> no T-junctions)
def boxes_solid(boxes):
    xs = sorted({v for b in boxes for v in b[0]}); ys = sorted({v for b in boxes for v in b[1]}); zs = sorted({v for b in boxes for v in b[2]})
    G = [np.array(xs), np.array(ys), np.array(zs)]; Nn = [len(g) - 1 for g in G]; mid = [(g[1:] + g[:-1]) / 2 for g in G]
    L = -np.ones(Nn, int)
    for (x0, x1), (y0, y1), (z0, z1), m in boxes: L[np.ix_((mid[0] > x0) & (mid[0] < x1), (mid[1] > y0) & (mid[1] < y1), (mid[2] > z0) & (mid[2] < z1))] = m
    for ax in range(3):
        u, v = [a for a in range(3) if a != ax]
        for s in range(Nn[ax] + 1):
            for sign in (1, -1):
                ins = s - 1 if sign > 0 else s; oth = s if sign > 0 else s - 1
                if ins < 0 or ins >= Nn[ax]: continue
                Aa = np.take(L, ins, axis=ax); Bb = np.take(L, oth, axis=ax) if 0 <= oth < Nn[ax] else -np.ones_like(Aa)
                for a0, b0 in np.argwhere((Aa >= 0) & (Bb < 0)):
                    Q = []
                    for ua, vb in ((a0, b0), (a0 + 1, b0), (a0 + 1, b0 + 1), (a0, b0 + 1)):
                        q = [0.0] * 3; q[ax] = G[ax][s]; q[u] = G[u][ua]; q[v] = G[v][vb]; Q.append(np.array(q))
                    nq = np.cross(Q[1] - Q[0], Q[2] - Q[0])
                    if nq[ax] * sign < 0: Q = Q[::-1]
                    poly(Q, int(Aa[a0, b0]))
boxes_solid([((24.32, 24.6), (-3.0, 3.0), (37.8, 40.6), DARK),                    # base plate (0.02 off the pocket floor)
             ((24.62, 24.9), (-2.6, 2.6), (38.6, 39.3), DARK),                       # hinge boss
             ((24.62, 24.95), (-2.2, 2.2), (39.3, 42.8), METAL),                    # lever
             ((24.62, 24.95), (-1.4, 1.4), (42.8, 44.45), METAL)])                  # hook, up into the seam
boxes_solid([((24.6, 24.95), (-2.4, 2.4), (44.5, 44.98), METAL)])                   # keeper hung 0.02 under the lip
V = np.array(V); F = np.array(F); MAT = np.array(MAT)
# normals: smooth where given, else flat
NC = np.zeros((len(F), 3, 3))
for i, t in enumerate(F):
    if VN[i] is not None: NC[i] = np.array(VN[i])
    else: n = np.cross(V[t[1]] - V[t[0]], V[t[2]] - V[t[0]]); NC[i] = n / np.linalg.norm(n)
# orientation: flat normal vs smooth normal must agree; and the shell / lip must be outward (signed volume > 0)
for i, t in enumerate(F):
    n = np.cross(V[t[1]] - V[t[0]], V[t[2]] - V[t[0]])
    if VN[i] is not None and n @ NC[i].mean(0) < 0: F[i] = t[[0, 2, 1]]
vol = lambda T: sum(np.dot(V[a], np.cross(V[b], V[c])) for a, b, c in T) / 6
r = np.array([[p[0], -p[1], p[2]] for p in V]) / 100.0
UV0 = np.stack([np.c_[-r[t, 0] - r[t, 1], r[t, 0] - r[t, 2] + 1] for t in F]); UV1 = []
for i, t in enumerate(F):
    rn = NC[i].mean(0) * [1, -1, 1]; ax = int(np.argmax(np.abs(rn))); rt = r[t]
    UV1.append({0: np.c_[-rt[:, 1], rt[:, 2]], 1: np.c_[rt[:, 0], rt[:, 2]], 2: np.c_[-rt[:, 1], rt[:, 0]]}[ax])
UV1 = np.stack(UV1)
np.savez(os.path.join(OUT, 'SM_CaseS1_LidLatch_Sample.npz'), V=V, F=F, MAT=MAT, N=NC, UV0=UV0, UV1=UV1, SLOTS=np.array(SLOT_FBX))
ROOT = np.array([-553.75, -193.25, 101.5])                                          # CPU Plan J3 (B3 upper, aisle column, front) in UE cm
np.savez(os.path.join(OUT, 'scene-candidate.npz'), V=V + ROOT, F=F, MAT=MAT, UV0=UV0, UV1=UV1, N=NC, NAMES=np.array(SLOTS), HIDE=np.array(['B3_J3_cpart_00463', 'B3_J3_cpart_00465']))
rep = {'triangles': int(len(F)), 'shellTris': nshell, 'lipTris': nlip - nshell, 'latchTris': int(len(F) - nlip), 'vertices': int(len(V)), 'bounds': [V.min(0).round(4).tolist(), V.max(0).round(4).tolist()],
       'volumes': {'shell': round(vol(F[:nshell]), 1), 'lip': round(vol(F[nshell:nlip]), 2), 'latch': round(vol(F[nlip:]), 3)}, 'root': ROOT.tolist()}
json.dump(rep, open(os.path.join(OUT, 'geom-report.json'), 'w'), indent=1); print('CASE_GEOM', rep)
