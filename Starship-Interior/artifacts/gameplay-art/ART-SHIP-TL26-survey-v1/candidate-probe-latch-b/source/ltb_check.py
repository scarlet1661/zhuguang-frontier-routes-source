# TL26 probe strap latch B (pressure hook), formal (Claude): checks of the four exported parts.
#   study  the study's own rules (lt_check.py, tag B, on the formal scene -> data/check-study-rules.json) must equal the chosen study's B result (preview-probe-latch data/check.json)
#          apart from the hook part names and the run time: same geometry, same verdicts
#   fbx    SM_TL26_Probe_Head and SM_TL26_ProbeStrap against candidate-probe-service-b: base polygons kept by per-corner signature (position, normal, UV0, UV1); head 0 removed, 172 added
#          (lt_b_lug, lt_b_stop); strap 10 removed (carrier_latch), 12 added (lt_b_ear); SM_TL26_ProbeHookF / R new with the head's node / slot / UV / export settings; triangles = scene =
#          build report; bounds = scene
#   coll   no change: the current proposal (candidate-probe-service-b, 245 boxes) stands; the new pieces ride on the head and are graphics; their bounds listed
#   frames formal frames against the study's B frames (same cameras, script, samples): per-channel max difference, share of pixels off by more than 8, MD5
# Usage: python -B ltb_check.py <work dir> <preview-probe-latch dir> <candidate-probe-service-b dir>
import sys, os, json, hashlib, collections, re
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as K
W, PRE, BASE = sys.argv[1:4]; j = os.path.join
HEAD, STRAP, MOUNT = 'SM_TL26_Probe_Head', 'SM_TL26_ProbeStrap', 'SM_TL26_ProbeMount'; HOOK_F, HOOK_R = 'SM_TL26_ProbeHookF', 'SM_TL26_ProbeHookR'; HOOKS = [HOOK_F, HOOK_R]; PARTS = [HEAD, STRAP, HOOK_F, HOOK_R]
PV = {'SM_TL26_PV_HookF': HOOK_F, 'SM_TL26_PV_HookR': HOOK_R}
SP = K.jl(j(W, 'data', 'split.json')); CS = K.jl(j(W, 'data', 'check-study-rules.json')); CP = K.jl(j(PRE, 'data', 'check.json')); BR = K.jl(j(W, 'data', 'build-report.json'))['files']
sha = K.sha
# ---------------------------------------------------------------- study rules: the formal scene must give the chosen study's B result
b, p = CS['versions']['B'], CP['versions']['B']
def canon(x):
    s = json.dumps(x, sort_keys=True, ensure_ascii=False)
    for a, c in PV.items(): s = s.replace(a, c)
    return json.loads(s)
SKIP = ('seconds',); same = {k: canon(b.get(k)) == canon(p.get(k)) for k in sorted(set(b) | set(p)) if k not in SKIP}
st = {'passed': b['passed'], 'criteria': b['criteria'], 'equalToStudyB': same, 'differingKeys': sorted(k for k, v in same.items() if not v), 'sightNow': CS['sightNow'], 'studySightNow': CP['sightNow'],
      'joinsWithShip': b['joinsWithShip'], 'unintendedJoins': b['unintendedJoins'], 'fit': b['fit'], 'bearingLocked': b['bearingLocked'], 'released': b['released'], 'strapSwing': {k: v for k, v in b['strapSwing'].items() if k != 'method'},
      'takeOff': {k: v for k, v in b['takeOff'].items() if k != 'method'}, 'reach': b['reach'], 'sight': b['sight'], 'minCross2': b['minCross2'], 'coplanar': b['coplanar']}
okSt = bool(CS['allPassed'] and b['passed'] and not st['differingKeys'] and CS['sightNow'] == CP['sightNow'] and b['sight']['visible'] == 78 and b['sight']['newlyBlocked'] == 0 and b['coplanar']['maxOverlapMm2'] == 0.0 and b['minCross2'] >= 1e-8
            and b['takeOff']['strapsOpenLatchReleased']['crossingsAlongPath'] == 0 and b['strapSwing']['releasedLatch']['headCrossings'] == 0 and b['strapSwing']['releasedLatch']['latchCrossings'] == 0 and b['reach']['allWithin'])
# ---------------------------------------------------------------- fbx: reissued parts over candidate-probe-service-b
S = K.Pieces(j(W, 'data', 'pieces.npz')); tri = lambda part: int(sum(S.n[f] - 2 for f in np.flatnonzero(S.part == part)))
RV = {HEAD: {'droppedPieces': 'none', 'droppedFaces': 0, 'newFaces': SP['parts'][HEAD]['newFaces'], 'triangles': tri(HEAD)},
      STRAP: {'droppedPieces': 'carrier_latch (the old mid-height latch pin: held nothing)', 'droppedFaces': SP['parts'][STRAP]['droppedFaces'], 'newFaces': SP['parts'][STRAP]['newFaces'], 'triangles': tri(STRAP)}}
FB, okF = K.fbx_checks(S, RV, W, lambda part: BASE)
okF &= FB[HEAD]['polygonsRemoved'] == 0 and FB[HEAD]['polygonsAdded'] == 172 == RV[HEAD]['newFaces'] and FB[HEAD]['polygonsEqualToBase'] == FB[HEAD]['base']['polygons'] == 198
okF &= FB[STRAP]['polygonsRemoved'] == 10 and FB[STRAP]['polygonsAdded'] == 12 == RV[STRAP]['newFaces'] and FB[STRAP]['polygonsEqualToBase'] == FB[STRAP]['base']['polygons'] - 10 == 100
okF &= all(FB[q]['slot'] == 'MI_TL26_Surface' and FB[q]['uvLayers'] == ['UVMap', 'UV1'] for q in RV)
# the 10 removed strap polygons are exactly the base's carrier_latch faces (by signature against the base scene)
D0 = np.load(j(BASE, 'data', 'pieces.npz')); part0, piece0, n0 = D0['part'].astype(str), D0['piece'].astype(str), D0['n']; off0 = np.r_[0, np.cumsum(n0)]
pa, ma, Va = K.read_fbx(j(BASE, 'fbx', STRAP + '.fbx')); pc_, mc_, Vc_ = K.read_fbx(j(W, 'fbx', STRAP + '.fbx')); removed = collections.Counter(K.sig(q) for q in pa) - collections.Counter(K.sig(q) for q in pc_)
latch_pts = [np.round(D0['pts'][off0[i]:off0[i + 1]], 5) for i in np.flatnonzero((part0 == STRAP) & (piece0 == 'carrier_latch'))]
# positions in the FBX are the UE positions mirrored in y (read_fbx returns the file's frame) and went through float32: compare the polygon's sorted corner positions at 0.01 cm
r2 = lambda P: tuple(sorted(map(tuple, (np.round(np.asarray(P, float), 2) + 0.0).tolist())))
pos_removed = collections.Counter(r2([c[:3] for c in q]) for q in removed.elements()); pos_latch_m = collections.Counter(r2(P * [1, -1, 1]) for P in latch_pts)
FB[STRAP]['removedAreCarrierLatch'] = {'removedPolygons': int(sum(removed.values())), 'carrierLatchFaces': len(latch_pts), 'matchedByPosition': int(sum((pos_removed & pos_latch_m).values()))}
okF &= FB[STRAP]['removedAreCarrierLatch']['matchedByPosition'] == 10
# new parts: node / slot / UV / settings as the head base, triangles and bounds as the scene
pa_h, ma_h, Va_h = K.read_fbx(j(BASE, 'fbx', HEAD + '.fbx')); NP = {}
for part in HOOKS:
    fc = j(W, 'fbx', part + '.fbx'); pc, mc, Vc = K.read_fbx(fc); idx = np.flatnonzero(S.part == part); Q = np.concatenate([S.pts[S.off[i]:S.off[i + 1]] for i in idx]); ue = Vc * [1, -1, 1]
    dev = float(max(np.abs(ue.min(0) - Q.min(0)).max(), np.abs(ue.max(0) - Q.max(0)).max())); meta = {k: ma_h[k] == mc[k] for k in ma_h if k != 'modelName'}
    NP[part] = {'candidate': {'sha256': sha(fc), 'polygons': len(pc), 'triangles': int(sum(len(q) - 2 for q in pc)), 'vertices': int(len(Vc))}, 'scene': {'faces': int(len(idx)), 'triangles': tri(part)}, 'node': mc['modelName'].split(b'\x00')[0].decode(),
                'slot': mc['materialName'].split(b'\x00')[0].decode(), 'uvLayers': mc['uvLayers'], 'metaEqualToHeadBase': meta, 'boundsDeviationCm': round(dev, 5), 'boundsUECm': [[round(float(v), 2) for v in Q.min(0)], [round(float(v), 2) for v in Q.max(0)]],
                'buildReportTriangles': BR[part]['triangles'], 'zones': sorted(set(S.zone[idx]))}
    ok_p = all(meta.values()) and NP[part]['node'] == part and NP[part]['slot'] == 'MI_TL26_Surface' and mc['uvLayers'] == ['UVMap', 'UV1'] and NP[part]['candidate']['triangles'] == tri(part) == BR[part]['triangles'] and dev < 0.01 and len(pc) == len(idx)
    NP[part]['ok'] = bool(ok_p); okF &= ok_p
# the aft hook is the fore hook mirrored about the strap-pair centre plane y 252.5 (its bracket's thick plate is outboard on both): same point set after the mirror
QF = np.concatenate([S.pts[S.off[i]:S.off[i + 1]] for i in np.flatnonzero(S.part == HOOK_F)]); QR = np.concatenate([S.pts[S.off[i]:S.off[i + 1]] for i in np.flatnonzero(S.part == HOOK_R)])
YM = (244.0 + 246.0 + 259.0 + 261.0) / 4; pset = lambda Q: set(map(tuple, (np.round(Q, 4) + 0.0).tolist()))
NP['aftIsForeMirrored'] = {'aboutY': YM, 'samePointSet': pset(QR) == pset(QF * [1, -1, 1] + [0, 2 * YM, 0]), 'boundsOffsetY': round(float(QR[:, 1].mean() - QF[:, 1].mean()), 4)}
okF &= NP['aftIsForeMirrored']['samePointSet'] and all(BR[q]['triangles'] == tri(q) for q in PARTS) and sorted(BR) == sorted(PARTS)
# ---------------------------------------------------------------- collision: unchanged
CB = K.jl(j(BASE, 'data', 'collision-proposal.json')); CATS = ('decks', 'bulkheads', 'furniture', 'hull', 'exterior', 'moving')
def bounds(part, pieces):
    V = np.concatenate([S.pts[S.off[f]:S.off[f + 1]] for f in np.flatnonzero(S.new & (S.part == part) & np.isin(S.piece, pieces))]); return [round(float(v), 2) for v in V.min(0)], [round(float(v), 2) for v in V.max(0)]
NEWP = [(HEAD, ['lt_b_lug', 'lt_b_stop'], 'bracket plates with stop tabs on the saddle block top'), (STRAP, ['lt_b_ear'], 'ears on the hoop tops'), (HOOK_F, ['lt_b_axle', 'lt_b_hub', 'lt_b_riser', 'lt_b_bridge', 'lt_b_nose', 'lt_b_handle', 'lt_b_paddle'], 'fore hook, locked pose'),
        (HOOK_R, ['lt_b_axle', 'lt_b_hub', 'lt_b_riser', 'lt_b_bridge', 'lt_b_nose', 'lt_b_handle', 'lt_b_paddle'], 'aft hook, locked pose')]
MOV = []
for part, pcs, note in NEWP:
    lo, hi = bounds(part, pcs); MOV.append({'part': part, 'pieces': pcs, 'min': lo, 'max': hi, 'note': note, 'box': 'none (rides on SM_TL26_Probe_Head; graphics)'})
ovl = lambda a, b_: all(min(a['max'][k], b_['max'][k]) - max(a['min'][k], b_['min'][k]) > 1e-6 for k in range(3))
OV = {m['part']: ['%s/%s' % (c, x['name']) for c in CATS for x in CB[c] if ovl(m, x)] for m in MOV}
CD = {'schema': 'tl26-collision-diff/1', 'base': 'candidate-probe-service-b/data/collision-proposal.json', 'baseSha256': sha(j(BASE, 'data', 'collision-proposal.json')), 'baseCounts': CB['counts'], 'counts': CB['counts'], 'removed': [], 'added': [], 'addedMoving': [], 'changed': [],
      'newPiecesWithoutBox': MOV, 'overlapsWithBaseBoxes': OV,
      'note': 'no change to the proposal: the bracket plates and stop tabs ride on the probe head over the saddle block, the ears ride on the straps, the hooks turn on the brackets; all are 1-10 cm graphics like the head, the straps '
              'and the removed levers. SM_TL26_ProbeLeverF / R had no box, so their removal changes nothing. No new box closes the R4 route or the service door.'}
json.dump(CD, open(j(W, 'data', 'collision-diff.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
okC = all(v == [] for v in OV.values()) and CB['counts']['total'] == 245
# ---------------------------------------------------------------- frames vs the study's B frames
md5 = lambda q: hashlib.md5(open(q, 'rb').read()).hexdigest(); FR = {}
for nm, kind, pv in (('reach', 'look', 'reachB'), ('lock', 'grey', 'lockB'), ('rel', 'grey', 'relB'), ('open', 'grey', 'openB')):
    q0, q1 = j(PRE, 'views', 'raw', 'M1_%s_%s_B.png' % (pv, kind)), j(W, 'views', 'raw', 'M1_%s_%s_cand.png' % (nm, kind))
    x0 = np.asarray(Image.open(q0).convert('RGB')).astype(int); x1 = np.asarray(Image.open(q1).convert('RGB')).astype(int); dd = np.abs(x0 - x1).max(2); ys, xs = np.nonzero(dd > 8)
    FR[nm] = {'study': 'preview-probe-latch/views/raw/M1_%s_%s_B.png' % (pv, kind), 'formal': 'views/raw/M1_%s_%s_cand.png' % (nm, kind), 'maxDiffPerChannel': np.abs(x0 - x1).reshape(-1, 3).max(0).tolist(),
              'pixelsOver8Percent': round(float((dd > 8).mean() * 100), 4), 'over8Box': [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if len(xs) else None, 'md5Study': md5(q0), 'md5Formal': md5(q1), 'pixelsIdentical': bool(np.abs(x0 - x1).max() == 0), 'fileIdentical': md5(q0) == md5(q1)}
okFr = all(v['pixelsOver8Percent'] < 0.5 for v in FR.values())
EXP = sorted(os.listdir(j(W, 'fbx'))); BL = sorted(os.listdir(j(W, 'blend')))
RES = {'study': st, 'studyOk': okSt, 'split': SP, 'fbx': FB, 'newParts': NP, 'fbxOk': bool(okF), 'exported': EXP, 'blend': BL, 'buildReport': BR, 'collision': CD, 'collisionOk': bool(okC), 'frameCompare': FR, 'framesOk': bool(okFr),
       'removedParts': {q: {'base': 'candidate-probe-service-b/fbx/%s.fbx' % q, 'sha256': sha(j(BASE, 'fbx', q + '.fbx')), 'triangles': SP['removedParts'][q]['triangles'], 'action': 'remove the asset'} for q in SP['removedParts']}}
RES['allPassed'] = bool(okSt and okF and okC and okFr and EXP == sorted(q + '.fbx' for q in PARTS) and BL == ['TL26_probe_latch_b.blend'])
json.dump(RES, open(j(W, 'data', 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
print('LTB_CHECK', RES['allPassed'], 'study', okSt, st['differingKeys'], 'fbx', okF, 'coll', okC, 'frames', okFr, EXP, BL)
for q in RV: print(q, json.dumps({k: v for k, v in FB[q].items() if k != 'metaEqual'}))
for q in HOOKS: print(q, json.dumps({k: v for k, v in NP[q].items() if k != 'metaEqualToHeadBase'}), 'meta', all(NP[q]['metaEqualToHeadBase'].values()))
print('hooks', NP['aftIsForeMirrored'], 'coll', json.dumps(OV)); print('frames', json.dumps(FR))
