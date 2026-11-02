# ART-UI-07-HELM-PROJECTION P1 (Claude, MAIN302): freezes staging-p1 for resource acceptance - the manual-approach sample, keyframes at
# 1080p / 720p, the reduced-motion end states, the clip, review images, the field map, the check result, the backdrop provenance and
# SHA256SUMS.txt - then verifies it the way Tools/Workflow/handoff.py verify() reads a delivery.
# Usage: python package_p1.py <ART-UI-07-helm-projection-v1 dir>
import sys, os, re, json, glob, shutil, hashlib
K = sys.argv[1]; W = os.path.join(K, 'work-p1'); S = os.path.join(W, 'shots'); PKG = os.path.join(K, 'staging-p1')
if os.path.exists(PKG):
    sys.exit('staging-p1 already exists: a frozen package is never rewritten; open a new revision directory')
check = json.load(open(os.path.join(S, 'approach-check.json'), encoding='utf-8'))
assert check['passed'] and not check['pageErrors'] and not check['notes']['native']['diffs'], 'approach check did not pass'
files = {'approach-sample.html': os.path.join(W, 'approach-sample.html'), 'approach-fields.md': os.path.join(W, 'approach-fields.md'),
         'approach-check.json': os.path.join(S, 'approach-check.json'), 'README.md': os.path.join(W, 'README-package.md'),
         'backdrops/views.json': os.path.join(W, 'views', 'views.json'), 'backdrops/real.json': os.path.join(W, 'real', 'real.json')}
for p in glob.glob(os.path.join(W, 'approach-0*.png')):
    files[os.path.basename(p)] = p
for p in glob.glob(os.path.join(W, 'clips', '06-approach-correction.*')):
    files['clips/' + os.path.basename(p)] = p
for r in ('1080', '720'):
    for kind in ('keyframes', 'reduced'):
        for p in glob.glob(os.path.join(S, kind, r, '*.png')):
            files['%s/%s/%s' % (kind, r, os.path.basename(p))] = p
count = lambda pre: sum(k.startswith(pre) for k in files)
assert (count('keyframes/'), count('reduced/'), count('clips/'), count('approach-0')) == (28, 8, 2, 7), 'unexpected file counts'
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
print('SAMPLE', sha(os.path.join(PKG, 'approach-sample.html')))
