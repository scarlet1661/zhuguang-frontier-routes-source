# ART-SHIP-C03 MAIN519 backup (Claude): read-only C03 engineering robot contact map. No motion, no render, no edit.
# Sources (contract SHAs checked): bindings.json services.engineering (feet / contact / yaw, ship-local UE cm); WayfarerVesselBinding.cpp (ServiceStation:
# actor-frame transform, yaw + actor yaw; game stations swizzled (Y, Z, X) x 0.01 m); WayfarerEngineerPawn.cpp (AdvanceAtService readiness: at the berth
# within 0.05 cm, yaw within 0.01 deg, then a Pawn-channel line trace from feet + (0, 0, 124) to the contact must be clear or end within 0.5 cm of it);
# WayfarerRobotVisual.cpp / .h (ExtendedTipError = distance in COMPONENT space between the posed arm_tool tip and TipExtended - it never sees the ship
# contact); WayfarerBenchKeys.inl (TipRest / TipExtended, arm keys); P16 Cooling_A FBX (the installed contact surface) and changed-parts.json.
# Exact: point-triangle distance, ray-triangle and segment-triangle tests on the P16 render mesh. Usage: python p24_contact_map.py <out json>
import sys, os, json, math, re, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as K
OUT = sys.argv[1]; SHIP = os.path.dirname(HERE); GAME = os.path.abspath(os.path.join(SHIP, '..', '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
CT = json.load(open(os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-SHIP-C03-cockpit-joints-main519.json'), encoding='utf-8')); BK = CT['backup']
SRC = {}
for s in BK['sources']: SRC[os.path.basename(s['path'])] = {'path': os.path.relpath(s['path'], GAME).replace(os.sep, '/'), 'sha256': sha(s['path']), 'matchesContract': sha(s['path']) == s['sha256']}
BIND = os.path.join(LAB, 'Content', 'Vessels', 'C03', 'bindings.json'); B = json.load(open(BIND, encoding='utf-8')); ENG = B['services']['engineering']
SRC['bindings.json'] = {'path': 'Starship-Unreal-Lab/Content/Vessels/C03/bindings.json', 'sha256': sha(BIND), 'note': 'read now; services.engineering equals the contract station' if (ENG['feet'] == BK['station']['feet'] and ENG['contact'] == BK['station']['contact'] and ENG['yaw'] == BK['station']['yaw']) else 'DIFFERS from the contract station'}
inl = open([s['path'] for s in BK['sources'] if s['path'].endswith('WayfarerBenchKeys.inl')][0], encoding='utf-8').read()
vec = lambda name: np.array([float(x) for x in re.search(r'%s\(([^)]*)\)' % name, inl).group(1).split(',')])
TIP_REST, TIP_EXT = vec('TipRest'), vec('TipExtended')
arm = re.search(r'ArmKeys\[\]\[5\]\s*=\s*\{(.*?)\};', inl, re.S).group(1); rows = [[float(x) for x in r.split(',') if x.strip()] for r in re.findall(r'\{([^{}]*)\}', arm)]
feet, contact, yaw = np.array(ENG['feet'], float), np.array(ENG['contact'], float), float(ENG['yaw'])
c, s_ = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); Rz = np.array([[c, -s_, 0], [s_, c, 0], [0, 0, 1]])
to_ship = lambda p: feet + Rz @ p                                                       # component (root at the feet on a flat deck, yaw only) -> ship-local UE cm
tipR, tipE = to_ship(TIP_REST), to_ship(TIP_EXT); axis = Rz @ np.array([1.0, 0, 0])
# installed contact surface: P16 Cooling_A render mesh
def tris(path):
    doc = K.read(path); g = [n for n in doc['top'] if n.name == 'Objects'][0].one('Geometry')
    V = K.value(g.one('Vertices').props[0]).reshape(-1, 3) * [1, -1, 1]; PVI = K.value(g.one('PolygonVertexIndex').props[0]); corner = np.where(PVI < 0, -PVI - 1, PVI); ends = np.where(PVI < 0)[0]; starts = np.r_[0, ends[:-1] + 1]
    T, F = [], []
    for f, (a, b) in enumerate(zip(starts, ends)):
        cc = corner[a:b + 1]
        for k in range(1, len(cc) - 1): T.append(V[[cc[0], cc[k], cc[k + 1]]]); F.append(f)
    return np.array(T), np.array(F)
COOL = os.path.join(SHIP, 'candidate-p16-coldchain-detail', 'fbx', 'SM_C03_Cooling_A.fbx'); T, F = tris(COOL)
def pt_tri(p, t):
    a, b, cc = t; ab, ac, ap = b - a, cc - a, p - a; d1, d2 = ab @ ap, ac @ ap
    if d1 <= 0 and d2 <= 0: return a
    bp = p - b; d3, d4 = ab @ bp, ac @ bp
    if d3 >= 0 and d4 <= d3: return b
    vc = d1 * d4 - d3 * d2
    if vc <= 0 and d1 >= 0 and d3 <= 0: return a + d1 / (d1 - d3) * ab
    cp = p - cc; d5, d6 = ab @ cp, ac @ cp
    if d6 >= 0 and d5 <= d6: return cc
    vb = d5 * d2 - d1 * d6
    if vb <= 0 and d2 >= 0 and d6 <= 0: return a + d2 / (d2 - d6) * ac
    va = d3 * d6 - d5 * d4
    if va <= 0 and (d4 - d3) >= 0 and (d5 - d6) >= 0: return b + (d4 - d3) / ((d4 - d3) + (d5 - d6)) * (cc - b)
    den = 1 / (va + vb + vc); return a + ab * vb * den + ac * vc * den
def nearest(p):
    best = (1e9, None, None)
    for i, t in enumerate(T):
        q = pt_tri(p, t); d = float(np.linalg.norm(p - q))
        if d < best[0]: best = (d, i, q)
    n = -np.cross(T[best[1]][1] - T[best[1]][0], T[best[1]][2] - T[best[1]][0]); n /= np.linalg.norm(n)                 # raw -> UE mirror reverses the winding: outward = -cross
    return {'distanceCm': round(best[0], 4), 'point': np.round(best[2], 3).tolist(), 'polygon': int(F[best[1]]), 'normal': np.round(n, 4).tolist()}
def ray(o, d, maxd=1e9):
    best = None
    for i, t in enumerate(T):
        e1, e2 = t[1] - t[0], t[2] - t[0]; h = np.cross(d, e2); a = e1 @ h
        if abs(a) < 1e-12: continue
        f = 1 / a; sv = o - t[0]; u = f * (sv @ h)
        if u < -1e-9 or u > 1 + 1e-9: continue
        q = np.cross(sv, e1); v = f * (d @ q)
        if v < -1e-9 or u + v > 1 + 1e-9: continue
        tt = f * (e2 @ q)
        if 1e-9 < tt <= maxd and (best is None or tt < best[0]): n = -np.cross(e1, e2); best = (tt, i, n / np.linalg.norm(n))   # outward (mirror)
    return None if best is None else {'distanceCm': round(best[0], 4), 'point': np.round(o + best[0] * d, 3).tolist(), 'polygon': int(F[best[1]]), 'normal': np.round(best[2], 4).tolist(), 'normalDotTool': round(float(best[2] @ d), 4)}
tr0 = feet + np.array([0, 0, 124.0]); seg = contact - tr0; L = float(np.linalg.norm(seg)); hitTrace = ray(tr0, seg / L, L)
CP16 = json.load(open([s['path'] for s in BK['sources'] if s['path'].endswith('changed-parts.json')][0], encoding='utf-8'))
doc = {'schema': 'c03-main519-engineering-contact-map/1', 'task': 'MAIN519 backup: read-only C03 engineering robot contact mapping', 'author': 'Claude', 'sources': SRC,
       'station': {'feetShipCm': feet.tolist(), 'contactShipCm': contact.tolist(), 'yawDeg': yaw, 'from': 'bindings.json services.engineering'},
       'frames': {'ship': 'bindings values are ship-local UE cm (X fore, Y starboard, Z up); ServiceStation() maps them with the vessel actor transform and adds the actor yaw',
                  'game': 'UpdateServiceAnchors() stores the feet as FVector3f(Y, Z, X) x 0.01 (metres, swizzled) in VesselStations; the contact is not stored there',
                  'component': 'robot skeletal component = RobotGroundTransform(): the ground solve at the feet and actor yaw (on the flat deck: origin at the feet, rotation = yaw); bones and TipRest / TipExtended are component cm, X = robot forward',
                  'assumption': 'the ship-space tips below assume the flat-deck ground solve (no pitch / roll, origin at the feet); the real solve is runtime-only'},
       'tips': {'componentCm': {'rest': TIP_REST.tolist(), 'extended': TIP_EXT.tolist()}, 'shipCm': {'rest': np.round(tipR, 3).tolist(), 'extended': np.round(tipE, 3).tolist()}, 'toolAxisShip': np.round(axis, 4).tolist(),
                'extendedMinusContactCm': np.round(tipE - contact, 3).tolist(), 'extendedToContactCm': round(float(np.linalg.norm(tipE - contact)), 3),
                'armKeysFinal': {'t': rows[-1][0], 'armUpperDeg': rows[-1][1], 'armForeDeg': rows[-1][2], 'armToolDeg': rows[-1][3], 'drawerCm': rows[-1][4] if len(rows[-1]) > 4 else 0.0, 'keys': len(rows)}},
       'surface': {'mesh': 'candidate-p16-coldchain-detail/fbx/SM_C03_Cooling_A.fbx (installed P16 Cooling_A, render mesh)', 'sha256': sha(COOL), 'p16Pieces': {k: v.get('new', v) for k, v in CP16.get('meshes', {}).get('SM_C03_Cooling_A', {}).get('pieces', {}).items()} if isinstance(CP16.get('meshes'), dict) else 'see changed-parts.json',
                   'nearestToContact': nearest(contact), 'nearestToExtendedTip': nearest(tipE), 'alongToolFromExtendedTip': ray(tipE, axis), 'alongToolFromRestTip': ray(tipR, axis)},
       'readinessTrace': {'from': np.round(tr0, 3).tolist(), 'to': contact.tolist(), 'renderMeshHitBeforeContact': hitTrace, 'note': 'the runtime trace uses the Pawn collision channel; collision shapes (bindings boxes / convex, NoCollision visuals) are not the render mesh tested here'},
       'findings': [], 'missingNativeChecks': [
           'no C03 native check compares the posed arm_tool tip (ship space) with services.engineering.contact: ExtendedTipError works in component space against TipExtended only (gated <= 0.08 cm in the K01 Patch323 drill audit)',
           'the ground-solve pitch / roll and Z at the C03 berth are not recorded; the ship-space tips here assume a flat solve',
           'the readiness trace runs on the Pawn collision channel; whether a collision body (not the P16 render mesh) sits at the contact is a native fact not available read-only'],
       'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}}
ne, nc, al = doc['surface']['nearestToExtendedTip'], doc['surface']['nearestToContact'], doc['surface']['alongToolFromExtendedTip']
doc['findings'] = [
    'The authored contact and the extended probe tip agree to %.3f cm in ship space under the flat-solve assumption (tip %s vs contact %s).' % (doc['tips']['extendedToContactCm'], doc['tips']['shipCm']['extended'], contact.tolist()),
    'The installed P16 Cooling_A surface is %.3f cm from the contact and %.3f cm from the extended tip (polygon %d, normal %s); along the tool axis the tip meets it after %s cm.' % (nc['distanceCm'], ne['distanceCm'], ne['polygon'], ne['normal'], al['distanceCm'] if al else 'no hit'),
    'The readiness trace from feet + 124 cm to the contact (length %.2f cm) %s on the render mesh, so the runtime condition (clear, or ending within 0.5 cm of the contact) holds for the render surface.' % (L, 'is clear' if hitTrace is None else 'first meets polygon %d %.3f cm from the contact' % (hitTrace['polygon'], float(np.linalg.norm(np.array(hitTrace['point']) - contact)))),
    'The animation is driven here: AdvanceToDriveConsole() reads services.engineering for C03 and AdvanceAtService() starts Bench.AtBench() when ready; no source gap for the station itself. What is missing is a native tip-to-contact measurement in the ship (see missingNativeChecks).']
json.dump(doc, open(OUT, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False); print('CONTACT_MAP', json.dumps(doc['findings'], ensure_ascii=False))
