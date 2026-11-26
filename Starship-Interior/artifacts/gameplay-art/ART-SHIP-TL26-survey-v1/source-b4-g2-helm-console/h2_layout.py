# ART-SHIP-TL26 TL26-BATCH-04 group 2 (Claude): the front of the helm. Items 06 screen set into the console (frame, seat, glass), 07 hood (brow and
# end walls as one section), 08 how the console carries the screen, 09 lower half of the console shell, 10 its port foot on the deck.
# Only the pieces helm_console and helm_screen of SM_TL26_Interior_Crew are replaced (base: candidate-b2-g2-crew-stations); seat, side ledge, grab
# bars and door are the batch 02 pieces. Everything stays inside the plan of the old console box (X 1078..1128, Y -338..-190).
# Usage: python h2_layout.py <staging-p0 dir> <base pieces.npz> <base collision-proposal.json> <work dir>
import sys, os, json, math, copy
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import tl_geo as G
from b2_shape import F, box, cyl, bolt, prism, frame4, X, Y, Z
from b4_common import *
P0, BASE, BASEC, WORK = sys.argv[1:5]; os.makedirs(os.path.join(WORK, 'data'), exist_ok=True); jl = lambda p: json.load(open(p, encoding='utf-8'))
DROP = {IC: ['helm_console', 'helm_screen']}; INFO = {}; Q = lambda piece, zone, pts, hint: F(IC, piece, zone, pts, hint); HC, HS = 'helm_console', 'helm_screen'
# ================================================================== 09 console shell: sloped desk top, rear shelf, two side cheeks, knee recess between them
CY0, CY1, CHK = -338.0, -190.0, 12.0; KY0, KY1 = CY0 + CHK, CY1 - CHK; XA, ZA, XS, ZS, XBK = 1079.0, 61.5, 1107.0, 66.0, 1128.0; LIPZ, KNEE_X, KNEE_Z, PLZ, FOOTZ, LEGX, LEGZ, SINK = 55.5, 1100.0, 52.0, 4.0, 1.2, 1093.0, 8.0, -0.6; FX0 = LEGX - 7.0
Q(HC + '_top', 'alloy', [(XA, CY0, ZA), (XA, CY1, ZA), (XS, CY1, ZS), (XS, CY0, ZS)], Z); Q(HC + '_shelf', 'console', [(XS, CY0, ZS), (XS, CY1, ZS), (XBK, CY1, ZS), (XBK, CY0, ZS)], Z)
Q(HC + '_lip', 'console', [(XA, CY0, LIPZ), (XA, CY1, LIPZ), (XA, CY1, ZA), (XA, CY0, ZA)], -X); Q(HC + '_back', 'console', [(XBK, CY0, PLZ), (XBK, CY1, PLZ), (XBK, CY1, ZS), (XBK, CY0, ZS)], X)
Q(HC + '_under', 'console', [(XA, KY0, LIPZ), (XA, KY1, LIPZ), (KNEE_X, KY1, KNEE_Z), (KNEE_X, KY0, KNEE_Z)], -Z); Q(HC + '_knee', 'gasket', [(KNEE_X, KY0, SINK), (KNEE_X, KY1, SINK), (KNEE_X, KY1, KNEE_Z), (KNEE_X, KY0, KNEE_Z)], -X)
CHEEK = [(LEGX, PLZ), (XBK, PLZ), (XBK, ZS), (XS, ZS), (XA, ZA), (XA, LIPZ), (LEGX, LEGZ)]                       # side cheek: shelf, desk slope, front lip, leg raked back to the deck
for y0, y1 in ((CY0, KY0), (KY1, CY1)): prism(IC, HC + '_cheek', 'console', CHEEK, (0, 0, 0), X, Z, Y, y0, y1, skip=(1, 2, 3, 4), concave_caps=[[0, 1, 2, 3, 6], [3, 4, 5, 6]])
# ================================================================== 10 the port cheek on the deck: foot plate with bolts, dark plinth set back under the shell, service cover on the raked leg
box(IC, HC + '_foot', 'alloy', (FX0, CY0, SINK), (XBK, KY0, FOOTZ), omit=('-z',)); box(IC, HC + '_foot', 'alloy', (FX0, KY0, SINK), (KNEE_X - 0.5, KY0 + 4.5, FOOTZ), omit=('-z', '-y'))
for bx_, by_ in ((FX0 + 3.4, CY0 + 6.0), (FX0 + 4.0, KY0 + 2.3), (FX0 + 11.5, KY0 + 2.3)): bolt(IC, HC + '_foot_bolt', (bx_, by_, FOOTZ), Z, 0.9, 0.5)
box(IC, HC + '_plinth', 'gasket', (LEGX + 0.8, CY0, FOOTZ), (XBK, KY0 - 0.8, PLZ), omit=('-z', '+z')); box(IC, HC + '_plinth', 'gasket', (LEGX + 0.8, KY1 + 0.8, SINK), (XBK, CY1, PLZ), omit=('-z', '+z'))
LD = np.array([LEGX - XA, 0.0, LEGZ - LIPZ]); LLEN = float(np.linalg.norm(LD)); LD /= LLEN; LN = np.array([LD[2], 0.0, -LD[0]]); LO = np.array([XA, 0.0, LIPZ])           # along the raked leg, its outward normal (aft and down)
COV = ((8.0, 38.0), (CY0 + 1.8, KY0 - 1.8), 0.5); G.frame_box(IC, HC + '_cover', 'alloy', LO, (LD, Y, LN), (COV[0][0], COV[1][0], 0.0), (COV[0][1], COV[1][1], COV[2]), omit=('-z',))
for t_ in (COV[0][0] + 2.2, COV[0][1] - 2.2):
    for y_ in (COV[1][0] + 1.3, COV[1][1] - 1.3): bolt(IC, HC + '_cover_bolt', LO + t_ * LD + y_ * Y + COV[2] * LN, LN, 0.6, 0.3, zone='ring')
# ================================================================== 06 screen: thin frame, seat stepped back, glass stepped back again; 07 hood: brow and end walls in one sheet
K = SIGHT_K; XH0, XF, XSF, XG, XB, XE = 1108.0, 1116.0, 1117.5, 1118.5, 1125.0, 1114.5; ZT0 = 103.3; HT = 0.6; zt = lambda x: ZT0 - K * (x - XH0); zu = lambda x: zt(x) - HT                    # the brow top lies along the seated sight line over the old screen top
DY0, DY1, DH, SM, FM, SMS, FMS = -322.0, -206.0, 28.0, 0.8, 0.8, 0.5, 0.6; SY0, SY1 = DY0 - SMS, DY1 + SMS; FY0, FY1 = SY0 - FMS, SY1 + FMS                                            # side stiles narrower than the rails: every cm beside the display is outside the old outline of the screen
ZFT = zu(XF); SZ1 = ZFT - FM; DZ1 = SZ1 - SM; DZ0 = DZ1 - DH; SZ0 = DZ0 - SM; ZHB = SZ0 - FM
# end walls: each lies in the vertical plane through the seated eye and the outer edge of the frame, so the seat sees only its 0.6 cm edge; the sheet is added on the outside
ey = float(EYE_SEAT[1]); rr = (XH0 - EYE_SEAT[0]) / (XF - EYE_SEAT[0]); WIN = {-1: (ey + (FY0 - ey) * rr, FY0), 1: (ey + (FY1 - ey) * rr, FY1)}; WC = {s: HT * math.hypot(XF - XH0, WIN[s][1] - WIN[s][0]) / (XF - XH0) for s in (-1, 1)}
yi = lambda s, x: WIN[s][0] + (WIN[s][1] - WIN[s][0]) * (x - XH0) / (XF - XH0); yo = lambda s, x: yi(s, x) + s * WC[s]; HY0, HY1 = yo(-1, XF), yo(1, XF)
R_F = [(FY0, ZHB), (FY1, ZHB), (FY1, ZFT), (FY0, ZFT)]; R_S = [(SY0, SZ0), (SY1, SZ0), (SY1, SZ1), (SY0, SZ1)]; R_D = [(DY0, DZ0), (DY1, DZ0), (DY1, DZ1), (DY0, DZ1)]
frame4(IC, HS + '_frame', 'alloy', R_F, R_S, lambda y, z: (XF, y, z), -X); frame4(IC, HS + '_seat', 'gasket', R_S, R_D, lambda y, z: (XSF, y, z), -X)
def returns(piece, zone, R, xa, xb):
    c = np.array([0.0, (R[0][0] + R[2][0]) / 2, (R[0][1] + R[2][1]) / 2])
    for k in range(4): a, b = R[k], R[(k + 1) % 4]; m = np.array([0.0, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2]); Q(piece, zone, [(xa, *a), (xa, *b), (xb, *b), (xb, *a)], c - m)
returns(HS + '_frame', 'alloy', R_S, XF, XSF); returns(HS + '_seat', 'gasket', R_D, XSF, XG); Q(HS, 'screen', [(XG, *R_D[0]), (XG, *R_D[1]), (XG, *R_D[2]), (XG, *R_D[3])], -X)
Q(HS + '_hood', 'console', [(XH0, yo(-1, XH0), zt(XH0)), (XH0, yo(1, XH0), zt(XH0)), (XF, HY1, zt(XF)), (XB, HY1, zt(XB)), (XB, HY0, zt(XB)), (XF, HY0, zt(XF))], Z)
Q(HS + '_hood', 'console', [(XH0, yi(-1, XH0), zu(XH0)), (XH0, yi(1, XH0), zu(XH0)), (XF, FY1, zu(XF)), (XF, FY0, zu(XF))], -Z); Q(HS + '_hood', 'console', [(XH0, yo(-1, XH0), zu(XH0)), (XH0, yo(1, XH0), zu(XH0)), (XH0, yo(1, XH0), zt(XH0)), (XH0, yo(-1, XH0), zt(XH0))], -X)
for sg in (-1, 1):
    wn = np.array([-(WIN[sg][1] - WIN[sg][0]), XF - XH0, 0.0]) * sg                                                      # outward normal of the end wall in plan
    Q(HS + '_hood', 'console', [(XH0, yo(sg, XH0), zt(XH0)), (XF, yo(sg, XF), zt(XF)), (XF, yo(sg, XF), ZHB), (XE, yo(sg, XE), ZHB), (XH0, yo(sg, XH0), zu(XH0))], wn); Q(HS + '_hood', 'console', [(XH0, yi(sg, XH0), zu(XH0)), (XF, yi(sg, XF), zu(XF)), (XF, yi(sg, XF), ZHB), (XE, yi(sg, XE), ZHB)], -wn)
    Q(HS + '_hood', 'console', [(XH0, yo(sg, XH0), zu(XH0)), (XH0, yi(sg, XH0), zu(XH0)), (XE, yi(sg, XE), ZHB), (XE, yo(sg, XE), ZHB)], (-1.0, 0, -0.2)); Q(HS + '_hood', 'console', [(XE, yo(sg, XE), ZHB), (XE, yi(sg, XE), ZHB), (XF, yi(sg, XF), ZHB), (XF, yo(sg, XF), ZHB)], -Z)
    Q(HS + '_housing', 'console', [(XF, yo(sg, XF), ZHB), (XB, yo(sg, XF), ZHB), (XB, yo(sg, XF), zt(XB)), (XF, yo(sg, XF), zt(XF))], sg * Y)
Q(HS + '_housing', 'console', [(XF, HY0, ZHB), (XF, HY1, ZHB), (XB, HY1, ZHB), (XB, HY0, ZHB)], -Z); Q(HS + '_housing', 'console', [(XB, HY0, ZHB), (XB, HY1, ZHB), (XB, HY1, zt(XB)), (XB, HY0, zt(XB))], X)
# ================================================================== 08 two short stanchions carry the housing over the shelf; the cable drops between them
SUP = ((-316.0, -309.0), (-219.0, -212.0))
for ya, yb in SUP:
    box(IC, HS + '_support', 'alloy', (1117.0, ya, ZS), (1124.0, yb, ZHB), omit=('-z', '+z')); box(IC, HS + '_support_base', 'alloy', (1113.5, ya - 2.0, ZS), (1127.0, yb + 2.0, ZS + 0.6), omit=('-z',)); bolt(IC, HS + '_support_bolt', (1115.2, (ya + yb) / 2, ZS + 0.6), Z, 0.7, 0.4)
cyl(IC, HS + '_cable_rnd', 'gasket', (1121.0, -264.0, ZS), (1121.0, -264.0, ZHB), 1.6, 10, (False, False))
el = lambda x, z: math.degrees(math.atan2(z - EYE_SEAT[2], x - EYE_SEAT[0]))
INFO['helm'] = {'seatedEyeUECm': EYE_SEAT.tolist(), 'oldConsoleBoxUECm': {'min': list(HELM_BOX[0]), 'max': list(HELM_BOX[1])}, 'oldScreenUECm': {'min': list(SCREEN_OLD[0]), 'max': list(SCREEN_OLD[1])},
                'screen': {'displayUECm': {'x': XG, 'y': [DY0, DY1], 'z': [round(DZ0, 2), round(DZ1, 2)]}, 'displaySizeCm': [DY1 - DY0, DH], 'oldDisplaySizeCm': [116.0, 28.0], 'depthsX': {'frameFront': XF, 'seat': XSF, 'glass': XG}, 'frameCm': {'rails': FM, 'stiles': FMS}, 'seatCm': {'rails': SM, 'stiles': SMS}, 'frameReturnCm': XSF - XF, 'seatReturnCm': XG - XSF, 'frameOuterY': [FY0, FY1], 'frameZ': [round(ZHB, 2), round(ZFT, 2)],
                           'displayFace': 'one quad, piece helm_screen, zone screen (as the old screen face)'},
                'hood': {'sheetCm': HT, 'browAftEdgeUECm': [XH0, round(zu(XH0), 2), round(zt(XH0), 2)], 'browOverhangCm': XF - XH0, 'topSlope': 'the top follows the seated sight line over the old top edge of the screen (%.4f per cm)' % K, 'endWalls': {'outerYAtTheFrame': [round(HY0, 3), round(HY1, 3)], 'innerYAtTheBrowEdge': [round(yi(-1, XH0), 3), round(yi(1, XH0), 3)], 'outerYAtTheBrowEdge': [round(yo(-1, XH0), 3), round(yo(1, XH0), 3)], 'aftEdge': 'from the brow edge at X %.0f down to X %.1f at the bottom' % (XH0, XE),
                                      'plan': 'each end wall lies in the vertical plane through the seated eye and the outer edge of the frame; the 0.6 cm sheet is added outside', 'widerThanTheOldScreenAtTheFramePlaneCm': [round(DY0 - HY0, 2), round(HY1 - DY1, 2)]},
                         'topEdgeElevationDeg': {'old screen top': round(el(1116.0, 102.0), 2), 'brow aft top edge': round(el(XH0, zt(XH0)), 2), 'brow at the back': round(el(XB, zt(XB)), 2)}},
                'support': {'stanchionsY': [list(s) for s in SUP], 'stanchionX': [1117.0, 1124.0], 'shelfZ': ZS, 'housingBottomZ': round(ZHB, 2), 'gapUnderHousingCm': round(ZHB - ZS, 2), 'clearSpanBetweenStanchionsCm': SUP[1][0] - SUP[0][1], 'cable': 'one dark conduit r 1.6 at Y -264'},
                'shell': {'deskTop': {'aftEdge': [XA, ZA], 'rear': [XS, ZS], 'slopeDeg': round(math.degrees(math.atan2(ZS - ZA, XS - XA)), 1), 'oldTopZ': 74.0}, 'frontLipZ': [LIPZ, ZA], 'cheeksY': [[CY0, KY0], [KY1, CY1]], 'cheekLeg': {'from': [XA, LIPZ], 'to': [LEGX, LEGZ]},
                          'kneeRecess': {'y': [KY0, KY1], 'depthCm': KNEE_X - XA, 'heightCm': KNEE_Z, 'widthCm': KY1 - KY0}, 'sideLedge': 'the batch 02 ledge, brackets and grab bar on the starboard end stay; the starboard cheek carries them'},
                'foot': {'side': 'port (the side met when walking in along route R2)', 'plateUECm': {'x': [FX0, XBK], 'y': [CY0, KY0 + 4.5], 'z': [0.0, FOOTZ]}, 'intoDeckCm': -SINK, 'bolts': 3, 'plinth': 'dark, set back 0.8 cm under the shell, Z %.1f..%.1f' % (FOOTZ, PLZ), 'serviceCover': {'on': 'the raked aft face of the port leg', 'sizeCm': [COV[0][1] - COV[0][0], round(COV[1][1] - COV[1][0], 1)], 'proudCm': COV[2], 'fasteners': 4}},
                'colourRoles': {'alloy': 'desk top, screen frame, stanchions, foot plate, service cover', 'console': 'shell, hood, housing', 'gasket': 'seat of the glass, knee wall, plinth, cable', 'screen': 'display', 'ring': 'cover fasteners'}}
# ================================================================== merge
D = np.load(BASE); n0 = D['n']; off = np.r_[0, np.cumsum(n0)]; part0 = D['part'].astype(str); piece0 = D['piece'].astype(str); drop = np.zeros(len(n0), bool)
for p, names in DROP.items(): assert set(names) <= set(piece0[part0 == p]), (p, names); drop |= (part0 == p) & np.isin(piece0, names)
keep = np.flatnonzero(~drop); new = G.FACES; assert {f_['part'] for f_ in new} <= set(DROP)
np.savez_compressed(os.path.join(WORK, 'data', 'pieces.npz'), n=np.r_[n0[keep], [len(f_['pts']) for f_ in new]], pts=np.r_[np.concatenate([D['pts'][off[i]:off[i + 1]] for i in keep]), np.concatenate([f_['pts'] for f_ in new])],
                    part=np.r_[part0[keep], [f_['part'] for f_ in new]], piece=np.r_[piece0[keep], [f_['piece'] for f_ in new]], zone=np.r_[D['zone'].astype(str)[keep], [f_['zone'] for f_ in new]], isNew=np.r_[np.zeros(len(keep), bool), np.ones(len(new), bool)])
tri = lambda mask_n: int(sum(v - 2 for v in mask_n)); nf = new
REISSUE = {IC: {'base': 'candidate-b2-g2-crew-stations', 'droppedPieces': DROP[IC], 'droppedFaces': int(drop.sum()), 'newFaces': len(nf), 'newPieces': sorted({f_['piece'] for f_ in nf}), 'trianglesBase': tri(n0[part0 == IC]), 'triangles': tri(n0[(part0 == IC) & ~drop]) + tri([len(f_['pts']) for f_ in nf])}}
C = jl(BASEC); C2 = copy.deepcopy(C); b = next(x for x in C2['furniture'] if x['name'] == 'helm_screen'); old = copy.deepcopy(b); b['min'] = [XH0, math.floor(HY0 * 10) / 10, ZS]; b['max'] = [XBK, math.ceil(HY1 * 10) / 10, round(zt(XH0), 1)]
C2['revision'] = 'TL26-BATCH-04 group 2: over batch 03 (one box changed)'; json.dump(C2, open(os.path.join(WORK, 'data', 'collision-proposal.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
json.dump({'schema': 'tl26-collision-diff/1', 'base': 'candidate-b3-g2-glovebox-a/data/collision-proposal.json', 'baseCounts': C.get('counts'), 'counts': C2['counts'], 'removed': [], 'added': [], 'changed': [{'from': old, 'to': copy.deepcopy(b)}],
           'note': 'helm_screen follows the hood (aft to X 1108, 2.6 cm wider on each side, 1.3 cm higher at its aft edge, down to the shelf); helm_console keeps its box: the new shell stands inside it and is lower (desk top 61.5..66 instead of 74)'},
          open(os.path.join(WORK, 'data', 'collision-diff.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
json.dump({'schema': 'tl26-batch04-group/1', 'group': 2, 'items': ['06 screen set into the console', '07 hood: brow and end walls', '08 how the console carries the screen', '09 lower half of the console shell', '10 port foot on the deck'], 'frame': 'UE cm, +X forward, +Y starboard, +Z up, deck Z 0',
           'reissue': REISSUE, **INFO}, open(os.path.join(WORK, 'data', 'group.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('H2_LAYOUT new faces', len(new)); print({p: (v['trianglesBase'], v['triangles'], v['droppedFaces'], v['newFaces']) for p, v in REISSUE.items()}); print('ship', tri(np.r_[n0[keep], [len(f_['pts']) for f_ in new]])); print(json.dumps(INFO['helm']['screen'], ensure_ascii=False)); print(INFO['helm']['hood']['topEdgeElevationDeg'], INFO['helm']['support'])
