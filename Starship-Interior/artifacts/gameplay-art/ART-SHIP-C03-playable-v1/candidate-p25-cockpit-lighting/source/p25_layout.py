# ART-SHIP-C03 candidate-p25-cockpit-lighting (Claude, MAIN523): ONE cockpit lighting layout. Fixtures (P12 SM_C03_Fixture_Panel / _Task, no new
# mesh) are seated on the measured liner like P12 did (ray to the surface, back plane pushed out until no outline point enters the liner), and each
# light is placed in front of its own lens. Checks (exact where stated): fixture triangle vs installed triangle crossings (exact tri-tri), seating
# gaps, light in front of the lens, source sphere clear of the mounting surface, headroom, pilot view (yaw 0 / +-30), approach / stair visibility,
# mirror images of each lens on the three instrument screens (pilot eye, occlusion counted). Writes <work>/lighting-layout.json and lights.json.
# Usage: python p25_layout.py <work>
import sys, os, json, math, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as K
WORK = sys.argv[1]; SHIP = os.path.dirname(HERE); GAME = os.path.abspath(os.path.join(SHIP, '..', '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8'))
CON = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-SHIP-C03-cockpit-lighting-main523.json'); CON_SHA = '4abc1f59ea8fabdce1b3db6908ca0b804aa4bc075c0199c644472205d6aee352'
assert sha(CON) == CON_SHA, 'MAIN523 contract changed: read it again'
CT = jl(CON); SRCS = {os.path.basename(s['path']) + ('@' + s['path'].split(os.sep)[-3] if s['path'].endswith('.fbx') else ''): s for s in CT['sources']}
for s in CT['sources']: assert sha(s['path']) == s['sha256'], ('source changed', s['path'])
BASE = {l['id']: l for l in CT['baselineLights']}
# ------------------------------------------------------------------ installed geometry (opaque) + glass
P17 = os.path.join(SHIP, 'candidate-p17-cockpit-detail'); FR = jl(os.path.join(P17, 'reports', 'fbx-report.json'))['pieces']; IP = {}
for p, r in FR.items():
    for f in range(r['new']['faceStart'], r['new']['faceStart'] + r['new']['faceCount']): IP[f] = p
SRC = {'Interior': ('candidate-p22-cockpit-surfaces', 'SM_C03_Interior'), 'Closure': ('candidate-p24-cockpit-joints', 'SM_C03_CockpitClosure'), 'Deck': ('candidate-p8-interior-material', 'SM_C03_Deck'),
       'Hull': ('candidate-p18-hull-nozzles-r1', 'SM_C03_Hull'), 'Glass': ('staging-p0', 'SM_C03_Glass')}
T, OWN = [], []
for nm, (pkg, mesh) in SRC.items():
    doc = K.read(os.path.join(SHIP, pkg, 'fbx', mesh + '.fbx')); g = [n for n in doc['top'] if n.name == 'Objects'][0].one('Geometry')
    V = K.value(g.one('Vertices').props[0]).reshape(-1, 3) * [1, -1, 1]; PVI = K.value(g.one('PolygonVertexIndex').props[0]); cor = np.where(PVI < 0, -PVI - 1, PVI); ends = np.where(PVI < 0)[0]; starts = np.r_[0, ends[:-1] + 1]
    for f, (s, e) in enumerate(zip(starts, ends)):
        c = cor[s:e + 1]
        for k in range(1, len(c) - 1): T.append(V[[c[0], c[k], c[k + 1]]]); OWN.append((nm, IP.get(f, '') if nm == 'Interior' else ''))
T = np.array(T); E1 = T[:, 1] - T[:, 0]; E2 = T[:, 2] - T[:, 0]; NR = -np.cross(E1, E2); NR /= np.maximum(np.linalg.norm(NR, axis=1, keepdims=True), 1e-12)
OPAQUE = np.array([o[0] != 'Glass' for o in OWN])
def ray(o, d, opaque_only=False):
    o = np.asarray(o, float); d = np.asarray(d, float); d = d / np.linalg.norm(d); p = np.cross(d, E2); det = (E1 * p).sum(1); ok = np.abs(det) > 1e-12; inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
    s = o - T[:, 0]; u = (s * p).sum(1) * inv; q = np.cross(s, E1); v = (q @ d) * inv; t = (E2 * q).sum(1) * inv; hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-4)
    if opaque_only: hit &= OPAQUE
    if not hit.any(): return None
    i = np.nonzero(hit)[0][np.argmin(t[hit])]; return float(t[i]), OWN[i], NR[i], int(i)
# ------------------------------------------------------------------ P12 fixture meshes
FX = jl(os.path.join(SHIP, 'candidate-p12-cabin-fixtures', 'data', 'fixtures.json'))
MESH = {k: (np.array([[float(c) for c in (v_.split() if isinstance(v_, str) else v_)] for v_ in v['V']]), v['F'], v['slot']) for k, v in FX['meshes'].items()}
def seat(mesh, probe, probe_dir, axis_hint):
    """P12 seating: hit point + inward normal, long axis from the hint, back plane pushed out until no outline point is inside the liner"""
    h = ray(probe, probe_dir, True); assert h and h[1][0] == 'Interior' and h[1][1] == 'inner_liner', ('mount is not the liner', h and h[1])
    hit = np.asarray(probe, float) + np.asarray(probe_dir, float) / np.linalg.norm(probe_dir) * h[0]; n = h[2] if h[2] @ (np.asarray(probe) - hit) > 0 else -h[2]; n = n / np.linalg.norm(n)
    xa = np.asarray(axis_hint, float) - (np.asarray(axis_hint, float) @ n) * n; xa /= np.linalg.norm(xa); ya = np.cross(n, xa); R = np.stack([xa, ya, n], 1)
    Mv = MESH[mesh][0]; outline = [p for p in Mv if abs(p[2]) < 1e-6]; hts = []
    for px, py, _ in outline + [np.zeros(3)]:
        q = hit + R @ np.array([px, py, 0]) + n * 2.0; r = ray(q, -n, True); hts.append(2.0 - r[0] if r else -9.0)
    off = max(max(hts), 0.0) + 0.05; gaps = [off - x for x in hts]; org = hit + n * off
    return {'hit': hit, 'n': n, 'R': R, 'org': org, 'gaps': gaps, 'owner': h[1]}
# ------------------------------------------------------------------ the layout
L = {}
# 1. cockpit_ambient: ceiling panel moved forward from X 770 to X 815 over the seat / console boundary; spot 15 deg forward of straight down
TRY = []                                                                                        # P12 rule: long axis X or Y, small slides; keep the smallest largest-gap seat
for ax_ in ((1, 0, 0), (0, 1, 0)):
    for xa_ in (815.0, 812.0, 818.0):
        for ya_ in (0.0, -2.0, 2.0, -4.0, 4.0):
            s_ = seat('SM_C03_Fixture_Panel', (xa_, ya_, 250.0), (0, 0, 1), ax_); TRY.append((max(s_['gaps']), abs(xa_ - 815) + abs(ya_), s_))
TRY.sort(key=lambda t: (t[0] > 1.0, t[1], t[0])); fa = TRY[0][2]; assert max(fa['gaps']) <= 1.0, ('no seat with gap <= 1.0', min(t[0] for t in TRY))
dA = np.array([math.sin(math.radians(15)), 0, -math.cos(math.radians(15))])
# ONE geometric correction (CORR = True): the first layout's direct-light map (light-map-first.json) left the stair view as dark as MAIN521
# (share without direct light 0.44 vs baseline 0.12) because the 45 deg cone also cut the header, walls and closure that the old point light reached;
# corrected: a wide cone on the lens normal (inner 60 / outer 88; the outer edge stays 2 deg below the local ceiling plane, an 85 deg cone tilted 15 deg
# forward reached 110.7 deg and lit the ceiling) and the wall wash moved up the port wall next to the ceiling bend, at the same 4.9 cd class as cockpit_ambient.
CORR = os.environ.get('P25_FIRST') != '1'
if CORR: dA = fa['n'].copy()                                                                    # axis = lens normal so an 88 deg outer cone stays 2 deg off the ceiling plane
L['cockpit_ambient'] = {'fixture': fa, 'mesh': 'SM_C03_Fixture_Panel', 'standoffCm': 3.6, 'direction': dA, 'type': 'spot', 'sourceIntensity': 0.7, 'rangeCm': 460.0, 'coneDegrees': 176.0 if CORR else 90.0, 'innerHalf': 60.0 if CORR else 30.0, 'outerHalf': 88.0 if CORR else 45.0,
                        'sourceRadiusCm': 2.0, 'softSourceRadiusCm': 4.0, 'preset': BASE['cockpit_ambient']['preset'], 'color': BASE['cockpit_ambient']['color'],
                        'lights': ('console top and aft face, seat cushion / backrest, the three supports, deck, the lower header / closure and the side walls below the ceiling bend; axis on the lens normal, outer 88 deg half-angle so the ceiling liner around the lamp gets no direct light (the MAIN520 hotspot surface)' if CORR else
                                   'console top and aft face, seat cushion / backrest, the three supports; 15 deg forward of down, outer 45 deg half-angle so the forward header liner (54 deg off-axis) and the ceiling get no direct light')}
# 2. helm_stair: fixture, position and direction unchanged; only the per-light source radius drops below its 4 cm ceiling gap
L['helm_stair'] = {'unchanged': True, 'sourceRadiusCm': 3.0, 'softSourceRadiusCm': 6.0, 'innerHalf': 50.0, 'outerHalf': 78.0}
# 3. cockpit_task (new, low): Task fixture on the port liner wall behind the pilot, aimed up and across at the ceiling / header junction over the cockpit
ft = seat('SM_C03_Fixture_Task', (730.0, 0.0, 275.0 if CORR else 232.0), (0, -1, 0), (0.37, 0.89, 0.27))
tgt = np.array([760.0, 40.0, 345.0]) if CORR else np.array([840.0, 0.0, 310.0])
# outer half-angle 38 deg: the aim is 50.9 deg from the wall's mounting normal, so 38 keeps every ray of the cone >= 1 deg off the wall plane (no wall patch at the lamp)
L['cockpit_task'] = {'fixture': ft, 'mesh': 'SM_C03_Fixture_Task', 'standoffCm': 3.9, 'aimAt': tgt, 'type': 'spot', 'sourceIntensity': 0.7 if CORR else 0.45, 'rangeCm': 450.0, 'coneDegrees': 76.0, 'innerHalf': 26.0, 'outerHalf': 38.0,
                     'sourceRadiusCm': 2.0, 'softSourceRadiusCm': 4.0, 'preset': 'light_part_01239', 'color': BASE['cockpit_ambient']['color'],
                     'lights': 'a soft wash on the cockpit ceiling and the header over the pilot (no lamp within 1 m of it) and side modelling on the seat, supports and console from port'}
# light positions: in front of the lens along the mounting normal (P12 offsets: 3.6-3.9 cm from the back face)
for k in ('cockpit_ambient', 'cockpit_task'):
    l = L[k]; f = l['fixture']; l['position'] = f['org'] + f['n'] * l['standoffCm']
    if 'aimAt' in l: d = l['aimAt'] - l['position']; l['direction'] = d / np.linalg.norm(d)
    W = (f['R'] @ MESH[l['mesh']][0].T).T + f['org']; l['_W'] = W
    lens = [i for i, s in enumerate(MESH[l['mesh']][2]) if s == 1]; l['_lens'] = W[sorted({k_ for i in lens for k_ in MESH[l['mesh']][1][i]})].mean(0)
# ------------------------------------------------------------------ checks
def tri_tri(A, B, EPS=1e-3):
    nA = np.cross(A[1] - A[0], A[2] - A[0]); nA /= np.linalg.norm(nA); dB = (B - A[0]) @ nA
    if (dB > EPS).all() or (dB < -EPS).all(): return False
    nB = np.cross(B[1] - B[0], B[2] - B[0]); nB /= np.linalg.norm(nB); dA = (A - B[0]) @ nB
    if (dA > EPS).all() or (dA < -EPS).all(): return False
    d = np.cross(nA, nB)
    if np.linalg.norm(d) < 1e-12: return False                                       # coplanar: the seating gap check covers the mount surface
    def iv(Tr, dist):
        ts = []
        for i in range(3):
            p, q = Tr[i], Tr[(i + 1) % 3]; dp, dq = dist[i], dist[(i + 1) % 3]
            if (dp > EPS and dq < -EPS) or (dp < -EPS and dq > EPS): ts.append((p + dp / (dp - dq) * (q - p)) @ d)
        return (min(ts), max(ts)) if len(ts) >= 2 else None
    a, b = iv(A, dA), iv(B, dB)
    return a is not None and b is not None and min(a[1], b[1]) - max(a[0], b[0]) > EPS
CHK = {}
SCR = jl(os.path.join(SHIP, 'candidate-p3-cockpit-r1', 'data', 'p3.json'))['screens']
EYES = {'seated': (np.array([842.0, 0, 220.0]), 0.0, 0.0), 'seatedLeft30': (np.array([842.0, 0, 220.0]), -30.0, 0.0), 'seatedRight30': (np.array([842.0, 0, 220.0]), 30.0, 0.0),
        'approach': (np.array([760.0, -110.0, 262.0]), 39.173658, -32.747418), 'stairs': (np.array([550.0, -70.0, 132.0]), 14.534455, 17.51024)}
TH = math.tan(math.radians(38)); TV = TH * 9 / 16
def in_view(p, eye, yaw, pitch):
    y, pt = math.radians(yaw), math.radians(pitch); f = np.array([math.cos(pt) * math.cos(y), math.cos(pt) * math.sin(y), math.sin(pt)]); r = np.array([-math.sin(y), math.cos(y), 0]); u = np.cross(r, f); v = p - eye; z = v @ f
    return bool(z > 0 and abs((v @ r) / z) <= TH and abs((v @ u) / z) <= TV)
def visible(p, eye):
    d = p - eye; h = ray(eye, d, True); return h is None or h[0] > np.linalg.norm(d) - 1.0
def mirror(p, eye, c, n, u, r, w, hgt):
    img = p - 2 * ((p - c) @ n) * n; d = img - eye; den = d @ n
    if abs(den) < 1e-9 or (eye - c) @ n <= 0 or (p - c) @ n <= 0: return False
    t = ((c - eye) @ n) / den; qw = eye + d * t; q = qw - c
    if not (0 < t < 1 and abs(q @ r) <= w / 2 and abs(q @ u) <= hgt / 2): return False
    for a, b in ((p, qw), (eye, qw)):
        hh = ray(a, b - a, True)
        if hh is not None and hh[0] < np.linalg.norm(b - a) - 1.0: return False
    return True
for k in ('cockpit_ambient', 'cockpit_task'):
    l = L[k]; f = l['fixture']; W = l['_W']; tris = [W[list(t)] for t in MESH[l['mesh']][1]] if len(MESH[l['mesh']][1][0]) == 3 else [W[[t[0], t[i], t[i + 1]]] for t in MESH[l['mesh']][1] for i in range(1, len(t) - 1)]
    lo, hi = W.min(0) - 1, W.max(0) + 1; near = np.nonzero(((T.max(1) >= lo) & (T.min(1) <= hi)).all(1))[0]
    cross = sum(1 for A in tris for j in near if tri_tri(A, T[j]))
    lp = l['position']; front = float((lp - l['_lens']) @ f['n']); toSurf = float((lp - f['hit']) @ f['n'])
    head = None
    if k == 'cockpit_ambient':                                                        # standing headroom: lowest fixture point above the flight-deck walking surface beside the seat
        dd = ray(np.array([lp[0], 60.0, lp[2] - 20.0]), (0, 0, -1), True); dd = (dd[0] + 20.0,) + dd[1:]; head = {'aboveFlightDeckCm': round(float(W[:, 2].min() - (lp[2] - dd[0])), 1), 'deckOwner': list(dd[1]), 'note': 'directly over the seat centre; a standing crew walks beside the seat'}
    coneToWall = round(math.degrees(math.acos(np.clip(f['n'] @ l['direction'], -1, 1))) + l['outerHalf'], 1)
    vis = {vn: {'inFrustum': any(in_view(p, *e) for p in W), 'lensVisible': in_view(l['_lens'], *e) and visible(l['_lens'] + f['n'] * 0.3, e[0])} for vn, e in EYES.items()}
    mir = [nm for nm, s in SCR.items() for eye_k in ('seated', 'seatedLeft30', 'seatedRight30') if mirror(l['_lens'] + f['n'] * 0.2, EYES[eye_k][0], *(np.array(s[x], float) for x in ('centerCm', 'normal', 'up', 'right')), *s['validSizeCm'])]
    lensN = f['n'] if l['mesh'].endswith('Panel') else f['R'] @ np.array([math.sin(math.atan(1.6 / 16)), 0, math.cos(math.atan(1.6 / 16))])
    CHK[k] = {'mountOwner': list(f['owner']), 'mountHitUECm': np.round(f['hit'], 2).tolist(), 'mountNormalUE': np.round(f['n'], 4).tolist(), 'seatingGapCm': [round(min(f['gaps']), 3), round(max(f['gaps']), 3)],
              'fixtureTriangleCrossings': cross, 'lightInFrontOfLensCm': round(front, 3), 'lightToMountSurfaceCm': round(toSurf, 3), 'sourceSphereClearOfSurfaceCm': round(toSurf - l['sourceRadiusCm'], 3),
              'axisToLensNormalDeg': round(math.degrees(math.acos(np.clip(lensN @ l['direction'], -1, 1))), 1), 'outerConeEdgeFromMountNormalDeg': coneToWall, 'coneClearOfMountPlane': coneToWall < 90, 'headroom': head, 'visibility': vis, 'screenMirrorImages': sorted(set(mir))}
# ------------------------------------------------------------------ output
def frow(k):
    l = L[k]; f = l['fixture']; R = f['R']; M = np.eye(4); M[:3, :3] = R; M[:3, 3] = f['org']
    return {'mesh': '/Game/Wayfarer/Inspection482/Fixtures/' + l['mesh'], 'matrix': np.round(M, 6).tolist(), 'housing': '/Game/Wayfarer/Materials/Instances/MI_mat_0000', 'lens': '/Game/Wayfarer/Inspection482/Fixtures/M_C03_FixtureLens',
            'castShadow': False, 'mountedOn': 'SM_C03_Interior / inner_liner at %s' % np.round(f['hit'], 1).tolist()}
CAND = []
for k in ('cockpit_ambient', 'helm_stair', 'cockpit_task'):
    l = L[k]
    if l.get('unchanged'):
        row = dict(BASE[k])
    else:
        row = {'id': k, 'position': np.round(l['position'], 3).tolist(), 'direction': np.round(l['direction'], 5).tolist(), 'preset': l['preset'], 'type': l['type'], 'sourceIntensity': l['sourceIntensity'],
               'rangeCm': l['rangeCm'], 'coneDegrees': l['coneDegrees'], 'color': l['color'], 'fixture': frow(k)}
    row['engineeringPlanned'] = {'sourceRadiusCm': l['sourceRadiusCm'], 'softSourceRadiusCm': l['softSourceRadiusCm'], 'innerConeDegrees': l['innerHalf'], 'outerConeDegrees': l['outerHalf'], 'note': 'per-light fields not wired yet (contract): proposals only'}
    CAND.append(row)
json.dump(CAND, open(os.path.join(WORK, 'lights.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
json.dump({'checks': CHK, 'layout': {k: {kk: (np.round(v, 4).tolist() if isinstance(v, np.ndarray) else v) for kk, v in L[k].items() if not kk.startswith('_') and kk != 'fixture'} for k in L}}, open(os.path.join(WORK, 'layout-checks.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False, default=lambda o: o.tolist() if hasattr(o, 'tolist') else str(o))
print('P25_LAYOUT', json.dumps(CHK, ensure_ascii=False, default=str)[:3000])
for r in CAND: print(r['id'], r['position'], r['direction'], r.get('type'), r['engineeringPlanned'])
