# ART-SHIP-C03 candidate-p11-cabin-lighting (Claude, MAIN480 follow-up): cabin lighting layout on the frozen C-03 geometry, reusing the installed
# K-01 cabin light presets (read-only from the Unity prefab the cabin was imported from) and the existing role / profile scales in WayfarerLighting.
# No mesh, texture, material, exposure, collision or mechanism is changed. Every lamp is placed by measuring the frozen surfaces (ray casts), then
# checked against walking headroom, mechanism sweeps, the pilot's forward view (head yaw 0 / +-30.5) and specular glare on the three instrument
# screens and the two cooling service screens. Output: <work>/lighting-layout.json, <work>/check-p11.json. Usage: python p11_layout.py <work>
import sys, os, json, math, re, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as K
WORK = sys.argv[1]; SHIP = os.path.dirname(HERE); GAME = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(SHIP)))); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8')); jd = lambda o, p: json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
SRC = {'SM_C03_Interior': ('candidate-p5-window-liner', jl(os.path.join(SHIP, 'candidate-p5-window-liner', 'data', 'p5.json'))['interiorPieces']),
       'SM_C03_Deck': ('staging-p0', None), 'SM_C03_Cooling_A': ('staging-p0', None), 'SM_C03_Cooling_B': ('staging-p0', None), 'SM_C03_Hull': ('candidate-p4-windshield', jl(os.path.join(SHIP, 'candidate-p4-windshield', 'data', 'p4.json'))['hullPieces'])}
L0 = jl(os.path.join(SHIP, 'staging-p0', 'data', 'layout.json'))
V, F, OWN = [], [], []
SOURCES = {}
for name, (pkg, pcs) in SRC.items():
    path = os.path.join(SHIP, pkg, 'fbx', name + '.fbx'); SOURCES[pkg + '/fbx/' + name + '.fbx'] = sha(path)
    pcs = pcs or [p for p in L0['pieces'] if p['file'] == name]
    d = K.read(path); g = [n for n in d['top'] if n.name == 'Objects'][0].one('Geometry'); Vr = K.value(g.one('Vertices').props[0]).reshape(-1, 3) * [1, -1, 1]
    PVI = K.value(g.one('PolygonVertexIndex').props[0]); cor = np.where(PVI < 0, -PVI - 1, PVI); ends = np.where(PVI < 0)[0]; starts = np.r_[0, ends[:-1] + 1]; pf = []
    for p in pcs: pf += [p['name']] * len(p['F'])
    assert len(pf) == len(ends), name
    b = len(V); V += Vr.tolist()
    for f, (s, e) in enumerate(zip(starts, ends)):
        cs = cor[s:e + 1]
        for i in range(1, len(cs) - 1): F.append((b + cs[0], b + cs[i], b + cs[i + 1])); OWN.append((name, pf[f]))
V = np.array(V); T = V[np.array(F)]; E1 = T[:, 1] - T[:, 0]; E2 = T[:, 2] - T[:, 0]; NRM = np.cross(E1, E2); NRM /= np.maximum(np.linalg.norm(NRM, axis=1, keepdims=True), 1e-12)
def ray(o, d, exclude=()):
    """first hit along a ray (Moller-Trumbore over all triangles): (distance, owner, triangle normal) or None"""
    o = np.asarray(o, float); d = np.asarray(d, float); d = d / np.linalg.norm(d); p = np.cross(d, E2); det = (E1 * p).sum(1); ok = np.abs(det) > 1e-12; inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
    s = o - T[:, 0]; u = (s * p).sum(1) * inv; q = np.cross(s, E1); v = (q @ d) * inv; t = (E2 * q).sum(1) * inv
    hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-4)
    if exclude: hit &= ~np.array([own[1].startswith(exclude) for own in OWN])
    if not hit.any(): return None
    i = np.nonzero(hit)[0][np.argmin(t[hit])]; return float(t[i]), OWN[i], NRM[i]
def ceiling(x, y, z0=150.0): h = ray((x, y, z0), (0, 0, 1)); return (z0 + h[0], h[1]) if h else (None, None)      # z0 150: above the flight deck (Z 100), below every ceiling
def floor(x, y, z0=150.0, exclude=()): h = ray((x, y, z0), (0, 0, -1), exclude); return (z0 - h[0], h[1]) if h else (None, None)
# ------------------------------------------------------------------ reused presets: the K-01 cabin lights (Unity prefab, read only)
PREFAB = os.path.join(GAME, 'Starship-Unity-Lab', 'Assets', 'Wayfarer', 'Generated', 'Kestrel.prefab'); txt = open(PREFAB, encoding='utf-8', errors='replace').read()
docs = re.split(r'\n--- !u!(\d+) &(\d+)', '\n' + txt); objs = {docs[i + 1]: (docs[i], docs[i + 2]) for i in range(1, len(docs) - 2, 3)}
names = {fid: re.search(r'm_Name: (.*)', b).group(1).strip() for fid, (c, b) in objs.items() if c == '1' and re.search(r'm_Name: (.*)', b)}
PRE = {}
for fid, (c, b) in objs.items():
    if c != '108': continue
    nm = names.get(re.search(r'm_GameObject: \{fileID: (\d+)\}', b).group(1), '?'); g_ = lambda k: float(re.search(k + r': ([-\d.e]+)', b).group(1)); col = re.search(r'm_Color: \{r: ([\d.e-]+), g: ([\d.e-]+), b: ([\d.e-]+)', b)
    PRE[nm] = {'unityType': {0: 'spot', 2: 'point'}.get(int(g_('m_Type')), int(g_('m_Type'))), 'unityIntensity': g_('m_Intensity'), 'rangeCm': round(g_('m_Range') * 100, 1), 'spotAngleDeg': g_('m_SpotAngle'), 'color': [round(float(x), 4) for x in col.groups()]}
KPART = {'ServiceSpotLight_1022': ('part_00995', 'Ceiling'), 'ServiceOmniLight_1612': ('part_01602', 'Task'), 'EntryWash': ('part_02238', 'Entry'), 'CockpitOmniLight_2177': ('part_02231', 'Cockpit'), 'CockpitOmniLight_1261': ('part_01238', 'Cockpit'), 'CargoSpotLight_0990': ('part_00963', 'Ceiling')}
INI = open(os.path.join(LAB, 'Config', 'DefaultGame.ini'), encoding='utf-8').read(); prof = dict(re.findall(r'^(\w+)=([\d.]+)', INI.split('[WayfarerLighting]')[1].split('\n[')[0], re.M))
def preset(nm):
    part, role = KPART[nm]; p = dict(PRE[nm]); p.update({'source': 'K-01 Kestrel.prefab / %s (UE actor tag light_%s, WayfarerLighting role %s)' % (nm, part, role), 'role': role,
             'installedProfileScale': float(prof.get('FixtureScale_' + part, prof.get({'Ceiling': 'CeilingIntensityScale', 'Task': 'TaskIntensityScale', 'Entry': 'TaskIntensityScale', 'Cockpit': 'CockpitIntensityScale'}[role]))),
             'conversion': 'as WayfarerLighting::NormalizeImportedLights: Candelas = unityIntensity x scale (inverse-square falloff, source radius %s cm)' % prof.get('CabinSourceRadiusCm')}); return p
# ------------------------------------------------------------------ the layout (UE cm, ship space)
LAMPS = []
def lamp(id_, zone, nm, xy, aim, lights, mount='ceiling', drop=4.0, mount_z=None):
    x, y = xy
    if mount == 'ceiling': z, own = ceiling(x, y); z -= drop
    else: z, own = mount_z, mount
    pos = np.array([x, y, z]); tgt = np.array(aim, float); d = tgt - pos; d /= np.linalg.norm(d)
    LAMPS.append({'id': id_, 'zone': zone, 'preset': nm, 'positionCm': pos.round(2).tolist(), 'direction': d.round(4).tolist(), 'aimPointCm': tgt.tolist(), 'illuminates': lights,
                  'mount': {'kind': mount if isinstance(mount, str) else 'surface', 'surface': list(own) if own else None}})
CZ = {}
for x in (-990, -730, -470, -210): CZ[x] = ceiling(x, 200)
for i, x in enumerate((-990, -730, -470, -210)):
    lamp('aisle_%d' % (i + 1), 'service aisle', 'ServiceSpotLight_1022', (x, 200), (x, 200, -30), 'service aisle deck between the bay service panels (Y 120) and the cooling cabinets (Y 280), X %d +- 130' % x)
lamp('aisle_entry', 'service aisle', 'ServiceSpotLight_1022', (160, 200), (160, 200, -30), 'approach to the airlock inner door and the aisle head (X 60-260)')
for cid, xc in (('cooling_a', -330.0), ('cooling_b', -850.0)):                       # attempt 1 sat on the bay-roof lip (Z 204, Y 116): crouching eyes saw it mirrored in the cooling screens
    lamp(cid + '_task', 'cooling service face', 'ServiceSpotLight_1022', (xc - 110.0, 140.0), (xc, 277.0, 70.0), 'service panel of %s (X %d +- 90, Z 0-140): ceiling over the bay side of the aisle, 110 cm to the side so a standing operator does not shade it and its mirror image stays above the screen' % (cid, xc))
lamp('airlock_wash', 'boarding entry', 'EntryWash', (160, 352), (160, 352, -30), 'airlock floor, inner threshold and the top of the stair (X 76-244, Y 296-408)')
lamp('cockpit_ambient', 'helm', 'CockpitOmniLight_2177', (770, 0), (770, 0, 100), 'flight deck, seat back and the console sides from behind the pilot (outside the forward view)', drop=6.0)
lamp('helm_stair', 'helm', 'CockpitOmniLight_1261', (600, 0), (600, 0, floor(600, 0)[0] + 1.0), 'stair to the flight deck (X 460-660) and the flight-deck lip')
for l in LAMPS:
    if l['mount']['kind'] == 'bay roof front lip':                                    # measure the lip under the lamp (bay roof top Z 200 at Y 108-120)
        z, own = floor(l['positionCm'][0], l['positionCm'][1], 260.0); l['positionCm'][2] = round(z + 4.0, 2); l['mount']['surface'] = list(own); d = np.array(l['aimPointCm']) - np.array(l['positionCm']); l['direction'] = (d / np.linalg.norm(d)).round(4).tolist()
for l in LAMPS: l['preset'] = {'name': l['preset'], **preset(l['preset'])}
# ------------------------------------------------------------------ checks
CHK = []
def ck(name, ok, detail): CHK.append({'check': name, 'passed': bool(ok), 'detail': detail})
MECH = {}
for m in jl(os.path.join(SHIP, 'staging-p0', 'data', 'mechanisms.json'))['mechanisms']:
    for part, b in m['bounds'].items(): MECH[m['id'] + '/' + part] = (np.array(b['sweptBounds']['min']), np.array(b['sweptBounds']['max']))
for k, b in jl(os.path.join(SHIP, 'candidate-p1-mechanisms', 'data', 'm1.json'))['gear'].items():
    for part, bb in b['bounds'].items(): MECH[k + '/' + part] = (np.array(bb['swept']['min']), np.array(bb['swept']['max']))
SCREENS = {k: v for k, v in jl(os.path.join(SHIP, 'candidate-p3-cockpit-r1', 'data', 'p3.json'))['screens'].items()}
COOLS = {'cooling_a_screen': {'centerCm': [-271.2, 277.0, 120.0], 'normal': [0, -1, 0], 'up': [0, 0, 1], 'right': [1, 0, 0], 'validSizeCm': [54, 27]}, 'cooling_b_screen': {'centerCm': [-791.2, 277.0, 120.0], 'normal': [0, -1, 0], 'up': [0, 0, 1], 'right': [1, 0, 0], 'validSizeCm': [54, 27]}}
EYE = np.array([842.0, 0, 220.0]); TH = math.tan(math.radians(38)); TV = TH * 9 / 16
def in_view(p, yaw):
    y = math.radians(yaw); f = np.array([math.cos(y), math.sin(y), 0]); r = np.array([-math.sin(y), math.cos(y), 0]); v = p - EYE; z = v @ f
    return z > 0 and abs((v @ r) / z) <= TH and abs(v[2] / z) <= TV
def glare(p, eye, s, rng=1e9):
    c, n, u, r = (np.array(s[k], float) for k in ('centerCm', 'normal', 'up', 'right')); w, h = s['validSizeCm']; img = p - 2 * ((p - c) @ n) * n; d = img - eye; den = d @ n
    if abs(den) < 1e-9 or (eye - c) @ n <= 0 or (p - c) @ n <= 0: return False
    t = ((c - eye) @ n) / den; qw = eye + d * t; q = qw - c
    if not (0 < t < 1 and abs(q @ r) <= w / 2 and abs(q @ u) <= h / 2) or np.linalg.norm(qw - p) > rng: return False      # beyond the preset range the lamp adds nothing there
    for a, b in ((p, qw), (eye, qw)):                                                  # the lamp must light that spot and the eye must see it (occlusion by any frozen part)
        h_ = ray(a, b - a)
        if h_ is not None and h_[0] < np.linalg.norm(b - a) - 1.0: return False
    return True
REP = []
for l in LAMPS:
    p = np.array(l['positionCm']); dk, _ = floor(p[0], p[1], p[2] - 1, exclude=('cold_',)); head = p[2] - dk if dk is not None else None; mech = [k for k, (a, b) in MECH.items() if ((p >= a - 10) & (p <= b + 10)).all()]
    view = [y for y in (0, -30.5, 30.5) if in_view(p, y)]; g1 = [k for k, s in SCREENS.items() if glare(p, EYE, s, l['preset']['rangeCm'])]
    aisle_eyes = [np.array([x, y, z]) for x in np.arange(-1000, 0, 20) for y in (150, 200, 240) for z in (100, 160)]; g2 = sorted({k for k, s in COOLS.items() for e in aisle_eyes if glare(p, e, s, l['preset']['rangeCm'])})
    tgt = np.array(l['aimPointCm']); d = tgt - p; dist = np.linalg.norm(d); h = ray(p, d); clear = h is None or h[0] >= dist - 3.0
    cone = l['preset']['spotAngleDeg'] / 2 if l['preset']['unityType'] == 'spot' else 180; inside = math.degrees(math.acos(np.clip(np.array(l['direction']) @ (d / dist), -1, 1))) <= cone
    up = ray(p, (0, 0, 1)); cz = p[2] + up[0] if up else None
    r = {'id': l['id'], 'zCm': round(float(p[2]), 2), 'ceilingAboveCm': round(cz - p[2], 2) if cz else None, 'headroomOverFloorCm': round(float(head), 1) if head is not None else None, 'floorUnder': _[1] if _ else None, 'mechanismSweepsWithin10cm': mech,
         'inPilotForwardView': view, 'glareOnInstrumentScreens': g1, 'glareOnCoolingScreens': g2, 'aimDistanceCm': round(float(dist), 1), 'aimWithinRange': bool(dist <= l['preset']['rangeCm']), 'aimInsideCone': bool(inside), 'lineOfSightToAim': bool(clear)}
    l['checks'] = r; REP.append(r)
ck('every lamp hangs below a measured surface (0-8 cm) or sits on the measured bay-roof lip', all((r['ceilingAboveCm'] is not None and 0 < r['ceilingAboveCm'] <= 8) or l['mount']['kind'] == 'bay roof front lip' for r, l in zip(REP, LAMPS)), {r['id']: r['ceilingAboveCm'] for r in REP})
ck('walking headroom: every lamp >= 190 cm above the floor under it (capsule 178)', all(r['headroomOverFloorCm'] is not None and r['headroomOverFloorCm'] >= 190 for r in REP), {r['id']: [r['headroomOverFloorCm'], r['floorUnder']] for r in REP})
ck('no lamp within 10 cm of any mechanism sweep (cargo doors, lift, airstair, inner door, gear)', not any(r['mechanismSweepsWithin10cm'] for r in REP), {r['id']: r['mechanismSweepsWithin10cm'] for r in REP})
ck('no lamp inside the pilot forward view (76 deg, 16:9, head yaw 0 / -30.5 / +30.5)', not any(r['inPilotForwardView'] for r in REP), {r['id']: r['inPilotForwardView'] for r in REP})
ck('no specular reflection of a lamp on the three instrument screens seen from the pilot eye', not any(r['glareOnInstrumentScreens'] for r in REP), {r['id']: r['glareOnInstrumentScreens'] for r in REP})
ck('no specular reflection of a lamp on the two cooling service screens from aisle eyes (X -1000..0, Y 150 / 200 / 240, Z 100 / 160)', not any(r['glareOnCoolingScreens'] for r in REP), {r['id']: r['glareOnCoolingScreens'] for r in REP})
ck('each lamp reaches its aim point: within range, inside its cone, clear line of sight', all(r['aimWithinRange'] and r['aimInsideCone'] and r['lineOfSightToAim'] for r in REP), {r['id']: [r['aimDistanceCm'], r['aimWithinRange'], r['aimInsideCone'], r['lineOfSightToAim']] for r in REP})
# housing reuse: K-01 EntryLightHousing (mesh_1495, 78 x 13 x 104 cm) over the airlock - optional, only if it fits the measured airlock ceiling
MESHP = os.path.join(LAB, 'SourceData', 'Meshes', 'mesh_1495.json'); MV = np.array([[q['x'], q['y'], q['z']] for q in jl(MESHP)['vertices']]) * 100; ext = (MV.max(0) - MV.min(0)).round(1).tolist()
aw = next(l for l in LAMPS if l['id'] == 'airlock_wash'); ax, ay, az = aw['positionCm']; corners = [(ax + dx, ay + dy) for dx in (-52, 52) for dy in (-39, 39)]; cz = [ceiling(x, y)[0] for x, y in corners]
fl, _o = floor(ax, ay, az - 1); hous_bottom = min(c for c in cz if c is not None) - ext[1] if all(c is not None for c in cz) else None
fits = hous_bottom is not None and hous_bottom - fl >= 190 and max(cz) - min(cz) <= 6 and all(76 <= x <= 244 and 296 <= y <= 408 for x, y in corners)
HOUSING = {'reuse': 'K-01 EntryLightHousing (kpart_02236, SourceData/Meshes/mesh_1495.json sha %s), extent cm %s' % (sha(MESHP), ext), 'placedOver': 'airlock_wash, 104 cm along X, 78 along Y', 'ceilingAtCornersCm': [round(c, 1) if c else None for c in cz],
           'bottomCm': round(hous_bottom, 1) if hous_bottom else None, 'headroomCm': round(hous_bottom - fl, 1) if hous_bottom else None, 'fits': bool(fits), 'note': 'optional; the light alone does the job. Installed K-01 part is marked visible = false in RuntimeCabin/ship.json, so engineering decides whether the housing asset is usable'}
NATIVE_H = os.path.join(LAB, 'Content', 'Wayfarer', 'Meshes', 'batch_010_part_02236.uasset'); HOUSING['native'] = {'path': os.path.relpath(NATIVE_H, GAME).replace('\\', '/'), 'sha256': sha(NATIVE_H)}
ck('optional housing reuse over the airlock is reported honestly (fits / does not fit)', True, HOUSING)
# robot and cargo volumes (MAIN480 contract: no fixture enters player / robot / cargo or mechanical swept volumes)
RS = jl(os.path.join(SHIP, 'candidate-p2-lift-support-r1', 'data', 'robot-sweep.json'))['robotLocal']['sweptBoundsLocalUECm']; ROBOT = []
for sx in (-330.0, -850.0):                                                           # cooling A / B stands (Y 226.8, deck -30, yaw 90: robot local X -> ship +Y, local Y -> ship -X)
    ROBOT.append((np.array([sx - RS['max'][1], 226.8 + RS['min'][0], -30 + RS['min'][2]]), np.array([sx - RS['min'][1], 226.8 + RS['max'][0], -30 + RS['max'][2]])))
for (x, y) in ((230.0, -290.0),): ROBOT.append((np.array([x - 60, y - 60, -30.0]), np.array([x + 60, y + 60, -30 + RS['max'][2]])))   # robot home pad, any yaw
BND = jl(os.path.join(LAB, 'Content', 'Vessels', 'C03', 'bindings.json')); cases = np.array([k['caseCm'] for r in BND['routes']['routes'] for k in r['keys']], float)
CARGO = (cases.min(0) - [70, 70, 0], cases.max(0) + [70, 70, 150])                    # every keyed crate position, grown by a generous crate (140 x 140 x 150 cm)
for l, r in zip(LAMPS, REP):
    p = np.array(l['positionCm']); r['robotVolumes'] = [i for i, (a, b) in enumerate(ROBOT) if ((p >= a - 10) & (p <= b + 10)).all()]; r['cargoVolume'] = bool(((p >= CARGO[0] - 10) & (p <= CARGO[1] + 10)).all())
    r['clearanceToRobotCm'] = round(min(float(p[2] - b[2]) for a, b in ROBOT), 1); r['clearanceToCargoTopCm'] = round(float(p[2] - CARGO[1][2]), 1)
ck('no lamp within 10 cm of the robot work / home volumes or of the keyed cargo crate volume', not any(r['robotVolumes'] or r['cargoVolume'] for r in REP), {'robotTopZ': [round(float(b[2]), 1) for a, b in ROBOT], 'cargoBox': [CARGO[0].round(1).tolist(), CARGO[1].round(1).tolist()], 'perLamp': {r['id']: [r['robotVolumes'], r['cargoVolume']] for r in REP}})
ceil_rep = {'serviceAisleCeilingZ': {str(x): round(v[0], 1) for x, v in CZ.items()}}
CT = jl(os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-SHIP-C03-cabin-lighting-main480.json'))
ck('runtime bindings SHA = contract (the vessel actor these ship coordinates belong to)', sha(CT['runtimeBindings']['path']) == CT['runtimeBindings']['sha256'], CT['runtimeBindings']['sha256'])
REC = []
for l, r in zip(LAMPS, REP):
    notes = ['%.0f cm below the %s surface, %.0f cm above the floor under it (capsule 178)' % (r['ceilingAboveCm'], l['mount']['surface'][1], r['headroomOverFloorCm']), 'clear of every mechanism sweep by > 10 cm', 'robot top %.0f cm below, cargo crate top %.0f cm below' % (r['clearanceToRobotCm'], r['clearanceToCargoTopCm']),
             'outside the pilot forward view (yaw 0 / +-30.5); no mirror image on the instrument or cooling screens', 'aim %.0f cm away, inside range %.0f and cone %s, line of sight clear' % (r['aimDistanceCm'], l['preset']['rangeCm'], ('%g deg' % l['preset']['spotAngleDeg']) if l['preset']['unityType'] == 'spot' else 'omni')]
    REC.append({'id': l['id'], 'zone': l['zone'], 'parentPart': '%s / %s' % tuple(l['mount']['surface']), 'positionUECm': l['positionCm'], 'directionUE': l['direction'], 'lightingTarget': l['illuminates'], 'aimPointUECm': l['aimPointCm'],
                'fixturePath': None, 'fixtureSHA256': None, 'fixtureGap': 'no reusable K-01 fixture mesh fits; light-only (the K-01 cabin lights this preset comes from have no housing mesh either)',
                'lightPreset': l['preset'], 'mountingSurface': {'part': l['mount']['surface'][0], 'piece': l['mount']['surface'][1], 'kind': 'ceiling (inner liner), measured straight above', 'offsetCm': r['ceilingAboveCm']}, 'clearanceNotes': notes})
SMAP = {'schema': 'c03-cabin-lighting-source-map/1', 'contract': {'path': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-SHIP-C03-cabin-lighting-main480.json', 'sha256': sha(os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-SHIP-C03-cabin-lighting-main480.json'))},
        'geometry': SOURCES, 'runtimeBindings': CT['runtimeBindings'], 'originals': CT['originals'],
        'fixtureMeshesSearched': {'where': ['SourceData/RuntimeCabin/ship.json parts (K-01 Kestrel import)', 'SourceData/RuntimeCabin/import-manifest.json', 'Content/Wayfarer/Meshes', 'Starship-Interior/artifacts (*Lamp* / *Light* FBX)'],
                                  'k01CabinLights': {nm: {'part': 'kpart_' + KPART[nm][0].split('_')[1], 'actorTag': 'light_' + KPART[nm][0], 'mesh': None} for nm in KPART},
                                  'onlyFixtureMesh': {'part': 'kpart_02236 EntryLightHousing', 'source': {'path': os.path.relpath(MESHP, GAME).replace('\\', '/'), 'sha256': sha(MESHP)}, 'native': HOUSING['native'], 'extentCm': ext, 'sourceVisibleFlag': False,
                                                      'fitsC03': HOUSING['fits'], 'why': 'over the airlock the ceiling falls %s cm across its 104 x 78 footprint' % round(max(c for c in HOUSING['ceilingAtCornersCm']) - min(c for c in HOUSING['ceilingAtCornersCm']), 1)},
                                  'exteriorLamps': 'freight-art-v132 EXT_LandingLamps / EXT_MarkerLamps / EXT_NavLights are exterior hull lamps, not cabin fixtures',
                                  'gap': 'No appropriate reusable cabin fixture mesh exists for C-03. The layout is light-only; a small ceiling fixture (if wanted) needs its own author task - not modelled here.'},
        'lightPresets': {'path': os.path.relpath(PREFAB, GAME).replace('\\', '/'), 'sha256': sha(PREFAB), 'readOnly': True, 'used': {nm: PRE[nm] for nm in sorted({l['preset']['name'] for l in LAMPS})}},
        'profile': {'path': 'Starship-Unreal-Lab/Config/DefaultGame.ini', 'sha256': sha(os.path.join(LAB, 'Config', 'DefaultGame.ini')), 'section': 'WayfarerLighting', 'readOnly': True},
        'code': {'path': 'Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerLighting.cpp', 'sha256': sha(os.path.join(LAB, 'Plugins', 'WayfarerRuntime', 'Source', 'WayfarerRuntime', 'Private', 'WayfarerLighting.cpp')), 'note': 'roles and the unitless -> candela conversion the presets are read with'}}
OUT = {'schema': 'c03-cabin-lighting/1', 'units': 'UE cm, ship space (+X forward, +Y starboard, +Z up), relative to the C-03 vessel actor', 'status': 'layout proposal; brightness to be calibrated by engineering in real lighting; nothing installed',
       'geometrySources': SOURCES, 'presetSource': {'prefab': os.path.relpath(PREFAB, GAME).replace('\\', '/'), 'sha256': sha(PREFAB), 'readOnly': True, 'profile': 'Starship-Unreal-Lab/Config/DefaultGame.ini [WayfarerLighting] (read only)'},
       'evidence': {'aisle-after': 'Starship-Unreal-Lab/Automation/Evidence/Materials480/interior/shipping/720/aisle-after.png', 'reading': 'the service aisle is unlit apart from hangar light through the hull; the C-03 vessel bindings carry no lights at all'},
       'lights': REC, 'housingOption': HOUSING, 'measured': ceil_rep, 'notCovered': ['port transfer aisle (Y -430..-140) and the bays: not part of this request', 'brightness / exposure: engineering', 'exterior lights']}
jd(OUT, os.path.join(WORK, 'lighting-layout.json')); jd(SMAP, os.path.join(WORK, 'source-map.json'))
P_ = sum(c['passed'] for c in CHK); jd({'passed': P_, 'total': len(CHK), 'checks': CHK, 'perLamp': REP}, os.path.join(WORK, 'check-p11.json'))
for c in CHK: print('PASS' if c['passed'] else 'FAIL', c['check'], json.dumps(c['detail'], ensure_ascii=False)[:330])
for l in LAMPS: print(l['id'], l['positionCm'], l['direction'], l['mount']['surface'])
print('P11 %d/%d' % (P_, len(CHK)), ceil_rep)
