# TL26 rest cabin wash cell, two directions (Claude). Base = the current cumulative ship (Interior_Crew 5063baba of candidate-lobby-lockers-b).
# Now (P0 greybox): wash_cell, a closed liner box x -194.4..-100, y -190..-97, z -0.6..200 in the aft starboard corner of the rest cabin: back 1.6 off bulkhead_machinery
# (x -196), starboard side 3.6..23 cm off the curved starboard liner (y -93.39 at z 0, -74 at z 85, -100.26 at z 183) and through it above z ~170.
# From R3 (wc_cams.py) the forward face x -100 is the one a standing player sees (86..99 % of its samples visible from x 60..160 on R3, 26..38 deg off its normal); the port face y -190 only from the
# bunk end, and it faces the machinery door approach. So both versions put the basin on the forward face and the user stands in the open floor in front of it,
# facing aft (a grating stand pad x -97.5..-44, y -168..-116 marks the place). Both keep the old plan (x >= -196.1, y >= -190, starboard to the liner) and height 200.
#   A  compact niche set into a wet wall: the whole cell becomes a flush wall unit (front face x -100, top 200, toe recess 8 x 10 under it) with one niche
#      y -170..-114, z 72..156, 34 deep (liner_tech reveals and back). In it a ceramic trough basin, rim 84, 2 cm proud of the face; its floor falls 3.5 cm from the
#      front to a black slot drain along the back; the alloy spout comes out of the niche back at z 124 and turns down over the bowl (graphite nozzle, 32 cm above
#      the rim); a yellow push valve beside it.
#   B  one-piece shallow basin with side splash boards: a wet-wall chase x -196.1..-148 (liner_tech front) full height; in front of it a light moulded basin
#      (liner_lab) x -148..-100, y -176..-106, rim 86, floor falling 2 cm from the front to a round drain near the back, with two splash boards moulded on its
#      sides (2 cm, top falling from z 152 at the chase to 108 at the front, rounded nose); a bulkhead cabinet under it (front 4 behind the lip, toe recess
#      8 x 10) and a cheek closing the pocket between the starboard board and the curved wall; the spout comes out of the chase at z 121 (nozzle 26 cm above the rim),
#      push valve beside it.
# Usage: python -B wc_layout.py <base pieces.npz> <out dir>   -> <out>/<A|B>/data/pieces.npz, <out>/layout.json
import sys, os, json, math
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import r3_kit as G
import ms_kit as M
NPZ, OUT = sys.argv[1:3]; D = np.load(NPZ); part = D['part'].astype(str); piece = D['piece'].astype(str); zone = D['zone'].astype(str); n_ = D['n']; off = np.r_[0, np.cumsum(n_)]; pts = D['pts']
PT = 'SM_TL26_Interior_Crew'
DROP = (part == PT) & (piece == 'wash_cell'); assert DROP.sum() == 5, DROP.sum()
W = set()
for f in np.flatnonzero((part == PT) & (piece == 'liner')):
    Q = pts[off[f]:off[f + 1]]
    if Q[:, 0].min() >= -190 - 1e-6 and Q[:, 0].max() <= 20 + 1e-6 and Q[:, 1].min() > -240: W.update((round(float(p[1]), 4), round(float(p[2]), 4)) for p in Q if p[2] <= 205.0 + 1e-6)
W = sorted(W, key=lambda p: p[1]); WZ = np.array([p[1] for p in W]); WY = np.array([p[0] for p in W]); assert len(W) == 7 and np.all(np.diff(WZ) > 0), W
wall = lambda z: float(np.interp(z, WZ, WY))
def wall_side(z0, z1, o):
    """starboard wall between z0 and z1 (ascending), o into the liner (+y)"""
    return [(wall(z0) + o, z0)] + [(y + o, z) for y, z in zip(WY, WZ) if z0 < z < z1] + [(wall(z1) + o, z1)]
def ccw(P):
    P = [np.array(p, float) for p in P]
    return P[::-1] if G.area2(P) < 0 else P
def prism_y(y0, y1, prof, pc, zn, pt):
    """prism along y of a CCW (x, z) profile"""
    i0 = len(G.F_); G.prism(y0, y1, prof, pc, zn, pt)
    for i in range(i0, len(G.F_)):
        P, a, b, c = G.F_[i]; G.F_[i] = (P[:, [1, 0, 2]][::-1].copy(), a, b, c)
def zones_from(i0, zn):
    for i in range(i0, len(G.F_)):
        P, a, b, c = G.F_[i]; G.F_[i] = (P, a, zn, c)
def solid_x(x0, x1, prof, pc, zside, zfront, zback, pt):
    """prism along x of a CCW (y, z) profile with its own zones for the sides and the two caps"""
    G.loft([x0, x1], [prof, prof], pc, zside, pt, caps=(False, False)); G.cap(prof, x1, pc, zfront, pt, False); G.cap(prof, x0, pc, zback, pt, True)
def holed_x(x0, x1, O, anchors, hole, pc, zside, zfront, zback, zrev, pt):
    """prism along x of the CCW (y, z) polygon O with a rectangular through hole (y0, y1, z0, z1): front / back = four regions between O's anchor corners
    (bottom-left, bottom-right, top-right, top-left) and the hole corners; outer sides; hole reveals facing into the hole"""
    y0, y1, z0, z1 = hole; H = {'BL': (y0, z0), 'BR': (y1, z0), 'TR': (y1, z1), 'TL': (y0, z1)}; iBL, iBR, iTR, iTL = anchors; n = len(O)
    def chain(a, b):
        out = [O[a]]; i = a
        while i != b: i = (i + 1) % n; out.append(O[i])
        return out
    for R in (chain(iBL, iBR) + [H['BR'], H['BL']], chain(iBR, iTR) + [H['TR'], H['BR']], chain(iTR, iTL) + [H['TL'], H['TR']], chain(iTL, iBL) + [H['BL'], H['TL']]):
        R = [np.array(p, float) for p in R]; assert G.area2(R) > 0, R
        G.cap(R, x1, pc, zfront, pt, False); G.cap(R, x0, pc, zback, pt, True)
    G.loft([x0, x1], [O, O], pc, zside, pt, caps=(False, False))
    Hc = [np.array(H[k], float) for k in ('BL', 'TL', 'TR', 'BR')]                     # clockwise: the loft's outward side faces point into the hole
    G.loft([x0, x1], [Hc, Hc], pc, zrev, pt, caps=(False, False))
def tub(rect, R, prof, pc, zn, pt, floor, k=4):
    """M.ringsolid with the last ring (the bowl floor) moved to z = floor(x): a planar falling floor"""
    rings = [[np.array([p[0], p[1], z]) for p in M.ring(rect, R, r, k)] for r, z in prof]
    r0 = rings[0]; keep = [i for i in range(len(r0)) if np.linalg.norm(r0[i] - r0[i - 1]) > 1e-6]; rings = [[rg[i] for i in keep] for rg in rings]
    for p in rings[-1]: p[2] = floor(p[0])
    n = len(rings[0]); c = np.mean([p for p in rings[0]], axis=0)
    for i in range(len(prof) - 1):
        A, B = rings[i], rings[i + 1]; (ra, za), (rb, zb) = prof[i], prof[i + 1]
        for kk in range(n):
            Q = np.array([A[kk], A[(kk + 1) % n], B[(kk + 1) % n], B[kk]]); mid = (Q[0] + Q[1]) / 2; m = mid[:2] - c[:2]; m = m / (np.linalg.norm(m) + 1e-12)
            exp = np.array([m[0] * (zb - za), m[1] * (zb - za), -(rb - ra)]); nr = np.cross(Q[1] - Q[0], Q[2] - Q[0]) + np.cross(Q[2] - Q[0], Q[3] - Q[0])
            if nr @ exp < 0: Q = Q[::-1]
            d = abs(np.dot(Q[3] - Q[0], np.cross(Q[1] - Q[0], Q[2] - Q[0]) / (np.linalg.norm(np.cross(Q[1] - Q[0], Q[2] - Q[0])) + 1e-12)))
            if d > 1e-4: G.face(Q[[0, 1, 2]], pc, zn, pt); G.face(Q[[0, 2, 3]], pc, zn, pt)
            else: G.face(Q, pc, zn, pt)
    G.face(rings[0][::-1], pc, zn, pt); G.face(rings[-1], pc, zn, pt)
def disc(x, y, r, z0, z1, pc, zn, pt): M.ringsolid(M.rrect(x - r, x + r, y - r, y + r), [r] * 4, [(0.0, z0), (0.0, z1)], pc, zn, pt, k=4)
def pad():
    G.box(-97.5, -44.0, -168.0, -116.0, -0.2, 0.8, 'wash_stand_pad', 'grating', PT)
YP = -190.0; ZT = 200.0
LAY = {'wall': {'z': WZ.tolist(), 'y': WY.tolist()}, 'now': {'box': [[-194.4, -190.0, -0.6], [-100.0, -97.0, 200.0]], 'backGapToBulkheadCm': round(-194.4 - (-196.0), 2),
       'starboardGapToWallCm': {'z0': round(wall(0.0) - (-97.0), 2), 'z85': round(wall(85.0) - (-97.0), 2), 'z170': round(wall(170.0) - (-97.0), 2)}},
       'standPad': {'x': [-97.5, -44.0], 'y': [-168.0, -116.0], 'top': 0.8}, 'user': 'stands on the pad facing aft (-x), toes under the face (toe recess)'}
for ver in ('A', 'B'):
    G.F_.clear(); L = {}
    if ver == 'A':
        HOLE = (-170.0, -114.0, 72.0, 156.0); X0F = -134.0
        O = ccw([(YP, 10.0)] + wall_side(10.0, ZT, 0.1) + [(YP, ZT)]); nO = len(O)
        solid = O; iBL = 0; iBR = 1; iTR = nO - 2; iTL = nO - 1
        holed_x(X0F, -100.0, O, (iBL, iBR, iTR, iTL), HOLE, 'wash_wall_front', 'liner', 'bulkhead', 'liner', 'liner_tech', PT)
        RR = ccw([(YP + 0.1, -0.6)] + wall_side(-0.6, ZT - 0.1, 0.2) + [(YP + 0.1, ZT - 0.1)]); solid_x(-196.1, X0F + 0.1, RR, 'wash_wall_rear', 'liner', 'liner_tech', 'liner', PT)
        KK = ccw([(YP + 0.2, -0.5)] + wall_side(-0.5, 10.1, 0.3) + [(YP + 0.2, 10.1)]); solid_x(X0F - 0.2, -108.0, KK, 'wash_kick', 'graphite', 'graphite', 'graphite', PT)
        zf = lambda x: 76.5 + 3.5 * (x + 133.8) / 35.8
        tub(M.rrect(-133.8, -98.0, -169.9, -114.1), [2.0, 3.0, 3.0, 2.0], [(0.0, 72.1), (0.0, 83.3), (-0.7, 84.0), (-1.6, 84.0), (-1.6, 78.0)], 'wash_basin_rnd', 'ceramic', PT, zf)
        G.box(-130.5, -128.0, -156.0, -128.0, zf(-130.5) - 0.6, zf(-128.0) + 0.15, 'wash_drain_slot', 'gasket', PT)
        G.sweep([(-134.5, -138.0, 124.0), (-124.5, -138.0, 124.0), (-122.0, -138.0, 121.5), (-122.0, -138.0, 117.5)], 1.2, 10, 'wash_spout_rnd', 'alloy', PT)
        G.sweep([(-122.0, -138.0, 118.1), (-122.0, -138.0, 116.0)], 1.45, 10, 'wash_spout_nozzle_rnd', 'graphite', PT)
        G.sweep([(-134.5, -122.0, 134.0), (-131.7, -122.0, 134.0)], 2.0, 12, 'wash_valve_rnd', 'rail', PT, B=(0.0, 0.0, 1.0))
        pad()
        L = {'kind': 'compact niche in a flush wet wall', 'frontX': -100.0, 'niche': {'y': [HOLE[0], HOLE[1]], 'z': [HOLE[2], HOLE[3]], 'depthCm': round(-100.0 - X0F, 1), 'widthCm': HOLE[1] - HOLE[0]},
             'basin': {'x': [-133.8, -98.0], 'y': [-169.9, -114.1], 'rim': 84.0, 'floorFrontZ': round(zf(-99.6), 2), 'floorBackZ': round(zf(-132.2), 2), 'fallCm': round(zf(-99.6) - zf(-132.2), 2), 'material': 'ceramic'},
             'drain': {'kind': 'slot along the back', 'x': [-130.5, -128.0], 'y': [-156.0, -128.0]}, 'spout': {'from': [-134.5, -138.0, 124.0], 'nozzle': [-122.0, -138.0, 116.0], 'nozzleAboveRimCm': round(116.0 - 84.0, 1)},
             'valve': [-131.7, -122.0, 134.0], 'toeRecess': {'depthCm': 8.0, 'heightCm': 10.0}}
    else:
        CH = ccw([(YP, -0.6)] + wall_side(-0.6, ZT, 0.1) + [(YP, ZT)]); solid_x(-196.1, -148.0, CH, 'wash_chase', 'liner', 'liner_tech', 'liner', PT)
        zf = lambda x: 80.0 + 2.0 * (x + 148.0) / 48.0
        tub(M.rrect(-148.1, -100.0, -176.0, -106.0), [2.0, 4.0, 4.0, 2.0], [(0.0, 78.0), (0.0, 85.3), (-0.7, 86.0), (-1.5, 86.0), (-1.5, 81.0)], 'wash_basin_rnd', 'liner_lab', PT, zf)
        FIN = M.fil(ccw([(-148.2, 77.9), (-100.6, 77.9), (-100.6, 108.0), (-148.2, 152.0)]), [0.0, 0.0, 5.0, 0.0], 4)
        prism_y(-177.6, -175.6, FIN, 'wash_splash_board', 'liner_lab', PT); prism_y(-106.4, -104.25, FIN, 'wash_splash_board', 'liner_lab', PT)
        CK = ccw([(-104.4, -0.7)] + wall_side(-0.7, 152.0, 0.2) + [(-104.4, 152.0)]); solid_x(-148.4, -100.0, CK, 'wash_cheek', 'bulkhead', 'bulkhead', 'bulkhead', PT)
        G.box(-148.3, -104.0, -175.9, -104.3, 10.0, 78.1, 'wash_cabinet', 'bulkhead', PT)
        G.box(-147.8, -112.0, -175.8, -104.2, -0.5, 10.1, 'wash_kick', 'graphite', PT)
        dx, dy = -141.0, -136.0
        disc(dx, dy, 3.4, zf(dx) - 0.6, zf(dx) + 0.1, 'wash_drain_ring_rnd', 'gasket', PT); disc(dx, dy, 2.3, zf(dx) - 0.5, zf(dx) + 0.18, 'wash_drain_grate_rnd', 'alloy', PT)
        G.sweep([(-149.0, -136.0, 121.0), (-136.0, -136.0, 121.0), (-133.0, -136.0, 118.5), (-133.0, -136.0, 113.5)], 1.2, 10, 'wash_spout_rnd', 'alloy', PT)
        G.sweep([(-133.0, -136.0, 114.1), (-133.0, -136.0, 112.0)], 1.45, 10, 'wash_spout_nozzle_rnd', 'graphite', PT)
        G.sweep([(-149.0, -120.0, 130.0), (-146.2, -120.0, 130.0)], 2.0, 12, 'wash_valve_rnd', 'rail', PT, B=(0.0, 0.0, 1.0))
        pad()
        L = {'kind': 'one-piece shallow basin with side splash boards in front of a wet-wall chase', 'chaseFrontX': -148.0,
             'basin': {'x': [-148.1, -100.0], 'y': [-176.0, -106.0], 'rim': 86.0, 'floorFrontZ': round(zf(-101.5), 2), 'floorBackZ': round(zf(-146.6), 2), 'fallCm': round(zf(-101.5) - zf(-146.6), 2), 'material': 'liner_lab'},
             'boards': {'y': [[-177.6, -175.6], [-106.4, -104.25]], 'topBackZ': 152.0, 'topFrontZ': 108.0, 'frontX': -100.6},
             'drain': {'kind': 'round, near the back', 'centre': [dx, dy], 'r': 3.4}, 'spout': {'from': [-149.0, -136.0, 121.0], 'nozzle': [-133.0, -136.0, 112.0], 'nozzleAboveRimCm': round(112.0 - 86.0, 1)},
             'valve': [-146.2, -120.0, 130.0], 'cabinet': {'frontX': -104.0, 'toeRecess': {'depthCm': 8.0, 'heightCm': 10.0}}, 'cheek': {'y0': -104.4, 'top': 152.0}}
    L['newFaces'] = len(G.F_); L['newTriangles'] = int(sum(len(f[0]) - 2 for f in G.F_)); LAY[ver] = L
    keep = ~DROP; os.makedirs(os.path.join(OUT, ver, 'data'), exist_ok=True)
    np.savez_compressed(os.path.join(OUT, ver, 'data', 'pieces.npz'), n=np.r_[n_[keep], [len(f[0]) for f in G.F_]],
                        pts=np.concatenate([pts[np.repeat(keep, n_)]] + [np.asarray(f[0], float) for f in G.F_]), part=np.r_[part[keep], [f[3] for f in G.F_]],
                        piece=np.r_[piece[keep], [f[1] for f in G.F_]], zone=np.r_[zone[keep], [f[2] for f in G.F_]], isNew=np.r_[np.zeros(keep.sum(), bool), np.ones(len(G.F_), bool)])
LAY['dropped'] = {'faces': int(DROP.sum()), 'triangles': int(sum(n_[f] - 2 for f in np.flatnonzero(DROP))), 'pieces': ['wash_cell']}
json.dump(LAY, open(os.path.join(OUT, 'layout.json'), 'w', encoding='utf-8', newline='\n'), indent=1, default=lambda o: o.item() if hasattr(o, 'item') else list(o) if isinstance(o, tuple) else str(o))
print(json.dumps({k: v for k, v in LAY.items() if k != 'wall'}, default=str)[:3000])
