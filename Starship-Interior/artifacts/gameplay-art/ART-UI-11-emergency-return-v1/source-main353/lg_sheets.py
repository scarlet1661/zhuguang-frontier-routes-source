# ART-UI-11 MAIN353 (Claude): review board - the two exclusive endings' ledgers (default + 历史流水), and the E353-01 natives.
# Usage: python lg_sheets.py <work dir> <游戏 root>
import sys, os
from PIL import Image, ImageDraw, ImageFont
W, ROOT = sys.argv[1:3]
FONTS = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC', 'HarmonyOS_Sans_SC_%s.ttf')
font = lambda w, px: ImageFont.truetype(FONTS % w, int(px))
BG, INK, SUB, DIM, ACC, AMB = (14, 18, 22), (232, 238, 236), (170, 186, 186), (110, 126, 130), (94, 211, 197), (255, 181, 71)
def T(d, xy, s, w='Regular', px=18, col=INK): d.text(xy, s, font=font(w, px), fill=col)
P = lambda k, t: os.path.join(W, 'player', '%s-%s.png' % (k, t))
im = Image.new('RGB', (1900, 1500), BG); d = ImageDraw.Draw(im)
T(d, (40, 26), 'ART-UI-11 MAIN353 · 首趟委托加工到最终清仓：F2 账本复盘（两条互斥结局分开）', 'Medium', 28)
T(d, (40, 72), '这批 4 U 配件成本 808 CR（矿料 728 + 加工费 80，只计一次）。默认只看账本摘要：售货损益、当前余额、当前在船成本；展开历史流水看两笔卖出。', 'Regular', 17, SUB)
BW, BH = 445, 250; y = 112
COLS = [('lg-m', '麦穗结局 · 账本（原生）', '售货损益 -402 · 余额 3961 · 在船 0'), ('lg-m-hist', '麦穗结局 · 展开历史流水', '+54（-148）· +352（-254）· 成本 808'),
        ('lg-r', '远望结局 · 账本', '售货损益 -490 · 余额 3873 · 在船 0'), ('lg-r-hist', '远望结局 · 展开历史流水', '+54（-148）· +264（-342）· 成本 808')]
for j, (k, cap, sub) in enumerate(COLS):
    x = 40 + j * (BW + 17) + (20 if j >= 2 else 0); im.paste(Image.open(P(k, '1080')).convert('RGB').resize((BW, BH), Image.LANCZOS), (x, y))
    T(d, (x, y + BH + 8), cap, 'Medium', 15, INK if k != 'lg-m' else SUB); T(d, (x, y + BH + 30), sub, 'Regular', 14, AMB if k != 'lg-m' else SUB)
d.line((40 + 2 * (BW + 17) + 2, y, 40 + 2 * (BW + 17) + 2, y + BH + 50), fill=DIM, width=2)
y += BH + 66; T(d, (40, y), '720p', 'Medium', 18, ACC); y += 28
for j, k in enumerate(('lg-m-hist', 'lg-r', 'lg-r-hist')):
    x = 40 + j * (BW + 17) + (20 if j >= 1 else 0) + (BW + 17 if j >= 1 else 0)
    x = [40, 40 + 2 * (BW + 17) + 20, 40 + 3 * (BW + 17) + 20][j]
    im.paste(Image.open(P(k, '720')).convert('RGB').resize((BW, BH), Image.LANCZOS), (x, y)); d.rectangle((x, y, x + BW - 1, y + BH - 1), outline=DIM, width=1)
T(d, (40 + BW + 17, y + 20), '同一流水里：', 'Regular', 15, SUB)
for i, l in enumerate(['卖出合计 = +54 + 卖港实收', '售货损益 = 卖出合计 − 808', '加工费 −80 只是一笔现金，', '已在「成本 808」里，不再进损益', '在船成本 0 = 没有货压在船上']):
    T(d, (40 + BW + 17, y + 50 + i * 28), l, 'Regular', 14, INK if i < 2 else SUB)
y += BH + 30; T(d, (40, y), 'E353-01：麦穗三帧改用 Meadow353 原生截图（当前港麦穗，背后驾驶仪仍是「远望站 · 下一程」）', 'Medium', 16, ACC); y += 30
for j, k in enumerate(('mw-arrive', 'mw-quote', 'mw-sold')):
    x = 40 + j * 370; im.paste(Image.open(P(k, '1080')).convert('RGB').resize((352, 198), Image.LANCZOS), (x, y))
T(d, (40 + 3 * 370, y + 10), '到港 352 · 报价 352 / -254 · 成交 实收 352，', 'Regular', 15, SUB); T(d, (40 + 3 * 370, y + 36), '余额 3609 → 3961（MAIN353 实测）', 'Regular', 15, SUB)
y += 198 + 24
for l in ['远望结局：余额 3873、在船 0 为 MAIN352 实测；售货损益 -490、已实现 / 期间净变动 2863 由现装账本公式对实测流水求和（账本画面未实拍）。',
          '提案：历史流水的卖出行加「损益」，领取行加「成本 808」；点售货损益行即展开流水。现装流水只列现金。']:
    T(d, (40, y), l, 'Regular', 16, SUB); y += 28
y += 8; T(d, (40, y), '玩家图不带标注：player/。入口 ledger-review.html；数据出处与开发日志见 ledger-fields.md。', 'Regular', 16, DIM)
im.crop((0, 0, im.size[0], y + 40)).save(os.path.join(W, 'm353-01-清仓账本复盘.png')); print('M353_SHEET_OK')
