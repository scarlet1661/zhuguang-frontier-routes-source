# ART-UI-07-WINDOW-MOTION (Claude, MAIN306): freezes staging-p0 - sample, keyframes (1080p / 720p), the readings set, the clip, review
# images, the recovered projection, the tracks, provenance, checks, SHA256SUMS.txt - and verifies it the way handoff.py verify() does.
# Usage: python package_window.py <ART-UI-07-window-motion-v1 dir>
import sys, os, re, json, glob, shutil, hashlib
K = sys.argv[1]; W = os.path.join(K, 'work'); S = os.path.join(W, 'shots'); PKG = os.path.join(K, 'staging-p0')
if os.path.exists(PKG):
    sys.exit('staging-p0 already exists: a frozen package is never rewritten; open a new revision directory')
check = json.load(open(os.path.join(S, 'window-check.json'), encoding='utf-8'))
assert check['passed'] and not check['pageErrors'], 'window check did not pass'
files = {'window-sample.html': os.path.join(W, 'window-sample.html'), 'README.md': os.path.join(W, 'README-package.md'), 'window-check.json': os.path.join(S, 'window-check.json'),
         'cameras.json': os.path.join(W, 'cameras.json'), 'station.json': os.path.join(W, 'station.json'), 'tracks.json': os.path.join(S, 'tracks.json'),
         'layers/window.json': os.path.join(W, 'layers', 'window.json')}
for p in glob.glob(os.path.join(W, 'window-0*.png')):
    files[os.path.basename(p)] = p
for p in glob.glob(os.path.join(W, 'clips', '08-window-motion.*')):
    files['clips/' + os.path.basename(p)] = p
for sub in ('keyframes/1080', 'keyframes/720', 'readings'):
    for p in glob.glob(os.path.join(S, *sub.split('/'), '*.png')):
        files['%s/%s' % (sub if sub != 'readings' else 'readings/1080', os.path.basename(p))] = p
count = lambda pre: sum(k.startswith(pre) for k in files)
assert (count('keyframes/'), count('readings/'), count('clips/'), count('window-0')) == (16, 8, 2, 5), 'unexpected file counts'
for rel, src in files.items():
    dst = os.path.join(PKG, *rel.split('/')); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copyfile(src, dst)
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
sums = os.path.join(PKG, 'SHA256SUMS.txt')
open(sums, 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(PKG, *rel.split('/'))), rel) for rel in sorted(files)))
entries = {}
for line in open(sums, encoding='utf-8-sig').read().splitlines():
    m = re.fullmatch(r'([0-9a-fA-F]{64})\s+\*?(.+)', line); assert m, line; entries[m[2]] = m[1]
actual = {os.path.relpath(os.path.join(a, n), PKG).replace('\\', '/') for a, _, ns in os.walk(PKG) for n in ns}
assert actual == set(entries) | {'SHA256SUMS.txt'}, actual ^ (set(entries) | {'SHA256SUMS.txt'})
assert all(sha(os.path.join(PKG, *n.split('/'))) == d for n, d in entries.items())
print('PACKAGE', PKG, 'files', len(entries) + 1, 'SHA256SUMS', sha(sums))
print('SAMPLE', sha(os.path.join(PKG, 'window-sample.html')))
