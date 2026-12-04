# TL26 probe service position B, formal (Claude): checks of the five exported parts.
#   study  the preview's own rules (pr_check.py, B only, on the formal scene -> data/check-study-rules.json): passed, joins = the preview's plus the barrel's, sight 78/81 same points,
#          probe sweep / strap swing / lever throw / take-off / routes / reach as the preview, coplanar 0
#   fbx    SM_TL26_ProbeMount against staging-p0 (fd50ddc5), SM_TL26_Probe_Head against candidate-b3-g1-core-and-cradle (22d4a113): base polygons kept by per-corner signature
#          (position, normal, UV0, UV1); the 46 strap / latch polygons removed from the head are found again, corner for corner, in SM_TL26_ProbeStrap; the new parts have the
#          head's node / slot / UV / export settings; triangles = scene; bounds = scene
#   coll   four boxes added to the current proposal (candidate-helm-door-b, 241 -> 245), one per fixed element (foot, riser, pad with its rubber top, stop); overlaps with the base
#          boxes listed (the foot is let into probe_beam by design); R4 route and standing capsule margins of the boxes; straps and levers (moving, graphics) without box
#   frames formal frames against the preview B frames (same cameras, script, samples): per-channel max difference, share of pixels off by more than 8, MD5
# Usage: python -B prb_check.py <work dir> <preview-probe-service dir> <staging-p0 dir> <candidate-b3-g1-core-and-cradle dir> <candidate-helm-door-b dir>
import sys, os, json, hashlib, copy, collections
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as K
W, PRE, P0, B3, HDB = sys.argv[1:6]; j = os.path.join
HEAD, STRAP, MOUNT, CART, CARR = 'SM_TL26_Probe_Head', 'SM_TL26_ProbeStrap', 'SM_TL26_ProbeMount', 'SM_TL26_SampleCartridge', 'SM_TL26_CoreCarrier'
LEVER_F, LEVER_R = 'SM_TL26_ProbeLeverF', 'SM_TL26_ProbeLeverR'; LEVERS = [LEVER_F, LEVER_R]; PARTS = [MOUNT, HEAD, STRAP, LEVER_F, LEVER_R]
SP = K.jl(j(W, 'data', 'split.json')); CS = K.jl(j(W, 'data', 'check-study-rules.json')); CP = K.jl(j(PRE, 'data', 'check.json')); BR = K.jl(j(W, 'data', 'build-report.json'))['files']
b, p = CS['versions']['B'], CP['versions']['B']
# ---------------------------------------------------------------- study rules
BARREL_JOINS = {'carrier_strap_barrel x SM_TL26_Probe_Head/carrier_saddle', 'carrier_strap_barrel x SM_TL26_ProbeStrap/carrier_strap'}
joins_same = set(b['joinsWithShip']) - BARREL_JOINS == set(p['joinsWithShip']) and all(b['joinsWithShip'][k] == p['joinsWithShip'][k] for k in p['joinsWithShip'])
st = {'passed': b['passed'], 'criteria': b['criteria'], 'joinsWithShip': b['joinsWithShip'], 'joinsWithShipPreview': p['joinsWithShip'], 'joinsBeyondPreview': sorted(set(b['joinsWithShip']) - set(p['joinsWithShip'])), 'unintendedJoins': b['unintendedJoins'],
      'joinsInside': b['joinsInside'], 'restContactsCm': b['restContactsCm'], 'knucklesCm': b['knucklesCm'], 'turretRule': b['turretRule'], 'probeSweep': {k: b['probeSweep'][k] for k in ('stowedPose', 'worstMovingCm', 'underTurret')}, 'probeSweepWorstPreview': p['probeSweep']['worstMovingCm'],
      'strapSweep': {k: v for k, v in b['strapSweep'].items() if k != 'method'}, 'leverThrow': b['leverThrow'], 'takeOffPath': {k: v for k, v in b['takeOffPath'].items() if k != 'method'}, 'routes': b['routes'], 'standingCapsule': b['standingCapsule'], 'reach': b['reach'],
      'sight': b['sight'], 'sightNow': CS['sightNow'], 'minCross2': b['minCross2'], 'coplanar': b['coplanar']}
okSt = (b['passed'] and not b['unintendedJoins'] and joins_same and b['sight']['samePointsAsNow'] and b['sight']['newlyBlocked'] == 0 and b['sight']['visible'] == 78 and b['coplanar']['maxOverlapMm2'] == 0.0 and b['minCross2'] >= 1e-8
        and b['probeSweep']['worstMovingCm'] >= 2.0 and b['strapSweep']['saddleBlockCrossings'] == 0 and b['strapSweep']['cartridgeCrossingsFrom4Deg'] == 0 and b['takeOffPath']['crossingsAlongPath'] == 0 and b['turretRule']['ok']
        and b['strapSweep']['barrel']['toCartridgeCm'] >= 0.1 and b['probeSweep']['stowedPose']['distanceCm'] == p['probeSweep']['stowedPose']['distanceCm'])
# ---------------------------------------------------------------- fbx: reissued parts
S = K.Pieces(j(W, 'data', 'pieces.npz')); tri = lambda part: int(sum(S.n[f] - 2 for f in np.flatnonzero(S.part == part)))
RV = {MOUNT: {'droppedPieces': 'none', 'droppedFaces': 0, 'newFaces': SP['parts'][MOUNT]['newFaces'], 'triangles': tri(MOUNT)},
      HEAD: {'droppedPieces': 'carrier_strap, carrier_latch (moved to SM_TL26_ProbeStrap)', 'droppedFaces': SP['droppedFaces'], 'newFaces': SP['parts'][HEAD]['newFaces'], 'triangles': tri(HEAD)}}
FB, okF = K.fbx_checks(S, RV, W, lambda part: P0 if part == MOUNT else B3)
okF &= FB[MOUNT]['base']['sha256'].startswith('fd50ddc5') and FB[MOUNT]['polygonsRemoved'] == 0 and FB[MOUNT]['polygonsAdded'] == RV[MOUNT]['newFaces'] and FB[MOUNT]['polygonsEqualToBase'] == FB[MOUNT]['base']['polygons']
okF &= FB[HEAD]['base']['sha256'].startswith('22d4a113') and FB[HEAD]['polygonsRemoved'] == 46 and FB[HEAD]['polygonsAdded'] == RV[HEAD]['newFaces'] and FB[HEAD]['polygonsEqualToBase'] == FB[HEAD]['base']['polygons'] - 46
okF &= all(FB[q]['slot'] == 'MI_TL26_Surface' and FB[q]['uvLayers'] == ['UVMap', 'UV1'] for q in RV)
# new parts: node / slot / UV / settings as the head base, triangles and bounds as the scene; the strap holds the head's 46 removed polygons corner for corner
pa, ma, Va = K.read_fbx(j(B3, 'fbx', HEAD + '.fbx')); pb_, mb_, Vb_ = K.read_fbx(j(W, 'fbx', HEAD + '.fbx')); removed = collections.Counter(K.sig(q) for q in pa) - collections.Counter(K.sig(q) for q in pb_)
NP = {}
for part in (STRAP, LEVER_F, LEVER_R):
    fc = j(W, 'fbx', part + '.fbx'); pc, mc, Vc = K.read_fbx(fc); idx = np.flatnonzero(S.part == part); Q = np.concatenate([S.pts[S.off[i]:S.off[i + 1]] for i in idx]); ue = Vc * [1, -1, 1]
    dev = float(max(np.abs(ue.min(0) - Q.min(0)).max(), np.abs(ue.max(0) - Q.max(0)).max())); meta = {k: ma[k] == mc[k] for k in ma if k != 'modelName'}; kc = collections.Counter(K.sig(q) for q in pc)
    NP[part] = {'candidate': {'sha256': K.sha(fc), 'polygons': len(pc), 'triangles': int(sum(len(q) - 2 for q in pc))}, 'scene': {'faces': int(len(idx)), 'triangles': tri(part)}, 'node': mc['modelName'].split(b'\x00')[0].decode(), 'slot': mc['materialName'].split(b'\x00')[0].decode(),
                'uvLayers': mc['uvLayers'], 'metaEqualToHeadBase': meta, 'boundsDeviationCm': round(dev, 5), 'buildReportTriangles': BR[part]['triangles']}
    if part == STRAP: NP[part]['headPolygonsFoundHere'] = int(sum((removed & kc).values())); NP[part]['headPolygonsRemoved'] = int(sum(removed.values()))
    ok_p = all(meta.values()) and NP[part]['node'] == part and NP[part]['slot'] == 'MI_TL26_Surface' and mc['uvLayers'] == ['UVMap', 'UV1'] and NP[part]['candidate']['triangles'] == tri(part) == BR[part]['triangles'] and dev < 0.01 and len(pc) == len(idx)
    if part == STRAP: ok_p &= NP[part]['headPolygonsFoundHere'] == 46 == NP[part]['headPolygonsRemoved']
    NP[part]['ok'] = bool(ok_p); okF &= ok_p
okF &= all(BR[q]['triangles'] == tri(q) for q in PARTS)
# ---------------------------------------------------------------- collision: per-element boxes for the fixed pieces
CB = K.jl(j(HDB, 'data', 'collision-proposal.json')); CATS = ('decks', 'bulkheads', 'furniture', 'hull', 'exterior', 'moving')
def bounds(pieces):
    V = np.concatenate([S.pts[S.off[f]:S.off[f + 1]] for f in np.flatnonzero(S.new & (S.part == MOUNT) & np.isin(S.piece, pieces))]); return [round(float(v), 2) for v in V.min(0)], [round(float(v), 2) for v in V.max(0)]
ELEM = [('probe_rest_foot', ['pr_b_foot'], 'let into the pedestal and the mount beam; flat top 0.7 under the turret yoke base'), ('probe_rest_riser', ['pr_b_riser'], 'from the foot up to the forearm pad, beside the pedestal (27.2 cm from the slew axis)'),
        ('probe_rest_pad', ['pr_b_pad', 'pr_b_pad_rubber'], 'pad with its rubber top: the stowed forearm rests 0.3 above it'), ('probe_rest_stop', ['pr_b_stop'], 'side stop +X of the forearm (0.9 off)')]
ADD = []
for name, pcs, note in ELEM:
    lo, hi = bounds(pcs); ADD.append({'name': name, 'min': lo, 'max': hi, 'pieces': pcs, 'part': MOUNT, 'note': note})
ovl = lambda a, b_: all(min(a['max'][k], b_['max'][k]) - max(a['min'][k], b_['min'][k]) > 1e-6 for k in range(3))
OV = {a['name']: ['%s/%s' % (c, x['name']) for c in CATS for x in CB[c] if ovl(a, x)] for a in ADD}
LAY = K.jl(j(P0, 'data', 'layout.json')); R = LAY['capsule']['radius']; pts = np.array(LAY['routes']['R4_probe_service']['points'], float)
Sx = np.concatenate([a + (bb - a) * np.linspace(0, 1, max(2, int(np.linalg.norm(bb - a)) + 1))[:, None] for a, bb in zip(pts, pts[1:])])
def box_margin(bx, P):
    lo, hi = np.array(bx['min'][:2]), np.array(bx['max'][:2]); return round(float(np.linalg.norm(np.maximum(np.maximum(lo - P, P - hi), 0), axis=1).min()) - R, 1)
RM = {a['name']: {'R4_probe_service': box_margin(a, Sx), 'standingPoint': box_margin(a, np.array([[838.0, 224.0]]))} for a in ADD}
NEWCB = copy.deepcopy(CB); NEWCB['exterior'] = NEWCB['exterior'] + [{k: a[k] for k in ('name', 'min', 'max')} for a in ADD]; NEWCB['counts'] = dict(CB['counts']); NEWCB['counts']['exterior'] += len(ADD); NEWCB['counts']['total'] += len(ADD)
NEWCB['revision'] = 'candidate-probe-service-b over candidate-helm-door-b: %d boxes added under exterior (probe rest seat, one box per fixed element); SM_TL26_ProbeStrap and SM_TL26_ProbeLeverF / R are moving graphics parts without box' % len(ADD)
json.dump(NEWCB, open(j(W, 'data', 'collision-proposal.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
CD = {'schema': 'tl26-collision-diff/1', 'base': 'candidate-helm-door-b/data/collision-proposal.json', 'baseCounts': CB['counts'], 'counts': NEWCB['counts'], 'removed': [], 'added': ADD, 'addedMoving': [], 'changed': [],
      'overlapsWithBaseBoxes': OV, 'marginsCm': RM, 'capsuleRadiusCm': R,
      'note': 'one box per fixed element of the rest seat, exactly the element bounds (no padded group box). probe_rest_foot overlaps exterior/probe_beam because the foot is let into the beam and the pedestal '
              '(both solid); nothing else overlaps. The riser is the nearest box to the R4 route (the route ends at the standing point); its margin to the walking capsule equals the fixed-piece margin of the '
              'study rules (the 6.3 cm route margin there is to the moving lever paddle, which has no box). The straps, latch pins '
              'and the two levers move with the probe head and are 1-5 cm graphics; no box, like the head itself. No box closes the R4 route or the service door.'}
json.dump(CD, open(j(W, 'data', 'collision-diff.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
okC = all(v == ['exterior/probe_beam'] if k == 'probe_rest_foot' else v == [] for k, v in OV.items()) and all(m['R4_probe_service'] >= 3.0 for m in RM.values()) and abs(min(m['standingPoint'] for m in RM.values()) - b['standingCapsule']['fixedNewMarginCm']) < 1.0
# ---------------------------------------------------------------- frames vs the preview B frames
md5 = lambda q: hashlib.md5(open(q, 'rb').read()).hexdigest(); FR = {}
for nm, kind in (('reach', 'look'), ('obl', 'grey'), ('oblC', 'grey')):
    q0, q1 = j(PRE, 'views', 'raw', 'M1_%s_%s_B.png' % (nm, kind)), j(W, 'views', 'raw', 'M1_%s_%s_cand.png' % (nm, kind))
    x0 = np.asarray(Image.open(q0).convert('RGB')).astype(int); x1 = np.asarray(Image.open(q1).convert('RGB')).astype(int); dd = np.abs(x0 - x1).max(2); ys, xs = np.nonzero(dd > 8)
    FR[nm] = {'preview': 'preview-probe-service/views/raw/M1_%s_%s_B.png' % (nm, kind), 'formal': 'views/raw/M1_%s_%s_cand.png' % (nm, kind), 'maxDiffPerChannel': np.abs(x0 - x1).reshape(-1, 3).max(0).tolist(),
              'pixelsOver8Percent': round(float((dd > 8).mean() * 100), 4), 'over8Box': [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if len(xs) else None, 'md5Preview': md5(q0), 'md5Formal': md5(q1)}
EXP = sorted(os.listdir(j(W, 'fbx')))
RES = {'study': st, 'studyOk': bool(okSt), 'split': SP, 'fbx': FB, 'newParts': NP, 'fbxOk': bool(okF), 'exported': EXP, 'buildReport': BR, 'collision': CD, 'collisionOk': bool(okC), 'frameCompare': FR}
RES['allPassed'] = bool(okSt and okF and okC and EXP == sorted(q + '.fbx' for q in PARTS))
json.dump(RES, open(j(W, 'data', 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
print('PRB_CHECK', RES['allPassed'], 'study', okSt, 'fbx', okF, 'coll', okC, EXP)
for q in RV: print(q, json.dumps({k: v for k, v in FB[q].items() if k != 'metaEqual'}))
for q in NP: print(q, json.dumps({k: v for k, v in NP[q].items() if k != 'metaEqualToHeadBase'}), 'meta', all(NP[q]['metaEqualToHeadBase'].values()))
print('coll', json.dumps(OV), json.dumps(RM)); print('frames', json.dumps(FR))
if not okSt: print('STUDY', b['passed'], b['unintendedJoins'], 'joins_same', joins_same, st['joinsBeyondPreview'])
