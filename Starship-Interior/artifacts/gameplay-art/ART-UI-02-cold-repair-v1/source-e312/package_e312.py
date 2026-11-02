# ART-UI-02-COLD-REPAIR E312-01 (Claude, MAIN312): freezes the increment staging-e312 next to the frozen staging-main311. Every output
# of work-e312 is compared with staging-main311 by SHA-256: a changed file goes into the increment, an unchanged one is listed in
# reuse.json (path + SHA, read from staging-main311). Only stages() changed in source-e312; the checks add the settlement visibility.
# Usage: python package_e312.py <ART-UI-02-cold-repair-v1 dir>
import sys, os, re, json, glob, shutil, hashlib
K = sys.argv[1]; W = os.path.join(K, 'work-e312'); S = os.path.join(W, 'shots'); BASE = os.path.join(K, 'staging-main311'); PKG = os.path.join(K, 'staging-e312')
if os.path.exists(PKG):
    sys.exit('staging-e312 already exists: a frozen package is never rewritten')
check = json.load(open(os.path.join(S, 'repair-check.json'), encoding='utf-8')); pix = json.load(open(os.path.join(S, 'pixel-check.json'), encoding='utf-8'))
assert check['passed'] and not check['pageErrors'] and all(check['run'].values()) and check['run'].get('settlementShownOnlyWhenPaid'), 'repair check did not pass'
assert pix['passed'], 'pixel check did not pass'
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
cand = {'repair-sample.html': os.path.join(W, 'repair-sample.html'), 'repair.json': os.path.join(W, 'repair.json'), 'repair-branches.json': os.path.join(W, 'repair-branches.json'),
        'repair-check.json': os.path.join(S, 'repair-check.json'), 'pixel-check.json': os.path.join(S, 'pixel-check.json'), 'regions.json': os.path.join(S, 'regions.json'),
        'clips/12-cold-repair.mp4': os.path.join(W, 'clips', '12-cold-repair.mp4'), 'clips/steps.json': os.path.join(S, 'clip', 'steps.json')}
for p in glob.glob(os.path.join(W, 'repair-0*.png')):
    cand[os.path.basename(p)] = p
for p in glob.glob(os.path.join(W, 'img', '*.png')):
    cand['img/' + os.path.basename(p)] = p
for sub in ('keyframes/1080', 'keyframes/720', 'reduced/1080', 'reduced/720'):
    for p in glob.glob(os.path.join(S, *sub.split('/'), '*.png')):
        cand['%s/%s' % (sub, os.path.basename(p))] = p
base = {}
for line in open(os.path.join(BASE, 'SHA256SUMS.txt'), encoding='utf-8-sig').read().splitlines():
    m = re.fullmatch(r'([0-9a-f]{64})\s+(.+)', line); base[m[2]] = m[1]
assert set(cand) <= set(base), set(cand) - set(base)
changed = {rel: p for rel, p in cand.items() if sha(p) != base[rel]}
reuse = [{'path': rel, 'sha256': base[rel], 'from': 'staging-main311'} for rel in sorted(base) if rel not in changed and rel != 'README.md']
# what must have changed, and what must not: every unsettled card, never a settled card or a kit render
unsettled = [r for r in cand if r.startswith(('keyframes/', 'reduced/')) and not r.endswith(('-p-09.png', '-e-10.png'))]
settled = [r for r in cand if r.startswith(('keyframes/', 'reduced/')) and r.endswith(('-p-09.png', '-e-10.png'))]
assert len(unsettled) == 72 and all(r in changed for r in unsettled), [r for r in unsettled if r not in changed][:5]
assert len(settled) == 8 and not any(r in changed for r in settled) and not any(r.startswith('img/') for r in changed), sorted(changed)[:10]
readme = open(os.path.join(K, 'work-e312', 'README-e312.md'), encoding='utf-8').read()
for k, v in (('@CHECKS@', str(check['checks'])), ('@CHANGED@', str(len(changed))), ('@REUSED@', str(len(reuse)))):
    assert readme.count(k) == 1, k; readme = readme.replace(k, v)
os.makedirs(PKG)
for rel, src in changed.items():
    dst = os.path.join(PKG, *rel.split('/')); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copyfile(src, dst)
json.dump({'base': 'staging-main311', 'baseSha256sums': sha(os.path.join(BASE, 'SHA256SUMS.txt')), 'files': reuse}, open(os.path.join(PKG, 'reuse.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
open(os.path.join(PKG, 'README.md'), 'w', encoding='utf-8', newline='\n').write(readme)
rels = sorted(list(changed) + ['reuse.json', 'README.md'])
sums = os.path.join(PKG, 'SHA256SUMS.txt')
open(sums, 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(PKG, *r.split('/'))), r) for r in rels))
actual = {os.path.relpath(os.path.join(a, n), PKG).replace('\\', '/') for a, _, ns in os.walk(PKG) for n in ns}
assert actual == set(rels) | {'SHA256SUMS.txt'}
assert all(sha(os.path.join(BASE, *e['path'].split('/'))) == e['sha256'] for e in reuse), 'a reused file differs in staging-main311'
size = sum(os.path.getsize(os.path.join(PKG, *r.split('/'))) for r in rels)
print('PACKAGE', PKG, 'files', len(rels) + 1, 'changed', len(changed), 'reused', len(reuse), '%.1f MB' % (size / 1e6), 'SHA256SUMS', sha(sums))
print('SAMPLE', sha(os.path.join(PKG, 'repair-sample.html')))
