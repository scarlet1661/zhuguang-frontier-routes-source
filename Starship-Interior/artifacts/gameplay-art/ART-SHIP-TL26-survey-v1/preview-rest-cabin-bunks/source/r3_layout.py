# TL26 rest cabin bunks, two directions (Claude). Base = the current cumulative ship (r3_base.py: Interior_Crew 45b3c05f of candidate-b6-r1-suit-drape).
# Now (P0 greybox, SM_TL26_Interior_Crew): bunk_lower_base (liner box x -150..50, y -446..-362, z -0.6..30), bunk_lower (mattress box z 30.4..45, y -445..-363),
# bunk_upper (box x -150..50, y -440..-362, z 128..141) floating with no support; the port wall (liner, circle r 196 about y -270 / z 85) bulges out to y -465 at z 90,
# so the old mattresses stand 12..20 cm off it. Foot end = x 50 (towards the cabin door), head end = x -150 (aft).
# Both versions replace bunk_lower and bunk_upper (the base box stays) and share:
#   - mattresses with compressed thickness 13.2, rounded edges (r 5 top / 4 bottom, 3.5 at the ends), a slight body sag (0.5), the wall side cut to the wall + 0.8;
#   - wall pads following the liner behind each mattress (offset 0.4..2.9, lower z 43.9..100, upper z 148.2..180) = the wall-side closure;
#   - made-up bedding: blanket over the mattress top and down the aisle side with a turned-down cuff, a pillow at the head.
#   A = wall-hung: upper deck plate cantilevered from the wall on three tapered graphite beams with alloy root plates on the liner and beam ends showing past the
#       aisle fascia; at the foot end one group: two alloy stiles hung between the deck end and the base end, two treads (z 48 / 96) with yellow nosings, and a yellow
#       grab hoop rising from the aisle stile over the mattress foot into the fascia.
#   B = side frames: one frame at each end (posts on the deck, rails at the base, the upper deck and a head / foot rail) carrying side beams and the upper deck; the foot
#       frame has two full-width treads between its posts (step up inside the frame), its aisle post is yellow above the deck; the aisle side of the upper bunk stays
#       open except a short head guard (x -151..-88).
# Usage: python r3_layout.py <base pieces.npz> <out dir>   -> <out>/<A|B>/data/pieces.npz, <out>/layout.json
import sys, os, json, math
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import r3_kit as G
NPZ, OUT = sys.argv[1:3]; D = np.load(NPZ); part = D['part'].astype(str); piece = D['piece'].astype(str); zone = D['zone'].astype(str); n_ = D['n']; off = np.r_[0, np.cumsum(n_)]; pts = D['pts']
PT = 'SM_TL26_Interior_Crew'
DROPSET = ('bunk_lower', 'bunk_upper')
DROP = np.array([part[f] == PT and piece[f] in DROPSET for f in range(len(n_))]); assert DROP.sum() == 5 + 6, DROP.sum()
# ---- the port wall profile (liner polyline in y, z; the same for every x of the cabin)
lin = np.flatnonzero((part == PT) & (piece == 'liner')); W = set()
for f in lin:
    Q = pts[off[f]:off[f + 1]]
    if Q[:, 0].min() >= -200 and Q[:, 0].max() <= 200 and Q[:, 1].max() < -300: W.update((round(float(p[1]), 4), round(float(p[2]), 4)) for p in Q)
W = sorted(W, key=lambda p: p[1]); WZ = np.array([p[1] for p in W]); WY = np.array([p[0] for p in W])
assert np.all(np.diff(WZ) > 0), 'wall polyline not monotonic in z'
wall = lambda z: float(np.interp(z, WZ, WY))
def wall_band(z0, z1, o0, o1):
    """CCW (y, z) profile of a band lying on the wall between z0 and z1, offsets o0..o1 into the room (+y)"""
    P = [(wall(z0), z0)] + [(y, z) for y, z in zip(WY, WZ) if z0 < z < z1] + [(wall(z1), z1)]
    # walking up the port wall the room is on the right: offset to the left with a negative distance
    a = G.offset_polyline(P, -o0); b = G.offset_polyline(P, -o1)
    prof = [np.array(p) for p in b] + [np.array(p) for p in a[::-1]]
    if G.area2(prof) < 0: prof = prof[::-1]
    return prof
X0, X1 = -148.0, 48.0                               # mattress length 196
def mattress(z0, z1, ya, pc):
    yw0, yw1 = wall(z0) + 0.8, wall(z1) + 0.8; C = [(yw0, z0), (ya, z0), (ya, z1), (yw1, z1)]; zm = (z0 + z1) / 2; yc = (ya + yw1) / 2; hw = (ya - yw1) / 2
    def warp(y, z, d):
        s = min(max((z - zm) / (z1 - zm), 0.0), 1.0); w = max(0.0, 1 - ((y - yc) / hw) ** 2); return z - 0.5 * w * s
    G.rounded_solid(X0, X1, C, [4.0, 4.0, 5.0, 5.0], 3.5, pc, 'bunk', PT, warp=warp)
    return {'x': [X0, X1], 'z': [z0, z1], 'aisleY': ya, 'wallGapCm': 0.8, 'sagCm': 0.5}
def top_at(z1, ya, y):
    """mattress top height at y (outside the rounded edges)"""
    zm_top = z1; yw1 = wall(z1) + 0.8; yc = (ya + yw1) / 2; hw = (ya - yw1) / 2; return zm_top - 0.5 * max(0.0, 1 - ((y - yc) / hw) ** 2)
def bedding(z1, ya, tag, xh, drop):
    """blanket (x -96..43) over the top and 9 cm down the aisle side, a 22 cm cuff turned down at its head end, a pillow at the head"""
    yw1 = wall(z1) + 0.8; r = 5.0
    path = [(yw1 + 4.0, top_at(z1, ya, yw1 + 4.0))]
    for y in np.linspace(yw1 + 8.0, ya - r, 9): path.append((y, top_at(z1, ya, y)))
    for a in np.linspace(90, 0, 5)[1:]: path.append((ya - r + r * math.cos(math.radians(a)), z1 - r + r * math.sin(math.radians(a))))
    path.append((ya, z1 - drop))
    def shell(o0, o1):
        a = G.offset_polyline(path, -o0); b = G.offset_polyline(path, -o1)      # walking towards the aisle the outside (up / out) is on the left of -..: use negative = right? checked by area
        prof = [np.array(p) for p in b] + [np.array(p) for p in a[::-1]]
        if G.area2(prof) < 0: prof = prof[::-1]
        return prof
    # the offset side: test which sign lifts the path off the mattress
    up = G.offset_polyline(path, 1.0)[3][1] > path[3][1]
    sg = 1.0 if up else -1.0
    def shell2(o0, o1):
        a = G.offset_polyline(path, sg * o0); b = G.offset_polyline(path, sg * o1); prof = [np.array(p) for p in a] + [np.array(p) for p in b[::-1]]
        if G.area2(prof) < 0: prof = prof[::-1]
        return prof
    G.prism(-96.0, 43.0, shell2(0.3, 1.5), 'bunk_%s_blanket' % tag, 'seat', PT)
    G.prism(-96.0, -74.0, shell2(1.55, 2.5), 'bunk_%s_blanket_cuff' % tag, 'seat', PT)
    # pillow: rounded block 32 (x) x 66 (y) x 10, its underside 0.25 into the mattress top where it is highest under it
    py0, py1 = yw1 + 8.0, yw1 + 72.0; zb = max(top_at(z1, ya, y) for y in np.linspace(py0, py1, 30)) - 0.25
    G.rounded_solid(xh, xh + 32.0, [(py0, zb), (py1, zb), (py1, zb + 10.0), (py0, zb + 10.0)], [3.0, 3.0, 4.5, 4.5], 2.5, 'bunk_%s_pillow_rnd' % tag, 'liner_lab', PT)
    return {'blanketX': [-96.0, 43.0], 'cuffX': [-96.0, -74.0], 'pillow': {'x': [xh, xh + 32.0], 'y': [round(py0, 2), round(py1, 2)], 'z': [round(zb, 2), round(zb + 10, 2)]}}
ZL0, ZL1 = 30.2, 43.4                                # lower mattress on the base top (z 30)
ZU0, ZU1 = 134.7, 147.9                              # upper mattress on the deck top (134.3..134.5)
def common(ya_l, ya_u):
    info = {'lowerMattress': None, 'upperMattress': None}
    mattress(ZL0, ZL1, ya_l, 'bunk_lower_mattress_rnd'); mattress(ZU0, ZU1, ya_u, 'bunk_upper_mattress_rnd')
    info['lowerMattress'] = {'x': [X0, X1], 'z': [ZL0, ZL1], 'aisleY': ya_l}; info['upperMattress'] = {'x': [X0, X1], 'z': [ZU0, ZU1], 'aisleY': ya_u}
    G.prism(X0, X1, wall_band(ZL1 + 0.5, 96.0, 0.4, 2.9), 'bunk_lower_wall_pad', 'bunk', PT)
    G.prism(X0, X1, wall_band(ZU1 + 1.5, 180.0, 0.4, 2.9), 'bunk_upper_wall_pad', 'bunk', PT)
    info['wallPads'] = {'lowerZ': [ZL1 + 0.5, 96.0], 'upperZ': [ZU1 + 1.5, 180.0], 'offsetCm': [0.4, 2.9]}
    info['beddingLower'] = bedding(ZL1, ya_l, 'lower', -146.0, 9.0); info['beddingUpper'] = bedding(ZU1, ya_u, 'upper', -146.0, 6.5)
    return info
def build_A():
    info = common(-364.0, -365.5); dz0, dz1 = 131.0, 134.5
    # deck plate cantilevered from the wall (0.5 off the liner), 1 cm into the fascia
    G.prism(-150.0, 50.0, [(wall(dz0) + 0.5, dz0), (-363.5, dz0), (-363.5, dz1), (wall(dz1) + 0.5, dz1)], 'bunk_upper_deck', 'bulkhead', PT)
    G.box(-150.3, 50.3, -365.0, -360.5, 130.5, 140.5, 'bunk_upper_fascia', 'alloy', PT)
    BX = (-122.0, -50.0, 22.0)
    for c in BX:
        G.prism(c - 5.0, c + 5.0, wall_band(101.0, 137.0, 0.3, 1.6), 'bunk_upper_beam_root', 'alloy', PT)
        prof = [(wall(108.0) + 1.0, 108.0), (-359.5, 125.5), (-359.5, 131.3), (wall(131.3) + 1.0, 131.3)]
        G.prism(c - 2.5, c + 2.5, prof, 'bunk_upper_beam', 'graphite', PT)
        G.box(c - 3.2, c + 3.2, -359.6, -358.7, 124.9, 131.0, 'bunk_upper_beam_end', 'alloy', PT)
    # foot-end group: stiles hung between the deck end and the base end, two treads, the grab hoop
    SY = (-364.5, -397.5)
    for sy in SY:
        G.box(50.6, 53.1, sy - 2.5, sy + 2.5, 22.0, 134.0, 'bunk_ladder_stile', 'alloy', PT)
        G.box(49.6, 51.0, sy - 2.0, sy + 2.0, 24.0, 29.0, 'bunk_ladder_foot_bracket', 'alloy', PT)          # into the base end face (x 50)
        G.box(49.6, 51.0, sy - 2.0, sy + 2.0, 131.4, 134.1, 'bunk_ladder_head_bracket', 'alloy', PT)        # into the deck end (x 50)
    for zt in (48.0, 96.0):
        G.box(49.5, 62.5, -396.0, -366.0, zt - 3.0, zt, 'bunk_ladder_tread', 'graphite', PT, skip=('+x',))
        G.box(62.5, 64.3, -396.0, -366.0, zt - 3.0, zt, 'bunk_ladder_tread', 'rail', PT, skip=('-x',))
    G.sweep([(51.85, -362.0, 132.0), (51.85, -362.0, 182.0), (30.0, -362.0, 182.0), (30.0, -362.0, 139.6)], 1.5, 8, 'bunk_ladder_grab_rnd', 'rail', PT)
    info.update({'deckZ': [dz0, dz1], 'beams': {'x': list(BX), 'rootDepthCm': round(131.3 - 108.0, 1), 'endDepthCm': round(131.3 - 125.5, 1), 'endY': -358.7},
                 'treads': {'topZ': [48.0, 96.0], 'depthCm': 14.8, 'widthCm': 30.0, 'x': [49.5, 64.3], 'y': [-396.0, -366.0]}, 'grab': {'topZ': 182.0, 'x': [30.0, 51.85], 'y': -362.0, 'tubeR': 1.5},
                 'upperUndersideZ': dz0, 'beamBottomAtAisle': 125.5})
    return info
def build_B():
    info = common(-364.0, -368.0)
    FR = {'head': (-155.6, -150.6), 'foot': (50.6, 55.6)}; YA, YW = (-368.0, -363.0), (-444.0, -439.0)
    for nm, (x0, x1) in FR.items():
        for y0, y1 in (YA, YW):
            if nm == 'foot' and (y0, y1) == YA:
                G.box(x0, x1, y0, y1, -0.3, 134.5, 'bunk_frame_post', 'alloy', PT, skip=('+z',)); G.box(x0, x1, y0, y1, 134.5, 166.0, 'bunk_frame_post', 'rail', PT, skip=('-z',))
            else: G.box(x0, x1, y0, y1, -0.3, 166.0, 'bunk_frame_post', 'alloy', PT)
        rails = [(24.0, 30.0), (127.0, 134.5), (160.0, 165.0)] + ([(78.0, 83.0)] if nm == 'head' else [])
        for z0, z1 in rails: G.box(x0 + 0.5, x1 - 0.5, YW[1] - 0.5, YA[0] + 0.5, z0, z1, 'bunk_frame_rail', 'alloy', PT)
    for zt in (48.0, 96.0):                                       # treads inside the foot frame, full width between its posts
        G.box(48.4, 56.6, YW[1] - 0.5, YA[0] + 0.5, zt - 3.0, zt, 'bunk_frame_tread', 'graphite', PT, skip=('+x',))
        G.box(56.6, 58.6, YW[1] - 0.5, YA[0] + 0.5, zt - 3.0, zt, 'bunk_frame_tread', 'rail', PT, skip=('-x',))
    # side beams between the frames (0.5 inside the post faces, 0.5 into the posts at the ends) and the deck plate on them, out to the wall
    for y0, y1 in ((YA[0] + 0.7, YA[1] - 0.7), (YW[0] + 0.7, YW[1] - 0.7)): G.box(-151.3, 51.3, y0, y1, 129.5, 134.0, 'bunk_upper_side_beam', 'graphite', PT)
    G.prism(-151.0, 51.0, [(wall(130.8) + 0.5, 130.8), (-364.0, 130.8), (-364.0, 134.3), (wall(134.3) + 0.5, 134.3)], 'bunk_upper_deck', 'bulkhead', PT)
    # short head guard on the aisle side: a post on the side beam and a rail into the head frame aisle post
    G.box(-101.0, -97.0, YA[0] + 0.5, YA[1] - 0.5, 133.8, 166.0, 'bunk_upper_guard', 'alloy', PT)
    G.box(-151.1, -98.0, YA[0] + 1.0, YA[1] - 1.0, 160.5, 164.5, 'bunk_upper_guard', 'alloy', PT)
    info.update({'frames': {k: list(v) for k, v in FR.items()}, 'postsY': {'aisle': list(YA), 'wall': list(YW)}, 'treads': {'topZ': [48.0, 96.0], 'depthCm': 10.2, 'widthCm': 76.0, 'x': [48.4, 58.6]},
                 'aisleOpening': {'x': [-97.0, 50.6], 'lengthCm': round(50.6 + 97.0, 1)}, 'headGuardX': [-151.1, -97.0], 'upperUndersideZ': 129.5, 'deckZ': [130.8, 134.3]})
    return info
LAY = {'wall': {'z': WZ.round(3).tolist(), 'y': WY.round(3).tolist()}}
for ver, fn in (('A', build_A), ('B', build_B)):
    G.F_.clear(); info = fn(); keep = ~DROP; F_ = G.F_
    os.makedirs(os.path.join(OUT, ver, 'data'), exist_ok=True)
    np.savez_compressed(os.path.join(OUT, ver, 'data', 'pieces.npz'), n=np.r_[n_[keep], [len(f[0]) for f in F_]],
                        pts=np.concatenate([pts[np.concatenate([np.arange(off[f], off[f + 1]) for f in np.flatnonzero(keep)])]] + [f[0] for f in F_]), part=np.r_[part[keep], [f[3] for f in F_]],
                        piece=np.r_[piece[keep], [f[1] for f in F_]], zone=np.r_[zone[keep], [f[2] for f in F_]], isNew=np.r_[np.zeros(keep.sum(), bool), np.ones(len(F_), bool)])
    P = np.concatenate([f[0] for f in F_]); info.update({'newFaces': len(F_), 'newTriangles': int(sum(len(f[0]) - 2 for f in F_)), 'bboxNew': [P.min(0).round(3).tolist(), P.max(0).round(3).tolist()]}); LAY[ver] = info
LAY['dropped'] = {'faces': int(DROP.sum()), 'triangles': int(sum(n_[f] - 2 for f in np.flatnonzero(DROP))), 'pieces': list(DROPSET)}
json.dump(LAY, open(os.path.join(OUT, 'layout.json'), 'w', encoding='utf-8', newline='\n'), indent=1)
print(json.dumps({k: v for k, v in LAY.items() if k != 'wall'}, indent=1)[:3000])
