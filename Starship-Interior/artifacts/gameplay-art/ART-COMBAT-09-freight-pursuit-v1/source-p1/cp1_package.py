# ART-COMBAT-09 p1 (Claude, MAIN403 follow-up): freeze work-p1/ into candidate-p1 (fresh directory only).
# Asserts the ArtRequests top section is still MAIN403, every check passed and the 6 stills have the tier sizes; copies the sample,
# data, stills and editable source (no glyph or original copies - those are referenced by path + SHA); writes README.md, manifest.json,
# FILELIST.txt, SHA256SUMS.txt.
# Usage: python cp1_package.py <source dir> <work dir> <out dir> <游戏 root>
import sys, os, json, hashlib, shutil, re
from PIL import Image
SRC, WORK, OUT, G = sys.argv[1:5]
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def jl(p): return json.load(open(p, encoding='utf-8'))
AR = os.path.join(G, 'Starship-Unreal-Lab', 'Docs', 'ArtRequests.md')
LINES = open(AR, encoding='utf-8').read().splitlines(); i0 = next(i for i, l in enumerate(LINES) if l.startswith('## MAIN')); top = LINES[i0]
sect = '\n'.join(LINES[i0:next((i for i in range(i0 + 1, len(LINES)) if LINES[i].startswith('## ')), len(LINES))])
# the assignment is the MAIN403 contract; a newer top section must still say so (MAIN404: 主要任务和备用仍按 MAIN403 契约)
assert top.startswith('## MAIN403 ') or (top.startswith('## MAIN404 ') and '仍按 MAIN403 契约' in sect and 'candidate-p1' in sect), top
assert not os.path.exists(OUT), 'refusing to overwrite ' + OUT
CHK = jl(os.path.join(WORK, 'data', 'checks.json')); assert CHK['passed'] and CHK['failed'] == 0, CHK['failed']
assert len(CHK['shots']) == 6, CHK['shots']
for s in CHK['shots']:
    size = Image.open(os.path.join(WORK, s['path'])).size; assert size == ((1920, 1080) if '/1080/' in s['path'] else (1280, 720)), (s, size)
FIX, SPEC = jl(os.path.join(WORK, 'data', 'snapshot-fixtures.json')), jl(os.path.join(SRC, 'cp1_spec.json'))
html = open(os.path.join(WORK, 'pursuit-p1.html'), encoding='utf-8').read()
font = re.search(r"src:url\('([^']+)HarmonyOS_Sans_SC_Regular\.ttf'\)", html).group(1)
assert not font.startswith('file:') and os.path.exists(os.path.normpath(os.path.join(OUT, font.replace('/', os.sep), 'HarmonyOS_Sans_SC_Regular.ttf'))), font
REU = jl(os.path.join(WORK, 'data', 'reuse.json'))
for v in REU['bases'].values():
    for b in v.values(): assert os.path.exists(os.path.normpath(os.path.join(OUT, b['rel'].replace('/', os.sep)))) and sha(os.path.normpath(os.path.join(OUT, b['rel'].replace('/', os.sep)))) == b['sha256'], b
os.makedirs(OUT); copied = []
def cp(src, rel):
    dst = os.path.join(OUT, rel.replace('/', os.sep)); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copyfile(src, dst); copied.append(rel)
cp(os.path.join(WORK, 'pursuit-p1.html'), 'pursuit-p1.html')
for f in sorted(os.listdir(os.path.join(WORK, 'data'))): cp(os.path.join(WORK, 'data', f), 'data/' + f)
for s in CHK['shots']: cp(os.path.join(WORK, s['path']), s['path'])
for f in ('cp1_spec.json', 'cp1_fixtures.json', 'cp1.template.html', 'cp1_build.py', 'cp1_run.js', 'cp1_package.py', 'cp1_README.md'): cp(os.path.join(SRC, f), 'source/' + f)
scen = sum(1 for c in CHK['checks'] if c['name'].startswith('input '))
readme = open(os.path.join(SRC, 'cp1_README.md'), encoding='utf-8').read()
for k, v in (('{{CHECKS_TOTAL}}', str(CHK['total'])), ('{{STATES}}', str(len(FIX['states']))), ('{{SCENARIOS}}', str(scen))):
    assert k in readme, k; readme = readme.replace(k, v)
open(os.path.join(OUT, 'README.md'), 'w', encoding='utf-8', newline='\n').write(readme); copied.append('README.md')
ROLE = [('pursuit-p1.html', 'interactive delta sample (HTML/SVG): states x cockpit / exterior x 720 / 1080, supplied guards'), ('README.md', 'conclusion, five work-tree changes, mapping, checks'),
        ('data/snapshot-fixtures.json', 'synthetic snapshot (installed Presentation fields + planned wrapper)'), ('data/field-map.json', 'actual vs planned field map, corrected C / X, holds, limits'),
        ('data/delta.json', 'delta vs installed MAIN403 and vs the engineering work tree'), ('data/layout.json', 'measured installed layout, status box, masks'),
        ('data/copy.json', 'copy table (no new strings)'), ('data/reuse.json', 'reused files by path + SHA, originals, contract snapshot, work tree, cited lines'),
        ('data/geometry.json', 'measured DOM geometry, every state x view x tier'), ('data/checks.json', 'state / input / guard / replay assertions'),
        ('shots/', 'representative mockups (closing / unseen on the candidate-p0 neutral plate, patrol over the read-only MAIN403 original)'), ('source/', 'editable source')]
def role(rel): return next((r for p, r in ROLE if rel == p or (p.endswith('/') and rel.startswith(p))), 'package')
files = [{'path': rel, 'sha256': sha(os.path.join(OUT, rel)), 'bytes': os.path.getsize(os.path.join(OUT, rel)), 'role': role(rel)} for rel in sorted(copied)]
CON = os.path.join(G, SPEC['contract'].replace('/', os.sep))
MAN = {'id': 'ART-COMBAT-09-freight-pursuit-v1', 'candidate': 'candidate-p1', 'task': 'MAIN403 follow-up (runtime handover)', 'author': 'Claude', 'recommended': True,
       'contract': {'path': SPEC['contract'], 'sha256': sha(CON)}, 'artRequestsTop': top, 'basePackage': {'path': SPEC['basePackage'], 'sha256sums': sha(os.path.join(G, SPEC['basePackage'].replace('/', os.sep), 'SHA256SUMS.txt'))},
       'flags': {'installed': False, 'installedSource': None, 'unrealWritten': False, 'gpuUsed': False, 'runtimeData': False, 'clientCapture': False},
       'stills': [dict(s, mockup=True) for s in CHK['shots']], 'checks': {'total': CHK['total'], 'failed': CHK['failed'], 'inputScenarios': scen},
       'commandsCorrected': {'C': 'travel: navigation takeover / save retry / route resume after a confirmed outcome - never manual', 'X': 'stop: manual takeover, keeps position and velocity'},
       'newAssets': [], 'newCopy': [], 'reusedNotCopied': ['candidate-p0 glyphs/T_CB09_Trend_*', 'MAIN403 originals (Automation/Evidence/Pursuit403/terminal/shipping)'],
       'engineeringWorkTree': REU['engineeringWorkTree'], 'files': files}
json.dump(MAN, open(os.path.join(OUT, 'manifest.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
allf = sorted(copied + ['manifest.json'])
open(os.path.join(OUT, 'FILELIST.txt'), 'w', encoding='utf-8', newline='\n').write('\n'.join(sorted(allf + ['FILELIST.txt', 'SHA256SUMS.txt'])) + '\n')
open(os.path.join(OUT, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(OUT, r)), r) for r in allf + ['FILELIST.txt']))
print('CP1_PACKAGE', OUT, 'files', len(allf) + 2, 'checks', CHK['total'], 'scenarios', scen, 'top', top[:40], 'sums', sha(os.path.join(OUT, 'SHA256SUMS.txt'))[:8])
