# ART-K01-04 (Claude, MAIN604): what the added geometry covers in the two ordinary views, pixel by pixel (first visible front face per
# pixel, 1280 x 720, from k4_view.py id maps), and how much of the grey picture changes. Read only.
# A pixel that shows added geometry "after" must have shown one of the edited source parts "before"; anything else (another part, or
# nothing = glass / sky) is a new occlusion and fails.
# Usage: python k4_sight.py <out dir of k4_view> <before tag> <after tag> <own part ids, comma separated> <out json> [new-part marker]
import os, sys, json
import numpy as np
from PIL import Image
D, TB, TA, OWN, OUT = sys.argv[1:6]; OWN = OWN.split(','); KEPT = int(sys.argv[6]) if len(sys.argv) > 6 else 0; rep = {'own': OWN, 'views': {}}; bad = 0
for v in ('left', 'centre'):
    fb = os.path.join(D, '%s_%s_id.npz' % (TB, v)); fa = os.path.join(D, '%s_%s_id.npz' % (TA, v))
    if not (os.path.exists(fb) and os.path.exists(fa)): continue
    b = np.load(fb); a = np.load(fa); nb = json.loads(str(b['names'])); na = json.loads(str(a['names'])); pb = np.array(nb + ['(nothing - glass or sky)'])[b['part']]; pa = np.array(na + ['(nothing - glass or sky)'])[a['part']]
    base = np.char.partition(pa.astype(str), ':')[..., 0]; added = np.char.endswith(pa.astype(str), ':added') if any(n.endswith(':added') for n in na) else (np.isin(pa, OWN) & (a['face'] >= KEPT))   # complete replacement mesh: its first KEPT triangles are the kept source triangles
    cov = {}
    for p in np.unique(pb[added]): cov[str(p)] = int((pb[added] == p).sum())
    new_occ = {k: n for k, n in cov.items() if k not in OWN}; bad += sum(new_occ.values())
    lost = {}                                               # pixels that showed a non-own part before and show anything else now
    ch = (pb != base) & ~np.isin(pb, OWN)
    for p in np.unique(pb[ch]): lost[str(p)] = int((pb[ch] == p).sum())
    ib = np.asarray(Image.open(os.path.join(D, '%s_%s.png' % (TB, v))).convert('RGB')).astype(np.int32); ia = np.asarray(Image.open(os.path.join(D, '%s_%s.png' % (TA, v))).convert('RGB')).astype(np.int32); d = np.abs(ia - ib).max(2)
    ys, xs = np.nonzero(added); rep['views'][v] = {'pixelsShowingAddedGeometry': int(added.sum()), 'ofPixels': int(added.size), 'screenBox': [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if added.any() else None,
                                                    'whatThosePixelsShowedBefore': dict(sorted(cov.items(), key=lambda kv: -kv[1])), 'newlyCoveredOtherPartsOrSky': new_occ, 'otherPartsThatLostPixels': lost,
                                                    'greyPictureChange': {'pixelsOver8Levels': int((d > 8).sum()), 'pixelsOver16Levels': int((d > 16).sum()), 'pixelsOver32Levels': int((d > 32).sum()), 'meanLevelChangeInsideAddedPixels': round(float(d[added].mean()), 2) if added.any() else 0.0,
                                                                          'pixelsOver8LevelsOutsideAddedPixels': int(((d > 8) & ~added).sum())}}
    print(v, json.dumps(rep['views'][v], ensure_ascii=False))
rep['pass'] = bad == 0; json.dump(rep, open(OUT, 'w', encoding='utf-8'), indent=1, ensure_ascii=False); print('PASS' if rep['pass'] else 'FAIL', bad)
