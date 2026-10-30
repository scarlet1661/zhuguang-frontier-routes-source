# ART-GP-010-P0 (Claude): assemble staging-p0 (K-01 self-defence turret mechanism greybox) from work-p0/ and source-p0/. Before freezing:
# (1) checker report modes on an independent synthetic package (default stdout, report outside, report inside refused, link back inside
# refused) with SHA-256 of every file before and after; (2) the package check with its report written outside and then copied in;
# (3) manifest.json, FILELIST.txt (path TAB bytes, without the two list files) and SHA256SUMS.txt (every file except itself); then rename
# (retried) and re-verify. Frozen packages are only read. work-p0/renders, ship-current-B.npz and roof-grids.npz are regenerable, not shipped.
# Usage: python package_k01d.py <kit dir> <游戏 root> <scratch dir outside every package>
import sys, os, json, shutil, hashlib, glob, subprocess, platform, time
import numpy, PIL
sys.dont_write_bytecode = True
KIT, ROOT, SCR = sys.argv[1:4]
S = os.path.join(KIT, 'staging-p0'); T = S + '.partial'; W = os.path.join(KIT, 'work-p0'); SRC = os.path.join(KIT, 'source-p0')
ART = os.path.join(ROOT, 'Starship-Interior', 'artifacts'); GA = 'gameplay-art/'
FROZEN = {k: v for k, v in (
    ('GP007 concept r1', GA + 'ART-GP-007-interceptor-concept/staging'), ('GP007 concept r2', GA + 'ART-GP-007-interceptor-concept-r2/staging'),
    ('GP007 concept r3', GA + 'ART-GP-007-interceptor-concept-r3/staging'), ('GP007-P1 staging-p1', GA + 'ART-GP-007-interceptor-grey-v1/staging-p1'),
    ('GP007-P2 staging-p2', GA + 'ART-GP-007-interceptor-visual-v1/staging-p2'), ('TRANSIT r4 staging', GA + 'ART-FUT-TRANSIT-01-concept-r4/staging'),
    ('robot staging-p1', GA + 'ART-GP-006-ROBOT-engineer-v1/staging-p1'), ('ART-UI-04-P1 staging-p1', GA + 'ART-UI-04-encounter-guidance-v1/staging-p1'),
    ('ART-UI-04-P1 staging-p1-fix', GA + 'ART-UI-04-encounter-guidance-v1/staging-p1-fix'))}
REQUEST = 'Starship-Unreal-Lab/Docs/ArtRequests.md'
CONTRACT = 'Starship-Unreal-Lab/Docs/ArtContracts/ART-GP-010-K01-defense-grey-main244.json'
BLENDER = 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'
FONT = 'C:/Windows/Fonts/msyh.ttc'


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
        bad = [l for l in lines if sha(os.path.join(d, l[66:].strip().lstrip('*'))) != l[:64]]
        out[k] = {'SHA256SUMS': sha(os.path.join(d, 'SHA256SUMS.txt')), 'entries': len(lines), 'mismatches': len(bad)}
    return out


def run_check(kit, *extra):
    r = subprocess.run([sys.executable, '-X', 'utf8', os.path.join(kit, 'source', 'k01d_check.py'), kit, ROOT] + list(extra), capture_output=True, text=True, encoding='utf-8')
    return r.returncode, r.stdout + r.stderr


if os.path.exists(S):
    sys.exit('staging-p0 exists - delivered packages are frozen; refusing')
if os.path.exists(T):
    sys.exit('staging-p0.partial exists from an earlier failed run; inspect and remove it first')
if any(os.path.normcase(os.path.realpath(SCR)).startswith(os.path.normcase(os.path.realpath(os.path.join(ART, rel)))) for rel in FROZEN.values()) or \
        os.path.normcase(os.path.realpath(SCR)).startswith(os.path.normcase(os.path.realpath(KIT))):
    sys.exit('scratch dir must be outside the kit and every frozen package')
before = frozen_state()
for sub in ('fbx', 'blend', 'previews'):
    shutil.copytree(os.path.join(W, sub), os.path.join(T, sub))
os.makedirs(os.path.join(T, 'data')); os.makedirs(os.path.join(T, 'reports', 'logs')); os.makedirs(os.path.join(T, 'source'))
for f in ('assembly.json', 'joints.json', 'markers.json', 'collision-proposal.json', 'sites.json', 'reference.json', 'motion.json', 'sightline.json', 'design.npz', 'build-report.json'):
    shutil.copy2(os.path.join(W, 'data', f), os.path.join(T, 'data', f))
for f in ('mesh-checks.json', 'roundtrip-raw.json', 'roundtrip-blender.json'):
    shutil.copy2(os.path.join(W, 'reports', f), os.path.join(T, 'reports', f))
for f in glob.glob(os.path.join(W, 'reports', 'logs', '*.log')):
    shutil.copy2(f, os.path.join(T, 'reports', 'logs', os.path.basename(f)))
shutil.copy2(os.path.join(SRC, 'README.md'), os.path.join(T, 'README.md'))
for p in glob.glob(os.path.join(SRC, '*')):
    if p.endswith(('.py', '.ps1')):
        shutil.copy2(p, os.path.join(T, 'source', os.path.basename(p)))
SITES = json.load(open(os.path.join(T, 'data', 'sites.json'), encoding='utf-8')); BUILD = json.load(open(os.path.join(T, 'data', 'build-report.json'), encoding='utf-8'))
MOT = json.load(open(os.path.join(T, 'data', 'motion.json'), encoding='utf-8')); REF = json.load(open(os.path.join(T, 'data', 'reference.json'), encoding='utf-8'))


def manifest(check=None, files=None):
    return {
        'id': 'ART-GP-010-P0', 'author': 'Claude', 'date': '2026-10-30', 'milestone': 'P0 mechanically reviewable prototype (greybox)',
        'request': 'ArtRequests MAIN244 + user 2026-10-30 (after the UI-04 P1-fix, start ART-GP-010 at once)',
        'requestRef': {'path': REQUEST, 'sha256': sha(os.path.join(ROOT, REQUEST)), 'section': 'MAIN244：UI-04-P1三组定向返修后，立即做K-01自卫炮塔机构原型（2026-10-30）'},
        'contract': {'path': CONTRACT, 'sha256': sha(os.path.join(ROOT, CONTRACT))}, 'references': REF['inputs'],
        'kind': 'K-01 self-defence turret mechanism greybox: one articulated turret (yaw / folding arm / pitch / twin barrels), compared at GP007 T1 and T2 on the '
                'current-import K-01; site adapter plinths conform to the roof with >= 1 cm clearance; external stow; FBX per part; data; motion / interference evidence; CPU boards',
        'sites': {k: {'originUeCm': v['originUeCm'], 'mountingPlaneZCm': v['mountingPlaneZCm'], 'plinthCm': v['plinth']['heightRangeCm'],
                      'plinthMinDistanceToShipCm': v['plinth']['exactMinDistanceToShipCm']} for k, v in SITES.items()},
        'budgets': {'trianglesPerSiteAssembly': BUILD['totals']['perSiteAssembly'], 'trianglesAllFbx': BUILD['totals']['triangles'], 'limit': 6000, 'materials': 2},
        'motionSummary': {k: {'overlaps': v['overlapCount'], 'refinement': v['refinement'], 'envelope': v['envelope']} for k, v in MOT['sites'].items()},
        'unresolved': {'D5 thermal / plume': 'null in Codex engineering data: 待工程验证', 'D7 structure / mounting / service': 'null: 待工程验证',
                       'actuators, cable wrap, power, ammunition path': '待工程验证', 'final aiming limits / firing arc': 'not given (prototype limits only)'},
        'prototypeOnly': True, 'finalGameplayDimensions': False, 'unrealVerified': False, 'gpuVerified': False, 'installed': False, 'cpuOnly': True,
        'noShipEdits': 'K-01 hull, interior, door / stairs, antenna, radiators and mechanisms untouched; nothing moved to make room',
        'tools': {'python': platform.python_version(), 'numpy': numpy.__version__, 'pillow': PIL.__version__, 'blender': '5.2 (background, factory startup, Cycles CPU)',
                  'blenderExe': BLENDER, 'boardFont': {'path': FONT, 'sha256': sha(FONT)}},
        'frozenPackagesChecked': before, 'checks': check, 'files': files,
    }


json.dump(manifest(), open(os.path.join(T, 'manifest.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
syn = os.path.join(SCR, 'k01d-synthetic-package')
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
outside = os.path.join(SCR, 'k01d-synthetic-report.json')
if os.path.exists(outside):
    os.remove(outside)
code, log = run_check(syn, '--report', outside); t2 = tree(syn)
modes['reportOutside'] = {'exit': code, 'unchanged': t1 == t2, 'written': os.path.isfile(outside), 'ok': t1 == t2 and os.path.isfile(outside) and code in (0, 1)}
inside_p = os.path.join(syn, 'reports', 'evil.json')
code, log = run_check(syn, '--report', inside_p); t3 = tree(syn)
modes['reportInsideRefused'] = {'exit': code, 'unchanged': t2 == t3, 'written': os.path.exists(inside_p), 'ok': code == 2 and t2 == t3 and not os.path.exists(inside_p)}
link = os.path.join(SCR, 'k01d-link-into-package')
try:
    import _winapi
    if os.path.exists(link):
        os.rmdir(link)
    _winapi.CreateJunction(os.path.join(syn, 'reports'), link)
    code, log = run_check(syn, '--report', os.path.join(link, 'evil2.json')); t4 = tree(syn)
    modes['reportViaLinkRefused'] = {'exit': code, 'unchanged': t3 == t4, 'written': os.path.exists(os.path.join(syn, 'reports', 'evil2.json')),
                                     'ok': code == 2 and t3 == t4 and not os.path.exists(os.path.join(syn, 'reports', 'evil2.json'))}
    os.rmdir(link)
except Exception as ex:                                                  # recorded, not hidden
    modes['reportViaLinkRefused'] = {'ok': False, 'error': repr(ex)}
syn_sums = sha(os.path.join(syn, 'SHA256SUMS.txt'))
json.dump({'note': 'k01d_check.py report modes on an independent synthetic frozen package (a copy of this package before freezing, with its own SHA256SUMS.txt); '
                   'every file hashed before and after each call. The real frozen packages were not used.',
           'syntheticSha256Sums': syn_sums, 'files': len(t0), 'modes': modes}, open(os.path.join(T, 'reports', 'check-modes.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
shutil.rmtree(syn)
if os.path.exists(outside):
    os.remove(outside)
if not all(v['ok'] for v in modes.values()):
    print(json.dumps(modes, ensure_ascii=False, indent=1))
    sys.exit('checker report modes failed; %s left for inspection, not frozen' % T)
rep = os.path.join(SCR, 'k01d-package-check.json')
code, log = run_check(T, '--package', '--report', rep)
open(os.path.join(T, 'reports', 'logs', 'check-package.log'), 'w', encoding='utf-8').write(log)
if code:
    print(log[-4000:])
    sys.exit('package check failed (exit %d); %s left for inspection, not frozen' % (code, T))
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
    sys.exit('rename %s -> %s failed 6 times; partial left for inspection' % (T, S))
lines = open(os.path.join(S, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines()
bad = [l for l in lines if sha(os.path.join(S, l[66:])) != l[:64]]
listed = set(l[66:] for l in lines) | {'SHA256SUMS.txt'}
present = set(os.path.relpath(p, S).replace('\\', '/') for p in glob.glob(os.path.join(S, '**', '*'), recursive=True) if os.path.isfile(p))
after = frozen_state()
print('PACKAGE_K01D', 'files', len(present), 'sums', len(lines), 'mismatches', len(bad), 'unlisted', sorted(present - listed)[:5],
      'SHA256SUMS', sha(os.path.join(S, 'SHA256SUMS.txt')), 'checks', '%d/%d' % (CK['passed'], CK['total']), 'modes', {k: v['ok'] for k, v in modes.items()},
      'frozen untouched', after == before, flush=True)
sys.exit(1 if bad or present != listed or after != before or any(v['mismatches'] for v in after.values()) else 0)
