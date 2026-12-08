# ART-UI-11 MAIN352 (Claude): review board - 远望站 native frames (replacing the staging-main350 composites) and the three 麦穗站 frames.
# Usage: python mw_sheets.py <work dir> <游戏 root>
import sys, os
from PIL import Image, ImageDraw, ImageFont
W, ROOT = sys.argv[1:3]
FONTS = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC', 'HarmonyOS_Sans_SC_%s.ttf')
font = lambda w, px: ImageFont.truetype(FONTS % w, int(px))
BG, INK, SUB, DIM, ACC, AMB = (14, 18, 22), (232, 238, 236), (170, 186, 186), (110, 126, 130), (94, 211, 197), (255, 181, 71)
def T(d, xy, s, w='Regular', px=18, col=INK): d.text(xy, s, font=font(w, px), fill=col)
P = lambda k, t: os.path.join(W, 'player', '%s-%s.png' % (k, t))
im = Image.new('RGB', (1900, 1300), BG); d = ImageDraw.Draw(im)
T(d, (40, 26), 'ART-UI-11 MAIN352 · 远望取消出售 → 带 3 U 去麦穗站 → 到港决定卖出或继续持有', 'Medium', 28)
T(d, (40, 72), '远望站三帧换成 Codex 两档原生截图（比较表已有启明约 156、麦穗约 352）。麦穗站三帧在同状态原生截图上只改麦穗站的字；麦穗站报价、实收和成交后余额未测，留空。', 'Regular', 17, SUB)
COLS = [('rv-quote', '远望站 报价（原生）', '应收 264 · 取消报价 = 不在远望卖'), ('rv-arrive', '远望站 取消后 · 出港（原生）', '出港预估：麦穗约 352 · 启明约 156'),
        ('mw-arrive', '麦穗站 到港', '本港报价 __ · 成本 606（表末）· 余额 3609'), ('mw-quote', '麦穗站 卖出 3 U', '应收 __ · 本批成本 606 · 亏损 __'), ('mw-sold', '麦穗站 成交', '实收 __ · 持货 0 U · 余额 __')]
BW, BH = 352, 198; y = 112
for j, (k, cap, sub) in enumerate(COLS):
    x = 40 + j * (BW + 15); im.paste(Image.open(P(k, '1080')).convert('RGB').resize((BW, BH), Image.LANCZOS), (x, y))
    T(d, (x, y + BH + 8), cap, 'Medium', 15, INK if k.startswith('mw') else SUB); T(d, (x, y + BH + 30), sub, 'Regular', 13, AMB if k.startswith('mw') else SUB)
y += BH + 62
crop = (960, 790, 1210, 960)                                                                       # the cockpit destination display, before / after
T(d, (40, y), '驾驶舱目的地显示（1080p 局部，亮度×4 便于对照）：', 'Regular', 15, SUB); y += 26
for j, k in enumerate(('rv-arrive', 'mw-arrive')):
    c = Image.open(P(k, '1080')).convert('RGB').crop(crop); c = Image.eval(c, lambda v: max(0, min(255, (v - 15) * 4))).resize((375, 255), Image.LANCZOS)
    x = 40 + j * 400; im.paste(c, (x, y)); T(d, (x, y + 262), '远望站 原生' if j == 0 else '麦穗站（改字）', 'Regular', 14, SUB)
x0 = 860; T(d, (x0, y), '720p', 'Medium', 18, ACC)
for j, k in enumerate(('mw-arrive', 'mw-quote', 'mw-sold')):
    xx = x0 + (j % 2) * 510; yy = y + 30 + (j // 2) * 300
    im.paste(Image.open(P(k, '720')).convert('RGB').resize((480, 270), Image.LANCZOS), (xx, yy)); d.rectangle((xx, yy, xx + 479, yy + 269), outline=DIM, width=1)
y += 640
for l in ['352 只在远望站（出港）比较表里出现，带「约」；麦穗站到港页里麦穗站一行是本港报价，留空待测；成交后才写实收，实收与余额留空。',
          '麦穗站页签与远望站相同（无船坞、委托加工）；驾驶舱目的地显示按实拍字体、字号与纵向拉伸改为「麦穗站」，先重绘「远望站」核对误差。']:
    T(d, (40, y), l, 'Regular', 16, SUB); y += 28
y += 8; T(d, (40, y), '玩家图不带标注：player/。入口 meadow-sample.html；数据出处与开发日志见 meadow-fields.md。', 'Regular', 16, DIM)
im.crop((0, 0, im.size[0], y + 40)).save(os.path.join(W, 'm352-01-带余货去麦穗.png')); print('M352_SHEET_OK')
