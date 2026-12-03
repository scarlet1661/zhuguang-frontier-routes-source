# TL26 helm jump seat, two directions (Claude). Base = the current cumulative ship (Interior_Crew 5cfc4996 of candidate-rest-wash-cell-b).
# Now (P0 greybox): helm_jump_seat = box x 930..975, y -404..-356, z -0.6..45 and helm_jump_back = slab y -411.4..-404, z 45..105, both standing on the deck in front of
# helm_side_locker (x 900..1060, y -446..-412, z 0..58) on the port side of the helm room. Behind the locker the port liner bows out to y -466 at z 85, so above the locker top
# there is ~50 cm of air between the seat back and the hull: there is no wall to hang a seat on. Both versions therefore get the same wall mount (壁座):
#   mount   a liner_tech plate x 926..979, y -412.1..-409.4 (2.7 thick, 0.1 into the locker face), z 20..118, and a hood on the locker top closing the plate back to the liner
#           (top falling from z 118 at the plate to the liner at z 140, back 0.2 into the liner, bottom 0.1 into the locker top); two plate bolts above the seat.
# Both keep the seat width (x 931.5..973.5), the seat top z 45 and the front edge behind the old one (old y -356).
#   A  thin-shell wall-hung seat: one liner shell 1.2 thick, back upright 1.2 in front of the plate line, inner corner r 5, pan top z 41.4, front edge rolled down r 4 to z 33.6;
#      its two side folds (1.2 plates at the shell edges) run under the pan as gussets deepening to the back (bottom z 24 at the plate) and up the whole back, and end in four
#      tabs bent outward onto the plate front (z 25..39 and 92..106, two bolts each). Seat cushion 3.5 on the pan wrapping the rolled front down to z 35; back pad 3.2 z 47.5..100.
#      Under the pan the floor stays open.
#   B  folding seat on two short side arms: two alloy hinge seats on the plate (x 926.2..929.8 and 975.2..978.8, z 37..50) carry a hinge tube r 1.6 along x at (y -403.5, z 43.5);
#      two short alloy arms (2 thick, hub r 3.2 on the tube, bar z 37.4..42.4 to y -375.5) run outside the tray sides and carry it (two bolts each); liner tray 1.2 with a back lip
#      and a front lip, cushion 3.4 wrapping the front lip; a fixed back pad 3.4 on the plate z 52..86. Stowed = tray, cushion, arms and arm bolts turned 90 deg up about the tube:
#      the cushion faces the back pad (0.9 gap), the tray underside faces the room, and the two yellow catches on the plate (x 929..931.8 / 973.2..976, z 66..79) hold the arm tips.
# Usage: python -B js_layout.py <base pieces.npz> <out dir>   -> <out>/<A|Bd|Bu>/data/pieces.npz, <out>/layout.json
import sys, os, json, math
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import r3_kit as G
import ms_kit as M
NPZ, OUT = sys.argv[1:3]; D = np.load(NPZ); part = D['part'].astype(str); piece = D['piece'].astype(str); zone = D['zone'].astype(str); n_ = D['n']; off = np.r_[0, np.cumsum(n_)]; pts = D['pts']
PT = 'SM_TL26_Interior_Crew'
DROP = (part == PT) & np.isin(piece, ['helm_jump_seat', 'helm_jump_back']); assert DROP.sum() == 10, DROP.sum()
W = set()
for f in np.flatnonzero((part == PT) & (piece == 'liner')):
    Q = pts[off[f]:off[f + 1]]
    if Q[:, 0].min() >= 840 - 1e-6 and Q[:, 0].max() <= 1000 + 1e-6 and Q[:, 1].max() < -400: W.update((round(float(p[1]), 4), round(float(p[2]), 4)) for p in Q if -14 <= p[2] <= 184)
W = sorted(W, key=lambda p: p[1]); WZ = np.array([p[1] for p in W]); WY = np.array([p[0] for p in W]); assert len(W) == 6 and np.all(np.diff(WZ) > 0), W
wall = lambda z: float(np.interp(z, WZ, WY))
def ccw(P):
    P = [np.array(p, float) for p in P]
    return P[::-1] if G.area2(P) < 0 else P
def arc(c, r, a0, a1, k):
    return [(c[0] + r * math.cos(math.radians(a)), c[1] + r * math.sin(math.radians(a))) for a in np.linspace(a0, a1, k + 1)]
def thick(P, o0, o1):
    """closed (y, z) band between the polyline P offset to its left by o0 and by o1"""
    A = G.offset_polyline(P, o0) if o0 else [np.asarray(p, float) for p in P]; B = G.offset_polyline(P, o1); return ccw(list(A) + list(B)[::-1])
def px(x0, x1, prof, pc, zn): G.prism(x0, x1, ccw(prof), pc, zn, PT)
def bolt_y(x, z, y0, y1, r=0.9): G.sweep([(x, y0, z), (x, y1, z)], r, 8, 'helm_jump_bolt_rnd', 'gasket', PT, B=(0.0, 0.0, 1.0))
def bolt_x(x0, x1, y, z, r=0.9): G.sweep([(x0, y, z), (x1, y, z)], r, 8, 'helm_jump_bolt_rnd', 'gasket', PT, B=(0.0, 0.0, 1.0))
PY0, PY1 = -412.1, -409.4
def mount():
    px(926.0, 979.0, M.fil(ccw([(PY0, 20.0), (PY1, 20.0), (PY1, 118.0), (PY0, 118.0)]), [0.0, 0.6, 1.0, 0.0], 3), 'helm_jump_mount_plate', 'liner_tech')
    HB = [(wall(57.9) - 0.2, 57.9), (-411.9, 57.9), (-411.9, 117.9), (wall(140.0) - 0.2, 140.0)] + [(y - 0.2, z) for y, z in zip(WY[::-1], WZ[::-1]) if 57.9 < z < 140.0]
    px(926.1, 978.9, HB, 'helm_jump_mount_hood', 'liner_tech')
    for x in (934.0, 971.0): bolt_y(x, 113.5, PY1 - 0.1, PY1 + 0.6)
LAY = {'wall': {'z': WZ.tolist(), 'y': WY.tolist()}, 'now': {'seat': [[930.0, -404.0, -0.6], [975.0, -356.0, 45.0]], 'back': [[930.0, -411.4, 45.0], [975.0, -404.0, 105.0]]},
       'mount': {'plate': {'x': [926.0, 979.0], 'y': [PY0, PY1], 'z': [20.0, 118.0]}, 'hood': {'topAtPlateZ': 118.0, 'meetsLinerZ': 140.0, 'linerYAt140': round(wall(140.0), 2)}}}
PIV = (-403.5, 43.5)
for ver in ('A', 'B'):
    G.F_.clear(); mount(); L = {}
    if ver == 'A':
        X0, X1 = 931.5, 973.5
        S = [(-406.4, 108.0)] + arc((-401.4, 46.4), 5.0, 180.0, 270.0, 6) + arc((-366.0, 37.4), 4.0, 90.0, 0.0, 6) + [(-362.0, 33.6)]
        px(X0, X1, thick(S, 0.0, -1.2), 'helm_jump_shell', 'liner')
        FO = [(-409.3, 24.0), (-398.0, 28.0), (-372.0, 36.6), (-363.0, 36.6)] + arc((-366.0, 37.4), 3.4, 0.0, 90.0, 6) + [(-401.4, 40.8)] + arc((-401.4, 46.4), 5.6, 270.0, 180.0, 6)[1:] + [(-407.0, 107.9), (-409.3, 107.9)]
        for a, b in ((931.4, 932.6), (972.4, 973.6)): px(a, b, FO, 'helm_jump_fold', 'liner')
        for (a, b), bx in (((927.6, 931.5), 929.5), ((972.5, 977.4), 975.5)):
            for z0, z1 in ((25.0, 39.0), (92.0, 106.0)):
                px(a, b, M.fil(ccw([(-409.25, z0), (-408.05, z0), (-408.05, z1), (-409.25, z1)]), [0.0, 0.0, 0.0, 0.0], 1), 'helm_jump_tab', 'liner')
                for z in (z0 + 3.5, z1 - 3.5): bolt_y(bx, z, -408.15, -407.45)
        C = [(-400.6, 41.4)] + arc((-366.0, 37.4), 4.0, 90.0, 0.0, 6) + [(-362.0, 35.0)]
        px(933.0, 972.0, thick(C, 0.1, 3.6), 'helm_jump_cushion', 'seat')
        px(933.0, 972.0, M.fil(ccw([(-406.3, 47.5), (-403.1, 47.5), (-403.1, 100.0), (-406.3, 100.0)]), [0.0, 1.5, 1.5, 0.0], 3), 'helm_jump_back_pad', 'seat')
        L = {'kind': 'thin-shell wall-hung seat', 'shell': {'x': [X0, X1], 'thicknessCm': 1.2, 'backFaceY': -407.6, 'panTopZ': 41.4, 'frontRollRadiusCm': 4.0, 'frontBottomZ': 33.6, 'topZ': 108.0},
             'folds': {'x': [[931.4, 932.6], [972.4, 973.6]], 'gussetBottomAtPlateZ': 24.0, 'backEdgeY': -409.3, 'gapToPlateCm': 0.1}, 'tabs': {'z': [[25.0, 39.0], [92.0, 106.0]], 'bolts': 8},
             'cushion': {'thicknessCm': 3.5, 'topZ': 45.0, 'frontY': -358.4, 'wrapsDownToZ': 35.0}, 'backPad': {'y': [-406.3, -403.1], 'z': [47.5, 100.0]}, 'underPan': 'open floor'}
        keep = ~DROP; os.makedirs(os.path.join(OUT, 'A', 'data'), exist_ok=True); VER = [('A', None)]
    else:
        y0, z0 = PIV
        for xs in ((926.2, 929.8), (975.2, 978.8)): px(xs[0], xs[1], M.fil(ccw([(-409.5, 37.0), (-399.0, 37.0), (-399.0, 50.0), (-409.5, 50.0)]), [0.0, 3.0, 3.0, 0.0], 4), 'helm_jump_hinge_seat', 'alloy')
        for x in (928.0, 977.0):
            for z in (32.5, 54.5): bolt_y(x, z, PY1 - 0.1, PY1 + 0.6)
        G.sweep([(925.4, y0, z0), (979.6, y0, z0)], 1.6, 12, 'helm_jump_hinge_tube_rnd', 'alloy', PT, B=(0.0, 0.0, 1.0))
        px(933.0, 972.0, M.fil(ccw([(-409.3, 52.0), (-405.9, 52.0), (-405.9, 86.0), (-409.3, 86.0)]), [0.0, 1.5, 1.5, 0.0], 3), 'helm_jump_back_pad', 'seat')
        RS = math.hypot(-378.5 - y0, 39.9 - z0); A0 = math.degrees(math.atan2(39.9 - z0, -378.5 - y0)) + 90.0          # stud radius about the tube and its stowed angle
        HK = arc((y0, z0), 22.0, 68.0, 90.0, 8) + [(-409.5, z0 + 22.0), (-409.5, z0 + 28.6)] + arc((y0, z0), 28.6, 90.0, 68.0, 8) + arc((y0, z0), RS + 1.3, 68.0, A0 + 3.3, 8) \
            + arc((y0, z0), RS - 1.3, A0 + 3.3, 68.0, 8)
        for xs in ((926.6, 929.6), (975.4, 978.4)): px(xs[0], xs[1], HK, 'helm_jump_catch', 'rail')
        i0 = len(G.F_)
        T = [(-399.6, 38.8), (-399.6, 41.6), (-366.5, 41.6)] + arc((-366.5, 38.6), 3.0, 90.0, 0.0, 5)[1:] + [(-363.5, 36.8)]
        px(932.0, 973.0, thick(T, 0.0, -1.2), 'helm_jump_tray', 'liner')
        C = [(-398.9, 41.6), (-366.5, 41.6)] + arc((-366.5, 38.6), 3.0, 90.0, 0.0, 5)[1:] + [(-363.5, 38.0)]
        px(933.2, 971.8, thick(C, 0.1, 3.4), 'helm_jump_cushion', 'seat')
        a = math.degrees(math.asin(-1.1 / 3.2))
        AR = [(-404.5, 37.4), (-378.0, 37.4)] + arc((-378.0, 39.9), 2.5, -90.0, 90.0, 6)[1:] + [(-400.5, 42.4)] + arc((y0, z0), 3.2, a + 0.0, 180.0 - a, 10)[1:] + [(-406.5, 39.6)]
        for xs in ((929.9, 931.9), (973.1, 975.1)): px(xs[0], xs[1], AR, 'helm_jump_arm', 'alloy')
        for xa, xb in ((928.3, 930.0), (975.0, 976.7)): G.sweep([(xa, -378.5, 39.9), (xb, -378.5, 39.9)], 1.0, 10, 'helm_jump_arm_stud_rnd', 'alloy', PT, B=(0.0, 0.0, 1.0))
        for xa, xb in ((929.3, 930.0), (975.0, 975.7)):
            for y in (-391.0, -383.0): bolt_x(xa, xb, y, 39.9)
        i1 = len(G.F_)
        L = {'kind': 'folding seat on two short side arms', 'pivot': {'y': y0, 'z': z0, 'tubeRadiusCm': 1.6, 'tubeX': [925.4, 979.6]}, 'hingeSeats': {'x': [[926.2, 929.8], [975.2, 978.8]], 'z': [37.0, 50.0]},
             'arms': {'x': [[929.9, 931.9], [973.1, 975.1]], 'hubRadiusCm': 3.2, 'barZ': [37.4, 42.4], 'tipY': -375.5, 'gapToTrayCm': 0.1}, 'tray': {'x': [932.0, 973.0], 'topZ': 41.6, 'thicknessCm': 1.2, 'backLipY': -399.6, 'frontLipY': -363.5},
             'cushion': {'thicknessCm': 3.4, 'topZ': 45.0, 'frontY': -360.1, 'wrapsDownToZ': 38.0}, 'backPad': {'y': [-409.3, -405.9], 'z': [52.0, 86.0]},
             'catches': {'x': [[926.6, 929.6], [975.4, 978.4]], 'kind': 'hook with a slot cut as an arc about the hinge tube (r %.2f +- 1.3, open at 68 deg): the arm-tip stud (r 1.0) slides in as the seat folds up' % RS, 'studAt': [-378.5, 39.9]}, 'stowed': 'tray, cushion, arms and arm bolts turned +90 deg about the tube (front up)', 'movingFaces': i1 - i0}
        keep = ~DROP; VER = [('Bd', None), ('Bu', (i0, i1))]
    for tag, mv in VER:
        if mv:
            Mx = np.array([[1.0, 0, 0], [0, 0, -1.0], [0, 1.0, 0]]); t = np.array([0.0, PIV[0] + PIV[1], PIV[1] - PIV[0]])
            for i in range(*mv):
                P, a_, b_, c_ = G.F_[i]; G.F_[i] = (P @ Mx.T + t, a_, b_, c_)
        V = np.concatenate([np.asarray(f[0], float) for f in G.F_ if not f[1].startswith('helm_jump_mount')])
        L2 = dict(L, newFaces=len(G.F_), newTriangles=int(sum(len(f[0]) - 2 for f in G.F_)), bounds={'min': V.min(0).round(2).tolist(), 'max': V.max(0).round(2).tolist()})
        LAY[tag] = L2; os.makedirs(os.path.join(OUT, tag, 'data'), exist_ok=True)
        np.savez_compressed(os.path.join(OUT, tag, 'data', 'pieces.npz'), n=np.r_[n_[keep], [len(f[0]) for f in G.F_]],
                            pts=np.concatenate([pts[np.repeat(keep, n_)]] + [np.asarray(f[0], float) for f in G.F_]), part=np.r_[part[keep], [f[3] for f in G.F_]],
                            piece=np.r_[piece[keep], [f[1] for f in G.F_]], zone=np.r_[zone[keep], [f[2] for f in G.F_]], isNew=np.r_[np.zeros(keep.sum(), bool), np.ones(len(G.F_), bool)])
LAY['dropped'] = {'faces': int(DROP.sum()), 'triangles': int(sum(n_[f] - 2 for f in np.flatnonzero(DROP))), 'pieces': ['helm_jump_seat', 'helm_jump_back']}
json.dump(LAY, open(os.path.join(OUT, 'layout.json'), 'w', encoding='utf-8', newline='\n'), indent=1, default=lambda o: o.item() if hasattr(o, 'item') else list(o) if isinstance(o, tuple) else str(o))
print(json.dumps({k: (v.get('bounds'), v.get('newTriangles')) if isinstance(v, dict) and 'bounds' in v else None for k, v in LAY.items()}, default=str))
