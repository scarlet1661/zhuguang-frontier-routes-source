# ART-UI-02-P2 (Claude): assemble staging-p2 (formal repair / engineer interface sources, layout, bindings, fixtures, copy, flow, boards)
# from work-p2/ and source-p2/. Before freezing: (1) checker report modes on an independent synthetic package (default stdout, report
# outside, report inside refused, link back inside refused) with SHA-256 of every file before and after (MAIN229 E229-TOOL);
# (2) the package check with its report written outside and then copied in; (3) manifest.json, FILELIST.txt (path TAB bytes, without
# the two list files) and SHA256SUMS.txt (every file except itself); then rename and re-verify. Frozen packages are only read.
# Usage: python package_rc.py <kit dir> <游戏 root> <scratch dir outside every package>
import sys, os, json, shutil, hashlib, glob, subprocess, platform
import numpy, PIL
sys.dont_write_bytecode = True
KIT, ROOT, SCR = sys.argv[1:4]
S = os.path.join(KIT, 'staging-p2'); T = S + '.partial'; W = os.path.join(KIT, 'work-p2'); SRC = os.path.join(KIT, 'source-p2')
ART = os.path.join(ROOT, 'Starship-Interior', 'artifacts')
FROZEN = {'GP007-P1 staging-p1': 'gameplay-art/ART-GP-007-interceptor-grey-v1/staging-p1', 'GP007-P1 staging-p1-notes': 'gameplay-art/ART-GP-007-interceptor-grey-v1/staging-p1-notes',
          'GP007-P2 staging-p2': 'gameplay-art/ART-GP-007-interceptor-visual-v1/staging-p2', 'GP008-P1 staging-p1': 'gameplay-art/ART-GP-008-combat-feedback-v1/staging-p1',
          'GP009-P1 staging-p1': 'gameplay-art/ART-GP-009-encounter-hud-v1/staging-p1', 'engineer staging-p1-r3': 'gameplay-art/ART-GP-006-NPC-engineer-v1/staging-p1-r3',
          'ART-UI-01 staging-b1': 'gameplay-art/ART-UI-01-interface-rebuild-v1/staging-b1', 'ART-UI-01 staging-b2': 'gameplay-art/ART-UI-01-interface-rebuild-v1/staging-b2',
          'ART-UI-01 staging-b3': 'gameplay-art/ART-UI-01-interface-rebuild-v1/staging-b3', 'ART-UI-02-P1 staging-p1': 'gameplay-art/ART-UI-02-repair-crew-v1/staging-p1',
          'ART-UI-02-P0 staging-p0': 'gameplay-art/ART-UI-02-repair-guidance-proposal/staging-p0', 'freight-art-v132 staging': 'freight-art-v132/staging'}
RT = 'Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/'
READ = ['WayfarerEngineer.cpp', 'WayfarerColdChain.cpp', 'WayfarerGameplayEngineer.cpp', 'WayfarerSessionEngineer.cpp', 'WayfarerSession.cpp', 'WayfarerGameplay.cpp',
        'WayfarerView.cpp', 'WayfarerClientHUD.cpp', 'WayfarerInterface225.cpp', 'WayfarerInterface226.cpp', 'WayfarerDevice226.h', 'WayfarerInterfaceCopy226.inl', 'WayfarerCrew223.inl',
        'WayfarerEngineerPawn.cpp', 'WayfarerEconomy.cpp']
CONTRACT = 'Starship-Unreal-Lab/Docs/ArtContracts/ART-UI-02-repair-crew-main228.json'
REVIEW = 'Starship-Unreal-Lab/Docs/ArtContracts/ART-UI-02-P0-main229-review.json'


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def tree(d):
    return {os.path.relpath(p, d).replace('\\', '/'): sha(p) for p in glob.glob(os.path.join(d, '**', '*'), recursive=True) if os.path.isfile(p)}


def frozen_state():
    out = {}
    for k, rel in FROZEN.items():
        d = os.path.join(ART, rel)
        lines = [l for l in open(os.path.join(d, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines() if l.strip()]
        bad = [l for l in lines if sha(os.path.join(d, l[66:])) != l[:64]]
        out[k] = {'SHA256SUMS': sha(os.path.join(d, 'SHA256SUMS.txt')), 'entries': len(lines), 'mismatches': len(bad)}
    return out


def run_check(kit, *extra):
    r = subprocess.run([sys.executable, '-X', 'utf8', os.path.join(kit, 'source', 'rc_check.py'), kit, ROOT] + list(extra), capture_output=True, text=True, encoding='utf-8')
    return r.returncode, r.stdout + r.stderr


if os.path.exists(S):
    sys.exit('staging-p2 exists - delivered packages are frozen; refusing')
if os.path.exists(T):
    sys.exit('staging-p2.partial exists from an earlier failed run; inspect and remove it first')
for p in (SCR,):
    if any(os.path.normcase(os.path.realpath(p)).startswith(os.path.normcase(os.path.realpath(os.path.join(ART, rel)))) for rel in FROZEN.values()) or \
            os.path.normcase(os.path.realpath(p)).startswith(os.path.normcase(os.path.realpath(KIT))):
        sys.exit('scratch dir must be outside the kit and every frozen package')
before = frozen_state()
for sub in ('copy', 'data', 'fixtures', 'flow', 'previews', 'source'):
    shutil.copytree(os.path.join(W, sub), os.path.join(T, sub))
os.makedirs(os.path.join(T, 'reports', 'logs'), exist_ok=True)
shutil.copy2(os.path.join(W, 'reports', 'sheets.json'), os.path.join(T, 'reports', 'sheets.json'))
shutil.copytree(os.path.join(W, 'reports', 'layout-720p'), os.path.join(T, 'reports', 'layout-720p'))
for f in ('README.md', 'reused-assets.json', 'contract-reference.json', 'layout.json'):
    shutil.copy2(os.path.join(W, f), os.path.join(T, f))
for p in glob.glob(os.path.join(SRC, '*')):                              # authoritative editable sources
    if p.endswith(('.py', '.json')):
        shutil.copy2(p, os.path.join(T, 'source', os.path.basename(p)))
sheets = json.load(open(os.path.join(T, 'reports', 'sheets.json'), encoding='utf-8'))['sheets']
bgs = sorted({s['background'] for s in sheets})
needles = [n for r in json.load(open(os.path.join(SRC, 'rc_copy.json'), encoding='utf-8'))['rows'] for n in r.get('codeSource', [])]
needles += [n for s in json.load(open(os.path.join(SRC, 'rc_flow.json'), encoding='utf-8'))['states'] for n in s.get('codeSource', [])]
SNAP = sorted(set(READ) | {n.split('#', 1)[0] for n in needles})


def manifest(check=None, files=None):
    return {
        'id': 'ART-UI-02-P2', 'author': 'Claude', 'date': '2026-10-29', 'request': 'MAIN228 + MAIN229 + user 2026-10-29',
        'requestText': 'P0 as the starting point, MAIN228 contract (IF-15..20, E228-01..04) and the MAIN229 review merged once, then the full formal repair teaching / '
                       'engineer collaboration interface: HUD next and alert, device screens, crew page and Tab card as editable SVG and layout, stable copy, IF bindings, '
                       'flow and synthetic fixtures, read-only checker and reports, 6-8 CPU boards; no new operation, rule, save field, PNG / FBX / Niagara or character motion',
        'kind': 'formal interface sources: display-list components (SVG), layout.json, data/bindings.json, copy table, flow spec, fixtures, reference presentation model, CPU boards',
        'contract': {'path': CONTRACT, 'sha256': sha(os.path.join(ROOT, CONTRACT))}, 'review': {'path': REVIEW, 'sha256': sha(os.path.join(ROOT, REVIEW))},
        'builtOn': {'ART-UI-02-P0 staging-p0': 'frozen, read only: 26 states and the P0 copy IDs are the start', 'ART-UI-02-P1 staging-p1': 'frozen, read only, reference'},
        'naming': 'retest is 复测 (runtime and installed b2)',
        'candidateOnly': True, 'unrealVerified': False, 'gpuVerified': False, 'installed': False, 'cpuOnly': True, 'noEngineAssets': True,
        'newAssets': {'png': 0, 'fbx': 0, 'niagara': 0, 'motion': 0},
        'status': 'formal UI sources for Codex to implement IF-15..20; no Unreal / Unity / save / gameplay change; boards are CPU-composited design images, not in-game acceptance',
        'sourceSnapshot': {RT + f: sha(os.path.join(ROOT, RT + f)) for f in SNAP},
        'references': {'screenshots': {p: sha(os.path.join(ROOT, p)) for p in bgs}},
        'frozenPackagesChecked': before,
        'tools': {'python': platform.python_version(), 'numpy': numpy.__version__, 'pillow': PIL.__version__, 'blender': None, 'unreal': None},
        'checks': check, 'files': files,
    }


json.dump(manifest(), open(os.path.join(T, 'manifest.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
# (1) checker report modes on an independent synthetic frozen package (never on a real frozen package)
syn = os.path.join(SCR, 'p2-synthetic-package')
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
outside = os.path.join(SCR, 'p2-synthetic-report.json')
if os.path.exists(outside):
    os.remove(outside)
code, log = run_check(syn, '--report', outside); t2 = tree(syn)
modes['reportOutside'] = {'exit': code, 'unchanged': t1 == t2, 'written': os.path.isfile(outside), 'ok': t1 == t2 and os.path.isfile(outside) and code in (0, 1)}
inside_p = os.path.join(syn, 'reports', 'evil.json')
code, log = run_check(syn, '--report', inside_p); t3 = tree(syn)
modes['reportInsideRefused'] = {'exit': code, 'unchanged': t2 == t3, 'written': os.path.exists(inside_p), 'ok': code == 2 and t2 == t3 and not os.path.exists(inside_p)}
link = os.path.join(SCR, 'p2-link-into-package')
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
json.dump({'note': 'MAIN229 E229-TOOL: rc_check.py report modes on an independent synthetic frozen package (a copy of this package before freezing, with its own '
                   'SHA256SUMS.txt); every file hashed before and after each call. The real frozen packages were not used.',
           'syntheticSha256Sums': syn_sums, 'files': len(t0), 'modes': modes}, open(os.path.join(T, 'reports', 'check-modes.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
shutil.rmtree(syn)
if os.path.exists(outside):
    os.remove(outside)
if not all(v['ok'] for v in modes.values()):
    print(json.dumps(modes, ensure_ascii=False, indent=1))
    sys.exit('checker report modes failed; %s left for inspection, not frozen' % T)
# (2) the package check; its report goes outside first, then is copied in
rep = os.path.join(SCR, 'p2-package-check.json')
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
print('PACKAGE_RC_P2', 'files', len(present), 'sums', len(lines), 'mismatches', len(bad), 'unlisted', sorted(present - listed)[:5],
      'SHA256SUMS', sha(os.path.join(S, 'SHA256SUMS.txt')), 'checks', '%d/%d' % (CK['passed'], CK['total']), 'modes', {k: v['ok'] for k, v in modes.items()},
      'frozen untouched', after == before, flush=True)
sys.exit(1 if bad or present != listed or after != before or any(v['mismatches'] for v in after.values()) else 0)
