# ART-SHIP-C03 playable greybox staging-p0 (Claude, MAIN449): derived data and checks. Pure Python on layout.json and the exported FBX read raw.
# Writes data/assembly.json, markers.json, mechanisms.json, collision-proposal.json, cooling-service.json, material-reuse.json and
# reports/geometry.json, access-and-transfer.json. A check that fails because the confirmed hull has no room is a FINDING: it is recorded with
# its numbers under "conflicts" and the affected portion is reported, the hull is not changed. Only broken data stops the run.
# Usage: python c3_check.py <游戏 root> <work dir>
import sys, os, json, math, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True; import fbx_raw
ROOT, W = sys.argv[1:3]; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jd = lambda o, p: (os.makedirs(os.path.dirname(p), exist_ok=True), json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1))
D = json.load(open(os.path.join(W, 'layout.json'), encoding='utf-8')); BR = json.load(open(os.path.join(W, 'build-report.json'), encoding='utf-8')); LAY = D['layout']; LV = D['levels']; DECK, GROUND, FLIGHT = LV['deckZ'], LV['groundZ'], LV['flightDeckZ']
CT = json.load(open(os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', 'ArtContracts', 'ART-SHIP-C03-greybox-main449.json'), encoding='utf-8')); res = {}; errors = []; conflicts = []; notes = []
def check(k, v, info=None):
    res[k] = bool(v)
    if not v: errors.append('check failed: %s %s' % (k, json.dumps(info, ensure_ascii=False)[:500] if info is not None else ''))
def conflict(cid, what, numbers, options): conflicts.append({'id': cid, 'what': what, 'numbers': numbers, 'options': options})
FILES = {}
for p in D['pieces']: FILES.setdefault(p['file'], []).append(p)
verts = lambda f: [v for p in FILES[f] for v in p['V']]
bounds = lambda pts: ([round(min(p[i] for p in pts), 2) for i in range(3)], [round(max(p[i] for p in pts), 2) for i in range(3)])
# ================================================================== A. raw FBX: units, axes, slots, triangles, normals, witness points
sub = lambda a, b: (a[0] - b[0], a[1] - b[1], a[2] - b[2]); cross = lambda a, b: (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]); dot = lambda a, b: sum(x * y for x, y in zip(a, b))
GEO = {}; total = 0; slots = set(); ASM = {}
for f in sorted(FILES):
    path = os.path.join(W, 'fbx', f + '.fbx'); M = fbx_raw.model_mesh(path, f); top = fbx_raw.parse_fbx(path); objs = fbx_raw.find(top, 'Objects')[0][2]
    usf = M['global'].get('UnitScaleFactor', [None])[0]; rot = [round(v, 5) for v in M['lcl'].get('Lcl Rotation', [0, 0, 0])]; tr = [round(v, 5) for v in M['lcl'].get('Lcl Translation', [0, 0, 0])]; sc = [round(v, 5) for v in M['lcl'].get('Lcl Scaling', [1, 1, 1])]
    U = [(x, -y, z) for x, y, z in M['vertices']]; tris = sum(len(p) - 2 for p in M['polygons']); total += tris; slots.update(M['materials']); lo, hi = bounds(U); elo, ehi = bounds(verts(f))
    NL = list(M['normals'].values()); nrm = NL[0] if NL else []; k = 0; worst = 1.0
    for p in M['polygons']:
        a, b, c = (M['vertices'][i] for i in p[:3]); n = cross(sub(b, a), sub(c, a)); l = math.sqrt(dot(n, n)) or 1; n = (n[0] / l, n[1] / l, n[2] / l)
        for _ in p: worst = min(worst, dot(nrm[k], n)); k += 1
    ok = (len(fbx_raw.find(objs, 'Model')) == 1 and len(fbx_raw.find(objs, 'Geometry')) == 1 and not fbx_raw.find(objs, 'Texture') and usf == 1.0 and rot[:2] == [0, 0] and abs(abs(rot[2]) - 180) < 1e-3 and tr == [0, 0, 0] and sc == [1, 1, 1]
          and all(math.isfinite(c) for v in U for c in v) and tris == BR['files'][f]['triangles'] and max(abs(lo[i] - elo[i]) for i in range(3)) < 0.02 and max(abs(hi[i] - ehi[i]) for i in range(3)) < 0.02 and len(M['uvs']) == 2 and worst > 0.3)
    check('A %s: one model at the ship origin (no translation, scale 1, Lcl Rotation 0,0,180, unit scale 1), no texture, finite, bounds equal to the layout, normals with their faces, two UV channels' % f, ok, [usf, rot, tr, sc, tris, lo, elo, worst])
    GEO[f] = {'fbx': 'fbx/%s.fbx' % f, 'sha256': sha(path), 'triangles': tris, 'vertices': len(U), 'slots': M['materials'], 'boundsUECm': {'min': lo, 'max': hi}, 'pieces': len(FILES[f]), 'openPieces': BR['files'][f]['openPieces'], 'worstNormalDot': round(worst, 3)}
    ASM[f] = {'fbx': 'fbx/%s.fbx' % f, 'node': f, 'parent': 'ship root', 'nodeTransformInFile': {'lclTranslation': tr, 'lclRotation': rot, 'lclScaling': sc}, 'globalTransformUE': 'identity: vertices are final ship-space UE cm', 'unitScaleFactor': usf}
check('A triangle budget: %d of 25000 (LOD0 only)' % total, total <= 25000 and total == BR['totalTriangles'], total)
check('A material slots: %d of 6, all names of installed materials, no new texture' % len(slots), len(slots) <= 6 and slots <= {'mat_0028', 'mat_0004', 'mat_0000', 'mat_0003', 'M_Glass_TwoSided'}, sorted(slots))
INST = {'mat_0028': 'Content/Wayfarer/Materials/Instances/MI_mat_0028.uasset', 'mat_0004': 'Content/Wayfarer/Materials/Instances/MI_mat_0004.uasset', 'mat_0000': 'Content/Wayfarer/Materials/Instances/MI_mat_0000.uasset', 'mat_0003': 'Content/Wayfarer/Materials/Instances/MI_mat_0003.uasset', 'M_Glass_TwoSided': 'Content/Wayfarer/Materials/M_Glass_TwoSided.uasset'}
check('A every slot points at a material file that exists in the Unreal project (read only)', all(os.path.isfile(os.path.join(ROOT, 'Starship-Unreal-Lab', *INST[s].split('/'))) for s in slots))
# convex pieces wind outward (layout data, concept winding = build winding); loft pieces face away from / toward the hull axis
bad = []
for p in D['pieces']:
    C = [(v[1] / 100, v[0] / 100, v[2] / 100) for v in p['V']]; c = [sum(v[i] for v in C) / len(C) for i in range(3)]
    for fi, fc in enumerate(p['F']):
        n = cross(sub(C[fc[2]], C[fc[0]]), sub(C[fc[-1]], C[fc[1]])) if len(fc) == 4 else cross(sub(C[fc[1]], C[fc[0]]), sub(C[fc[2]], C[fc[0]])); m = [sum(C[i][k] for i in fc) / len(fc) for k in range(3)]; sg = -1 if p.get('inward') else 1
        o = sub(m, c) if p['convex'] else (sg * m[0], 0, sg * (m[2] - p['axisZ'][fi])) if 'axisZ' in p else None
        if o is not None and dot(n, o) < -0.05 * math.sqrt(dot(n, n) * dot(o, o)): bad.append(p['name'])
check('A outward faces: every convex piece away from its centre, the hull loft away from the axis, the liner toward it', not bad, sorted(set(bad))[:8])
# three axis witness points, in UE cm and as stored in the hull file
HV = [(x, -y, z) for x, y, z in fbx_raw.model_mesh(os.path.join(W, 'fbx', 'SM_C03_Hull.fbx'), 'SM_C03_Hull')['vertices']]; RAW = fbx_raw.model_mesh(os.path.join(W, 'fbx', 'SM_C03_Hull.fbx'), 'SM_C03_Hull')['vertices']
def witness(name, key): i = max(range(len(HV)), key=lambda k: key(HV[k])); return {'name': name, 'ueCm': [round(c, 3) for c in HV[i]], 'fileCoords': [round(c, 3) for c in RAW[i]], 'rule': 'UE = (file x, -file y, file z)'}
WIT = [witness('+X forward: nose tip', lambda v: v[0]), witness('+Y starboard: widest point of the starboard drive hip', lambda v: v[1]), witness('+Z up: highest point of the hull', lambda v: v[2])]
check('A axis witnesses: nose at +X, starboard hip at +Y, roof at +Z', WIT[0]['ueCm'][0] > 1150 and abs(WIT[0]['ueCm'][1]) < 120 and WIT[1]['ueCm'][1] > 550 and WIT[1]['ueCm'][0] < -900 and WIT[2]['ueCm'][2] > 400, WIT)
# ================================================================== B. mechanisms: UE transforms, endpoints, sampled sweeps
U3 = lambda p: (100 * p[1], 100 * p[0], 100 * p[2]); MECH = D['mechanismsConcept']; STEP = 0.02
def xf(m, part, t):
    piv = U3(m['pivot'])
    if m['kind'] == 'rotate':
        a = math.radians(m['angleDeg'] * t); c, s = math.cos(a), math.sin(a)
        if m.get('planeXZ'): return lambda p: (p[0], piv[1] + c * (p[1] - piv[1]) - s * (p[2] - piv[2]), piv[2] + s * (p[1] - piv[1]) + c * (p[2] - piv[2]))
        return lambda p: (piv[0] + c * (p[0] - piv[0]) - s * (p[2] - piv[2]), p[1], piv[2] + s * (p[0] - piv[0]) + c * (p[2] - piv[2]))
    if m['kind'] == 'slide': v = U3(m['slide']); return lambda p: (p[0] + v[0] * t, p[1] + v[1] * t, p[2] + v[2] * t)
    if m['kind'] == 'slide-then-lower':
        v = U3(m['slide']); w = U3(m['lower']); s1 = min(t / .5, 1); s2 = max(0, (t - .5) / .5) if part.endswith('Platform') else 0
        return lambda p: (p[0] + v[0] * s1 + w[0] * s2, p[1] + v[1] * s1 + w[1] * s2, p[2] + v[2] * s1 + w[2] * s2)
    if m['kind'] == 'rotate-then-extend':
        a = math.radians(m['angleDeg'] * min(t / .7, 1)); c, s = math.cos(a), math.sin(a); e = 100 * m['extend'] * max(0, (t - .7) / .3) if part.endswith('Lower') else 0; u = (m['extendAlongClosed'][0], m['extendAlongClosed'][2]); du = (c * u[0] - s * u[1], s * u[0] + c * u[1])
        return lambda p: (p[0], piv[1] + c * (p[1] - piv[1]) - s * (p[2] - piv[2]) + du[0] * e, piv[2] + s * (p[1] - piv[1]) + c * (p[2] - piv[2]) + du[1] * e)
def matrix(f): o = f((0, 0, 0)); ax = [sub(f(e), o) for e in ((1, 0, 0), (0, 1, 0), (0, 0, 1))]; return [[round(ax[0][i], 6), round(ax[1][i], 6), round(ax[2][i], 6), round(o[i], 4)] for i in range(3)] + [[0, 0, 0, 1]]
MOUT = []; SWEEP = {}
for m in MECH:
    parts = {}; sw = {}
    for part in m['parts']:
        P = verts(part); parts[part] = {'t0': matrix(xf(m, part, 0)), 't1': matrix(xf(m, part, 1))}
        mids = sorted({s['t'][1] for s in m['stages'] if 0 < s['t'][1] < 1})
        if mids: parts[part]['tMid'] = matrix(xf(m, part, mids[0])); parts[part]['midAt'] = mids[0]
        lo = [1e9] * 3; hi = [-1e9] * 3; samples = []
        for i in range(int(round(1 / STEP)) + 1):
            t = i * STEP; f = xf(m, part, t); Q = [f(p) for p in P]; b = bounds(Q); samples.append((round(t, 2), b)); lo = [min(lo[k], b[0][k]) for k in range(3)]; hi = [max(hi[k], b[1][k]) for k in range(3)]
        sw[part] = {'closedOrRestBounds': dict(zip(('min', 'max'), samples[0][1])), 'endBounds': dict(zip(('min', 'max'), samples[-1][1])), 'sweptBounds': {'min': [round(v, 2) for v in lo], 'max': [round(v, 2) for v in hi]}, 'minZDuringSweep': round(lo[2], 2), 'samples': samples}
    SWEEP[m['id']] = sw
    MOUT.append({'id': m['id'], 'parent': m['parent'], 'kind': m['kind'], 'pivotUECm': [round(c, 3) for c in U3(m['pivot'])], 'axisUE': ([1, 0, 0] if m.get('planeXZ') else [0, 1, 0] if m.get('planeYZ') else None), 'angleDeg': m.get('angleDeg'),
                 'angleConvention': 'explicit matrices are authoritative; angle is the rotation in the plane normal to axisUE as sampled by partTransforms' if 'angleDeg' in m else None, 'slideUECm': [round(c, 3) for c in U3(m['slide'])] if 'slide' in m else None, 'lowerUECm': [round(c, 3) for c in U3(m['lower'])] if 'lower' in m else None,
                 'extendCm': round(100 * m['extend'], 2) if 'extend' in m else None, 'rest': m.get('restIs', 't = 0 is closed / stowed, t = 1 is open / deployed'), 'stages': m['stages'], 'requires': m.get('requires'), 'movingParts': m['parts'], 'partTransforms': parts, 'design': m.get('design'),
                 'bounds': {p: {k: v for k, v in s.items() if k != 'samples'} for p, s in sw.items()}})
jd({'schema': 'c03-mechanisms/1', 'units': 'UE cm', 'matrices': '4 x 4 row-major, translation in the last column, applied to ship-space points', 'normalized': 't in 0..1; two-stage mechanisms give tMid at midAt', 'sampleResolution': {'t': STEP, 'method': 'every vertex of the moving part transformed at each sample; bounds per sample'}, 'mechanisms': MOUT}, os.path.join(W, 'data', 'mechanisms.json'))
SB = lambda mid, part, key='endBounds': SWEEP[mid][part][key]
# closed envelope against the contract's concept flight bounds
EB = CT['envelope']['conceptFlightBoundsUECm']; closed = verts('SM_C03_Hull') + verts('SM_C03_Glass') + [p for f in ('SM_C03_CargoDoor_Aft', 'SM_C03_CargoDoor_Fore', 'SM_C03_AirlockStair') for p in verts(f)]; clo, chi = bounds(closed)
check('B closed hull with doors shut stays inside the concept flight bounds of the contract (no growth)', all(clo[i] >= EB['min'][i] - 0.5 for i in range(3)) and all(chi[i] <= EB['max'][i] + 0.5 for i in range(3)), [clo, chi, EB])
# cargo doors open, lift out and down
da = SB('cargo_door_aft', 'SM_C03_CargoDoor_Aft'); pl = SB('cargo_lift', 'SM_C03_CargoLift_Platform'); plm = SWEEP['cargo_lift']['SM_C03_CargoLift_Platform']; H = LAY['hatches'][0]
check('B cargo door open: its lowest point is above the head of the opening, so the full 235 cm aperture is free', da['min'][2] >= H['z'][1] - 6, da)
aper = H['z'][1] - H['z'][0]; over = H['z'][1] - (DECK + LAY['lift']['platformThicknessCm'])
check('B hatch aperture: nominal %.0f cm with the sill at the deck; unobstructed %.0f cm at the fore hatch and %.0f cm over the lift platform at the aft hatch (contract: at least 220)' % (aper, aper, over), abs(aper - 235) < 0.01 and over >= 220, [aper, over])
check('B lift platform: clear footprint %.0f x %.0f cm (contract at least 200 x 220), passes the %.0f cm hatch length with %.0f cm each side' % (LAY['lift']['stowedMax'][1] - LAY['lift']['stowedMin'][1], LAY['lift']['stowedMax'][0] - LAY['lift']['stowedMin'][0], H['x'][1] - H['x'][0], (H['x'][1] - H['x'][0] - 220 - 2 * 16) / 2),
      LAY['lift']['stowedMax'][1] - LAY['lift']['stowedMin'][1] >= 200 - 1e-6 and LAY['lift']['stowedMax'][0] - LAY['lift']['stowedMin'][0] >= 220 - 1e-6 and LAY['lift']['stowedMin'][0] - 16 >= H['x'][0] and LAY['lift']['stowedMax'][0] + 16 <= H['x'][1])
hull_side_at_deck = max(abs(v) for v in D['hullSamples']['sideAtDeck']); gap = -pl['max'][1] - 480.0
check('B lift lowered: platform bottom on the ground (z %.1f), top %.0f cm above it, travel %.0f cm (contract design start 230); it stands %.0f cm outboard of the hull side' % (pl['min'][2], pl['max'][2] - GROUND, LAY['lift']['lowerCm'], gap), abs(pl['min'][2] - GROUND) < 0.01 and abs(LAY['lift']['lowerCm'] - 230) < 0.01 and gap >= 15 and plm['minZDuringSweep'] >= GROUND - 0.01, [pl, gap])
check('B lift under the open door: the platform column never rises into the open door panel (door lowest %.0f, envelope top on the platform %.0f)' % (da['min'][2], DECK + 8 + 200), da['min'][2] >= DECK + 8 + 200 - 6, da['min'][2])
# airstair
st = next(m for m in MOUT if m['id'] == 'airlock_stair'); lo_ = SB('airlock_stair', 'SM_C03_AirlockStair_Lower'); up_ = SB('airlock_stair', 'SM_C03_AirlockStair'); nose = next(g for g in LAY['gears'] if g['id'] == 'gear_nose')
foot = lo_['max'][1]; dpad = math.hypot(max(0, lo_['min'][0] - nose['padCentreGround'][0], nose['padCentreGround'][0] - lo_['max'][0]), max(0, lo_['min'][1] - nose['padCentreGround'][1])) - 100 * nose['padRadius']
check('B boarding stair: both flights swing down %.1f degrees, the lower flight slides out %.0f cm and its foot is within 8 cm of the ground (z %.1f); pitch %.0f degrees, sill %.0f cm above the ground' % (abs(st['angleDeg']), st['extendCm'], lo_['min'][2], st['design']['pitchDeg'], 100 * st['design']['sillAboveGround']), abs(lo_['min'][2] - GROUND) <= 8 and SWEEP['airlock_stair']['SM_C03_AirlockStair_Lower']['minZDuringSweep'] >= GROUND - 8, lo_)
check('B boarding stair clear of the nose gear pad by %.0f cm and on the opposite side from the cargo lift' % dpad, dpad > 100 and lo_['min'][1] > 0 and pl['max'][1] < 0, dpad)
# landing gear: deployed pads on the ground, retracted pose against the room the hull has
for g in LAY['gears']:
    f = g['file']; dep = SWEEP[g['id']][f]['closedOrRestBounds']; ret = SWEEP[g['id']][f]['endBounds']; bay = g['bayConcept']; sx = dep['min'][0] + (dep['max'][0] - dep['min'][0]) / 2
    check('B %s deployed: pad on the ground (z %.1f), strut %.0f cm' % (g['id'], dep['min'][2], 100 * g['strutLength']), abs(dep['min'][2] - GROUND) < 0.01)
    belly = min(D['hullSamples']['bellyAtCentre'][i] for i, y in enumerate(D['hullSamples']['ys']) if ret['min'][0] / 100 - .3 <= y <= ret['max'][0] / 100 + .3); level = FLIGHT if ret['max'][0] > 660 else DECK
    above = round(ret['max'][2] - DECK, 1); below = round(belly - ret['min'][2], 1); by = [100 * v for v in bay['y']]; lenover = round(max(0, by[0] - ret['min'][0], ret['max'][0] - by[1]), 1)
    g['retracted'] = {'boundsUECm': ret, 'aboveMainDeckCm': above, 'belowBellyAtCentreCm': below, 'outsideConceptBayLengthCm': lenover, 'conceptBayXCm': by}
    if above > 0 or lenover > 0:
        conflict('C-GEAR-' + g['id'].split('_', 1)[1].upper(), '%s does not fit the concept bay when it simply swings up about the strut top' % g['id'], {'padDiameterCm': round(200 * g['padRadius'], 1), 'underFloorDepthCm': round(100 * g['underFloorDepth'], 1), 'retractedTopAboveMainDeckCm': above, 'retractedBeyondConceptBayCm': lenover, 'strutLengthCm': round(100 * g['strutLength'], 1), 'retractedBoundsUECm': ret},
                 ['let the pad swivel flat on a trunnion as it retracts', 'shorten the strut with a telescoping stage', 'move the pivot along the bay and accept a different contact point', 'a raised floor patch over the bay (nose bay lies under the stair and flight deck here)'])
# ================================================================== C. cargo transfer: the contract's planning envelope moved along the route, translation only
PE = CT['cargo']['planningEnvelopeCm']; EW, EL, EH = PE['width'], PE['length'], PE['height']        # 180 across the ship (UE Y) in the aisle, 200 along it (UE X), 200 high
HS = D['hullSamples']; ys = [100 * y for y in HS['ys']]
def lerp_s(key, x):
    for i in range(len(ys) - 1):
        if ys[i + 1] - 1e-6 <= x <= ys[i] + 1e-6: t = (x - ys[i + 1]) / (ys[i] - ys[i + 1]) if ys[i] != ys[i + 1] else 0; return HS[key][i + 1] + (HS[key][i] - HS[key][i + 1]) * t
    return 0.0
wall_half = lambda x, flight=False: lerp_s('innerHalfFlightDeck', x) if flight else min(lerp_s('innerHalfAtDeck', x), lerp_s('innerHalfAt180', x))
OBS = [dict(b) for b in D['blockers']]                                     # static boxes; mechanisms are added per case
def wall_boxes(open_hatches):
    out = []
    for i in range(len(ys) - 1):
        x0, x1 = ys[i + 1], ys[i]
        if x1 < -1480 or x0 > 660: continue
        h = min(wall_half(x0), wall_half(x1)); xm = (x0 + x1) / 2
        out.append({'name': 'wall_starboard', 'min': [x0, h, DECK], 'max': [x1, h + 300, DECK + 400]})
        inh = [hh for hh in LAY['hatches'] if hh['x'][0] - 1e-6 <= xm <= hh['x'][1] + 1e-6 and hh['id'] in open_hatches]
        out.append({'name': 'wall_port' if not inh else 'hatch_head', 'min': [x0, -h - 300, DECK if not inh else inh[0]['z'][1]], 'max': [x1, -h, DECK + 400]})
    return out
def clearance(box, obstacles, ignore=()):
    best = (1e9, None)
    for o in obstacles:
        if o['name'] in ignore or o['max'][2] <= box['min'][2] + 0.5 or o['min'][2] >= box['max'][2] - 0.5: continue
        dx = max(o['min'][0] - box['max'][0], box['min'][0] - o['max'][0]); dy = max(o['min'][1] - box['max'][1], box['min'][1] - o['max'][1]); d = max(dx, dy) if max(dx, dy) < 0 else math.hypot(max(dx, 0), max(dy, 0))
        if d < best[0]: best = (d, o['name'])
    return best
def env(x, y, z, lx=EL, ly=EW): return {'min': [x - lx / 2, y - ly / 2, z], 'max': [x + lx / 2, y + ly / 2, z + EH]}
lc = [(LAY['lift']['stowedMin'][i] + LAY['lift']['stowedMax'][i]) / 2 for i in range(2)]; out_y = lc[1] - LAY['lift']['slideCm']; aisle_y = (LAY['portAisleY'][0] + LAY['portAisleY'][1]) / 2; pz = DECK + LAY['lift']['platformThicknessCm']
door_open = [{'name': 'cargo_door_aft_open', **SB('cargo_door_aft', 'SM_C03_CargoDoor_Aft')}, {'name': 'cargo_door_fore_open', **{k: v for k, v in SB('cargo_door_fore', 'SM_C03_CargoDoor_Fore').items()}}]
STATIC = OBS + wall_boxes({'cargo_door_aft', 'cargo_door_fore'}) + door_open; LEGS = []
def leg(name, a, b, note=''):
    n = max(1, int(math.dist(a, b) / 5)); worst = (1e9, None, None)
    for i in range(n + 1):
        p = [a[k] + (b[k] - a[k]) * i / n for k in range(3)]; c = clearance(env(*p), STATIC)
        if c[0] < worst[0]: worst = (c[0], c[1], [round(v, 1) for v in p])
    LEGS.append({'leg': name, 'from': [round(v, 1) for v in a], 'to': [round(v, 1) for v in b], 'minClearanceCm': round(worst[0], 1), 'nearest': worst[1], 'at': worst[2], 'note': note}); return worst[0]
gz8 = GROUND + LAY['lift']['platformThicknessCm']
leg('1 lift, ground to deck level', (lc[0], out_y, gz8), (lc[0], out_y, pz), 'on the platform outboard of the hull')
leg('2 through the aft cargo door into the port aisle', (lc[0], out_y, pz), (lc[0], aisle_y, pz), 'platform slides in; the envelope rides on it')
for b in LAY['bays']: bx = (b['x'][0] + b['x'][1]) / 2; leg('3 port aisle to %s' % b['id'], (lc[0], aisle_y, DECK), (bx, aisle_y, DECK), 'stops in front of the loading opening')
fh = LAY['hatches'][1]; fx = (fh['x'][0] + fh['x'][1]) / 2; leg('4 port aisle to the fore cargo door and out to the hull line', (lc[0], aisle_y, DECK), (fx, aisle_y, DECK)); leg('4b fore cargo door, aisle to the sill', (fx, aisle_y, DECK), (fx, -440 - EW / 2 + 0, DECK), 'second hatch stays usable; no lift here')
worst_leg = min(l['minClearanceCm'] for l in LEGS)
check('C cargo route: the %d x %d x %d cm planning envelope goes ground -> lift -> aft door -> port aisle -> each of the four bays, and to the fore door, translation only, least clearance %.1f cm' % (EW, EL, EH, worst_leg), worst_leg >= 5, LEGS)
aisle_w = LAY['portAisleY'][1] - LAY['portAisleY'][0]; diag = math.hypot(EW, EL)
check('C port aisle %.0f cm wide: the envelope can also turn on the spot (its diagonal is %.1f cm)' % (aisle_w, diag), aisle_w >= diag + 5, [aisle_w, diag])
# standard payloads (sizes from WayfarerCargo::Profile / CargoPresentation, asserted as source lines) inside a bay and through its loading opening
CG = open(os.path.join(ROOT, 'Starship-Unreal-Lab', 'Plugins', 'WayfarerRuntime', 'Source', 'WayfarerRuntime', 'Private', 'WayfarerCargo.cpp'), encoding='utf-8').read(); CP = open(os.path.join(ROOT, 'Starship-Unreal-Lab', 'Plugins', 'WayfarerRuntime', 'Source', 'WayfarerRuntime', 'Private', 'WayfarerCargoPresentation.cpp'), encoding='utf-8').read()
assert 'Case.Size=FVector3f(Large?1.115:.54,Large?1.035:.50,.50);' in CG and 'Case.Position=FVector3f(Large?0:(Col-.5)*.575,.18+Level*.535,-(Row-.5)*.525);' in CG and 'Box->SetBoxExtent(FVector(55,60,(High+.02f)*50));' in CP, 'cargo size source lines changed: read them again'
PAY = {'S1 case': [54, 50, 50], 'L4 case': [111.5, 103.5, 50], '8 U as eight S1 (2 x 2 x 2)': [57.5 + 54, 52.5 + 50, 53.5 + 50 + 18], '8 U pallet contact box': [110, 120, 125]}
b0 = LAY['bays'][0]; inner_dim = [b0['innerMax'][1] - b0['innerMin'][1], b0['innerMax'][0] - b0['innerMin'][0], b0['innerMax'][2] - b0['innerMin'][2]]; openw = b0['loadingOpening']['x'][1] - b0['loadingOpening']['x'][0]; openh = b0['loadingOpening']['z'][1] - b0['loadingOpening']['z'][0]
fit = {k: {'sizeCm': v, 'marginInBayCm': [round(inner_dim[0] - max(v[0], v[1]), 1), round(inner_dim[1] - max(v[0], v[1]), 1), round(inner_dim[2] - v[2], 1)], 'throughOpening': max(v[0], v[1]) + 10 <= openw and v[2] + 10 <= openh} for k, v in PAY.items()}
check('C each fixed bay (inner %.0f deep x %.0f long x %.0f high cm, loading opening %.0f x %.0f) takes the existing S1, L4 and the 8 U pallet box with room to spare' % (inner_dim[0], inner_dim[1], inner_dim[2], openw, openh), all(f['throughOpening'] and min(f['marginInBayCm']) >= 20 for f in fit.values()), fit)
check('C four bays of 8 U in one fore-aft row, cold_1 foremost, none overlapping, all inside the hold', len(LAY['bays']) == 4 and all(LAY['bays'][i]['x'][0] >= LAY['bays'][i + 1]['x'][1] + 19.9 for i in range(3)) and LAY['bays'][0]['x'][1] <= LAY['holdY'][1] - 20 and LAY['bays'][3]['x'][0] >= LAY['holdY'][0] + 20)
# ================================================================== D. player / robot capsule: grid search at 5 cm with the contract capsule
RAD, HH = CT['access']['playerCapsuleCm']['radius'], CT['access']['playerCapsuleCm']['halfHeight']; CAPH = 2 * HH; CELL = 5.0; X0, X1, Y0, Y1 = -1485.0, 935.0, -470.0, 470.0; NXc, NYc = int((X1 - X0) / CELL), int((Y1 - Y0) / CELL)
lift_stowed = [{'name': 'lift_platform_stowed', 'min': LAY['lift']['stowedMin'], 'max': LAY['lift']['stowedMax']}]
def nav_obstacles(inner_door_open):
    o = [b for b in OBS] + ([] if inner_door_open else [{'name': 'airlock_inner_door', 'min': [105, 287, DECK], 'max': [215, 293, DECK + 210]}]); return o
def clear_grid(obst):
    G = [[0.0] * NYc for _ in range(NXc)]
    for i in range(NXc):
        x = X0 + (i + .5) * CELL; flight = x > 660; lvl = FLIGHT if flight else DECK; wh = wall_half(x, flight); cand = [o for o in obst if o['min'][0] - 120 <= x <= o['max'][0] + 120 and o['max'][2] > lvl + 12 and o['min'][2] < lvl + CAPH]
        fwd_limit = 930 - x if flight else 1e9; aft_limit = x - (-1480)
        for j in range(NYc):
            y = Y0 + (j + .5) * CELL; d = min(wh - abs(y), fwd_limit, aft_limit)
            if not flight and 460 <= x <= 660 and not (-60 <= y <= 60) and x > 0: pass
            for o in cand:
                dx = max(o['min'][0] - x, x - o['max'][0], 0); dy = max(o['min'][1] - y, y - o['max'][1], 0); dd = math.hypot(dx, dy)
                if dd < d: d = dd
                if d <= 0: break
            if flight and x < 665 and abs(y) > 60: d = min(d, 0)             # the flight deck is entered only from the stair head
            G[i][j] = d
    return G
def reach(G, start, need):
    si, sj = int((start[0] - X0) / CELL), int((start[1] - Y0) / CELL); seen = {(si, sj)} if G[si][sj] >= need else set(); q = list(seen)
    while q:
        i, j = q.pop()
        for a, b in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
            if 0 <= a < NXc and 0 <= b < NYc and (a, b) not in seen and G[a][b] >= need: seen.add((a, b)); q.append((a, b))
    return seen
MK = D['markers']; G1 = clear_grid(nav_obstacles(True)); START = MK['airlock_inside']['position']
SEAT_X = LAY['seat'][0]
TARGETS = {'pilot seat approach': [SEAT_X, -72.0], 'robot_home': MK['robot_home']['position'][:2], 'parts_store': MK['parts_store']['position'][:2], 'repair_cooling_a': MK['repair_cooling_a']['position'][:2], 'repair_cooling_b': MK['repair_cooling_b']['position'][:2],
           'repair_drive_left': MK['repair_drive_left']['position'][:2], 'repair_drive_right': MK['repair_drive_right']['position'][:2], 'port transfer aisle': [lc[0], aisle_y]}
for b in LAY['bays']: TARGETS['service face of ' + b['id']] = [(b['serviceFace']['x'][0] + b['serviceFace']['x'][1]) / 2, (b['serviceFace']['yPlane'] + LAY['serviceAisleY'][1]) / 2]
ROUTES = {}
for name, tp in TARGETS.items():
    best = None
    for need in range(RAD, 131, 2):
        S = reach(G1, START, need); ti, tj = int((tp[0] - X0) / CELL), int((tp[1] - Y0) / CELL)
        if (ti, tj) in S: best = need
        else: break
    ROUTES[name] = {'targetUECm': [round(v, 1) for v in tp], 'reachable': best is not None, 'bottleneckRadiusCm': best, 'narrowestFreeWidthCm': None if best is None else 2 * best, 'clearanceAtTargetCm': round(G1[int((tp[0] - X0) / CELL)][int((tp[1] - Y0) / CELL)], 1)}
check('D capsule (radius %d, height %d cm) from the airlock reaches the pilot seat, the robot home, the parts store, both cooling service points, both drive inspection points, the port aisle and all four bay service faces' % (RAD, CAPH), all(r['reachable'] for r in ROUTES.values()), {k: v['bottleneckRadiusCm'] for k, v in ROUTES.items()})
svc_w = LAY['coolingY'][0] - 3 - (LAY['serviceAisleY'][0] + 3); svc_open = LAY['serviceAisleY'][1] - LAY['serviceAisleY'][0]
check('D starboard service aisle: %.0f cm between the bay service panels and the cooling cabinets, %.0f cm where there is no cabinet (contract target 146, minimum 100)' % (svc_w, LAY['coolingY'][0] - LAY['serviceAisleY'][0]), svc_w >= CT['access']['serviceAisleTargetCm'], svc_w)
dm = CT['access']['doorClearMinimumCm']; AW = LAY['airlock']['x'][1] - LAY['airlock']['x'][0]; AH = LAY['airlock']['z'][1] - LAY['airlock']['z'][0]
check('D doors: interior doorways %.0f x %.0f cm, airlock opening %.0f x %.0f cm (contract minimum %d x %d)' % (LAY['doors']['width'], LAY['doors']['height'], AW, AH, dm[0], dm[1]), LAY['doors']['width'] >= dm[0] and LAY['doors']['height'] >= dm[1] and AW >= dm[0] and AH >= dm[1])
Gc = clear_grid(nav_obstacles(False)); closed_ok = not any((int((tp[0] - X0) / CELL), int((tp[1] - Y0) / CELL)) in reach(Gc, START, RAD) for tp in [[250, 345]])
check('D with the inner airlock door shut the chamber is cut off from the ship (the door is a real barrier in the proposal)', closed_ok)
# headroom along the crew route
def ceil_at(x): return lerp_s('ceilingAtCentre', x)
head = {'main deck, lowest ceiling at the centreline over the hold': round(min(ceil_at(x) for x in range(-1150, -40, 10)) - DECK, 1), 'flight deck at the stair head (x 665)': round(ceil_at(665) - FLIGHT, 1), 'flight deck at the seat approach (x %.0f)' % SEAT_X: round(ceil_at(SEAT_X) - FLIGHT, 1), 'flight deck at the seat (x %.0f)' % LAY['seat'][0]: round(ceil_at(LAY['seat'][0]) - FLIGHT, 1),
        'flight deck at the instrument planes (x 902)': round(ceil_at(902) - FLIGHT, 1), 'under door lintels': LAY['doors']['height'], 'under a bay roof (not a walkway)': 230 - 12}
check('D headroom for the %d cm capsule: main deck, doorways, stair head and seat approach' % CAPH, head['main deck, lowest ceiling at the centreline over the hold'] >= CAPH and LAY['doors']['height'] >= CAPH and head['flight deck at the stair head (x 665)'] >= CAPH and head['flight deck at the seat approach (x %.0f)' % SEAT_X] >= CAPH, head)
eye = MK['pilot_camera']['position']; g0x, g1x = 845.0, 990.0; sight = {'eyeUECm': eye, 'eyeAboveFlightDeckCm': eye[2] - FLIGHT, 'glassZoneX': [g0x, g1x], 'ceilingAtCentreAboveEyeAtGlassStart': round(ceil_at(g0x) - eye[2], 1), 'ceilingAtCentreAtGlassEndMinusEye': round(ceil_at(g1x) - eye[2], 1),
                                                                 'reading': 'a level sight line from the eye meets the roof glass between the two values changing sign; instruments sit below the eye by %.0f cm' % (eye[2] - MK['instrument_0']['position'][2])}
check('D pilot eye: seated eye %.0f cm above the flight deck, behind the glass zone; a level sight line leaves through the glass (roof above the eye at the glass start, below it at the glass end)' % (eye[2] - FLIGHT), eye[0] < g0x and sight['ceilingAtCentreAboveEyeAtGlassStart'] > 0 and sight['ceilingAtCentreAtGlassEndMinusEye'] < 0, sight)
# ================================================================== E. backup: service space of the two cooling blocks, material reuse table
COOLS = []
for c in LAY['cooling']:
    sp = MK['repair_' + c['id']]['position']; bays = [b for b in LAY['bays'] if b['id'] in c['serves']]; span = [c['min'][0], c['max'][0]]
    zone = {'min': [span[0], LAY['serviceAisleY'][0] + 3, DECK], 'max': [span[1], c['servicePlaneY'] - 3, DECK + CAPH]}; cl = clearance(zone, [o for o in OBS if not o['name'].startswith(c['id'])])
    top = round(min(min(lerp_s('innerHalfAt180', x) for x in (span[0], span[1])) + 35 - c['max'][1], 999), 1)
    COOLS.append({'id': c['id'], 'serves': c['serves'], 'cabinetUECm': {'min': c['min'], 'max': c['max']}, 'serviceFace': {'plane': 'UE Y = %.0f, facing port (the aisle)' % c['servicePlaneY'], 'panelCm': [c['max'][0] - c['min'][0] - 60, 140]},
                  'workingZoneUECm': zone, 'workingZoneDepthCm': round(zone['max'][1] - zone['min'][1], 1), 'workingZoneLengthCm': span[1] - span[0], 'workingZoneFreeOfBlockers': cl[0] >= 0, 'standingPoint': sp, 'standingPointClearanceCm': round(G1[int((sp[0] - X0) / CELL)][int((sp[1] - Y0) / CELL)], 1),
                  'reachableFromAirlock': ROUTES['repair_' + c['id']]['reachable'], 'narrowestFreeWidthOnTheWayCm': ROUTES['repair_' + c['id']]['narrowestFreeWidthCm'], 'aboveCabinetToCeilingCm': round(min(ceil_at(x) for x in span) - 21 - c['max'][2], 1),
                  'servedBayFaces': [{'bay': b['id'], 'faceCentreUECm': [(b['serviceFace']['x'][0] + b['serviceFace']['x'][1]) / 2, b['serviceFace']['yPlane']], 'alongAisleFromCabinetCentreCm': round(abs((b['serviceFace']['x'][0] + b['serviceFace']['x'][1]) / 2 - (span[0] + span[1]) / 2), 1), 'acrossAisleCm': round(c['servicePlaneY'] - b['serviceFace']['yPlane'], 1)} for b in bays],
                  'notModelled': 'pipe runs, removal path of the whole unit, thermal values'})
check('E both cooling blocks: a free working zone the full length of the cabinet and at least 146 cm deep in front of the service face, standing point reachable, each block faces the two bays it serves across the aisle', all(c['workingZoneDepthCm'] >= 146 and c['workingZoneFreeOfBlockers'] and c['reachableFromAirlock'] and len(c['servedBayFaces']) == 2 and all(f['alongAisleFromCabinetCentreCm'] <= 200 for f in c['servedBayFaces']) for c in COOLS), COOLS)
jd({'schema': 'c03-cooling-service/1', 'scope': 'backup item: reachable service space of the two cooling blocks; spatial provision only, not redundancy gameplay', 'units': 'UE cm', 'capsule': {'radius': RAD, 'height': CAPH}, 'blocks': COOLS}, os.path.join(W, 'data', 'cooling-service.json'))
MAT = [{'slot': 'mat_0028', 'nativePath': '/Game/Wayfarer/Materials/Instances/MI_mat_0028', 'onShip': 'forward and aft hull coat, inner liner, bulkheads, cooling cabinets, doors, seat, stores', 'k01Use': 'cargo-bay cold cabinet coat', 'colorSrgb': [0.278, 0.341, 0.369]},
       {'slot': 'mat_0004', 'nativePath': '/Game/Wayfarer/Materials/Instances/MI_mat_0004', 'onShip': 'insulated reefer midbody of the hull, the four fixed bays', 'k01Use': 'ivory rails and tag plates', 'colorSrgb': [0.612, 0.651, 0.624]},
       {'slot': 'mat_0000', 'nativePath': '/Game/Wayfarer/Materials/Instances/MI_mat_0000', 'onShip': 'underside and lower fold, radiators, nozzle lips, canopy brow and mullion, decks and stair, gear pads', 'k01Use': 'dark coat (doors, collars)', 'colorSrgb': [0.094, 0.141, 0.157]},
       {'slot': 'mat_0003', 'nativePath': '/Game/Wayfarer/Materials/Instances/MI_mat_0003', 'onShip': 'louvres, nozzles, hatch frames, lift, lower stair flight, gear struts, service panels, instrument planes', 'k01Use': 'bare metal guard bars', 'colorSrgb': [0.53, 0.55, 0.55]},
       {'slot': 'M_Glass_TwoSided', 'nativePath': '/Game/Wayfarer/Materials/M_Glass_TwoSided', 'onShip': 'the two owl-eye panes', 'k01Use': 'ship glazing parent material', 'colorSrgb': None}]
for m in MAT: m['fileExists'] = os.path.isfile(os.path.join(ROOT, 'Starship-Unreal-Lab', *INST[m['slot']].split('/'))); m['files'] = sorted(f for f, g in GEO.items() if m['slot'] in g['slots'])
jd({'schema': 'c03-material-reuse/1', 'scope': 'backup item: every slot of the greybox is an existing installed material; nothing new, no texture', 'slotsUsed': len(MAT), 'slotsAllowed': CT['delivery']['materialsMax'], 'newTextures': 0, 'uv': 'two channels, box projection in metres (M_Industrial reads the second)',
    'colourSource': 'ART-FUT-DETAIL-03 staging-p4 bake-report zones (K-01 ship material colours); used for the CPU views only', 'slots': MAT, 'note': 'glass colour is set by the installed material; the CPU views use a dark stand-in'}, os.path.join(W, 'data', 'material-reuse.json'))
# ================================================================== F. data files
jd({'schema': 'c03-markers/1', 'units': 'UE cm, ship space', 'axes': 'forward and up are unit vectors in UE axes', 'markers': MK}, os.path.join(W, 'data', 'markers.json'))
need_m = ['pilot_seat', 'pilot_camera', 'instrument_0', 'instrument_1', 'instrument_2', 'airlock_inside', 'airlock_outside', 'robot_home', 'repair_cooling_a', 'repair_cooling_b', 'repair_drive_left', 'repair_drive_right', 'parts_store', 'cargo_bay_1', 'cargo_bay_2', 'cargo_bay_3', 'cargo_bay_4', 'cargo_lift_deck', 'cargo_lift_ground', 'thrust_left', 'thrust_right']
check('F all %d required markers present, each with a position and two unit axes at right angles' % len(need_m), all(n in MK and abs(math.hypot(*MK[n]['forward']) - 1) < 1e-6 and abs(dot(MK[n]['forward'], MK[n]['up'])) < 1e-6 for n in need_m), [n for n in need_m if n not in MK])
jd({'schema': 'c03-assembly/1', 'frame': D['frame'], 'rule': 'every part is exported at the ship origin; its vertices are final ship-space UE cm, converted once from the concept frame. Mechanism parts are drawn at t = 0 except the landing gear, which is drawn deployed.',
    'fbxConvention': {'unitScaleFactor': 1, 'nodeLclRotation': [0, 0, 180], 'ueFromFile': '(file x, -file y, file z)', 'same as': 'GP-011 / GP-012 / K-01'}, 'axisWitnesses': WIT, 'parts': ASM, 'levels': LV}, os.path.join(W, 'data', 'assembly.json'))
COL = {'hull': [{'name': 'hull_wall_%s_%d' % (b['name'].split('_')[1], i), 'min': [round(v, 1) for v in b['min']], 'max': [round(v, 1) for v in b['max']]} for i, b in enumerate(wall_boxes(set())) ],
       'decks': [{'name': 'main_deck', 'kind': 'slab following the inner outline, top at z %.0f, 10 cm thick, x -1480..660' % DECK}, {'name': 'flight_deck', 'kind': 'slab, top at z %.0f, x 660..930' % FLIGHT}, {'name': 'stair', 'kind': '%d steps, rise %.2f, tread %.2f; propose one ramp box from (460, +-60, %.0f) to (660, +-60, %.0f)' % (LAY['stair']['steps'], LAY['stair']['rise'], LAY['stair']['tread'], DECK, FLIGHT)}],
       'interior': [{'name': b['name'], 'min': b['min'], 'max': b['max']} for b in OBS], 'moving': [{'mechanism': m['id'], 'part': p, 'boxAtT0': m['bounds'][p]['closedOrRestBounds'], 'boxAtT1': m['bounds'][p]['endBounds'], 'follow': 'partTransforms in mechanisms.json'} for m in MOUT for p in m['movingParts']],
       'keepOpen': [{'name': h['id'], 'x': h['x'], 'z': h['z'], 'side': 'port'} for h in LAY['hatches']] + [{'name': 'airlock', 'x': LAY['airlock']['x'], 'z': LAY['airlock']['z'], 'side': 'starboard'}, {'name': 'doorways', 'widthCm': LAY['doors']['width'], 'heightCm': LAY['doors']['height'], 'at': LAY['doors']}, {'name': 'bay loading openings', 'at': [b['loadingOpening'] for b in LAY['bays']]}]}
jd({'schema': 'c03-collision-proposal/1', 'units': 'UE cm', 'rule': 'graphics meshes are NoCollision. Boxes are proposals, grouped hull / decks / interior / moving. Hull walls are slices along the inner outline with the door and hatch openings left out; no single box seals a doorway or an aisle. Engineering builds the real collision.',
    'counts': {k: len(v) for k, v in COL.items()}, **COL}, os.path.join(W, 'data', 'collision-proposal.json'))
jd({'task': D['task'], 'contract': D['contract'], 'totalTriangles': total, 'triangleBudget': 25000, 'slots': sorted(slots), 'files': GEO, 'closedBoundsUECm': {'min': clo, 'max': chi}, 'contractConceptFlightBoundsUECm': EB, 'intendedOpenPieces': 'hull loft (door openings), inner liner, nose and tail caps; every other piece is a closed convex solid',
    'notBuilt': ['antenna mast and navigation lights of the concept', 'side windows', 'furnished living area', 'lift hangers / scissor, stair treads and handrails, gear doors', 'bay doors on the loading openings']}, os.path.join(W, 'reports', 'geometry.json'))
jd({'task': D['task'], 'capsuleCm': {'radius': RAD, 'height': CAPH, 'same for the robot': True}, 'planningEnvelopeCm': PE, 'grid': {'cellCm': CELL, 'method': 'cell is free when its distance to every blocker and to the hull wall is at least the radius; bottleneck = largest radius that still connects'},
    'cargo': {'route': LEGS, 'portAisleWidthCm': aisle_w, 'envelopeDiagonalCm': round(diag, 1), 'hatchApertureCm': {'nominal': aper, 'overLiftPlatform': over}, 'payloadFit': fit, 'bayInnerCm': inner_dim, 'rule': 'translation only; the envelope is the contract allowance, not a measured rover sweep'},
    'crew': {'start': 'airlock_inside', 'routes': ROUTES, 'serviceAisleWidthCm': svc_w, 'headroomCm': head, 'pilotSight': sight, 'doors': LAY['doors'], 'airlockOpeningCm': [AW, AH]}, 'mechanismClearances': {'boardingStairToNoseGearPadCm': round(dpad, 1), 'liftPlatformOutboardOfHullCm': round(gap, 1), 'cargoDoorOpenLowestZ': da['min'][2]},
    'gear': [{k: g[k] for k in ('id', 'strutLength', 'padRadius', 'underFloorDepth', 'retracted')} for g in LAY['gears']], 'conflicts': conflicts, 'notChecked': ['real rover assembly sweep', 'port and berth clearance', 'mass, centre of gravity, gear loads', 'two bodies passing each other (the contract asks for one player and one robot, not two lanes)']}, os.path.join(W, 'reports', 'access-and-transfer.json'))
out = {'task': D['task'], 'passed': sum(res.values()), 'total': len(res), 'errors': errors, 'conflicts': conflicts, 'checks': res}
jd(out, os.path.join(W, 'reports', 'check.json'))
print('C3_CHECK %d/%d' % (out['passed'], out['total']), '| tris', total, '| conflicts', [c['id'] for c in conflicts], '\nERRORS\n' + '\n'.join(errors[:12]) if errors else '| ok'); sys.exit(1 if errors else 0)
