# ART-GP-010-P1-A (Claude): assemble staging-p1-material from work-p1/ and source-p1/ - editable .blend, 18 LOD FBX, P1 data (binding, parts /
# LOD, interfaces, pending unlock, decals, assembly, collision reference), CPU boards and renders, checker, README, reuse.json. Freezing:
# checker report modes on a synthetic copy; two mutated synthetic packages (yaw LOD1 replaced by LOD0, an MI asset path changed) that must
# make the checker exit non-zero; the package check with its report outside; manifest / FILELIST / SHA256SUMS; retried rename;
# re-verification; frozen packages unchanged.
# Usage: python package_p1a.py <kit dir> <游戏 root> <scratch dir outside every package>
import sys, os, json, shutil, hashlib, glob, subprocess, platform, time
import numpy
sys.dont_write_bytecode = True
KIT, ROOT, SCR = sys.argv[1:4]
S = os.path.join(KIT, 'staging-p1-material'); T = S + '.partial'; W = os.path.join(KIT, 'work-p1'); SRC = os.path.join(KIT, 'source-p1')
ART = os.path.join(ROOT, 'Starship-Interior', 'artifacts'); GA = 'gameplay-art/'
KREL = 'Starship-Interior/artifacts/gameplay-art/ART-GP-010-K01-defense-grey-v1/'
FROZEN = {k: GA + v for k, v in (('K-01 P0 staging-p0', 'ART-GP-010-K01-defense-grey-v1/staging-p0'),
                                  ('K-01 staging-p0-collision-fix (accepted MAIN249)', 'ART-GP-010-K01-defense-grey-v1/staging-p0-collision-fix'),
                                  ('GP007-P1 staging-p1','ART-GP-007-interceptor-grey-v1/staging-p1'), ('TRANSIT r4', 'ART-FUT-TRANSIT-01-concept-r4/staging'),
                                  ('robot staging-p1', 'ART-GP-006-ROBOT-engineer-v1/staging-p1'), ('UI-04 staging-p1', 'ART-UI-04-encounter-guidance-v1/staging-p1'),
                                  ('UI-04 staging-p1-fix', 'ART-UI-04-encounter-guidance-v1/staging-p1-fix'), ('UI-04 staging-p1-fix2', 'ART-UI-04-encounter-guidance-v1/staging-p1-fix2'))}
CONTRACT = 'Starship-Unreal-Lab/Docs/ArtContracts/ART-GP-010-K01-defense-P1-main248.json'
RECEIPT = 'Starship-Unreal-Lab/Docs/ArtContracts/ART-GP-010-K01-defense-main248-review.json'
RECEIPT249 = 'Starship-Unreal-Lab/Docs/ArtContracts/ART-GP-010-K01-defense-collision-main249-review.json'
REQUEST ='Starship-Unreal-Lab/Docs/ArtRequests.md'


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
    r = subprocess.run([sys.executable, '-X', 'utf8', os.path.join(kit, 'source', 'k01p1_check.py'), kit, ROOT] + list(extra), capture_output=True, text=True, encoding='utf-8')
    return r.returncode, r.stdout + r.stderr


def sums(d):
    with open(os.path.join(d, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n') as fh:
        for rel, h in sorted(tree(d).items()):
            if rel != 'SHA256SUMS.txt':
                fh.write('%s  %s\n' % (h, rel))


if os.path.exists(S):
    sys.exit('staging-p1-material exists - delivered packages are frozen; refusing')
if os.path.exists(T):
    sys.exit('staging-p1-material.partial exists from an earlier failed run; inspect and remove it first')
if any(os.path.normcase(os.path.realpath(SCR)).startswith(os.path.normcase(os.path.realpath(os.path.join(ART, rel)))) for rel in FROZEN.values()) or \
        os.path.normcase(os.path.realpath(SCR)).startswith(os.path.normcase(os.path.realpath(KIT))):
    sys.exit('scratch dir must be outside the kit and every frozen package')
before = frozen_state()
for d in ('blend', 'fbx', 'data', 'previews/renders', 'reports/logs', 'source'):
    os.makedirs(os.path.join(T, d), exist_ok=True)
shutil.copy2(os.path.join(W, 'blend', 'K01Def_P1A.blend'), os.path.join(T, 'blend', 'K01Def_P1A.blend'))
for f in glob.glob(os.path.join(W, 'fbx', '*.fbx')):
    shutil.copy2(f, os.path.join(T, 'fbx', os.path.basename(f)))
for f in ('material-binding.json', 'parts-lod.json', 'interfaces-p1.json', 'pending-unlock.json', 'hazard-decals.json', 'assembly-p1.json',
          'collision-reference.json', 'build-report-p1.json'):
    shutil.copy2(os.path.join(W, 'data', f), os.path.join(T, 'data', f))
for f in glob.glob(os.path.join(W, 'previews', '*.png')):
    shutil.copy2(f, os.path.join(T, 'previews', os.path.basename(f)))
for f in glob.glob(os.path.join(W, 'renders', '*')):
    shutil.copy2(f, os.path.join(T, 'previews', 'renders', os.path.basename(f)))
for f in glob.glob(os.path.join(W, 'reports', 'logs', '*.log')):
    shutil.copy2(f, os.path.join(T, 'reports', 'logs', os.path.basename(f)))
shutil.copy2(os.path.join(SRC, 'README.md'), os.path.join(T, 'README.md'))
for p in glob.glob(os.path.join(SRC, '*')):
    if p.endswith(('.py', '.ps1')):
        shutil.copy2(p, os.path.join(T, 'source', os.path.basename(p)))
p0d = os.path.join(ROOT, KREL + 'staging-p0'); cfd = os.path.join(ROOT, KREL + 'staging-p0-collision-fix')
p0l = {l[66:]: l[:64] for l in open(os.path.join(p0d, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines() if l.strip()}
json.dump({'note': 'unchanged inputs reused by path + SHA: P0 joints / markers / motion / sites / sightline / reference / design and the P0 FBX the held-shell '
                   'check compares against; the collision data is the MAIN249-accepted staging-p0-collision-fix; prep-p1 is the preparation this builds on',
           'p0': {'package': KREL + 'staging-p0', 'sha256sums': sha(os.path.join(p0d, 'SHA256SUMS.txt')),
                  'files': [{'path': KREL + 'staging-p0/' + f, 'sha256': h} for f, h in sorted(p0l.items()) if f.startswith(('data/', 'fbx/'))]},
           'collision': {'package': KREL + 'staging-p0-collision-fix', 'sha256sums': sha(os.path.join(cfd, 'SHA256SUMS.txt')),
                         'acceptedBy': {'path': RECEIPT249, 'sha256': sha(os.path.join(ROOT, RECEIPT249))}},
           'prepP1': {f: {'path': KREL + 'prep-p1/' + f, 'sha256': sha(os.path.join(KIT, 'prep-p1', f))} for f in ('interfaces.json', 'parts-materials.json', 'pending.json', 'README.md')}},
          open(os.path.join(T, 'reuse.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
BR = json.load(open(os.path.join(T, 'data', 'build-report-p1.json'), encoding='utf-8'))
BIND = json.load(open(os.path.join(T, 'data', 'material-binding.json'), encoding='utf-8'))
CR = json.load(open(os.path.join(T, 'data', 'collision-reference.json'), encoding='utf-8'))


def manifest(check=None, files=None):
    return {'id': 'ART-GP-010-P1-A', 'author': 'Claude', 'date': '2026-10-30', 'kind': 'turret production chain and K-01 material candidate; NOT final art',
            'request': 'ArtRequests MAIN249 / MAIN248 + contract ART-GP-010-K01-defense-P1-main248 nextMajorWork + user 2026-10-30',
            'requestRef': {'path': REQUEST, 'sha256': sha(os.path.join(ROOT, REQUEST))}, 'receipt': {'path': RECEIPT, 'sha256': sha(os.path.join(ROOT, RECEIPT))},
            'collisionReceipt': {'path': RECEIPT249, 'sha256': sha(os.path.join(ROOT, RECEIPT249))},
            'contract': {'path': CONTRACT, 'sha256': sha(os.path.join(ROOT, CONTRACT))},
            'primarySite': 'T2 (preferred candidate, not an approved installation)', 'comparisonSite': 'T1',
            'trianglesPerAssembledTurret': BR['totals'], 'limits': [12000, 6000, 2400],
            'slots': {s['slot']: s['asset'] for s in BIND['slots']}, 'slotsPerTurret': {k: v['count'] for k, v in BIND['perAssembledTurret'].items()},
            'heldShellsReuseP0': True, 'freeShellChanged': 'barrel_rest LOD0 chamfer 0.5 cm inside the P0 box',
            'collision': {'package': CR['package'], 'proposalSha256': CR['proposal']['sha256'], 'shapes': CR['proposal']['shapeCount'],
                          'budget': 'T2 within 24 (MAIN249); T1 comparison only'},
            'verificationScope': {'cpu': 'numpy + raw FBX reader: slots / roles / held-shell identity / LOD budget / sockets / oracle / rest chamfer vs collision; Cycles CPU material samples',
                                  'nativeImport': 'not run by Claude (Codex: FBX LOD import, sockets, slot binding to the MIs)', 'gpu': 'none (Unreal lighting of the MIs pending)'},
            'prototypeOnly': True, 'finalGameplayDimensions': False, 'unrealVerified': False, 'gpuVerified': False, 'installed': False, 'cpuOnly': True,
            'tools': {'python': platform.python_version(), 'numpy': numpy.__version__, 'blender': '5.2 (background, factory startup)'},
            'frozenPackagesChecked': before, 'checks': check, 'files': files}


json.dump(manifest(), open(os.path.join(T, 'manifest.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
syn = os.path.join(SCR, 'k01p1-synthetic-package')
if os.path.exists(syn):
    shutil.rmtree(syn)
shutil.copytree(T, syn)
json.dump({'modes': {}}, open(os.path.join(syn, 'reports', 'check-modes.json'), 'w', encoding='utf-8'))
sums(syn)
modes = {}
t0 = tree(syn); code, log = run_check(syn); t1 = tree(syn)
modes['default'] = {'exit': code, 'unchanged': t0 == t1, 'stdoutOnly': 'stdout only' in log, 'ok': t0 == t1 and 'stdout only' in log and code in (0, 1)}
outside = os.path.join(SCR, 'k01p1-synthetic-report.json')
if os.path.exists(outside):
    os.remove(outside)
code, log = run_check(syn, '--report', outside); t2 = tree(syn)
modes['reportOutside'] = {'exit': code, 'unchanged': t1 == t2, 'written': os.path.isfile(outside), 'ok': t1 == t2 and os.path.isfile(outside) and code in (0, 1)}
inside_p = os.path.join(syn, 'reports', 'evil.json')
code, log = run_check(syn, '--report', inside_p); t3 = tree(syn)
modes['reportInsideRefused'] = {'exit': code, 'unchanged': t2 == t3, 'written': os.path.exists(inside_p), 'ok': code == 2 and t2 == t3 and not os.path.exists(inside_p)}
link = os.path.join(SCR, 'k01p1-link-into-package')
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


def mut_lod(d):
    shutil.copy2(os.path.join(d, 'fbx', 'SM_K01Def_yaw_LOD0.fbx'), os.path.join(d, 'fbx', 'SM_K01Def_yaw_LOD1.fbx'))


def mut_mi(d):
    p = os.path.join(d, 'data', 'material-binding.json'); b = json.load(open(p, encoding='utf-8'))
    b['slots'][0]['asset'] = '/Game/Wayfarer/Materials/Instances/MI_mat_0240'; json.dump(b, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


neg = {}
for name, fn, expect in (('yawLod1ReplacedByLod0', mut_lod, 'heldShellsKeepP0Geometry'), ('armourBoundToOtherMI', mut_mi, 'slotsBoundToK01Materials')):
    d = os.path.join(SCR, 'k01p1-negative-' + name)
    if os.path.exists(d):
        shutil.rmtree(d)
    shutil.copytree(T, d); fn(d)
    json.dump({'modes': {}}, open(os.path.join(d, 'reports', 'check-modes.json'), 'w', encoding='utf-8')); sums(d)
    code, log = run_check(d)
    neg[name] = {'exit': code, 'expectedFailure': expect, 'failedChecks': sorted({l.split()[2] for l in log.splitlines() if l.startswith('CHECK FAIL')})}
    shutil.rmtree(d)
json.dump({'note': 'k01p1_check.py report modes on an independent synthetic frozen copy (files hashed before / after each call); negativeExits: mutated '
                   'synthetic packages that must exit 1', 'files': len(t0), 'modes': modes, 'negativeExits': neg},
          open(os.path.join(T, 'reports', 'check-modes.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
if not all(v['ok'] for v in modes.values()) or not all(v['exit'] == 1 and v['expectedFailure'] in v['failedChecks'] for v in neg.values()):
    print(json.dumps({'modes': modes, 'neg': neg}, ensure_ascii=False, indent=1)); sys.exit('checker modes / negative exits failed; %s left for inspection' % T)
rep = os.path.join(SCR, 'k01p1-package-check.json')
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
print('PACKAGE_K01P1A', 'files', len(present), 'sums', len(lines), 'mismatches', len(bad), 'unlisted', sorted(present - listed2)[:5],
      'SHA256SUMS', sha(os.path.join(S, 'SHA256SUMS.txt')), 'checks', '%d/%d' % (CK['passed'], CK['total']), 'modes', {k: v['ok'] for k, v in modes.items()},
      'negativeExits', {k: v['exit'] for k, v in neg.items()}, 'frozen untouched', after == before, flush=True)
sys.exit(1 if bad or present != listed2 or after != before or any(v['mismatches'] for v in after.values()) else 0)
