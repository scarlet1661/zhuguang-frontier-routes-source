# ART-UI-07-HELM-PROJECTION P1r1 (Claude, MAIN303): first proves the real backdrops kept the scene as captured (real-check.json: outside
# the patched boxes and the console screen, every backdrop differs from its client frame only by JPEG noise; under the installed chase
# plate nothing was repainted), then freezes staging-p1r1 - sample, keyframes at 1080p / 720p, reduced-motion end states, clip, review
# images, field map, checks, provenance, SHA256SUMS.txt - and verifies it the way Tools/Workflow/handoff.py verify() reads a delivery.
# Usage: python package_p1r1.py <游戏 root> <ART-UI-07-helm-projection-v1 dir>
import sys, os, re, json, glob, shutil, hashlib
import numpy as np
from PIL import Image, ImageDraw
ROOT, K = sys.argv[1:3]; W = os.path.join(K, 'work-p1r1'); S = os.path.join(W, 'shots'); PKG = os.path.join(K, 'staging-p1r1')
if os.path.exists(PKG):
    sys.exit('staging-p1r1 already exists: a frozen package is never rewritten; open a new revision directory')
check = json.load(open(os.path.join(S, 'approach-check.json'), encoding='utf-8'))
assert check['passed'] and not check['pageErrors'] and not check['notes']['native']['diffs'] and not check['notes']['main303']['diffs'], 'approach check did not pass'
real = json.load(open(os.path.join(W, 'real', 'real.json'), encoding='utf-8')); rc = {}
for n, info in real.items():
    src = np.asarray(Image.open(os.path.join(ROOT, *info['source'].split('/'))).convert('RGB')).astype(np.int16)
    out = np.asarray(Image.open(os.path.join(W, 'real', n)).convert('RGB')).astype(np.int16); h, w = src.shape[:2]
    changed = Image.new('L', (w, h)); d = ImageDraw.Draw(changed)
    for x0, y0, x1, y1 in info['patchedBoxes']:
        d.rectangle((x0 - 2, y0 - 2, x1 + 1, y1 + 1), fill=255)
    if 'screenPolygon' in info:
        d.polygon([tuple(p) for p in info['screenPolygon']], fill=255)
    keep = np.asarray(changed) == 0; diff = np.abs(out - src).max(axis=2)
    entry = {'keptPixels': int(keep.sum()), 'meanAbsDiffKept': round(float(diff[keep].mean()), 3), 'p999AbsDiffKept': int(np.percentile(diff[keep], 99.9))}
    if 'coveredBySamplePlate' in info:
        x0, y0, x1, y1 = info['coveredBySamplePlate']; entry['meanAbsDiffUnderInstalledPlate'] = round(float(diff[y0:y1, x0:x1].mean()), 3)
    assert entry['meanAbsDiffKept'] < 2.5 and entry['p999AbsDiffKept'] < 40, (n, entry)
    rc[n] = entry
json.dump({'rule': 'outside the patched boxes (+2 px) and the console screen the backdrop equals the client frame up to JPEG noise (q86)', 'frames': rc},
          open(os.path.join(W, 'real-check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
files = {'approach-sample.html': os.path.join(W, 'approach-sample.html'), 'approach-fields.md': os.path.join(W, 'approach-fields.md'),
         'approach-check.json': os.path.join(S, 'approach-check.json'), 'real-check.json': os.path.join(W, 'real-check.json'), 'README.md': os.path.join(W, 'README-package.md'),
         'backdrops/views.json': os.path.join(K, 'work-p1', 'views', 'views.json'), 'backdrops/real.json': os.path.join(W, 'real', 'real.json')}
for p in glob.glob(os.path.join(W, 'approach-0*.png')):
    files[os.path.basename(p)] = p
for p in glob.glob(os.path.join(W, 'clips', '06-approach-correction.*')):
    files['clips/' + os.path.basename(p)] = p
for r in ('1080', '720'):
    for kind in ('keyframes', 'reduced'):
        for p in glob.glob(os.path.join(S, kind, r, '*.png')):
            files['%s/%s/%s' % (kind, r, os.path.basename(p))] = p
count = lambda pre: sum(k.startswith(pre) for k in files)
assert (count('keyframes/'), count('reduced/'), count('clips/'), count('approach-0')) == (28, 8, 2, 9), 'unexpected file counts'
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
print('REAL_CHECK', max(v['meanAbsDiffKept'] for v in rc.values()), max(v.get('meanAbsDiffUnderInstalledPlate', 0) for v in rc.values()))
print('PACKAGE', PKG, 'files', len(entries) + 1, 'SHA256SUMS', sha(sums))
print('SAMPLE', sha(os.path.join(PKG, 'approach-sample.html')))
