# TL26 lobby lockers at the rest / duty junction, two directions (Claude). Base = the current cumulative ship (Interior_Crew f96af800 of candidate-mess-bench-b:
# bench B, table and galley A, bunks A kept). Now (P0 greybox): lobby_lockers, a liner box x 190..320, y -446..-402, z -0.6..150 on the port wall, 17.5 cm fore of
# partition_rest; its back stands off the curved liner (y -446.61 at z 0, -466 at z 85, -453.4 at z 150) and its top does not reach the wall.
# Both versions replace lobby_lockers only, keep the footprint (x 190..320, front y -402) and share the carcass:
#   end panels   2 cm liner panels whose backs follow the wall (0.1 into the liner) and whose toe is notched 8 x 10 (the side shows the kick recess)
#   top panel    2.5 cm liner cap from a 0.2 proud rounded front edge back into the liner at z 148..150.5: the cabinet top meets the wall
#   bottom       liner panel z 10.2..12 behind the doors; graphite kick plate 8 cm back (y -410.3) down to the deck
#   dividers     graphite panels behind the door gaps: the 0.8 gaps and the pull slots read dark (in B the fore side wall of the niche)
#   doors        three bays (x 192..318); flush inset bulkhead doors 2 cm thick, front y -402 = end panel fronts, 0.4 / 0.8 gaps
#   pull         folded door edge: on the opening edge the door face is cut back 2.6 cm over the hand zone and its edge returns 5 cm into the cabinet (graphite
#                flange) in front of a graphite backer: a dark vertical finger slot readable from the aisle
#   A  continuous flush doors: three full-height doors (z 12.4..147.6); pulls z 82..128: doors 0 / 1 meet with a double slot, door 2 opens at its aft edge
#   B  the bay at the door end (aft, x 192..234.7) is an open quick-grab niche z 95..148 (liner_tech floor and back, alloy sill lip 3 cm) holding one duty bag
#      (bunk fabric, 32 x 30.5 x 32.6, black webbing grab loop at the front) that comes straight out of the front; under it a flush door z 12.4..92.6 (pull z 50..88);
#      the other two doors as in A
# Usage: python ll_layout.py <base pieces.npz> <out dir>   -> <out>/<A|B>/data/pieces.npz, <out>/layout.json
import sys, os, json, math
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import r3_kit as G
import ms_kit as M
NPZ, OUT = sys.argv[1:3]; D = np.load(NPZ); part = D['part'].astype(str); piece = D['piece'].astype(str); zone = D['zone'].astype(str); n_ = D['n']; off = np.r_[0, np.cumsum(n_)]; pts = D['pts']
PT = 'SM_TL26_Interior_Crew'
DROP = (part == PT) & (piece == 'lobby_lockers'); assert DROP.sum() == 5, DROP.sum()
W = set()
for f in np.flatnonzero((part == PT) & (piece == 'liner')):
    Q = pts[off[f]:off[f + 1]]
    if Q[:, 0].min() >= 200 - 1e-6 and Q[:, 0].max() <= 300 + 1e-6 and Q[:, 1].max() < -400: W.update((round(float(p[1]), 4), round(float(p[2]), 4)) for p in Q if p[2] <= 183.0 + 1e-6)
W = sorted(W, key=lambda p: p[1]); WZ = np.array([p[1] for p in W]); WY = np.array([p[0] for p in W]); assert len(W) == 6 and np.all(np.diff(WZ) > 0), W
wall = lambda z: float(np.interp(z, WZ, WY))
def wall_pts(z0, z1, o):
    """wall polyline between z0 and z1 (ascending), offset o into the room (+y)"""
    return [(wall(z0) + o, z0)] + [(y + o, z) for y, z in zip(WY, WZ) if z0 < z < z1] + [(wall(z1) + o, z1)]
def ccw(P, R=None):
    P = [np.array(p, float) for p in P]
    if G.area2(P) < 0: P = P[::-1]; R = None if R is None else R[::-1]
    return P, R
def prism_y(y0, y1, prof, pc, zn, pt):
    """prism along y of a CCW (x, z) profile"""
    i0 = len(G.F_); G.prism(y0, y1, prof, pc, zn, pt)
    for i in range(i0, len(G.F_)):
        P, a, b, c = G.F_[i]; G.F_[i] = (P[:, [1, 0, 2]][::-1].copy(), a, b, c)
X0, X1, YF = 190.0, 320.0, -402.0; BX = [192.0, 192.0 + 126.0 / 3, 192.0 + 252.0 / 3, 318.0]; ZT = 148.0
def carcass():
    E = [(-410.0, -0.5), (-410.0, 10.0), (YF, 10.0), (YF, ZT + 0.1)] + wall_pts(-0.5, ZT + 0.1, -0.1)[::-1]
    RE = [0.0, 0.5, 1.0, 0.0] + [0.0] * (len(E) - 4)
    E, RE = ccw(E, RE); EP = M.fil(E, RE, 2)
    for xa, xb in ((X0, X0 + 2.0), (X1 - 2.0, X1)): G.prism(xa, xb, EP, 'lobby_lockers_end', 'liner', PT)
    T = [(YF + 0.2, ZT), (YF + 0.2, ZT + 2.5), (wall(ZT + 2.5) - 0.2, ZT + 2.5), (wall(ZT) - 0.2, ZT)]; RT = [0.6, 1.2, 0.0, 0.0]   # 0.2 into the liner (end panel backs sit at 0.1)
    T, RT = ccw(T, RT); G.prism(X0 - 0.2, X1 + 0.2, M.fil(T, RT, 3), 'lobby_lockers_top_rnd', 'liner', PT)
    B = [(YF - 0.3, 10.2), (YF - 0.3, 12.0), (wall(12.0) + 0.3, 12.0), (wall(10.2) + 0.3, 10.2)]; B, _ = ccw(B)
    G.prism(191.9, 318.1, B, 'lobby_lockers_bottom', 'liner', PT)
    K = [(-410.3, -0.4), (-410.3, 10.3), (-411.5, 10.3), (-411.5, -0.4)]; K, _ = ccw(K); G.prism(191.8, 318.2, K, 'lobby_lockers_kick', 'graphite', PT)
    for b in BX[1:3]:
        Dv = [(YF - 2.3, 12.1), (YF - 2.3, ZT - 0.1)] + wall_pts(12.1, ZT - 0.1, 0.3)[::-1]; Dv, _ = ccw(Dv); G.prism(b - 1.0, b + 1.0, Dv, 'lobby_lockers_divider', 'graphite', PT)   # graphite: gaps and pull slots read dark
def door(x0, x1, z0, z1, pull, zp):
    """flush door y -404..-402; pull = 'L' / 'R' (the opening edge), zp = (z0, z1) of the folded-edge finger slot"""
    a, b = zp; c = 2.6
    if pull == 'R': O = [(x0, z0), (x1, z0), (x1, a), (x1 - c, a), (x1 - c, b), (x1, b), (x1, z1), (x0, z1)]; R = [0, 0, 0.5, 0.6, 0.6, 0.5, 0, 0]
    else: O = [(x0, z0), (x1, z0), (x1, z1), (x0, z1), (x0, b), (x0 + c, b), (x0 + c, a), (x0, a)]; R = [0, 0, 0, 0, 0.5, 0.6, 0.6, 0.5]
    O, R = ccw(O, R); prism_y(YF - 2.0, YF, M.fil(O, R, 2), 'lobby_lockers_door', 'bulkhead', PT)
    xe = x1 - c if pull == 'R' else x0 + c                                                    # inner edge of the slot: the door edge returns into the cabinet here
    fx = (xe - 0.1, xe + 0.5) if pull == 'R' else (xe - 0.5, xe + 0.1)
    G.box(fx[0], fx[1], YF - 7.3, YF - 0.3, a - 0.3, b + 0.3, 'lobby_lockers_pull_fold', 'graphite', PT)   # runs 0.3 into the backer (no shared face); graphite so the slot reads dark from the aisle
    edge = x1 if pull == 'R' else x0; bx = (xe - 0.6, edge - 0.7) if pull == 'R' else (edge + 0.7, xe + 0.6)
    G.box(bx[0], bx[1], YF - 7.6, YF - 7.0, a - 1.0, b + 1.0, 'lobby_lockers_pull_backer', 'graphite', PT)
    return {'x': [round(x0, 2), round(x1, 2)], 'z': [z0, z1], 'pull': pull, 'slot': {'x': sorted([round(xe, 2), round(edge, 2)]), 'z': [a, b], 'widthCm': c, 'foldDepthCm': 5.0}}
LAY = {'wall': {'z': WZ.tolist(), 'y': WY.tolist()}, 'footprint': {'x': [X0, X1], 'frontY': YF, 'topZ': ZT + 2.5, 'topFrontY': YF + 0.2}, 'bays': BX,
       'now': {'box': [[190.0, -446.0, -0.6], [320.0, -402.0, 150.0]], 'backGapToWallMaxCm': round(-446.0 - (-466.0), 1), 'topGapToWallCm': round(-446.0 - wall(150.0), 1)}}
G_ = 0.4
for ver in ('A', 'B'):
    G.F_.clear(); carcass(); L = {'doors': []}
    if ver == 'A':
        L['doors'].append(door(BX[0] + G_, BX[1] - G_, 12.4, 147.6, 'R', (82.0, 128.0)))
    else:
        L['doors'].append(door(BX[0] + G_, BX[1] - G_, 12.4, 92.6, 'R', (50.0, 88.0)))
        Fz = [(YF - 0.3, 93.0), (YF - 0.3, 95.0), (wall(95.0) + 0.4, 95.0), (wall(93.0) + 0.4, 93.0)]; Fz, _ = ccw(Fz); G.prism(191.9, BX[1] - 0.9, Fz, 'lobby_lockers_niche_floor', 'liner_tech', PT)
        G.box(192.1, BX[1] - 1.1, -446.0, -444.0, 95.1, ZT - 0.1, 'lobby_lockers_niche_back', 'liner_tech', PT)
        M.rbar('x', 192.2, BX[1] - 1.2, YF - 2.6, YF - 0.4, 94.9, 98.0, 0.8, 'lobby_lockers_niche_lip_rnd', 'alloy', PT)
        bx0, bx1 = 197.0, 229.0
        M.ringsolid(M.rrect(bx0, bx1, -437.0, -406.5), [6.0] * 4, [(-1.2, 94.95), (0.0, 97.5), (0.0, 122.0), (-3.0, 127.0), (-5.5, 127.6)], 'lobby_duty_bag_rnd', 'bunk', PT, k=3)
        G.sweep([(205.0, -406.8, 119.0), (206.0, -403.2, 119.0), (220.0, -403.2, 119.0), (221.0, -406.8, 119.0)], 0.7, 6, 'lobby_duty_bag_loop', 'gasket', PT, B=(0.0, 0.0, 1.0))
        L['niche'] = {'x': [BX[0], round(BX[1] - 1.0, 2)], 'z': [95.0, ZT], 'openingCm': [round(BX[1] - 1.0 - BX[0], 1), ZT - 95.0], 'lipTop': 98.0, 'lipHeightCm': 3.0, 'back': -444.0,
                      'bag': {'x': [bx0, bx1], 'y': [-437.0, -406.5], 'z': [94.95, 127.6], 'loopFrontY': -403.2 + 0.7, 'liftOverLipCm': round(98.0 - 94.95, 2), 'headroomOverBagCm': round(ZT - 127.6, 1)}}
    L['doors'].append(door(BX[1] + G_, BX[2] - G_, 12.4, 147.6, 'L', (82.0, 128.0)))
    L['doors'].append(door(BX[2] + G_, BX[3] - G_, 12.4, 147.6, 'L', (82.0, 128.0)))
    L['newFaces'] = len(G.F_); L['newTriangles'] = int(sum(len(f[0]) - 2 for f in G.F_)); LAY[ver] = L
    keep = ~DROP; os.makedirs(os.path.join(OUT, ver, 'data'), exist_ok=True)
    np.savez_compressed(os.path.join(OUT, ver, 'data', 'pieces.npz'), n=np.r_[n_[keep], [len(f[0]) for f in G.F_]],
                        pts=np.concatenate([pts[np.repeat(keep, n_)]] + [np.asarray(f[0], float) for f in G.F_]), part=np.r_[part[keep], [f[3] for f in G.F_]],
                        piece=np.r_[piece[keep], [f[1] for f in G.F_]], zone=np.r_[zone[keep], [f[2] for f in G.F_]], isNew=np.r_[np.zeros(keep.sum(), bool), np.ones(len(G.F_), bool)])
LAY['dropped'] = {'faces': int(DROP.sum()), 'triangles': int(sum(n_[f] - 2 for f in np.flatnonzero(DROP))), 'pieces': ['lobby_lockers']}
json.dump(LAY, open(os.path.join(OUT, 'layout.json'), 'w', encoding='utf-8', newline='\n'), indent=1, default=lambda o: o.item() if hasattr(o, 'item') else list(o) if isinstance(o, tuple) else str(o))
print(json.dumps({k: v for k, v in LAY.items() if k != 'wall'}, default=str)[:3000])
