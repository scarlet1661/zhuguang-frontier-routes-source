# TL26 drive radiators A (thin-wall pressed panel), formal (Claude): the formal scene = the chosen study A (preview-drive-radiators data/pieces_A.npz) with one piece renamed:
# rad_a_pad_* -> rad_a_saddle_* (the builder shades every piece whose name contains 'pad_' smooth; the saddle pads are plain boxes and must stay flat, as the study's
# other boxes). Geometry (every vertex position) unchanged. Base faces = candidate-probe-latch-b data/pieces.npz without the eight radiator pieces of SM_TL26_Hull_Crew
# (292 faces), kept in order. Writes <work>/data/pieces.npz (isNew = the rad_a_* block), pieces_A.npz (same, for rd_check.py), pieces_now.npz (copied), split.json, layout.json.
# Usage: python -B rd2_formal.py <study dir (preview-drive-radiators)> <work dir (wRDA)> <candidate-probe-latch-b dir>
import sys, os, json, shutil
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as B
PRE, W, BASE = sys.argv[1:4]; j = os.path.join; os.makedirs(j(W, 'data'), exist_ok=True)
HC = 'SM_TL26_Hull_Crew'; OLD = tuple('radiator_%s%s' % (p, s) for p in ('', 'rib_', 'strut_', 'foot_') for s in ('port', 'starboard')); REN = {'rad_a_pad_port': 'rad_a_saddle_port', 'rad_a_pad_starboard': 'rad_a_saddle_starboard'}
KEYS = ('n', 'pts', 'part', 'piece', 'zone', 'isNew')
def NL(p): Z = np.load(p); return {k: Z[k] for k in KEYS if k in Z.files}
Pv, D0 = NL(j(PRE, 'data', 'pieces_A.npz')), NL(j(BASE, 'data', 'pieces.npz'))
part0, piece0 = D0['part'].astype(str), D0['piece'].astype(str); keep = ~((part0 == HC) & np.isin(piece0, OLD))
isn = Pv['isNew'].astype(bool); nb = int(keep.sum()); off0 = np.r_[0, np.cumsum(D0['n'])]
assert (~isn[:nb]).all() and isn[nb:].all() and len(Pv['n']) > nb, 'study A is not base + one new block'
assert np.array_equal(Pv['n'][:nb], D0['n'][keep]) and all(np.array_equal(Pv[k][:nb], D0[k][keep]) for k in ('part', 'piece', 'zone')), 'base faces changed'
assert np.array_equal(Pv['pts'][:int(Pv['n'][:nb].sum())], np.concatenate([D0['pts'][off0[i]:off0[i + 1]] for i in np.flatnonzero(keep)])), 'base points changed'
partP, pieceP = Pv['part'].astype(str), Pv['piece'].astype(str); assert set(partP[isn]) == {HC} and all(p.startswith('rad_a_') for p in pieceP[isn]), set(pieceP[isn])
out = {k: Pv[k] for k in KEYS}; out['piece'] = np.array([REN.get(p, p) for p in pieceP])
for nm in ('pieces.npz', 'pieces_A.npz'): np.savez_compressed(j(W, 'data', nm), **out)
shutil.copy2(j(PRE, 'data', 'pieces_now.npz'), j(W, 'data', 'pieces_now.npz'))
cnt = lambda arr: {str(p): int(c) for p, c in zip(*np.unique(arr, return_counts=True))}
S = B.Pieces(j(W, 'data', 'pieces.npz')); new = S.new; tri = lambda m: int((S.n[m] - 2).sum())
base_tri = int((D0['n'][part0 == HC] - 2).sum()); dropped = {HC + '/' + p: int(((part0 == HC) & (piece0 == p)).sum()) for p in OLD}
SP = {'study': 'preview-drive-radiators data/pieces_A.npz (the chosen A), every face kept; rad_a_pad_* renamed rad_a_saddle_* (flat shading), positions unchanged', 'renamed': REN,
      'scene': 'candidate-probe-latch-b data/pieces.npz (Hull_Crew %d faces / %d triangles)' % (int((part0 == HC).sum()), base_tri), 'dropped': dropped, 'droppedFaces': int((~keep).sum()), 'droppedTriangles': int((D0['n'][~keep] - 2).sum()),
      'newFaces': int(new.sum()), 'newTriangles': tri(new), 'newPieces': cnt(S.piece[new]), 'newZones': cnt(S.zone[new]),
      'parts': {HC: {'faces': int((S.part == HC).sum()), 'triangles': tri(S.part == HC), 'baseTriangles': base_tri, 'newFaces': int((new & (S.part == HC)).sum()), 'droppedFaces': int((~keep).sum()), 'zones': sorted(set(S.zone[S.part == HC]))}}}
json.dump(SP, open(j(W, 'data', 'split.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
LO = B.jl(j(PRE, 'data', 'layout.json')); LO.pop('B', None); LO['counts'] = {'A': LO['counts']['A']}; LO['renamed'] = REN; LO['parts'] = [HC]; LO['base'] = j(BASE, 'data', 'pieces.npz')
LO['A']['struts'] = LO['A']['struts'].replace('pad', 'saddle pad (piece rad_a_saddle)')
LO['formal'] = {'geometry': 'identical to preview-drive-radiators A (positions); piece rad_a_pad renamed rad_a_saddle so the builder shades it flat',
                'collisionBoxes': 'unchanged: the radiators had no box in the P0 proposal and get none (z 23..147 over ground -205, 14 cm off the hull, nothing walks or drives there); see collision-diff.json'}
json.dump(LO, open(j(W, 'data', 'layout.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=float)
print('RD2_FORMAL', json.dumps({k: SP[k] for k in ('droppedFaces', 'droppedTriangles', 'newFaces', 'newTriangles', 'parts')}, ensure_ascii=False))
