# ART-ICON-REPAIR-01 (Claude, MAIN398): freeze staging-p0. Refuses unless the ArtRequests top section is the one read before freezing,
# the contract sources match their SHA, every PNG is RGBA8 straight alpha with RGB 255 and a clear outer 2 px at its exact size, and the
# Edge cross-check / analytic spot check passed. Writes README, svg/ (3), png/64|48|32 (9), board/, data/, source/, manifest.json,
# FILELIST.txt, SHA256SUMS.txt (LF, UTF-8, every file except SHA256SUMS.txt).
# Usage: python ri_package.py <source dir> <work dir> <out staging dir> <ArtRequests.md> <expected top '## ' header prefix> <contract json>
import sys, os, json, shutil, hashlib
import numpy as np
from PIL import Image
SRC, WORK, OUT, ARQ, TOPH, CONTRACT = sys.argv[1:7]
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def jl(p): return json.load(open(p, encoding='utf-8'))
top = [l for l in open(ARQ, encoding='utf-8').read().splitlines() if l.startswith('## ')][0]
assert top.startswith(TOPH), ('ArtRequests top changed - re-read before freezing', top)
assert not os.path.exists(OUT), ('staging dir exists; frozen packages are not rewritten', OUT)
C = jl(CONTRACT); src_check = [{'path': s['path'], 'sha256': s['sha256'], 'matches': os.path.exists(s['path']) and sha(s['path']) == s['sha256']} for s in C['sources']]
assert all(s['matches'] for s in src_check), src_check
I = jl(os.path.join(WORK, 'data', 'icons.json')); K = jl(os.path.join(WORK, 'data', 'check.json'))
assert I['pass'] and K['pngVsEdgePass'] and K['analyticSpotCheck']['pngWithin3'], 'icon checks'
names = C['backup']['icons']; sizes = (64, 48, 32); bad = []
for n in names:
    assert os.path.exists(os.path.join(WORK, 'svg', n + '.svg')), n
    for s in sizes:
        im = Image.open(os.path.join(WORK, 'png', str(s), n + '.png')); a = np.asarray(im)
        border = np.concatenate([a[:2, :, 3].ravel(), a[-2:, :, 3].ravel(), a[:, :2, 3].ravel(), a[:, -2:, 3].ravel()])
        if im.mode != 'RGBA' or im.size != (s, s) or a.dtype != np.uint8 or not (a[..., :3] == 255).all() or border.max() != 0 or a[..., 3].max() != 255: bad.append((n, s))
assert not bad, bad
os.makedirs(OUT)
def put(src, rel):
    d = os.path.join(OUT, rel); os.makedirs(os.path.dirname(d), exist_ok=True); shutil.copyfile(src, d)
put(os.path.join(WORK, 'README.md'), 'README.md')
for n in names:
    put(os.path.join(WORK, 'svg', n + '.svg'), 'svg/%s.svg' % n)
    for s in sizes: put(os.path.join(WORK, 'png', str(s), n + '.png'), 'png/%d/%s.png' % (s, n))
put(os.path.join(WORK, 'board', 'repair_icons_board.png'), 'board/repair_icons_board.png')
for f in ('icons.json', 'check.json'): put(os.path.join(WORK, 'data', f), 'data/' + f)
for f in ('ri_icon.py', 'ri_edge.js', 'ri_board.py', 'ri_package.py'): put(os.path.join(SRC, f), 'source/' + f)
files = sorted(os.path.relpath(os.path.join(dp, f), OUT).replace('\\', '/') for dp, _, fs in os.walk(OUT) for f in fs)
man = {'id': 'ART-ICON-REPAIR-01', 'candidate': 'staging-p0', 'name': '复位、换件、港修三枚动作图标', 'contract': {'path': CONTRACT, 'sha256': sha(CONTRACT)},
       'artRequestsTopAtFreeze': top, 'flags': C['sharedRules']['packageFlags'], 'sources': src_check, 'icons': names, 'sizes': list(sizes),
       'counts': {'svg': len(names), 'png': len(names) * len(sizes), 'board': 1}, 'pngFormat': 'RGBA8 straight alpha, RGB 255, outer 2 px alpha 0',
       'notWired': 'no page, button, key, atlas or theme change; the yard icon does not mean the yard service is priced or open',
       'files': [{'path': f, 'bytes': os.path.getsize(os.path.join(OUT, f)), 'sha256': sha(os.path.join(OUT, f))} for f in files]}
json.dump(man, open(os.path.join(OUT, 'manifest.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); files.append('manifest.json')
open(os.path.join(OUT, 'FILELIST.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s\t%d\n' % (f, os.path.getsize(os.path.join(OUT, f))) for f in sorted(files)))
files.append('FILELIST.txt')
open(os.path.join(OUT, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(OUT, f)), f) for f in sorted(files)))
print('RI_PACKAGE', len(files) + 1, 'files', 'SHA256SUMS', sha(os.path.join(OUT, 'SHA256SUMS.txt')))
