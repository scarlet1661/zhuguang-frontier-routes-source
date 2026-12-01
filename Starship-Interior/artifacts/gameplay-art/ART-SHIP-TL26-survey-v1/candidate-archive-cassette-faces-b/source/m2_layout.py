# TL26 archive rack cassette faces, version B rolled out (Claude): every static cassette of the archive rack (14: three columns x five rows, less the movable archive
# cassette at column 2, row 2) gets the B face chosen on 2026-12-01 from preview-archive-cassette-faces: a flat 0.4 cm face 0.15 cm wider than the box each side, a stamped
# hand pocket (13.6 x 8.4 cm, 2.6 deep), two stamped seat cups (0.8 deep), a graphite short bridge handle whose feet sit in the cups (3.6 cm behind the bar), a yellow release
# trigger under the bar. Dimensions are the preview's, placed from each box's centre and bottom edge. Removed: each slot's old box faces (archive_cassette, 4) and yellow
# grip block (archive_cassette_grip, 5). The movable archive cassette, rails, runners, stops, cores and placements are untouched.
# Usage: python m2_layout.py <ship pieces.npz> <m1_layout.py> <out dir>   -> <out>/data/pieces.npz, <out>/data/layout.json
import sys, os, json, collections
import numpy as np
NPZ, M1, OUT = sys.argv[1:4]
src = open(M1, encoding='utf-8').read(); head = src[:src.index('# ---------------------------------------------------------------- shared: the box behind the face')]
g = {'__name__': 'm1_defs'}; sys.argv = [M1, NPZ, OUT]; exec(compile(head, M1, 'exec'), g)
part, piece, zone, n_, off, pts, F_ = g['part'], g['piece'], g['zone'], g['n_'], g['off'], g['pts'], g['F_']
face, quad_x, quad_y, quad_z, prism_x, prism_y, box, octo = (g[k] for k in ('face', 'quad_x', 'quad_y', 'quad_z', 'prism_x', 'prism_y', 'box', 'octo'))
PT = 'SM_TL26_Interior_Sample'; YF, YB, YS, T_ = 501.4, 535.0, 501.0, 0.4
SL = collections.defaultdict(list)
for f in np.flatnonzero((part == PT) & np.isin(piece, ['archive_cassette', 'archive_cassette_grip'])):
    c = pts[off[f]:off[f + 1]].mean(0); SL[(int((c[0] - 200) // 43.4), int(round((c[2] - 64) // 27)))].append(f)
SLOTS = {}
for k, fs in SL.items():
    assert len(fs) == 9, (k, len(fs)); P = np.concatenate([pts[off[f]:off[f + 1]] for f in fs if piece[f] == 'archive_cassette'])
    SLOTS[k] = (float(P[:, 0].min()), float(P[:, 0].max()), float(P[:, 2].min()), float(P[:, 2].max())); assert abs(P[:, 1].min() - YF) < 1e-6 and abs(P[:, 1].max() - YB) < 1e-6
assert len(SLOTS) == 14 and (1, 1) not in SLOTS, sorted(SLOTS)
DROP = np.zeros(len(n_), bool)
for fs in SL.values(): DROP[fs] = True
def face_B(X0, X1, Z0, Z1):
    xm = (X0 + X1) / 2; SX0, SX1, ZB = X0 - 0.15, X1 + 0.15, Z0 + 1.2
    HP = (xm - 6.8, xm + 6.8, Z0 + 4.8, Z0 + 13.2, 1.2); SEATS = [(xm - 12.6, xm - 8.6, Z0 + 6.2, Z0 + 11.8, 0.6), (xm + 8.6, xm + 12.6, Z0 + 6.2, Z0 + 11.8, 0.6)]; HD, SD, DR = 2.6, 0.8, 0.35
    holes = sorted([HP] + SEATS, key=lambda h: h[0]); xs = [SX0]
    for h in holes: xs += [h[0], h[1]]
    xs.append(SX1); edge = {SX0: [ZB, Z1], SX1: [ZB, Z1]}
    for (a0, a1, b0, b1, c) in holes: edge[a0] = [ZB, b0 + c, b1 - c, Z1]; edge[a1] = [ZB, b0 + c, b1 - c, Z1]
    for i in range(len(xs) - 1):
        xa, xb = xs[i], xs[i + 1]; hole = next((h for h in holes if abs(h[0] - xa) < 1e-9 and abs(h[1] - xb) < 1e-9), None)
        if hole is None:
            L_, R_ = edge[xa], edge[xb]; i2 = j = 0
            while i2 < len(L_) - 1 or j < len(R_) - 1:
                if j < len(R_) - 1 and (i2 >= len(L_) - 1 or R_[j + 1] <= L_[i2 + 1]): face([(xa, YS, L_[i2]), (xb, YS, R_[j]), (xb, YS, R_[j + 1])], 'archive_face_plate', 'alloy'); j += 1
                else: face([(xa, YS, L_[i2]), (xb, YS, R_[j]), (xa, YS, L_[i2 + 1])], 'archive_face_plate', 'alloy'); i2 += 1
        else:
            a0, a1, b0, b1, c = hole
            face([(a0, YS, b1 - c), (a0 + c, YS, b1), (a1 - c, YS, b1), (a1, YS, b1 - c), (a1, YS, Z1), (a0, YS, Z1)], 'archive_face_plate', 'alloy')
            face([(a0, YS, ZB), (a1, YS, ZB), (a1, YS, b0 + c), (a1 - c, YS, b0), (a0 + c, YS, b0), (a0, YS, b0 + c)], 'archive_face_plate', 'alloy')
    for (a0, a1, b0, b1, c), dep, pc in [(HP, HD, 'archive_face_pocket')] + [(s, SD, 'archive_face_seat') for s in SEATS]:
        top = octo(a0, a1, b0, b1, c); bot = octo(a0 + DR, a1 - DR, b0 + DR, b1 - DR, max(c - DR * 0.4, 0.2)); yb = YS + dep
        for i in range(8):
            (xa, za), (xb, zb) = top[i], top[(i + 1) % 8]; (xc, zc), (xd, zd) = bot[i], bot[(i + 1) % 8]; face([(xa, YS, za), (xc, yb, zc), (xd, yb, zd), (xb, YS, zb)][::-1], pc, 'alloy')
        face([(x, yb, z) for x, z in bot], pc, 'alloy')
    for z, o in ((ZB, -1), (Z1, 1)): quad_z(z, SX0, SX1, YS, YS + T_, 'archive_face_plate', 'alloy', o)
    for x, o in ((SX0, -1), (SX1, 1)): quad_x(x, YS, YS + T_, ZB, Z1, 'archive_face_plate', 'alloy', o)
    for xa, xb in ((SX0, X0), (X1, SX1)): quad_y(YS + T_, xa, xb, ZB, Z1, 'archive_face_plate', 'alloy', 1)
    for x, o in ((X0, -1), (X1, 1)): quad_x(x, YF, YB, Z0, Z1, 'archive_face_box', 'alloy', o)
    quad_z(Z1, X0, X1, YS + T_, YB, 'archive_face_box', 'alloy', 1); quad_y(YF, X0, X1, Z0, ZB, 'archive_face_box', 'alloy', -1)
    YBF, YBB, BZ0, BZ1 = 498.6, 500.0, Z0 + 8.2, Z0 + 9.8
    prism_x(octo(YBF, YBB, BZ0, BZ1, 0.35), xm - 11.0, xm + 11.0, 'archive_face_handle', 'graphite')
    for (a0, a1, b0, b1, c) in SEATS:
        xs_ = (a0 + a1) / 2; prism_y(octo(xs_ - 1.0, xs_ + 1.0, BZ0 - 0.3, BZ1 + 0.3, 0.3), YBB - 0.2, YS + SD + 0.1, 'archive_face_handle', 'graphite')
    box(xm - 4.0, xm + 4.0, YBF + 0.5, YBF + 0.9, BZ0 - 1.7, BZ0 + 0.1, 'archive_face_release', 'rail')
    return {'xCentre': round(xm, 3), 'barZ': [round(BZ0, 3), round(BZ1, 3)], 'pocket': [round(v, 3) for v in HP[:4]]}
INFO = {}
for k in sorted(SLOTS):
    n0 = len(F_); X0, X1, Z0, Z1 = SLOTS[k]; INFO['col%d_row%d' % (k[0] + 1, k[1] + 1)] = dict(face_B(X0, X1, Z0, Z1), box=[X0, X1, Z0, Z1], faces=len(F_) - n0)
keep = ~DROP; os.makedirs(os.path.join(OUT, 'data'), exist_ok=True)
np.savez_compressed(os.path.join(OUT, 'data', 'pieces.npz'), n=np.r_[n_[keep], [len(f[0]) for f in F_]], pts=np.concatenate([pts[np.concatenate([np.arange(off[f], off[f + 1]) for f in np.flatnonzero(keep)])]] + [f[0] for f in F_]),
                    part=np.r_[part[keep], [f[3] for f in F_]], piece=np.r_[piece[keep], [f[1] for f in F_]], zone=np.r_[zone[keep], [f[2] for f in F_]], isNew=np.r_[np.zeros(keep.sum(), bool), np.ones(len(F_), bool)])
L = {'slots': INFO, 'droppedFaces': int(DROP.sum()), 'droppedTriangles': int(sum(n_[f] - 2 for f in np.flatnonzero(DROP))), 'newFaces': len(F_), 'newTriangles': int(sum(len(f[0]) - 2 for f in F_)),
     'sampleTrianglesBefore': int(sum(n_[f] - 2 for f in np.flatnonzero(part == PT))), 'note': 'col1..3 from -X (left as seen from the aisle) to +X; row1..5 from the bottom; col2_row2 is the movable archive cassette (unchanged)'}
L['sampleTrianglesAfter'] = L['sampleTrianglesBefore'] - L['droppedTriangles'] + L['newTriangles']
json.dump(L, open(os.path.join(OUT, 'data', 'layout.json'), 'w', encoding='utf-8', newline='\n'), indent=1); print(json.dumps({k: v for k, v in L.items() if k != 'slots'}), len(INFO))
