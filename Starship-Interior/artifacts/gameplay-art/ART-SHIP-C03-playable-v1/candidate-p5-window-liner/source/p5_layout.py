# ART-SHIP-C03 window liner candidate-p5-window-liner (Claude, MAIN460): the single definition. Pure Python + numpy, ship UE cm.
# candidate-p4-windshield opened hull and liner behind the panes, but the frozen liner ends at X 925 (concept y 9.25): from there to the front
# of the panes (X 984) the openings had no inner surround and showed the inside of the hull border strips. Here the liner border strips of
# the six glass bands and the reveal walls are continued from X 925 to the front of the openings, and closed at the front end.
# Only SM_C03_Interior changes (inner_liner and windshield_reveal); everything else is read from the frozen packages.
# Backup (numbers only, no mesh): folding treads on the two existing stair flights.
# Usage: python p5_layout.py <游戏 root> <work dir>
import sys, os, json, math, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); from tri_kit import tri_of, pairs
ROOT, W = sys.argv[1:3]; SHIP = os.path.dirname(HERE); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8'))
PK = {'staging-p0': '285b7b653796fc5c333f462b52f80d64265f29bd272f60c0dce01c880a1f9fa6', 'candidate-p1-mechanisms': 'eaf6cb6bc0d0b5b0f2c308746d4eb89bcac5588b40480f49e5f95609d064f55f', 'candidate-p1-mechanisms-r1': '319d288f610bdca9b02a90c6f5c1cd3e19eb906786c5bcf69c9ea0b55fefa1f7',
      'candidate-p2-lift-support': '60bc8fbc78cb2c4f7f5858ef8d5886ae2760821f75bf1da4b397426872bf4bd8', 'candidate-p2-lift-support-r1': '1df26bc3b2520a377d3dfc7303740938cc514bb16c70e88ea2a66a15a1f5c206', 'candidate-p3-cockpit-r1': 'c40711ef0df19c67edfa9fc0626b7393fe8164d7bd5fce1bca69ffa61195a1ed',
      'candidate-p4-windshield': '639356915821d775f66f2f481b14622c0d05d9e0d88d655a5d81cd2e3f142334'}
for k, want in PK.items():
    assert sha(os.path.join(SHIP, k, 'SHA256SUMS.txt')) == want, k
    for l in open(os.path.join(SHIP, k, 'SHA256SUMS.txt'), encoding='utf-8'): h, f = l.rstrip('\n').split('  ', 1); assert sha(os.path.join(SHIP, k, f.replace('/', os.sep))) == h, f
CONP = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', 'ArtContracts', 'ART-SHIP-C03-window-liner-main460.json'); CT = jl(CONP)
assert CT['source']['sha256'] == PK['candidate-p4-windshield'] and CT['allowedFile'] == 'SM_C03_Interior.fbx' and CT['maxAddedTriangles'] == 400 and CT['requireVisibleBenefit'] is True and CT['camera'] == {'cm': [842, 0, 220], 'horizontalFov': 76, 'aspect': '16:9', 'yaws': [0, -30.5, 30.5]}
CON = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'ship-concepts', 'snowowl-c03-v2'); sys.path.insert(0, CON); import c03_hull as H
L0 = jl(os.path.join(SHIP, 'staging-p0', 'data', 'layout.json')); P4 = jl(os.path.join(SHIP, 'candidate-p4-windshield', 'data', 'p4.json')); M0 = jl(os.path.join(SHIP, 'staging-p0', 'data', 'mechanisms.json'))['mechanisms']; ST4 = jl(os.path.join(SHIP, 'candidate-p4-windshield', 'data', 'stair-tread-feasibility.json'))
G0, G1 = H.ZONES['glass']; GY0, GY1 = G0 + 0.08, G1 - 0.06; U0, U1 = 0.06, 0.94; BANDS = range(6, 12); STN = [9.25, 9.5, 9.6, 9.75, 9.9]; assert P4['aperture']['conceptY'] == [GY0, GY1] and P4['aperture']['linerEndsAtUEX'] == 925.0
def liner_p0(y): s = H.section(y); return [(x - math.copysign(H.WALL, x) if abs(x) > H.WALL else 0.0, z - H.WALL * .6 if z > 1.2 + 1.0 else z) for x, z in s]   # c3_layout.liner, the frozen rule
# Forward of X 925 the frozen rule stops lowering a roof point once the tapering nose brings it under Z 220, which would lay the liner on the
# hull skin and through the front brow. The continuation keeps, for every section point, the offset it has at the last frozen station (X 925).
LOWER = [z > 1.2 + 1.0 for _, z in H.section(STN[0])]
def liner(y): s = H.section(y); return [(x - math.copysign(H.WALL, x) if abs(x) > H.WALL else 0.0, z - H.WALL * .6 if LOWER[i] else z) for i, (x, z) in enumerate(s)]
assert liner(STN[0]) == liner_p0(STN[0])
ue = lambda x, y, z: np.array([100 * y, 100 * x, 100 * z])
def surf(sec, j, ya, yb):                                                     # bilinear point of section edge j between two stations: u along the edge, y between the stations
    sa, sb = sec(ya), sec(yb); a0, a1, b0, b1 = ue(sa[j][0], ya, sa[j][1]), ue(sa[(j + 1) % H.N][0], ya, sa[(j + 1) % H.N][1]), ue(sb[j][0], yb, sb[j][1]), ue(sb[(j + 1) % H.N][0], yb, sb[(j + 1) % H.N][1])
    return lambda u, y: (1 - (y - ya) / (yb - ya)) * ((1 - u) * a0 + u * a1) + (y - ya) / (yb - ya) * ((1 - u) * b0 + u * b1)
INT0 = P4['interiorPieces']; LIN0 = next(p for p in INT0 if p['name'] == 'inner_liner'); REV0 = next(p for p in INT0 if p['name'] == 'windshield_reveal')
LV = [list(v) for v in LIN0['V']]; LF = [list(f) for f in LIN0['F']]; LTAG = list(P4['linerFaceTags']); RV = [list(v) for v in REV0['V']]; RF = [list(f) for f in REV0['F']]; NEWL = []; NEWR = []
def addq(V, F, pts): b = len(V); V.extend([[round(float(c), 4) for c in q] for q in pts]); F.append([b, b + 1, b + 2, b + 3])
def reveal(pts, centre): n = np.cross(pts[1] - pts[0], pts[2] - pts[0]); m = np.mean(pts, 0); pts = pts if np.dot(n, centre - m) > 0 else pts[::-1]; addq(RV, RF, pts); NEWR.append(pts)
for j in BANDS:
    for ya, yb in zip(STN, STN[1:]):
        Lp, Hp = surf(liner, j, ya, yb), surf(H.section, j, ya, yb); ye = min(yb, GY1); c = (Hp(.5, (ya + ye) / 2) + Lp(.5, (ya + ye) / 2)) / 2
        for (u0, u1, y0, y1) in ((0, U0, ya, yb), (U1, 1, ya, yb), (U0, U1, ye, yb)):                   # liner border strips beside the opening, and the strip in front of it; same vertex order as the frozen liner faces
            if y1 - y0 > 1e-9: q = [Lp(u0, y0), Lp(u1, y0), Lp(u1, y1), Lp(u0, y1)]; addq(LV, LF, q); LTAG.append('p5 liner strip beside or before the panes'); NEWL.append(q)
        for u in (U0, U1): reveal([Hp(u, ya), Hp(u, ye), Lp(u, ye), Lp(u, ya)], c)                         # reveal side walls, continued from X 925
        if ye < yb - 1e-9: reveal([Hp(U0, ye), Hp(U1, ye), Lp(U1, ye), Lp(U0, ye)], c)                     # front end wall of the opening at the front edge of the panes
LIN1 = dict(LIN0, V=LV, F=LF); REV1 = dict(REV0, V=RV, F=RF); INT1 = [LIN1 if p['name'] == 'inner_liner' else REV1 if p['name'] == 'windshield_reveal' else p for p in INT0]
tri = lambda pcs: sum(len(f) - 2 for p in pcs for f in p['F']); ADDED = tri(INT1) - tri(INT0); newpts = np.array([q for quad in NEWL + NEWR for q in quad]); REGION = {'min': [round(float(c), 1) for c in newpts.min(0)], 'max': [round(float(c), 1) for c in newpts.max(0)]}
assert 925.0 - 1e-6 <= newpts[:, 0].min() and newpts[:, 0].max() <= 990.0 + 1e-6 and len(NEWL) == 54 and len(NEWR) == 54, (REGION, len(NEWL), len(NEWR))
# what the new faces come near (real triangles): they must touch nothing but the liner edge and the hull opening edge they start from
# The new faces start exactly on the edges of the frozen liner and of the hull openings, and the loft quads are slightly twisted, so a test of
# the full faces reports grazing contacts along those seams. Each new quad is therefore tested drawn in by 0.6 cm toward its centre: what
# remains is a real crossing.
def drawn_in(quad, by=0.6): q = np.array(quad, float); c = q.mean(0); return [list(p + (c - p) / np.linalg.norm(c - p) * by) for p in q]
NT = np.concatenate([tri_of(drawn_in(quad), [[0, 1, 2, 3]], both=True) for quad in NEWL + NEWR]); CLR = {}
def grp(fn, name): return 'cockpit screens' if name.startswith('instrument_') and name != 'instrument_console' else 'console' if name == 'instrument_console' else 'glass' if fn == 'SM_C03_Glass' else 'brow and mullion' if name.startswith('canopy_') else 'hull skin' if name.startswith('hull_shell') else 'frozen liner and reveal' if name in ('inner_liner', 'windshield_reveal') else None
for fn, pcs in (('SM_C03_Interior', INT0), ('SM_C03_Hull', P4['hullPieces']), ('SM_C03_Glass', [p for p in L0['pieces'] if p['file'] == 'SM_C03_Glass'])):
    for p in pcs:
        g = grp(fn, p['name'])
        if g is None: continue
        T = tri_of(p['V'], p['F'], both=True); T = T[(T[..., 0].max(1) > 900) & (T[..., 2].max(1) > 100)]; h, d = pairs(NT, T, near=30.0); e = CLR.setdefault(g, {'hits': 0, 'min': 30.0}); e['hits'] += h; e['min'] = round(min(e['min'], d), 3)
# per-face tags of the frozen p4 hull for the visibility count: the inside of the hull around the openings between X 925 and 990
HVIS = {}
for p in P4['hullPieces']:
    if not p['name'].startswith('hull_shell'): continue
    tg = P4['hullFaceTags'][p['name']]; V = np.array(p['V']); HVIS[p['name']] = ['surround' if t != 'skin' and 925.0 <= float(V[f][:, 0].mean()) <= 990.0 else 'elsewhere' for t, f in zip(tg, p['F'])]
# ------------------------------------------------------------------ backup: folding treads on the two existing flights (numbers only)
ST = next(m for m in M0 if m['id'] == 'airlock_stair'); pitch = math.radians(ST['design']['pitchDeg']); rise = 100 * ST['design']['sillAboveGround']; sec4 = ST4['deployedSectionAcrossTheFlights']; drop = -sec4['stepBetweenTheTwoWalkingFacesCm']; ext = ST['extendCm']
n_r = ST4['onThePitchLine']['fits']['risers']; r = rise / n_r; g = r / math.tan(pitch); pitch_s = r / math.sin(pitch); up_end = sec4['upperFlight']['alongRunCm'][1]; lo_rng = sec4['lowerFlight']['alongRunCm']; THK, RUNCL = 2.0, 0.5
shift = drop / math.tan(pitch); longer = drop / math.sin(pitch); TREADS = []; unmet = []
for k in range(1, n_r):
    s = k * pitch_s; row = {'tread': k, 'topBelowSillCm': round(k * r, 2), 'topZ': round(ST['pivotUECm'][2] - k * r, 2)}
    if s <= up_end + 1e-9 and s - g >= 0:                                       # upper flight: hinge at the nosing height on the upper face; the plate lies flat UP the slope when stowed and flips over (180 - 38 degrees) to level
        row.update({'flight': 'upper', 'hingeAlongSlopeCm': round(s, 2), 'plateCm': round(g, 2), 'foldedFootprintAlongSlopeCm': [round(s - g, 2), round(s, 2)], 'swingDeg': round(180 - math.degrees(pitch), 1), 'foldsToward': 'up the slope'})
    else:                                                                       # lower flight: its face is `drop` lower, so the hinge sits `shift` further up the slope and the plate is `longer` so that the nosings stay on one line
        sl = s - shift; row.update({'flight': 'lower', 'hingeAlongSlopeCm': round(sl, 2), 'plateCm': round(g + longer, 2), 'foldedFootprintAlongSlopeCm': [round(sl, 2), round(sl + g + longer, 2)], 'swingDeg': round(math.degrees(pitch), 1), 'foldsToward': 'down the slope',
                                    'hingeInLowerFlightStowedCm': round(sl - ext, 2), 'clearOfTheUpperFlightAfterSlideCm': round(max(0.0, up_end + ext - sl), 1), 'clearAtSlideFraction': round(max(0.0, up_end + ext - sl) / ext, 3)})
        if sl < up_end - 1e-9: unmet.append('tread %d: its hinge would lie %.1f cm inside the part of the lower flight that stays under the upper flight' % (k, up_end - sl))
        if sl + g + longer > lo_rng[1] + 1e-9: unmet.append('tread %d: folded, it would overhang the lower flight end by %.1f cm' % (k, sl + g + longer - lo_rng[1]))
    TREADS.append(row)
upper = [t for t in TREADS if t['flight'] == 'upper']; lower = [t for t in TREADS if t['flight'] == 'lower']
gaps_u = [round(b['foldedFootprintAlongSlopeCm'][0] - a['foldedFootprintAlongSlopeCm'][1], 2) for a, b in zip(upper, upper[1:])]; gaps_l = [round(b['foldedFootprintAlongSlopeCm'][0] - a['foldedFootprintAlongSlopeCm'][1], 2) for a, b in zip(lower, lower[1:])]
MECH = {'schema': 'c03-stair-folding-treads/1', 'scope': 'mechanism feasibility only: sizes, drive relation, needed room and what cannot be met. No mesh, no collision change, no handrails', 'kept': ['sill hinge and the 133.95 degree swing of both flights', 'the %.2f cm slide of the lower flight' % ext, 'outer outline and closed bounds of both flights', 'pitch %.0f degrees' % ST['design']['pitchDeg']],
        'stair': {'risers': n_r, 'riserCm': round(r, 3), 'goingCm': round(g, 3), 'treadPlates': n_r - 1, 'hingeSpacingAlongSlopeCm': round(pitch_s, 3), 'limits': {'riserMaxCm': 20, 'goingMinCm': 25}, 'note': '12 risers need 11 tread plates; the sill is the top landing and the ground the bottom one'},
        'treads': TREADS, 'split': {'upperFlightCarries': [t['tread'] for t in upper], 'lowerFlightCarries': [t['tread'] for t in lower], 'why': 'the upper flight face ends %.1f cm down the slope; a plate folding down the slope from tread %d would overhang that end, so the upper plates fold up the slope instead and flip over' % (up_end, upper[-1]['tread'])},
        'joint': {'faceDropCm': round(drop, 2), 'how': 'the lower flight hinges sit %.2f cm further up the slope and its plates are %.2f cm longer (%.2f instead of %.2f); every nosing then lies on one line, so all %d risers are %.2f cm and every going %.2f cm, also across the joint' % (shift, longer, g + longer, g, n_r, r, g),
                  'goingAcrossTheJointCm': round(g, 2), 'riserAcrossTheJointCm': round(r, 2)},
        'stowed': {'plateThicknessCm': THK, 'where': 'each plate lies flat in the face of its flight: the upper plates are the top %.1f cm of the upper flight, the lower plates are let into the top %.1f cm of the %.1f cm lower flight slab' % (THK, THK, sec4['lowerFlight']['walkingFaceAbovePivotLineCm'] - sec4['lowerFlight']['undersideCm']),
                   'gapBetweenFoldedPlatesAlongSlopeCm': {'upper': gaps_u, 'lower': gaps_l}, 'drawerClearanceCm': round(drop - THK, 2), 'drawerNeeds': 'upper plates plus running clearance = %.1f cm of the %.1f cm between the two faces: over the drawer the upper flight face can be nothing but the plates and their frame' % (THK + RUNCL, drop),
                   'outsideTheClosedBounds': 0.0},
        'deployed': {'nosingAboveFaceCm': round(g * math.sin(pitch), 2), 'upperPlateSweepRadiusCm': round(g, 2), 'firstUpperPlateFoldedStartsAtCm': upper[0]['foldedFootprintAlongSlopeCm'][0], 'lastLowerPlateEndsBeforeFlightEndCm': round(lo_rng[1] - lower[-1]['foldedFootprintAlongSlopeCm'][1], 2), 'openRisers': True},
        'drive': {'input': 'the existing airlock_stair t only', 'upperPlates': 'one push rod per side links the %d upper plates; they flip %.0f degrees after the swing is complete (t >= 0.7), all together' % (len(upper), 180 - math.degrees(pitch)),
                  'lowerPlates': 'one push rod links the %d lower plates; each can rise %.0f degrees only once it has left the upper flight' % (len(lower), math.degrees(pitch)), 'lowerPlatesClearAtSlideFraction': {str(t['tread']): t['clearAtSlideFraction'] for t in lower},
                  'neededPhase': 'the last lower plate to clear (tread %d) does so at %.0f%% of the slide; with one rod for all lower plates they rise in the last %.0f%% of the slide or in a phase after t = 1. The frozen mechanism has no such phase: engineering has to add it' % (lower[0]['tread'], 100 * lower[0]['clearAtSlideFraction'], 100 * (1 - lower[0]['clearAtSlideFraction'])),
                  'retract': 'reverse order: plates flat first, then the slide, then the swing'},
        'cannotBeMet': unmet, 'needsADecision': ['a tread phase in the stair timing (above)', 'the going has %.2f cm to spare over 25 and the riser %.2f under 20: any build tolerance uses it up' % (g - 25, 20 - r), 'the ramp collision of both flights becomes steps; not changed here', 'open risers; plate %.0f cm thick spanning %.0f cm is presentation, not a load case' % (THK, 104.0),
                           'the sill stays 5 cm above the inner deck, as now'], 'feasible': not unmet}
D = {'task': 'ART-SHIP-C03 window liner candidate-p5-window-liner (MAIN460)', 'contract': {'path': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-SHIP-C03-window-liner-main460.json', 'sha256': sha(CONP)}, 'previous': PK, 'frame': L0['frame'], 'units': 'UE cm', 'camera': CT['camera'],
     'windowLiner': {'bands': list(BANDS), 'stationsUEX': [round(100 * y, 1) for y in STN], 'frontOfThePanesUEX': round(100 * GY1, 1), 'linerStripQuads': len(NEWL), 'revealQuads': len(NEWR), 'regionUECm': REGION, 'what': 'liner border strips (u 0..0.06 and 0.94..1 of each band) from X 925 to 990, the liner strip in front of each opening (X 984..990), reveal side walls from X 925 to 984 and a front end wall at X 984'},
     'addedTriangles': ADDED, 'addedTriangleLimit': 400, 'clearanceOfNewFacesCm': CLR, 'interiorPieces': INT1, 'linerFaceTags': LTAG, 'hullVisibilityTags': HVIS, 'stairFoldingTreads': MECH, 'attempts': {'windowLiner': {'used': 1, 'allowed': 2}}}
os.makedirs(W, exist_ok=True); json.dump(D, open(os.path.join(W, 'p5.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, separators=(',', ':'))
print('P5_LAYOUT liner quads', len(NEWL), 'reveal quads', len(NEWR), 'added tris', ADDED, 'region', REGION); [print('   clr', k, v) for k, v in sorted(CLR.items())]
print('  stair', MECH['stair'], '| upper', MECH['split']['upperFlightCarries'], 'lower', MECH['split']['lowerFlightCarries'], '| unmet', unmet); [print('    ', t) for t in TREADS]; print('   stowed', MECH['stowed']['gapBetweenFoldedPlatesAlongSlopeCm'], MECH['stowed']['drawerClearanceCm'], MECH['deployed'])
