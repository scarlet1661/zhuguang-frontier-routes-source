# TL26 machinery-room loaded-cart return, A lift-up yoke, formal (Claude): the formal scene.
# Base = candidate-machinery-handover-b data/pieces.npz (read only; the cart group is authored parked on the end-wall dock). Chosen study = preview-machinery-cart-return A.
#   SM_TL26_ServiceCart   reissued (private): the four fixed wheels and their stems are dropped; the sleeves, standoffs, spring-pin knobs and the floor-lock guide are added
#   SM_TL26_CartYoke      new, authored LOWERED (rest); raised +28 Z it cradles the pump handle; its top bar is the push bar
#   SM_TL26_CartFloorLock new, authored SET on the deck (rest, cart parked); +2.3 Z = released
#   SM_TL26_CartCastor*   four new swivel castors (wheel r 3.6 as before, trail 1.5), authored trailing away from the dock (as after pushing the cart home)
# Refined against the study (the swivelling pedal-end castors sweep where the lowered uprights of the study stood): uprights shortened at the bottom (raised bottom 38.0 instead of 30.0),
# sleeves lengthened upwards (top 56 instead of 50), spring-pin knobs moved up to z 52. Everything else of A is the study's geometry face for face.
# Everything is written in bay coordinates (cart docked) and saved in the authored frame (parked) through the base's park transform.
# Writes <work>/data/pieces.npz, pieces_now.npz, split.json, layout.json and the route scene <work>/route/data/* (castors as the square that encloses their swivel circle) for mr_route.py.
# Usage: python -B mrf_build.py <preview-machinery-cart-return dir> <candidate-machinery-handover-b dir> <work dir (wMRF)>
import sys, os, math, json
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as B
PRE, BASE, W = sys.argv[1:4]; j = os.path.join
for d in ('data', 'route/data'): os.makedirs(j(W, *d.split('/')), exist_ok=True)
D = np.load(j(BASE, 'data', 'pieces.npz')); n0 = D['n']; off0 = np.r_[0, np.cumsum(n0)]; part0 = D['part'].astype(str); piece0 = D['piece'].astype(str); zone0 = D['zone'].astype(str); pts0 = D['pts']; ZONES = set(zone0)
BL = B.jl(j(BASE, 'data', 'layout.json')); BP = B.jl(j(BASE, 'data', 'placements.json')); PP = np.array(BL['formal']['parkTransform'], float); PI = np.linalg.inv(PP)
IC, MOD, HKL, HKR = 'SM_TL26_Interior_Crew', 'SM_TL26_ServiceModule', 'SM_TL26_ServiceHookL', 'SM_TL26_ServiceHookR'; GROUP = BL['formalParts']['group']; CART = BL['formalParts']['cart']; LAT = BL['formalParts']['latch']
YOKE, FLOCK = 'SM_TL26_CartYoke', 'SM_TL26_CartFloorLock'; WX, WY = BL['B']['wheels']['x'], BL['B']['wheels']['y']
CAS = {'SM_TL26_CartCastorDockFar': (WX[0], WY[0]), 'SM_TL26_CartCastorDockLever': (WX[1], WY[0]), 'SM_TL26_CartCastorPedalFar': (WX[0], WY[1]), 'SM_TL26_CartCastorPedalLever': (WX[1], WY[1])}
C_S = ((-350.0, 1.0), (-250.0, -1.0)); SEAT = BL['accepted']['travel'] + BL['B']['slide']
# ------------------------------------------------------------------ solid helpers (as mr_layout.py)
def newell(V): return sum(np.cross(V[i], V[(i + 1) % len(V)]) for i in range(len(V)))
def orient(F):
    vol = 0.0
    for V in F:
        for i in range(1, len(V) - 1): vol += np.dot(V[0], np.cross(V[i], V[i + 1])) / 6.0
    return [V[::-1].copy() for V in F] if vol < 0 else F
def box(lo, hi):
    lo, hi = np.asarray(lo, float), np.asarray(hi, float); assert (hi > lo).all(), (lo, hi); F = []
    for ax in range(3):
        o = [k for k in range(3) if k != ax]
        for sgn, v in ((-1, lo[ax]), (1, hi[ax])):
            V = []
            for a, b in ((lo[o[0]], lo[o[1]]), (hi[o[0]], lo[o[1]]), (hi[o[0]], hi[o[1]]), (lo[o[0]], hi[o[1]])):
                p = np.zeros(3); p[ax] = v; p[o[0]] = a; p[o[1]] = b; V.append(p)
            V = np.array(V); h = np.zeros(3); h[ax] = sgn
            if newell(V) @ h < 0: V = V[::-1]
            F.append(V)
    return F
def frame(c0, c1):
    c0, c1 = np.asarray(c0, float), np.asarray(c1, float); ax = (c1 - c0) / np.linalg.norm(c1 - c0); a = np.cross(ax, [0, 0, 1] if abs(ax[2]) < 0.9 else [1, 0, 0]); a /= np.linalg.norm(a); return c0, c1, ax, a, np.cross(ax, a)
def cyl(c0, c1, r, nseg=12, phase=0.0):
    c0, c1, ax, a, b = frame(c0, c1)
    R0 = [c0 + r * (math.cos(t) * a + math.sin(t) * b) for t in phase + np.linspace(0, 2 * math.pi, nseg + 1)[:-1]]; R1 = [p + (c1 - c0) for p in R0]
    return orient([np.array([R0[i], R0[(i + 1) % nseg], R1[(i + 1) % nseg], R1[i]]) for i in range(nseg)] + [np.array(R0[::-1]), np.array(R1)])
def tube(c0, c1, ro, ri, nseg=12):
    c0, c1, ax, a, b = frame(c0, c1); T = np.linspace(0, 2 * math.pi, nseg + 1)[:-1]
    O0 = [c0 + ro * (math.cos(t) * a + math.sin(t) * b) for t in T]; I0 = [c0 + ri * (math.cos(t) * a + math.sin(t) * b) for t in T]; d = c1 - c0; F = []
    for i in range(nseg):
        k = (i + 1) % nseg
        F.append(np.array([O0[i], O0[k], O0[k] + d, O0[i] + d])); F.append(np.array([I0[k], I0[i], I0[i] + d, I0[k] + d]))
        F.append(np.array([O0[k], O0[i], I0[i], I0[k]])); F.append(np.array([O0[i] + d, O0[k] + d, I0[k] + d, I0[i] + d]))
    out = []; L = np.linalg.norm(d)
    for V in F:
        c = V.mean(0); nrm = newell(V); t = (c - c0) @ ax; radial = c - (c0 + ax * t); rr = np.linalg.norm(radial)
        if abs(nrm @ ax) > 0.5 * np.linalg.norm(nrm): want = ax * (1.0 if t > L / 2 else -1.0)
        else: want = radial / rr * (1.0 if rr > (ro + ri) / 2 else -1.0)
        if nrm @ want < 0: V = V[::-1].copy()
        out.append(V)
    return out
NEW = []
def emit(pc, F, zn, part):
    assert zn in ZONES, zn
    NEW.extend((part, pc, np.asarray(V, float), zn) for V in F)
# ------------------------------------------------------------------ A: lift-up yoke + floor lock, bay coordinates, yoke RAISED / lock UP (the study's "secured" pose, for the face compare)
UY, YSTROKE, FORKX = -299.0, 28.0, (-337.0, -263.0); FLX, FLY, FLDROP = -290.0, -301.9, 2.3
SLEEVE_Z = (12.0, 56.0); UPR_Z = (38.0, 104.6); PIN_Z = 52.0                                       # study: sleeve 12..50, upright 30..104.6, pin 46
for c, s in C_S:
    o = -s
    emit('mr_a_sleeve', tube((c, UY, SLEEVE_Z[0]), (c, UY, SLEEVE_Z[1]), 1.4, 1.05, 12), 'enamel_dark', CART)
    for z0, z1 in ((14.0, 17.0), (26.0, 29.0)): emit('mr_a_standoff', box((c - 1.1, -303.1, z0), (c + 1.1, -300.2, z1)), 'enamel_dark', CART)        # let 0.1 into the pedal-end post
    emit('mr_a_pin', cyl((c + o * 1.2, UY, PIN_Z), (c + o * 2.6, UY, PIN_Z), 0.6, 10), 'rail', CART)                                             # spring pin knob on the sleeve
    emit('mr_a_upright', cyl((c, UY, UPR_Z[0]), (c, UY, UPR_Z[1]), 0.9, 12), 'alloy', YOKE)
emit('mr_a_pushbar', cyl((-351.2, UY, 104.0), (-248.8, UY, 104.0), 1.3, 12), 'rail', YOKE)
emit('mr_a_cross', box((-350.6, UY - 0.9, 85.7), (-249.4, UY + 0.9, 87.7)), 'alloy', YOKE)
for xf in FORKX:
    emit('mr_a_fork_arm', box((xf - 0.6, -314.8, 85.75), (xf + 0.6, UY - 0.8, 87.65)), 'alloy', YOKE)
    emit('mr_a_fork_pad', box((xf - 0.55, -311.0, 87.6), (xf + 0.55, -307.6, 90.0)), 'gasket', YOKE)                                             # under the handle tube (bottom 90.29)
    emit('mr_a_fork_prong', box((xf - 0.5, -307.2, 87.62), (xf + 0.5, -306.4, 93.6)), 'alloy', YOKE)                                             # in front of the handle tube
    emit('mr_a_fork_prong', box((xf - 0.5, -314.75, 87.62), (xf + 0.5, -314.1, 93.6)), 'alloy', YOKE)                                            # behind the front bar
emit('mr_a_lock_body', box((FLX - 2.0, -303.2, 9.6), (FLX + 2.0, -300.6, 23.0)), 'enamel_dark', CART)                                            # on the pedal-end base tube, let 0.1 in
emit('mr_a_lock_rod', cyl((FLX, FLY, 2.6), (FLX, FLY, 25.6), 0.7, 10), 'alloy', FLOCK)
emit('mr_a_lock_pad', cyl((FLX, FLY, 2.5), (FLX, FLY, 3.7), 2.0, 12), 'gasket', FLOCK)
emit('mr_a_lock_plate', box((FLX - 2.4, -303.0, 25.5), (FLX + 2.4, -298.4, 26.3)), 'rail', FLOCK)
# ---- compare with the chosen study A (authored secured on the parked cart): every piece but the three refined ones must be the study's faces
SV = np.load(j(PRE, 'data', 'pieces_A.npz')); nb = len(n0); offs = np.r_[0, np.cumsum(SV['n'])]; assert SV['isNew'][nb:].all() and not SV['isNew'][:nb].any() and np.array_equal(SV['n'][:nb], n0) and np.array_equal(SV['pts'][:offs[nb]], pts0)
sp_piece = SV['piece'].astype(str)[nb:]; sp_pts = [SV['pts'][offs[f]:offs[f + 1]].astype(float) for f in range(nb, len(SV['n']))]; REFINED = ('mr_a_sleeve', 'mr_a_upright', 'mr_a_pin'); same = {}
for pcn in sorted(set(sp_piece)):
    A_ = np.concatenate([V @ PP[:3, :3].T + PP[:3, 3] for _, pc, V, _ in NEW if pc == pcn]); S_ = np.concatenate([p for p, q in zip(sp_pts, sp_piece) if q == pcn])
    same[pcn] = bool(A_.shape == S_.shape and np.allclose(A_, S_, atol=1e-6))
assert sorted(set(sp_piece)) == sorted({pc for _, pc, _, _ in NEW}) and all(v == (k not in REFINED) for k, v in same.items()), same
# ------------------------------------------------------------------ four swivel castors (bay coordinates, trailing +Y = away from the bay dock)
TRAIL, WR, WHW = 1.5, 3.6, 1.0; WZ = 3.7
for part, (ax, ay) in CAS.items():
    emit('mrf_c_wheel_rnd', cyl((ax - WHW, ay + TRAIL, WZ), (ax + WHW, ay + TRAIL, WZ), WR, 14), 'gasket', part)                                 # the base wheel: r 3.6, 14 sides, 2 wide, z 0.19..7.21
    emit('mrf_c_axle', cyl((ax - 1.6, ay + TRAIL, WZ), (ax + 1.6, ay + TRAIL, WZ), 0.45, 6), 'alloy', part)
    for sx in (-1.0, 1.0): xa, xb = sorted((ax + sx * 1.15, ax + sx * 1.45)); emit('mrf_c_cheek', box((xa, ay + TRAIL - 0.9, 2.9), (xb, ay + TRAIL + 0.9, 7.6)), 'alloy', part)
    emit('mrf_c_crown', box((ax - 1.6, ay - 1.6, 7.5), (ax + 1.6, ay + TRAIL + 1.1, 8.0)), 'alloy', part)
    emit('mrf_c_swivel', cyl((ax, ay, 7.95), (ax, ay, 8.85), 1.7, 10), 'alloy', part)
    emit('mrf_c_kingpin', cyl((ax, ay, 8.8), (ax, ay, 9.25), 0.6, 6), 'alloy', part)                                                            # runs 0.25 into the base tube (bearing)
SWEPT = math.hypot(TRAIL + WR, WHW)                                                                                                             # radius the wheel corner describes about the swivel axis
# ------------------------------------------------------------------ rest pose: yoke lowered, floor lock set; then bay -> authored (parked)
REST = {YOKE: np.array([0.0, 0.0, -YSTROKE]), FLOCK: np.array([0.0, 0.0, -FLDROP])}
FACES = [(p, pc, (V + REST.get(p, 0.0)) @ PP[:3, :3].T + PP[:3, 3], zn) for p, pc, V, zn in NEW]
drop = (part0 == CART) & np.isin(piece0, ('mh_b_wheel_rnd', 'mh_b_stem')); keepv = np.repeat(~drop, n0)
def scene(faces):
    return {'n': np.r_[n0[~drop], [len(V) for _, _, V, _ in faces]].astype(n0.dtype), 'pts': np.concatenate([pts0[keepv]] + [V for _, _, V, _ in faces]).astype(pts0.dtype), 'part': np.r_[part0[~drop], [p for p, _, _, _ in faces]],
            'piece': np.r_[piece0[~drop], [pc for _, pc, _, _ in faces]], 'zone': np.r_[zone0[~drop], [zn for _, _, _, zn in faces]], 'isNew': np.r_[np.zeros(int((~drop).sum()), bool), np.ones(len(faces), bool)]}
np.savez_compressed(j(W, 'data', 'pieces.npz'), **scene(FACES))
now = {'n': n0, 'pts': pts0, 'part': part0, 'piece': piece0, 'zone': zone0, 'isNew': np.zeros(len(n0), bool)}; np.savez_compressed(j(W, 'data', 'pieces_now.npz'), **now); np.savez_compressed(j(W, 'route', 'data', 'pieces_now.npz'), **now)
# ---- route scene: the same, each castor replaced by the square round its swivel circle (z from the wheel bottom to the king pin top); yoke RAISED and lock UP are given by the state below
RF = [f for f in FACES if f[0] not in CAS]
for part, (ax, ay) in CAS.items(): RF += [(part, 'mrf_castor_sweep', V @ PP[:3, :3].T + PP[:3, 3], 'gasket') for V in box((ax - SWEPT, ay - SWEPT, 0.19), (ax + SWEPT, ay + SWEPT, 9.25))]
np.savez_compressed(j(W, 'route', 'data', 'pieces_A.npz'), **scene(RF))
def tr(dx, dy, dz): M = np.eye(4); M[:3, 3] = (dx, dy, dz); return M
BST = {k: {p: np.array(M, float) for p, M in v.items()} for k, v in BP['states'].items()}; RIDE = [YOKE, FLOCK] + list(CAS)
sec = dict(BST['cart_seated']); Wd = sec[CART]; assert np.allclose(Wd, PI, atol=1e-9)
sec.update({YOKE: Wd @ tr(0, 0, YSTROKE), FLOCK: Wd @ tr(0, 0, FLDROP), **{c: Wd for c in CAS}})
json.dump({'states': {'a_secured': {p: np.asarray(M).round(9).tolist() for p, M in sec.items()}}}, open(j(W, 'route', 'data', 'placements.json'), 'w', encoding='utf-8', newline='\n'), indent=1)
json.dump({'base': BASE, 'cart': {'B': BL['B'], 'lift': BL['lift'], 'parkTransform': PP.tolist(), 'group': GROUP, 'part': CART, 'latch': LAT}, 'module': {'part': MOD, 'hooks': [HKL, HKR], 'seatTravel': SEAT}, 'ride': {'A': RIDE}, 'accepted': BL['accepted'],
           'note': 'route scene of the formal A cart: castors as the squares round their swivel circles (r %.2f); a_secured = docked at the bay, pump seated, yoke raised, floor lock released' % SWEPT},
          open(j(W, 'route', 'data', 'layout.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=float)
# ------------------------------------------------------------------ split + layout
S = B.Pieces(j(W, 'data', 'pieces.npz')); tri = lambda m: int((S.n[m] - 2).sum()); cnt = lambda arr: {str(p): int(c) for p, c in zip(*np.unique(arr, return_counts=True))}
def bb(m): P = np.concatenate([S.pts[S.off[f]:S.off[f + 1]] for f in np.flatnonzero(m)]); return [[round(float(v), 2) for v in P.min(0)], [round(float(v), 2) for v in P.max(0)]]
PARTS = [CART, YOKE, FLOCK] + list(CAS)
SP = {'base': 'candidate-machinery-handover-b data/pieces.npz; every face kept in order except the dropped ones', 'study': 'preview-machinery-cart-return A (chosen)', 'studyPiecesEqual': same,
      'refinedAgainstStudy': {'mr_a_upright': 'raised bottom 38.0 (study 30.0): lowered, the upright now ends at z 10.0, above the swivelling pedal-end castor (top 8.85); the study upright reached z 2.0 and stood inside the castor swivel circle',
                              'mr_a_sleeve': 'top 56 (study 50): 18 cm of the shortened upright stay in the sleeve when raised', 'mr_a_pin': 'knob at z 52 (study 46)', 'fixedParts': 'the study part SM_TL26_PV_CartFixA is merged into SM_TL26_ServiceCart'},
      'dropped': {CART: {'pieces': ['mh_b_wheel_rnd', 'mh_b_stem'], 'faces': int(drop.sum()), 'triangles': int((n0[drop] - 2).sum())}}, 'droppedFaces': int(drop.sum()),
      'newFaces': int(S.new.sum()), 'newTriangles': tri(S.new), 'newPieces': cnt(S.part[S.new] + '/' + S.piece[S.new]),
      'parts': {p: {'faces': int((S.part == p).sum()), 'triangles': tri(S.part == p), 'baseTriangles': int((n0[part0 == p] - 2).sum()), 'newFaces': int((S.new & (S.part == p)).sum()), 'newTriangles': tri(S.new & (S.part == p)),
                    'droppedFaces': int((drop & (part0 == p)).sum()), 'zones': sorted(set(S.zone[S.part == p])), 'boundsUECm': bb(S.part == p)} for p in PARTS},
      'authoredPose': 'rest: the cart parked and latched on the end-wall dock, lift lowered, yoke lowered, floor lock set on the deck, castors trailing away from the end wall'}
SP['triangleDelta'] = sum(v['triangles'] - v['baseTriangles'] for v in SP['parts'].values())
json.dump(SP, open(j(W, 'data', 'split.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
pt = lambda p: [round(float(v), 4) + 0.0 for v in (PP @ np.array([*p, 1.0]))[:3]]
LAY = {'base': BASE, 'study': PRE, 'room': BL['room'], 'accepted': BL['accepted'], 'cart': {'B': BL['B'], 'lift': BL['lift'], 'parkTransform': PP.tolist(), 'group': GROUP, 'part': CART, 'latch': LAT}, 'module': {'part': MOD, 'hooks': [HKL, HKR], 'seatTravel': SEAT},
       'formalParts': {'cart': CART, 'yoke': YOKE, 'floorLock': FLOCK, 'castors': list(CAS), 'ride': RIDE, 'list': PARTS},
       'yoke': {'uprightsX': [c for c, _ in C_S], 'uprightY': UY, 'stroke': YSTROKE, 'pushBar': {'y': UY, 'zRaised': 104.0, 'zLowered': 104.0 - YSTROKE, 'x': [-351.2, -248.8], 'r': 1.3}, 'forksX': list(FORKX), 'uprightZRaised': list(UPR_Z),
                'uprightZLowered': [UPR_Z[0] - YSTROKE, UPR_Z[1] - YSTROKE], 'sleeveZ': list(SLEEVE_Z), 'engagedRaisedCm': SLEEVE_Z[1] - UPR_Z[0], 'pinZ': PIN_Z,
                'forkGrips': 'the pump pull handle (tube r 1.8 at y %.1f, z 92) and the front bar behind it: pad 0.29 under the tube, front prong 0.3 in front of the tube, rear prong 0.4 behind the bar' % (-341.6 + SEAT)},
       'floorLock': {'at': [FLX, FLY], 'drop': FLDROP, 'padZ': {'set': [2.5 - FLDROP, 3.7 - FLDROP], 'released': [2.5, 3.7]}, 'plate': 'yellow foot plate on the plunger, beside the latch pedal (x -304..-296)'},
       'castor': {'axisBay': {k: list(v) for k, v in CAS.items()}, 'axisAuthored': {k: pt((v[0], v[1], 0.0))[:2] for k, v in CAS.items()}, 'trail': TRAIL, 'wheelR': WR, 'wheelWidth': 2 * WHW, 'wheelCentreZ': WZ, 'sweptRadius': round(SWEPT, 3), 'top': 9.25,
                  'authoredTrail': 'bay +Y (towards the pedal end) = world +X on the parked cart: away from the end wall, as after pushing the cart home', 'rideHeight': 'unchanged: wheel r 3.6, centre z 3.7, so the cones stay at z 22'},
       'own': {'raise': {YOKE: tr(0, 0, YSTROKE).tolist()}, 'release': {FLOCK: tr(0, 0, FLDROP).tolist()}}, 'frameNote': 'yoke / floorLock / castor numbers are in bay coordinates (cart docked); the saved pieces are in the authored frame (parked): authored = parkTransform x bay'}
json.dump(LAY, open(j(W, 'data', 'layout.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=float)
print('MRF_BUILD', json.dumps({'dropped': SP['dropped'][CART], 'newTriangles': SP['newTriangles'], 'delta': SP['triangleDelta'], 'swept': round(SWEPT, 3)})); print(json.dumps({p.replace('SM_TL26_', ''): (v['triangles'], v['boundsUECm']) for p, v in SP['parts'].items()})); print('study pieces equal', same)
