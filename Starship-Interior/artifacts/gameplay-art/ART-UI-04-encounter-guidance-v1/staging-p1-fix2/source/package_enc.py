# ART-UI-04-P1-fix2 (Claude): assemble staging-p1-fix2 (MAIN246 E246-01 reference-logic fix on top of fix1: model, checker, fixtures, state table,
# contract reference, reuse-p1 / diff-vs-p1 / diff-vs-fix1, README) from work-p1-fix2/ and source-p1-fix2/. Packaging is the fix1 script with these
# paths and staging-p1-fix added to the frozen list. No image is shipped: boards, frames, icon, layout and copy stay in
# the frozen staging-p1 and are referenced by path + SHA. Before freezing: (1) checker report modes on an independent synthetic package (default
# stdout, report outside, report inside refused, link back inside refused) with SHA-256 of every file before and after; (2) the package check with
# its report written outside and then copied in; (3) manifest.json, FILELIST.txt (path TAB bytes, without the two list files) and SHA256SUMS.txt
# (every file except itself); then rename (retried: a WinError 5 once hit the P1 rename) and re-verify. Frozen packages (UI-04 P1 included) are
# only read.
# Usage: python package_enc.py <kit dir> <游戏 root> <scratch dir outside every package>
import sys, os, json, shutil, hashlib, glob, subprocess, platform, time
import numpy, PIL
sys.dont_write_bytecode = True
KIT, ROOT, SCR = sys.argv[1:4]
S = os.path.join(KIT, 'staging-p1-fix2'); T = S + '.partial'; W = os.path.join(KIT, 'work-p1-fix2'); SRC = os.path.join(KIT, 'source-p1-fix2')
ART = os.path.join(ROOT, 'Starship-Interior', 'artifacts')
GA = 'gameplay-art/'
FROZEN = {k: v for k, v in (
    ('GP007 concept r1', GA + 'ART-GP-007-interceptor-concept/staging'), ('GP007 concept r2', GA + 'ART-GP-007-interceptor-concept-r2/staging'),
    ('GP007 concept r3', GA + 'ART-GP-007-interceptor-concept-r3/staging'), ('GP007-P1 staging-p1', GA + 'ART-GP-007-interceptor-grey-v1/staging-p1'),
    ('GP007-P1 staging-p1-notes', GA + 'ART-GP-007-interceptor-grey-v1/staging-p1-notes'), ('GP007-P2 staging-p2', GA + 'ART-GP-007-interceptor-visual-v1/staging-p2'),
    ('GP008-P1 staging-p1', GA + 'ART-GP-008-combat-feedback-v1/staging-p1'), ('GP009-P1 staging-p1', GA + 'ART-GP-009-encounter-hud-v1/staging-p1'),
    ('engineer staging-p1-r3', GA + 'ART-GP-006-NPC-engineer-v1/staging-p1-r3'), ('robot staging-p1', GA + 'ART-GP-006-ROBOT-engineer-v1/staging-p1'),
    ('ART-UI-01 staging-b1', GA + 'ART-UI-01-interface-rebuild-v1/staging-b1'), ('ART-UI-01 staging-b2', GA + 'ART-UI-01-interface-rebuild-v1/staging-b2'),
    ('ART-UI-01 staging-b3', GA + 'ART-UI-01-interface-rebuild-v1/staging-b3'), ('ART-UI-02-P0 staging-p0', GA + 'ART-UI-02-repair-guidance-proposal/staging-p0'),
    ('ART-UI-02-P1 staging-p1', GA + 'ART-UI-02-repair-crew-v1/staging-p1'), ('ART-UI-02-P2 staging-p2', GA + 'ART-UI-02-repair-crew-v1/staging-p2'),
    ('ART-UI-03-P0 staging-p0', GA + 'ART-UI-03-flight-guidance-proposal/staging-p0'), ('ART-UI-03-P1 staging-p1', GA + 'ART-UI-03-flight-guidance-v1/staging-p1'),
    ('ART-FLIGHT-01 staging-p1', GA + 'ART-FLIGHT-01-flight-visuals-v1/staging-p1'), ('ART-FLIGHT-01 staging-p1-notes', GA + 'ART-FLIGHT-01-flight-visuals-v1/staging-p1-notes'),
    ('ART-UI-04-P0 staging-p0', GA + 'ART-UI-04-encounter-guidance-proposal/staging-p0'), ('ART-UI-04-P1 staging-p1', GA + 'ART-UI-04-encounter-guidance-v1/staging-p1'),
    ('ART-UI-04-P1 staging-p1-fix', GA + 'ART-UI-04-encounter-guidance-v1/staging-p1-fix'), ('freight-art-v132 staging', 'freight-art-v132/staging'))}
RT = 'Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/'
READ = ['Private/WayfarerEncounterUI.cpp', 'Public/WayfarerEncounterUI.h', 'Private/WayfarerClientHUD.cpp', 'Private/WayfarerGameplay.cpp']
REQUEST = 'Starship-Unreal-Lab/Docs/ArtRequests.md'
CONTRACT = 'Starship-Unreal-Lab/Docs/ArtContracts/ART-UI-04-encounter-guidance-main241.json'
RECEIPT = 'Starship-Unreal-Lab/Docs/ArtContracts/ART-UI-04-encounter-guidance-main246-review.json'
REVIEW = 'Starship-Unreal-Lab/Automation/Evidence/EncounterUI246-20261030/independent-review.json'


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
    r = subprocess.run([sys.executable, '-X', 'utf8', os.path.join(kit, 'source', 'enc_check.py'), kit, ROOT] + list(extra), capture_output=True, text=True, encoding='utf-8')
    return r.returncode, r.stdout + r.stderr


if os.path.exists(S):
    sys.exit('staging-p1-fix2 exists - delivered packages are frozen; refusing')
if os.path.exists(T):
    sys.exit('staging-p1-fix2.partial exists from an earlier failed run; inspect and remove it first')
if any(os.path.normcase(os.path.realpath(SCR)).startswith(os.path.normcase(os.path.realpath(os.path.join(ART, rel)))) for rel in FROZEN.values()) or \
        os.path.normcase(os.path.realpath(SCR)).startswith(os.path.normcase(os.path.realpath(KIT))):
    sys.exit('scratch dir must be outside the kit and every frozen package')
before = frozen_state()
shutil.copytree(os.path.join(W, 'fixtures'), os.path.join(T, 'fixtures'))
os.makedirs(os.path.join(T, 'reports', 'logs'), exist_ok=True); os.makedirs(os.path.join(T, 'source'), exist_ok=True)
for f in ('contract-reference.json', 'state-table.csv', 'reuse-p1.json', 'diff-vs-p1.json', 'diff-vs-fix1.json'):
    shutil.copy2(os.path.join(W, f), os.path.join(T, f))
shutil.copy2(os.path.join(SRC, 'README.md'), os.path.join(T, 'README.md'))
for p in glob.glob(os.path.join(SRC, '*')):                              # authoritative editable sources (README.md sits at the package root)
    if p.endswith(('.py', '.json')):
        shutil.copy2(p, os.path.join(T, 'source', os.path.basename(p)))
for f in glob.glob(os.path.join(W, 'reports', 'logs', '*.log')):
    shutil.copy2(f, os.path.join(T, 'reports', 'logs', os.path.basename(f)))
cref = json.load(open(os.path.join(T, 'contract-reference.json'), encoding='utf-8'))
reuse = json.load(open(os.path.join(T, 'reuse-p1.json'), encoding='utf-8'))
diff = json.load(open(os.path.join(T, 'diff-vs-p1.json'), encoding='utf-8'))


def manifest(check=None, files=None):
    return {
        'id': 'ART-UI-04-P1-fix2', 'author': 'Claude', 'date': '2026-10-30',
        'request': 'ArtRequests MAIN246 / MAIN247 (staging-p1 and staging-p1-fix stay frozen; E246-01 fixed in staging-p1-fix2; model / checker / fixtures only)',
        'requestRef': {'path': REQUEST, 'sha256': sha(os.path.join(ROOT, REQUEST)), 'section': 'MAIN247 / MAIN246 (2026-10-30)'},
        'receipt': {'path': RECEIPT, 'sha256': sha(os.path.join(ROOT, RECEIPT))}, 'review': {'path': REVIEW, 'sha256': sha(os.path.join(ROOT, REVIEW))},
        'contract': {'path': CONTRACT, 'sha256': sha(os.path.join(ROOT, CONTRACT)), 'changed': False}, 'contractReference': 'contract-reference.json',
        'p1Package': cref['p1Package'], 'fix1Package': cref['fix1Package'],
        'corrections': {'E246-01': 'MAIN242 Read / FCursor: nothing presented unless available, active boolean, an active encounter has threat + epoch, hold explicitly none; '
                                   'no consumption without a current epoch (never the event epoch); explicit baseline on recovery, no replay',
                        'E244-01..03': 'kept from staging-p1-fix (re-verified)'},
        'kind': 'reference-logic fix: single reference model, checker, fixtures (states / expected / counter / counter244 / counter246 / events), state table; no image',
        'reusedFromP1': {'files': len(reuse['files']), 'sha256sums': reuse['sha256sums'], 'list': 'reuse-p1.json'},
        'fixtureDiff': {'changed': diff['changed'], 'added': len(diff['added'])},
        'bindingFields': 45, 'planned': True, 'installedSource': None,
        'candidateOnly': True, 'prototypeOnly': True, 'unrealVerified': False, 'gpuVerified': False, 'installed': False, 'combatEnabled': False, 'cpuOnly': True,
        'noEngineAssets': True, 'newAssets': {'png': 0, 'svg': 0, 'fbx': 0},
        'status': 'logic fix for Codex review; boards of staging-p1 stay valid (re-computed by the checker, not redrawn); combat not enabled; no Unreal / Unity / save change',
        'sourceSnapshot': {RT + f: sha(os.path.join(ROOT, RT + f)) for f in READ},
        'frozenPackagesChecked': before,
        'tools': {'python': platform.python_version(), 'numpy': numpy.__version__, 'pillow': PIL.__version__, 'blender': None, 'unreal': None},
        'checks': check, 'files': files,
    }


json.dump(manifest(), open(os.path.join(T, 'manifest.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
syn = os.path.join(SCR, 'enc-p1fix-synthetic-package')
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
outside = os.path.join(SCR, 'enc-p1fix-synthetic-report.json')
if os.path.exists(outside):
    os.remove(outside)
code, log = run_check(syn, '--report', outside); t2 = tree(syn)
modes['reportOutside'] = {'exit': code, 'unchanged': t1 == t2, 'written': os.path.isfile(outside), 'ok': t1 == t2 and os.path.isfile(outside) and code in (0, 1)}
inside_p = os.path.join(syn, 'reports', 'evil.json')
code, log = run_check(syn, '--report', inside_p); t3 = tree(syn)
modes['reportInsideRefused'] = {'exit': code, 'unchanged': t2 == t3, 'written': os.path.exists(inside_p), 'ok': code == 2 and t2 == t3 and not os.path.exists(inside_p)}
link = os.path.join(SCR, 'enc-p1fix-link-into-package')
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
json.dump({'note': 'enc_check.py report modes on an independent synthetic frozen package (a copy of this package before freezing, with its own SHA256SUMS.txt); '
                   'every file hashed before and after each call. The real frozen packages were not used.',
           'syntheticSha256Sums': syn_sums, 'files': len(t0), 'modes': modes}, open(os.path.join(T, 'reports', 'check-modes.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
shutil.rmtree(syn)
if os.path.exists(outside):
    os.remove(outside)
if not all(v['ok'] for v in modes.values()):
    print(json.dumps(modes, ensure_ascii=False, indent=1))
    sys.exit('checker report modes failed; %s left for inspection, not frozen' % T)
rep = os.path.join(SCR, 'enc-p1fix-package-check.json')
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
for attempt in range(6):                                                 # a scanner holding a handle gave WinError 5 once; retry, then fail loudly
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
print('PACKAGE_ENC_P1_FIX2', 'files', len(present), 'sums', len(lines), 'mismatches', len(bad), 'unlisted', sorted(present - listed)[:5],
      'SHA256SUMS', sha(os.path.join(S, 'SHA256SUMS.txt')), 'checks', '%d/%d' % (CK['passed'], CK['total']), 'modes', {k: v['ok'] for k, v in modes.items()},
      'frozen untouched', after == before, flush=True)
sys.exit(1 if bad or present != listed or after != before or any(v['mismatches'] for v in after.values()) else 0)
