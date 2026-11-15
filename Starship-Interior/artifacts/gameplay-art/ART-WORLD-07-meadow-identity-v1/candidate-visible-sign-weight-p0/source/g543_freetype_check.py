# ART-WORLD-07 candidate-visible-sign-weight-p0 (Claude, MAIN543): independent check of the pure-Python variable-font instance (g543_varfont.py)
# against FreeType (Pillow ImageFont with set_variation_by_axes) rendering the SAME installed NotoSansSC.ttf at the same wght. Per character: FreeType
# coverage (antialiased, threshold 50 %) vs a non-zero scanline raster of the instanced contours, both at 1 font unit = SCALE px, aligned on the ink
# bounding box; reports IoU and the ink-component / counter counts of both (so the stroke joins of the heavier weight are shown to be the font's own).
# Usage: python g543_freetype_check.py <ttf> <var json> <out json>
import sys, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
TTF, VJ, OUT = sys.argv[1:4]; V = json.load(open(VJ, encoding='utf-8')); W = V['wght']; SCALE = 0.4; PX = int(1000 * SCALE)
font = ImageFont.truetype(TTF, PX); axes = font.get_variation_axes(); font.set_variation_by_axes([W])
def nonzero(contours):
    E = []
    for c in contours:
        P = np.array(c, float) * SCALE; E.append(np.c_[P, np.roll(P, -1, 0)])
    E = np.concatenate(E); lo = E[:, [0, 2]].min() - 2, E[:, [1, 3]].min() - 2; hi = E[:, [0, 2]].max() + 2, E[:, [1, 3]].max() + 2
    Wp, Hp = int(hi[0] - lo[0]) + 1, int(hi[1] - lo[1]) + 1; img = np.zeros((Hp, Wp), bool); xs = lo[0] + np.arange(Wp) + .5
    for r in range(Hp):
        y = hi[1] - (r + .5); m = ((E[:, 1] <= y) & (E[:, 3] > y)) | ((E[:, 3] <= y) & (E[:, 1] > y))
        if not m.any(): continue
        e = E[m]; xc = e[:, 0] + (y - e[:, 1]) / (e[:, 3] - e[:, 1]) * (e[:, 2] - e[:, 0]); w = np.where(e[:, 3] > e[:, 1], 1, -1); o = np.argsort(xc); cw = np.cumsum(w[o]); idx = np.searchsorted(xc[o], xs, side='right')
        img[r] = np.where(idx > 0, cw[np.maximum(idx - 1, 0)], 0) != 0
    return img
def crop(a):
    r = np.nonzero(a.any(1))[0]; c = np.nonzero(a.any(0))[0]; return a[r[0]:r[-1] + 1, c[0]:c[-1] + 1]
def comps(mask, border_ok=True):
    H, Wd = mask.shape; seen = np.zeros_like(mask, bool); n = 0; holes = 0
    for r0, c0 in zip(*np.nonzero(mask)):
        if seen[r0, c0]: continue
        st = [(r0, c0)]; seen[r0, c0] = True; cnt = 0; edge = False
        while st:
            r, c = st.pop(); cnt += 1; edge |= r in (0, H - 1) or c in (0, Wd - 1)
            for rr, cc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                if 0 <= rr < H and 0 <= cc < Wd and mask[rr, cc] and not seen[rr, cc]: seen[rr, cc] = True; st.append((rr, cc))
        if cnt >= 4: n += 1; holes += (not edge)
    return n, holes
KEEP = {}
res = {'wght': W, 'freetypeAxes': [{k: (v.decode() if isinstance(v, bytes) else v) for k, v in a.items()} for a in axes], 'pxPerEm': PX, 'chars': {}}
for ch, g in V['glyphs'].items():
    im = Image.new('L', (PX * 2, PX * 2), 0); ImageDraw.Draw(im).text((PX // 2, PX // 2), ch, font=font, fill=255); ft = crop(np.asarray(im) > 127); mine = crop(nonzero(g['contours']))
    h, w = min(ft.shape[0], mine.shape[0]), min(ft.shape[1], mine.shape[1]); a, b = ft[:h, :w], mine[:h, :w]; iou = float((a & b).sum()) / float((a | b).sum())
    pad = lambda m: np.pad(m, 2)
    res['chars'][ch] = {'iou': round(iou, 4), 'sizeFreetype': list(ft.shape), 'sizeInstance': list(mine.shape), 'freetype(components, counters)': comps(pad(ft)), 'instance(components, counters)': [comps(pad(mine))[0], comps(pad(~mine))[1]]}
    res['chars'][ch]['freetype(components, counters)'] = [comps(pad(ft))[0], comps(pad(~ft))[1]]
    KEEP[ch] = (a, b)
worst4 = sorted(res['chars'], key=lambda c: res['chars'][c]['iou'])[:4]; strip = []
for ch in worst4:
    a, b = KEEP[ch]; rgb = np.zeros(a.shape + (3,), np.uint8); rgb[a & b] = (200, 200, 200); rgb[a & ~b] = (255, 0, 0); rgb[b & ~a] = (0, 160, 255); strip.append(np.pad(rgb, ((6, 6), (6, 6), (0, 0))))
Hs = max(s.shape[0] for s in strip); Image.fromarray(np.concatenate([np.pad(s, ((0, Hs - s.shape[0]), (0, 0), (0, 0))) for s in strip], 1)).save(OUT.replace('.json', '_diff.png'))
res['diffImage'] = {'chars': worst4, 'legend': 'grey both, red FreeType only, blue instance only'}
res['minIoU'] = min(c['iou'] for c in res['chars'].values()); res['topologyAgrees'] = all(c['freetype(components, counters)'] == c['instance(components, counters)'] for c in res['chars'].values())
json.dump(res, open(OUT, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('FT', W, 'minIoU', res['minIoU'], 'topologyAgrees', res['topologyAgrees'], {ch: (c['iou'], c['freetype(components, counters)'], c['instance(components, counters)']) for ch, c in res['chars'].items()})
