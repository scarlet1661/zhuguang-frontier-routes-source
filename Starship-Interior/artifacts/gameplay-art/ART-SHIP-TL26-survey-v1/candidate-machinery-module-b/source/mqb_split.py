# TL26 machinery-room service module B, formal (Claude): the formal scene = the chosen study B (preview-machinery-service data/pieces_B.npz) with the preview parts renamed to the
# formal part names SM_TL26_ServiceModule / SM_TL26_ServiceHookL / SM_TL26_ServiceHookR; geometry unchanged. Base faces = candidate-roof-covers-b data/pieces.npz without the +Y face
# of SM_TL26_Interior_Crew / machine_port (1 face): kept in order. Writes <work>/data/pieces.npz (isNew = the B block), pieces_B.npz (same, for mq_check.py), pieces_now.npz (copied),
# split.json, placements.json (mechanism table with the formal names), layout.json.
# Usage: python -B mqb_split.py <study work dir (wMQ) or preview package dir> <work dir (wMQB)> <candidate-roof-covers-b dir>
import sys, os, json, shutil
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as B
PRE, W, BASE = sys.argv[1:4]; j = os.path.join; os.makedirs(j(W, 'data'), exist_ok=True)
IC = 'SM_TL26_Interior_Crew'; PV = {'SM_TL26_PV_ServiceModule': 'SM_TL26_ServiceModule', 'SM_TL26_PV_ModuleHookL': 'SM_TL26_ServiceHookL', 'SM_TL26_PV_ModuleHookR': 'SM_TL26_ServiceHookR'}
MOD, HOOK_L, HOOK_R = PV.values(); HOOKS = [HOOK_L, HOOK_R]; PARTS = [IC, MOD, HOOK_L, HOOK_R]
KEYS = ('n', 'pts', 'part', 'piece', 'zone', 'isNew')
def NL(p): Z = np.load(p); return {k: Z[k] for k in KEYS if k in Z.files}
Pv, D0 = NL(j(PRE, 'data', 'pieces_B.npz')), NL(j(BASE, 'data', 'pieces.npz'))
part0, piece0, n0 = D0['part'].astype(str), D0['piece'].astype(str), D0['n']; off0 = np.r_[0, np.cumsum(n0)]
def newell(V): return sum(np.cross(V[i], V[(i + 1) % len(V)]) for i in range(len(V)))
drop = np.zeros(len(n0), bool)
for i in np.flatnonzero((part0 == IC) & (piece0 == 'machine_port')):
    if newell(D0['pts'][off0[i]:off0[i + 1]])[1] > 0: drop[i] = True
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
SP = {'study': 'preview-machinery-service data/pieces_B.npz (the chosen B), every face kept; preview parts renamed to the formal names', 'renamed': PV,
      'scene': 'candidate-roof-covers-b data/pieces.npz (Interior_Crew f6a1257a = candidate-canopy-inner-frame-a fbx)', 'dropped': {IC + '/machine_port': 1}, 'droppedFaces': 1,
      'droppedFace': {'piece': 'machine_port', 'what': 'the +Y (inboard, aisle-side) face of the port machine block', 'corners': [[round(float(v), 3) for v in p] for p in DV]},
      'newFaces': int(new.sum()), 'newTriangles': tri(new), 'newPieces': cnt(S.part[new] + '/' + S.piece[new]), 'newZones': cnt(S.zone[new]),
      'parts': {p: {'faces': int((S.part == p).sum()), 'triangles': tri(S.part == p), 'baseTriangles': int((n0[part0 == p] - 2).sum()) if p == IC else 0, 'newFaces': int((new & (S.part == p)).sum()),
                    'droppedFaces': 1 if p == IC else 0, 'zones': sorted(set(S.zone[S.part == p]))} for p in PARTS}}
json.dump(SP, open(j(W, 'data', 'split.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
# ------------------------------------------------------------------ placements / mechanism table with the formal names
LO = B.jl(j(PRE, 'data', 'layout.json')); MB = LO['B']['module']; TRAVEL, HDEG = float(MB['travel']), float(MB['hookRelease']); PY, PZ = MB['hookPivot']
PLs = B.jl(j(PRE, 'data', 'placements.json'))['states']; rnd = lambda M: [[round(float(v), 6) + 0.0 for v in r] for r in M]; I4 = rnd(np.eye(4))
RH = B.rot_about((0.0, PY, PZ), (1, 0, 0), HDEG); T = np.eye(4); T[:3, 3] = [0.0, TRAVEL, 0.0]; TR = T @ RH
assert all(np.allclose(np.array(PLs['released'][p]), RH, atol=1e-6) for p in PV if 'Hook' in p) and np.allclose(np.array(PLs['pulled']['SM_TL26_PV_ServiceModule']), T, atol=1e-6)
assert all(np.allclose(np.array(PLs['pulled'][p]), TR, atol=1e-6) for p in PV if 'Hook' in p)
HX = {HOOK_L: -360.75, HOOK_R: -239.25}                                                                   # plate mid-thickness x (plate 1.5 thick, 0.2 off the cheek outer faces x -360 / -240)
MECHS = [{'id': 'service_hook_l', 'part': HOOK_L, 'type': 'hinge', 'axisPointUECm': [HX[HOOK_L], PY, PZ], 'axis': [1, 0, 0], 'rangeDeg': [0, HDEG], 'states': {'t0': I4, 't1': rnd(RH)},
          'sense': 'right-hand about +X, negative: the grip at the top swings towards the aisle (+Y), the nose under the pivot swings back (-Y) and up over the keeper pin on the bay side wall', 'ridesOn': MOD, 'before': 'service_module'},
         {'id': 'service_hook_r', 'part': HOOK_R, 'type': 'hinge', 'axisPointUECm': [HX[HOOK_R], PY, PZ], 'axis': [1, 0, 0], 'rangeDeg': [0, HDEG], 'states': {'t0': I4, 't1': rnd(RH)}, 'sense': 'as service_hook_l', 'ridesOn': MOD, 'before': 'service_module'},
         {'id': 'service_module', 'part': MOD, 'type': 'translate', 'pathUECm': [[0.0, 0.0, 0.0], [0.0, TRAVEL, 0.0]], 'states': {'t0': I4, 't1': rnd(T)},
          'sense': 'the tray slides +Y (towards the aisle) on the two floor rails until its two rear stop lugs meet the stop blocks at the rail front ends; the socket tubes leave the manifold spigots (parted after 4.8 cm of travel); t1 is the stop, '
                   'from there the module is lifted off the rails by hand (held pose, not posed)', 'after': 'service_hook_l and service_hook_r at t1 (the lifted noses clear the keeper pins)', 'carries': HOOKS}]
HK = {p: rnd(RH) for p in HOOKS}; HKT = {p: rnd(TR) for p in HOOKS}
ST = {'latched': {}, 'released': HK, 'pulled': {MOD: rnd(T), **HKT}}
PL = {'schema': 'tl26-placements/1', 'frame': 'UE cm ship frame', 'convention': '4x4 rows; applied to the part as authored (module latched in the bay), like partTransforms in staging-p0/data/mechanisms.json; a part not named in a state stays as authored',
      'follow': {HOOK_L: MOD, HOOK_R: MOD, 'note': 'the hooks turn on pivot pins let into the module cheeks: in every module pose they take the module transform; a hook state is module transform x hook state matrix'},
      'order': ['service_hook_l + service_hook_r -> t1 (pull both grips towards the aisle: the noses lift up and back over the keeper pins)', 'service_module -> t1 (pull the handle +Y %.1f cm to the stops; the hooks stay released)' % TRAVEL, 'lift the module off the rails (held pose)', 'reverse to latch: set down on the rails, push -Y home (the sockets take the spigots), let the hooks drop behind the pins'],
      'mechanisms': MECHS, 'states': ST, 'aliases': {'lock': 'latched', 'rel_B': 'released', 'open_B': 'pulled'}}
json.dump(PL, open(j(W, 'data', 'placements.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
LO.pop('A', None); LO['counts'] = {'B': LO['counts']['B']}; LO['pieces'] = {'B': LO['pieces']['B']}; LO['service'] = {'B': LO['service']['B']}; LO['formalParts'] = {'module': MOD, 'hooks': HOOKS}; LO['renamed'] = PV; LO['parts'] = PARTS; LO['base'] = j(BASE, 'data', 'pieces.npz')
LO['formal'] = {'geometry': 'identical to preview-machinery-service B', 'interiorCrewBase': 'candidate-canopy-inner-frame-a fbx/SM_TL26_Interior_Crew.fbx (f6a1257a)'}
json.dump(LO, open(j(W, 'data', 'layout.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=float)
print('MQB_SPLIT', json.dumps({k: SP[k] for k in ('dropped', 'newFaces', 'newTriangles', 'parts')}, ensure_ascii=False))
