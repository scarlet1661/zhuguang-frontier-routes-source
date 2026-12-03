# TL26 helm side locker A, formal (Claude): checks of the reissued SM_TL26_Interior_Crew and the new moving parts SM_TL26_HelmLockerDoor / _HelmLockerSled / _HelmLockerRailMid.
#   study  the formal pieces are the chosen study A: closed = pieces_A, half (door 95, sled 12.5) = pieces_A_open, point for point; only the part label of the 140 moving faces differs
#          from nothing (the study already labelled them); the study checks of A (door sweep to its stop at 95.0 deg, sled sweep to its stop at 25.05 cm, closed moving parts clear,
#          coplanar 0, routes, seat-mount contacts) carry over
#   fbx    Interior_Crew against candidate-duty-window-lining-b (79c8b3e2): kept polygons equal by per-corner signature, dropped / added counts, meta, bounds;
#          each moving part (new): its polygons are its faces (order-free point sets, UE = FBX * (1, -1, 1)), triangles, bounds, meta equal to Interior_Crew except the node name
#   mech   door t1 a proper rotation of -95 deg about +z that keeps the hinge axis in place; sled t1 = +y 25, middle rails +y 12.5, both pure translations
#   coll   per-element proposal (hlf_collision.py): every new face and every kept locker face covered closed and open, route margins no worse than min(old, 3) in both states,
#          17 fixed + 10 moving boxes added, helm_side_locker removed
# Usage: python -B hlf_check.py <work dir> <study package dir> <base package dir>
import sys, os, json, collections
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as K
W, STUDY, BASE = sys.argv[1:4]; j = os.path.join
IC, DP, SP, MP = 'SM_TL26_Interior_Crew', 'SM_TL26_HelmLockerDoor', 'SM_TL26_HelmLockerSled', 'SM_TL26_HelmLockerRailMid'; MOVP = (DP, SP, MP)
C1 = K.jl(j(STUDY, 'data', 'check.json')); SPL = K.jl(j(W, 'data', 'split.json')); PL = K.jl(j(W, 'data', 'placements.json'))
F = np.load(j(W, 'data', 'pieces.npz')); FH = np.load(j(W, 'data', 'pieces_half.npz')); A = np.load(j(STUDY, 'data', 'pieces_A.npz')); AH = np.load(j(STUDY, 'data', 'pieces_A_open.npz'))
part = F['part'].astype(str); MOV = np.isin(part, MOVP)
st = {'closedEqualsA': bool(np.array_equal(F['pts'], A['pts'])), 'halfEqualsAOpen': bool(np.allclose(FH['pts'], AH['pts'], atol=1e-9, rtol=0)), 'halfMaxDevCm': float(np.abs(FH['pts'] - AH['pts']).max()),
      'namesEqual': bool(all(np.array_equal(F[k], A[k]) for k in ('n', 'part', 'piece', 'zone', 'isNew'))), 'movingFaces': int(MOV.sum())}
CA = C1['A']
studyA = {'doorSweepFirstDeg': CA['doorSweep']['firstValue'], 'doorSweepFirstPairs': CA['doorSweep']['firstPairs'], 'doorSweepAtStart': CA['doorSweep']['atStart'], 'doorNoStopClearTo180': CA['doorSweepNoStop']['clearToEnd'],
          'sledSweepFirstCm': CA['sledSweep']['firstValue'], 'sledSweepFirstPairs': CA['sledSweep']['firstPairs'], 'sledSweepAtStart': CA['sledSweep']['atStart'],
          'movingClosedVsRest': CA['movingClosedVsRest'], 'clearanceFullOpen': {k: v for k, v in CA['clearanceFullOpen'].items() if not isinstance(v, list)},
          'mesh': {k: {'minCross2': v['minCross2'], 'coplanarMaxOverlapMm2': v['coplanar']['maxOverlapMm2']} for k, v in CA['mesh'].items()}, 'routesClosed': CA['routesClosed'], 'routesFullOpen': CA['routesFullOpen'],
          'seatContacts': CA['seatContacts'], 'seatContactsNow': C1['seatContacts']['now']}
okS = (st['closedEqualsA'] and st['halfEqualsAOpen'] and st['namesEqual'] and st['movingFaces'] == 140
       and abs(studyA['doorSweepFirstDeg'] - 95.0) < 1e-9 and list(studyA['doorSweepFirstPairs']) == ['SM_TL26_HelmLockerDoor/hl_a_door_stop_tab | SM_TL26_Interior_Crew/hl_front_frame'] and not studyA['doorSweepAtStart']
       and abs(studyA['sledSweepFirstCm'] - 25.05) < 1e-9 and list(studyA['sledSweepFirstPairs']) == ['SM_TL26_HelmLockerSled/hl_a_sled_stop_tab | SM_TL26_Interior_Crew/hl_a_sled_stop_block'] and not studyA['sledSweepAtStart']
       and not studyA['movingClosedVsRest'] and all(v['coplanarMaxOverlapMm2'] <= 1.0 and v['minCross2'] >= 1e-8 for v in studyA['mesh'].values())
       and all(studyA['routesFullOpen'][r]['marginCm'] >= min(C1['routes']['now_locker'][r]['marginCm'], 3.0) for r in studyA['routesFullOpen']))
MD = {m['id']: m for m in PL['mechanisms']}
T = np.array(MD['helm_locker_door']['states']['t1']); R = T[:3, :3]; piv = np.array(MD['helm_locker_door']['axisPointUECm']); ang = float(np.degrees(np.arctan2(R[1, 0], R[0, 0])))
TS = np.array(MD['helm_locker_sled']['states']['t1'][SP]); TM = np.array(MD['helm_locker_sled']['states']['t1'][MP])
mech = {'door': {'orthonormal': bool(np.allclose(R @ R.T, np.eye(3), atol=1e-6)), 'det': float(np.linalg.det(R)), 'axisFixed': bool(np.allclose(R @ piv + T[:3, 3], piv, atol=1e-4)), 'axisIsZ': bool(np.allclose(R @ [0, 0, 1], [0, 0, 1])),
                 'angleDeg': round(ang, 6), 'rangeDeg': MD['helm_locker_door']['rangeDeg']},
        'sled': {'sledT1': TS[:3, 3].tolist(), 'midT1': TM[:3, 3].tolist(), 'pureTranslation': bool(np.allclose(TS[:3, :3], np.eye(3)) and np.allclose(TM[:3, :3], np.eye(3))), 'rangeCm': MD['helm_locker_sled']['rangeCm'],
                 'requires': MD['helm_locker_sled']['requires']},
        'states': sorted(PL['states'])}
okM = (mech['door']['orthonormal'] and abs(mech['door']['det'] - 1) < 1e-6 and mech['door']['axisFixed'] and mech['door']['axisIsZ'] and abs(ang + 95.0) < 1e-4
       and mech['sled']['pureTranslation'] and np.allclose(TS[:3, 3], [0, 25, 0]) and np.allclose(TM[:3, 3], [0, 12.5, 0]) and mech['states'] == ['locker_closed', 'locker_door_open', 'locker_open', 'locker_sled_half'])
S = K.Pieces(j(W, 'data', 'pieces.npz'))
tri = int(sum(S.n[f] - 2 for f in np.flatnonzero(S.part == IC))); assert tri == SPL['interiorCrewTriangles']
FB, okF = K.fbx_checks(S, {IC: {'droppedPieces': SPL['droppedPieces'], 'droppedFaces': SPL['droppedFaces'], 'newFaces': SPL['fixedNewFaces'], 'triangles': tri}}, W, lambda p: BASE)
pc, mc, Vc = K.read_fbx(j(W, 'fbx', IC + '.fbx')); okP = True
for PN in MOVP:
    pa, ma, Va = K.read_fbx(j(W, 'fbx', PN + '.fbx')); M = part == PN
    PF = [S.pts[S.off[f]:S.off[f + 1]] for f in np.flatnonzero(M)]; CF = np.array([q.mean(0) for q in PF]); used = np.zeros(len(PF), bool); nmatch = 0; maxd = 0.0
    for p in pa:                                                     # one-to-one match within 1e-3 cm (the FBX holds float32-rounded positions), order-free per polygon
        q = p[:, :3] * [1, -1, 1]; c = q.mean(0)
        for i in np.flatnonzero(~used & (np.linalg.norm(CF - c, axis=1) < 1e-3)):
            if len(PF[i]) != len(q): continue
            d = max(np.linalg.norm(PF[i][:, None, :] - q[None, :, :], axis=2).min(1).max(), np.linalg.norm(q[:, None, :] - PF[i][None, :, :], axis=2).min(1).max())
            if d < 1e-3: used[i] = True; nmatch += 1; maxd = max(maxd, float(d)); break
    Q = S.pts[np.repeat(M, S.n)]; ue = Va * [1, -1, 1]; dev = float(max(np.abs(ue.min(0) - Q.min(0)).max(), np.abs(ue.max(0) - Q.max(0)).max()))
    metaEq = {k: ma[k] == mc[k] for k in ma if k != 'modelName'}
    FB[PN] = {'base': 'new part', 'candidate': {'sha256': K.sha(j(W, 'fbx', PN + '.fbx')), 'polygons': len(pa), 'triangles': int(sum(len(p) - 2 for p in pa))},
              'polygonsEqualToPieces': nmatch, 'matchToleranceCm': 1e-3, 'maxCornerDevCm': round(maxd, 6), 'piecesFaces': int(M.sum()), 'boundsDeviationCm': round(dev, 5), 'node': ma['modelName'].split(b'\x00')[0].decode(),
              'metaEqualToInteriorCrewExceptNode': metaEq, 'slot': ma['materialName'].split(b'\x00')[0].decode(), 'uvLayers': ma['uvLayers']}
    okP &= (nmatch == len(pa) == int(M.sum()) and FB[PN]['candidate']['triangles'] == SPL['moving'][PN]['triangles'] and dev < 0.01 and all(metaEq.values()) and FB[PN]['node'] == PN)
EXP = sorted(os.listdir(j(W, 'fbx'))); CD = K.jl(j(W, 'data', 'collision-diff.json')); RM = CD['routeMarginCm']
okR = all(RM[s][k] >= min(RM['old'][k], 3.0) - 1e-6 for s in ('closed', 'open') for k in RM['old'])
okC = (not CD['coverage']['uncoveredClosed'] and not CD['coverage']['uncoveredOpen'] and okR and len(CD['added']) == 17 and len(CD['addedMoving']) == 10 and [b['name'] for b in CD['removed']] == ['helm_side_locker']
       and CD['placementRoundingMaxDevCm'] < 1e-3)
RES = {'study': {'formalVsStudy': st, 'A': studyA, 'reach': C1['reach']}, 'studyOk': bool(okS), 'mechanism': mech, 'mechanismOk': bool(okM),
       'fbx': FB, 'fbxOk': bool(okF and okP), 'exported': EXP,
       'collision': {'added': len(CD['added']), 'addedMoving': len(CD['addedMoving']), 'removed': [b['name'] for b in CD['removed']], 'counts': CD['counts'], 'uncoveredClosed': CD['coverage']['uncoveredClosed'], 'uncoveredOpen': CD['coverage']['uncoveredOpen'],
                     'routeMarginCm': {'closed': RM['closed'], 'open': RM['open'], 'old': RM['old']}, 'minPerNewBoxClosedCm': min(RM['perNewBoxClosed'].values()), 'minPerNewBoxOpenCm': min(RM['perNewBoxOpen'].values()),
                     'overlapsWithOtherBoxes': CD['overlapsWithOtherBoxes'], 'movingOverFixedOfThisLocker': CD['movingOverFixedOfThisLocker']},
       'collisionOk': bool(okC)}
RES['allPassed'] = RES['studyOk'] and RES['mechanismOk'] and RES['fbxOk'] and RES['collisionOk'] and EXP == sorted(p + '.fbx' for p in (IC,) + MOVP)
json.dump(RES, open(j(W, 'data', 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
print('ALL', RES['allPassed'], 'study', okS, 'mech', okM, 'fbx', okF, okP, 'coll', okC); print(json.dumps(st)); print(json.dumps(mech))
print(json.dumps({k: {a: b for a, b in v.items() if a not in ('metaEqual', 'metaEqualToInteriorCrewExceptNode')} for k, v in FB.items()}, default=str)); print(RES['collision']['routeMarginCm'])
