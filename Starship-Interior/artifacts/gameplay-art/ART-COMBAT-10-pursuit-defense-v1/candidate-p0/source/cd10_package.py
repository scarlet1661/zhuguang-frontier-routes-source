# ART-COMBAT-10 (Claude, MAIN405): freeze work/ into candidate-p0 (fresh directory only).
# Asserts the ArtRequests top section still assigns this COMBAT10 work (MAIN405), that the build and browser checks passed and the
# 6 keyframes have the tier sizes; copies the sample, data, keyframes and editable source (no original or font copies - those are
# referenced by relative path + SHA); writes README.md, manifest.json, FILELIST.txt, SHA256SUMS.txt.
# Usage: python cd10_package.py <source dir> <work dir> <out dir> <游戏 root>
import sys, os, json, hashlib, shutil, re
from PIL import Image
SRC, WORK, OUT, G = sys.argv[1:5]
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def jl(p): return json.load(open(p, encoding='utf-8'))
AR = os.path.join(G, 'Starship-Unreal-Lab', 'Docs', 'ArtRequests.md')
LINES = open(AR, encoding='utf-8').read().splitlines(); i0 = next(i for i, l in enumerate(LINES) if l.startswith('## MAIN')); top = LINES[i0]
sect = '\n'.join(LINES[i0:next((i for i in range(i0 + 1, len(LINES)) if LINES[i].startswith('## ')), len(LINES))])
# MAIN405 assigned this work; MAIN406 closes it for now and keeps the current COMBAT10 deliverable (保留 COMBAT10 当前完成物)
assert (top.startswith('## MAIN405 ') and 'COMBAT10' in sect) or (top.startswith('## MAIN406 ') and '保留 COMBAT10 当前完成物' in sect), top
assert not os.path.exists(OUT), 'refusing to overwrite ' + OUT
BCHK = jl(os.path.join(WORK, 'data', 'build-checks.json')); assert BCHK['passed'], [c['name'] for c in BCHK['checks'] if not c['ok']]
CHK = jl(os.path.join(WORK, 'data', 'checks.json')); assert CHK['passed'] and CHK['failed'] == 0, CHK['failed']
assert len(CHK['shots']) == 6, CHK['shots']
for s in CHK['shots']:
    size = Image.open(os.path.join(WORK, s['path'])).size; assert size == ((1920, 1080) if '/1080/' in s['path'] else (1280, 720)), (s, size)
FIX, SPEC = jl(os.path.join(WORK, 'data', 'snapshot-fixtures.json')), jl(os.path.join(SRC, 'cd10_spec.json'))
SNAP, MISS, BIND = jl(os.path.join(WORK, 'data', 'source-snapshot.json')), jl(os.path.join(WORK, 'data', 'missing-images.json')), jl(os.path.join(WORK, 'data', 'bindings.json'))
html = open(os.path.join(WORK, 'defense.html'), encoding='utf-8').read()
font = re.search(r"src:url\('([^']+)HarmonyOS_Sans_SC_Regular\.ttf'\)", html).group(1)
assert not font.startswith('file:') and os.path.exists(os.path.normpath(os.path.join(OUT, font.replace('/', os.sep), 'HarmonyOS_Sans_SC_Regular.ttf'))), font
for v in SNAP['originals'].values():
    for b in v.values():
        p = os.path.normpath(os.path.join(OUT, b['rel'].replace('/', os.sep))); assert os.path.exists(p) and sha(p) == b['sha256'], b
os.makedirs(OUT); copied = []
def cp(src, rel):
    dst = os.path.join(OUT, rel.replace('/', os.sep)); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copyfile(src, dst); copied.append(rel)
cp(os.path.join(WORK, 'defense.html'), 'defense.html')
for f in sorted(os.listdir(os.path.join(WORK, 'data'))): cp(os.path.join(WORK, 'data', f), 'data/' + f)
for s in CHK['shots']: cp(os.path.join(WORK, s['path']), s['path'])
for f in ('cd10_spec.json', 'cd10_fixtures.json', 'cd10.template.html', 'cd10_build.py', 'cd10_run.js', 'cd10_package.py', 'cd10_README.md'): cp(os.path.join(SRC, f), 'source/' + f)
illustrated = sum(1 for s in FIX['states'] if not s.get('measured'))
readme = open(os.path.join(SRC, 'cd10_README.md'), encoding='utf-8').read()
for k, v in (('{{CHECKS_TOTAL}}', str(CHK['total'])), ('{{BUILD_CHECKS}}', str(len(BCHK['checks']))), ('{{STATES}}', str(len(FIX['states']))), ('{{SOURCES}}', str(len(SNAP['files']))),
             ('{{ILLUSTRATED}}', str(illustrated)), ('{{SHIPPING}}', '`%s…%s`' % (SNAP['installedIdentity']['shipping'][:8], SNAP['installedIdentity']['shipping'][-8:]))):
    assert k in readme, k; readme = readme.replace(k, v)
assert '{{' not in readme
open(os.path.join(OUT, 'README.md'), 'w', encoding='utf-8', newline='\n').write(readme); copied.append('README.md')
ROLE = [('defense.html', 'clickable slice: MAIN405 originals untouched with hotspots at their controls; other moments as minimal illustrations; 720 / 1080'),
        ('README.md', 'conclusion, I-01, bindings, event map, snapshot, missing images, checks'),
        ('data/snapshot-fixtures.json', 'state snapshots (T3 / R0 / T9 equal the Shipping receipts; others illustrative)'), ('data/bindings.json', 'command / field bindings with source lines, native run, I-01, MAIN404 decisions'),
        ('data/event-map.json', 'backup: Fired / Hits / Breaks -> existing GP010 / GP008 / GP007 resources by path + SHA, gaps left empty'), ('data/source-snapshot.json', 'source snapshot (listed separately): contract, originals, receipts, source files vs the MAIN405 install'),
        ('data/missing-images.json', 'missing images (listed separately)'), ('data/layout.json', 'box, delta, hotspots, measured values'), ('data/geometry.json', 'measured DOM geometry, every state x tier'),
        ('data/build-checks.json', 'build assertions'), ('data/checks.json', 'browser assertions'), ('shots/', 'unannotated illustration keyframes (no original exists for these moments)'), ('source/', 'editable source')]
def role(rel): return next((r for p, r in ROLE if rel == p or (p.endswith('/') and rel.startswith(p))), 'package')
files = [{'path': rel, 'sha256': sha(os.path.join(OUT, rel)), 'bytes': os.path.getsize(os.path.join(OUT, rel)), 'role': role(rel)} for rel in sorted(copied)]
MAN = {'id': 'ART-COMBAT-10-pursuit-defense-v1', 'candidate': 'candidate-p0', 'task': 'MAIN405 main stage + backup (event map); kept as the COMBAT10 close-out per MAIN406', 'author': 'Claude', 'recommended': True,
       'closeOut': {'by': 'MAIN406 user decision', 'unfinished': ['in-between moments are illustrations only (see missing-images.json)', 'I-01 not fixed (fix and lines listed)', 'GP008 muzzle / tracer / metal hit not installed; hit point and normal left empty', 'no long video, no audio']},
       'contract': {'path': SPEC['contract'], 'sha256': sha(os.path.join(G, SPEC['contract'].replace('/', os.sep)))}, 'contractReview': SNAP['contractReview'], 'artRequestsTop': top,
       'originals': {'index': SNAP['originalsIndex'], 'used': SNAP['originals'], 'copied': False, 'repainted': False},
       'nativeRun': BIND['nativeRun'], 'issues': [{'id': i['id'], 'severity': i['severity'], 'fix': i['fix']} for i in BIND['issues']], 'authorBlockers': [],
       'flags': {'unrealWritten': False, 'personalSaveAccessed': False, 'unityWritten': False, 'frozenPackagesWritten': False, 'gpuUsed': False, 'longVideo': False, 'newWeapon': False, 'newHudPanel': False, 'newAudio': False},
       'keyframes': [dict(s) for s in CHK['shots']], 'checks': {'build': len(BCHK['checks']), 'browser': CHK['total'], 'failed': 0},
       'states': {'total': len(FIX['states']), 'fromOriginals': [s['id'] for s in FIX['states'] if s.get('measured')], 'illustrated': illustrated},
       'newAssets': [], 'newCopy': [], 'backupStopped': 'no new event primitive gap besides the hit point and normal (left empty)', 'files': files}
json.dump(MAN, open(os.path.join(OUT, 'manifest.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
allf = sorted(copied + ['manifest.json'])
open(os.path.join(OUT, 'FILELIST.txt'), 'w', encoding='utf-8', newline='\n').write('\n'.join(sorted(allf + ['FILELIST.txt', 'SHA256SUMS.txt'])) + '\n')
open(os.path.join(OUT, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(OUT, r)), r) for r in allf + ['FILELIST.txt']))
print('CD10_PACKAGE', OUT, 'files', len(allf) + 2, 'build', len(BCHK['checks']), 'browser', CHK['total'], 'top', top[:40], 'sums', sha(os.path.join(OUT, 'SHA256SUMS.txt'))[:8])
