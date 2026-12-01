# TL26 archive rack cassette face study (Claude): versions A and B on ONE static cassette of the middle column (column 2, third row from the bottom, the slot right above
# the movable archive cassette); its neighbours stay as they are for comparison. Everything else of the ship is the current composite (candidate-b8-helm-seat-grey pieces).
# Removed: that slot's archive_cassette faces (front, sides, top of the old box) and its yellow archive_cassette_grip block.
#   A = folded top edge: a 0.4 cm sheet face, 0.15 cm wider than the box each side; the top edge runs back into a continuous recessed grip channel (floor, back wall, top) and
#       turns down again at the front as a 2.8 cm return; a gloved hand hooks behind that return. Yellow only on the release paddle hung behind the return, mid-width.
#   B = short bridge handle: a flat 0.4 cm face with a stamped hand pocket (13.6 x 8.4 cm, 2.6 deep) and two stamped seat cups; a dark bridge handle spans the pocket, its feet
#       sunk into the cups; 3.6 cm from the back of the bar to the pocket floor. Yellow only on the release trigger under the bar.
# A glove proxy (own part SM_TL26_GloveProxy, for the grey hand views only) shows where the gloved fingers go.
# Usage: python m1_layout.py <ship pieces.npz> <out dir>   -> <out>/<A|B>/data/pieces.npz, <out>/layout.json
import sys, os, json, math
import numpy as np
NPZ, OUT = sys.argv[1:3]; D = np.load(NPZ); part = D['part'].astype(str); piece = D['piece'].astype(str); zone = D['zone'].astype(str); n_ = D['n']; off = np.r_[0, np.cumsum(n_)]; pts = D['pts']
PT = 'SM_TL26_Interior_Sample'; X0, X1, Z0, Z1, YF, YB = 245.1, 284.9, 118.2, 136.0, 501.4, 535.0          # the old box of the chosen slot
def in_slot(f):
    P = pts[off[f]:off[f + 1]]; c = P.mean(0); return part[f] == PT and piece[f] in ('archive_cassette', 'archive_cassette_grip') and X0 - 0.5 < c[0] < X1 + 0.5 and Z0 - 0.5 < c[2] < Z1 + 0.5
DROP = np.array([in_slot(f) for f in range(len(n_))]); assert DROP.sum() == 4 + 5, DROP.sum()
# ---------------------------------------------------------------- small mesh kit (ship frame, faces wound to point out)
F_ = []
def face(P, pc, zn, part_=PT): F_.append((np.asarray(P, float), pc, zn, part_))
def quad_y(y, x0, x1, z0, z1, pc, zn, out):                               # rectangle in a y plane; out = -1 faces -Y, +1 faces +Y
    P = [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]; face(P if out < 0 else P[::-1], pc, zn)
def quad_x(x, y0, y1, z0, z1, pc, zn, out):
    P = [(x, y0, z0), (x, y0, z1), (x, y1, z1), (x, y1, z0)]; face(P if out < 0 else P[::-1], pc, zn)
def quad_z(z, x0, x1, y0, y1, pc, zn, out):
    P = [(x0, y0, z), (x0, y1, z), (x1, y1, z), (x1, y0, z)]; face(P if out < 0 else P[::-1], pc, zn)
def earclip(Q):                                                            # Q: (k, 2) simple polygon, CCW -> triangles (index triples)
    idx = list(range(len(Q))); T = []
    cross = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    def inside(p, a, b, c): return cross(a, b, p) >= -1e-12 and cross(b, c, p) >= -1e-12 and cross(c, a, p) >= -1e-12
    guard = 0
    while len(idx) > 3 and guard < 10000:
        guard += 1
        for k in range(len(idx)):
            i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]; a, b, c = Q[i0], Q[i1], Q[i2]
            if cross(a, b, c) <= 1e-12: continue
            if any(inside(Q[j], a, b, c) for j in idx if j not in (i0, i1, i2)): continue
            T.append((i0, i1, i2)); idx.pop(k); break
    T.append(tuple(idx)); return T
def prism_x(prof, x0, x1, pc, zn, part_=PT):                               # profile (y, z) closed polygon, extruded from x0 to x1; caps ear-clipped
    Q = np.asarray(prof, float); a = 0.5 * np.sum(Q[:, 0] * np.roll(Q[:, 1], -1) - np.roll(Q[:, 0], -1) * Q[:, 1])
    if a < 0: Q = Q[::-1]
    for i in range(len(Q)):
        (ya, za), (yb, zb) = Q[i], Q[(i + 1) % len(Q)]; face([(x0, ya, za), (x1, ya, za), (x1, yb, zb), (x0, yb, zb)][::-1], pc, zn, part_)
    for t in earclip(Q):
        face([(x1, Q[k][0], Q[k][1]) for k in t], pc, zn, part_); face([(x0, Q[k][0], Q[k][1]) for k in t][::-1], pc, zn, part_)
def box(x0, x1, y0, y1, z0, z1, pc, zn, part_=PT):
    prism_x([(y0, z0), (y1, z0), (y1, z1), (y0, z1)], x0, x1, pc, zn, part_)
def octo(a0, a1, b0, b1, c):                                               # chamfered rectangle in (a, b), CCW
    return [(a0 + c, b0), (a1 - c, b0), (a1, b0 + c), (a1, b1 - c), (a1 - c, b1), (a0 + c, b1), (a0, b1 - c), (a0, b0 + c)]
def prism_y(sec, y0, y1, pc, zn, part_=PT):                                # section (x, z) CCW seen from -Y, extruded from y0 to y1 (y0 < y1)
    Q = np.asarray(sec, float)
    for i in range(len(Q)):
        (xa, za), (xb, zb) = Q[i], Q[(i + 1) % len(Q)]; face([(xa, y0, za), (xb, y0, zb), (xb, y1, zb), (xa, y1, za)][::-1], pc, zn, part_)
    for t in earclip(Q):
        face([(Q[k][0], y0, Q[k][1]) for k in t], pc, zn, part_); face([(Q[k][0], y1, Q[k][1]) for k in t][::-1], pc, zn, part_)
# ---------------------------------------------------------------- shared: the box behind the face
SX0, SX1 = X0 - 0.15, X1 + 0.15; ZB = 119.4                                # face sheet: 0.15 cm wider than the box each side (dividers at x 244.7 / 285.3); bottom edge 0.4 above the slot's stop lip (z 119)
YS, T_ = 501.0, 0.4                                                        # face front plane, sheet thickness
def box_sides_full(pc):
    for x, o in ((X0, -1), (X1, 1)): quad_x(x, YF, YB, Z0, Z1, pc, 'alloy', o)
def build_A():
    G0, G1, GB, LIP = 129.6, 130.0, 505.4, 133.2                           # channel floor (under / top), channel back wall (back face), bottom of the front return
    prof = [(YS, ZB), (YS, G1), (GB - T_, G1), (GB - T_, Z1 - T_), (YS + T_, Z1 - T_), (YS + T_, LIP), (YS, LIP), (YS, Z1), (GB, Z1), (GB, G0), (YS + T_, G0), (YS + T_, ZB)]
    prism_x(prof, SX0, SX1, 'archive_face_A_sheet', 'alloy')
    for x, o in ((X0, -1), (X1, 1)):                                       # box sides around the sheet section: below the channel floor and behind the back wall
        quad_x(x, YF, GB, Z0, G0, 'archive_face_A_box', 'alloy', o); quad_x(x, GB, YB, Z0, Z1, 'archive_face_A_box', 'alloy', o)
    for x in (X0, X1 - T_):                                                # channel end cheeks (0.4 plates in the box side planes, both faces seen through the open sheet ends)
        e = 0.02; cheek = [(YS, G1 + e), (GB - T_ - e, G1 + e), (GB - T_ - e, Z1 - T_ - e), (YS + T_ + e, Z1 - T_ - e), (YS + T_ + e, LIP - e), (YS, LIP - e)]; prism_x(cheek, x, x + T_, 'archive_face_A_cheek', 'alloy')      # 0.02 off the sheet: no coplanar faces
    quad_z(Z1, X0, X1, GB, YB, 'archive_face_A_box', 'alloy', 1)            # box top behind the channel
    quad_y(YF, X0, X1, Z0, ZB, 'archive_face_A_box', 'alloy', -1)           # box front strip under the sheet (behind the stop lip)
    xm = (X0 + X1) / 2                                                     # release paddle behind the return (yellow) on a hinge block under the channel top
    box(xm - 4.0, xm + 4.0, YS + T_ + 0.1, YS + T_ + 0.5, LIP - 1.2, Z1 - T_ - 0.95, 'archive_face_A_release', 'rail')
    box(xm - 3.0, xm + 3.0, YS + T_ + 0.2, YS + T_ + 1.1, Z1 - T_ - 1.0, Z1 - T_ + 0.1, 'archive_face_A_hinge', 'alloy')                       # the paddle top runs into it
    box(xm - 5.5, xm + 5.5, YS - 4.0, GB - T_ - 0.4, G1 + 0.3, LIP - 0.5, 'glove_fingers', 'accent', 'SM_TL26_GloveProxy')     # gloved fingers in the channel
    box(xm - 5.5, xm + 5.5, YS - 10.5, YS - 4.0, G1 - 3.2, LIP + 2.2, 'glove_palm', 'accent', 'SM_TL26_GloveProxy')
    return {'channel': {'openingCm': round(LIP - G1, 2), 'depthBehindReturnCm': round((GB - T_) - (YS + T_), 2), 'returnCm': round(Z1 - LIP, 2), 'widthCm': round(SX1 - SX0, 2)}, 'frontMostY': YS - 0.0}
def build_B():
    HP = (258.2, 271.8, 123.0, 131.4, 1.2); SEATS = [(252.4, 256.4, 124.4, 130.0, 0.6), (273.6, 277.6, 124.4, 130.0, 0.6)]; HD, SD, DR = 2.6, 0.8, 0.35
    holes = sorted([HP] + SEATS, key=lambda h: h[0]); xs = [SX0]
    for h in holes: xs += [h[0], h[1]]
    xs.append(SX1)
    edge = {SX0: [ZB, Z1], SX1: [ZB, Z1]}
    for (a0, a1, b0, b1, c) in holes: edge[a0] = [ZB, b0 + c, b1 - c, Z1]; edge[a1] = [ZB, b0 + c, b1 - c, Z1]
    for i in range(len(xs) - 1):
        xa, xb = xs[i], xs[i + 1]; hole = next((h for h in holes if abs(h[0] - xa) < 1e-9 and abs(h[1] - xb) < 1e-9), None)
        if hole is None:                                                   # full strip (convex polygon with the neighbours' break points on its edges)
            L_, R_ = edge[xa], edge[xb]; i = j = 0                          # zip the left and right edge points into triangles (no fan over collinear points)
            while i < len(L_) - 1 or j < len(R_) - 1:
                if j < len(R_) - 1 and (i >= len(L_) - 1 or R_[j + 1] <= L_[i + 1]): face([(xa, YS, L_[i]), (xb, YS, R_[j]), (xb, YS, R_[j + 1])], 'archive_face_B_plate', 'alloy'); j += 1
                else: face([(xa, YS, L_[i]), (xb, YS, R_[j]), (xa, YS, L_[i + 1])], 'archive_face_B_plate', 'alloy'); i += 1
        else:
            a0, a1, b0, b1, c = hole
            face([(a0, YS, b1 - c), (a0 + c, YS, b1), (a1 - c, YS, b1), (a1, YS, b1 - c), (a1, YS, Z1), (a0, YS, Z1)], 'archive_face_B_plate', 'alloy')
            face([(a0, YS, ZB), (a1, YS, ZB), (a1, YS, b0 + c), (a1 - c, YS, b0), (a0 + c, YS, b0), (a0, YS, b0 + c)], 'archive_face_B_plate', 'alloy')
    for (a0, a1, b0, b1, c), dep, pc in [(HP, HD, 'archive_face_B_pocket')] + [(s, SD, 'archive_face_B_seat') for s in SEATS]:
        top = octo(a0, a1, b0, b1, c); bot = octo(a0 + DR, a1 - DR, b0 + DR, b1 - DR, max(c - DR * 0.4, 0.2)); yb = YS + dep
        for i in range(8):
            (xa, za), (xb, zb) = top[i], top[(i + 1) % 8]; (xc, zc), (xd, zd) = bot[i], bot[(i + 1) % 8]; face([(xa, YS, za), (xc, yb, zc), (xd, yb, zd), (xb, YS, zb)][::-1], pc, 'alloy')
        face([(x, yb, z) for x, z in bot], pc, 'alloy')
    for z, o in ((ZB, -1), (Z1, 1)): quad_z(z, SX0, SX1, YS, YS + T_, 'archive_face_B_plate', 'alloy', o)        # plate edges and the back of the overhangs
    for x, o in ((SX0, -1), (SX1, 1)): quad_x(x, YS, YS + T_, ZB, Z1, 'archive_face_B_plate', 'alloy', o)
    for xa, xb in ((SX0, X0), (X1, SX1)): quad_y(YS + T_, xa, xb, ZB, Z1, 'archive_face_B_plate', 'alloy', 1)
    box_sides_full('archive_face_B_box'); quad_z(Z1, X0, X1, YS + T_, YB, 'archive_face_B_box', 'alloy', 1); quad_y(YF, X0, X1, Z0, ZB, 'archive_face_B_box', 'alloy', -1)
    YBF, YBB, BZ0, BZ1 = 498.6, 500.0, 126.4, 128.0                           # bridge bar (graphite), feet into the seat floors (let in 0.1)
    prism_x(octo(YBF, YBB, BZ0, BZ1, 0.35), 254.0, 276.0, 'archive_face_B_handle', 'graphite')
    for (a0, a1, b0, b1, c) in SEATS:
        xm = (a0 + a1) / 2; prism_y(octo(xm - 1.0, xm + 1.0, BZ0 - 0.3, BZ1 + 0.3, 0.3), YBB - 0.2, YS + SD + 0.1, 'archive_face_B_handle', 'graphite')
    xm = (HP[0] + HP[1]) / 2; box(xm - 4.0, xm + 4.0, YBF + 0.5, YBF + 0.9, BZ0 - 1.7, BZ0 + 0.1, 'archive_face_B_release', 'rail')
    box(xm - 5.5, xm + 5.5, YBB + 0.3, YS + HD - 0.5, BZ0 - 1.4, BZ1 + 1.4, 'glove_fingers', 'accent', 'SM_TL26_GloveProxy')
    box(xm - 5.5, xm + 5.5, YBF - 6.5, YBF - 0.2, BZ0 - 2.2, BZ1 + 2.6, 'glove_palm', 'accent', 'SM_TL26_GloveProxy')
    return {'pocket': {'widthCm': HP[1] - HP[0], 'heightCm': HP[3] - HP[2], 'depthCm': HD}, 'barToPocketFloorCm': round(YS + HD - YBB, 2), 'spanBetweenFeetCm': round(SEATS[1][0] + 1.0 - (SEATS[0][1] - 1.0) - 2.0, 2), 'frontMostY': YBF}
LAY = {}
for ver, fn in (('A', build_A), ('B', build_B)):
    F_.clear(); info = fn(); keep = ~DROP
    nn = np.r_[n_[keep], [len(f[0]) for f in F_]]; P = np.concatenate([pts[np.concatenate([np.arange(off[f], off[f + 1]) for f in np.flatnonzero(keep)])]] + [f[0] for f in F_])
    np.savez_compressed(os.path.join(os.makedirs(os.path.join(OUT, ver, 'data'), exist_ok=True) or os.path.join(OUT, ver, 'data'), 'pieces.npz'), n=nn, pts=P,
                        part=np.r_[part[keep], [f[3] for f in F_]], piece=np.r_[piece[keep], [f[1] for f in F_]], zone=np.r_[zone[keep], [f[2] for f in F_]], isNew=np.r_[np.zeros(keep.sum(), bool), np.ones(len(F_), bool)])
    newP = np.concatenate([f[0] for f in F_ if f[3] == PT]); info.update({'newFaces': sum(1 for f in F_ if f[3] == PT), 'newTriangles': int(sum(len(f[0]) - 2 for f in F_ if f[3] == PT)), 'gloveFaces': sum(1 for f in F_ if f[3] != PT),
                                                                    'bboxNew': [newP.min(0).round(3).tolist(), newP.max(0).round(3).tolist()]}); LAY[ver] = info
LAY['slot'] = {'column': 2, 'rowFromBottom': 3, 'oldBox': [X0, X1, YF, YB, Z0, Z1], 'droppedFaces': int(DROP.sum()), 'droppedTriangles': int(sum(n_[f] - 2 for f in np.flatnonzero(DROP)))}
json.dump(LAY, open(os.path.join(OUT, 'layout.json'), 'w', encoding='utf-8', newline='\n'), indent=1); print(json.dumps(LAY, indent=1))
