# ART-UI-11 MAIN345 (Claude): one labelled review board - 重进后账本 for both routes, then 石脊下一单 (compare, accept, load).
# Usage: python nx_sheets.py <ART-UI-11 dir> <work dir> <游戏 root>
import sys, os
from PIL import Image, ImageDraw, ImageFont
K, W, ROOT = sys.argv[1:4]
FONTS = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC', 'HarmonyOS_Sans_SC_%s.ttf')
font = lambda w, px: ImageFont.truetype(FONTS % w, int(px))
BG, INK, SUB, DIM, ACC, AMB = (14, 18, 22), (232, 238, 236), (170, 186, 186), (110, 126, 130), (94, 211, 197), (255, 181, 71)
def T(d, xy, s, w='Regular', px=18, col=INK): d.text(xy, s, font=font(w, px), fill=col)
PL = os.path.join(W, 'player'); R339 = os.path.join(K, 'staging-main339r1', 'player')
TW, TH = 576, 324
im = Image.new('RGB', (1860, 2000), BG); d = ImageDraw.Draw(im)
T(d, (40, 28), 'ART-UI-11 MAIN345 · 石脊结清 BR-001 → 下一单（1080p）', 'Medium', 30)
T(d, (40, 78), '两条路线期初都是 1010 CR（Supply345 实测）。直达：净收 1617 → 2627；补件：净收 1617、购包 91、安装 0 → 本趟净赚 1526 → 2536。', 'Regular', 18, SUB)
ROWS = [('卸货中退出 → 重进 → F2 账本', [(os.path.join(PL, 'lg-direct-1080.png'), '直达：本趟净赚 1617 · 余额 2627', '—', False),
                                   (os.path.join(PL, 'lg-patched-1080.png'), '补件：本趟净赚 1526 · 余额 2536', '展开本趟流水', False),
                                   (os.path.join(PL, 'lg-patched-open-1080.png'), '展开后：运输 +1617 · 临修 +0 · 购包 -91', '—', False)]),
        ('查看新订单后比较下一单（补件路线：右推进 83% · 临修，柜内 0 件）', [(os.path.join(PL, 'nx-relief-1080.png'), '默认：边境补给 Ⅱ 12 U 1310', '接取委托', False),
                                   (os.path.join(PL, 'nx-ore-1080.png'), '石脊矿料外运 Ⅱ 12 U 1827', '接取委托', False),
                                   (os.path.join(PL, 'nx-medical-1080.png'), '医疗专送 Ⅲ 4 U 1145：可能中弹，柜内无件', '接取委托', False)]),
        ('接单 → 开始装货', [(os.path.join(PL, 'nx-accepted-1080.png'), '已接单：石脊矿料外运', '一键装货', False),
                       (os.path.join(R339, 'rs-unload-start-1080.png'), '已交实拍：卸货中（结算 +1617 CR）', '—', True)])]
y = 120
for title, row in ROWS:
    T(d, (40, y), title, 'Medium', 22, ACC); y += 36
    for j, (p, cap, act, eq) in enumerate(row):
        x = 40 + j * (TW + 26); im.paste(Image.open(p).convert('RGB').resize((TW, TH), Image.LANCZOS), (x, y))
        if eq: d.rectangle((x, y, x + TW - 1, y + TH - 1), outline=DIM, width=2)
        T(d, (x, y + TH + 8), cap, 'Regular', 16, DIM if eq else SUB); T(d, (x, y + TH + 30), '主动作：' + act, 'Regular', 16, AMB if act != '—' else DIM)
    y += TH + 70
for l in ['账本打开就是「本趟净赚」和「当前余额」；购包与安装放进「本趟流水」，主动展开才列。',
          '石脊可接：边境补给 / 工程物资 / 医疗专送 / 整批冷链（去启明港）和石脊矿料外运；其余单写现装原因（请到…接取）。',
          'Ⅱ 单只写已有伤情与限速；Ⅲ 单把现装的中弹提示改成一句「柜内无抢修包，中弹后无法临修」（石脊不卖抢修包）。']:
    T(d, (40, y), l, 'Regular', 17, SUB); y += 30
y += 10; T(d, (40, y), '玩家图不带标注：player/。入口 settle-next-sample.html；字段映射与缺口见 settle-next-fields.md。', 'Regular', 16, DIM)
im.crop((0, 0, im.size[0], y + 40)).save(os.path.join(W, 'm345-01-石脊结清与下一单.png')); print('M345_SHEET_OK')
