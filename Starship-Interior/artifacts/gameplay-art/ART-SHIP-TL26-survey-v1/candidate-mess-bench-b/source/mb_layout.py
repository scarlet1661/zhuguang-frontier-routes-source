# TL26 duty room mess bench under the port window, two directions (Claude). Base = the current cumulative ship (Interior_Crew b684ae82 of candidate-mess-galley-a:
# mess table A, galley A, bunks A kept). Now (P0 greybox): mess_bench, a 'seat' box x 430..570, y -446..-412, z -0.6..45 whose back stands off the curved port
# wall (liner: y -446.61 at z 0, -459.32 at z 34.27, -466 at z 85 = the window sill; window x 440..560, z 85..190).
# Both versions replace mess_bench only and share the seat geometry: cushion top 45.0 at the front, 43.6 at the back (1.6 deg rake), seat front y -406.0 (1.0 behind the
# table edge y -405), and one back pad on the wall below the window (z 43.3..80; back face 0.1 into the liner, front 5.0 off the wall at the bottom, 7.5 at the top: a
# 3.6 deg recline on a wall that leans 7.5 deg); the back pad sits 0.3 into the cushion top: the crease closes cushion, pad and wall.
#   A  wall-hugging thin shell: one 1.0 cm moulded sheet (bulkhead grey) runs from a 4.9 cm upstand on the wall over the seat pan, rolls down the front (R 4) into the
#      apron and turns under into a 10 x 12 toe recess down to the deck; the cushion (7 on the pan) wraps the roll as a waterfall front down to z 30; two 1 cm end cheeks
#      close the shell, follow its outline 0.3 proud and rise 3.5 above the pan (2.0 around the roll): at both ends the tub rim holds the cushion end
#   B  cantilever: a folded alloy pan (1.2 skin, 4.5 turned-down lip, like the table top) on two 2.4 cm plate brackets (bulkhead grey, curved knee) bolted through
#      graphite wall plates (four alloy bolts each) to the lower wall facet; nothing reaches the deck: the floor is free from the wall to the table foot
# Usage: python mb_layout.py <base pieces.npz> <out dir>   -> <out>/<A|B>/data/pieces.npz, <out>/layout.json
import sys, os, json, math
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import r3_kit as G
import ms_kit as M
NPZ, OUT = sys.argv[1:3]; D = np.load(NPZ); part = D['part'].astype(str); piece = D['piece'].astype(str); zone = D['zone'].astype(str); n_ = D['n']; off = np.r_[0, np.cumsum(n_)]; pts = D['pts']
PT = 'SM_TL26_Interior_Crew'
DROP = (part == PT) & (piece == 'mess_bench'); assert DROP.sum() == 5, DROP.sum()
W = set()
for f in np.flatnonzero((part == PT) & (piece == 'liner')):
    Q = pts[off[f]:off[f + 1]]
    if Q[:, 0].min() >= 440 - 1e-6 and Q[:, 0].max() <= 560 + 1e-6 and Q[:, 1].max() < -400: W.update((round(float(p[1]), 4), round(float(p[2]), 4)) for p in Q if p[2] <= 85.0 + 1e-6)
W = sorted(W, key=lambda p: p[1]); WZ = np.array([p[1] for p in W]); WY = np.array([p[0] for p in W]); assert len(W) == 4 and np.all(np.diff(WZ) > 0), W
wall = lambda z: float(np.interp(z, WZ, WY))
yw = lambda z: -446.61 + (z / 34.27) * (-459.32 + 446.61)                      # lower wall facet (z 0..34.27), extrapolated a little
X0, X1 = 430.0, 570.0; SEAT_F, SEAT_R, SEAT_Y = 45.0, 43.6, -406.0
def turn(a, b, c): return (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])
def inset_edges(C, ds):
    """CCW polygon C, edge i (C[i] -> C[i+1]) moved inward by ds[i]; vertex i = meeting of edges i-1 and i"""
    C = [np.asarray(c, float) for c in C]; n = len(C); L = []
    for i in range(n):
        a, b = C[i], C[(i + 1) % n]; t = (b - a) / np.linalg.norm(b - a); L.append((a + np.array([-t[1], t[0]]) * ds[i], t))
    out = []
    for i in range(n):
        (p, u), (q, v) = L[i - 1], L[i]; s = np.linalg.solve(np.array([u, -v]).T, q - p); out.append(p + u * s[0])
    return out
def soft_prism(x0, x1, C, R, ds, re, ke, k, pc, zn, pt):
    """upholstered prism along x: the CCW profile C (corner radii R) is inset at both ends along a quarter circle of radius re, only on the edges with ds = 1
    (edges with ds = 0, the seated or mounted faces, stay put); convex corners shrink, concave corners grow with the inset"""
    if G.area2(C) < 0: raise ValueError('profile not CCW')
    n = len(C); cv = [turn(C[i - 1], C[i], C[(i + 1) % n]) > 0 for i in range(n)]; adj = [max(ds[i - 1], ds[i]) for i in range(n)]
    phis = [math.pi / 2 * j / ke for j in range(ke + 1)]
    seq = [(x0 + re * (1 - math.sin(p)), re * (1 - math.cos(p))) for p in phis[::-1]] + [(x1 - re * (1 - math.sin(p)), re * (1 - math.cos(p))) for p in phis]
    xs, prof = [], []
    for x, d in seq:
        Q = inset_edges(C, [e * d for e in ds]); Rk = [(R[i] - d * adj[i]) if cv[i] else (R[i] + d * adj[i]) for i in range(n)]
        assert all(r >= 0.1 or R[i] < 0.1 for i, r in enumerate(Rk)), (pc, Rk)
        xs.append(x); prof.append(M.fil(Q, Rk, k))
    assert len({len(p) for p in prof}) == 1, pc
    G.loft(xs, prof, pc, zn, pt, tri=True)
def sheet(S, R, t, k):
    """closed profile of a sheet of thickness t on the right of the room-side path S (room on the left); R = room-side radii; returns (profile CCW, radii)"""
    I = G.offset_polyline(S, -t); n = len(S); RI = []
    for i in range(n):
        if i in (0, n - 1): RI.append(0.0); continue
        RI.append(R[i] + t if turn(S[i - 1], S[i], S[i + 1]) > 0 else max(R[i] - t, 0.0))
    P = [np.asarray(p, float) for p in S] + [np.asarray(p, float) for p in I[::-1]]; RR = list(R) + RI[::-1]
    if G.area2(P) < 0: P, RR = P[::-1], RR[::-1]
    return M.fil(P, RR, k)
def back_pad():
    K = [(wall(43.3) - 0.1, 43.3), (wall(43.3) + 5.0, 43.3), (wall(80.0) + 7.5, 80.0), (wall(80.0) - 0.1, 80.0)]
    soft_prism(431.6, 568.4, K, [0.0, 2.0, 2.5, 0.0], [1, 1, 1, 0], 1.5, 3, 4, 'mess_bench_back_rnd', 'seat', PT)
    return {'z': [43.3, 80.0], 'faceOffWall': [5.0, 7.5], 'x': [431.6, 568.4], 'intoLinerCm': 0.1, 'intoCushionCm': 0.3,
            'faceY': {'z50': round(wall(50.0) + 5.0 + (50.0 - 43.3) / 36.7 * 2.5, 2), 'z75': round(wall(75.0) + 5.0 + (75.0 - 43.3) / 36.7 * 2.5, 2)}}
LAY = {'wall': {'z': WZ.tolist(), 'y': WY.tolist()}, 'table': {'x': [440.0, 560.0], 'edgeY': -405.0, 'top': 74.0, 'edgeBottom': 69.5}, 'window': {'x': [440.0, 560.0], 'sill': 85.0},
       'seat': {'topFront': SEAT_F, 'topRear': SEAT_R, 'frontY': SEAT_Y, 'x': [X0, X1]}}
for ver in ('A', 'B'):
    G.F_.clear(); L = {}
    L['backPad'] = back_pad()
    if ver == 'A':
        a0 = (wall(41.5) + 1.3, 41.5); a1 = (wall(36.6) + 1.3, 36.6); c = (-409.0, 38.0); a3 = (-409.0, 12.0); a4 = (-419.0, 12.0); a5 = (-419.0, -0.6)
        S = [a0, a1, c, a3, a4, a5]; RS = [0.0, 1.5, 4.0, 1.5, 1.0, 0.0]
        G.prism(430.6, 569.4, sheet(S, RS, 1.0, 5), 'mess_bench_shell_rnd', 'bulkhead', PT)
        # end cheeks: shell outline 0.3 proud, 2.0 in front of the roll, 3.5 over the pan; back 0.5 off the wall, bottom 0.1 above the shell end (no shared plane)
        E = [(wall(-0.5) + 0.5, -0.5), (-418.7, -0.5), (-418.7, 11.7), (-408.7, 11.7), (-408.7, 30.0), (-407.0, 31.5), (-407.0, 41.5), (wall(42.0) + 0.5, 42.0),
             (wall(34.27) + 0.5, 34.27), (wall(0.0) + 0.5, 0.0)]
        RE = [0.0, 0.0, 0.7, 1.8, 0.5, 0.5, 5.0, 1.0, 0.0, 0.0]
        if G.area2(E) < 0: E, RE = E[::-1], RE[::-1]
        EP = M.fil(E, RE, 5)
        for xa, xb in ((430.0, 431.0), (569.0, 570.0)): G.prism(xa, xb, EP, 'mess_bench_shell_end', 'bulkhead', PT)
        # cushion: seated 0.1 into the shell along the pan and the apron (concentric with the shell radii), waterfall front, ends rounded r 1.2 off the seated faces
        O = G.offset_polyline([a0, a1, c, a3], -0.1); P4, P5 = O[1], O[2]
        C = [(-409.1, 30.0), (SEAT_Y, 30.0), (SEAT_Y, SEAT_F), (wall(SEAT_R) + 1.2, SEAT_R), tuple(P4), tuple(P5)]
        soft_prism(431.3, 568.7, C, [1.4, 1.4, 5.5, 1.5, 1.6, 3.9], [1, 1, 1, 1, 0, 0], 1.2, 3, 5, 'mess_bench_cushion_rnd', 'seat', PT)
        L.update({'shell': {'thicknessCm': 1.0, 'path': [list(map(float, p)) for p in S], 'radii': RS, 'x': [430.6, 569.4], 'upstandTop': 41.5, 'rollR': 4.0, 'apronY': -409.0,
                            'toeRecess': {'frontY': -409.0, 'backY': -419.0, 'height': 12.0}},
                  'cheeks': {'x': [[430.0, 431.0], [569.0, 570.0]], 'overPanCm': 3.5, 'beforeRollCm': 2.0, 'proudOfShellCm': 0.3, 'topFront': 41.5, 'topRear': 42.0},
                  'cushion': {'x': [431.3, 568.7], 'onPanCm': 7.0, 'rollCm': round(SEAT_Y - (-409.1), 1), 'rollBottom': 30.0, 'endRadius': 1.2, 'seatedIntoShellCm': 0.1},
                  'floorFrontY': -419.0})
    else:
        T0 = (wall(36.6) + 0.6, 36.6); YF = -408.0
        ztop = lambda y: 36.6 + (y - T0[0]) / (YF - T0[0]) * 1.4
        U0 = (T0[0], ztop(T0[0]) - 1.2); V1 = (-409.2, ztop(-409.2) - 1.2); V2 = (-409.2, 33.5); V3 = (YF, 33.5); V4 = (YF, ztop(YF))
        PP = [U0, V1, V2, V3, V4, T0]; RP = [0.0, 0.3, 0.3, 0.3, 1.5, 0.0]
        if G.area2(PP) < 0: PP, RP = PP[::-1], RP[::-1]
        G.prism(431.0, 569.0, M.fil(PP, RP, 4), 'mess_bench_pan_rnd', 'alloy', PT)
        C = [(wall(36.6) + 1.0, ztop(wall(36.6) + 1.0) - 0.1), (SEAT_Y, ztop(SEAT_Y) - 0.1), (SEAT_Y, SEAT_F), (wall(SEAT_R) + 1.0, SEAT_R)]
        soft_prism(431.4, 568.6, C, [1.4, 1.4, 3.0, 1.5], [0, 1, 1, 1], 1.2, 3, 4, 'mess_bench_cushion_rnd', 'seat', PT)
        zun = lambda y: ztop(y) - 1.2
        z3 = 35.5
        for _ in range(4): z3 = zun(yw(z3) + 1.0) + 0.1
        BR = [(yw(6.0) + 1.0, 6.0), (-433.0, 22.0), (-413.0, 30.5), (-413.0, zun(-413.0) + 0.1), (yw(z3) + 1.0, z3)]; RB = [1.0, 20.0, 2.0, 0.0, 0.0]
        if G.area2(BR) < 0: BR, RB = BR[::-1], RB[::-1]
        BP = M.fil(BR, RB, 6)
        nrm = np.array([0.0, 34.27, 12.71]) / math.hypot(34.27, 12.71); ex = np.array([1.0, 0, 0]); ey = np.cross(nrm, ex); MR = np.c_[ex, ey, nrm]
        WPp = [(yw(3.0) - 0.1, 3.0), (yw(3.0) + 1.1, 3.0), (yw(33.0) + 1.1, 33.0), (yw(33.0) - 0.1, 33.0)]
        BX = (452.0, 548.0)
        for xc in BX:
            G.prism(xc - 1.2, xc + 1.2, BP, 'mess_bench_bracket', 'bulkhead', PT)
            G.prism(xc - 8.0, xc + 8.0, M.fil(WPp, [0.0, 0.4, 0.4, 0.0], 2), 'mess_bench_wall_plate', 'graphite', PT)
            for dx in (-5.0, 5.0):
                for zb in (9.0, 27.0):
                    i0 = len(G.F_); M.ringsolid(M.rrect(-1.0, 1.0, -1.0, 1.0), [1.0] * 4, [(0.0, -0.1), (0.0, 0.55), (-0.35, 0.8)], 'mess_bench_bolt_rnd', 'alloy', PT, k=2)
                    M.xform_from(i0, MR, np.array([xc + dx, yw(zb) + 1.1, zb]))          # on the plate front face, axis = wall normal
        L.update({'pan': {'x': [431.0, 569.0], 'skinCm': 1.2, 'lipCm': round(ztop(YF) - 33.5, 2), 'frontY': YF, 'top': [36.6, round(ztop(YF), 2)], 'rearOffWallCm': 0.6},
                  'cushion': {'x': [431.4, 568.6], 'onPanCm': round(SEAT_F - ztop(YF), 2), 'overhangCm': round(SEAT_Y - YF, 1), 'endRadius': 1.2, 'seatedIntoPanCm': 0.1},
                  'brackets': {'x': list(BX), 'plateCm': 2.4, 'front': -413.0, 'bottomAtWall': 6.0, 'kneeR': 20.0, 'intoPanCm': 0.1},
                  'wallPlates': {'size': [16.0, 30.0], 'thicknessCm': 1.2, 'intoLinerCm': 0.1, 'z': [3.0, 33.0], 'bolts': 4},
                  'floorFrontY': None, 'floorClear': 'deck free from the wall plates to the table foot (y -383)'})
    L['newFaces'] = len(G.F_); L['newTriangles'] = int(sum(len(f[0]) - 2 for f in G.F_)); LAY[ver] = L
    keep = ~DROP; os.makedirs(os.path.join(OUT, ver, 'data'), exist_ok=True)
    np.savez_compressed(os.path.join(OUT, ver, 'data', 'pieces.npz'), n=np.r_[n_[keep], [len(f[0]) for f in G.F_]],
                        pts=np.concatenate([pts[np.repeat(keep, n_)]] + [np.asarray(f[0], float) for f in G.F_]), part=np.r_[part[keep], [f[3] for f in G.F_]],
                        piece=np.r_[piece[keep], [f[1] for f in G.F_]], zone=np.r_[zone[keep], [f[2] for f in G.F_]], isNew=np.r_[np.zeros(keep.sum(), bool), np.ones(len(G.F_), bool)])
bp = LAY['A']['backPad']['faceY']
LAY['ergonomics'] = {'seatHeightFront': SEAT_F, 'seatHeightRear': SEAT_R, 'tableTopAboveSeatCm': round(74.0 - SEAT_F, 1), 'thighClearanceUnderTableEdgeCm': round(69.5 - SEAT_F, 1),
                     'seatFrontBehindTableEdgeCm': round(-405.0 - SEAT_Y, 1), 'seatDepthFromBackPadAtZ50Cm': round(SEAT_Y - bp['z50'], 1),
                     'backPadToTableEdgeCm': {'z50': round(-405.0 - bp['z50'], 1), 'z75': round(-405.0 - bp['z75'], 1)}, 'backPadBelowSillCm': 5.0,
                     'now': {'seatHeight': 45.0, 'frontY': -412.0, 'frontBehindTableEdgeCm': 7.0, 'backGapToWallAtSeatCm': round(-446.0 - wall(45.0), 1), 'depthToWallAtZ45Cm': round(-412.0 - wall(45.0), 1)}}
LAY['dropped'] = {'faces': int(DROP.sum()), 'triangles': int(sum(n_[f] - 2 for f in np.flatnonzero(DROP))), 'pieces': ['mess_bench']}
json.dump(LAY, open(os.path.join(OUT, 'layout.json'), 'w', encoding='utf-8', newline='\n'), indent=1, default=lambda o: o.item() if hasattr(o, 'item') else list(o) if isinstance(o, tuple) else str(o))
print(json.dumps({k: v for k, v in LAY.items() if k != 'wall'}, default=str)[:3000])
