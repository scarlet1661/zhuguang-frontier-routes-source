# ART-SHIP-C03 candidate-p10-plume-fit (Claude, MAIN473): GP008 thrust (existing flipbook + existing cone) fitted to the two C-03 nozzles.
# Nothing is made: this computes per-side transforms and sizes in the same form as the installed WayfarerDrivePlumes330 code, and checks them
# against the real nozzle faces of the Hull (P0 and P7, both by SHA), the P0 markers, the texture alpha and every other C-03 part.
# Units UE cm, +X forward, +Y starboard, +Z up; raw FBX frame = (x, -y, z). Usage: python p10_fit.py <work dir>
import sys, os, json, hashlib, math
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as K, tri_kit as TK
WORK = sys.argv[1]; SHIP = os.path.dirname(HERE); ART = os.path.dirname(SHIP); GAME = os.path.dirname(os.path.dirname(os.path.dirname(ART)))
CONP = os.path.join(GAME, 'Starship-Unreal-Lab', 'Docs', 'ArtContracts', 'ART-SHIP-C03-plume-fit-main473.json'); CT = json.load(open(CONP, encoding='utf-8'))
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8')); jd = lambda o, p: json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
SRC = {os.path.basename(os.path.dirname(os.path.dirname(p))) + '/' + os.path.basename(p) if p.endswith('.fbx') and 'C03' in p else os.path.basename(p): p for p in CT['sources']}
CHK = []
def ck(name, ok, detail): CHK.append({'check': name, 'passed': bool(ok), 'detail': detail})
for p, h in CT['sources'].items(): ck('source SHA = contract: ' + os.path.relpath(p, GAME).replace('\\', '/'), sha(p) == h, h)
GP8 = os.path.join(ART, 'ART-GP-008-combat-feedback-v1', 'staging-p1'); EF = jl(os.path.join(GP8, 'effects.json'))['effects']['thrust']; CONE = EF['optionalMesh']
MK = jl(os.path.join(SHIP, 'staging-p0', 'data', 'markers.json'))['markers']
# ------------------------------------------------------------------ the real nozzles in the Hull (P0 and P7), by piece
def hull(path, pieces):
    doc = K.read(path); g = [n for n in doc['top'] if n.name == 'Objects'][0].one('Geometry'); V = K.value(g.one('Vertices').props[0]).reshape(-1, 3) * [1, -1, 1]
    PVI = K.value(g.one('PolygonVertexIndex').props[0]); cor = np.where(PVI < 0, -PVI - 1, PVI); ends = np.where(PVI < 0)[0]; starts = np.r_[0, ends[:-1] + 1]
    lm = g.one('LayerElementMaterial'); MI = K.value(lm.one('Materials').props[0]); top = {n.name: n for n in doc['top']}; objs = top['Objects']
    mats = {K.value(m.props[0]): K.value(m.props[1]).split(b'\x00')[0].decode() for m in objs.find('Material')}; mid = K.value(objs.find('Model')[0].props[0])
    slots = [mats[K.value(c.props[1])] for c in top['Connections'].find('C') if K.value(c.props[1]) in mats and K.value(c.props[2]) == mid]
    pf = []
    for p in pieces: pf += [p['name']] * len(p['F'])
    assert len(pf) == len(ends), (path, len(pf), len(ends))
    polys = [cor[s:e + 1] for s, e in zip(starts, ends)]
    return {'V': V, 'polys': polys, 'piece': pf, 'slot': [slots[int(MI[f])] for f in range(len(ends))], 'slots': slots}
P0H = [p for p in jl(os.path.join(SHIP, 'staging-p0', 'data', 'layout.json'))['pieces'] if p['file'] == 'SM_C03_Hull']; P4H = jl(os.path.join(SHIP, 'candidate-p4-windshield', 'data', 'p4.json'))['hullPieces']
H0 = hull(os.path.join(SHIP, 'staging-p0', 'fbx', 'SM_C03_Hull.fbx'), P0H); H7 = hull(os.path.join(SHIP, 'candidate-p7-exterior-material', 'fbx', 'SM_C03_Hull.fbx'), P4H)
NOZ = {}
for side, sgn in (('left', -1), ('right', 1)):
    out = {}
    for tag, H in (('P0', H0), ('P7', H7)):
        pts = {}
        for nm in ('nozzle_' + side, 'nozzle_lip_' + side):
            ids = sorted({int(i) for f, poly in enumerate(H['polys']) if H['piece'][f] == nm for i in poly}); pts[nm] = H['V'][ids]
        n = pts['nozzle_' + side]; ex = n[:, 0].min(); cap = n[np.abs(n[:, 0] - ex) < 0.01]; c = cap.mean(0); r = np.linalg.norm(cap[:, 1:] - c[1:], axis=1)
        capf = [f for f, poly in enumerate(H['polys']) if H['piece'][f] == 'nozzle_' + side and len(poly) > 4 and np.abs(H['V'][poly][:, 0] - ex).max() < 0.01]
        lip = pts['nozzle_lip_' + side]; lc = lip[:, 1:].mean(0); lr = np.linalg.norm(lip[:, 1:] - lc, axis=1)
        out[tag] = {'exitCentre': c.round(3).tolist(), 'exitRadius': [round(float(r.min()), 3), round(float(r.max()), 3)], 'nozzleX': [float(n[:, 0].min()), float(n[:, 0].max())], 'capFaces': capf, 'capSlot': [H['slot'][f] for f in capf],
                    'lipRadius': round(float(lr.max()), 3), 'lipX': [float(lip[:, 0].min()), float(lip[:, 0].max())], 'vertexSet': np.round(np.sort(np.concatenate([pts[k] for k in sorted(pts)]), axis=0), 4)}
    NOZ[side] = out; mk = MK['thrust_' + side]
    ck('nozzle %s: P0 and P7 Hull hold the same nozzle + lip vertices' % side, np.array_equal(out['P0']['vertexSet'], out['P7']['vertexSet']), {'vertices': len(out['P0']['vertexSet'])})
    ck('nozzle %s: P0 marker = real exit-face centre (<= 0.01 cm), exit face closed, radius 56' % side, np.abs(np.array(mk['position']) - out['P7']['exitCentre']).max() <= 0.01 and len(out['P7']['capFaces']) == 1 and abs(out['P7']['exitRadius'][1] - 56) < 0.01,
       {'marker': mk['position'], 'geometry': out['P7']['exitCentre'], 'radius': out['P7']['exitRadius'], 'capFace': out['P7']['capFaces'], 'capSlot': out['P7']['capSlot']})
for v in NOZ.values():
    for t in v.values(): t.pop('vertexSet')
ck('marker convention: P0 thrust_* forward = +X (thrust); the plume runs along -forward (contract exhaustAxis -X); GP008 calls +X of its own cone the exhaust', MK['thrust_left']['forward'] == [1, 0, 0] and CT['exhaustAxis'] == [-1, 0, 0], {'markerForward': MK['thrust_left']['forward'], 'exhaust': CT['exhaustAxis']})
# ------------------------------------------------------------------ mapping, same form as WayfarerDrivePlumes330 (K-01 values for comparison)
DIA_GP8, DIA_K01 = 62.0, 108.0; DIA = 2 * NOZ['left']['P7']['exitRadius'][1]; S = DIA / DIA_GP8; AFT = np.array([-1.0, 0, 0])
def sizes(o):
    L = .45 + .55 * o; W = .8 + .2 * o; length = EF['nominalLengthCm'] * S * L
    return {'o': o, 'L': round(L, 4), 'W': round(W, 4), 'cardLengthCm': round(length, 2), 'cardWidthCm': round(EF['nominalWidthCm'] * S * W, 2), 'cardScale': [round(length / 100, 4), round(EF['nominalWidthCm'] * S * W / 100, 4), 1.0],
            'cardCentreAftOfOriginCm': round((.5 - EF['pivotNormalized'][0]) * length, 2), 'coneScale': [round(S * L, 4), round(S * W, 4), round(S * W, 4)], 'coneLengthCm': round(CONE['ringsXCm'][-1] * S * L, 2), 'coneRootRadiusCm': round(CONE['ringsRadiusCm'][0] * S * W, 2), 'intensity': round(3.5 * o, 3)}
OUTS = [0.15, 0.5, 1.0]
FIT = {'schema': 'c03-p10-plume-fit/1', 'units': 'UE cm; ship space (+X forward, +Y starboard, +Z up)', 'reuse': {'texture': 'ART-GP-008-combat-feedback-v1/staging-p1/textures/standard/T_GP008_thrust.png (sha %s)' % CT['sources'][[k for k in CT['sources'] if k.endswith('T_GP008_thrust.png')][0]],
       'cone': 'ART-GP-008-combat-feedback-v1/staging-p1/fbx/SM_GP008_ThrustCone.fbx (sha %s)' % CT['sources'][[k for k in CT['sources'] if k.endswith('SM_GP008_ThrustCone.fbx')][0]], 'nativeAssets': '/Game/Plume330/SM_GP008_ThrustCone, /Game/Plume330/M_K01_Exhaust (as installed; not copied)'},
       'scale': {'gp008DesignNozzleCm': DIA_GP8, 'c03NozzleCm': DIA, 'S': round(S, 5), 'k01S': round(DIA_K01 / DIA_GP8, 5), 'c03OverK01': round(DIA / DIA_K01, 5)},
       'rule': {'origin': 'exit centre + aft x 1.5 cm (as the installed code)', 'L': '0.45 + 0.55 o', 'W': '0.8 + 0.2 o', 'cardLength': '300 x S x L = %.1f L (K-01 code: 523 L)' % (300 * S), 'cardWidthScale': '1.1 x S x W = %.4f W (K-01 code: 1.92 W)' % (1.1 * S),
                'cone': 'location = origin, rotation (pitch 0, yaw 180, roll 0), scale (S L, S W, S W) = (%.4f L, %.4f W, %.4f W) (K-01 code: 1.742)' % (S, S, S), 'card': 'centre = origin + aft x (0.5 - 0.09) x cardLength, rotation MakeFromXY(aft, normalize(cross(toEye, aft))), scale (cardLength / 100, cardWidthScale, 1)', 'intensity': '3.5 x o (unchanged)'},
       'sides': {}, 'sizes': [sizes(o) for o in OUTS]}
for side in ('left', 'right'):
    ex = np.array(NOZ[side]['P7']['exitCentre']); org = ex + AFT * 1.5
    FIT['sides'][side] = {'marker': 'thrust_' + side, 'exitCentre': ex.tolist(), 'origin': org.round(3).tolist(), 'exhaust': AFT.tolist(), 'coneRotationPitchYawRoll': [0, 180, 0], 'nozzleRadiusCm': NOZ[side]['P7']['exitRadius'][1], 'lipRadiusCm': NOZ[side]['P7']['lipRadius']}
# ------------------------------------------------------------------ fit checks
def cone_tris(org, o):
    sz = sizes(o); rx, rr, sg = CONE['ringsXCm'], CONE['ringsRadiusCm'], CONE['segments']; V = []
    for xx, r in zip(rx, rr):
        for j in range(sg): ph = 2 * math.pi * j / sg; V.append(org + AFT * (xx * S * sz['L']) + np.array([0, math.cos(ph), math.sin(ph)]) * (r * S * sz['W']))
    F = [[i * sg + j, i * sg + (j + 1) % sg, (i + 1) * sg + (j + 1) % sg, (i + 1) * sg + j] for i in range(len(rx) - 1) for j in range(sg)]; return TK.tri_of(V, F)
HT = TK.tri_of(H7['V'], [p.tolist() for p in H7['polys']])
others = []
for pkg in ('staging-p0', 'candidate-p1-mechanisms', 'candidate-p1-mechanisms-r1', 'candidate-p2-lift-support', 'candidate-p2-lift-support-r1', 'candidate-p5-window-liner'):
    for f in sorted(os.listdir(os.path.join(SHIP, pkg, 'fbx'))):
        if f == 'SM_C03_Hull.fbx': continue
        d = K.read(os.path.join(SHIP, pkg, 'fbx', f)); g = [n for n in d['top'] if n.name == 'Objects'][0].one('Geometry'); V = K.value(g.one('Vertices').props[0]).reshape(-1, 3); others.append((pkg + '/' + f, float(V[:, 0].min())))
AFTMOST = min(others, key=lambda t: t[1])
res = {}
for side in ('left', 'right'):
    org = np.array(FIT['sides'][side]['origin'])
    for o in OUTS:
        n_hit, dmin = TK.pairs(cone_tris(org, o), HT, near=10.0); res['%s o=%g' % (side, o)] = {'coneHullIntersections': n_hit, 'minDistanceCm': round(dmin, 3)}
ck('cone (both sides, o 0.15 / 0.5 / 1): no triangle crosses the Hull; closest is the exit face 1.5 cm ahead', all(v['coneHullIntersections'] == 0 for v in res.values()) and min(v['minDistanceCm'] for v in res.values()) >= 1.49, res)
ck('nothing of the ship lies aft of the nozzle exit (other parts, landed and flight poses as drawn)', AFTMOST[1] > -1685.0, {'aftmostOtherPart': AFTMOST})
A = np.asarray(Image.open([k for k in CT['sources'] if k.endswith('T_GP008_thrust.png')][0]))[..., 3].astype(float) / 255; env = []
for uu in np.arange(0.0, 0.0901, 0.005):
    w = 0.0
    for r in range(4):
        for c in range(4):
            col = A[r * 256:(r + 1) * 256, c * 256 + min(255, int(round(uu * 256)))]; rows = np.nonzero(col > 0.05)[0]; w = max(w, (np.abs(rows - 127.5).max() + 0.5) / 256 if len(rows) else 0)
    env.append((round(float(uu), 3), round(w, 4)))
full = sizes(1.0); fwd = EF['pivotNormalized'][0] * full['cardLengthCm'] - 1.5; half = max(w for u, w in env) * full['cardWidthCm']
ck('card part ahead of the exit (u < 0.09, alpha > 0.05) stays inside the closed nozzle body at full output', fwd <= NOZ['left']['P7']['nozzleX'][1] - NOZ['left']['P7']['nozzleX'][0] and half < NOZ['left']['P7']['exitRadius'][0],
   {'reachesForwardOfExitCm': round(fwd, 2), 'nozzleLengthCm': NOZ['left']['P7']['nozzleX'][1] - NOZ['left']['P7']['nozzleX'][0], 'maxVisibleHalfWidthCm': round(half, 2), 'nozzleRadiusCm': NOZ['left']['P7']['exitRadius'][0], 'alphaHalfWidthFractionByU': env})
root = {'coneRootRadiusFull': full['coneRootRadiusCm'], 'cardVisibleHalfWidthAtExitFull': round(env[-1][1] * full['cardWidthCm'], 2), 'nozzleRadius': 56.0, 'ratio': round(full['coneRootRadiusCm'] / 56.0, 3), 'gp008DesignRatio': round(CONE['ringsRadiusCm'][0] / (DIA_GP8 / 2), 3)}
ck('plume root sits on the exit face inside its rim (root / nozzle radius = GP008 design ratio)', abs(root['ratio'] - root['gp008DesignRatio']) < 0.01, root)
low = min(79.67 - full['coneRootRadiusCm'], 79.67 - 0.6 * full['cardWidthCm'] / 2); sep = 2 * 387 - full['cardWidthCm']
ck('clearances at full output: lowest plume point above the landed ground (Z -260); the two full-width cards never overlap', low > -260 and sep > 0, {'lowestPlumeZ': round(low, 2), 'gapBetweenCardsCm': round(sep, 2)})
# ------------------------------------------------------------------ backup: core slot, original binding, rollback
src = open([k for k in CT['sources'] if k.endswith('.inl')][0], encoding='utf-8').read()
CORE = {'schema': 'c03-p10-core-slot/1', 'core': {s: {'hullFace': NOZ[s]['P7']['capFaces'], 'slot': NOZ[s]['P7']['capSlot'][0], 'slotIndex': H7['slots'].index(NOZ[s]['P7']['capSlot'][0])} for s in ('left', 'right')},
        'sameSlotAlsoCarries': sorted({H7['piece'][f].rstrip('0123456789_') for f in range(len(H7['polys'])) if H7['slot'][f] == 'mat_0003'}), 'lipSlot': H7['slot'][next(f for f in range(len(H7['polys'])) if H7['piece'][f] == 'nozzle_lip_left')],
        'binding': {'installed (Hull P4 via MAIN464 r3)': '/Game/Wayfarer/Materials/Instances/MI_mat_0003 (shared)', 'P7 candidate (not installed)': 'MI_C03_Exterior_mat_0003 (private, shares T_C03_Exterior_*)'},
        'coreVersusPlume': {'plume': 'GP008 card + cone with their own dynamic instances of M_K01_Exhaust, separate components, no Hull material touched', 'core': 'the exit face is one 16-gon on Hull slot mat_0003; that slot also carries louvres, nozzles, aux exhaust, hatch frames and sills, so a dynamic Emission on it would light all of them. Do NOT create a dynamic instance of the Hull slot for core glow; leave the core unlit (P7 paints it heat-dulled bare metal) unless engineering opens a separate core part / slot task'},
        'installedCodeObservation': {'finding': 'InitializeDrivePlumes looks up actors tagged part_02513 / part_02514 (K-01 cores) and returns early when they are missing, so on C-03 no plume is created; the nozzle origin there comes from the core bounds (Box.Min.X, centre Y / Z)', 'needed': 'a C-03 branch that takes the two origins of data/plume-fit.json and skips the core-material step',
                                     'evidence': [l.strip() for l in src.splitlines() if 'part_0251' in l or 'Nozzles[I]=' in l or 'return;' in l][:4]},
        'rollback': 'nothing installed or changed by this package: removing the C-03 plume branch restores the current state; shared M_K01_Exhaust / MI_mat_0003 untouched'}
for o, f in ((FIT, 'plume-fit.json'), (NOZ, 'nozzles.json'), (CORE, 'core-slot.json')): jd(o, os.path.join(WORK, f))
P_ = sum(c['passed'] for c in CHK); jd({'passed': P_, 'total': len(CHK), 'checks': CHK, 'contractSha256': sha(CONP)}, os.path.join(WORK, 'check-p10.json'))
for c in CHK: print('PASS' if c['passed'] else 'FAIL', c['check'], json.dumps(c['detail'], ensure_ascii=False)[:230])
print('P10_FIT %d/%d' % (P_, len(CHK)), json.dumps(FIT['scale']), json.dumps(FIT['sizes'][-1]))
