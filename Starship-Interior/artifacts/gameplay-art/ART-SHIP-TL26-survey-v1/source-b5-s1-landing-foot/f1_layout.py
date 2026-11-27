# ART-SHIP-TL26 TL26-BATCH-05 standby (Claude): the fixed landing foot crew_fore_port of SM_TL26_LandingFeet (base: staging-p0). Only two things are
# worked out: how the strut hands its load to the pad (a pinned ankle: fork on the strut, lug on the pad, cross pin) and the bearing rim of the pad
# (thick outer ring, dished web, hub, radial ribs). Everything is cut out of the old solids: strut box 24 x 24 and pad disc r 38 x 10; the ground
# face, the ground level, the top of the pad and the fixed pose are the old ones. The other five feet and all six sleeves are untouched.
# Usage: python f1_layout.py <base pieces.npz> <work dir>
import sys, os, json, math
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import tl_geo as G
from b2_shape import F, box, cyl, prism, X, Y, Z
BASE, WORK = sys.argv[1:3]; os.makedirs(os.path.join(WORK, 'data'), exist_ok=True); LF = 'SM_TL26_LandingFeet'; FOOT = 'crew_fore_port'; DROP = ['strut_' + FOOT, 'pad_' + FOOT]
D = np.load(BASE); n0 = D['n']; off = np.r_[0, np.cumsum(n0)]; part0 = D['part'].astype(str); piece0 = D['piece'].astype(str); zone0 = D['zone'].astype(str)
old = {nm: np.concatenate([D['pts'][off[i]:off[i + 1]] for i in np.flatnonzero((part0 == LF) & (piece0 == nm))]) for nm in DROP}
SLO, SHI = old[DROP[0]].min(0), old[DROP[0]].max(0); PLO, PHI = old[DROP[1]].min(0), old[DROP[1]].max(0); CX, CY = (SLO[0] + SHI[0]) / 2, (SLO[1] + SHI[1]) / 2; HW = (SHI[0] - SLO[0]) / 2; ZG, ZP = float(PLO[2]), float(PHI[2]); ZTOP = float(SHI[2])
RING = [p for p in old[DROP[1]] if abs(p[2] - ZG) < 1e-9 and np.hypot(p[0] - CX, p[1] - CY) > 1.0]; RING = sorted(RING, key=lambda p: math.atan2(p[1] - CY, p[0] - CX) % (2 * math.pi))
RIM = [RING[i] for i in range(len(RING)) if i == 0 or np.linalg.norm(RING[i] - RING[i - 1]) > 1e-6]; RIM = RIM[:-1] if np.linalg.norm(RIM[-1] - RIM[0]) <= 1e-6 else RIM; NS = len(RIM); RP = float(max(np.hypot(p[0] - CX, p[1] - CY) for p in RIM))      # the old outline, vertex for vertex
Q = lambda piece, zone, pts, hint: F(LF, piece, zone, pts, hint); ST, PD = DROP
pp = lambda r, k, z: np.array([RIM[k % NS][0], RIM[k % NS][1], z]) if r == RP else np.array([CX + (RIM[k % NS][0] - CX) * r / RP, CY + (RIM[k % NS][1] - CY) * r / RP, z])
def rd(k): m = (RIM[k % NS][:2] + RIM[(k + 1) % NS][:2]) / 2 - [CX, CY]; m = m / np.linalg.norm(m); return np.array([m[0], m[1], 0.0])
# ---------------------------------------------------------------- pad: same outline and ground face; thick bearing rim, dished web, hub, ribs
R_IN, R_CH, R_HUB, ZD, CH = 30.0, RP - 1.5, 13.0, ZP - 5.0, 1.5; c0 = np.array([CX, CY, ZG]); c1 = np.array([CX, CY, ZP])
for k in range(NS):
    m = rd(k); Q(PD, 'alloy', [c0, pp(RP, k, ZG), pp(RP, k + 1, ZG)], -Z); Q(PD, 'alloy', [pp(RP, k, ZG), pp(RP, k + 1, ZG), pp(RP, k + 1, ZP - CH), pp(RP, k, ZP - CH)], m)
    Q(PD + '_rim', 'alloy', [pp(RP, k, ZP - CH), pp(RP, k + 1, ZP - CH), pp(R_CH, k + 1, ZP), pp(R_CH, k, ZP)], m + Z); Q(PD + '_rim', 'alloy', [pp(R_CH, k, ZP), pp(R_CH, k + 1, ZP), pp(R_IN, k + 1, ZP), pp(R_IN, k, ZP)], Z)
    Q(PD + '_rim', 'alloy', [pp(R_IN, k, ZP), pp(R_IN, k + 1, ZP), pp(R_IN, k + 1, ZD), pp(R_IN, k, ZD)], -m); Q(PD + '_web', 'graphite', [pp(R_IN, k, ZD), pp(R_IN, k + 1, ZD), pp(R_HUB, k + 1, ZD), pp(R_HUB, k, ZD)], Z)
    Q(PD + '_hub', 'alloy', [pp(R_HUB, k, ZD), pp(R_HUB, k + 1, ZD), pp(R_HUB, k + 1, ZP), pp(R_HUB, k, ZP)], m); Q(PD + '_hub', 'alloy', [c1, pp(R_HUB, k, ZP), pp(R_HUB, k + 1, ZP)], Z)
RW, RZ = 1.2, ZP - 0.4
for k in range(0, NS, 2):                                                                          # a rib towards every second corner of the pad
    u = np.array([RIM[k][0] - CX, RIM[k][1] - CY, 0.0]) / RP; w = np.array([-u[1], u[0], 0.0]); o = np.array([CX, CY, 0.0]); P = lambda r, s, z: o + r * u + s * w + [0, 0, z]; r0, r1 = R_HUB - 0.4, R_IN + 0.3
    Q(PD + '_rib', 'alloy', [P(r0, -RW, RZ), P(r1, -RW, RZ), P(r1, RW, RZ), P(r0, RW, RZ)], Z)
    for s in (-1.0, 1.0): Q(PD + '_rib', 'alloy', [P(r0, s * RW, ZD), P(r1, s * RW, ZD), P(r1, s * RW, RZ), P(r0, s * RW, RZ)], s * w)
# ---------------------------------------------------------------- strut: the old column, cut off above the ankle; fork cheeks, cross pin, lug on the hub
ZC, ZPIN, RPIN, CK_IN, CK_T, LUG = ZP + 17.0, ZP + 8.5, 3.0, 0.8, 2.5, 4.0; x0, x1, y0, y1 = CX - HW, CX + HW, CY - HW, CY + HW
box(LF, ST, 'graphite', (x0, y0, ZC), (x1, y1, ZTOP), omit=('+z',))
CKP = [(CX - 9.0, ZC), (CX + 9.0, ZC), (CX + 9.0, ZP + 7.0), (CX + 5.0, ZP + 3.0), (CX - 5.0, ZP + 3.0), (CX - 9.0, ZP + 7.0)]
for ya in (y0 + CK_IN, y1 - CK_IN - CK_T): prism(LF, ST + '_fork', 'graphite', CKP, (0, 0, 0), X, Z, Y, ya, ya + CK_T, skip=(0,))
cyl(LF, ST + '_pin_rnd', 'ring', (CX, y0, ZPIN), (CX, y1, ZPIN), RPIN, 12)
LGP = [(CX - 8.0, ZP - 0.3), (CX + 8.0, ZP - 0.3), (CX + 8.0, ZP + 9.0), (CX + 4.5, ZP + 13.5), (CX - 4.5, ZP + 13.5), (CX - 8.0, ZP + 9.0)]
prism(LF, PD + '_lug', 'alloy', LGP, (0, 0, 0), X, Z, Y, CY - LUG, CY + LUG, skip=(0,))
# ---------------------------------------------------------------- merge + facts
new = G.FACES
for f_ in new:
    for p in f_['pts']:
        inpad = p[2] <= ZP + 1e-6 and p[2] >= ZG - 1e-6 and np.hypot(p[0] - CX, p[1] - CY) <= RP + 1e-6; incol = p[2] >= ZP - 0.4 - 1e-6 and p[2] <= ZTOP + 1e-6 and abs(p[0] - CX) <= HW + 1e-6 and abs(p[1] - CY) <= HW + 1e-6
        assert inpad or incol, (f_['piece'], p)
drop = (part0 == LF) & np.isin(piece0, DROP); keep = np.flatnonzero(~drop)
np.savez_compressed(os.path.join(WORK, 'data', 'pieces.npz'), n=np.r_[n0[keep], [len(f_['pts']) for f_ in new]], pts=np.r_[np.concatenate([D['pts'][off[i]:off[i + 1]] for i in keep]), np.concatenate([f_['pts'] for f_ in new])],
                    part=np.r_[part0[keep], [f_['part'] for f_ in new]], piece=np.r_[piece0[keep], [f_['piece'] for f_ in new]], zone=np.r_[zone0[keep], [f_['zone'] for f_ in new]], isNew=np.r_[np.zeros(len(keep), bool), np.ones(len(new), bool)])
tri = lambda ns: int(sum(v - 2 for v in ns))
REISSUE = {LF: {'base': 'staging-p0', 'droppedPieces': DROP, 'droppedFaces': int(drop.sum()), 'newFaces': len(new), 'newPieces': sorted({f_['piece'] for f_ in new}), 'trianglesBase': tri(n0[part0 == LF]), 'triangles': tri(n0[(part0 == LF) & ~drop]) + tri([len(f_['pts']) for f_ in new])}}
json.dump({'schema': 'tl26-batch05-standby/1', 'foot': FOOT, 'frame': 'UE cm, +X forward, +Y starboard, +Z up, deck Z 0, ground Z %.1f' % ZG, 'reissue': REISSUE,
           'kept': {'groundFace': 'the old %d-sided outline, radius %.1f, at Z %.1f, polygon for polygon' % (NS, RP, ZG), 'padTopZ': ZP, 'strutSectionCm': 2 * HW, 'strutAxisUECm': [CX, CY], 'strutTopZ': round(ZTOP, 3), 'pose': 'fixed, as in staging-p0', 'envelope': 'every new vertex lies inside the old pad disc or the old strut box'},
           'pad': {'bearingRim': {'radii': [R_IN, round(RP, 3)], 'thicknessCm': ZP - ZG, 'topChamferCm': CH}, 'web': {'radii': [R_HUB, R_IN], 'topZ': ZD, 'thicknessCm': ZD - ZG}, 'hubRadius': R_HUB, 'ribs': {'count': len(range(0, NS, 2)), 'widthCm': 2 * RW, 'heightCm': round(RZ - ZD, 2)}},
           'ankle': {'strutCutZ': ZC, 'forkCheeks': {'thicknessCm': CK_T, 'insetFromTheStrutFaceCm': CK_IN, 'z': [ZP + 3.0, ZC]}, 'pin': {'axis': 'Y', 'radius': RPIN, 'z': ZPIN, 'length': 2 * HW}, 'lug': {'thicknessCm': 2 * LUG, 'z': [ZP, ZP + 13.5], 'gapToEachCheekCm': round(HW - CK_IN - CK_T - LUG, 2)},
                     'loadPath': 'strut -> two fork cheeks -> cross pin -> lug -> hub -> seven ribs -> bearing rim -> ground'}},
          open(os.path.join(WORK, 'data', 'group.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('F1_LAYOUT new faces', len(new), LF, REISSUE[LF]['trianglesBase'], '->', REISSUE[LF]['triangles'], 'pad sides', NS, 'r', RP, 'ZG', ZG, 'ZP', ZP, 'ZTOP', ZTOP)
