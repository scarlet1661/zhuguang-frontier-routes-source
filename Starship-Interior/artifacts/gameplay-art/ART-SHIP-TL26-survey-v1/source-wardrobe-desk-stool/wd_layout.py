# TL26 three-group refinement study (Claude): A / B versions of the rest cabin wardrobe, the lab record desk and the lab stool over the current cumulative ship
# (candidate-helm-jump-seat-b pieces: Interior_Crew 05c34182, Interior_Sample 91466bf9 of candidate-prep-cold-store-a). Each group replaces only its own P0 box.
#
# Group 1 wardrobe (Interior_Crew, P0 box x 60..162, y -152..-98, z 0..190, rest cabin starboard opposite the bunks). In the cumulative ship the box pokes ~7 cm through the
#   liner at its back top corner and its fore back strip sits in the neck end ring (x 132.3.., y >= -109.2); the window x 20..120 is behind its aft 60 cm.
#   Common carcass: front plane y -152 (doors flush with the end panels), back panel y -111.0..-109.4 (clear of the neck ring), aft end panel scribed to the hull curve
#   (liner line - 0.6, gasket bead along the scribe), fore end panel straight at y -110.8 (neck ring behind), top panel z 180..183 plus a 45 deg crown cap closing to the
#   liner, recessed graphite kick (6 cm) under a z 10..12 floor, alloy deck cleats on the outside of both end panels. Inside: hanging bay x 62..129 (top shelf z 170, rod
#   along y at z 164 between a back socket and a front drop socket, five garments, yellow restraint strap with end anchors and a buckle below them), shelf bay x 131..160
#   (three shelves with alloy fiddle bars), rebate stops (liner_tech) behind the door edges. Hand position: pull at the aft (bunk side) free edge, lock tongue in the aft
#   end panel strike, hinge / pivot side at the fore end panel.
#   A  one full-height light leaf 97.4 x 166.4 x 1.8, rounded (folded) edges, three exposed hinge knuckles on the fore edge; open = 90 deg, the leaf along the fore jamb
#      out to y -250 (in front of the rest door opening y -225..-315).
#   B  linked bi-fold: two leaves 48.55 wide, top track + guide pin on the aft leaf, pivot pins top / bottom at the fore jamb, fold hinges at the back corners; pull on the
#      aft leaf next to the fold; open = the two leaves back to back (3.8 thick) standing at the fore end out to y -198.75 (clear of the rest door opening).
# Group 2 lab record desk (Interior_Sample, P0 box x -4.4..58, y 260..440, top 76 against the lab aft wall x -5; lab_desk_screen x 2..8, y 300..400 faces +x, so the user
#   stands / sits at x > 58 facing aft). The screen stays (a 0.6 stand plate under it). Common: top 2.4 (z 73.6..76) x -4.6..54, y 262..438; soft arm-rest nosing (seat
#   zone) with a chamfered underside, top 76.6, front x 58.6; cable trough under the back edge; one record board 23 x 31 x 1.0 (console) with an alloy clip as the
#   scale reference; free writing area x 12..52, y 305..432.
#   A  wall cantilever: liner_tech wall rail z 54..71 over the full width, three alloy folded-plate brackets (gusset + folded bottom flange) at y 270 / 350 / 430,
#      cable gland into the trough at y 312, grommet in the top behind the screen; board dock on the top at the y 262 end (graphite cradle, back rest leaning 15 deg,
#      yellow retaining clip); floor under the desk open.
#   B  one floor-standing folded-plate leg at the y 262 end (web + front / back flanges + foot plate bolted to the deck); the record board pocket is part of that leg (an
#      inner plate, bottom ledge, yellow flip catch, board stands in it); wall rail + one end bracket at y 431 and a folded front apron (z 66..73.7) carry the rest;
#      cable rises inside the leg channel from a deck gland.
# Group 3 lab stool (Interior_Sample, P0 cylinder x 283..317, y 275..309, z 0..55, in front of analysis_bench x 334..393.4, top 90; the bench is a closed box to the
#   floor: no legs, no drawer, no knee recess). Seat top 60 (bench 90 - 30). Use position = seat centre x 282 (a 50th percentile knee 48 cm in front of the seat centre
#   ends 4 cm before the bench face); parked = pushed against the bench face.
#   A  single post: low alloy base r 21, post r 3, foot ring r 16.5 at z 24 on three spokes and a collar, hub + three gussets under a pressed pan shell (r 20, rim to
#      56.5), cushion 7.1 thick with a rounded edge r 3.
#   B  bent-tube sled: two closed side loops (runner on the deck, legs, seat rails, bends r 4), rear cross tube z 30, low footrest tube z 16 with a rubber sleeve,
#      graphite docking feet on the runner front ends (they meet the bench face when parked), rounded-square pan 37 x 35 and cushion 36 x 34, top 60.
# Usage: python -B wd_layout.py <base pieces.npz> <out dir>  -> <out>/<tag>/data/pieces.npz for tags WA WAo WB WBo DA DB SAu SAp SBu SBp, <out>/layout.json
import sys, os, json, math
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import r3_kit as G
import ms_kit as M
NPZ, OUT = sys.argv[1:3]; D = np.load(NPZ); part = D['part'].astype(str); piece = D['piece'].astype(str); zone = D['zone'].astype(str); n_ = D['n']; pts = D['pts']
IC, IS = 'SM_TL26_Interior_Crew', 'SM_TL26_Interior_Sample'
def ccw2(P):
    P = [np.asarray(p, float) for p in P]; return P[::-1] if G.area2(P) < 0 else P
def arc(c, r, a0, a1, k): return [(c[0] + r * math.cos(math.radians(a)), c[1] + r * math.sin(math.radians(a))) for a in np.linspace(a0, a1, k + 1)]
def PX(x0, x1, prof_yz, pc, zn, pt): G.prism(x0, x1, ccw2(prof_yz), pc, zn, pt)
RZ90 = np.array([[0.0, -1.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, 1.0]])
def PY(y0, y1, prof_xz, pc, zn, pt):
    """prism along y of a (x, z) profile"""
    i0 = len(G.F_); G.prism(y0, y1, ccw2([(-x, z) for x, z in prof_xz]), pc, zn, pt); M.xform_from(i0, RZ90, [0, 0, 0])
CYC = np.array([[0.0, 1.0, 0.0], [0.0, 0.0, 1.0], [1.0, 0.0, 0.0]])
def PZ(z0, z1, plan_xy, pc, zn, pt):
    """prism along z of a plan (x, y) polygon"""
    i0 = len(G.F_); G.prism(z0, z1, ccw2(plan_xy), pc, zn, pt); M.xform_from(i0, CYC, [0, 0, 0])
def BOX(x0, x1, y0, y1, z0, z1, pc, zn, pt): G.box(x0, x1, y0, y1, z0, z1, pc, zn, pt)
def circ(cx, cy): return M.rrect(cx - 0.5, cx + 0.5, cy - 0.5, cy + 0.5)
def CYL(cx, cy, r, z0, z1, pc, zn, pt, k=4): M.ringsolid(circ(cx, cy), [0.5] * 4, [(r - 0.5, z0), (r - 0.5, z1)], pc, zn, pt, k=k)
def REV(cx, cy, prof_rz, pc, zn, pt, k=4, closed=False): M.ringsolid(circ(cx, cy), [0.5] * 4, [(r - 0.5, z) for r, z in prof_rz], pc, zn, pt, k=k, closed=closed)
def TUBE(path, r, seg, pc, zn, pt, B, caps=(True, True)): G.sweep([np.asarray(p, float) for p in path], r, seg, pc, zn, pt, B=B, caps=caps)
def fillet_path(P, R, k=4):
    """polyline corners rounded with radius R (open polyline; ends kept)"""
    P = [np.asarray(p, float) for p in P]; out = [P[0]]
    for i in range(1, len(P) - 1):
        a, b, c = P[i - 1], P[i], P[i + 1]; u = (a - b) / np.linalg.norm(a - b); v = (c - b) / np.linalg.norm(c - b); ang = math.acos(max(-1, min(1, float(u @ v))))
        t = R / math.tan(ang / 2); p1, p2 = b + u * t, b + v * t; bis = (u + v) / np.linalg.norm(u + v); cc = b + bis * (R / math.sin(ang / 2))
        e1, e2 = (p1 - cc) / R, (p2 - cc) / R; w = np.cross(np.cross(e1, e2), e1); w /= np.linalg.norm(w); th = math.acos(max(-1, min(1, float(e1 @ e2))))
        for j in range(k + 1): a_ = th * j / k; out.append(cc + R * (math.cos(a_) * e1 + math.sin(a_) * w))
    out.append(P[-1]); return out
def ring_path(cx, cy, z, R, k=24):
    V = [np.array([cx + R * math.cos(2 * math.pi * j / k), cy + R * math.sin(2 * math.pi * j / k), z]) for j in range(k)]; m = (V[0] + V[1]) / 2
    return [m] + V[1:] + [V[0], m]
def rot_from(i0, pivot, deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg)); Rm = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]]); p = np.asarray(pivot, float)
    M.xform_from(i0, Rm, p - Rm @ p)
def save(tag, dropmask, info):
    keep = ~dropmask; os.makedirs(os.path.join(OUT, tag, 'data'), exist_ok=True)
    np.savez_compressed(os.path.join(OUT, tag, 'data', 'pieces.npz'), n=np.r_[n_[keep], [len(f[0]) for f in G.F_]], pts=np.concatenate([pts[np.repeat(keep, n_)]] + [np.asarray(f[0], float) for f in G.F_]),
                        part=np.r_[part[keep], [f[3] for f in G.F_]], piece=np.r_[piece[keep], [f[1] for f in G.F_]], zone=np.r_[zone[keep], [f[2] for f in G.F_]], isNew=np.r_[np.zeros(keep.sum(), bool), np.ones(len(G.F_), bool)])
    V = np.concatenate([np.asarray(f[0], float) for f in G.F_])
    LAY[tag] = dict(info, newFaces=len(G.F_), newTriangles=int(sum(len(f[0]) - 2 for f in G.F_)), bounds={'min': V.min(0).round(2).tolist(), 'max': V.max(0).round(2).tolist()},
                    droppedFaces=int(dropmask.sum()), pieces=sorted(set(f[1] for f in G.F_)))
    print(tag, LAY[tag]['newFaces'], LAY[tag]['newTriangles'], LAY[tag]['bounds'], flush=True)
LAY = {}
# ------------------------------------------------------------------------------------------------ group 1 wardrobe
DW = (part == IC) & (piece == 'wardrobe'); assert DW.sum() == 5
WL = [(-93.4, 0.0), (-80.7, 34.3), (-74.0, 85.0), (-80.7, 135.7), (-100.3, 183.0), (-115.0, 205.0), (-131.4, 223.6), (-172.0, 254.7)]           # rest cabin starboard liner line (y, z)
def wall_y(z): return float(np.interp(z, [p[1] for p in WL], [p[0] for p in WL]))
def cap_hit(z0, gap):
    """the 45 deg line z = z0 + (y + 152) meets the liner line moved by gap into the room"""
    for (ya, za), (yb, zb) in zip(WL, WL[1:]):
        ya -= gap; yb -= gap
        fa, fb = za - (z0 + ya + 152.0), zb - (z0 + yb + 152.0)
        if fa * fb <= 0 and fa != fb: t = fa / (fa - fb); return (ya + t * (yb - ya), za + t * (zb - za))
    raise RuntimeError('cap')
PW = 'wardrobe'; YF, YB0, YB1 = -152.0, -111.0, -109.4
CAPT = cap_hit(184.6, 0.7); CAPB = cap_hit(182.34, 0.7); CAPE = cap_hit(184.7, 0.6)          # crown top / underside, end panels 0.1 above the crown (no coplanar slope)
def wardrobe_carcass():
    # aft end panel: front edge, crown slope, scribed back edge along the liner (- 0.6), down to the deck
    back = [(y - 0.6, z) for y, z in WL if CAPE[1] > z]
    prof = [(YF, -0.6), (YF, 184.7), CAPE] + back[::-1] + [(wall_y(-0.6) - 0.6, -0.6)]
    prof = [p for i, p in enumerate(prof) if i == 0 or np.linalg.norm(np.subtract(p, prof[i - 1])) > 1e-6]
    PX(60.0, 62.0, prof, PW + '_end_aft', 'liner', IC)
    zt = float(np.interp(-110.8 + 0.6, [WL[4][0], WL[5][0]][::-1], [WL[4][1], WL[5][1]][::-1]))      # liner z where the liner - 0.6 reaches y -110.8
    PX(160.0, 162.0, [(YF, -0.6), (YF, 184.7), CAPE, (wall_y(205.0) - 0.6, 205.0), (-110.8, zt), (-110.8, -0.6)], PW + '_end_fore', 'liner', IC)
    TUBE([(61.0, y - 0.6, z) for y, z in WL if 34.0 <= z <= 183.0], 0.7, 6, PW + '_scribe_bead_rnd', 'gasket', IC, B=(1.0, 0.0, 0.0))
    BOX(61.95, 160.05, YB0, YB1, 11.9, 180.1, PW + '_back', 'liner_tech', IC)
    BOX(61.9, 160.1, -151.95, -109.3, 180.0, 183.0, PW + '_top', 'liner', IC)
    PX(61.88, 160.12, [(-151.92, 182.42), CAPB, CAPT, (-151.92, 184.68)], PW + '_crown', 'liner', IC)
    TUBE([(60.5, CAPT[0] - 0.3, CAPT[1] - 0.6), (161.5, CAPT[0] - 0.3, CAPT[1] - 0.6)], 0.7, 6, PW + '_crown_bead_rnd', 'gasket', IC, B=(0.0, 0.0, 1.0))
    BOX(61.85, 160.15, -151.95, -109.3, 10.0, 12.0, PW + '_floor', 'liner', IC)
    BOX(61.92, 160.08, -146.0, -144.6, -0.5, 10.1, PW + '_kick', 'graphite', IC)
    for side in ('aft', 'fore'):                                                    # deck cleats on the outside of the end panels (angle: deck flange + upright flange, two bolts)
        if side == 'aft': BOX(54.2, 60.05, -151.0, -139.0, -0.3, 0.7, PW + '_cleat', 'alloy', IC); BOX(59.3, 60.1, -150.9, -139.1, -0.2, 9.0, PW + '_cleat', 'alloy', IC); xb = 56.7
        else: BOX(161.95, 166.0, -151.0, -139.0, -0.3, 0.7, PW + '_cleat', 'alloy', IC); BOX(161.9, 162.7, -150.9, -139.1, -0.2, 9.0, PW + '_cleat', 'alloy', IC); xb = 164.4
        for y in (-148.0, -142.0): CYL(xb, y, 0.8, 0.6, 1.3, PW + '_cleat_bolt_rnd', 'gasket', IC)
    BOX(129.0, 131.0, -148.7, -109.35, 11.95, 180.05, PW + '_divider', 'liner', IC)
    BOX(61.97, 129.1, -148.65, -109.32, 170.0, 171.8, PW + '_shelf_top', 'liner', IC)
    for z in (46.0, 92.0, 138.0):
        BOX(130.95, 160.03, -148.65, -109.32, z, z + 1.8, PW + '_shelf', 'liner', IC)
        BOX(131.1, 159.9, -148.6, -147.8, z + 1.7, z + 5.6, PW + '_fiddle', 'alloy', IC)
    BOX(134.0, 157.0, -144.0, -113.0, 93.7, 106.0, PW + '_folded', 'bunk', IC)
    TUBE([(95.5, -146.4, 164.0), (95.5, -111.6, 164.0)], 1.3, 10, PW + '_rod_rnd', 'alloy', IC, B=(0.0, 0.0, 1.0))
    TUBE([(95.5, -113.2, 164.0), (95.5, -110.9, 164.0)], 2.3, 10, PW + '_rod_socket_rnd', 'alloy', IC, B=(0.0, 0.0, 1.0))
    TUBE([(95.5, -147.6, 164.0), (95.5, -145.2, 164.0)], 2.3, 10, PW + '_rod_socket_rnd', 'alloy', IC, B=(0.0, 0.0, 1.0))
    BOX(93.4, 97.6, -147.4, -145.4, 165.5, 170.1, PW + '_rod_drop', 'alloy', IC)
    for i, y in enumerate((-141.0, -135.0, -129.0, -123.0, -117.0)):
        hook = [(95.5, y, 159.4), (97.1, y, 163.0), (96.7, y, 165.6), (95.0, y, 166.3), (93.5, y, 165.0)]
        TUBE(hook, 0.3, 6, PW + '_hanger_rnd', 'alloy', IC, B=(0.0, 1.0, 0.0))
        TUBE([(74.0, y, 151.4), (95.5, y, 159.6), (117.0, y, 151.4)], 0.45, 6, PW + '_hanger_rnd', 'alloy', IC, B=(0.0, 1.0, 0.0))
        zb = (96.0, 112.0, 100.0, 118.0, 94.0)[i]
        PY(y - 1.6, y + 1.6, [(75.5, zb), (115.5, zb), (118.6, 136.0), (117.6, 150.0), (99.5, 157.6), (91.5, 157.6), (73.4, 150.0), (72.4, 136.0)], PW + '_garment', ('seat', 'bunk')[i % 2], IC)
    BOX(62.5, 128.5, -145.0, -144.4, 103.6, 107.4, PW + '_strap', 'rail', IC)
    BOX(61.9, 64.6, -145.8, -143.6, 102.4, 108.6, PW + '_strap_anchor', 'alloy', IC); BOX(126.4, 129.1, -145.8, -143.6, 102.4, 108.6, PW + '_strap_anchor', 'alloy', IC)
    BOX(92.5, 98.5, -145.5, -143.9, 103.0, 108.0, PW + '_strap_buckle', 'alloy', IC)
    for x0, x1, y0, y1, z0, z1 in ((61.93, 63.4, -150.0, -148.8, 11.95, 180.05), (158.6, 160.07, -150.0, -148.8, 11.95, 180.05), (63.3, 158.7, -149.9, -148.9, 178.6, 180.03), (63.3, 158.7, -149.9, -148.9, 11.97, 13.4)):
        BOX(x0, x1, y0, y1, z0, z1, PW + '_rebate_stop', 'liner_tech', IC)
    BOX(61.85, 62.2, -151.8, -150.4, 106.0, 114.0, PW + '_strike', 'alloy', IC)
def leaf(x0, x1, nm):
    G.rounded_solid(x0, x1, [(YF, 13.3), (-150.2, 13.3), (-150.2, 179.7), (YF, 179.7)], [0.6, 0.25, 0.25, 0.6], 0.5, nm, 'bulkhead', IC, k=2, ke=2)
def pull(x, nm):
    """vertical D-bar pull, 3.4 proud of the door face, grip z 96..124"""
    for z in (93.0, 127.0): BOX(x - 1.3, x + 1.3, -152.9, -151.9, z - 1.3, z + 1.3, nm + '_pad', 'graphite', IC)
    TUBE(fillet_path([(x, -152.85, 93.0), (x, -155.4, 93.0), (x, -155.4, 127.0), (x, -152.85, 127.0)], 1.6, 4), 0.75, 8, nm + '_rnd', 'graphite', IC, B=(1.0, 0.0, 0.0))
def tongue(nm): BOX(61.4, 62.4, -151.5, -150.7, 108.0, 112.0, nm, 'alloy', IC)
def wardrobe(ver, opened):
    G.F_.clear(); wardrobe_carcass()
    if ver == 'A':
        i0 = len(G.F_); leaf(62.3, 159.7, PW + '_door'); pull(67.0, PW + '_pull'); tongue(PW + '_tongue')
        for z0 in (30.0, 92.0, 154.0):
            CYL(160.05, -152.9, 0.75, z0, z0 + 8.0, PW + '_hinge_rnd', 'alloy', IC); BOX(158.35, 159.85, -152.5, -151.9, z0 + 0.4, z0 + 7.6, PW + '_hinge_plate', 'alloy', IC)
        if opened: rot_from(i0, (160.05, -152.9, 0.0), 90.0)
        for z0 in (30.0, 92.0, 154.0): BOX(160.25, 161.75, -152.5, -151.9, z0 + 0.4, z0 + 7.6, PW + '_hinge_leaf', 'alloy', IC)
        info = {'door': 'one full-height leaf x 62.3..159.7, z 13.3..179.7, 1.8 thick, rounded (folded) edges, front flush at y -152', 'hinge': 'three exposed knuckles on the fore edge, axis (160.05, -152.9), leaves on the door face and the end panel front',
                'pull': 'graphite D-bar pull 3.4 proud at x 67 (5 cm in from the aft free edge), grip z 96..124', 'tongue': 'aft free edge z 108..112 into the strike on the aft end panel', 'open': '90 deg: the leaf stands at x 157.35..159.15 from y -153.25 to -250.65'}
    else:
        BOX(62.5, 159.5, -151.9, -150.15, 179.8, 180.1, PW + '_track', 'alloy', IC)
        BOX(156.8, 160.05, -151.9, -150.1, 11.9, 13.2, PW + '_pivot_block', 'alloy', IC)
        i1 = len(G.F_); leaf(62.3, 110.85, PW + '_leaf_aft'); pull(105.5, PW + '_pull'); tongue(PW + '_tongue'); CYL(63.5, -151.1, 0.45, 179.6, 179.95, PW + '_guide_pin_rnd', 'alloy', IC)
        for z0 in (30.0, 92.0, 154.0): CYL(111.0, -150.1, 0.5, z0, z0 + 7.0, PW + '_fold_hinge_rnd', 'alloy', IC)
        i2 = len(G.F_); leaf(111.15, 159.7, PW + '_leaf_fore'); CYL(158.8, -151.1, 0.5, 179.6, 180.05, PW + '_pivot_pin_rnd', 'alloy', IC); CYL(158.8, -151.1, 0.5, 13.15, 13.4, PW + '_pivot_pin_rnd', 'alloy', IC)
        if opened:
            R180 = np.array([[-1.0, 0, 0], [0, -1.0, 0], [0, 0, 1.0]])                                                             # aft leaf folded back to back about (111.0, -150.1)
            for i in range(i1, i2): Pp, a_, b_, c_ = G.F_[i]; G.F_[i] = (Pp @ R180.T + np.array([222.0, -300.2, 0.0]), a_, b_, c_)
            # the fold hinges and the pivot pins: hinges ride with the aft leaf's fold (they are on the axis), pins stay; re-pose only the leaves
            rot_from(i1, (158.8, -151.1, 0.0), 90.0)
            # pivot pins are on the axis: rotating them is harmless (same place)
        info = {'door': 'linked bi-fold, two leaves x 62.3..110.85 and 111.15..159.7, z 13.3..179.7, 1.8 thick, rounded edges, front flush at y -152',
                'pivot': 'pins top / bottom at (158.8, -151.1) on the fore jamb', 'fold': 'three hinges on the back corners at (111.0, -150.1)', 'track': 'alloy channel under the top z 179.8..180.1, guide pin on the aft leaf top',
                'pull': 'graphite D-bar pull 3.4 proud on the aft leaf at x 105.5 (5.5 cm from the fold), grip z 96..124', 'tongue': 'aft free edge z 108..112 into the strike on the aft end panel',
                'open': 'aft leaf folded 180 deg about the fold axis, the pair turned 90 deg about the pivot: stack x 155.9..159.7, out to y -198.75'}
    info.update({'carcass': {'x': [60.0, 162.0], 'frontY': YF, 'backPanelY': [YB0, YB1], 'top': 183.0, 'crown': {'slopeDeg': 45, 'meetsLinerAt': [round(CAPT[0], 2), round(CAPT[1], 2)]},
                             'kick': {'recessCm': 6.0, 'height': 10.0}, 'aftEndPanel': 'scribed to the liner line - 0.6 with a gasket bead', 'foreEndPanel': 'straight back edge y -110.8 (neck end ring behind, y >= -109.2)'},
                 'interior': {'hangingBay': [62.0, 129.0], 'rod': {'x': 95.5, 'z': 164.0, 'y': [-146.4, -111.6], 'r': 1.3, 'sockets': 'back cup on the back panel + front drop socket from the top shelf'},
                              'strap': {'z': [103.6, 107.4], 'y': -144.7, 'anchors': 'aft end panel and divider', 'buckle': 'mid'}, 'shelfBay': [131.0, 160.0], 'shelves': [47.8, 93.8, 139.8]},
                 'opened': opened})
    return info
for tag, ver, op in (('WA', 'A', False), ('WAo', 'A', True), ('WB', 'B', False), ('WBo', 'B', True)): save(tag, DW, wardrobe(ver, op))
# ------------------------------------------------------------------------------------------------ group 2 desk
DD = (part == IS) & (piece == 'lab_desk'); assert DD.sum() == 5
PD = 'lab_desk'
def board(x0, y0, z0, tilt_deg, along):
    """the record board 23 x 31 x 1.0 (console) with an alloy clip; standing, face to +x, bottom edge centre at (x0, y0, z0), leaning back by tilt; along = 'y' (width along y)"""
    i0 = len(G.F_); BOX(-0.5, 0.5, -11.5, 11.5, 0.0, 31.0, PD + '_board', 'console', IS); BOX(0.4, 1.1, -4.0, 4.0, 26.5, 30.0, PD + '_board_clip', 'alloy', IS)
    c, s = math.cos(math.radians(tilt_deg)), math.sin(math.radians(tilt_deg)); Rm = np.array([[c, 0, -s], [0, 1.0, 0], [s, 0, c]]); M.xform_from(i0, Rm, [x0, y0, z0])
def desk_common():
    BOX(-4.6, 54.0, 262.0, 438.0, 73.6, 76.0, PD + '_top', 'liner_lab', IS)
    prof = [(53.8, 72.6), (56.4, 71.0)] + arc((56.4, 73.2), 2.2, -90.0, 0.0, 4)[1:] + arc((56.4, 74.4), 2.2, 0.0, 90.0, 4) + [(53.8, 76.6)]
    PY(262.2, 437.8, prof, PD + '_nosing', 'seat', IS)
def trough(y0, y1):
    PY(y0, y1, [(-2.5, 66.0), (6.0, 66.0), (6.0, 73.5), (5.2, 73.5), (5.2, 66.8), (-1.7, 66.8), (-1.7, 73.5), (-2.5, 73.5)], PD + '_trough', 'graphite', IS)
def bracket(yc):
    fz = lambda x: 54.5 + (x + 2.7) * 17.0 / 46.7 - 0.2                             # web bottom 0.2 inside the flange
    PY(yc - 0.6, yc + 0.6, [(-2.65, fz(-2.65)), (43.6, fz(43.6)), (43.6, 73.7), (-2.65, 73.7)], PD + '_bracket', 'alloy', IS)
    PY(yc - 1.6, yc + 1.6, [(-2.7, 53.6), (44.0, 70.6), (44.0, 71.5), (-2.7, 54.5)], PD + '_bracket_flange', 'alloy', IS)
def desk(ver):
    G.F_.clear(); desk_common()
    if ver == 'A':
        PY(264.0, 436.0, M.fil([(-5.1, 54.0), (-2.6, 54.0), (-2.6, 71.0), (-5.1, 71.0)], [0.0, 0.6, 0.6, 0.0], 2), PD + '_wall_rail', 'liner_tech', IS)
        for yc in (270.0, 350.0, 430.0): bracket(yc)
        trough(276.0, 344.0); trough(356.0, 424.0)
        TUBE([(-2.7, 312.0, 69.0), (-0.6, 312.0, 69.0)], 1.6, 10, PD + '_cable_gland_rnd', 'gasket', IS, B=(0.0, 0.0, 1.0))
        CYL(3.5, 410.0, 2.0, 75.9, 76.3, PD + '_grommet_rnd', 'gasket', IS)
        BOX(7.0, 14.5, 266.0, 298.0, 75.9, 78.6, PD + '_dock_base', 'graphite', IS)
        i0 = len(G.F_); BOX(-1.4, 0.0, -14.5, 14.5, 0.0, 26.0, PD + '_dock_back', 'graphite', IS)
        BOX(-1.3, 2.0, 11.7, 13.2, 4.0, 20.0, PD + '_dock_clip', 'rail', IS); BOX(-1.3, 2.0, -13.2, -11.7, 4.0, 20.0, PD + '_dock_clip', 'rail', IS)        # yellow side cheeks either side of the board
        c, s = math.cos(math.radians(15)), math.sin(math.radians(15)); M.xform_from(i0, np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]]), [9.6, 282.0, 78.5])
        BOX(11.0, 12.6, 268.0, 296.0, 78.5, 81.5, PD + '_dock_lip', 'graphite', IS)
        board(10.2, 282.0, 78.75, 15.0, 'y')
        info = {'support': 'wall cantilever: liner_tech wall rail z 54..71 (y 264..436), three alloy folded-plate brackets (gusset 1.2 + bottom flange 3 wide) at y 270 / 350 / 430, 46.7 deep',
                'kneeSpace': 'floor open under the whole desk; below the brackets z < 54 at the wall, the bracket underside rises to z 71.5 at x 44', 'cable': 'trough under the back edge (two runs either side of the middle bracket), gland from the wall rail at y 312, grommet in the top at (3.5, 410)',
                'board': 'graphite dock on the top at the y 262 end: base, back rest leaning 15 deg, front lip, two yellow retaining clips at the top of the back rest; the board leans in it',
                'loadPath': 'top -> three brackets -> wall rail -> aft wall (bolts behind the rail face)'}
    else:
        BOX(2.05, 52.95, 262.4, 263.6, -0.4, 73.7, PD + '_leg_web', 'alloy', IS)
        BOX(51.8, 53.0, 263.5, 272.0, -0.5, 73.65, PD + '_leg_flange', 'alloy', IS)
        BOX(2.0, 3.2, 263.5, 270.0, -0.5, 73.65, PD + '_leg_flange', 'alloy', IS)
        BOX(1.9, 53.1, 263.45, 276.0, -0.6, 0.8, PD + '_leg_foot', 'alloy', IS)
        for x in (8.0, 46.0): CYL(x, 272.5, 0.9, 0.7, 1.4, PD + '_leg_bolt_rnd', 'gasket', IS)
        BOX(16.0, 50.6, 258.4, 259.4, 30.0, 58.0, PD + '_pocket_plate', 'alloy', IS)
        BOX(16.05, 50.55, 259.35, 262.45, 30.05, 31.5, PD + '_pocket_ledge', 'alloy', IS)
        BOX(16.1, 17.2, 259.38, 262.42, 30.1, 57.9, PD + '_pocket_spacer', 'alloy', IS)
        i0 = len(G.F_); board(0.0, 0.0, 0.0, 0.0, 'y')
        M.xform_from(i0, np.array([[0, -1.0, 0], [1.0, 0, 0], [0, 0, 1.0]]), [36.0, 260.9, 31.6])      # stand it in the pocket: face to -y? turn the board so its face is along x: width along x, thickness along y
        BOX(48.8, 50.7, 258.3, 262.5, 44.0, 50.0, PD + '_pocket_catch', 'rail', IS)
        PY(264.0, 436.0, M.fil([(-5.1, 60.0), (-2.6, 60.0), (-2.6, 71.0), (-5.1, 71.0)], [0.0, 0.6, 0.6, 0.0], 2), PD + '_wall_rail', 'liner_tech', IS)
        bracket(431.0)
        BOX(49.6, 51.0, 263.55, 437.0, 66.0, 73.68, PD + '_apron', 'alloy', IS)
        trough(276.0, 424.0)
        CYL(4.6, 267.4, 1.2, 0.7, 1.6, PD + '_cable_gland_rnd', 'gasket', IS)
        BOX(4.0, 5.2, 266.8, 268.0, 1.5, 73.65, PD + '_cable_riser', 'graphite', IS)
        CYL(3.5, 410.0, 2.0, 75.9, 76.3, PD + '_grommet_rnd', 'gasket', IS)
        info = {'support': 'one floor-standing folded-plate leg at the y 262 end (web y 262.4..263.6, front flange x 51.8..53, back flange x 2..3.2, foot plate bolted to the deck); wall rail z 60..71 and one end bracket at y 431; folded front apron z 66..73.7 (knee height under it 66)',
                'kneeSpace': 'open between the leg (y 263.6) and the end bracket; under the apron z < 66',
                'cable': 'deck gland inside the leg channel, riser up the leg channel to the top underside, grommet in the top at (3.5, 410)',
                'board': 'pocket on the outer (aisle) face of the leg web: outer plate y 258.4..259.4 (z 30..58), bottom ledge z 31.5, back spacer; the board stands in it (y 260.4..261.4), 4.6 cm above the plate to grip, slides out to the front; yellow flip catch across the front opening',
                'loadPath': 'top -> leg -> deck (bolted foot plate); far end -> end bracket -> wall rail -> aft wall; front edge -> apron -> leg / bracket'}
    info.update({'top': {'x': [-4.6, 54.0], 'y': [262.0, 438.0], 'z': [73.6, 76.0]}, 'nosing': {'x': [53.8, 58.6], 'z': [71.0, 76.6], 'zone': 'seat', 'radius': 2.2},
                 'boardSize': [23.0, 31.0, 1.0], 'freeArea': {'x': [12.0, 52.0], 'y': [305.0, 432.0]}, 'screen': 'unchanged lab_desk_screen x 2..8, y 300..400, standing on the new top (z 76 as before)'})
    return info
for tag, ver in (('DA', 'A'), ('DB', 'B')): save(tag, DD, desk(ver))
# ------------------------------------------------------------------------------------------------ group 3 stool
DS = (part == IS) & (piece == 'lab_stool'); assert DS.sum() == 24
PS_ = 'lab_stool'; CY = 292.0; USE = 282.0
def stoolA(xc):
    REV(xc, CY, [(21.0, -0.3), (21.0, 1.2), (17.5, 3.0), (3.6, 4.6)], PS_ + '_base', 'graphite', IS, k=6)
    CYL(xc, CY, 3.0, 4.0, 46.5, PS_ + '_post_rnd', 'alloy', IS, k=5)
    CYL(xc, CY, 4.2, 22.4, 25.6, PS_ + '_ring_collar_rnd', 'alloy', IS, k=5)
    TUBE(ring_path(xc, CY, 24.0, 16.5), 1.1, 8, PS_ + '_foot_ring_rnd', 'alloy', IS, B=(0.0, 0.0, 1.0), caps=(False, False))
    for a in (0.0, 120.0, 240.0):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); TUBE([(xc + 4.0 * c, CY + 4.0 * s, 24.0), (xc + 15.6 * c, CY + 15.6 * s, 24.0)], 0.8, 8, PS_ + '_ring_spoke_rnd', 'alloy', IS, B=(0.0, 0.0, 1.0))
    CYL(xc, CY, 4.4, 43.5, 48.5, PS_ + '_hub_rnd', 'alloy', IS, k=5)
    CYL(xc, CY, 6.5, 48.3, 52.1, PS_ + '_hub_plate_rnd', 'alloy', IS, k=5)
    for a in (60.0, 180.0, 300.0):
        i0 = len(G.F_); PY(-0.5, 0.5, [(4.2, 46.0), (14.8, 51.95), (4.2, 51.95)], PS_ + '_gusset', 'alloy', IS)
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); M.xform_from(i0, np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]]), [xc, CY, 0.0])
    REV(xc, CY, [(6.0, 52.0), (17.6, 52.0), (20.6, 54.5), (20.6, 56.5), (19.8, 56.5), (19.8, 54.9), (17.3, 52.8), (6.0, 52.8)], PS_ + '_shell', 'liner', IS, k=6, closed=True)
    REV(xc, CY, [(19.5, 52.9), (19.5, 57.0)] + arc((16.5, 57.0), 3.0, 0.0, 90.0, 4)[1:], PS_ + '_cushion_rnd', 'seat', IS, k=6)
def stoolB(xc):
    for ys in (CY - 17.0, CY + 17.0):
        loop = [(xc, ys, 1.0), (xc + 18.0, ys, 1.0), (xc + 15.5, ys, 50.0), (xc - 15.5, ys, 50.0), (xc - 18.0, ys, 1.0), (xc - 0.01, ys, 1.0)]
        P = fillet_path(loop, 4.0, 4); P[-1] = P[0].copy(); P = P[:-1] + [P[0]]
        TUBE(P[:-1] + [np.array([xc - 0.0, ys, 1.0])], 1.1, 8, PS_ + '_frame_rnd', 'alloy', IS, B=(0.0, 1.0, 0.0), caps=(False, False))
        BOX(xc + 18.4, xc + 21.5, ys - 1.6, ys + 1.6, -0.3, 3.4, PS_ + '_dock_foot', 'graphite', IS)
    xr = xc - 18.0 + 2.5 * (29.0 / 49.0); TUBE([(xr, CY - 17.6, 30.0), (xr, CY + 17.6, 30.0)], 0.9, 8, PS_ + '_cross_rnd', 'alloy', IS, B=(1.0, 0.0, 0.0))
    xf = xc + 18.0 - 2.5 * (15.0 / 49.0); TUBE([(xf, CY - 17.6, 16.0), (xf, CY + 17.6, 16.0)], 1.2, 10, PS_ + '_footrest_rnd', 'alloy', IS, B=(1.0, 0.0, 0.0))
    TUBE([(xf, CY - 10.0, 16.0), (xf, CY + 10.0, 16.0)], 1.7, 10, PS_ + '_footrest_sleeve_rnd', 'graphite', IS, B=(1.0, 0.0, 0.0))
    for xs in (xc - 11.0, xc + 11.0):
        for ys in (CY - 17.0, CY + 17.0): BOX(xs - 1.5, xs + 1.5, ys - 1.0 if ys > CY else ys - 1.0, ys + 1.0, 50.5, 51.3, PS_ + '_seat_clip', 'alloy', IS)
    rect = M.rrect(xc - 18.5, xc + 18.5, CY - 17.5, CY + 17.5)
    M.ringsolid(rect, [6.0] * 4, [(-16.5, 51.2), (0.0, 51.2), (0.0, 56.0), (-0.8, 56.0), (-0.8, 52.0), (-16.5, 52.0)], PS_ + '_shell', 'liner', IS, k=4, closed=True)
    M.ringsolid(M.rrect(xc - 17.9, xc + 17.9, CY - 16.9, CY + 16.9), [5.5] * 4, [(0.0, 52.1), (0.0, 57.0)] + [(-3.0 + 3.0 * math.cos(math.radians(a)), 57.0 + 3.0 * math.sin(math.radians(a))) for a in (22.5, 45.0, 67.5, 90.0)], PS_ + '_cushion', 'seat', IS, k=4)
PARK = {'A': 334.0 - 21.0 - 0.5, 'B': 334.0 - 21.5 - 0.2}
for tag, ver, xc in (('SAu', 'A', USE), ('SAp', 'A', PARK['A']), ('SBu', 'B', USE), ('SBp', 'B', PARK['B'])):
    G.F_.clear(); (stoolA if ver == 'A' else stoolB)(xc)
    info = {'centre': [xc, CY], 'seatTop': 60.0, 'state': 'use' if tag.endswith('u') else 'parked against the bench face x 334',
            'kind': 'single post, foot ring r 16.5 at z 24, base r 21' if ver == 'A' else 'bent-tube sled, footrest z 16, docking feet on the runner front ends, footprint 43 x 37'}
    save(tag, DS, info)
LAY['notes'] = {'base': 'candidate-helm-jump-seat-b data/pieces.npz (Interior_Crew 05c34182; Interior_Sample = candidate-prep-cold-store-a 91466bf9)', 'useCentreX': USE, 'parkCentreX': PARK,
                'wardrobeConflictsInP0': {'linerAtTopBackCorner': 'P0 back y -98 vs liner y -105 at z 190', 'neckRing': 'x 132.3..164.4, y >= -109.2', 'window': 'x 20..120, z 85..186.5 behind the aft 60 cm'}}
json.dump(LAY, open(os.path.join(OUT, 'layout.json'), 'w', encoding='utf-8', newline='\n'), indent=1, default=lambda o: o.item() if hasattr(o, 'item') else list(o) if isinstance(o, tuple) else str(o))
