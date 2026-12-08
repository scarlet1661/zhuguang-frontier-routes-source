# ART-UI-11 MAIN357 (Claude): review board - 启明港自营采购 → 装货 → 选择出售地 → 启航, the player's decision frames side by side.
# Usage: python tt_sheets.py <work dir> <游戏 root> <ART-UI-11 dir>
import sys, os
from PIL import Image, ImageDraw, ImageFont
W, ROOT, K = sys.argv[1:4]
FONTS = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC', 'HarmonyOS_Sans_SC_%s.ttf')
font = lambda w, px: ImageFont.truetype(FONTS % w, int(px))
BG, INK, SUB, DIM, ACC, AMB = (14, 18, 22), (232, 238, 236), (170, 186, 186), (110, 126, 130), (94, 211, 197), (255, 181, 71)
def T(d, xy, s, w='Regular', px=18, col=INK): d.text(xy, s, font=font(w, px), fill=col)
P = lambda k, t: os.path.join(W, 'player', '%s-%s.png' % (k, t))
im = Image.new('RGB', (1900, 2400), BG); d = ImageDraw.Draw(im)
def paste(path, x, y, w, h):
    im.paste(Image.open(path).convert('RGB').resize((w, h), Image.LANCZOS), (x, y)); d.rectangle((x, y, x + w - 1, y + h - 1), outline=DIM, width=1)
T(d, (40, 26), 'ART-UI-11 MAIN357（候选 staging-main357）· 启明港自营采购 → 装货 → 选择出售地 → 启航', 'Medium', 28)
T(d, (40, 72), '接 MAIN356 r1 的买入报价：确认买入后搬运车随即装货；装货中比较港口；回 F1 等装完再启航。结算后默认目的地为远望站，改去麦穗站走「航线与船务」。价格未实测留空。', 'Regular', 17, SUB)
BW, BH = 900, 506; y = 116
rows = [('① 成交后（装货中）：买入 / 卖出只给原因', 'tr-bought', '已成交 · 实付 ____ · 持货 8 U · 展开比较港口 · 8 U · 两个按钮为说明态', 'tr-compare-why',
         '展开比较港口：启明港 / 远望站 约 / 麦穗站 约，报价与损益留空；点按钮只出「装卸进行中，请等待搬运完成。」'),
        ('② 回 F1：装完才能启航', 'tr-helm-wait-why', '待启航 C · 货舱 0 / 24 U；按 C 只出「还要装 8 U。」', 'tr-helm',
         '装完：目的地 远望站（结算后默认）· 货舱 8 / 24 U · 启航 C'),
        ('③ 改去麦穗站：航线与船务 → 航行 → 麦穗站（面板无原图，用文字卡）', 'tr-helm-meadow', '目的地 麦穗站 · 启航 C；驾驶仪同步显示麦穗站', None, None)]
for title, a, ca, b, cb in rows:
    T(d, (40, y), title, 'Medium', 18, ACC); y += 32
    paste(P(a, '1080'), 40, y, BW, BH); T(d, (40, y + BH + 8), ca, 'Regular', 15, AMB)
    if b: paste(P(b, '1080'), 40 + BW + 20, y, BW, BH); T(d, (40 + BW + 20, y + BH + 8), cb, 'Regular', 15, AMB)
    else:
        x3 = 40 + BW + 30
        for i, l in enumerate(['底图出处（原生，SHA 见 inputs.json）：', '· F2：启明港配件成交原图 parts-sold；空栏取同一次的 parts-ready，', '  不可用 − / +、收起的比较港口取 parts-sell / parts-remainder。',
                               '· F1：启明港停靠驾驶位原图 ore-arrived；模式框「已停靠」取停靠驾驶位原图', '  （720p 与当前版 Orders357 原图一致）；「远望站」取航行原图的驾驶仪字形；',
                               '  铭牌排版按 Slate 尺寸重排，与原生「停靠 / 目的地 / 货舱 / 启航 C」铭牌相差 0.12。', '· 「麦穗站」没有原生字形：按驾驶仪原生字拟合（远望站验证 IoU 0.80）。',
                               '', '待工程确认：结算后同一会话的 Shipping 原图驾驶仪仍显示启明港，', '而原生数据、读档后的原图都是远望站。356 / 356r1 帧背后的启明港', '随原图回填一并更正。']):
            T(d, (x3, y + 10 + i * 28), l, 'Regular', 15, SUB)
    y += BH + 48
T(d, (40, y), '720p', 'Medium', 18, ACC); y += 32
TW, TH = 445, 250
for j, k in enumerate(('tr-bought', 'tr-compare', 'tr-helm-wait', 'tr-helm')):
    x = 40 + j * (TW + 13); paste(P(k, '720'), x, y, TW, TH); T(d, (x, y + TH + 6), k + '-720', 'Regular', 14, DIM)
y += TH + 40
T(d, (40, y), '入口 trade-trip.html（交易页起的短流程）；数据出处、待数据清单与开发日志见 trade-trip-fields.md。', 'Regular', 16, DIM)
im.crop((0, 0, im.size[0], y + 40)).save(os.path.join(W, 'm357-01-自营采购到启航.png')); print('M357_SHEET_OK')
