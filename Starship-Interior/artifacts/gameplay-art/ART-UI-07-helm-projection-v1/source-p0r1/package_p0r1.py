# ART-UI-07-HELM-PROJECTION P0r1 (Claude, MAIN302): freezes staging-p0r1 - only what the fix changes (sample, the collision keyframe at
# both sizes, the E302 evidence frames, the touched review images, field map, check, README) - and reuse.json, which lists every other
# staging-p0 file by path and SHA256 with the reason it still holds (pixel comparison of the re-rendered frames against P0). Verifies the
# package the way Tools/Workflow/handoff.py verify() reads a delivery, and that staging-p0 itself is unchanged.
# Usage: python package_p0r1.py <ART-UI-07-helm-projection-v1 dir>
import sys, os, re, json, glob, shutil, hashlib
import numpy as np
from PIL import Image
K = sys.argv[1]; W = os.path.join(K, 'work-p0r1'); S = os.path.join(W, 'shots'); P0 = os.path.join(K, 'staging-p0'); PKG = os.path.join(K, 'staging-p0r1')
if os.path.exists(PKG):
    sys.exit('staging-p0r1 already exists: a frozen package is never rewritten; open a new revision directory')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()


def read_sums(d):
    out = {}
    for line in open(os.path.join(d, 'SHA256SUMS.txt'), encoding='utf-8-sig').read().splitlines():
        m = re.fullmatch(r'([0-9a-fA-F]{64})\s+\*?(.+)', line); assert m, line; out[m[2]] = m[1]
    return out


p0 = read_sums(P0)
assert sha(os.path.join(P0, 'SHA256SUMS.txt')) == '1c5f0c4812642f79bcd99b693da3fa24cf9df2fedd7e3dd85c860377550df92d', 'staging-p0 SHA256SUMS changed'
assert all(sha(os.path.join(P0, *n.split('/'))) == d for n, d in p0.items()), 'staging-p0 file changed'
check = json.load(open(os.path.join(S, 'projection-check.json'), encoding='utf-8'))
assert check['passed'] and not check['pageErrors'] and not check['notes']['native']['diffs'], 'projection check did not pass'
assert all(check['run'][k] for k in ('e302_01_repeatedCKeepsNavigating', 'e302_02_collisionStopsAndRestartsFromZero', 'e302_03_saveFailureHoldsAndRetries', 'e302_sameStateAt720'))
files = {'projection-sample.html': os.path.join(W, 'projection-sample.html'), 'projection-fields.md': os.path.join(W, 'projection-fields.md'),
         'projection-check.json': os.path.join(S, 'projection-check.json'), 'README.md': os.path.join(W, 'README-package.md')}
for n in ('projection-02-追尾-1080p.png', 'projection-06-反例修正-1080p.png', 'projection-07-反例修正-720p.png'):
    files[n] = os.path.join(W, n)
for r in ('1080', '720'):
    files['keyframes/%s/p13-chase-collision-stop.png' % r] = os.path.join(S, 'keyframes', r, 'p13-chase-collision-stop.png')
    for p in glob.glob(os.path.join(S, 'fixes', r, '*.png')):
        files['fixes/%s/%s' % (r, os.path.basename(p))] = p
assert sum(k.startswith('fixes/') for k in files) == 28, 'unexpected evidence frame count'   # 4 + 4 + 6 per size
# every P0 frame was re-rendered from the fixed sample; compare pixels to decide what is reused
px = lambda p: np.asarray(Image.open(p).convert('RGB')).astype(np.int16)
reuse, changed = [], []
for rel, digest in sorted(p0.items()):
    if rel in files:
        continue
    basis = None
    if rel.startswith(('keyframes/', 'reduced/')):
        a, b = px(os.path.join(S, *rel.split('/'))), px(os.path.join(P0, *rel.split('/')))
        diff = np.abs(a - b).max(axis=2); n = int((diff > 0).sum()); top = int(diff.max())
        if n and top > 4:
            changed.append(rel); continue
        basis = '重出逐像素相同' if not n else '重出后 %d px 差、最大 %d 级（文字边缘栅格抖动，内容未变）' % (n, top)
    elif rel.startswith('clips/'):
        new = sorted(glob.glob(os.path.join(S, 'clips', '05-helm-projection', 'f*.png')))
        same = sum(np.array_equal(px(f), px(os.path.join(K, 'work', 'shots', 'clips', '05-helm-projection', os.path.basename(f)))) for f in new)
        assert same == len(new) == 150, 'clip frames differ'; basis = '短样 150 帧重出逐像素相同'
    elif rel.startswith('projection-0'):
        basis = '拼板不含变化的画面'
    elif rel == 'backdrops/views.json':
        basis = '底图未变'
    assert basis, rel
    reuse.append({'path': rel, 'sha256': digest, 'basis': basis})
assert not changed, 'frames changed but not packaged: %s' % changed
for rel, src in files.items():
    dst = os.path.join(PKG, *rel.split('/')); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copyfile(src, dst)
json.dump({'base': 'staging-p0', 'baseCommit': '9b2eedf4', 'baseSha256sums': '1c5f0c4812642f79bcd99b693da3fa24cf9df2fedd7e3dd85c860377550df92d', 'reused': reuse,
           'replaced': sorted(k for k in files if k in p0), 'added': sorted(k for k in files if k not in p0)},
          open(os.path.join(PKG, 'reuse.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
names = sorted(list(files) + ['reuse.json'])
open(os.path.join(PKG, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(PKG, *n.split('/'))), n) for n in names))
entries = read_sums(PKG)
actual = {os.path.relpath(os.path.join(a, n), PKG).replace('\\', '/') for a, _, ns in os.walk(PKG) for n in ns}
assert actual == set(entries) | {'SHA256SUMS.txt'}, actual ^ (set(entries) | {'SHA256SUMS.txt'})
assert all(sha(os.path.join(PKG, *n.split('/'))) == d for n, d in entries.items())
print('PACKAGE', PKG, 'files', len(entries) + 1, 'reused from P0', len(reuse), 'SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS.txt')))
print('SAMPLE', sha(os.path.join(PKG, 'projection-sample.html')))
