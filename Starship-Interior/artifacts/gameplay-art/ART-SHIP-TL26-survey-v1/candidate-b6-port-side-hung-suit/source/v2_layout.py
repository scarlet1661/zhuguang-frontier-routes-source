# TL26 vestibule, port side study (Claude): PREVIEW geometry of two versions on top of the revision 2 ship. Nothing here is a delivered model.
#   both: the 6 cm gap between bulkhead_duty (X 694) and the suit locker (X 700) closed by a junction post flush with the locker front, with a recessed handhold in it
#   A "hung":  a gathered survey suit on the existing shoulder rest, held by the existing strap; left wrist connector towards the mouth
#   B "don":   a fold-up boot seat standing against the bulkhead (shown folded), the handhold taller so that it serves for getting up
# Usage: python v2_layout.py <revision 2 pieces.npz> <out dir> <A|B|R>      (R = revision 2 unchanged, for the baseline render)
import sys, os, json, math
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import tl_geo as G
from b2_shape import F, box, cyl, cone, annulus, X, Y, Z
BASE, WORK, VAR = sys.argv[1:4]; assert VAR in ('A', 'B', 'R'); os.makedirs(os.path.join(WORK, 'data'), exist_ok=True); IC = 'SM_TL26_Interior_Crew'
Q = lambda piece, zone, pts, hint: F(IC, piece, zone, pts, hint)
B = lambda piece, zone, lo, hi, omit=(), zones=None: box(IC, piece, zone, lo, hi, omit, zones)
def grid(piece, zone, us, vs, holes, pt, hint):
    for i in range(len(us) - 1):
        for j in range(len(vs) - 1):
            cu, cv = (us[i] + us[i + 1]) / 2, (vs[j] + vs[j + 1]) / 2
            if any(h[0] < cu < h[1] and h[2] < cv < h[3] for h in holes): continue
            Q(piece, zone, [pt(us[i], vs[j]), pt(us[i + 1], vs[j]), pt(us[i + 1], vs[j + 1]), pt(us[i], vs[j + 1])], hint)
def inbox(piece, zone, lo, hi, omit=()):
    V = [np.array([x, y, z], float) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]; c = np.mean(V, 0)
    for k, f in G.BOXF.items():
        if k not in omit: G.face(IC, piece, zone, [V[i] for i in f], c, False)
def loft(piece, zone, secs, seg=12, caps=(True, True)):
    """stack of elliptical rings [(z, cx, cy, rx, ry)]: a soft body that can lean and sag"""
    R = [[np.array([cx + rx * math.cos(2 * math.pi * k / seg), cy + ry * math.sin(2 * math.pi * k / seg), z]) for k in range(seg)] for z, cx, cy, rx, ry in secs]; C = [np.array([s[1], s[2], s[0]]) for s in secs]
    for a, b, ca, cb in zip(R, R[1:], C, C[1:]):
        for k in range(seg): m = (a[k] + a[(k + 1) % seg] + b[k] + b[(k + 1) % seg]) / 4 - (ca + cb) / 2; Q(piece, zone, [a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]], (m[0], m[1], 0.0))
    for on, r, c, sg in ((caps[0], R[0], C[0], -1.0), (caps[1], R[-1], C[-1], 1.0)):
        if on:
            for k in range(seg): Q(piece, zone, [c, r[k], r[(k + 1) % seg]], sg * Z)
def tube(piece, zone, pts, rad, seg=10):
    """round tube along a polyline [(x, y, z)] with a radius per point: sleeves"""
    P = [np.array(p, float) for p in pts]; R = []
    for i, p in enumerate(P):
        t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]); t /= np.linalg.norm(t); u = np.cross(t, [0.0, 1.0, 0.0]); u /= np.linalg.norm(u); v = np.cross(t, u); R.append([p + rad[i] * (math.cos(2 * math.pi * k / seg) * u + math.sin(2 * math.pi * k / seg) * v) for k in range(seg)])
    for a, b, pa, pb in zip(R, R[1:], P, P[1:]):
        for k in range(seg): m = (a[k] + a[(k + 1) % seg] + b[k] + b[(k + 1) % seg]) / 4 - (pa + pb) / 2; Q(piece, zone, [a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]], m)
    for r, p, o in ((R[0], P[0], P[0] - P[1]), (R[-1], P[-1], P[-1] - P[-2])):
        for k in range(seg): Q(piece, zone, [p, r[k], r[(k + 1) % seg]], o)
D = np.load(BASE); n0 = D['n']; off = np.r_[0, np.cumsum(n0)]; part0 = D['part'].astype(str); piece0 = D['piece'].astype(str); zone0 = D['zone'].astype(str); drop = np.zeros(len(n0), bool); INFO = {'variant': VAR}
if VAR != 'R':
    # ------------------------------------------------------------------ junction post and recessed handhold (both versions)
    PZ = (98.0, 122.0) if VAR == 'A' else (88.0, 124.0); PX0, PX1, PYB, YF = 694.6, 701.4, -392.5, -386.0; BX, BY, BR = 697.3, -388.3, 1.0
    for i in np.flatnonzero((part0 == IC) & (piece0 == 'suit_locker_skin')):               # the two skin cells of the locker the pocket is cut out of
        P = D['pts'][off[i]:off[i + 1]]; lo, hi = P.min(0), P.max(0)
        if abs(lo[1] - YF) < 1e-6 and abs(hi[1] - YF) < 1e-6 and abs(lo[0] - 700.0) < 1e-6 and abs(hi[0] - 703.5) < 1e-6 and abs(lo[2] - 10.0) < 1e-6 and abs(hi[2] - 124.0) < 1e-6: drop[i] = True
        if abs(lo[0] - 700.0) < 1e-6 and abs(hi[0] - 700.0) < 1e-6 and abs(lo[2] - 10.0) < 1e-6 and abs(hi[2] - 124.0) < 1e-6: drop[i] = True
    assert drop.sum() == 2, drop.sum()
    side = [i for i in np.flatnonzero(drop) if abs(D['pts'][off[i]:off[i + 1]][:, 0].max() - 700.0) < 1e-6]; assert len(side) == 1
    grid('suit_locker_skin', 'liner', [700.0, PX1, 703.5], [10.0, PZ[0], PZ[1], 124.0], [(700.0, PX1, PZ[0], PZ[1])], lambda u, v: (u, YF, v), Y)
    grid('suit_locker_skin', 'liner', [-440.0, PYB, YF], [10.0, PZ[0], PZ[1], 124.0], [(PYB, YF, PZ[0], PZ[1])], lambda u, v: (700.0, u, v), -X)
    grid('ps_post', 'liner', [694.0, PX0, 700.0], [0.0, PZ[0], PZ[1], 185.0], [(PX0, 700.0, PZ[0], PZ[1])], lambda u, v: (u, YF, v), Y)
    Q('ps_post', 'liner', [(694.0, YF, 185.0), (700.0, YF, 185.0), (700.0, -440.0, 185.0), (694.0, -440.0, 185.0)], Z)
    inbox('ps_pocket', 'console', (PX0, PYB, PZ[0]), (PX1, YF, PZ[1]), omit=('+y',)); cyl(IC, 'ps_grab_bar_rnd', 'rail', (BX, BY, PZ[0]), (BX, BY, PZ[1]), BR, 10, caps=(False, False))
    # ------------------------------------------------------------------ side window in the door-side flank of the suit bay (both versions): the light of the capture and the eye of someone coming up the ramp both arrive from that side
    # (a window further back in the flank was tried first: the light of the capture arrives 27 degrees off the bulkhead normal and passes the flank plane in FRONT of Y -400, so that window lit only the back wall)
    CZ0, CZ1, CYB = 46.0, 120.0, -416.0; nd = int(drop.sum())                                   # open door-side corner of the suit bay, like the corner of the helmet niche above it: Z 46..120, from the mouth back to Y -416
    for i in np.flatnonzero((part0 == IC) & np.isin(piece0, ['suit_locker_skin', 'suit_locker_tub', 'suit_locker_lip'])):
        P = D['pts'][off[i]:off[i + 1]]; lo, hi = P.min(0), P.max(0); eq = lambda a, b: abs(a - b) < 1e-6
        if piece0[i] == 'suit_locker_skin' and eq(lo[0], 736.0) and eq(hi[0], 736.0) and eq(lo[2], 10.0) and eq(hi[2], 124.0): drop[i] = True                       # flank, two cells
        if piece0[i] == 'suit_locker_skin' and eq(lo[1], YF) and eq(hi[1], YF) and eq(lo[0], 732.5) and eq(hi[0], 736.0) and eq(lo[2], 10.0) and eq(hi[2], 124.0): drop[i] = True     # front stile on the door side
        if piece0[i] == 'suit_locker_tub' and eq(lo[0], 734.0) and eq(hi[0], 734.0): drop[i] = True                                                                 # tub wall on the door side
        if piece0[i] == 'suit_locker_lip' and eq(lo[0], 732.5) and eq(hi[0], 732.5) and eq(lo[2], 10.0) and eq(hi[2], 124.0): drop[i] = True                        # inner face of the door-side jamb
        if piece0[i] == 'suit_locker_lip' and eq(lo[1], -389.5) and eq(hi[1], -389.5) and eq(lo[0], 732.5) and eq(hi[0], 734.0): drop[i] = True                     # the step behind that jamb
    assert drop.sum() - nd == 6, drop.sum() - nd
    for z0, z1 in ((10.0, CZ0), (CZ1, 124.0)):
        Q('suit_locker_skin', 'liner', [(732.5, YF, z0), (736.0, YF, z0), (736.0, YF, z1), (732.5, YF, z1)], Y); Q('suit_locker_lip', 'liner', [(732.5, YF, z0), (732.5, -389.5, z0), (732.5, -389.5, z1), (732.5, YF, z1)], -X)
    Q('suit_locker_lip', 'liner', [(734.0, -389.5, 8.5), (734.0, -389.5, CZ0), (732.5, -389.5, CZ0), (732.5, -389.5, 10.0)], -Y); Q('suit_locker_lip', 'liner', [(734.0, -389.5, CZ1), (734.0, -389.5, 125.5), (732.5, -389.5, 124.0), (732.5, -389.5, CZ1)], -Y)
    grid('suit_locker_skin', 'liner', [-440.0, CYB, YF], [10.0, CZ0, CZ1, 124.0], [(CYB, YF, CZ0, CZ1)], lambda u, v: (736.0, u, v), X)
    grid('suit_locker_tub', 'liner_tech', [-436.0, CYB, -389.5], [8.5, CZ0, CZ1, 125.5], [(CYB, -389.5, CZ0, CZ1)], lambda u, v: (734.0, u, v), -X)
    for z, hn in ((CZ0, Z), (CZ1, -Z)):
        Q('ps_corner_reveal', 'liner', [(734.0, CYB, z), (736.0, CYB, z), (736.0, -389.5, z), (734.0, -389.5, z)], hn); Q('ps_corner_reveal', 'liner', [(732.5, -389.5, z), (736.0, -389.5, z), (736.0, YF, z), (732.5, YF, z)], hn)
    Q('ps_corner_reveal', 'liner', [(734.0, CYB, CZ0), (736.0, CYB, CZ0), (736.0, CYB, CZ1), (734.0, CYB, CZ1)], Y)
    B('ps_corner_post', 'liner', (733.0, -395.5, CZ0), (736.0, -392.5, CZ1), omit=('-z', '+z'))                # slim post that keeps the door-side staple of the strap
    INFO['openCorner'] = {'z': [CZ0, CZ1], 'flankOpenY': [CYB, YF], 'frontOpenX': [732.5, 736.0], 'kept': 'the cheek below Z 46, the shelf above Z 120, the flank behind Y -416 and a 3 x 3 cm post at Y -395.5..-392.5 that carries the door-side staple of the strap',
                          'why': 'in the client frame the bay is black beyond a wedge near the mouth: the light comes through the helm door, 27 degrees off the bulkhead normal, and this corner shades the bay; the same corner faces whoever comes up the ramp'}
    INFO['handhold'] = {'pocketUECm': {'x': [PX0, PX1], 'y': [PYB, YF], 'z': list(PZ)}, 'barAxisUECm': [BX, BY], 'barRadiusCm': BR, 'behindTheBarCm': round(BY - BR - PYB, 2), 'besideTheBarOnTheRoomSideCm': round(PX1 - BX - BR, 2),
                        'where': 'in the junction post between bulkhead_duty (X 694) and the locker (X 700), opening to the room (+Y); the pocket runs into the 6 cm gap and the 2 cm shell cavity of the locker, not into the bulkhead (the duty door leaf slides inside it at X 688..692)'}
if VAR == 'A':
    # ------------------------------------------------------------------ A: gathered survey suit on the shoulder rest, under the strap
    SU = 'ps_suit'
    loft(SU + '_torso_rnd', 'probe', [(13.0, 718.0, -404.0, 11.6, 10.5), (26.0, 718.2, -402.5, 12.2, 11.6), (40.0, 718.0, -402.0, 10.8, 9.8), (58.0, 718.0, -401.6, 9.9, 8.6), (74.0, 718.0, -401.8, 10.1, 8.6), (82.5, 718.0, -402.4, 9.8, 7.3), (90.5, 718.0, -402.4, 9.9, 7.2),
                                     (97.0, 718.0, -401.9, 10.6, 8.4), (104.0, 718.0, -400.9, 11.9, 8.2), (109.5, 718.0, -400.2, 12.6, 6.6), (113.0, 718.0, -400.0, 10.2, 5.6), (114.6, 718.0, -400.0, 6.6, 5.0)], seg=16)
    loft(SU + '_neck_rnd', 'ring', [(114.6, 718.0, -400.0, 6.9, 5.3), (116.6, 718.0, -400.0, 6.9, 5.3)], seg=16, caps=(False, True))
    tube(SU + '_sleeve_rnd', 'probe', [(706.6, -400.4, 108.5), (705.9, -399.4, 98.0), (706.0, -398.6, 87.0), (706.6, -396.6, 76.0), (707.4, -394.4, 66.5)], [3.3, 3.2, 3.0, 2.9, 2.8])                       # bulkhead side: the lit one, wrist towards the mouth
    tube(SU + '_cuff_rnd', 'ring', [(707.4, -394.4, 66.5), (707.7, -393.7, 63.2)], [3.3, 3.3]); tube(SU + '_cuff_seat_rnd', 'gasket', [(707.7, -393.7, 63.2), (707.8, -393.5, 62.4)], [2.7, 2.7])
    B(SU + '_cuff_tab', 'rail', (704.9, -392.6, 64.0), (706.3, -391.2, 66.4))
    tube(SU + '_sleeve_rnd', 'probe', [(729.4, -400.4, 108.5), (730.1, -399.9, 98.0), (730.0, -399.4, 87.0), (729.7, -399.0, 74.0), (729.5, -398.7, 62.0)], [3.3, 3.2, 3.0, 2.9, 2.8])                       # door side: hangs straight, seen through the open corner
    tube(SU + '_cuff_rnd', 'ring', [(729.5, -398.7, 62.0), (729.5, -398.6, 58.6)], [3.3, 3.3])
    for (pa, pb) in (((706.0, -398.9, 91.0), (706.0, -398.6, 89.6)), ((706.1, -398.3, 85.6), (706.2, -398.0, 84.2)), ((706.3, -397.6, 80.4), (706.4, -397.3, 79.0)),
                     ((730.05, -399.6, 91.0), (730.03, -399.5, 89.6)), ((729.98, -399.35, 85.6), (729.95, -399.3, 84.2)), ((729.85, -399.2, 80.4), (729.82, -399.15, 79.0))):
        tube(SU + '_bellows_rnd', 'gasket', [pa, pb], [3.25, 3.25])                                # three dark grooves at each elbow
    cyl(IC, SU + '_port_rnd', 'ring', (712.4, -394.6, 98.5), (712.4, -393.0, 98.5), 1.9, 10, caps=(False, True))
    INFO['suit'] = {'hungOn': 'the existing shoulder rest (top Z 112), neck ring at Z 114.6..116.6', 'heldBy': 'the existing strap at Z 84..89: the torso is drawn in to Y -395.1 under it and bulges above and below', 'slump': 'legs gathered on the dust tray (Z 13..40)',
                    'connector': 'left wrist ring at (707.6, -394, 63..66.5) with a yellow release tab, 8 cm behind the mouth plane on the bulkhead side, where the light of the capture reaches', 'chestPort': [712.4, -393.0, 98.5]}
if VAR == 'B':
    # ------------------------------------------------------------------ B: fold-up boot seat standing against the bulkhead (folded), frame down to the deck
    ST = 'ps_seat'; SY0, SY1, SH, SD = -377.0, -337.0, 52.0, 34.0; XW = 694.0
    for ya, yb in ((SY0 - 1.6, SY0), (SY1, SY1 + 1.6)): B(ST + '_frame', 'console', (XW, ya, 0.0), (XW + 4.6, yb, SH + SD + 4.0), omit=('-x', '-z'))
    B(ST + '_frame', 'console', (XW, SY0, SH + SD + 1.6), (XW + 4.6, SY1, SH + SD + 4.0), omit=('-x', '-y', '+y')); B(ST + '_hinge', 'alloy', (XW, SY0, SH - 1.2), (XW + 3.4, SY1, SH + 0.6), omit=('-x', '-y', '+y'))
    B(ST + '_pan', 'liner', (XW + 0.9, SY0 + 0.4, SH + 0.6), (XW + 3.9, SY1 - 0.4, SH + SD + 1.0), zones={'-x': 'bunk'})
    for yc in (SY0 + 11.0, SY1 - 11.0): B(ST + '_rib', 'liner', (XW + 3.9, yc - 1.6, SH + 4.0), (XW + 4.5, yc + 1.6, SH + SD - 4.0), omit=('-x',))
    B(ST + '_latch', 'alloy', (XW + 3.9, -360.5, SH + SD - 2.6), (XW + 4.6, -353.5, SH + SD + 1.6), omit=('-x',)); B(ST + '_pull', 'rail', (XW + 4.6, -359.5, SH + SD - 4.6), (XW + 6.0, -354.5, SH + SD - 1.0), omit=('-x',))
    INFO['seat'] = {'folded': {'x': [XW, XW + 4.6], 'y': [SY0 - 1.6, SY1 + 1.6], 'z': [0.0, SH + SD + 4.0], 'pullTabZ': [SH + SD - 4.6, SH + SD - 1.0]}, 'unfolded': {'seatTopZ': SH, 'x': [XW, XW + SD], 'y': [SY0, SY1]},
                    'loadPath': 'two uprights down to the deck; nothing is fastened into the bulkhead skin (2 cm over the pocket of the duty door)'}
new = G.FACES; keep = np.flatnonzero(~drop)
np.savez_compressed(os.path.join(WORK, 'data', 'pieces.npz'), n=np.r_[n0[keep], [len(f_['pts']) for f_ in new]].astype(n0.dtype), pts=np.concatenate([D['pts'][off[i]:off[i + 1]] for i in keep] + [f_['pts'] for f_ in new]) if len(new) else D['pts'],
                    part=np.r_[part0[keep], [f_['part'] for f_ in new]], piece=np.r_[piece0[keep], [f_['piece'] for f_ in new]], zone=np.r_[zone0[keep], [f_['zone'] for f_ in new]], isNew=np.r_[np.zeros(len(keep), bool), np.ones(len(new), bool)])
INFO['previewTriangles'] = int(sum(len(f_['pts']) - 2 for f_ in new)) - int(sum(n0[drop] - 2)); json.dump(INFO, open(os.path.join(WORK, 'data', 'study.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('V2_LAYOUT', VAR, 'new faces', len(new), 'dropped', int(drop.sum()), 'triangles added', INFO['previewTriangles'])
