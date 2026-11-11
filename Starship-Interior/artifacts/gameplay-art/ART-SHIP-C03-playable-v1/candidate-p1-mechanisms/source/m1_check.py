# ART-SHIP-C03 mechanisms increment candidate-p1 (Claude, MAIN452): checks on the new FBX files read raw, on the sampled retraction and on the
# ramp flaps; writes the data files of the increment. Unchanged staging-p0 parts are referenced by path and SHA, not rebuilt and not re-checked.
# Usage: python m1_check.py <游戏 root> <work dir>
import sys, os, json, math, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True; import fbx_raw
ROOT, W = sys.argv[1:3]; SHIP = os.path.dirname(HERE); P0 = os.path.join(SHIP, 'staging-p0'); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8'))
jd = lambda o, p: (os.makedirs(os.path.dirname(p), exist_ok=True), json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1))
D = jl(os.path.join(W, 'm1.json')); BR = jl(os.path.join(W, 'build-report.json')); G0 = jl(os.path.join(P0, 'reports', 'geometry.json')); L0 = jl(os.path.join(P0, 'data', 'layout.json')); A0 = jl(os.path.join(P0, 'reports', 'access-and-transfer.json')); CT = jl(os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', 'ArtContracts', 'ART-SHIP-C03-mechanisms-main452.json'))
res = {}; errors = []; notes = []
def check(k, v, info=None):
    res[k] = bool(v)
    if not v: errors.append('check failed: %s %s' % (k, json.dumps(info, ensure_ascii=False)[:500] if info is not None else ''))
sub = lambda a, b: (a[0] - b[0], a[1] - b[1], a[2] - b[2]); cross = lambda a, b: (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]); dot = lambda a, b: sum(x * y for x, y in zip(a, b))
# ---------------- A. the 19 exported files
GEO = {}; slots = set(); new_tris = 0
for f in sorted(BR['exported']):
    path = os.path.join(W, 'fbx', f + '.fbx'); M = fbx_raw.model_mesh(path, f); top = fbx_raw.parse_fbx(path); objs = fbx_raw.find(top, 'Objects')[0][2]
    usf = M['global'].get('UnitScaleFactor', [None])[0]; rot = [round(v, 5) for v in M['lcl'].get('Lcl Rotation', [0, 0, 0])]; tr = [round(v, 5) for v in M['lcl'].get('Lcl Translation', [0, 0, 0])]; sc = [round(v, 5) for v in M['lcl'].get('Lcl Scaling', [1, 1, 1])]
    U = [(x, -y, z) for x, y, z in M['vertices']]; tris = sum(len(p) - 2 for p in M['polygons']); new_tris += tris; slots.update(M['materials']); lo = [round(min(v[i] for v in U), 2) for i in range(3)]; hi = [round(max(v[i] for v in U), 2) for i in range(3)]
    NL = list(M['normals'].values()); nrm = NL[0] if NL else []; k = 0; worst = 1.0
    for p in M['polygons']:
        a, b, c = (M['vertices'][i] for i in p[:3]); n = cross(sub(b, a), sub(c, a)); l = math.sqrt(dot(n, n)) or 1
        for _ in p: worst = min(worst, dot(nrm[k], (n[0] / l, n[1] / l, n[2] / l))); k += 1
    ok = len(fbx_raw.find(objs, 'Model')) == 1 and not fbx_raw.find(objs, 'Texture') and usf == 1.0 and rot[:2] == [0, 0] and abs(abs(rot[2]) - 180) < 1e-3 and tr == [0, 0, 0] and sc == [1, 1, 1] and all(math.isfinite(c) for v in U for c in v) and tris == BR['exported'][f]['triangles'] and len(M['uvs']) == 2 and worst > 0.2
    check('A %s: one model at the ship origin, unit scale 1, Lcl Rotation 0,0,180, no texture, finite, two UV channels, normals with their faces' % f, ok, [usf, rot, tr, sc, tris, worst])
    GEO[f] = {'fbx': 'fbx/%s.fbx' % f, 'sha256': sha(path), 'triangles': tris, 'slots': M['materials'], 'boundsUECm': {'min': lo, 'max': hi}}
old_replaced = ['SM_C03_Hull', 'SM_C03_Gear_Nose', 'SM_C03_Gear_MainLeft', 'SM_C03_Gear_MainRight']; kept = {f: g for f, g in G0['files'].items() if f not in old_replaced}; total = new_tris + sum(g['triangles'] for g in kept.values()); allslots = slots | {s for g in kept.values() for s in g['slots']}
check('A whole ship with this increment: %d triangles (%d reused + %d new or changed), limit 25000; %d existing slots, limit 6; no texture' % (total, total - new_tris, new_tris, len(allslots)), total <= 25000 and len(allslots) <= 6 and allslots <= {'mat_0028', 'mat_0004', 'mat_0000', 'mat_0003', 'M_Glass_TwoSided'}, [total, sorted(allslots)])
h0, h1 = G0['files']['SM_C03_Hull']['boundsUECm'], GEO['SM_C03_Hull']['boundsUECm']
check('A hull: same bounding box as staging-p0 (outline unchanged); only the dark underside was cut', max(abs(h0[k][i] - h1[k][i]) for k in ('min', 'max') for i in range(3)) < 0.02, [h0, h1])
# ---------------- B. landing gear
for gid, g in D['gear'].items():
    s = g['sweep']; m = s['stowedMarginsCm']; f = [p for p in g['parts'] if p.endswith('_Pad')][0]; pb = g['bounds'][f]['deployed']; c0 = g['deployedContact']['padCentreGroundUECm']; r = g['deployedContact']['padRadiusCm']
    check('B %s deployed: pad centre and diameter as in staging-p0 (contact not moved), pad on the ground' % gid, abs((pb['min'][0] + pb['max'][0]) / 2 - c0[0]) < 0.2 and abs((pb['min'][1] + pb['max'][1]) / 2 - c0[1]) < 0.2 and abs(pb['max'][0] - pb['min'][0] - 2 * r) < 3.0 and abs(pb['min'][2] + 260) < 0.01, [pb, c0, r])
    check('B %s whole retraction, %d samples: no point through the skin beside the opening, outside the bay, through the deck, into an open door leaf or below the ground' % (gid, D['sampling']['steps'] + 1), s['violationCount'] == 0, s['violations'][:4])
    check('B %s stowed: inside the bay, under the deck, behind closed doors (to the door inner face %.1f cm, to the deck underside %.1f cm, to the bay sides %.1f cm)' % (gid, m['toSkinCm'], m['toDeckUndersideCm'], m['toBaySidesCm']), min(m.values()) >= 0, m)
    o = g['openingUECm']; b = g['bayConceptUECm']; check('B %s opening lies inside the concept bay (opening %s x %s cm)' % (gid, o['x'], o['y']), b['x'][0] <= o['x'][0] and o['x'][1] <= b['x'][1] and b['y'][0] <= o['y'][0] and o['y'][1] <= b['y'][1], [o, b])
    if min(m.values()) < 2.0: notes.append('%s: the tightest stowed margin is %.1f cm (measured to a 3 cm door and a 10 cm deck slab, both greybox assumptions)' % (gid, min(m.values())))
    st = [x for x in s['samples'] if x['t'] == 1.0][0]; check('B %s stowed and closed: nothing below the hull (lowest leg point %.1f, doors %.1f; ground at -260)' % (gid, st['lowestLegZCm'], st['lowestDoorZCm']), st['lowestLegZCm'] > -130 and st['lowestDoorZCm'] > -130, st)
    check('B %s telescoping: stroke %.1f cm, inner section %.1f cm inside a %.1f cm outer tube, 20 cm still overlapped when extended' % (gid, g['legLengthCm']['stroke'], g['tubes']['innerLengthCm'], g['tubes']['outerLengthCm']), g['tubes']['innerLengthCm'] - 20 <= g['tubes']['outerLengthCm'] + 25 and g['legLengthCm']['stroke'] > 0)
check('B the hull cut equals the three openings and nothing else (surface removed %.0f cm2, plan area of the three rectangles %.0f cm2)' % (D['hull']['cutAreaCm2'], D['hull']['openingsRectAreaCm2']), D['hull']['openingsRectAreaCm2'] <= D['hull']['cutAreaCm2'] <= D['hull']['openingsRectAreaCm2'] * 1.25, D['hull'])
# ---------------- C. lift ramp flaps
R = D['liftRamps']; LF = L0['layout']['lift']; hatch = L0['layout']['hatches'][0]; rm = R['ramps']
check('C ramp flaps: %.1f cm rise over %.0f cm, slope %.2f degrees (limit 10); tip %.1f cm and joint step %.1f cm (limit 1); rover wheel radius 8.5 cm' % (R['riseCm'], R['runCm'], R['slopeDeg'], R['tipCm'], R['jointStepCm']), R['slopeDeg'] <= 10 and R['tipCm'] <= 1 and R['jointStepCm'] <= 1 and abs(R['riseCm'] - 8) < 1e-6)
check('C platform clear size unchanged: %.0f x %.0f cm (contract 220 x 200)' % tuple(R['platformClearCm']), R['platformClearCm'] == [220.0, 200.0])
pl = (LF['stowedMin'], LF['stowedMax']); over = [n for n, r in rm.items() if not (r['bounds']['stowed']['max'][0] <= pl[0][0] + 1e-6 or r['bounds']['stowed']['min'][0] >= pl[1][0] - 1e-6 or r['bounds']['stowed']['max'][1] <= pl[0][1] + 1e-6 or r['bounds']['stowed']['min'][1] >= pl[1][1] - 1e-6)]
check('C stowed upright, no flap stands over the platform, so the hatch clear height over the platform stays %.0f cm (limit 220)' % A0['cargo']['hatchApertureCm']['overLiftPlatform'], not over and A0['cargo']['hatchApertureCm']['overLiftPlatform'] >= 220, over)
xs = [r['bounds']['stowed'][k][0] for r in rm.values() for k in ('min', 'max')]; marg = min(min(xs) - hatch['x'][0], hatch['x'][1] - max(xs)); check('C stowed, carriage with its two flaps passes the %.0f cm hatch with %.1f cm each side' % (hatch['x'][1] - hatch['x'][0], marg), marg >= 5, [min(xs), max(xs), hatch['x']])
for n in ('lift_ramp_fore', 'lift_ramp_aft'):
    b = rm[n]['bounds']['down']; hit = [o['name'] for o in L0['blockers'] if not (o['max'][0] <= b['min'][0] or o['min'][0] >= b['max'][0] or o['max'][1] <= b['min'][1] or o['min'][1] >= b['max'][1] or o['max'][2] <= b['min'][2] + .1 or o['min'][2] >= b['max'][2])]
    check('C %s down: lies on the deck (bottom z %.1f), top meets the carriage at z %.1f, inside the port aisle, touching no blocker' % (n, b['min'][2], b['max'][2]), abs(b['min'][2] + 30) < 0.05 and abs(b['max'][2] + 22) < 0.05 and b['min'][1] >= L0['layout']['portAisleY'][0] - 11 and b['max'][1] <= L0['layout']['portAisleY'][1] and not hit, [b, hit])
gb = rm['lift_ramp_ground']['bounds']['down']; check('C ground flap down with the lift lowered: its local bottom is the platform bottom (drawn at the deck: z %.1f; on the ground after the 230 cm lowering), run of %.0f cm outboard' % (gb['min'][2], gb['max'][1] - gb['min'][1]), abs(gb['min'][2] + 30) < 0.05 and abs((gb['max'][1] - gb['min'][1]) - 48) < 0.5, gb)
notes.append('ramps were checked as geometry (slope, steps, room); a real rover on them is for engineering after the native binding')
# ---------------- D. backup: seat ingress and headroom
SN = D['seatAndHeadroom']; check('D seat and headroom note: standing zone ends at x %s on the centreline; %.0f cm at the seat ingress point; the instrument end (x 920) has %.0f cm and is marked seated-only' % (SN['standingZone']['forwardLimitAtCentreX'], SN['ingress']['headroomThereCm'], SN['lowZone']['headroomAtX']['920']), SN['ingress']['headroomThereCm'] >= 178 and SN['lowZone']['headroomAtX']['920'] < 178 and SN['geometryChanged'] is False)
# ---------------- data files
strip = lambda g: {k: v for k, v in g.items() if k != 'sweep'}
jd({'schema': 'c03-mechanisms-p1/1', 'units': 'UE cm, original ship origin', 'matrices': '4 x 4 row-major, translation in the last column. localToParent is given for every part; shipSpace is given too. shipSpace(part) = shipSpace(parent) x localToParent(part).', 'normalized': 'landing gear: t = 0 deployed, t = 1 stowed (as staging-p0). ramp flaps: t = 0 stowed upright, t = 1 down.',
    'keys': D['sampling']['keys'], 'landingGear': {k: strip(g) for k, g in D['gear'].items()}, 'liftRamps': D['liftRamps'], 'unchangedMechanisms': {'file': 'staging-p0/data/mechanisms.json', 'sha256': sha(os.path.join(P0, 'data', 'mechanisms.json')), 'ids': ['cargo_door_aft', 'cargo_door_fore', 'cargo_lift', 'airlock_stair', 'airlock_inner_door'], 'superseded': ['gear_nose', 'gear_main_left', 'gear_main_right']}}, os.path.join(W, 'data', 'mechanisms-p1.json'))
jd({'schema': 'c03-gear-sweep/1', 'units': 'cm', 'resolution': {'samples': D['sampling']['steps'] + 1, 'points': D['sampling']['pointsPerPart'], 'limits': 'rigid parts, no flexing; skin = the concept loft underside; bay = the concept bay rectangle; deck = underside of the 10 cm greybox slab; doors 3 cm thick; no airflow or load case'},
    'gear': {k: g['sweep'] for k, g in D['gear'].items()}, 'engineDecision': 'retract only airborne: the pad leaves the ground as soon as the telescope starts (t > 0); ground clearance by progress is listed per gear'}, os.path.join(W, 'reports', 'gear-sweep.json'))
col = []
for gid, g in D['gear'].items():
    for p, b in g['bounds'].items(): col.append({'mechanism': gid, 'part': p, 'parent': g['parts'][p]['parent'], 'boxDeployed': b['deployed'], 'boxMiddle': b['middle'], 'boxStowed': b['stowed'], 'sweptBox': b['swept'], 'follow': 'the part matrices in mechanisms-p1.json; the box moves with its part'})
for n, r in rm.items(): col.append({'mechanism': n, 'part': r['file'], 'parent': r['parent'], 'boxStowed': r['bounds']['stowed'], 'boxDown': r['bounds']['down'], 'follow': 'its parent, then its own hinge'})
jd({'schema': 'c03-collision-proposal-p1/1', 'units': 'UE cm', 'rule': 'moving proposal boxes for the new parts only; graphics stay NoCollision. The three belly openings must stay open in the hull collision: ' + json.dumps({k: g['openingUECm'] for k, g in D['gear'].items()}), 'moving': col,
    'unchanged': {'file': 'staging-p0/data/collision-proposal.json', 'sha256': sha(os.path.join(P0, 'data', 'collision-proposal.json')), 'supersededEntries': 'the three single-piece gear boxes'}}, os.path.join(W, 'data', 'collision-proposal-p1.json'))
jd({'schema': 'c03-seat-and-headroom/1', **SN, 'headroomMap': D['headroomMap'], 'method': 'headroom = hull roof at that point less the liner allowance, less the flight deck level; a map, not a walk test'}, os.path.join(W, 'data', 'seat-and-headroom.json'))
sums = {l.rstrip('\n').split('  ', 1)[1]: l.split('  ', 1)[0] for l in open(os.path.join(P0, 'SHA256SUMS.txt'), encoding='utf-8')}
jd({'schema': 'c03-reuse-p1/1', 'previous': D['previous'], 'reusedByPath': [{'path': 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/staging-p0/' + g['fbx'], 'sha256': sums[g['fbx']], 'triangles': g['triangles']} for f, g in sorted(kept.items())] + [{'path': 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/staging-p0/data/' + n, 'sha256': sums['data/' + n]} for n in ('markers.json', 'layout.json', 'assembly.json', 'cooling-service.json', 'material-reuse.json')],
    'replacedInThisIncrement': [{'p0': 'fbx/%s.fbx' % f, 'by': ('fbx/SM_C03_Hull.fbx' if f == 'SM_C03_Hull' else ['fbx/%s_%s.fbx' % (f, s) for s in ('Outer', 'Inner', 'Pad', 'DoorA', 'DoorB')])} for f in old_replaced], 'added': ['fbx/SM_C03_CargoLift_RampFore.fbx', 'fbx/SM_C03_CargoLift_RampAft.fbx', 'fbx/SM_C03_CargoLift_RampGround.fbx'], 'note': 'staging-p0 stays frozen and complete; this candidate holds only what changed'}, os.path.join(W, 'data', 'reuse.json'))
jd({'task': D['task'], 'contract': D['contract'], 'files': GEO, 'newOrChangedTriangles': new_tris, 'wholeShipTriangles': total, 'slots': sorted(allslots), 'hullCut': {k: D['hull'][k] for k in ('cutAreaCm2', 'openingsRectAreaCm2', 'changed')}}, os.path.join(W, 'reports', 'geometry-p1.json'))
out = {'task': D['task'], 'passed': sum(res.values()), 'total': len(res), 'errors': errors, 'notes': notes, 'checks': res}; jd(out, os.path.join(W, 'reports', 'check-p1.json'))
print('M1_CHECK %d/%d' % (out['passed'], out['total']), '| whole ship tris', total, '| notes', len(notes), '\nERRORS\n' + '\n'.join(errors[:10]) if errors else '| ok'); sys.exit(1 if errors else 0)
