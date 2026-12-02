# TL26 prep wash station drain surface, two directions (Claude). Base = the cumulative SM_TL26_Interior_Sample of candidate-glovebox-glove-ports-a.
# The wash bench: top z 90 (x 521.5..638.5, y 483.5..537.5), basin x 566..634 / y 490..531, floor z 74. The area beside the basin (x 521.5..566, the basin's right as seen from
# the B2_05 camera) had four low parallel ribs. Removed for both: prep_wash_drain_rib, the prep_wash_top quad over x 521.5..566, the basin wall at x 566.
#   A = removable drain board flush with the top: a 2.0 cm pocket in the top, a graphite board (gap 0.15 all round) whose basin end runs 1.6 cm over the basin rim and
#       rests on it; a shallow saddle groove (R 6.6) holds a core laid along x and two narrow grooves carry water, all deepening towards the basin and spilling over a drip
#       lip; a finger notch at the far end over a finger well in the pocket floor lets a gloved hand lift the board.
#   B = one folded sheet (0.25 cm): up the basin's right wall from its floor, a 0.8 cm bend at the rim, a drain deck sloping 2.3 deg down to the basin, a 0.6 cm bend up
#       into a far upstand; four pressed ribs carry the core laid across the slope; a retaining bar with three water gaps stops it rolling into the basin.
# Both show the same temporary wet core (d 12.9 cm = the ship's sample core, 22 cm long) as its own part SM_TL26_DemoCore (preview only).
# Usage: python w1_wash_layout.py <ship pieces.npz (glove ports A)> <out dir>   -> <out>/<A|B>/data/pieces.npz, <out>/layout.json
import sys, os, json, math
import numpy as np
NPZ, OUT = sys.argv[1:3]; D = np.load(NPZ); part = D['part'].astype(str); piece = D['piece'].astype(str); zone = D['zone'].astype(str); n_ = D['n']; off = np.r_[0, np.cumsum(n_)]; pts = D['pts']
PT, CORE = 'SM_TL26_Interior_Sample', 'SM_TL26_DemoCore'
def is_drop(f):
    if part[f] != PT: return False
    if piece[f] == 'prep_wash_drain_rib': return True
    P = pts[off[f]:off[f + 1]]; lo, hi = P.min(0), P.max(0)
    if piece[f] == 'prep_wash_top': return abs(lo[0] - 521.5) < 1e-6 and abs(hi[0] - 566.0) < 1e-6 and abs(lo[1] - 483.5) < 1e-6 and abs(hi[1] - 537.5) < 1e-6
    if piece[f] == 'prep_wash_basin': return abs(lo[0] - 566.0) < 1e-6 and abs(hi[0] - 566.0) < 1e-6
    return False
DROP = np.array([is_drop(f) for f in range(len(n_))]); assert DROP.sum() == 25 + 1 + 1, DROP.sum()
F_ = []
def face(P, pc, zn, pt=PT): F_.append((np.asarray(P, float), pc, zn, pt))
def earclip(Q):
    Q = [tuple(q) for q in Q]; idx = list(range(len(Q))); T = []
    cr = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    ins = lambda p, a, b, c: cr(a, b, p) >= -1e-12 and cr(b, c, p) >= -1e-12 and cr(c, a, p) >= -1e-12
    g = 0
    while len(idx) > 3 and g < 20000:
        g += 1
        for k in range(len(idx)):
            i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]; a, b, c = Q[i0], Q[i1], Q[i2]
            if cr(a, b, c) <= 1e-12: continue
            if any(ins(Q[j], a, b, c) for j in idx if j not in (i0, i1, i2)): continue
            T.append((i0, i1, i2)); idx.pop(k); break
    T.append(tuple(idx)); return T
def poly(uv, to3d, pc, zn, pt=PT, flip=False):
    """flat polygon given in 2D (u, v), CCW = facing the side to3d makes it face; ear-clipped"""
    a = 0.5 * sum(uv[i][0] * uv[(i + 1) % len(uv)][1] - uv[(i + 1) % len(uv)][0] * uv[i][1] for i in range(len(uv))); U = list(uv) if a > 0 else list(uv)[::-1]
    for t in earclip(U): tri = [to3d(*U[k]) for k in t]; face(tri[::-1] if flip else tri, pc, zn, pt)
def loft(stations, to3d, pc, zn, pt=PT, strip=None):
    """closed profiles [(u, v)] at stations s (same vertex count), joined by quads, end caps ear-clipped; turned so the volume is positive"""
    n0 = len(F_)
    for (s0, A), (s1, B) in zip(stations[:-1], stations[1:]):
        for i in range(len(A)):
            j = (i + 1) % len(A); face([to3d(s0, *A[i]), to3d(s1, *B[i]), to3d(s1, *B[j]), to3d(s0, *A[j])], pc, zn, pt)
    for end, (s, A) in ((0, stations[0]), (1, stations[-1])):
        a = 0.5 * sum(A[i][0] * A[(i + 1) % len(A)][1] - A[(i + 1) % len(A)][0] * A[i][1] for i in range(len(A))); U = A if a > 0 else A[::-1]
        tris = earclip(U) if strip is None else [t for i in range(strip - 1) for t in ((i, i + 1, len(A) - 2 - i), (i, len(A) - 2 - i, len(A) - 1 - i))]     # strip: a thin sheet profile = side 1 (strip points) + side 2 reversed; pair them
        if strip is not None and a <= 0: tris = [t[::-1] for t in tris]; U = A
        for t in tris:
            tri = [to3d(s, *U[k]) for k in t]; face(tri if end else tri[::-1], pc, zn, pt)
    vol = sum(np.dot(f[0][0], np.cross(f[0][i], f[0][i + 1])) / 6 for f in F_[n0:] for i in range(1, len(f[0]) - 1))
    if vol < 0:
        for k in range(n0, len(F_)): F_[k] = (F_[k][0][::-1],) + F_[k][1:]
X_ = lambda s, u, v: (s, u, v); Y_ = lambda s, u, v: (u, s, v)
def topq(x0, x1, y0, y1, z, pc='prep_wash_top', zn='alloy'): poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], lambda u, v: (u, v, z), pc, zn)
def wallx(x, uv, out, pc, zn='alloy'): poly(uv, lambda u, v: (x, u, v), pc, zn, flip=out < 0)      # uv = (y, z); CCW faces +x; out = +1 faces +x
def wally(y, uv, out, pc, zn='alloy'): poly(uv, lambda u, v: (u, y, v), pc, zn, flip=out > 0)      # uv = (x, z); CCW faces -y; out = +1 faces +y
def cylinder(c0, c1, r, n, pc, zn, pt):
    c0, c1 = np.asarray(c0, float), np.asarray(c1, float); a = (c1 - c0) / np.linalg.norm(c1 - c0); e1 = np.cross(a, [0, 0, 1.0]) if abs(a[2]) < 0.9 else np.cross(a, [1.0, 0, 0]); e1 /= np.linalg.norm(e1); e2 = np.cross(a, e1)
    ring = [(r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n)) for k in range(n)]; L = float(np.linalg.norm(c1 - c0))
    loft([(0.0, ring), (L, ring)], lambda s, u, v: tuple(c0 + a * s + e1 * u + e2 * v), pc, zn, pt)
R_CORE, L_CORE = 6.44, 22.0
def top_corners():                                                          # the old front / back top strips are mitred trapezoids: the removed quad also covered these two triangles
    poly([(521.5, 483.5), (566.0, 490.0), (521.5, 490.0)], lambda u, v: (u, v, 90.0), 'prep_wash_top', 'alloy'); poly([(521.5, 531.0), (566.0, 531.0), (521.5, 537.5)], lambda u, v: (u, v, 90.0), 'prep_wash_top', 'alloy')
def build_A():
    zt, zb, y0, y1, x0, x1, xr = 90.0, 88.02, 490.15, 530.85, 524.65, 567.6, 566.0
    topq(521.5, 524.5, 490.0, 531.0, zt); top_corners()                                                         # end strip beyond the pocket, the two mitre corners
    for y, o in ((490.0, 1), (531.0, -1)): wally(y, [(524.5, 88.0), (566.0, 88.0), (566.0, 90.0), (524.5, 90.0)], o, 'prep_wash_pocket')    # pocket sides (face into it)
    wallx(524.5, [(490.0, 88.0), (515.6, 88.0), (515.6, 86.4), (523.4, 86.4), (523.4, 88.0), (531.0, 88.0), (531.0, 90.0), (490.0, 90.0)], 1, 'prep_wash_pocket')
    for xa, xb, ya, yb in ((524.5, 566.0, 490.0, 515.6), (524.5, 566.0, 523.4, 531.0), (529.0, 566.0, 515.6, 523.4)): topq(xa, xb, ya, yb, 88.0, 'prep_wash_pocket')
    topq(524.5, 529.0, 515.6, 523.4, 86.4, 'prep_wash_pocket')                                                  # finger well under the notch
    wallx(529.0, [(515.6, 86.4), (523.4, 86.4), (523.4, 88.0), (515.6, 88.0)], -1, 'prep_wash_pocket'); wally(515.6, [(524.5, 86.4), (529.0, 86.4), (529.0, 88.0), (524.5, 88.0)], 1, 'prep_wash_pocket')
    wally(523.4, [(524.5, 86.4), (529.0, 86.4), (529.0, 88.0), (524.5, 88.0)], -1, 'prep_wash_pocket')
    wallx(566.0, [(490.0, 74.0), (531.0, 74.0), (531.0, 88.0), (490.0, 88.0)], 1, 'prep_wash_basin')           # basin right wall, its top lowered to the board seat
    RS, YC = 6.6, 510.5
    def prof(ds, dg, dn):
        P = [(y0, zb), (y1, zb), (y1, zt), (528.2, zt), (527.0, zt - dg), (525.8, zt), (523.0, zt), (522.4, zt - dn), (516.6, zt - dn), (516.0, zt)]
        w = math.sqrt(RS * RS - (RS - ds) ** 2); zc = zt - ds + RS
        P += [(YC + w * math.cos(math.pi * k / 16), zc - math.sqrt(max(RS * RS - (w * math.cos(math.pi * k / 16)) ** 2, 0.0))) for k in range(17)]
        P += [(495.2, zt), (494.0, zt - dg), (492.8, zt)]; return P
    dlin = lambda x, a, b: a + (b - a) * (x - x0) / (x1 - x0)
    st = [(x0, prof(1.0, 0.5, 1.4)), (528.2, prof(dlin(528.2, 1.0, 1.62), dlin(528.2, 0.5, 0.93), 0.0)), (x1, prof(1.62, 0.93, 0.0))]
    loft(st, X_, 'prep_wash_drainboard', 'graphite')
    loft([(y0 + 0.25, [(567.15, 87.0), (567.55, 87.0), (567.55, zb + 0.05), (567.15, zb + 0.05)]), (y1 - 0.25, [(567.15, 87.0), (567.55, 87.0), (567.55, zb + 0.05), (567.15, zb + 0.05)])], Y_, 'prep_wash_drainboard_lip', 'graphite')
    xa, xb = 533.0, 533.0 + L_CORE; za = zt - dlin(xa, 1.0, 1.62) + R_CORE + 0.03; zb_ = zt - dlin(xb, 1.0, 1.62) + R_CORE + 0.03
    cylinder((xa, YC, za), (xb, YC, zb_), R_CORE, 32, 'demo_core', 'liner_tech', CORE)
    return {'pocketDepthCm': 2.0, 'boardGapCm': 0.15, 'overhangOnRimCm': round(x1 - xr, 2), 'saddleDepthCm': [1.0, 1.62], 'grooveDepthCm': [0.5, 0.93], 'fingerNotchCm': [6.4, 1.4], 'fingerWellDepthCm': 1.6, 'core': 'along x in the saddle'}
def build_B():
    t, R1, R2, xl = 0.25, 0.8, 0.6, 565.875; h = t / 2; al = math.atan2(1.6, 39.0)
    C = [(xl, 74.05), (xl, 87.4)]; c1 = (xl - R1, 87.4)
    C += [(c1[0] + R1 * math.cos(th), c1[1] + R1 * math.sin(th)) for th in np.linspace(0, math.pi / 2 - al, 9)[1:]]
    E1 = C[-1]; hd = (-math.cos(al), math.sin(al)); xe = 526.3; Ls = (E1[0] - xe) / math.cos(al); E2 = (E1[0] + hd[0] * Ls, E1[1] + hd[1] * Ls); C.append(E2)
    c2 = (E2[0] + R2 * math.sin(al), E2[1] + R2 * math.cos(al)); a0 = math.atan2(E2[1] - c2[1], E2[0] - c2[0])
    C += [(c2[0] + R2 * math.cos(a0 - th), c2[1] + R2 * math.sin(a0 - th)) for th in np.linspace(0, a0 + math.pi, 9)[1:]]          # clockwise from a0 to -pi: heading +z
    C.append((C[-1][0], 91.8))
    def offs(sg):
        out = []
        for i, p in enumerate(C):
            a = np.array(C[max(i - 1, 0)]); b = np.array(C[min(i + 1, len(C) - 1)]); d = b - a; d /= np.linalg.norm(d); nl = np.array([-d[1], d[0]]); out.append(tuple(np.array(p) + sg * h * nl))
        return out
    profile = offs(1) + offs(-1)[::-1]
    y0, y1 = 490.15, 530.85; loft([(y0, profile), (y1, profile)], Y_, 'prep_wash_fold_deck', 'alloy', strip=len(C))
    deck = lambda x: E1[1] + (E1[0] - x) * math.tan(al) + h / math.cos(al)                                                   # top of the straight deck
    topq(521.5, 525.2, 490.0, 531.0, 90.0); top_corners(); wallx(525.2, [(490.0, 88.5), (531.0, 88.5), (531.0, 90.0), (490.0, 90.0)], 1, 'prep_wash_bay')
    for y, o in ((490.0, 1), (531.0, -1)): wally(y, [(525.2, 86.0), (566.0, 86.0), (566.0, 90.0), (525.2, 90.0)], o, 'prep_wash_bay')
    for yc in (496.5, 504.0, 517.0, 524.5):
        rib = lambda x: [(yc - 0.5, deck(x) - 0.05), (yc + 0.5, deck(x) - 0.05), (yc + 0.5, deck(x) + 0.35), (yc - 0.5, deck(x) + 0.35)]
        loft([(528.0, rib(528.0)), (549.0, rib(549.0))], X_, 'prep_wash_fold_rib', 'alloy')
    bx0, bx1, bh = 551.0, 552.2, 1.6
    for ya, yb in ((490.4, 499.5), (501.5, 509.5), (511.5, 519.5), (521.5, 530.6)):
        prof = [(bx0, deck(bx0) - 0.08), (bx1, deck(bx1) - 0.08), (bx1, deck(bx0) + bh), (bx0, deck(bx0) + bh)]; loft([(ya, prof), (yb, prof)], Y_, 'prep_wash_fold_stop', 'alloy')
    top = deck(bx0) + bh; dz = top - (deck(bx0) + 0.35)
    xc = bx0 - math.sqrt(R_CORE ** 2 - (R_CORE - dz) ** 2) - 0.03; zc = deck(xc) + 0.35 + R_CORE + 0.03
    cylinder((xc, 499.5, zc), (xc, 499.5 + L_CORE, zc), R_CORE, 32, 'demo_core', 'liner_tech', CORE)
    return {'sheetCm': t, 'rimBendRadiusCm': R1, 'deckSlopeDeg': round(math.degrees(al), 2), 'upstandTopZ': 91.8, 'ribs': 4, 'stopBarHeightCm': bh, 'waterGapsCm': 2.0, 'core': 'across the slope against the stop bar'}
LAY = {}
for ver, fn in (('A', build_A), ('B', build_B)):
    F_.clear(); info = fn(); keep = ~DROP
    np.savez_compressed(os.path.join(os.makedirs(os.path.join(OUT, ver, 'data'), exist_ok=True) or os.path.join(OUT, ver, 'data'), 'pieces.npz'), n=np.r_[n_[keep], [len(f[0]) for f in F_]],
                        pts=np.concatenate([pts[np.concatenate([np.arange(off[f], off[f + 1]) for f in np.flatnonzero(keep)])]] + [f[0] for f in F_]), part=np.r_[part[keep], [f[3] for f in F_]],
                        piece=np.r_[piece[keep], [f[1] for f in F_]], zone=np.r_[zone[keep], [f[2] for f in F_]], isNew=np.r_[np.zeros(keep.sum(), bool), np.ones(len(F_), bool)])
    P = np.concatenate([f[0] for f in F_ if f[3] == PT]); info.update({'newFaces': sum(1 for f in F_ if f[3] == PT), 'newTriangles': int(sum(len(f[0]) - 2 for f in F_ if f[3] == PT)), 'coreFaces': sum(1 for f in F_ if f[3] == CORE),
                                                                    'bboxNew': [P.min(0).round(3).tolist(), P.max(0).round(3).tolist()]}); LAY[ver] = info
LAY['dropped'] = {'faces': int(DROP.sum()), 'triangles': int(sum(n_[f] - 2 for f in np.flatnonzero(DROP))), 'pieces': 'prep_wash_drain_rib (25), the prep_wash_top quad x 521.5..566, the prep_wash_basin wall at x 566'}
LAY['core'] = {'diameterCm': 2 * R_CORE, 'lengthCm': L_CORE, 'part': CORE}
json.dump(LAY, open(os.path.join(OUT, 'layout.json'), 'w', encoding='utf-8', newline='\n'), indent=1); print(json.dumps(LAY, indent=1))
