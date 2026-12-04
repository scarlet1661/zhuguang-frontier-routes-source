# TL26 helm door B, formal (Claude): checks of the reissued SM_TL26_Interior_Crew and SM_TL26_DoorHelm and the new SM_TL26_DoorHelmGlass.
#   study  formal vs study: the first faces are pieces_B point for point (names equal except the pane's part), the 20 hanger faces appended; the study's own checks (dh_check.py, run on
#          the formal pieces into data/check-study-rules.json) against the study's B results: slide first contacts, gaps (only the head channel and the rail closer, by the hangers),
#          width, routes, sight, no crossings, coplanar 0
#   mech   door_helm t1 = pure translation (0, -93, 0) for both moving parts, t0 identity
#   fbx    Interior_Crew against candidate-helm-side-locker-a (12f4ad30), DoorHelm against staging-p0 (whole part replaced): kept polygons by per-corner signature, meta, triangles, bounds;
#          DoorHelm and DoorHelmGlass polygons = their pieces faces one to one (order-free, UE = FBX * (1, -1, 1)); meta except the node name equal to Interior_Crew (DoorHelm) or to the
#          newest issued SM_TL26_Glass (candidate-b3-g2-glovebox-a, for DoorHelmGlass)
#   coll   dhf_collision.py: every fixed new face below the head covered, leaf at t1 inside bulkhead_helm, route margins >= min(old, 3), 6 boxes added, none removed
# Usage: python -B dhf_check.py <work dir> <study package dir> <base package dir> <staging-p0 dir>
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as K
W, STUDY, BASE, P0 = sys.argv[1:5]; j = os.path.join
IC, DH, DG = 'SM_TL26_Interior_Crew', 'SM_TL26_DoorHelm', 'SM_TL26_DoorHelmGlass'; MOVP = (DH, DG)
C1 = K.jl(j(STUDY, 'data', 'check.json'))['B']; CF = K.jl(j(W, 'data', 'check-study-rules.json'))['B']; SPL = K.jl(j(W, 'data', 'split.json')); PL = K.jl(j(W, 'data', 'placements.json'))
F = np.load(j(W, 'data', 'pieces.npz')); Bs = np.load(j(STUDY, 'data', 'pieces_B.npz')); NB = len(Bs['n']); part = F['part'].astype(str)
pane = Bs['piece'].astype(str) == 'dh_b_pane'; pB = Bs['part'].astype(str).copy(); pB[pane] = DG
st = {'studyFacesEqual': bool(np.array_equal(F['n'][:NB], Bs['n']) and np.array_equal(F['pts'][:int(Bs['n'].sum())], Bs['pts'])),
      'namesEqualExceptPanePart': bool(np.array_equal(part[:NB], pB) and all(np.array_equal(F[k][:NB], Bs[k]) for k in ('piece', 'zone', 'isNew'))),
      'appended': {'faces': int(len(F['n']) - NB), 'pieces': sorted(set(F['piece'].astype(str)[NB:].tolist())), 'parts': sorted(set(part[NB:].tolist()))}, 'paneFaces': int(pane.sum())}
okSt = st['studyFacesEqual'] and st['namesEqualExceptPanePart'] and st['appended'] == {'faces': 20, 'pieces': ['dh_b_hanger'], 'parts': [DH]} and st['paneFaces'] == 6
cmp = {}
for k in ('slideOpen', 'slideClose'): cmp[k] = {'study': [C1[k]['firstValue'], C1[k]['firstPairs']], 'formal': [CF[k]['firstValue'], CF[k]['firstPairs']], 'equal': C1[k]['firstValue'] == CF[k]['firstValue'] and C1[k]['firstPairs'] == CF[k]['firstPairs']}
for k in ('gapsClosed', 'gapsOpen'):
    cmp[k] = {'changed': {p: [C1[k][p], CF[k][p]] for p in C1[k] if C1[k][p] != CF[k][p]}, 'formal': CF[k]}
for k in ('widthClosed', 'widthOpen', 'routesClosed', 'routesOpen', 'sightClosed', 'staticFixedNewVsRest', 'leafClosedVsRest'): cmp[k] = {'equal': C1[k] == CF[k]}
cmp['mesh'] = {t: {'minCross2': v['minCross2'], 'coplanarMaxOverlapMm2': v['coplanar']['maxOverlapMm2']} for t, v in CF['mesh'].items()}
okSt &= (cmp['slideOpen']['equal'] and cmp['slideClose']['equal'] and all(cmp[k]['equal'] for k in ('widthClosed', 'widthOpen', 'routesClosed', 'routesOpen', 'sightClosed', 'staticFixedNewVsRest', 'leafClosedVsRest'))
         and set(cmp['gapsClosed']['changed']) == {'dh_head_channel', 'dh_track_rail'} and set(cmp['gapsOpen']['changed']) == {'dh_head_channel', 'dh_track_rail'}
         and min(CF['gapsClosed']['dh_head_channel'], CF['gapsClosed']['dh_track_rail'], CF['gapsOpen']['dh_head_channel'], CF['gapsOpen']['dh_track_rail']) >= 0.2 - 1e-9
         and not CF['staticFixedNewVsRest'] and not CF['leafClosedVsRest'] and all(v['coplanarMaxOverlapMm2'] == 0.0 and v['minCross2'] >= 1e-8 for v in cmp['mesh'].values()))
M = PL['mechanisms'][0]; T0 = {p: np.array(v) for p, v in M['states']['t0'].items()}; T1 = {p: np.array(v) for p, v in M['states']['t1'].items()}
mech = {'id': M['id'], 'parts': sorted(M['parts']), 't0Identity': all(np.allclose(v, np.eye(4)) for v in T0.values()), 't1': {p: v[:3, 3].tolist() for p, v in T1.items()},
        't1PureTranslation': all(np.allclose(v[:3, :3], np.eye(3)) for v in T1.values()), 'states': sorted(PL['states'])}
P0M = {m['id']: m for m in K.jl(j(P0, 'data', 'mechanisms.json'))['mechanisms']}['door_helm']
okM = (mech['id'] == 'door_helm' and mech['parts'] == sorted(MOVP) and mech['t0Identity'] and mech['t1PureTranslation'] and all(np.allclose(t, P0M['slideUECm']) for t in mech['t1'].values())
       and np.allclose(np.array(P0M['partTransforms'][DH]['t1']), T1[DH]) and mech['states'] == ['door_closed', 'door_half', 'door_near', 'door_open'])
S = K.Pieces(j(W, 'data', 'pieces.npz'))
tri = int(sum(S.n[f] - 2 for f in np.flatnonzero(S.part == IC))); assert tri == SPL['interiorCrewTriangles']
dtri = int(sum(S.n[f] - 2 for f in np.flatnonzero(S.part == DH)))
FB, okF = K.fbx_checks(S, {IC: {'droppedPieces': SPL['droppedPieces'], 'droppedFaces': SPL['droppedFacesInteriorCrew'], 'newFaces': SPL['fixedNewFaces'], 'triangles': tri},
                           DH: {'droppedPieces': 'whole part', 'droppedFaces': 6, 'newFaces': int((S.part == DH).sum()), 'triangles': dtri}}, W, lambda p: BASE if p == IC else P0)
pc, mc, Vc = K.read_fbx(j(W, 'fbx', IC + '.fbx')); okP = True
GLREF = j(os.path.dirname(BASE), 'candidate-b3-g2-glovebox-a', 'fbx', 'SM_TL26_Glass.fbx'); pg, mg, Vg = K.read_fbx(GLREF)     # the newest issued glass part: meta reference for the pane
for PN in MOVP:
    pa, ma, Va = K.read_fbx(j(W, 'fbx', PN + '.fbx')); Mk = S.part == PN
    PF = [S.pts[S.off[f]:S.off[f + 1]] for f in np.flatnonzero(Mk)]; CFc = np.array([q.mean(0) for q in PF]); used = np.zeros(len(PF), bool); nmatch = 0; maxd = 0.0
    for p in pa:
        q = p[:, :3] * [1, -1, 1]; c = q.mean(0)
        for i in np.flatnonzero(~used & (np.linalg.norm(CFc - c, axis=1) < 1e-3)):
            if len(PF[i]) != len(q): continue
            d = max(np.linalg.norm(PF[i][:, None, :] - q[None, :, :], axis=2).min(1).max(), np.linalg.norm(q[:, None, :] - PF[i][None, :, :], axis=2).min(1).max())
            if d < 1e-3: used[i] = True; nmatch += 1; maxd = max(maxd, float(d)); break
    Q = S.pts[np.repeat(Mk, S.n)]; ue = Va * [1, -1, 1]; dev = float(max(np.abs(ue.min(0) - Q.min(0)).max(), np.abs(ue.max(0) - Q.max(0)).max()))
    ref = mg if PN == DG else mc; metaEq = {k: ma[k] == ref[k] for k in ma if k != 'modelName'}
    rec = {'polygonsEqualToPieces': nmatch, 'piecesFaces': int(Mk.sum()), 'matchToleranceCm': 1e-3, 'maxCornerDevCm': round(maxd, 6), 'boundsDeviationCm': round(dev, 5), 'node': ma['modelName'].split(b'\x00')[0].decode(),
           'slot': ma['materialName'].split(b'\x00')[0].decode(), 'metaReference': 'candidate-b3-g2-glovebox-a/fbx/SM_TL26_Glass.fbx' if PN == DG else 'the formal SM_TL26_Interior_Crew.fbx', 'metaEqualExceptNode': metaEq, 'uvLayers': ma['uvLayers'], 'triangles': int(sum(len(p) - 2 for p in pa))}
    if PN == DG: FB[PN] = {'base': 'new part', 'candidate': {'sha256': K.sha(j(W, 'fbx', PN + '.fbx')), 'polygons': len(pa), 'triangles': rec['triangles']}}
    FB[PN].update(piecesMatch=rec)
    okP &= (nmatch == len(pa) == int(Mk.sum()) and rec['triangles'] == SPL['moving'][PN]['triangles'] and dev < 0.01 and all(metaEq.values()) and rec['node'] == PN
            and rec['slot'] == ('M_Glass_TwoSided' if PN == DG else 'MI_TL26_Surface'))
EXP = sorted(os.listdir(j(W, 'fbx'))); CD = K.jl(j(W, 'data', 'collision-diff.json')); RM = CD['routeMarginCm']
okR = all(RM['new'][k] >= min(RM['old'][k], 3.0) - 1e-6 for k in RM['old'])
okC = (not CD['coverage']['uncoveredFixed'] and not CD['coverage']['leafAndPaneAtT1OutsideBulkheadBoxes'] and okR and len(CD['added']) == 6 and not CD['addedMoving'] and not CD['removed'] and not CD['overlapsWithOtherBoxes'])
RES = {'study': {'formalVsStudy': st, 'studyRulesOnFormal': cmp}, 'studyOk': bool(okSt), 'mechanism': mech, 'mechanismOk': bool(okM), 'fbx': FB, 'fbxOk': bool(okF and okP), 'exported': EXP,
       'collision': {'added': [b['name'] for b in CD['added']], 'removed': CD['removed'], 'counts': CD['counts'], 'baseCounts': CD['baseCounts'], 'coverage': CD['coverage'], 'routeMarginCm': {'new': RM['new'], 'old': RM['old']},
                     'perNewBox': RM['perNewBox'], 'noBox': CD['noBox'], 'overlapsWithOtherBoxes': CD['overlapsWithOtherBoxes']}, 'collisionOk': bool(okC)}
RES['allPassed'] = RES['studyOk'] and RES['mechanismOk'] and RES['fbxOk'] and RES['collisionOk'] and EXP == sorted(p + '.fbx' for p in (IC, DH, DG))
json.dump(RES, open(j(W, 'data', 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
print('ALL', RES['allPassed'], 'study', okSt, 'mech', okM, 'fbx', okF, okP, 'coll', okC); print(json.dumps(st)); print(json.dumps({k: v for k, v in cmp.items() if k in ('slideOpen', 'slideClose', 'gapsClosed', 'gapsOpen')}, default=str)); print(json.dumps(mech))
print(json.dumps({k: {a: b for a, b in v.items() if a not in ('metaEqual',)} for k, v in FB.items()}, default=str)); print(RES['collision']['routeMarginCm'])
