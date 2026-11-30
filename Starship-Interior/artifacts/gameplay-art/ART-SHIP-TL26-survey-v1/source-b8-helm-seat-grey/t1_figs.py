# TL26 helm seat round 2 (Claude): the three grey figures of the round.
#   T1_compare_front_oblique.png   R1 | new seat, same camera, same crop (same scale), same light
#   T1_board_grey.png              the new seat from four sides, all four at one scale (px per cm at the seat), labelled
#   T1_walkin_grey.png             the engineering camera r2-helm-walk-in, whole frame, with a title bar; T1_walkin_pair_grey.png R1 | new at original size
# Usage: python t1_figs.py <raw dir> <shots json> <out dir>
import sys, os, json, math
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image, ImageDraw, ImageFont
RAW, SHP, OUT = sys.argv[1:4]; SH = {s['name']: s for s in json.load(open(SHP, encoding='utf-8'))['shots']}
def font(sz): return ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', sz)
BG = (24, 26, 28); INK = (236, 236, 232); SUB = (196, 196, 192)
ld = lambda f: Image.open(os.path.join(RAW, f)).convert('RGB')
def bbox(im, pad=26):
    a = np.asarray(im).astype(int); bg = a[4:24, 4:24].reshape(-1, 3).mean(0); m = np.abs(a - bg).max(2) > 10; ys, xs = np.nonzero(m)
    return max(0, xs.min() - pad), max(0, ys.min() - pad), min(im.width, xs.max() + pad), min(im.height, ys.max() + pad)
def pxcm(s):
    d = np.linalg.norm(np.array(s['eye']) - np.array(s['target'])); return 640.0 / math.tan(math.radians(s['hfov'] / 2)) / d
def title(d, x, y, t, sz=26, col=INK): d.text((x, y), t, font=font(sz), fill=col)
TAG = '灰模 · 同一种中灰材质 · 柔和侧光 · CPU 预览（非客户端实拍）'
# ---- 1. R1 | new, front oblique
a, b = ld('T1_40_front_oblique_grey_base.png'), ld('T1_40_front_oblique_grey_cand.png'); ba, bb = bbox(a), bbox(b); box = (min(ba[0], bb[0]), min(ba[1], bb[1]), max(ba[2], bb[2]), max(ba[3], bb[3]))
ca, cb = a.crop(box), b.crop(box); w, h = ca.size; G = 14; T = 64; FOOT = 52; im = Image.new('RGB', (2 * w + 3 * G, T + h + FOOT + 70), BG); d = ImageDraw.Draw(im)
title(d, G, 14, '听澜 TL-26 · 驾驶椅 · R1 与新版 · 同机位前斜'); im.paste(ca, (G, T + 40)); im.paste(cb, (2 * G + w, T + 40))
title(d, G + 8, T + 4, 'R1（颈板返修版，现行）', 24, SUB); title(d, 2 * G + w + 8, T + 4, '新版（本轮灰模）', 24, (255, 214, 120))
title(d, G, T + 40 + h + 12, '同一机位、同一裁切（同尺度）、同一光照；整椅连同地板固定柱入画。', 18, SUB); title(d, G, T + 40 + h + 40, TAG, 18, SUB); im.save(os.path.join(OUT, 'T1_compare_front_oblique.png')); print('compare', im.size)
# ---- 2. board: four views at one scale
V = [('41_front', '正面 · 肩宽、腰收、腰下托起的比例'), ('42_side', '正侧（左舷）· 头枕与坐垫的厚度，软垫 / 薄座盆 / 转盘三层'), ('43_rear_oblique', '后斜 · 颈板两端折脚与壳背、脊板'), ('44_front_low', '前下斜 · 根部板从座盆下伸出，折弯立板托肘垫，下方留空')]
ref = pxcm(SH['41_front']); cells = []
for nm, lab in V:
    im0 = ld('T1_%s_grey_cand.png' % nm); k = ref / pxcm(SH[nm]); x0, y0, x1, y1 = bbox(im0); c = im0.crop((x0, y0, x1, y1)); c = c.resize((max(1, round(c.width * k)), max(1, round(c.height * k))), Image.LANCZOS); cells.append((c, lab))
CW = max(c.width for c, _ in cells) + 40; CH = max(c.height for c, _ in cells) + 60; CW = max(CW, 640); im = Image.new('RGB', (2 * CW + 3 * G, T + 2 * CH + G + FOOT), BG); d = ImageDraw.Draw(im)
title(d, G, 14, '听澜 TL-26 · 驾驶椅新版 · 多视角灰模')
for k_, (c, lab) in enumerate(cells):
    x = G + (k_ % 2) * (CW + G); y = T + (k_ // 2) * (CH + G); bgc = tuple(int(v) for v in np.asarray(c)[3, 3]); d.rectangle([x, y, x + CW - 1, y + CH - 1], fill=bgc); im.paste(c, (x + (CW - c.width) // 2, y + 50 + (CH - 50 - c.height) // 2)); title(d, x + 12, y + 10, lab, 21, INK)
# inset in the front-low cell: the root seen from below the pan (its own, larger scale)
rd = ld('T1_45_root_detail_grey_cand.png').resize((400, 225), Image.LANCZOS); x = G + CW + G + 10; y = T + CH + G + CH - 225 - 10; im.paste(rd, (x, y)); d.rectangle([x - 1, y - 1, x + 400, y + 225], outline=(255, 214, 120), width=2)
d.rectangle([x, y, x + 236, y + 30], fill=BG); title(d, x + 6, y + 3, '局部放大 · 自座盆下方看根部', 17, (255, 214, 120))
title(d, G, T + 2 * CH + G + 14, '四个视角同一比例（按座椅处的像素 / 厘米换算；右下小图为局部放大）。' + TAG, 18, SUB); im.save(os.path.join(OUT, 'T1_board_grey.png')); print('board', im.size)
# ---- 3. walk-in
for tag, nm, lab in (('cand', 'T1_walkin_grey.png', '新版'),):
    w0 = ld('T1_walkin_grey_%s.png' % tag); im = Image.new('RGB', (w0.width, w0.height + 44), BG); d = ImageDraw.Draw(im); title(d, 10, 8, '听澜 TL-26 · 驾驶椅%s装回驾驶台 · r2-helm-walk-in 原机位（hfov %.1f°，正常玩家视距）· %s' % (lab, SH['walkin']['hfov'], '灰模 · CPU 预览'), 20); im.paste(w0, (0, 44)); im.save(os.path.join(OUT, nm))
a, b = ld('T1_walkin_grey_base.png'), ld('T1_walkin_grey_cand.png'); im = Image.new('RGB', (a.width * 2 + 8, a.height + 44), BG); d = ImageDraw.Draw(im); im.paste(a, (0, 44)); im.paste(b, (a.width + 8, 44))
title(d, 10, 8, 'r2-helm-walk-in 原机位 · 左：R1　右：新版 · 灰模 · CPU 预览', 20); im.save(os.path.join(OUT, 'T1_walkin_pair_grey.png')); print('walkin done')
