# TL26 prep glovebox glove ports, two directions (Claude). Base = the cumulative SM_TL26_Interior_Sample of candidate-archive-cassette-faces-b (rack faces B kept).
# Both ports (axis along X, operator on -X; centres y 363.5 / 399.5, z 101; front panel x 599.2..600.0, panel hole r 8.4) lose their old press ring, sleeve and front cuff
# (prep_glovebox_port_press_rnd, _port_sleeve_rnd, _cuff_rnd); the gloves (prep_glovebox_glove_in_rnd, _glove_rnd, _glove_hand) are kept face for face, so the bore
# (r 6.85) and the glove pose stay. The new rubber starts on the glove's own front ring (x 597.1, r 6.85, 16 points every 22.5 deg) and runs outwards.
#   A = folded metal press ring: the rubber cuff turns out over the sleeve end and lies flat on the panel; a pressed ring (0.2 sheet) with a folded lip clamps it there,
#       8 bolt heads; the rolled rubber bead shows inside the ring lip and a rubber rim shows outside the ring.
#   B = split clamp: a spigot with a front bead stands out of the panel on a bolted base flange; the cuff is drawn over the spigot and held by a two-half clamp band,
#       hinged on the side between the ports, closed on the outer side by a short catch lying against the panel (the yellow lever = what the hand releases).
# Usage: python g1_layout.py <ship pieces.npz (rack faces B)> <out dir>   -> <out>/<A|B>/data/pieces.npz, <out>/layout.json
import sys, os, json, math
import numpy as np
NPZ, OUT = sys.argv[1:3]; D = np.load(NPZ); part = D['part'].astype(str); piece = D['piece'].astype(str); zone = D['zone'].astype(str); n_ = D['n']; off = np.r_[0, np.cumsum(n_)]; pts = D['pts']
PT = 'SM_TL26_Interior_Sample'; OLD = ['prep_glovebox_port_press_rnd', 'prep_glovebox_port_sleeve_rnd', 'prep_glovebox_cuff_rnd']
DROP = (part == PT) & np.isin(piece, OLD); assert DROP.sum() == 96 + 128 + 64, DROP.sum()
PORTS = [(363.5, 101.0, 0.0, math.pi), (399.5, 101.0, math.pi, 0.0)]          # centre y, z, hinge angle, catch angle (angle from +Y towards +Z); hinges face each other
WALL, RB = 599.2, 6.85
F_ = []
def face(P, pc, zn): F_.append((np.asarray(P, float), pc, zn))
def V(yc, zc, x, r, t): return (x, yc + r * math.cos(t), zc + r * math.sin(t))
def revolve(yc, zc, prof, counts, pc, zn, flip, t0=0.0, t1=2 * math.pi):
    """surface of revolution of an open or closed profile [(x, r)]; counts[i] = segments of ring i (equal, or doubling between rings); full turn or [t0, t1]"""
    full = abs((t1 - t0) - 2 * math.pi) < 1e-9; R = []
    for (x, r), c in zip(prof, counts):
        k = c if full else c + 1; R.append([V(yc, zc, x, r, t0 + (t1 - t0) * j / c) for j in range(k)])
    for i in range(len(prof) - 1):
        a, b = R[i], R[i + 1]; ca, cb = counts[i], counts[i + 1]
        if ca == cb:
            for j in range(ca):
                j2 = (j + 1) % len(a); q = [a[j], b[j], b[j2], a[j2]]; face(q[::-1] if flip else q, pc, zn)
        else:
            small, big, sw = (a, b, False) if ca < cb else (b, a, True); cs = min(ca, cb)
            for j in range(cs):
                s0, s1 = small[j], small[(j + 1) % len(small)]; o0, o1, o2 = big[2 * j], big[2 * j + 1], big[(2 * j + 2) % len(big)]
                for t in ([s0, o0, o1], [s0, o1, s1], [o1, o2, s1]):
                    t = t if not sw else [t[0], t[2], t[1]]; face(t[::-1] if flip else t, pc, zn)
    return R
def solid_rev(yc, zc, poly, cnt, pc, zn, t0=0.0, t1=2 * math.pi):
    """closed profile polygon revolved (full turn, or a sector with end caps); faces turned so the solid's volume is positive"""
    n0 = len(F_); full = abs((t1 - t0) - 2 * math.pi) < 1e-9; prof = list(poly) + [poly[0]]; R = revolve(yc, zc, prof, [cnt] * len(prof), pc, zn, False, t0, t1)
    if not full:
        for end in (0, -1):
            ring = [R[i][end] for i in range(len(poly))]; face(ring if end == 0 else ring[::-1], pc, zn)
    vol = sum(np.dot(f[0][0], np.cross(f[0][i], f[0][i + 1])) / 6 for f in F_[n0:] for i in range(1, len(f[0]) - 1))
    if vol < 0:
        for k in range(n0, len(F_)): F_[k] = (F_[k][0][::-1], F_[k][1], F_[k][2])
def hexhead(yc, zc, r, t, x0, x1, w, pc, zn):
    cy, cz = yc + r * math.cos(t), zc + r * math.sin(t); n0 = len(F_)
    prof = [(cy + w / 2 * math.cos(a), cz + w / 2 * math.sin(a)) for a in np.arange(6) * math.pi / 3 + math.pi / 6]
    for i in range(6):
        (ya, za), (yb, zb) = prof[i], prof[(i + 1) % 6]; face([(x0, ya, za), (x0, yb, zb), (x1, yb, zb), (x1, ya, za)], pc, zn)
    face([(x0, y, z) for y, z in prof][::-1], pc, zn); face([(x1, y, z) for y, z in prof], pc, zn)
    vol = sum(np.dot(f[0][0], np.cross(f[0][i], f[0][i + 1])) / 6 for f in F_[n0:] for i in range(1, len(f[0]) - 1))
    if vol < 0:
        for k in range(n0, len(F_)): F_[k] = (F_[k][0][::-1], F_[k][1], F_[k][2])
def block(yc, zc, t, r0, r1, h0, h1, x0, x1, pc, zn):
    """box in the port's local frame: radial r0..r1 along angle t, tangential h0..h1, axial x0..x1"""
    er = np.array([0, math.cos(t), math.sin(t)]); et = np.array([0, -math.sin(t), math.cos(t)]); c = np.array([0, yc, zc]); n0 = len(F_)
    P = lambda x, r, h: c + np.array([x, 0, 0]) + r * er + h * et
    for q in ([(x0, r0, h0), (x0, r0, h1), (x0, r1, h1), (x0, r1, h0)], [(x1, r0, h0), (x1, r1, h0), (x1, r1, h1), (x1, r0, h1)], [(x0, r0, h0), (x1, r0, h0), (x1, r0, h1), (x0, r0, h1)],
              [(x0, r1, h0), (x0, r1, h1), (x1, r1, h1), (x1, r1, h0)], [(x0, r0, h0), (x0, r1, h0), (x1, r1, h0), (x1, r0, h0)], [(x0, r0, h1), (x1, r0, h1), (x1, r1, h1), (x0, r1, h1)]):
        face([P(*v) for v in q], pc, zn)
    vol = sum(np.dot(f[0][0], np.cross(f[0][i], f[0][i + 1])) / 6 for f in F_[n0:] for i in range(1, len(f[0]) - 1))
    if vol < 0:
        for k in range(n0, len(F_)): F_[k] = (F_[k][0][::-1], F_[k][1], F_[k][2])
def build_A():
    for yc, zc, th, tc in PORTS:
        rub = [(597.10, RB), (596.85, 7.00), (596.68, 7.35), (596.66, 7.75), (596.78, 8.08), (597.00, 8.28), (597.25, 8.35), (598.55, 8.35), (598.95, 8.75), (598.95, 10.30), (WALL - 0.01, 10.30)]
        revolve(yc, zc, rub, [16] + [32] * (len(rub) - 1), 'glove_port_A_cuff', 'gasket', True)
        solid_rev(yc, zc, [(598.70, 7.60), (601.20, 7.60), (601.20, 8.20), (598.70, 8.20)], 32, 'glove_port_A_sleeve', 'alloy')       # inside the panel's 16-gon hole (r 8.4, inscribed 8.24)
        ring = [(598.90, 9.60), (598.65, 9.60), (598.65, 9.35), (597.40, 8.70), (597.20, 8.52), (597.30, 8.42), (597.55, 8.52), (598.85, 9.15), (598.85, 9.40), (598.90, 9.40)]   # panel band only z 90.5..111.7
        solid_rev(yc, zc, ring, 48, 'glove_port_A_ring', 'ring')
        for k in range(6): hexhead(yc, zc, 9.30, math.radians(30 + 60 * k), 598.34, 598.70, 0.50, 'glove_port_A_bolt', 'gasket')      # let into the ring
    return {'ring': 'pressed ring r 8.42..9.6, sheet 0.2, flange on the cuff at x 598.85, folded lip to x 597.20 over the rolled bead', 'cuffRimOutsideRingCm': 0.70, 'bolts': 6}
def build_B():
    for yc, zc, th, tc in PORTS:
        solid_rev(yc, zc, [(601.20, 7.60), (597.30, 7.60), (597.30, 8.70), (597.60, 8.70), (597.75, 8.20), (601.20, 8.20)], 32, 'glove_port_B_spigot', 'alloy')
        solid_rev(yc, zc, [(WALL - 0.01, 8.35), (598.90, 8.35), (598.90, 10.30), (WALL - 0.01, 10.30)], 48, 'glove_port_B_base', 'alloy')
        for k in range(6): hexhead(yc, zc, 9.95, th + math.radians(30 + 60 * k), 598.60, 598.92, 0.62, 'glove_port_B_bolt', 'gasket')      # let into the base 0.02
        rub = [(597.10, RB), (596.90, 7.00), (596.75, 7.40), (596.75, 8.40), (596.90, 8.85), (597.15, 9.00), (598.70, 9.00), (598.80, 8.90), (598.80, 8.40)]
        revolve(yc, zc, rub, [16] + [32] * (len(rub) - 1), 'glove_port_B_cuff', 'gasket', True)
        band = [(597.65, 9.05), (598.45, 9.05), (598.45, 9.75), (597.65, 9.75)]; gh, gc = 0.03, 0.10
        for a0, a1 in ((th + gh, th + math.pi - gc), (th + math.pi + gc, th + 2 * math.pi - gh)): solid_rev(yc, zc, band, 24, 'glove_port_B_clamp', 'ring', a0, a1)
        block(yc, zc, th, 9.55, 10.55, -0.55, 0.55, 597.60, 598.50, 'glove_port_B_hinge', 'alloy')                 # hinge knuckle block across the joint
        for s in (-1, 1): block(yc, zc, tc, 9.55, 10.95, s * 0.12 if s > 0 else -0.47, 0.47 if s > 0 else -0.12, 597.70, 598.40, 'glove_port_B_ear', 'ring')    # the two catch ears
        block(yc, zc, tc, 11.20, 13.20, -1.00, 1.00, 598.85, WALL - 0.01, 'glove_port_B_catchbase', 'alloy')                 # catch base on the panel
        block(yc, zc, tc, 10.40, 12.80, -0.70, 0.70, 598.30, 598.62, 'glove_port_B_catch', 'rail')                          # short catch lever lying against the panel
    return {'clamp': 'two halves r 9.05..9.75, x 597.65..598.45, hinge between the ports, catch on the outer side', 'spigot': 'r 7.6..8.2, front bead r 8.7 at x 597.3', 'baseBolts': 6}
LAY = {}
for ver, fn in (('A', build_A), ('B', build_B)):
    F_.clear(); info = fn(); keep = ~DROP
    np.savez_compressed(os.path.join(os.makedirs(os.path.join(OUT, ver, 'data'), exist_ok=True) or os.path.join(OUT, ver, 'data'), 'pieces.npz'), n=np.r_[n_[keep], [len(f[0]) for f in F_]],
                        pts=np.concatenate([pts[np.concatenate([np.arange(off[f], off[f + 1]) for f in np.flatnonzero(keep)])]] + [f[0] for f in F_]), part=np.r_[part[keep], [PT] * len(F_)],
                        piece=np.r_[piece[keep], [f[1] for f in F_]], zone=np.r_[zone[keep], [f[2] for f in F_]], isNew=np.r_[np.zeros(keep.sum(), bool), np.ones(len(F_), bool)])
    P = np.concatenate([f[0] for f in F_]); info.update({'newFaces': len(F_), 'newTriangles': int(sum(len(f[0]) - 2 for f in F_)), 'frontMostX': round(float(P[:, 0].min()), 3)}); LAY[ver] = info
LAY['dropped'] = {'pieces': OLD, 'faces': int(DROP.sum()), 'triangles': int(sum(n_[f] - 2 for f in np.flatnonzero(DROP)))}; LAY['boreRadiusCm'] = RB
json.dump(LAY, open(os.path.join(OUT, 'layout.json'), 'w', encoding='utf-8', newline='\n'), indent=1); print(json.dumps(LAY, indent=1))
