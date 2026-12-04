# TL26 helm door study (Claude): the sliding door between the boarding vestibule and the helm, SM_TL26_DoorHelm, two versions over candidate-helm-side-locker-a.
#   Kept from staging-p0: the opening y -315..-225 (90 clear), z 0..200 in bulkhead_helm (skins x 876 / 884), the slide -Y 93 (mechanism door_helm), the leaf envelope
#   y -316.5..-223.5 closed. The old leaf (6 faces) and the three old opening returns of bulkhead_helm (gasket faces y -315, z 200, y -225) are dropped and rebuilt:
#   common frame  skin 1.0 (pocket walls x 877 / 883), pocket behind the mouth to y -412 with its own lining, head track channel to z 203.5 with a hanging rail,
#                 mouth lips 1.0 at y -315 with two wiper seals, a floor guide (two posts) just inside the mouth, receiving U-channel on y -225 with two fin seals
#   A  flush folded-plate leaf 4.0 (x 878..882): one sheet folded round the leading edge into a faceted nose (two 18 deg folds + a 1.2 flat), closed the nose stops 0.05 off a
#      bulb seal in the bottom of the receiving channel (y -221.5) and the two fin seals lap the folds (0.05 off where the fold starts); flush recessed pulls; frame = 0.3 alloy plates 3.5 wide
#   B  leaf 3.2 (x 878.4..881.6) with a narrow vision window 14 x 64 (y -278..-264, z 112..176) on the line from the R2 eye to the helm seat: glass 0.6 at mid-thickness,
#      a 0.6 retaining frame 2.0 wide on each face lapping 0.8 over the opening, glazing beads 1.3 between frame and glass; door-mounted edge seal stops 0.05 off the channel
#      bottom (y -223.45); proud casing 1.2 x 5.0 round the opening on both faces; pocket clearance to the frames 0.8
#   Visible side of every polygon = right-hand Newell normal in UE coordinates (emitters orient by an outward hint). Faces that would lie on another face are skipped.
# Writes <work>/<tag>/data/pieces.npz for now, now_half, now_near, A, A_half, A_near, A_open, B, B_half, B_near, B_open (half = -46.5, near = -10 for the
# oblique grey close-up of the leading edge entering the receiving frame, open = -93) and <work>/layout.json.
# Usage: python -B dh_layout.py <base pieces.npz (candidate-helm-side-locker-a)> <work dir>
import sys, os, json, math
import numpy as np
sys.dont_write_bytecode = True
BASE, W = sys.argv[1:3]; j = os.path.join
KEYS = ('n', 'pts', 'part', 'piece', 'zone', 'isNew'); IC, DH, GL = 'SM_TL26_Interior_Crew', 'SM_TL26_DoorHelm', 'SM_TL26_Glass'
D0 = {k: np.load(BASE)[k] for k in KEYS}; off0 = np.r_[0, np.cumsum(D0['n'])]; pc0 = D0['piece'].astype(str); pt0 = D0['part'].astype(str)
XV, XH, SK = 876.0, 884.0, 1.0; PX0, PX1 = XV + SK, XH - SK; OY0, OY1, OZ1 = -315.0, -225.0, 200.0; LY0, LY1 = -316.5, -223.5; LZ0, LZ1 = 0.6, 201.5
HZ, PYB, TRAVEL, HALF, NEAR = 203.5, -412.0, 93.0, 46.5, 10.0
def find(pred):
    F = [f for f in range(len(D0['n'])) if pred(f, D0['pts'][off0[f]:off0[f + 1]])]; return F
OLD_LEAF = find(lambda f, V: pt0[f] == DH); assert len(OLD_LEAF) == 6, OLD_LEAF
lo_, hi_ = D0['pts'][np.concatenate([np.arange(off0[f], off0[f + 1]) for f in OLD_LEAF])].min(0), D0['pts'][np.concatenate([np.arange(off0[f], off0[f + 1]) for f in OLD_LEAF])].max(0)
assert np.allclose(lo_, [878.0, LY0, 0.4]) and np.allclose(hi_, [882.0, LY1, 201.5]), (lo_, hi_)
OLD_JAMB = find(lambda f, V: pc0[f] == 'bulkhead_helm' and D0['zone'][f] == 'gasket' and V[:, 0].min() == XV and V[:, 0].max() == XH and V[:, 1].min() >= OY0 - 1e-9 and V[:, 1].max() <= OY1 + 1e-9)
assert len(OLD_JAMB) == 3, OLD_JAMB
DROP = sorted(OLD_LEAF + OLD_JAMB)
def newell(V): return sum(np.cross(V[i], V[(i + 1) % len(V)]) for i in range(len(V)))
class Out:
    def __init__(s): s.F = []
    def poly(s, V, hint, part, piece, zone):
        V = np.asarray(V, float); nv = newell(V); assert np.linalg.norm(nv) > 1e-9, (piece, V)
        if nv @ np.asarray(hint, float) < 0: V = V[::-1]
        s.F.append((V, part, piece, zone))
    def rect(s, axis, val, a0, a1, b0, b1, sgn, part, piece, zone):
        o = [k for k in range(3) if k != axis]; V = []
        for a, b in ((a0, b0), (a1, b0), (a1, b1), (a0, b1)):
            p = [0.0, 0.0, 0.0]; p[axis] = val; p[o[0]] = a; p[o[1]] = b; V.append(p)
        h = [0.0, 0.0, 0.0]; h[axis] = sgn; s.poly(V, h, part, piece, zone)
    def holed(s, axis, val, a0, a1, b0, b1, holes, sgn, part, piece, zone):
        """rectangle minus non-overlapping axis-aligned holes (a0, a1, b0, b1), as rectangles (columns between the hole edges along a)"""
        xs = sorted({a0, a1} | {h[k] for h in holes for k in (0, 1)})
        for xa, xb in zip(xs[:-1], xs[1:]):
            cut = sorted((h[2], h[3]) for h in holes if h[0] <= xa + 1e-9 and h[1] >= xb - 1e-9); y = b0
            for c0, c1 in cut + [(b1, b1)]:
                if c0 - y > 1e-9: s.rect(axis, val, xa, xb, y, c0, sgn, part, piece, zone)
                y = max(y, c1)
    def box(s, lo, hi, part, piece, zone, skip=()):
        for ax in range(3):
            o = [k for k in range(3) if k != ax]
            for sgn, v in ((-1, lo[ax]), (1, hi[ax])):
                if (ax, sgn) in skip: continue
                s.rect(ax, v, lo[o[0]], hi[o[0]], lo[o[1]], hi[o[1]], sgn, part, piece, zone)
    def recess(s, axis, val, inward, a0, a1, b0, b1, depth, part, piece, zone):
        """recess in plane axis = val (the face itself must leave the hole), sunk 'depth' toward inward: floor + four walls looking into it"""
        o = [k for k in range(3) if k != axis]; v1 = val + inward * depth; lo, hi = min(val, v1), max(val, v1)
        s.rect(axis, v1, a0, a1, b0, b1, -inward, part, piece, zone)
        for oi, (c0, c1, cx0, cx1) in ((0, (a0, a1, b0, b1)), (1, (b0, b1, a0, a1))):
            ax_ = o[oi]; other = o[1 - oi]; rng = {axis: (lo, hi), other: (cx0, cx1)}
            for v, sg in ((c0, 1), (c1, -1)):
                kk = [k for k in range(3) if k != ax_]; s.rect(ax_, v, *rng[kk[0]], *rng[kk[1]], sg, part, piece, zone)
    def prism(s, prof, z0, z1, part, piece, zone, caps=(True, True), sides=None):
        """convex plan profile (x, y) extruded z0..z1; sides = indices of the edges to emit (all by default)"""
        P = np.asarray(prof, float); c = P.mean(0); k = len(P)
        if caps[0]: s.poly([[x, y, z0] for x, y in P], (0, 0, -1), part, piece, zone)
        if caps[1]: s.poly([[x, y, z1] for x, y in P], (0, 0, 1), part, piece, zone)
        for i in range(k):
            if sides is not None and i not in sides: continue
            a, b = P[i], P[(i + 1) % k]; m = (a + b) / 2; h = np.r_[m - c, 0.0]
            s.poly([[a[0], a[1], z0], [b[0], b[1], z0], [b[0], b[1], z1], [a[0], a[1], z1]], h, part, piece, zone)
    def cyl(s, c, r, z0, z1, part, piece, zone, k=12):
        s.prism([(c[0] + r * math.cos(t), c[1] + r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, k, endpoint=False)], z0, z1, part, piece, zone)
CFG = {'A': {'leaf': (878.0, 882.0), 'RY': -221.5, 'wiper': ((PX0, 877.95), (882.05, PX1)), 'fin': ((PX0, 878.35), (881.65, PX1)), 'post': ((877.3, 877.9), (882.1, 882.7)),
             'trim': {'proud': 0.3, 'w': 3.5, 'zone': 'alloy', 'piece': 'dh_a_frame_plate'}},
       'B': {'leaf': (878.4, 881.6), 'face': (877.8, 882.2), 'RY': -223.45, 'wiper': ((PX0, 877.75), (882.25, PX1)), 'fin': ((PX0, 878.35), (881.65, PX1)), 'post': ((877.75, 878.3), (881.7, 882.25)),
             'trim': {'proud': 1.2, 'w': 5.0, 'zone': 'liner_tech', 'piece': 'dh_b_casing'}},
       'common': {'skin': SK, 'pocketInnerX': [PX0, PX1], 'pocketBackY': PYB, 'headChannelZ': HZ, 'opening': [OY0, OY1, 0.0, OZ1], 'leafClosedY': [LY0, LY1], 'leafZ': [LZ0, LZ1], 'travel': TRAVEL}}
PULL = (-236.0, -232.0, 95.0, 125.0); WIN = (-278.0, -264.0, 112.0, 176.0)
def frame(o, c):
    """fixed: lips, pocket + head + receiving channel lining, rail, wipers, fins, floor guide posts, trim / casing (both faces)"""
    RY = c['RY']
    for xa, xb in ((XV, PX0), (PX1, XH)):
        o.rect(1, OY0, xa, xb, 0.0, OZ1, 1, IC, 'dh_jamb_lip', 'alloy')                     # mouth lips look into the opening (+y)
        o.rect(1, OY1, xa, xb, 0.0, OZ1, -1, IC, 'dh_jamb_lip', 'alloy')                    # receiving lips look into the opening (-y)
        o.rect(2, OZ1, xa, xb, OY0, OY1, -1, IC, 'dh_jamb_lip', 'alloy')                    # head lips look down
    for xw, sg in ((PX0, 1), (PX1, -1)):                                                     # channel walls look into the slot
        o.rect(0, xw, PYB, OY0, 0.0, HZ, sg, IC, 'dh_pocket', 'liner_tech')
        o.rect(0, xw, OY0, RY, OZ1, HZ, sg, IC, 'dh_head_channel', 'liner_tech')
        o.rect(0, xw, OY1, RY, 0.0, OZ1, sg, IC, 'dh_receiver', 'alloy')
    o.rect(2, HZ, PX0, PX1, PYB, RY, -1, IC, 'dh_head_channel', 'liner_tech')
    o.rect(1, PYB, PX0, PX1, 0.0, HZ, 1, IC, 'dh_pocket', 'liner_tech')
    o.rect(1, RY, PX0, PX1, 0.0, HZ, -1, IC, 'dh_receiver', 'alloy')
    o.box((879.3, PYB + 0.5, 202.0), (880.7, RY - 0.5, HZ), IC, 'dh_track_rail', 'alloy', skip=((2, 1),))
    for (xa, xb), sk in zip(c['wiper'], ((0, -1), (0, 1))): o.box((xa, -316.4, 4.5), (xb, -315.05, OZ1), IC, 'dh_mouth_wiper', 'gasket', skip=(sk,))
    for (xa, xb), sk in zip(c['fin'], ((0, -1), (0, 1))): o.box((xa, OY1, 0.0), (xb, -224.0, OZ1), IC, 'dh_receiver_fin', 'gasket', skip=(sk, (2, -1)))
    if c is CFG['A']: o.cyl((880.0, -222.2), 1.25, 0.1, OZ1, IC, 'dh_receiver_seal_rnd', 'gasket')     # bulb seal, front at y -223.45, back let 0.7 into the channel bottom
    for xa, xb in c['post']: o.box((xa, -317.5, 0.0), (xb, -315.3, 4.0), IC, 'dh_floor_guide', 'graphite', skip=((2, -1),))
    t = c['trim']; pr, w = t['proud'], t['w']
    for xs, xo, sk in ((XV, XV - pr, (0, 1)), (XH, XH + pr, (0, -1))):
        lo, hi = min(xs, xo), max(xs, xo)
        o.box((lo, OY0 - w, 0.0), (hi, OY0, OZ1 + w), IC, t['piece'], t['zone'], skip=(sk, (2, -1)))
        o.box((lo, OY1, 0.0), (hi, OY1 + w, OZ1 + w), IC, t['piece'], t['zone'], skip=(sk, (2, -1)))
        o.box((lo, OY0, OZ1), (hi, OY1, OZ1 + w), IC, t['piece'], t['zone'], skip=(sk, (1, -1), (1, 1)))
def leaf_A(o):
    x0, x1 = 878.0, 882.0
    prof = [(x0, LY0), (x1, LY0), (x1, -226.2), (881.4, -224.4), (880.6, LY1), (879.4, LY1), (878.6, -224.4), (x0, -226.2)]
    o.prism(prof, LZ0, LZ1, DH, 'dh_a_fold', 'door', sides=(0, 2, 3, 4, 5, 6))             # top / bottom caps, trailing edge, the folded nose
    for xv, sg, inw in ((x0, -1, 1), (x1, 1, -1)):
        o.holed(0, xv, LY0, -226.2, LZ0, LZ1, [PULL], sg, DH, 'dh_a_skin', 'door')
        o.recess(0, xv, inw, *PULL, 1.2, DH, 'dh_a_pull', 'graphite')
def leaf_B(o):
    x0, x1 = 878.4, 881.6
    prof = [(x0, LY0 + 0.4), (x0 + 0.4, LY0), (x1 - 0.4, LY0), (x1, LY0 + 0.4), (x1, -224.7), (x1 - 0.4, -224.3), (x0 + 0.4, -224.3), (x0, -224.7)]
    o.prism(prof, LZ0, LZ1, DH, 'dh_b_edge', 'door', sides=(0, 1, 2, 4, 5, 6))
    for xv, sg, inw in ((x0, -1, 1), (x1, 1, -1)):
        o.holed(0, xv, LY0 + 0.4, -224.7, LZ0, LZ1, [PULL, WIN], sg, DH, 'dh_b_skin', 'door')
        o.recess(0, xv, inw, *PULL, 1.0, DH, 'dh_b_pull', 'graphite')
    o.box((879.2, -224.3, 0.8), (880.8, LY1, 201.3), DH, 'dh_b_edge_seal', 'gasket', skip=((1, -1),))
    ya, yb, za, zb = WIN; L = 0.8
    FO = (ya - 2.0, yb + 2.0, za - 2.0, zb + 2.0); FI = (ya + L, yb - L, za + L, zb - L)          # frame outer edge 2.0 outside the cut-out, inner edge laps 0.8 over it
    for xs, xf, xg, sg in ((x0, 877.8, 879.7, -1), (x1, 882.2, 880.3, 1)):            # per face: retaining frame (skin -> face) and glazing bead (skin -> glass); backs lie on skin / glass
        lo, hi = min(xs, xf), max(xs, xf); bl, bh = min(xs, xg), max(xs, xg)
        o.holed(0, xf, FO[0], FO[1], FO[2], FO[3], [FI], sg, DH, 'dh_b_win_frame', 'alloy')
        o.rect(2, FO[2], lo, hi, FO[0], FO[1], -1, DH, 'dh_b_win_frame', 'alloy'); o.rect(2, FO[3], lo, hi, FO[0], FO[1], 1, DH, 'dh_b_win_frame', 'alloy')
        o.rect(1, FO[0], lo, hi, FO[2], FO[3], -1, DH, 'dh_b_win_frame', 'alloy'); o.rect(1, FO[1], lo, hi, FO[2], FO[3], 1, DH, 'dh_b_win_frame', 'alloy')
        for (x_lo, x_hi, pc, zn) in ((lo, hi, 'dh_b_win_frame', 'alloy'), (bl, bh, 'dh_b_win_bead', 'gasket')):     # the inner returns look into the clear opening
            o.rect(2, FI[2], x_lo, x_hi, FI[0], FI[1], 1, DH, pc, zn); o.rect(2, FI[3], x_lo, x_hi, FI[0], FI[1], -1, DH, pc, zn)
            o.rect(1, FI[0], x_lo, x_hi, FI[2], FI[3], 1, DH, pc, zn); o.rect(1, FI[1], x_lo, x_hi, FI[2], FI[3], -1, DH, pc, zn)
    o.box((879.7, ya, za), (880.3, yb, zb), GL, 'dh_b_pane', 'glass')
def build(tag):
    o = Out()
    if tag in ('A', 'B'): frame(o, CFG[tag]); (leaf_A if tag == 'A' else leaf_B)(o)
    return o.F
def assemble(F, drop):
    keep = np.ones(len(D0['n']), bool); keep[drop] = False; idx = np.flatnonzero(keep)
    pts = [D0['pts'][off0[f]:off0[f + 1]] for f in idx] + [V for V, *_ in F]
    out = {'n': np.r_[D0['n'][idx], [len(V) for V, *_ in F]].astype(D0['n'].dtype), 'pts': np.concatenate(pts),
           'part': np.r_[D0['part'][idx].astype(str), [p for _, p, _, _ in F]], 'piece': np.r_[D0['piece'][idx].astype(str), [p for _, _, p, _ in F]],
           'zone': np.r_[D0['zone'][idx].astype(str), [z for *_, z in F]], 'isNew': np.r_[np.zeros(len(idx), bool), np.ones(len(F), bool)]}
    return out
def moved(D, dy):
    Q = D['pts'].copy(); off = np.r_[0, np.cumsum(D['n'])]; mv = (D['part'] == DH) | (np.char.startswith(D['piece'].astype(str), 'dh_b_pane'))
    for f in np.flatnonzero(mv): Q[off[f]:off[f + 1], 1] += dy
    return dict(D, pts=Q)
REP = {'now': {'dropped': [], 'faces': 0}}
SETS = {}
for tag in ('now', 'A', 'B'):
    F = build(tag); drop = DROP if tag != 'now' else []; Dt = assemble(F, drop) if tag != 'now' else {k: D0[k] for k in KEYS}
    if tag == 'now': Dt = dict(Dt, isNew=np.zeros(len(D0['n']), bool))
    SETS[tag] = Dt; SETS[tag + '_half'] = moved(Dt, -HALF); SETS[tag + '_near'] = moved(Dt, -NEAR)
    if tag != 'now': SETS[tag + '_open'] = moved(Dt, -TRAVEL); REP[tag] = {'dropped': [int(f) for f in drop], 'faces': len(F), 'tris': int(sum(len(V) - 2 for V, *_ in F)),
                                                                          'pieces': {p: sum(1 for _, _, q, _ in F if q == p) for p in sorted({q for _, _, q, _ in F})}}
for tag, Dt in SETS.items():
    os.makedirs(j(W, tag, 'data'), exist_ok=True); np.savez_compressed(j(W, tag, 'data', 'pieces.npz'), **Dt)
LAY = {'note': 'helm door study (Claude); UE cm, left-handed', 'cfg': CFG, 'pull': PULL, 'window': WIN, 'oldLeaf': OLD_LEAF, 'oldJamb': OLD_JAMB, 'tags': REP,
       'poses': {'half': -HALF, 'open': -TRAVEL, 'near': -NEAR}, 'eyeR2': [790.0, -300.0, 162.0]}
json.dump(LAY, open(j(W, 'layout.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('DH_LAYOUT', json.dumps({k: (v.get('faces'), v.get('tris')) for k, v in REP.items()}))
