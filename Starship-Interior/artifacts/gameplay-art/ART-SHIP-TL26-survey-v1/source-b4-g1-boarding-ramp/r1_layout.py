# ART-SHIP-TL26 TL26-BATCH-04 group 1 (Claude): port boarding ramp. Items 01 folded side section of the upper flight, 02 cleat ends, 03 junction of
# the two flights, 04 landing end of the lower flight, 05 seam at the hull threshold. Base = the accepted batch 03 composite; both ramp parts come
# from staging-p0. Pivot, 38 degree slope, 102.3 cm travel, tread planes and cleat positions are those of staging-p0 (mechanisms.json unchanged).
# Local frame of the ramp: x along the ship, s from the sill (hinge line) to the head, v = normal of the tread.
# Usage: python r1_layout.py <staging-p0 dir> <base pieces.npz> <work dir>
import sys, os, json, math
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import tl_geo as G
from b2_shape import F, bolt, prism, X, Y, Z
from b4_common import *
P0, BASE, WORK = sys.argv[1:4]; os.makedirs(os.path.join(WORK, 'data'), exist_ok=True); jl = lambda p: json.load(open(p, encoding='utf-8'))
DROP = {P_RAMP: ['cleat'], P_REXT: ['lower_flight']}; INFO = {}
def RB(part, piece, zone, x, s, v, omit=()): G.frame_box(part, piece, zone, SILL, (X, CD, CIN), (x[0], s[0], v[0]), (x[1], s[1], v[1]), omit)       # box in the ramp frame; faces -x +x, -y +y (s), -z +z (v)
def RP(part, piece, zone, prof, x0, x1, **kw): prism(part, piece, zone, prof, SILL, CD, CIN, X, min(x0, x1), max(x0, x1), **kw)                 # (s, v) profile extruded along x
def RQ(part, piece, zone, pts, hint): F(part, piece, zone, [rpt(*p) for p in pts], hint)
# ================================================================== 01 upper flight: a folded channel along both sides (web, flange turned inwards, lip turned down)
WEB_D, FL_D, LIP_D, CH_V, FL_T = (2.0, 2.8), 5.6, (5.0, 5.6), 9.6, 0.8; S_A, S_B = (3.6, 8.6), (218.8, 214.0)       # the ends of the channel lean like the hull reveal: s at the tread, s at the top
sl = lambda v, e: e[0] + (v - TREAD_V) / (CH_V - TREAD_V) * (e[1] - e[0])
for xe, dr in ((RX0, 1.0), (RX1, -1.0)):
    xd = lambda d: xe + dr * d
    RP(P_RAMP, 'side_web', 'alloy', [(S_A[0], TREAD_V), (S_B[0], TREAD_V), (S_B[1], CH_V), (S_A[1], CH_V)], xd(WEB_D[0]), xd(WEB_D[1]), skip=(0,))
    RP(P_RAMP, 'side_flange', 'alloy', [(sl(CH_V - FL_T, S_A), CH_V - FL_T), (sl(CH_V - FL_T, S_B), CH_V - FL_T), (S_B[1], CH_V), (S_A[1], CH_V)], xd(WEB_D[1]), xd(FL_D), caps=(False, True) if dr > 0 else (True, False))
    RB(P_RAMP, 'side_lip', 'alloy', sorted((xd(LIP_D[0]), xd(LIP_D[1]))), (9.2, 213.4), (CH_V - FL_T - 0.6, CH_V - FL_T), omit=('+z',))
# ================================================================== 02 cleats: same seven places, same step; each bar lies in a dark bed strip between two bolted end shoes
CX0, CX1, SHOE = 745.0, 835.0, 2.4; CLEATS = [22.0 + 29.0 * k for k in range(7)]; BAR = [(0.0, 2.5), (3.0, 2.5), (3.0, 3.8), (2.6, 4.2), (0.4, 4.2), (0.0, 3.8)]
for s0 in CLEATS:
    RB(P_RAMP, 'cleat_bed', 'gasket', (CX0 + SHOE, CX1 - SHOE), (s0 - 0.8, s0 + 3.8), (TREAD_V, 2.5), omit=('-z', '-x', '+x'))
    RP(P_RAMP, 'cleat', 'accent', [(s0 + a, b) for a, b in BAR], CX0 + SHOE + 0.05, CX1 - SHOE - 0.05, skip=(0,))
    for xa in (CX0, CX1 - SHOE): RB(P_RAMP, 'cleat_shoe', 'alloy', (xa, xa + SHOE), (s0 - 0.6, s0 + 3.6), (TREAD_V, 3.4), omit=('-z',)); bolt(P_RAMP, 'cleat_shoe_bolt', rpt(xa + SHOE / 2, s0 + 1.5, 3.4), CIN, 0.5, 0.35)
# ================================================================== 05 threshold at the hinge line: bright strip across the tread, three bolted straps running down from it
RB(P_RAMP, 'threshold_strip', 'ring', (746.5, 833.5), (2.4, 7.4), (TREAD_V, 2.5), omit=('-z',))
for xa in (756.0, 785.0, 814.0):
    RB(P_RAMP, 'threshold_strap', 'alloy', (xa, xa + 10.0), (7.6, 17.6), (TREAD_V, 2.4), omit=('-z',))
    for sb in (10.2, 15.0): bolt(P_RAMP, 'threshold_bolt', rpt(xa + 5.0, sb, 2.4), CIN, 0.6, 0.35)
# ================================================================== 03 / 04 lower flight: tread sheet between two side rails that run in the channels, tail ramp, tapered nose with a wear shoe
LX0, LX1, RAILW = 744.0, 836.0, 2.4; S0, S_TAIL, S_TAP, S_SHOE, S_KNEE, TIP = 108.86, 64.86, 175.0, 204.5, 200.5, 218.4; LV0, LV1, SHEET, SHOE_V, TIP_V = 4.5, 7.8, 0.8, 2.2, 3.0
top = lambda s: LV1 if s <= S_TAP else LV1 - (s - S_TAP) / (TIP - S_TAP) * (LV1 - TIP_V)
RAIL = [(S_TAIL, LV0), (S_KNEE, LV0), (S_SHOE, SHOE_V), (TIP, SHOE_V), (TIP, TIP_V), (S_KNEE, top(S_KNEE)), (S_TAP, LV1), (S_TAIL, LV1)]              # the point above the knee only splits the end faces into two convex parts
for xa in (LX0, LX1 - RAILW): RP(P_REXT, 'lower_rail', 'alloy', RAIL, xa, xa + RAILW, zones={2: 'ring', 3: 'ring'}, concave_caps=[[0, 1, 5, 6, 7], [1, 2, 3, 4, 5]])
IX0, IX1 = LX0 + RAILW, LX1 - RAILW
RQ(P_REXT, 'lower_tread', 'deck', [(IX0, S0, LV1), (IX1, S0, LV1), (IX1, S_TAP, LV1), (IX0, S_TAP, LV1)], CIN); RQ(P_REXT, 'lower_tread', 'deck', [(IX0, S_TAP, LV1), (IX1, S_TAP, LV1), (IX1, TIP, TIP_V), (IX0, TIP, TIP_V)], CIN)
RQ(P_REXT, 'lower_underside', 'deck', [(IX0, S0, LV1 - SHEET), (IX1, S0, LV1 - SHEET), (IX1, S_TAP, LV1 - SHEET), (IX0, S_TAP, LV1 - SHEET)], -CIN)
RQ(P_REXT, 'lower_underside', 'deck', [(IX0, S_TAP, LV1 - SHEET), (IX1, S_TAP, LV1 - SHEET), (IX1, S_SHOE, top(S_SHOE) - SHEET), (IX0, S_SHOE, top(S_SHOE) - SHEET)], -CIN)
RQ(P_REXT, 'lower_wear_shoe', 'ring', [(IX0, S_SHOE, SHOE_V), (IX1, S_SHOE, SHOE_V), (IX1, TIP, SHOE_V), (IX0, TIP, SHOE_V)], -CIN); RQ(P_REXT, 'lower_wear_shoe', 'ring', [(IX0, TIP, SHOE_V), (IX1, TIP, SHOE_V), (IX1, TIP, TIP_V), (IX0, TIP, TIP_V)], CD)
RQ(P_REXT, 'lower_wear_shoe', 'ring', [(IX0, S_SHOE, SHOE_V), (IX1, S_SHOE, SHOE_V), (IX1, S_SHOE, top(S_SHOE) - SHEET), (IX0, S_SHOE, top(S_SHOE) - SHEET)], -CD)
RP(P_REXT, 'lower_tail', 'deck', [(S0 - 12.0, LV0), (S0, LV0), (S0, LV1), (S0 - 12.0, 5.0)], IX0, IX1, caps=(False, False))                         # tail ramp: from the cleats up on to the lower tread
for sr in (130.0, 155.0): RB(P_REXT, 'lower_rib', 'alloy', (IX0, IX1), (sr, sr + 1.0), (LV0 + 0.1, LV1 - SHEET), omit=('+z', '-x', '+x'))
# ================================================================== numbers
Mt = {k: np.array(v['t1']) for k, v in {m['id']: m for m in jl(os.path.join(P0, 'data', 'mechanisms.json'))['mechanisms']}['boarding_ramp']['partTransforms'].items()}
tipw = Mt[P_REXT][:3, :3] @ rpt(790.0, TIP, SHOE_V) + Mt[P_REXT][:3, 3]; oldw = Mt[P_REXT][:3, :3] @ rpt(790.0, 216.86, 4.6) + Mt[P_REXT][:3, 3]; need = (tipw[2] - GROUND) / abs((Mt[P_RAMP][:3, :3] @ CD)[2])
INFO['ramp'] = {'frame': 'x along the ship, s from the sill (hinge line) towards the head of the door, v = normal of the tread; door X %.1f..%.1f, length %.2f cm' % (RX0, RX1, RAMP_L), 'kept': {'pivot / slope / travel': 'staging-p0 mechanisms.json, unchanged', 'upperTreadV': TREAD_V, 'cleatStartsS': CLEATS, 'cleatTopV': 4.2, 'lowerTreadV': LV1},
                'upper': {'channel': {'webFromDoorEdgeCm': list(WEB_D), 'flangeToCm': FL_D, 'lipCm': list(LIP_D), 'topV': CH_V, 'sheetCm': FL_T, 'opensInsideCm': {'between webs': RX1 - RX0 - 2 * WEB_D[1], 'between lips': RX1 - RX0 - 2 * FL_D, 'under the lip': round(CH_V - FL_T - 0.6 - TREAD_V, 2)},
                                      'runsS': [S_A[0], S_B[0]], 'ends': 'both ends lean with the hull reveal (%.1f cm of s over the height) so that the closed door clears the sill and the head of the opening' % (S_A[1] - S_A[0])},
                          'cleats': {'count': 7, 'bar': '3 cm wide, chamfered, top at v 4.2 (2.2 cm over the tread, as staging-p0), length %.1f cm' % (CX1 - CX0 - 2 * SHOE - 0.1), 'bed': 'dark strip 4.6 cm wide, 0.5 cm high under each bar', 'endShoes': 'alloy block %.1f x 4.2 x 1.4 cm with one bolt at each end; the bar end stands 0.8 cm proud of it' % SHOE},
                          'threshold': {'strip': 'bright strip s 2.4..7.4 across the tread next to the hinge line', 'straps': 'three bolted straps s 7.6..17.6', 'note': 'the hinge axis itself lies on the outer skin (staging-p0); nothing can be added round it without entering the hull reveal'}},
                'lower': {'railsX': [[LX0, LX0 + RAILW], [LX1 - RAILW, LX1]], 'railV': [LV0, LV1], 'railsRunS': [S_TAIL, S_KNEE], 'treadX': [IX0, IX1], 'treadS': [S0, S_TAP], 'sheetCm': SHEET, 'tailRampS': [S0 - 12.0, S0], 'nose': {'taperS': [S_TAP, TIP], 'tipV': [SHOE_V, TIP_V], 'wearShoeS': [S_SHOE, TIP], 'taperDeg': round(math.degrees(math.atan2(LV1 - TIP_V, TIP - S_TAP)), 1)},
                          'fitInChannelCm': {'rail to web': round(LX0 - (RX0 + WEB_D[1]), 2), 'rail top to lip': round(CH_V - FL_T - 0.6 - LV1, 2), 'lip over rail': round(RX0 + FL_D - LX0, 2), 'rail over cleat shoes': round(LV0 - 3.75, 2), 'wear shoe over tread': round(SHOE_V - TREAD_V, 2)},
                          'engagedAtFullTravelCm': round(S_B[1] - (S_TAIL + EXT_TRAVEL), 1), 'staging-p0': 'a plain slab X 747..833, s 108.86..216.86, v 4.6..7.8; 9.7 cm of it stayed on the upper flight at full travel'},
                'landing': {'groundZ': GROUND, 'tipBottomAtFullTravelUECm': [round(float(v), 2) for v in tipw], 'clearOfGroundCm': round(float(tipw[2] - GROUND), 2), 'staging-p0ClearOfGroundCm': round(float(oldw[2] - GROUND), 2), 'travelNeededToTouchCm': round(EXT_TRAVEL + need, 1),
                            'note': 'with the pivot, the 38 degree slope and the 102.3 cm travel kept, the lower flight cannot reach the ground: its tip has to stay inside the door outline when stowed. The nose is carried as low and as far as the stowed outline allows.'},
                'colourRoles': {'accent': 'the seven cleats', 'alloy': 'channels, cleat shoes, straps, rails of the lower flight', 'ring': 'threshold strip, wear shoe', 'gasket': 'cleat beds', 'deck': 'treads'}}
# ================================================================== merge
D = np.load(BASE); n0 = D['n']; off = np.r_[0, np.cumsum(n0)]; part0 = D['part'].astype(str); piece0 = D['piece'].astype(str); drop = np.zeros(len(n0), bool)
for p, names in DROP.items(): assert set(names) <= set(piece0[part0 == p]), (p, names); drop |= (part0 == p) & np.isin(piece0, names)
keep = np.flatnonzero(~drop); new = G.FACES; assert {f_['part'] for f_ in new} <= set(DROP)
np.savez_compressed(os.path.join(WORK, 'data', 'pieces.npz'), n=np.r_[n0[keep], [len(f_['pts']) for f_ in new]], pts=np.r_[np.concatenate([D['pts'][off[i]:off[i + 1]] for i in keep]), np.concatenate([f_['pts'] for f_ in new])],
                    part=np.r_[part0[keep], [f_['part'] for f_ in new]], piece=np.r_[piece0[keep], [f_['piece'] for f_ in new]], zone=np.r_[D['zone'].astype(str)[keep], [f_['zone'] for f_ in new]], isNew=np.r_[np.zeros(len(keep), bool), np.ones(len(new), bool)])
tri = lambda mask_n: int(sum(v - 2 for v in mask_n)); REISSUE = {}
for p in DROP:
    nf = [f_ for f_ in new if f_['part'] == p]; REISSUE[p] = {'base': 'staging-p0', 'droppedPieces': DROP[p], 'droppedFaces': int((drop & (part0 == p)).sum()), 'newFaces': len(nf), 'newPieces': sorted({f_['piece'] for f_ in nf}), 'trianglesBase': tri(n0[part0 == p]),
                                                             'triangles': tri(n0[(part0 == p) & ~drop]) + tri([len(f_['pts']) for f_ in nf])}
# poses for the author's views (the mechanism itself is staging-p0's): folded down with the lower flight still in, half way out, and taken apart
MM = {m['id']: m for m in jl(os.path.join(P0, 'data', 'mechanisms.json'))['mechanisms']}['boarding_ramp']; Mr = np.array(MM['tMid'][P_RAMP]); cdw = Mr[:3, :3] @ CD; cnw = Mr[:3, :3] @ CIN
ST = {'ramp_down_lower_in': {P_RAMP: Mr, P_REXT: Mr}, 'ramp_down_lower_half': {P_RAMP: Mr, P_REXT: trans(cdw * EXT_TRAVEL / 2) @ Mr}, 'ramp_down_lower_out': {P_RAMP: Mr, P_REXT: trans(cdw * EXT_TRAVEL) @ Mr},
      'author_ramp_apart': {P_RAMP: Mr, P_REXT: trans(cdw * EXT_TRAVEL + cnw * 26.0) @ Mr}}
json.dump({'schema': 'tl26-placements/1', 'frame': 'UE cm ship frame', 'convention': '4x4 rows; applied to the part as authored (closed door), like partTransforms in staging-p0/data/mechanisms.json', 'note': 'the mechanism boarding_ramp of staging-p0 is unchanged; these states only pose the author views',
           'states': {k: {p: ml(M) for p, M in v.items()} for k, v in ST.items()}}, open(os.path.join(WORK, 'data', 'placements.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
json.dump({'schema': 'tl26-batch04-group/1', 'group': 1, 'items': ['01 folded side section of the upper flight', '02 cleat ends', '03 junction of the two flights', '04 landing end of the lower flight', '05 seam at the hull threshold'], 'frame': 'UE cm, +X forward, +Y starboard, +Z up, deck Z 0',
           'reissue': REISSUE, **INFO}, open(os.path.join(WORK, 'data', 'group.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('R1_LAYOUT new faces', len(new)); print({p: (v['trianglesBase'], v['triangles'], v['droppedFaces'], v['newFaces']) for p, v in REISSUE.items()}); print('ship', tri(np.r_[n0[keep], [len(f_['pts']) for f_ in new]])); print(json.dumps(INFO['ramp']['landing'], ensure_ascii=False)); print(INFO['ramp']['lower']['fitInChannelCm'], INFO['ramp']['lower']['engagedAtFullTravelCm'])
