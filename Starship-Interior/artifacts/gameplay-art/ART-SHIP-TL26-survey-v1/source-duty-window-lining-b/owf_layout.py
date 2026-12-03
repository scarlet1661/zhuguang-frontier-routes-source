# TL26 duty observation-window lining B (segmented clamp frames), formal (Claude): the formal pieces ARE the chosen study variant pieces_OWB of preview-duty-window-lining, point for point.
#   Proves that the kept faces of pieces_OWB equal the current cumulative scene (candidate-duty-seat-b data/pieces.npz) in order (nothing dropped), that the new faces are one block at
#   the end and all in SM_TL26_Interior_Crew, and that their zones already exist in that part (no new swatch). No moving part. Writes data/pieces.npz, data/split.json and the formal
#   shots file (the study cameras + a grey frontal elevation of the window, tag cand).
# Usage: python -B owf_layout.py <preview-duty-window-lining dir> <current scene pieces.npz (candidate-duty-seat-b)> <work dir>
import sys, os, json, copy
import numpy as np
sys.dont_write_bytecode = True
STUDY, SCENE, W = sys.argv[1:4]; j = os.path.join
KEYS = ('n', 'pts', 'part', 'piece', 'zone', 'isNew')
def NL(p): Z = np.load(p); return {k: Z[k] for k in KEYS}
cnt = lambda arr: {str(p): int(c) for p, c in zip(*np.unique(arr, return_counts=True))}
IC = 'SM_TL26_Interior_Crew'
B, P = NL(j(STUDY, 'data', 'pieces_OWB.npz')), NL(SCENE)
NK = len(P['n']); isn = B['isNew'].astype(bool)
for k in ('n', 'part', 'piece', 'zone'): assert np.array_equal(B[k][:NK], P[k]), k
assert np.array_equal(B['pts'][:int(P['n'].sum())], P['pts']), 'kept points differ'
assert not isn[:NK].any() and isn[NK:].all(), 'new faces are not one block at the end'
part, piece, zone, n = B['part'].astype(str), B['piece'].astype(str), B['zone'].astype(str), B['n']
assert (part[isn] == IC).all(); ZOLD = set(zone[:NK][part[:NK] == IC]); assert set(zone[isn]) <= ZOLD, set(zone[isn]) - ZOLD
os.makedirs(j(W, 'data'), exist_ok=True)
np.savez_compressed(j(W, 'data', 'pieces.npz'), **{k: B[k] for k in KEYS})
newQ = B['pts'][np.repeat(isn, n)]
SP = {'study': 'preview-duty-window-lining data/pieces_OWB.npz (B segmented clamp frames), taken whole', 'scene': 'candidate-duty-seat-b data/pieces.npz (Interior_Crew 117e231e, Interior_Sample ce54238f)',
      'droppedPieces': [], 'droppedFaces': 0, 'newFaces': int(isn.sum()), 'newTriangles': int((n[isn] - 2).sum()), 'newPieces': cnt(piece[isn]), 'newZones': cnt(zone[isn]),
      'interiorCrewTriangles': int((n[part == IC] - 2).sum()), 'bounds': {'min': newQ.min(0).round(2).tolist(), 'max': newQ.max(0).round(2).tolist()}, 'movingParts': 'none (fixed lining)'}
json.dump(SP, open(j(W, 'data', 'split.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
SH = []
for s in json.load(open(j(STUDY, 'data', 'ow_shots.json'), encoding='utf-8'))['shots']:
    s = copy.deepcopy(s); s['tags'] = ['cand']; s['note'] = s.get('note', '') + ' | formal B'; SH.append(s)
SH.append({'name': 'owf_front', 'kind': 'grey', 'eye': [520.0, -300.0, 140.0], 'target': [520.0, -85.0, 118.0], 'hfov': 70, 'tags': ['cand'], 'state': {}, 'exposure': -1.0,
           'note': 'grey frontal elevation from the room (looking +y) over the console: jambs in three segments, head in two, the head corner blocks, screws; the sill is behind the console top (see ow_seam / ow_end); glass shown | formal B'})
json.dump({'placements': {}, 'details': {}, 'shots': SH}, open(j(W, 'owf_shots.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('OWF_LAYOUT', json.dumps(SP))
