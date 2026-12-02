# TL26 prep wash station drain board A, formal (Claude): checks of the reissued SM_TL26_Interior_Sample.
#   wash   the version A checks of the study (w1_wash_check.py: static, internal joints, top closure, core, drain falls, collision box, mesh) on these very pieces
#   fbx    the reissued FBX against the current file (candidate-glovebox-glove-ports-a): kept polygons equal by per-corner signature, dropped / added counts, meta, bounds;
#          the temporary demo core (part SM_TL26_DemoCore) is not exported
# Usage: python w2_wash_check.py <work dir (data/pieces.npz, fbx/)> <study layout.json> <study check.json> <base package> <study A pieces.npz>
import sys, os, json, hashlib
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as K
W, LAYJ, CKJ, BASE, STUDY = sys.argv[1:6]; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
assert sha(os.path.join(W, 'data', 'pieces.npz')) == sha(STUDY), 'pieces differ from the chosen study A'
LAY = K.jl(LAYJ); W1 = K.jl(CKJ)['A']; S = K.Pieces(os.path.join(W, 'data', 'pieces.npz'))
tri = int(sum(S.n[f] - 2 for f in np.flatnonzero(S.part == 'SM_TL26_Interior_Sample')))
FB, okF = K.fbx_checks(S, {'SM_TL26_Interior_Sample': {'droppedPieces': ['prep_wash_drain_rib', 'prep_wash_top (x 521.5..566)', 'prep_wash_basin (x 566)'], 'droppedFaces': LAY['dropped']['faces'], 'newFaces': LAY['A']['newFaces'], 'triangles': tri}}, W, lambda part: BASE)
R = {'wash': W1, 'washOk': bool(W1['ok']), 'fbx': FB, 'fbxOk': bool(okF), 'demoCoreExported': os.path.exists(os.path.join(W, 'fbx', 'SM_TL26_DemoCore.fbx'))}
R['allPassed'] = R['washOk'] and R['fbxOk'] and not R['demoCoreExported']
json.dump(R, open(os.path.join(W, 'data', 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
print('ALL', R['allPassed']); print(json.dumps(FB)[:1200])
