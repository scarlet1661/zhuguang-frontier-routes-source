# ART-SHIP-C03 boarding treads candidate-p6-boarding-treads (Claude, MAIN461): measurement and stop report. Pure Python + numpy + PIL. NO mesh.
# The contract asks for 11 folding treads "by the P5 feasibility scheme". Measuring the two frozen flights piece by piece shows that scheme
# rests on a wrong reading of the upper flight (mine, in candidate-p4 / p5): its walking face is not a plane at 17.7 cm, it is the inside of
# a door slab that follows the hull and slopes ACROSS the flight from 2.2 cm to 17.7 cm above the pivot line. Two arrangements are then
# worked through on the real section; both leave a conflict, so no tread mesh is built and the exact gaps and options are reported.
# Flight frame: s = down the 38 degree slope from the sill hinge line, h = normal to the slope (up and outboard), x = ship X.
# Usage: python p6_measure.py <游戏 root> <work dir>
import sys, os, json, math, hashlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont
ROOT, W = sys.argv[1:3]; HERE = os.path.dirname(os.path.abspath(__file__)); SHIP = os.path.dirname(HERE); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8'))
jd = lambda o, p: (os.makedirs(os.path.dirname(p), exist_ok=True), json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1))
PK = {'staging-p0': '285b7b653796fc5c333f462b52f80d64265f29bd272f60c0dce01c880a1f9fa6', 'candidate-p4-windshield': '639356915821d775f66f2f481b14622c0d05d9e0d88d655a5d81cd2e3f142334', 'candidate-p5-window-liner': '7ae54f2d83e637868d2e029f001b2d27cb858f8f372bf7b65b46e6f1e73a0a27'}
for k, want in PK.items():
    assert sha(os.path.join(SHIP, k, 'SHA256SUMS.txt')) == want, k
    for l in open(os.path.join(SHIP, k, 'SHA256SUMS.txt'), encoding='utf-8'): h, f = l.rstrip('\n').split('  ', 1); assert sha(os.path.join(SHIP, k, f.replace('/', os.sep))) == h, f
CONP = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', 'ArtContracts', 'ART-SHIP-C03-boarding-treads-main461.json'); CT = jl(CONP); assert CT['source']['sha256'] == PK['candidate-p5-window-liner'] and CT['maxAddedTriangles'] == 1800 and CT['maxAttempts'] == 2 and 'candidate-p6-boarding-treads' in CT['scope']
L0 = jl(os.path.join(SHIP, 'staging-p0', 'data', 'layout.json')); M0 = jl(os.path.join(SHIP, 'staging-p0', 'data', 'mechanisms.json'))['mechanisms']; P5S = jl(os.path.join(SHIP, 'candidate-p5-window-liner', 'data', 'stair-folding-treads.json')); P4S = jl(os.path.join(SHIP, 'candidate-p4-windshield', 'data', 'stair-tread-feasibility.json'))
ST = next(m for m in M0 if m['id'] == 'airlock_stair'); piv = np.array(ST['pivotUECm'], float); A = math.radians(ST['design']['pitchDeg']); SN, CS, TN = math.sin(A), math.cos(A), math.tan(A); nrm = np.array([0.0, SN, CS]); run = np.array([0.0, CS, -SN]); EXT = ST['extendCm']; GROUND = -260.0; SILL = piv[2]; RISE = SILL - GROUND
def frame(fn):
    T = np.array(ST['partTransforms'][fn]['t1']); out = []
    for p in L0['pieces']:
        if p['file'] == fn: Q = np.array(p['V']) @ T[:3, :3].T + T[:3, 3]; out.append((p['name'], np.stack([(Q - piv) @ run, (Q - piv) @ nrm, Q[:, 0]], 1)))
    return out
UP, LO = frame('SM_C03_AirlockStair'), frame('SM_C03_AirlockStair_Lower'); Z_of = lambda s, h: SILL - s * SN + h * CS; Y_of = lambda s, h: s * CS + h * SN       # ship Z, and Y outboard of the pivot line
# ------------------------------------------------------------------ 1. the real section of the two flights
cols = {}
for name, q in UP:
    c = name.split('_')[2]; e = cols.setdefault(c, {'x': [1e9, -1e9], 'pts': []}); e['x'] = [min(e['x'][0], float(q[:, 2].min())), max(e['x'][1], float(q[:, 2].max()))]; e['pts'] += q.tolist()
def face(pts, x, top=True):                                                   # inner (top) or outer (bottom) face height of a column at its x edge, at the joint of its first two rows (s about 29); the rows differ by under 0.3 cm
    P = np.array(pts); P = P[np.abs(P[:, 2] - x) < 0.01]; P = P[(P[:, 0] > 20) & (P[:, 0] < 40)]; return float(P[:, 1].max() if top else P[:, 1].min())
SECT = [{'column': c, 'x': [round(v, 1) for v in e['x']], 'innerFaceH': [round(face(e['pts'], e['x'][0]), 2), round(face(e['pts'], e['x'][1]), 2)], 'outerSkinH': [round(face(e['pts'], e['x'][0], False), 2), round(face(e['pts'], e['x'][1], False), 2)]} for c, e in sorted(cols.items())]
up_s = [min(float(q[:, 0].min()) for _, q in UP), max(float(q[:, 0].max()) for _, q in UP)]; lq = LO[0][1]; LOW = {'x': [float(lq[:, 2].min()), float(lq[:, 2].max())], 's': [round(float(lq[:, 0].min()), 1), round(float(lq[:, 0].max()), 1)], 'h': [round(float(lq[:, 1].min()), 2), round(float(lq[:, 1].max()), 2)]}
def inner_h(x):                                                               # inner face of the upper flight at ship X (mid flight), piecewise linear across the three columns
    for r in SECT:
        if r['x'][0] - 1e-9 <= x <= r['x'][1] + 1e-9: t = (x - r['x'][0]) / (r['x'][1] - r['x'][0]); return r['innerFaceH'][0] + t * (r['innerFaceH'][1] - r['innerFaceH'][0])
def outer_h(x):
    for r in SECT:
        if r['x'][0] - 1e-9 <= x <= r['x'][1] + 1e-9: t = (x - r['x'][0]) / (r['x'][1] - r['x'][0]); return r['outerSkinH'][0] + t * (r['outerSkinH'][1] - r['outerSkinH'][0])
hmax = max(max(r['innerFaceH']) for r in SECT); hmin = min(min(r['innerFaceH']) for r in SECT); xs = np.linspace(LOW['x'][0], LOW['x'][1], 181); over = [float(x) for x in xs if inner_h(x) > LOW['h'][0]]
REAL = {'upperFlight': {'what': 'the outer airlock door: an 8 cm slab following the hull, in three columns across the ship', 'alongSlopeCm': [round(v, 1) for v in up_s], 'columns': SECT, 'innerFaceHAcrossTheFlightCm': [round(hmin, 2), round(hmax, 2)], 'crossFallCm': round(hmax - hmin, 2), 'crossFallDeg': round(math.degrees(math.atan((hmax - hmin) / 104.0)), 1)},
        'lowerFlight': {**LOW, 'what': 'a flat 6 cm slab, the drawer'}, 'drawerInsideTheDoorSlab': {'fromX': round(min(over), 1), 'toX': round(max(over), 1), 'what': 'frozen overlap: over this width the door slab already stands in the drawer height (its inner face is above the drawer underside %.1f)' % LOW['h'][0]},
        'skinUnderTheDrawerAtX205Cm': round(LOW['h'][0] - outer_h(205.0), 2), 'whereTheP4P5NumberCameFrom': 'candidate-p4 / p5 took the largest value of the upper flight (%.1f, reached only along its fore edge X 212) as "the walking face" and compared it with the drawer top %.1f: hence "2.7 cm". Across the flight the door face is between %.1f cm below and %.1f cm above the drawer top' % (hmax, LOW['h'][1], LOW['h'][1] - hmin, hmax - LOW['h'][1])}
# ------------------------------------------------------------------ 2. the stair that the limits allow
N = 12; R = RISE / N; G = R / TN; PITCH_S = R / SN; THK = 2.0; HU, HL = hmax, LOW['h'][1]
STAIR = {'risers': N, 'riserCm': round(R, 3), 'goingCm': round(G, 3), 'marginCm': {'riser': round(20 - R, 3), 'going': round(G - 25, 3)}, 'hingeSpacingAlongSlopeCm': round(PITCH_S, 3)}
# ------------------------------------------------------------------ attempt 1: the P5 scheme exactly as written, on the real geometry
att1 = []
for t in P5S['treads']:
    h = HU if t['flight'] == 'upper' else HL; top = Z_of(t['hingeAlongSlopeCm'], h) + (THK if t['flight'] == 'upper' else 0.0); att1.append({'tread': t['tread'], 'flight': t['flight'], 'topZ': round(top, 2), 'shouldBeZ': t['topZ'], 'tooHighCm': round(top - t['topZ'], 2)})
A1 = {'what': 'candidate-p5 hinge positions (measured along the slope from the sill line) on planes at h %.1f (upper) and %.1f (lower)' % (HU, HL), 'treads': att1, 'firstRiserFromTheSillCm': round(SILL - att1[0]['topZ'], 2), 'lastRiserToTheGroundCm': round(att1[-1]['topZ'] - GROUND, 2),
      'result': 'fails: those planes lie %.1f and %.1f cm above the pivot line, so every tread comes out about %.0f cm too high. The first riser is %.1f cm and the last one %.1f cm (limit 20)' % (HU, HL, att1[0]['tooHighCm'], SILL - att1[0]['topZ'], att1[-1]['topZ'] - GROUND)}
# ------------------------------------------------------------------ attempt 2: hinges moved down the slope until every tread top is at its height
sU = lambda k: (SILL + HU * CS - (SILL - k * R - THK)) / SN; sL = lambda k: (SILL + HL * CS - (SILL - k * R - THK)) / SN       # flip-over plates on both flights: tread top = hinge + plate thickness
LU, LL = G, G + (HU - HL) / SN; rows = []
for k in range(0, N):
    su, sl = sU(k), sL(k); on_up = su <= up_s[1] + 1e-9 and su - LU >= 0; on_lo = sl - LL >= up_s[1] - 1e-9 and sl <= LOW['s'][1] + 1e-9
    rows.append({'tread': k, 'topZ': round(SILL - k * R, 2), 'upperHingeS': round(su, 2), 'fitsUpper': bool(on_up), 'lowerHingeS': round(sl, 2), 'fitsLowerClearOfTheUpper': bool(on_lo), 'carriedBy': 'upper' if on_up else 'lower' if on_lo else None,
                 'rearEdgeOutboardOfPivotCm': round(Y_of(su, HU) if on_up else Y_of(sl, HL), 2), 'nosingOutboardOfPivotCm': round((Y_of(su, HU) + LU) if on_up else (Y_of(sl, HL) + LL), 2)})
none = [r['tread'] for r in rows[1:] if r['carriedBy'] is None]; t0, t1 = rows[0], rows[1]; gap = t1['rearEdgeOutboardOfPivotCm'] - G; bridge_h = gap * SN; hump = [round(Z_of(10.0, inner_h(x)) - SILL, 1) for x in (114.5, 160.0, 205.5)]
A2 = {'what': 'hinges on the same two planes, moved %.1f cm down the slope so that every tread top is at its height; plates fold up the slope and flip over; lower plates %.2f cm long so that all nosings stay on one line' % (sU(1) - PITCH_S, LL), 'treads': rows[1:], 'split': {'upper': [r['tread'] for r in rows[1:] if r['carriedBy'] == 'upper'], 'lower': [r['tread'] for r in rows[1:] if r['carriedBy'] == 'lower'], 'none': none},
      'risersAndGoings': 'all %d risers %.2f cm and all goings %.2f cm from the first tread down, also across the joint' % (N, R, G),
      'topOfTheStair': {'firstTreadRearEdgeOutboardOfThePivotLineCm': t1['rearEdgeOutboardOfPivotCm'], 'unbridgedBetweenSillAndFirstRiserCm': round(gap, 2), 'why': 'a level tread cannot lie inside the door slab; at the height of tread 1 the plane the plates hinge on is this far outboard of the sill line',
                        'aTwelfthPlateAtSillHeight': {'fitsOnTheUpperFlight': bool(t0['fitsUpper']), 'covers': [t0['rearEdgeOutboardOfPivotCm'], t0['nosingOutboardOfPivotCm']], 'stillOpenCm': t0['rearEdgeOutboardOfPivotCm']},
                        'whatLiesInTheOpenPart': 'the hinge end of the door itself: 10 cm down the slope its inner face is %.1f / %.1f / %.1f cm relative to the sill at X 114.5 / 160 / 205.5 (a dip aft, a hump fore)' % tuple(hump),
                        'aFixedLevelBridgeWouldNeed': 'its outboard end %.1f cm above the hinge plane (h %.1f against %.1f): %.1f cm outside the closed bounds, into the airlock chamber' % (t0['rearEdgeOutboardOfPivotCm'] * 0 + (sU(0) * TN - HU), sU(0) * TN, HU, sU(0) * TN - HU),
                        'loweringTheBridge2cm': 'keeps it inside the bounds but then 12 risers share %.0f cm: riser %.2f, going %.2f cm (limit 25) - %.2f cm short' % (RISE - 2, (RISE - 2) / N, (RISE - 2) / N / TN, 25 - (RISE - 2) / N / TN)},
      'otherConflicts': ['folded upper plates (h %.1f..%.1f) and the drawer (h %.1f..%.1f) both run into the door slab where its inner face is higher: from X %.1f for the drawer (frozen) and from X %.1f for the plates; cutting that away down to the drawer leaves a door skin of only %.2f cm at X 205' % (HU - THK, HU, LOW['h'][0], LOW['h'][1], min(over), next(float(x) for x in xs if inner_h(x) > HU - THK), LOW['h'][0] - outer_h(205.0)),
                         'along the aft edge the plates stand %.1f cm above the door face (X 114.5): they need a side frame that high there, and none at the fore edge' % (HU - THK - inner_h(114.5))],
      'treadAtTheJoint': None if not none else {'tread': none[0], 'onTheUpperFlight': 'its hinge would be %.1f cm past the end of the upper flight' % (sU(none[0]) - up_s[1]), 'onTheLowerFlight': 'its hinge (s %.1f) is clear of the upper flight, but folded it reaches back to s %.1f, %.1f cm under the end of the upper flight and %.1f cm under the folded tread %d' % (sL(none[0]), sL(none[0]) - LL, up_s[1] - (sL(none[0]) - LL), max(0.0, sU(none[0] - 1) - (sL(none[0]) - LL)), none[0] - 1),
                          'consequence': 'it can only ride on the lower flight and must open after tread %d and fold before it: one more ordering rule inside the tread phase' % (none[0] - 1)},
      'result': '%d treads place cleanly (%d on the upper flight, %d on the lower) and tread %s only with an ordering rule, but the stair cannot start at the sill: %.1f cm at the top stay unbridged inside the frozen pivot, outline and closed bounds' % (sum(r['carriedBy'] is not None for r in rows[1:]), sum(r['carriedBy'] == 'upper' for r in rows[1:]), sum(r['carriedBy'] == 'lower' for r in rows[1:]), none, t0['rearEdgeOutboardOfPivotCm'])}
OPTIONS = [{'id': 'A', 'change': 'allow one landing part to stand %.1f cm (rounded up: 3 cm) beyond the closed bounds into the airlock chamber' % (sU(0) * TN - HU), 'effect': 'room for a level landing from the sill to the first riser (chamber free depth is %.0f cm). Not designed here: a level landing also crosses the height of the stowed drawer between s %.0f and %.0f, so it would have to fold as well' % (P4S['stowedEnvelope']['freeDepthInboardOfTheStowedStairCm'], LOW['s'][0] - EXT, (HL + THK / CS) / TN), 'keeps': 'pivot, slide, outline outside, limits 20 / 25'},
           {'id': 'B', 'change': 'relax the going from 25 to 24.8 cm', 'effect': 'the bridge can sit 2 cm lower and stay inside the closed bounds', 'keeps': 'everything else'},
           {'id': 'C', 'change': 'accept that the stair starts %.0f cm outboard of the sill, with the door hinge end as the floor in between' % t0['rearEdgeOutboardOfPivotCm'], 'effect': 'no new permission, but an uneven strip (dip aft, hump fore) before the first level surface', 'keeps': 'everything'},
           {'id': 'D', 'change': 'leave the ramp as it is (no treads)', 'effect': 'the 38 degree ramp already passed the native walk test at MAIN453', 'keeps': 'everything'}]
D = {'schema': 'c03-boarding-treads-stop-report/1', 'task': 'ART-SHIP-C03 boarding treads candidate-p6-boarding-treads (MAIN461): stop report, no mesh', 'contract': {'path': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-SHIP-C03-boarding-treads-main461.json', 'sha256': sha(CONP)}, 'previous': PK, 'units': 'cm; flight frame s / h / x as in the header of p6_measure.py',
     'built': {'treadMeshes': 0, 'changedFiles': 0, 'why': 'two worked arrangements both leave a conflict; a mesh on the wrong premise would have to be thrown away'}, 'correction': {'of': ['candidate-p4-windshield/data/stair-tread-feasibility.json', 'candidate-p5-window-liner/data/stair-folding-treads.json'], 'wrong': ['"walking face of the upper flight 17.7 cm" as if it were a plane', '"2.7 cm step between the two walking faces"', 'hinge positions measured from the sill line', '"feasible, nothing that cannot be met"'], 'stillTrue': ['12 risers of %.2f cm and a going of %.2f cm are the only count inside the limits at 38 degrees' % (R, G), 'fixed treads do not fit the stowed stair', 'lower-flight plates clear the upper flight only late in the slide'], 'cause': 'I read the maximum of a face that slopes across the flight as the face'},
     'realSection': REAL, 'stair': STAIR, 'attempt1': A1, 'attempt2': A2, 'attempts': {'used': 2, 'allowed': 2}, 'options': OPTIONS, 'backup': {'collisionProposal': None, 'walkabilityTable': None, 'why': 'both describe treads that do not exist yet; they follow once an option is chosen'}, 'unrealVerified': False, 'gpuVerified': False, 'installed': False}
jd(D, os.path.join(W, 'data', 'boarding-treads-findings.json'))
# ------------------------------------------------------------------ two drawings from the measured numbers
def font(n):
    for fn in ('msyh.ttc', 'simhei.ttf', 'arial.ttf'):
        try: return ImageFont.truetype('C:/Windows/Fonts/' + fn, n)
        except Exception: pass
    return ImageFont.load_default()
os.makedirs(os.path.join(W, 'views'), exist_ok=True)
im = Image.new('RGB', (1600, 900), '#14232d'); dr = ImageDraw.Draw(im); dr.text((40, 24), '登船梯横剖：上段梯不是平板（展开姿态，梯中部）', font=font(30), fill='#e7eef0'); dr.text((40, 70), '由冻结件顶点画出的 CPU 示意图，非引擎画面。横轴为船体 X（左为船尾侧），纵轴为垂直于坡面的高度 h，纵向放大 6 倍。', font=font(20), fill='#a7bec8')
pos = lambda x, h: (150 + (x - 100) * 11.0, 640 - h * 16.0)
for r in SECT: dr.polygon([pos(r['x'][0], r['outerSkinH'][0]), pos(r['x'][1], r['outerSkinH'][1]), pos(r['x'][1], r['innerFaceH'][1]), pos(r['x'][0], r['innerFaceH'][0])], outline='#f2f5f6', fill='#2d4350', width=3)
dr.rectangle([pos(LOW['x'][0], LOW['h'][1]), pos(LOW['x'][1], LOW['h'][0])], outline='#ffbd70', width=3); dr.line([pos(104, 0), pos(216, 0)], fill='#667c89', width=2); dr.text((pos(216, 0)[0] + 6, pos(216, 0)[1] - 12), '枢轴线 h 0', font=font(18), fill='#a7bec8')
dr.line([pos(104, HU), pos(216, HU)], fill='#70d4d2', width=2); dr.text((pos(216, HU)[0] + 6, pos(216, HU)[1] - 12), 'h %.1f' % HU, font=font(18), fill='#70d4d2')
dr.text((40, 720), '白框：上段梯（外气闸门，8 厘米厚，随船壳弯曲）。内面从后侧 h %.1f 斜到前侧 h %.1f，横向落差 %.1f 厘米。' % (hmin, hmax, hmax - hmin), font=font(21), fill='#e2e8e9')
dr.text((40, 758), '橙框：下段梯（抽屉，h %.1f 到 %.1f）。从 X %.0f 起它已经和门板重叠；X 205 处它离门外皮只有 %.2f 厘米。' % (LOW['h'][0], LOW['h'][1], min(over), LOW['h'][0] - outer_h(205.0)), font=font(21), fill='#e2e8e9')
dr.text((40, 796), '青线：P4 / P5 当成"上段行走面"的 h %.1f，其实只是前侧边缘的最高点。"2.7 厘米落差"由此而来，并不成立。' % HU, font=font(21), fill='#e2e8e9'); im.save(os.path.join(W, 'views', 'section-1-across-the-flights.png'))
im = Image.new('RGB', (1600, 900), '#14232d'); dr = ImageDraw.Draw(im); dr.text((40, 24), '登船梯侧视：踏板能排下，但梯顶接不到门槛（第二次排布）', font=font(30), fill='#e7eef0'); dr.text((40, 70), '由实测数字画出的 CPU 示意图，非引擎画面。左为船内，右为船外；单位厘米。', font=font(20), fill='#a7bec8')
pos = lambda y, z: (150 + y * 3.6, 150 + (SILL - z) * 2.55)
dr.line([pos(-25, GROUND), pos(360, GROUND)], fill='#667c89', width=3); dr.text((pos(300, GROUND)[0], pos(0, GROUND)[1] + 6), '地面', font=font(18), fill='#a7bec8'); dr.line([pos(-25, SILL), pos(0, SILL)], fill='#f2f5f6', width=5); dr.text((pos(-25, SILL)[0], pos(0, SILL)[1] - 30), '门槛', font=font(18), fill='#e2e8e9')
for hh, col in ((0.0, '#667c89'), (HL, '#ffbd70'), (HU, '#70d4d2')): dr.line([pos(Y_of(0, hh), Z_of(0, hh)), pos(Y_of(LOW['s'][1] if hh != HU else up_s[1], hh), Z_of(LOW['s'][1] if hh != HU else up_s[1], hh))], fill=col, width=2)
for r in rows[1:]:
    if r['carriedBy']: dr.rectangle([pos(r['rearEdgeOutboardOfPivotCm'], r['topZ']), pos(r['nosingOutboardOfPivotCm'], r['topZ'] - THK)], outline='#f2f5f6', fill='#f2f5f6')
dr.rectangle([pos(t0['rearEdgeOutboardOfPivotCm'], SILL), pos(t0['nosingOutboardOfPivotCm'], SILL - THK)], outline='#f48d7e', width=2); a, b = pos(0, SILL), pos(t0['rearEdgeOutboardOfPivotCm'], SILL); dr.line([(a[0], a[1] - 24), (b[0], b[1] - 24)], fill='#f48d7e', width=3)
dr.text((a[0] + 4, a[1] - 54), '接不上的 %.1f 厘米' % t0['rearEdgeOutboardOfPivotCm'], font=font(20), fill='#f48d7e')
dr.text((40, 786), '白：能直接排下的踏板（上段 %d 块，下段 %d 块；第 7 块在交接处，另需先后顺序），踢面 %.2f、踏面 %.2f。青 / 橙 / 灰线：铰线平面、抽屉顶、枢轴线。' % (len(A2['split']['upper']), len(A2['split']['lower']), R, G), font=font(20), fill='#e2e8e9')
dr.text((40, 822), '红框：即使再加一块与门槛等高的板，它的里端仍在门槛外 %.1f 厘米；这一段的地面是门板的铰接端，后侧下凹、前侧上凸。' % t0['rearEdgeOutboardOfPivotCm'], font=font(20), fill='#e2e8e9')
dr.text((40, 858), '要用一块固定平桥补上，它得比闭合包络多伸进气闸舱 %.1f 厘米；压低 2 厘米留在包络内，踏面就只剩 %.2f 厘米。' % (sU(0) * TN - HU, (RISE - 2) / N / TN), font=font(20), fill='#e2e8e9'); im.save(os.path.join(W, 'views', 'section-2-side-elevation.png'))
# ------------------------------------------------------------------ self-checks of the measurement, and the reuse list (nothing is replaced)
res = {}
def check(k, v): res[k] = bool(v)
check('the flight frame reproduces the frozen design: lower flight ends on the ground (lowest point %.2f cm above it), sill hinge at Z %.0f, pitch %.0f degrees' % (Z_of(LOW['s'][1], LOW['h'][0]) - GROUND, SILL, ST['design']['pitchDeg']), 0 <= Z_of(LOW['s'][1], LOW['h'][0]) - GROUND < 8 and abs(RISE - 100 * ST['design']['sillAboveGround']) < 1e-6)
check('the upper flight inner face is not level across the flight: h %.2f at X 108, %.2f at X 212 (cross fall %.1f cm); each column is 8.00 cm thick' % (hmin, hmax, hmax - hmin), hmax - hmin > 10 and all(abs(r['innerFaceH'][i] - r['outerSkinH'][i] - 8.0) < 0.01 for r in SECT for i in (0, 1)))
check('candidate-p4 / p5 used %.1f and %.1f as the two walking faces (their "2.7 cm"): the first is only the maximum of the sloping face' % (P4S['deployedSectionAcrossTheFlights']['upperFlight']['walkingFaceAbovePivotLineCm'], P4S['deployedSectionAcrossTheFlights']['lowerFlight']['walkingFaceAbovePivotLineCm']), abs(P4S['deployedSectionAcrossTheFlights']['upperFlight']['walkingFaceAbovePivotLineCm'] - hmax) < 0.1 and abs(-P4S['deployedSectionAcrossTheFlights']['stepBetweenTheTwoWalkingFacesCm'] - (hmax - HL)) < 0.1)
check('attempt 1 (candidate-p5 positions): first riser %.1f cm, last riser %.1f cm; limit 20' % (A1['firstRiserFromTheSillCm'], A1['lastRiserToTheGroundCm']), A1['lastRiserToTheGroundCm'] > 20 and len(att1) == 11)
check('attempt 2: every placed tread has riser %.2f and going %.2f; nosings on one line across the joint' % (R, G), R <= 20 and G >= 25 and all(abs((b['nosingOutboardOfPivotCm'] - a['nosingOutboardOfPivotCm']) - G * (b['tread'] - a['tread'])) < 0.02 for a, b in zip([r for r in rows if r['carriedBy']], [r for r in rows if r['carriedBy']][1:])))
check('attempt 2: %.1f cm between the sill line and the first level surface cannot be bridged inside the closed bounds (a bridge needs %.1f cm more; 2 cm lower leaves a going of %.2f)' % (t0['rearEdgeOutboardOfPivotCm'], sU(0) * TN - HU, (RISE - 2) / N / TN), t0['rearEdgeOutboardOfPivotCm'] > 25 and sU(0) * TN - HU > 0 and (RISE - 2) / N / TN < 25)
P5R = jl(os.path.join(SHIP, 'candidate-p5-window-liner', 'data', 'reuse.json')); G5 = jl(os.path.join(SHIP, 'candidate-p5-window-liner', 'reports', 'geometry-p5.json'))
reused = P5R['reusedByPath'] + [{'path': 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p5-window-liner/fbx/SM_C03_Interior.fbx', 'sha256': G5['files']['SM_C03_Interior']['sha256'], 'triangles': G5['files']['SM_C03_Interior']['triangles']}]
for r_ in reused: assert sha(os.path.join(ROOT, r_['path'].replace('/', os.sep))) == r_['sha256'], r_['path']
check('nothing replaced or added: all %d current files are reused by path and SHA; whole ship still %d triangles' % (len(reused), G5['wholeShipTriangles']), len(reused) == 44 and sum(r_.get('triangles', 0) for r_ in reused) == G5['wholeShipTriangles'])
jd({'schema': 'c03-reuse-p6/1', 'previous': PK, 'replacedHere': [], 'addedHere': [], 'reusedByPath': reused, 'superseded': {'candidate-p4-windshield/data/stair-tread-feasibility.json': 'its section numbers and envelope conclusion', 'candidate-p5-window-liner/data/stair-folding-treads.json': 'the whole scheme (frozen packages are not edited; this report is the correction)'}}, os.path.join(W, 'data', 'reuse.json'))
jd({'passed': sum(res.values()), 'total': len(res), 'checks': res, 'errors': [k for k, v in res.items() if not v], 'unmet': ['11 articulated treads: not built (see data/boarding-treads-findings.json)', 'backup collision proposal and walkability table: not written, they depend on the treads']}, os.path.join(W, 'reports', 'check-p6.json'))
print('P6_CHECK %d/%d' % (sum(res.values()), len(res)), [k for k, v in res.items() if not v])
print('P6_MEASURE section', SECT, '| lower', LOW, '| crossfall', REAL['upperFlight']['crossFallCm'], '| drawer in slab from X', REAL['drawerInsideTheDoorSlab']['fromX'], 'skin at 205', REAL['skinUnderTheDrawerAtX205Cm'])
print('  attempt1', A1['result']); print('  attempt2', A2['split'], '|', A2['result']); print('   top', json.dumps(A2['topOfTheStair'], ensure_ascii=False)); [print('   ', c) for c in A2['otherConflicts']]
