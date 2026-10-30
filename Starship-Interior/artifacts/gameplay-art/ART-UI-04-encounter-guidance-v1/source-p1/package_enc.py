# ART-UI-04-P1 (Claude): assemble staging-p1 (first self-defence encounter formal UI resources: tables, copy, bindings, contract reference,
# reuse table, layout, flow, fixtures incl. counterexamples and event sequences, the enc_intent_defend icon, CPU boards, model / build / icon /
# check sources) from work-p1/ and source-p1/. Before freezing: (1) checker report modes on an independent synthetic package (default stdout,
# report outside, report inside refused, link back inside refused) with SHA-256 of every file before and after; (2) the package check with
# its report written outside and then copied in; (3) manifest.json, FILELIST.txt (path TAB bytes, without the two list files) and
# SHA256SUMS.txt (every file except itself); then rename and re-verify. Frozen packages (UI-04 P0 included) are only read.
# work-p1/prep (the keyed GP007 preview sprite for the boards and the icon build directory) is not shipped; it is regenerated.
# Usage: python package_enc.py <kit dir> <游戏 root> <scratch dir outside every package>
import sys, os, json, shutil, hashlib, glob, subprocess, platform
import numpy, PIL
sys.dont_write_bytecode = True
KIT, ROOT, SCR = sys.argv[1:4]
S = os.path.join(KIT, 'staging-p1'); T = S + '.partial'; W = os.path.join(KIT, 'work-p1'); SRC = os.path.join(KIT, 'source-p1')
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
    ('ART-UI-04-P0 staging-p0', GA + 'ART-UI-04-encounter-guidance-proposal/staging-p0'), ('freight-art-v132 staging', 'freight-art-v132/staging'))}
RT = 'Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/'
READ = ['WayfarerClientHUD.cpp', 'WayfarerInterfaceCopy225.inl', 'WayfarerInterfaceCopy226.inl', 'WayfarerInterfaceCopy231.inl', 'WayfarerInterfaceCopy233.inl',
        'WayfarerGameplay.cpp', 'WayfarerGameplayEngineer.cpp', 'WayfarerFlightGuidance.cpp', 'WayfarerRepair.cpp', 'WayfarerEngineerPawn.cpp']
REQUEST = 'Starship-Unreal-Lab/Docs/ArtRequests.md'
CONTRACT = 'Starship-Unreal-Lab/Docs/ArtContracts/ART-UI-04-encounter-guidance-main241.json'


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
    sys.exit('staging-p1 exists - delivered packages are frozen; refusing')
if os.path.exists(T):
    sys.exit('staging-p1.partial exists from an earlier failed run; inspect and remove it first')
if any(os.path.normcase(os.path.realpath(SCR)).startswith(os.path.normcase(os.path.realpath(os.path.join(ART, rel)))) for rel in FROZEN.values()) or \
        os.path.normcase(os.path.realpath(SCR)).startswith(os.path.normcase(os.path.realpath(KIT))):
    sys.exit('scratch dir must be outside the kit and every frozen package')
before = frozen_state()
for sub in ('copy', 'flow', 'fixtures', 'previews', 'textures'):
    shutil.copytree(os.path.join(W, sub), os.path.join(T, sub))
os.makedirs(os.path.join(T, 'reports', 'logs'), exist_ok=True)
for f in ('sheets.json',):
    shutil.copy2(os.path.join(W, 'reports', f), os.path.join(T, 'reports', f))
shutil.copytree(os.path.join(W, 'reports', 'layout-720p'), os.path.join(T, 'reports', 'layout-720p'))
shutil.copytree(os.path.join(W, 'source', 'svg'), os.path.join(T, 'source', 'svg'))
for f in ('contract-reference.json', 'bindings.json', 'state-table.csv', 'ownership.csv', 'copy-table.csv', 'reuse-table.csv', 'reused-assets.json', 'layout.json'):
    shutil.copy2(os.path.join(W, f), os.path.join(T, f))
shutil.copy2(os.path.join(SRC, 'README.md'), os.path.join(T, 'README.md'))
for p in glob.glob(os.path.join(SRC, '*')):                              # authoritative editable sources (README.md sits at the package root)
    if p.endswith(('.py', '.json')):
        shutil.copy2(p, os.path.join(T, 'source', os.path.basename(p)))
for f in glob.glob(os.path.join(W, 'reports', 'logs', '*.log')):
    shutil.copy2(f, os.path.join(T, 'reports', 'logs', os.path.basename(f)))
sheets = json.load(open(os.path.join(T, 'reports', 'sheets.json'), encoding='utf-8'))['sheets']
cref = json.load(open(os.path.join(T, 'contract-reference.json'), encoding='utf-8'))


def manifest(check=None, files=None):
    return {
        'id': 'ART-UI-04-P1', 'author': 'Claude', 'date': '2026-10-30', 'request': 'ArtRequests MAIN241 + user 2026-10-30 (P0 stays frozen; E241-01..03 merged into P1; formal resources at once)',
        'requestRef': {'path': REQUEST, 'sha256': sha(os.path.join(ROOT, REQUEST)), 'section': 'MAIN241：UI-04 P0可作正式包起点；三组小修后立即制作完整P1（2026-10-30）'},
        'contract': {'path': CONTRACT, 'sha256': sha(os.path.join(ROOT, CONTRACT))}, 'contractReference': 'contract-reference.json',
        'p0Package': cref['p0Package'], 'review': cref['review'],
        'requestText': 'ART-UI-04-P1 first self-defence encounter, complete formal UI resources: threat / identification, response choice, execution / blocked, component '
                       'damage, coexistence with the independent cold-chain repair, lost target, pause / failure / read-only, reload, unconfirmed result, player C takeover '
                       'back to freight. HUD, route-page response group, Tab encounter card, journal and result; editable layout, stable-ID copy, formal bindings '
                       '(43 + 2 fields, planned, installedSource null), synthetic event sequences, 1080p / 720p boards, one new self-defence intent icon; E241-01..03 '
                       'merged with counterexamples that catch the old behaviour',
        'kind': 'formal UI resources (stage 4 preparation): bindings, copy, state / ownership / flow, single reference model, fixtures and event sequences, layout + SVG, '
                'one icon (SVG + 64 / 48 PNG), CPU boards, read-only checker',
        'corrections': ['E241-01', 'E241-02', 'E241-03'],
        'builtOn': {'ART-UI-04-P0 staging-p0': 'frozen, read only: source copied into source-p1 (P1 changes marked ART-UI-04-P1); 38 state IDs kept',
                    'ART-GP-009-P1 staging-p1': 'frozen, read only: elements, textures, placement and state art are the baseline',
                    'ART-GP-007 / ART-GP-008': 'frozen, read only: icons, target model, effect flip-books referenced by path + SHA'},
        'interfaces': ['IF-%d' % i for i in range(25, 36)], 'bindingFields': 45,
        'candidateOnly': True, 'prototypeOnly': True, 'unrealVerified': False, 'gpuVerified': False, 'installed': False, 'cpuOnly': True, 'noEngineAssets': True,
        'newAssets': {'runtimePng': 2, 'icons': ['textures/icons/64/enc_intent_defend.png', 'textures/icons/48/enc_intent_defend.png'], 'svg': 'source/svg/icons/enc_intent_defend.svg',
                      'fbx': 0, 'niagara': 0, 'motion': 0, 'note': 'previews / 720p frames / flow diagram are design images, not runtime assets'},
        'status': 'formal UI resource candidate for Codex; combat is not enabled; no Unreal / Unity / save / gameplay change; boards are CPU-composited design images, '
                  'not in-game acceptance; cockpit protection is a layout reference only',
        'sourceSnapshot': {RT + f: sha(os.path.join(ROOT, RT + f)) for f in READ},
        'references': {'screenshots': {s['background']: sha(os.path.join(ROOT, s['background'])) for s in sheets}},
        'frozenPackagesChecked': before,
        'tools': {'python': platform.python_version(), 'numpy': numpy.__version__, 'pillow': PIL.__version__, 'blender': None, 'unreal': None},
        'checks': check, 'files': files,
    }


json.dump(manifest(), open(os.path.join(T, 'manifest.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
syn = os.path.join(SCR, 'enc-p1-synthetic-package')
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
outside = os.path.join(SCR, 'enc-p1-synthetic-report.json')
if os.path.exists(outside):
    os.remove(outside)
code, log = run_check(syn, '--report', outside); t2 = tree(syn)
modes['reportOutside'] = {'exit': code, 'unchanged': t1 == t2, 'written': os.path.isfile(outside), 'ok': t1 == t2 and os.path.isfile(outside) and code in (0, 1)}
inside_p = os.path.join(syn, 'reports', 'evil.json')
code, log = run_check(syn, '--report', inside_p); t3 = tree(syn)
modes['reportInsideRefused'] = {'exit': code, 'unchanged': t2 == t3, 'written': os.path.exists(inside_p), 'ok': code == 2 and t2 == t3 and not os.path.exists(inside_p)}
link = os.path.join(SCR, 'enc-p1-link-into-package')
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
rep = os.path.join(SCR, 'enc-p1-package-check.json')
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
print('PACKAGE_ENC_P1', 'files', len(present), 'sums', len(lines), 'mismatches', len(bad), 'unlisted', sorted(present - listed)[:5],
      'SHA256SUMS', sha(os.path.join(S, 'SHA256SUMS.txt')), 'checks', '%d/%d' % (CK['passed'], CK['total']), 'modes', {k: v['ok'] for k, v in modes.items()},
      'frozen untouched', after == before, flush=True)
sys.exit(1 if bad or present != listed or after != before or any(v['mismatches'] for v in after.values()) else 0)
