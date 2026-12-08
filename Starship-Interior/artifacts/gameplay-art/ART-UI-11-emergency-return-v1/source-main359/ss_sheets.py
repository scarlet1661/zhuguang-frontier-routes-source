# ART-UI-11 MAIN359 (Claude): review board - 一次连续经营 (session.html): the through-line's decision frames in order with their money row,
# then the MAIN359 originals (E359-01 greenhouse, E359-02 接单未保存 → 重试接单).
# Usage: python ss_sheets.py <work dir> <游戏 root>
import sys, os, json
from PIL import Image, ImageDraw, ImageFont
W, ROOT = sys.argv[1:3]
FONTS = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC', 'HarmonyOS_Sans_SC_%s.ttf')
font = lambda w, px: ImageFont.truetype(FONTS % w, int(px))
BG, INK, SUB, DIM, ACC, AMB = (14, 18, 22), (232, 238, 236), (170, 186, 186), (110, 126, 130), (94, 211, 197), (255, 181, 71)
def T(d, xy, s, w='Regular', px=18, col=INK): d.text(xy, s, font=font(w, px), fill=col)
D = json.load(open(os.path.join(W, 'data', 'session-states.json'), encoding='utf-8'))
P = lambda k, t: os.path.join(W, 'player', '%s-%s.png' % (k, t))
im = Image.new('RGB', (1900, 3600), BG); d = ImageDraw.Draw(im)
def paste(path, x, y, w, h):
    im.paste(Image.open(path).convert('RGB').resize((w, h), Image.LANCZOS), (x, y)); d.rectangle((x, y, x + w - 1, y + h - 1), outline=DIM, width=1)
T(d, (40, 26), 'ART-UI-11 MAIN359（候选 staging-main359）· 一次连续经营：麦穗 → 启明港 → 远望站 → 启明港', 'Medium', 28)
T(d, (40, 72), '一个入口 session.html，一个会话；每类页面在主线上只出现一次。金额只在一张表里，下面每格的余额取自同一张表。', 'Regular', 17, SUB)
STRIP = [('orders-a', '麦穗 · 比较委托'), ('ready-a', '麦穗 · 装好启航'), ('hv-arrive', '启明港 · 交付并卸货'), ('hv-unloaded', '启明港 · 归位 · 查看新订单'),
         ('hv-orders', '启明港 · 委托或自营'), ('hv-trade-buy', '启明港 · 买入报价'), ('parts-ready', '启明港 · 装好启航'), ('tr-route', '航线与船务 · 选港'),
         ('sv-arrive', '远望站 · 比较三港'), ('sv-quote-all', '远望站 · 卖出报价'), ('s8-sold', '远望站 · 成交 · 卸货中'), ('s8-idle', '远望站 · 归位 · 售罄'),
         ('rl-orders', '远望站 · 比较委托'), ('rl-taken', '远望站 · 已接单'), ('rl-ready', '远望站 · 装好归位'), ('rl-departed', '启航 → 启明港')]
TW, TH = 445, 250; y = 116
T(d, (40, y), '① 主线（720p，按会话顺序）', 'Medium', 18, ACC); y += 32
for i, (sid, cap) in enumerate(STRIP):
    st = D['states'][sid]; x = 40 + (i % 4) * (TW + 13); yy = y + (i // 4) * (TH + 58)
    paste(P(st['img'], '720'), x, yy, TW, TH); T(d, (x, yy + TH + 6), '%d %s' % (i + 1, cap), 'Regular', 15, INK)
    T(d, (x, yy + TH + 28), '余额 ' + D['money'][st['at']]['credits'], 'Regular', 14, AMB)
y += 4 * (TH + 58) + 20
BW, BH = 900, 506
rows = [('② 远望站委托换成原图（E359-01：温室循环泵补给去麦穗站，本档需求已满足，不可接）', 'rn-orders-default', '默认边境补给：12 U · 上限 1130；Ⅱ 温室循环泵补给 8 U · 1195 排在最后', 'rn-orders-bulk',
         '工程物资对照：20 U · Ⅰ 常规 · 1700 − 70 = 1630'),
        ('③ E359-02：接单未保存 → 重试接单（会话顶栏开关「接单写盘失败一次」）', 'rn-accept-failed', '委托未生效：不接单、不装货；按钮为「重试接单」', 'rn-taken',
         '重试成功：已接单，失败提示消失；一键装货'),
        ('④ 装货 → 搬运车归位 → 已归位（原图）', 'd-rn-loading', '装货中（原图去提示条）；按 C：还要装 12 U。', 'rn-ready', '已归位：货位 1 / 2 为 8 + 4 U；启航 C')]
for title, a, ca, b, cb in rows:
    T(d, (40, y), title, 'Medium', 18, ACC); y += 32
    paste(P(a, '1080'), 40, y, BW, BH); T(d, (40, y + BH + 8), ca, 'Regular', 15, AMB)
    paste(P(b, '1080'), 40 + BW + 20, y, BW, BH); T(d, (40 + BW + 20, y + BH + 8), cb, 'Regular', 15, AMB)
    y += BH + 48
for i, l in enumerate(['章节：麦穗续单 / 启明港交付 / 自营采购 / 远望出售 / 远望续单；远望出售保留整批 8 U 与 4 + 4 U 两种选择，两条都接到委托 2。',
                       '没有原图仍用文字卡：启明港本趟委托（已结算）、远望站清仓后作业页已归位。启明港交付边境补给后的实收与账本等原生回执。',
                       '依据、金额表、温室循环泵补给出处与开发日志见 session-fields.md。']):
    T(d, (40, y + i * 28), l, 'Regular', 16, DIM)
y += 3 * 28 + 20
im.crop((0, 0, im.size[0], y)).save(os.path.join(W, 'm359-01-一次连续经营.png')); print('M359_SHEET_OK')
