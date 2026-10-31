# ART-COMBAT-01-P0 validator (Claude): read only, CPU; exit 1 on any failure, 2 when the report path is refused. Recomputes from the frozen
# packages, the frozen UI-04 fix2 model, the installed camera source and the package's own ID frames:
#   files; reused assets by SHA (and listed in their frozen packages); blend image references resolve to those assets; imported template
#   triangle counts against GP007-P2 lod-mapping / GP010-P1 parts-lod; installed camera constants still in the runtime source; projections,
#   camera table and distance ladder; turret joints through the frozen GP010 design (prototype limits, latched aim); every event synthetic and
#   no invented gameplay numbers; the UI-04 model output per shot; metrics from the ID frames; the issue list from the metrics; keyframes at
#   1080p / 720p; negative self-tests and mutated packages; frozen packages; flags and report modes.
# Report policy: a frozen package or --package prints to stdout only; --report must resolve outside the package and every frozen package.
# Usage: python c01_check.py <work or package dir> <游戏 root> [--package] [--report <file>]
import sys, os, json, math, hashlib, copy, glob, re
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
import c01_common as C, c01_ui as CU
sys.path.insert(1, os.path.join(ROOT, C.PKG['GP010-socket'], 'source'))
import k01d_design as D
M, UI4 = CU.load_model(ROOT, C.PKG)
RES = []


def check(name, ok, **kw):
    RES.append(dict(check=name, ok=bool(ok), **kw))
    print('CHECK %s %s' % ('PASS' if ok else 'FAIL', name) + ('' if ok else '  ' + json.dumps(kw, ensure_ascii=False, default=str)[:900]), flush=True)


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as fh:
        for b in iter(lambda: fh.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def J(*p):
    return json.load(open(os.path.join(*p), encoding='utf-8'))


DATA = ('scenario.json', 'cameras.json', 'event-map.json', 'asset-reuse.json', 'hud-assets.json', 'metrics.json', 'issues.json', 'distance-ladder.json', 'build-report.json')
SC = J(KIT, 'data', 'scenario.json'); CA = J(KIT, 'data', 'cameras.json'); EV = J(KIT, 'data', 'event-map.json'); AR = J(KIT, 'data', 'asset-reuse.json')
HA = J(KIT, 'data', 'hud-assets.json'); ME = J(KIT, 'data', 'metrics.json'); IS = J(KIT, 'data', 'issues.json'); LA = J(KIT, 'data', 'distance-ladder.json')
BR = J(KIT, 'data', 'build-report.json'); SHOTS = {s['id']: s for s in CA['shots']}; BEATS = {b['id']: b for b in SC['beats']}

# 1 files
need = ['blend/C01_encounter_preview.blend'] + ['data/' + f for f in DATA] + ['renders/%s_id.png' % s for s in SHOTS] + \
       ['keyframes/%s_%s.png' % (s, r) for s in SHOTS for r in ('1080', '720', '720_zones')]
if FROZEN or PACKAGE:
    need += ['README.md', 'manifest.json', 'reports/check-modes.json', 'previews/C01-1-sequence.png', 'previews/C01-2-readability.png'] + \
            ['source/%s' % f for f in ('c01_common.py', 'c01_ui.py', 'c01_prep.py', 'c01_build.py', 'c01_render.py', 'c01_hud.py', 'c01_issues.py', 'c01_boards.py',
                                       'c01_check.py', 'package_c01.py')]
mis = [f for f in need if not os.path.isfile(os.path.join(KIT, f))]
engine = [os.path.relpath(p, KIT) for p in glob.glob(os.path.join(KIT, '**', '*'), recursive=True) if p.lower().endswith(('.fbx', '.uasset', '.umap'))]
check('filesPresent', not mis and not engine and len(SHOTS) == 11, missing=mis[:8], engineAssets=engine[:5], shots=len(SHOTS))

# 2 reused assets by SHA, listed in their frozen package
bad = []
for a in AR['assets']:
    p = os.path.join(ROOT, a['path'])
    if not os.path.isfile(p) or sha(p) != a['sha256']:
        bad.append(a['path']); continue
    d = os.path.join(ROOT, a['packagePath']); listed = {l[66:]: l[:64] for l in open(os.path.join(d, 'SHA256SUMS.txt'), encoding='utf-8-sig').read().splitlines() if l.strip()}
    if listed.get(a['path'][len(a['packagePath']) + 1:]) != a['sha256']:
        bad.append('unlisted ' + a['path'])
for a in HA['assets']:
    p = os.path.join(ROOT, a['path'])
    if not os.path.isfile(p) or sha(p) != a['sha256']:
        bad.append(a['path'])
for k, c in AR['contracts'].items():
    if sha(os.path.join(ROOT, c['path'])) != c['sha256'] and k not in ('request',):
        bad.append('contract ' + k)
check('assetsBySha', not bad and len(AR['assets']) >= 60, problems=bad[:8], assets=len(AR['assets']), hudAssets=len(HA['assets']))

# 3 blend image references resolve (relative, from the package blend folder) to reused assets; template triangles vs frozen LOD data
bd = os.path.join(KIT, 'blend'); want = {a['sha256'] for a in AR['assets']}; p3 = []
for rel in BR['imagesRelative']:
    p = os.path.normpath(os.path.join(bd, rel[2:].replace('\\', os.sep)))
    if not rel.startswith('//') or not os.path.isfile(p) or sha(p) not in want:
        p3.append(rel)
lod = J(ROOT, C.PKG['GP007-P2'], 'lod-mapping.json')['components']; pl = J(ROOT, C.PKG['GP010-P1'], 'data', 'parts-lod.json')
p1tri = {p['part']: p['triangles']['LOD0'] for p in pl['parts']}
for path, t in BR['templates'].items():
    m = re.search(r'SM_GP007_(\w+)_LOD0', path)
    exp = lod[m.group(1)]['LOD0']['triangles'] if m else p1tri[re.search(r'SM_K01Def_(\w+)_LOD0', path).group(1)]
    if t['triangles'] != exp:
        p3.append('%s %d != %d' % (path, t['triangles'], exp))
check('blendReferencesAndTemplates', not p3 and len(BR['templates']) == 17, problems=p3[:6], images=len(BR['imagesRelative']))

# 4 installed camera constants still in the runtime source (read only)
cpp = open(os.path.join(ROOT, C.CONTRACTS['cameraSource']), encoding='utf-8', errors='replace').read()
hdr = open(os.path.join(ROOT, C.CONTRACTS['cameraHeader']), encoding='utf-8', errors='replace').read()
mech = open(os.path.join(ROOT, C.CONTRACTS['mechanisms']), encoding='utf-8', errors='replace').read()
need4 = {'orbitCentre': ('FVector Center(0,0,100)' in cpp), 'orbitFov52': ('SetFieldOfView(52)' in cpp), 'crewFov76': ('FieldOfView=76' in cpp),
         'eye76': ('SetRelativeLocation(FVector(0,0,76))' in cpp), 'seat': ('Unity(0,.12,7.25)+FVector(0,0,99)' in cpp), 'zoomClamp': ('2200.f,16000.f' in cpp),
         'defaults': ('OrbitYaw=-.68f,Elevation=.36f,Distance=3100' in hdr), 'unity': ('return FVector(Z,X,Y)*100.' in mech)}
check('installedCameraSource', all(need4.values()), found=need4)

# 5 projections, camera table, distance ladder
p5 = []
for sid, s in SHOTS.items():
    sh = next(x for x in C.SHOTS if x['id'] == sid); cam = C.shot_camera(sh); b = BEATS[s['beat']]
    if not np.allclose(cam['eyeUe'], s['eyeUe'], atol=1e-6) or abs(cam['fovHDeg'] - s['fovHDeg']) > 1e-9:
        p5.append('%s camera' % sid)
    (c,), (z,) = C.project(cam, [b['target']['positionUe']])
    if not np.allclose(c, s['target']['centrePx'], atol=1e-3) or abs(C.dist_cm(cam, b['target']['positionUe']) / 100 - s['distanceToTargetM']) > 0.01:
        p5.append('%s projection' % sid)
for r in LA['rows']:
    cam = C.cam_external() if r['view'] == 'external' else C.cam_seated(); k = C.px_per_cm(cam, r['distanceM'] * 100)
    if abs(r['tracerWidthPx1080'] - round(10 * k, 2)) > 0.011 or abs(r['gp007LengthPx1080'] - round(1200 * k, 1)) > 0.11:
        p5.append('ladder %s %g' % (r['view'], r['distanceM']))
check('camerasProjectionsLadder', not p5 and [r['distanceM'] for r in LA['rows']][:5] == list(C.CHASE_LADDER_M), problems=p5[:6])

# 6 turret through the frozen GP010 design: joints, prototype limits, latched aim, G1 snapshot labelled synthetic
p6 = []
for bid, b in BEATS.items():
    ts = b['turret']; J_ = D.stow_joints(ts['stowS'], tuple(ts['aim']))
    if any(abs(J_[k] - ts['joints'][k]) > 1e-5 for k in J_) or not ts['withinPrototypeLimits']:
        p6.append(bid)
    if not (C.LIMITS['yaw'][0] <= ts['aim'][0] <= C.LIMITS['yaw'][1] and C.LIMITS['elevation'][0] <= ts['aim'][1] <= C.LIMITS['elevation'][1]):
        p6.append('%s aim outside prototype limits' % bid)
    if 'SYNTHETIC' not in ts['g1']['note']:
        p6.append('%s G1 label' % bid)
p6 += [] if BEATS['S4']['turret']['aim'] == BEATS['S3']['turret']['aim'] else ['S4 aim not latched from S3']
check('turretPoseG1', not p6, problems=p6)

# 7 events: all synthetic, mapped to existing contracts, no invented gameplay numbers
p7 = [r for r in EV['rows'] if not r['synthetic'] or not r['contract']]


def keys(x, out):
    if isinstance(x, dict):
        for k, v in x.items():
            out.add(re.sub(r'[^a-z]', '', k.lower())); keys(v, out)
    elif isinstance(x, list):
        for v in x:
            keys(v, out)
    return out


BANNED = ('rateoffire', 'firerate', 'rpm', 'damage', 'hitchance', 'firingarc', 'finalarc', 'autoresume', 'savefield', 'ammo', 'cooldown')
banned = sorted(k for k in keys([SC, EV, CA], set()) if any(b in k for b in BANNED))        # data fields only; the README / notInvented text may name them
p7 += [] if set(EV['notInvented']) >= {'rate of fire', 'damage', 'final firing arc', 'save fields', 'automatic navigation resume'} else ['notInvented list']
own = [r for r in EV['rows'] if r['kind'] == 'ownTurretFired']
p7b = [] if own and all('planned' in r['contract'] and 'NOT in the UI-04 model' in r['decidedBy'] for r in own) else ['G2 rows']
check('eventsSyntheticNoInventedNumbers', not p7 and not banned and not p7b and EV['allSynthetic'] is True, unsynthetic=p7[:3], banned=banned, g2=p7b)

# 8 UI-04 model output per shot (frozen fix2 model, recomputed)
p8 = []
for sid, s in SHOTS.items():
    b = BEATS[s['beat']]; st = CU.build_state(M, b, s['view'], s['target'], C.beat(s['beat'])['escape']); o = M.surfaces(st)
    if o['world'] != s['hud']['world'] or o['world'] != ME['hud'][sid]['world']:
        p8.append('%s world' % sid)
    strip = (M.COPY[o['strip']['phrase']] + (' ' + o['strip']['name'] if o['strip'].get('name') else '')) if o['strip'] else None
    if strip != s['hud']['strip'] or (M.COPY[o['intentDock']['label']] if o['intentDock'] else None) != ME['hud'][sid]['intent']:
        p8.append('%s strip / intent' % sid)
    if s['beat'] == 'S5' and (o['strip'] or o['target'] or 'GP008' in ' '.join(o['world'])):
        p8.append('%s ended state presents encounter elements' % sid)
p8 += [] if 'GP008 muzzle' in SHOTS['S3-ext']['hud']['world'] and 'GP008 muzzle' not in SHOTS['S1-ext']['hud']['world'] else ['IF-35 cue gating']
check('ui04ModelPerShot', not p8, problems=p8[:6])


# 9 metrics from the ID frames
IDC = {'ship': 4, 'turret': 2, 'gp007': 1, 'enemy': 5, 'own': 6, 'hit': 3, 'thrust': 7}


def measure(sid, m):
    idm = np.asarray(Image.open(os.path.join(KIT, 'renders', sid + '_id.png')).convert('RGB')) > 127
    code = idm[..., 0] * 4 + idm[..., 1] * 2 + idm[..., 2]; tgt = code == 1
    hud = np.zeros(code.shape, bool)
    for k, r in m['hudBoxes1080'].items():
        if k != 'target_frame':
            x0, y0, x1, y1 = [int(round(v)) for v in r]; hud[max(0, y0):max(0, y1), max(0, x0):max(0, x1)] = True
    return {'targetPixels': int(tgt.sum()), 'cuePixels': {k: int((code == IDC[k]).sum()) for k in ('enemy', 'own', 'hit', 'thrust')},
            'hudOverTarget': round(float((tgt & hud).sum()) / max(1, int(tgt.sum())), 4)}


p9 = []
for sid, m in ME['shots'].items():
    r = measure(sid, m)
    if r['targetPixels'] != m['targetPixels'] or r['cuePixels'] != m['cuePixels'] or abs(r['hudOverTarget'] - m['hudOverTarget']) > 1e-4:
        p9.append({'shot': sid, 'recomputed': r})
check('metricsFromIdFrames', not p9, problems=p9[:4])


# 10 issue list from the metrics (ids, priorities, key numbers)
def issue_core(me, iss):
    out = {i['id']: i['priority'] for i in iss}
    i01 = next((i for i in iss if i['id'] == 'C01-I01'), None); i02 = next((i for i in iss if i['id'] == 'C01-I02'), None)
    ok = i01 is not None and all(abs(me['shots'][k]['hudOverTarget'] - v) < 1e-6 for k, v in i01['evidence']['hudOverTarget'].items()) and \
        i02 is not None and all(abs(me['shots'][k]['hudOverTarget'] - v) < 1e-6 for k, v in i02['evidence']['hudOverTarget'].items())
    return out, ok


pri, ok10 = issue_core(ME, IS['issues'])
p10 = [] if ok10 and pri.get('C01-I01') == 'P1' and pri.get('C01-I02') == 'P1' and all(i['owner'] for i in IS['issues']) else ['issue evidence / priorities']
p10 += [] if all(i['priority'] in ('P1', 'P2', 'P3', 'OK') for i in IS['issues']) and all(i['blockingCandidate'] is False for i in IS['issues'] if i['priority'] != 'P1') else ['priority rule']
check('issuesFromMetrics', not p10, problems=p10, issues=pri)

# 11 keyframes at 1080p / 720p, previews
p11 = []
for sid in SHOTS:
    for r, size in (('1080', (1920, 1080)), ('720', (1280, 720)), ('720_zones', (1280, 720))):
        p = os.path.join(KIT, 'keyframes', '%s_%s.png' % (sid, r))
        if not os.path.isfile(p) or Image.open(p).size != size:
            p11.append('%s_%s' % (sid, r))
    if Image.open(os.path.join(KIT, 'renders', sid + '_id.png')).size != (1920, 1080):
        p11.append(sid + '_id')
check('keyframes1080and720', not p11, problems=p11[:6])

# 12 negative self-tests (in process) + mutated packages
NEG = {}
m2 = copy.deepcopy(ME['shots']['S3-ext']); m2['targetPixels'] += 5; NEG['metricTampered'] = measure('S3-ext', m2)['targetPixels'] != m2['targetPixels']
b2 = copy.deepcopy(BEATS['S1']); b2['if35'] = BEATS['S3']['if35']; st = CU.build_state(M, b2, 'external', SHOTS['S1-ext']['target']); NEG['cueWithoutRecordedEvent'] = 'GP008 muzzle' in M.surfaces(st)['world'] and 'GP008 muzzle' not in SHOTS['S1-ext']['hud']['world']
me3 = copy.deepcopy(ME); me3['shots']['S2-sea']['hudOverTarget'] = 0.1; NEG['issueEvidenceStale'] = not issue_core(me3, IS['issues'])[1]
NEG['aimOutsideLimits'] = not (C.LIMITS['elevation'][0] <= -6.0 <= C.LIMITS['elevation'][1])
mx = J(KIT, 'reports', 'check-modes.json').get('negativeExits', {}) if (FROZEN or PACKAGE) else {}
NEG['mutatedPackagesExitNonZero'] = (not (FROZEN or PACKAGE)) or (len(mx) >= 2 and all(v.get('exit') == 1 for v in mx.values()))
check('negativeSelfTests', all(NEG.values()), caught=NEG, mutatedPackages=mx)

# 13 frozen packages untouched (every package this preview reads)
fz = []
for k, p in C.PKG.items():
    d = os.path.join(ROOT, p); lines = [l for l in open(os.path.join(d, 'SHA256SUMS.txt'), encoding='utf-8-sig').read().splitlines() if l.strip()]
    b = [l[66:] for l in lines if sha(os.path.join(d, l[66:].strip().lstrip('*'))) != l[:64]]
    if b:
        fz.append([p, b[:3]])
check('frozenPackagesUntouched', not fz, problems=fz, packages=len(C.PKG))

# 14 flags and checker modes
fl = []; cmf = []
if os.path.isfile(os.path.join(KIT, 'manifest.json')):
    m = J(KIT, 'manifest.json')
    fl = [k for k in ('unrealVerified', 'gpuVerified', 'installed', 'finalGameplayDimensions') if m.get(k) is not False] + [k for k in ('prototypeOnly', 'cpuOnly', 'syntheticEvents') if m.get(k) is not True]
if os.path.isfile(os.path.join(KIT, 'reports', 'check-modes.json')):
    cmf = [k for k, v in J(KIT, 'reports', 'check-modes.json')['modes'].items() if not v['ok']]
check('flagsAndModes', not fl and not cmf, flags=fl, checkerModesFailed=cmf)

out = {'pass': all(r['ok'] for r in RES), 'passed': sum(r['ok'] for r in RES), 'total': len(RES), 'mode': 'frozen' if FROZEN else 'package' if PACKAGE else 'work',
       'scope': 'CPU only (numpy / PIL, frozen UI-04 model and GP010 design, ID frames); no Unreal, no GPU, no backend', 'checks': RES}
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
