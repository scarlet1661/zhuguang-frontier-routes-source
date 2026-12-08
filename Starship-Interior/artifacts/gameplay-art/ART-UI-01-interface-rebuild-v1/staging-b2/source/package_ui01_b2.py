# ART-UI-01 batch 2 (Claude): assemble staging-b2 from work-b2/ and source/, re-run ui_check_b2.py inside the package (--package),
# write manifest.json, FILELIST.txt (path TAB bytes, without the two list files) and SHA256SUMS.txt (every file except itself),
# then re-verify every file. Builds into staging-b2.partial and renames only when everything passed.
# Frozen packages (including staging-b1) are only read (hashed per file before and after).
# Usage: python package_ui01_b2.py <kit dir> <游戏 root>
import sys, os, json, shutil, hashlib, glob, subprocess, platform
import numpy, PIL
KIT, ROOT = sys.argv[1:3]
S = os.path.join(KIT, 'staging-b2'); T = S + '.partial'; W = os.path.join(KIT, 'work-b2')
GA = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'gameplay-art')
FROZEN = {'GP007-P1 staging-p1': 'ART-GP-007-interceptor-grey-v1/staging-p1', 'GP007-P1 staging-p1-notes': 'ART-GP-007-interceptor-grey-v1/staging-p1-notes',
          'GP007-P2 staging-p2': 'ART-GP-007-interceptor-visual-v1/staging-p2', 'GP008-P1 staging-p1': 'ART-GP-008-combat-feedback-v1/staging-p1',
          'GP009-P1 staging-p1': 'ART-GP-009-encounter-hud-v1/staging-p1', 'engineer staging-p1-r3': 'ART-GP-006-NPC-engineer-v1/staging-p1-r3',
          'ART-UI-01 staging-b1': 'ART-UI-01-interface-rebuild-v1/staging-b1'}
RUNTIME = 'Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/'
READ = ['WayfarerClientHUD.cpp', 'WayfarerView.cpp', 'WayfarerViewBusiness.cpp', 'WayfarerViewTrade.cpp', 'WayfarerViewSurface.cpp', 'WayfarerTradePanel.cpp',
        'WayfarerTransportChoices.cpp', 'WayfarerGameplay.cpp', 'WayfarerSession.cpp', 'WayfarerColdChain.cpp', 'WayfarerCatalog.cpp', 'WayfarerEconomy.cpp',
        'WayfarerEngineer.cpp', 'WayfarerCabinPresentation.cpp', 'WayfarerHangarSigns.cpp', 'WayfarerSurfaceArt.cpp', 'WayfarerCargoLabels.cpp',
        'WayfarerBugReports.cpp', 'WayfarerGameRuntime.cpp', 'WayfarerPlayer213.inl', 'WayfarerCrew223.inl', 'WayfarerPackageAudit.cpp',
        'WayfarerInterfaceCopy225.inl', 'WayfarerInterface225.cpp', 'WayfarerInstrument225.h']
SIGNAGE = 'Starship-Interior/artifacts/freight-art-v132/staging/signage/signage-copy.json'
BINDINGS = 'Starship-Unreal-Lab/Automation/Evidence/runtime-cabin-bindings-pre-groups-1255.json'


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
    sys.exit('staging-b2 exists - delivered packages are frozen; refusing')
if os.path.exists(T):
    sys.exit('staging-b2.partial exists from an earlier failed run; inspect and remove it first')
before = frozen_state()
for sub in ('copy', 'data', 'source', 'previews'):
    shutil.copytree(os.path.join(W, sub), os.path.join(T, sub))
os.makedirs(os.path.join(T, 'reports', 'logs'), exist_ok=True)
for f in ('string-inventory.json', 'string-inventory.csv', 'legibility-b2.json', 'sheets-b2.json'):
    shutil.copy2(os.path.join(W, 'reports', f), os.path.join(T, 'reports', f))
for f in ('README.md', 'layout-b2.json', 'reused-assets.json'):
    shutil.copy2(os.path.join(W, f), os.path.join(T, f))
for p in glob.glob(os.path.join(KIT, 'source', '*')):           # authoritative editable sources
    if p.endswith(('.py', '.json')):
        shutil.copy2(p, os.path.join(T, 'source', os.path.basename(p)))
sheets = json.load(open(os.path.join(T, 'reports', 'sheets-b2.json'), encoding='utf-8'))['sheets']
bgs = sorted({s['background'] for s in sheets if s.get('background')} | {'Starship-Unreal-Lab/Automation/Evidence/ShippingAcceptance/20261027-142454-49799b52/stellar-11-04.png'})


def manifest(check=None, files=None):
    return {
        'id': 'ART-UI-01-B2', 'author': 'Claude', 'date': '2026-10-29',
        'request': 'User request (2026-10-29): rebuild HUD, operation pages, cockpit screens and all player-visible copy; batch 2 = business, crew, devices and the rest',
        'kind': 'interface rebuild candidate: copy table, sign table, data mapping, vector layouts, CPU-composited samples',
        'candidateOnly': True, 'unrealVerified': False, 'gpuVerified': False, 'installed': False, 'cpuOnly': True, 'noEngineAssets': True,
        'status': 'candidate for Codex; no Unreal / Unity / save / gameplay change; previews are CPU-composited design images, not in-game acceptance',
        'scope': {'pages': ['orders', 'market', 'upgrades', 'crew', 'ledger'], 'devices': ['cargo', 'life', 'equipment', 'engineering', 'pump'],
                  'deviceStates': ['normal', 'checks', 'r0_fault', 'r1_choice', 'r1_bypass', 'r2_isolated', 'r2_spare', 'r3_retest', 'r4_done', 'fan', 'deferred'],
                  'signs': ['cargo-bay runtime', 'hangar', 'surface port', '80 static signs (v132)'], 'modals': ['journal', 'report', 'startup error', 'map (copy only)'],
                  'notIncluded': ['re-baked sign meshes for 23 static signs', 'map layout sample']},
        'batch1': {'package': 'ART-UI-01-interface-rebuild-v1/staging-b1', 'SHA256SUMS': before['ART-UI-01 staging-b1']['SHA256SUMS'],
                   'note': 'tokens, fonts, HUD rules and T_UI01_* textures reused unchanged'},
        'sourceSnapshot': {RUNTIME + f: sha(os.path.join(ROOT, RUNTIME + f)) for f in READ},
        'references': {'screenshots': {p: sha(os.path.join(ROOT, p)) for p in bgs},
                       'signageCopy': {'path': SIGNAGE, 'sha256': sha(os.path.join(ROOT, SIGNAGE))},
                       'cabinBindings': {'path': BINDINGS, 'sha256': sha(os.path.join(ROOT, BINDINGS))}},
        'demoData': 'page and device values are demo data except names from the runtime catalog and the ledger balance read from the screenshot; marked in README and captions, not printed on game screens',
        'frozenPackagesChecked': before,
        'textures': {},
        'tools': {'python': platform.python_version(), 'numpy': numpy.__version__, 'pillow': PIL.__version__, 'blender': None, 'unreal': None},
        'checks': check, 'files': files,
    }


json.dump(manifest(), open(os.path.join(T, 'manifest.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
ck = subprocess.run([sys.executable, os.path.join(T, 'source', 'ui_check_b2.py'), T, ROOT, '--package'], capture_output=True, text=True, encoding='utf-8')
open(os.path.join(T, 'reports', 'logs', 'check-package.log'), 'w', encoding='utf-8').write(ck.stdout + ck.stderr)
if ck.returncode:
    print(ck.stdout[-3000:], ck.stderr[-2000:])
    sys.exit('package check failed (exit %d); %s left for inspection, not frozen' % (ck.returncode, T))
CK = json.load(open(os.path.join(T, 'reports', 'check-b2.json'), encoding='utf-8'))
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
print('PACKAGE_UI01_B2', 'files', len(present), 'sums', len(lines), 'mismatches', len(bad), 'unlisted', sorted(present - listed)[:5],
      'SHA256SUMS', sha(os.path.join(S, 'SHA256SUMS.txt')), 'checks', '%d/%d' % (CK['passed'], CK['total']), 'frozen untouched', after == before, flush=True)
sys.exit(1 if bad or present != listed or after != before or any(v['mismatches'] for v in after.values()) else 0)
