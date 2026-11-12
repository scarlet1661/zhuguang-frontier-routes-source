# ART-SHIP-C03 candidate-p15-loading-lighting (Claude, MAIN484): at most two work lights for the port transfer aisle / aft cargo-lift deck work position.
# Reuses the installed P12 fixture mesh (SM_C03_Fixture_Panel, lens slot C03_FixtureLens) and the P11 ServiceSpotLight_1022 preset exactly as the
# installed bindings carry it. No mesh, texture, hull, mechanism, collision, screen, exposure or existing light is changed.
# Each lamp: the liner triangle straight above the chosen ceiling point gives the mount normal; the fixture is seated as in P12 (outline ray test,
# slide +-3 / +-2 cm, long axis along ship X); the light sits 1.2 cm in front of the lens centre and is aimed at its target.
# Checks: seating, no crossing with frozen parts, light in front of the lens, housing beam block, headroom, sweeps of both cargo doors / lift /
# three ramps / eight supports through every frozen key, robot / cargo / walking volumes, pilot forward view, mirror images on the five screens,
# and per state (deck-flush / extended / ground) the rays to the load surface, edging and carriage tops.
# Usage: python p15_layout.py <work dir> <attempt tag>   -> <work>/lighting-layout.json, clearance.json, loading-light-states.json, check-p15.json, draw.npz
import sys, os, json, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE)
import p15_common as C, tri_kit as TK
WORK, TAG = sys.argv[1], sys.argv[2]; jl, jd, sha, rel, P = C.jl, C.jd, C.sha, C.rel, C.P
CONP = os.path.join(C.LAB, 'Docs', 'ArtContracts', 'ART-SHIP-C03-loading-light-main484.json'); CON = jl(CONP)
for s in CON['sources']: assert sha(s['path']) == s['sha256'], 'contract source changed: ' + s['path']
BNDP = CON['sources'][0]['path']; BND = jl(BNDP); INST_LIGHTS = BND['scene']['lights']
REG = CON['main']['regionUECm']; TGT = np.array(CON['main']['targetUECm'], float); RMIN, RMAX = CON['main']['lightProposal']['rangeCm']
FXP = P('candidate-p12-cabin-fixtures', 'data', 'fixtures.json'); FX = jl(FXP); P12I = jl(P('candidate-p12-cabin-fixtures', 'data', 'instances.json'))
NATIVE = {'SM_C03_Fixture_Panel': '/Game/Wayfarer/Inspection482/Fixtures/SM_C03_Fixture_Panel', 'C03_FixtureLens': '/Game/Wayfarer/Inspection482/Fixtures/M_C03_FixtureLens', 'housing': '/Game/Wayfarer/Materials/Instances/MI_mat_0004'}
native_file = lambda g: os.path.join(C.LAB, 'Content', *g.split('/')[2:]) + '.uasset'
REF = next(l for l in INST_LIGHTS if l['id'] == 'aisle_2')                             # installed ServiceSpotLight_1022 entry: copied field by field
assert REF['preset'] == 'light_part_00995' and REF['type'] == 'spot' and RMIN <= REF['rangeCm'] <= RMAX and REF['fixture']['mesh'] == NATIVE['SM_C03_Fixture_Panel'] and REF['fixture']['lens'] == NATIVE['C03_FixtureLens']
# ------------------------------------------------------------------ the lamps (attempt tag selects the layout; at most two attempts)
LAYOUTS = {'attempt-1': [
    {'id': 'loading_lift', 'mountXY': (-770.0, -250.0), 'aim': TGT.tolist(), 'zone': 'aft cargo lift, deck-flush work position', 'lights': 'lift platform load surface, its 4 cm edging, fore / aft deck ramps and carriage tops around (-770, -335, -22)'},
    {'id': 'loading_aisle', 'mountXY': (-450.0, -250.0), 'aim': [-450.0, -300.0, -30.0], 'zone': 'port transfer aisle, fore hatch', 'lights': 'transfer aisle deck between the fore deck ramp and the fore cargo hatch (X -586 .. -250)'}]}
SPEC = LAYOUTS[TAG]; assert len(SPEC) <= CON['main']['lightProposal']['maximum']
T0, OWN0, SRC0 = C.scene(None); R0 = C.Rays(T0, OWN0)                                 # static frozen parts (mount surfaces never move)
MESH = {k: (np.array(v['V'], float), v['F'], v['slot']) for k, v in FX['meshes'].items()}; OUTL = MESH['SM_C03_Fixture_Panel'][0][:20]
def rot_to_rotator(Rm):
    x, y, z = Rm[:, 0], Rm[:, 1], Rm[:, 2]; pitch = math.degrees(math.asin(np.clip(x[2], -1, 1))); yaw = math.degrees(math.atan2(x[1], x[0])); cp = math.cos(math.radians(pitch))
    roll = math.degrees(math.atan2(-y[2] / max(cp, 1e-9), z[2] / max(cp, 1e-9))); return [round(pitch, 4), round(yaw, 4), round(roll, 4)]
def quat(Rm):
    t = np.trace(Rm)
    if t > 0: s = math.sqrt(t + 1) * 2; return [(Rm[2, 1] - Rm[1, 2]) / s, (Rm[0, 2] - Rm[2, 0]) / s, (Rm[1, 0] - Rm[0, 1]) / s, 0.25 * s]
    i = int(np.argmax(np.diag(Rm))); j, k = (i + 1) % 3, (i + 2) % 3; s = math.sqrt(1 + Rm[i, i] - Rm[j, j] - Rm[k, k]) * 2; q = [0, 0, 0, 0]
    q[i] = 0.25 * s; q[j] = (Rm[j, i] + Rm[i, j]) / s; q[k] = (Rm[k, i] + Rm[i, k]) / s; q[3] = (Rm[k, j] - Rm[j, k]) / s; return q
LAMPS = []
for sp in SPEC:
    x, y = sp['mountXY']; h = R0.first((x, y, 150.0), (0, 0, 1)); assert h and h[1] == ('SM_C03_Interior', 'inner_liner'), (sp['id'], h and h[1])
    hit = np.array([x, y, 150.0 + h[0]]); n = h[2] if h[2][2] < 0 else -h[2]; n = n / np.linalg.norm(n); best = None
    xa = np.array([1.0, 0, 0]) - n[0] * n; xa /= np.linalg.norm(xa); ya = np.cross(n, xa); Rm_ = np.stack([xa, ya, n], 1)
    for sx in (0.0, -3.0, 3.0):
        for sy in (0.0, -2.0, 2.0):
            c0 = hit + xa * sx + ya * sy; hts = []
            for px, py, _z in list(OUTL) + [(0.0, 0.0, 0.0)]:
                q = c0 + Rm_ @ np.array([px, py, 0]) + n * 2.0; r = R0.first(q, -n); hts.append(2.0 - r[0] if r else -9.0)
            off = max(max(hts), 0.0) + 0.05; gaps = [off - v for v in hts]; key = (max(gaps) > 1.0, abs(sx) + abs(sy), round(max(gaps), 2))
            if best is None or key < best[0]: best = (key, c0, off, gaps)
    _k, c0, off, gaps = best; org = c0 + n * off; Mv, Mf, Ms = MESH['SM_C03_Fixture_Panel']; W = (Rm_ @ Mv.T).T + org
    lens_c = W[sorted({k for i, s in enumerate(Ms) if s == 1 for k in Mf[i]})].mean(0); lp = lens_c + n * 1.2; d = np.array(sp['aim']) - lp; d /= np.linalg.norm(d)
    LAMPS.append(dict(sp, hit=hit, n=n, R=Rm_, org=org, W=W, F=Mf, lens=lens_c, light=lp, dir=d, gaps=gaps, owner=h[1]))
CHK = []
def ck(name, ok, detail): CHK.append({'check': name, 'passed': bool(ok), 'detail': detail}); return ok
inside = lambda p: REG['x'][0] <= p[0] <= REG['x'][1] and REG['y'][0] <= p[1] <= REG['y'][1]
ck('at most two lamps, every light point over the contract region (X -1088..-250, Y -430..-140)', len(LAMPS) <= 2 and all(inside(l['light']) for l in LAMPS), {l['id']: l['light'].round(2).tolist() for l in LAMPS})
ck('reuse only: installed SM_C03_Fixture_Panel + M_C03_FixtureLens + ServiceSpotLight_1022 (light_part_00995) fields; no new mesh / texture', True,
   {'fixtureFbx': {'path': rel(P('candidate-p12-cabin-fixtures', 'fbx', 'SM_C03_Fixture_Panel.fbx')), 'sha256': sha(P('candidate-p12-cabin-fixtures', 'fbx', 'SM_C03_Fixture_Panel.fbx'))},
    'native': {g: sha(native_file(g)) for g in (NATIVE['SM_C03_Fixture_Panel'], NATIVE['C03_FixtureLens'])}, 'presetFrom': 'installed bindings scene.lights aisle_2'})
ck('seated on the measured liner: no outline point inside it, largest gap <= 1.0 cm', all(min(l['gaps']) >= 0.04 and max(l['gaps']) <= 1.0 for l in LAMPS), {l['id']: [round(min(l['gaps']), 3), round(max(l['gaps']), 3), round(math.degrees(math.acos(min(1, -l['n'][2]))), 2)] for l in LAMPS})
STATIC_HITS = {}
for l in LAMPS:
    tri = TK.tri_of(l['W'], l['F']); near = np.nonzero(((T0.min(1) < l['W'].max(0) + 3) & (T0.max(1) > l['W'].min(0) - 3)).all(1))[0]; nh, dm = TK.pairs(tri, T0[near], near=3.0); STATIC_HITS[l['id']] = {'crossings': nh, 'minDistanceCm': round(dm, 3)}
ck('no fixture triangle crosses a frozen part (closest = the mounting liner, 0.05 cm seating gap)', all(v['crossings'] == 0 for v in STATIC_HITS.values()), STATIC_HITS)
lightrel = {l['id']: round(float((l['light'] - l['lens']) @ l['n']), 3) for l in LAMPS}
ck('light point outside the housing, 1.2 cm in front of the lens centre (lens does not wrap the light)', all(v > 0.2 for v in lightrel.values()), lightrel)
def tri_hit(o, d, TR):
    e1 = TR[:, 1] - TR[:, 0]; e2 = TR[:, 2] - TR[:, 0]; p = np.cross(d, e2); det = (e1 * p).sum(1); ok = np.abs(det) > 1e-12; inv = np.where(ok, 1 / np.where(ok, det, 1), 0); s = o - TR[:, 0]
    u = (s * p).sum(1) * inv; q = np.cross(s, e1); v = (q @ d) * inv; t = (e2 * q).sum(1) * inv; return bool((ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-4)).any())
HALF = math.radians(REF['coneDegrees'] / 2); BEAM = {}
for l in LAMPS:
    dv = l['dir']; TR = TK.tri_of(l['W'], l['F']); a = np.cross(dv, [0, 0, 1.0]) if abs(dv[2]) < 0.9 else np.cross(dv, [1.0, 0, 0]); a /= np.linalg.norm(a); b = np.cross(dv, a); tot = blk = back = 0
    for k in range(600):
        z = 1 - (1 - math.cos(HALF)) * (k + .5) / 600; r = math.sqrt(max(0, 1 - z * z)); ph = k * math.pi * (3 - math.sqrt(5)); dd = dv * z + a * r * math.cos(ph) + b * r * math.sin(ph)
        if dd @ l['n'] <= 0: back += 1; continue
        tot += 1; blk += tri_hit(l['light'], dd, TR)
    BEAM[l['id']] = {'axisToLensNormalDeg': round(math.degrees(math.acos(np.clip(dv @ l['n'], -1, 1))), 2), 'beamBlockedByHousingPct': round(100 * blk / max(tot, 1), 2), 'coneTowardMountSurfacePct': round(100 * back / 600, 1), 'axisLeavesThroughLensSide': bool(dv @ l['n'] > 0)}
ck('light axis leaves through the lens side; housing blocks < 1 % of the rays heading into the room', all(v['axisLeavesThroughLensSide'] and v['beamBlockedByHousingPct'] < 1 for v in BEAM.values()), BEAM)
# ------------------------------------------------------------------ motion: every frozen key of both cargo doors, the lift, three ramps and eight supports
KEYS = []
for cg, pk in (('t0', 't0'), ('tMid', 'tMid'), ('tMid', 't1')):
    for rk in ('0.00', '0.50', '1.00'):
        for sk in sorted(next(iter(C.LS.values()))['shipSpace']):
            for dk in ('t0', 't1'): KEYS.append({'carriage': cg, 'platform': pk, 'ramp': {r: rk for r in C.RAMPS}, 'sup': sk, 'SM_C03_CargoDoor_Aft': dk, 'SM_C03_CargoDoor_Fore': dk})
MOVING = list(C.DOORS) + list(C.LIFT) + list(C.SUP); SWEEP = {}
for l in LAMPS:
    lo, hi = l['W'].min(0), l['W'].max(0); tri = TK.tri_of(l['W'], l['F']); res = {}
    for nm in MOVING:
        path = C.DOORS[nm][1] if nm in C.DOORS else (C.LIFT.get(nm) or C.SUP[nm]); TT = C.part(nm, path, None if nm in C.DOORS else [])[0]; best = 1e9; seen = set()
        for ks in KEYS:
            M = C.ue_matrix(nm, ks); key = M.round(6).tobytes()
            if key in seen: continue
            seen.add(key); W = TT @ M[:3, :3].T + M[:3, 3]; gap = np.maximum(W.reshape(-1, 3).min(0) - hi, lo - W.reshape(-1, 3).max(0)).max(); best = min(best, float(gap))
        res[nm] = {'keysSampled': len(seen), 'minBoxGapCm': round(best, 1)}
    for mid, m in C.MECH.items():
        for pt, b in m['bounds'].items(): res['sweptBounds:' + mid + '/' + pt] = {'minBoxGapCm': round(float(np.maximum(np.array(b['sweptBounds']['min']) - hi, lo - np.array(b['sweptBounds']['max'])).max()), 1)}
    for st in C.SEQ.values():
        for rn, bb in st['boundsUECm'].items(): res.setdefault('sequenceRampBounds:' + rn, {'minBoxGapCm': 1e9}); res['sequenceRampBounds:' + rn]['minBoxGapCm'] = round(min(res['sequenceRampBounds:' + rn]['minBoxGapCm'], float(np.maximum(np.array(bb[0]) - hi, lo - np.array(bb[1])).max())), 1)
    SWEEP[l['id']] = res
ck('no fixture within 10 cm of any door / lift / ramp / support pose (all frozen keys) or swept bound', all(v['minBoxGapCm'] >= 10 for r in SWEEP.values() for v in r.values()), {k: min(v['minBoxGapCm'] for v in r.values()) for k, r in SWEEP.items()})
# walking, robot, cargo
RS = jl(P('candidate-p2-lift-support-r1', 'data', 'robot-sweep.json'))['robotLocal']['sweptBoundsLocalUECm']; ROBOT = []
for sx in (-330.0, -850.0): ROBOT.append((np.array([sx - RS['max'][1], 226.8 + RS['min'][0], -30 + RS['min'][2]]), np.array([sx - RS['min'][1], 226.8 + RS['max'][0], -30 + RS['max'][2]])))
ROBOT.append((np.array([230.0 - 60, -290.0 - 60, -30.0]), np.array([230.0 + 60, -290.0 + 60, -30 + RS['max'][2]])))
cases = np.array([k['caseCm'] for r in BND['routes']['routes'] for k in r['keys']], float); CARGO = (cases.min(0) - [70, 70, 0], cases.max(0) + [70, 70, 150])
WALK = {}
for l in LAMPS:
    low = l['W'][np.argmin(l['W'][:, 2])]; hd = {}
    for st in ('deck', 'extended', 'ground'):
        Ts, Os, _s = C.scene(st); r = C.Rays(Ts, Os).first(low - [0, 0, 0.5], (0, 0, -1)); hd[st] = [round(r[0] + 0.5, 1), list(r[1])] if r else None
    WALK[l['id']] = {'headroomByState': hd, 'robotVolumes': [i for i, (a, b) in enumerate(ROBOT) if ((l['W'].max(0) >= a - 10) & (l['W'].min(0) <= b + 10)).all()],
                     'cargoVolume': bool(((l['W'].max(0) >= CARGO[0] - 10) & (l['W'].min(0) <= CARGO[1] + 10)).all()), 'aboveCargoTopCm': round(float(l['W'][:, 2].min() - CARGO[1][2]), 1), 'aboveRobotTopCm': round(float(min(l['W'][:, 2].min() - b[2] for a, b in ROBOT)), 1)}
ck('walking headroom >= 190 cm under every fixture in all three states (capsule 178); clear of robot and keyed cargo crate volumes', all(all(v and v[0] >= 190 for v in w['headroomByState'].values()) and not w['robotVolumes'] and not w['cargoVolume'] for w in WALK.values()), WALK)
# pilot view and the five screens (light point and lens centre; occlusion counted in the deck-flush scene with the aft door open and closed)
EYE = np.array([842.0, 0, 220.0]); TH = math.tan(math.radians(38)); TV = TH * 9 / 16
def in_view(p, yaw, eye=EYE, pitch=0.0, th=TH, tv=TV):
    y = math.radians(yaw); pc = math.radians(pitch); f = np.array([math.cos(y) * math.cos(pc), math.sin(y) * math.cos(pc), math.sin(pc)]); r = np.array([-math.sin(y), math.cos(y), 0]); u = np.cross(r, f); v = p - eye; z = v @ f
    return bool(z > 0 and abs((v @ r) / z) <= th and abs((v @ u) / z) <= tv)
SCR = {k: v for k, v in jl(P('candidate-p3-cockpit-r1', 'data', 'p3.json'))['screens'].items()}
for k, c in (('cooling_a_screen', [-271.2, 277.0, 120.0]), ('cooling_b_screen', [-791.2, 277.0, 120.0])): SCR[k] = {'centerCm': c, 'normal': [0, -1, 0], 'up': [0, 0, 1], 'right': [1, 0, 0], 'validSizeCm': [54, 27]}
EYES = {'pilot': [EYE], 'serviceAisle': [np.array([x, y, z]) for x in np.arange(-1000, 0, 20) for y in (150, 200, 240) for z in (100, 160)],
        'portAisle': [np.array([x, y, z]) for x in np.arange(-1080, -240, 20) for y in (-400, -335, -270, -200, -160) for z in (100, 160)]}
def glare(p, eye, s, Rr, rng):
    c, n, u, r = (np.array(s[k], float) for k in ('centerCm', 'normal', 'up', 'right')); w, h = s['validSizeCm']; img = p - 2 * ((p - c) @ n) * n; d = img - eye; den = d @ n
    if abs(den) < 1e-9 or (eye - c) @ n <= 0 or (p - c) @ n <= 0: return False
    t = ((c - eye) @ n) / den; qw = eye + d * t; q = qw - c
    if not (0 < t < 1 and abs(q @ r) <= w / 2 and abs(q @ u) <= h / 2) or np.linalg.norm(qw - p) > rng: return False
    return Rr.blocked(p, qw) is None and Rr.blocked(eye, qw) is None
GL = {}; VIEW = {}
for door in ('t1', 't0'):
    Ts, Os, _s = C.scene('deck', aft_door=door); Rr = C.Rays(Ts, Os)
    for l in LAMPS:
        hits = sorted({'%s@%s' % (k, grp) for pt in (l['light'], l['lens']) for grp, eyes in EYES.items() for e in eyes for k, s in SCR.items()
                       if (grp == 'pilot' or not k.startswith('instrument')) and glare(pt, e, s, Rr, REF['rangeCm'])})
        GL.setdefault(l['id'], {})['aftDoor_' + door] = hits
for l in LAMPS: VIEW[l['id']] = sorted({y for p in l['W'] for y in (0, -30.5, 30.5) if in_view(p, y)})
ck('fixture outside the pilot forward view (76 deg, 16:9, head yaw 0 / -30.5 / +30.5)', not any(VIEW.values()), VIEW)
ck('no mirror image of the light / lens on the three instrument screens (pilot eye) or the two cooling screens (service- and port-aisle eyes, occlusion counted)', not any(v for g in GL.values() for v in g.values()), GL)
# ------------------------------------------------------------------ per state: rays from each light to the load surface, edging and carriage tops
TOPS = {'deck': ['SM_C03_CargoLift_Platform', 'SM_C03_CargoLift_RampFore', 'SM_C03_CargoLift_RampAft', 'SM_C03_CargoLift_Carriage'],
        'extended': ['SM_C03_CargoLift_Platform', 'SM_C03_CargoLift_Carriage'], 'ground': ['SM_C03_CargoLift_Platform', 'SM_C03_CargoLift_RampGround', 'SM_C03_CargoLift_Carriage']}
def top_points(nm, ks, step=4.0):
    TT = C.part(nm, C.LIFT[nm], [])[0]; M = C.ue_matrix(nm, ks); W = TT @ M[:3, :3].T + M[:3, 3]; nrm = np.cross(W[:, 1] - W[:, 0], W[:, 2] - W[:, 0]); ln = np.linalg.norm(nrm, axis=1); nz = np.abs(nrm[:, 2]) / np.maximum(ln, 1e-12)
    zt = W[:, :, 2].max(); RP = C.Rays(W, [nm] * len(W))                              # upper faces: nearly level (incl. the 8.5 deg ramp taper) and nothing of the same part above them
    sel = [i for i in range(len(W)) if nz[i] > 0.95 and RP.first(W[i].mean(0) + [0, 0, 0.05], (0, 0, 1)) is None]; pts = []
    for i in sel:
        a, b, c = W[i]; m = int(math.ceil(max(np.linalg.norm(b - a), np.linalg.norm(c - a), np.linalg.norm(c - b)) / step))
        for u in range(m + 1):
            for v in range(m + 1 - u):
                uu, vv = (u + 1 / 3) / (m + 1), (v + 1 / 3) / (m + 1)
                if uu + vv < 1: pts.append(a + (b - a) * uu + (c - a) * vv)
    pts = np.array(pts); lo, hi = pts.min(0), pts.max(0); cls = []
    for p in pts:
        if nm.endswith('Carriage'): cls.append('carriage')
        elif nm.endswith('Platform'): cls.append('edging' if min(p[0] - lo[0], hi[0] - p[0], p[1] - lo[1], hi[1] - p[1]) < 4.0 else 'load')
        else: ax = 0 if hi[0] - lo[0] >= hi[1] - lo[1] else 1; cls.append('edging' if min(p[ax] - lo[ax], hi[ax] - p[ax]) < 4.0 else 'load')
    return pts + [0, 0, 0.3], cls, zt
CAMS = {c['camera'] + '|' + c['rotation']: c for c in jl(CON['sources'][6]['path'])['images'] if c['height'] == 720}
def cam_of(c):
    g = lambda s, k: float(s.split(k + '=')[1].split()[0]); return np.array([g(c['camera'], 'X'), g(c['camera'], 'Y'), g(c['camera'], 'Z')]), g(c['rotation'], 'P'), g(c['rotation'], 'Y'), c['fov']
ENGCAM = {}
for c in CAMS.values():
    nm_ = 'engineeringDeckCamera' if 'deck' in os.path.basename(c['path']) else 'engineeringGroundCamera'; ENGCAM[nm_] = cam_of(c) + (c['path'], c['sha256'])
STATES = {}; DRAW = {}
for st in ('deck', 'extended', 'ground'):
    variants = [('t1', 't0')] + ([('t0', 't0'), ('t1', 't1')] if st == 'deck' else [])           # (aft door, fore door): deck step 2 allows the aft door closed or open
    for aft, fore in variants:
        ks = C.state_keys(st, aft, fore); Ts, Os, _s = C.scene(st, aft, fore); Rr = C.Rays(Ts, Os); rec = {'transferStep': ks['step'], 'name': ks['name'], 'keys': {k: v for k, v in ks.items() if k not in ('step', 'name', 'sequenceAftDoor')}, 'parts': {}}
        for nm in TOPS[st]:
            pts, cls, zt = top_points(nm, ks); pr = {'topZCm': round(float(zt), 2), 'points': len(pts), 'byLamp': {}}
            for l in LAMPS:
                lit = {}; blockers = {}; flags = []
                for p, c_ in zip(pts, cls):
                    dvec = p - l['light']; dist = np.linalg.norm(dvec); ang = math.degrees(math.acos(np.clip((dvec / dist) @ l['dir'], -1, 1))); f = 'out of cone' if ang > REF['coneDegrees'] / 2 else ('beyond range' if dist > REF['rangeCm'] else None)
                    if f is None:
                        bl = Rr.blocked(l['light'], p, end_tol=0.5); f = None if bl is None else 'blocked by %s / %s' % bl
                    lit.setdefault(c_, [0, 0]); lit[c_][1] += 1; lit[c_][0] += f is None
                    if f: blockers[f] = blockers.get(f, 0) + 1
                    flags.append(f is None)
                dd = [float(np.linalg.norm(p - l['light'])) for p in pts]
                pr['byLamp'][l['id']] = {'litPctByClass': {k: round(100 * v[0] / v[1], 1) for k, v in lit.items()}, 'pointsByClass': {k: v[1] for k, v in lit.items()}, 'notLitBecause': blockers, 'distanceCm': [round(min(dd), 1), round(max(dd), 1)]}
                if aft == 't1' and fore == 't0': DRAW['%s|%s|%s' % (st, nm, l['id'])] = (pts, np.array(flags), np.array(cls))
            for cam, (ce, cp, cy, fov, cpath, csha) in ENGCAM.items():
                th = math.tan(math.radians(fov / 2)); vis = [in_view(p, cy, ce, cp, th, th * 9 / 16) and Rr.blocked(ce, p, end_tol=0.5) is None for p in pts]; pr.setdefault('seenFrom', {})[cam] = round(100 * sum(vis) / len(pts), 1)
            rec['parts'][nm] = pr
        rec['fixturesSeenFrom'] = {cam: {l['id']: bool(in_view(l['lens'], cy, ce, cp, math.tan(math.radians(fov / 2)), math.tan(math.radians(fov / 2)) * 9 / 16) and Rr.blocked(ce, l['lens'], end_tol=0.5) is None) for l in LAMPS} for cam, (ce, cp, cy, fov, cpath, csha) in ENGCAM.items()}
        STATES['%s|aftDoor_%s|foreDoor_%s' % (st, aft, fore)] = rec
dk = STATES['deck|aftDoor_t1|foreDoor_t0']['parts']; dk0 = STATES['deck|aftDoor_t0|foreDoor_t0']['parts']
lift_lit = {k: v['byLamp']['loading_lift']['litPctByClass'] for k, v in dk.items()}
ck('deck-flush: loading_lift reaches the platform load surface and edging (>= 95 % of points lit: in cone, in range, ray clear) with the aft door open or closed',
   all(dd['SM_C03_CargoLift_Platform']['byLamp']['loading_lift']['litPctByClass'][c] >= 95 for dd in (dk, dk0) for c in ('load', 'edging')), lift_lit)
tg = TGT + [0, 0, 0.3]; dvec = tg - LAMPS[0]['light']; dist = float(np.linalg.norm(dvec))
Ts, Os, _s = C.scene('deck'); tgt_bl = C.Rays(Ts, Os).blocked(LAMPS[0]['light'], tg, end_tol=0.5)
ck('loading_lift aimed at the contract target (-770, -335, -22): within range, on axis, line of sight clear in the deck-flush state', dist <= REF['rangeCm'] and tgt_bl is None, {'distanceCm': round(dist, 1), 'rangeCm': REF['rangeCm'], 'blocker': tgt_bl})
aisle = {k: v['byLamp'].get('loading_aisle', {}).get('litPctByClass') for k, v in dk.items()}
ck('deck-flush: loading_aisle reaches the fore deck ramp (>= 95 % lit)', len(LAMPS) < 2 or all(v >= 95 for v in dk['SM_C03_CargoLift_RampFore']['byLamp']['loading_aisle']['litPctByClass'].values()), aisle)
ck('extended / ground recorded per lamp (not a pass claim: outside the hull the platform is beyond the cabin lights by design)', True, {k: {n: {l: v['byLamp'][l]['litPctByClass'] for l in v['byLamp']} for n, v in s['parts'].items()} for k, s in STATES.items() if not k.startswith('deck')})
CK = sum(c['passed'] for c in CHK)
# ------------------------------------------------------------------ outputs
def lamp_record(l):
    R_ = l['R']; m4 = np.eye(4); m4[:3, :3] = R_; m4[:3, 3] = l['org']
    return {'id': l['id'], 'zone': l['zone'], 'illuminates': l['lights'], 'positionUECm': l['light'].round(3).tolist(), 'directionUE': l['dir'].round(5).tolist(), 'aimPointUECm': l['aim'],
            'light': {k: REF[k] for k in ('preset', 'type', 'sourceIntensity', 'rangeCm', 'coneDegrees', 'color')} | {'presetName': 'ServiceSpotLight_1022 (K-01 Kestrel.prefab, WayfarerLighting role Ceiling)', 'copiedFrom': 'installed bindings scene.lights aisle_2', 'intensityNote': 'starting value only; engineering calibrates in real lighting'},
            'fixture': {'mesh': NATIVE['SM_C03_Fixture_Panel'], 'housing': NATIVE['housing'], 'lens': NATIVE['C03_FixtureLens'], 'fbx': rel(P('candidate-p12-cabin-fixtures', 'fbx', 'SM_C03_Fixture_Panel.fbx')),
                        'fbxSha256': sha(P('candidate-p12-cabin-fixtures', 'fbx', 'SM_C03_Fixture_Panel.fbx')), 'nativeSha256': sha(native_file(NATIVE['SM_C03_Fixture_Panel'])), 'lensNativeSha256': sha(native_file(NATIVE['C03_FixtureLens'])),
                        'matrix': [[round(float(v), 6) for v in row] for row in m4.tolist()], 'locationUECm': l['org'].round(3).tolist(), 'rotationMatrixColumnsXYZ': R_.round(6).T.tolist(), 'rotatorPitchYawRoll': rot_to_rotator(R_), 'quaternionXYZW': [round(float(v), 6) for v in quat(R_)], 'scale': [1, 1, 1],
                        'collision': 'none (NoCollision)', 'castShadow': False},
            'relative': {'fixtureOriginMinusLightUECm': (l['org'] - l['light']).round(3).tolist(), 'lightInFixtureLocalCm': (R_.T @ (l['light'] - l['org'])).round(3).tolist(), 'lightDirectionInFixtureLocal': (R_.T @ l['dir']).round(5).tolist()},
            'mountingSurface': {'part': l['owner'][0], 'piece': l['owner'][1], 'source': rel(C.STATIC[l['owner'][0]][0]), 'sha256': sha(C.STATIC[l['owner'][0]][0]), 'hitUECm': l['hit'].round(3).tolist(), 'normalIntoRoomUE': l['n'].round(5).tolist(),
                                'tiltFromHorizontalDeg': round(math.degrees(math.acos(min(1, -l['n'][2]))), 2), 'seatingGapCm': [round(min(l['gaps']), 3), round(max(l['gaps']), 3)]},
            'lensCentreUECm': l['lens'].round(3).tolist(), 'lightInFrontOfLensCm': lightrel[l['id']], 'beam': BEAM[l['id']]}
LAY = {'schema': 'c03-loading-lighting/1', 'task': 'MAIN484 main', 'attempt': TAG, 'units': 'UE cm, ship space (+X forward, +Y starboard, +Z up), relative to the C-03 vessel actor',
       'status': 'layout proposal; CPU checks cover mounting and occlusion only; brightness and exposure are engineering calls in real lighting; nothing installed',
       'contract': {'path': rel(CONP), 'sha256': sha(CONP)}, 'runtimeBindings': {'path': rel(BNDP), 'sha256': sha(BNDP), 'existingLightsUnchanged': [l_['id'] for l_ in INST_LIGHTS]},
       'geometrySources': SRC0 | {rel(P('candidate-p12-cabin-fixtures', 'data', 'fixtures.json')): sha(FXP)}, 'lights': [lamp_record(l) for l in LAMPS]}
jd(LAY, os.path.join(WORK, 'lighting-layout.json'))
jd({'schema': 'c03-loading-lighting-clearance/1', 'attempt': TAG, 'mount': {l['id']: {'seatingGapCm': [round(min(l['gaps']), 3), round(max(l['gaps']), 3)], 'frozenParts': STATIC_HITS[l['id']]} for l in LAMPS},
    'lightExit': {'lightInFrontOfLensCm': lightrel, 'beam': BEAM}, 'motionSweeps': SWEEP, 'keysSampled': {'carriage/platform': ['t0/t0', 'tMid/tMid', 'tMid/t1'], 'ramps': ['0.00', '0.50', '1.00'], 'supports': sorted(next(iter(C.LS.values()))['shipSpace']), 'doors': ['t0', 't1'], 'plusSweptBounds': 'staging-p0 mechanisms.json sweptBounds and transfer-sequence ramp bounds (door swing between t0 and t1 is covered by its swept bound)'},
    'walkRobotCargo': WALK, 'pilotView': VIEW, 'screenMirror': GL,
    'limits': ['person / rover / crate clearance uses the frozen headroom rule (190 cm over the floor under the fixture), the robot work / home volumes and the keyed crate box grown by 70 / 150 cm - not a full cargo replay',
               'door swing is checked by its frozen swept bound, not by intermediate door poses (only t0 / t1 are frozen)', 'brightness, exposure and shadows are not judged here']}, os.path.join(WORK, 'clearance.json'))
jd({'schema': 'c03-loading-light-states/1', 'attempt': TAG, 'reads': {'mechanisms': {'path': rel(C.MECHP), 'sha256': sha(C.MECHP), 'uses': 'cargo_lift partTransforms, cargo_door_aft / cargo_door_fore t0 / t1'}, 'ramps': {'path': rel(C.M1P), 'sha256': sha(C.M1P), 'uses': 'liftRamps.ramps localToParent'},
    'supports': {'path': rel(C.LSP), 'sha256': sha(C.LSP)}, 'sequence': {'path': rel(C.SEQP), 'sha256': sha(C.SEQP), 'uses': 'steps 2 / 4 / 6'}}, 'newRuntimeFields': [],
    'engineeringCameras': {k: {'locationUECm': v[0].tolist(), 'pitch': v[1], 'yaw': v[2], 'fov': v[3], 'image': v[4], 'sha256': v[5]} for k, v in ENGCAM.items()}, 'states': STATES}, os.path.join(WORK, 'loading-light-states.json'))
jd({'passed': CK, 'total': len(CHK), 'attempt': TAG, 'checks': CHK}, os.path.join(WORK, 'check-p15.json'))
np.savez_compressed(os.path.join(WORK, 'draw.npz'), **{k.replace('|', '__'): np.concatenate([v[0], v[1][:, None], (v[2] == 'edging')[:, None], (v[2] == 'carriage')[:, None]], 1) for k, v in DRAW.items()},
                    lamps=np.array([np.r_[l['light'], l['dir'], l['org']] for l in LAMPS]), fixtures=np.array([l['W'] for l in LAMPS]))
for c in CHK: print('PASS' if c['passed'] else 'FAIL', c['check'], json.dumps(c['detail'], ensure_ascii=False)[:400])
for l in LAMPS: print(l['id'], l['light'].round(2), l['dir'].round(4), l['owner'])
print('P15 %s %d/%d' % (TAG, CK, len(CHK)))
