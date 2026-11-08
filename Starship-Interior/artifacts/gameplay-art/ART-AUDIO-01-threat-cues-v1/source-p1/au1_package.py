# ART-AUDIO-01 (Claude, MAIN403 follow-up): freeze the event fixtures into fixtures-p1 (fresh directory only). Nothing is played.
# Asserts the ArtRequests assignment, re-runs au1_check.py into <regen dir> and requires an identical report, then writes README.md,
# events-fixtures.json, fixtures-report.json, source/, manifest.json, FILELIST.txt, SHA256SUMS.txt. The WAVs stay in candidate-p0.
# Usage: python au1_package.py <source dir> <work dir> <out dir> <游戏 root> <regen dir>
import sys, os, json, hashlib, shutil, subprocess
SRC, WORK, OUT, G, REGEN = sys.argv[1:6]
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
AR = os.path.join(G, 'Starship-Unreal-Lab', 'Docs', 'ArtRequests.md')
LINES = open(AR, encoding='utf-8').read().splitlines(); i0 = next(i for i, l in enumerate(LINES) if l.startswith('## MAIN')); top = LINES[i0]
sect = '\n'.join(LINES[i0:next((i for i in range(i0 + 1, len(LINES)) if LINES[i].startswith('## ')), len(LINES))])
assert top.startswith('## MAIN403 ') or (top.startswith('## MAIN404 ') and '仍按 MAIN403 契约' in sect), top
assert not os.path.exists(OUT), 'refusing to overwrite ' + OUT
REP = json.load(open(os.path.join(WORK, 'fixtures-report.json'), encoding='utf-8')); assert REP['allPass'], 'fixtures failed'
assert not os.path.exists(REGEN) or not os.listdir(REGEN), 'regen dir must be empty'
r = subprocess.run([sys.executable, '-X', 'utf8', os.path.join(SRC, 'au1_check.py'), SRC, REGEN, G], capture_output=True, text=True, encoding='utf-8'); assert r.returncode == 0, r.stdout + r.stderr
same = sha(os.path.join(REGEN, 'fixtures-report.json')) == sha(os.path.join(WORK, 'fixtures-report.json')); assert same, 'report not reproducible'
os.makedirs(OUT); copied = []
def cp(src, rel):
    dst = os.path.join(OUT, rel.replace('/', os.sep)); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copyfile(src, dst); copied.append(rel)
cp(os.path.join(SRC, 'au1_fixtures.json'), 'events-fixtures.json'); cp(os.path.join(WORK, 'fixtures-report.json'), 'fixtures-report.json')
for f in ('au1_fixtures.json', 'au1_check.py', 'au1_package.py', 'au1_README.md'): cp(os.path.join(SRC, f), 'source/' + f)
rows = ['| 场景 | 步骤（时间 s → 预期提示音） | 结果 |', '|---|---|---|']
for c in REP['cases']:
    steps = '；'.join('%g → %s%s' % (s['t'], s['start'] or '无', '（打断 %s）' % s['interrupt'] if s.get('interrupt') else '') for s in c['steps'] if s['op'] == 'consume')
    rows.append('| %s %s | %s | %s |' % (c['id'], c['title'], steps, '通过' if c['ok'] else '失败'))
readme = open(os.path.join(SRC, 'au1_README.md'), encoding='utf-8').read()
for k, v in (('{{TABLE}}', '\n'.join(rows)), ('{{RESULT}}', '6／6 场景通过，重跑报告逐字节一致' if REP['allPass'] and same else '未通过')):
    assert k in readme, k; readme = readme.replace(k, v)
open(os.path.join(OUT, 'README.md'), 'w', encoding='utf-8', newline='\n').write(readme); copied.append('README.md')
FX = json.load(open(os.path.join(SRC, 'au1_fixtures.json'), encoding='utf-8'))
ROLE = {'events-fixtures.json': 'event fixtures with expected cue ids, mapping, voice and reload rules', 'fixtures-report.json': 'validator report (ValidEvent + FCursor port + cue choice)',
        'README.md': 'conclusion, mapping, six cases', 'source/': 'editable fixtures and validator'}
def role(rel): return next((v for k, v in ROLE.items() if rel == k or rel.startswith(k)), 'package')
files = [{'path': x, 'sha256': sha(os.path.join(OUT, x)), 'bytes': os.path.getsize(os.path.join(OUT, x)), 'role': role(x)} for x in sorted(copied)]
MAN = {'id': 'ART-AUDIO-01-threat-cues-v1', 'candidate': 'fixtures-p1', 'task': 'MAIN403 follow-up backup (event integration fixtures)', 'author': 'Claude', 'artRequestsTop': top,
       'contract': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-COMBAT-09-runtime-main403.json',
       'cues': {k: {'path': FX['cueSource'] + '/' + v['file'], 'sha256': v['sha256'], 'seconds': v['seconds'], 'priority': v['priority']} for k, v in REP['cues'].items()},
       'flags': {'installed': False, 'installedSource': None, 'played': False, 'listening': 'pending', 'newWav': False, 'newSaveField': False},
       'cases': {c['id']: c['ok'] for c in REP['cases']}, 'reportReproducible': same, 'files': files}
json.dump(MAN, open(os.path.join(OUT, 'manifest.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
allf = sorted(copied + ['manifest.json'])
open(os.path.join(OUT, 'FILELIST.txt'), 'w', encoding='utf-8', newline='\n').write('\n'.join(sorted(allf + ['FILELIST.txt', 'SHA256SUMS.txt'])) + '\n')
open(os.path.join(OUT, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(OUT, x)), x) for x in allf + ['FILELIST.txt']))
print('AU1_PACKAGE', OUT, 'files', len(allf) + 2, 'reproducible', same, 'top', top[:40], 'sums', sha(os.path.join(OUT, 'SHA256SUMS.txt'))[:8])
