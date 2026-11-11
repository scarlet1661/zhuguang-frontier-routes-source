# ART-SHIP-C03 cockpit instrument surfaces candidate-p3-cockpit-r1 (Claude, MAIN457 follow-up): the single definition. Pure Python + numpy, ship UE cm.
# r1: the user chose on 2026-11-11 (chat, after candidate-p3-cockpit showed the primary view requirement cannot be met inside the contract range)
# to move the instrument0 centre forward to X 928, 16 cm beyond the contract centreMax of 912. Nothing else differs from candidate-p3-cockpit.
# Three real 2:1 screen faces (70 x 35 cm, 1024 x 512) for the existing instrument0 / 1 / 2 widgets, inside the centre ranges of the contract,
# each a slab on a post standing on the frozen console top (Z 162). Only the three instrument_*_plane groups of SM_C03_Interior change.
# The fixed pilot camera is measured first: what of each face lies inside its view, and what would be needed where it does not.
# Backup: one 2:1 rectangle on each cooling service panel, clear of the robot's contact and swept work space. No geometry for the backup.
# Usage: python p3_layout.py <游戏 root> <work dir>
import sys, os, json, math, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); from tri_kit import tri_of, pairs
ROOT, W = sys.argv[1:3]; SHIP = os.path.dirname(HERE); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8'))
PK = {'staging-p0': '285b7b653796fc5c333f462b52f80d64265f29bd272f60c0dce01c880a1f9fa6', 'candidate-p1-mechanisms': 'eaf6cb6bc0d0b5b0f2c308746d4eb89bcac5588b40480f49e5f95609d064f55f', 'candidate-p1-mechanisms-r1': '319d288f610bdca9b02a90c6f5c1cd3e19eb906786c5bcf69c9ea0b55fefa1f7',
      'candidate-p2-lift-support': '60bc8fbc78cb2c4f7f5858ef8d5886ae2760821f75bf1da4b397426872bf4bd8', 'candidate-p2-lift-support-r1': '1df26bc3b2520a377d3dfc7303740938cc514bb16c70e88ea2a66a15a1f5c206', 'candidate-p3-cockpit': 'b243f18ddc575dae77fdf04e8d67fc097a6373b4dab402c44a7a9af746d6fad6'}
for k, want in PK.items():
    assert sha(os.path.join(SHIP, k, 'SHA256SUMS.txt')) == want, k
    for l in open(os.path.join(SHIP, k, 'SHA256SUMS.txt'), encoding='utf-8'): h, f = l.rstrip('\n').split('  ', 1); assert sha(os.path.join(SHIP, k, f.replace('/', os.sep))) == h, f
CONP = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', 'ArtContracts', 'ART-SHIP-C03-cockpit-surfaces-main457.json'); CT = jl(CONP); CAM = CT['camera']; GEOC = CT['geometry']
for s in CT['source']: assert sha(s['path']) == s['sha256'], s['path']
assert CT['delivery']['directory'] == 'candidate-p3-cockpit' and CT['delivery']['source'] == 'source-p3-cockpit' and CAM == {'positionCm': [842, 0, 220], 'forward': [1, 0, 0], 'up': [0, 0, 1], 'horizontalFov': 76, 'aspect': '16:9', 'fixed': True} and GEOC['addedTrianglesMax'] == 600 and GEOC['slots'] == ['mat_0028', 'mat_0003'] and GEOC['newCollision'] is False
L0 = jl(os.path.join(SHIP, 'staging-p0', 'data', 'layout.json')); M1 = jl(os.path.join(SHIP, 'candidate-p1-mechanisms', 'data', 'm1.json')); M2 = jl(os.path.join(SHIP, 'candidate-p1-mechanisms-r1', 'data', 'm2.json')); RC = jl(os.path.join(SHIP, 'candidate-p2-lift-support-r1', 'data', 'robot-contact-sites.json'))
# ------------------------------------------------------------------ the fixed camera
EYE = np.array(CAM['positionCm'], float); TH = math.tan(math.radians(CAM['horizontalFov'] / 2)); TV = TH * 9 / 16
def basis(yaw=0.0, pitch_down=0.0): y, p = math.radians(yaw), math.radians(pitch_down); f = np.array([math.cos(p) * math.cos(y), math.cos(p) * math.sin(y), -math.sin(p)]); r = np.array([-math.sin(y), math.cos(y), 0.0]); return f, r, np.cross(f, r)
def in_view(P, yaw=0.0, pitch_down=0.0):                                      # P (n, 3): inside the view pyramid of the camera turned by yaw (toward +Y) and pitched down
    f, r, u = basis(yaw, pitch_down); d = np.array(P, float) - EYE; x = d @ f; return (x > 1) & (np.abs(d @ r) <= x * TH + 1e-9) & (np.abs(d @ u) <= x * TV + 1e-9)
def frame(C, n, up=(0, 0, 1)): n = np.array(n, float); n /= np.linalg.norm(n); u = np.array(up, float); u = u - n * (u @ n); u /= np.linalg.norm(u); return np.array(C, float), n, u, np.cross(n, u)      # right = n x up: the viewer's right when facing the screen
def rect_pts(C, n, u, r, w, h, k=41): a = np.linspace(-.5, .5, k); return np.array([C + r * w * x + u * h * y for y in a for x in a])
def corners(C, n, u, r, w, h): return np.array([C + r * w * sx / 2 + u * h * sy / 2 for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
def measure(C, n, w=70.0, h=35.0):                                            # frustum only (occlusion is measured in the Blender step)
    C, n, u, r = frame(C, n); P = rect_pts(C, n, u, r, w, h, 81); cs = corners(C, n, u, r, w, h); fwd = in_view(P); best = None
    for pd in np.arange(0, 15.01, 0.25):
        for yw in sorted(np.arange(-60, 60.01, 0.5), key=abs):
            if in_view(cs, yw, pd).all(): best = (round(float(yw), 2), round(float(pd), 2)); break
        if best: break
    d = cs - EYE; drop = float((-(d[:, 2]) - d[:, 0] * TV).max())                 # how far the lowest corner lies below the lower edge of the forward view, measured vertically at that corner
    return {'forwardViewFraction': round(float(fwd.mean()), 4), 'fullInForwardView': bool(in_view(cs).all()), 'belowLowerViewEdgeCm': round(max(0.0, drop), 3), 'fullWithYawPitchDown': best, 'viewAngleAtCentreDeg': round(math.degrees(math.acos(float(n @ (EYE - C)) / float(np.linalg.norm(EYE - C)))), 2)}
# ------------------------------------------------------------------ the three screens (attempt 2: the best pose inside the contract ranges)
WS, HS = 70.0, 35.0; BEZ, THK, YAWS = 2.0, 3.0, 28.0; sy = math.sin(math.radians(YAWS)); cy = math.cos(math.radians(YAWS))
SCR = {'instrument0': {'marker': 'instrument_0', 'C': [928.0, 0.0, 200.0], 'n': [-1.0, 0.0, 0.0], 'post': (926.0, 930.0, -4.0, 4.0), 'postTop': 181.5, 'thk': 2.0, 'userDirectedBeyondRange': {'axis': 'X', 'contractMax': 912, 'by': 16.0}},
       'instrument1': {'marker': 'instrument_1', 'C': [905.0, -85.0, 200.0], 'n': [-cy, sy, 0.0], 'post': (908.4, 913.4, -89.0, -81.0)},
       'instrument2': {'marker': 'instrument_2', 'C': [905.0, 85.0, 200.0], 'n': [-cy, -sy, 0.0], 'post': (908.4, 913.4, 81.0, 89.0)}}                      # posts stand behind the yawed slabs (a first position showed in front of the face and blocked two eye rays)
CTS = {s['id']: s for s in CT['screens']}; PIECES = []; CONSOLE_TOP = 162.0; POST_TOP = 186.0
def solid(name, V, F, open_=False):
    V = [list(map(float, v)) for v in V]; c = np.mean(V, 0); out = []
    for f in F:
        nrm = np.cross(np.subtract(V[f[1]], V[f[0]]), np.subtract(V[f[2]], V[f[0]])); m = np.mean([V[i] for i in f], 0); out.append(list(f) if np.dot(nrm, m - c) > 0 else list(f)[::-1])
    PIECES.append({'file': 'SM_C03_Interior', 'name': name, 'V': [[round(c2, 5) for c2 in v] for v in V], 'F': out, 'smooth': [], 'open': open_, 'convex': True, 'woundOutwardIn': 'UE'})
BOXF = [(0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)]
for sid, s in SCR.items():
    c = CTS[sid]; C, n, u, r = frame(s['C'], s['n']); dev = math.degrees(math.acos(float(n @ np.array(c['normal'], float))))
    assert all(c['centerMinCm'][i] - 1e-9 <= s['C'][i] <= c['centerMaxCm'][i] + 1e-9 or (sid == 'instrument0' and i == 0 and s['C'][0] == 928.0) for i in range(3)) and dev <= c['normalDeviationMaxDegrees'] and c['validSizeCm'] == [WS, HS] and c['drawSize'] == [1024, 512], (sid, dev)
    front = [C + r * (WS / 2 + BEZ) * a + u * (HS / 2 + BEZ) * b for b in (-1, 1) for a in (-1, 1)]; solid(s['marker'] + '_plane', front + [p - n * s.get('thk', THK) for p in front], BOXF)      # the slab: its front face carries the active rectangle
    x0, x1, y0, y1 = s['post']; solid(s['marker'] + '_plane_support', [(x, y, z) for z in (CONSOLE_TOP, s.get('postTop', POST_TOP)) for y in (y0, y1) for x in (x0, x1)], BOXF[1:], open_=True)                    # post: no underside face, it stands on the console top
    s.update({'frame': (C, n, u, r), 'normalDeviationDeg': round(dev, 3), 'measure': measure(s['C'], s['n'])})
# attempt 1 and the options that would give a full forward view of the main screen
ATT1 = measure([902.0, 0.0, 182.0], [-1, 0, 0]); need_x = 842 + (220 - (200 - HS / 2)) / TV; need_z = 220 - TV * (912 - 842) + HS / 2; max_h = 2 * (TV * 70 - 20)
bestdef = min(((round(max(0.0, float(max(-(q[2] - 220) - (q[0] - 842) * TV for q in corners(*frame([912, 0, 200], [-math.cos(math.radians(a)), 0, -math.sin(math.radians(a))]), WS, HS)))), 3), a) for a in range(-30, 31)))
OPTIONS = {'attempt1 (initial centre 902, 0, 182; 70 x 35, vertical)': ATT1, 'attempt2 (candidate-p3-cockpit: centre 912, 0, 200, the far upper limit of the range; vertical)': measure([912.0, 0.0, 200.0], [-1, 0, 0]), 'r1 (built here, chosen by the user: centre 928, 0, 200; vertical)': SCR['instrument0']['measure'],
           'bestTiltInsideTheRange': {'pitchOfNormalDeg': bestdef[1], 'belowLowerViewEdgeCm': bestdef[0], 'note': 'the normal turned 30 degrees downward at the same centre; still not fully in view and it faces away from the eye'},
           'whatWouldGiveAFullForwardView': [
               {'change': 'centre farther forward, vertical, Z 200', 'centreXAtLeast': round(need_x, 1), 'beyondRangeCm': round(need_x - 912, 1), 'measure': measure([math.ceil(need_x), 0.0, 200.0], [-1, 0, 0]), 'remark': 'above the frozen console (X 906..930); 16 cm outside the contract range'},
               {'change': 'centre higher, vertical, X 912', 'centreZAtLeast': round(need_z, 1), 'beyondRangeCm': round(need_z - 200, 1), 'topEdgeZ': round(need_z + HS / 2, 1), 'remark': 'the top edge would stand %.1f cm above eye height (220) and cover the horizon straight ahead' % (need_z + HS / 2 - 220)},
               {'change': 'smaller face at the built centre', 'largestTwoToOneCm': [round(2 * max_h, 1), round(max_h, 1)], 'remark': 'instead of 70 x 35'},
               {'change': 'camera pitched down (not allowed for the primary screen)', 'pitchDownAtLeastDeg': measure([912.0, 0.0, 200.0], [-1, 0, 0])['fullWithYawPitchDown'][1]}]}
# ------------------------------------------------------------------ the interior with the three groups replaced, and what the new pieces come near
OLDI = M2['interiorPieces']; names = [p['name'] for p in OLDI]; assert [n for n in names if n.startswith('instrument_')] == ['instrument_0_plane', 'instrument_1_plane', 'instrument_2_plane', 'instrument_console']
NEWI = [next(q for q in PIECES if q['name'] == p['name']) if p['name'].endswith('_plane') and p['name'].startswith('instrument_') else p for p in OLDI] + [q for q in PIECES if q['name'].endswith('_support')]
tri = lambda p: sum(len(f) - 2 for f in p['F']); added = sum(tri(p) for p in NEWI) - sum(tri(p) for p in OLDI); TRN = np.concatenate([tri_of(p['V'], p['F']) for p in PIECES])
def near(p): V = np.array(p['V']); return V[:, 0].max() > 860 and V[:, 2].max() > 120
OTH = [('SM_C03_Interior', p) for p in OLDI if not (p['name'].startswith('instrument_') and p['name'].endswith('_plane'))] + [(p['file'], p) for p in L0['pieces'] if p['file'] in ('SM_C03_Glass', 'SM_C03_Deck')] + [('SM_C03_Hull', p) for p in M1['hull']['pieces']]
CLR = {}
for fn, p in OTH:
    if not near(p): continue
    T = tri_of(p['V'], p['F'], both=True); T = T[(T[..., 0].max(1) > 860) & (T[..., 2].max(1) > 120)]; h, d = pairs(TRN, T, near=40.0); k = fn + ' / ' + (p['name'] if not p['name'].startswith(('pane_', 'canopy_', 'hull_shell', 'flight_deck')) else p['name'].split('_')[0]); e = CLR.setdefault(k, {'hits': 0, 'min': 40.0}); e['hits'] += h; e['min'] = round(min(e['min'], d), 3)
selfhits = sum(pairs(tri_of(a['V'], a['F']), tri_of(b['V'], b['F']))[0] for i, a in enumerate(PIECES) for b in PIECES[i + 1:] if a['name'].split('_plane')[0] != b['name'].split('_plane')[0])
# ------------------------------------------------------------------ backup: a 2:1 rectangle on each cooling service panel, beside the robot
BK = {}; MARG = 4.0; RW, RH = 54.0, 27.0
for sid, s in RC['sites'].items():
    pb = s['contact']['panelBoundsUECm']; sw = s['sweep']['sweptBoundsShipUECm']; py = pb['min'][1]; free_fore = pb['max'][0] - sw['max'][0]; free_aft = sw['min'][0] - pb['min'][0]; cx = (sw['max'][0] + pb['max'][0]) / 2; cz = 120.0
    rect = {'x': [cx - RW / 2, cx + RW / 2], 'z': [cz - RH / 2, cz + RH / 2]}; ok = rect['x'][0] - sw['max'][0] >= MARG - 1e-9 and pb['max'][0] - rect['x'][1] >= 2 and pb['min'][2] + 2 <= rect['z'][0] and rect['z'][1] <= pb['max'][2] - 2
    BK[sid] = {'panel': sid + '_service_panel', 'panelBoundsUECm': pb, 'surface': {'centerCm': [round(cx, 3), py, cz], 'normal': [0, -1, 0], 'up': [0, 0, 1], 'right': [-1, 0, 0], 'validSizeCm': [RW, RH], 'aspect': '2:1', 'frontOffsetCm': 0.1, 'heightOfCentreAboveDeckCm': cz + 30.0},
               'robot': {'contactPointUECm': s['contact']['pointUECm'], 'sweptBoundsShipUECm': sw, 'standUECm': s['stand']['positionUECm']}, 'clearOfRobot': {'gapToSweptSpaceAlongXCm': round(rect['x'][0] - sw['max'][0], 2), 'contactToRectEdgeCm': round(rect['x'][0] - s['contact']['pointUECm'][0], 2), 'side': 'fore of the robot (the arm works on the aft side of its body)'},
               'freePanelWidthBesideTheRobotCm': {'fore': round(free_fore, 1), 'aft': round(free_aft, 1)}, 'fits': bool(ok), 'largerNotPossible': 'the free strip beside the robot is %.1f cm wide; 54 x 27 leaves %.1f cm to the robot and %.1f cm to the panel edge' % (free_fore, rect['x'][0] - sw['max'][0], pb['max'][0] - rect['x'][1])}
D = {'task': 'ART-SHIP-C03 cockpit instrument surfaces candidate-p3-cockpit-r1 (MAIN457 follow-up)', 'userDecision': {'date': '2026-11-11', 'where': 'chat', 'words': '屏面前移到 X 928', 'effect': 'instrument0 centre X 928, 16 cm beyond the contract centreMax 912; everything else as candidate-p3-cockpit'}, 'contract': {'path': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-SHIP-C03-cockpit-surfaces-main457.json', 'sha256': sha(CONP)}, 'previous': PK, 'frame': L0['frame'], 'units': 'UE cm',
     'camera': {**CAM, 'verticalHalfAngleDeg': round(math.degrees(math.atan(TV)), 3), 'lowerViewEdge': 'Z = 220 - %.4f * (X - 842) straight ahead' % TV},
     'screens': {sid: {'authorMarker': s['marker'], 'centerCm': s['C'], 'normal': [round(float(c), 6) for c in s['frame'][1]], 'up': [0.0, 0.0, 1.0], 'right': [round(float(c), 6) for c in s['frame'][3]], 'validSizeCm': [WS, HS], 'drawSize': [1024, 512], 'frontOffsetCm': 0.1, 'normalDeviationDeg': s['normalDeviationDeg'],
                       'ownerPiece': 'SM_C03_Interior / %s_plane (slab %.0f x %.0f x %.0f, its front face is the screen plane) on %s_plane_support' % (s['marker'], WS + 2 * BEZ, HS + 2 * BEZ, s.get('thk', THK), s['marker']), 'frustum': s['measure'], 'postXYUECm': s['post']} for sid, s in SCR.items()},
     'primaryOptions': OPTIONS, 'newPieces': PIECES, 'interiorPieces': NEWI, 'triangles': {'interiorBefore': sum(tri(p) for p in OLDI), 'interiorAfter': sum(tri(p) for p in NEWI), 'added': added, 'limit': 600}, 'clearanceOfNewPiecesCm': CLR, 'crossHitsBetweenScreens': selfhits, 'coolingScreens': BK, 'attempts': {'used': 2, 'allowed': 2, 'then': 'user-directed pose outside the range'}}
os.makedirs(W, exist_ok=True); json.dump(D, open(os.path.join(W, 'p3.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, separators=(',', ':'))
print('P3_LAYOUT added tris', added, '| cross hits', selfhits)
for sid, s in SCR.items(): print('  ', sid, s['C'], 'dev', s['normalDeviationDeg'], s['measure'])
for k, v in OPTIONS.items(): print('  ', k, json.dumps(v, ensure_ascii=False)[:420])
for k, v in sorted(CLR.items()): print('   clr', k, v)
for k, v in BK.items(): print('   backup', k, v['surface']['centerCm'], v['clearOfRobot'], v['freePanelWidthBesideTheRobotCm'], v['fits'])
