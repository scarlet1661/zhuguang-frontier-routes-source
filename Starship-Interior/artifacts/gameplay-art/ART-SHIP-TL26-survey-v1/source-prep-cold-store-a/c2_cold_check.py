# TL26 prep cold store A, formal (Claude): checks of the reissued SM_TL26_Interior_Sample.
#   cold   the version A checks of the study (c1_cold_check.py: static, internal joints, collision box + aisle, door swing, mesh) on these very pieces
#   fbx    the reissued FBX against the current file (candidate-prep-wash-drain-a): kept polygons equal by per-corner signature, dropped / added counts, meta, bounds;
#          no other part exported (the wash study demo core is not an asset and is not in these pieces)
# Usage: python c2_cold_check.py <work dir (data/pieces.npz, fbx/)> <study layout.json> <study check.json> <base package> <study A pieces.npz>
import sys, os, json, hashlib
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as K
W, LAYJ, CKJ, BASE, STUDY = sys.argv[1:6]; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
assert sha(os.path.join(W, 'data', 'pieces.npz')) == sha(STUDY), 'pieces differ from the chosen study A'
LAY = K.jl(LAYJ); C1 = K.jl(CKJ); S = K.Pieces(os.path.join(W, 'data', 'pieces.npz'))
tri = int(sum(S.n[f] - 2 for f in np.flatnonzero(S.part == 'SM_TL26_Interior_Sample')))
FB, okF = K.fbx_checks(S, {'SM_TL26_Interior_Sample': {'droppedPieces': LAY['dropped']['pieces'], 'droppedFaces': LAY['dropped']['faces'], 'newFaces': LAY['A']['newFaces'], 'triangles': tri}}, W, lambda part: BASE)
EXP = sorted(os.listdir(os.path.join(W, 'fbx')))
R = {'cold': C1['A'], 'coldOk': bool(C1['A']['ok']), 'swingNow': C1['now']['swing'], 'fbx': FB, 'fbxOk': bool(okF), 'exported': EXP}
R['allPassed'] = R['coldOk'] and R['fbxOk'] and EXP == ['SM_TL26_Interior_Sample.fbx']
json.dump(R, open(os.path.join(W, 'data', 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
print('ALL', R['allPassed']); print(json.dumps(FB)[:1400])
