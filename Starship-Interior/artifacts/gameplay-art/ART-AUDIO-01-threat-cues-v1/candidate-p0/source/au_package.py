# ART-AUDIO-01 (Claude, MAIN403): freeze work/ into candidate-p0 (fresh directory only). Nothing is played.
# Asserts the ArtRequests top section is still MAIN403 and every technical check passed; regenerates the cues into <regen dir> with
# au_synth.py and requires byte-identical WAVs; writes README.md / listening-sheet.md from the templates, manifest.json, FILELIST.txt, SHA256SUMS.txt.
# Usage: python au_package.py <source dir> <work dir> <out dir> <游戏 root> <regen dir>
import sys, os, json, hashlib, shutil, subprocess
SRC, WORK, OUT, G, REGEN = sys.argv[1:6]
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
AR = os.path.join(G, 'Starship-Unreal-Lab', 'Docs', 'ArtRequests.md')
top = next(l for l in open(AR, encoding='utf-8').read().splitlines() if l.startswith('## MAIN'))
assert top.startswith('## MAIN403 '), top
assert not os.path.exists(OUT), 'refusing to overwrite ' + OUT
REP = json.load(open(os.path.join(WORK, 'report.json'), encoding='utf-8')); assert REP['allPass'], 'technical checks failed'
NAMES = ['threat_confirmed', 'incoming_attack', 'threat_cleared']
assert [c['file'] for c in REP['cues']] == [n + '.wav' for n in NAMES]
assert not os.path.exists(REGEN) or not os.listdir(REGEN), 'regen dir must be empty'
r = subprocess.run([sys.executable, '-X', 'utf8', os.path.join(SRC, 'au_synth.py'), SRC, REGEN], capture_output=True, text=True, encoding='utf-8'); assert r.returncode == 0, r.stderr
same = all(sha(os.path.join(REGEN, n + '.wav')) == sha(os.path.join(WORK, n + '.wav')) for n in NAMES)
assert same, 'regenerated WAVs differ from work/'
os.makedirs(OUT); copied = []
def cp(src, rel):
    dst = os.path.join(OUT, rel.replace('/', os.sep)); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copyfile(src, dst); copied.append(rel)
for n in NAMES: cp(os.path.join(WORK, n + '.wav'), n + '.wav')
for f in ('events.json', 'report.json'): cp(os.path.join(WORK, f), f)
for f in ('au_spec.json', 'au_synth.py', 'au_package.py', 'au_README.md', 'au_listening.md'): cp(os.path.join(SRC, f), 'source/' + f)
C = {c['file']: c for c in REP['cues']}
LABEL = {'threat_confirmed': '确认威胁（注意）', 'incoming_attack': '来袭（危险）', 'threat_cleared': '解除'}
rows = ['| 文件 | 含义 | 时长 | 采样峰值 | 真峰值 | RMS | 削波 | 首／尾样本 | 起音 | 频谱质心 | SHA256 前 8 位 |', '|---|---|---|---|---|---|---|---|---|---|---|']
for n in NAMES:
    c = C[n + '.wav']
    rows.append('| %s | %s | %.2f s | %.1f dBFS | %.1f dBTP | %.1f dBFS | %d | %d／%d | %d | %.0f Hz | %s |' % (c['file'], LABEL[n], c['seconds'], c['samplePeakDbfs'], c['truePeakDbtp'], c['rmsDbfs'],
                c['clippedSamples'], c['firstSample'], c['lastSample'], c['onsets'], c['spectralCentroidHz'], c['sha256'][:8]))
readme = open(os.path.join(SRC, 'au_README.md'), encoding='utf-8').read()
for k, v in (('{{TABLE}}', '\n'.join(rows)), ('{{REGEN}}', '三枚 WAV 逐字节一致')): assert k in readme, k; readme = readme.replace(k, v)
open(os.path.join(OUT, 'README.md'), 'w', encoding='utf-8', newline='\n').write(readme); copied.append('README.md')
sheet = open(os.path.join(SRC, 'au_listening.md'), encoding='utf-8').read()
for k, n in (('{{RMS_C}}', 'threat_confirmed'), ('{{RMS_I}}', 'incoming_attack'), ('{{RMS_R}}', 'threat_cleared')): assert k in sheet, k; sheet = sheet.replace(k, '%.1f' % C[n + '.wav']['rmsDbfs'])
open(os.path.join(OUT, 'listening-sheet.md'), 'w', encoding='utf-8', newline='\n').write(sheet); copied.append('listening-sheet.md')
SPEC = json.load(open(os.path.join(SRC, 'au_spec.json'), encoding='utf-8'))
ROLE = {'.wav': 'cue (original synthesis, 48 kHz / 16-bit / mono PCM)', 'events.json': 'planned event / playback contract', 'report.json': 'duration / peak / true peak / clipping / edge / DC report',
        'README.md': 'conclusion, design, events, honesty notes', 'listening-sheet.md': 'listening sheet - pending', 'source/': 'editable synthesis source'}
def role(rel): return next((v for k, v in ROLE.items() if rel.endswith(k) or rel.startswith(k)), 'package')
files = [{'path': rel, 'sha256': sha(os.path.join(OUT, rel)), 'bytes': os.path.getsize(os.path.join(OUT, rel)), 'role': role(rel)} for rel in sorted(copied)]
MAN = {'id': 'ART-AUDIO-01-threat-cues-v1', 'candidate': 'candidate-p0', 'task': 'MAIN403 backup', 'author': 'Claude',
       'contract': {'path': SPEC['contract'], 'sha256': sha(os.path.join(G, SPEC['contract'].replace('/', os.sep)))}, 'artRequestsTop': top,
       'flags': {'installed': False, 'installedSource': None, 'unrealWritten': False, 'played': False, 'listening': 'pending'},
       'format': SPEC['format'], 'technicalAllPass': REP['allPass'], 'regeneratedByteIdentical': same, 'files': files}
json.dump(MAN, open(os.path.join(OUT, 'manifest.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
allf = sorted(copied + ['manifest.json'])
open(os.path.join(OUT, 'FILELIST.txt'), 'w', encoding='utf-8', newline='\n').write('\n'.join(sorted(allf + ['FILELIST.txt', 'SHA256SUMS.txt'])) + '\n')
open(os.path.join(OUT, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(OUT, x)), x) for x in allf + ['FILELIST.txt']))
print('AU_PACKAGE', OUT, 'files', len(allf) + 2, 'regen identical', same, 'top', top[:40], 'sums', sha(os.path.join(OUT, 'SHA256SUMS.txt'))[:8])
