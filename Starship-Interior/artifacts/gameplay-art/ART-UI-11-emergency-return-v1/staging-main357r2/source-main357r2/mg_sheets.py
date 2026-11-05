# ART-UI-11 MAIN357 r2 (Claude): review board - 原图合并（E357-01 / E357-02 / E358-01 / E358-02）+ 远望站清仓归位 → 比较下一份委托 → 接单装货.
# Usage: python mg_sheets.py <work dir> <游戏 root>
import sys, os
from PIL import Image, ImageDraw, ImageFont
W, ROOT = sys.argv[1:3]
FONTS = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC', 'HarmonyOS_Sans_SC_%s.ttf')
font = lambda w, px: ImageFont.truetype(FONTS % w, int(px))
BG, INK, SUB, DIM, ACC, AMB = (14, 18, 22), (232, 238, 236), (170, 186, 186), (110, 126, 130), (94, 211, 197), (255, 181, 71)
def T(d, xy, s, w='Regular', px=18, col=INK): d.text(xy, s, font=font(w, px), fill=col)
P = lambda k, t: os.path.join(W, 'player', '%s-%s.png' % (k, t))
im = Image.new('RGB', (1900, 3800), BG); d = ImageDraw.Draw(im)
def paste(path, x, y, w, h):
    im.paste(Image.open(path).convert('RGB').resize((w, h), Image.LANCZOS), (x, y)); d.rectangle((x, y, x + w - 1, y + h - 1), outline=DIM, width=1)
T(d, (40, 26), 'ART-UI-11 MAIN357 r2（候选 staging-main357r2）· 原图合并 + 远望站清仓归位 → 比较下一份委托 → 接单装货', 'Medium', 28)
T(d, (40, 72), '启明港 / 麦穗 / 远望站各页按 SHA 直接用 Orders357 与 Sale358 同分辨率原图，不在原图上改数字；带提示条的原图另用同页兄弟原图取回底色得到无提示状态。', 'Regular', 17, SUB)
BW, BH = 900, 506; y = 116
rows = [('① E357-01：查看新订单直达委托（普通 F2 带伤仍先到船坞）', 'hv-unloaded', '启明港 · 已归位 · 查看新订单（原图）', 'hv-next-orders',
         '委托 · 本港八单（原图）：列表直接给货量与上限'),
        ('② E357-02：自营采购收据与航线与船务都换成原图', 'tr-compare', '已成交 · 装货中 · 比较港口 467 / 约 669 / 约 894（原图）', 'tr-route',
         '航线与船务（原图）：远望站 34 秒 · 麦穗站 28 秒（本带伤档菜单秒数）'),
        ('③ E358-02：远望站成交后，卸货中与已归位分成两种收据', 'd-sw-sold', '卸货中：买入、卖出都只给原因（原图去提示条）', 'sw-idle-first',
         '已归位：售罄后买入为主、卖出停用（原图）· 实收 669 · 余额 4943'),
        ('④ 卸货在作业页；E358-01 本期账本', 'd-sw-unloading', '作业 · 货位 4 卸货中（原图去提示条）；按 C：还要卸 8 U。', 'sw-ledger',
         '本期账本（原图）：0 / 72 / 0 / 72 · 72 / 4943 / 0'),
        ('⑤ 远望站：比较下一份委托 → 接单（之后一键装货沿用 12 U 原图）', 'rl-orders', '本港五单：行字取启明港原图同名委托；上限与航线风险等级留空', 'rl-taken',
         '本趟委托 · 边境补给 · 已接单：报酬与净收入上限留空；服务费 −70')]
for title, a, ca, b, cb in rows:
    T(d, (40, y), title, 'Medium', 18, ACC); y += 32
    paste(P(a, '1080'), 40, y, BW, BH); T(d, (40, y + BH + 8), ca, 'Regular', 15, AMB)
    paste(P(b, '1080'), 40 + BW + 20, y, BW, BH); T(d, (40 + BW + 20, y + BH + 8), cb, 'Regular', 15, AMB)
    y += BH + 48
T(d, (40, y), '4 + 4 U 分批出售与远望站装货（720p）', 'Medium', 18, ACC); y += 32
TW, TH = 445, 250
for j, (k, c) in enumerate((('ss-quote-part', '卖出 4 U · 分摊 298 · 剩余 299'), ('d-ss-sold', '已成交 4 U · 卸货中'), ('ss-sold-all', '剩下 4 U 售罄 · 已归位'), ('d-r-nx-loading', '边境补给 12 U 装货中'))):
    x = 40 + j * (TW + 13); paste(P(k, '720'), x, y, TW, TH); T(d, (x, y + TH + 6), c, 'Regular', 14, DIM)
y += TH + 40
for i, l in enumerate(['入口：next-order.html / haven-next.html / trade-trip.html（MAIN357 合并）、sale-trip.html（MAIN358 出售与账本）、relay-next.html（远望站下一单）。',
                       '远望站委托：阶段为可接单（启明港免费启航时已开新一程），列表按代码为边境补给 / 工程物资 / 医疗专送 / 整批冷链 / 温室循环泵补给，去向启明港；报酬、上限与风险等级等待原图。',
                       '远望站作业页「已归位」、远望站出发的航行页没有原图，用文字卡；依据、留空项与开发日志见 merge-fields.md。']):
    T(d, (40, y + i * 28), l, 'Regular', 16, DIM if i != 1 else AMB)
y += 3 * 28 + 20
im.crop((0, 0, im.size[0], y)).save(os.path.join(W, 'm357r2-01-原图合并与远望下一单.png')); print('M357R2_SHEET_OK')
