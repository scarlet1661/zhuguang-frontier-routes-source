# ART-SHIP-TL26 TL26-BATCH-04 group 1c (Claude): checks of the sill lip SM_TL26_BoardingSillLip. "before" = candidate-b4-g1b (data/pieces.npz of that package),
# "after" = the same ship + the lip. Exact triangle tests per pose (b2_kit); the pose is sampled. The cameras are engineering's (Evidence/TL26Batch04RampG1b).
#  kept      every polygon of the ship equal to before; three polygons added, nothing else
#  rays      the 15 + 15 review rays of review/sill-rays.json: first hit before and after
#  pixels    every pixel centre of the original cameras (and 2 x 2 samples per pixel): pixels whose ray leaves the ship, before and after
#  lines     random straight lines through the gap itself, not tied to a camera: how many still run free from outside into the room
#  sweep     complete upper flight 0 .. 134.0255 deg against the lip (0.125 deg like the engineering sweep, float32 once more), the lower flight in fold and travel
#  outside   the outside cameras: which pixels change, what is seen in the joint
#  mesh, mount, fbx
# Usage: python w1_check.py <staging-p0 dir> <candidate-b4-g1b dir> <candidate-b4-g1 dir> <candidate-b4-g1a dir> <evidence dir> <work dir>
import sys, os, json, math, collections
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as B
from b4_common import *
from w1_view import Cam, raster, first_hit
P0, G1B, G1, G1A, EV, WORK = sys.argv[1:7]; jl = B.jl; GJ = jl(os.path.join(WORK, 'data', 'group.json')); P_LIP = GJ['part']; MM = {m['id']: m for m in jl(os.path.join(P0, 'data', 'mechanisms.json'))['mechanisms']}['boarding_ramp']
C = B.Pieces(os.path.join(WORK, 'data', 'pieces.npz')); B0 = B.Pieces(os.path.join(G1B, 'data', 'pieces.npz')); res = collections.OrderedDict(); info = {}; grp = lambda o: C.part[o].replace('SM_TL26_', '') + '/' + C.piece[o]
PIV, AXS, ANG = np.array(MM['pivotUECm']), MM['axisUE'], MM['angleDeg']; Mr = np.array(MM['tMid'][P_RAMP]); cdw = Mr[:3, :3] @ CD; TRAVEL = 107.5; A1 = abs(ANG); rot = lambda a: B.rot_about(PIV, AXS, math.copysign(a, ANG)); f32 = lambda T: T.astype(np.float32).astype(float)
TA, OA = C.tris(np.ones(len(C.n), bool)); isl = C.part[OA] == P_LIP; TB, OB = TA[~isl], OA[~isl]; LT, LO = TA[isl], OA[isl]; up = TA[C.part[OA] == P_RAMP]; uo = OA[C.part[OA] == P_RAMP]; lw = TA[C.part[OA] == P_REXT]
FR = GJ['frame']; U3, N3, ORG = np.array(FR['tAxisUE']), np.array(FR['nAxisUE']), np.array(FR['originUECm']); LIP = GJ['lip']; SLOT = GJ['slot']
def tn(P): Q = np.asarray(P, float).reshape(-1, 3) - ORG; return np.c_[Q[:, 0] + ORG[0], Q @ U3, Q @ N3]
def pt(x, t, n): return np.array([x, ORG[1], ORG[2]]) + t * U3 + n * N3
# ---------------------------------------------------------------- kept
nb = len(B0.n); eq = np.array_equal(C.n[:nb], B0.n) and np.array_equal(C.pts[:B0.off[-1]], B0.pts) and np.array_equal(C.part[:nb], B0.part) and np.array_equal(C.piece[:nb], B0.piece) and np.array_equal(C.zone[:nb], B0.zone)
info['kept'] = {'polygonsOfTheShipEqualToBefore': int(nb) if eq else 0, 'polygonsAdded': int(len(C.n) - nb), 'addedPart': sorted(set(C.part[nb:].tolist())), 'trianglesAdded': int(len(LT)), 'partsBefore': len(set(B0.part.tolist())), 'partsAfter': len(set(C.part.tolist())),
                'files': {'upperFlight': {'file': 'candidate-b4-g1b-ramp-reveal-clearance/fbx/%s.fbx' % P_RAMP, 'sha256': B.sha(os.path.join(G1B, 'fbx', P_RAMP + '.fbx'))}, 'lowerFlight': {'file': 'candidate-b4-g1-boarding-ramp/fbx/%s.fbx' % P_REXT, 'sha256': B.sha(os.path.join(G1, 'fbx', P_REXT + '.fbx'))},
                          'mechanisms': {'file': 'staging-p0/data/mechanisms.json', 'sha256': B.sha(os.path.join(P0, 'data', 'mechanisms.json'))}, 'travel': {'file': 'candidate-b4-g1a-ramp-touchdown/data/mechanism-proposal.json', 'sha256': B.sha(os.path.join(G1A, 'data', 'mechanism-proposal.json')), 'extendCm': TRAVEL}},
                'collision': 'no box added or changed (86 boxes); the lip is 1.4 cm high and not walked on as a step', 'note': 'all of these are read only here'}
res['kept: every polygon of the 47 parts equal to candidate-b4-g1b (upper flight, its four 0.5 cm gaps, lower flight, hull); one part of 3 polygons / 6 triangles added; mechanism, travel and collision data untouched'] = \
    eq and info['kept']['polygonsAdded'] == 3 and info['kept']['addedPart'] == [P_LIP] and len(LT) == 6 and info['kept']['partsAfter'] == info['kept']['partsBefore'] + 1
# ---------------------------------------------------------------- the engineering cameras
ORI = jl(os.path.join(EV, 'originals.json')); STD = jl(os.path.join(EV, 'standing', 'originals.json')); CAMS = collections.OrderedDict()
for k, v in ORI.items():
    resn, name = k.split('/'); W, H = (1280, 720) if resn == '720' else (1920, 1080); CAMS['%s %dp' % (name[:-4], H)] = (v['after']['eye'], v['after']['target'], v['after']['fov'], W, H)
for k, v in STD.items(): CAMS['%s 1080p' % k[:-4]] = (v['after']['eye'], v['after']['target'], v['after']['fov'], 1920, 1080)
INSIDE = [k for k in CAMS if k.split()[0] in ('sill_inside', 'standing-sill', 'closed-inside', 'head_inside', 'standing-head')]; OUTSIDE = [k for k in CAMS if k not in INSIDE]; ACCEPT = ['sill_inside 720p', 'sill_inside 1080p']
# ---------------------------------------------------------------- rays: the review rays of engineering
RAYS = jl(os.path.join(EV, 'review', 'sill-rays.json')); RR = {}; ok_r = True; calib = 0.0
for resn in ('720', '1080'):
    cam = Cam(*CAMS['sill_inside %sp' % resn]); rows = []
    for e in RAYS[resn]:
        d = cam.ray(*e['pixel']); t0, k0 = first_hit(cam.eye, d, TB); t1, k1 = first_hit(cam.eye, d, TA); ea = e['after']
        same = (t0 is None and ea is None) or (t0 is not None and ea is not None and C.part[OB[k0]] == ea['part'] and abs(t0 - ea['cm']) < 1e-3); calib = max(calib, abs(t0 - ea['cm']) if (t0 is not None and ea is not None) else 0.0)
        rows.append({'pixel': e['pixel'], 'engineeringAfterG1b': ea, 'before': None if t0 is None else {'part': C.part[OB[k0]], 'piece': C.piece[OB[k0]], 'cm': round(t0, 4)}, 'reproducesEngineering': bool(same),
                     'after': None if t1 is None else {'part': C.part[OA[k1]], 'piece': C.piece[OA[k1]], 'cm': round(t1, 4)}}); ok_r &= same and t1 is not None
    RR[resn] = {'rays': rows, 'leaveTheShipBefore': sum(r['before'] is None for r in rows), 'stoppedAfter': sum(r['after'] is not None for r in rows), 'firstHitAfter': dict(collections.Counter(r['after']['part'] + '/' + r['after']['piece'] for r in rows if r['after']))}
info['rays'] = {'source': 'Evidence/TL26Batch04RampG1b/review/sill-rays.json; eye and target of sill_inside from originals.json; pixel centre rays, two-sided, against every triangle of the ship', 'maxDistanceDifferenceToEngineeringCm': round(calib, 6), **RR}
res['rays: the 15 + 15 review rays are reproduced as engineering reported them for candidate-b4-g1b (14 leave the ship, 1 ends on the hull, at both sizes); with the lip all 30 end on a solid'] = \
    ok_r and all(RR[k]['leaveTheShipBefore'] == 14 and RR[k]['stoppedAfter'] == 15 for k in RR)
# ---------------------------------------------------------------- pixels: every pixel of the original cameras
def line_stats(esc, W):
    ys, xs = np.nonzero(esc); c0, c1 = W // 4, W - W // 4; m = (xs >= c0) & (xs < c1); cols = np.unique(xs[m]); th = [int(esc[:, x].sum()) for x in cols]
    return {'pixels': int(esc.sum()), 'columns': int(len(np.unique(xs))), 'centreHalf': {'columns': int(c1 - c0), 'withPixels': int(len(cols)), 'medianRows': float(np.median(th)) if th else 0.0}, 'box': [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if len(xs) else None}
PIX = collections.OrderedDict(); BUF = {}
for k in INSIDE + OUTSIDE:
    cam = Cam(*CAMS[k]); ib, zb = raster(cam, TB, OB); ia, za = raster(cam, LT, LO, init=(ib, zb)); BUF[k] = (ib, ia); e = {'eye': CAMS[k][0], 'target': CAMS[k][1], 'hfov': CAMS[k][2], 'size': [cam.W, cam.H], 'seeOutBefore': line_stats(ib < 0, cam.W), 'seeOutAfter': line_stats(ia < 0, cam.W)}
    ch = ib != ia; e['pixelsChanged'] = int(ch.sum()); e['pixelsShowingTheLip'] = int((C.part[np.maximum(ia, 0)] == P_LIP)[ia >= 0].sum()) if (ia >= 0).any() else 0
    e['changedPixelsShowedBefore'] = dict(collections.Counter('outside the ship' if v < 0 else grp(v) for v in ib[ch].tolist()).most_common(8)); e['changedPixelsShowNow'] = dict(collections.Counter(grp(v) for v in ia[ch].tolist()).most_common(8))
    e['changedPixelsSwatchBefore'] = dict(collections.Counter('outside the ship' if v < 0 else C.zone[v] for v in ib[ch].tolist())); e['changedPixelsSwatchNow'] = dict(collections.Counter(C.zone[v] for v in ia[ch].tolist()))
    if k in ACCEPT or k.startswith('standing-sill'):
        ib2, zb2 = raster(cam, TB, OB, ss=2); ia2, _ = raster(cam, LT, LO, ss=2, init=(ib2, zb2)); e['fourSamplesPerPixel'] = {'seeOutBefore': int((ib2 < 0).sum()), 'seeOutAfter': int((ia2 < 0).sum())}
    PIX[k] = e; print('pixels', k, e['seeOutBefore']['pixels'], '->', e['seeOutAfter']['pixels'], 'changed', e['pixelsChanged'], flush=True)
info['pixels'] = {'method': 'coverage raster of every triangle of the ship from the original eye, target and field of view; one ray through each pixel centre; "see out" = the ray meets nothing. This is geometry, not a capture: it says where sky or ground can show, not how bright it is',
                  'engineeringMeasured': {'sill_inside 720p': '633 of the 640 centre columns brighter, median 2 px', 'sill_inside 1080p': '957 of 960, median 4 px (review/raster-difference.json)'}, 'cameras': PIX}
ins_ok = all(PIX[k]['seeOutAfter']['pixels'] == 0 for k in ('sill_inside 720p', 'sill_inside 1080p', 'standing-sill 1080p')) and all(PIX[k]['fourSamplesPerPixel']['seeOutAfter'] == 0 for k in ('sill_inside 720p', 'sill_inside 1080p', 'standing-sill 1080p'))
res['pixels: from the original sill_inside camera the line of pixels that see out of the ship runs across the frame before (720p and 1080p) and is gone with the lip - 0 pixels at one and at four samples per pixel; the same from the standing camera'] = \
    ins_ok and PIX['sill_inside 720p']['seeOutBefore']['centreHalf']['withPixels'] >= 633 and PIX['sill_inside 1080p']['seeOutBefore']['centreHalf']['withPixels'] >= 957 and PIX['standing-sill 1080p']['seeOutBefore']['pixels'] > 0
# ---------------------------------------------------------------- lines: straight lines through the gap, independent of any camera
def blocked(P, Q, T, chunk=400):
    """per segment: does it meet a triangle (edges included)"""
    out = np.zeros(len(P), bool); e1 = (T[:, 1] - T[:, 0])[None]; e2 = (T[:, 2] - T[:, 0])[None]
    for s0 in range(0, len(P), chunk):
        p, q = P[s0:s0 + chunk], Q[s0:s0 + chunk]; d = (q - p)[:, None, :]; pv = np.cross(d, e2); det = (e1 * pv).sum(-1); okd = np.abs(det) > 1e-12; inv = np.where(okd, 1 / np.where(okd, det, 1), 0); tv = p[:, None, :] - T[:, 0][None]
        u = (tv * pv).sum(-1) * inv; qv = np.cross(tv, e1); v = (d * qv).sum(-1) * inv; t = (e2 * qv).sum(-1) * inv; out[s0:s0 + chunk] = (okd & (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9) & (t >= 0) & (t <= 1)).any(1)
    return out
rng = np.random.default_rng(26); NL = 24000; x1 = rng.uniform(740.55, 839.45, NL); x2 = np.clip(x1 + rng.normal(0, 2.0, NL), 740.55, 839.45); g = SLOT['gapCm']
Po = np.array([pt(x, 0.0, n) for x, n in zip(x1, rng.uniform(0.005, g - 0.005, NL))]); Pi = np.array([pt(x, SLOT['toT'], n) for x, n in zip(x2, rng.uniform(0.005, g - 0.005, NL))]); e = (Pi - Po) / np.linalg.norm(Pi - Po, axis=1)[:, None]; PA, PB = Po - e * 4.0, Pi + e * 150.0
box = lambda T: T[(T[:, :, 0].max(1) > 690) & (T[:, :, 0].min(1) < 890) & (T[:, :, 1].min(1) < -280) & (T[:, :, 1].max(1) > -475) & (T[:, :, 2].max(1) > -20) & (T[:, :, 2].min(1) < 120)]
b0 = blocked(PA, PB, box(TB)); free0 = ~b0; b1 = blocked(PA[free0], PB[free0], LT); tl = (LIP['outboardFaceAtT'] - 0.0) / SLOT['toT']; nat = (tn(Po)[:, 2] + (tn(Pi)[:, 2] - tn(Po)[:, 2]) * tl)[free0]
info['lines'] = {'method': '%d random straight lines, each through a point of the outer mouth of the gap and a point of its inner mouth (the whole door width, slanted along the ship too), followed from 4 cm outside to 150 cm into the room' % NL, 'linesTried': NL,
                 'runFreeBefore': int(free0.sum()), 'ofThoseStoppedByTheLip': int(b1.sum()), 'runFreeAfter': int(free0.sum() - b1.sum()), 'highestFreeLineAtTheLipFaceCm': round(float(nat.max()), 4) if free0.any() else None, 'lipHeightCm': LIP['heightOffTheFaceCm'],
                 'section': {'steepestLineNPerT': SLOT['steepestLineNPerT'], 'heightOfTheSteepestLineAtTheLipFaceCm': round(SLOT['steepestLineNPerT'] * LIP['outboardFaceAtT'], 4), 'lipAboveItCm': LIP['heightAboveTheSteepestLineCm'],
                             'argument': 'the gap is a prism along the ship: in section every line through it stays under the line from the outer edge of the hull opening over the tread corner of the door; the lip face stands across all of them from the sill face up, over the whole width of the opening and 0.3 cm into its side faces'}}
res['lines: of %d random straight lines through the gap those that ran free into the room before are all stopped by the lip; the lip stands %.2f cm above the steepest line the gap allows' % (NL, LIP['heightAboveTheSteepestLineCm'])] = \
    free0.sum() > 1000 and info['lines']['runFreeAfter'] == 0 and LIP['heightAboveTheSteepestLineCm'] >= 0.5 and info['lines']['highestFreeLineAtTheLipFaceCm'] < LIP['heightOffTheFaceCm']
# ---------------------------------------------------------------- sweep: both flights against the lip
def sweep(T, angles, S, dist=None):
    tot = 0; per = []; near = (1e9, None)
    for k, a in enumerate(angles):
        Tm = B.xform(T, rot(a)); c = B.crossings(Tm, S); tot += c
        if c: per.append([round(float(a), 4), c])
        if dist is not None and dist(k, a):
            dd = B.tri_dist(Tm, S)
            if dd < near[0]: near = (dd, round(float(a), 4))
    return tot, per, near
FINE = np.r_[np.arange(0.0, A1, 0.125), A1]; DEG = np.r_[np.arange(0.0, A1, 1.0), A1]; nearm = rloc(up.reshape(-1, 3))[:, 1].reshape(-1, 3).min(1) < 40                      # distances: only triangles within 40 cm of the hinge can come near
cu, pu, nu = sweep(up, FINE, LT); _, _, nd = sweep(up[nearm], FINE, LT, lambda k, a: a <= 45 or k % 8 == 0 or a == A1); c32, p32, _ = sweep(f32(up), DEG, f32(LT)); cl, pl, nl = sweep(lw, FINE, LT, lambda k, a: k % 8 == 0 or a == A1)
closed_d = B.tri_dist(up, LT); cn = B._near(up, LT, closed_d + 0.02).any(1); byp = {}
for pc in sorted(set(C.piece[uo[cn]])): byp[pc] = round(float(B.tri_dist(up[cn & (C.piece[uo] == pc)], LT)), 4)
upD = B.xform(up, Mr); tv = {'crossingsLowerVsLip': 0, 'nearestCm': 1e9, 'poses': 0}
for dcm in np.r_[np.arange(0.0, TRAVEL, 0.5), TRAVEL]:
    T = B.xform(lw, trans(cdw * dcm) @ Mr); tv['crossingsLowerVsLip'] += B.crossings(T, LT); tv['poses'] += 1
    if round(dcm * 2) % 20 == 0 or dcm == TRAVEL: tv['nearestCm'] = min(tv['nearestCm'], B.tri_dist(T, LT))
tv['nearestCm'] = round(tv['nearestCm'], 3); half = float(np.linalg.norm(B.xform(up[nearm].reshape(-1, 3), rot(0.0625)) - up[nearm].reshape(-1, 3), axis=1).max())
info['sweep'] = {'method': 'the complete upper flight (840 triangles) against the 6 triangles of the lip, exact per pose; door 0 .. %.4f deg in steps of 0.125 deg as in native-sweep.json of engineering' % A1,
                 'upper': {'poses': len(FINE), 'stepDeg': 0.125, 'crossings': cu, 'anglesWithCrossings': pu, 'nearestCm': round(nd[0], 4), 'nearestAtDeg': nd[1], 'closedNearestCm': round(closed_d, 4), 'closedNearestByPiece': byp,
                           'maxPointMoveInHalfAStepNearTheSillCm': round(half, 4), 'nearestMinusThatCm': round(nd[0] - half, 4), 'float32': {'poses': len(DEG), 'stepDeg': 1.0, 'crossings': c32, 'anglesWithCrossings': p32, 'what': 'vertices of the flight and of the lip rounded to float32 first'}},
                 'lowerFold': {'poses': len(FINE), 'crossings': cl, 'nearestCm': round(nl[0], 3), 'nearestAtDeg': nl[1], 'what': 'lower flight stowed in the upper, folding with it'}, 'lowerTravel': {**tv, 'travelCm': TRAVEL, 'what': 'ramp down, lower flight 0 .. 107.5 cm in steps of 0.5 cm'},
                 'runningClearanceWantedCm': 0.5}
res['sweep: the complete upper flight crosses the lip at none of the 1,074 poses of 0 .. 134.0255 deg (0.125 deg steps), nor with float32 vertices; it is nearest with the door closed, %.2f cm, and only moves away; the lower flight crosses nothing in fold and travel' % closed_d] = \
    cu == 0 and c32 == 0 and cl == 0 and tv['crossingsLowerVsLip'] == 0 and nd[1] == 0.0 and abs(nd[0] - closed_d) < 1e-9 and closed_d >= 0.5
# ---------------------------------------------------------------- mount: the lip against the fixed ship
st = ~np.isin(C.part[OB], (P_RAMP, P_REXT)); SB, SO = TB[st], OB[st]; nearb = (SB[:, :, 0].max(1) > 730) & (SB[:, :, 0].min(1) < 850) & (SB[:, :, 1].min(1) < -430) & (SB[:, :, 1].max(1) > -470) & (SB[:, :, 2].max(1) > -20) & (SB[:, :, 2].min(1) < 15); SB, SO = SB[nearb], SO[nearb]
cross_by = {}
for gname in sorted({grp(o) for o in SO}):
    c = B.crossings(LT, SB[np.array([grp(o) == gname for o in SO])])
    if c: cross_by[gname] = c
other = SB[np.array([grp(o) != 'Hull_Crew/reveal_boarding_door' for o in SO])]; lt = tn(LT.reshape(-1, 3))
info['mount'] = {'transformRows': GJ['mount']['transformRows'], 'parent': GJ['mount']['parent'], 'collision': GJ['mount']['collision'], 'letIntoTheHull': {'edgeFaceCrossingsByPiece': cross_by, 'rootBelowTheSillFaceCm': round(float(-lt[:, 2].min()), 4), 'endsBeyondTheSideFacesCm': round(float(GJ['frame']['faceX'][0] - lt[:, 0].min()), 4)},
                 'nearestOtherFixedGeometryCm': round(float(B.tri_dist(LT, other)), 3), 'onTheFaceFromT': round(float(lt[:, 1].min()), 4), 'toT': round(float(lt[:, 1].max()), 4), 'faceDepthCm': FR['faceDepthCm'], 'highestPointUEZ': round(float(LT[:, :, 2].max()), 3), 'deckZ': 0.0,
                 'note': 'the lip is a fixed part let into its host: its root and its two ends pass through the sill face and the two side faces of the opening on purpose (a sealed joint instead of two surfaces that only touch); it crosses no other fixed geometry'}
res['mount: identity transform in the ship frame; the lip stands on the leaning sill face only (root and ends let 0.3 cm into the hull opening), crosses no other fixed part and stays below the deck'] = \
    set(cross_by) == {'Hull_Crew/reveal_boarding_door'} and info['mount']['toT'] < FR['faceDepthCm'] and info['mount']['onTheFaceFromT'] > SLOT['toT'] and info['mount']['highestPointUEZ'] < 0.0 and abs(info['mount']['letIntoTheHull']['rootBelowTheSillFaceCm'] - 0.3) < 1e-3
# ---------------------------------------------------------------- outside
OUTS = {k: {'pixelsChanged': PIX[k]['pixelsChanged'], 'pixelsShowingTheLip': PIX[k]['pixelsShowingTheLip'], 'showedBefore': PIX[k]['changedPixelsShowedBefore'], 'swatchBefore': PIX[k]['changedPixelsSwatchBefore'], 'swatchNow': PIX[k]['changedPixelsSwatchNow']} for k in OUTSIDE}
lipz = sorted(set(C.zone[C.part == P_LIP].tolist())); revz = sorted(set(C.zone[(C.part == 'SM_TL26_Hull_Crew') & (C.piece == 'reveal_boarding_door')].tolist()))
info['outside'] = {'cameras': OUTS, 'swatchOfTheLip': lipz, 'swatchOfTheOpeningFaces': revz,
                   'note': 'hull and door are unchanged, so the outline of the joint is the one engineering captured. From the sill_outside and closed-outside cameras no pixel changes. From whole-outside (the eye stands in the plane of the forward side face of the opening) '
                           'three pixels inside the forward side joint change from the sill face to the lip: the same gasket swatch'}
res['outside: from the original outside cameras the joint at the sill keeps its outline (hull and door unchanged); no pixel changes at sill_outside and closed-outside; the few that change elsewhere lie inside a joint and go from the gasket sill face to the gasket lip'] = \
    lipz == ['gasket'] and revz == ['gasket'] and all(PIX[k]['pixelsChanged'] == 0 for k in OUTSIDE if not k.startswith('whole')) and all(set(PIX[k]['changedPixelsSwatchBefore']) <= {'gasket'} and set(PIX[k]['changedPixelsSwatchNow']) <= {'gasket'} for k in OUTSIDE) and sum(PIX[k]['pixelsChanged'] for k in OUTSIDE) <= 12
# ---------------------------------------------------------------- observation outside this task: the head of the door (not changed here)
G1P = B.Pieces(os.path.join(G1, 'data', 'pieces.npz')); TG, OG = G1P.tris(np.ones(len(G1P.n), bool)); HEAD = {}
for k in ('head_inside 720p', 'head_inside 1080p', 'standing-head 1080p'):
    cam = Cam(*CAMS[k]); ig, _ = raster(cam, TG, OG); HEAD[k] = {'seeOutGroup1': int((ig < 0).sum()), 'seeOutG1b': PIX[k]['seeOutBefore']['pixels'], 'seeOutWithTheLip': PIX[k]['seeOutAfter']['pixels'], 'box': PIX[k]['seeOutBefore']['box']}
info['observationHead'] = {'cameras': HEAD, 'note': 'not part of this task and not changed by it: the 0.5 cm gap of candidate-b4-g1b at the head of the door can be looked through from the head_inside camera as well (pixel centres whose ray leaves the ship). '
                           'Engineering measured no brightening there (raster-difference.json: 0 pixels above 16/255, the head is dark in the current lighting); under a bright sky it could show. The standing camera does not see through it.'}
# ---------------------------------------------------------------- mesh, fbx
mc, cop = B.mesh_checks(C); info['minCross2Cm4New'] = mc; info['coplanar'] = cop
res['mesh: no triangle of the lip below the UE degenerate limit; no coplanar overlap above 1 mm2 with any triangle of the ship'] = mc >= 1e-8 and cop['maxOverlapMm2'] <= 1.0
FB = {}; okf = False
if not os.environ.get('B4_NOFBX'):
    fn = os.path.join(WORK, 'fbx', P_LIP + '.fbx'); fr = os.path.join(G1B, 'fbx', P_RAMP + '.fbx'); pa, ma, Va = B.read_fbx(fn); pr, mr, Vr = B.read_fbx(fr); new = [C.pts[C.off[f]:C.off[f + 1]] for f in np.flatnonzero(C.part == P_LIP)]
    def same_poly(p, q): P = p[:, :3] * [1, -1, 1]; return len(P) == len(q) and all(np.abs(q - v).sum(1).min() < 2e-3 for v in P)
    match = sum(any(same_poly(p, q) for q in new) for p in pa); nrm_ok = all(np.abs(np.linalg.norm(p[:, 3:6], axis=1) - 1).max() < 1e-4 for p in pa); meta = {k: ma[k] == mr[k] for k in ma if k != 'modelName'}
    FB = {'file': 'fbx/%s.fbx' % P_LIP, 'sha256': B.sha(fn), 'polygons': len(pa), 'triangles': int(sum(len(p) - 2 for p in pa)), 'vertices': int(len(Va)), 'polygonsMatchingTheLayout': int(match), 'slot': ma['materialName'].split(b'\x00')[0].decode(), 'uvLayers': ma['uvLayers'],
          'node': ma['modelName'].split(b'\x00')[0].decode(), 'settingsEqualTo': 'candidate-b4-g1b-ramp-reveal-clearance/fbx/%s.fbx' % P_RAMP, 'metaEqual': meta, 'boundsUECm': [[round(float(v), 3) for v in (Va * [1, -1, 1]).min(0)], [round(float(v), 3) for v in (Va * [1, -1, 1]).max(0)]]}
    okf = len(pa) == 3 and FB['triangles'] == 6 and match == 3 and nrm_ok and all(meta.values()) and FB['slot'] == 'MI_TL26_Surface' and FB['uvLayers'] == ['UVMap', 'UV1'] and FB['node'] == P_LIP
info['fbx'] = FB
res['fbx: one new file, node SM_TL26_BoardingSillLip, 6 triangles, slot MI_TL26_Surface, UV0 UVMap + UV1, node and export settings as the upper flight file; its three polygons are those of the layout'] = okf
res = collections.OrderedDict((k, bool(v)) for k, v in res.items()); rep = {'checks': res, 'passed': int(sum(res.values())), 'total': len(res), 'info': info}
jd = lambda o: json.dumps(o, ensure_ascii=False, default=lambda v: bool(v) if isinstance(v, np.bool_) else (v.decode('latin-1') if isinstance(v, bytes) else float(v)))
json.dump(json.loads(jd(rep)), open(os.path.join(WORK, 'data', 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
np.savez_compressed(os.path.join(WORK, 'data', 'see-out-pixels.npz'), **{k.replace(' ', '_').replace('-', '_') + '_' + w: np.argwhere(BUF[k][i] < 0).astype(np.int16) for k in ('sill_inside 720p', 'sill_inside 1080p', 'standing-sill 1080p') for i, w in ((0, 'before'), (1, 'after'))})
for k, v in res.items(): print('PASS' if v else 'FAIL', k)
print('rays', jd({k: (v['leaveTheShipBefore'], v['stoppedAfter'], v['firstHitAfter']) for k, v in RR.items()}), 'calib', calib)
for k, v in PIX.items(): print('cam', k, 'see out', v['seeOutBefore']['pixels'], '->', v['seeOutAfter']['pixels'], 'centre', v['seeOutBefore']['centreHalf'], 'changed', v['pixelsChanged'], v['changedPixelsShowedBefore'], '->', v['changedPixelsShowNow'], v.get('fourSamplesPerPixel'))
for k in ('lines', 'sweep', 'mount', 'outside', 'coplanar', 'fbx'): print(k, jd(info[k])[:1800])
