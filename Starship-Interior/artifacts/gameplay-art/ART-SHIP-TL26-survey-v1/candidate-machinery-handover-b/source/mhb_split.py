# TL26 machinery-room pump-group handover B (low service cart), formal (Claude): the formal scene = the chosen study B (preview-machinery-handover data/pieces_B.npz) with the six
# preview parts under their formal names, and the cart group AUTHORED AT REST: parked and latched on the end-wall dock (the study authored it docked at the bay). The move is the
# study's own park transform (a quarter turn about Z + a shift, exact); geometry otherwise unchanged. Base faces = candidate-machinery-starboard-b data/pieces.npz, every face kept in order.
# Writes <work>/data/pieces.npz (formal scene, isNew = the B block), pieces_now.npz (copied), split.json, placements.json (the base's mechanisms + the cart's), layout.json, and
# <work>/study/data/{pieces_B.npz, layout.json, placements.json}: the study scene (cart docked) under the formal names, for re-running the study's own rules (mh_check.py <work>/study B).
# Usage: python -B mhb_split.py <preview-machinery-handover dir> <work dir (wMHB)> <candidate-machinery-starboard-b dir>
import sys, os, json, shutil, math
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as B
PRE, W, BASE = sys.argv[1:4]; j = os.path.join; os.makedirs(j(W, 'data'), exist_ok=True); os.makedirs(j(W, 'study', 'data'), exist_ok=True)
IC, MOD, HKL, HKR = 'SM_TL26_Interior_Crew', 'SM_TL26_ServiceModule', 'SM_TL26_ServiceHookL', 'SM_TL26_ServiceHookR'
PV = {'SM_TL26_PV_ServiceCart': 'SM_TL26_ServiceCart', 'SM_TL26_PV_CartLatch': 'SM_TL26_CartLatch', 'SM_TL26_PV_LiftStripsB': 'SM_TL26_CartLiftStrips', 'SM_TL26_PV_LiftShaftFB': 'SM_TL26_CartLiftShaftF',
      'SM_TL26_PV_LiftShaftRB': 'SM_TL26_CartLiftShaftR', 'SM_TL26_PV_LiftLinkB': 'SM_TL26_CartLiftLink'}
CART, LAT, STR, SHF, SHR, LNK = (PV['SM_TL26_PV_' + k] for k in ('ServiceCart', 'CartLatch', 'LiftStripsB', 'LiftShaftFB', 'LiftShaftRB', 'LiftLinkB')); GROUP = [CART, STR, SHF, SHR, LNK, LAT]; PARTS = [IC] + GROUP
KEYS = ('n', 'pts', 'part', 'piece', 'zone', 'isNew')
def NL(p): Z = np.load(p); return {k: Z[k] for k in KEYS if k in Z.files}
def ren(text):
    for a, c in PV.items(): text = text.replace(a, c)
    return text
Pv, D0 = NL(j(PRE, 'data', 'pieces_B.npz')), NL(j(BASE, 'data', 'pieces.npz')); nb = len(D0['n']); isn = Pv['isNew'].astype(bool)
assert (~isn[:nb]).all() and isn[nb:].all() and len(Pv['n']) > nb, 'study B is not base + one new block'
assert np.array_equal(Pv['n'][:nb], D0['n']) and all(np.array_equal(Pv[k][:nb], D0[k]) for k in ('part', 'piece', 'zone')) and np.array_equal(Pv['pts'][:int(D0['n'].sum())], D0['pts']), 'base faces changed'
partP = Pv['part'].astype(str); assert set(partP[isn]) == {IC} | set(PV), set(partP[isn]); part = np.array([PV.get(p, p) for p in partP])
study = {k: Pv[k] for k in KEYS}; study['part'] = part; np.savez_compressed(j(W, 'study', 'data', 'pieces_B.npz'), **study)                      # the study scene under the formal names (cart docked)
for f in ('layout.json', 'placements.json'): open(j(W, 'study', 'data', f), 'w', encoding='utf-8', newline='\n').write(ren(open(j(PRE, 'data', f), encoding='utf-8').read()))
LOs = B.jl(j(W, 'study', 'data', 'layout.json')); STs = {k: {p: np.array(M, float) for p, M in v.items()} for k, v in B.jl(j(W, 'study', 'data', 'placements.json'))['states'].items()}
PP = np.array(LOs['B']['park']['transform'], float); PI = np.linalg.inv(PP); assert np.allclose(PP[:3, :3] @ PP[:3, :3].T, np.eye(3)) and abs(np.linalg.det(PP[:3, :3]) - 1) < 1e-12
assert all(np.allclose(STs['b_parked'][p], PP) for p in GROUP)
# ------------------------------------------------------------------ formal scene: the cart group authored parked
off = np.r_[0, np.cumsum(Pv['n'])]; pts = Pv['pts'].astype(np.float64).copy(); g = np.isin(part, GROUP)
for f in np.flatnonzero(g): pts[off[f]:off[f + 1]] = pts[off[f]:off[f + 1]] @ PP[:3, :3].T + PP[:3, 3]
out = {k: Pv[k] for k in KEYS}; out['part'] = part; out['pts'] = pts.astype(Pv['pts'].dtype); np.savez_compressed(j(W, 'data', 'pieces.npz'), **out)
shutil.copy2(j(PRE, 'data', 'pieces_now.npz'), j(W, 'data', 'pieces_now.npz'))
back = out['pts'].astype(np.float64).copy()
for f in np.flatnonzero(g): back[off[f]:off[f + 1]] = back[off[f]:off[f + 1]] @ PI[:3, :3].T + PI[:3, 3]
dev = float(np.abs(back - Pv['pts'].astype(np.float64)).max())
cnt = lambda arr: {str(p): int(c) for p, c in zip(*np.unique(arr, return_counts=True))}
S = B.Pieces(j(W, 'data', 'pieces.npz')); new = S.new; tri = lambda m: int((S.n[m] - 2).sum()); n0 = D0['n']; part0 = D0['part'].astype(str)
def bb(m): P = np.concatenate([S.pts[S.off[f]:S.off[f + 1]] for f in np.flatnonzero(m)]); return [[round(float(v), 2) for v in P.min(0)], [round(float(v), 2) for v in P.max(0)]]
SP = {'study': 'preview-machinery-handover data/pieces_B.npz (the chosen B), every face kept; the six preview parts renamed to the formal names', 'renamed': PV,
      'scene': 'candidate-machinery-starboard-b data/pieces.npz (Interior_Crew 280154ab = that package\'s fbx); no base face dropped', 'dropped': {}, 'droppedFaces': 0,
      'authoredPose': {'cartGroup': 'parked and latched on the end-wall dock, lift lowered (the rest state); the study authored it docked at the bay', 'transformFromStudy': PP.tolist(),
                       'rule': '(x, y, z) docked -> (y - 55, -x - 570, z): a quarter turn about Z, proper rotation', 'roundTripMaxDeviationCm': dev, 'parts': GROUP, 'module': 'SM_TL26_ServiceModule / hooks unchanged, authored latched'},
      'newFaces': int(new.sum()), 'newTriangles': tri(new), 'newPieces': cnt(S.part[new] + '/' + S.piece[new]), 'newZones': cnt(S.zone[new]),
      'parts': {p: {'faces': int((S.part == p).sum()), 'triangles': tri(S.part == p), 'baseTriangles': int((n0[part0 == p] - 2).sum()) if p == IC else 0, 'newFaces': int((new & (S.part == p)).sum()),
                    'droppedFaces': 0, 'zones': sorted(set(S.zone[S.part == p])), 'boundsUECm': bb(S.part == p) if p != IC else bb(new & (S.part == IC))} for p in PARTS}}
assert dev < 1e-3, dev
json.dump(SP, open(j(W, 'data', 'split.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
# ------------------------------------------------------------------ placements: the base's mechanisms + the cart's, all on the parts AS AUTHORED (cart parked)
PB = B.jl(j(BASE, 'data', 'placements.json')); rnd = lambda M: [[round(float(v), 6) + 0.0 for v in r] for r in np.asarray(M, float)]; I4 = np.eye(4); isI = lambda M: np.allclose(M, I4, atol=1e-9)
def rot_x(deg, cy, cz): return B.rot_about((0.0, cy, cz), (1, 0, 0), deg)
def tr(dx, dy, dz): M = np.eye(4); M[:3, 3] = (dx, dy, dz); return M
conj = lambda M: PP @ M @ PI                                                                    # a motion given at the bay (cart docked) -> the same motion of the cart as authored (parked)
pt = lambda p: [round(float(v), 4) + 0.0 for v in (PP @ np.array([*p, 1.0]))[:3]]; ax = lambda a: [round(float(v), 4) + 0.0 for v in PP[:3, :3] @ np.array(a, float)]
LF = LOs['lift']; ZS = LF['shaftZ']; YC1 = LF['rearShaftY']; YC2 = LOs['B']['camShafts']['frontY']; LIFT = LF['lift']; LP = LOs['B']['dock']['latch']['pivot']; LR = LOs['B']['dock']['latch']['release']; TRAVEL = LOs['accepted']['travel']; SL = LOs['B']['slide']
RF, RR, RL, TL_, TS = rot_x(-90.0, YC2, ZS), rot_x(-90.0, YC1, ZS), rot_x(LR, LP[0], LP[1]), tr(0, -3.0, 3.0), tr(0, 0, LIFT)
for p, M in ((SHF, RF), (SHR, RR), (LNK, TL_), (STR, TS)): assert np.allclose(STs['b_lifted'][p], M, atol=1e-6), p                                 # the study's lifted state is exactly these motions
assert np.allclose(K := conj(RF), B.rot_about(pt((-300.0, YC2, ZS)), ax((1, 0, 0)), -90.0), atol=1e-9)
def formal(state):                                                                              # a study state (cart authored docked) -> the same world pose on the formal parts (cart authored parked)
    o = {}
    for p in GROUP:
        M = state.get(p, I4) @ PI
        if not isI(M): o[p] = rnd(M)
    for p in (MOD, HKL, HKR):
        if p in state: o[p] = rnd(state[p])
    return o
NAMES = {'cart_docked': 'b_ready', 'cart_stop': 'b_stop', 'cart_lifted': 'b_lifted', 'cart_out': 'b_out', 'cart_seated': 'b_seated', 'cart_rolled': 'b_rolled', 'cart_landed': 'b_landed'}
ST = {k: dict(v) for k, v in PB['states'].items()}; assert not set(ST) & set(NAMES)
for k, s in NAMES.items(): ST[k] = formal(STs[s])
assert formal(STs['b_parked']) == {} and set(ST['cart_landed']) == {MOD, HKL, HKR} and np.allclose(np.array(ST['pulled'][MOD]), STs['b_stop'][MOD]) and set(ST['cart_docked']) == set(GROUP)
seated, pulled = STs['b_seated'][MOD], STs['b_stop'][MOD]; assert np.allclose(seated, tr(0, TRAVEL + SL, 0)) and np.allclose(pulled, tr(0, TRAVEL, 0))
MECH = [
 {'id': 'service_cart', 'part': CART, 'type': 'dock', 'states': {'t0': rnd(I4), 't1': rnd(PI)}, 'docks': {'t0': 'end-wall dock (parked, as authored): two cones in the sockets at (x -400, y -220 / -320, z 22), latch on the keeper bar at (-397, -270, 22)',
                                                                                                   't1': 'bay dock: the same cones in the two sockets on the cabinet face under the sill (x -350 / -250, y -345, z 22), latch on the keeper bar at (-300, -342, 22)'},
  'sense': 'free rolling on four castors between the two docks: release the latch (pedal), pull the cart 3 cm off the cones, wheel it across the aisle with a quarter turn, push the cones home, the latch drops by itself over the bar. t1 = the parked pose taken back through the park transform (x, y) -> (-y - 570, x + 55)',
  'carries': [STR, SHF, SHR, LNK, LAT], 'carriesWhenSeated': [MOD, HKL, HKR], 'ridesOn': None},
 {'id': 'cart_latch', 'part': LAT, 'type': 'hinge', 'axisPointUECm': pt((-300.0, LP[0], LP[1])), 'axis': ax((1, 0, 0)), 'rangeDeg': [0, LR], 'states': {'t0': rnd(I4), 't1': rnd(conj(RL))},
  'sense': 'see-saw on the pin between the two plates under the cart: stepping on the yellow pedal at the aisle end lifts the nose off the keeper bar (t1 = released, %.0f deg); values for the cart as authored (parked); at the bay the axis is +X through (y %.1f, z %.1f)' % (LR, LP[0], LP[1]), 'ridesOn': CART},
 {'id': 'cart_lift_shaft_f', 'part': SHF, 'type': 'hinge', 'axisPointUECm': pt((-300.0, YC2, ZS)), 'axis': ax((1, 0, 0)), 'rangeDeg': [0, -90.0], 'states': {'t0': rnd(I4), 't1': rnd(conj(RF))},
  'sense': 'front cam shaft with the yellow lever: lever lying towards the dock = lowered (t0), lever upright = raised (t1); the two flat cams (8.4 x 2.4) stand up under the strips. Drives cart_lift_shaft_r through the crank link and raises cart_lift_strips', 'ridesOn': CART, 'drives': ['cart_lift_shaft_r', 'cart_lift_link', 'cart_lift_strips']},
 {'id': 'cart_lift_shaft_r', 'part': SHR, 'type': 'hinge', 'axisPointUECm': pt((-300.0, YC1, ZS)), 'axis': ax((1, 0, 0)), 'rangeDeg': [0, -90.0], 'states': {'t0': rnd(I4), 't1': rnd(conj(RR))}, 'sense': 'rear cam shaft, turns with the front one (same angle)', 'ridesOn': CART, 'drivenBy': 'cart_lift_shaft_f'},
 {'id': 'cart_lift_link', 'part': LNK, 'type': 'arc', 'states': {'t0': rnd(I4), 't1': rnd(conj(TL_))}, 'pathAtBayUECm': 'translation (0, -3 sin a, 3 (1 - cos a)) for the shaft angle a = 0..90 deg (crank radius 3; the link stays parallel to itself)', 'sense': 'coupler between the two cranks on the door-side end of the shafts', 'ridesOn': CART, 'drivenBy': 'cart_lift_shaft_f'},
 {'id': 'cart_lift_strips', 'part': STR, 'type': 'translate', 'pathUECm': [[0.0, 0.0, 0.0], [0.0, 0.0, LIFT]], 'states': {'t0': rnd(I4), 't1': rnd(TS)}, 'liftAtAngleCm': '4.2 sin a + 1.2 cos a - 1.2 (0 at a = 0, %.1f at 90 deg)' % LIFT,
  'sense': 'the two wear strips the tray slides on: top 38.0 lowered (level with the rail tops), 41.0 raised; raised, the stop lugs of the module clear the stop blocks by 1.2', 'ridesOn': CART, 'drivenBy': 'cart_lift_shaft_f'},
 {'id': 'service_module_handover', 'part': MOD, 'type': 'path', 'pathUECm': [[0.0, TRAVEL, 0.0], [0.0, TRAVEL, LIFT], [0.0, TRAVEL + SL, LIFT], [0.0, TRAVEL + SL, 0.0]], 'states': {'t0': rnd(pulled), 't1': rnd(seated)},
  'sense': 'from the stop (service_module t1) on to the docked cart: raised 3.0 with the strips, slid +Y %.0f cm on the raised strips to the travel tabs, lowered: the stop lugs seat between the keeper tabs of the beams (0.4 fore and aft). t1 = seated; from there the module rides on the cart' % SL,
  'after': 'service_module at t1, service_cart at t1 (docked and latched), hooks released', 'needs': 'cart_lift_shaft_f t1 for the middle two path points', 'carries': [HKL, HKR], 'thenRidesOn': CART}]
PL = {'schema': 'tl26-placements/1', 'frame': 'UE cm ship frame', 'convention': PB['convention'] + '; the service cart and its five riding parts are authored parked and latched on the end-wall dock with the lift lowered',
      'follow': {**PB['follow'], STR: CART, SHF: CART, SHR: CART, LNK: CART, LAT: CART, 'noteCart': 'the lift parts and the latch ride on the cart: in every cart pose they take the cart transform; a state matrix of one of them is cart transform x its own motion. Seated, the module and its hooks ride on the cart too'},
      'order': PB['order'][:2] + ['service_cart -> t1 (wheel the cart from the end-wall dock to the bay: cones home, latch dropped) BEFORE the module is pulled: at the stop the centroid is only 2 cm inside the rear wheel line',
                                  'cart_lift_shaft_f -> t1 (lever upright: strips up 3.0, lugs over the stop blocks)', 'service_module_handover -> t1 (slide 14 cm on the raised strips, lever back down: lugs seated; hooks dropped)',
                                  'cart_latch -> t1 (pedal), service_cart -> t0 with the module (state cart_landed): quarter turn, cones into the end-wall dock, latch dropped', 'reverse to put the module back'] + PB['order'][4:],
      'mechanisms': PB['mechanisms'] + MECH, 'states': ST,
      'stateNotes': {'cart_docked': 'cart at the bay dock, empty, module latched', 'cart_stop': 'cart docked, module pulled to the stop, hooks released', 'cart_lifted': 'lever upright, module raised 3.0 on the strips', 'cart_out': 'module slid to the travel tabs, still raised',
                     'cart_seated': 'lever down, module seated on the docked cart, hooks dropped', 'cart_rolled': 'latch released, cart with the module 30 cm off the bay dock', 'cart_landed': 'cart with the module parked and latched on the end-wall dock (cart group as authored)',
                     'latched / released / pulled / off / on / pulled_on': 'the base states: the cart group is not named, so it stays as authored = parked'},
      'aliases': {**PB.get('aliases', {}), 'cart_parked': 'latched'}}
json.dump(PL, open(j(W, 'data', 'placements.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
LO = {k: v for k, v in LOs.items() if k != 'A'}; LO['counts'] = {'B': LOs['counts']['B']}; LO['pieces'] = {'B': LOs['pieces']['B']}; LO['parts'] = {'B': LOs['parts']['B']}
LO['formalParts'] = {'cart': CART, 'latch': LAT, 'strips': STR, 'shaftFront': SHF, 'shaftRear': SHR, 'link': LNK, 'group': GROUP}; LO['renamed'] = PV; LO['formalPartList'] = PARTS; LO['base'] = j(BASE, 'data', 'pieces.npz')
LO['formal'] = {'geometry': 'identical to preview-machinery-handover B; the cart group authored parked (study pose x park transform)', 'parkTransform': PP.tolist(), 'dockTransformOfAuthoredCart': PI.tolist(), 'interiorCrewBase': 'candidate-machinery-starboard-b fbx/SM_TL26_Interior_Crew.fbx (280154ab)',
                'studyCoordinates': 'B / lift / parts.B describe the cart AT THE BAY (docked), as in the study; apply parkTransform for the authored pose'}
json.dump(LO, open(j(W, 'data', 'layout.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=float)
print('MHB_SPLIT', json.dumps({k: SP[k] for k in ('newFaces', 'newTriangles')}), 'roundTrip', dev, json.dumps({p: (v['triangles'], v['boundsUECm']) for p, v in SP['parts'].items()}))
print('states', {k: [p.replace('SM_TL26_', '') for p in v] for k, v in ST.items()})
