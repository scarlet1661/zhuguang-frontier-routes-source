# ART-WORLD-01-P0 (Claude): assemble staging-p0 from work-p0/ and source-p0/ - data, body / sky maps, the editable near scene (.blend
# linking the frozen station blends by relative path), composite frames, boards, near-layer job reports and logs, sources, README. The
# Blender near-layer arrays (near/*.npy) and the GP010 prep outputs are regenerable and not packaged. Freezing as in the COMBAT packagers:
# report modes on a synthetic copy, three mutated packages (star moved, linked SHA tampered, body pixels tampered) that must exit 1, the
# package check with its report outside, manifest / FILELIST / SHA256SUMS, retried rename, re-verification, frozen inputs unchanged.
# Usage: python package_w01.py <kit dir> <游戏 root> <scratch dir outside every package>
import sys, os, json, shutil, hashlib, glob, subprocess, platform, time
import numpy
sys.dont_write_bytecode = True
KIT, ROOT, SCR = sys.argv[1:4]
S = os.path.join(KIT, 'staging-p0'); T = S + '.partial'; W = os.path.join(KIT, 'work-p0'); SRC = os.path.join(KIT, 'source-p0')
sys.path.insert(0, SRC)
import w01_common as C
FROZEN = {'haven-closeout': C.GA + 'ART-GP-006-main173-closeout/staging', 'FLIGHT-01': C.FLIGHT01, 'GP010-socket': C.GA + 'ART-GP-010-K01-defense-grey-v1/staging-p1-socket-fix',
          'marker-slot': C.GA + 'ART-GP-006-main175-marker-slot/staging', 'GP005': C.GA + 'ART-GP-005/staging', 'GP005B': C.GA + 'ART-GP-005B/staging',
          'qinghe-near-r2': C.GA + 'ART-GP-006C-qinghe/staging-near-r2', 'qinghe-far': C.GA + 'ART-GP-006C-qinghe/staging-far',
          'stellar165-r4': 'Starship-Interior/artifacts/stellar-concepts-main165-r4', 'stellar165': 'Starship-Interior/artifacts/stellar-concepts-main165',
          'COMBAT-P1': C.GA + 'ART-COMBAT-01-visual-integration-v1/staging-p1'}
DATA = ('system-layout.json', 'layer-manifest.json', 'flight-shots.json', 'routes.json', 'starfield-catalog.json', 'textures.json', 'shot-composites.json',
        'motion-metrics.json', 'reference.json')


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
    r = subprocess.run([sys.executable, '-B', '-X', 'utf8', os.path.join(kit, 'source', 'w01_check.py'), kit, ROOT] + list(extra), capture_output=True, text=True, encoding='utf-8')
    return r.returncode, r.stdout + r.stderr


def sums(d):
    with open(os.path.join(d, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n') as fh:
        for rel, h in sorted(tree(d).items()):
            if rel != 'SHA256SUMS.txt':
                fh.write('%s  %s\n' % (h, rel))


if os.path.exists(S):
    sys.exit('staging-p0 exists - delivered packages are frozen; refusing')
if os.path.exists(T):
    sys.exit('staging-p0.partial exists from an earlier failed run; inspect and remove it first')
if os.path.normcase(os.path.realpath(SCR)).startswith(os.path.normcase(os.path.realpath(KIT))) or \
        any(os.path.normcase(os.path.realpath(SCR)).startswith(os.path.normcase(os.path.realpath(os.path.join(ROOT, rel)))) for rel in FROZEN.values()):
    sys.exit('scratch dir must be outside the kit and every frozen package')
before = frozen_state()
for d in ('blend', 'data', 'textures', 'frames', 'previews', 'reports/logs', 'source'):
    os.makedirs(os.path.join(T, d), exist_ok=True)
shutil.copy2(os.path.join(W, 'blend', 'W01_system_near_scene.blend'), os.path.join(T, 'blend', 'W01_system_near_scene.blend'))
for f in DATA:
    shutil.copy2(os.path.join(W, 'data', f), os.path.join(T, 'data', f))
for sub, pat in (('textures', '*.png'), ('frames', '*.png'), ('previews', '*.png'), ('previews', '*.gif'), ('reports/logs', '*.log')):
    for f in glob.glob(os.path.join(W, sub, pat)):
        shutil.copy2(f, os.path.join(T, sub, os.path.basename(f)))
for f in ('near-shots.json', 'near-seq.json', 'near-build.json'):
    if os.path.isfile(os.path.join(W, 'reports', f)):
        shutil.copy2(os.path.join(W, 'reports', f), os.path.join(T, 'reports', f))
shutil.copy2(os.path.join(SRC, 'README.md'), os.path.join(T, 'README.md'))
for p in glob.glob(os.path.join(SRC, '*.py')):
    shutil.copy2(p, os.path.join(T, 'source', os.path.basename(p)))
LAY = json.load(open(os.path.join(T, 'data', 'system-layout.json'), encoding='utf-8'))


def manifest(check=None, files=None):
    p = LAY['proposed']
    return {'id': 'ART-WORLD-01-P0', 'author': 'Claude', 'date': '2026-10-30', 'kind': 'first-system layout proposal and layered motion-reference prototype (CPU concept)',
            'request': 'ArtRequests MAIN254 / MAIN253 + ' + C.AC + 'ART-WORLD-01-system-foundation-main253.json + 总体策划 9.1B + user 2026-10-30',
            'contract': {'path': C.AC + 'ART-WORLD-01-system-foundation-main253.json', 'sha256': sha(os.path.join(ROOT, C.AC, 'ART-WORLD-01-system-foundation-main253.json'))},
            'baseline': {'path': C.SNAPSHOT[0], 'sha256': C.SNAPSHOT[1], 'unchanged': True},
            'proposed': {'star': {k: p['star'][k] for k in ('class', 'teffK', 'radiusSolar', 'centerMetres', 'habitableDistanceAU')},
                         'parents': {b['id']: b['parentId'] for b in p['bodies']}, 'parentAlternative': {'mining_moon': 'primary_star'}},
            'route': 'haven -> meadow (runtime polyline via the agri_world hub; rounded corner, flat-turn roll and alignment are proposals)',
            'shots': 8, 'sequenceFrames': 72, 'verificationScope': {'cpu': 'numpy true-scale far / mid layers, Blender Cycles CPU near layer, recomputed geometry and metrics',
                                                                    'nativeImport': 'none (no engine asset delivered)', 'gpu': 'none'},
            'prototypeOnly': True, 'cpuOnly': True, 'syntheticMotion': True, 'finalAstronomy': False, 'flightPhysicsApproved': False,
            'unrealVerified': False, 'gpuVerified': False, 'installed': False,
            'tools': {'python': platform.python_version(), 'numpy': numpy.__version__, 'blender': '5.2 (background, factory startup, Cycles CPU)'},
            'frozenInputsChecked': before, 'checks': check, 'files': files}


json.dump(manifest(), open(os.path.join(T, 'manifest.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
syn = os.path.join(SCR, 'w01-synthetic-package')
if os.path.exists(syn):
    shutil.rmtree(syn)
shutil.copytree(T, syn)
json.dump({'modes': {}}, open(os.path.join(syn, 'reports', 'check-modes.json'), 'w', encoding='utf-8'))
sums(syn)
modes = {}
t0 = tree(syn); code, log = run_check(syn); t1 = tree(syn)
modes['default'] = {'exit': code, 'unchanged': t0 == t1, 'stdoutOnly': 'stdout only' in log, 'ok': t0 == t1 and 'stdout only' in log and code in (0, 1)}
outside = os.path.join(SCR, 'w01-synthetic-report.json')
if os.path.exists(outside):
    os.remove(outside)
code, log = run_check(syn, '--report', outside); t2 = tree(syn)
modes['reportOutside'] = {'exit': code, 'unchanged': t1 == t2, 'written': os.path.isfile(outside), 'ok': t1 == t2 and os.path.isfile(outside) and code in (0, 1)}
inside_p = os.path.join(syn, 'reports', 'evil.json')
code, log = run_check(syn, '--report', inside_p); t3 = tree(syn)
modes['reportInsideRefused'] = {'exit': code, 'unchanged': t2 == t3, 'written': os.path.exists(inside_p), 'ok': code == 2 and t2 == t3 and not os.path.exists(inside_p)}
link = os.path.join(SCR, 'w01-link-into-package')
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


def edit_json(d, rel, fn):
    p = os.path.join(d, rel); m = json.load(open(p, encoding='utf-8')); fn(m)
    json.dump(m, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def mut_star(d):
    edit_json(d, 'data/system-layout.json', lambda m: m['proposed']['star'].__setitem__('centerMetres', [0.0, 0.0, 0.0]))


def mut_link(d):
    edit_json(d, 'reports/near-shots.json', lambda m: next(iter(m['linked'].values())).__setitem__('sha256', '0' * 64))


def mut_pixels(d):
    edit_json(d, 'data/shot-composites.json', lambda m: m['shots']['DEP-ext']['bodyPixels'].__setitem__('10', 0))


neg = {}
for name, fn, expect in (('starMoved', mut_star, 'starProposal'), ('linkedShaTampered', mut_link, 'nearLayerAnchoredAndLinked'),
                         ('bodyPixelsTampered', mut_pixels, 'trueAngularSizes')):
    d = os.path.join(SCR, 'w01-negative-' + name)
    if os.path.exists(d):
        shutil.rmtree(d)
    shutil.copytree(T, d); fn(d)
    json.dump({'modes': {}}, open(os.path.join(d, 'reports', 'check-modes.json'), 'w', encoding='utf-8')); sums(d)
    code, log = run_check(d)
    neg[name] = {'exit': code, 'expectedFailure': expect, 'failedChecks': sorted({l.split()[2] for l in log.splitlines() if l.startswith('CHECK FAIL')})}
    shutil.rmtree(d)
json.dump({'note': 'w01_check.py report modes on an independent synthetic frozen copy (files hashed before / after each call); negativeExits: mutated '
                   'synthetic packages that must exit 1', 'files': len(t0), 'modes': modes, 'negativeExits': neg},
          open(os.path.join(T, 'reports', 'check-modes.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
if not all(v['ok'] for v in modes.values()) or not all(v['exit'] == 1 and v['expectedFailure'] in v['failedChecks'] for v in neg.values()):
    print(json.dumps({'modes': modes, 'neg': neg}, ensure_ascii=False, indent=1)); sys.exit('checker modes / negative exits failed; %s left for inspection' % T)
rep = os.path.join(SCR, 'w01-package-check.json')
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
print('PACKAGE_W01', 'files', len(present), 'sums', len(lines), 'mismatches', len(bad), 'unlisted', sorted(present - listed2)[:5],
      'SHA256SUMS', sha(os.path.join(S, 'SHA256SUMS.txt')), 'checks', '%d/%d' % (CK['passed'], CK['total']), 'modes', {k: v['ok'] for k, v in modes.items()},
      'negativeExits', {k: v['exit'] for k, v in neg.items()}, 'frozen untouched', after == before, flush=True)
sys.exit(1 if bad or present != listed2 or after != before or any(v['mismatches'] for v in after.values()) else 0)
