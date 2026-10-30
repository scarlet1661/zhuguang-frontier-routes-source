# ART-FLIGHT-01 E237-01 (Claude): assemble staging-p1-notes (clock interface supplement) from work-notes/ and source-notes/. As for the
# other packages: (1) checker report modes on an independent synthetic package with SHA-256 of every file before and after; (2) the package
# check with its report written outside and copied in; (3) manifest.json, FILELIST.txt and SHA256SUMS.txt; then rename and re-verify.
# The frozen staging-p1, every other frozen package and the game sources are only read.
# Usage: python package_notes.py <kit dir> <游戏 root> <scratch dir outside every package>
import sys, os, json, shutil, hashlib, glob, subprocess, platform
sys.dont_write_bytecode = True
KIT, ROOT, SCR = sys.argv[1:4]
S = os.path.join(KIT, 'staging-p1-notes'); T = S + '.partial'; W = os.path.join(KIT, 'work-notes'); SRC = os.path.join(KIT, 'source-notes')
ART = os.path.join(ROOT, 'Starship-Interior', 'artifacts')
FROZEN = {'FLIGHT-P1': 'gameplay-art/ART-FLIGHT-01-flight-visuals-v1/staging-p1', 'ROBOT-P0': 'gameplay-art/ART-GP-006-ROBOT-engineer-v1/staging-p0',
          'ROBOT-P0-fold': 'gameplay-art/ART-GP-006-ROBOT-engineer-v1/staging-p0-fold', 'engineer r3': 'gameplay-art/ART-GP-006-NPC-engineer-v1/staging-p1-r3',
          'GP007-P2': 'gameplay-art/ART-GP-007-interceptor-visual-v1/staging-p2', 'GP008-P1': 'gameplay-art/ART-GP-008-combat-feedback-v1/staging-p1',
          'DETAIL03-P4': 'gameplay-art/ART-FUT-DETAIL-03-workbay-cargo-equipment-v1/staging-p4', 'UI-01-B3': 'gameplay-art/ART-UI-01-interface-rebuild-v1/staging-b3',
          'UI-02-P2': 'gameplay-art/ART-UI-02-repair-crew-v1/staging-p2', 'UI-03-P0': 'gameplay-art/ART-UI-03-flight-guidance-proposal/staging-p0',
          'UI-03-P1': 'gameplay-art/ART-UI-03-flight-guidance-v1/staging-p1', 'TRANSIT-01-r2': 'gameplay-art/ART-FUT-TRANSIT-01-concept-r2/staging'}
RT = 'Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/'
SNAP = [RT + 'Public/WayfarerTransitPresentation.h', RT + 'Private/WayfarerTransitPresentation.cpp', RT + 'Public/WayfarerFlightVisuals.h',
        RT + 'Private/WayfarerFlightVisualState.cpp', RT + 'Private/WayfarerFlightVisuals.cpp', RT + 'Private/WayfarerFlightVisualAudit.cpp',
        RT + 'Private/WayfarerGameplayStellar.cpp', RT + 'Private/WayfarerStellarTransit.cpp', RT + 'Private/WayfarerFlightSpace.cpp', RT + 'Public/WayfarerFlightSpace.h']
REQUEST = 'Starship-Unreal-Lab/Docs/ArtRequests.md'; REVIEW = 'Starship-Unreal-Lab/Docs/ArtContracts/ART-FLIGHT-01-main237-review.json'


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
    r = subprocess.run([sys.executable, '-X', 'utf8', os.path.join(kit, 'source', 'fl_notes_check.py'), kit, ROOT] + list(extra), capture_output=True, text=True, encoding='utf-8')
    return r.returncode, r.stdout + r.stderr


if os.path.exists(S):
    sys.exit('staging-p1-notes exists - delivered packages are frozen; refusing')
if os.path.exists(T):
    sys.exit('staging-p1-notes.partial exists from an earlier failed run; inspect and remove it first')
if any(os.path.normcase(os.path.realpath(SCR)).startswith(os.path.normcase(os.path.realpath(os.path.join(ART, rel)))) for rel in FROZEN.values()) or \
        os.path.normcase(os.path.realpath(SCR)).startswith(os.path.normcase(os.path.realpath(KIT))):
    sys.exit('scratch dir must be outside the kit and every frozen package')
missing = [p for p in SNAP if not os.path.isfile(os.path.join(ROOT, p))]
if missing:
    sys.exit('source snapshot files missing: %s' % missing)
before = frozen_state()
os.makedirs(os.path.join(T, 'reports', 'logs')); os.makedirs(os.path.join(T, 'source'))
for f in ('effects-clock.json', 'effects.json'):
    shutil.copy2(os.path.join(W, f), os.path.join(T, f))
shutil.copy2(os.path.join(W, 'reports', 'clock-fixtures.json'), os.path.join(T, 'reports', 'clock-fixtures.json'))
for f in ('fl_clock.py', 'fl_notes_build.py', 'fl_notes_check.py', 'package_notes.py', 'notes_reuse.json'):
    shutil.copy2(os.path.join(SRC, f), os.path.join(T, 'source', f))
shutil.copy2(os.path.join(SRC, 'README.md'), os.path.join(T, 'README.md'))
CLK = json.load(open(os.path.join(T, 'effects-clock.json'), encoding='utf-8'))


def manifest(check=None, files=None):
    return {
        'id': 'ART-FLIGHT-01-P1-notes-E237-01', 'author': 'Claude', 'date': __import__('datetime').date.today().isoformat(),
        'request': 'ArtRequests MAIN236/237 E237-01 + user message 2026-10-30', 'requestRef': {'path': REQUEST, 'sha256': sha(os.path.join(ROOT, REQUEST))},
        'review': {'path': REVIEW, 'sha256': sha(os.path.join(ROOT, REVIEW))},
        'base': CLK['base'], 'replacesInBase': [o['path'] for o in CLK['patch']],
        'fixtures': [f['id'] for f in CLK['fixtures']], 'mutantsCaught': {k: v['caught'] for k, v in CLK['mutants'].items()},
        'unrealVerified': False, 'gpuVerified': False, 'installed': False, 'cpuOnly': True, 'noEngineAssets': True, 'assetsChanged': False,
        'status': 'documentation / interface / checker supplement to the frozen staging-p1; no FBX, texture, colour or level change; the fixtures run on a CPU reference '
                  'consumer model, not Unreal, GPU or Shipping',
        'sourceSnapshot': {p: sha(os.path.join(ROOT, p)) for p in SNAP},
        'reused': json.load(open(os.path.join(SRC, 'notes_reuse.json'), encoding='utf-8'))['files'], 'frozenPackagesChecked': before,
        'tools': {'python': platform.python_version(), 'blender': None, 'unreal': None},
        'checks': check, 'files': files}


json.dump(manifest(), open(os.path.join(T, 'manifest.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
syn = os.path.join(SCR, 'notes-synthetic-package')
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
outside = os.path.join(SCR, 'notes-synthetic-report.json')
if os.path.exists(outside):
    os.remove(outside)
code, log = run_check(syn, '--report', outside); t2 = tree(syn)
modes['reportOutside'] = {'exit': code, 'unchanged': t1 == t2, 'written': os.path.isfile(outside), 'ok': t1 == t2 and os.path.isfile(outside) and code in (0, 1)}
inside_p = os.path.join(syn, 'reports', 'evil.json')
code, log = run_check(syn, '--report', inside_p); t3 = tree(syn)
modes['reportInsideRefused'] = {'exit': code, 'unchanged': t2 == t3, 'written': os.path.exists(inside_p), 'ok': code == 2 and t2 == t3 and not os.path.exists(inside_p)}
link = os.path.join(SCR, 'notes-link-into-package')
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
json.dump({'note': 'fl_notes_check.py report modes on an independent synthetic frozen package (a copy of this package before freezing, with its own SHA256SUMS.txt); '
                   'every file hashed before and after each call. The real frozen packages were not used.',
           'syntheticSha256Sums': sha(os.path.join(syn, 'SHA256SUMS.txt')), 'files': len(t0), 'modes': modes},
          open(os.path.join(T, 'reports', 'check-modes.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
shutil.rmtree(syn)
if os.path.exists(outside):
    os.remove(outside)
if not all(v['ok'] for v in modes.values()):
    print(json.dumps(modes, ensure_ascii=False, indent=1))
    sys.exit('checker report modes failed; %s left for inspection, not frozen' % T)
rep = os.path.join(SCR, 'notes-package-check.json')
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
print('PACKAGE_NOTES', 'files', len(present), 'sums', len(lines), 'mismatches', len(bad), 'unlisted', sorted(present - listed)[:5],
      'SHA256SUMS', sha(os.path.join(S, 'SHA256SUMS.txt')), 'checks', '%d/%d' % (CK['passed'], CK['total']), 'modes', {k: v['ok'] for k, v in modes.items()},
      'frozen untouched', after == before, flush=True)
sys.exit(1 if bad or present != listed or after != before or any(v['mismatches'] for v in after.values()) else 0)
