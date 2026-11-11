# ART-SHIP-C03 cargo lift support candidate-p2 (Claude, MAIN455): checks from the exported FBX files read raw, and the data files of the package.
# The sweep itself is in s2_layout.py (real triangles, 221 positions); here the FBX geometry is proved to be exactly the swept geometry.
# Usage: python s2_check.py <游戏 root> <work dir>
import sys, os, json, math, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True; import fbx_raw
ROOT, W = sys.argv[1:3]; SHIP = os.path.dirname(HERE); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8'))
jd = lambda o, p: (os.makedirs(os.path.dirname(p), exist_ok=True), json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1))
D = jl(os.path.join(W, 's2.json')); BR = jl(os.path.join(W, 'build-report.json')); CT = jl(os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', 'ArtContracts', 'ART-SHIP-C03-lift-support-main455.json')); B = CT['bands']; BUD = CT['budget']
R1 = os.path.join(SHIP, 'candidate-p1-mechanisms-r1'); RU = jl(os.path.join(R1, 'data', 'reuse.json')); G1R = jl(os.path.join(R1, 'reports', 'geometry-p1r1.json')); SEQ = jl(os.path.join(R1, 'data', 'transfer-sequence.json'))
res = {}; errors = []; notes = []
def check(k, v, info=None):
    res[k] = bool(v)
    if not v: errors.append('check failed: %s %s' % (k, json.dumps(info, ensure_ascii=False, default=str)[:600] if info is not None else ''))
sub = lambda a, b: (a[0] - b[0], a[1] - b[1], a[2] - b[2]); cross = lambda a, b: (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]); dot = lambda a, b: sum(x * y for x, y in zip(a, b))
# ---------------- A. the eight exported files
FILES = sorted(BR['exported']); GEO = {}; total = 0
for f in FILES:
    path = os.path.join(W, 'fbx', f + '.fbx'); M = fbx_raw.model_mesh(path, f); top = fbx_raw.parse_fbx(path); objs = fbx_raw.find(top, 'Objects')[0][2]
    usf = M['global'].get('UnitScaleFactor', [None])[0]; rot = [round(v, 5) for v in M['lcl'].get('Lcl Rotation', [0, 0, 0])]; tr = [round(v, 5) for v in M['lcl'].get('Lcl Translation', [0, 0, 0])]; sc = [round(v, 5) for v in M['lcl'].get('Lcl Scaling', [1, 1, 1])]
    U = [(x, -y, z) for x, y, z in M['vertices']]; tris = sum(len(p) - 2 for p in M['polygons']); total += tris; lo = [round(min(v[i] for v in U), 2) for i in range(3)]; hi = [round(max(v[i] for v in U), 2) for i in range(3)]
    nrm = list(M['normals'].values())[0]; k = 0; worst = 1.0; vol = 0.0
    for p in M['polygons']:
        a, b, c = (M['vertices'][i] for i in p[:3]); n = cross(sub(b, a), sub(c, a)); l = math.sqrt(dot(n, n)) or 1
        for _ in p: worst = min(worst, dot(nrm[k], (n[0] / l, n[1] / l, n[2] / l))); k += 1
        for i in range(1, len(p) - 1): vol += dot(M['vertices'][p[0]], cross(M['vertices'][p[i]], M['vertices'][p[i + 1]])) / 6     # file coordinates: positive when the closed solids face outward
    ok = len(fbx_raw.find(objs, 'Model')) == 1 and not fbx_raw.find(objs, 'Texture') and usf == 1.0 and rot[:2] == [0, 0] and abs(abs(rot[2]) - 180) < 1e-3 and tr == [0, 0, 0] and sc == [1, 1, 1] and all(math.isfinite(c) for v in U for c in v) and len(M['uvs']) == 2 and worst > 0.9 and vol > 0
    check('A %s: one model at the ship origin, unit scale 1, Lcl Rotation 0,0,180, no texture, two UV channels, flat normals with their faces, closed solids facing outward' % f, ok, [usf, rot, tr, sc, worst, vol])
    # the FBX is exactly the swept geometry: every polygon is a face of s2.json (same corner positions)
    fk = lambda pts: tuple(sorted((round(x, 3), round(y, 3), round(z, 3)) for x, y, z in pts)); want = sorted(fk([p['V'][i] for i in fc]) for p in D['pieces'] if p['file'] == f for fc in p['F']); got = sorted(fk([U[i] for i in poly]) for poly in M['polygons'])
    check('A %s: %d polygons, each one a face of the swept definition (corner positions equal to 0.001 cm); %d triangles, one slot %s' % (f, len(got), tris, M['materials']), want == got and tris == D['triangles']['perFile'][f] and M['materials'] == [D['slots'][f]], [len(want), len(got), tris, M['materials']])
    GEO[f] = {'fbx': 'fbx/%s.fbx' % f, 'sha256': sha(path), 'triangles': tris, 'slots': M['materials'], 'boundsUECm': {'min': lo, 'max': hi}}
whole = G1R['wholeShipTriangles'] + total
check('A budget: %d new parts (limit %d), %d triangles in all (limit %d), LOD0 only, slots %s only, no texture; whole ship %d (limit 25000)' % (len(FILES), BUD['newPartsMax'], total, BUD['trianglesTotalMax'], sorted(set(D['slots'].values())), whole),
      len(FILES) <= BUD['newPartsMax'] and total <= BUD['trianglesTotalMax'] and set(D['slots'].values()) <= set(BUD['slots']) and whole <= 25000, [len(FILES), total, whole])
# ---------------- B. envelope
S = D['sweep']; A = S['allTimes']; F0 = S['foldedBoundsLeftUECm']
check('B folded (cargo_lift t = 0): X %s inside the left band %s (right side mirrored), Y %s inside %s, Z %s inside %s' % (F0['x'], B['leftX'], F0['y'], B['stowedY'], F0['z'], B['stowedZ']), B['leftX'][0] <= F0['x'][0] and F0['x'][1] <= B['leftX'][1] and B['stowedY'][0] <= F0['y'][0] and F0['y'][1] <= B['stowedY'][1] and B['stowedZ'][0] <= F0['z'][0] and F0['z'][1] <= B['stowedZ'][1], F0)
check('B all %d positions: X stays in the two bands (left %s), never beyond the carriage in Y, never above Z %.1f (platform top is -22), never below the platform underside, never below the ground (lowest %.1f cm above it)' % (S['positions'], A['xLeftMirroredRange'], A['highestZ'], A['lowestAboveGroundCm']),
      B['leftX'][0] <= A['xLeftMirroredRange'][0] and A['xLeftMirroredRange'][1] <= B['leftX'][1] and A['outsideCarriageYRangeCm'] <= 0 and A['highestZ'] <= -22 and A['belowPlatformUndersideCm'] <= 0 and A['lowestAboveGroundCm'] >= 0, A)
check('B closed silhouette: folded, every vertex lies inside the box of the frozen carriage beams and platform (X -886..-634, Y -440..-240, Z -30..-22), so the closed outline does not grow', -886 <= F0['x'][0] and F0['x'][1] <= -760 and -440 <= F0['y'][0] and F0['y'][1] <= -240 and -30 <= F0['z'][0] and F0['z'][1] <= -22, F0)
check('B platform centre and cargo path: no vertex ever inside X -870..-650 (the 220 cm platform width); the nearest face to the platform side is %.2f cm away' % S['results']['support vs SM_C03_CargoLift_Platform']['min'], A['xLeftMirroredRange'][1] < -870 and S['results']['support vs SM_C03_CargoLift_Platform']['hits'] == 0)
# ---------------- C. sweep
R = S['results']; bad = {k: v for k, v in R.items() if v['hits']}
check('C %d positions, real triangles: no intersection with the hull and sill, interior, deck, aft door (open and closed), platform, bridge plate, or any of the three flaps upright or down' % S['positions'], not bad and len(R) == 15, bad)
check('C no self intersection outside the joints: bodies against bodies closest %.2f cm, a pin against a part it does not join closest %.2f cm' % (R['self: body vs body']['min'], R['self: pin vs a part it does not join']['min']), R['self: body vs body']['hits'] == 0 and R['self: pin vs a part it does not join']['hits'] == 0)
check('C connected at every position: the eight joints seen from both parts they join differ by at most %.1e cm; tabs stop %.2f cm from the platform side, shoes %.2f cm from their rails' % (S['jointMaxMismatchCm'], D['design']['tabToPlatformGapCm'], D['design']['shoeToRailGapCm']), S['jointMaxMismatchCm'] < 1e-6 and D['design']['tabToPlatformGapCm'] <= 0.05 and D['design']['shoeToRailGapCm'] <= 0.05)
I4 = [[1.0, 0.0, 0.0, 0.0], [0.0, 1.0, 0.0, 0.0], [0.0, 0.0, 1.0, 0.0], [0.0, 0.0, 0.0, 1.0]]
check('C existing end points unchanged: carriage and platform functions equal the frozen staging-p0 matrices at t0 / tMid / t1 (asserted in the layout); every support part is drawn folded, identity at t = 0 and through the slide relative to its parent',
      all(p['shipSpace']['0.000'] == I4 and p['localToParent']['0.500'] == I4 for p in D['parts'].values()))
ob = S['observationFrozenCarriageBeams']['pairs']; notes.append('observation, not this package: the frozen carriage beams cross the hull strip under the aft sill (%d triangle pairs, t %s to %s) and the liner (%d, t %s to %s) while sliding; the support does not' % tuple(x for n in ob for x in (ob[n]['hits'], ob[n]['tFrom'], ob[n]['tTo'])))
notes.append('the support folds inside the closed beam boxes and leaves through their undersides: %d triangle pairs with the beam solids over the sweep, by design' % S['insideCarriageBeamsByDesign']['trianglePairsCrossingTheBeamSolids'])
# ---------------- data files
MATP = {'mat_0003': '/Game/Wayfarer/Materials/Instances/MI_mat_0003', 'mat_0000': '/Game/Wayfarer/Materials/Instances/MI_mat_0000'}; short = lambda f: f.replace('SM_C03_CargoLift_Support', '')
jd({'schema': 'c03-lift-support-p2/1', 'units': 'UE cm, original ship origin', 'drive': D['evaluate'], 'design': D['design'], 'jointPairs': D['jointPairs'],
    'parts': {f: {k: v for k, v in p.items()} for f, p in D['parts'].items()}, 'unchanged': {'cargo_lift, cargo_door_aft': 'staging-p0/data/mechanisms.json', 'ramps': 'candidate-p1-mechanisms/data/mechanisms-p1.json', 'poseOrder': 'candidate-p1-mechanisms-r1/data/transfer-sequence.json'}}, os.path.join(W, 'data', 'lift-support.json'))
VIS = {'1': 'hidden', '2': 'hidden', '3': 'hidden', '4': 'hidden', '5': 'opening', '6': 'open'}
jd({'schema': 'c03-lift-support-binding/1', 'scope': 'backup item: material and binding of every support part, and what is visible in each existing transfer pose; no new operation, key or rule',
    'bindings': [{'file': f, 'fbx': 'fbx/%s.fbx' % f, 'slot': D['slots'][f], 'nativeMaterial': MATP[D['slots'][f]], 'parent': D['parts'][f]['parent'], 'motion': D['parts'][f]['motion']['kind'], 'triangles': GEO[f]['triangles'], 'lod': 'LOD0 only', 'uv': 'two channels, box projection in metres',
                  'collisionSuggestion': 'none (display only): it never enters the platform width or a cargo path; engineering decides', 'both sides in one file': True} for f in FILES],
    'visibleByPose': [{'step': p['step'], 'name': p['name'], 'liftT': p['liftT'], 'support': VIS[p['step']],
                       'detail': {'hidden': 'folded inside the two closed side beams; only the three tabs per side show in the 1 cm slot between beam and platform (X -871..-870.05)', 'opening': 'arms come out of the beam undersides as the platform lowers; shown here at the end of the pose (fully open)', 'open': 'fully open, 38.1 degrees, between the carriage and the grounded platform; Mount stays inside the beam'}[VIS[p['step']]]} for p in SEQ['poses']],
    'alwaysHidden': ['SM_C03_CargoLift_SupportMount (inside the carriage beam at every t)'], 'drivenBy': 'cargo_lift t only; no state of its own'}, os.path.join(W, 'data', 'binding-and-states.json'))
reused = RU['reusedByPath'] + [{'path': 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p1-mechanisms-r1/fbx/%s.fbx' % f, 'sha256': g['sha256'], 'triangles': g['triangles']} for f, g in sorted(G1R['files'].items())]
for r in reused: assert sha(os.path.join(ROOT, r['path'].replace('/', os.sep))) == r['sha256'], r['path']
check('reuse list: %d unchanged files by path and SHA, nothing replaced, 8 added; triangles add up to the whole ship' % len(reused), len(reused) == 36 and sum(r.get('triangles', 0) for r in reused) == G1R['wholeShipTriangles'], [len(reused), sum(r.get('triangles', 0) for r in reused)])
jd({'schema': 'c03-reuse-p2/1', 'previous': D['previous'], 'replacedHere': [], 'addedHere': [{'file': f, 'sha256': g['sha256'], 'triangles': g['triangles']} for f, g in GEO.items()], 'reusedByPath': reused,
    'interfaceDataUnchanged': [{'path': 'staging-p0/data/mechanisms.json', 'sha256': CT['originalMechanisms']['sha256']}, {'path': 'candidate-p1-mechanisms/data/mechanisms-p1.json', 'sha256': CT['mechanisms']['sha256']}, {'path': 'candidate-p1-mechanisms-r1/data/transfer-sequence.json', 'sha256': sha(os.path.join(R1, 'data', 'transfer-sequence.json'))}]}, os.path.join(W, 'data', 'reuse.json'))
jd({'schema': 'c03-lift-support-sweep/1', 'units': 'UE cm', 'sweep': S, 'reading': 'min equal to the near limit means nothing came closer than that; hits are intersecting triangle pairs'}, os.path.join(W, 'reports', 'sweep-p2.json'))
jd({'files': GEO, 'newTriangles': total, 'wholeShipTriangles': whole, 'wholeShipTrianglesBefore': G1R['wholeShipTriangles'], 'triangleLimit': 25000}, os.path.join(W, 'reports', 'geometry-p2.json'))
jd({'passed': sum(res.values()), 'total': len(res), 'checks': res, 'errors': errors, 'notes': notes}, os.path.join(W, 'reports', 'check-p2.json'))
print('S2_CHECK %d/%d | new tris %d | whole ship %d | notes %d' % (sum(res.values()), len(res), total, whole, len(notes)))
for e_ in errors: print('  ', e_)
for n in notes: print('   note:', n)
