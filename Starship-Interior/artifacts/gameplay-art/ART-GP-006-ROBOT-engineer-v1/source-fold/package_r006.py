# ART-GP-006-ROBOT P0-fold (Claude, MAIN234): assemble staging-p0-fold (standby fold mechanism sample of A with E234-01 / 02, skeletal and
# part FBX, reports, CPU boards, sources) from work-fold/ and source-fold/. As for the UI packages: (1) checker report modes on an independent synthetic
# package with SHA-256 of every file before and after; (2) the package check with its report written outside and copied in;
# (3) manifest.json, FILELIST.txt and SHA256SUMS.txt; then rename and re-verify. Frozen packages and the measured game sources are only read.
# Usage: python package_r006.py <kit dir> <游戏 root> <scratch dir outside every package>
import sys, os, json, shutil, hashlib, glob, subprocess, platform
import numpy, PIL
sys.dont_write_bytecode = True
KIT, ROOT, SCR = sys.argv[1:4]
S = os.path.join(KIT, 'staging-p0-fold'); T = S + '.partial'; W = os.path.join(KIT, 'work-fold'); SRC = os.path.join(KIT, 'source-fold')
ART = os.path.join(ROOT, 'Starship-Interior', 'artifacts')
FROZEN = {'engineer staging-p1': 'gameplay-art/ART-GP-006-NPC-engineer-v1/staging-p1', 'engineer staging-p1-r2': 'gameplay-art/ART-GP-006-NPC-engineer-v1/staging-p1-r2',
          'engineer staging-p1-r3': 'gameplay-art/ART-GP-006-NPC-engineer-v1/staging-p1-r3',
          'GP007-P1 staging-p1': 'gameplay-art/ART-GP-007-interceptor-grey-v1/staging-p1', 'GP007-P1 staging-p1-notes': 'gameplay-art/ART-GP-007-interceptor-grey-v1/staging-p1-notes',
          'GP007-P2 staging-p2': 'gameplay-art/ART-GP-007-interceptor-visual-v1/staging-p2', 'GP008-P1 staging-p1': 'gameplay-art/ART-GP-008-combat-feedback-v1/staging-p1',
          'DETAIL03 staging-p4': 'gameplay-art/ART-FUT-DETAIL-03-workbay-cargo-equipment-v1/staging-p4',
          'ART-UI-01 staging-b3': 'gameplay-art/ART-UI-01-interface-rebuild-v1/staging-b3', 'ART-UI-02-P2 staging-p2': 'gameplay-art/ART-UI-02-repair-crew-v1/staging-p2',
          'ART-UI-03-P0 staging-p0': 'gameplay-art/ART-UI-03-flight-guidance-proposal/staging-p0', 'ART-UI-03-P1 staging-p1': 'gameplay-art/ART-UI-03-flight-guidance-v1/staging-p1',
          'ROBOT-P0 staging-p0': 'gameplay-art/ART-GP-006-ROBOT-engineer-v1/staging-p0'}
REVIEW = 'Starship-Unreal-Lab/Docs/ArtContracts/ART-GP-006-ROBOT-main234.json'
RT = 'Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/'
SNAP = [RT + f for f in ('WayfarerEngineerPawn.cpp', 'WayfarerMechanisms.cpp', 'WayfarerGameplay.cpp', 'WayfarerRepair.cpp', 'WayfarerCharacter.cpp')] + \
       ['Starship-Unreal-Lab/SourceData/import-manifest.json', 'Starship-Unreal-Lab/SourceData/runtime-bindings.json', 'Starship-Unreal-Lab/SourceData/runtime-cabin-bindings.json',
        'Starship-Unreal-Lab/Automation/Evidence/RepairUI231-20261029/20261029-222127-c4bf3874/engineer-runtime-verification.json',
        'Starship-Interior/artifacts/maintenance-install-v116/p1a-clearance.json']
REQUEST = 'Starship-Unreal-Lab/Docs/ArtRequests.md'
ENGINEER_CONTRACT = 'Starship-Unreal-Lab/Docs/ArtContracts/ART-GP-006-NPC-engineer-v1.json'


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
    r = subprocess.run([sys.executable, '-X', 'utf8', os.path.join(kit, 'source', 'r006_check.py'), kit, ROOT] + list(extra), capture_output=True, text=True, encoding='utf-8')
    return r.returncode, r.stdout + r.stderr


if os.path.exists(S):
    sys.exit('staging-p0-fold exists - delivered packages are frozen; refusing')
if os.path.exists(T):
    sys.exit('staging-p0-fold.partial exists from an earlier failed run; inspect and remove it first')
if any(os.path.normcase(os.path.realpath(SCR)).startswith(os.path.normcase(os.path.realpath(os.path.join(ART, rel)))) for rel in FROZEN.values()) or \
        os.path.normcase(os.path.realpath(SCR)).startswith(os.path.normcase(os.path.realpath(KIT))):
    sys.exit('scratch dir must be outside the kit and every frozen package')
before = frozen_state()
shutil.copytree(os.path.join(W, 'fbx'), os.path.join(T, 'fbx'))
shutil.copytree(os.path.join(W, 'previews'), os.path.join(T, 'previews'))
os.makedirs(os.path.join(T, 'reports', 'logs'), exist_ok=True); os.makedirs(os.path.join(T, 'source'), exist_ok=True)
for f in ('envelope.json', 'joints.json', 'rig.json', 'capsule.json', 'rig-signed.json'):
    shutil.copy2(os.path.join(W, 'reports', f), os.path.join(T, 'reports', f))
shutil.copy2(os.path.join(W, 'parts.json'), os.path.join(T, 'reports', 'parts.json'))
shutil.copy2(os.path.join(W, 'Robot_fold_source.blend'), os.path.join(T, 'source', 'Robot_fold_source.blend'))
for p in glob.glob(os.path.join(SRC, '*')):                              # editable sources (README.md sits at the package root)
    if p.endswith(('.py', '.json')):
        shutil.copy2(p, os.path.join(T, 'source', os.path.basename(p)))
shutil.copy2(os.path.join(SRC, 'README.md'), os.path.join(T, 'README.md'))
ENV = json.load(open(os.path.join(T, 'reports', 'envelope.json'), encoding='utf-8'))


def manifest(check=None, files=None):
    st = {k: {s: {x: v['states'][s][x] for x in ('maxRadialCm', 'maxWidthCm', 'maxDepthCm', 'maxHeightCm', 'lowestCm')} for s in v['states']} for k, v in ENV['objects'].items()}
    return {
        'id': 'ART-GP-006-ROBOT-P0-fold', 'author': 'Claude', 'date': __import__('datetime').date.today().isoformat(),
        'request': 'ArtRequests MAIN234 + ART-GP-006-ROBOT-main234.json (accepted A; E234-01 / E234-02; user standby fold) + user message 2026-10-30',
        'requestRef': {'path': REQUEST, 'sha256': sha(os.path.join(ROOT, REQUEST))},
        'reviewContract': {'path': REVIEW, 'sha256': sha(os.path.join(ROOT, REVIEW))},
        'basePackage': {'path': 'Starship-Interior/artifacts/gameplay-art/ART-GP-006-ROBOT-engineer-v1/staging-p0',
                        'sha256sums': 'a1ebf5f0b28471ede465f0b65a5443545daabe08061745cdae21674cfad00130', 'frozen': True},
        'requestText': 'standby fold / work deploy mechanism sample for the accepted wheeled column A: editable greybox, parts / bones, stow, deploy, mid-way stop and reverse, '
                       'full-frame envelope and mechanism sweep, signed wheel speed for forward / back / sideways / turning, 2-3 CPU boards, read-only check; '
                       'E234-01 capsule distance diagnostic and E234-02 signed joints merged',
        'corrections': {'E234-01': 'reports/capsule.json + checker capsuleDiagnostic; README no longer claims capsule containment',
                        'E234-02': 'reports/rig-signed.json (measured endpoints, wheel no-slip with wrong-sign counter-example) + rig.json signConvention / relations'},
        'fold': {'parkedFoldedHeightCm': ENV['objects']['SK_RobotA_Greybox']['states']['parked_folded']['maxHeightCm'], 'targetCm': 120.0, 'newBones': 0,
                 'scalar': 'Fold F in [0, 1]; stop = hold F, reverse = reverse dF/dt', 'clips': ['A_fold_cycle', 'A_fold_interrupt']},
        'referenceContract': {'path': ENGINEER_CONTRACT, 'sha256': sha(os.path.join(ROOT, ENGINEER_CONTRACT)), 'use': 'existing crew capsule only (r32 / half height 89)'},
        'envelopes': st,
        'candidateOnly': True, 'replacesEngineer': False, 'unrealVerified': False, 'gpuVerified': False, 'installed': False, 'cpuOnly': True,
        'excluded': ['finger bones', 'hand_r socket', 'contact repair', 'charging / energy', 'damage', 'combat', 'voice', 'NPC identity', 'collision / path / door / save changes'],
        'excludedFold': ['charging', 'fees', 'summon key', 'cabinet / storage box model', 'collision shrink when folded', 'repair contact'],
        'status': 'P0-fold mechanism sample for Codex review; fold bone ranges and the Fold mapping are not frozen; no P1 fine model; no Unreal / Unity / save / '
                  'gameplay change; boards are CPU-composited design images, not in-game acceptance; static size checks are not a passage certificate',
        'sourceSnapshot': {p: sha(os.path.join(ROOT, p)) for p in SNAP},
        'reused': json.load(open(os.path.join(SRC, 'r006_reuse.json'), encoding='utf-8'))['files'],
        'frozenPackagesChecked': before,
        'tools': {'python': platform.python_version(), 'numpy': numpy.__version__, 'pillow': PIL.__version__, 'blender': '5.2.2 LTS (background, factory settings, Cycles CPU)',
                  'unreal': None},
        'checks': check, 'files': files,
    }


json.dump(manifest(), open(os.path.join(T, 'manifest.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
# (1) checker report modes on an independent synthetic frozen package (never on a real frozen package)
syn = os.path.join(SCR, 'r006f-synthetic-package')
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
outside = os.path.join(SCR, 'r006f-synthetic-report.json')
if os.path.exists(outside):
    os.remove(outside)
code, log = run_check(syn, '--report', outside); t2 = tree(syn)
modes['reportOutside'] = {'exit': code, 'unchanged': t1 == t2, 'written': os.path.isfile(outside), 'ok': t1 == t2 and os.path.isfile(outside) and code in (0, 1)}
inside_p = os.path.join(syn, 'reports', 'evil.json')
code, log = run_check(syn, '--report', inside_p); t3 = tree(syn)
modes['reportInsideRefused'] = {'exit': code, 'unchanged': t2 == t3, 'written': os.path.exists(inside_p), 'ok': code == 2 and t2 == t3 and not os.path.exists(inside_p)}
link = os.path.join(SCR, 'r006f-link-into-package')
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
json.dump({'note': 'r006_check.py report modes on an independent synthetic frozen package (a copy of this package before freezing, with its own SHA256SUMS.txt); '
                   'every file hashed before and after each call. The real frozen packages were not used.',
           'syntheticSha256Sums': syn_sums, 'files': len(t0), 'modes': modes}, open(os.path.join(T, 'reports', 'check-modes.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
shutil.rmtree(syn)
if os.path.exists(outside):
    os.remove(outside)
if not all(v['ok'] for v in modes.values()):
    print(json.dumps(modes, ensure_ascii=False, indent=1))
    sys.exit('checker report modes failed; %s left for inspection, not frozen' % T)
# (2) the package check; its report goes outside first, then is copied in
rep = os.path.join(SCR, 'r006f-package-check.json')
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
os.rename(T, S)
lines = open(os.path.join(S, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines()
bad = [l for l in lines if sha(os.path.join(S, l[66:])) != l[:64]]
listed = set(l[66:] for l in lines) | {'SHA256SUMS.txt'}
present = set(os.path.relpath(p, S).replace('\\', '/') for p in glob.glob(os.path.join(S, '**', '*'), recursive=True) if os.path.isfile(p))
after = frozen_state()
print('PACKAGE_R006_P0_FOLD', 'files', len(present), 'sums', len(lines), 'mismatches', len(bad), 'unlisted', sorted(present - listed)[:5],
      'SHA256SUMS', sha(os.path.join(S, 'SHA256SUMS.txt')), 'checks', '%d/%d' % (CK['passed'], CK['total']), 'modes', {k: v['ok'] for k, v in modes.items()},
      'frozen untouched', after == before, flush=True)
sys.exit(1 if bad or present != listed or after != before or any(v['mismatches'] for v in after.values()) else 0)
