# TL26 canopy inner frame A, formal (Claude): the formal pieces = cf_layout.py pieces_A built with collarRimV=2.8 (work dir), checked against the chosen preview
# (preview-canopy-inner-frame data/pieces_A.npz): every base face of candidate-sample-exterior-a kept in order, the A faces one block at the end in SM_TL26_Interior_Crew with zones
# that part already has, and the only geometric change against the preview is the collar (cf_a_collar: its outer rim vertices move from 1.5 to 2.8 above the nose disc).
# Writes <work>/data/pieces.npz (the formal scene, isNew = the A block) and data/split.json.
# Usage: python -B cfa_split.py <work dir> <preview-canopy-inner-frame dir> <candidate-sample-exterior-a dir>
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
W, PRE, BASE = sys.argv[1:4]; j = os.path.join; IC = 'SM_TL26_Interior_Crew'
KEYS = ('n', 'pts', 'part', 'piece', 'zone', 'isNew')
def NL(p): Z = np.load(p); return {k: Z[k] for k in KEYS if k in Z.files}
A, Pv, B = NL(j(W, 'data', 'pieces_A.npz')), NL(j(PRE, 'data', 'pieces_A.npz')), NL(j(BASE, 'data', 'pieces.npz'))
nb = len(B['n']); pb = int(B['n'].sum()); isn = A['isNew'].astype(bool)
assert np.array_equal(A['n'][:nb], B['n']) and np.array_equal(A['pts'][:pb], B['pts']) and all(np.array_equal(A[k][:nb], B[k]) for k in ('part', 'piece', 'zone')), 'base faces changed'
assert not isn[:nb].any() and isn[nb:].all(), 'new faces are not one block at the end'
part, piece, zone = A['part'].astype(str), A['piece'].astype(str), A['zone'].astype(str)
assert (part[nb:] == IC).all(); ZOLD = set(B['zone'].astype(str)[B['part'].astype(str) == IC]); assert set(zone[nb:]) <= ZOLD, set(zone[nb:]) - ZOLD
for k in ('n', 'part', 'piece', 'zone', 'isNew'): assert np.array_equal(A[k], Pv[k]), k
d = np.abs(A['pts'] - Pv['pts']).max(1); off = np.r_[0, np.cumsum(A['n'])]; fid = np.repeat(np.arange(len(A['n'])), A['n'])
moved = sorted(set(piece[fid[d > 1e-9]].tolist())); assert moved == ['cf_a_collar'], moved
X4 = 1283.0280736997975; mv = A['pts'][d > 1e-9]; r = np.hypot(mv[:, 1] + 270.0, mv[:, 2] - 85.0)
assert np.allclose(r, 40.6, atol=1e-6) and np.allclose(mv[:, 0], X4 - 2.8, atol=1e-6), 'only the outer rim ring moved'
os.makedirs(j(W, 'data'), exist_ok=True); np.savez_compressed(j(W, 'data', 'pieces.npz'), **A)
cnt = lambda arr: {str(p): int(c) for p, c in zip(*np.unique(arr, return_counts=True))}
new = np.arange(len(A['n'])) >= nb; ic = part == IC
SP = {'study': 'preview-canopy-inner-frame data/pieces_A.npz, rebuilt with cf_layout.py collarRimV=2.8 (the preview build without the override reproduces the preview pieces_A byte for byte)',
      'scene': 'candidate-sample-exterior-a data/pieces.npz (Interior_Crew 1d676198 = candidate-helm-door-b fbx)',
      'changeToStudy': {'piece': 'cf_a_collar', 'verticesMoved': int((d > 1e-9).sum()), 'maxMoveCm': round(float(d.max()), 6), 'what': 'outer rim ring r 40.6 from 1.5 to 2.8 above the nose disc (the 2.0 frame bands now end under the rim)'},
      'newFaces': int(new.sum()), 'newTriangles': int((A['n'][new] - 2).sum()), 'newPieces': cnt(piece[new]), 'newZones': cnt(zone[new]),
      'interiorCrewTrianglesBase': int((B['n'][B['part'].astype(str) == IC] - 2).sum()), 'interiorCrewTriangles': int((A['n'][ic] - 2).sum()), 'droppedFaces': 0}
json.dump(SP, open(j(W, 'data', 'split.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('CFA_SPLIT', json.dumps(SP, ensure_ascii=False))
