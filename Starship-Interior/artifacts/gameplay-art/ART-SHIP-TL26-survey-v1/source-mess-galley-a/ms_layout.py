# TL26 mess table + galley, two directions (Claude). Base = the current cumulative ship (Interior_Crew 33f0efbb of candidate-rest-cabin-bunks-a, bunks A kept).
# Now (P0 greybox, SM_TL26_Interior_Crew, duty room port side): mess_table (alloy box x 440..560, y -405..-335, z 69..74) on mess_table_leg (14 x 13 column at
# (500, -370)), mess_bench under the port window (kept), galley (liner box x 600..682, y -446..-388, z 0..92 with an alloy top), galley_upper (liner box x 600..682,
# y -434..-400, z 140..190, standing 6..23 cm off the curved wall). The port wall (liner) bulges to y -466 at z 85.
# Both versions replace mess_table, mess_table_leg, galley and galley_upper (bench, window, door and bunks unchanged) and share:
#   galley carcass  liner prism x 600..682 whose back follows the wall (+0.5), toe recess 8 x 10, two door fronts (bulkhead, 0.8 shadow gaps) under a graphite finger-pull
#                   channel; counter top alloy slab 4 cm (z 88..92) from the wall to y -386 (4 cm over the carcass) with a rounded front fiddle lip (z 93.4)
#   upper cabinet   liner prism whose back follows the wall (closes the 6..23 cm gap), rounded bottom front edge, two door fronts over a graphite pull channel
#   table           a folded alloy top: 1.2 skin, 4.5 cm turned-down edge (z 69.5..74), rounded corners (5 wall side, 9 aisle side) and a rounded top edge; console
#                   pedestal (12 -> 9 cm) on a graphite deck plate with four bolts, a spider plate under the skin and two knee braces along x (out of the bench knee space)
#   A short stop  : hot meal tray in a graphite warming well let into the counter (through hole 50 x 40, flange on the top, tray rim on the flange, two dividers); a cup
#                   basket on the galley end facing the table, at the reach of the setting, with a lidded cup in it; one place setting kept clear on the table by a thin
#                   gasket mat at the galley end of the bench side
#   B handover    : one removable restraint tray (ceramic) with a support skirt that drops inside a rubber dock frame and a 2 cm overhang that the fingers take at the
#                   two open ends of the frame; stowed on the counter dock with knife / fork / spoon held in a side bay under a graphite clip bar; the same dock frame on
#                   the table at the bench side, galley end, so the tray goes from one to the other
# Usage: python ms_layout.py <base pieces.npz> <out dir>   -> <out>/<A|B>/data/pieces.npz, <out>/layout.json
import sys, os, json, math
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import r3_kit as G
import ms_kit as M
NPZ, OUT = sys.argv[1:3]; D = np.load(NPZ); part = D['part'].astype(str); piece = D['piece'].astype(str); zone = D['zone'].astype(str); n_ = D['n']; off = np.r_[0, np.cumsum(n_)]; pts = D['pts']
PT = 'SM_TL26_Interior_Crew'
DROPSET = ('mess_table', 'mess_table_leg', 'galley', 'galley_upper')
DROP = np.array([part[f] == PT and piece[f] in DROPSET for f in range(len(n_))]); assert DROP.sum() == 6 + 10 + 5 + 6, DROP.sum()
lin = np.flatnonzero((part == PT) & (piece == 'liner')); W = set()
for f in lin:
    Q = pts[off[f]:off[f + 1]]
    if Q[:, 0].min() >= 590 and Q[:, 0].max() <= 745 and Q[:, 1].max() < -380: W.update((round(float(p[1]), 4), round(float(p[2]), 4)) for p in Q if 0 <= p[2] <= 230)
W = sorted(W, key=lambda p: p[1]); WZ = np.array([p[1] for p in W]); WY = np.array([p[0] for p in W]); assert np.all(np.diff(WZ) > 0), W
wall = lambda z: float(np.interp(z, WZ, WY))
def wall_pts(z0, z1, o):
    """wall polyline between z0 and z1 (ascending), offset o into the room (+y)"""
    return [(wall(z0) + o, z0)] + [(y + o, z) for y, z in zip(WY, WZ) if z0 < z < z1] + [(wall(z1) + o, z1)]
def galley_shared(top_hole):
    # carcass: CCW (y, z) profile, prism along x
    back = wall_pts(-0.6, 88.2, 0.5)
    prof = [(-398.0, -0.6), (-398.0, 10.0), (-390.0, 10.0), (-390.0, 88.2)] + back[::-1]
    prof = [np.array(p) for p in prof]
    if G.area2(prof) < 0: prof = prof[::-1]
    if top_hole is None: G.prism(600.0, 682.0, prof, 'galley_carcass', 'liner', PT)
    else:                                                                              # the well needs room: the middle bay drops to z 78.5 behind a 4.5 cm front rail
        G.prism(600.0, top_hole[0] - 0.5, prof, 'galley_carcass', 'liner', PT); G.prism(top_hole[1] + 0.5, 682.0, prof, 'galley_carcass', 'liner', PT)
        mid = [(-398.3, -0.4), (-398.3, 9.8), (-390.4, 9.8), (-390.4, 87.8), (-394.5, 87.8), (-394.5, 78.5)] + wall_pts(-0.4, 78.5, 0.8)[::-1]      # no plane shared with the side parts
        mid = [np.array(p) for p in mid]
        if G.area2(mid) < 0: mid = mid[::-1]
        G.prism(top_hole[0] - 1.0, top_hole[1] + 1.0, mid, 'galley_carcass_mid', 'liner', PT)
    for x0, x1 in ((601.0, 640.6), (641.4, 681.0)): G.box(x0, x1, -390.2, -388.8, 12.0, 80.0, 'galley_door', 'bulkhead', PT)
    G.box(601.0, 681.0, -390.2, -389.4, 80.8, 86.0, 'galley_pull', 'graphite', PT)
    M.slab_hole(599.0, 683.0, wall(92.0) + 0.5, -386.0, 88.0, 92.0, 'galley_top', 'alloy', PT, hole=top_hole)
    lip = M.fil([(-389.4, 91.9), (-386.3, 91.9), (-386.3, 93.4), (-389.4, 93.4)], [0.0, 0.0, 1.0, 1.0], 3); G.prism(599.5, 682.5, lip, 'galley_top_lip_rnd', 'alloy', PT)
    # upper cabinet
    up = [(-400.0, 140.0), (-400.0, 190.0)] + wall_pts(140.0, 190.0, 0.5)[::-1]
    up = [np.array(p) for p in up]
    if G.area2(up) < 0: up = up[::-1]
    R = [2.5 if (abs(p[0] + 400) < 1e-6 and abs(p[1] - 140) < 1e-6) else (1.2 if abs(p[0] + 400) < 1e-6 else 0.0) for p in up]
    G.prism(600.0, 682.0, M.fil(up, R, 4), 'galley_upper_body', 'liner', PT)
    for x0, x1 in ((601.0, 640.6), (641.4, 681.0)): G.box(x0, x1, -400.2, -399.0, 145.0, 188.0, 'galley_upper_door', 'bulkhead', PT)
    G.box(601.0, 681.0, -400.2, -399.4, 141.4, 144.2, 'galley_upper_pull', 'graphite', PT)
TX0, TX1, TY0, TY1 = 440.0, 560.0, -405.0, -335.0; TC = (500.0, -370.0)
def table_shared():
    rect = M.rrect(TX0, TX1, TY0, TY1); R = [5.0, 5.0, 9.0, 9.0]                      # corners: (x0,y0) (x1,y0) wall side, (x1,y1) (x0,y1) aisle side
    M.ringsolid(rect, R, [(-1.2, 72.8), (-1.2, 69.5), (0.0, 69.5), (0.0, 73.4), (-0.25, 73.83), (-0.6, 74.0)], 'mess_top_rnd', 'alloy', PT, k=4)
    cx, cy = TC
    M.ringsolid(M.rrect(cx - 17, cx + 17, cy - 13, cy + 13), [3.0] * 4, [(0.0, -0.1), (0.0, 0.9), (-0.5, 1.2)], 'mess_foot_plate', 'graphite', PT, k=2)
    for dx in (-12.5, 12.5):
        for dy in (-9.0, 9.0): M.ringsolid(M.rrect(cx + dx - 1.1, cx + dx + 1.1, cy + dy - 1.1, cy + dy + 1.1), [1.1] * 4, [(0.0, 1.0), (0.0, 1.7), (-0.3, 1.9)], 'mess_foot_bolt', 'alloy', PT, k=1)
    M.ringsolid(M.rrect(cx - 6, cx + 6, cy - 6, cy + 6), [2.5] * 4, [(0.0, 1.0), (-1.5, 71.8)], 'mess_pedestal_rnd', 'console', PT, k=3)
    M.ringsolid(M.rrect(cx - 30, cx + 30, cy - 8, cy + 8), [3.0] * 4, [(0.0, 71.6), (0.0, 72.9)], 'mess_spider', 'graphite', PT, k=2)
    for s in (-1, 1): G.sweep([(cx + s * 3.6, cy, 50.0), (cx + s * 26.0, cy, 71.75)], 1.1, 4, 'mess_brace', 'graphite', PT, B=(0.0, 1.0, 0.0))
LAY = {'wall': {'z': WZ.tolist(), 'y': WY.tolist()}, 'table': {'x': [TX0, TX1], 'y': [TY0, TY1], 'top': 74.0, 'edgeBottom': 69.5, 'skin': 1.2, 'pedestal': TC},
       'galley': {'x': [599.0, 683.0], 'front': -386.0, 'top': 92.0, 'lip': 93.4, 'carcassFront': -390.0, 'upper': {'front': -400.0, 'z': [140.0, 190.0]}}}
for ver in ('A', 'B'):
    G.F_.clear()
    if ver == 'A':
        HOLE = (614.0, 664.0, -438.0, -398.0); galley_shared(HOLE); table_shared(); hx0, hx1, hy0, hy1 = HOLE; rect = M.rrect(*HOLE)
        M.ringsolid(rect, [2.0] * 4, [(-0.3, 79.0), (-0.3, 91.9), (1.8, 91.9), (1.8, 92.5), (-0.9, 92.5), (-0.9, 79.6)], 'galley_well', 'graphite', PT, k=3)
        M.ringsolid(rect, [3.0] * 4, [(-1.4, 86.0), (-1.4, 92.45), (0.6, 92.45), (0.6, 93.1), (0.3, 93.4), (-2.0, 93.4), (-2.0, 86.6)], 'galley_meal_tray_rnd', 'ring', PT, k=3)
        for xd in (hx0 + 17.0, hx0 + 33.0): G.box(xd - 0.3, xd + 0.3, hy0 + 1.9, hy1 - 1.9, 86.5, 91.6, 'galley_meal_divider', 'ring', PT)
        cc = (593.8, -400.0)
        M.ringsolid(M.rrect(cc[0] - 5, cc[0] + 5, cc[1] - 5, cc[1] + 5), [5.0] * 4, [(0.0, 84.0), (0.0, 89.0), (-0.6, 89.0), (-0.6, 84.8)], 'galley_cup_basket_rnd', 'alloy', PT, k=6)
        G.box(598.0, 600.2, cc[1] - 3.0, cc[1] + 3.0, 84.5, 87.5, 'galley_cup_arm', 'alloy', PT)
        M.ringsolid(M.rrect(cc[0] - 4.1, cc[0] + 4.1, cc[1] - 4.1, cc[1] + 4.1), [4.1] * 4, [(-0.6, 84.7), (0.0, 95.0), (-0.35, 95.0), (-0.9, 85.3)], 'galley_cup_rnd', 'liner_lab', PT, k=6)
        M.ringsolid(M.rrect(cc[0] - 4.3, cc[0] + 4.3, cc[1] - 4.3, cc[1] + 4.3), [4.3] * 4, [(0.0, 94.8), (0.0, 95.9), (-1.2, 96.5)], 'galley_cup_lid_rnd', 'graphite', PT, k=6)
        M.ringsolid(M.rrect(515.0, 555.0, -401.0, -371.0), [3.0] * 4, [(0.0, 73.9), (0.0, 74.2), (-0.3, 74.3)], 'mess_place_mat', 'gasket', PT, k=2)
        LAY['A'] = {'well': {'hole': HOLE, 'tubBottom': 79.0, 'flange': [91.9, 92.5]}, 'mealTray': {'rim': 93.4, 'floor': 86.6, 'dividersX': [hx0 + 17.0, hx0 + 33.0]},
                    'cup': {'centre': cc, 'basket': [84.0, 89.0], 'cupTop': 95.0, 'lidTop': 96.5}, 'placeMat': {'x': [515.0, 555.0], 'y': [-401.0, -371.0], 'top': 74.3}}
    else:
        galley_shared(None); table_shared()
        def dock(xc, yc, ztop, tag):
            """rubber dock frame around a 45 x 33 opening centred at (xc, yc), resting on a surface at ztop; ends open in the middle (11 cm) for the fingers"""
            x0, x1, y0, y1 = xc - 22.5, xc + 22.5, yc - 16.5, yc + 16.5; z0, z1 = ztop - 0.1, ztop + 1.1
            M.rbar('x', x0 - 1.2, x1 + 1.2, y0 - 1.2, y0, z0, z1, 0.5, tag + '_dock', 'gasket', PT); M.rbar('x', x0 - 1.2, x1 + 1.2, y1, y1 + 1.2, z0, z1, 0.5, tag + '_dock', 'gasket', PT)
            for xa, xb in ((x0 - 1.15, x0), (x1, x1 + 1.15)):                                 # end bars a hair inside and lower: no plane shared with the long bars
                for ya, yb in ((y0 - 0.1, yc - 5.5), (yc + 5.5, y1 + 0.1)): M.rbar('y', ya, yb, xa, xb, z0 - 0.05, z1 - 0.05, 0.5, tag + '_dock', 'gasket', PT)
            return (x0, x1, y0, y1)
        DC = dock(639.0, -416.5, 92.0, 'galley'); DT = dock(531.5, -387.0, 74.0, 'mess')
        tx, ty = 639.0, -416.5; trect = M.rrect(tx - 22.1, tx + 22.1, ty - 16.1, ty + 16.1)
        M.ringsolid(trect, [2.5] * 4, [(0.0, 91.95), (0.0, 94.2), (1.6, 94.2), (2.0, 98.2), (1.6, 98.6), (1.1, 98.6), (0.8, 95.0)], 'galley_tray_rnd', 'ceramic', PT, k=3)
        iy0 = ty - 16.1 - 0.8; iy1 = ty + 16.1 + 0.8; ix0 = tx - 22.1 - 0.8; ix1 = tx + 22.1 + 0.8            # tray inner walls (r 0.8 at the floor)
        yb = iy0 + 11.2
        G.box(ix0 - 0.1, ix1 + 0.1, yb - 0.4, yb + 0.4, 94.9, 97.4, 'galley_tray_bay_wall', 'ceramic', PT)
        # cutlery in the bay (y iy0 .. yb), lying on the floor (z 95.0) along x; handles sit 0.05 into the floor, heads 0.03, tines 0.01 (no shared bottom plane)
        def utensil(y, head, tag):
            hx0_, hx1_ = tx - 14.0, tx + 2.0
            G.prism(hx0_, hx1_, M.fil([(y - 0.7, 94.95), (y + 0.7, 94.95), (y + 0.7, 95.75), (y - 0.7, 95.75)], [0.0, 0.0, 0.35, 0.35], 2), tag + '_handle', 'ring', PT)
            if head == 'knife': G.box(hx1_ - 0.3, hx1_ + 10.5, y - 0.8, y + 0.8, 94.97, 95.2, tag + '_blade', 'ring', PT)
            elif head == 'fork':
                G.box(hx1_ - 0.3, hx1_ + 3.0, y - 1.1, y + 1.1, 94.97, 95.25, tag + '_neck', 'ring', PT)
                for dy in (-0.8, 0.0, 0.8): G.box(hx1_ + 2.8, hx1_ + 7.8, y + dy - 0.22, y + dy + 0.22, 94.99, 95.22, tag + '_tine', 'ring', PT)
            else: M.ringsolid(M.rrect(hx1_ - 0.3, hx1_ + 6.2, y - 1.6, y + 1.6), [1.6] * 4, [(0.0, 94.97), (0.0, 95.45), (-0.25, 95.45), (-0.25, 95.2)], tag + '_bowl', 'ring', PT, k=3)
        for y, h in ((iy0 + 1.9, 'knife'), (iy0 + 4.6, 'fork'), (iy0 + 7.8, 'spoon')): utensil(y, h, 'galley_cutlery_' + h)
        G.box(tx - 7.5, tx - 4.5, iy0 + 0.15, iy0 + 10.45, 96.0, 96.6, 'galley_tray_clip', 'graphite', PT)        # clip bar 0.25 over the handles
        for yy in (iy0 + 0.6, iy0 + 10.0): G.box(tx - 7.2, tx - 4.8, yy - 0.4, yy + 0.4, 94.96, 96.1, 'galley_tray_clip_post', 'graphite', PT)
        LAY['B'] = {'dockGalley': {'opening': DC, 'top': 93.1, 'fingerGapCm': 11.0}, 'dockTable': {'opening': DT, 'top': 75.1, 'fingerGapCm': 11.0},
                    'tray': {'skirt': [tx - 22.1, tx + 22.1, ty - 16.1, ty + 16.1], 'skirtBottom': 91.95, 'overhangUnderside': 94.2, 'overhangCm': 1.6, 'rimTop': 98.6, 'floor': 95.0, 'bayY': [iy0, yb]},
                    'clearanceInDockCm': 0.4}
    LAY[ver]['newFaces'] = len(G.F_); LAY[ver]['newTriangles'] = int(sum(len(f[0]) - 2 for f in G.F_))
    keep = ~DROP; os.makedirs(os.path.join(OUT, ver, 'data'), exist_ok=True)
    np.savez_compressed(os.path.join(OUT, ver, 'data', 'pieces.npz'), n=np.r_[n_[keep], [len(f[0]) for f in G.F_]],
                        pts=np.concatenate([pts[np.repeat(keep, n_)]] + [np.asarray(f[0], float) for f in G.F_]), part=np.r_[part[keep], [f[3] for f in G.F_]],
                        piece=np.r_[piece[keep], [f[1] for f in G.F_]], zone=np.r_[zone[keep], [f[2] for f in G.F_]], isNew=np.r_[np.zeros(keep.sum(), bool), np.ones(len(G.F_), bool)])
LAY['dropped'] = {'faces': int(DROP.sum()), 'triangles': int(sum(n_[f] - 2 for f in np.flatnonzero(DROP))), 'pieces': list(DROPSET)}
json.dump(LAY, open(os.path.join(OUT, 'layout.json'), 'w', encoding='utf-8', newline='\n'), indent=1, default=lambda o: o.item() if hasattr(o, 'item') else list(o) if isinstance(o, tuple) else str(o))
print(json.dumps({k: v for k, v in LAY.items() if k != 'wall'}, default=str)[:2500])
