# TL26 probe strap latch B (pressure hook), formal (Claude): the formal scene = the chosen study B (preview-probe-latch data/pieces_B.npz) with the preview hook parts renamed to the
# formal part names SM_TL26_ProbeHookF / R; geometry unchanged. Base faces = candidate-probe-service-b data/pieces.npz without carrier_latch (10 faces) and the two lever parts (52):
# kept in order. Writes <work>/data/pieces.npz (isNew = the latch block), pieces_B.npz (same, for lt_check.py), pieces_now.npz (copied), split.json, placements.json (mechanism table),
# layout.json.
# Usage: python -B ltb_split.py <study work dir (wLT)> <work dir (wLTB)> <candidate-probe-service-b dir>
import sys, os, json, shutil
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as B
PRE, W, BASE = sys.argv[1:4]; j = os.path.join; os.makedirs(j(W, 'data'), exist_ok=True)
HEAD, STRAP, MOUNT, CART, CARR = 'SM_TL26_Probe_Head', 'SM_TL26_ProbeStrap', 'SM_TL26_ProbeMount', 'SM_TL26_SampleCartridge', 'SM_TL26_CoreCarrier'
LEVERS = ['SM_TL26_ProbeLeverF', 'SM_TL26_ProbeLeverR']; PV = {'SM_TL26_PV_HookF': 'SM_TL26_ProbeHookF', 'SM_TL26_PV_HookR': 'SM_TL26_ProbeHookR'}; HOOK_F, HOOK_R = PV.values(); HOOKS = [HOOK_F, HOOK_R]
HX, HZ = 882.7, 127.3; PIV = (884.5, 144.4); THROW = 60.0; STRAPS = ((244.0, 246.0), (259.0, 261.0))
KEYS = ('n', 'pts', 'part', 'piece', 'zone', 'isNew')
def NL(p): Z = np.load(p); return {k: Z[k] for k in KEYS if k in Z.files}
Pv, D0 = NL(j(PRE, 'data', 'pieces_B.npz')), NL(j(BASE, 'data', 'pieces.npz'))
part0, piece0 = D0['part'].astype(str), D0['piece'].astype(str); keep = ~((part0 == STRAP) & (piece0 == 'carrier_latch')) & ~np.isin(part0, LEVERS)
isn = Pv['isNew'].astype(bool); nb = int(keep.sum()); off0 = np.r_[0, np.cumsum(D0['n'])]
assert (~isn[:nb]).all() and isn[nb:].all() and len(Pv['n']) > nb, 'study B is not base + one new block'
assert np.array_equal(Pv['n'][:nb], D0['n'][keep]) and all(np.array_equal(Pv[k][:nb], D0[k][keep]) for k in ('part', 'piece', 'zone')), 'base faces changed'
assert np.array_equal(Pv['pts'][:int(Pv['n'][:nb].sum())], np.concatenate([D0['pts'][off0[i]:off0[i + 1]] for i in np.flatnonzero(keep)])), 'base points changed'
partP = Pv['part'].astype(str); assert set(partP[isn]) == {HEAD, STRAP} | set(PV), set(partP[isn])
part = np.array([PV.get(p, p) for p in partP]); out = {k: Pv[k] for k in KEYS}; out['part'] = part
for nm in ('pieces.npz', 'pieces_B.npz'): np.savez_compressed(j(W, 'data', nm), **out)
shutil.copy2(j(PRE, 'data', 'pieces_now.npz'), j(W, 'data', 'pieces_now.npz'))
cnt = lambda arr: {str(p): int(c) for p, c in zip(*np.unique(arr, return_counts=True))}
S = B.Pieces(j(W, 'data', 'pieces.npz')); new = S.new; tri = lambda m: int((S.n[m] - 2).sum()); PARTS = [HEAD, STRAP, HOOK_F, HOOK_R]
base_tri = {p: int((D0['n'][part0 == p] - 2).sum()) for p in (HEAD, STRAP)}; dropped = {'SM_TL26_ProbeStrap/carrier_latch': int(((part0 == STRAP) & (piece0 == 'carrier_latch')).sum()), **{p: int((part0 == p).sum()) for p in LEVERS}}
SP = {'study': 'preview-probe-latch data/pieces_B.npz (the chosen B), every face kept; preview parts SM_TL26_PV_HookF / R renamed to the formal names', 'renamed': PV,
      'scene': 'candidate-probe-service-b data/pieces.npz (ProbeMount 130, Probe_Head 456, ProbeStrap 268, ProbeLeverF / R 68 each)', 'dropped': dropped, 'droppedFaces': int((~keep).sum()),
      'newFaces': int(new.sum()), 'newTriangles': tri(new), 'newPieces': cnt(S.part[new] + '/' + S.piece[new]), 'newZones': cnt(S.zone[new]),
      'parts': {p: {'faces': int((S.part == p).sum()), 'triangles': tri(S.part == p), 'baseTriangles': base_tri.get(p, 0), 'newFaces': int((new & (S.part == p)).sum()),
                    'droppedFaces': dropped['SM_TL26_ProbeStrap/carrier_latch'] if p == STRAP else 0, 'zones': sorted(set(S.zone[S.part == p]))} for p in PARTS},
      'removedParts': {p: {'triangles': int((D0['n'][part0 == p] - 2).sum()), 'why': 'the cam lever stood on the old mid-height latch pin, which held nothing; replaced by the hook'} for p in LEVERS}}
json.dump(SP, open(j(W, 'data', 'split.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
# ------------------------------------------------------------------ placements / mechanism table
PLs = B.jl(j(PRE, 'data', 'placements.json'))['states']; rnd = lambda M: [[round(float(v), 6) + 0.0 for v in r] for r in M]; I4 = rnd(np.eye(4))
RH = B.rot_about((HX, 0.0, HZ), (0, 1, 0), -90.0); RB = B.rot_about((PIV[0], 0.0, PIV[1]), (0, 1, 0), THROW); T = np.eye(4); T[:3, 3] = [-16.0, 0.0, 10.0]
assert np.allclose(np.array(PLs['open_B'][STRAP]), RH, atol=1e-6) and all(np.allclose(np.array(PLs['rel_B'][p]), RB, atol=1e-6) for p in PV)
MECHS = [{'id': 'probe_hook_fore', 'part': HOOK_F, 'type': 'hinge', 'axisPointUECm': [PIV[0], STRAPS[0][0], PIV[1]], 'axis': [0, 1, 0], 'rangeDeg': [0, THROW], 'states': {'t0': I4, 't1': rnd(RB)},
          'sense': 'right-hand about +Y: the upright handle lies down towards the bow (+X) over the saddle block; the nose lifts off the strap ear (level with the pivot, so straight up at first)', 'ridesOn': HEAD, 'before': 'probe_strap'},
         {'id': 'probe_hook_aft', 'part': HOOK_R, 'type': 'hinge', 'axisPointUECm': [PIV[0], STRAPS[1][0], PIV[1]], 'axis': [0, 1, 0], 'rangeDeg': [0, THROW], 'states': {'t0': I4, 't1': rnd(RB)}, 'sense': 'as probe_hook_fore', 'ridesOn': HEAD, 'before': 'probe_strap'},
         {'id': 'probe_strap', 'part': STRAP, 'type': 'hinge', 'axisPointUECm': [HX, 0.0, HZ], 'axis': [0, 1, 0], 'rangeDeg': [0, -90.0], 'states': {'t0': I4, 't1': rnd(RH)},
          'sense': 'right-hand about +Y: the hoops with their end ears swing down and out towards the player (-X); the barrel turns in place between the knuckles', 'after': 'probe_hook_fore and probe_hook_aft at t1 (the lifted noses clear the ears)', 'ridesOn': HEAD},
         {'id': 'cartridge_take_off', 'parts': [CART, CARR], 'type': 'translate', 'pathUECm': [[-16.0, 0.0, 0.0], [-16.0, 0.0, 10.0]], 'states': {'t0': I4, 't1': rnd(T)},
          'sense': 'the rod slides -X out of the half-round saddle cut over the knuckles and the open straps, then is lifted; t1 is a held pose (in the player hands), not a clearance pose',
          'after': 'probe_strap at t1', 'note': 'the core carrier always takes the cartridge transform (B3 rule)', 'ridesOn': HEAD}]
HK = {p: rnd(RB) for p in HOOKS}
ST = {'stowed_clamped': {}, 'hooks_laid': HK, 'straps_open': {STRAP: rnd(RH), **HK}, 'taken_off': {STRAP: rnd(RH), CART: rnd(T), CARR: rnd(T), **HK},
      'lock': {}, 'rel_B': HK, 'open_B': {STRAP: rnd(RH), **HK}}
PL = {'schema': 'tl26-placements/1', 'frame': 'UE cm ship frame', 'convention': '4x4 rows; applied to the part as authored (node at the ship origin, probe stowed), like partTransforms in staging-p0/data/mechanisms.json; a part not named in a state stays as authored',
      'follow': {CART: HEAD, CARR: HEAD, STRAP: HEAD, HOOK_F: HEAD, HOOK_R: HEAD, 'note': 'in every probe pose these parts take the transform of SM_TL26_Probe_Head; a mechanism state on them is head transform x state matrix. The hooks ride on the head (their bracket is on the saddle block), not on the strap'},
      'order': ['probe_hook_fore + probe_hook_aft -> t1 (lay the handles towards the bow: the noses lift off the ears)', 'probe_strap -> t1 (the hooks stay laid)', 'cartridge_take_off -> t1 (cartridge with core carrier)', 'reverse to clamp'],
      'mechanisms': MECHS, 'states': ST, 'aliases': {'lock': 'stowed_clamped', 'rel_B': 'hooks_laid', 'open_B': 'straps_open'}, 'probePoseTable': 'staging-p0/data/mechanisms.json id probe, unchanged; the rest seat is fixed with the ship (SM_TL26_ProbeMount, unchanged)'}
json.dump(PL, open(j(W, 'data', 'placements.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
LO = B.jl(j(PRE, 'data', 'layout.json')); LO.pop('A', None); LO['counts'] = {'B': LO['counts']['B']}; LO['hookParts'] = HOOKS; LO['renamed'] = PV; LO['parts'] = PARTS; LO['base'] = j(BASE, 'data', 'pieces.npz')
LO['formal'] = {'geometry': 'identical to preview-probe-latch B', 'collisionBoxes': 'unchanged (245): the bracket, hooks and ears ride on the probe head and are 1-10 cm graphics, like the head itself'}
json.dump(LO, open(j(W, 'data', 'layout.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=float)
print('LTB_SPLIT', json.dumps({k: SP[k] for k in ('dropped', 'newFaces', 'newTriangles', 'parts')}, ensure_ascii=False))
