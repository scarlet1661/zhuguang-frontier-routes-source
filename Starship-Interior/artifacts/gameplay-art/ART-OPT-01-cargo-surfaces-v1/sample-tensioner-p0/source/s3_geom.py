# 红隼货舱 · 货箱收紧扣私有样件 (Claude): geometry of ONE supplies_S1_secured case's strapping, prototype-local UE cm (cg_render convention:
# x along the case's 50 cm width, y across the 54 cm depth (+y = the aisle-facing strap face, shell plane y = 27), z up, shell top z = 50).
# Replaces the six strap boxes cpart_00470..00475 (1.2 cm boards) for this one case:
#  * webbing 0.3 cm thick, 3.5 cm wide on the original strap lines (x = +-16), 0.1 cm off the shell, wrapping the two top edges with
#    rounded bends (centre-line radius 0.25 cm) - two loops, bottom ends at z 0 as before;
#  * on the aisle face of the +x loop, a cam buckle (stamped sheet steel, rim slot cmat_0000), body z 20.4-27.6, 4.8 cm wide:
#    back plate 0.15 cm, two side flanges (folded edges) with chamfered profile, a bottom anchor bar, a hinge pin with heads, a lever (扣柄)
#    plate with folded side skirts, a hinge knuckle and an in-turned finger lip, a cam block with three teeth pressing the webbing;
#    webbing path: the standing end comes up from the bottom, wraps the anchor bar and folds back down (sewn return, 3 cm); the running end
#    comes down from the top corner, ramps over the back plate into the channel under the cam, exits below the lever and lies as a flat tail
#    over the sewn return, then drops onto the strap (tail end z 13).
# Everything stays inside the original prototype envelope (strap outer face y 28.5, top 51.4); gaps between stacked layers >= 0.05 cm.
# Output npz: V (n,3) UE cm, F (m,3) outward winding in UE axes, MAT (m) 0 webbing / 1 metal, UV0 / UV1 (m,3,2), PIECE (m) names.
# Usage: python s3_geom.py <out npz>
import sys, json, math
import numpy as np
V, F, MAT, PIECE, UV0, UV1 = [], [], [], [], [], []
def add_face(pts, mat, piece, ctr, uv1=None, uv0=None):
    """convex planar polygon (list of 3d points); flipped so its normal points away from ctr; fan triangulation"""
    P = np.array(pts, float); n = np.cross(P[1] - P[0], P[2] - P[0])
    if np.linalg.norm(n) < 1e-12:
        for k in range(2, len(P) - 1):
            n = np.cross(P[k] - P[0], P[k + 1] - P[0])
            if np.linalg.norm(n) > 1e-12: break
    if n @ (P.mean(0) - np.array(ctr, float)) < 0: P = P[::-1]; uv1 = uv1[::-1] if uv1 is not None else None; uv0 = uv0[::-1] if uv0 is not None else None
    base = len(V); V.extend(P.tolist())
    for k in range(1, len(P) - 1):
        F.append((base, base + k, base + k + 1)); MAT.append(mat); PIECE.append(piece)
        UV1.append([uv1[0], uv1[k], uv1[k + 1]] if uv1 is not None else None); UV0.append([uv0[0], uv0[k], uv0[k + 1]] if uv0 is not None else None)
def boxproj(P, org):
    """UV1 for metal: metres box projection about org on the two axes other than the dominant normal axis"""
    P = np.array(P, float); n = np.cross(P[1] - P[0], P[2] - P[0]); ax = int(np.argmax(np.abs(n))); a, b = [i for i in range(3) if i != ax]
    q = (P - np.array(org)) / 100.0; return [(float(p[a]), float(p[b])) for p in q]
def prism(poly_yz, x0, x1, mat, piece, org):
    """convex polygon in (y, z) extruded along x"""
    Q = np.array(poly_yz, float); c = [0.5 * (x0 + x1), Q[:, 0].mean(), Q[:, 1].mean()]; n = len(Q)
    A = [[x0, y, z] for y, z in Q]; B = [[x1, y, z] for y, z in Q]
    for P in (A, B):
        add_face(P, mat, piece, c, boxproj(P, org), [(0.0, 0.0)] * len(P))
    for k in range(n):
        P = [A[k], A[(k + 1) % n], B[(k + 1) % n], B[k]]; add_face(P, mat, piece, c, boxproj(P, org), [(0, 0), (1, 0), (1, 1), (0, 1)])
def box(x0, x1, y0, y1, z0, z1, mat, piece, org): prism([(y0, z0), (y1, z0), (y1, z1), (y0, z1)], x0, x1, mat, piece, org)
def cyl_x(cy, cz, r, x0, x1, mat, piece, org, n=12):
    prism([(cy + r * math.cos(2 * math.pi * k / n), cz + r * math.sin(2 * math.pi * k / n)) for k in range(n)], x0, x1, mat, piece, org)
def arc(cy, cz, r, a0, a1, n=8):
    return [(cy + r * math.cos(math.radians(a0 + (a1 - a0) * k / n)), cz + r * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]
def sweep(path, x0, x1, t, piece, xc):
    """webbing: rectangle (x0..x1) x (-t/2..t/2) swept along a (y, z) centre-line path; per-vertex normal = averaged path normal; UV1 = (x - xc,
    arc length) in metres, UV0 = (x fraction, arc-length fraction)"""
    Pth = [np.array(p, float) for i, p in enumerate(path) if i == 0 or np.linalg.norm(np.array(p) - np.array(path[i - 1])) > 1e-9]
    Pth = np.array(Pth); seg = np.diff(Pth, axis=0); L = np.linalg.norm(seg, axis=1); T = seg / L[:, None]
    Nn = []
    for i in range(len(Pth)):
        tt = T[min(i, len(T) - 1)] if i in (0, len(Pth) - 1) else (T[i - 1] + T[i]); tt = tt / np.linalg.norm(tt); nrm = np.array([-tt[1], tt[0]])
        if 0 < i < len(Pth) - 1:
            cosh = max(0.3, float(T[i - 1] @ tt)); nrm = nrm / cosh                       # mitre: keep thickness on bends
        Nn.append(nrm)
    s = np.concatenate([[0], np.cumsum(L)]); S = s[-1]
    ring = lambda i, sx, sn: [x0 if sx < 0 else x1, *(Pth[i] + Nn[i] * sn * t / 2)]
    corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    for i in range(len(Pth) - 1):
        ctr = [0.5 * (x0 + x1), *(0.5 * (Pth[i] + Pth[i + 1]))]
        for k in range(4):
            c0, c1 = corners[k], corners[(k + 1) % 4]; P = [ring(i, *c0), ring(i, *c1), ring(i + 1, *c1), ring(i + 1, *c0)]
            uv1 = [((p[0] - xc) / 100.0, ss / 100.0) for p, ss in zip(P, (s[i], s[i], s[i + 1], s[i + 1]))]
            uv0 = [((p[0] - x0) / (x1 - x0), ss / S) for p, ss in zip(P, (s[i], s[i], s[i + 1], s[i + 1]))]
            add_face(P, 0, piece, ctr, uv1, uv0)
    for i, sgn in ((0, -1), (len(Pth) - 1, 1)):
        P = [ring(i, *c) for c in corners]; ctr = [0.5 * (x0 + x1), *(Pth[i] - sgn * (T[0] if i == 0 else T[-1]) * 0.1)]
        add_face(P, 0, piece, ctr, [((p[0] - xc) / 100.0, s[i] / 100.0) for p in P], [(0.0, s[i] / S)] * 4)
    return float(S)
# ---------------- webbing ----------------
t = 0.30; C = 27.25                      # centre-line of the layer on the shell (0.1 gap): y 27.10 .. 27.40
TOPZ = 50.25                             # top run centre-line: z 50.10 .. 50.40
def loop_top(xs):                        # -y side bottom -> top run -> top corner of the +y side, as (y, z) points
    return [(-C, 0.0), (-C, 50.0)] + arc(-27.0, 50.0, 0.25, 180, 90)[1:] + arc(27.0, 50.0, 0.25, 90, 0)[:]
# loop at x = -16: plain, both sides to the bottom
LEN = {}
LEN['webbing loop -x'] = sweep(loop_top(-16) + [(C, 0.0)], -17.75, -14.25, t, 'webbing loop -x', -16.0)
# loop at x = +16: running end into the buckle and tail
# v2 (after the 540p probe: the 4.8 x 7 cm clip read only as a grey dot): larger body 5.4 x 10.2 cm, frame on the existing dark plate slot
# (cmat_0001) and lever / pin / cam on the steel rim slot (cmat_0000) so the lever reads against the frame; the lever is wider than the
# frame and its folded skirts sit outside the flanges; bigger pin heads; longer tail. Parts that meet overlap slightly (no coplanar contact).
BAR = (27.58, 19.3, 0.18); PIN = (27.95, 27.9, 0.20)
run = loop_top(16) + [(C, 29.5), (27.45, 28.9), (27.45, 20.9), (27.95, 20.35), (28.29, 19.8), (28.29, 16.0), (27.60, 15.4), (27.60, 10.5)]
LEN['webbing running end'] = sweep(run, 14.25, 17.75, t, 'webbing running end', 16.0)
stand = [(C, 0.0), (C, BAR[1])] + arc(BAR[0], BAR[1], BAR[2] + t / 2, 180, 0, 12)[1:] + [(BAR[0] + BAR[2] + t / 2, 16.2)]
LEN['webbing standing end'] = sweep(stand, 14.25, 17.75, t, 'webbing standing end', 16.0)
# ---------------- buckle: frame (dark plate slot cmat_0001, MAT 2), lever / pin / cam (steel cmat_0000, MAT 1) ----------------
ORG = (16.0, 27.9, 23.5); M, D = 1, 2
box(13.38, 18.62, 27.12, 27.25, 19.90, 28.70, D, 'back plate', ORG)                             # back face 0.02 off the flange backs
FL = [(27.10, 18.60), (27.95, 18.60), (28.20, 19.00), (28.20, 28.10), (27.85, 28.80), (27.10, 28.80)]
prism(FL, 13.30, 13.45, D, 'flange -x', ORG); prism(FL, 18.55, 18.70, D, 'flange +x', ORG)
cyl_x(BAR[0], BAR[1], BAR[2], 13.38, 18.62, D, 'anchor bar', ORG)                              # ends inside the flanges; no foot plate
cyl_x(PIN[0], PIN[1], PIN[2], 12.95, 19.05, M, 'hinge pin', ORG)                               # ends inside the heads
cyl_x(PIN[0], PIN[1], 0.45, 12.90, 13.05, M, 'pin head -x', ORG); cyl_x(PIN[0], PIN[1], 0.45, 18.95, 19.10, M, 'pin head +x', ORG)
box(13.22, 18.78, 28.35, 28.50, 20.40, 28.20, M, 'lever plate', ORG)                             # lower end z 20.4: the tail exits below
SK = [(27.95, 20.70), (28.45, 20.40), (28.45, 28.20), (27.95, 28.05)]
prism(SK, 13.13, 13.28, M, 'lever skirt -x', ORG); prism(SK, 18.72, 18.87, M, 'lever skirt +x', ORG)   # 0.02 clear of the flanges
KN = [(PIN[0] + 0.42 * math.cos(math.radians(a)), PIN[1] + 0.42 * math.sin(math.radians(a))) for a in range(-40, 141, 20)]   # outer half only
prism(KN, 13.25, 18.75, M, 'lever knuckle', ORG)
box(13.24, 18.76, 28.10, 28.42, 20.43, 20.55, M, 'lever finger lip', ORG)                      # bottom 0.03 above the plate end
box(14.10, 17.90, 27.68, 28.20, 26.60, 27.75, M, 'cam block', ORG)
for k, zc in enumerate((26.72, 27.02, 27.32)):
    prism([(27.80, zc - 0.12), (27.80, zc + 0.12), (27.66, zc)], 14.15, 17.85, M, 'cam tooth %d' % k, ORG)   # ends inside the block
V = np.array(V); F = np.array(F); MAT = np.array(MAT)
U0 = np.array([u if u is not None else [(0, 0)] * 3 for u in UV0], float); U1 = np.array([u if u is not None else [(0, 0)] * 3 for u in UV1], float)
np.savez(sys.argv[1], V=V, F=F, MAT=MAT, UV0=U0, UV1=U1, PIECE=np.array(PIECE))
print('verts', len(V), 'tris', len(F), 'webbing', int((MAT == 0).sum()), 'steel', int((MAT == 1).sum()), 'dark frame', int((MAT == 2).sum()))
print('bounds', V.min(0).round(3).tolist(), V.max(0).round(3).tolist(), 'webbing lengths cm', {k: round(v, 1) for k, v in LEN.items()})
