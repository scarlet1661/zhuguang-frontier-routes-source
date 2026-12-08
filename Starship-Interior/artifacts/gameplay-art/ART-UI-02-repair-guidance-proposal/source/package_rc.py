# ART-UI-02-P0 (Claude): assemble staging-p0 (state table, copy proposal, flow diagram, CPU boards, reference model) from work-p0/ and source/,
# re-run rc_check.py inside the package (--package), write manifest.json, FILELIST.txt (path TAB bytes, without the two list files)
# and SHA256SUMS.txt (every file except itself), then re-verify. Builds into staging-p0.partial, renames only when all passed.
# Frozen packages are only read (hashed per file before and after).
# Usage: python package_rc.py <kit dir> <游戏 root>
import sys, os, json, shutil, hashlib, glob, subprocess, platform
import numpy, PIL
sys.dont_write_bytecode = True
KIT, ROOT = sys.argv[1:3]
S = os.path.join(KIT, 'staging-p0'); T = S + '.partial'; W = os.path.join(KIT, 'work-p0')
ART = os.path.join(ROOT, 'Starship-Interior', 'artifacts')
FROZEN = {'GP007-P1 staging-p1': 'gameplay-art/ART-GP-007-interceptor-grey-v1/staging-p1', 'GP007-P1 staging-p1-notes': 'gameplay-art/ART-GP-007-interceptor-grey-v1/staging-p1-notes',
          'GP007-P2 staging-p2': 'gameplay-art/ART-GP-007-interceptor-visual-v1/staging-p2', 'GP008-P1 staging-p1': 'gameplay-art/ART-GP-008-combat-feedback-v1/staging-p1',
          'GP009-P1 staging-p1': 'gameplay-art/ART-GP-009-encounter-hud-v1/staging-p1', 'engineer staging-p1-r3': 'gameplay-art/ART-GP-006-NPC-engineer-v1/staging-p1-r3',
          'ART-UI-01 staging-b1': 'gameplay-art/ART-UI-01-interface-rebuild-v1/staging-b1', 'ART-UI-01 staging-b2': 'gameplay-art/ART-UI-01-interface-rebuild-v1/staging-b2',
          'ART-UI-01 staging-b3': 'gameplay-art/ART-UI-01-interface-rebuild-v1/staging-b3', 'ART-UI-02-P1 staging-p1': 'gameplay-art/ART-UI-02-repair-crew-v1/staging-p1',
          'freight-art-v132 staging': 'freight-art-v132/staging'}
RT = 'Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/'
READ = ['WayfarerEngineer.cpp', 'WayfarerColdChain.cpp', 'WayfarerGameplayEngineer.cpp', 'WayfarerSessionEngineer.cpp', 'WayfarerSession.cpp', 'WayfarerGameplay.cpp',
        'WayfarerView.cpp', 'WayfarerClientHUD.cpp', 'WayfarerInterface225.cpp', 'WayfarerInterface226.cpp', 'WayfarerDevice226.h', 'WayfarerInterfaceCopy226.inl', 'WayfarerCrew223.inl',
        'WayfarerEngineerPawn.cpp']
UI01 = 'Starship-Interior/artifacts/gameplay-art/ART-UI-01-interface-rebuild-v1/'
CONTRACT = 'Starship-Unreal-Lab/Docs/ArtContracts/ART-UI-02-repair-guidance-proposal.json'


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def frozen_state():
    out = {}
    for k, rel in FROZEN.items():
        d = os.path.join(ART, rel)
        lines = [l for l in open(os.path.join(d, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines() if l.strip()]
        bad = [l for l in lines if sha(os.path.join(d, l[66:])) != l[:64]]
        out[k] = {'SHA256SUMS': sha(os.path.join(d, 'SHA256SUMS.txt')), 'entries': len(lines), 'mismatches': len(bad)}
    return out


if os.path.exists(S):
    sys.exit('staging-p0 exists - delivered packages are frozen; refusing')
if os.path.exists(T):
    sys.exit('staging-p0.partial exists from an earlier failed run; inspect and remove it first')
before = frozen_state()
for sub in ('copy', 'flow', 'previews', 'source'):
    shutil.copytree(os.path.join(W, sub), os.path.join(T, sub))
os.makedirs(os.path.join(T, 'reports', 'logs'), exist_ok=True)
shutil.copy2(os.path.join(W, 'reports', 'sheets.json'), os.path.join(T, 'reports', 'sheets.json'))
shutil.copytree(os.path.join(W, 'reports', 'layout-720p'), os.path.join(T, 'reports', 'layout-720p'))
for f in ('README.md', 'reused-assets.json', 'state-ownership.csv', 'copy-proposal.csv', 'flow.svg', 'flow-preview.png'):
    shutil.copy2(os.path.join(W, f), os.path.join(T, f))
for p in glob.glob(os.path.join(KIT, 'source', '*')):                # authoritative editable sources
    if p.endswith(('.py', '.json')):
        shutil.copy2(p, os.path.join(T, 'source', os.path.basename(p)))
sheets = json.load(open(os.path.join(T, 'reports', 'sheets.json'), encoding='utf-8'))['sheets']
bgs = sorted({s['background'] for s in sheets if s.get('background')})
needles = [n for r in json.load(open(os.path.join(KIT, 'source', 'rc_copy.json'), encoding='utf-8'))['rows'] for n in r.get('codeSource', [])]
needles += [n for s in json.load(open(os.path.join(KIT, 'source', 'rc_flow.json'), encoding='utf-8'))['states'] for n in s.get('codeSource', [])]
SNAP = sorted(set(READ) | {n.split('#', 1)[0] for n in needles})


def manifest(check=None, files=None):
    return {
        'id': 'ART-UI-02-P0', 'author': 'Claude', 'date': '2026-10-29', 'contract': CONTRACT, 'request': 'MAIN227 + user 2026-10-29',
        'requestText': 'Repair and engineer collaboration guidance: split HUD / device screen / crew page duties from the real gameplay conditions, fewer repeated lines; '
                       'cover missing part, waiting for authorization, blocked, player takeover, save failure and repair success; state table, copy table, flow diagram and key-state CPU '
                       'design images first; no new gameplay, no project or save overwrite; non-blocking refinements only after the required content',
        'kind': 'presentation plan: state ownership table, copy proposal, flow diagram, reference presentation model, interface requests, CPU-composited key-state images',
        'builtOn': {'ART-UI-02-P1 staging-p1': 'frozen, read only; P0 keeps its rules R1-R10 and interfaces IF-15..IF-20'},
        'naming': 'retest is shown as 复测 (runtime and installed b2); the contract wording 复检 is not used',
        'candidateOnly': True, 'unrealVerified': False, 'gpuVerified': False, 'installed': False, 'cpuOnly': True, 'noEngineAssets': True,
        'status': 'plan for Codex; no Unreal / Unity / save / gameplay change; images are CPU-composited design images, not in-game acceptance',
        'sourceSnapshot': {RT + f: sha(os.path.join(ROOT, RT + f)) for f in SNAP},
        'references': {'contract': {CONTRACT: sha(os.path.join(ROOT, CONTRACT))},
                       'screenshots': {p: sha(os.path.join(ROOT, p)) for p in bgs},
                       'copyTables': {UI01 + p: sha(os.path.join(ROOT, UI01 + p)) for p in ('staging-b1/copy/copy-table-b1.json', 'staging-b2/copy/copy-table-b2.json')}},
        'frozenPackagesChecked': before,
        'tools': {'python': platform.python_version(), 'numpy': numpy.__version__, 'pillow': PIL.__version__, 'blender': None, 'unreal': None},
        'checks': check, 'files': files,
    }


json.dump(manifest(), open(os.path.join(T, 'manifest.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
ck = subprocess.run([sys.executable, os.path.join(T, 'source', 'rc_check.py'), T, ROOT, '--package'], capture_output=True, text=True, encoding='utf-8')
open(os.path.join(T, 'reports', 'logs', 'check-package.log'), 'w', encoding='utf-8').write(ck.stdout + ck.stderr)
if ck.returncode:
    print(ck.stdout[-3000:], ck.stderr[-2000:])
    sys.exit('package check failed (exit %d); %s left for inspection, not frozen' % (ck.returncode, T))
CK = json.load(open(os.path.join(T, 'reports', 'check.json'), encoding='utf-8'))
for d in glob.glob(os.path.join(T, '**', '__pycache__'), recursive=True):
    shutil.rmtree(d)
FILES = sorted(os.path.relpath(p, T).replace('\\', '/') for p in glob.glob(os.path.join(T, '**', '*'), recursive=True) if os.path.isfile(p))
FILES = [f for f in FILES if f not in ('manifest.json', 'FILELIST.txt', 'SHA256SUMS.txt')]
json.dump(manifest({'passed': '%d/%d' % (CK['passed'], CK['total']), 'criteria': {c['check']: c['ok'] for c in CK['checks']}},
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
print('PACKAGE_RC_P0', 'files', len(present), 'sums', len(lines), 'mismatches', len(bad), 'unlisted', sorted(present - listed)[:5],
      'SHA256SUMS', sha(os.path.join(S, 'SHA256SUMS.txt')), 'checks', '%d/%d' % (CK['passed'], CK['total']), 'frozen untouched', after == before, flush=True)
sys.exit(1 if bad or present != listed or after != before or any(v['mismatches'] for v in after.values()) else 0)
