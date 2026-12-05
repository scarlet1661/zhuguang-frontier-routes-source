# TL26 roof covers B (short back ridge), formal (Claude): the formal scene = the chosen study B (preview-roof-covers data/pieces_B.npz) as is: base faces =
# candidate-drive-radiators-a data/pieces.npz without the four roof_unit pieces of SM_TL26_Hull_Crew (20 faces), kept in order, then the rc_b_* block.
# Writes <work>/data/pieces.npz (isNew = the rc_b_* block), pieces_B.npz (same, for rc_check.py), pieces_now.npz (copied), split.json, layout.json.
# Usage: python -B rcb_formal.py <study dir (preview-roof-covers)> <work dir (wRCB)> <candidate-drive-radiators-a dir>
import sys, os, json, shutil
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as B
PRE, W, BASE = sys.argv[1:4]; j = os.path.join; os.makedirs(j(W, 'data'), exist_ok=True)
HC = 'SM_TL26_Hull_Crew'; OLD = ('roof_unit_drive', 'roof_unit_drive_lid', 'roof_unit_aft', 'roof_unit_aft_lid')
KEYS = ('n', 'pts', 'part', 'piece', 'zone', 'isNew')
def NL(p): Z = np.load(p); return {k: Z[k] for k in KEYS if k in Z.files}
Pv, D0 = NL(j(PRE, 'data', 'pieces_B.npz')), NL(j(BASE, 'data', 'pieces.npz'))
part0, piece0 = D0['part'].astype(str), D0['piece'].astype(str); keep = ~((part0 == HC) & np.isin(piece0, OLD))
isn = Pv['isNew'].astype(bool); nb = int(keep.sum()); off0 = np.r_[0, np.cumsum(D0['n'])]
assert (~isn[:nb]).all() and isn[nb:].all() and len(Pv['n']) > nb, 'study B is not base + one new block'
assert np.array_equal(Pv['n'][:nb], D0['n'][keep]) and all(np.array_equal(Pv[k][:nb], D0[k][keep]) for k in ('part', 'piece', 'zone')), 'base faces changed'
assert np.array_equal(Pv['pts'][:int(Pv['n'][:nb].sum())], np.concatenate([D0['pts'][off0[i]:off0[i + 1]] for i in np.flatnonzero(keep)])), 'base points changed'
partP, pieceP = Pv['part'].astype(str), Pv['piece'].astype(str); assert set(partP[isn]) == {HC} and all(p.startswith('rc_b_') for p in pieceP[isn]), set(pieceP[isn])
out = {k: Pv[k] for k in KEYS}
for nm in ('pieces.npz', 'pieces_B.npz'): np.savez_compressed(j(W, 'data', nm), **out)
shutil.copy2(j(PRE, 'data', 'pieces_now.npz'), j(W, 'data', 'pieces_now.npz'))
cnt = lambda arr: {str(p): int(c) for p, c in zip(*np.unique(arr, return_counts=True))}
S = B.Pieces(j(W, 'data', 'pieces.npz')); new = S.new; tri = lambda m: int((S.n[m] - 2).sum())
base_tri = int((D0['n'][part0 == HC] - 2).sum()); dropped = {HC + '/' + p: int(((part0 == HC) & (piece0 == p)).sum()) for p in OLD}
SP = {'study': 'preview-roof-covers data/pieces_B.npz (the chosen B), every face kept, no rename, positions unchanged',
      'scene': 'candidate-drive-radiators-a data/pieces.npz (Hull_Crew %d faces / %d triangles)' % (int((part0 == HC).sum()), base_tri), 'dropped': dropped, 'droppedFaces': int((~keep).sum()), 'droppedTriangles': int((D0['n'][~keep] - 2).sum()),
      'newFaces': int(new.sum()), 'newTriangles': tri(new), 'newPieces': cnt(S.piece[new]), 'newZones': cnt(S.zone[new]),
      'parts': {HC: {'faces': int((S.part == HC).sum()), 'triangles': tri(S.part == HC), 'baseTriangles': base_tri, 'newFaces': int((new & (S.part == HC)).sum()), 'droppedFaces': int((~keep).sum()), 'zones': sorted(set(S.zone[S.part == HC]))}}}
json.dump(SP, open(j(W, 'data', 'split.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
LO = B.jl(j(PRE, 'data', 'layout.json')); LO.pop('A', None); LO['counts'] = {'B': LO['counts']['B']}; LO['parts'] = [HC]; LO['base'] = j(BASE, 'data', 'pieces.npz')
LO['formal'] = {'geometry': 'identical to preview-roof-covers B (positions and piece names)',
                'collisionBoxes': 'see collision-diff.json: the roof units of the P0 proposal are checked by name; the covers stand at most 11.2 cm over the crown (z 263..295), nothing walks there'}
json.dump(LO, open(j(W, 'data', 'layout.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=float)
print('RCB_FORMAL', json.dumps({k: SP[k] for k in ('droppedFaces', 'droppedTriangles', 'newFaces', 'newTriangles', 'parts')}, ensure_ascii=False))
