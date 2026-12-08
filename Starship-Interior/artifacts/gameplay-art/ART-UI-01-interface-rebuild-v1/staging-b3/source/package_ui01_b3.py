# ART-UI-01 batch 3 (Claude): assemble staging-b3 (23 re-lettered sign FBX + data, previews, editable source) from work-b3/,
# re-run check_signs_b3.py inside the package, write manifest.json, FILELIST.txt (path TAB bytes, without the two list files)
# and SHA256SUMS.txt (every file except itself), then re-verify. Builds into staging-b3.partial, renames only when all passed.
# Frozen packages (gameplay-art staging folders, ART-UI-01 b1 / b2, freight-art-v132 staging) are only read, hashed before and after.
# Usage: python package_ui01_b3.py <kit dir> <游戏 root>
import sys, os, json, shutil, hashlib, glob, subprocess, platform, re
import numpy, PIL
sys.dont_write_bytecode = True
KIT, ROOT = sys.argv[1:3]
S = os.path.join(KIT, 'staging-b3'); T = S + '.partial'; W = os.path.join(KIT, 'work-b3'); SRC = os.path.join(KIT, 'source', 'signs')
ART = os.path.join(ROOT, 'Starship-Interior', 'artifacts'); V = os.path.join(ART, 'freight-art-v132'); GA = os.path.join(ART, 'gameplay-art')
FROZEN = {'GP007-P1 staging-p1': 'gameplay-art/ART-GP-007-interceptor-grey-v1/staging-p1', 'GP007-P1 staging-p1-notes': 'gameplay-art/ART-GP-007-interceptor-grey-v1/staging-p1-notes',
          'GP007-P2 staging-p2': 'gameplay-art/ART-GP-007-interceptor-visual-v1/staging-p2', 'GP008-P1 staging-p1': 'gameplay-art/ART-GP-008-combat-feedback-v1/staging-p1',
          'GP009-P1 staging-p1': 'gameplay-art/ART-GP-009-encounter-hud-v1/staging-p1', 'engineer staging-p1-r3': 'gameplay-art/ART-GP-006-NPC-engineer-v1/staging-p1-r3',
          'ART-UI-01 staging-b1': 'gameplay-art/ART-UI-01-interface-rebuild-v1/staging-b1', 'ART-UI-01 staging-b2': 'gameplay-art/ART-UI-01-interface-rebuild-v1/staging-b2',
          'freight-art-v132 staging': 'freight-art-v132/staging'}
DRY = os.path.join(V, 'work', 'precision-main161', 'signs')
B2 = os.path.join(GA, 'ART-UI-01-interface-rebuild-v1', 'staging-b2', 'copy', 'sign-copy-b2.json')
LAB = os.path.join(ROOT, 'Starship-Unreal-Lab')
INPUTS = {'scene-before.blend': os.path.join(V, 'work', 'scene-before.blend'), 'w2-visible.json': os.path.join(V, 'work', 'w2-visible.json'),
          'w3-visible.json': os.path.join(V, 'work', 'w3-visible.json'), 'pipe-hood.json': os.path.join(V, 'work', 'pipe-hood.json'),
          'extra-cams.json': os.path.join(V, 'work', 'extra-cams.json'), 'v132 dry signs.json': os.path.join(DRY, 'signs.json'),
          'v132 dry scene-after-F.blend': os.path.join(DRY, 'scene-after-F.blend'), 'v132 delivered signs.json': os.path.join(V, 'staging', 'signage', 'data', 'signs.json'),
          'v132 delivered checks.json': os.path.join(V, 'staging', 'signage', 'data', 'checks.json'), 'sign-copy-b2.json': B2,
          'HarmonyOS_Sans_SC_Bold.ttf': os.path.join(V, 'staging', 'fonts', 'HarmonyOS_Sans_SC', 'HarmonyOS_Sans_SC_Bold.ttf'),
          'HarmonyOS_Sans_SC_Medium.ttf': os.path.join(V, 'staging', 'fonts', 'HarmonyOS_Sans_SC', 'HarmonyOS_Sans_SC_Medium.ttf'),
          'HarmonyOS_Sans_SC_Regular.ttf': os.path.join(V, 'staging', 'fonts', 'HarmonyOS_Sans_SC', 'HarmonyOS_Sans_SC_Regular.ttf'),
          'SourceData/ship.json': os.path.join(LAB, 'SourceData', 'ship.json'), 'SourceData/runtime-bindings.json': os.path.join(LAB, 'SourceData', 'runtime-bindings.json'),
          'coordinate-calibration.json': os.path.join(LAB, 'Automation', 'Evidence', 'coordinate-calibration.json'),
          'WayfarerFreightArt.h': os.path.join(LAB, 'Plugins', 'WayfarerRuntime', 'Source', 'WayfarerRuntime', 'Private', 'WayfarerFreightArt.h')}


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
    sys.exit('staging-b3 exists - delivered packages are frozen; refusing')
if os.path.exists(T):
    sys.exit('staging-b3.partial exists from an earlier failed run; inspect and remove it first')
CK = json.load(open(os.path.join(W, 'check-b3.json'), encoding='utf-8'))
if not CK['pass']:
    sys.exit('work-b3/check-b3.json did not pass; not packaging')
CHG = CK['changedSigns']
before = frozen_state()
for d in ('fbx', 'data', 'previews/renders', 'source', 'reports/logs'):
    os.makedirs(os.path.join(T, d), exist_ok=True)
for n in CHG:
    shutil.copy2(os.path.join(W, 'signs', 'fbx', n + '.fbx'), os.path.join(T, 'fbx', n + '.fbx'))
J = json.load(open(os.path.join(W, 'signs', 'signs.json'), encoding='utf-8'))
J['delivery'] = {'package': 'ART-UI-01 staging-b3', 'delivered': CHG,
                 'untouchedFromV132': [s['name'] for s in J['signs'] + J['details'] if s['name'] not in CHG],
                 'note': 'Full build record. Only the delivered pieces have an FBX in this package; the others are identical to the v132 dry build '
                         '(data/compare-vs-dry.json, 0 mm) and stay as delivered in freight-art-v132.'}
json.dump(J, open(os.path.join(T, 'data', 'signs-b3.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for a, b in (('signs/checks.json', 'data/checks-scene.json'), ('signs/fbx-verify.json', 'data/fbx-verify.json'), ('compare-vs-dry.json', 'data/compare-vs-dry.json'),
             ('previews/render-diff.json', 'data/render-diff.json'), ('README.md', 'README.md'),
             ('previews/UI01B3-signs-geometry.png', 'previews/UI01B3-signs-geometry.png'), ('previews/UI01B3-renders-crops.png', 'previews/UI01B3-renders-crops.png'),
             ('signs/scene-after-F.blend', 'source/FreightSignage_b3.blend')):
    shutil.copy2(os.path.join(W, a), os.path.join(T, b))
for p in glob.glob(os.path.join(W, 'previews', 'renders', '*.png')):
    shutil.copy2(p, os.path.join(T, 'previews', 'renders', os.path.basename(p)))
for p in glob.glob(os.path.join(SRC, '*')):
    if p.endswith(('.py', '.ps1')):
        shutil.copy2(p, os.path.join(T, 'source', os.path.basename(p)))
for p in glob.glob(os.path.join(W, 'logs', '*.log')):
    shutil.copy2(p, os.path.join(T, 'reports', 'logs', os.path.basename(p)))

# rows for WayfarerFreightArt.h (Name, hidden label actor, pivot = Position, local bounds Min / Max, UE cm)
cur = open(INPUTS['WayfarerFreightArt.h'], encoding='utf-8').read()
installed = set(re.findall(r'TEXT\("(SIGN_\w+)"\)', cur))
fmt = lambda v: 'FVector(%s)' % ','.join(('%.3f' % x).rstrip('0').rstrip('.') if abs(x - round(x)) > 1e-9 else '%.1f' % x for x in v)
rows, txt = [], ['// ART-UI-01 batch 3 (Claude): WayfarerFreightArt::Signs() rows for the re-lettered signs. Position = pivot, Min / Max = local',
                 '// bounds (UE cm) of the new FBX. Installed rows: replace in place (only the three Access rows change). Wave-3 rows: add when installed.']
for n in CHG:
    s = next(x for x in J['signs'] if x['name'] == n)
    line = ' {TEXT("%s"),TEXT("%s"),%s,%s,%s},' % (n, s['hideActors'][0], fmt(s['pivot_ue_cm']), fmt(s['boundsMinLocal_ue_cm']), fmt(s['boundsMaxLocal_ue_cm']))
    old = re.search(r' \{TEXT\("%s"\).*?\},' % n, cur)
    st = 'not installed (wave 3)' if n not in installed else ('unchanged' if old and old.group(0) == line else 'changed')
    rows.append({'name': n, 'status': st, 'row': line, 'current': old.group(0) if old else None})
    txt.append(line + '   // ' + st)
json.dump({'source': 'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerFreightArt.h', 'rows': rows}, open(os.path.join(T, 'data', 'freightart-rows.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
open(os.path.join(T, 'data', 'WayfarerFreightArt-rows-b3.txt'), 'w', encoding='utf-8', newline='\n').write('\n'.join(txt) + '\n')

blender = re.search(r'Blender (\d+\.\d+\.\d+)', open(os.path.join(W, 'logs', 'build.log'), encoding='utf-8', errors='replace').read())


def manifest(check=None, files=None):
    return {
        'id': 'ART-UI-01-B3', 'author': 'Claude', 'date': '2026-10-29',
        'request': 'User 2026-10-29 "接着做标牌": re-make the 23 static signs whose text is baked into the v132 sign meshes, with the batch-2 wording',
        'kind': 'sign FBX candidates (re-lettered), build record, checks, CPU geometry board and CPU Cycles renders',
        'candidateOnly': True, 'unrealVerified': False, 'gpuVerified': False, 'installed': False, 'cpuOnly': True,
        'status': 'candidate for Codex; no Unreal / Unity / save / gameplay change; boards and renders are CPU images, not in-game acceptance',
        'delivered': CHG, 'untouchedFromV132': J['delivery']['untouchedFromV132'],
        'materials': 'no new materials: the v132 slots (MI_Sign_*) and recipes are reused unchanged',
        'conventions': 'same as v132 (Tools/convert_meshes.py): world orientation baked, pivot = label source origin, rotation 0, scale 1, NoCollision, no shadow, no Nanite',
        'inputs': {k: {'path': os.path.relpath(p, ROOT).replace('\\', '/'), 'sha256': sha(p)} for k, p in INPUTS.items()},
        'frozenPackagesChecked': before,
        'tools': {'python': platform.python_version(), 'numpy': numpy.__version__, 'pillow': PIL.__version__, 'blender': blender.group(1) if blender else None,
                  'cycles': 'CPU, 128 samples, OIDN', 'unreal': None},
        'checks': check, 'files': files,
    }


json.dump(manifest(), open(os.path.join(T, 'manifest.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
ck = subprocess.run([sys.executable, os.path.join(T, 'source', 'check_signs_b3.py'), os.path.join(T, 'data', 'signs-b3.json'), os.path.join(T, 'fbx'), os.path.join(DRY, 'fbx'),
                     os.path.join(T, 'data', 'checks-scene.json'), os.path.join(T, 'data', 'fbx-verify.json'), os.path.join(DRY, 'signs.json'), INPUTS['v132 delivered checks.json'],
                     B2, os.path.join(T, 'data', 'compare-vs-dry.json'), os.path.join(T, 'reports', 'check-b3.json')], capture_output=True, text=True, encoding='utf-8')
open(os.path.join(T, 'reports', 'logs', 'check-package.log'), 'w', encoding='utf-8').write(ck.stdout + ck.stderr)
if ck.returncode:
    print(ck.stdout[-3000:], ck.stderr[-2000:])
    sys.exit('package check failed (exit %d); %s left for inspection, not frozen' % (ck.returncode, T))
PK = json.load(open(os.path.join(T, 'reports', 'check-b3.json'), encoding='utf-8'))
for d in glob.glob(os.path.join(T, '**', '__pycache__'), recursive=True):
    shutil.rmtree(d)
FILES = sorted(os.path.relpath(p, T).replace('\\', '/') for p in glob.glob(os.path.join(T, '**', '*'), recursive=True) if os.path.isfile(p))
FILES = [f for f in FILES if f not in ('manifest.json', 'FILELIST.txt', 'SHA256SUMS.txt')]
json.dump(manifest({'passed': '%d/%d' % (PK['passed'], PK['total']), 'criteria': {c['check']: c['ok'] for c in PK['checks']}},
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
print('PACKAGE_UI01_B3', 'files', len(present), 'sums', len(lines), 'mismatches', len(bad), 'unlisted', sorted(present - listed)[:5],
      'SHA256SUMS', sha(os.path.join(S, 'SHA256SUMS.txt')), 'checks', '%d/%d' % (PK['passed'], PK['total']), 'frozen untouched', after == before, flush=True)
sys.exit(1 if bad or present != listed or after != before or any(v['mismatches'] for v in after.values()) else 0)
