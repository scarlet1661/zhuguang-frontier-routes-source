# TL26 duty observation-window lining B, formal (Claude): checks of the formal step.
#   study  the formal pieces equal pieces_OWB of preview-duty-window-lining (names, zones, isNew, points); the study checks of OWB (static, internal, console, opening, sight, routes, mesh) carry over
#   fbx    the reissued SM_TL26_Interior_Crew against candidate-duty-seat-b by per-corner signature (all base polygons kept, added count, meta, bounds, triangles)
#   coll   owf_collision.py: every new face covered (new boxes + crew_wall_starboard), route rule, nothing removed, every base box unchanged and in order
# Usage: python -B owf_check.py <work dir> <preview-duty-window-lining dir> <candidate-duty-seat-b dir>
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as K
W, STUDY, BASE = sys.argv[1:4]; j = os.path.join
KEYS = ('n', 'pts', 'part', 'piece', 'zone', 'isNew')
def NL(p): Z = np.load(p); return {k: Z[k] for k in KEYS}
IC = 'SM_TL26_Interior_Crew'
C1 = K.jl(j(STUDY, 'data', 'check.json')); SP = K.jl(j(W, 'data', 'split.json')); F = NL(j(W, 'data', 'pieces.npz')); B = NL(j(STUDY, 'data', 'pieces_OWB.npz'))
isn = F['isNew'].astype(bool)
st = {'equalsOWB': bool(all(np.array_equal(F[k], B[k]) for k in KEYS)), 'newFaces': int(isn.sum()), 'newAllInInteriorCrew': bool((F['part'].astype(str)[isn] == IC).all())}
okS = st['equalsOWB'] and st['newAllInInteriorCrew'] and C1['OWB']['ok'] and C1['allPassed']
S = K.Pieces(j(W, 'data', 'pieces.npz'))
FB, okF = K.fbx_checks(S, {IC: {'droppedPieces': [], 'droppedFaces': 0, 'newFaces': SP['newFaces'], 'triangles': SP['interiorCrewTriangles']}}, W, lambda p: BASE)
okF = okF and FB[IC]['polygonsRemoved'] == 0
EXP = sorted(os.listdir(j(W, 'fbx'))); CD = K.jl(j(W, 'data', 'collision-diff.json')); CP = K.jl(j(W, 'data', 'collision-proposal.json')); RM = CD['routeMarginCm']
BC = K.jl(j(BASE, 'data', 'collision-proposal.json')); ADDN = {b['name'] for b in CD['added']}
othersEq = all(CP[c] == BC[c] for c in ('decks', 'bulkheads', 'hull', 'exterior', 'moving')) and [b for b in CP['furniture'] if b['name'] not in ADDN] == BC['furniture']
okC = all(not v for v in CD['coverage']['uncovered'].values()) and all(all(v.values()) for v in RM['ok'].values()) and CD['removed'] == [] and othersEq and CP['counts']['total'] == BC['counts']['total'] + len(ADDN)
RES = {'study': {'formalVsStudy': st, 'checks': {'OWB': C1['OWB'], 'now': C1['now']}}, 'studyOk': bool(okS), 'mechanism': {'note': 'no mechanism (fixed lining)'}, 'mechanismOk': True, 'fbx': FB, 'fbxOk': bool(okF), 'exported': EXP,
       'collision': {'added': [b['name'] for b in CD['added']], 'addedMoving': [], 'removed': [], 'counts': CD['counts'], 'baseCounts': CD['baseCounts'], 'noBox': CD['noBox'],
                     'otherBoxesUnchanged': bool(othersEq), 'uncovered': CD['coverage']['uncovered'], 'routeMarginCm': {k: v for k, v in RM.items() if k not in ('perNewBox', 'note')}, 'overlapsWithOtherBoxes': CD['overlapsWithOtherBoxes']},
       'collisionOk': bool(okC)}
RES['allPassed'] = RES['studyOk'] and RES['fbxOk'] and RES['collisionOk'] and EXP == [IC + '.fbx']
json.dump(RES, open(j(W, 'data', 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
print('ALL', RES['allPassed'], 'study', okS, 'fbx', okF, 'coll', okC); print(json.dumps(st))
print(json.dumps({k: {a: b for a, b in v.items() if a not in ('metaEqual',)} for k, v in FB.items()}, default=str)); print(json.dumps(RES['collision'], default=str)[:900])
