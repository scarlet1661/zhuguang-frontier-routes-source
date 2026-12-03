# TL26 helm jump seat B, formal (Claude): checks of the reissued SM_TL26_Interior_Crew and the new SM_TL26_JumpSeatPan.
#   study  the formal pieces are the chosen study B: down = pieces_Bd, stowed (t1 of data/placements.json applied to the pan) = pieces_Bu, point for point; only the part label
#          of the 270 moving faces changes; the study checks of Bd / Bu (static, internal, routes, footprint, helm seat 0-80 deg, sight, mesh) and the fold sweep carry over
#   fbx    Interior_Crew against candidate-rest-wash-cell-b (5cfc4996): kept polygons equal by per-corner signature, dropped / added counts, meta, bounds;
#          JumpSeatPan (new part): its polygons are the pan faces (order-free point sets, UE = FBX * (1, -1, 1)), triangles, bounds, meta equal to Interior_Crew except the node name
#   mech   t1 a proper rotation (+90 deg about +x) that keeps the hinge axis in place
#   coll   per-element proposal (jsf_collision.py): every new face covered down and stowed, route margins no worse than min(old, 3) in both states, 8 fixed + 4 moving boxes added,
#          helm_jump_seat / helm_jump_back removed
# Usage: python -B jsf_check.py <work dir> <study package dir> <base package dir>
import sys, os, json, hashlib, collections
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as K
W, STUDY, BASE = sys.argv[1:4]; j = os.path.join; PN = 'SM_TL26_JumpSeatPan'; IC = 'SM_TL26_Interior_Crew'
LAY = K.jl(j(STUDY, 'data', 'layout.json')); C1 = K.jl(j(STUDY, 'data', 'check.json')); SP = K.jl(j(W, 'data', 'split.json')); PL = K.jl(j(W, 'data', 'placements.json'))
F = np.load(j(W, 'data', 'pieces.npz')); FU = np.load(j(W, 'data', 'pieces_stowed.npz')); Bd = np.load(j(STUDY, 'data', 'pieces_Bd.npz')); Bu = np.load(j(STUDY, 'data', 'pieces_Bu.npz'))
part = F['part'].astype(str); MOV = part == PN
st = {'downEqualsBd': bool(np.array_equal(F['pts'], Bd['pts'])), 'stowedEqualsBu': bool(np.allclose(FU['pts'], Bu['pts'], atol=1e-9, rtol=0)),
      'stowedMaxDevCm': float(np.abs(FU['pts'] - Bu['pts']).max()),
      'namesEqual': bool(all(np.array_equal(F[k], Bd[k]) for k in ('n', 'piece', 'zone', 'isNew'))), 'onlyMovingRelabelled': bool(np.array_equal(part[~MOV], Bd['part'].astype(str)[~MOV]) and (Bd['part'].astype(str)[MOV] == IC).all()),
      'movingFaces': int(MOV.sum())}
okS = all(v for k, v in st.items() if isinstance(v, bool)) and st['movingFaces'] == 270 and C1['Bd']['ok'] and C1['Bu']['ok'] and C1['Bd']['routesOk'] and C1['Bu']['routesOk'] and C1['foldB']['ok']
T1 = np.array(PL['mechanisms'][0]['states']['t1']); R = T1[:3, :3]; piv = np.array(PL['mechanisms'][0]['axisPointUECm'])
mech = {'orthonormal': bool(np.allclose(R @ R.T, np.eye(3))), 'det': float(np.linalg.det(R)), 'axisFixed': bool(np.allclose(R @ piv + T1[:3, 3], piv)), 'axisIsX': bool(np.allclose(R @ [1, 0, 0], [1, 0, 0])),
        'frontUp': bool(np.allclose(R @ [0, 1, 0], [0, 0, 1])), 'rangeDeg': PL['mechanisms'][0]['rangeDeg']}
okM = mech['orthonormal'] and abs(mech['det'] - 1) < 1e-12 and mech['axisFixed'] and mech['axisIsX'] and mech['frontUp']
S = K.Pieces(j(W, 'data', 'pieces.npz'))
tri = int(sum(S.n[f] - 2 for f in np.flatnonzero(S.part == IC)))
FB, okF = K.fbx_checks(S, {IC: {'droppedPieces': LAY['dropped']['pieces'], 'droppedFaces': LAY['dropped']['faces'], 'newFaces': SP['fixedNewFaces'], 'triangles': tri}}, W, lambda p: BASE)
pa, ma, Va = K.read_fbx(j(W, 'fbx', PN + '.fbx')); pc, mc, Vc = K.read_fbx(j(W, 'fbx', IC + '.fbx'))
PF = [S.pts[S.off[f]:S.off[f + 1]] for f in np.flatnonzero(MOV)]; CF = np.array([q.mean(0) for q in PF]); used = np.zeros(len(PF), bool); nmatch = 0; maxd = 0.0
for p in pa:                                                         # one-to-one match within 1e-3 cm (the FBX holds float32-rounded positions), order-free per polygon
    q = p[:, :3] * [1, -1, 1]; c = q.mean(0)
    for i in np.flatnonzero(~used & (np.linalg.norm(CF - c, axis=1) < 1e-3)):
        if len(PF[i]) != len(q): continue
        d = max(np.linalg.norm(PF[i][:, None, :] - q[None, :, :], axis=2).min(1).max(), np.linalg.norm(q[:, None, :] - PF[i][None, :, :], axis=2).min(1).max())
        if d < 1e-3: used[i] = True; nmatch += 1; maxd = max(maxd, float(d)); break
kf = collections.Counter({'m': nmatch}); kp = collections.Counter({'m': len(PF)})
Q = S.pts[np.repeat(MOV, S.n)]; ue = Va * [1, -1, 1]; dev = float(max(np.abs(ue.min(0) - Q.min(0)).max(), np.abs(ue.max(0) - Q.max(0)).max()))
metaEq = {k: ma[k] == mc[k] for k in ma if k != 'modelName'}
FB[PN] = {'base': 'new part', 'candidate': {'sha256': K.sha(j(W, 'fbx', PN + '.fbx')), 'polygons': len(pa), 'triangles': int(sum(len(p) - 2 for p in pa))},
          'polygonsEqualToPieces': int(sum((kf & kp).values())), 'matchToleranceCm': 1e-3, 'maxCornerDevCm': round(maxd, 6), 'piecesFaces': int(MOV.sum()), 'boundsDeviationCm': round(dev, 5), 'node': ma['modelName'].split(b'\x00')[0].decode(),
          'metaEqualToInteriorCrewExceptNode': metaEq, 'slot': ma['materialName'].split(b'\x00')[0].decode(), 'uvLayers': ma['uvLayers']}
okP = FB[PN]['polygonsEqualToPieces'] == len(pa) == int(MOV.sum()) and FB[PN]['candidate']['triangles'] == SP['movingTriangles'] and dev < 0.01 and all(metaEq.values()) and FB[PN]['node'] == PN
EXP = sorted(os.listdir(j(W, 'fbx'))); CD = K.jl(j(W, 'data', 'collision-diff.json')); RM = CD['routeMarginCm']
okR = all(RM[s][k] >= min(RM['old'][k], 3.0) - 1e-6 for s in ('down', 'stowed') for k in RM['old'])
okC = not CD['coverage']['uncoveredDown'] and not CD['coverage']['uncoveredStowed'] and okR and len(CD['added']) == 8 and len(CD['addedMoving']) == 4 and [b['name'] for b in CD['removed']] == ['helm_jump_seat', 'helm_jump_back']
RES = {'study': {'formalVsStudy': st, 'Bd': C1['Bd'], 'Bu': C1['Bu'], 'foldB': C1['foldB']}, 'studyOk': bool(okS), 'now': C1['now'], 'mechanism': mech, 'mechanismOk': bool(okM),
       'fbx': FB, 'fbxOk': bool(okF and okP), 'exported': EXP,
       'collision': {'added': len(CD['added']), 'addedMoving': len(CD['addedMoving']), 'removed': [b['name'] for b in CD['removed']], 'counts': CD['counts'], 'uncoveredDown': CD['coverage']['uncoveredDown'], 'uncoveredStowed': CD['coverage']['uncoveredStowed'],
                     'routeMarginCm': {'down': RM['down'], 'stowed': RM['stowed'], 'old': RM['old']}, 'minPerNewBoxDownCm': min(RM['perNewBoxDown'].values()), 'minPerNewBoxStowedCm': min(RM['perNewBoxStowed'].values()), 'overlapsWithOtherBoxes': CD['overlapsWithOtherBoxes']},
       'collisionOk': bool(okC)}
RES['allPassed'] = RES['studyOk'] and RES['mechanismOk'] and RES['fbxOk'] and RES['collisionOk'] and EXP == [IC + '.fbx', PN + '.fbx']
json.dump(RES, open(j(W, 'data', 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
print('ALL', RES['allPassed'], 'study', okS, 'mech', okM, 'fbx', okF, okP, 'coll', okC); print(json.dumps(st)); print(json.dumps(mech))
print(json.dumps({k: {a: b for a, b in v.items() if a not in ('metaEqual', 'metaEqualToInteriorCrewExceptNode')} for k, v in FB.items()}, default=str)); print(RES['collision'])
