# ART-SHIP-C03 cargo lift support candidate-p2 (Claude, MAIN455): the single definition. Pure Python + numpy, designed directly in ship UE cm.
# A two-stage scissor on each side of the lift, between the carriage (top) and the platform (bottom), driven only by the existing cargo_lift t:
# it stays folded inside the side beam while the carriage slides (t 0..0.5) and opens as the platform lowers (t 0.5..1).
# Left and right move identically (the motion is in the Y-Z plane), so each moving element is one FBX holding both sides: 8 parts.
# Nothing existing is changed; staging-p0, candidate-p1-mechanisms and candidate-p1-mechanisms-r1 are read only.
# Usage: python s2_layout.py <游戏 root> <work dir>
import sys, os, json, math, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); from tri_kit import tri_of, xform, pairs
ROOT, W = sys.argv[1:3]; SHIP = os.path.dirname(HERE); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8'))
PK = {'staging-p0': '285b7b653796fc5c333f462b52f80d64265f29bd272f60c0dce01c880a1f9fa6', 'candidate-p1-mechanisms': 'eaf6cb6bc0d0b5b0f2c308746d4eb89bcac5588b40480f49e5f95609d064f55f', 'candidate-p1-mechanisms-r1': '319d288f610bdca9b02a90c6f5c1cd3e19eb906786c5bcf69c9ea0b55fefa1f7'}
for k, want in PK.items():
    assert sha(os.path.join(SHIP, k, 'SHA256SUMS.txt')) == want, k
    for l in open(os.path.join(SHIP, k, 'SHA256SUMS.txt'), encoding='utf-8'): h, f = l.rstrip('\n').split('  ', 1); assert sha(os.path.join(SHIP, k, f.replace('/', os.sep))) == h, f
CONP = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', 'ArtContracts', 'ART-SHIP-C03-lift-support-main455.json'); CT = jl(CONP); B = CT['bands']; BUD = CT['budget']
assert CT['delivery'] == 'candidate-p2-lift-support' and CT['source'] == 'source-p2-lift-support' and CT['basePackage']['sha256'] == PK['candidate-p1-mechanisms-r1'] and B == {'leftX': [-886, -866], 'rightX': [-654, -634], 'stowedY': [-440, -240], 'stowedZ': [-30, -22], 'carriageShiftY': -260, 'platformLowerZ': -230} and BUD['newPartsMax'] == 12 and BUD['trianglesTotalMax'] == 1800 and BUD['slots'] == ['mat_0003', 'mat_0000']
L0 = jl(os.path.join(SHIP, 'staging-p0', 'data', 'layout.json')); M0P = os.path.join(SHIP, 'staging-p0', 'data', 'mechanisms.json'); M0 = jl(M0P)['mechanisms']; M1 = jl(os.path.join(SHIP, 'candidate-p1-mechanisms', 'data', 'm1.json')); MP1P = os.path.join(SHIP, 'candidate-p1-mechanisms', 'data', 'mechanisms-p1.json'); MP1 = jl(MP1P); M2 = jl(os.path.join(SHIP, 'candidate-p1-mechanisms-r1', 'data', 'm2.json'))
assert sha(M0P) == CT['originalMechanisms']['sha256'] and sha(MP1P) == CT['mechanisms']['sha256']
LIFT = next(m for m in M0 if m['id'] == 'cargo_lift'); DOOR = next(m for m in M0 if m['id'] == 'cargo_door_aft'); assert LIFT['slideUECm'] == [0, -260.0, 0] and LIFT['lowerUECm'] == [0, 0, -230.0] and LIFT['partTransforms']['SM_C03_CargoLift_Platform']['midAt'] == 0.5
# ------------------------------------------------------------------ design constants (left side; the right side is the mirror about the platform centre X -760)
XC = -760.0; YF = -436.0; ARM = 190.0; ZT = -23.3; ZB = -27.7; H0 = 2.2; HB = 0.9; PIN = 0.6; SLIDE, LOWER = 260.0, 230.0
LA = (-884.0, -882.0); LB = (-881.2, -879.2); LC = (-877.6, -872.6); SHOE = (-878.4, -877.65); TAB_END = -870.05      # X layers: arm layer A, arm layer B, rail layer, slider shoe, tab end (0.05 cm short of the platform side face at -870)
TH0 = math.asin(H0 / ARM); W0 = ARM * math.cos(TH0); ZM = ZT - H0
clamp = lambda v: max(0.0, min(1.0, v)); U = lambda t: clamp((t - 0.5) / 0.5); S = lambda t: SLIDE * clamp(t / 0.5); HT = lambda t: H0 + (LOWER / 2) * U(t); TH = lambda t: math.asin(HT(t) / ARM); WT = lambda t: ARM * math.cos(TH(t))
# ------------------------------------------------------------------ pieces: convex prisms along X from a (y, z) outline
PIECES = []
def prism(file, name, x0, x1, outline, kind='body'):
    for xa, xb in ((x0, x1), (2 * XC - x1, 2 * XC - x0)):                       # left, then the mirrored right copy
        n = len(outline); V = [(xa, y, z) for y, z in outline] + [(xb, y, z) for y, z in outline]; F = [list(range(n)), list(range(n, 2 * n))] + [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]; c = np.mean(V, 0); out = []
        for f in F:
            nrm = np.cross(np.subtract(V[f[1]], V[f[0]]), np.subtract(V[f[2]], V[f[0]])); m = np.mean([V[i] for i in f], 0); out.append(f if np.dot(nrm, m - c) > 0 else f[::-1])
        PIECES.append({'file': file, 'name': '%s_%s' % (name, 'L' if xa == x0 else 'R'), 'kind': kind, 'V': [[round(float(c2), 5) for c2 in v] for v in V], 'F': out, 'woundOutwardIn': 'UE'})
rect = lambda y0, y1, z0, z1: [(y0, z0), (y1, z0), (y1, z1), (y0, z1)]
def bar(p, q):                                                                # stadium outline between two pin centres, half height HB, round ends (4 segments each)
    d = np.subtract(q, p); a0 = math.atan2(d[1], d[0]); o = []
    for c, a in ((q, a0 - math.pi / 2), (p, a0 + math.pi / 2)): o += [(c[0] + HB * math.cos(a + math.pi * k / 4), c[1] + HB * math.sin(a + math.pi * k / 4)) for k in range(5)]
    return o
octa = lambda c, r=PIN: [(c[0] + r * math.cos(math.pi * (k + .5) / 4), c[1] + r * math.sin(math.pi * (k + .5) / 4)) for k in range(8)]
F_ = 'SM_C03_CargoLift_Support'; pTF, pTS, pBF, pBS = (YF, ZT), (YF + W0, ZT), (YF, ZB), (YF + W0, ZB); pMF, pMS = (YF, ZM), (YF + W0, ZM); mid = lambda a, b: ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
prism(F_ + 'Mount', 'lift_support_mount_dark', LC[0], LC[1], rect(-438.5, -241.5, ZT - 1.0, ZT + 1.0))                         # top rail, fixed in the carriage side beam
prism(F_ + 'Rail', 'lift_support_rail_dark', LC[0], LC[1], rect(-438.5, -241.5, ZB - 1.0, ZB + 1.0))                           # bottom rail, fixed to the platform edge by three tabs
for i, yc in enumerate((-420.0, -340.0, -260.0)): prism(F_ + 'Rail', 'lift_support_rail_tab%d_dark' % i, LC[1] - 0.4, TAB_END, rect(yc - 8, yc + 8, ZB - 0.8, ZB + 0.8))
for f, pp in ((F_ + 'SliderTop', pTS), (F_ + 'SliderBottom', pBS)):
    prism(f, 'lift_support_shoe', SHOE[0], SHOE[1], rect(pp[0] - 4, pp[0] + 4, pp[1] - 1.0, pp[1] + 1.0)); prism(f, 'lift_support_slider_pin', (LB[0] if pp is pTS else LA[0]), SHOE[0] + 0.3, octa(pp), 'pin')
prism(F_ + 'Arm1A', 'lift_support_arm', LA[0], LA[1], bar(pTF, pMS)); prism(F_ + 'Arm1A', 'lift_support_pin_top_fixed', LA[0], LC[0] + 0.5, octa(pTF), 'pin'); prism(F_ + 'Arm1A', 'lift_support_pin_centre', LA[0], LB[1], octa(mid(pTF, pMS)), 'pin')
prism(F_ + 'Arm1B', 'lift_support_arm', LB[0], LB[1], bar(pTS, pMF)); prism(F_ + 'Arm1B', 'lift_support_pin_mid', LA[0], LB[1], octa(pMF), 'pin')
prism(F_ + 'Arm2A', 'lift_support_arm', LA[0], LA[1], bar(pBS, pMF)); prism(F_ + 'Arm2A', 'lift_support_pin_centre', LA[0], LB[1], octa(mid(pBS, pMF)), 'pin')
prism(F_ + 'Arm2B', 'lift_support_arm', LB[0], LB[1], bar(pBF, pMS)); prism(F_ + 'Arm2B', 'lift_support_pin_bottom_fixed', LB[0], LC[0] + 0.5, octa(pBF), 'pin'); prism(F_ + 'Arm2B', 'lift_support_pin_mid', LA[0], LB[1], octa(pMS), 'pin')
FILES = sorted({p['file'] for p in PIECES}); SLOT = {f: 'mat_0000' if f.endswith(('Mount', 'Rail')) else 'mat_0003' for f in FILES}; TRIS = {f: sum(len(fc) - 2 for p in PIECES if p['file'] == f for fc in p['F']) for f in FILES}
# ------------------------------------------------------------------ kinematics: parent, local matrix, ship matrix as functions of the cargo_lift t
def T(dx=0, dy=0, dz=0): M = np.eye(4); M[:3, 3] = (dx, dy, dz); return M
def RX(c, phi):                                                               # turn by phi (radians) in the Y-Z plane about the X-parallel axis through c = (y, z): y' = yc + dy cos - dz sin, z' = zc + dy sin + dz cos
    M = np.eye(4); cs, sn = math.cos(phi), math.sin(phi); M[1, 1], M[1, 2], M[2, 1], M[2, 2] = cs, -sn, sn, cs; M[1, 3] = c[0] - cs * c[0] + sn * c[1]; M[2, 3] = c[1] - sn * c[0] - cs * c[1]; return M
PARENT = {F_ + 'Mount': 'SM_C03_CargoLift_Carriage', F_ + 'SliderTop': 'SM_C03_CargoLift_Carriage', F_ + 'Arm1A': 'SM_C03_CargoLift_Carriage', F_ + 'Arm1B': F_ + 'SliderTop',
          F_ + 'Rail': 'SM_C03_CargoLift_Platform', F_ + 'SliderBottom': 'SM_C03_CargoLift_Platform', F_ + 'Arm2B': 'SM_C03_CargoLift_Platform', F_ + 'Arm2A': F_ + 'SliderBottom'}
def local(f, t):
    d = TH(t) - TH0; k = f[len(F_):]
    return {'Mount': T(), 'Rail': T(), 'SliderTop': T(dy=WT(t) - W0), 'SliderBottom': T(dy=WT(t) - W0), 'Arm1A': RX(pTF, -d), 'Arm1B': RX(pTS, d), 'Arm2B': RX(pBF, d), 'Arm2A': RX(pBS, -d)}[k]
def ship(f, t):
    if f == 'SM_C03_CargoLift_Carriage': return T(dy=-S(t))
    if f == 'SM_C03_CargoLift_Platform': return T(dy=-S(t), dz=-LOWER * U(t))
    return ship(PARENT[f], t) @ local(f, t)
for k, key in ((0.0, 't0'), (0.5, 'tMid'), (1.0, 't1')):                      # my carriage / platform functions are the frozen staging-p0 matrices at their keys
    for part in ('SM_C03_CargoLift_Carriage', 'SM_C03_CargoLift_Platform'): assert np.allclose(ship(part, k), LIFT['partTransforms'][part][key], atol=1e-9), (part, key)
def joints(t):                                                                # each joint as seen from the two parts it connects; the largest mismatch is the 'not disconnected' proof
    P = lambda f, p: (ship(f, t) @ np.array([0.0, p[0], p[1], 1.0]))[1:3]; J = [('top fixed', F_ + 'Mount', pTF, F_ + 'Arm1A', pTF), ('top slider', F_ + 'SliderTop', pTS, F_ + 'Arm1B', pTS), ('centre 1', F_ + 'Arm1A', mid(pTF, pMS), F_ + 'Arm1B', mid(pTS, pMF)),
        ('mid fixed side', F_ + 'Arm1B', pMF, F_ + 'Arm2A', pMF), ('mid slider side', F_ + 'Arm1A', pMS, F_ + 'Arm2B', pMS), ('centre 2', F_ + 'Arm2A', mid(pBS, pMF), F_ + 'Arm2B', mid(pBF, pMS)), ('bottom fixed', F_ + 'Rail', pBF, F_ + 'Arm2B', pBF), ('bottom slider', F_ + 'SliderBottom', pBS, F_ + 'Arm2A', pBS)]
    return {n: float(np.linalg.norm(P(a, pa) - P(b, pb))) for n, a, pa, b, pb in J}
JOINT_PAIRS = [(F_ + 'Mount', F_ + 'Arm1A'), (F_ + 'SliderTop', F_ + 'Arm1B'), (F_ + 'Arm1A', F_ + 'Arm1B'), (F_ + 'Arm1B', F_ + 'Arm2A'), (F_ + 'Arm1A', F_ + 'Arm2B'), (F_ + 'Arm2A', F_ + 'Arm2B'), (F_ + 'Rail', F_ + 'Arm2B'), (F_ + 'SliderBottom', F_ + 'Arm2A'), (F_ + 'SliderTop', F_ + 'Mount'), (F_ + 'SliderBottom', F_ + 'Rail')]
# ------------------------------------------------------------------ sweep: support bodies and pins against everything near the lift, and against each other
TS = [0.025 * i for i in range(20)] + [0.5 + 0.5 * i / 200 for i in range(201)]; NEAR = 6.0; OBS = {}
def TR(pcs, both=False): pcs = list(pcs); return np.concatenate([tri_of(p['V'], p['F'], both=both) for p in pcs]) if pcs else np.zeros((0, 3, 3))
BODY = {f: TR(p for p in PIECES if p['file'] == f and p['kind'] == 'body') for f in FILES}; PINS = {f: TR(p for p in PIECES if p['file'] == f and p['kind'] == 'pin') for f in FILES}; ALL = {f: TR(p for p in PIECES if p['file'] == f) for f in FILES}
def near_lift(T_): return T_[(T_[..., 0].max(1) > -960) & (T_[..., 0].min(1) < -560) & (T_[..., 1].min(1) < -180) & (T_[..., 2].min(1) < 60)]
P0P = lambda file, pred=lambda n: True: TR((p for p in L0['pieces'] if p['file'] == file and pred(p['name'])), both=True)
STATIC = {'SM_C03_Hull (with the aft sill)': near_lift(TR(M1['hull']['pieces'], both=True)), 'SM_C03_Interior (r1)': near_lift(TR(M2['interiorPieces'], both=True)), 'SM_C03_Deck': near_lift(P0P('SM_C03_Deck')),
          'SM_C03_CargoDoor_Aft open': xform(DOOR['partTransforms']['SM_C03_CargoDoor_Aft']['t1'], P0P('SM_C03_CargoDoor_Aft')), 'SM_C03_CargoDoor_Aft closed': P0P('SM_C03_CargoDoor_Aft')}
RAMP = {r['file']: (r, TR(p for p in M1['pieces'] if p['file'] == r['file'])) for r in MP1['liftRamps']['ramps'].values()}; PLAT = P0P('SM_C03_CargoLift_Platform'); BEAMS = P0P('SM_C03_CargoLift_Carriage', lambda n: n.startswith('lift_beam')); BRIDGE = P0P('SM_C03_CargoLift_Carriage', lambda n: n == 'lift_bridge_plate')
RES = {};
def note(k, r, t):
    e = RES.setdefault(k, {'hits': 0, 'min': NEAR}); e['hits'] += r[0]
    if r[1] < e['min']: e['min'] = r[1]; e['atT'] = round(t, 4)
ext = {'x': [1e9, -1e9], 'zTop': -1e9, 'belowPlatformBottom': -1e9, 'yOut': -1e9, 'aboveGround': 1e9}; JERR = 0.0; beam_hits = 0
for t in TS:
    MS = {f: ship(f, t) for f in FILES}; Tc, Tp = ship('SM_C03_CargoLift_Carriage', t), ship('SM_C03_CargoLift_Platform', t); A = {f: xform(MS[f], ALL[f]) for f in FILES}; Bd = {f: xform(MS[f], BODY[f]) for f in FILES}; Pn = {f: xform(MS[f], PINS[f]) for f in FILES if len(PINS[f])}
    JERR = max(JERR, max(joints(t).values()))
    for name in ('SM_C03_Hull (with the aft sill)', 'SM_C03_Interior (r1)'):   # observation only: the FROZEN carriage beams against the hull and the liner (not part of this package)
        r = pairs(xform(Tc, BEAMS), STATIC[name]); o = OBS.setdefault(name, {'hits': 0, 'tFrom': None, 'tTo': None})
        if r[0]: o['hits'] += r[0]; o['tFrom'] = round(t, 3) if o['tFrom'] is None else o['tFrom']; o['tTo'] = round(t, 3)
    for f in FILES:
        for name, st in STATIC.items():
            if ('closed' in name and t > 0) or ('open' in name and t == 0): continue      # the door is closed only at lift t = 0 and fully open whenever the carriage moves
            note('support vs ' + name, pairs(A[f], st), t)
        note('support vs SM_C03_CargoLift_Platform', pairs(A[f], xform(Tp, PLAT)), t); note('support vs carriage bridge plate', pairs(A[f], xform(Tc, BRIDGE)), t); beam_hits += pairs(A[f], xform(Tc, BEAMS))[0]
        for rf, (r, rt) in RAMP.items():
            par = Tp if 'Ground' in rf else Tc; states = [0.0] + ([1.0] if (t == 1.0 if 'Ground' in rf else t == 0.0) else [])
            for st in states: note('support vs %s %s' % (rf, 'down' if st else 'upright'), pairs(A[f], xform(par @ np.array(r['localToParent']['%.2f' % st]), rt)), t)
        V = A[f].reshape(-1, 3); ext['x'] = [min(ext['x'][0], float(np.minimum(V[:, 0], 2 * XC - V[:, 0]).min())), max(ext['x'][1], float(np.minimum(V[:, 0], 2 * XC - V[:, 0]).max()))]; ext['zTop'] = max(ext['zTop'], float(V[:, 2].max()))
        ext['belowPlatformBottom'] = max(ext['belowPlatformBottom'], float((-30.0 - LOWER * U(t)) - V[:, 2].min())); ext['yOut'] = max(ext['yOut'], float(max((-440.0 - S(t)) - V[:, 1].min(), V[:, 1].max() - (-240.0 - S(t))))); ext['aboveGround'] = min(ext['aboveGround'], float(V[:, 2].min() + 260.0))
    for i, f in enumerate(FILES):
        for g in FILES[i + 1:]: note('self: body vs body', pairs(Bd[f], Bd[g]), t)
        for g in FILES:
            if g != f and g in Pn and (f, g) not in JOINT_PAIRS and (g, f) not in JOINT_PAIRS: note('self: pin vs a part it does not join', pairs(A[f], Pn[g]), t)
for e in RES.values(): e['min'] = round(e['min'], 3)
STOW = {'x': [min(min(v[0], 2 * XC - v[0]) for p in PIECES for v in p['V']), max(min(v[0], 2 * XC - v[0]) for p in PIECES for v in p['V'])], 'y': [min(v[1] for p in PIECES for v in p['V']), max(v[1] for p in PIECES for v in p['V'])], 'z': [min(v[2] for p in PIECES for v in p['V']), max(v[2] for p in PIECES for v in p['V'])]}
# ------------------------------------------------------------------ write
KEYS = [0.0, 0.5, 0.625, 0.75, 0.875, 1.0]; mat = lambda M: [[round(float(c), 8) for c in r] for r in np.array(M)]
PIV = {'Arm1A': pTF, 'Arm1B': pTS, 'Arm2B': pBF, 'Arm2A': pBS}; SGN = {'Arm1A': -1, 'Arm1B': 1, 'Arm2B': 1, 'Arm2A': -1}
PARTS = {}
for f in FILES:
    k = f[len(F_):]; V = np.array([v for p in PIECES if p['file'] == f for v in p['V']]); sw_lo = np.full(3, 1e9); sw_hi = np.full(3, -1e9); kb = {}
    for t in TS:
        Q = V @ ship(f, t)[:3, :3].T + ship(f, t)[:3, 3]; sw_lo = np.minimum(sw_lo, Q.min(0)); sw_hi = np.maximum(sw_hi, Q.max(0))
        if t in (0.0, 0.5, 0.75, 1.0): kb['%.2f' % t] = {'min': [round(float(c), 2) for c in Q.min(0)], 'max': [round(float(c), 2) for c in Q.max(0)]}
    motion = {'kind': 'fixed to its parent'} if k in ('Mount', 'Rail') else {'kind': 'slides along Y on its rail', 'axisUE': [0, 1, 0], 'translationCm': 'w(t) - w0 (negative: toward the fixed pin)'} if k.startswith('Slider') else {'kind': 'turns about the X-parallel axis through its pivot', 'axisUE': [1, 0, 0], 'pivotYZUECm': [round(c, 5) for c in PIV[k]], 'pivotXUECm': 'any (left and right share the axis line)', 'angleRad': '%s(theta(t) - theta0)' % ('-' if SGN[k] < 0 else '+'), 'angleConvention': "y' = yc + dy cos(a) - dz sin(a), z' = zc + dy sin(a) + dz cos(a); the explicit matrices are authoritative"}
    PARTS[f] = {'file': f, 'parent': PARENT[f], 'slot': SLOT[f], 'triangles': TRIS[f], 'drawnAt': 'cargo_lift t = 0 (folded), ship space', 'motion': motion, 'localToParent': {'%.3f' % t: mat(local(f, t)) for t in KEYS}, 'shipSpace': {'%.3f' % t: mat(ship(f, t)) for t in KEYS}, 'bounds': kb, 'sweptBounds': {'min': [round(float(c), 2) for c in sw_lo], 'max': [round(float(c), 2) for c in sw_hi]}}
D = {'task': 'ART-SHIP-C03 cargo lift support candidate-p2 (MAIN455)', 'contract': {'path': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-SHIP-C03-lift-support-main455.json', 'sha256': sha(CONP)}, 'previous': PK, 'frame': L0['frame'], 'units': 'UE cm',
     'design': {'what': 'two-stage scissor per side, top in the carriage side beam, bottom on the platform edge', 'mirrorAboutX': XC, 'armPinToPinCm': ARM, 'armSectionCm': [LA[1] - LA[0], 2 * HB], 'pinRadiusCm': PIN, 'fixedPinY': YF, 'topPinZ': ZT, 'bottomPinZAtRest': ZB, 'stageHeightCm': {'folded': H0, 'open': H0 + LOWER / 2}, 'armAngleDeg': {'folded': round(math.degrees(TH0), 3), 'open': round(math.degrees(TH(1.0)), 3)},
                'pinSpanAlongYCm': {'folded': round(W0, 3), 'open': round(WT(1.0), 3)}, 'sliderTravelCm': round(W0 - WT(1.0), 3), 'xLayersLeftUECm': {'armLayerA': LA, 'armLayerB': LB, 'rails': LC, 'sliderShoe': SHOE, 'railTabEnd': TAB_END}, 'tabToPlatformGapCm': round(-870.0 - TAB_END, 3), 'shoeToRailGapCm': round(LC[0] - SHOE[1], 3)},
     'evaluate': {'input': 'cargo_lift normalized t (0 stowed .. 1 platform on the ground), nothing else', 'u': 'clamp((t - 0.5) / 0.5, 0, 1)', 'stageHeight h': '%.1f + %.1f * u' % (H0, LOWER / 2), 'theta': 'asin(h / %.1f); theta0 = asin(%.1f / %.1f)' % (ARM, H0, ARM), 'w': '%.1f * cos(theta); w0 at theta0' % ARM,
                  'carriage': 'translate (0, -260 * clamp(t / 0.5, 0, 1), 0)', 'platform': 'carriage translation and (0, 0, -230 * u)', 'compose': 'shipSpace(part) = shipSpace(parent) x localToParent(part); 4 x 4 row-major, translation in the last column, applied to the part as drawn', 'keys': KEYS},
     'parts': PARTS, 'pieces': PIECES, 'slots': SLOT, 'triangles': {'perFile': TRIS, 'total': sum(TRIS.values())}, 'jointPairs': JOINT_PAIRS,
     'sweep': {'positions': len(TS), 'tSamples': 'cargo_lift t = 0 to 0.475 in steps of 0.025 (slide) and 201 positions from 0.5 to 1 (lowering)', 'observationFrozenCarriageBeams': {'what': 'the frozen staging-p0 carriage beams themselves cross these meshes while sliding through the hatch (the hull strip under the sill and the liner reach Z -29.1, the beams go down to -30); the support stays above Z -28.7 and does not', 'pairs': OBS}, 'nearLimitCm': NEAR, 'results': RES, 'jointMaxMismatchCm': round(JERR, 9), 'foldedBoundsLeftUECm': STOW, 'allTimes': {'xLeftMirroredRange': [round(c, 3) for c in ext['x']], 'highestZ': round(ext['zTop'], 3), 'belowPlatformUndersideCm': round(ext['belowPlatformBottom'], 3), 'outsideCarriageYRangeCm': round(ext['yOut'], 3), 'lowestAboveGroundCm': round(ext['aboveGround'], 3)},
               'insideCarriageBeamsByDesign': {'trianglePairsCrossingTheBeamSolids': beam_hits, 'why': 'the support folds inside the existing closed beam boxes (the contract bands are the beams) and leaves through their undersides when the platform lowers; the carriage file is not changed'}}}
os.makedirs(W, exist_ok=True); json.dump(D, open(os.path.join(W, 's2.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, separators=(',', ':'))
print('S2_LAYOUT files', len(FILES), 'tris', sum(TRIS.values()), TRIS); print('  folded bounds', STOW, '| all times', D['sweep']['allTimes'], '| joint err', JERR, '| beam pairs', beam_hits)
print('  angle', D['design']['armAngleDeg'], 'span', D['design']['pinSpanAlongYCm'], 'slider travel', D['design']['sliderTravelCm'])
for k, e in sorted(RES.items()): print('  ', k, e)
