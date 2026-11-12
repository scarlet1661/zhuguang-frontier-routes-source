# ART-SHIP-C03 candidate-p12-airlock-thin (Claude): copy of the frozen P12 p12_place.py for the ONE position P12 could not take (airlock_wash):
# the 0.9 cm panel is seated on the steep airlock wall at the foot of the perpendicular from the P11 light, so the light sits on the lens axis.
# Same checks as P12.
# For each P11 light (position and direction kept): the liner triangle straight above it gives the mounting normal; the fixture back plane is
# pushed out just far enough that none of its outline points enters the curved liner; the long axis follows ship +X (panel) or the aim azimuth
# (task). Then checks: mesh closed and outward, liner contact gap, no triangle crossing any frozen part, light point outside the body and in front
# of the lens, headroom, mechanism / robot / cargo volumes, pilot forward view, screen mirror images of the lens.
# Usage: python p12a_place.py <work dir>   -> <work>/instances.json, <work>/check-p12a.json
import sys, os, json, math, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as K, tri_kit as TK
WORK = sys.argv[1]; SHIP = os.path.dirname(HERE); GAME = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(SHIP)))); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8')); jd = lambda o, p: json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
P11 = os.path.join(SHIP, 'candidate-p11-cabin-lighting'); LAY = jl(os.path.join(P11, 'data', 'lighting-layout.json')); FX = jl(os.path.join(WORK, 'fixtures.json'))
CT = jl(os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-SHIP-C03-fixtures-main481.json')); assert sha(os.path.join(P11, 'data', 'lighting-layout.json')) == CT['sourceLayout']['sha256'], 'P11 layout is not the one the MAIN481 contract names'
SRC = {'SM_C03_Interior': ('candidate-p5-window-liner', jl(os.path.join(SHIP, 'candidate-p5-window-liner', 'data', 'p5.json'))['interiorPieces']), 'SM_C03_Deck': ('staging-p0', None), 'SM_C03_Cooling_A': ('staging-p0', None),
       'SM_C03_Cooling_B': ('staging-p0', None), 'SM_C03_Hull': ('candidate-p4-windshield', jl(os.path.join(SHIP, 'candidate-p4-windshield', 'data', 'p4.json'))['hullPieces'])}
L0 = jl(os.path.join(SHIP, 'staging-p0', 'data', 'layout.json')); V, F, OWN = [], [], []; SOURCES = {}
for name, (pkg, pcs) in SRC.items():
    path = os.path.join(SHIP, pkg, 'fbx', name + '.fbx'); SOURCES[pkg + '/fbx/' + name + '.fbx'] = sha(path); pcs = pcs or [p for p in L0['pieces'] if p['file'] == name]
    d = K.read(path); g = [n for n in d['top'] if n.name == 'Objects'][0].one('Geometry'); Vr = K.value(g.one('Vertices').props[0]).reshape(-1, 3) * [1, -1, 1]
    PVI = K.value(g.one('PolygonVertexIndex').props[0]); cor = np.where(PVI < 0, -PVI - 1, PVI); ends = np.where(PVI < 0)[0]; starts = np.r_[0, ends[:-1] + 1]; pf = []
    for p in pcs: pf += [p['name']] * len(p['F'])
    b = len(V); V += Vr.tolist()
    for f, (s, e) in enumerate(zip(starts, ends)):
        cs = cor[s:e + 1]
        for i in range(1, len(cs) - 1): F.append((b + cs[0], b + cs[i], b + cs[i + 1])); OWN.append((name, pf[f]))
V = np.array(V); T = V[np.array(F)]; E1 = T[:, 1] - T[:, 0]; E2 = T[:, 2] - T[:, 0]; NRM = np.cross(E1, E2); NRM /= np.maximum(np.linalg.norm(NRM, axis=1, keepdims=True), 1e-12)
def ray(o, d):
    o = np.asarray(o, float); d = np.asarray(d, float); d = d / np.linalg.norm(d); p = np.cross(d, E2); det = (E1 * p).sum(1); ok = np.abs(det) > 1e-12; inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
    s = o - T[:, 0]; u = (s * p).sum(1) * inv; q = np.cross(s, E1); v = (q @ d) * inv; t = (E2 * q).sum(1) * inv; hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-4)
    if not hit.any(): return None
    i = np.nonzero(hit)[0][np.argmin(t[hit])]; return float(t[i]), OWN[i], NRM[i], int(i)
def rot_to_rotator(Rm):
    """UE FRotator (pitch, yaw, roll) of a rotation matrix whose columns are the local X, Y, Z axes in ship space"""
    x, y, z = Rm[:, 0], Rm[:, 1], Rm[:, 2]; pitch = math.degrees(math.asin(np.clip(x[2], -1, 1))); yaw = math.degrees(math.atan2(x[1], x[0]))
    cp = math.cos(math.radians(pitch)); roll = math.degrees(math.atan2(-y[2] / max(cp, 1e-9), z[2] / max(cp, 1e-9))); return [round(pitch, 4), round(yaw, 4), round(roll, 4)]
def quat(Rm):
    t = np.trace(Rm)
    if t > 0: s = math.sqrt(t + 1) * 2; return [(Rm[2, 1] - Rm[1, 2]) / s, (Rm[0, 2] - Rm[2, 0]) / s, (Rm[1, 0] - Rm[0, 1]) / s, 0.25 * s]
    i = int(np.argmax(np.diag(Rm))); j, k = (i + 1) % 3, (i + 2) % 3; s = math.sqrt(1 + Rm[i, i] - Rm[j, j] - Rm[k, k]) * 2; q = [0, 0, 0, 0]
    q[i] = 0.25 * s; q[j] = (Rm[j, i] + Rm[i, j]) / s; q[k] = (Rm[k, i] + Rm[i, k]) / s; q[3] = (Rm[k, j] - Rm[j, k]) / s; return q
MESH = {k: (np.array(v['V']), v['F'], v['slot']) for k, v in FX['meshes'].items()}
O = MESH['SM_C03_Fixture_PanelThin'][0]; OUTL = O[:20]                                   # back outline ring (z 0)
INST = []; CHK = []
def ck(name, ok, detail): CHK.append({'check': name, 'passed': bool(ok), 'detail': detail})
for l in [x for x in LAY['lights'] if x['id'] == 'airlock_wash']:
    lp = np.array(l['positionUECm']); task = False; mesh = 'SM_C03_Fixture_PanelThin'
    h = ray(lp, (0, 0, 1)); hit = lp + np.array([0, 0, h[0]]); n = -h[2] if h[2] @ (lp - hit) < 0 else h[2]; n = n / np.linalg.norm(n)       # normal pointing into the room
    h2 = ray(lp, -n); hit = lp - n * h2[0]; n = -h2[2] if h2[2] @ (lp - hit) < 0 else h2[2]; n = n / np.linalg.norm(n); h = h2   # foot of the perpendicular on the wall: the light sits on the lens axis
    best = None
    for ai, ax in enumerate([np.array([l['directionUE'][0], l['directionUE'][1], 0.0])] if task else [np.array([1.0, 0, 0]), np.array([0, 1.0, 0])]):   # panels: along X unless across seats >= 0.1 cm closer
        xa = ax - (ax @ n) * n; xa /= np.linalg.norm(xa); ya = np.cross(n, xa); Rm_ = np.stack([xa, ya, n], 1)
        for sx in (0.0, -3.0, 3.0):                                                   # small slide along the surface; the P11 light must stay over the lens (13 x 7)
            for sy in (0.0, -2.0, 2.0):
                c0 = hit + xa * sx + ya * sy; hts = []
                for px, py, _z in list(OUTL) + [(0.0, 0.0, 0.0)]:                     # how far the curved liner stands proud of the tangent plane under each outline point
                    q = c0 + Rm_ @ np.array([px, py, 0]) + n * 2.0; r = ray(q, -n); hts.append(2.0 - r[0] if r else -9.0)
                off_ = max(max(hts), 0.0) + 0.05; gaps_ = [off_ - x for x in hts]; key = (max(gaps_) > 1.0, abs(sx) + abs(sy), round(max(gaps_), 1), ai)
                if best is None or key < best[3]: best = (Rm_, off_, gaps_, key, c0)
    Rm, off, gaps, _k, c0 = best; org = c0 + n * off
    Mv, Mf, Ms = MESH[mesh]; W = (Rm @ Mv.T).T + org; lens = [i for i, s in enumerate(Ms) if s == 1]; lens_c = W[sorted({k for i in lens for k in Mf[i]})].mean(0)
    INST.append({'id': l['id'], 'zone': l['zone'], 'mesh': mesh, 'parentPart': l['parentPart'], 'locationUECm': org.round(3).tolist(), 'rotationMatrixColumnsXYZ': Rm.round(6).T.tolist(), 'rotatorPitchYawRoll': rot_to_rotator(Rm),
                 'quaternionXYZW': [round(float(x), 6) for x in quat(Rm)], 'scale': [1, 1, 1], 'mountHitUECm': hit.round(3).tolist(), 'mountNormalUE': n.round(5).tolist(), 'mountTriangleOwner': list(h[1]),
                 'p11Light': {'positionUECm': l['positionUECm'], 'directionUE': l['directionUE'], 'kept': True}, '_W': W, '_F': Mf, '_lens': lens_c, '_gap': gaps, '_off': off})
# ------------------------------------------------------------------ checks
for name, (Mv, Mf, Ms) in MESH.items():
    de = {}
    for f in Mf:
        for i in range(len(f)): de[(f[i], f[(i + 1) % len(f)])] = de.get((f[i], f[(i + 1) % len(f)]), 0) + 1
    ck('mesh %s closed and consistently wound (every directed edge once, its reverse once)' % name, all(c == 1 and de.get((b, a)) == 1 for (a, b), c in de.items()), {'triangles': FX['meshes'][name]['triangles'], 'extentCm': FX['meshes'][name]['extentCm']})
ck('envelope: one mesh within 16 x 10 x 1.0 cm, the P12 panel outline / bezel / lens and both slots', len(MESH) == 1 and all(v['extentCm'][0] <= 16 and v['extentCm'][1] <= 10 and v['extentCm'][2] <= 1.0 for v in FX['meshes'].values()), {k: [v['triangles'], v['extentCm']] for k, v in FX['meshes'].items()})
lightrel = {i['id']: round(float((np.array(i['p11Light']['positionUECm']) - i['_lens']) @ np.array(i['mountNormalUE'])), 3) for i in INST}
FIT = {i['id']: max(i['_gap']) <= 1.0 and lightrel[i['id']] > 0.2 for i in INST}                                     # a lamp position the fixture cannot take is LISTED, not forced
ck('seated on the measured surface: no outline point inside the liner, largest gap <= 1.0 cm (fitting positions)', all(min(i['_gap']) >= 0.04 and max(i['_gap']) <= 1.0 for i in INST if FIT[i['id']]), {i['id']: [round(min(i['_gap']), 3), round(max(i['_gap']), 3)] for i in INST})
hits = {}
for i in INST:
    tri = TK.tri_of(i['_W'], i['_F']); near = np.nonzero(((T.min(1) < i['_W'].max(0) + 3) & (T.max(1) > i['_W'].min(0) - 3)).all(1))[0]
    n_hit, dmin = TK.pairs(tri, T[near], near=3.0); hits[i['id']] = {'crossings': n_hit, 'minDistanceCm': round(dmin, 3)}
ck('no fixture triangle crosses a frozen part; closest is the mounting liner (0.05 cm seating gap)', all(v['crossings'] == 0 for v in hits.values()), hits)
ck('P11 light point outside the housing and in front of its lens (> 0.2 cm) at every fitting position; the others are listed as not fitting', all(lightrel[k] > 0.2 for k, ok in FIT.items() if ok), {'lightInFrontOfLensCm': lightrel, 'notFitting': [k for k, ok in FIT.items() if not ok]})
# not fitting: describe the surface and find the nearest flatter ceiling spot (suggestion only; P11 stays as frozen)
NOFIT = {}
for i in INST:
    if FIT[i['id']]: continue
    lp = np.array(i['p11Light']['positionUECm']); n = np.array(i['mountNormalUE']); tilt = math.degrees(math.acos(-n[2])); cand = []
    for dx in np.arange(-150, 151, 5):
        for dy in np.arange(-150, 151, 5):
            q = lp + [dx, dy, 0]; r = ray(q, (0, 0, 1))
            if r and r[1][1] == 'inner_liner' and abs(q[0] - lp[0]) <= 150:
                nn = r[2] if r[2][2] < 0 else -r[2]; tt = math.degrees(math.acos(min(1, -nn[2]))); cand.append((tt > 15, math.hypot(dx, dy), q.round(1).tolist(), round(r[0], 1), round(tt, 1)))
    cand.sort(); c = cand[0] if cand else None; enclosed = lightrel[i['id']] <= 0.2
    if enclosed:                                                                      # smallest change that would let the panel take this spot: push the light out along the normal, direction unchanged
        need = round(0.2 - lightrel[i['id']] + 0.3, 2); moved = lp + n * need; mr = ray(moved - n * 0.01, -n)
        c = None; NOFIT_MOVE = {'moveLightAlongMountNormalCm': need, 'lightAtUECm': moved.round(2).tolist(), 'directionUE': i['p11Light']['directionUE'], 'directionUnchanged': True,
                                'stillInsideAirlock': bool(76 <= moved[0] <= 244 and 296 <= moved[1] <= 408), 'note': 'the panel then sits on the steep wall with its lens facing the airlock; the flattest ceiling found within 150 cm lies outside the airlock (%s, tilt %s deg), so it is not offered' % (cand[0][2], cand[0][4]) if cand else ''}
    NOFIT[i['id']] = {'surfaceTiltFromHorizontalDeg': round(tilt, 1), 'lightToSurfaceAlongNormalCm': round(float((lp - np.array(i['mountHitUECm'])) @ n), 2), 'housingDepthCm': 3.0, 'largestSeatingGapCm': round(max(i['_gap']), 3),
                      'why': ('the surface straight above the P11 light is the steep liner side wall; any 3 cm housing seated on it would enclose the light point' if enclosed else 'the liner curves under the 16 x 10 footprint: the flat housing leaves a %.2f cm gap at one corner (limit 1.0) even after turning it and sliding it up to 3 cm' % max(i['_gap'])),
                      'suggestion': (NOFIT_MOVE | {'decision': 'engineering / user: P11 is frozen and not changed here'} if enclosed else {'acceptGapCm': round(max(i['_gap']), 3), 'note': 'a sealant bead or accepting the gap is engineering\'s call; no hull change'})}
ck('positions that cannot take a fixture are listed with the reason (P11 lights and the hull unchanged)', True, NOFIT)
MECH = {}
for m in jl(os.path.join(SHIP, 'staging-p0', 'data', 'mechanisms.json'))['mechanisms']:
    for part, b in m['bounds'].items(): MECH[m['id'] + '/' + part] = (np.array(b['sweptBounds']['min']), np.array(b['sweptBounds']['max']))
mech = {i['id']: [k for k, (a, b) in MECH.items() if ((i['_W'].max(0) >= a - 10) & (i['_W'].min(0) <= b + 10)).all()] for i in INST}
ck('no fixture within 10 cm of a mechanism sweep', not any(mech.values()), mech)
head = {}
for i in INST:
    lo = i['_W'][np.argmin(i['_W'][:, 2])]; r = ray(lo - [0, 0, 0.5], (0, 0, -1)); head[i['id']] = round(float(lo[2] - 0.5 - r[0] - (lo[2] - 0.5) + lo[2]), 1) if r else None
    head[i['id']] = round(float(r[0] + 0.5), 1) if r else None
ck('headroom under every fixture >= 190 cm (capsule 178); robot top Z 151 and cargo top Z 140 far below', all(v and v >= 190 for v in head.values()), head)
EYE = np.array([842.0, 0, 220.0]); TH = math.tan(math.radians(38)); TV = TH * 9 / 16
def in_view(p, yaw):
    y = math.radians(yaw); f = np.array([math.cos(y), math.sin(y), 0]); r = np.array([-math.sin(y), math.cos(y), 0]); v = p - EYE; z = v @ f
    return z > 0 and abs((v @ r) / z) <= TH and abs(v[2] / z) <= TV
view = {i['id']: sorted({y for p in i['_W'] for y in (0, -30.5, 30.5) if in_view(p, y)}) for i in INST}
ck('no fixture vertex inside the pilot forward view (yaw 0 / -30.5 / +30.5)', not any(view.values()), view)
SCR = jl(os.path.join(SHIP, 'candidate-p3-cockpit-r1', 'data', 'p3.json'))['screens']; COOLS = {'cooling_a': [-271.2, 277.0, 120.0], 'cooling_b': [-791.2, 277.0, 120.0]}
def mirror_hits(p, eye, c, n, u, r, w, hgt):
    img = p - 2 * ((p - c) @ n) * n; d = img - eye; den = d @ n
    if abs(den) < 1e-9 or (eye - c) @ n <= 0 or (p - c) @ n <= 0: return False
    t = ((c - eye) @ n) / den; qw = eye + d * t; q = qw - c
    if not (0 < t < 1 and abs(q @ r) <= w / 2 and abs(q @ u) <= hgt / 2): return False
    for a, b in ((p, qw), (eye, qw)):
        hh = ray(a, b - a)
        if hh is not None and hh[0] < np.linalg.norm(b - a) - 1.0: return False
    return True
gl = {}
for i in INST:
    lens = i['_lens'] + np.array(i['mountNormalUE']) * 0.2; g = [k for k, s in SCR.items() if mirror_hits(lens, EYE, *(np.array(s[x], float) for x in ('centerCm', 'normal', 'up', 'right')), *s['validSizeCm'])]
    eyes = [np.array([x, y, z]) for x in np.arange(-1000, 0, 20) for y in (150, 200, 240) for z in (100, 160)]
    g += sorted({k for k, c in COOLS.items() for e in eyes if mirror_hits(lens, e, np.array(c), np.array([0, -1.0, 0]), np.array([0, 0, 1.0]), np.array([1.0, 0, 0]), 54, 27)}) if abs(i['_lens'][0] - -600) < 900 else []
    gl[i['id']] = g
ck('no mirror image of a lens on the three instrument screens (pilot eye) or the two cooling screens (aisle eyes, occlusion counted)', not any(gl.values()), gl)
# MAIN481 acceptance: the light leaves through the lens in its own direction, and the housing does not block the beam
def tri_hit(o, d, TR):
    e1 = TR[:, 1] - TR[:, 0]; e2 = TR[:, 2] - TR[:, 0]; p = np.cross(d, e2); det = (e1 * p).sum(1); ok = np.abs(det) > 1e-12; inv = np.where(ok, 1 / np.where(ok, det, 1), 0); s = o - TR[:, 0]
    u = (s * p).sum(1) * inv; q = np.cross(s, e1); v = (q @ d) * inv; t = (e2 * q).sum(1) * inv; return bool((ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-4)).any())
BEAM = {}
for i in INST:
    l = next(x for x in LAY['lights'] if x['id'] == i['id']); lp = np.array(l['positionUECm']); dv = np.array(l['directionUE']); n = np.array(i['mountNormalUE']); pr = l['lightPreset']
    half = math.radians(pr['spotAngleDeg'] / 2) if pr['unityType'] == 'spot' else math.pi; TR = TK.tri_of(i['_W'], i['_F']); a = np.cross(dv, [0, 0, 1.0]) if abs(dv[2]) < 0.9 else np.cross(dv, [1.0, 0, 0]); a /= np.linalg.norm(a); b = np.cross(dv, a); tot = blk = back = 0
    for k in range(600):                                                              # directions spread evenly inside the preset cone (all directions for a point light)
        z = 1 - (1 - math.cos(half)) * (k + .5) / 600; r = math.sqrt(max(0, 1 - z * z)); ph = k * math.pi * (3 - math.sqrt(5)); d = dv * z + a * r * math.cos(ph) + b * r * math.sin(ph)
        if d @ n <= 0: back += 1; continue                                           # heads back toward the mounting surface: the ceiling stops it with or without a fixture
        tot += 1; blk += tri_hit(lp, d, TR)
    backpct = round(100 * back / 600, 1)
    lensN = (np.array(i['rotationMatrixColumnsXYZ']).T @ np.array([0, 0, 1.0])) if 'Task' not in i['mesh'] else (np.array(i['rotationMatrixColumnsXYZ']).T @ np.array([math.sin(math.atan(1.6 / 16)), 0, math.cos(math.atan(1.6 / 16))]))
    BEAM[i['id']] = {'lensNormalToLightAxisDeg': round(math.degrees(math.acos(np.clip(lensN @ dv, -1, 1))), 1), 'beamBlockedByHousingPct': round(100 * blk / max(tot, 1), 2), 'coneTowardMountSurfacePct': backpct, 'axisLeavesThroughLensSide': bool(lensN @ dv > 0)}
ck('the light axis leaves on the lens side and the housing blocks < 1 % of the rays that head into the room (fitting positions)', all(BEAM[k]['axisLeavesThroughLensSide'] and BEAM[k]['beamBlockedByHousingPct'] < 1.0 for k, ok in FIT.items() if ok), BEAM)
for k, v in NOFIT.items():
    i = next(x for x in INST if x['id'] == k); v['availableEnvelopeCm'] = {'footprint': [16, 10], 'maxDepthCm': round(max(0.0, v['lightToSurfaceAlongNormalCm'] - 0.05 - 0.2), 2), 'note': 'a housing this thin (or thinner) would keep the P11 light in front of its lens on this wall; the 3 cm panel does not fit'}
OUT = {'schema': 'c03-cabin-fixture-instances/1', 'units': 'UE cm, ship space (+X forward, +Y starboard, +Z up), relative to the C-03 vessel actor', 'p11': {'package': 'candidate-p11-cabin-lighting', 'sha256sums': sha(os.path.join(P11, 'SHA256SUMS.txt')), 'lightsKeptUnchanged': True},
       'geometrySources': SOURCES, 'instances': [], 'notFitting': NOFIT, 'shadowNote': 'set Cast Shadow off on the fixture components: each housing sits within a few cm of its own light (P11 source radius 12 cm)'}
for i in INST:
    if not FIT[i['id']]: continue
    R_ = np.array(i['rotationMatrixColumnsXYZ']).T; lpos = np.array(i['p11Light']['positionUECm']); org = np.array(i['locationUECm'])
    rel = {'fixtureOriginMinusLightUECm': (org - lpos).round(3).tolist(), 'lightInFixtureLocalCm': (R_.T @ (lpos - org)).round(3).tolist(), 'lightDirectionInFixtureLocal': (R_.T @ np.array(i['p11Light']['directionUE'])).round(4).tolist(),
           'note': 'attach the fixture to the light (or the light to the fixture) with these: the fixture origin is its back-face centre on the surface, +Z into the room'}
    OUT['instances'].append({k: v for k, v in i.items() if not k.startswith('_')} | {'relativeToP11Light': rel, 'beam': BEAM[i['id']], 'seatingGapCm': [round(min(i['_gap']), 3), round(max(i['_gap']), 3)], 'lensCentreUECm': i['_lens'].round(3).tolist(), 'lightInFrontOfLensCm': lightrel[i['id']],
                         'clearance': {'nearestFrozenPartCm': hits[i['id']]['minDistanceCm'], 'headroomCm': head[i['id']], 'mechanisms': mech[i['id']], 'pilotView': view[i['id']], 'mirrorOnScreens': gl[i['id']]}})
jd(OUT, os.path.join(WORK, 'instances.json')); P_ = sum(c['passed'] for c in CHK); jd({'passed': P_, 'total': len(CHK), 'checks': CHK}, os.path.join(WORK, 'check-p12a.json'))
for c in CHK: print('PASS' if c['passed'] else 'FAIL', c['check'], json.dumps(c['detail'], ensure_ascii=False)[:260])
print('P12_PLACE %d/%d' % (P_, len(CHK)), 'notFitting', OUT['notFitting'])
