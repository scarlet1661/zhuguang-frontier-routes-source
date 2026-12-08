# ART-UI-11 MAIN354 (Claude): review board - 麦穗清仓后接下一单 on the installed F2 委托 page (values blank until same-save captures).
# Usage: python nx_sheets.py <work dir> <游戏 root> <ART-UI-11 dir>
import sys, os
from PIL import Image, ImageDraw, ImageFont
W, ROOT, K = sys.argv[1:4]
FONTS = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC', 'HarmonyOS_Sans_SC_%s.ttf')
font = lambda w, px: ImageFont.truetype(FONTS % w, int(px))
BG, INK, SUB, DIM, ACC, AMB = (14, 18, 22), (232, 238, 236), (170, 186, 186), (110, 126, 130), (94, 211, 197), (255, 181, 71)
def T(d, xy, s, w='Regular', px=18, col=INK): d.text(xy, s, font=font(w, px), fill=col)
im = Image.new('RGB', (1900, 1400), BG); d = ImageDraw.Draw(im)
T(d, (40, 26), 'ART-UI-11 MAIN354（候选）· 麦穗清仓后接下一单：沿用 F2 委托页', 'Medium', 28)
T(d, (40, 72), '清仓后在船 0 U、余额 3961 CR（MAIN353 实测）。接单前在右栏看去向、航线风险、报酬 / 服务费 / 净收入上限；运行时报价的数值待同档订单实拍回填，先留空。', 'Regular', 17, SUB)
y = 116; BW, BH = 1152, 648
im.paste(Image.open(os.path.join(W, 'player', 'nx-orders-1080.png')).convert('RGB').resize((BW, BH), Image.LANCZOS), (40, y))
T(d, (40, y + BH + 8), 'nx-orders-1080（新增，玩家图无标注）', 'Medium', 15, INK)
x = 40 + BW + 36; yy = y
NOTES = [('去向　启明港', '合作社收成回运固定从麦穗发往启明港（FixedOrigin = 麦穗），列在本港委托第一位。', INK),
         ('储运　常温', '订单定义给出；医疗专送、整批冷链为冷藏。', INK),
         ('航线风险', '现装按 WFSecurity 等级显示；有风险时下面多一行中弹或「报酬含 N CR 风险津贴」。这一行有无、等级和津贴都待实拍，样板先按无此行排。', AMB),
         ('报酬 / 服务费 / 净收入上限', '运行时报价（OrderOffer），待实拍回填。', AMB),
         ('货量 / 上限 CR（列表）', '每单的货量和净收入上限，待实拍。', AMB),
         ('接取委托', '页面唯一主按钮；按住回车也只接一次。', INK)]
for h, body, col in NOTES:
    T(d, (x, yy), h, 'Medium', 17, col); yy += 28
    line = ''
    for ch in body:
        if d.textlength(line + ch, font=font('Regular', 15)) > 1900 - x - 40: T(d, (x, yy), line, 'Regular', 15, SUB); yy += 24; line = ''
        line += ch
    if line: T(d, (x, yy), line, 'Regular', 15, SUB); yy += 24
    yy += 14
T(d, (x, yy), '列表顺序、默认选中项、等级标记以实拍为准。', 'Regular', 15, DIM)
y += BH + 48; T(d, (40, y), '流程：账本（MAIN353 原生，复用）→ 委托 → 接取委托 → 已接单', 'Medium', 18, ACC); y += 32
SW, SH = 420, 236
FLOW = [(os.path.join(K, 'staging-main353', 'player', 'lg-m-1080.png'), '账本 lg-m（原生，按路径复用）'),
        (os.path.join(W, 'player', 'nx-orders-1080.png'), '委托 nx-orders（新增）'),
        (os.path.join(W, 'shots-nx', '1080', 'accepted.png'), '已接单（文字卡，现装转为本趟委托）')]
for j, (p, cap) in enumerate(FLOW):
    xx = 40 + j * (SW + 40); im.paste(Image.open(p).convert('RGB').resize((SW, SH), Image.LANCZOS), (xx, y)); d.rectangle((xx, y, xx + SW - 1, y + SH - 1), outline=DIM, width=1)
    T(d, (xx, y + SH + 8), cap, 'Regular', 15, SUB)
    if j < 2: T(d, (xx + SW + 10, y + SH // 2 - 14), '→', 'Medium', 22, ACC)
xx = 40 + 3 * (SW + 40); im.paste(Image.open(os.path.join(W, 'player', 'nx-orders-720.png')).convert('RGB').resize((SW, SH), Image.LANCZOS), (xx, y))
d.rectangle((xx, y, xx + SW - 1, y + SH - 1), outline=DIM, width=1); T(d, (xx, y + SH + 8), 'nx-orders-720（新增）', 'Regular', 15, SUB)
y += SH + 48
for l in ['底板：麦穗 Meadow353 原生报价页（文字全擦）；委托页的字体、行距、页签和按钮按 11-04 石脊委托页两档实拍拟合，字串残差 ≤0.67 px。',
          '其余四单和「异地机会」可点，说明数值待实拍；不另画页。接单后再进委托页仍是已接单，回车不重复接。']:
    T(d, (40, y), l, 'Regular', 16, SUB); y += 28
y += 8; T(d, (40, y), '入口 next-order.html；数据出处与开发日志见 next-order-fields.md。', 'Regular', 16, DIM)
im.crop((0, 0, im.size[0], y + 40)).save(os.path.join(W, 'm354-01-清仓后接下一单.png')); print('M354_SHEET_OK')
