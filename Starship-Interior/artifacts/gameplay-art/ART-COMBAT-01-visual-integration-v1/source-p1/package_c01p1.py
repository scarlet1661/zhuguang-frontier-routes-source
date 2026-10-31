# ART-COMBAT-01-P1 (Claude): assemble staging-p1 from work-p1/ and source-p1/ - editable .blend, data, HUD-free beauty plates, the two new ID
# frames (the 11 P0 ID frames stay referenced in the frozen staging-p0), keyframes, boards, logs, sources, README. Freezing as in the P0
# packager plus a replay determinism re-run of the presentation source outside the package: report modes on a synthetic copy, three mutated
# packages (a metric, a reused SHA, the P0 frame reuse tampered) that must exit 1, the package check with its report outside, manifest /
# FILELIST / SHA256SUMS, retried rename, re-verification, every frozen package this preview reads unchanged.
# Usage: python package_c01p1.py <kit dir> <游戏 root> <scratch dir outside every package>
import sys, os, json, shutil, hashlib, glob, subprocess, platform, time
import numpy
from PIL import Image
sys.dont_write_bytecode = True
KIT, ROOT, SCR = sys.argv[1:4]
S = os.path.join(KIT, 'staging-p1'); T = S + '.partial'; W = os.path.join(KIT, 'work-p1'); SRC = os.path.join(KIT, 'source-p1')
sys.path.insert(0, SRC)
import c01_common as C
GA = 'Starship-Interior/artifacts/gameplay-art/'
FROZEN = dict(C.PKG); FROZEN.update({'UI04-P1-fix': GA + 'ART-UI-04-encounter-guidance-v1/staging-p1-fix', 'GP010-collision-fix': GA + 'ART-GP-010-K01-defense-grey-v1/staging-p0-collision-fix',
                                     'COMBAT-P0': GA + 'ART-COMBAT-01-visual-integration-v1/staging-p0', 'robot-P1': GA + 'ART-GP-006-ROBOT-engineer-v1/staging-p1',
                                     'TRANSIT-r4': GA + 'ART-FUT-TRANSIT-01-concept-r4/staging'})
DATA = ('scenario.json', 'cameras.json', 'event-map.json', 'asset-reuse.json', 'hud-assets.json', 'metrics-p1.json', 'layout-p1.json', 'issues-p1.json',
        'policy-crosscheck.json', 'shot-sequence.json', 'socket-up-correction.json', 'distance-ladder.json', 'build-report.json', 'reference.json', 'replay-p1.json',
        'ui-audit-p1.json', 'render-reuse.json', 'bindings-p1.json')
RERUN = ('metrics-p1.json', 'layout-p1.json', 'replay-p1.json', 'ui-audit-p1.json', 'policy-crosscheck.json', 'render-reuse.json', 'bindings-p1.json', 'hud-assets.json')


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as fh:
        for b in iter(lambda: fh.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def tree(d):
    return {os.path.relpath(p, d).replace('\\', '/'): sha(p) for p in glob.glob(os.path.join(d, '**', '*'), recursive=True) if os.path.isfile(p)}


def frozen_state():
    out = {}
    for k, rel in FROZEN.items():
        d = os.path.join(ROOT, rel)
        lines = [l for l in open(os.path.join(d, 'SHA256SUMS.txt'), encoding='utf-8-sig').read().splitlines() if l.strip()]
        bad = [l for l in lines if sha(os.path.join(d, l[66:])) != l[:64]]
        out[k] = {'SHA256SUMS': sha(os.path.join(d, 'SHA256SUMS.txt')), 'entries': len(lines), 'mismatches': len(bad)}
    return out


def run_check(kit, *extra):
    r = subprocess.run([sys.executable, '-B', '-X', 'utf8', os.path.join(kit, 'source', 'c01p1_check.py'), kit, ROOT] + list(extra), capture_output=True, text=True, encoding='utf-8')
    return r.returncode, r.stdout + r.stderr


def sums(d):
    with open(os.path.join(d, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n') as fh:
        for rel, h in sorted(tree(d).items()):
            if rel != 'SHA256SUMS.txt':
                fh.write('%s  %s\n' % (h, rel))


if os.path.exists(S):
    sys.exit('staging-p1 exists - delivered packages are frozen; refusing')
if os.path.exists(T):
    sys.exit('staging-p1.partial exists from an earlier failed run; inspect and remove it first')
if os.path.normcase(os.path.realpath(SCR)).startswith(os.path.normcase(os.path.realpath(KIT))) or \
        any(os.path.normcase(os.path.realpath(SCR)).startswith(os.path.normcase(os.path.realpath(os.path.join(ROOT, rel)))) for rel in FROZEN.values()):
    sys.exit('scratch dir must be outside the kit and every frozen package')
before = frozen_state()
for d in ('blend', 'data', 'renders', 'keyframes', 'previews', 'reports/logs', 'source'):
    os.makedirs(os.path.join(T, d), exist_ok=True)
shutil.copy2(os.path.join(W, 'blend', 'C01_encounter_preview.blend'), os.path.join(T, 'blend', 'C01_encounter_preview.blend'))
for f in DATA:
    shutil.copy2(os.path.join(W, 'data', f), os.path.join(T, 'data', f))
CAM = json.load(open(os.path.join(W, 'data', 'cameras.json'), encoding='utf-8'))['shots']; RR = json.load(open(os.path.join(W, 'data', 'render-reuse.json'), encoding='utf-8'))['shots']
rendered = [s['id'] for s in CAM if not s['p1'].get('renderFrom') and not s['p1'].get('background')]
for f in [os.path.join(W, 'renders', s + '.png') for s in rendered] + [os.path.join(W, v['path']) for v in RR.values() if v['source'] == 'P1 new'] + \
         [os.path.join(W, 'renders', 'cameras-actual.json')]:
    shutil.copy2(f, os.path.join(T, 'renders', os.path.basename(f)))
for f in glob.glob(os.path.join(W, 'keyframes', '*.png')):
    shutil.copy2(f, os.path.join(T, 'keyframes', os.path.basename(f)))
for f in glob.glob(os.path.join(W, 'previews', '*.png')):
    shutil.copy2(f, os.path.join(T, 'previews', os.path.basename(f)))
for f in glob.glob(os.path.join(W, 'reports', 'logs', '*.log')):
    shutil.copy2(f, os.path.join(T, 'reports', 'logs', os.path.basename(f)))
shutil.copy2(os.path.join(SRC, 'README.md'), os.path.join(T, 'README.md'))
for p in glob.glob(os.path.join(SRC, '*')):
    if p.endswith(('.py', '.ps1')):
        shutil.copy2(p, os.path.join(T, 'source', os.path.basename(p)))
# ---------------------------------------------------------------- replay determinism: the packaged presentation source re-run outside the package
rep_dir = os.path.join(SCR, 'c01p1-replay')
if os.path.exists(rep_dir):
    shutil.rmtree(rep_dir)
t_before = tree(T)
r = subprocess.run([sys.executable, '-B', '-X', 'utf8', os.path.join(T, 'source', 'c01p1_hud.py'), os.path.join(T, 'source'), ROOT, T, rep_dir], capture_output=True, text=True, encoding='utf-8')
LY = json.load(open(os.path.join(T, 'data', 'layout-p1.json'), encoding='utf-8'))['shots']
kf_eq = 0; kf_n = 0
for sid, v in LY.items():
    for res in ('1080', '720'):
        kf_n += 1; a = os.path.join(T, 'keyframes', '%s_%s.png' % (sid, res)); b = os.path.join(rep_dir, 'keyframes', '%s_%s.png' % (sid, res))
        if os.path.isfile(b) and hashlib.sha256(numpy.asarray(Image.open(a).convert('RGB')).tobytes()).hexdigest() == \
                hashlib.sha256(numpy.asarray(Image.open(b).convert('RGB')).tobytes()).hexdigest() == v['keyframePixelSha256'][res]:
            kf_eq += 1
data_eq = {f: os.path.isfile(os.path.join(rep_dir, 'data', f)) and sha(os.path.join(rep_dir, 'data', f)) == sha(os.path.join(T, 'data', f)) for f in RERUN}
det = {'note': 'source/c01p1_hud.py run from the assembled package (source, data, plates; P0 ID frames from the frozen staging-p0) into a scratch dir outside it; '
               'keyframe pixels and data files compared with the packaged ones', 'exit': r.returncode, 'packageUnchanged': tree(T) == t_before,
       'keyframes': kf_n, 'keyframesEqual': kf_eq, 'dataEqual': data_eq}
json.dump(det, open(os.path.join(T, 'reports', 'replay-determinism.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
shutil.rmtree(rep_dir)
if r.returncode or kf_eq != kf_n or not all(data_eq.values()) or not det['packageUnchanged']:
    print(r.stdout[-2000:], r.stderr[-2000:], json.dumps(det, indent=1)); sys.exit('replay determinism failed; %s left for inspection' % T)
ISS = json.load(open(os.path.join(T, 'data', 'issues-p1.json'), encoding='utf-8'))['issues']
AR = json.load(open(os.path.join(T, 'data', 'asset-reuse.json'), encoding='utf-8')); BD = json.load(open(os.path.join(T, 'data', 'bindings-p1.json'), encoding='utf-8'))
LAYJ = json.load(open(os.path.join(T, 'data', 'layout-p1.json'), encoding='utf-8'))


def manifest(check=None, files=None):
    return {'id': 'ART-COMBAT-01-P1', 'author': 'Claude', 'date': '2026-10-30', 'kind': 'author CPU integration presentation of the first self-defence encounter; synthetic events only',
            'request': 'ArtRequests MAIN251 + Starship-Unreal-Lab/Docs/ArtContracts/ART-COMBAT-01-visual-integration-main251.json + user 2026-10-30',
            'contracts': BD['contracts'], 'contractsP0': AR['contracts'], 'reusedPackages': AR['packages'], 'reusedFiles': len(AR['assets']),
            'shots': len(CAM), 'beats': ['threat detected', 'choose response', 'self-defense', 'escape', 'ended awaiting player navigation takeover'],
            'holds': ['pause (N6)', 'save failure (S3)', 'terminal (N5)', 'load baseline (R5, model only)'], 'layoutConflicts': LAYJ['conflicts'],
            'issues': {i['id']: i['priority'] for i in ISS}, 'socketUpErratum': 'native socket up = -Z (measured by Codex), not the +Z predicted in staging-p1-socket-fix; no FBX change',
            'verificationScope': {'cpu': 'Blender Cycles CPU plates / ID frames (P0 ID frames reused by SHA), numpy / PIL metrics, frozen UI-04 model and fonts, Codex reference policy',
                                  'nativeImport': 'none (no engine asset delivered)', 'gpu': 'none; lighting and glass are CPU approximations'},
            'prototypeOnly': True, 'syntheticEvents': True, 'lightingGlassCpuApproximation': True, 'finalGameplayDimensions': False, 'unrealVerified': False, 'gpuVerified': False,
            'installed': False, 'cpuOnly': True, 'tools': {'python': platform.python_version(), 'numpy': numpy.__version__, 'blender': '5.2 (background, factory startup)'},
            'frozenPackagesChecked': before, 'replayDeterminism': {k: det[k] for k in ('keyframes', 'keyframesEqual', 'dataEqual')}, 'checks': check, 'files': files}


json.dump(manifest(), open(os.path.join(T, 'manifest.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
syn = os.path.join(SCR, 'c01p1-synthetic-package')
if os.path.exists(syn):
    shutil.rmtree(syn)
shutil.copytree(T, syn)
json.dump({'modes': {}}, open(os.path.join(syn, 'reports', 'check-modes.json'), 'w', encoding='utf-8'))
sums(syn)
modes = {}
t0 = tree(syn); code, log = run_check(syn); t1 = tree(syn)
modes['default'] = {'exit': code, 'unchanged': t0 == t1, 'stdoutOnly': 'stdout only' in log, 'ok': t0 == t1 and 'stdout only' in log and code in (0, 1)}
outside = os.path.join(SCR, 'c01p1-synthetic-report.json')
if os.path.exists(outside):
    os.remove(outside)
code, log = run_check(syn, '--report', outside); t2 = tree(syn)
modes['reportOutside'] = {'exit': code, 'unchanged': t1 == t2, 'written': os.path.isfile(outside), 'ok': t1 == t2 and os.path.isfile(outside) and code in (0, 1)}
inside_p = os.path.join(syn, 'reports', 'evil.json')
code, log = run_check(syn, '--report', inside_p); t3 = tree(syn)
modes['reportInsideRefused'] = {'exit': code, 'unchanged': t2 == t3, 'written': os.path.exists(inside_p), 'ok': code == 2 and t2 == t3 and not os.path.exists(inside_p)}
link = os.path.join(SCR, 'c01p1-link-into-package')
try:
    import _winapi
    if os.path.exists(link):
        os.rmdir(link)
    _winapi.CreateJunction(os.path.join(syn, 'reports'), link)
    code, log = run_check(syn, '--report', os.path.join(link, 'evil2.json')); t4 = tree(syn)
    modes['reportViaLinkRefused'] = {'exit': code, 'unchanged': t3 == t4, 'written': os.path.exists(os.path.join(syn, 'reports', 'evil2.json')),
                                     'ok': code == 2 and t3 == t4 and not os.path.exists(os.path.join(syn, 'reports', 'evil2.json'))}
    os.rmdir(link)
except Exception as ex:
    modes['reportViaLinkRefused'] = {'ok': False, 'error': repr(ex)}
shutil.rmtree(syn)
if os.path.exists(outside):
    os.remove(outside)


def edit_json(d, name, fn):
    p = os.path.join(d, 'data', name); m = json.load(open(p, encoding='utf-8')); fn(m)
    json.dump(m, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def mut_metric(d):
    edit_json(d, 'metrics-p1.json', lambda m: m['shots']['S3-ext'].__setitem__('targetPixels', m['shots']['S3-ext']['targetPixels'] + 7))


def mut_asset(d):
    edit_json(d, 'asset-reuse.json', lambda a: a['assets'][0].__setitem__('sha256', '0' * 64))


def mut_reuse(d):
    edit_json(d, 'render-reuse.json', lambda a: a['shots']['S2-sea'].__setitem__('p1RerenderPixelsDiffering', 5))


neg = {}
for name, fn, expect in (('metricTampered', mut_metric, 'metricsFromIdFrames'), ('reusedShaTampered', mut_asset, 'assetsAndContractsBySha'),
                         ('p0FrameReuseTampered', mut_reuse, 'renderReuseFromP0')):
    d = os.path.join(SCR, 'c01p1-negative-' + name)
    if os.path.exists(d):
        shutil.rmtree(d)
    shutil.copytree(T, d); fn(d)
    json.dump({'modes': {}}, open(os.path.join(d, 'reports', 'check-modes.json'), 'w', encoding='utf-8')); sums(d)
    code, log = run_check(d)
    neg[name] = {'exit': code, 'expectedFailure': expect, 'failedChecks': sorted({l.split()[2] for l in log.splitlines() if l.startswith('CHECK FAIL')})}
    shutil.rmtree(d)
json.dump({'note': 'c01p1_check.py report modes on an independent synthetic frozen copy (files hashed before / after each call); negativeExits: mutated '
                   'synthetic packages that must exit 1', 'files': len(t0), 'modes': modes, 'negativeExits': neg},
          open(os.path.join(T, 'reports', 'check-modes.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
if not all(v['ok'] for v in modes.values()) or not all(v['exit'] == 1 and v['expectedFailure'] in v['failedChecks'] for v in neg.values()):
    print(json.dumps({'modes': modes, 'neg': neg}, ensure_ascii=False, indent=1)); sys.exit('checker modes / negative exits failed; %s left for inspection' % T)
rep = os.path.join(SCR, 'c01p1-package-check.json')
code, log = run_check(T, '--package', '--report', rep)
open(os.path.join(T, 'reports', 'logs', 'check-package.log'), 'w', encoding='utf-8').write(log)
if code:
    print(log[-4000:]); sys.exit('package check failed (exit %d); %s left for inspection' % (code, T))
shutil.copy2(rep, os.path.join(T, 'reports', 'check.json')); os.remove(rep)
CK = json.load(open(os.path.join(T, 'reports', 'check.json'), encoding='utf-8'))
for d in glob.glob(os.path.join(T, '**', '__pycache__'), recursive=True):
    shutil.rmtree(d)
FILES = sorted(os.path.relpath(p, T).replace('\\', '/') for p in glob.glob(os.path.join(T, '**', '*'), recursive=True) if os.path.isfile(p))
FILES = [f for f in FILES if f not in ('manifest.json', 'FILELIST.txt', 'SHA256SUMS.txt')]
json.dump(manifest({'passed': '%d/%d' % (CK['passed'], CK['total']), 'criteria': {c['check']: c['ok'] for c in CK['checks']}, 'checkerModes': {k: v['ok'] for k, v in modes.items()},
                    'negativeExits': neg}, [{'path': f, 'bytes': os.path.getsize(os.path.join(T, f)), 'sha256': sha(os.path.join(T, f))} for f in FILES]),
          open(os.path.join(T, 'manifest.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
ALL = FILES + ['manifest.json']
with open(os.path.join(T, 'FILELIST.txt'), 'w', encoding='utf-8', newline='\n') as fh:
    for f in ALL:
        fh.write('%s\t%d\n' % (f, os.path.getsize(os.path.join(T, f))))
with open(os.path.join(T, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n') as fh:
    for f in ALL + ['FILELIST.txt']:
        fh.write('%s  %s\n' % (sha(os.path.join(T, f)), f))
for attempt in range(6):
    try:
        os.rename(T, S); break
    except PermissionError:
        time.sleep(3)
else:
    sys.exit('rename failed 6 times; partial left for inspection')
lines = open(os.path.join(S, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines()
bad = [l for l in lines if sha(os.path.join(S, l[66:])) != l[:64]]
listed2 = set(l[66:] for l in lines) | {'SHA256SUMS.txt'}
present = set(os.path.relpath(p, S).replace('\\', '/') for p in glob.glob(os.path.join(S, '**', '*'), recursive=True) if os.path.isfile(p))
after = frozen_state()
print('PACKAGE_C01P1', 'files', len(present), 'sums', len(lines), 'mismatches', len(bad), 'unlisted', sorted(present - listed2)[:5],
      'SHA256SUMS', sha(os.path.join(S, 'SHA256SUMS.txt')), 'checks', '%d/%d' % (CK['passed'], CK['total']), 'modes', {k: v['ok'] for k, v in modes.items()},
      'negativeExits', {k: v['exit'] for k, v in neg.items()}, 'replay', '%d/%d' % (det['keyframesEqual'], det['keyframes']), 'frozen untouched', after == before, flush=True)
sys.exit(1 if bad or present != listed2 or after != before or any(v['mismatches'] for v in after.values()) else 0)
