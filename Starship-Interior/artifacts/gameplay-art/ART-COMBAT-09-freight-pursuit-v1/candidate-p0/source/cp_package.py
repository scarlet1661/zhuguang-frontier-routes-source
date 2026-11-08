# ART-COMBAT-09 (Claude, MAIN403): freeze work/ into candidate-p0 (fresh directory only).
# Asserts the ArtRequests top section is still MAIN403, every check passed and the 12 stills have the tier sizes; copies the sample,
# data, glyphs, stills and editable source; writes README.md (from cp_README.md), manifest.json, FILELIST.txt, SHA256SUMS.txt.
# Usage: python cp_package.py <source dir> <work dir> <out dir> <游戏 root>
import sys, os, json, hashlib, shutil, re
from PIL import Image
SRC, WORK, OUT, G = sys.argv[1:5]
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def jl(p): return json.load(open(p, encoding='utf-8'))
AR = os.path.join(G, 'Starship-Unreal-Lab', 'Docs', 'ArtRequests.md')
top = next(l for l in open(AR, encoding='utf-8').read().splitlines() if l.startswith('## MAIN'))
assert top.startswith('## MAIN403 '), top
assert not os.path.exists(OUT), 'refusing to overwrite ' + OUT
CHK = jl(os.path.join(WORK, 'data', 'checks.json')); assert CHK['passed'] and CHK['failed'] == 0, CHK['failed']
assert len(CHK['shots']) == 12, CHK['shots']
for s in CHK['shots']:
    size = Image.open(os.path.join(WORK, s)).size; assert size == ((1920, 1080) if s.startswith('shots/1080/') else (1280, 720)), (s, size)
FIX, SPEC = jl(os.path.join(WORK, 'data', 'snapshot-fixtures.json')), jl(os.path.join(SRC, 'cp_spec.json'))
html = open(os.path.join(WORK, 'pursuit.html'), encoding='utf-8').read()
font = re.search(r"src:url\('([^']+)HarmonyOS_Sans_SC_Regular\.ttf'\)", html).group(1)
assert not font.startswith('file:') and os.path.exists(os.path.normpath(os.path.join(OUT, font.replace('/', os.sep), 'HarmonyOS_Sans_SC_Regular.ttf'))), font
os.makedirs(OUT)
copied = []
def cp(src, rel):
    dst = os.path.join(OUT, rel.replace('/', os.sep)); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copyfile(src, dst); copied.append(rel)
cp(os.path.join(WORK, 'pursuit.html'), 'pursuit.html')
for sub in ('data', 'glyphs'):
    for f in sorted(os.listdir(os.path.join(WORK, sub))): cp(os.path.join(WORK, sub, f), sub + '/' + f)
for s in CHK['shots']: cp(os.path.join(WORK, s), s)
for f in ('cp_spec.json', 'cp_fixtures.json', 'cp.template.html', 'cp_build.py', 'cp_run.js', 'cp_package.py', 'cp_README.md'): cp(os.path.join(SRC, f), 'source/' + f)
scen = sum(1 for c in CHK['checks'] if c['name'].startswith('input '))
readme = open(os.path.join(SRC, 'cp_README.md'), encoding='utf-8').read()
for k, v in (('{{CHECKS_TOTAL}}', str(CHK['total'])), ('{{STATES}}', str(len(FIX['states']))), ('{{SCENARIOS}}', str(scen))):
    assert k in readme, k; readme = readme.replace(k, v)
open(os.path.join(OUT, 'README.md'), 'w', encoding='utf-8', newline='\n').write(readme); copied.append('README.md')
ROLE = [('pursuit.html', 'interactive candidate (HTML/SVG), reads the embedded read-only snapshot fixture'), ('README.md', 'conclusion, states, deltas, honesty notes, self-check'),
        ('data/snapshot-fixtures.json', 'synthetic planned snapshot (input)'), ('data/bindings.json', 'new pursuit field / command deltas, planned, installed=false'),
        ('data/layout.json', 'layout rules + new element spec'), ('data/copy.json', 'copy table (3 new strings)'), ('data/reuse.json', 'reused assets by path + SHA, contract snapshot status, cited sources'),
        ('data/geometry.json', 'measured DOM geometry, every state x view x tier'), ('data/checks.json', 'state / input / guard / replay assertions'),
        ('glyphs/', 'new trend glyphs (SVG + 36 px PNG)'), ('shots/', 'representative stills (closing / unseen / patrol x cockpit / chase x 720 / 1080), neutral CPU plates'), ('source/', 'editable source')]
def role(rel): return next((r for p, r in ROLE if rel == p or (p.endswith('/') and rel.startswith(p))), 'package')
files = [{'path': rel, 'sha256': sha(os.path.join(OUT, rel)), 'bytes': os.path.getsize(os.path.join(OUT, rel)), 'role': role(rel)} for rel in sorted(copied)]
CONTRACT = os.path.join(G, SPEC['contract'].replace('/', os.sep))
MAN = {'id': 'ART-COMBAT-09-freight-pursuit-v1', 'candidate': 'candidate-p0', 'task': 'MAIN403', 'author': 'Claude', 'recommended': True,
       'contract': {'path': SPEC['contract'], 'sha256': sha(CONTRACT)}, 'artRequestsTop': top,
       'flags': {'installed': False, 'installedSource': None, 'unrealWritten': False, 'gpuUsed': False, 'runtimeData': False, 'clientCapture': False},
       'fixture': 'synthetic (no campaign adapter installed); 9 states, cockpit / chase / walking / terminal views',
       'stills': CHK['shots'], 'checks': {'total': CHK['total'], 'failed': CHK['failed'], 'inputScenarios': scen},
       'newAssets': ['T_CB09_Trend_Closing', 'T_CB09_Trend_Steady', 'T_CB09_Trend_Opening'], 'newCopy': ['遭到追击', '位置不明', '持平'],
       'fonts': {'relativeFromPackage': font, 'note': 'HarmonyOS Sans SC, same files as installed /Game/Wayfarer/Runtime/FreightArt132'},
       'files': files}
json.dump(MAN, open(os.path.join(OUT, 'manifest.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
allf = sorted(copied + ['manifest.json'])
open(os.path.join(OUT, 'FILELIST.txt'), 'w', encoding='utf-8', newline='\n').write('\n'.join(sorted(allf + ['FILELIST.txt', 'SHA256SUMS.txt'])) + '\n')
open(os.path.join(OUT, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(OUT, r)), r) for r in allf + ['FILELIST.txt']))
print('CP_PACKAGE', OUT, 'files', len(allf) + 2, 'checks', CHK['total'], 'scenarios', scen, 'top', top[:40], 'sums', sha(os.path.join(OUT, 'SHA256SUMS.txt'))[:8])
