# TL26 probe service position B, formal (Claude): the formal scene = the chosen preview B (preview-probe-service data/pieces_B.npz) plus the strap details the preview README
# promised for the formal step. Every base face of candidate-canopy-inner-frame-a is kept in order (the 46 strap / latch faces carry the part name SM_TL26_ProbeStrap), the preview's
# B block follows unchanged, and the formal additions come last, all on SM_TL26_ProbeStrap: the C-hoops get their inner faces (r 6.7, 0.2 off the rod) and end caps 0.1 inside the
# saddle block face (x 882.6, so nothing is coplanar with the block), and a hinge barrel r 1.0 about the strap hinge (half let into the block like the knuckles, inset 0.1 from the
# hoop sides). Writes <work>/data/pieces.npz (isNew = B block + additions), pieces_B.npz (same, for pr_check.py), pieces_now.npz (copied), split.json, placements.json, layout.json.
# Usage: python -B prb_split.py <preview work dir (wPR)> <work dir (wPRB)> <candidate-canopy-inner-frame-a dir>
import sys, os, json, math, shutil
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as B
PRE, W, BASE = sys.argv[1:4]; j = os.path.join; os.makedirs(j(W, 'data'), exist_ok=True)
HEAD, STRAP, MOUNT, CART, CARR = 'SM_TL26_Probe_Head', 'SM_TL26_ProbeStrap', 'SM_TL26_ProbeMount', 'SM_TL26_SampleCartridge', 'SM_TL26_CoreCarrier'
LEVER_F, LEVER_R = 'SM_TL26_ProbeLeverF', 'SM_TL26_ProbeLeverR'; LEVERS = [LEVER_F, LEVER_R]
HX, HZ, RC = 882.7, 127.3, (882.7, 135.0)                                               # strap hinge axis (+Y) and the rod centre (x, z)
STRAPS = ((244.0, 246.0), (259.0, 261.0)); PINS = (245.0, 260.0); R_IN, R_OUT = 6.7, 7.5; CAPX = 882.6
KEYS = ('n', 'pts', 'part', 'piece', 'zone', 'isNew')
def NL(p): Z = np.load(p); return {k: Z[k] for k in KEYS if k in Z.files}
Pv, D0 = NL(j(PRE, 'data', 'pieces_B.npz')), NL(j(BASE, 'data', 'pieces.npz'))
nb = len(D0['n']); pb = int(D0['n'].sum()); isn = Pv['isNew'].astype(bool)
assert np.array_equal(Pv['n'][:nb], D0['n']) and np.array_equal(Pv['pts'][:pb], D0['pts']) and all(np.array_equal(Pv[k][:nb], D0[k]) for k in ('piece', 'zone')), 'base faces changed'
assert not isn[:nb].any() and isn[nb:].all(), 'preview B block is not one block at the end'
part0, partP = D0['part'].astype(str), Pv['part'].astype(str); moved = partP[:nb] != part0
assert set(D0['piece'].astype(str)[moved]) == {'carrier_strap', 'carrier_latch'} and set(partP[:nb][moved]) == {STRAP} and moved.sum() == 46, 'the moved faces are not the straps and latch pins'
# hoop geometry from the base faces: the two hoops are 6 chords of 30 deg on the -X half, outer r 7.5, sides at the strap's y planes; inner r 6.7 is where the side faces end
ANG = np.radians(np.arange(90, 271, 30)); OUTER = [(RC[0] + R_OUT * math.cos(a), RC[1] + R_OUT * math.sin(a)) for a in ANG]; INNER = [(RC[0] + R_IN * math.cos(a), RC[1] + R_IN * math.sin(a)) for a in ANG]
INNER15 = [(RC[0] + R_IN * math.cos(a), RC[1] + R_IN * math.sin(a)) for a in np.radians(np.arange(90, 271, 15))]       # the inner surface in 15 deg chords: a 30 deg chord at r 6.7 would dip to 6.47, inside the rod (r 6.5)
off = np.r_[0, np.cumsum(Pv['n'])]; piece = Pv['piece'].astype(str)
for y0, y1 in STRAPS:
    V = np.concatenate([Pv['pts'][off[i]:off[i + 1]] for i in np.flatnonzero((partP == STRAP) & (piece == 'carrier_strap') & (np.arange(len(Pv['n'])) < nb)) if abs(Pv['pts'][off[i]][1] - (y0 + y1) / 2) < 2])
    xz = {tuple(np.round(v, 3)) for v in V[:, [0, 2]]}; want = {tuple(np.round(p, 3)) for p in OUTER + INNER}; assert want <= xz, sorted(want - xz)
# ------------------------------------------------------------------ formal additions (faces oriented outward by signed volume for solids, by hand for the shell faces)
def newell(V): return sum(np.cross(V[i], V[(i + 1) % len(V)]) for i in range(len(V)))
def orient(F):
    vol = 0.0
    for V in F:
        for i in range(1, len(V) - 1): vol += np.dot(V[0], np.cross(V[i], V[i + 1])) / 6.0
    return [V[::-1].copy() for V in F] if vol < 0 else F
def cyl(c0, c1, r, nseg, phase=0.0):
    c0, c1 = np.asarray(c0, float), np.asarray(c1, float); ax = (c1 - c0) / np.linalg.norm(c1 - c0); a = np.cross(ax, [0, 0, 1] if abs(ax[2]) < 0.9 else [1, 0, 0]); a /= np.linalg.norm(a); b = np.cross(ax, a)
    R0 = [c0 + r * (math.cos(t) * a + math.sin(t) * b) for t in phase + np.linspace(0, 2 * math.pi, nseg + 1)[:-1]]; R1 = [p + (c1 - c0) for p in R0]
    F = [np.array([R0[i], R0[(i + 1) % nseg], R1[(i + 1) % nseg], R1[i]]) for i in range(nseg)] + [np.array(R0[::-1]), np.array(R1)]
    return orient(F)
def facing(V, towards):
    """orient a single face so its normal points towards the given point"""
    V = np.asarray(V, float); n = newell(V); return V[::-1].copy() if n @ (np.asarray(towards, float) - V.mean(0)) < 0 else V
def lerp_z(p, q, x): return p[1] + (q[1] - p[1]) * (x - p[0]) / (q[0] - p[0])
NEW = []
def emit(pc, pt, F, zn): NEW.extend((pc, pt, np.asarray(V, float), zn) for V in F)
for y0, y1 in STRAPS:
    for k in range(12):                                                                  # inner faces (15 deg chords, min radius 6.64 > rod 6.5): towards the rod centre
        (xa, za), (xb, zb) = INNER15[k], INNER15[k + 1]; emit('carrier_strap_inner', STRAP, [facing([(xa, y0, za), (xb, y0, zb), (xb, y1, zb), (xa, y1, za)], (RC[0], (y0 + y1) / 2, RC[1]))], 'alloy')
    zt_o, zt_i = lerp_z(OUTER[0], OUTER[1], CAPX), lerp_z(INNER[0], INNER[1], CAPX)           # top end cap, 0.1 inside the hoop end, facing +X (the saddle block)
    zb_o, zb_i = lerp_z(OUTER[6], OUTER[5], CAPX), lerp_z(INNER[6], INNER[5], CAPX)           # bottom end cap (inside the hinge barrel)
    emit('carrier_strap_cap', STRAP, [facing([(CAPX, y0, zt_i), (CAPX, y1, zt_i), (CAPX, y1, zt_o), (CAPX, y0, zt_o)], (CAPX + 5, (y0 + y1) / 2, zt_o)),
                                      facing([(CAPX, y0, zb_i), (CAPX, y1, zb_i), (CAPX, y1, zb_o), (CAPX, y0, zb_o)], (CAPX + 5, (y0 + y1) / 2, zb_o))], 'alloy')
    emit('carrier_strap_barrel', STRAP, cyl((HX, y0 + 0.1, HZ), (HX, y1 - 0.1, HZ), 1.0, 16), 'alloy')                # hinge barrel between the head's knuckles
NN = len(NEW); n = Pv['n']
out = {'n': np.r_[n, [len(V) for _, _, V, _ in NEW]].astype(n.dtype), 'pts': np.concatenate([Pv['pts']] + [V for _, _, V, _ in NEW]), 'part': np.r_[partP, [pt for _, pt, _, _ in NEW]],
       'piece': np.r_[piece, [pc for pc, _, _, _ in NEW]], 'zone': np.r_[Pv['zone'].astype(str), [zn for _, _, _, zn in NEW]], 'isNew': np.r_[isn, np.ones(NN, bool)]}
for nm in ('pieces.npz', 'pieces_B.npz'): np.savez_compressed(j(W, 'data', nm), **out)
shutil.copy2(j(PRE, 'data', 'pieces_now.npz'), j(W, 'data', 'pieces_now.npz'))
cnt = lambda arr: {str(p): int(c) for p, c in zip(*np.unique(arr, return_counts=True))}
S = B.Pieces(j(W, 'data', 'pieces.npz')); new = S.new; tri = lambda m: int((S.n[m] - 2).sum())
PARTS = [MOUNT, HEAD, STRAP, LEVER_F, LEVER_R]; base_tri = {p: int((D0['n'][part0 == p] - 2).sum()) for p in (MOUNT, HEAD)}
SP = {'study': 'preview-probe-service data/pieces_B.npz (the chosen B), every face kept; additions below', 'scene': 'candidate-canopy-inner-frame-a data/pieces.npz (Interior_Crew f6a1257a, Hull_Sample 125265e3, Interior_Sample ce54238f)',
      'movedFaces': {'count': int(moved.sum()), 'pieces': cnt(D0['piece'].astype(str)[moved]), 'from': HEAD, 'to': STRAP},
      'previewBlock': {'faces': int(isn.sum()), 'triangles': int((Pv['n'][isn] - 2).sum()), 'pieces': cnt(partP[isn] + '/' + piece[isn])},
      'formalAdditions': {'faces': NN, 'triangles': int(sum(len(V) - 2 for _, _, V, _ in NEW)), 'pieces': cnt(np.array([pt + '/' + pc for pc, pt, _, _ in NEW])),
                          'what': ['carrier_strap_inner: the inside of each hoop in 12 chords of 15 deg at r 6.7 (chord minimum 6.64; the rod is r 6.5), so the open strap has an inside',
                                   'carrier_strap_cap: both hoop ends closed at x %.1f, 0.1 inside the saddle block face (no face coplanar with the block)' % CAPX,
                                   'carrier_strap_barrel: r 1.0 about the hinge axis (+Y through x %.1f, z %.1f), y inset 0.1 from the hoop sides, between the head knuckles; half let into the saddle block like the knuckles, turns in place' % (HX, HZ)]},
      'newFaces': int(new.sum()), 'newTriangles': tri(new), 'newPieces': cnt(S.part[new] + '/' + S.piece[new]), 'newZones': cnt(S.zone[new]),
      'parts': {p: {'faces': int((S.part == p).sum()), 'triangles': tri(S.part == p), 'baseTriangles': base_tri.get(p, 0), 'newFaces': int((new & (S.part == p)).sum()),
                    'droppedFaces': int(moved.sum()) if p == HEAD else 0, 'zones': sorted(set(S.zone[S.part == p]))} for p in PARTS},
      'droppedFaces': int(moved.sum())}
json.dump(SP, open(j(W, 'data', 'split.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
# ------------------------------------------------------------------ placements / mechanism table (ship-frame 4x4 on the part as authored at the stowed probe pose)
PLp = B.jl(j(PRE, 'data', 'placements.json')); rnd = lambda M: [[round(float(v), 6) + 0.0 for v in r] for r in M]; I4 = rnd(np.eye(4))
RH = B.rot_about((HX, 0.0, HZ), (0, 1, 0), -90.0); RP = {pt: B.rot_about((0.0, yc, 135.0), (1, 0, 0), -90.0) for yc, pt in zip(PINS, LEVERS)}; T = np.eye(4); T[:3, 3] = [-16.0, 0.0, 10.0]
assert np.allclose(np.array(PLp['states']['taken_off_B'][STRAP]), RH, atol=1e-6) and all(np.allclose(np.array(PLp['states']['levers_thrown'][p]), RP[p], atol=1e-6) for p in LEVERS) and np.allclose(np.array(PLp['states']['taken_off_B'][CART]), T)
MECHS = [{'id': 'probe_strap', 'part': STRAP, 'type': 'hinge', 'axisPointUECm': [HX, 0.0, HZ], 'axis': [0, 1, 0], 'rangeDeg': [0, -90.0], 'states': {'t0': I4, 't1': rnd(RH)},
          'sense': 'right-hand about +Y: the hoops swing down and out towards the player (-X); the barrel turns in place between the knuckles', 'after': 'probe_lever_fore and probe_lever_aft at t1 (the levers unlock the latch pins)', 'ridesOn': HEAD},
         {'id': 'probe_lever_fore', 'part': LEVER_F, 'type': 'hinge', 'axisPointUECm': [0.0, PINS[0], 135.0], 'axis': [1, 0, 0], 'rangeDeg': [0, -90.0], 'states': {'t0': I4, 't1': rnd(RP[LEVER_F])},
          'sense': 'right-hand about +X: the upright paddle lies down towards +Y (between the straps)', 'thenRidesOn': 'probe_strap (t1 of both = probe_strap.t1 x probe_lever_fore.t1)', 'ridesOn': HEAD},
         {'id': 'probe_lever_aft', 'part': LEVER_R, 'type': 'hinge', 'axisPointUECm': [0.0, PINS[1], 135.0], 'axis': [1, 0, 0], 'rangeDeg': [0, -90.0], 'states': {'t0': I4, 't1': rnd(RP[LEVER_R])},
          'sense': 'right-hand about +X: the upright paddle lies down towards +Y (towards the wrist, 2.5 cm short of the wrist pin grip)', 'thenRidesOn': 'probe_strap', 'ridesOn': HEAD},
         {'id': 'cartridge_take_off', 'parts': [CART, CARR], 'type': 'translate', 'pathUECm': [[-16.0, 0.0, 0.0], [-16.0, 0.0, 10.0]], 'states': {'t0': I4, 't1': rnd(T)},
          'sense': 'the rod slides -X out of the half-round saddle cut over the knuckles and the open straps, then is lifted; t1 is a held pose (in the player hands), not a clearance pose',
          'after': 'probe_strap at t1', 'note': 'the core carrier always takes the cartridge transform (B3 rule)', 'ridesOn': HEAD}]
ST = {'stowed_clamped': {}, 'levers_thrown': {p: rnd(RP[p]) for p in LEVERS}, 'straps_open': {STRAP: rnd(RH), **{p: rnd(RH @ RP[p]) for p in LEVERS}},
      'taken_off': {STRAP: rnd(RH), CART: rnd(T), CARR: rnd(T), **{p: rnd(RH @ RP[p]) for p in LEVERS}}, 'taken_off_B': {STRAP: rnd(RH), CART: rnd(T), CARR: rnd(T), **{p: rnd(RH @ RP[p]) for p in LEVERS}}}
PL = {'schema': 'tl26-placements/1', 'frame': 'UE cm ship frame', 'convention': '4x4 rows; applied to the part as authored (node at the ship origin, probe stowed), like partTransforms in staging-p0/data/mechanisms.json; a part not named in a state stays as authored',
      'follow': {CART: HEAD, CARR: HEAD, STRAP: HEAD, LEVER_F: HEAD, LEVER_R: HEAD, 'note': 'in every probe pose these parts take the transform of SM_TL26_Probe_Head; a mechanism state on them is head transform x state matrix'},
      'order': ['probe_lever_fore + probe_lever_aft -> t1 (unlock)', 'probe_strap -> t1 (the levers ride along)', 'cartridge_take_off -> t1 (cartridge with core carrier)', 'reverse to clamp'],
      'mechanisms': MECHS, 'states': ST, 'probePoseTable': 'staging-p0/data/mechanisms.json id probe, unchanged; the rest seat is fixed with the ship (SM_TL26_ProbeMount)'}
json.dump(PL, open(j(W, 'data', 'placements.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
LO = B.jl(j(PRE, 'data', 'layout.json')); LO.pop('A', None); LO['counts'] = {'B': LO['counts']['B']}
LO['formal'] = {'strapInner': {'r': R_IN, 'chords': 12, 'chordDeg': 15, 'minRadius': round(R_IN * math.cos(math.radians(7.5)), 3), 'perHoop': True}, 'strapCaps': {'x': CAPX, 'note': '0.1 inside the saddle block face'}, 'strapBarrel': {'r': 1.0, 'yInset': 0.1, 'axis': [HX, HZ], 'segments': 16},
                'additions': SP['formalAdditions'], 'parts': PARTS, 'collisionBoxes': 'per-element boxes on the fixed pieces pr_b_foot / pr_b_riser / pr_b_pad (+ rubber) / pr_b_stop; straps and levers (moving, graphics) without box'}
LO['leverParts'] = LEVERS; LO['base'] = j(BASE, 'data', 'pieces.npz')
json.dump(LO, open(j(W, 'data', 'layout.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=float)
print('PRB_SPLIT', json.dumps({k: SP[k] for k in ('movedFaces', 'previewBlock', 'formalAdditions', 'newFaces', 'newTriangles', 'parts')}, ensure_ascii=False))
