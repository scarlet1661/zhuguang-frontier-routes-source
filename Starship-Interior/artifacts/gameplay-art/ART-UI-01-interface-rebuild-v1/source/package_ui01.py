# ART-UI-01 batch 1 (Claude): assemble staging-b1 from work/ and source/, re-run ui_check.py inside the package (--package),
# write manifest.json, FILELIST.txt (path TAB bytes, without the two list files) and SHA256SUMS.txt (every file except itself),
# then re-verify every file. Builds into staging-b1.partial and renames only when everything passed.
# Frozen packages are only read (hashed per file before and after).
# Usage: python package_ui01.py <kit dir> <游戏 root>
import sys, os, json, shutil, hashlib, glob, subprocess, platform
import numpy, PIL
KIT, ROOT = sys.argv[1:3]
S = os.path.join(KIT, 'staging-b1'); T = S + '.partial'; W = os.path.join(KIT, 'work')
GA = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'gameplay-art')
FROZEN = {'GP007-P1 staging-p1': 'ART-GP-007-interceptor-grey-v1/staging-p1', 'GP007-P1 staging-p1-notes': 'ART-GP-007-interceptor-grey-v1/staging-p1-notes',
          'GP007-P2 staging-p2': 'ART-GP-007-interceptor-visual-v1/staging-p2', 'GP008-P1 staging-p1': 'ART-GP-008-combat-feedback-v1/staging-p1',
          'GP009-P1 staging-p1': 'ART-GP-009-encounter-hud-v1/staging-p1', 'engineer staging-p1-r3': 'ART-GP-006-NPC-engineer-v1/staging-p1-r3'}
RUNTIME = 'Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/'
READ = ['WayfarerClientHUD.cpp', 'WayfarerView.cpp', 'WayfarerCabinPresentation.cpp', 'WayfarerGameplayStellar.cpp', 'WayfarerFlight.cpp',
        'WayfarerNavigationGuide.cpp', 'WayfarerApproachFeedback.cpp', 'WayfarerRoutePreview.cpp', 'WayfarerViewTrade.cpp', 'WayfarerGameplay.cpp']


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def frozen_state():
    out = {}
    for k, rel in FROZEN.items():
        d = os.path.join(GA, rel)
        lines = [l for l in open(os.path.join(d, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines() if l.strip()]
        bad = [l for l in lines if sha(os.path.join(d, l[66:])) != l[:64]]
        out[k] = {'SHA256SUMS': sha(os.path.join(d, 'SHA256SUMS.txt')), 'entries': len(lines), 'mismatches': len(bad)}
    return out


if os.path.exists(S):
    sys.exit('staging-b1 exists - delivered packages are frozen; refusing')
if os.path.exists(T):
    sys.exit('staging-b1.partial exists from an earlier failed run; inspect and remove it first')
before = frozen_state()
for sub in ('copy', 'data', 'inventory', 'source', 'textures', 'previews'):
    shutil.copytree(os.path.join(W, sub), os.path.join(T, sub))
os.makedirs(os.path.join(T, 'reports', 'logs'), exist_ok=True)
for f in ('string-inventory.json', 'string-inventory.csv', 'legibility.json', 'sheets.json'):
    shutil.copy2(os.path.join(W, 'reports', f), os.path.join(T, 'reports', f))
for p in glob.glob(os.path.join(W, 'logs', '*.log')):
    shutil.copy2(p, os.path.join(T, 'reports', 'logs', os.path.basename(p)))
for f in ('README.md', 'layout.json', 'reused-assets.json'):
    shutil.copy2(os.path.join(W, f), os.path.join(T, f))
for p in glob.glob(os.path.join(KIT, 'source', '*')):           # authoritative editable sources
    if p.endswith(('.py', '.json')):
        shutil.copy2(p, os.path.join(T, 'source', os.path.basename(p)))
L = json.load(open(os.path.join(T, 'layout.json'), encoding='utf-8'))
sheets = json.load(open(os.path.join(T, 'reports', 'sheets.json'), encoding='utf-8'))['sheets']
bgs = sorted({s['background'] for s in sheets if s.get('background')})


def manifest(check=None, files=None):
    return {
        'id': 'ART-UI-01-B1', 'author': 'Claude', 'date': '2026-10-29',
        'request': 'User request (2026-10-29): rebuild HUD, operation pages, cockpit screens and all player-visible copy; batch 1 = driving and navigation path',
        'kind': 'interface rebuild candidate: inventory, copy table, data mapping, vector layouts, runtime textures, CPU-composited samples',
        'candidateOnly': True, 'unrealVerified': False, 'gpuVerified': False, 'installed': False, 'cpuOnly': True, 'noEngineAssets': True,
        'status': 'candidate for Codex; no Unreal / Unity / save / gameplay change; previews are CPU-composited design images, not in-game acceptance',
        'scope': {'batch1': ['HUD situation / alert / strip / toast / prompt / keys', 'route page', 'pause and start menu', 'cockpit instrument0 / 1 / 2', 'inventory of all surfaces and strings'],
                  'batch2': ['orders / market / upgrades / crew / ledger pages', 'device screens and repair', 'cargo-bay and static signs', 'map / journal / report / startup error']},
        'sourceSnapshot': {RUNTIME + f: sha(os.path.join(ROOT, RUNTIME + f)) for f in READ},
        'references': {'screenshots': {p: sha(os.path.join(ROOT, p)) for p in bgs},
                       'cabinBindings': {'path': 'Starship-Unreal-Lab/Automation/Evidence/runtime-cabin-bindings-pre-groups-1255.json',
                                         'sha256': sha(os.path.join(ROOT, 'Starship-Unreal-Lab/Automation/Evidence/runtime-cabin-bindings-pre-groups-1255.json'))},
                       'cockpitContract': {'path': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-FUT-DETAIL-02-cockpit-equipment.json',
                                           'sha256': sha(os.path.join(ROOT, 'Starship-Unreal-Lab/Docs/ArtContracts/ART-FUT-DETAIL-02-cockpit-equipment.json'))}},
        'frozenPackagesChecked': before,
        'textures': {n: dict(b, sha256=sha(os.path.join(T, b['file']))) for n, b in L['textures'].items()},
        'tools': {'python': platform.python_version(), 'numpy': numpy.__version__, 'pillow': PIL.__version__, 'blender': None, 'unreal': None},
        'checks': check, 'files': files,
    }


json.dump(manifest(), open(os.path.join(T, 'manifest.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
ck = subprocess.run([sys.executable, os.path.join(T, 'source', 'ui_check.py'), T, ROOT, '--package'], capture_output=True, text=True, encoding='utf-8')
open(os.path.join(T, 'reports', 'logs', 'check-package.log'), 'w', encoding='utf-8').write(ck.stdout + ck.stderr)
if ck.returncode:
    print(ck.stdout[-3000:], ck.stderr[-2000:])
    sys.exit('package check failed (exit %d); %s left for inspection, not frozen' % (ck.returncode, T))
CK = json.load(open(os.path.join(T, 'reports', 'check.json'), encoding='utf-8'))
FILES = sorted(os.path.relpath(p, T).replace('\\', '/') for p in glob.glob(os.path.join(T, '**', '*'), recursive=True) if os.path.isfile(p))
FILES = [f for f in FILES if f not in ('manifest.json', 'FILELIST.txt', 'SHA256SUMS.txt') and '__pycache__' not in f]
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
for d in glob.glob(os.path.join(T, '**', '__pycache__'), recursive=True):
    shutil.rmtree(d)
os.rename(T, S)
lines = open(os.path.join(S, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines()
bad = [l for l in lines if sha(os.path.join(S, l[66:])) != l[:64]]
listed = set(l[66:] for l in lines) | {'SHA256SUMS.txt'}
present = set(os.path.relpath(p, S).replace('\\', '/') for p in glob.glob(os.path.join(S, '**', '*'), recursive=True) if os.path.isfile(p))
after = frozen_state()
print('PACKAGE_UI01', 'files', len(present), 'sums', len(lines), 'mismatches', len(bad), 'unlisted', sorted(present - listed)[:5],
      'SHA256SUMS', sha(os.path.join(S, 'SHA256SUMS.txt')), 'checks', '%d/%d' % (CK['passed'], CK['total']), 'frozen untouched', after == before, flush=True)
sys.exit(1 if bad or present != listed or after != before or any(v['mismatches'] for v in after.values()) else 0)
