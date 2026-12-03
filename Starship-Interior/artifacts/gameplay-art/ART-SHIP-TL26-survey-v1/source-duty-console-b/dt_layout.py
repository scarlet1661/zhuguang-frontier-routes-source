# TL26 duty console refinement study (Claude): A / B versions of the second crew member's watch desk over the current cumulative ship
# (candidate-lab-stool-a pieces: Interior_Crew ff982ee0 of candidate-wardrobe-b, Interior_Sample ce54238f). Only Interior_Crew changes.
#
# Now: duty_console box x 440..600, y -160..-97.5, z -0.6..76 against the starboard window wall of the crew hull (pane x 440..600, z 32.5..186.5, liner below the
#   window y -93.4 (z 0) .. -80.7 (z 34.3)); duty_lean_rail (seat) on the operator edge, a lone yellow post duty_handover_post at the lobby corner (441..444, -158..-155,
#   up to 112), the screen duty_screen x 446..500 leaning back 12 deg on a post + yoke, a record board in a tray with two yellow clips at x 522..560.
#   The operator sits at x 520 facing +y (seat x 496..544, y -230..-182, top 46); facing +y the RIGHT hand is on the -x side (towards the lobby, the screen side).
# Kept: duty_screen (face for face), duty_seat, duty_seat_back. Dropped: duty_console, duty_lean_rail, duty_handover_post, duty_log, duty_log_clip, duty_log_tray,
#   duty_screen_post, duty_screen_yoke.
# Common: top 3 cm (z 73..76) to the old front y -157 and back y -97.5; forearm pad (seat) along the operator edge: rounded front r 3.5, top 77.0 (1 cm proud), back
#   face 0.3 in front of the top edge, a tongue tucked 0.3 into the top's underside; the record clipboard 26 x 34 (liner_tech) with a sheet (ceramic) and a spring clip
#   (alloy body, yellow press lever) at its far end, on the right-hand side x 483.5..509.5, y -153..-119 (in front of the screen, reachable from the lobby corner too).
#   A  window cantilever: a liner_tech under-window beam on the liner below the window (z 16..44, back scribed 0.6 off the liner, end plates let 0.25 into it), three
#      alloy folded-plate ribs (web 1.2, bottom flange 3) from the beam face to the top's underside at x 448.4 / 488 / 591.4 (floor open, knees clear), the yellow
#      grab: one tube r 1.7 that leaves the top near the front, bends round the lobby corner 5 cm outside the edges at z 84 and lands on the top again near the screen;
#      screen: a raised back cover, a plate + neck to a tilt knuckle, two short links via an elbow to a clamp base on the top's back edge; the cable runs from the cover
#      along the links, through a grommet in the top and down into the beam; the clipboard lies in a pocket (floor 1.4 below the top) with a finger trench on its
#      right-hand (-x) edge.
#   B  side frame: one bent alloy plate at the lobby end (x 440..441.2): leg from the deck (foot plate bolted) up to a hand hole and a rounded grip bar (yellow sleeve)
#      at z 90..97.6 above the front corner, an upper web under the top end with a shelf flange the top rests on, and a tower at the back that holds the screen from its
#      side (hub into the screen side, cheek + back lip, a cradle under the bottom edge); a liner_tech stringer under the back edge, an alloy strut from the stringer
#      down to the liner below the window at the far end, a folded front apron (z 66..73); the cable runs down the frame web to a deck gland; the clipboard slides
#      along two shallow guide edges (lips over its edges) to a back stop and is held by a press catch at the front: a 23 x 4 yellow paddle (glove size) over a pawl.
# Usage: python -B dt_layout.py <base pieces.npz> <out dir>  -> <out>/<tag>/data/pieces.npz for tags DTA DTB, <out>/layout.json
import sys, os, json, math
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import r3_kit as G
import ms_kit as M
NPZ, OUT = sys.argv[1:3]; D = dict(np.load(NPZ)); part = D['part'].astype(str); piece = D['piece'].astype(str); zone = D['zone'].astype(str); n_ = D['n']; pts = D['pts']
IC = 'SM_TL26_Interior_Crew'
def ccw2(P):
    P = [np.asarray(p, float) for p in P]; return P[::-1] if G.area2(P) < 0 else P
def arc(c, r, a0, a1, k): return [(c[0] + r * math.cos(math.radians(a)), c[1] + r * math.sin(math.radians(a))) for a in np.linspace(a0, a1, k + 1)]
def PX(x0, x1, prof_yz, pc, zn, pt=IC): G.prism(x0, x1, ccw2(prof_yz), pc, zn, pt)
def BOX(x0, x1, y0, y1, z0, z1, pc, zn, pt=IC): G.box(x0, x1, y0, y1, z0, z1, pc, zn, pt)
RZ90 = np.array([[0.0, -1.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, 1.0]])
def PY(y0, y1, prof_xz, pc, zn, pt=IC):
    """prism along y of an (x, z) profile"""
    i0 = len(G.F_); G.prism(y0, y1, ccw2([(-x, z) for x, z in prof_xz]), pc, zn, pt); M.xform_from(i0, RZ90, [0, 0, 0])
def circ(cx, cy): return M.rrect(cx - 0.5, cx + 0.5, cy - 0.5, cy + 0.5)
def CYL(cx, cy, r, z0, z1, pc, zn, pt=IC, k=4): M.ringsolid(circ(cx, cy), [0.5] * 4, [(r - 0.5, z0), (r - 0.5, z1)], pc, zn, pt, k=k)
def TUBE(path, r, seg, pc, zn, B, pt=IC, caps=(True, True)): G.sweep([np.asarray(p, float) for p in path], r, seg, pc, zn, pt, B=B, caps=caps)
def fillet_path(P, R, k=4):
    P = [np.asarray(p, float) for p in P]; out = [P[0]]
    for i in range(1, len(P) - 1):
        a, b, c = P[i - 1], P[i], P[i + 1]; u = (a - b) / np.linalg.norm(a - b); v = (c - b) / np.linalg.norm(c - b); ang = math.acos(max(-1, min(1, float(u @ v))))
        t = R / math.tan(ang / 2); p1, p2 = b + u * t, b + v * t; bis = (u + v) / np.linalg.norm(u + v); cc = b + bis * (R / math.sin(ang / 2))
        e1, e2 = (p1 - cc) / R, (p2 - cc) / R; w = np.cross(np.cross(e1, e2), e1); w /= np.linalg.norm(w); th = math.acos(max(-1, min(1, float(e1 @ e2))))
        for j in range(k + 1): a_ = th * j / k; out.append(cc + R * (math.cos(a_) * e1 + math.sin(a_) * w))
    out.append(P[-1]); return out
# screen local frame: u = x, v up the screen face, f = out of the front face (towards the operator); origin = front face bottom edge (y -111, z 81); right-handed
VY, VZ = 7.5 / math.hypot(7.5, 35.2), 35.2 / math.hypot(7.5, 35.2); SCR = np.array([[1.0, 0, 0], [0, VY, -VZ], [0, VZ, VY]]); SCT = np.array([0.0, -111.0, 81.0])
def fb(v): return -2.256 + 0.119 * v / 36.0                                       # back face of the screen at height v (f, negative = behind the front face)
def LBOX(u0, u1, v0, v1, f0, f1, pc, zn):
    i0 = len(G.F_); G.box(u0, u1, v0, v1, f0, f1, pc, zn, IC); M.xform_from(i0, SCR, SCT)
def L2W(u, v, f): return SCR @ np.array([u, v, f]) + SCT
DROP = ['duty_console', 'duty_lean_rail', 'duty_handover_post', 'duty_log', 'duty_log_clip', 'duty_log_tray', 'duty_screen_post', 'duty_screen_yoke']
DM = (part == IC) & np.isin(piece, DROP); assert DM.sum() == 52, DM.sum()
assert ((part == IC) & (piece == 'duty_screen')).sum() == 6
LAY = {}
def save(tag, info):
    keep = ~DM; os.makedirs(os.path.join(OUT, tag, 'data'), exist_ok=True)
    np.savez_compressed(os.path.join(OUT, tag, 'data', 'pieces.npz'), n=np.r_[n_[keep], [len(f[0]) for f in G.F_]], pts=np.concatenate([pts[np.repeat(keep, n_)]] + [np.asarray(f[0], float) for f in G.F_]),
                        part=np.r_[part[keep], [f[3] for f in G.F_]], piece=np.r_[piece[keep], [f[1] for f in G.F_]], zone=np.r_[zone[keep], [f[2] for f in G.F_]], isNew=np.r_[np.zeros(keep.sum(), bool), np.ones(len(G.F_), bool)])
    V = np.concatenate([np.asarray(f[0], float) for f in G.F_])
    LAY[tag] = dict(info, newFaces=len(G.F_), newTriangles=int(sum(len(f[0]) - 2 for f in G.F_)), bounds={'min': V.min(0).round(2).tolist(), 'max': V.max(0).round(2).tolist()},
                    droppedFaces=int(DM.sum()), droppedPieces=DROP, pieces=sorted(set(f[1] for f in G.F_)))
    print(tag, LAY[tag]['newFaces'], LAY[tag]['newTriangles'], LAY[tag]['bounds'], flush=True)
def yl(z): return -93.4 + 12.7 * z / 34.3                                          # liner line below the window (z 0..34.3)
P = 'duty'
def arm_pad(x0, x1):
    prof = [(-155.0, 71.2), (-155.0, 73.3), (-157.3, 73.3), (-157.3, 77.0)] + arc((-161.0, 73.5), 3.5, 90.0, 270.0, 6)[:] + [(-158.0, 70.0), (-157.3, 71.2)]
    prof = [p for i, p in enumerate(prof) if i == 0 or np.linalg.norm(np.subtract(p, prof[i - 1])) > 1e-6]
    PX(x0, x1, prof, P + '_arm_pad_rnd', 'seat')
def clipboard(x0, y0, zb):
    BOX(x0, x0 + 26.0, y0, y0 + 34.0, zb, zb + 0.9, P + '_log_board', 'liner_tech')
    BOX(x0 + 1.0, x0 + 25.0, y0 + 1.0, y0 + 30.0, zb + 0.95, zb + 1.1, P + '_log_sheet', 'ceramic')
    BOX(x0 + 7.0, x0 + 19.0, y0 + 29.2, y0 + 33.0, zb + 1.0, zb + 2.0, P + '_log_clip', 'alloy')
    BOX(x0 + 8.0, x0 + 18.0, y0 + 27.4, y0 + 32.2, zb + 2.05, zb + 2.65, P + '_log_clip_lever', 'rail')
BX0, BY0 = 483.5, -153.0
def version_A():
    G.F_.clear()
    M.slab_hole(440.0, 600.0, -157.0, -97.5, 73.0, 76.0, P + '_top', 'alloy', IC, hole=(477.0, 510.5, -153.5, -116.5))
    BOX(482.5, 511.5, -154.5, -115.5, 71.6, 74.6, P + '_log_pocket', 'graphite')
    BOX(476.0, 483.0, -154.0, -116.0, 70.6, 73.4, P + '_log_trench', 'graphite')
    clipboard(BX0, BY0, 74.65)
    arm_pad(480.0, 598.5)
    beam = [(-98.0, 16.0), (yl(16.0) - 0.6, 16.0), (yl(34.3) - 0.6, 34.3), (-81.3, 44.0), (-98.0, 44.0)]
    PX(441.4, 598.6, beam, P + '_sill_beam', 'liner_tech')
    plate = [(-99.0, 12.0), (yl(12.0) + 0.25, 12.0), (yl(33.5) + 0.25, 33.5), (-80.95, 46.0), (-99.0, 46.0)]       # stays below / in front of the reveal sill (y < -80.7)
    PX(440.3, 441.6, plate, P + '_sill_end', 'alloy'); PX(598.4, 599.7, plate, P + '_sill_end', 'alloy')
    e0, e1 = np.array([-97.85, 17.0]), np.array([-154.0, 69.8]); t = (e1 - e0) / np.linalg.norm(e1 - e0); nin = np.array([-t[1], t[0]])
    if nin @ (np.array([-110.0, 60.0]) - e0) < 0: nin = -nin
    for xc in (448.4, 488.0, 591.4):
        PX(xc - 0.6, xc + 0.6, [tuple(e0), (-97.85, 72.95), (-154.0, 72.95), tuple(e1)], P + '_rib', 'alloy')
        PX(xc - 1.5, xc + 1.5, [tuple(e0 + 0.1 * nin), tuple(e1 + 0.1 * nin), tuple(e1 - 0.9 * nin), tuple(e0 - 0.9 * nin)], P + '_rib_flange', 'alloy')
    for xc in (448.4, 488.0, 591.4):
        for z in (22.0, 38.0): TUBE([(xc - 2.6, -97.6, z), (xc - 2.6, -99.0, z)], 0.7, 6, P + '_rib_bolt_rnd', 'gasket', B=(0.0, 0.0, 1.0)); TUBE([(xc + 2.6, -97.6, z), (xc + 2.6, -99.0, z)], 0.7, 6, P + '_rib_bolt_rnd', 'gasket', B=(0.0, 0.0, 1.0))
    # grab round the lobby corner, both ends landing on the top
    TUBE(fillet_path([(476.0, -151.0, 76.2), (476.0, -151.0, 84.0), (476.0, -156.5, 84.0)], 3.5, 4), 1.7, 10, P + '_grab_rnd', 'rail', B=(1.0, 0.0, 0.0))
    TUBE(fillet_path([(476.0, -158.0, 84.0), (476.0, -162.0, 84.0), (435.0, -162.0, 84.0), (435.0, -121.0, 84.0), (442.0, -121.0, 84.0)], 6.0, 5)[1:], 1.7, 10, P + '_grab_rnd', 'rail', B=(0.0, 0.0, 1.0))
    TUBE(fillet_path([(440.0, -121.0, 84.0), (446.0, -121.0, 84.0), (446.0, -121.0, 76.2)], 3.5, 4), 1.7, 10, P + '_grab_rnd', 'rail', B=(0.0, 1.0, 0.0))
    for cx, cy in ((476.0, -151.0), (446.0, -121.0)): CYL(cx, cy, 2.7, 75.7, 76.8, P + '_grab_foot_rnd', 'alloy')
    # screen: back cover, plate, neck, tilt knuckle, links via an elbow, clamp base on the back edge
    LBOX(449.0, 497.0, 3.0, 33.0, fb(18.0) - 0.75, fb(18.0) + 0.1, P + '_screen_cover', 'liner_tech')
    LBOX(467.0, 479.0, 11.0, 23.0, fb(18.0) - 1.75, fb(18.0) - 0.65, P + '_screen_plate', 'alloy')
    LBOX(470.5, 475.5, 15.0, 19.0, -9.0, fb(18.0) - 1.6, P + '_screen_neck', 'alloy')
    K = L2W(0.0, 17.0, -9.6); KN = (K[1], K[2])
    TUBE([(468.0, KN[0], KN[1]), (478.0, KN[0], KN[1])], 1.9, 10, P + '_screen_knuckle_rnd', 'alloy', B=(0.0, 0.0, 1.0))
    EL, BS = (-91.5, 86.5), (-101.5, 79.8)
    TUBE([(469.5, EL[0], EL[1]), (476.5, EL[0], EL[1])], 1.8, 10, P + '_screen_elbow_rnd', 'alloy', B=(0.0, 0.0, 1.0))
    TUBE([(468.0, BS[0], BS[1]), (476.0, BS[0], BS[1])], 1.6, 10, P + '_screen_pivot_rnd', 'alloy', B=(0.0, 0.0, 1.0))
    TUBE([(471.0, BS[0], BS[1]), (471.0, EL[0], EL[1])], 1.3, 8, P + '_screen_link_rnd', 'alloy', B=(1.0, 0.0, 0.0))
    TUBE([(475.0, EL[0], EL[1]), (475.0, KN[0], KN[1])], 1.3, 8, P + '_screen_link_rnd', 'alloy', B=(1.0, 0.0, 0.0))
    PX(467.0, 477.0, [(-104.5, 75.7), (-97.45, 75.7), (-97.45, 72.95), (-101.5, 72.95), (-101.5, 70.2), (-96.2, 70.2), (-96.2, 78.2), (-104.5, 78.2)], P + '_screen_base', 'alloy')   # C clamp round the back edge
    CX = 479.6
    cab = [tuple(L2W(CX, 16.0, -2.6)), (CX, -97.8, 92.8), (CX, -93.2, 85.8), (CX, -101.0, 78.0), (CX, -101.0, 50.0), (CX, -92.0, 40.0)]
    TUBE(fillet_path([(CX, p[1], p[2]) for p in cab], 1.5, 3), 0.55, 8, P + '_cable_rnd', 'graphite', B=(1.0, 0.0, 0.0))
    CYL(CX, -101.0, 1.3, 75.85, 76.35, P + '_grommet_rnd', 'gasket')
    return {'version': 'A window cantilever',
            'top': {'x': [440.0, 600.0], 'y': [-157.0, -97.5], 'z': [73.0, 76.0], 'pocket': {'hole': [477.0, 510.5, -153.5, -116.5], 'floor': 74.6, 'trench': {'x': [477.0, 483.0], 'floor': 73.4}}},
            'support': 'liner_tech under-window beam x 441.4..598.6, z 16..44, back 0.6 off the liner below the window, alloy end plates let 0.25 into the liner; three folded-plate ribs (web 1.2, flange 3) at x 448.4 / 488 / 591.4 from the beam face (y -98, z 17) to the top underside out to y -154',
            'loadPath': 'top -> three ribs -> under-window beam -> end plates -> hull liner below the window', 'kneeSpace': 'deck open under the whole top; ribs outside the seat x 496..544',
            'grab': 'yellow tube r 1.7: foot on the top at (476, -151), up to z 84, round the lobby corner 5 cm outside the edges (y -162, x 435), foot on the top at (446, -121); fillets r 6 / 3.5',
            'screen': 'kept duty_screen; raised back cover (liner_tech), plate + neck to a tilt knuckle at (%.1f, %.1f), links via an elbow at (-91.5, 86.5) to a pivot on a clamp base gripping the back edge of the top at x 467..477' % KN,
            'cable': 'from the back cover along the links (x 479.6), through a grommet in the top at (479.6, -101), down into the beam',
            'clipboard': 'in a pocket on the right-hand side (x 483.5..509.5, y -153..-119), finger trench along its -x edge (floor 73.4), spring clip with a yellow press lever at the far end'}
def version_B():
    G.F_.clear()
    BOX(442.6, 600.0, -157.0, -97.5, 73.0, 76.0, P + '_top', 'alloy')
    clipboard(BX0, BY0, 76.05)
    arm_pad(449.0, 598.5)
    web = [(-174.0, 0.5), (-150.0, 0.5), (-150.0, 54.0), (-104.0, 63.0), (-99.0, 63.0), (-99.0, 104.0), (-116.0, 104.0), (-116.0, 78.0),
           (-146.0, 78.0), (-146.0, 91.0), (-154.0, 91.0), (-154.0, 78.0), (-166.0, 78.0), (-166.0, 91.0), (-174.0, 91.0)]          # leg, upper web, two posts round the hand hole, tower
    PX(440.0, 441.2, web, P + '_frame_web', 'alloy')
    BOX(440.6, 444.6, -174.3, -173.1, 0.6, 77.6, P + '_frame_flange', 'alloy')                       # folded edges stand 0.3 proud of the web edges
    BOX(440.6, 444.6, -150.9, -149.7, 0.6, 53.3, P + '_frame_flange', 'alloy')
    PX(440.7, 444.5, [(-150.6, 52.78), (-104.0, 61.9), (-104.0, 63.1), (-150.6, 53.98)], P + '_frame_flange', 'alloy')
    BOX(438.5, 452.0, -176.0, -146.0, -0.3, 1.0, P + '_frame_foot', 'alloy')
    for y in (-172.0, -150.0): CYL(447.5, y + 1.0, 0.8, 0.9, 1.6, P + '_frame_bolt_rnd', 'gasket')
    BOX(441.0, 445.4, -148.0, -101.4, 71.6, 72.95, P + '_frame_shelf', 'alloy')
    M.rbar('y', -176.0, -144.0, 439.4, 443.0, 90.0, 97.6, 1.5, P + '_frame_grip', 'alloy', IC)
    M.rbar('y', -165.4, -154.6, 439.0, 443.4, 89.6, 98.0, 1.7, P + '_frame_grip_sleeve', 'rail', IC)
    # screen held from the side: hub, cheek, back lip, cradle under the bottom edge
    H = L2W(0.0, 18.0, -1.13)
    TUBE([(440.6, H[1], H[2]), (446.5, H[1], H[2])], 2.2, 10, P + '_screen_hub_rnd', 'alloy', B=(0.0, 0.0, 1.0))
    LBOX(444.6, 445.95, 6.0, 30.0, fb(18.0) - 0.8, 0.4, P + '_screen_cheek', 'alloy')
    LBOX(445.9, 451.0, 6.5, 29.5, fb(18.0) - 0.7, fb(18.0) + 0.15, P + '_screen_lip', 'alloy')
    LBOX(441.0, 472.0, -1.3, -0.05, -2.6, 0.3, P + '_screen_cradle', 'alloy')
    BOX(441.25, 442.3, -103.6, -101.6, 2.0, 96.5, P + '_cable_strip', 'graphite')
    CYL(441.8, -102.6, 1.2, -0.3, 1.2, P + '_cable_gland_rnd', 'gasket')
    # back stringer, far-end strut to the liner below the window, front apron, tab into the frame
    BOX(442.6, 598.0, -101.0, -97.6, 64.0, 72.95, P + '_stringer', 'liner_tech')
    BOX(441.0, 443.4, -100.6, -98.0, 64.5, 72.4, P + '_stringer_tab', 'alloy')
    PX(595.6, 596.8, [(-100.6, 58.0), (-87.2, 16.0), (-81.8, 30.6), (-97.6, 64.05), (-100.6, 64.05)], P + '_end_strut', 'alloy')
    BOX(442.6, 598.0, -157.0, -155.8, 66.0, 72.95, P + '_apron', 'alloy')
    # clipboard guides, back stop, press catch
    for prof in ([(481.6, 75.7), (482.9, 75.7), (482.9, 77.15), (484.2, 77.15), (484.2, 77.6), (481.6, 77.6)], [(511.4, 75.7), (511.4, 77.6), (508.8, 77.6), (508.8, 77.15), (510.1, 77.15), (510.1, 75.7)]):
        PY(-155.0, -115.5, prof, P + '_log_guide', 'alloy')                       # guide edge with its lip over the board edge, one L section each side
    BOX(481.3, 511.7, -116.3, -114.8, 75.75, 77.75, P + '_log_stop', 'alloy')
    BOX(487.0, 506.0, -156.6, -154.6, 75.7, 77.2, P + '_log_catch_block', 'alloy')
    BOX(485.0, 508.0, -155.6, -151.6, 77.25, 78.05, P + '_log_catch_paddle', 'rail')
    BOX(490.0, 503.0, -153.6, -153.15, 76.3, 77.3, P + '_log_catch_pawl', 'alloy')
    return {'version': 'B side frame',
            'top': {'x': [442.6, 600.0], 'y': [-157.0, -97.5], 'z': [73.0, 76.0]},
            'support': 'one bent alloy plate at the lobby end x 440..441.2: leg y -174..-150 from a bolted foot plate, upper web to the back edge (bottom edge rises 54 -> 63), shelf flange under the top end, tower y -116..-99 to z 104 at the back; folded flanges on the leg edges and along the web bottom; liner_tech stringer under the back edge, alloy strut at x 596 from the stringer to the liner below the window, folded front apron z 66..73',
            'loadPath': 'top -> shelf flange / stringer -> frame -> deck (lobby end); far back corner -> strut -> liner below the window; front edge -> apron',
            'kneeSpace': 'open between the frame (x 452) and the far end; apron bottom 66', 'grab': 'hand hole between two posts (y -166..-154, z 78..90) under a rounded grip bar z 90..97.6 with a yellow sleeve, above the front corner',
            'screen': 'kept duty_screen held from the frame tower: hub r 2.2 into its side at (%.1f, %.1f), side cheek, back lip, cradle under the bottom edge from the web' % (H[1], H[2]),
            'cable': 'from the hub down the inner face of the web (graphite strip) to a deck gland', 'clipboard': 'on the top between two shallow guide edges with lips (x 481.6..511.4), back stop at y -116, press catch at the front: 23 x 4 yellow paddle over a pawl in front of the board edge'}
for tag, fn in (('DTA', version_A), ('DTB', version_B)): save(tag, fn())
LAY['notes'] = {'base': 'candidate-lab-stool-a data/pieces.npz (Interior_Crew ff982ee0 of candidate-wardrobe-b; Interior_Sample ce54238f)', 'rightHand': 'operator faces +y, so the right hand is on the -x (lobby / screen) side',
                'clipboard': {'x': [BX0, BX0 + 26.0], 'y': [BY0, BY0 + 34.0], 'size': [26.0, 34.0, 0.9]}}
json.dump(LAY, open(os.path.join(OUT, 'layout.json'), 'w', encoding='utf-8', newline='\n'), indent=1, default=lambda o: o.item() if hasattr(o, 'item') else list(o) if isinstance(o, tuple) else str(o))
print('DT_LAYOUT ok')
