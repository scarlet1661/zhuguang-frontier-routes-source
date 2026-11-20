# MAIN708 (Claude): slewing heel support for the 砾环 yard crane (belt_mine/reuse02, MAIN701 private mesh). Fixed column = mast faces 48-59;
# rotating upper seat = turret 444-467 (hexagon r 2, z 37.15-39.25) with boom 468-479, rope 480-491, hook 492-503 and the MAIN701 truss;
# slew axis = vertical through site (-32, -71). The lower chord used to start in the fixed mast corner; here it starts at a pin on the SAME chord
# axis at r = 4.0 m, carried by a bracket fixed to the upper seat: an outrigger anchored inside the turret / boom heel above the x -32 beam top
# (z >= 37.55), two cheek plates outside the beam's sweep, and the pin. Diagonals, the closing member and the chord beyond the pin are unchanged.
# Checks (all rotating parts share ONE transform R(dtheta) about the axis): joints at parked -43.60, pick -150, place -115.7; minimum clearance of
# the NEW faces to the fixed mast and the x -32 beam along the checked arc -150 .. -115.7 (exact point-to-box on <= 2 cm surface samples, 0.05 deg
# steps; bound = sample half-diagonal + r_max * dtheta / 2); the expected joint contacts listed apart.
# Usage: python a1_heel.py <MAIN701 source dir> <MAIN701 fbx> <params.json> <out dir>
import sys, os, json, math
import numpy as np
SRC, FBX701, PJ, OUT = sys.argv[1:5]; os.makedirs(OUT, exist_ok=True); sys.dont_write_bytecode = True; sys.path.insert(0, SRC); import c0_common as C
PRM = json.load(open(PJ)); AX = np.array([-32.0, -71.0]); TH0 = math.degrees(math.atan2(-40.0, 42.0))
Y = C.Yard(FBX701); P = Y.P.copy(); MAT = Y.MAT.copy()                                      # 972 faces: 0-899 LOD2, 900-923 lower chord + closing, 924-971 diagonals
FIX_MAST = list(range(48, 60)); ROT_OLD = list(range(444, 504)) + list(range(900, 972))
# beam box = the yard faces lying inside [-32.5, -131.6, 36.25] .. [-31.5, -70.4, 37.45]
BLO, BHI = np.array([-32.5, -131.6, 36.25]), np.array([-31.5, -70.4, 37.45]); MLO, MHI = P[48:60].reshape(-1, 3).min(0), P[48:60].reshape(-1, 3).max(0)
inbox = lambda T, lo, hi: np.all((T >= lo - 1e-3) & (T <= hi + 1e-3), axis=(1, 2))
BEAM = [int(i) for i in np.flatnonzero(inbox(P[:900], BLO, BHI))]
# ---- truss frame (MAIN701 b1): boom axis, truss plane
H = np.array([-32.0, -71.0, 38.45]); T_ = np.array([10.0, -111.0, 48.85]); ax = (T_ - H) / np.linalg.norm(T_ - H)
hz = np.array([ax[0], ax[1], 0.0]); hz /= np.linalg.norm(hz); side = np.cross(hz, [0, 0, 1.0]); side /= np.linalg.norm(side)
L0 = np.array([-30.95, -72.05, 32.0]); L1 = np.array([3.785, -105.081, 43.298]); dL = L1 - L0
rr = lambda p: float(np.hypot(p[0] - AX[0], p[1] - AX[1]))
u = 0.0
for _ in range(60): u -= (rr(L0 + dL * u) - PRM['pinR']) / ((rr(L0 + dL * (u + 1e-6)) - rr(L0 + dL * u)) / 1e-6)
PIN = L0 + dL * u                                                                                 # pin centre on the existing chord axis
radial = np.r_[(PIN[:2] - AX) / np.linalg.norm(PIN[:2] - AX), 0.0]; tang = np.cross([0, 0, 1.0], radial)  # horizontal frame of the bracket
TRI, GRP, SLOT = [], [], []
def hexa(V, g, s):
    V = [np.array(v, float) for v in V]; c = sum(V) / 8
    for f in [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [2, 3, 7, 6], [3, 0, 4, 7], [1, 2, 6, 5]]:
        q = [V[i] for i in f]
        if np.dot(np.cross(q[1] - q[0], q[2] - q[0]), sum(q) / 4 - c) < 0: q = q[::-1]
        TRI.extend([[q[0], q[1], q[2]], [q[0], q[2], q[3]]]); GRP.extend([g, g]); SLOT.extend([s, s])
def rbox(r0, r1, t0, t1, z0, z1, g, s):                                                             # box in the bracket frame (radial r from the axis, tangential t)
    O = np.r_[AX, 0.0]; pt = lambda r, t, z: O + radial * r + tang * t + np.array([0, 0, z])
    hexa([pt(r0, t0, z0), pt(r1, t0, z0), pt(r1, t1, z0), pt(r0, t1, z0), pt(r0, t0, z1), pt(r1, t0, z1), pt(r1, t1, z1), pt(r0, t1, z1)], g, s)
B = PRM['bracket']; zp = float(PIN[2])
rbox(B['outR'][0], B['outR'][1], -B['halfW'], B['halfW'], B['outZ'][0], B['outZ'][1], 'outrigger', 0)                       # anchored in the turret / boom heel
for sgn in (1, -1):
    t0, t1 = sorted((sgn * B['cheekT'][0], sgn * B['cheekT'][1]))
    rbox(B['cheekR'][0], B['cheekR'][1], t0, t1, zp - B['cheekBelowPin'], B['outZ'][0] + B['cheekIntoOutrigger'], 'cheek', 0)   # hangers
rbox(PRM['pinR'] - B['pinHalf'], PRM['pinR'] + B['pinHalf'], -B['pinT'], B['pinT'], zp - B['pinHalf'], zp + B['pinHalf'], 'pin', 0)   # pin heads stand 5 cm proud of the cheeks
# new lower chord pin -> L1 (same axis, same section and frame as MAIN701), start 0.25 m behind the pin centre so it ends inside the pin
def beam_box(p0, p1, w, d, g, s, e0=0.0, e1=0.0):
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float); a = p1 - p0; L = np.linalg.norm(a); a /= L; p0 = p0 - a * e0; p1 = p1 + a * e1
    s_ = side - a * (side @ a); s_ /= np.linalg.norm(s_); uu = np.cross(a, s_); c = (p0 + p1) / 2; ha = np.linalg.norm(p1 - p0) / 2
    V = [c + sx * a * ha + sy * s_ * w / 2 + sz * uu * d / 2 for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    for f in [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]:
        q = [V[i] for i in f]
        if np.dot(np.cross(q[1] - q[0], q[2] - q[0]), sum(q) / 4 - c) < 0: q = q[::-1]
        TRI.extend([[q[0], q[1], q[2]], [q[0], q[2], q[3]]]); GRP.extend([g, g]); SLOT.extend([s, s])
beam_box(PIN, L1, 1.2, 1.2, 'lowerChord', 1, 0.0, 0.6)                                                  # same end extension as MAIN701 (depth / 2)
NEW = np.array(TRI); NG = np.array(GRP); NS = np.array(SLOT)
# the MAIN701 lower chord 900-911 (L0 -> L1) is replaced; 912-923 (closing member) and 924-971 (diagonals) stay
old_chord = list(range(900, 912)); keep_truss = list(range(912, 972))
assert np.allclose(np.cross(L1 - L0, (P[900:912].reshape(-1, 3).mean(0) - L0)) @ np.cross(L1 - L0, (P[900:912].reshape(-1, 3).mean(0) - L0)), 0, atol=1e-2), 'old chord faces are not the L0-L1 box'
# ---- transforms
def Rz(dth):
    a = math.radians(dth); c, s = math.cos(a), math.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])
def rot(X, dth): Xc = X - np.r_[AX, 0.0]; return Xc @ Rz(dth).T + np.r_[AX, 0.0]
POSES = {'parked': TH0, 'pick_minus150': -150.0, 'place_minus115p7': -115.7}
def pbox(X, lo, hi): q = np.maximum(np.maximum(lo - X, 0), X - hi); return np.linalg.norm(q, axis=-1)
TUR = P[444:468]; BOOM = P[468:480]
# turret as a convex prism: inside test via half-planes of the hexagon + z
hexv = np.unique(TUR.reshape(-1, 3)[:, :2].round(4), axis=0); hexv = hexv[np.hypot(hexv[:, 0] + 32, hexv[:, 1] + 71) > 1.0]
ang = np.arctan2(hexv[:, 1] + 71, hexv[:, 0] + 32); hexv = hexv[np.argsort(ang)]
def in_turret(X):                                                                                # X in the parked frame
    ok = (X[:, 2] >= 37.15) & (X[:, 2] <= 39.25)
    for k in range(len(hexv)):
        a, b = hexv[k], hexv[(k + 1) % len(hexv)]; n = np.array([b[1] - a[1], -(b[0] - a[0])]); n = n if n @ (np.array([-32, -71]) - a) < 0 else -n
        ok &= ((X[:, :2] - a) @ n) <= 1e-9
    return ok
# joints: J1 = outrigger anchor (its inner end centre, inside the turret); J2 = pin centre = chord start axis point
OR = B['outR']; J1 = np.r_[AX, 0.0] + radial * (OR[0] + 0.05) + np.array([0, 0, (B['outZ'][0] + B['outZ'][1]) / 2]); J2 = PIN.copy()
joints = {}
for nm, th in POSES.items():
    dth = th - TH0; j1, j2 = rot(J1[None], dth)[0], rot(J2[None], dth)[0]; tur = rot(TUR.reshape(-1, 3), dth)
    # the same transform applied to the turret: is the anchor still inside it?  (compare in the parked frame by inverse rotation)
    back = rot(j1[None], -dth); inside = bool(in_turret(back)[0])
    chord = rot(NEW[NG == 'lowerChord'].reshape(-1, 3), dth); pinb = rot(NEW[NG == 'pin'].reshape(-1, 3), dth)
    joints[nm] = {'azimuthDeg': round(th, 4), 'J1_outriggerAnchor': j1.round(4).tolist(), 'J1_insideTurretSameTransform': inside,
                  'J2_pinCentre': j2.round(4).tolist(), 'J2_onChordAxis_distM': float(np.linalg.norm(np.cross(rot(L1[None], dth)[0] - j2, j2 - rot(PIN[None], dth)[0]))),
                  'J2_toAxisR': round(float(np.hypot(*(j2[:2] - AX))), 4)}
# ---- clearance of NEW faces to the fixed mast / beam along the arc -150 .. -115.7
def sample(T, h):
    out = []
    for t in T:
        a, b, c = t; e1, e2 = b - a, c - a; n1 = max(1, int(math.ceil(np.linalg.norm(e1) / h))); n2 = max(1, int(math.ceil(np.linalg.norm(e2) / h)))
        s, w = np.meshgrid(np.linspace(0, 1, n1 + 1), np.linspace(0, 1, n2 + 1), indexing='ij'); m = s + w <= 1 + 1e-12; out.append(a + s[m][:, None] * e1 + w[m][:, None] * e2)
    return np.concatenate(out)
H_ = PRM['sampleM']; near = []; far = []
for g in ('outrigger', 'cheek', 'pin'): near.append((g, sample(NEW[NG == g], H_)))
CH = NEW[NG == 'lowerChord']; cs = sample(CH, H_ * 2.5)
cr_ = np.hypot(cs[:, 0] - AX[0], cs[:, 1] - AX[1]); near.append(('lowerChord_r<12', cs[cr_ < 12])); far.append(('lowerChord_r>=12', cs[cr_ >= 12]))
def arc_min(pts, lo, hi, a0, a1, step):
    best = (1e9, None, None)
    for th in np.arange(a0, a1 + 1e-9, step):
        X = rot(pts, th - TH0); d = pbox(X, lo, hi); i = int(np.argmin(d))
        if d[i] < best[0]: best = (float(d[i]), round(float(th), 3), X[i].round(4).tolist())
    return best
STEP = PRM['arcStepDeg']; rmax = 0.0; res = {}
for g, pts in near + far:
    rmax = max(rmax, float(np.hypot(pts[:, 0] - AX[0], pts[:, 1] - AX[1]).max()))
    hb = H_ * (2.5 if g.startswith('lowerChord') else 1.0)
    for nm, (lo, hi) in {'mast': (MLO, MHI), 'beamXminus32': (BLO, BHI)}.items():
        d, th, X = arc_min(pts, lo, hi, -150.0, -115.7, STEP); rpt = float(np.hypot(X[0] - AX[0], X[1] - AX[1]))
        res.setdefault(nm, {})[g] = {'minM': round(d, 4), 'atDeg': th, 'point': X, 'bound': round(hb * math.sqrt(2) / 2 + rpt * math.radians(STEP) / 2, 4), 'certainLowerM': round(d - hb * math.sqrt(2) / 2 - rpt * math.radians(STEP) / 2, 4)}
# three poses explicitly
pose_clear = {}
for nm, th in POSES.items():
    allp = np.concatenate([p for _, p in near]); X = rot(allp, th - TH0)
    pose_clear[nm] = {'mastM': round(float(pbox(X, MLO, MHI).min()), 4), 'beamM': round(float(pbox(X, BLO, BHI).min()), 4)}
# the full parked -> pick counter-clockwise path (for information)
ccw = {}
for nm, (lo, hi) in {'mast': (MLO, MHI), 'beamXminus32': (BLO, BHI)}.items():
    allp = np.concatenate([p for _, p in near]); d1 = arc_min(allp, lo, hi, TH0, 180.0, 0.25); d2 = arc_min(allp, lo, hi, -180.0, -150.0, 0.25)
    ccw[nm] = min(d1, d2)[:2]
# expected joint contacts (rotating with rotating), each as overlap depth / embed
exp = {'outrigger_in_turret_and_boomHeel': 'outrigger r %.2f..%.2f, z %.2f..%.2f: inner %.2f m inside the turret hexagon (r <= 1.73..2.0); top inside the boom heel box' % (OR[0], OR[1], *B['outZ'], 2.0 - OR[0]),
       'cheeks_into_outrigger_m': B['cheekIntoOutrigger'], 'pin_through_cheeks': 'pin spans t +-%.2f through both cheeks (t %.2f..%.2f)' % (B['pinT'], *B['cheekT']),
       'lowerChord_on_pin': 'chord box (1.2 x 1.2 m) ends with its end plate on the pin centre between the cheeks; the pin block (+-%.2f m) passes through the chord end' % B['pinHalf'], 'chord_end_unchanged': 'end at L1 + 0.6 m into the closing member, as MAIN701'}
# other fixed yard parts near the bracket (information): min distance at the three poses to any fixed LOD2 face within 6 m of the axis
fixed_ids = [i for i in range(900) if i not in range(444, 504)]; cf = P[fixed_ids].mean(1); nearf = [fixed_ids[k] for k in np.flatnonzero(np.hypot(cf[:, 0] + 32, cf[:, 1] + 71) < 8)]
rep = {'axisSiteM': [-32.0, -71.0], 'axisUeCm': [-3200.0, -7100.0], 'parkedAzimuthDeg': TH0, 'fixedColumnFaces': FIX_MAST, 'beamFaces': BEAM, 'beamBox': [BLO.tolist(), BHI.tolist()], 'mastBox': [MLO.round(3).tolist(), MHI.round(3).tolist()],
       'rotatingFaces_MAIN701': {'turret': [444, 467], 'boom': [468, 479], 'rope': [480, 491], 'hook': [492, 503], 'closingMember': [912, 923], 'diagonals': [924, 971]}, 'replacedFaces': old_chord,
       'pin': {'siteM': PIN.round(4).tolist(), 'r': PRM['pinR'], 'u_onOldChord': round(u, 6)}, 'oldHeelSiteM': L0.tolist(),
       'newTris': int(len(NEW)), 'byGroup': {g: int((NG == g).sum()) for g in sorted(set(NG))}, 'joints': joints, 'clearanceArc': res, 'clearanceAtPoses': pose_clear, 'ccwParkedToPick_info': ccw,
       'expectedJointContacts': exp, 'fixedFacesWithin8mOfAxis': nearf, 'arcStepDeg': STEP, 'sampleM': H_}
np.savez_compressed(os.path.join(OUT, 'heel.npz'), NEW=NEW, NG=NG, NS=NS, PIN=PIN)
json.dump(rep, open(os.path.join(OUT, 'heel.json'), 'w'), indent=1); print('HEEL_OK', json.dumps({k: rep[k] for k in ('pin', 'byGroup', 'joints', 'clearanceArc', 'clearanceAtPoses', 'ccwParkedToPick_info', 'beamFaces', 'fixedFacesWithin8mOfAxis')}))
