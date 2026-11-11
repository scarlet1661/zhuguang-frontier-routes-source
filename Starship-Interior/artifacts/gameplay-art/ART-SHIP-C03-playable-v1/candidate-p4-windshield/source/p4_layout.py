# ART-SHIP-C03 windshield aperture candidate-p4-windshield (Claude, MAIN459): the single definition. Pure Python + numpy, ship UE cm.
# The frozen hull loft and the inner liner both run unbroken under the windscreen. Here the loft faces of the six glass bands (section edges
# 6..11) are opened over exactly the footprint of the existing panes (u 0.06..0.94 of each band, concept y 8.53..9.84), the liner is opened
# over the same footprint where it exists (it ends at y 9.25), and the two skins are joined by reveal walls around every opening.
# Glass, brows, mullions, outline, seat, camera, screens and every mechanism are read from the frozen packages and not changed.
# Backup (numbers only, no mesh): can fixed treads of riser <= 20 / going >= 25 cm live inside the existing boarding stair envelope?
# Usage: python p4_layout.py <游戏 root> <work dir>
import sys, os, json, math, hashlib
import numpy as np
ROOT, W = sys.argv[1:3]; HERE = os.path.dirname(os.path.abspath(__file__)); SHIP = os.path.dirname(HERE); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8'))
PK = {'staging-p0': '285b7b653796fc5c333f462b52f80d64265f29bd272f60c0dce01c880a1f9fa6', 'candidate-p1-mechanisms': 'eaf6cb6bc0d0b5b0f2c308746d4eb89bcac5588b40480f49e5f95609d064f55f', 'candidate-p1-mechanisms-r1': '319d288f610bdca9b02a90c6f5c1cd3e19eb906786c5bcf69c9ea0b55fefa1f7',
      'candidate-p2-lift-support': '60bc8fbc78cb2c4f7f5858ef8d5886ae2760821f75bf1da4b397426872bf4bd8', 'candidate-p2-lift-support-r1': '1df26bc3b2520a377d3dfc7303740938cc514bb16c70e88ea2a66a15a1f5c206', 'candidate-p3-cockpit-r1': 'c40711ef0df19c67edfa9fc0626b7393fe8164d7bd5fce1bca69ffa61195a1ed'}
for k, want in PK.items():
    assert sha(os.path.join(SHIP, k, 'SHA256SUMS.txt')) == want, k
    for l in open(os.path.join(SHIP, k, 'SHA256SUMS.txt'), encoding='utf-8'): h, f = l.rstrip('\n').split('  ', 1); assert sha(os.path.join(SHIP, k, f.replace('/', os.sep))) == h, f
CONP = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', 'ArtContracts', 'ART-SHIP-C03-windshield-main459.json'); CT = jl(CONP)
assert CT['sourceCockpit']['sha256'] == PK['candidate-p3-cockpit-r1'] and sha(CT['sourceGlass']['path']) == CT['sourceGlass']['sha256'] and CT['allowedFiles'] == ['SM_C03_Hull.fbx', 'SM_C03_Interior.fbx'] and CT['addedTriangleLimit'] == 800 and CT['camera'] == {'cm': [842, 0, 220], 'horizontalFov': 76, 'aspect': '16:9', 'headYaws': [0, -30.5, 30.5]} and CT['backup']['maxRiserCm'] == 20 and CT['backup']['minTreadCm'] == 25
CON = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'ship-concepts', 'snowowl-c03-v2'); sys.dont_write_bytecode = True; sys.path.insert(0, CON); import c03_hull as H
L0 = jl(os.path.join(SHIP, 'staging-p0', 'data', 'layout.json')); M1 = jl(os.path.join(SHIP, 'candidate-p1-mechanisms', 'data', 'm1.json')); P3 = jl(os.path.join(SHIP, 'candidate-p3-cockpit-r1', 'data', 'p3.json')); M0 = jl(os.path.join(SHIP, 'staging-p0', 'data', 'mechanisms.json'))['mechanisms']
# ------------------------------------------------------------------ the pane footprint, exactly as c3_layout.py lays the glass (read, not changed)
G0, G1 = H.ZONES['glass']; GY0, GY1 = G0 + 0.08, G1 - 0.06; U0, U1 = 0.06, 0.94; BANDS = range(6, 12)
def liner(y): s = H.section(y); return [(x - math.copysign(H.WALL, x) if abs(x) > H.WALL else 0.0, z - H.WALL * .6 if z > 1.2 + 1.0 else z) for x, z in s]     # c3_layout.liner
def classify(face, V, sec):                                                   # a loft quad [p(ya), q(ya), q(yb), p(yb)] of section edge j -> (j, ya, yb)
    if len(face) != 4: return None
    v = [V[i] for i in face]; ya, yb = v[0][0] / 100, v[3][0] / 100
    if abs(v[1][0] / 100 - ya) > 1e-6 or abs(v[2][0] / 100 - yb) > 1e-6 or abs(ya - yb) < 1e-6: return None
    s = sec(ya)
    for j in range(H.N):
        p, q = s[j], s[(j + 1) % H.N]
        if abs(p[0] * 100 - v[0][1]) < 0.01 and abs(p[1] * 100 - v[0][2]) < 0.01 and abs(q[0] * 100 - v[1][1]) < 0.01 and abs(q[1] * 100 - v[1][2]) < 0.01: return j, ya, yb
    return None
def patch(v):                                                                 # bilinear point of the quad: u along the section edge, t from the first station to the second
    a0, a1, b1, b0 = (np.array(c, float) for c in v); return lambda u, t: (1 - t) * ((1 - u) * a0 + u * a1) + t * ((1 - u) * b0 + u * b1)
def open_piece(p, sec):
    V = [list(v) for v in p['V']]; F = []; tags = []; holes = {}; removed = 0
    def add(pts): b = len(V); V.extend([[round(float(c), 4) for c in q] for q in pts]); return list(range(b, b + len(pts)))
    for face in p['F']:
        c = classify(face, V, sec)
        if c is None or c[0] not in BANDS or min(c[1], c[2]) >= GY1 - 1e-9 or max(c[1], c[2]) <= GY0 + 1e-9: F.append(list(face)); tags.append('skin'); continue
        j, ya, yb = c; P = patch([V[i] for i in face]); ty = lambda y, ya=ya, yb=yb: (y - ya) / (yb - ya); oy0, oy1 = max(min(ya, yb), GY0), min(max(ya, yb), GY1); ta, tb = sorted((ty(oy0), ty(oy1))); removed += 1
        for (u0, u1, t0, t1) in ((0, U0, 0, 1), (U1, 1, 0, 1), (U0, U1, 0, ta), (U0, U1, tb, 1)):
            if u1 - u0 > 1e-9 and t1 - t0 > 1e-9: F.append(add([P(u0, t0), P(u1, t0), P(u1, t1), P(u0, t1)])); tags.append('frame strip between or beside the panes')
        holes[(j, round(min(ya, yb), 4), round(max(ya, yb), 4))] = {'P': P, 'ty': ty, 'y': (oy0, oy1)}
    q = {k: v for k, v in p.items() if k not in ('V', 'F', 'axisZ')}; q.update({'V': V, 'F': F}); return q, tags, holes, removed
HULL0 = M1['hull']['pieces']; INT0 = P3['interiorPieces']; HULL1, HTAG, HH, hrem = [], {}, {}, 0
for p in HULL0:
    if p['name'].startswith('hull_shell'): q, tg, ho, rm = open_piece(p, H.section); HULL1.append(q); HTAG[p['name']] = tg; HH.update(ho); hrem += rm
    else: HULL1.append(p)
LIN1, LTAG, LH, lrem = open_piece(next(p for p in INT0 if p['name'] == 'inner_liner'), liner)
assert hrem == 54 and lrem == 30 and set(LH) <= set(HH), (hrem, lrem)
# ------------------------------------------------------------------ reveal walls between the two skins, facing into each opening
RV, RF = [], []
def quad(pts, centre):
    b = len(RV); n = np.cross(pts[1] - pts[0], pts[2] - pts[0]); m = np.mean(pts, 0); pts = pts if np.dot(n, centre - m) > 0 else pts[::-1]; RV.extend([[round(float(c), 4) for c in q] for q in pts]); RF.append([b, b + 1, b + 2, b + 3])
for key in sorted(LH):
    hh, ll = HH[key], LH[key]; y0, y1 = ll['y']; assert hh['y'] == ll['y']; hp = lambda u, y: hh['P'](u, hh['ty'](y)); lp = lambda u, y: ll['P'](u, ll['ty'](y)); c = np.mean([hp(.5, (y0 + y1) / 2), lp(.5, (y0 + y1) / 2)], 0)
    for u in (U0, U1): quad([hp(u, y0), hp(u, y1), lp(u, y1), lp(u, y0)], c)
    if abs(y0 - GY0) < 1e-9: quad([hp(U0, y0), hp(U1, y0), lp(U1, y0), lp(U0, y0)], c)      # aft end of the opening; forward, the liner itself ends at y 9.25 and there is nothing to join
REVEAL = {'file': 'SM_C03_Interior', 'name': 'windshield_reveal', 'V': RV, 'F': RF, 'smooth': [], 'open': True, 'convex': False, 'woundOutwardIn': 'UE'}
INT1 = [LIN1 if p['name'] == 'inner_liner' else p for p in INT0] + [REVEAL]
tri = lambda pcs: sum(len(f) - 2 for p in pcs for f in p['F']); ADD = {'hull': tri(HULL1) - tri(HULL0), 'interior': tri(INT1) - tri(INT0)}; ADD['total'] = ADD['hull'] + ADD['interior']
depth = [float(np.linalg.norm(np.array(RV[f[0]]) - np.array(RV[f[3]]))) for f in RF]
OPEN = {'bands': list(BANDS), 'conceptY': [GY0, GY1], 'ueX': [round(100 * GY0, 1), round(100 * GY1, 1)], 'uAlongBand': [U0, U1], 'hullFacesOpened': hrem, 'linerFacesOpened': lrem, 'linerEndsAtUEX': 925.0, 'revealQuads': len(RF), 'revealDepthCm': [round(min(depth), 1), round(max(depth), 1)],
        'keptBorders': 'u 0..0.06 and 0.94..1 of every band (the strips between neighbouring panes and under the mullion), and the loft before y 8.53 and after 9.84 under the two brows', 'openingsUECm': {}}
for j in BANDS:
    pts = np.array([HH[k]['P'](u, HH[k]['ty'](y)) for k in HH if k[0] == j for u in (U0, U1) for y in HH[k]['y']]); OPEN['openingsUECm'][str(j)] = {'min': [round(float(c), 1) for c in pts.min(0)], 'max': [round(float(c), 1) for c in pts.max(0)]}
# ------------------------------------------------------------------ backup: fixed treads on the existing boarding stair (numbers only)
ST = next(m for m in M0 if m['id'] == 'airlock_stair'); DZ = ST['design']; pitch = math.radians(DZ['pitchDeg']); rise = 100 * DZ['sillAboveGround']; T1 = {k: np.array(v['t1']) for k, v in ST['partTransforms'].items()}
def deployed(fn): V = np.array([v for p in L0['pieces'] if p['file'] == fn for v in p['V']]); return V @ T1[fn][:3, :3].T + T1[fn][:3, 3]
up, lo = deployed('SM_C03_AirlockStair'), deployed('SM_C03_AirlockStair_Lower'); nrm = np.array([0.0, math.sin(pitch), math.cos(pitch)]); run = np.array([0.0, math.cos(pitch), -math.sin(pitch)]); piv = np.array(ST['pivotUECm'], float)   # normal of the walking plane (up and outboard), and the way down the flight
hu, hl = (up - piv) @ nrm, (lo - piv) @ nrm; su, sl = (up - piv) @ run, (lo - piv) @ run
cands = []
for n in range(10, 15):
    r = rise / n; g = r / math.tan(pitch); cands.append({'risers': n, 'riserCm': round(r, 2), 'goingCm': round(g, 2), 'riserOk': r <= 20 + 1e-9, 'goingOk': g >= 25 - 1e-9})
ok = [c for c in cands if c['riserOk'] and c['goingOk']]; best = ok[0] if ok else None; tooth = (best['riserCm'] if best else 20.0) * math.cos(pitch)
closed = ST['bounds']['SM_C03_AirlockStair']['closedOrRestBounds']; AL = L0['layout']['airlock']; inner = next(m for m in M0 if m['id'] == 'airlock_inner_door')['bounds']['SM_C03_AirlockInnerDoor']['closedOrRestBounds']
STAIR = {'scope': 'feasibility numbers only; no mesh, no change to the ramp or its collision', 'source': {'mechanism': 'staging-p0/data/mechanisms.json airlock_stair', 'parts': ['SM_C03_AirlockStair', 'SM_C03_AirlockStair_Lower']}, 'limits': {'riserMaxCm': 20, 'goingMinCm': 25},
         'existing': {'pitchDeg': DZ['pitchDeg'], 'riseSillToGroundCm': rise, 'lengthToGroundCm': 100 * DZ['lengthToGround'], 'groundRunCm': 100 * DZ['groundRun'], 'widthCm': {'upper': 104.0, 'lower': 90.0}, 'lowerFlightSlidesCm': ST['extendCm']},
         'onThePitchLine': {'candidates': cands, 'fits': best, 'reading': 'at 38 degrees a going of 25 cm needs a riser of at least %.2f cm, and the riser may be at most 20: only %s risers divide the %.0f cm rise inside that window' % (25 * math.tan(pitch), best['risers'] if best else 'no number of', rise),
                            'marginCm': {'riserBelowLimit': round(20 - best['riserCm'], 2), 'goingAboveLimit': round(best['goingCm'] - 25, 2)} if best else None},
         'deployedSectionAcrossTheFlights': {'upperFlight': {'walkingFaceAbovePivotLineCm': round(float(hu.max()), 2), 'undersideCm': round(float(hu.min()), 2), 'alongRunCm': [round(float(su.min()), 1), round(float(su.max()), 1)]},
                                             'lowerFlight': {'walkingFaceAbovePivotLineCm': round(float(hl.max()), 2), 'undersideCm': round(float(hl.min()), 2), 'alongRunCm': [round(float(sl.min()), 1), round(float(sl.max()), 1)]},
                                             'stepBetweenTheTwoWalkingFacesCm': round(float(hl.max() - hu.max()), 2), 'overlapOfTheFlightsWhenDeployedCm': round(float(su.max() - sl.min()), 1)},
         'fixedTreadNeeds': {'toothHeightAboveTheWalkingFaceCm': round(tooth, 2), 'why': 'a fixed tread of riser r on a 38 degree flight stands r x cos(38) proud of the flight face'},
         'stowedEnvelope': {'stairClosedBoundsUECm': closed, 'airlockChamberY': AL['chamberY'], 'innerDoorClosedY': [inner['min'][1], inner['max'][1]], 'freeDepthInboardOfTheStowedStairCm': round(closed['min'][1] - AL['chamberY'][0], 1),
                            'note': 'the stowed stair is the outer airlock door; its walking faces look into the chamber, so fixed treads would stand into the chamber, outside the present closed bounds'},
         'conclusion': None}
STAIR['conclusion'] = {'pitchLine': 'feasible, barely: %d risers of %.2f cm with a going of %.2f cm' % (best['risers'], best['riserCm'], best['goingCm']) if best else 'not feasible',
                       'insideTheOriginalEnvelope': False, 'conflicts': ['fixed treads stand %.1f cm proud of each walking face; the closed bounds of the stair leave 0 cm for that (they would enter the chamber, which has %.0f cm of free depth, so the chamber could take them but the frozen envelope does not)' % (tooth, closed['min'][1] - AL['chamberY'][0]),
                                                                          'the lower flight is a drawer inside the upper one: its walking face lies %.1f cm below the upper face and it slides %.0f cm out of it. Treads %.1f cm proud on the lower flight cannot retract into the upper flight (%.1f cm short)' % (float(hu.max() - hl.max()), ST['extendCm'], tooth, tooth - float(hu.max() - hl.max())),
                                                                          'where the flights meet the walking face drops %.1f cm, a step that is neither a riser nor part of a going; the flights still overlap %.1f cm when deployed' % (float(hu.max() - hl.max()), float(su.max() - sl.min()))],
                       'whatWouldWork': 'treads that fold flat into the flight faces (levelling with the swing); that is new moving parts and a new envelope, not done here',
                       'clearOf': 'door sill, door leaf and ground are not the limit: the treads rise above the walking faces, away from the ground, and the top tread meets the sill line at Z %.0f' % piv[2]}
D = {'task': 'ART-SHIP-C03 windshield aperture candidate-p4-windshield (MAIN459)', 'contract': {'path': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-SHIP-C03-windshield-main459.json', 'sha256': sha(CONP)}, 'previous': PK, 'frame': L0['frame'], 'units': 'UE cm', 'camera': CT['camera'],
     'aperture': OPEN, 'addedTriangles': ADD, 'addedTriangleLimit': 800, 'hullPieces': HULL1, 'hullFaceTags': HTAG, 'interiorPieces': INT1, 'linerFaceTags': LTAG, 'stairFeasibility': STAIR, 'attempts': {'used': 1, 'allowed': 2}}
os.makedirs(W, exist_ok=True); json.dump(D, open(os.path.join(W, 'p4.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, separators=(',', ':'))
print('P4_LAYOUT hull faces opened', hrem, 'liner', lrem, 'reveal quads', len(RF), 'depth', OPEN['revealDepthCm'], '| added tris', ADD); print('  openings', OPEN['openingsUECm'])
print('  stair', json.dumps(STAIR['onThePitchLine']['fits']), STAIR['onThePitchLine']['marginCm'], STAIR['deployedSectionAcrossTheFlights'], STAIR['fixedTreadNeeds'], STAIR['stowedEnvelope']['freeDepthInboardOfTheStowedStairCm'])
