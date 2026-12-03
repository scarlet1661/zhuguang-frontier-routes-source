# TL26 duty console B (side frame), formal (Claude): checks of the formal step.
#   study  the formal pieces equal pieces_DTB of preview-duty-console (names, zones, isNew, points); the study checks of DTB (static, internal, routes, sight, screen kept, knee, mesh) carry
#          over; the new faces are far from the earlier formal changes (wardrobe B, record desk A, lab stool A)
#   fbx    the reissued SM_TL26_Interior_Crew against candidate-wardrobe-b by per-corner signature (kept equal, dropped / added counts, meta, bounds, triangles)
#   coll   df_collision.py: every new face covered, route rule, the old box removed, unchanged boxes for the screen and the seat
# Usage: python -B df_check.py <work dir> <preview-duty-console dir> <candidate-wardrobe-b dir> <scratch dir with wWF / wDF / wSF>
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as K
W, STUDY, BASE, SCR = sys.argv[1:5]; j = os.path.join
KEYS = ('n', 'pts', 'part', 'piece', 'zone', 'isNew')
def NL(p): Z = np.load(p); return {k: Z[k] for k in KEYS}
IC = 'SM_TL26_Interior_Crew'
C1 = K.jl(j(STUDY, 'data', 'check.json')); SP = K.jl(j(W, 'data', 'split.json')); F = NL(j(W, 'data', 'pieces.npz')); B = NL(j(STUDY, 'data', 'pieces_DTB.npz'))
isn = F['isNew'].astype(bool); n = F['n']
st = {'equalsDTB': bool(all(np.array_equal(F[k], B[k]) for k in KEYS)), 'newFaces': int(isn.sum()), 'newAllInInteriorCrew': bool((F['part'].astype(str)[isn] == IC).all())}
def box(Q): return Q.min(0), Q.max(0)
def gap(a, b): return float(np.linalg.norm(np.maximum(0, np.maximum(a[0] - b[1], b[0] - a[1]))))
nb = box(F['pts'][np.repeat(isn, n)]); EARLIER = {}
for nm, d in (('wardrobe-b', 'wWF'), ('lab-desk-a', 'wDF'), ('lab-stool-a', 'wSF')):
    E = NL(j(SCR, d, 'data', 'pieces.npz')); en = E['isNew'].astype(bool); EARLIER[nm] = round(gap(nb, box(E['pts'][np.repeat(en, E['n'])])), 1)
st['gapToEarlierFormalChangesCm'] = EARLIER
STUDYCHK = {'DTB': C1['DTB'], 'now': C1['now']}
okS = st['equalsDTB'] and st['newAllInInteriorCrew'] and all(v > 100 for v in EARLIER.values()) and C1['DTB']['ok'] and C1['DTB']['routesOk'] and C1['allPassed']
S = K.Pieces(j(W, 'data', 'pieces.npz'))
FB, okF = K.fbx_checks(S, {IC: {'droppedPieces': SP['droppedPieces'], 'droppedFaces': SP['droppedFaces'], 'newFaces': SP['newFaces'], 'triangles': SP['interiorCrewTriangles']}}, W, lambda p: BASE)
EXP = sorted(os.listdir(j(W, 'fbx'))); CD = K.jl(j(W, 'data', 'collision-diff.json')); CP = K.jl(j(W, 'data', 'collision-proposal.json')); RM = CD['routeMarginCm']
BC = K.jl(j(os.path.dirname(BASE), 'candidate-lab-stool-a', 'data', 'collision-proposal.json'))
keepEq = {nm: [b for b in CP['furniture'] if b['name'] == nm] == [b for b in BC['furniture'] if b['name'] == nm] for nm in ('duty_screen', 'duty_seat', 'duty_seat_back')}
othersEq = all(CP[c] == BC[c] for c in ('decks', 'bulkheads', 'hull', 'exterior', 'moving')) and [b for b in CP['furniture'] if not b['name'].startswith('duty_')] == [b for b in BC['furniture'] if not b['name'].startswith('duty_')]
okC = all(not v for v in CD['coverage']['uncovered'].values()) and all(all(v.values()) for v in RM['ok'].values()) and [b['name'] for b in CD['removed']] == ['duty_console'] and all(keepEq.values()) and othersEq
RES = {'study': {'formalVsStudy': st, 'checks': STUDYCHK}, 'studyOk': bool(okS), 'mechanism': {'note': 'no mechanism (fixed furniture)'}, 'mechanismOk': True, 'fbx': FB, 'fbxOk': bool(okF), 'exported': EXP,
       'collision': {'added': [b['name'] for b in CD['added']], 'addedMoving': [], 'removed': [b['name'] for b in CD['removed']], 'counts': CD['counts'], 'baseCounts': CD['baseCounts'], 'unchangedKept': keepEq,
                     'otherBoxesUnchanged': bool(othersEq), 'uncovered': CD['coverage']['uncovered'], 'noBox': [], 'routeMarginCm': {k: v for k, v in RM.items() if k not in ('perNewBox', 'note')}, 'overlapsWithOtherBoxes': CD['overlapsWithOtherBoxes']},
       'collisionOk': bool(okC)}
RES['allPassed'] = RES['studyOk'] and RES['fbxOk'] and RES['collisionOk'] and EXP == [IC + '.fbx']
json.dump(RES, open(j(W, 'data', 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
print('ALL', RES['allPassed'], 'study', okS, 'fbx', okF, 'coll', okC); print(json.dumps(st))
print(json.dumps({k: {a: b for a, b in v.items() if a not in ('metaEqual',)} for k, v in FB.items()}, default=str)); print(json.dumps(RES['collision'], default=str)[:1200])
