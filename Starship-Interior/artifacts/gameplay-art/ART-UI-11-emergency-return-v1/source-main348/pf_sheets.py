# ART-UI-11 MAIN348 (Claude): one labelled review board - the installed MAIN348 captures reused as they are, then the four changed frames.
# Usage: python pf_sheets.py <work dir> <游戏 root>
import sys, os
from PIL import Image, ImageDraw, ImageFont
W, ROOT = sys.argv[1:3]
FONTS = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC', 'HarmonyOS_Sans_SC_%s.ttf')
font = lambda w, px: ImageFont.truetype(FONTS % w, int(px))
BG, INK, SUB, DIM, ACC, AMB = (14, 18, 22), (232, 238, 236), (170, 186, 186), (110, 126, 130), (94, 211, 197), (255, 181, 71)
def T(d, xy, s, w='Regular', px=18, col=INK): d.text(xy, s, font=font(w, px), fill=col)
EV = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'ShippingAcceptance', '20261104-144359-playable273-ore1080-fd4ded2d')
PL = os.path.join(W, 'player')
im = Image.new('RGB', (1860, 2000), BG); d = ImageDraw.Draw(im)
T(d, (40, 28), 'ART-UI-11 MAIN348 · 加工受理 → 外港查看工期 → 回启明领 4 U 工程配件 → 选出售港（1080p）', 'Medium', 30)
T(d, (40, 78), '实测：BR-002 到账 1827 CR，4 U 矿料 728 CR，加工费 80 CR，余额 3555 CR；第 4 周期受理、第 6 周期完工；领取后配件成本 808 CR。', 'Regular', 18, SUB)
y = 120; T(d, (40, y), '现装实拍，直接复用（MAIN348 r3 · ore1080 fd4ded2d）', 'Medium', 22, ACC); y += 36
TW, TH = 576, 324
for j, (f, cap) in enumerate([('ore-factory', '缺料：差额买价入口（现装）'), ('ore-quote', '加工采购 4 U · 728 CR（现装）'), ('ore-processing', '受理后：灰「领取成品」、提示截断（现装对照）')]):
    x = 40 + j * (TW + 26); im.paste(Image.open(os.path.join(EV, f + '.png')).convert('RGB').resize((TW, TH), Image.LANCZOS), (x, y)); d.rectangle((x, y, x + TW - 1, y + TH - 1), outline=DIM, width=2)
    T(d, (x, y + TH + 8), cap, 'Regular', 16, DIM)
y += TH + 52
T(d, (40, y), '有变化的帧（新画面；未实测价格留空）', 'Medium', 22, ACC); y += 36
BW, BH = 896, 504
for j, (f, cap, act) in enumerate([('pf-accepted', '启明港 · 受理后：只写剩余航程，不放灰按钮', '—'), ('pf-away', '石脊矿港 · 外港：只显示剩余 1 段航程', '—'),
                                   ('pf-ready', '启明港 · 第 6 周期：4 U 已完工', '领取成品'), ('pf-sell', '交易 · 工程配件：本港报价与异港预估分开', '确认卖出 4 U')]):
    x = 40 + (j % 2) * (BW + 28); yy = y + (j // 2) * (BH + 74)
    im.paste(Image.open(os.path.join(PL, f + '-1080.png')).convert('RGB').resize((BW, BH), Image.LANCZOS), (x, yy))
    T(d, (x, yy + BH + 8), cap, 'Regular', 16, SUB); T(d, (x, yy + BH + 32), '主动作：' + act, 'Regular', 16, AMB if act != '—' else DIM)
y += 2 * (BH + 74) + 6
for l in ['动作只在需要决定时出现：受理后和外港都没有按钮；回启明且完工时才出现「领取成品」；售货时本港可成交的报价在上，其他港的直达估价在表内。',
          '比较表列名「应收 / CR」改为「预估 / CR」，与本港「应收」区分；本港应收、预计收益、余额、异港预估均未在同档实测，留空。',
          '720p 顶部提示区由 1080p 合成后缩放（720p 实拍提示折行压住「航道」标牌）；受理提示沿用实拍（截断为非阻断，见字段表 §六）。E348-01 已在 staging-main347r1 修正。']:
    T(d, (40, y), l, 'Regular', 17, SUB); y += 30
y += 10; T(d, (40, y), '玩家图不带标注：player/。入口 parts-flow-sample.html；复用清单、字段出处与缺口见 parts-flow-fields.md。', 'Regular', 16, DIM)
im.crop((0, 0, im.size[0], y + 40)).save(os.path.join(W, 'm348-01-加工单受理到出售.png')); print('M348_SHEET_OK')
