# TL26 helm swivel seat (Claude): version A (thin shell), chosen by the user 2026-11-29 from the preview pair of h2_layout.py; the formal SM_TL26_HelmSeat, put into the B6-R1 ship.
# Differences to the preview: coarser grids where the shell is flat (fewer triangles), no hidden contact faces drawn twice (cushion bottom, armrest posts), the spine plate behind the shell
# instead of through it and under the pan instead of inside it, the swivel disc let into the pan. Version B stays in h2_layout.py.
#   A "shell": a thin shell with a return lip carries the back pad (waist drawn in, shoulders a little wider); a bent spine plate takes the shell down to the swivel carriage
# Both: swivel disc on the fixed pedestal, seat pan with a return rim, cushion whose front edge rolls down, thin armrests with the two grips of the old seat kept face for face.
# Kept: pivot (1010, -230), seat top Z 48, seated eye (1012, -230, 120), the two grips, the pedestal (helm_seat_pedestal in SM_TL26_Interior_Crew, untouched), the 0..80 degree swivel.
# Usage: python h2_layout.py <B6-R1 pieces.npz> <out dir> <A|B>
import sys, os, json, math
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import tl_geo as G
from b2_shape import F, box, cyl, prism, X, Y, Z
BASE, WORK, VAR = sys.argv[1:4]; assert VAR == 'A'; os.makedirs(os.path.join(WORK, 'data'), exist_ok=True); PT = 'SM_TL26_HelmSeat'; PX, PY = 1010.0, -230.0
Q = lambda piece, zone, pts, hint: F(PT, piece, zone, pts, hint)
B = lambda piece, zone, lo, hi, omit=(): box(PT, piece, zone, lo, hi, omit)
W = lambda a, u, z: np.array([PX + a, PY + u, z], float)                                         # seat frame: a forward (+X at t0), u to starboard (+Y), z up
ss = lambda e0, e1, v: 0.0 if v <= e0 else (1.0 if v >= e1 else (lambda t: t * t * (3 - 2 * t))((v - e0) / (e1 - e0)))
def surf(piece, zone, P, hint):
    """quads of a point grid P[i][j] (3D), visible side towards hint (a vector or a function of the quad centre)"""
    for i in range(len(P) - 1):
        for j in range(len(P[0]) - 1):
            q = [P[i][j], P[i + 1][j], P[i + 1][j + 1], P[i][j + 1]]; h = hint(np.mean(q, 0)) if callable(hint) else hint; Q(piece, zone, q, h)
def strip(piece, zone, A, Bp, hint):
    for k in range(len(A) - 1): q = [A[k], A[k + 1], Bp[k + 1], Bp[k]]; Q(piece, zone, q, hint(np.mean(q, 0)) if callable(hint) else hint)
def bar(piece, zone, pts, half_u, t, u0=0.0):
    """flat bar along a polyline in the (a, z) plane, t thick (to the -a / +z side of the line), 2 half_u wide; one closed box per segment"""
    for (a0, z0), (a1, z1) in zip(pts, pts[1:]):
        d = np.array([a1 - a0, z1 - z0]); d /= np.linalg.norm(d); n = np.array([-d[1], d[0]]) * t
        P8 = [W(a + dn[0], u, z + dn[1]) for a, z, dn in ((a0, z0, (0, 0)), (a0, z0, n), (a1, z1, (0, 0)), (a1, z1, n)) for u in (u0 - half_u, u0 + half_u)]
        G.hexa(PT, piece, zone, [P8[0], P8[2], P8[1], P8[3], P8[4], P8[6], P8[5], P8[7]])
D = dict(np.load(BASE)); n0 = D['n']; off = np.r_[0, np.cumsum(n0)]; part0 = D['part'].astype(str); piece0 = D['piece'].astype(str); zone0 = D['zone'].astype(str)
old = np.flatnonzero(part0 == PT); grips = [i for i in old if piece0[i] == 'armrest_grip']; assert len(grips) > 0
for i in grips: G.FACES.append({'part': PT, 'piece': 'armrest_grip', 'zone': zone0[i], 'pts': D['pts'][off[i]:off[i + 1]].copy()})   # the two grips, face for face
INFO = {'variant': VAR, 'frame': 'seat frame a (+X at t0), u (+Y), z; pivot (1010, -230)', 'kept': ['armrest_grip (face for face)', 'helm_seat_pedestal (in SM_TL26_Interior_Crew, untouched)', 'seat top Z 48', 'pivot and 0..80 degree swivel', 'seated eye (1012, -230, 120)']}
# ------------------------------------------------------------------ common: swivel disc, seat pan with a return rim, cushion with a rolled front edge, armrests
# the swivel disc's top is let 0.3 cm into the pan
cyl(PT, 'swivel_disc_rnd', 'alloy', W(0, 0, 37.7), W(0, 0, 39.5), 12.5, 20, caps=(True, False)); cyl(PT, 'swivel_ring_rnd', 'gasket', W(0, 0, 37.7), W(0, 0, 38.3), 13.2, 20, caps=(False, False))
PA0, PA1, PU, PZ0, PZ1, RIM = -26.0, 22.0, 24.0, 39.2, 40.2, 43.0
B('pan', 'liner', W(PA0, -PU, PZ0), W(PA1, PU, PZ1)); B('pan_rim', 'liner', W(PA0 + 4.0, -PU, PZ1), W(PA1 - 2.0, -PU + 0.8, RIM), omit=('-z',)); B('pan_rim', 'liner', W(PA0 + 4.0, PU - 0.8, PZ1), W(PA1 - 2.0, PU, RIM), omit=('-z',))
CP =[(-25.0, 40.2), (-25.0, 47.0), (-22.0, 48.0), (16.0, 48.0), (21.0, 47.4), (24.5, 45.6), (26.3, 43.0), (26.0, 41.0), (24.0, 40.2)]          # cushion profile (a, z): flat seat, front edge rolled down
CU = 23.0
def cushion():
    """cushion as a prism of the profile CP across u, with the two side faces fanned from the centroid; side edges eased by a second, 1.2 cm narrower skin at the top"""
    c = np.mean(CP, 0); area = sum(CP[i][0] * CP[(i + 1) % len(CP)][1] - CP[(i + 1) % len(CP)][0] * CP[i][1] for i in range(len(CP)))
    for k in range(len(CP) - 1):                                                                 # the bottom (last edge, on the pan) is a hidden contact face and is left out
        a0, z0 = CP[k]; a1, z1 = CP[(k + 1) % len(CP)]; e = np.array([a1 - a0, z1 - z0]); nrm = np.array([e[1], -e[0]]) * (1 if area > 0 else -1)
        Q('cushion_rnd', 'seat', [W(a0, -CU, z0), W(a1, -CU, z1), W(a1, CU, z1), W(a0, CU, z0)], (nrm[0], 0.0, nrm[1]))
    for u, sg in ((-CU, -1.0), (CU, 1.0)):
        for k in range(len(CP)): a0, z0 = CP[k]; a1, z1 = CP[(k + 1) % len(CP)]; Q('cushion_side', 'seat', [W(c[0], u, c[1]), W(a0, u, z0), W(a1, u, z1)], sg * Y)
cushion()
for sg in (-1.0, 1.0):                                                                          # armrests: a slim padded rail on one bent post from the pan rim; the old grip stays at the front end
    u0, u1 = sorted((sg * 26.0, sg * 30.0)); B('armrest_pad', 'seat', W(-16.0, u0, 62.5), W(20.0, u1, 66.0)); B('armrest_nose', 'console', W(16.0, u0 + 0.4, 58.0), W(20.0, u1 - 0.4, 62.5), omit=('+z',))
    B('armrest_post', 'alloy', W(-8.0, u0 + 0.9, 42.8), W(-3.0, u1 - 0.9, 62.5), omit=('+z', '-z')); ua, ub = sorted((sg * PU, sg * 27.0)); B('armrest_bracket', 'alloy', W(-8.0, ua, 41.5), W(-3.0, ub, 42.8), omit=('-y' if sg > 0 else '+y',))
INFO['common'] = {'swivelDisc': 'r 12.5, Z 37.7..39.2 on the pedestal top (Z 37.5), dark seal ring r 13.2', 'pan': {'a': [PA0, PA1], 'u': PU, 'z': [PZ0, PZ1], 'rimTopZ': RIM}, 'cushion': {'profileAZ': CP, 'halfWidth': CU, 'top': 48.0},
                  'armrests': 'pad 36 x 4 x 3.5 cm at Z 62.5..66 on one post per side from the pan rim; the old grips kept face for face at their old place'}
if VAR == 'A':
    # ------------------------------------------------------------------ A: thin shell with a return lip, pad inside, spine plate down to the carriage
    Z0, Z1, NI, NJ, TH = 50.0, 108.0, 18, 16, 0.9
    wid = lambda z: float(np.interp(z, [50, 58, 70, 84, 96, 102, 105, 107, 108], [22.0, 21.6, 20.8, 23.6, 26.6, 27.2, 26.4, 24.0, 21.0]))       # half width: waist drawn in at Z 70, shoulders out at Z 100, rounded top corners
    base = lambda z: -27.0 - 0.095 * (z - Z0) + 1.6 * math.exp(-((z - 74.0) / 9.0) ** 2)                                                       # back line: 5.4 degrees of recline, lumbar bulge forward
    def back(s, z): return base(z) + 2.4 * s * s + 3.4 * ss(0.84, 1.0, abs(s)) + 3.4 * ss(0.9, 1.0, (z - Z0) / (Z1 - Z0))                     # dish across, lip curled forward at the sides and along the top
    SG = np.array([-1, -0.96, -0.9, -0.8, -0.6, -0.33, 0, 0.33, 0.6, 0.8, 0.9, 0.96, 1]); ZG = np.array([50.0, 54, 60, 67, 74, 81, 88, 95, 100, 103, 105.5, 107, 108]); NI, NJ = len(SG) - 1, len(ZG) - 1      # dense only where the lip curls
    PB = [[W(back(s, z), s * wid(z), z) for z in ZG] for s in SG]; PF = [[W(back(s, z) + TH, s * (wid(z) - TH * 0.6 * ss(0.84, 1, abs(s))), z) for z in ZG] for s in SG]
    surf('back_shell_rnd', 'liner', PB, -X); surf('back_shell_rnd', 'liner', PF, X)
    strip('back_shell_edge', 'liner', [PB[0][j] for j in range(NJ + 1)], [PF[0][j] for j in range(NJ + 1)], -Y); strip('back_shell_edge', 'liner', [PB[-1][j] for j in range(NJ + 1)], [PF[-1][j] for j in range(NJ + 1)], Y)
    strip('back_shell_edge', 'liner', [PB[i][-1] for i in range(NI + 1)], [PF[i][-1] for i in range(NI + 1)], X + Z); strip('back_shell_edge', 'liner', [PB[i][0] for i in range(NI + 1)], [PF[i][0] for i in range(NI + 1)], -Z)
    PS = np.array([-0.8, -0.7, -0.55, -0.3, 0, 0.3, 0.55, 0.7, 0.8]); PZ = np.array([52.5, 55.0, 60, 68, 76, 84, 92, 98, 101.5, 104.0])                   # pad inside the lip: 4.6 cm at the middle, eased to 1.6 cm at its edge
    thick = lambda s, z: 1.6 + 3.0 * (1 - ss(0.55, 0.8, abs(s))) * (1 - ss(0.75, 1.0, abs((z - (Z0 + Z1) / 2 + 0.75) / ((Z1 - Z0) / 2 - 3.25))))
    PP = [[W(back(s, z) + TH + thick(s, z), s * wid(z), z) for z in PZ] for s in PS]; PQ = [[W(back(s, z) + TH + 0.12, s * wid(z), z) for z in PZ] for s in PS]
    surf('back_pad_rnd', 'seat', PP, X)
    ni_, nj_ = len(PS), len(PZ)
    for line, hint in (([(0, j) for j in range(nj_)], -Y), ([(ni_ - 1, j) for j in range(nj_)], Y), ([(i, 0) for i in range(ni_)], -Z), ([(i, nj_ - 1) for i in range(ni_)], Z)): strip('back_pad_rnd', 'seat', [PQ[i][j] for i, j in line], [PP[i][j] for i, j in line], hint)
    # headrest: a small dish of its own on a neck plate behind the shell top
    HZ0, HZ1, HW = 109.0, 126.0, 14.0; hb = lambda s, z: -33.0 - 0.06 * (z - HZ0) + 1.4 * s * s + 2.4 * ss(0.82, 1.0, abs(s)) + 2.0 * ss(0.85, 1.0, abs((z - (HZ0 + HZ1) / 2) / ((HZ1 - HZ0) / 2)))
    HS = np.array([-1, -0.92, -0.75, -0.4, 0, 0.4, 0.75, 0.92, 1]); HZ = np.array([HZ0, 110.5, 113.5, 117.5, 121.5, 124.5, HZ1]); hw = lambda z: HW * math.sqrt(max(0.0, 1.0 - max(0.0, (abs(z - (HZ0 + HZ1) / 2) - 5.5) / 3.0) ** 2)) + 0.01
    HB = [[W(hb(s, z), s * hw(z), z) for z in HZ] for s in HS]; HF = [[W(hb(s, z) + TH, s * hw(z), z) for z in HZ] for s in HS]; HP = [[W(hb(s, z) + TH + 3.6 * (1 - ss(0.6, 1.0, abs(s))) * (1 - ss(0.6, 1.0, abs((z - 117.5) / 8.5))) + 0.6, s * hw(z) * 0.86, z) for z in HZ] for s in HS]
    surf('headrest_shell_rnd', 'liner', HB, -X); surf('headrest_shell_rnd', 'liner', HF, X); surf('headrest_pad_rnd', 'seat', HP, X)
    nh_ = len(HZ); strip('headrest_shell_edge', 'liner', [HB[0][j] for j in range(nh_)], [HF[0][j] for j in range(nh_)], -Y); strip('headrest_shell_edge', 'liner', [HB[-1][j] for j in range(nh_)], [HF[-1][j] for j in range(nh_)], Y)
    bar('neck_plate', 'alloy', [(base(100.0) - 1.1, 100.0), (hb(0.0, 114.0) - 1.1, 114.0)], 4.0, 1.2)                                      # behind shell and headrest, let 0.1 cm into both
    # spine: a bent plate let 0.1 cm into the back of the shell (two pairs of bolts), dropping clear of the shell below Z 62, behind the cushion, then forward under the pan into the swivel disc
    SP = [(base(84.0) - 1.1, 84.0), (base(62.0) - 1.1, 62.0), (-31.0, 46.0), (-27.6, 37.95), (-6.0, 37.95)]
    def mitred(pts, t):
        """outline (a, z) of a bar t thick on the +normal side of the polyline, mitred at the bends: line points, then the offset points back"""
        L = [np.array(p, float) for p in pts]; D = [(L[i + 1] - L[i]) / np.linalg.norm(L[i + 1] - L[i]) for i in range(len(L) - 1)]; N = [np.array([-d[1], d[0]]) for d in D]; M = []
        for i in range(len(L)):
            if i == 0: n = N[0]
            elif i == len(L) - 1: n = N[-1]
            else: n = (N[i - 1] + N[i]); n = n / np.linalg.norm(n); n = n / float(n @ N[i])
            M.append(L[i] + n * t)
        return L + M[::-1]
    OUT = mitred(SP, 1.2); nS = len(SP); CCs = [[i, i + 1, 2 * nS - 2 - i, 2 * nS - 1 - i] for i in range(nS - 1)]                     # one quad per segment: the two side faces tile without overlap
    prism(PT, 'spine', 'alloy', [(PX + a, z) for a, z in OUT], (0, 0, 0), X, Z, Y, PY - 4.0, PY + 4.0, concave_caps=CCs)
    for zb in (66.0, 78.0):
        for ub in (-2.0, 2.0): cyl(PT, 'spine_bolt', 'gasket', W(base(zb) - 1.2, ub, zb), W(base(zb) - 1.55, ub, zb), 0.7, 6, caps=(False, True))
    INFO['A'] = {'shell': {'z': [Z0, Z1], 'sheetCm': TH, 'halfWidthAt': {'50': wid(50), '70 (waist)': wid(70), '100 (shoulders)': wid(100)}, 'reclineDeg': round(math.degrees(math.atan(0.095)), 1), 'lip': 'curls 3.4 cm forward along both sides and the top'},
                 'pad': 'inside the lip, 4.6 cm at the middle, 1.6 cm at its edge', 'headrest': {'z': [HZ0, HZ1], 'halfWidth': HW, 'on': 'a neck plate behind the shell top'},
                 'spine': {'polylineAZ': SP, 'widthCm': 8.0, 'plateCm': 1.2, 'bolts': 'two pairs at Z 66 and 78 into the back of the shell'}}
if VAR == 'B':
    # ------------------------------------------------------------------ B: two side beams from the seat frame, stretched fabric, open gap behind the waist
    RB = 1.5; BA0, BZ0, BA1, BZ1, BU0, BU1 = -27.0, 41.5, -32.5, 113.0, 23.5, 25.0
    beam = lambda z, sg: W(BA0 + (BA1 - BA0) * (z - BZ0) / (BZ1 - BZ0), sg * (BU0 + (BU1 - BU0) * (z - BZ0) / (BZ1 - BZ0)), z)
    for sg in (-1.0, 1.0):
        cyl(PT, 'side_beam_rnd', 'alloy', beam(BZ0, sg), beam(BZ1, sg), RB, 10); B('beam_foot', 'alloy', W(-26.0, sg * 24.6 - 0.8, 40.2), W(-12.0, sg * 24.6 + 0.8, 44.5))
    cyl(PT, 'cross_tube_rnd', 'alloy', W(BA0, -BU0, BZ0), W(BA0, BU0, BZ0), RB, 10); cyl(PT, 'top_tube_rnd', 'alloy', beam(BZ1, -1.0), beam(BZ1, 1.0), RB, 10)
    FZ0, FZ1, NI, NJ = 72.0, 101.0, 16, 12; ax = lambda z: BA0 + (BA1 - BA0) * (z - BZ0) / (BZ1 - BZ0); uw = lambda z: BU0 + (BU1 - BU0) * (z - BZ0) / (BZ1 - BZ0)
    sag = lambda s, z: -2.4 * (1 - s * s) * (0.55 + 0.45 * math.sin(math.pi * (z - FZ0) / (FZ1 - FZ0)))                                         # the panel gives a little to the back where it is not held
    FS = np.linspace(-1, 1, NI + 1); FZg = np.linspace(FZ0, FZ1, NJ + 1)
    FF = [[W(ax(z) + 0.6 + sag(s, z), s * (uw(z) - 0.2), z) for z in FZg] for s in FS]; FB = [[W(ax(z) + 0.25 + sag(s, z), s * (uw(z) - 0.2), z) for z in FZg] for s in FS]
    surf('fabric_rnd', 'seat', FF, X); surf('fabric_rnd', 'seat', FB, -X)
    for sg in (-1.0, 1.0): cyl(PT, 'fabric_sleeve_rnd', 'seat', beam(FZ0 - 0.6, sg), beam(FZ1 + 0.6, sg), RB + 0.55, 10)                        # the cloth wrapped round each beam
    for zh in (FZ0, FZ1): cyl(PT, 'fabric_hem_rnd', 'seat', W(ax(zh) + 0.42 - 2.4 * 0.55, -uw(zh) + 1.0, zh), W(ax(zh) + 0.42 - 2.4 * 0.55, uw(zh) - 1.0, zh), 1.1, 10)     # rolled hems with a tension rod, top and bottom
    HZ0, HZ1 = 114.6, 126.0; B('headrest_pad', 'seat', W(-35.4, -13.5, HZ0), W(-29.4, 13.5, HZ1))                                                  # the headrest sits on the top tube; between it and the panel the back is open too
    for u in (-8.0, 8.0): B('headrest_clamp', 'alloy', W(-34.8, u - 1.5, BZ1 - 2.0), W(-30.2, u + 1.5, HZ0 + 0.4))
    INFO['B'] = {'beams': {'radius': RB, 'bottom': [BA0, BZ0], 'top': [BA1, BZ1], 'halfSpread': [BU0, BU1]}, 'crossTube': 'a %.1f, Z %.1f, between the beam feet' % (BA0, BZ0), 'topTube': 'between the beam tops at Z %.1f' % BZ1,
                 'fabric': {'z': [FZ0, FZ1], 'sagCm': 2.4, 'wrapped': 'round both beams', 'hem': 'rolled with a rod at Z %.1f' % FZ0}, 'openGap': 'between the cushion (top Z 48) and the lower hem (Z %.1f): %.1f cm of clear opening behind the waist' % (FZ0 - 1.1, FZ0 - 1.1 - 48.0),
                 'neckGap': 'between the upper hem (Z %.1f) and the top tube (Z %.1f): %.1f cm open; this is the opening the walk-in camera sees (the waist gap is below its frame)' % (FZ1 + 1.1, BZ1 - RB, BZ1 - RB - FZ1 - 1.1), 'headrest': 'pad on the top tube, Z %.1f..%.1f, two clamps' % (HZ0, HZ1)}
new = G.FACES; assert {f_['part'] for f_ in new} == {PT}
P = np.concatenate([f_['pts'] for f_ in new]); r = np.hypot(P[:, 0] - PX, P[:, 1] - PY); INFO['envelope'] = {'maxRadiusFromPivotCm': round(float(r.max()), 2), 'z': [round(float(P[:, 2].min()), 2), round(float(P[:, 2].max()), 2)], 'oldSeat': 'max radius 42.8 (back corners), Z 38..126'}
keep = np.flatnonzero(part0 != PT)
np.savez_compressed(os.path.join(WORK, 'data', 'pieces.npz'), n=np.r_[n0[keep], [len(f_['pts']) for f_ in new]].astype(n0.dtype), pts=np.concatenate([D['pts'][off[i]:off[i + 1]] for i in keep] + [f_['pts'] for f_ in new]),
                    part=np.r_[part0[keep], [f_['part'] for f_ in new]], piece=np.r_[piece0[keep], [f_['piece'] for f_ in new]], zone=np.r_[zone0[keep], [f_['zone'] for f_ in new]], isNew=np.r_[np.zeros(len(keep), bool), np.ones(len(new), bool)])
INFO['triangles'] = {'old': int(sum(n0[old] - 2)), 'new': int(sum(len(f_['pts']) - 2 for f_ in new))}
REISSUE = {PT: {'base': 'candidate-b2-g2-crew-stations', 'droppedPieces': sorted(set(piece0[old].tolist())), 'droppedFaces': int(len(old)), 'newFaces': len(new), 'newPieces': sorted({f_['piece'] for f_ in new}), 'trianglesBase': INFO['triangles']['old'], 'triangles': INFO['triangles']['new'],
                'keptFaceForFace': 'armrest_grip (%d polygons, dropped and written back unchanged)' % len(grips)}}
json.dump({'schema': 'tl26-helm-seat/1', 'variant': 'A (thin shell)', 'frame': 'UE cm, +X forward, +Y starboard, +Z up, deck Z 0; seat authored at t0 (facing +X)', 'reissue': REISSUE, **INFO}, open(os.path.join(WORK, 'data', 'group.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('H2_LAYOUT', VAR, INFO['triangles'], INFO['envelope'])
