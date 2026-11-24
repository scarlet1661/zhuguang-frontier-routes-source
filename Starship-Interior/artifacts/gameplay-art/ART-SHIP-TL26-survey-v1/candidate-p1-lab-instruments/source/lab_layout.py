# ART-SHIP-TL26 "Tinglan" TL26-LAB-01 (Claude): the two instruments on the analysis bench of the starboard lab, rebuilt inside their P0 footprints.
# Reads the frozen P0 pieces (staging-p0/data/pieces.npz), drops the faces of the pieces 'microscope' and 'analyser' of SM_TL26_Interior_Sample and
# appends the new faces; every other face of the ship is passed through untouched. UE cm, +X forward, +Y starboard, +Z up, deck Z 0, bench top Z 90.
# The operator stands on the -X side of the bench. P0 envelopes (also the P0 collision boxes, which stay valid):
#   microscope  X 350..380 (depth 30), Y 200..235 (width 35), Z up to 124
#   analyser    X 345..388 (depth 43), Y 250..330 (width 80), Z up to 135
# Colour roles (existing swatches only): 'accent' = what the sample touches (as the tray and the hatch), 'rail' = what a hand grips (as the hand rails),
# 'console' bodies as P0, 'alloy' optics tubes and fixings, 'graphite' the pillar, 'gasket' rubber / seals / bolt heads, 'screen' lenses and the display.
# Usage: python lab_layout.py <staging-p0 dir> <work dir>
import sys, os, json, math
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import tl_geo as G
P0, WORK = sys.argv[1], sys.argv[2]; os.makedirs(os.path.join(WORK, 'data'), exist_ok=True)
PART = 'SM_TL26_Interior_Sample'; BENCH = 90.0
ENV = {'microscope': ((350.0, 200.0, 90.0), (380.0, 235.0, 124.0)), 'analyser': ((345.0, 250.0, 90.0), (388.0, 330.0, 135.0))}
X, Y, Z = np.eye(3)
def F(piece, zone, pts, hint):
    """polygon whose visible side faces hint"""
    pts = np.array(pts, float); G.face(PART, piece, zone, pts, pts.mean(0) - 1000.0 * np.asarray(hint, float))
def capfan(piece, zone, pts, anchor, hint):
    """polygon as triangles fanned from pts[anchor] (used where a neighbour's corner lies on an edge, so the cap has no T-junction and no sliver)"""
    n = len(pts)
    for k in range(1, n - 1): F(piece, zone, [pts[anchor], pts[(anchor + k) % n], pts[(anchor + k + 1) % n]], hint)
def prism_y(piece, zone, prof, y0, y1, skip=(), caps=(True, True), zones=None):
    """convex (x, z) profile extruded along Y; skip = indices of profile edges left open; caps at y0 / y1 as centroid fans"""
    c = np.array([np.mean([p[0] for p in prof]), (y0 + y1) / 2, np.mean([p[1] for p in prof])]); n = len(prof)
    for k in range(n):
        if k in skip: continue
        a, b = prof[k], prof[(k + 1) % n]; G.face(PART, piece, (zones or {}).get(k, zone), [(a[0], y0, a[1]), (b[0], y0, b[1]), (b[0], y1, b[1]), (a[0], y1, a[1])], c)
    for yy, on in ((y0, caps[0]), (y1, caps[1])):
        if on: G.fan(PART, piece, zone, [(p[0], yy, p[1]) for p in prof], c)
def box(piece, zone, lo, hi, omit=(), zones=None): G.box(PART, piece, zone, lo, hi, omit, zones)
def cyl(piece, zone, p0, p1, r, seg=16, caps=(True, True), r1=None): G.cyl(PART, piece, zone, p0, p1, r, seg, caps, r1)
def ring(axis_p, ax, r, seg):
    ax = np.asarray(ax, float); ax = ax / np.linalg.norm(ax); u = np.cross(ax, [0, 0, 1.0]); u = u / np.linalg.norm(u) if np.linalg.norm(u) > 1e-6 else np.array([1.0, 0, 0]); v = np.cross(ax, u)
    return [np.asarray(axis_p, float) + r * (math.cos(2 * math.pi * k / seg) * u + math.sin(2 * math.pi * k / seg) * v) for k in range(seg)]
def bolt(piece, p, ax, r=1.0, h=0.7):
    """hexagon head standing on a surface at p along ax (the hidden base is left open)"""
    p = np.asarray(p, float); ax = np.asarray(ax, float); cyl(piece, 'gasket', p, p + h * ax, r, 6, (False, True))
def bracket(piece, wall_pt, out, along, length=12.0, foot=4.0, top=100.0, t=1.0, bolt_z=96.5):
    """hold-down angle: a foot plate lying on the bench (open underneath) and a leg standing against the instrument wall (the face against the wall is
    left out), one bolt into the bench and one into the instrument. wall_pt = centre of the angle on the wall line at bench level."""
    o = np.array([wall_pt[0], wall_pt[1], BENCH], float); out = np.asarray(out, float); al = np.asarray(along, float); h = length / 2
    P = lambda a, u, z: o + a * al + u * out + (z - BENCH) * Z
    F(piece, 'alloy', [P(-h, t, BENCH + t), P(h, t, BENCH + t), P(h, foot, BENCH + t), P(-h, foot, BENCH + t)], Z)                       # foot plate, top
    F(piece, 'alloy', [P(-h, foot, BENCH), P(h, foot, BENCH), P(h, foot, BENCH + t), P(-h, foot, BENCH + t)], out)                     # foot plate, outer edge
    F(piece, 'alloy', [P(-h, t, BENCH + t), P(h, t, BENCH + t), P(h, t, top), P(-h, t, top)], out)                                     # leg, outer face
    F(piece, 'alloy', [P(-h, 0, top), P(h, 0, top), P(h, t, top), P(-h, t, top)], Z)                                                   # leg, top edge
    for s in (-h, h):
        capfan(piece, 'alloy', [P(s, 0, BENCH), P(s, foot, BENCH), P(s, foot, BENCH + t), P(s, t, BENCH + t), P(s, 0, BENCH + t)], 3, al * np.sign(s))   # foot end, fanned from the leg's corner
        F(piece, 'alloy', [P(s, 0, BENCH + t), P(s, t, BENCH + t), P(s, t, top), P(s, 0, top)], al * np.sign(s))                        # leg end
    bolt(piece + '_bolt', P(0, (t + foot) / 2 + 0.2, BENCH + t), Z); bolt(piece + '_bolt', P(0, t, bolt_z), out)
INFO = {}
# ================================================================== stereo microscope (next to the pass hatch): low, C-shaped, open over the stage
MY = 217.5; SX = 359.5                                           # centre line; optical axis = stage centre
for fx, fy in ((354.0, 205.0), (354.0, 230.0), (371.0, 205.0), (371.0, 230.0)): cyl('microscope_foot', 'gasket', (fx, fy, BENCH), (fx, fy, 91.0), 1.6, 8, (False, False))
prism_y('microscope_base', 'console', [(351.0, 91.0), (376.0, 91.0), (376.0, 94.0), (352.5, 94.0), (351.0, 92.5)], 202.5, 232.5, skip=(0,))        # 3 cm slab, front edge chamfered, open underneath
for ly in (205.0, 224.0):                                        # two rear lugs bolted to the bench top
    box('microscope_lug', 'alloy', (376.0, ly, BENCH), (379.8, ly + 6.0, 92.6), omit=('-z', '-x')); bolt('microscope_lug_bolt', (377.9, ly + 3.0, 92.6), Z, 1.15)
cyl('microscope_stage_seat_rnd', 'gasket', (SX, MY, 94.0), (SX, MY, 94.3), 6.8, 20, (False, True)); cyl('microscope_stage_rnd', 'accent', (SX, MY, 94.3), (SX, MY, 94.8), 5.9, 20, (False, True))
PX = 372.5                                                       # pillar at the rear of the base
cyl('microscope_pillar_rnd', 'graphite', (PX, MY, 94.0), (PX, MY, 104.0), 2.3, 16, (False, False)); cyl('microscope_pillar_rnd', 'graphite', (PX, MY, 114.0), (PX, MY, 117.5), 2.3, 16, (False, True))
box('microscope_carriage', 'console', (368.5, 212.5, 104.0), (376.0, 222.5, 114.0))
for s in (1, -1):                                                # focus wheels on both sides of the carriage, rims towards the operator
    y0 = MY + 5.0 * s; cyl('microscope_focus_shaft', 'alloy', (PX, y0, 109.0), (PX, y0 + 3.2 * s, 109.0), 0.9, 8, (False, False)); cyl('microscope_focus_rnd', 'rail', (PX, y0 + 3.2 * s, 109.0), (PX, y0 + 6.0 * s, 109.0), 3.2, 16)
prism_y('microscope_arm', 'console', [(363.0, 108.5), (368.5, 105.5), (368.5, 112.5), (363.0, 115.0)], 214.5, 220.5, skip=(1, 3))                  # arm from the carriage to the head (both ends butt against them)
prism_y('microscope_head', 'console', [(353.5, 107.0), (363.0, 107.0), (363.0, 116.0), (358.5, 116.0), (353.5, 111.0)], 210.5, 224.5)              # optics head; the 45 degree facet carries the eyepieces
cyl('microscope_objective_rnd', 'alloy', (SX, MY, 107.0), (SX, MY, 104.2), 3.8, 16, (False, False), r1=3.0); G.fan(PART, 'microscope_objective_lens', 'screen', ring((SX, MY, 104.2), (0, 0, -1), 3.0, 16), (SX, MY, 106.0), centre=(SX, MY, 104.2))
E = np.array([-1.0, 0, 1.0]) / math.sqrt(2)                      # eyepiece axis: up and towards the operator
for s in (1, -1):
    e0 = np.array([356.0, MY + 3.4 * s, 113.5]); e1 = e0 + 4.4 * E; e2 = e0 + 6.0 * E
    cyl('microscope_eyepiece_rnd', 'alloy', e0, e1, 1.6, 16, (False, False)); cyl('microscope_eyecup_rnd', 'gasket', e1, e2, 2.0, 16, (False, False))
    G.zipper(PART, 'microscope_eyecup_back', 'gasket', ring(e1, E, 2.0, 16), ring(e1, E, 1.6, 16), e2); G.fan(PART, 'microscope_eyepiece_lens', 'screen', ring(e2, E, 2.0, 16), e0, centre=e2)
INFO['microscope'] = {'opticalAxisUECm': [SX, MY], 'stageTopZ': 94.8, 'stageDiameterCm': 11.8, 'objectiveLensZ': 104.2, 'clearHeightOverStageCm': round(104.2 - 94.8, 1), 'stageOpenSides': ['-X (operator)', '-Y', '+Y'],
                      'eyepieceEndsUECm': [[round(v, 2) for v in (np.array([356.0, MY + 3.4 * s, 113.5]) + 6.0 * E)] for s in (1, -1)], 'eyepieceAxisUE': [round(v, 4) for v in E], 'eyepieceSpacingCm': 6.8,
                      'focusWheels': {'axisUECm': [PX, 109.0], 'radiusCm': 3.2, 'outerFacesY': [MY - 11.0, MY + 11.0], 'headWidthY': [210.5, 224.5]}, 'pillar': {'centreUECm': [PX, MY], 'radiusCm': 2.3, 'topZ': 117.5},
                      'support': 'slab base on four rubber feet; two rear lugs with one bolt each into the bench top', 'note': 'the eyepieces end 118 cm above the deck: the height of a seated eye on the 55 cm stool'}
# ================================================================== enclosed sample analyser: low loading chamber with a sloped front and a hatch, tall analysis tower
XF, XB, ZU = 350.5, 383.5, 93.0; AY0, AYM, AY1 = 254.5, 290.0, 325.5; ZDECK, ZTOW = 120.0, 132.0
FA = np.array([XF, 100.0]); FB = np.array([XF + 17.0, ZDECK]); FL = float(np.linalg.norm(FB - FA)); U2 = (FB - FA) / FL; N2 = np.array([-U2[1], U2[0]])       # sloped front in (x, z): up-slope direction, outward normal
sp = lambda s, y, off=0.0: np.array([FA[0] + s * U2[0] + off * N2[0], y, FA[1] + s * U2[1] + off * N2[1]])
for fx, fy in ((355.5, 259.5), (355.5, 320.5), (378.5, 259.5), (378.5, 320.5)): cyl('analyser_foot_rnd', 'gasket', (fx, fy, BENCH), (fx, fy, ZU), 2.5, 16, (False, False))
S0, S1, OY0, OY1 = 2.5, 18.5, 262.25, 282.25                    # the loading mouth in the sloped front (along the slope, along Y)
# chamber body: underside, back, deck, low front; the sloped front is a frame of four mitred quads round the mouth; the end towards the tower is left open (it lies against the tower)
F('analyser_body', 'console', [(XF, AY0, ZU), (XB, AY0, ZU), (XB, AYM, ZU), (XF, AYM, ZU)], -Z); F('analyser_body', 'console', [(XB, AY0, ZU), (XB, AYM, ZU), (XB, AYM, ZDECK), (XB, AY0, ZDECK)], X)
F('analyser_body', 'console', [(FB[0], AY0, ZDECK), (XB, AY0, ZDECK), (XB, AYM, ZDECK), (FB[0], AYM, ZDECK)], Z); F('analyser_body', 'console', [(XF, AY0, ZU), (XF, AYM, ZU), (XF, AYM, FA[1]), (XF, AY0, FA[1])], -X)
G.fan(PART, 'analyser_body', 'console', [(XF, AY0, ZU), (XB, AY0, ZU), (XB, AY0, ZDECK), (FB[0], AY0, ZDECK), (XF, AY0, FA[1])], (367.0, 272.0, 106.0))
NF = np.array([N2[0], 0, N2[1]]); O4 = [(0.0, AY0), (0.0, AYM), (FL, AYM), (FL, AY0)]; I4 = [(S0, OY0), (S0, OY1), (S1, OY1), (S1, OY0)]
for k in range(4): F('analyser_front', 'console', [sp(*O4[k]), sp(*O4[(k + 1) % 4]), sp(*I4[(k + 1) % 4]), sp(*I4[k])], NF)
BZ, BH = 1.4, 0.5; O5 = [(S0 - BZ, OY0 - BZ), (S0 - BZ, OY1 + BZ), (S1 + BZ, OY1 + BZ), (S1 + BZ, OY0 - BZ)]; mc = sp((S0 + S1) / 2, (OY0 + OY1) / 2)      # raised seal land round the mouth
for k in range(4):
    a, b, c, d = O5[k], O5[(k + 1) % 4], I4[(k + 1) % 4], I4[k]; mid_o = (sp(*a) + sp(*b)) / 2; mid_i = (sp(*c) + sp(*d)) / 2
    F('analyser_mouth_frame', 'alloy', [sp(*a, BH), sp(*b, BH), sp(*c, BH), sp(*d, BH)], NF); F('analyser_mouth_frame', 'alloy', [sp(*a), sp(*b), sp(*b, BH), sp(*a, BH)], mid_o - mc); F('analyser_mouth_frame', 'alloy', [sp(*d), sp(*c), sp(*c, BH), sp(*d, BH)], mc - mid_i)
# chamber: lining seen through the mouth; level floor with the sample seat standing on it
ZFL, XBK = 99.0, 374.5; plo = sp(S0, 0); phi = sp(S1, 0); CAV = [(plo[0], plo[2]), (plo[0], ZFL), (XBK, ZFL), (XBK, phi[2]), (phi[0], phi[2])]; cc = np.array([363.0, 272.25, 106.0])
for k in range(4): a, b = CAV[k], CAV[k + 1]; G.face(PART, 'analyser_chamber', 'ceramic', [(a[0], OY0, a[1]), (b[0], OY0, b[1]), (b[0], OY1, b[1]), (a[0], OY1, a[1])], cc, False)
for yy in (OY0, OY1): G.fan(PART, 'analyser_chamber', 'ceramic', [(p[0], yy, p[1]) for p in CAV], cc, False)
SEAT = (361.5, 272.25); cyl('analyser_seat_collar_rnd', 'alloy', (*SEAT, ZFL), (*SEAT, ZFL + 1.0), 5.4, 16, (False, True)); cyl('analyser_seat_rnd', 'accent', (*SEAT, ZFL + 1.0), (*SEAT, 105.2), 4.2, 16, (False, True))
# hatch: hinged above the mouth on the sloped front, drawn open (static pose). Local frame of the leaf: d from the hinge axis to the free edge, m = outer face normal.
SH, HOFF, OPEN = 20.6, 1.3, 95.0; HC = sp(SH, 0, HOFF); HC = np.array([HC[0], HC[2]]); LID_Y = (257.5, 287.0); LL = 20.2
def lid_axes(theta):
    c, s = math.cos(math.radians(theta)), math.sin(math.radians(theta)); R = lambda v: np.array([v[0] * c + v[1] * s, -v[0] * s + v[1] * c]); return R(-U2), R(N2)
D2, M2 = lid_axes(OPEN); D3 = np.array([D2[0], 0, D2[1]]); M3 = np.array([M2[0], 0, M2[1]]); HO = np.array([HC[0], 0.0, HC[1]])
def lbox(piece, zone, d, y, m, omit=()): G.frame_box(PART, piece, zone, HO, (D3, Y, M3), (d[0], y[0], m[0]), (d[1], y[1], m[1]), omit)
lbox('analyser_lid', 'console', (1.3, LL), LID_Y, (-0.5, 1.7))                                                                       # the leaf, 2.2 cm thick
lbox('analyser_lid_seal', 'gasket', (SH - S1 + 0.3, SH - S0 - 0.3), (OY0 + 0.3, OY1 - 0.3), (-1.5, -0.5), omit=('+z',))             # plug seal on the inner face, the size of the mouth
for ya in (264.0, 278.9): lbox('analyser_lid_grip_arm', 'rail', (LL, 22.4), (ya, ya + 1.6), (0.0, 1.2), omit=('-x', '+x'))          # pull bar beyond the free edge, reachable from both faces
lbox('analyser_lid_grip', 'rail', (22.2, 23.8), (262.0, 282.5), (-0.2, 1.4))
for ya in (259.0, 280.5): cyl('analyser_hinge', 'alloy', (HC[0], ya, HC[1]), (HC[0], ya + 5.0, HC[1]), 1.3, 12)
# tower: display on the operator face, vent slats on top, one cable gland at the back
box('analyser_tower', 'console', (XF, AYM, ZU), (XB, AY1, ZTOW)); box('analyser_display', 'gasket', (XF - 0.6, 295.0, 108.0), (XF, 321.0, 127.5), omit=('+x',), zones={'-x': 'screen'})
for k in range(4): yv = 296.0 + 6.5 * k; box('analyser_vent', 'gasket', (363.0, yv, ZTOW), (380.0, yv + 1.6, ZTOW + 0.5), omit=('-z',))
cyl('analyser_gland', 'alloy', (XB, 307.75, 118.0), (XB + 2.0, 307.75, 118.0), 2.2, 12, (False, True))
# hold-down angles: one on each end, two on the back
bracket('analyser_bracket', (368.0, AY0), -Y, X); bracket('analyser_bracket', (368.0, AY1), Y, X); bracket('analyser_bracket', (XB, 268.25), X, Y); bracket('analyser_bracket', (XB, 311.75), X, Y)
lid_closed = lid_axes(0.0)
INFO['analyser'] = {'body': {'frontX': XF, 'backX': XB, 'undersideZ': ZU, 'chamberY': [AY0, AYM], 'towerY': [AYM, AY1], 'deckZ': ZDECK, 'towerTopZ': ZTOW},
                    'slopedFront': {'fromUECm': [XF, 100.0], 'toUECm': [float(FB[0]), ZDECK], 'lengthCm': round(FL, 2), 'slopeDeg': round(math.degrees(math.atan2(U2[1], U2[0])), 1)},
                    'mouth': {'alongSlopeCm': [S0, S1], 'y': [OY0, OY1], 'sizeCm': [S1 - S0, OY1 - OY0], 'lowerEdgeUECm': [round(float(plo[0]), 2), round(float(plo[2]), 2)], 'upperEdgeUECm': [round(float(phi[0]), 2), round(float(phi[2]), 2)]},
                    'chamber': {'floorZ': ZFL, 'backX': XBK, 'ceilingZ': round(float(phi[2]), 2)}, 'sampleSeat': {'centreUECm': list(SEAT), 'topZ': 105.2, 'diameterCm': 8.4, 'clearAboveCm': round(float(phi[2]) - 105.2, 1)},
                    'hatch': {'state': 'static, drawn open', 'hingeAxisUECm': {'x': round(float(HC[0]), 3), 'z': round(float(HC[1]), 3), 'along': 'Y', 'y': list(LID_Y)}, 'openAngleDeg': OPEN, 'closedAngleDeg': 0.0,
                              'rotation': 'about the hinge axis (0, 1, 0), right-handed in UE axes: positive angle lifts the free edge (applied here to the geometry itself, the leaf is not a separate part)',
                              'leafCm': {'length': LL - 1.3, 'width': LID_Y[1] - LID_Y[0], 'thickness': 2.2}, 'grip': 'pull bar 20.5 x 1.6 x 1.6 cm beyond the free edge, colour role rail', 'gripCentreOpenUECm': [round(float(HC[0] + 23.0 * D2[0] + 0.6 * M2[0]), 2), 272.25, round(float(HC[1] + 23.0 * D2[1] + 0.6 * M2[1]), 2)],
                              'pieces': ['analyser_lid', 'analyser_lid_seal', 'analyser_lid_grip_arm', 'analyser_lid_grip'], 'closedLeafGapToFrontCm': 0.8, 'mouthFrame': 'raised seal land 1.4 cm wide, 0.5 cm proud; the plug seal on the leaf enters the mouth when closed'},
                    'support': 'four round feet under the body; four hold-down angles (two on the back, one on each end), each with one bolt into the bench and one into the body'}
# ================================================================== merge with the frozen pieces
D = np.load(os.path.join(P0, 'data', 'pieces.npz')); n0 = D['n']; off = np.r_[0, np.cumsum(n0)]; drop = (D['part'] == PART) & np.isin(D['piece'], ['microscope', 'analyser']); keep = np.flatnonzero(~drop)
assert int(drop.sum()) == 10, drop.sum()
new = G.FACES; NEWN = np.array([len(f['pts']) for f in new]); ptsk = np.concatenate([D['pts'][off[f]:off[f + 1]] for f in keep]); ptsn = np.concatenate([f['pts'] for f in new])
for f in new:                                                    # every new face inside the P0 envelope of its instrument
    lo, hi = ENV[f['piece'].split('_')[0]]; assert (f['pts'] >= np.array(lo) - 1e-6).all() and (f['pts'] <= np.array(hi) + 1e-6).all(), (f['piece'], f['pts'].min(0), f['pts'].max(0))
ext = {k: {'min': np.min([f['pts'].min(0) for f in new if f['piece'].startswith(k)], 0).round(3).tolist(), 'max': np.max([f['pts'].max(0) for f in new if f['piece'].startswith(k)], 0).round(3).tolist(),
           'p0Envelope': {'min': list(ENV[k][0]), 'max': list(ENV[k][1])}, 'triangles': int(sum(len(f['pts']) - 2 for f in new if f['piece'].startswith(k))), 'pieces': sorted({f['piece'] for f in new if f['piece'].startswith(k)})} for k in ENV}
np.savez_compressed(os.path.join(WORK, 'data', 'pieces.npz'), n=np.r_[n0[keep], NEWN], pts=np.r_[ptsk, ptsn], part=np.r_[D['part'][keep], np.array([PART] * len(new))], piece=np.r_[D['piece'][keep], np.array([f['piece'] for f in new])],
                    zone=np.r_[D['zone'][keep], np.array([f['zone'] for f in new])], newFrom=np.array(len(keep)))
json.dump({'schema': 'tl26-lab-instruments/1', 'part': PART, 'frame': 'UE cm, +X forward, +Y starboard, +Z up; bench top Z 90; the operator stands on the -X side', 'replacedP0Pieces': ['microscope', 'analyser'], 'removedP0Faces': int(drop.sum()),
           'newFaces': len(new), 'extents': ext, 'colourRoles': {'accent': 'what the sample touches: microscope stage plate, analyser sample seat', 'rail': 'what a hand grips: focus wheels, hatch pull bar', 'console': 'instrument bodies (as P0)',
           'alloy': 'objective, eyepiece tubes, focus shafts, lugs, hold-down angles, hinges, mouth frame, seat collar, gland', 'graphite': 'microscope pillar (structure)', 'gasket': 'rubber feet, seals, eyecups, bolt heads, display bezel, vent slats', 'screen': 'lenses, display face', 'ceramic': 'chamber lining'}, **INFO},
          open(os.path.join(WORK, 'data', 'lab.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('LAB_LAYOUT faces', len(new), 'tris', {k: v['triangles'] for k, v in ext.items()}); print({k: (v['min'], v['max']) for k, v in ext.items()})
