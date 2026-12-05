# TL26 machinery-room starboard cabinet B (recessed operating niche), formal (Claude): the formal scene = the chosen study B (preview-machinery-starboard data/pieces_B.npz) with the
# preview handle renamed to the formal part name SM_TL26_IsoHandle; geometry unchanged. Base faces = candidate-machinery-module-b data/pieces.npz without the -Y face of
# SM_TL26_Interior_Crew / machine_starboard (1 face): kept in order. Writes <work>/data/pieces.npz (isNew = the B block), pieces_B.npz (same, for ms_check.py), pieces_now.npz (copied),
# split.json, placements.json (the base's module mechanisms + iso_handle), layout.json.
# Usage: python -B msb_split.py <preview-machinery-starboard dir> <work dir (wMSB)> <candidate-machinery-module-b dir>
import sys, os, json, shutil, math
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as B
PRE, W, BASE = sys.argv[1:4]; j = os.path.join; os.makedirs(j(W, 'data'), exist_ok=True)
IC = 'SM_TL26_Interior_Crew'; PV = {'SM_TL26_PV_IsoHandleB': 'SM_TL26_IsoHandle'}; HAND = PV['SM_TL26_PV_IsoHandleB']; PARTS = [IC, HAND]
KEYS = ('n', 'pts', 'part', 'piece', 'zone', 'isNew')
def NL(p): Z = np.load(p); return {k: Z[k] for k in KEYS if k in Z.files}
Pv, D0 = NL(j(PRE, 'data', 'pieces_B.npz')), NL(j(BASE, 'data', 'pieces.npz'))
part0, piece0, n0 = D0['part'].astype(str), D0['piece'].astype(str), D0['n']; off0 = np.r_[0, np.cumsum(n0)]
def newell(V): return sum(np.cross(V[i], V[(i + 1) % len(V)]) for i in range(len(V)))
drop = np.zeros(len(n0), bool)
for i in np.flatnonzero((part0 == IC) & (piece0 == 'machine_starboard')):
    if newell(D0['pts'][off0[i]:off0[i + 1]])[1] < 0: drop[i] = True
assert drop.sum() == 1, int(drop.sum()); keep = ~drop; nb = int(keep.sum())
isn = Pv['isNew'].astype(bool); assert (~isn[:nb]).all() and isn[nb:].all() and len(Pv['n']) > nb, 'study B is not base minus one face + one new block'
assert np.array_equal(Pv['n'][:nb], n0[keep]) and all(np.array_equal(Pv[k][:nb], D0[k][keep]) for k in ('part', 'piece', 'zone')), 'base faces changed'
assert np.array_equal(Pv['pts'][:int(Pv['n'][:nb].sum())], np.concatenate([D0['pts'][off0[i]:off0[i + 1]] for i in np.flatnonzero(keep)])), 'base points changed'
partP = Pv['part'].astype(str); assert set(partP[isn]) == {IC} | set(PV), set(partP[isn])
part = np.array([PV.get(p, p) for p in partP]); out = {k: Pv[k] for k in KEYS}; out['part'] = part
for nm in ('pieces.npz', 'pieces_B.npz'): np.savez_compressed(j(W, 'data', nm), **out)
shutil.copy2(j(PRE, 'data', 'pieces_now.npz'), j(W, 'data', 'pieces_now.npz'))
cnt = lambda arr: {str(p): int(c) for p, c in zip(*np.unique(arr, return_counts=True))}
S = B.Pieces(j(W, 'data', 'pieces.npz')); new = S.new; tri = lambda m: int((S.n[m] - 2).sum())
di = int(np.flatnonzero(drop)[0]); DV = D0['pts'][off0[di]:off0[di + 1]]
SP = {'study': 'preview-machinery-starboard data/pieces_B.npz (the chosen B), every face kept; the preview handle renamed to the formal name', 'renamed': PV,
      'scene': 'candidate-machinery-module-b data/pieces.npz (Interior_Crew 39f04ec5 = that package\'s fbx)', 'dropped': {IC + '/machine_starboard': 1}, 'droppedFaces': 1,
      'droppedFace': {'piece': 'machine_starboard', 'what': 'the -Y (aisle-side) face of the starboard machine block', 'corners': [[round(float(v), 3) for v in p] for p in DV]},
      'newFaces': int(new.sum()), 'newTriangles': tri(new), 'newPieces': cnt(S.part[new] + '/' + S.piece[new]), 'newZones': cnt(S.zone[new]),
      'parts': {p: {'faces': int((S.part == p).sum()), 'triangles': tri(S.part == p), 'baseTriangles': int((n0[part0 == p] - 2).sum()) if p == IC else 0, 'newFaces': int((new & (S.part == p)).sum()),
                    'droppedFaces': 1 if p == IC else 0, 'zones': sorted(set(S.zone[S.part == p]))} for p in PARTS}}
json.dump(SP, open(j(W, 'data', 'split.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
# ------------------------------------------------------------------ placements: the base's module mechanisms + the isolator hinge
LO = B.jl(j(PRE, 'data', 'layout.json')); XH, ZH = LO['B']['shaft']; PLs = B.jl(j(PRE, 'data', 'placements.json'))['states']; PB = B.jl(j(BASE, 'data', 'placements.json'))
rnd = lambda M: [[round(float(v), 6) + 0.0 for v in r] for r in M]; I4 = rnd(np.eye(4)); ON_DEG = 90.0
RY = B.rot_about((XH, 0.0, ZH), (0, 1, 0), ON_DEG); assert np.allclose(np.array(PLs['on']['SM_TL26_PV_IsoHandleB']), RY, atol=1e-6)
MECH = {'id': 'iso_handle', 'part': HAND, 'type': 'hinge', 'axisPointUECm': [XH, -195.0, ZH], 'axis': [0, 1, 0], 'rangeDeg': [0, ON_DEG], 'states': {'t0': I4, 't1': rnd(RY)},
        'sense': 'right-hand about +Y through the isolator shaft: t0 OFF = lever down, t1 ON = lever turned +90 deg towards the end wall (-X); the knob stays inside the guard ring (r 12.3) in every pose', 'ridesOn': None,
        'independentOf': 'service_module / service_hook_l / service_hook_r (the port side); the isolator can be thrown in any module pose'}
for m in PB['mechanisms']: assert m['id'] in ('service_hook_l', 'service_hook_r', 'service_module'), m['id']
ST = {k: dict(v) for k, v in PB['states'].items()}; ST['off'] = {}; ST['on'] = {HAND: rnd(RY)}; ST['pulled_on'] = {**PB['states']['pulled'], HAND: rnd(RY)}
PL = {'schema': 'tl26-placements/1', 'frame': 'UE cm ship frame', 'convention': PB['convention'] + ' (isolator OFF as authored)', 'follow': PB['follow'],
      'order': PB['order'] + ['iso_handle -> t1 (throw the lever towards the end wall; the pointer-free B niche: the lever position is the indication)'],
      'mechanisms': PB['mechanisms'] + [MECH], 'states': ST, 'aliases': {**PB.get('aliases', {}), 'iso_off': 'off', 'iso_on': 'on'}}
json.dump(PL, open(j(W, 'data', 'placements.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
LO.pop('A', None); LO['counts'] = {'B': LO['counts']['B']}; LO['pieces'] = {'B': {(PV.get(k.split('/')[0], k.split('/')[0]) + '/' + k.split('/')[1]): v for k, v in LO['pieces']['B'].items()}}
LO['formalParts'] = {'handle': HAND}; LO['renamed'] = PV; LO['parts'] = PARTS; LO['base'] = j(BASE, 'data', 'pieces.npz')
LO['formal'] = {'geometry': 'identical to preview-machinery-starboard B', 'interiorCrewBase': 'candidate-machinery-module-b fbx/SM_TL26_Interior_Crew.fbx (39f04ec5)'}
json.dump(LO, open(j(W, 'data', 'layout.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=float)
print('MSB_SPLIT', json.dumps({k: SP[k] for k in ('dropped', 'newFaces', 'newTriangles', 'parts')}, ensure_ascii=False))
