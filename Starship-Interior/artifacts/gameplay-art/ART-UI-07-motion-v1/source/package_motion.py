# ART-UI-07-MOTION (Claude): freezes staging-p0 for resource acceptance - the sample, keyframes at 1080p / 720p, the three clips,
# review images, the Slate parameter table, the check result and SHA256SUMS.txt - then verifies it the way
# Tools/Workflow/handoff.py verify() reads a delivery (every row matches, nothing extra, nothing missing).
# Usage: python package_motion.py <ART-UI-07-motion-v1 dir>
import sys, os, re, json, glob, shutil, hashlib
K = sys.argv[1]; W = os.path.join(K, 'work'); S = os.path.join(W, 'shots'); PKG = os.path.join(K, 'staging-p0')
if os.path.exists(PKG):
    sys.exit('staging-p0 already exists: a frozen package is never rewritten; open a new revision directory')
check = json.load(open(os.path.join(S, 'motion-check.json'), encoding='utf-8'))
assert check['passed'] and not check['pageErrors'], 'motion check did not pass'
files = {'motion-sample.html': os.path.join(W, 'motion-sample.html'), 'motion-params.md': os.path.join(W, 'motion-params.md'),
         'motion-check.json': os.path.join(S, 'motion-check.json'), 'README.md': os.path.join(W, 'README-package.md')}
for p in glob.glob(os.path.join(W, 'motion-0*.png')):
    files[os.path.basename(p)] = p
for p in glob.glob(os.path.join(W, 'clips', '*.mp4')) + glob.glob(os.path.join(W, 'clips', '*.gif')):
    files['clips/' + os.path.basename(p)] = p
for r in ('1080', '720'):
    for p in glob.glob(os.path.join(S, 'keyframes', r, '*.png')):
        files['keyframes/%s/%s' % (r, os.path.basename(p))] = p
assert sum(k.startswith('keyframes/') for k in files) == 32 and sum(k.startswith('clips/') for k in files) == 6, 'unexpected keyframe / clip count'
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
print('SAMPLE', sha(os.path.join(PKG, 'motion-sample.html')))
