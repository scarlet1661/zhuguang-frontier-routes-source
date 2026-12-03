# TL26 rest cabin wash cell B, formal (Claude): checks of the reissued SM_TL26_Interior_Crew.
#   study  version B of the study (wc_check.py: static, internal joints, routes, footprint, water path, sight, mesh) on these very pieces (SHA256 equal to preview pieces_B)
#   fbx    the reissued FBX against candidate-lobby-lockers-b (5063baba): kept polygons equal by per-corner signature, dropped / added counts, meta, bounds; only this part exported
#   coll   the per-element collision proposal (wcf_collision.py): every new face covered (drain inside the basin box, stand pad a floor plate), route margins no worse than
#          min(old, 3), 9 boxes added, wash_cell removed
# Usage: python -B wcf_check.py <work dir (data/pieces.npz, fbx/, data/collision-diff.json)> <study package dir> <base package dir>
import sys, os, json, hashlib
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as K
W, STUDY, BASE = sys.argv[1:4]; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); j = os.path.join
assert sha(j(W, 'data', 'pieces.npz')) == sha(j(STUDY, 'data', 'pieces_B.npz')), 'pieces differ from the chosen study B'
LAY = K.jl(j(STUDY, 'data', 'layout.json')); C1 = K.jl(j(STUDY, 'data', 'check.json')); S = K.Pieces(j(W, 'data', 'pieces.npz'))
tri = int(sum(S.n[f] - 2 for f in np.flatnonzero(S.part == 'SM_TL26_Interior_Crew')))
FB, okF = K.fbx_checks(S, {'SM_TL26_Interior_Crew': {'droppedPieces': LAY['dropped']['pieces'], 'droppedFaces': LAY['dropped']['faces'], 'newFaces': LAY['B']['newFaces'], 'triangles': tri}}, W, lambda part: BASE)
EXP = sorted(os.listdir(j(W, 'fbx'))); CD = K.jl(j(W, 'data', 'collision-diff.json')); RM = CD['routeMarginCm']
okR = all(RM['new'][k] >= min(RM['old'][k], 3.0) - 1e-6 for k in RM['old'])
okC = not CD['coverage']['uncoveredOutsideExempt'] and okR and len(CD['added']) == 9 and [b['name'] for b in CD['removed']] == ['wash_cell']
R = {'study': C1['B'], 'studyOk': bool(C1['B']['ok'] and C1['B']['sightOk']), 'now': C1['now'], 'fbx': FB, 'fbxOk': bool(okF), 'exported': EXP,
     'collision': {'added': len(CD['added']), 'removed': [b['name'] for b in CD['removed']], 'noBox': CD['noBox'], 'counts': CD['counts'], 'uncovered': CD['coverage']['uncoveredOutsideExempt'],
                   'routeMarginCm': {'new': RM['new'], 'old': RM['old']}, 'minPerNewBoxCm': min(RM['perNewBox'].values())}, 'collisionOk': bool(okC)}
R['allPassed'] = R['studyOk'] and R['fbxOk'] and R['collisionOk'] and EXP == ['SM_TL26_Interior_Crew.fbx']
json.dump(R, open(j(W, 'data', 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
print('ALL', R['allPassed'], R['studyOk'], R['fbxOk'], R['collisionOk']); print(json.dumps(FB, default=str)[:1500]); print(R['collision'])
