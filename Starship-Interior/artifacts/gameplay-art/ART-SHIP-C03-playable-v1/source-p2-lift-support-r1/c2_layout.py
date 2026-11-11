# ART-SHIP-C03 lift carriage repair candidate-p2-lift-support-r1 (Claude, MAIN456 E456-01 / E456-02): the single definition. Pure Python + numpy.
# Only SM_C03_CargoLift_Carriage changes: each solid side beam becomes a real channel, open underneath, with three notches in its inboard wall
# for the platform tabs, and its underside is trimmed from Z -30 to Z -28.5. Outer X / Y envelope and the top (Z -22) are kept; the bridge plate
# is the frozen piece. The eight support meshes, their formulas and every other part are read from the frozen packages and not changed.
# The room inside is judged over the whole support motion (slide and lowering), real triangles against real triangles.
# Usage: python c2_layout.py <游戏 root> <work dir>
import sys, os, json, math, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); from tri_kit import tri_of, xform, pairs
ROOT, W = sys.argv[1:3]; SHIP = os.path.dirname(HERE); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8'))
PK = {'staging-p0': '285b7b653796fc5c333f462b52f80d64265f29bd272f60c0dce01c880a1f9fa6', 'candidate-p1-mechanisms': 'eaf6cb6bc0d0b5b0f2c308746d4eb89bcac5588b40480f49e5f95609d064f55f', 'candidate-p1-mechanisms-r1': '319d288f610bdca9b02a90c6f5c1cd3e19eb906786c5bcf69c9ea0b55fefa1f7', 'candidate-p2-lift-support': '60bc8fbc78cb2c4f7f5858ef8d5886ae2760821f75bf1da4b397426872bf4bd8'}
for k, want in PK.items():
    assert sha(os.path.join(SHIP, k, 'SHA256SUMS.txt')) == want, k
    for l in open(os.path.join(SHIP, k, 'SHA256SUMS.txt'), encoding='utf-8'): h, f = l.rstrip('\n').split('  ', 1); assert sha(os.path.join(SHIP, k, f.replace('/', os.sep))) == h, f
CONP = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', 'ArtContracts', 'ART-SHIP-C03-lift-support-repair-main456.json'); CT = jl(CONP); EN = CT['envelope']; TOL = CT['tolerancesCm']
assert CT['delivery'] == 'candidate-p2-lift-support-r1' and CT['source'] == 'source-p2-lift-support-r1' and CT['package']['sha256'] == PK['candidate-p2-lift-support'] and EN == {'leftX': [-886, -871], 'rightX': [-649, -634], 'Y': [-440, -240], 'oldZ': [-30, -22], 'newBottomMin': -28.5} and TOL == {'nonJointClearance': 0.1, 'existingVisualConnection': 0.05, 'jointMismatch': 0.01} and CT['budget']['trianglesMax'] == 600
L0 = jl(os.path.join(SHIP, 'staging-p0', 'data', 'layout.json')); M1 = jl(os.path.join(SHIP, 'candidate-p1-mechanisms', 'data', 'm1.json')); M2 = jl(os.path.join(SHIP, 'candidate-p1-mechanisms-r1', 'data', 'm2.json')); S2 = jl(os.path.join(SHIP, 'candidate-p2-lift-support', 'data', 's2.json')); DS = S2['design']
OLDC = [p for p in L0['pieces'] if p['file'] == 'SM_C03_CargoLift_Carriage']; assert [p['name'] for p in OLDC] == ['lift_beam_0', 'lift_beam_1', 'lift_bridge_plate']
# ------------------------------------------------------------------ the channel beam as filled cells of a small grid (left beam; the right one is the mirror about X -760)
XC = -760.0; ROOF = 0.18; BOTTOM = -28.5; SLOT_TOP = -26.75; HANG_Z = -22.9
XB = [-886.0, -884.15, -876.6, -873.6, -872.45, -871.0]; ZB_ = [BOTTOM, SLOT_TOP, HANG_Z, -22.0 - ROOF, -22.0]; TABS = (-420.0, -340.0, -260.0); TABW = 8.15
YB = [-440.0, -438.65] + [c + s * TABW for c in TABS for s in (-1, 1)] + [-241.35, -240.0]
def solid(x, y, z):                                                           # x, y, z: a cell centre
    if z > -22.0 - ROOF: return True                                          # roof: one sheet, the top face stays at Z -22
    if y < YB[1] or y > YB[-2]: return True                                    # end blocks
    if x < XB[1]: return True                                                  # outboard wall
    if x > XB[4]: return not (z < SLOT_TOP and any(abs(y - c) < TABW for c in TABS))   # inboard wall, notched from below where the three platform tabs pass
    if XB[2] < x < XB[3] and z > HANG_Z: return True                           # hanger strip: the real fixed connection that carries SM_C03_CargoLift_SupportMount
    return False
G = [XB, YB, ZB_]; N = [len(XB) - 1, len(YB) - 1, len(ZB_) - 1]; mid = lambda a, i: (a[i] + a[i + 1]) / 2
FILL = np.array([[[solid(mid(XB, i), mid(YB, j), mid(ZB_, k)) for k in range(N[2])] for j in range(N[1])] for i in range(N[0])])
def boundary_quads():                                                         # faces between a filled and an empty cell, merged into rectangles per plane; wound outward (UE frame)
    quads = []
    for ax in range(3):
        u, v = [a for a in range(3) if a != ax]
        for s in range(N[ax] + 1):
            for sign in (1, -1):                                              # sign +1: the solid is below this plane index, the face looks toward +ax
                M = np.zeros((N[u], N[v]), bool)
                for a in range(N[u]):
                    for b in range(N[v]):
                        idx = [0, 0, 0]; idx[u], idx[v] = a, b
                        def filled(c):
                            if c < 0 or c >= N[ax]: return False
                            idx[ax] = c; return bool(FILL[tuple(idx)])
                        M[a, b] = filled(s - 1) and not filled(s) if sign > 0 else filled(s) and not filled(s - 1)
                while M.any():                                                # greedy rectangles
                    a0, b0 = np.argwhere(M)[0]; a1 = a0
                    while a1 + 1 < N[u] and M[a1 + 1, b0]: a1 += 1
                    b1 = b0
                    while b1 + 1 < N[v] and M[a0:a1 + 1, b1 + 1].all(): b1 += 1
                    M[a0:a1 + 1, b0:b1 + 1] = False; c = [None] * 3; c[ax] = G[ax][s]; P = []
                    for (ua, vb) in ((a0, b0), (a1 + 1, b0), (a1 + 1, b1 + 1), (a0, b1 + 1)): q = list(c); q[u] = G[u][ua]; q[v] = G[v][vb]; P.append(q)
                    n = np.cross(np.subtract(P[1], P[0]), np.subtract(P[2], P[0])); quads.append(P if n[ax] * sign > 0 else P[::-1])
    return quads
QL = boundary_quads()
def piece_from(quads, name): V = [v for q in quads for v in q]; return {'file': 'SM_C03_CargoLift_Carriage', 'name': name, 'V': [[round(float(c), 5) for c in v] for v in V], 'F': [[4 * i, 4 * i + 1, 4 * i + 2, 4 * i + 3] for i in range(len(quads))], 'woundOutwardIn': 'UE', 'smooth': []}
QR = [[[2 * XC - v[0], v[1], v[2]] for v in q][::-1] for q in QL]              # mirror, winding turned back
NEWC = [piece_from(QL, 'lift_beam_0'), piece_from(QR, 'lift_beam_1'), dict(OLDC[2])]; TRI = sum(len(f) - 2 for p in NEWC for f in p['F'])
vol = lambda p: sum(float(np.dot(p['V'][f[0]], np.cross(p['V'][f[i]], p['V'][f[i + 1]]))) / 6 for f in p['F'] for i in range(1, len(f) - 1))
VOL = {'old beam': 15 * 200 * 8.0, 'new beam': round(vol(NEWC[0]), 2), 'new beam mirrored': round(vol(NEWC[1]), 2)}; assert VOL['new beam'] > 0 and abs(VOL['new beam'] - VOL['new beam mirrored']) < 1e-6
# ------------------------------------------------------------------ the frozen support kinematics (formulas of candidate-p2), proved against its key matrices
F_ = 'SM_C03_CargoLift_Support'; YF, ARM, ZT, ZB, H0 = DS['fixedPinY'], DS['armPinToPinCm'], DS['topPinZ'], DS['bottomPinZAtRest'], DS['stageHeightCm']['folded']; SLIDE, LOWER = 260.0, 230.0; TH0 = math.asin(H0 / ARM); W0 = ARM * math.cos(TH0); ZM = ZT - H0
clamp = lambda v: max(0.0, min(1.0, v)); U = lambda t: clamp((t - 0.5) / 0.5); S_ = lambda t: SLIDE * clamp(t / 0.5); TH = lambda t: math.asin((H0 + (LOWER / 2) * U(t)) / ARM); WT = lambda t: ARM * math.cos(TH(t))
def T(dx=0, dy=0, dz=0): M = np.eye(4); M[:3, 3] = (dx, dy, dz); return M
def RX(c, phi): M = np.eye(4); cs, sn = math.cos(phi), math.sin(phi); M[1, 1], M[1, 2], M[2, 1], M[2, 2] = cs, -sn, sn, cs; M[1, 3] = c[0] - cs * c[0] + sn * c[1]; M[2, 3] = c[1] - sn * c[0] - cs * c[1]; return M
pTF, pTS, pBF, pBS = (YF, ZT), (YF + W0, ZT), (YF, ZB), (YF + W0, ZB); pMF, pMS = (YF, ZM), (YF + W0, ZM); mid2 = lambda a, b: ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2); PARENT = {f: p['parent'] for f, p in S2['parts'].items()}; FILES = sorted(PARENT)
def local(f, t): d = TH(t) - TH0; return {'Mount': T(), 'Rail': T(), 'SliderTop': T(dy=WT(t) - W0), 'SliderBottom': T(dy=WT(t) - W0), 'Arm1A': RX(pTF, -d), 'Arm1B': RX(pTS, d), 'Arm2B': RX(pBF, d), 'Arm2A': RX(pBS, -d)}[f[len(F_):]]
def ship(f, t):
    if f == 'SM_C03_CargoLift_Carriage': return T(dy=-S_(t))
    if f == 'SM_C03_CargoLift_Platform': return T(dy=-S_(t), dz=-LOWER * U(t))
    return ship(PARENT[f], t) @ local(f, t)
KERR = max(float(np.abs(ship(f, float(k)) - np.array(m)).max()) for f, p in S2['parts'].items() for k, m in p['shipSpace'].items()); assert KERR < 1e-6, KERR
def joint_err(t):
    P = lambda f, p: (ship(f, t) @ np.array([0.0, p[0], p[1], 1.0]))[1:3]; J = [('Mount', pTF, 'Arm1A', pTF), ('SliderTop', pTS, 'Arm1B', pTS), ('Arm1A', mid2(pTF, pMS), 'Arm1B', mid2(pTS, pMF)), ('Arm1B', pMF, 'Arm2A', pMF), ('Arm1A', pMS, 'Arm2B', pMS), ('Arm2A', mid2(pBS, pMF), 'Arm2B', mid2(pBF, pMS)), ('Rail', pBF, 'Arm2B', pBF), ('SliderBottom', pBS, 'Arm2A', pBS)]
    return max(float(np.linalg.norm(P(F_ + a, pa) - P(F_ + b, pb))) for a, pa, b, pb in J)
# ------------------------------------------------------------------ sweep: old and new beams against the whole support motion, and against hull / liner / deck while sliding
def TR(pcs, both=False): pcs = list(pcs); return np.concatenate([tri_of(p['V'], p['F'], both=both) for p in pcs]) if pcs else np.zeros((0, 3, 3))
SUP = {f: TR(p for p in S2['pieces'] if p['file'] == f) for f in FILES}; NEWB = TR(NEWC[:2]); OLDB = TR(OLDC[:2]); NEAR = 6.0
def near_lift(T_): return T_[(T_[..., 0].max(1) > -960) & (T_[..., 0].min(1) < -560) & (T_[..., 1].min(1) < -180) & (T_[..., 2].min(1) < 60)]
STATIC = {'SM_C03_Hull': near_lift(TR(M1['hull']['pieces'], both=True)), 'SM_C03_Interior (r1)': near_lift(TR(M2['interiorPieces'], both=True)), 'SM_C03_Deck': near_lift(TR((p for p in L0['pieces'] if p['file'] == 'SM_C03_Deck'), both=True))}
PLAT = TR(p for p in L0['pieces'] if p['file'] == 'SM_C03_CargoLift_Platform'); RAMPS = {n: TR(p for p in M1['pieces'] if p['file'] == n) for n in ('SM_C03_CargoLift_RampFore', 'SM_C03_CargoLift_RampAft')}
TS = [0.005 * i for i in range(100)] + [0.5 + 0.5 * i / 200 for i in range(201)]; RES = {'new': {}, 'old': {}}; JERR = 0.0
def note(which, k, r, t):
    e = RES[which].setdefault(k, {'hits': 0, 'min': NEAR}); e['hits'] += r[0]
    if r[0]: e['tFrom'] = e.get('tFrom', round(t, 4)); e['tTo'] = round(t, 4)
    if r[1] < e['min']: e['min'] = r[1]; e['minAtT'] = round(t, 4)
for t in TS:
    Tc = ship('SM_C03_CargoLift_Carriage', t); JERR = max(JERR, joint_err(t))
    for which, beams in (('new', NEWB), ('old', OLDB)):
        bm = xform(Tc, beams)
        for f in FILES: note(which, 'beams vs ' + f, pairs(bm, xform(ship(f, t), SUP[f])), t)
        if t <= 0.5:
            for name, st in STATIC.items(): note(which, 'beams vs ' + name + ' (slide)', pairs(bm, st), t)
        note(which, 'beams vs SM_C03_CargoLift_Platform', pairs(bm, xform(ship('SM_C03_CargoLift_Platform', t), PLAT)), t)
for w in RES.values():
    for e in w.values(): e['min'] = round(e['min'], 3)
BND = {'min': [min(v[i] for p in NEWC[:1] for v in p['V']) for i in range(3)], 'max': [max(v[i] for p in NEWC[:1] for v in p['V']) for i in range(3)]}
D = {'task': 'ART-SHIP-C03 lift carriage repair candidate-p2-lift-support-r1 (MAIN456 E456-01, E456-02)', 'contract': {'path': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-SHIP-C03-lift-support-repair-main456.json', 'sha256': sha(CONP)}, 'previous': PK, 'frame': L0['frame'], 'units': 'UE cm',
     'beam': {'what': 'channel open underneath: roof sheet, outboard wall, inboard wall with three notches open to the underside, two end blocks, one hanger strip under the roof', 'mirrorAboutX': XC, 'leftXBreaks': XB, 'yBreaks': YB, 'zBreaks': ZB_,
              'wallsCm': {'roofSheet': ROOF, 'outboardWall': round(XB[1] - XB[0], 3), 'inboardWall': round(XB[5] - XB[4], 3), 'endBlocks': round(YB[1] - YB[0], 3), 'hangerStrip': [round(XB[3] - XB[2], 3), round(-22.0 - ROOF - HANG_Z, 3)]},
              'openings': {'underside': 'whole underside between the walls and end blocks: X %.2f..%.2f, Y %.2f..%.2f (%.1f x %.1f cm)' % (XB[1], XB[4], YB[1], YB[-2], XB[4] - XB[1], YB[-2] - YB[1]), 'inboardNotches': [{'y': [c - TABW, c + TABW], 'z': [BOTTOM, SLOT_TOP], 'x': [XB[4], XB[5]], 'for': 'platform tab %d of SM_C03_CargoLift_SupportRail' % i} for i, c in enumerate(TABS)]},
              'undersideZ': BOTTOM, 'topZ': -22.0, 'boundsLeftUECm': BND, 'volumeCm3': VOL, 'fixedConnection': 'hanger strip X %.1f..%.1f, Z %.2f..%.2f, runs %.1f cm inside SM_C03_CargoLift_SupportMount (top %.1f): the one listed real fixed joint' % (XB[2], XB[3], HANG_Z, -22.0 - ROOF, -22.3 - HANG_Z, -22.3)},
     'pieces': NEWC, 'triangles': TRI, 'bridgePlate': 'the frozen staging-p0 piece, unchanged', 'allowedIntersections': ['SM_C03_CargoLift_Carriage hanger strip x SM_C03_CargoLift_SupportMount (fixed joint)'],
     'sweep': {'positions': len(TS), 'tSamples': 'cargo_lift t = 0 to 0.495 in steps of 0.005 (slide, 100 positions) and 201 positions from 0.5 to 1 (lowering)', 'nearLimitCm': NEAR, 'kinematics': 'formulas of candidate-p2-lift-support, checked against its key matrices', 'kinematicsMaxMatrixErrorCm': round(KERR, 9), 'jointMaxMismatchCm': round(JERR, 12), 'newBeams': RES['new'], 'frozenBeams': RES['old']}}
os.makedirs(W, exist_ok=True); json.dump(D, open(os.path.join(W, 'c2.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, separators=(',', ':'))
print('C2_LAYOUT quads per beam', len(QL), 'tris', TRI, '| volume', VOL, '| bounds', BND, '| kin err', KERR, 'joint', JERR)
for k in sorted(RES['new']): print('  ', k, '| new', RES['new'][k], '| old', {a: b for a, b in RES['old'][k].items()})
