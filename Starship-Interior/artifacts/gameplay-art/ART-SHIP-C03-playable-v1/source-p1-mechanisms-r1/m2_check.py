# ART-SHIP-C03 mechanisms repair candidate-p1r1 (Claude): checks from the exported FBX files read raw, and the data files of the repair.
#   A  the three changed files keep the conventions; B  the interior changed only below Z -40 inside the cut rectangles; C  the nose doors
#   changed only on the inner face of the relieved tiles; D  the whole retraction again, this time with the triangles of the FBX files
#   (whole SM_C03_Interior, not only its liner; frozen candidate-p1 gear files; the two new doors); E  loading pose sequence from the frozen matrices.
# Usage: python m2_check.py <游戏 root> <work dir>
import sys, os, json, math, hashlib, ast
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True; import fbx_raw
ROOT, W = sys.argv[1:3]; SHIP = os.path.dirname(HERE); P0 = os.path.join(SHIP, 'staging-p0'); P1 = os.path.join(SHIP, 'candidate-p1-mechanisms'); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8'))
jd = lambda o, p: (os.makedirs(os.path.dirname(p), exist_ok=True), json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1))
D = jl(os.path.join(W, 'm2.json')); BR = jl(os.path.join(W, 'build-report.json')); G0 = jl(os.path.join(P0, 'reports', 'geometry.json')); G1 = jl(os.path.join(P1, 'reports', 'geometry-p1.json')); R1 = jl(os.path.join(P1, 'data', 'reuse.json')); MP = jl(os.path.join(P1, 'data', 'mechanisms-p1.json')); MECH = MP['landingGear']; M0 = jl(os.path.join(P0, 'data', 'mechanisms.json'))['mechanisms']; L0 = jl(os.path.join(P0, 'data', 'layout.json'))
# the kinematics and the triangle kit are the functions of m2_layout.py themselves (taken from its source, so there is one definition)
NEAR = 6.0; clamp = lambda v: max(0.0, min(1.0, v)); KIT = {'np': np, 'math': math, 'NEAR': NEAR, 'clamp': clamp}; tree = ast.parse(open(os.path.join(HERE, 'm2_layout.py'), encoding='utf-8').read())
want = {'rodrigues', 'local', 'ship', 'tri_of', 'xform', 'seg_seg', 'pt_tri', 'seg_hits_tri', 'pairs', 'clip_poly'}; body = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in want]; assert {n.name for n in body} == want
exec(compile(ast.Module(body=body, type_ignores=[]), 'm2_layout.py', 'exec'), KIT); ship, tri_of, xform, pairs, clip_poly = (KIT[k] for k in ('ship', 'tri_of', 'xform', 'pairs', 'clip_poly'))
res = {}; errors = []; notes = []
def check(k, v, info=None):
    res[k] = bool(v)
    if not v: errors.append('check failed: %s %s' % (k, json.dumps(info, ensure_ascii=False, default=str)[:600] if info is not None else ''))
sub = lambda a, b: (a[0] - b[0], a[1] - b[1], a[2] - b[2]); cross = lambda a, b: (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]); dot = lambda a, b: sum(x * y for x, y in zip(a, b))
def load(path, f): M = fbx_raw.model_mesh(path, f); M['U'] = [(x, -y, z) for x, y, z in M['vertices']]; return M
# ---------------- A. the three exported files
NEWF = sorted(BR['exported']); assert NEWF == ['SM_C03_Gear_Nose_DoorA', 'SM_C03_Gear_Nose_DoorB', 'SM_C03_Interior']; GEO = {}; MESH = {}
for f in NEWF:
    path = os.path.join(W, 'fbx', f + '.fbx'); M = load(path, f); MESH[f] = M; top = fbx_raw.parse_fbx(path); objs = fbx_raw.find(top, 'Objects')[0][2]
    usf = M['global'].get('UnitScaleFactor', [None])[0]; rot = [round(v, 5) for v in M['lcl'].get('Lcl Rotation', [0, 0, 0])]; tr = [round(v, 5) for v in M['lcl'].get('Lcl Translation', [0, 0, 0])]; sc = [round(v, 5) for v in M['lcl'].get('Lcl Scaling', [1, 1, 1])]
    U = M['U']; tris = sum(len(p) - 2 for p in M['polygons']); lo = [round(min(v[i] for v in U), 2) for i in range(3)]; hi = [round(max(v[i] for v in U), 2) for i in range(3)]
    nrm = list(M['normals'].values())[0]; k = 0; worst = 1.0
    for p in M['polygons']:
        a, b, c = (M['vertices'][i] for i in p[:3]); n = cross(sub(b, a), sub(c, a)); l = math.sqrt(dot(n, n)) or 1
        for _ in p: worst = min(worst, dot(nrm[k], (n[0] / l, n[1] / l, n[2] / l))); k += 1
    ok = len(fbx_raw.find(objs, 'Model')) == 1 and not fbx_raw.find(objs, 'Texture') and usf == 1.0 and rot[:2] == [0, 0] and abs(abs(rot[2]) - 180) < 1e-3 and tr == [0, 0, 0] and sc == [1, 1, 1] and all(math.isfinite(c) for v in U for c in v) and tris == BR['exported'][f]['triangles'] and len(M['uvs']) == 2 and worst > 0.2
    check('A %s: one model at the ship origin, unit scale 1, Lcl Rotation 0,0,180, no texture, finite, two UV channels, normals with their faces' % f, ok, [usf, rot, tr, sc, tris, worst])
    GEO[f] = {'fbx': 'fbx/%s.fbx' % f, 'sha256': sha(path), 'triangles': tris, 'slots': M['materials'], 'boundsUECm': {'min': lo, 'max': hi}}
OLD = {'SM_C03_Interior': load(os.path.join(P0, 'fbx', 'SM_C03_Interior.fbx'), 'SM_C03_Interior'), **{f: load(os.path.join(P1, 'fbx', f + '.fbx'), f) for f in NEWF[:2]}}
whole = G1['wholeShipTriangles'] - G0['files']['SM_C03_Interior']['triangles'] - sum(G1['files'][f]['triangles'] for f in NEWF[:2]) + sum(g['triangles'] for g in GEO.values()); slots_same = all(sorted(MESH[f]['materials']) == sorted(OLD[f]['materials']) for f in NEWF)
check('A whole ship with this repair: %d triangles (was %d), limit 25000; the three files keep their slots, no new slot, no texture' % (whole, G1['wholeShipTriangles']), whole <= 25000 and slots_same, [whole, {f: MESH[f]['materials'] for f in NEWF}])
# ---------------- B. interior: only the under-deck liner inside the cut rectangles changed
Z = D['liner']['zBelowCm']; CUTS = [(c['x'][0], c['x'][1], c['y'][0], c['y'][1]) for c in D['liner']['cutRectsUECm'].values()]; e = 0.02
inR = lambda v: v[2] <= Z + e and any(c[0] - e <= v[0] <= c[1] + e and c[2] - e <= v[1] <= c[3] + e for c in CUTS); key = lambda v: (round(v[0], 1), round(v[1], 1), round(v[2], 1))
def to_surface(P, T):                                                         # largest distance from the points P to the triangle set T
    P = np.array(P, float); worst = 0.0
    for k in range(0, len(P), 200):
        p = P[k:k + 200, None, :]; d = KIT['pt_tri'](p, T[None])
        for i in range(3): d = np.minimum(d, KIT['seg_seg'](p, p, T[None, :, i], T[None, :, (i + 1) % 3]))
        worst = max(worst, float(d.min(1).max()))
    return worst
T0 = tri_of(OLD['SM_C03_Interior']['U'], OLD['SM_C03_Interior']['polygons']); T1 = tri_of(MESH['SM_C03_Interior']['U'], MESH['SM_C03_Interior']['polygons'])
d10 = to_surface([v for v in MESH['SM_C03_Interior']['U']], T0); d01 = to_surface([v for v in OLD['SM_C03_Interior']['U'] if not inR(v)], T1)
check('B interior: every new vertex lies on the staging-p0 surface (largest distance %.4f cm) and every staging-p0 vertex outside the cut volumes is still on the new surface (%.4f cm); the cut adds vertices, it moves none' % (d10, d01), d10 < 0.01 and d01 < 0.01, [d10, d01])
def areas(M):
    up = low_out = low_in = 0.0
    for p in M['polygons']:
        for i in range(1, len(p) - 1):
            tri = [M['U'][p[0]], M['U'][p[i]], M['U'][p[i + 1]]]; ar = lambda P: sum(float(np.linalg.norm(np.cross(np.subtract(P[j], P[0]), np.subtract(P[j + 1], P[0])))) for j in range(1, len(P) - 1)) / 2 if len(P) >= 3 else 0.0
            a_up = ar(clip_poly(tri, 2, Z, False)); low = clip_poly(tri, 2, Z, True); a_low = ar(low); a_in = 0.0
            for c in CUTS:
                q = low
                for axis, bound, less in ((0, c[0], False), (0, c[1], True), (1, c[2], False), (1, c[3], True)):
                    q = clip_poly(q, axis, bound, less) if len(q) >= 3 else []
                a_in += ar(q)
            up += a_up; low_in += a_in; low_out += a_low - a_in
    return up, low_out, low_in
a0 = areas(OLD['SM_C03_Interior']); a1 = areas(MESH['SM_C03_Interior'])
check('B interior: surface above Z %.0f unchanged (%.0f cm2) and under-deck surface outside the rectangles unchanged (%.0f cm2)' % (Z, a0[0], a0[1]), abs(a0[0] - a1[0]) < 2.0 and abs(a0[1] - a1[1]) < 2.0, [a0, a1])
check('B interior: nothing left below Z %.0f inside the three rectangles (%.0f cm2 of liner removed)' % (Z, a0[2]), a1[2] < 0.5 and a0[2] > 1000, [a0[2], a1[2]])
b0 = G0['files']['SM_C03_Interior']['boundsUECm']; b1 = GEO['SM_C03_Interior']['boundsUECm']; check('B interior: bounding box as in staging-p0', max(abs(b0[k][i] - b1[k][i]) for k in ('min', 'max') for i in range(3)) < 0.02, [b0, b1])
names0 = [p['name'] for p in L0['pieces'] if p['file'] == 'SM_C03_Interior']; names1 = [p['name'] for p in D['interiorPieces']]; same = all(p is not None and (p['name'] == 'inner_liner' or p == q) for p, q in zip(D['interiorPieces'], [p for p in L0['pieces'] if p['file'] == 'SM_C03_Interior']))
check('B interior: %d pieces as before, every piece but inner_liner identical to the staging-p0 definition' % len(names1), names0 == names1 and same)
main_aft = D['liner']['cutRectsUECm']['gear_main_right']['x'][0]; check('B liner cut rectangles are exactly the allowed scope of E454-01: nose X 300..500 Y -70..70, mains X -1426..-1160 Y 260..420 and mirror, Z <= -40', main_aft == -1426.0 and sorted(CUTS) == sorted([(300.0, 500.0, -70.0, 70.0), (-1426.0, -1160.0, 260.0, 420.0), (-1426.0, -1160.0, -420.0, -260.0)]) and Z == -40.0, CUTS)
# ---------------- C. nose doors: only the inner face of the relieved tiles moved, by 0.5 cm
moved_all = 0
for f in NEWF[:2]:
    A, B = OLD[f], MESH[f]; okc = len(A['U']) == len(B['U']) and A['polygons'] == B['polygons']; moved = []; other = 0.0
    for a, b in zip(A['U'], B['U']):
        d = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        if abs(d[2]) > 1e-4: moved.append((a, d))
        else: other = max(other, abs(d[0]), abs(d[1]))
    okm = all(abs(d[0]) < 1e-4 and abs(d[1]) < 1e-4 and abs(d[2] + D['noseDoors']['reliefCm']) < 1e-3 for _, d in moved); moved_all += len(moved)
    # outer face: for each (x, y) column the lowest vertex is the closed outer surface
    lowest = lambda M: {(round(v[0], 2), round(v[1], 2)): min(w[2] for w in M['U'] if abs(w[0] - v[0]) < 0.005 and abs(w[1] - v[1]) < 0.005) for v in M['U']}
    la, lb = lowest(A), lowest(B); outer = la.keys() == lb.keys() and max(abs(la[k] - lb[k]) for k in la) < 1e-4
    check('C %s: same vertices and polygons as candidate-p1; %d inner-face vertices moved by exactly -%.1f cm in Z, nothing else moved; closed outer surface identical' % (f, len(moved), D['noseDoors']['reliefCm']), okc and okm and other < 1e-4 and outer and len(moved) == 12, [okc, okm, other, outer, len(moved)])
check('C relief limited to %.1f cm, 2.5 cm of plate left, on %d tiles (the four named by E454-02 and their two neighbours 6_0 / 6_1, which were 0.014 cm from the pad and would miss the 0.2 cm target); hinge, axis and travel are the frozen mechanisms-p1.json entries' % (D['noseDoors']['reliefCm'], len(D['noseDoors']['tiles'])),
      D['noseDoors']['reliefCm'] <= 0.5 and set(D['noseDoors']['requested']) <= set(D['noseDoors']['tiles']) and len(D['noseDoors']['tiles']) == 6 and moved_all == 24, D['noseDoors'])
# ---------------- D. the whole retraction with the FBX triangles
def ftris(M, both=False): return tri_of(M['U'], M['polygons'], both=both)
INT = ftris(MESH['SM_C03_Interior']); STEPS = D['method']['steps']; FB = {}
for gid, g in MECH.items():
    c = D['liner']['cutRectsUECm'][gid]; st = INT[(INT[..., 0].max(1) > c['x'][0] - 80) & (INT[..., 0].min(1) < c['x'][1] + 80) & (INT[..., 1].max(1) > c['y'][0] - 80) & (INT[..., 1].min(1) < c['y'][1] + 80) & (INT[..., 2].min(1) < 0)]
    parts = {f: ftris(MESH[f] if f in MESH else load(os.path.join(P1, 'fbx', f + '.fbx'), f), both='Door' in f) for f in g['parts']}; R = {k: {'hits': 0, 'min': NEAR} for k in ('interiorVsLeg', 'interiorVsDoor', 'legVsDoor')}
    for i in range(STEPS + 1):
        t = i / STEPS; T = {f: xform(ship(g, f, t), parts[f]) for f in parts}
        def note(kind, a, b_, r):
            R[kind]['hits'] += r[0]
            if r[1] < R[kind]['min']: R[kind]['min'] = r[1]; R[kind]['at'] = {'t': round(t, 4), 'a': a, 'b': b_}
        for f in parts:
            note('interiorVsDoor' if 'Door' in f else 'interiorVsLeg', f, 'SM_C03_Interior', pairs(T[f], st))
            if 'Door' not in f:
                for d in parts:
                    if 'Door' in d: note('legVsDoor', f, d, pairs(T[f], T[d]))
    for r in R.values(): r['min'] = round(r['min'], 3)
    FB[gid] = R; print('FBX SWEEP', gid, json.dumps(R))
for gid, R in FB.items():
    check('D %s, %d positions, FBX triangles: no leg part and no door touches SM_C03_Interior (closest: legs %.2f cm, doors %.2f cm)' % (gid, STEPS + 1, R['interiorVsLeg']['min'], R['interiorVsDoor']['min']), R['interiorVsLeg']['hits'] == 0 and R['interiorVsDoor']['hits'] == 0 and min(R['interiorVsLeg']['min'], R['interiorVsDoor']['min']) >= 0.2, R)
    check('D %s, %d positions, FBX triangles: no leg part touches a door; smallest gap %.3f cm (target for the nose doors 0.2)' % (gid, STEPS + 1, R['legVsDoor']['min']), R['legVsDoor']['hits'] == 0 and R['legVsDoor']['min'] >= 0.2, R['legVsDoor'])
    if gid != 'gear_nose' and R['legVsDoor']['min'] < 1.0: notes.append('%s: stowed pad to the closed door inner face is %.2f cm with real triangles (candidate-p1 said 1.3 cm from sample points); no overlap, not changed in this repair' % (gid, R['legVsDoor']['min']))
bef = D['before']; check('D the same method reproduces the Vessel454 findings on the frozen files: liner against all three legs, nose pad against tiles 4_0 / 5_0 / 4_1 / 5_1 from t %.3f' % min(r['tFrom'] for r in bef['gear_nose']['intersections'] if r['kind'] == 'legVsDoor'),
                    all(bef[g]['summary']['linerVsLeg']['hits'] > 0 for g in bef) and {r['b'] for r in bef['gear_nose']['intersections'] if r['kind'] == 'legVsDoor'} == set(D['noseDoors']['requested']) and bef['gear_main_right']['summary']['legVsDoor']['hits'] == 0)
ext = bef['gear_main_right']['legExtentAboveZm200']['min'][0]; notes.append('main legs: the rearmost point of any leg part over the whole retraction is X %.1f in my sweep, inside the concept bay (-1400); the liner cut goes to X %.0f as the contract allows' % (ext, main_aft))
# ---------------- E. loading pose sequence, from the frozen matrices only
LIFT = next(m for m in M0 if m['id'] == 'cargo_lift'); DOOR = next(m for m in M0 if m['id'] == 'cargo_door_aft'); RP = MP['liftRamps']['ramps']; HATCH = next(h for h in L0['layout']['hatches'] if h['id'] == 'cargo_door_aft'); PT = LIFT['partTransforms']
assert LIFT['partTransforms']['SM_C03_CargoLift_Carriage']['midAt'] == 0.5 and np.allclose(PT['SM_C03_CargoLift_Carriage']['tMid'], PT['SM_C03_CargoLift_Carriage']['t1']) and not np.allclose(PT['SM_C03_CargoLift_Platform']['tMid'], PT['SM_C03_CargoLift_Platform']['t1'])
RV = {n: np.array(load(os.path.join(P1, 'fbx', r['file'] + '.fbx'), r['file'])['U']) for n, r in RP.items()}; liftkey = {0.0: 't0', 0.5: 'tMid', 1.0: 't1'}
def ramp_bounds(n, lift_t, ramp_t): M = np.array(PT[RP[n]['parent']][liftkey[lift_t]]) @ np.array(RP[n]['localToParent']['%.2f' % ramp_t]); Q = RV[n] @ M[:3, :3].T + M[:3, 3]; return [[round(float(c), 1) for c in Q.min(0)], [round(float(c), 1) for c in Q.max(0)]]
up_f, up_a, dn_f, dn_a = ramp_bounds('lift_ramp_fore', 0.0, 0.0), ramp_bounds('lift_ramp_aft', 0.0, 0.0), ramp_bounds('lift_ramp_fore', 0.0, 1.0), ramp_bounds('lift_ramp_aft', 0.0, 1.0); hx = [round(HATCH['x'][0], 1), round(HATCH['x'][1], 1)]
m_up = round(min(up_a[0][0] - hx[0], hx[1] - up_f[1][0]), 1); over = round(max(hx[0] - dn_a[0][0], dn_f[1][0] - hx[1]), 1); gd0 = ramp_bounds('lift_ramp_ground', 0.0, 1.0); gu0 = ramp_bounds('lift_ramp_ground', 0.0, 0.0); dclosed = DOOR['bounds']['SM_C03_CargoDoor_Aft']['closedOrRestBounds']
check('E deck flaps upright pass the aft hatch (X %s) with %.1f cm each side; down they are %.1f cm wider than the hatch on each side, so they must be upright before the carriage slides' % (hx, m_up, over), m_up > 5 and over > 5, [up_f, up_a, dn_f, dn_a])
check('E ground flap: upright it clears the closed aft door by %.1f cm; down at deck level it would reach Y %.1f, into the closed door (inner face Y %.1f), so it is lowered only with the platform on the ground' % (dclosed['max'][1] * -1 + gu0[0][1], gd0[0][1], dclosed['max'][1]), gu0[0][1] - dclosed['max'][1] > 2 and gd0[0][1] < dclosed['max'][1], [gu0, gd0, dclosed])
ROWS = [('1', '航行收纳', 't0', 0.0, 0.0, 0.0, '全部收起；坡边竖立在平台和滑架边缘'),
        ('2', '甲板上车', 't0 或 t1', 0.0, 1.0, 0.0, '放下前、后甲板坡边（可只放一块）；搬运车沿通道上平台'),
        ('3', '收甲板坡边、开后货门', 't1', 0.0, 0.0, 0.0, '两块甲板坡边必须先竖起，后货门必须先全开，之后滑架才能动'),
        ('4', '滑架外移到位', 't1', 0.5, 0.0, 0.0, '滑架带平台和三块坡边一起外移 260'),
        ('5', '平台下降落地', 't1', 1.0, 0.0, 0.0, '只有平台和落地坡边下降 230；滑架和两块甲板坡边留在甲板高度'),
        ('6', '地面下车', 't1', 1.0, 0.0, 1.0, '平台落地后放下落地坡边；搬运车向外侧驶下')]
SEQ = {'schema': 'c03-loading-poses-p1r1/1', 'units': 'UE cm', 'what': 'pose order for engineering to bind the loading timing; composed only from frozen matrices, no durations, no new geometry, no gameplay rule',
       'carries': {'SM_C03_CargoLift_Carriage': ['SM_C03_CargoLift_Platform (while sliding, lift t 0 to 0.5; the platform leaves the carriage when it lowers)', 'SM_C03_CargoLift_RampFore', 'SM_C03_CargoLift_RampAft'], 'SM_C03_CargoLift_Platform': ['SM_C03_CargoLift_RampGround']},
       'compose': 'shipSpace(ramp) = partTransforms[parent][lift key] x localToParent[ramp key]', 'matrixSources': {'cargo_door_aft, cargo_lift (carriage, platform)': {'file': 'staging-p0/data/mechanisms.json', 'sha256': sha(os.path.join(P0, 'data', 'mechanisms.json')), 'keys': 'partTransforms t0 / tMid (lift 0.5) / t1'}, 'ramps': {'file': 'candidate-p1-mechanisms/data/mechanisms-p1.json', 'sha256': sha(os.path.join(P1, 'data', 'mechanisms-p1.json')), 'keys': 'liftRamps.ramps[*].localToParent 0.00 / 1.00'}},
       'poses': [{'step': s, 'name': nm, 'cargoDoorAft': dr, 'liftT': lt, 'carriageKey': 't0' if lt == 0 else 'tMid', 'platformKey': liftkey[lt], 'rampFore': rd, 'rampAft': rd, 'rampGround': rg, 'note': note,
                  'boundsUECm': {'rampFore': ramp_bounds('lift_ramp_fore', lt, rd), 'rampAft': ramp_bounds('lift_ramp_aft', lt, rd), 'rampGround': ramp_bounds('lift_ramp_ground', lt, rg)}} for s, nm, dr, lt, rd, rg, note in ROWS],
       'mustStowFirst': [{'what': 'RampFore and RampAft upright (0.00)', 'before': 'the carriage slides (lift t leaves 0)', 'why': 'down they span X %s to %s, the hatch is X %s to %s (%.1f cm too wide on each side) and they rest on the deck' % (dn_a[0][0], dn_f[1][0], hx[0], hx[1], over)},
                         {'what': 'cargo_door_aft fully open (t1)', 'before': 'the carriage slides', 'why': 'staging-p0 requirement of cargo_lift'},
                         {'what': 'RampGround upright (0.00)', 'before': 'the platform leaves the ground, and at every lift t below 1', 'why': 'it is the ground transition only; down at deck level it would reach Y %.1f, into the closed door at Y %.1f' % (gd0[0][1], dclosed['max'][1])},
                         {'what': 'RampFore / RampAft down (1.00) only at lift t = 0', 'before': '-', 'why': 'outside the hull there is no deck under them'}],
       'return': 'the same poses in reverse: 6 -> 5 (ground flap up first) -> 4 -> 3 -> 2 or 1; the aft door closes only with lift t = 0',
       'forEngineering': 'the rover boards along X over a deck flap and leaves along -Y over the ground flap, so it turns a quarter on the 220 x 200 platform (or the platform timing lets it leave sideways); this follows from the frozen geometry and is not a new rule'}
# ---------------- data files
reused = [r for r in R1['reusedByPath'] if not r['path'].endswith('/SM_C03_Interior.fbx')] + [{'path': 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p1-mechanisms/fbx/%s.fbx' % f, 'sha256': g['sha256'], 'triangles': g['triangles']} for f, g in sorted(G1['files'].items()) if f not in NEWF]
for r in reused: assert sha(os.path.join(ROOT, r['path'].replace('/', os.sep))) == r['sha256'], r['path']
check('reuse list: %d unchanged files by path and SHA (%d from staging-p0, %d from candidate-p1), 3 replaced here; triangles add up to the whole ship' % (len(reused), sum('staging-p0' in r['path'] for r in reused), sum('candidate-p1' in r['path'] for r in reused)), sum(r.get('triangles', 0) for r in reused) + sum(g['triangles'] for g in GEO.values()) == whole and len(reused) + 3 == len(R1['reusedByPath']) + len(G1['files']), [len(reused), whole, sum(r.get('triangles', 0) for r in reused)])
jd({'schema': 'c03-reuse-p1r1/1', 'previous': D['previous'], 'replacedHere': [{'file': f, 'replaces': ('staging-p0' if f == 'SM_C03_Interior' else 'candidate-p1-mechanisms') + '/fbx/%s.fbx' % f, 'oldSha256': G0['files'][f]['sha256'] if f == 'SM_C03_Interior' else G1['files'][f]['sha256'], 'newSha256': GEO[f]['sha256']} for f in NEWF], 'reusedByPath': reused,
    'interfaceDataUnchanged': [{'path': 'candidate-p1-mechanisms/data/mechanisms-p1.json', 'sha256': sha(os.path.join(P1, 'data', 'mechanisms-p1.json'))}, {'path': 'candidate-p1-mechanisms/data/collision-proposal-p1.json', 'sha256': sha(os.path.join(P1, 'data', 'collision-proposal-p1.json')), 'note': 'the nose door boxes are 0.5 cm thicker than the six relieved tiles on the inside; conservative, left as is'}, {'path': 'staging-p0/data/mechanisms.json', 'sha256': sha(os.path.join(P0, 'data', 'mechanisms.json'))}]}, os.path.join(W, 'data', 'reuse.json'))
jd(SEQ, os.path.join(W, 'data', 'transfer-sequence.json'))
jd({'schema': 'c03-clearance-p1r1/1', 'units': 'UE cm', 'method': D['method'], 'evidenceRead': D['evidenceRead'], 'liner': D['liner'], 'noseDoors': D['noseDoors'], 'before': {g: {k: v for k, v in r.items()} for g, r in D['before'].items()}, 'after': D['after'], 'afterFromFbx': FB, 'nearLimitCm': NEAR, 'reading': 'min equal to the near limit means nothing came closer than that'}, os.path.join(W, 'reports', 'clearance-p1r1.json'))
jd({'files': GEO, 'wholeShipTriangles': whole, 'wholeShipTrianglesBefore': G1['wholeShipTriangles'], 'triangleLimit': 25000}, os.path.join(W, 'reports', 'geometry-p1r1.json'))
jd({'passed': sum(res.values()), 'total': len(res), 'checks': res, 'errors': errors, 'notes': notes}, os.path.join(W, 'reports', 'check-p1r1.json'))
print('M2_CHECK %d/%d | whole ship tris %d | notes %d' % (sum(res.values()), len(res), whole, len(notes)))
for e_ in errors: print('  ', e_)
for n in notes: print('   note:', n)
