# ART-GP-010-P0 collision fix (Claude): assemble staging-p0-collision-fix (collision proposal v2, coverage / clearance evidence, checker, README,
# reuse-p0.json) from work-p0-collision-fix/ and source-p0-collision-fix/. No FBX, blend, image or other P0 data is shipped: they stay in the frozen
# staging-p0 and are listed by path + SHA. Same freezing steps as the P0 packager: checker report modes on a synthetic copy, package check with
# the report written outside, manifest / FILELIST / SHA256SUMS, retried rename, re-verification, frozen packages unchanged.
# Usage: python package_colfix.py <kit dir> <游戏 root> <scratch dir outside every package>
import sys, os, json, shutil, hashlib, glob, subprocess, platform, time
import numpy
sys.dont_write_bytecode = True
KIT, ROOT, SCR = sys.argv[1:4]
S = os.path.join(KIT, 'staging-p0-collision-fix'); T = S + '.partial'; W = os.path.join(KIT, 'work-p0-collision-fix'); SRC = os.path.join(KIT, 'source-p0-collision-fix')
ART = os.path.join(ROOT, 'Starship-Interior', 'artifacts'); GA = 'gameplay-art/'
P0REL = 'Starship-Interior/artifacts/gameplay-art/ART-GP-010-K01-defense-grey-v1/staging-p0'
FROZEN = {k: GA + v for k, v in (('K-01 P0 staging-p0', 'ART-GP-010-K01-defense-grey-v1/staging-p0'), ('GP007-P1 staging-p1', 'ART-GP-007-interceptor-grey-v1/staging-p1'),
                                  ('TRANSIT r4', 'ART-FUT-TRANSIT-01-concept-r4/staging'), ('robot staging-p1', 'ART-GP-006-ROBOT-engineer-v1/staging-p1'),
                                  ('UI-04 staging-p1', 'ART-UI-04-encounter-guidance-v1/staging-p1'), ('UI-04 staging-p1-fix', 'ART-UI-04-encounter-guidance-v1/staging-p1-fix'),
                                  ('UI-04 staging-p1-fix2', 'ART-UI-04-encounter-guidance-v1/staging-p1-fix2'))}
EVID = 'Starship-Unreal-Lab/Automation/Evidence/Deliveries248-20261030/turret-independent.json'
REQUEST = 'Starship-Unreal-Lab/Docs/ArtRequests.md'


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
        d = os.path.join(ART, rel)
        lines = [l for l in open(os.path.join(d, 'SHA256SUMS.txt'), encoding='utf-8-sig').read().splitlines() if l.strip()]
        bad = [l for l in lines if sha(os.path.join(d, l[66:])) != l[:64]]
        out[k] = {'SHA256SUMS': sha(os.path.join(d, 'SHA256SUMS.txt')), 'entries': len(lines), 'mismatches': len(bad)}
    return out


def run_check(kit, *extra):
    r = subprocess.run([sys.executable, '-X', 'utf8', os.path.join(kit, 'source', 'k01d_colcheck.py'), kit, ROOT] + list(extra), capture_output=True, text=True, encoding='utf-8')
    return r.returncode, r.stdout + r.stderr


if os.path.exists(S):
    sys.exit('staging-p0-collision-fix exists - delivered packages are frozen; refusing')
if os.path.exists(T):
    sys.exit('staging-p0-collision-fix.partial exists from an earlier failed run; inspect and remove it first')
if any(os.path.normcase(os.path.realpath(SCR)).startswith(os.path.normcase(os.path.realpath(os.path.join(ART, rel)))) for rel in FROZEN.values()) or \
        os.path.normcase(os.path.realpath(SCR)).startswith(os.path.normcase(os.path.realpath(KIT))):
    sys.exit('scratch dir must be outside the kit and every frozen package')
before = frozen_state()
for d in ('data', 'reports/logs', 'source'):
    os.makedirs(os.path.join(T, d), exist_ok=True)
shutil.copy2(os.path.join(W, 'data', 'collision-proposal.json'), os.path.join(T, 'data', 'collision-proposal.json'))
for f in ('collision-coverage.json', 'collision-clearance.json'):
    shutil.copy2(os.path.join(W, 'reports', f), os.path.join(T, 'reports', f))
for f in glob.glob(os.path.join(W, 'reports', 'logs', '*.log')):
    shutil.copy2(f, os.path.join(T, 'reports', 'logs', os.path.basename(f)))
shutil.copy2(os.path.join(SRC, 'README.md'), os.path.join(T, 'README.md'))
for p in glob.glob(os.path.join(SRC, '*')):
    if p.endswith(('.py', '.ps1')):
        shutil.copy2(p, os.path.join(T, 'source', os.path.basename(p)))
p0d = os.path.join(ROOT, P0REL)
listed = {l[66:]: l[:64] for l in open(os.path.join(p0d, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines() if l.strip()}
json.dump({'note': 'files of the frozen staging-p0 this fix keeps unchanged (FBX, blend, assembly, joints, markers, sites, motion, previews, ...); '
                   'data/collision-proposal.json of P0 is superseded by data/collision-proposal.json here',
           'package': P0REL, 'sha256sums': sha(os.path.join(p0d, 'SHA256SUMS.txt')), 'superseded': ['data/collision-proposal.json'],
           'files': [{'path': P0REL + '/' + f, 'sha256': h} for f, h in sorted(listed.items()) if f != 'data/collision-proposal.json']},
          open(os.path.join(T, 'reuse-p0.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
COV = json.load(open(os.path.join(T, 'reports', 'collision-coverage.json'), encoding='utf-8'))
CLR = json.load(open(os.path.join(T, 'reports', 'collision-clearance.json'), encoding='utf-8'))


def manifest(check=None, files=None):
    return {'id': 'ART-GP-010-P0-collision-fix', 'author': 'Claude', 'date': '2026-10-30',
            'request': 'user 2026-10-30 after Codex MAIN248 retest: barrel capsules and the plinth underside were not covered; fix only the collision proposal, '
                       'checker and evidence; no FBX / shape / pivot / joint / stow change',
            'requestRef': {'path': REQUEST, 'sha256': sha(os.path.join(ROOT, REQUEST))}, 'codexEvidence': {'path': EVID, 'sha256': sha(os.path.join(ROOT, EVID))},
            'p0Package': {'path': P0REL, 'sha256sums': sha(os.path.join(p0d, 'SHA256SUMS.txt')), 'frozen': True},
            'coverage': {k: {'samples': v['samples'], 'uncovered': v['uncovered'], 'shapeToMeshVolume': v['shapeToMeshVolume']} for k, v in COV['coverage'].items()},
            'baseVsShip': COV['baseVsShip'],
            'clearance': {k: {'overlaps': v['overlapCount'], 'refinement': v['refinement'],
                              't1AntennaBarrelShapesCm': v['byLabel']['antenna']['barrels']['sampledMinCm']} for k, v in CLR['sites'].items()},
            'verificationScope': {'cpu': 'numpy: coverage (45 lattice points per triangle + exact whole-triangle containment), exact shape-to-ship distance, '
                                         'shape clearance over the P0 motion with continuous bounds', 'nativeImport': 'not run by Claude (Codex)', 'gpu': 'none'},
            'prototypeOnly': True, 'finalGameplayDimensions': False, 'unrealVerified': False, 'gpuVerified': False, 'installed': False, 'cpuOnly': True,
            'tools': {'python': platform.python_version(), 'numpy': numpy.__version__}, 'frozenPackagesChecked': before, 'checks': check, 'files': files}


json.dump(manifest(), open(os.path.join(T, 'manifest.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
syn = os.path.join(SCR, 'k01d-colfix-synthetic-package')
if os.path.exists(syn):
    shutil.rmtree(syn)
shutil.copytree(T, syn)
json.dump({'modes': {}}, open(os.path.join(syn, 'reports', 'check-modes.json'), 'w', encoding='utf-8'))
with open(os.path.join(syn, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n') as fh:
    for rel, h in sorted(tree(syn).items()):
        fh.write('%s  %s\n' % (h, rel))
modes = {}
t0 = tree(syn); code, log = run_check(syn); t1 = tree(syn)
modes['default'] = {'exit': code, 'unchanged': t0 == t1, 'stdoutOnly': 'stdout only' in log, 'ok': t0 == t1 and 'stdout only' in log and code in (0, 1)}
outside = os.path.join(SCR, 'k01d-colfix-synthetic-report.json')
if os.path.exists(outside):
    os.remove(outside)
code, log = run_check(syn, '--report', outside); t2 = tree(syn)
modes['reportOutside'] = {'exit': code, 'unchanged': t1 == t2, 'written': os.path.isfile(outside), 'ok': t1 == t2 and os.path.isfile(outside) and code in (0, 1)}
inside_p = os.path.join(syn, 'reports', 'evil.json')
code, log = run_check(syn, '--report', inside_p); t3 = tree(syn)
modes['reportInsideRefused'] = {'exit': code, 'unchanged': t2 == t3, 'written': os.path.exists(inside_p), 'ok': code == 2 and t2 == t3 and not os.path.exists(inside_p)}
link = os.path.join(SCR, 'k01d-colfix-link-into-package')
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
json.dump({'note': 'k01d_colcheck.py report modes on an independent synthetic frozen copy; every file hashed before and after each call',
           'syntheticSha256Sums': sha(os.path.join(syn, 'SHA256SUMS.txt')), 'files': len(t0), 'modes': modes},
          open(os.path.join(T, 'reports', 'check-modes.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
shutil.rmtree(syn)
if os.path.exists(outside):
    os.remove(outside)
if not all(v['ok'] for v in modes.values()):
    print(json.dumps(modes, ensure_ascii=False, indent=1)); sys.exit('checker report modes failed; %s left for inspection' % T)
rep = os.path.join(SCR, 'k01d-colfix-package-check.json')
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
json.dump(manifest({'passed': '%d/%d' % (CK['passed'], CK['total']), 'criteria': {c['check']: c['ok'] for c in CK['checks']}, 'checkerModes': {k: v['ok'] for k, v in modes.items()}},
                   [{'path': f, 'bytes': os.path.getsize(os.path.join(T, f)), 'sha256': sha(os.path.join(T, f))} for f in FILES]),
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
print('PACKAGE_K01D_COLFIX', 'files', len(present), 'sums', len(lines), 'mismatches', len(bad), 'unlisted', sorted(present - listed2)[:5],
      'SHA256SUMS', sha(os.path.join(S, 'SHA256SUMS.txt')), 'checks', '%d/%d' % (CK['passed'], CK['total']), 'modes', {k: v['ok'] for k, v in modes.items()},
      'frozen untouched', after == before, flush=True)
sys.exit(1 if bad or present != listed2 or after != before or any(v['mismatches'] for v in after.values()) else 0)
