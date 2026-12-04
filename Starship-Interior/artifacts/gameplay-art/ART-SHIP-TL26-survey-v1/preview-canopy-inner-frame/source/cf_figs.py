# TL26 canopy inner frame study (Claude): selection figures from the Blender CPU renders (views/raw/M1_<shot>_<kind>_<tag>.png, 1280 x 720).
#   CF_forward.png        pilot forward (camera of the old capture r2-helm-forward), now / A / B stacked at native 1280 x 720, no scaling
#   CF_forward_joint2x.png the central joint region of the forward frames, now | A | B, pixels repeated 2x (no filtering)
#   CF_joint.png          oblique on the central joint, now / A / B; left material preview, right grey model; same camera
# Usage: python -B cf_figs.py <work> <old capture png>
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image, ImageDraw, ImageFont
W, OLD = sys.argv[1:3]; j = os.path.join; F = lambda sz: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', sz)
BG = (24, 26, 28); INK = (236, 236, 232); SUB = (196, 196, 192); YEL = (255, 214, 120)
RW = j(W, 'views', 'raw'); OUT = j(W, 'views'); CK = json.load(open(j(W, 'data', 'check.json'), encoding='utf-8')); assert CK['allPassed']
fr = lambda name, kind, tag: j(RW, 'M1_%s_%s_%s.png' % (name, kind, tag))
SRC = '图像来源：Blender Cycles CPU 渲染（Claude），64 采样，P0 预览灯组，材质预览（汐原现有色区），曝光 0；三版同机位、同灯光、同焦距；不是客户端实拍'
FLAGS = 'installed / unrealVerified / gpuVerified = false：未装船、未进 Unreal、未做 GPU 验证'
TAGS = (('now', '现状'), ('A', 'A 一体浅折边窗柱'), ('B', 'B 可拆压框'))
G0 = CK['forwardGlassPxNow']; gsum = lambda g: sum(g[k] for k in ('pane_canopy_port', 'pane_canopy_top', 'pane_canopy_starboard'))
def glass_line(tag):
    if tag == 'now': return '风挡玻璃可见 %d px' % gsum(G0)
    g = CK['versions'][tag]['forwardGlassPx']; return '风挡玻璃可见 %d px（比现状 %+d，%+.1f%%）' % (gsum(g), gsum(g) - gsum(G0), 100.0 * (gsum(g) - gsum(G0)) / gsum(G0))
def sight_line():
    s = CK['sightNow']; t = '转椅 80°、探臂在采样位、侧盖开：驾驶员采样区可见点 现状 %d/%d' % (s['visible'], s['of'])
    for tag in ('A', 'B'):
        v = CK['versions'][tag]['sight']; t += '，%s %d/%d（%s，新增遮挡 %d）' % (tag, v['visible'], v['of'], '同一批点' if v['samePointsAsNow'] else '点不同', v['newlyBlocked'])
    return t + '；挡住的 3 点仍是探头自身（承托鞍、绑带、腕套）'
W1, H1, G, LH = 1280, 720, 12, 40
# forward: stacked, native size
foot = [glass_line('now') + '；' + glass_line('A') + '；' + glass_line('B'), sight_line(), SRC, FLAGS]
im = Image.new('RGB', (W1 + 2 * G, 56 + 3 * (LH + H1 + G) + 28 * len(foot) + 12), BG); d = ImageDraw.Draw(im)
d.text((G, 12), '听澜 TL-26 · 驾驶舱风挡内框 · 驾驶员正前方原机位 (1012, −230, 120) → (1400, −230, 130)，hfov 76', font=F(24), fill=INK)
for r, (tag, lab) in enumerate(TAGS):
    y = 56 + r * (LH + H1 + G); d.text((G + 4, y + 6), '%s · 1280 × 720 原大 · %s' % (lab, glass_line(tag)), font=F(20), fill=YEL)
    src = Image.open(fr('fwd', 'look', tag)).convert('RGB'); assert src.size == (W1, H1); im.paste(src, (G, y + LH))
y = 56 + 3 * (LH + H1 + G)
for i, t in enumerate(foot): d.text((G, y + 28 * i), t, font=F(16), fill=SUB)
im.save(j(OUT, 'CF_forward.png')); print('CF_forward.png', im.size)
# forward joint region 2x: project the nose cap centre with the render camera (horizontal fov, z up)
E = np.array([1012.0, -230.0, 120.0]); T = np.array([1400.0, -230.0, 130.0]); Fw = (T - E) / np.linalg.norm(T - E); R = np.cross([0.0, 0.0, 1.0], Fw); R /= np.linalg.norm(R); U = np.cross(Fw, R)
FX = (W1 / 2) / np.tan(np.radians(76.0) / 2); C = np.array([1283.03, -270.0, 85.0]) - E; cx = W1 / 2 + (C @ R) / (C @ Fw) * FX; cy = H1 / 2 - (C @ U) / (C @ Fw) * FX
bw, bh = 420, 300; x0 = int(np.clip(cx - bw / 2, 0, W1 - bw)); y0 = int(np.clip(cy - bh * 0.85, 0, H1 - bh)); box = (x0, y0, x0 + bw, y0 + bh)
tiles = [Image.open(fr('fwd', 'look', t)).convert('RGB').crop(box).resize((2 * bw, 2 * bh), Image.NEAREST) for t, _ in TAGS]
im = Image.new('RGB', (3 * 2 * bw + 4 * G, 56 + LH + 2 * bh + G + 28 * 2), BG); d = ImageDraw.Draw(im)
d.text((G, 12), '正前方原机位 · 中央接头局部（原帧 x %d–%d、y %d–%d 裁出，像素放大 2 倍，未插值；判断以 CF_forward.png 原大为准）' % (box[0], box[2], box[1], box[3]), font=F(22), fill=INK)
for c, (t, lab) in enumerate(TAGS):
    x = G + c * (2 * bw + G); d.text((x + 4, 60), lab, font=F(20), fill=YEL); im.paste(tiles[c], (x, 56 + LH))
d.text((G, 56 + LH + 2 * bh + G), SRC, font=F(16), fill=SUB)
im.save(j(OUT, 'CF_forward_joint2x.png')); print('CF_forward_joint2x.png', im.size, box)
# joint oblique: rows now / A / B, columns material | grey
foot = ['斜看机位 (1140, −370, 165) → (1278, −262, 100)，hfov 62，三版同尺度；左列材质预览，右列同机位灰模（只看板厚与接合）', SRC, FLAGS]
im = Image.new('RGB', (2 * W1 + 3 * G, 56 + 3 * (LH + H1 + G) + 28 * len(foot) + 12), BG); d = ImageDraw.Draw(im)
d.text((G, 12), '听澜 TL-26 · 驾驶舱风挡内框 · 斜看中央接头（两条斜柱汇进仪表台上方圆头）', font=F(26), fill=INK)
for r, (tag, lab) in enumerate(TAGS):
    y = 56 + r * (LH + H1 + G)
    for c, (nm, kind, kl) in enumerate((('joint', 'look', '材质预览'), ('jointG', 'grey', '灰模'))):
        x = G + c * (W1 + G); d.text((x + 4, y + 6), '%s · %s' % (lab, kl), font=F(20), fill=YEL)
        src = Image.open(fr(nm, kind, tag)).convert('RGB'); assert src.size == (W1, H1); im.paste(src, (x, y + LH))
y = 56 + 3 * (LH + H1 + G)
for i, t in enumerate(foot): d.text((G, y + 28 * i), t, font=F(16), fill=SUB)
im.save(j(OUT, 'CF_joint.png')); print('CF_joint.png', im.size)
# old capture next to the current forward frame (eye lock only)
o = Image.open(OLD).convert('RGB'); print('old capture', o.size)
