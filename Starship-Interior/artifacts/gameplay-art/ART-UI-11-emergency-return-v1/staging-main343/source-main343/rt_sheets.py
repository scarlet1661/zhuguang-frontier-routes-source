# ART-UI-11 MAIN343 (Claude): one labelled review board for 缺件返港 → 港口补给 → 再出航 - the new decision frames (1080p) and the installed
# DriveWork342 captures around them. Usage: python rt_sheets.py <work dir> <游戏 root>
import sys, os
from PIL import Image, ImageDraw, ImageFont
W, ROOT = sys.argv[1:3]
FONTS = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC', 'HarmonyOS_Sans_SC_%s.ttf')
font = lambda w, px: ImageFont.truetype(FONTS % w, int(px))
BG, INK, SUB, DIM, ACC, AMB = (14, 18, 22), (232, 238, 236), (170, 186, 186), (110, 126, 130), (94, 211, 197), (255, 181, 71)
def T(d, xy, s, w='Regular', px=18, col=INK): d.text(xy, s, font=font(w, px), fill=col)
PL = os.path.join(W, 'player'); DW = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'ShippingAcceptance', '20261104-105254-playable273-drivework1080-3f69e4e2')
TW, TH = 576, 324
im = Image.new('RGB', (1860, 2500), BG); d = ImageDraw.Draw(im)
T(d, (40, 28), 'ART-UI-11 MAIN343 · 缺件返港 → 港口补给 → 再出航（同一趟Ⅲ级货运，1080p）', 'Medium', 30)
T(d, (40, 78), 'BR-001 青禾至石脊食品直运：右推进 67%，柜内 0 件，余额 1010 CR。启明港抢修包取本航次实录报价 91 CR；交付地始终是石脊矿港。', 'Regular', 18, SUB)
ROWS = [('新增决策帧', [('rt-choice-1080.png', '去向框：默认停在交付地石脊矿港（不供应抢修包）', '确认航向 C', False),
                      ('rt-choice-haven-1080.png', '选启明港：「船坞 · 有抢修包」', '确认航向 C', False),
                      ('rt-f3-nokit-1080.png', '靠港缺件：柜内 0 件，临修缺件 需 1 件抢修包', '查看港口补给', False)]),
        ('', [('rt-supply-1080.png', '启明港补给：备件柜 0 / 2，单价 91 CR（本航次实录）', '购买 1 件', False),
              ('rt-supply-fail-1080.png', '买包没存上：单价下一行写原因，余额与柜内不变', '购买 1 件（重试）', False),
              (os.path.join(DW, 'return-stopover-order.png'), '同屏区分：停靠港 启明港 · 委托去向 石脊矿港', '续运至石脊矿港', True)]),
        ('现装实拍（同一航次，照用）', [(os.path.join(DW, 'return-drive-damaged.png'), '航行中缺件：返回航行台', '返回航行台', True),
                              (os.path.join(DW, 'return-resumed.png'), '续航启明港：导航 启明港，交付地 石脊矿港', '—', True),
                              (os.path.join(DW, 'return-yard-quote.png'), '船坞检测与报价预览：价格待定，确认彻修不可用', '—', True)]),
        ('', [(os.path.join(DW, 'return-drive-equipped.png'), '买包后 F3：柜内 1 件，离座检修', '离座检修', True),
              (os.path.join(DW, 'return-drive-patched.png'), '临修后：83% · 临修，柜内 0 件', '—', True)])]
y = 120
for title, row in ROWS:
    if title: T(d, (40, y), title, 'Medium', 22, ACC); y += 38
    for j, (p, cap, act, eq) in enumerate(row):
        x = 40 + j * (TW + 26); src = p if os.path.isabs(p) else os.path.join(PL, p)
        im.paste(Image.open(src).convert('RGB').resize((TW, TH), Image.LANCZOS), (x, y))
        if eq: d.rectangle((x, y, x + TW - 1, y + TH - 1), outline=DIM, width=2)
        T(d, (x, y + TH + 8), cap, 'Regular', 16, DIM if eq else SUB); T(d, (x, y + TH + 30), '主动作：' + act, 'Regular', 16, AMB if act != '—' else DIM)
    y += TH + 70
T(d, (40, y), '流程与读数', 'Medium', 22, ACC); y += 36
for l in ['返回航行台 → 去向框（默认交付地石脊矿港；启明港「有抢修包」）→ C 确认 → 主仪表：去向 启明港 · 交付地 石脊矿港',
          '到港 → 船坞检测 / 报价预览（价格待定，只看不付）→ F3 缺件「查看港口补给」→ 补给「购买 1 件」：1010 → 919 CR，柜内 0 → 1',
          '离座检修 → 诊断台抢修右推进、接通应急旁路（完成写盘时扣件）→ 83% · 临修，上限 175 m/s → F2「续运至石脊矿港」：去向回到交付地',
          '买包存档失败 → 单价下一行「保存失败，本次操作未生效。」，余额与柜内不变 → 再按「购买 1 件」重试，只扣一次',
          '不返港：C 确认石脊矿港 → 带伤交付，石脊不供应抢修包；操作数：返港补给全程 13，直接交付 2']:
    T(d, (40, y), l, 'Regular', 17, SUB); y += 30
y += 10; T(d, (40, y), '玩家图不带标注：player/。灰框为现装实拍（DriveWork342，同一航次）。入口 return-supply-sample.html；字段与缺口见 return-supply-fields.md。', 'Regular', 16, DIM)
im.crop((0, 0, im.size[0], y + 40)).save(os.path.join(W, 'm343-01-缺件返港补给.png')); print('M343_SHEET_OK')
