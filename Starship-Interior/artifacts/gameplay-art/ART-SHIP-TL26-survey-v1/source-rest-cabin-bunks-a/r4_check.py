# TL26 rest cabin bunks A, formal (Claude): checks of the reissued SM_TL26_Interior_Crew.
#   study  version A of the study (r3_check.py: static, internal joints, R3, sit-up / headroom, treads, grab, mesh) on these very pieces (SHA256 equal to preview pieces_A)
#   fbx    the reissued FBX against candidate-b6-r1-suit-drape (45b3c05f): kept polygons equal by per-corner signature, dropped / added counts, meta, bounds; only this part exported
#   coll   the per-element collision proposal (r4_collision.py): every new face covered except the listed soft / wall pieces, R3 margin of every box >= 3, 15 boxes
# Usage: python r4_check.py <work dir (data/pieces.npz, fbx/, data/collision-diff.json)> <study package dir> <base package dir>
import sys, os, json, hashlib
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as K
W, STUDY, BASE = sys.argv[1:4]; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); j = os.path.join
assert sha(j(W, 'data', 'pieces.npz')) == sha(j(STUDY, 'data', 'pieces_A.npz')), 'pieces differ from the chosen study A'
LAY = K.jl(j(STUDY, 'data', 'layout.json')); C1 = K.jl(j(STUDY, 'data', 'check.json')); S = K.Pieces(j(W, 'data', 'pieces.npz'))
tri = int(sum(S.n[f] - 2 for f in np.flatnonzero(S.part == 'SM_TL26_Interior_Crew')))
FB, okF = K.fbx_checks(S, {'SM_TL26_Interior_Crew': {'droppedPieces': LAY['dropped']['pieces'], 'droppedFaces': LAY['dropped']['faces'], 'newFaces': LAY['A']['newFaces'], 'triangles': tri}}, W, lambda part: BASE)
EXP = sorted(os.listdir(j(W, 'fbx'))); CD = K.jl(j(W, 'data', 'collision-diff.json'))
okC = not CD['coverage']['uncoveredOutsideExempt'] and min(CD['r3MarginCm']['new'].values()) >= 3 and len(CD['added']) == 15 and len(CD['removed']) == 2
R = {'study': C1['A'], 'studyOk': bool(C1['A']['ok']), 'now': C1['now'], 'fbx': FB, 'fbxOk': bool(okF), 'exported': EXP,
     'collision': {'added': len(CD['added']), 'removed': [b['name'] for b in CD['removed']], 'counts': CD['counts'], 'uncovered': CD['coverage']['uncoveredOutsideExempt'], 'noBox': CD['noBox'], 'r3MinMarginCm': min(CD['r3MarginCm']['new'].values()), 'underGapMaxCm': max(CD['underGapCm'].values())}, 'collisionOk': bool(okC)}
R['allPassed'] = R['studyOk'] and R['fbxOk'] and R['collisionOk'] and EXP == ['SM_TL26_Interior_Crew.fbx']
json.dump(R, open(j(W, 'data', 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
print('ALL', R['allPassed'], R['studyOk'], R['fbxOk'], R['collisionOk']); print(json.dumps(FB, default=str)[:1500]); print(R['collision'])
