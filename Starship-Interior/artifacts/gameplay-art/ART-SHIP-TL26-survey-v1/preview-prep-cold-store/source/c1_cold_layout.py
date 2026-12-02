# TL26 prep cold store, two directions (Claude). Base = the cumulative SM_TL26_Interior_Sample of candidate-prep-wash-drain-a (0cf67e37).
# The cold store: body x 412..470, y 483.6..539, z -0.6..200 (front at y 483.6, facing -Y = the prep aisle), plinth y 478..483.6 z ..10; now one slab door (ceramic)
# x 413.4..468.6, y 478..482.6, z 11.4..197.6 proud of a gasket ring, three hinge barrels r 1.3 at (412.6, 479.2) z 30-40 / 100-110 / 170-180 (the door swings about the
# x 412 edge, latch side towards -Y), a long yellow pull bar x 461.6..464.4 on two posts, a display z 150..160. Collision box prep_cold_store x 411.3..470, y 474.4..539.
# Removed for both: prep_cold_door, prep_cold_gasket, prep_cold_grip, prep_cold_grip_post, prep_cold_hinge (the display and the body stay).
#   A = flush insulated door: a face frame (x 412..470, z 10..200) brought forward to y 478 with a mouth x 415..467 / z 13..197; the door leaf (4 cm, 0.8 chamfer on its face)
#       sits in the mouth flush with the frame, 0.6 shadow gap with the dark seal floor 4 cm deep; three offset hinges in front of the hinge stile (barrel, frame leaf, arm and
#       strap on the door); a short compression latch: lever 30 cm on a base plate, its cam tongue crossing the gap onto a keeper on the latch stile; one visible seal lip
#       bulging out of the latch-side gap beside the latch.
#   B = split sample cold store: an upper and a lower door (4.6 cm, as now) with one horizontal band between them at z 95.6..104.4: a recessed rail 3 cm behind the door faces;
#       the door seam runs in it and both door edges turn into pull lips in it (upper lip down, lower lip up), yellow on the latch half; two hinges per door.
# Usage: python c1_cold_layout.py <ship pieces.npz (wash drain A)> <out dir>   -> <out>/<A|B>/data/pieces.npz, <out>/layout.json
import sys, os, json, math
import numpy as np
NPZ, OUT = sys.argv[1:3]; D = np.load(NPZ); part = D['part'].astype(str); piece = D['piece'].astype(str); zone = D['zone'].astype(str); n_ = D['n']; off = np.r_[0, np.cumsum(n_)]; pts = D['pts']
PT = 'SM_TL26_Interior_Sample'
DROPSET = ('prep_cold_door', 'prep_cold_gasket', 'prep_cold_grip', 'prep_cold_grip_post', 'prep_cold_hinge')
DROP = np.array([part[f] == PT and piece[f] in DROPSET for f in range(len(n_))]); assert DROP.sum() == 6 + 4 + 6 + 8 + 72, DROP.sum()
F_ = []
def face(P, pc, zn, pt=PT): F_.append((np.asarray(P, float), pc, zn, pt))
def quad(P, pc, zn): face(P, pc, zn)
def box(x0, x1, y0, y1, z0, z1, pc, zn, skip=()):
    """axis box, outward faces; skip = sides not to build ('-x', '+x', '-y', '+y', '-z', '+z')"""
    S = {'-x': [(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)], '+x': [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)],
         '-y': [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], '+y': [(x0, y1, z0), (x0, y1, z1), (x1, y1, z1), (x1, y1, z0)],
         '-z': [(x0, y0, z0), (x0, y1, z0), (x1, y1, z0), (x1, y0, z0)], '+z': [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]}
    for k, P in S.items():
        if k not in skip: quad(P, pc, zn)
def octo(x, y, z0, z1, r, pc, zn):
    """vertical 8-sided barrel (as the old hinges)"""
    R = [(x + r * math.cos(math.pi * k / 4), y + r * math.sin(math.pi * k / 4)) for k in range(8)]
    for k in range(8):
        a, b = R[k], R[(k + 1) % 8]; quad([(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)], pc, zn)
    face([(p[0], p[1], z1) for p in R], pc, zn); face([(p[0], p[1], z0) for p in R[::-1]], pc, zn)
def ring_x(y0, y1, x0, x1, z0, z1, pc, zn):
    """the four walls of a rectangular tube along y, facing out (like the old gasket ring)"""
    quad([(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)], pc, zn); quad([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], pc, zn)
    quad([(x0, y0, z0), (x0, y1, z0), (x1, y1, z0), (x1, y0, z0)], pc, zn); quad([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], pc, zn)
def chamfer_slab(x0, x1, y0, y1, z0, z1, c, pc, zn):
    """slab whose -Y face is chamfered c at 45 degrees round its edge"""
    F = [(x0 + c, y0, z0 + c), (x1 - c, y0, z0 + c), (x1 - c, y0, z1 - c), (x0 + c, y0, z1 - c)]; Bk = [(x0, y0 + c, z0), (x1, y0 + c, z0), (x1, y0 + c, z1), (x0, y0 + c, z1)]
    face(F, pc, zn)
    for i in range(4):
        j = (i + 1) % 4; quad([F[i], Bk[i], Bk[j], F[j]], pc, zn)                                         # chamfer facets, facing out-and-forward
    E = [(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)]
    for i in range(4):
        j = (i + 1) % 4; quad([Bk[i], E[i], E[j], Bk[j]], pc, zn)                                         # edges
    face(E[::-1], pc, zn)
def lip_x(segs, y0, y1, z0, z1, pc):
    """one bar along x split into zone segments [(x0, x1, zone)], no caps between segments"""
    for k, (x0, x1, zn) in enumerate(segs):
        box(x0, x1, y0, y1, z0, z1, pc, zn, skip=tuple(s for s, c in (('-x', k > 0), ('+x', k < len(segs) - 1)) if c))
def build_A():
    yf, yb = 478.0, 483.6
    # face frame: front ring, outer sides and top (bottom rests on the plinth top, back on the body front: not built)
    for x0, x1, z0, z1 in ((412.0, 470.0, 10.0, 13.0), (412.0, 470.0, 197.0, 200.0), (412.0, 415.0, 13.0, 197.0), (467.0, 470.0, 13.0, 197.0)):
        quad([(x0, yf, z0), (x1, yf, z0), (x1, yf, z1), (x0, yf, z1)], 'prep_cold_frame', 'liner_prep')
    quad([(412.0, yf, 10.0), (412.0, yf, 200.0), (412.0, yb, 200.0), (412.0, yb, 10.0)], 'prep_cold_frame', 'liner_prep')
    quad([(470.0, yf, 10.0), (470.0, yb, 10.0), (470.0, yb, 200.0), (470.0, yf, 200.0)], 'prep_cold_frame', 'liner_prep')
    quad([(412.0, yf, 200.0), (470.0, yf, 200.0), (470.0, yb, 200.0), (412.0, yb, 200.0)], 'prep_cold_frame', 'liner_prep')
    # mouth returns (face into the opening) and the seal floor 4 cm deep
    ys = 482.0
    quad([(415.0, yf, 13.0), (415.0, ys, 13.0), (415.0, ys, 197.0), (415.0, yf, 197.0)], 'prep_cold_mouth', 'alloy')
    quad([(467.0, yf, 13.0), (467.0, yf, 197.0), (467.0, ys, 197.0), (467.0, ys, 13.0)], 'prep_cold_mouth', 'alloy')
    quad([(415.0, yf, 13.0), (467.0, yf, 13.0), (467.0, ys, 13.0), (415.0, ys, 13.0)], 'prep_cold_mouth', 'alloy')
    quad([(415.0, yf, 197.0), (415.0, ys, 197.0), (467.0, ys, 197.0), (467.0, yf, 197.0)], 'prep_cold_mouth', 'alloy')
    dx0, dx1, dz0, dz1 = 415.6, 466.4, 13.6, 196.4
    for x0, x1, z0, z1 in ((415.0, 467.0, 13.0, dz0), (415.0, 467.0, dz1, 197.0), (415.0, dx0, dz0, dz1), (dx1, 467.0, dz0, dz1)):
        quad([(x0, ys, z0), (x1, ys, z0), (x1, ys, z1), (x0, ys, z1)], 'prep_cold_seal', 'gasket')
    chamfer_slab(dx0, dx1, yf, ys, dz0, dz1, 0.8, 'prep_cold_door', 'ceramic')
    # visible seal lip: bulges 0.3 out of the latch-side gap beside the latch
    box(466.45, 466.95, 477.7, 481.95, 96.0, 140.0, 'prep_cold_seal_lip', 'gasket')
    # three offset hinges in front of the hinge stile: barrel, frame leaf (let into the stile), arm, strap on the door face (let into the door)
    hx, hy = 412.9, 476.4
    for z0 in (30.0, 100.0, 170.0):
        octo(hx, hy, z0, z0 + 10.0, 1.3, 'prep_cold_hinge', 'alloy')
        box(412.05, 414.8, 477.4, 478.05, z0 + 0.5, z0 + 9.5, 'prep_cold_hinge', 'alloy')                   # frame leaf, let into the hinge stile
        box(413.6, 416.6, 476.0, 477.6, z0 + 1.0, z0 + 9.0, 'prep_cold_hinge_arm', 'alloy')                   # arm across the chamfer and the gap (turns with the door)
        box(416.5, 426.0, 477.5, 478.05, z0 + 1.0, z0 + 9.0, 'prep_cold_hinge_strap', 'alloy')                 # strap on the door face
    # compression latch: base plate on the door, lever (yellow) with its pivot boss, cam tongue over the gap onto a keeper on the latch stile
    box(458.5, 464.5, 477.4, 478.05, 98.0, 140.0, 'prep_cold_latch_base', 'alloy')
    box(460.3, 462.7, 474.8, 476.8, 104.0, 134.0, 'prep_cold_latch_lever', 'rail')
    box(459.8, 463.2, 475.6, 477.5, 129.0, 135.0, 'prep_cold_latch_boss', 'alloy')
    box(460.6, 469.0, 475.0, 476.5, 101.0, 105.0, 'prep_cold_latch_tongue', 'rail')                       # starts inside the lever (no shared side plane)
    box(467.3, 469.7, 476.6, 478.05, 99.0, 107.0, 'prep_cold_latch_keeper', 'alloy')
    return {'doorCm': {'leaf': 4.0, 'chamfer': 0.8, 'shadowGap': 0.6, 'sealDepth': 4.0}, 'frontPlaneY': yf, 'hingeAxis': [hx, hy], 'hinges': 3, 'latchLeverCm': 30.0,
            'sealLip': 'x 466.45..466.95, z 96..140, 0.3 proud of the face', 'opens': 'about the x 412.9 axis, the latch side swinging towards -Y (the aisle), as now'}
def build_B():
    yf, yd = 478.0, 482.6
    zl0, zl1, zu0, zu1 = 11.4, 95.2, 104.8, 197.6
    box(413.4, 468.6, yf, yd, zl0, zl1, 'prep_cold_door_lower', 'ceramic'); box(413.4, 468.6, yf, yd, zu0, zu1, 'prep_cold_door_upper', 'ceramic')
    ring_x(yd, 483.6, 414.6, 467.4, 12.6, 94.0, 'prep_cold_gasket', 'gasket'); ring_x(yd, 483.6, 414.6, 467.4, 106.0, 196.4, 'prep_cold_gasket', 'gasket')
    # the band: a rail 3 cm behind the door faces across the full width (its back would lie on the body front: not built)
    box(412.0, 470.0, 481.0, 483.6, 95.6, 104.4, 'prep_cold_band', 'graphite', skip=('+y',))
    # pull lips, part of each door edge (let 0.4 into the door, face 0.05 behind the door face): yellow on the latch half
    segs = [(413.6, 440.0, 'alloy'), (440.0, 468.4, 'rail')]
    lip_x(segs, 478.05, 478.85, 101.6, 105.2, 'prep_cold_lip_upper'); lip_x(segs, 478.05, 478.85, 94.8, 98.4, 'prep_cold_lip_lower')
    for z0 in (22.0, 72.0, 118.0, 178.0): octo(412.6, 479.2, z0, z0 + 10.0, 1.3, 'prep_cold_hinge', 'alloy')
    return {'doorsCm': {'lower': [zl0, zl1], 'upper': [zu0, zu1], 'thickness': 4.6}, 'bandZ': [95.6, 104.4], 'bandRecessCm': 3.0, 'lipCm': {'height': 3.2, 'depth': 0.8, 'fingerRoom': 2.15},
            'hinges': 4, 'opens': 'each door about the old axis (412.6, 479.2), latch side towards -Y'}
LAY = {}
for ver, fn in (('A', build_A), ('B', build_B)):
    F_.clear(); info = fn(); keep = ~DROP
    os.makedirs(os.path.join(OUT, ver, 'data'), exist_ok=True)
    np.savez_compressed(os.path.join(OUT, ver, 'data', 'pieces.npz'), n=np.r_[n_[keep], [len(f[0]) for f in F_]],
                        pts=np.concatenate([pts[np.concatenate([np.arange(off[f], off[f + 1]) for f in np.flatnonzero(keep)])]] + [f[0] for f in F_]), part=np.r_[part[keep], [f[3] for f in F_]],
                        piece=np.r_[piece[keep], [f[1] for f in F_]], zone=np.r_[zone[keep], [f[2] for f in F_]], isNew=np.r_[np.zeros(keep.sum(), bool), np.ones(len(F_), bool)])
    P = np.concatenate([f[0] for f in F_]); info.update({'newFaces': len(F_), 'newTriangles': int(sum(len(f[0]) - 2 for f in F_)), 'bboxNew': [P.min(0).round(3).tolist(), P.max(0).round(3).tolist()]}); LAY[ver] = info
LAY['dropped'] = {'faces': int(DROP.sum()), 'triangles': int(sum(n_[f] - 2 for f in np.flatnonzero(DROP))), 'pieces': list(DROPSET)}
json.dump(LAY, open(os.path.join(OUT, 'layout.json'), 'w', encoding='utf-8', newline='\n'), indent=1); print(json.dumps(LAY, indent=1))
