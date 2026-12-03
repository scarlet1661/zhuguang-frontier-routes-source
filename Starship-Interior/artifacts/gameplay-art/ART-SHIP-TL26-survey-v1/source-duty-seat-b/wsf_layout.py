# TL26 duty watch seat B (bent tube), formal (Claude): the formal pieces ARE the chosen study variant pieces_WSB of preview-duty-seat, point for point.
#   Proves that the kept faces of pieces_WSB equal the current cumulative scene (candidate-duty-console-b data/pieces.npz) minus the 11 old seat faces, in order, and that every
#   new face is in SM_TL26_Interior_Crew. No moving part (fixed seat). Writes data/pieces.npz, data/split.json and the formal shots file (study cameras + a side elevation, tag cand).
# Usage: python -B wsf_layout.py <preview-duty-seat dir> <current scene pieces.npz (candidate-duty-console-b)> <work dir>
import sys, os, json, copy
import numpy as np
sys.dont_write_bytecode = True
STUDY, SCENE, W = sys.argv[1:4]; j = os.path.join
KEYS = ('n', 'pts', 'part', 'piece', 'zone', 'isNew')
def NL(p): Z = np.load(p); return {k: Z[k] for k in KEYS}
def offs(n): return np.r_[0, np.cumsum(n)]
def take(D, m):
    o = offs(D['n']); idx = np.flatnonzero(m)
    return {'n': D['n'][idx], 'pts': np.concatenate([D['pts'][o[f]:o[f + 1]] for f in idx]), 'part': D['part'][idx].astype(str), 'piece': D['piece'][idx].astype(str), 'zone': D['zone'][idx].astype(str)}
cnt = lambda arr: {p: int(c) for p, c in zip(*np.unique(arr, return_counts=True))}
IC = 'SM_TL26_Interior_Crew'; DROP = ['duty_seat', 'duty_seat_back']
B, P = NL(j(STUDY, 'data', 'pieces_WSB.npz')), NL(SCENE)
pp, pt = P['piece'].astype(str), P['part'].astype(str); DM = (pt == IC) & np.isin(pp, DROP); assert DM.sum() == 11, DM.sum()
isn = B['isNew'].astype(bool); K0, P0 = take(B, ~isn), take(P, ~DM)
for k in ('n', 'part', 'piece', 'zone'): assert np.array_equal(K0[k], P0[k]), k
assert np.array_equal(K0['pts'], P0['pts']), 'kept points differ'
assert not isn[:(~isn).sum()].any() and isn[(~isn).sum():].all(), 'new faces are not one block at the end'
assert (B['part'].astype(str)[isn] == IC).all()
os.makedirs(j(W, 'data'), exist_ok=True)
F = {k: B[k] for k in KEYS}; np.savez_compressed(j(W, 'data', 'pieces.npz'), **F)
n = B['n']; part = B['part'].astype(str); piece = B['piece'].astype(str); newQ = B['pts'][np.repeat(isn, n)]
SP = {'study': 'preview-duty-seat data/pieces_WSB.npz (B bent tube), taken whole', 'scene': 'candidate-duty-console-b data/pieces.npz (Interior_Crew d05a4562, Interior_Sample ce54238f)',
      'droppedPieces': DROP, 'droppedFaces': int(DM.sum()), 'newFaces': int(isn.sum()), 'newTriangles': int((n[isn] - 2).sum()), 'newPieces': cnt(piece[isn]),
      'interiorCrewTriangles': int((n[part == IC] - 2).sum()), 'bounds': {'min': newQ.min(0).round(2).tolist(), 'max': newQ.max(0).round(2).tolist()}, 'movingParts': 'none (fixed seat)'}
json.dump(SP, open(j(W, 'data', 'split.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
SH = []
for s in json.load(open(j(STUDY, 'data', 'ws_shots.json'), encoding='utf-8'))['shots']:
    s = copy.deepcopy(s); s['tags'] = ['cand']; s['note'] = s.get('note', '') + ' | formal B'; SH.append(s)
SH.append({'name': 'ws_side', 'kind': 'grey', 'eye': [320.0, -212.0, 55.0], 'target': [520.0, -212.0, 50.0], 'hfov': 58, 'tags': ['cand'], 'state': {}, 'hide': ['SM_TL26_Glass'], 'exposure': -1.6,
           'note': 'grey side elevation from the lobby side (looking +x) at seat height: the tube path back post -> rail -> front leg, the welded rear leg, both pads and their boards, the feet | formal B'})
json.dump({'placements': {}, 'details': {}, 'shots': SH}, open(j(W, 'wsf_shots.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('WSF_LAYOUT', json.dumps(SP)[:1200])
