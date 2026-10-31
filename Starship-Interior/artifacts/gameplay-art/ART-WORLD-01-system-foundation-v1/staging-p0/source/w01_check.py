# ART-WORLD-01-P0 validator (Claude): read only, CPU; exit 1 on any failure, 2 when the report path is refused. Recomputes independently
# from the pinned MAIN253 snapshot, the runtime source, Codex's route evidence, the MAIN165 parent candidate, the frozen packages and this
# package's data / images:
#   files; baseline kept verbatim; routes re-planned = runtime evidence; star proposal (habitable distance, daylight at both surface ports,
#   stations outside the shadow, lit fractions, Hill separation); parent candidate (MAIN165 verbatim, route clearance, Hill sphere); delta
#   table complete; installed camera constants and every shot camera re-derived; shots on the route / proposed path; true angular sizes
#   (ray coverage vs. rendered body pixels); stars follow attitude only and near objects show translation parallax (recomputed); near
#   layer jobs anchored on the shots, linked assets by SHA; layer manifest references; textures / star field; images; frozen packages;
#   negative self-tests and mutated packages; flags and report modes.
# Report policy: a frozen package or --package prints to stdout only; --report must resolve outside the package and every frozen package.
# Usage: python w01_check.py <work or package dir> <游戏 root> [--package] [--report <file>]
import sys, os, json, math, glob, hashlib
sys.dont_write_bytecode = True
KIT, ROOT = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
PACKAGE = '--package' in sys.argv
REPORT = sys.argv[sys.argv.index('--report') + 1] if '--report' in sys.argv else None
FROZEN = os.path.isfile(os.path.join(KIT, 'SHA256SUMS.txt'))


def inside_dir(path, base):
    path, base = os.path.normcase(os.path.realpath(path)), os.path.normcase(os.path.realpath(base))
    return path == base or path.startswith(base.rstrip('\\/') + os.sep)


def frozen_ancestor(path):
    d = os.path.dirname(os.path.realpath(path))
    while True:
        if os.path.isfile(os.path.join(d, 'SHA256SUMS.txt')):
            return d
        nd = os.path.dirname(d)
        if nd == d:
            return None
        d = nd


if REPORT and (inside_dir(REPORT, KIT) or frozen_ancestor(REPORT)):
    print('REPORT REFUSED: %s resolves inside %s' % (REPORT, KIT if inside_dir(REPORT, KIT) else frozen_ancestor(REPORT)))
    sys.exit(2)
SRC = os.path.join(KIT, 'source') if os.path.isdir(os.path.join(KIT, 'source')) else os.path.join(os.path.dirname(KIT), 'source-p0')
sys.path.insert(0, SRC)
import numpy as np
from PIL import Image
import w01_common as C
RES = []


def check(name, ok, **kw):
    RES.append(dict(check=name, ok=bool(ok), **kw))
    print('CHECK %s %s' % ('PASS' if ok else 'FAIL', name) + ('' if ok else '  ' + json.dumps(kw, ensure_ascii=False, default=str)[:900]), flush=True)


def J(*p):
    return json.load(open(os.path.join(*p), encoding='utf-8'))


def sums_of(d):
    return {l[66:]: l[:64] for l in open(os.path.join(d, 'SHA256SUMS.txt'), encoding='utf-8-sig').read().splitlines() if l.strip()}


DATA = ('system-layout.json', 'layer-manifest.json', 'flight-shots.json', 'routes.json', 'starfield-catalog.json', 'textures.json', 'shot-composites.json',
        'motion-metrics.json', 'reference.json')
LAY = J(KIT, 'data', 'system-layout.json'); LM = J(KIT, 'data', 'layer-manifest.json'); SH = J(KIT, 'data', 'flight-shots.json'); RT = J(KIT, 'data', 'routes.json')
CAT = J(KIT, 'data', 'starfield-catalog.json'); SCP = J(KIT, 'data', 'shot-composites.json'); MM = J(KIT, 'data', 'motion-metrics.json')
NEAR = {m: J(KIT, 'reports', 'near-%s.json' % m) for m in ('shots', 'seq')}
P = LAY['proposed']; BOD = {b['id']: b for b in P['bodies']}
SEQN = len(SH['sequence']['frames'])
SHOT_IDS = [s['id'] for s in SH['shots']]

# 1 files
need = ['data/' + f for f in DATA] + ['reports/near-shots.json', 'reports/near-seq.json', 'blend/W01_system_near_scene.blend'] + \
       ['frames/%s.png' % s for s in SHOT_IDS] + ['frames/SEQ_%s_%03d.png' % (v, i) for v in ('coc', 'ext') for i in range(SEQN)] + \
       ['previews/W01-%s.png' % p for p in ('1-system-overview', '2-route-pairs', '3-departure-sequence', '4-bodies-and-sky')] + \
       ['previews/W01-SEQ-departure-external.gif'] + ['textures/T_W01_%s.png' % t for t in ('agri_world_albedo', 'agri_world_clouds', 'agri_world_night', 'mining_moon_albedo',
                                                                                             'warm_giant_albedo', 'StarField_equirect')]
if FROZEN or PACKAGE:
    need += ['README.md', 'manifest.json', 'reports/check-modes.json'] + ['source/%s' % f for f in (
        'w01_common.py', 'w01_noise.py', 'w01_routes.py', 'w01_layout.py', 'w01_starfield.py', 'w01_textures.py', 'w01_shots.py', 'w01_far.py', 'w01_scene.py',
        'w01_near.py', 'w01_comp.py', 'w01_boards.py', 'w01_check.py', 'package_w01.py')]
mis = [f for f in need if not os.path.isfile(os.path.join(KIT, f))]
engine = [os.path.relpath(p, KIT) for p in glob.glob(os.path.join(KIT, '**', '*'), recursive=True) if p.lower().endswith(('.fbx', '.uasset', '.umap'))]
big = [os.path.relpath(p, KIT) for p in glob.glob(os.path.join(KIT, '**', '*'), recursive=True) if os.path.isfile(p) and os.path.getsize(p) > 60e6]
check('filesPresent', not mis and not engine and not big and len(SHOT_IDS) == 8, missing=mis[:8], engineAssets=engine[:4], oversize=big)

# 2 baseline kept verbatim (pinned snapshot) and nothing baseline-owned changed under proposed
snap_p = os.path.join(ROOT, C.SNAPSHOT[0]); snap = J(snap_p); p2 = []
p2 += [] if C.sha(snap_p) == C.SNAPSHOT[1] == LAY['baseline']['sha256'] and LAY['baseline']['snapshot'] == snap else ['snapshot pin / copy']
for b in snap['bodies']:
    pb = BOD[b['id']]
    if pb['centerMetres'] != b['centerMetres'] or pb['radiusMetres'] != b['radiusMetres']:
        p2.append('body ' + b['id'])
SL = {l['id']: l for l in snap['locations']}
for s in P['portSites']:
    l = SL[s['locationId']]
    if s['frame'] != l['frame'] or s['quantumGateMetres'] != l['quantumGateMetres'] or s['bodyId'] != l['bodyId']:
        p2.append('location ' + s['locationId'])
check('baselineKeptVerbatim', not p2 and len(P['portSites']) == 5, problems=p2)

# 3 routes re-planned independently from the snapshot = runtime evidence
BODIES = {b['id']: (np.array(b['centerMetres']), b['radiusMetres']) for b in snap['bodies']}


def clear(a, b):
    d = b - a; n = d @ d
    for c, r in BODIES.values():
        t = np.clip((c - a) @ d / n, 0, 1); v = a + d * t - c
        if np.linalg.norm(v) < r + 300000.0:
            return False
    for l in snap['locations']:
        o = np.array(l['frame']['origin']); t = np.clip((o - a) @ d / n, 0, 1)
        if np.linalg.norm(a + d * t - o) < 20000.0:
            return False
    return True


p3 = []; rmap = {(r['origin'], r['destination']): r for r in RT['routes']}
for A_ in snap['locations']:
    for B_ in snap['locations']:
        if A_ is B_:
            continue
        pts = [np.array(A_['quantumGateMetres'])]
        if not clear(pts[0], np.array(B_['quantumGateMetres'])):
            for bid in [A_['bodyId']] + ([B_['bodyId']] if B_['bodyId'] != A_['bodyId'] else []):
                if bid:
                    c, r = BODIES[bid]; pts.append(c + np.array([0.0, 2.5 * r + 1.0e6, 0.0]))
        pts.append(np.array(B_['quantumGateMetres'])); L = sum(np.linalg.norm(pts[j] - pts[j - 1]) for j in range(1, len(pts)))
        r = rmap[(A_['id'], B_['id'])]
        if abs(L - r['lengthMetres']) > 1e-3 or len(pts) != len(r['points']):
            p3.append('%s>%s' % (A_['id'], B_['id']))
ev = RT['evidence']; evp = os.path.join(ROOT, ev['path'])
p3 += [] if os.path.isfile(evp) and C.sha(evp) == ev['sha256'] and ev['routesCompared'] == 20 and ev['maxLengthDiffMetres'] < 1e-3 and ev['legsMatch'] else ['evidence']
check('routesMatchRuntime', not p3 and len(RT['routes']) == 20, problems=p3[:6])

# 4 star proposal recomputed
st = P['star']; S = np.array(st['centerMetres']); A = np.array(BOD['agri_world']['centerMetres']); RA = BOD['agri_world']['radiusMetres']; p4 = []
Lsun = st['radiusSolar'] ** 2 * (st['teffK'] / 5772.0) ** 4; dh = math.sqrt(Lsun) * C.AU
p4 += [] if abs(Lsun - st['luminositySolar']) < 1e-5 and abs(np.linalg.norm(S - A) - dh) / dh < 1e-9 else ['habitable distance']   # JSON keeps L to 5 decimals
for s in P['portSites']:
    o = np.array(s['frame']['origin']); u = np.array(s['frame']['up']); e = math.degrees(math.asin(np.clip(u @ C.unit(S - o), -1, 1)))
    if abs(e - s['sunElevationDeg']) > 0.01:
        p4.append('elevation ' + s['locationId'])
el = {s['locationId']: s['sunElevationDeg'] for s in P['portSites']}
p4 += [] if el['agri_surface'] >= 20 and el['mine_surface'] >= 12 else ['surface ports not in daylight']


def shadowed(p, c, r):
    s = C.unit(S - p); v = p - c; t = v @ s
    return bool(t < 0 and np.linalg.norm(v - t * s) < r)


p4 += [] if not any(shadowed(np.array(SL[l]['frame']['origin']), A, RA + 6e4) for l in ('haven', 'meadow')) else ['station in shadow']
lit = {l: 0.5 * (1 + C.unit(S - A) @ C.unit(np.array(SL[l]['frame']['origin']) - A)) for l in ('haven', 'meadow')}
p4 += [] if min(lit.values()) >= 0.5 else ['lit fraction %s' % lit]
G_ = np.array(P['parentBody']['centerMetres']); aa, ag = np.linalg.norm(A - S), np.linalg.norm(G_ - S)
hill = abs(ag - aa) / (((P['parentBody']['massKg'] + 5.97e24) / (3 * st['massSolar'] * C.MSUN)) ** (1 / 3) * (aa + ag) / 2)
p4 += [] if hill >= 2 * math.sqrt(3) and abs(hill - P['parentBody']['agriGiantSeparationMutualHill']) < 0.01 else ['Hill separation %.2f' % hill]
alt = st['alternativeOrigin']; p4 += [] if alt['agriSurfaceSunElevDeg'] < 0 and alt['mineSurfaceSunElevDeg'] < 0 else ['origin alternative']
check('starProposal', not p4, problems=p4, elevations=el, litFractions=lit, hill=round(hill, 3))

# 5 parent candidate = MAIN165 verbatim, clear of routes, inside its Hill sphere
pb = P['parentBody']; src = os.path.join(ROOT, pb['source']['path']); p5 = []
g165 = J(src)['gasGiantOption']['body'] if os.path.isfile(src) else {}
p5 += [] if os.path.isfile(src) and C.sha(src) == pb['source']['sha256'] and g165.get('centre_m') == pb['centerMetres'] and g165.get('radius_m') == pb['radiusMetres'] \
    and g165.get('ring_radii_m') == pb['ringRadiiMetres'] and g165.get('pole') == pb['pole'] else ['MAIN165 candidate changed']
M_ = np.array(BOD['mining_moon']['centerMetres']); dmg = np.linalg.norm(G_ - M_)
p5 += [] if abs(dmg - pb['moonOrbitRadiusMetres']) < 1.0 and dmg < 0.5 * pb['hillRadiusMetres'] else ['moon orbit %.0f' % dmg]
clr = min(C.segment_point_distance(np.array(r['points'][j - 1]), np.array(r['points'][j]), G_)[0] for r in RT['routes'] for j in range(1, len(r['points']))) / pb['radiusMetres']
p5 += [] if clr >= 10 and abs(clr - pb['routeClearanceRadii']) < 0.1 else ['route clearance %.2f' % clr]
p5 += [] if BOD['mining_moon']['parentId'] == 'warm_giant' and BOD['mining_moon']['parentAlternative'] == 'primary_star' else ['parentage']
check('parentCandidate', not p5, problems=p5, clearanceRadii=round(clr, 2))

# 6 delta table covers every proposal
items = {d['item'] for d in LAY['delta']}
need6 = {'primary_star', 'agri_world.parentId', 'mining_moon.parentId', 'warm_giant', 'epoch / orbits / spin', 'body centres, radii, location frames, quantum gates'}
check('deltaTableComplete', need6 <= items and LAY['epoch']['gameClock'] is False, missing=sorted(need6 - items))

# 7 installed cameras (runtime source) and every shot camera re-derived from the ship pose
cpp = open(os.path.join(ROOT, 'Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerCharacter.cpp'), encoding='utf-8', errors='replace').read()
hdr = open(os.path.join(ROOT, 'Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/Public/WayfarerCharacter.h'), encoding='utf-8', errors='replace').read()
src7 = {'orbitCentre': 'FVector Center(0,0,100)' in cpp, 'orbitFov52': 'SetFieldOfView(52)' in cpp, 'crewFov76': 'FieldOfView=76' in cpp,
        'seat': 'Unity(0,.12,7.25)+FVector(0,0,99)' in cpp, 'defaults': 'OrbitYaw=-.68f,Elevation=.36f,Distance=3100' in hdr}
p7 = []


def ship_local(ps, q):
    return np.array(ps['position']) + q[0] * np.array(ps['forward']) + q[1] * np.array(ps['right']) + q[2] * np.array(ps['up'])


def check_cam(ps, cam):
    f, r, u = (np.array(ps[k]) for k in ('forward', 'right', 'up'))
    if abs(np.cross(f, u) @ r - 1) > 1e-6:
        return 'ship basis'
    if cam['view'] == 'cockpit':
        return None if np.allclose(cam['position'], ship_local(ps, [7.25, 0, 1.87]), atol=1e-6) and abs(cam['fovHDeg'] - 76) < 1e-9 and np.allclose(cam['rotation'][2], f, atol=1e-9) else 'cockpit'
    y = cam['orbitYawRad']; e = 0.36; d = np.array([math.cos(y) * math.cos(e), math.sin(y) * math.cos(e), math.sin(e)])
    eye = ship_local(ps, np.array([0, 0, 1.0]) + d * 31.0); look = C.unit(ship_local(ps, [0, 0, 1.0]) - eye)
    dflt = abs(y + 0.68) < 1e-9; dragged = abs(abs(y) - (math.pi + 0.68)) < 1e-6 and 'NOT the default' in cam['source']   # default +- 180 deg
    return None if np.allclose(cam['position'], eye, atol=1e-6) and np.allclose(cam['rotation'][2], look, atol=1e-9) and abs(cam['fovHDeg'] - 52) < 1e-9 and (dflt or dragged) else 'external'


for s in SH['shots']:
    e_ = check_cam(s['ship'], s['camera']); p7 += [s['id'] + ' ' + e_] if e_ else []
for f_ in SH['sequence']['frames']:
    for v in ('cockpit', 'external'):
        e_ = check_cam(f_['ship'], f_[v]); p7 += ['SEQ %d %s %s' % (f_['frame'], v, e_)] if e_ else []
p7 += [] if all(abs(f_['external']['orbitYawRad'] + 0.68) < 1e-9 for f_ in SH['sequence']['frames']) else ['sequence not on the default orbit']
check('installedCameras', all(src7.values()) and not p7, source=src7, problems=p7[:6])

# 8 shots on the route / proposed path, timeline monotonic
p8 = []; HV = SL['haven']['frame']; MD = SL['meadow']['frame']
dep = next(s for s in SH['shots'] if s['id'] == 'DEP-cp')['ship']['position']; q = C.sys_to_local_ue_m(HV, dep)
p8 += [] if abs(q[1]) < 1e-4 and abs(q[2]) < 1e-4 and 0 < q[0] <= 300 else ['DEP off the outbound axis %s' % q]      # 0.1 mm: frame vectors are 1e-16 unit
app = next(s for s in SH['shots'] if s['id'] == 'APP-cp')['ship']['position']; q = C.sys_to_local_ue_m(MD, app)
p8 += [] if abs(q[1]) < 1e-4 and abs(q[2]) < 1e-4 and abs(q[0] - 260) < 1e-4 else ['APP %s' % q]
exi = next(s for s in SH['shots'] if s['id'] == 'EXI-cp')['ship']['position']
p8 += [] if np.linalg.norm(np.array(exi) - np.array(SL['meadow']['quantumGateMetres'])) < 1e-3 else ['EXI not at the meadow gate']
path = np.array(SH['route']['proposedCruisePath']); byp = np.array(next(s for s in SH['shots'] if s['id'] == 'BYP-cp')['ship']['position'])
dmin = min(C.segment_point_distance(path[j - 1], path[j], byp)[0] for j in range(1, len(path)))
p8 += [] if dmin < 2.0e4 else ['BYP %.0f m off the proposed path' % dmin]
p8 += [] if np.linalg.norm(byp - A) - RA > 300e3 and all(np.linalg.norm(p - A) > RA + 300e3 for p in path) else ['path inside the exclusion']
ph = SH['timeline']['phases']; p8 += [] if all(abs(ph[i + 1]['start'] - ph[i]['start'] - ph[i]['duration']) < 1e-9 for i in range(len(ph) - 1)) else ['timeline']
p8 += [] if 'SYNTHETIC' in SH['motion'] and all('SYNTHETIC' in s['motion'] for s in SH['shots']) else ['synthetic label']
check('shotsOnRoute', not p8, problems=p8)

# 9 true angular sizes: analytic ray coverage of each body vs. the rendered body pixels
p9 = []; W, H = 1280, 720
for s in SH['shots']:
    cam = s['camera']; rot = np.array(cam['rotation']); tx = math.tan(math.radians(cam['fovHDeg']) / 2); ty = tx * H / W
    xs = ((np.arange(W) + 0.5) / W * 2 - 1) * tx; ys = (1 - (np.arange(H) + 0.5) / H * 2) * ty; X, Y = np.meshgrid(xs, ys)
    d = X[..., None] * rot[0] + Y[..., None] * rot[1] + rot[2]; d /= np.linalg.norm(d, axis=-1, keepdims=True)
    o = np.array(cam['position']) - A; b = d @ o; cc = o @ o - RA * RA; hit = (b * b - cc >= 0) & (-b - np.sqrt(np.maximum(b * b - cc, 0)) > 0)
    got = SCP['shots'][s['id']]['bodyPixels'].get('10', 0) / (W * H)
    if abs(hit.mean() - got) > 0.01:
        p9.append({'shot': s['id'], 'analytic': round(float(hit.mean()), 4), 'rendered': round(got, 4)})
check('trueAngularSizes', not p9, problems=p9[:4])

# 10 stars follow attitude only; near objects show translation parallax (recomputed on the sequence)
sd = np.array([x['d'] for x in CAT['stars'] if x['m'] < 4.5]); fr = SH['sequence']['frames']; p10 = []
buoys = np.array([C.local_ue_m_to_sys(HV, [100.0 * i, sg * 40.0, 0.0]) for i in (1, 2, 3) for sg in (-1, 1)])


def proj(cam_rot, pos, pts, is_dir):
    v = (pts if is_dir else pts - pos) @ np.array(cam_rot).T; return v[:, :2] / v[:, 2:3], v[:, 2] > 0


par, stdev = [], []
for i in range(1, len(fr)):
    a_, b_ = fr[i - 1]['external'], fr[i]['external']
    s1, k1 = proj(b_['rotation'], np.array(b_['position']), sd, True); s0, _ = proj(b_['rotation'], np.array(a_['position']), sd, True)
    stdev.append(float(np.abs(s1[k1] - s0[k1]).max()))                   # same rotation, different position: stars must not move
    q1, m1 = proj(b_['rotation'], np.array(b_['position']), buoys, False); q0, m0 = proj(b_['rotation'], np.array(a_['position']), buoys, False)
    m = m1 & m0; par.append(float(np.linalg.norm(q1[m] - q0[m], axis=1).mean()) * (W / 2) / math.tan(math.radians(52) / 2) if m.any() else 0.0)
mm_dev = max((r.get('starShiftMinusRotationOnlyPx') or 0) for r in MM['rows'])
p10 += [] if max(stdev) == 0.0 and mm_dev < 1e-6 else ['stars move with translation %.3g / %.3g' % (max(stdev), mm_dev)]
p10 += [] if np.mean(par) > 0.5 else ['no near parallax %.3f px' % np.mean(par)]
pitch = [f_['pitchDeg'] for f_ in fr]; p10 += [] if pitch[-1] > 15 and all(pitch[i + 1] >= pitch[i] for i in range(len(pitch) - 1)) else ['no turn']
check('starsAttitudeOnlyNearParallax', not p10, problems=p10, meanBuoyParallaxPx=round(float(np.mean(par)), 3))

# 11 near layer jobs anchored on the shots; linked assets by SHA
p11 = []
for s in SH['shots']:
    j = next((x for x in NEAR['shots']['jobs'] if x['tag'] == s['id']), None)
    if not j or not np.allclose(j['anchor'], s['ship']['position'], atol=1e-6):
        p11.append('shot ' + s['id'])
for f_ in fr:
    for v in ('cockpit', 'external'):
        j = next((x for x in NEAR['seq']['jobs'] if x['tag'] == 'SEQ_%s_%03d' % (v[:3], f_['frame'])), None)
        if not j or not np.allclose(j['anchor'], f_['ship']['position'], atol=1e-6):
            p11.append('seq %d %s' % (f_['frame'], v))
for k, v in NEAR['shots']['linked'].items():
    pp = os.path.join(ROOT, v['path'])
    if not os.path.isfile(pp) or C.sha(pp) != v['sha256']:
        p11.append('linked ' + k)
check('nearLayerAnchoredAndLinked', not p11, problems=p11[:6], linked=len(NEAR['shots']['linked']))

# 12 layer manifest references resolve with their SHA


def walk(x, out):
    if isinstance(x, dict):
        if 'path' in x and 'sha256' in x:
            out.append(x)
        for v in x.values():
            walk(v, out)
    elif isinstance(x, list):
        for v in x:
            walk(v, out)
    return out


refs = walk(LM, []); p12 = [r['path'] for r in refs if r['sha256'] is None or not os.path.isfile(os.path.join(ROOT, r['path'])) or C.sha(os.path.join(ROOT, r['path'])) != r['sha256']]
p12 += [] if set(LM['layers']) == {'near', 'mid', 'far', 'quantum'} and 'attitude only' in LM['layers']['far']['intent'] else ['layers']
check('layerManifestReferences', not p12 and len(refs) >= 12, problems=p12[:6], references=len(refs))

# 13 textures and star field
p13 = []
for n, size in (('agri_world_albedo', (2048, 1024)), ('agri_world_clouds', (2048, 1024)), ('agri_world_night', (2048, 1024)), ('mining_moon_albedo', (1024, 512)),
                ('warm_giant_albedo', (1024, 512)), ('StarField_equirect', (4096, 2048))):
    if Image.open(os.path.join(KIT, 'textures', 'T_W01_%s.png' % n)).size != size:
        p13.append(n)
dd = np.array([x['d'] for x in CAT['stars']]); mg = np.array([x['m'] for x in CAT['stars']])
p13 += [] if len(dd) == 9600 and np.allclose(np.linalg.norm(dd, axis=1), 1, atol=1e-5) and mg.min() >= -1.2 and mg.max() <= 6.5 and CAT['seed'] == 2531 else ['catalogue']
check('texturesAndStarField', not p13, problems=p13, stars=len(dd))

# 14 images: frames 1280 x 720, boards present
p14 = [f for f in ['frames/%s.png' % s for s in SHOT_IDS] + ['frames/SEQ_%s_%03d.png' % (v, i) for v in ('coc', 'ext') for i in range(SEQN)]
       if Image.open(os.path.join(KIT, f)).size != (1280, 720)]
check('framesAndBoards', not p14 and SEQN == 36, problems=p14[:4], frames=len(SHOT_IDS) + 2 * SEQN)

# 15 frozen packages this preview reads
FZ = [C.GA + 'ART-GP-006-main173-closeout/staging', C.FLIGHT01, C.GA + 'ART-GP-010-K01-defense-grey-v1/staging-p1-socket-fix', C.GA + 'ART-GP-006-main175-marker-slot/staging',
      C.GA + 'ART-GP-005/staging', C.GA + 'ART-GP-005B/staging', C.GA + 'ART-GP-006C-qinghe/staging-near-r2', C.GA + 'ART-GP-006C-qinghe/staging-far',
      'Starship-Interior/artifacts/stellar-concepts-main165-r4', 'Starship-Interior/artifacts/stellar-concepts-main165']
fz = []
for p in FZ:
    d = os.path.join(ROOT, p)
    if not os.path.isfile(os.path.join(d, 'SHA256SUMS.txt')):
        fz.append([p, 'no SHA256SUMS']); continue
    bad = [rel for rel, h in sums_of(d).items() if not os.path.isfile(os.path.join(d, rel)) or C.sha(os.path.join(d, rel)) != h]
    if bad:
        fz.append([p, bad[:3]])
check('frozenPackagesUntouched', not fz, problems=fz)

# 16 negative self-tests + mutated packages
NEG = {}
S_bad = np.zeros(3)                                                     # the origin alternative must fail the daylight rule
NEG['originStarRejected'] = min(math.degrees(math.asin(np.clip(np.array(SL[l]['frame']['up']) @ C.unit(S_bad - np.array(SL[l]['frame']['origin'])), -1, 1)))
                                for l in ('agri_surface', 'mine_surface')) < 0
a_, b_ = fr[0]['external'], fr[-1]['external']; s1, k1 = proj(b_['rotation'], np.array(b_['position']), sd, True)
s_t, _ = proj(b_['rotation'], np.array(b_['position']), sd - 1e-3 * (np.array(b_['position']) - np.array(a_['position'])), True)
NEG['streakingStarsDetected'] = float(np.abs(s1[k1] - s_t[k1]).max()) > 0                # a translation-dependent star layer would be caught
NEG['shadowRuleDetects'] = shadowed(A - C.unit(S - A) * (RA + 1e6), A, RA)
NEG['clearanceRuleDetects'] = not clear(A - np.array([0, 0, RA * 2]), A + np.array([0, 0, RA * 2]))
mx = J(KIT, 'reports', 'check-modes.json').get('negativeExits', {}) if (FROZEN or PACKAGE) else {}
NEG['mutatedPackagesExitNonZero'] = (not (FROZEN or PACKAGE)) or (len(mx) >= 3 and all(v.get('exit') == 1 for v in mx.values()))
check('negativeSelfTests', all(NEG.values()), caught=NEG, mutatedPackages=mx)

# 17 flags and modes
fl = []; cmf = []
if os.path.isfile(os.path.join(KIT, 'manifest.json')):
    m = J(KIT, 'manifest.json')
    fl = [k for k in ('unrealVerified', 'gpuVerified', 'installed', 'finalAstronomy', 'flightPhysicsApproved') if m.get(k) is not False] + \
         [k for k in ('prototypeOnly', 'cpuOnly', 'syntheticMotion') if m.get(k) is not True]
if os.path.isfile(os.path.join(KIT, 'reports', 'check-modes.json')):
    cmf = [k for k, v in J(KIT, 'reports', 'check-modes.json')['modes'].items() if not v['ok']]
check('flagsAndModes', not fl and not cmf, flags=fl, checkerModesFailed=cmf)

out = {'pass': all(r['ok'] for r in RES), 'passed': sum(r['ok'] for r in RES), 'total': len(RES), 'mode': 'frozen' if FROZEN else 'package' if PACKAGE else 'work',
       'scope': 'CPU only (numpy / PIL, pinned snapshot, runtime source text, Codex route evidence, frozen packages); no Unreal, no GPU', 'checks': RES}
if REPORT:
    os.makedirs(os.path.dirname(os.path.abspath(REPORT)), exist_ok=True)
    json.dump(out, open(REPORT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str); print('report written outside the package:', REPORT)
elif FROZEN or PACKAGE:
    print('frozen / package mode: stdout only (use --report <file outside the package>)')
else:
    os.makedirs(os.path.join(KIT, 'reports'), exist_ok=True)
    json.dump(out, open(os.path.join(KIT, 'reports', 'check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
print('%d/%d checks passed' % (out['passed'], out['total']))
sys.exit(0 if out['pass'] else 1)
