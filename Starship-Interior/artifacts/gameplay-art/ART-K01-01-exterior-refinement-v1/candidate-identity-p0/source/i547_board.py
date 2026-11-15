# ART-K01-01 candidate-identity-p0 (Claude, MAIN547): the two 720p CPU before / after views (engOblique, engRear = the MAIN416 engineering capture
# cameras, the ordinary right-side views; Exterior421 ordinary originals only position them). Each output = before | after, 1280 x 720 each, same
# camera, lights and exposure; only the BC page differs. Also measures the change: pixels differing > 2 / > 6 levels and the on-screen box of the
# K-01 mark (pixels darker than before by > 20 levels inside the decal's projected area). CPU Cycles design comparison - not native / GPU parity.
# Usage: python i547_board.py <renders dir> <out dir>
import sys, os, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
RD, OUT = sys.argv[1:3]; os.makedirs(OUT, exist_ok=True); HERE = os.path.dirname(os.path.abspath(__file__)); GAME = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..', '..'))
FONT = ImageFont.truetype(os.path.join(GAME, 'Starship-Unreal-Lab', 'SourceData', 'RuntimeWorld', 'NotoSansSC.ttf'), 22); FONT.set_variation_by_axes([600]); MET = {}
for v, name in (('engOblique', 'K01ID_starboard-oblique_before-after_720.png'), ('engRear', 'K01ID_starboard-rear_before-after_720.png')):
    a = np.asarray(Image.open(os.path.join(RD, 'before_%s.png' % v)).convert('RGB')).astype(int); b = np.asarray(Image.open(os.path.join(RD, 'after_%s.png' % v)).convert('RGB')).astype(int)
    d = np.abs(a - b).max(-1); warm = (b[..., 0] - b[..., 2]) > 20; band = (d > 6) & warm; dark = ((a.mean(-1) - b.mean(-1)) > 20) & ~warm   # mark = darker and not warm
    if band.any(): by, bx = np.nonzero(band); MET.setdefault(v, {}); bandBox = [int(bx.min()), int(by.min()), int(bx.max()), int(by.max())]
    else: bandBox = None
    ys, xs = np.nonzero(d > 6); box = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if len(xs) else None
    MET[v] = {'changed>2': int((d > 2).sum()), 'changed>6': int((d > 6).sum()), 'changedBoxPx': box, 'bandPx': int(band.sum()), 'bandBoxPx': bandBox, 'markStrokePx(darker > 20, not warm)': int(dark.sum())}
    if dark.any():
        ry, rx = np.nonzero(dark); MET[v]['markBoxPx'] = [int(rx.min()), int(ry.min()), int(rx.max()), int(ry.max())]; MET[v]['markHeightPx'] = int(ry.max() - ry.min() + 1); MET[v]['markWidthPx'] = int(rx.max() - rx.min() + 1)
    im = Image.new('RGB', (2560, 720)); im.paste(Image.fromarray(a.astype(np.uint8)), (0, 0)); im.paste(Image.fromarray(b.astype(np.uint8)), (1280, 0)); dr = ImageDraw.Draw(im)
    for x0, t in ((0, '前：现装 MAIN416 页（CPU）'), (1280, '后：K-01 + 暖赭色带（CPU）')): dr.rectangle((x0 + 10, 10, x0 + 330, 44), fill=(20, 22, 26)); dr.text((x0 + 18, 13), t, font=FONT, fill=(235, 235, 235))
    im.save(os.path.join(OUT, name))
json.dump(MET, open(os.path.join(OUT, 'render-metrics.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False); print('BOARD', json.dumps(MET))
