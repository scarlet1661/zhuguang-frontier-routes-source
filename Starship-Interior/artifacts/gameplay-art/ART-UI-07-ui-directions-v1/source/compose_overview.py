# ART-UI-07 (Claude): review images from the screenshots of shots.js.
#   overview.png        3 directions x 6 moments, every frame at the same scale (1/4 of 1080p), with the two design sentences per row
#   detail-720p.png     the sell failure and the cash explanation of each direction cut from real 720p screenshots at 1:1 pixels
# Usage: python compose_overview.py <shots dir> <out dir>
import sys, os
from PIL import Image, ImageDraw, ImageFont
SH, OUT = sys.argv[1:3]
F = {s: ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', s) for s in (18, 20, 24, 30)}
NAME = {'A': 'A 船载仪表', 'B': 'B 目标随行', 'C': 'C 三工作台'}
FONTS = {'A': ['中文 Noto Sans SC', '数字 Barlow', 'Semi Condensed'], 'B': ['中文 Noto Sans SC', '数字 Cascadia Mono'],
         'C': ['标题 Noto Serif SC', '数字 Barlow', 'Semi Condensed', '正文 Noto Sans SC']}
SAY = {'A': ['默认拿掉屏幕上所有面板、通知和按键条；航速、目标和距港只留在驾驶台仪表上，交易和账本在仪表的终端页里做。',
             '切到船外时同一组读数以仪表条的样子落到屏幕下方；按键印在实体按键上，原因只在终端里点开的那一行出现。'],
       'B': ['默认拿掉固定面板和整页列表；目标名和距离贴在目标上，航速贴在船上，报价贴在选中的货物行下，账本先只给一个结果数。',
             '需要时点数字本身展开原因（如"少了 246 CR？"），按住 Tab 调出全部按键和服务入口。'],
       'C': ['默认拿掉与当前工作台无关的一切；航行台只有一行固定读数，靠港台才出现货品表和报价栏，作业台管装卸。',
             '需要别的信息时按 F1–F3 切工作台，同一项永远在同一位置；明细在表格里逐行展开。']}
COLS = [('arrive-cockpit', '进港 · 驾驶座'), ('arrive-external', '进港 · 切到船外'), ('sell-compare', '卖货 · 报价并展开异港'), ('sell-failed', '卖货 · 保存失败'),
        ('ledger-default', '查账 · 默认'), ('ledger-cash', '查账 · 现金差额')]
tw, th, left, top, rowh = 480, 270, 250, 100, 270 + 78
W, H = left + tw * len(COLS) + 20, top + rowh * 3 + 20
im = Image.new('RGB', (W, H), (8, 11, 13)); d = ImageDraw.Draw(im)
d.text((20, 16), '逐光 UI 重构三方向 · 同尺度总览（每格为 1080p 画面的 1/4）', font=F[30], fill=(230, 236, 234))
for c, (_, cap) in enumerate(COLS):
    d.text((left + c * tw + 8, top - 30), cap, font=F[20], fill=(160, 176, 178))
for r, p in enumerate('ABC'):
    y = top + r * rowh; d.text((20, y + 4), NAME[p], font=F[30], fill=(230, 236, 234))
    yy = y + 50
    for ln in FONTS[p]:
        d.text((20, yy), ln, font=F[18], fill=(130, 148, 152)); yy += 24
    for c, (key, _) in enumerate(COLS):
        im.paste(Image.open(os.path.join(SH, '1080', '%s-%s.png' % (p, key))).convert('RGB').resize((tw, th), Image.LANCZOS), (left + c * tw, y))
    for i, s in enumerate(SAY[p]):
        d.text((left, y + th + 8 + 30 * i), s, font=F[20], fill=(200, 210, 208) if i == 0 else (160, 176, 178))
im.save(os.path.join(OUT, 'overview.png'))
CROPS = {'A': ((200, 64, 1060, 464), (200, 64, 1060, 464)), 'B': ((60, 190, 920, 590), (230, 100, 1090, 500)), 'C': ((420, 64, 1280, 464), (420, 64, 1280, 464))}
cw, ch = 860, 400; dm = Image.new('RGB', (200 + 2 * cw + 30, 60 + 3 * (ch + 20)), (8, 11, 13)); d = ImageDraw.Draw(dm)
d.text((20, 14), '720p 原始像素（1:1，未放大）：卖货保存失败 / 查账现金差额', font=F[24], fill=(230, 236, 234))
for r, p in enumerate('ABC'):
    y = 60 + r * (ch + 20); d.text((20, y + 8), NAME[p], font=F[24], fill=(230, 236, 234))
    for c, key in enumerate(('sell-failed', 'ledger-cash')):
        dm.paste(Image.open(os.path.join(SH, '720', '%s-%s.png' % (p, key))).convert('RGB').crop(CROPS[p][c]), (200 + c * (cw + 10), y))
dm.save(os.path.join(OUT, 'detail-720p.png'))
print('COMPOSE', im.size, dm.size)
