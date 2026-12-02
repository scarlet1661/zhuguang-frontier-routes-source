# TL26 prep glovebox glove ports, formal A (Claude): checks of the reissued SM_TL26_Interior_Sample.
#   ports      the version A checks of the study (g1_check.py: static, internal joints, bore, glovebox door / latch / tray states, mesh) rerun on these pieces
#   fbx        the reissued FBX against the current file (candidate-archive-cassette-faces-b): kept polygons equal by per-corner signature, dropped / added counts, meta, bounds
# Usage: python g2_check.py <work dir (data/pieces.npz, fbx/)> <g1 layout.json> <g1 check.json> <base package> <pieces of the study A>
import sys, os, json, hashlib
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as K
W, LAYJ, G1CK, BASE, STUDY = sys.argv[1:6]; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
assert sha(os.path.join(W, 'data', 'pieces.npz')) == sha(STUDY), 'pieces differ from the chosen study A'
LAY = K.jl(LAYJ); G1 = K.jl(G1CK)['A']; S = K.Pieces(os.path.join(W, 'data', 'pieces.npz'))
tri = int(sum(S.n[f] - 2 for f in np.flatnonzero(S.part == 'SM_TL26_Interior_Sample')))
FB, okF = K.fbx_checks(S, {'SM_TL26_Interior_Sample': {'droppedPieces': LAY['dropped']['pieces'], 'droppedFaces': LAY['dropped']['faces'], 'newFaces': LAY['A']['newFaces'], 'triangles': tri}}, W, lambda part: BASE)
R = {'ports': G1, 'portsOk': bool(G1['ok']), 'fbx': FB, 'fbxOk': bool(okF)}; R['allPassed'] = R['portsOk'] and R['fbxOk']
json.dump(R, open(os.path.join(W, 'data', 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
print('ALL', R['allPassed']); print(json.dumps(FB)[:1200])
