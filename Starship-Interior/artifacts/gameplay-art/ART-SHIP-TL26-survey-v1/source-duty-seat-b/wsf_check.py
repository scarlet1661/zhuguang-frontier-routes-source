# TL26 duty watch seat B (bent tube), formal (Claude): checks of the formal step.
#   study  the formal pieces equal pieces_WSB of preview-duty-seat (names, zones, isNew, points); the study checks of WSB (static, internal, envelope, routes, sight, knee, seat, mesh) carry over
#   fbx    the reissued SM_TL26_Interior_Crew against candidate-duty-console-b by per-corner signature (kept equal, dropped / added counts, meta, bounds, triangles)
#   coll   wsf_collision.py: every new face covered, route rule, the two old seat boxes removed, every other box unchanged
# Usage: python -B wsf_check.py <work dir> <preview-duty-seat dir> <candidate-duty-console-b dir>
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as K
W, STUDY, BASE = sys.argv[1:4]; j = os.path.join
KEYS = ('n', 'pts', 'part', 'piece', 'zone', 'isNew')
def NL(p): Z = np.load(p); return {k: Z[k] for k in KEYS}
IC = 'SM_TL26_Interior_Crew'
C1 = K.jl(j(STUDY, 'data', 'check.json')); SP = K.jl(j(W, 'data', 'split.json')); F = NL(j(W, 'data', 'pieces.npz')); B = NL(j(STUDY, 'data', 'pieces_WSB.npz'))
isn = F['isNew'].astype(bool)
st = {'equalsWSB': bool(all(np.array_equal(F[k], B[k]) for k in KEYS)), 'newFaces': int(isn.sum()), 'newAllInInteriorCrew': bool((F['part'].astype(str)[isn] == IC).all())}
okS = st['equalsWSB'] and st['newAllInInteriorCrew'] and C1['WSB']['ok'] and C1['WSB']['routesOk'] and C1['allPassed']
S = K.Pieces(j(W, 'data', 'pieces.npz'))
FB, okF = K.fbx_checks(S, {IC: {'droppedPieces': SP['droppedPieces'], 'droppedFaces': SP['droppedFaces'], 'newFaces': SP['newFaces'], 'triangles': SP['interiorCrewTriangles']}}, W, lambda p: BASE)
EXP = sorted(os.listdir(j(W, 'fbx'))); CD = K.jl(j(W, 'data', 'collision-diff.json')); CP = K.jl(j(W, 'data', 'collision-proposal.json')); RM = CD['routeMarginCm']
BC = K.jl(j(BASE, 'data', 'collision-proposal.json')); OLDN = ['duty_seat', 'duty_seat_back']
othersEq = all(CP[c] == BC[c] for c in ('decks', 'bulkheads', 'hull', 'exterior', 'moving')) and [b for b in CP['furniture'] if not b['name'].startswith('duty_seat')] == [b for b in BC['furniture'] if b['name'] not in OLDN]
okC = all(not v for v in CD['coverage']['uncovered'].values()) and all(all(v.values()) for v in RM['ok'].values()) and [b['name'] for b in CD['removed']] == OLDN and othersEq
RES = {'study': {'formalVsStudy': st, 'checks': {'WSB': C1['WSB'], 'now': C1['now']}}, 'studyOk': bool(okS), 'mechanism': {'note': 'no mechanism (fixed seat)'}, 'mechanismOk': True, 'fbx': FB, 'fbxOk': bool(okF), 'exported': EXP,
       'collision': {'added': [b['name'] for b in CD['added']], 'addedMoving': [], 'removed': [b['name'] for b in CD['removed']], 'counts': CD['counts'], 'baseCounts': CD['baseCounts'],
                     'otherBoxesUnchanged': bool(othersEq), 'uncovered': CD['coverage']['uncovered'], 'noBox': [], 'routeMarginCm': {k: v for k, v in RM.items() if k not in ('perNewBox', 'note')}, 'overlapsWithOtherBoxes': CD['overlapsWithOtherBoxes']},
       'collisionOk': bool(okC)}
RES['allPassed'] = RES['studyOk'] and RES['fbxOk'] and RES['collisionOk'] and EXP == [IC + '.fbx']
json.dump(RES, open(j(W, 'data', 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
print('ALL', RES['allPassed'], 'study', okS, 'fbx', okF, 'coll', okC); print(json.dumps(st))
print(json.dumps({k: {a: b for a, b in v.items() if a not in ('metaEqual',)} for k, v in FB.items()}, default=str)); print(json.dumps(RES['collision'], default=str)[:1200])
