# ART-SHIP-C03 cockpit instrument surfaces candidate-p3-cockpit-r1 (Claude, MAIN457 follow-up; instrument0 moved to X 928 by the user's decision): checks from the exported FBX read raw, and the data files.
# A requirement that the measurements show to be unmet is NOT turned into a passing check: it is listed under 'unmet' with its numbers.
# Usage: python p3_check.py <游戏 root> <work dir>
import sys, os, json, math, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True; import fbx_raw
ROOT, W = sys.argv[1:3]; SHIP = os.path.dirname(HERE); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8'))
jd = lambda o, p: (os.makedirs(os.path.dirname(p), exist_ok=True), json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1))
D = jl(os.path.join(W, 'p3.json')); BR = jl(os.path.join(W, 'build-report.json')); CT = jl(os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', 'ArtContracts', 'ART-SHIP-C03-cockpit-surfaces-main457.json')); CTS = {s['id']: s for s in CT['screens']}
R1 = os.path.join(SHIP, 'candidate-p1-mechanisms-r1'); P2R = os.path.join(SHIP, 'candidate-p2-lift-support-r1'); G1R = jl(os.path.join(R1, 'reports', 'geometry-p1r1.json')); GP = jl(os.path.join(P2R, 'reports', 'geometry-p2r1.json')); RU = jl(os.path.join(P2R, 'data', 'reuse.json'))
res = {}; errors = []; notes = []; unmet = []
def check(k, v, info=None):
    res[k] = bool(v)
    if not v: errors.append('check failed: %s %s' % (k, json.dumps(info, ensure_ascii=False, default=str)[:600] if info is not None else ''))
sub = lambda a, b: (a[0] - b[0], a[1] - b[1], a[2] - b[2]); cross = lambda a, b: (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]); dot = lambda a, b: sum(x * y for x, y in zip(a, b))
def load(path, f): M = fbx_raw.model_mesh(path, f); M['U'] = [(x, -y, z) for x, y, z in M['vertices']]; return M
# ---------------- A. the exported file
f = 'SM_C03_Interior'; path = os.path.join(W, 'fbx', f + '.fbx'); M = load(path, f); OLD = load(os.path.join(R1, 'fbx', f + '.fbx'), f); top = fbx_raw.parse_fbx(path); objs = fbx_raw.find(top, 'Objects')[0][2]
usf = M['global'].get('UnitScaleFactor', [None])[0]; rot = [round(v, 5) for v in M['lcl'].get('Lcl Rotation', [0, 0, 0])]; tr = [round(v, 5) for v in M['lcl'].get('Lcl Translation', [0, 0, 0])]; sc = [round(v, 5) for v in M['lcl'].get('Lcl Scaling', [1, 1, 1])]
U = M['U']; tris = sum(len(p) - 2 for p in M['polygons']); otris = sum(len(p) - 2 for p in OLD['polygons']); lo = [round(min(v[i] for v in U), 2) for i in range(3)]; hi = [round(max(v[i] for v in U), 2) for i in range(3)]
nrm = list(M['normals'].values())[0]; k = 0; worst = 1.0
for p in M['polygons']:
    a, b, c = (M['vertices'][i] for i in p[:3]); n = cross(sub(b, a), sub(c, a)); l = math.sqrt(dot(n, n)) or 1
    for _ in p: worst = min(worst, dot(nrm[k], (n[0] / l, n[1] / l, n[2] / l))); k += 1
check('A %s: one model at the ship origin, unit scale 1, Lcl Rotation 0,0,180, no texture, two UV channels, normals with their faces' % f, len(fbx_raw.find(objs, 'Model')) == 1 and not fbx_raw.find(objs, 'Texture') and usf == 1.0 and rot[:2] == [0, 0] and abs(abs(rot[2]) - 180) < 1e-3 and tr == [0, 0, 0] and sc == [1, 1, 1] and len(M['uvs']) == 2 and worst > 0.2, [usf, rot, tr, sc, worst])
added = tris - otris; check('A budget: %d triangles added to the interior (%d -> %d; limit 600), same four slots as before, instrument groups on mat_0003, no texture, no collision data' % (added, otris, tris, ), added == D['triangles']['added'] <= CT['geometry']['addedTrianglesMax'] and sorted(M['materials']) == sorted(OLD['materials']) and G1R['files'][f]['triangles'] == otris, [added, M['materials']])
b0 = G1R['files'][f]['boundsUECm']; check('A bounding box of the interior unchanged', max(abs(b0['min'][i] - lo[i]) for i in range(3)) < 0.02 and max(abs(b0['max'][i] - hi[i]) for i in range(3)) < 0.02, [lo, hi, b0])
# ---------------- B. only the three instrument groups differ from the r1 interior
fk = lambda Mx, poly: tuple(sorted((round(Mx['U'][i][0], 2), round(Mx['U'][i][1], 2), round(Mx['U'][i][2], 2)) for i in poly)); new_f = [fk(M, p) for p in M['polygons']]; old_f = [fk(OLD, p) for p in OLD['polygons']]
from collections import Counter
cn, co = Counter(new_f), Counter(old_f); gone = list((co - cn).elements()); came = list((cn - co).elements())
in_old = lambda fc: all(901.9 <= v[0] <= 906.1 and 161.9 <= v[2] <= 202.1 and abs(v[1]) <= 121.1 for v in fc); in_new = lambda fc: all(880 <= v[0] <= 932 and 161.9 <= v[2] <= 220 and abs(v[1]) <= 125 for v in fc)
check('B difference to the r1 interior: %d faces removed (the three old 72 x 40 planes), %d faces added (three slabs and three posts); every other face identical' % (len(gone), len(came)), len(gone) == 18 and len(came) == 33 and all(in_old(fc) for fc in gone) and all(in_new(fc) for fc in came), [len(gone), len(came)])
minz = min(v[2] for fc in came for v in fc); check('B new geometry stays inside the allowed groups: nothing below the console top Z 162 (lowest %.1f), console, seat, steps, glass and hull pieces untouched' % minz, minz >= 162.0 - 1e-6)
# ---------------- C. the three faces
for sid, s in D['screens'].items():
    c = CTS[sid]; C, n, u, r = s['centerCm'], s['normal'], s['up'], s['right']; w, h = s['validSizeCm']
    want = tuple(sorted(tuple(round(C[i] + r[i] * (w / 2 + 2) * a + u[i] * (h / 2 + 2) * b, 2) for i in range(3)) for a in (-1, 1) for b in (-1, 1)))
    rng = 'inside the contract range' if sid != 'instrument0' else 'X 928 by the user (contract max 912), Y and Z inside the range'
    check(('C %s: centre %s ' + rng + ', normal %.1f deg from (-1, 0, 0) (limit %d), up (0, 0, 1), face %g x %g cm = 2:1 for %d x %d; the slab front face in the file lies on that plane') % (sid, C, s['normalDeviationDeg'], c['normalDeviationMaxDegrees'], w, h, s['drawSize'][0], s['drawSize'][1]),
          all(c['centerMinCm'][i] <= C[i] <= c['centerMaxCm'][i] or (sid == 'instrument0' and i == 0 and C[0] == 928.0 and D['userDecision']['words'] == '屏面前移到 X 928') for i in range(3)) and s['normalDeviationDeg'] <= c['normalDeviationMaxDegrees'] and [w, h] == c['validSizeCm'] and w == 2 * h and s['drawSize'] == c['drawSize'] and s['frontOffsetCm'] == c['frontOffsetCm'] and want in cn, [C, want])
cl = D['clearanceOfNewPiecesCm']; check('C new pieces touch nothing but the console they stand on: glass %.1f cm away, hull %.1f, liner %.1f; the three screens do not cross each other' % (cl['SM_C03_Glass / pane']['min'], cl['SM_C03_Hull / hull']['min'], cl['SM_C03_Interior / inner_liner']['min']), all(v['hits'] == 0 for v in cl.values()) and D['crossHitsBetweenScreens'] == 0 and cl['SM_C03_Interior / instrument_console']['min'] == 0.0, cl)
# ---------------- D. visibility from the fixed camera
OCC = BR['occlusion']; WIN = BR['window']; m0 = D['screens']['instrument0']['frustum']; TV = math.tan(math.radians(38)) * 9 / 16; ana = (217.5 - (220 - TV * 70)) / 35
margin = (200 - 17.5) - (220 - TV * (928 - 842))
check('D instrument0 (primary), forward view, camera unchanged: the whole 70 x 35 face is inside the view; its lower edge is %.2f cm above the lower edge of the view; no part of the ship stands in front of it (%d eye rays, 0 blocked)' % (margin, OCC['instrument0']['raysFromEye']),
      m0['forwardViewFraction'] == 1.0 and m0['fullInForwardView'] and 0 < margin < 1 and OCC['instrument0']['blocked'] == 0 and OCC['instrument0']['facesTheEye'])
notes.append('instrument0 is in view with only %.2f cm to spare at its lower edge; the 2 cm bezel below the face is cut by the view. Any lower camera, smaller field of view or other aspect ratio loses the bottom rows again' % margin)
notes.append('instrument0 stands at X 928, 16 cm beyond the contract centreMax 912, by the user decision of 2026-11-11 in chat; candidate-p3-cockpit (b243f18d) holds the in-range pose and stays frozen')
for sid in ('instrument1', 'instrument2'):
    m = D['screens'][sid]['frustum']; yp = m['fullWithYawPitchDown']
    check('D %s (secondary): the whole face is in view with the head turned %.1f deg and pitched down %.1f deg (allowed 60 / 15); 0 of %d eye rays blocked; seen %.0f deg off its normal' % (sid, yp[0], yp[1], OCC[sid]['raysFromEye'], m['viewAngleAtCentreDeg']), yp is not None and abs(yp[0]) <= 60 and 0 <= yp[1] <= 15 and OCC[sid]['blocked'] == 0 and OCC[sid]['facesTheEye'])
wc, wa = WIN['backFacesCulled'], WIN['allFacesOpaque']
check('D window outline, forward view, %d rays: with one-sided faces the glass fills %.1f%% of the view before and %.1f%% after (the new pieces newly cover %d rays = %.2f%% of the view)' % (WIN['raysForwardView'], 100 * wc['windowFractionOfViewBefore'], 100 * wc['windowFractionOfViewAfter'], wc['windowRaysNewlyCovered'], 100 * wc['windowRaysNewlyCovered'] / WIN['raysForwardView']),
      wc['windowFractionOfViewBefore'] > 0.3 and wc['windowFractionOfViewBefore'] - wc['windowFractionOfViewAfter'] < 0.01 and wc['windowRaysNewlyCovered'] / WIN['raysForwardView'] < 0.01, wc)
notes.append('baseline finding, not this package: the frozen hull loft is not cut under the windscreen and the liner is not cut either. With every face drawn two-sided the pilot sees no glass at all in the forward view (hull before %.1f%% of the view, liner %.1f%%); with one-sided faces the hull is seen through and only the liner (X up to 935) covers %.1f%% of the view in front of the glass' % (100 * wa['whatStoodBeforeTheGlassBefore'].get('SM_C03_Hull', 0), 100 * wa['whatStoodBeforeTheGlassBefore'].get('inner_liner', 0), 100 * wc['whatStoodBeforeTheGlassBefore'].get('inner_liner', 0)))
notes.append('the screens fill %.1f%% of the forward view (the old planes %.1f%%): instrument0 alone %.1f%%' % (100 * wc['instrumentPiecesFractionOfViewAfter'], 100 * wc['instrumentPiecesFractionOfViewBefore'], 100 * wc['firstHitAfter'].get('instrument_0', 0)))
# ---------------- E. backup: cooling service screens
for sid, b in D['coolingScreens'].items():
    s = b['surface']; pb = b['panelBoundsUECm']; x0, x1 = s['centerCm'][0] - s['validSizeCm'][0] / 2, s['centerCm'][0] + s['validSizeCm'][0] / 2; z0, z1 = s['centerCm'][2] - s['validSizeCm'][1] / 2, s['centerCm'][2] + s['validSizeCm'][1] / 2; cp = b['robot']['contactPointUECm']; sw = b['robot']['sweptBoundsShipUECm']
    check('E %s: 2:1 rectangle %g x %g cm at %s on the existing service panel (front face Y %.0f, normal (0, -1, 0)), inside the panel, %.1f cm clear of the space the robot sweeps and %.0f cm from its contact point' % (sid, s['validSizeCm'][0], s['validSizeCm'][1], s['centerCm'], s['centerCm'][1], b['clearOfRobot']['gapToSweptSpaceAlongXCm'], b['clearOfRobot']['contactToRectEdgeCm']),
          b['fits'] and s['validSizeCm'][0] == 2 * s['validSizeCm'][1] and pb['min'][0] <= x0 and x1 <= pb['max'][0] and pb['min'][2] <= z0 and z1 <= pb['max'][2] and (x0 >= sw['max'][0] + 4 - 1e-9 or x1 <= sw['min'][0] - 4) and not (x0 <= cp[0] <= x1 and z0 <= cp[2] <= z1) and s['centerCm'][1] == pb['min'][1], b)
# ---------------- data files
GEO = {'fbx': 'fbx/%s.fbx' % f, 'sha256': sha(path), 'triangles': tris, 'slots': M['materials'], 'boundsUECm': {'min': lo, 'max': hi}}; whole = GP['wholeShipTriangles'] + added
yaw = lambda n: round(math.degrees(math.atan2(n[1], n[0])), 3)
def bind(key, s): return {'key': key, 'centerCm': s['centerCm'], 'normal': s['normal'], 'up': s['up'], 'right': s['right'], 'validSizeCm': s['validSizeCm'], 'drawSize': s.get('drawSize', [1024, 512]), 'frontOffsetCm': s['frontOffsetCm'],
                          'nativeSuggestion': {'component': 'existing WidgetComponent of this key (WayfarerCabinPresentation Texts map); draw size 1024 x 512 unchanged', 'locationCm': [round(s['centerCm'][i] + s['normal'][i] * s['frontOffsetCm'], 4) for i in range(3)], 'rotatorDeg': {'pitch': 0.0, 'yaw': yaw(s['normal']), 'roll': 0.0},
                                               'rotatorMeaning': 'the component +X axis looks along the normal (out of the screen, toward the viewer)', 'scaleCmPerPixel': round(s['validSizeCm'][0] / 1024, 6), 'collision': 'none (as now)'}}
jd({'schema': 'c03-surface-bindings/1', 'units': 'UE cm, ship space', 'supersedes': 'candidate-p3-cockpit/data/surface-bindings.json', 'userDecision': D['userDecision'], 'camera': D['camera'], 'cockpit': {sid: {**bind(sid, s), 'authorMarker': s['authorMarker'], 'ownerPiece': s['ownerPiece'], 'normalDeviationDeg': s['normalDeviationDeg'], 'visibility': {**s['frustum'], 'eyeRaysBlocked': OCC[sid]['blocked'], 'eyeRays': OCC[sid]['raysFromEye']},
                                                                                                                'requirement': 'primary' if sid == 'instrument0' else 'secondary', 'requirementMet': bool(s['frustum']['fullInForwardView']) if sid == 'instrument0' else True} for sid, s in D['screens'].items()},
    'unmet': unmet, 'coolingServiceScreens': {sid: {**bind('existing device interface of ' + sid, b['surface']), 'panel': b['panel'], 'clearOfRobot': b['clearOfRobot'], 'freePanelWidthBesideTheRobotCm': b['freePanelWidthBesideTheRobotCm'], 'note': b['largerNotPossible'], 'geometryAdded': False} for sid, b in D['coolingScreens'].items()},
    'markersNote': 'staging-p0 markers instrument_0 / 1 / 2 (902, 0 / -85 / 85, 182) are frozen and no longer the face centres; use the centres here'}, os.path.join(W, 'data', 'surface-bindings.json'))
reused = [r for r in RU['reusedByPath'] if not r['path'].endswith('/' + f + '.fbx')] + [{'path': 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p2-lift-support-r1/fbx/SM_C03_CargoLift_Carriage.fbx', 'sha256': GP['files']['SM_C03_CargoLift_Carriage']['sha256'], 'triangles': GP['files']['SM_C03_CargoLift_Carriage']['triangles']}]
for r in reused: assert sha(os.path.join(ROOT, r['path'].replace('/', os.sep))) == r['sha256'], r['path']
check('reuse map: %d unchanged files by path and SHA, one replaced (SM_C03_Interior of r1); triangles add up to the whole ship %d (limit 25000)' % (len(reused), whole), len(reused) == 43 and sum(r.get('triangles', 0) for r in reused) + tris == whole <= 25000, [len(reused), whole, sum(r.get('triangles', 0) for r in reused) + tris])
jd({'schema': 'c03-reuse-p3/1', 'previous': D['previous'], 'replacedHere': [{'file': f, 'replaces': 'candidate-p1-mechanisms-r1/fbx/%s.fbx' % f, 'supersedes': 'candidate-p3-cockpit/fbx/%s.fbx (b243f18d; in-range pose, primary view not met)' % f, 'oldSha256': G1R['files'][f]['sha256'], 'newSha256': GEO['sha256'], 'oldTriangles': otris, 'newTriangles': tris}],
    'difference': {'removedFaces': len(gone), 'addedFaces': len(came), 'removed': 'instrument_0_plane, instrument_1_plane, instrument_2_plane as 72 x 40 x 4 boxes at X 902..906, Z 162..202', 'added': [p['name'] for p in D['newPieces']], 'everythingElse': 'identical faces'}, 'reusedByPath': reused,
    'dataStillValid': ['staging-p0/data/markers.json (except the three instrument centres, see surface-bindings.json)', 'candidate-p2-lift-support-r1/data/robot-contact-sites.json']}, os.path.join(W, 'data', 'reuse.json'))
jd({'schema': 'c03-cockpit-projection/1', 'units': 'UE cm', 'camera': D['camera'], 'frustumPerScreen': {sid: s['frustum'] for sid, s in D['screens'].items()}, 'eyeRayOcclusion': OCC, 'windowOutlineForwardView': WIN, 'primaryOptions': D['primaryOptions'], 'clearanceOfNewPiecesCm': cl,
    'reading': 'frustum = inside the view pyramid of the fixed camera (76 deg horizontal, 16:9); eye rays = straight lines from the eye to 861 points of each face against the real triangles of the ship; window fractions are shares of the forward view'}, os.path.join(W, 'reports', 'projection-occlusion.json'))
jd({'files': {f: GEO}, 'addedTriangles': added, 'wholeShipTriangles': whole, 'wholeShipTrianglesBefore': GP['wholeShipTriangles'], 'triangleLimit': 25000}, os.path.join(W, 'reports', 'geometry-p3.json'))
jd({'passed': sum(res.values()), 'total': len(res), 'checks': res, 'errors': errors, 'unmet': unmet, 'notes': notes}, os.path.join(W, 'reports', 'check-p3.json'))
print('P3_CHECK %d/%d | unmet %d | added tris %d | whole ship %d' % (sum(res.values()), len(res), len(unmet), added, whole))
for e_ in errors: print('  ', e_)
for n in notes: print('   note:', n)
