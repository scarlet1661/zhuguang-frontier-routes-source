# ART-UI-11 MAIN348 r1 (Claude, 2026-11-04): one fact once. staging-main348 pf-sell shows the 4 U cost twice on one screen - the quote row
# 「本批成本 808 CR」 and the comparison footer 「成本 808 CR · 直达估价，运费另计」 (the installed PartsOutlets footer). 文案必读: the same
# fact stays where the player decides; the quote row is that place (it is what 预计收益 / 亏损 is measured against), and the table's 损益
# column already uses the cost. The footer keeps only 「直达估价，运费另计」. The frozen frame is re-lettered in place: the footer string is
# fitted on its own pixels (HarmonyOS Regular, pen origin), its glyphs are erased column by column, the new string is drawn on the same pen.
# Every other pixel must equal the frozen frame. Usage: python ps_fix.py <ART-UI-11 dir> <work dir>
import sys, os, json, hashlib
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from fitkit import fit, put, erase_glyphs
K, W = sys.argv[1:3]
ROOT = os.path.abspath(os.path.join(K, '..', '..', '..', '..'))
HOS = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC', 'HarmonyOS_Sans_SC_%s.ttf')
FN = {w: HOS % w for w in ('Regular', 'Medium')}
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
SRC = os.path.join(K, 'staging-main348'); SUMS = dict((l[66:], l[:64]) for l in open(os.path.join(SRC, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines())
B = json.load(open(os.path.join(SRC, 'data', 'parts-flow.json'), encoding='utf-8'))
OLD, NEW = '成本 808 CR · 直达估价，运费另计', '直达估价，运费另计'
run, out = {}, {'generator': 'ps_fix.py', 'old': OLD, 'new': NEW, 'frames': {}}
for r in ('1080', '720'):
    name = 'pf-sell-%s.png' % r; p = os.path.join(SRC, 'player', name); assert sha(p) == SUMS['player/' + name], name
    A0 = np.asarray(Image.open(p).convert('RGB')).astype(float); s = A0.shape[0] / 1080.0
    x0, y0, x1, y1 = B['images'][name]['ink']['tbl:foot']; win = ((x0 - 4) / s, (y0 - 4) / s, (x1 + 5) / s, (y1 + 5) / s)
    o = fit(A0, s, win, OLD, FN, thr=110)
    run['%s: the frozen footer fits %s %d px on its own pixels (residual %.2f)' % (r, o['face'], o['px'], o['res'])] = o['res'] < 2.0
    A = A0.copy(); boxes = erase_glyphs(A, A0, (o['ex'][0] - 2, o['ex'][1] - 2, o['ex'][2] + 2, o['ex'][3] + 2), thr=90)
    ink = put(A, NEW, o['f'], o['col'], o['ox'], o['oy'])
    dst = os.path.join(W, 'player', name); Image.fromarray(np.clip(np.round(A), 0, 255).astype(np.uint8)).save(dst)
    img = np.asarray(Image.open(dst).convert('RGB')).astype(int); changed = np.abs(img - A0.astype(int)).max(axis=2) > 0
    allowed = np.zeros(changed.shape, bool)
    for X0, Y0, X1, Y1 in boxes: allowed[Y0:Y1, X0:X1] = True
    allowed[ink[1] - 3:ink[3] + 4, ink[0] - 3:ink[2] + 4] = True
    run['%s: only the footer changes (%d px)' % (name, int(changed.sum()))] = int((changed & ~allowed).sum()) == 0 and changed.any()
    run['%s: the new footer starts where the old one did (pen x %d)' % (name, o['ox'])] = abs(ink[0] - (o['ox'] + o['bb'][0])) <= 1
    texts = dict(B['images'][name]['texts']); texts['tbl:foot'] = NEW
    run['%s: the cost 808 CR appears once on the screen' % name] = sum('808' in t for t in texts.values()) == 1
    out['frames'][name] = {'source': {'path': 'staging-main348/player/' + name, 'sha256': sha(p)}, 'sha256': sha(dst), 'fit': {'face': o['face'], 'px': o['px'], 'res': round(o['res'], 2)},
                           'ink': list(map(int, ink)), 'texts': texts}
run['720p and 1080p carry the same strings'] = out['frames']['pf-sell-720.png']['texts'] == out['frames']['pf-sell-1080.png']['texts']
run = {k: bool(v) for k, v in run.items()}; res = {'checks': len(run), 'passed': all(run.values()), 'run': run}
json.dump(out, open(os.path.join(W, 'data', 'sell-fix.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump(res, open(os.path.join(W, 'ps-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('PS checks', len(run), 'passed', res['passed'], [k for k, v in run.items() if not v])
