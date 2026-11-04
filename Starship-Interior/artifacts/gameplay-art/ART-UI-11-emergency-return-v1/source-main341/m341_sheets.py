# ART-UI-11 MAIN341 (Claude): one labelled review board - the three E341 cases (right column of the F2 委托 page), and the F3 维修 flow
# frames with the drill captures that follow a choice. Usage: python m341_sheets.py <ART-UI-11 dir> <work dir> <游戏 root>
import sys, os
from PIL import Image, ImageDraw, ImageFont
K, W, ROOT = sys.argv[1:4]
FONTS = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC', 'HarmonyOS_Sans_SC_%s.ttf')
font = lambda w, px: ImageFont.truetype(FONTS % w, int(px))
BG, INK, SUB, DIM, ACC, AMB = (14, 18, 22), (232, 238, 236), (170, 186, 186), (110, 126, 130), (94, 211, 197), (255, 181, 71)
def T(d, xy, s, w='Regular', px=18, col=INK): d.text(xy, s, font=font(w, px), fill=col)
PL = os.path.join(W, 'player'); SA = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'ShippingAcceptance')
TW, TH = 576, 324
im = Image.new('RGB', (1860, 2400), BG); d = ImageDraw.Draw(im)
T(d, (40, 28), 'ART-UI-11 MAIN341 · 再出航三例修正与 F3 推进舱抢修（1080p）', 'Medium', 30)
T(d, (40, 78), '同一航次伤情：右推进 0.6666（67%），上限 170 m/s。F3 行的按钮全部是演练专属命令（配平、派轮机员、领用、接手检修台、查看备件柜）；正式 F3 见最后一行实拍。', 'Regular', 18, SUB)
y = 130; T(d, (40, y), 'E341：委托详情右栏（青禾 F2）——柜内只数柜内；只有本趟可能再中弹时才列备件', 'Medium', 22, ACC); y += 38
for j, (k, cap) in enumerate((('rd-hand', '柜 0 手 1：备件柜 0 / 2、已领用 1 件，不出缺件句'), ('rd-tier2', 'Ⅱ级（航线远望站）：只显示已有伤情和限速'),
                              ('rd-candidate-off', '候选关闭（Ⅲ）：只显示已有伤情和限速'))):
    x = 40 + j * (TW + 26); crop = Image.open(os.path.join(PL, k + '-1080.png')).convert('RGB').crop((1228, 100, 1888, 760)).resize((TW, TW), Image.LANCZOS)
    im.paste(crop, (x, y)); T(d, (x, y + TW + 8), cap, 'Regular', 16, SUB)
y += TW + 60
T(d, (40, y), 'F3 作业 → 维修（演练命令提案）：看哪侧受损 → 是否配平 → 查看备件 → 派轮机员并领用，或接手检修台', 'Medium', 22, ACC); y += 38
ROW = [((os.path.join(PL, 'f3-hit-1080.png')), '发现：右推进 受损 67%；柜 1 / 2', '派轮机员抢修', False), ((os.path.join(PL, 'f3-trim-1080.png')), '配平后：左推进 67%（配平）', '派轮机员抢修', False),
       ((os.path.join(PL, 'f3-auth-1080.png')), '轮机员到岗 · 等待授权', '领用抢修包', False)]
ROW2 = [((os.path.join(PL, 'f3-nokit-1080.png')), '无件：派轮机员抢修置灰，旁边写原因', '配平推力', False),
        (os.path.join(SA, '20261103-160022-playable273-locker1080-f4b447f9', 'locker-one.png'), '等价交付：查看备件柜（现装演练实拍）', '—', True),
        (os.path.join(SA, '20261103-120013-playable273-patch1080-767e3c72', 'patch-bypass.png'), '等价交付：领用后接通应急旁路（现装演练实拍）', '—', True)]
DW = os.path.join(SA, '20261104-105254-playable273-drivework1080-3f69e4e2')
ROW3 = [(os.path.join(DW, 'return-drive-damaged.png'), '正式 F3 · 航行中缺件：临修缺件 需 1 件抢修包', '返回航行台', True),
        (os.path.join(DW, 'return-drive-equipped.png'), '正式 F3 · 靠港有件：工位 维修区 · 系统诊断台', '离座检修', True),
        (os.path.join(DW, 'return-drive-patched.png'), '正式 F3 · 临修后：83% · 临修，彻修去启明港船坞', '—', True)]
for n_, row in enumerate((ROW, ROW2, ROW3)):
    if n_ == 2:
        T(d, (40, y), '正式 F3（MAIN342 现装实拍 drivework1080 3f69e4e2，同一伤情）', 'Medium', 22, ACC); y += 38
    for j, (p, cap, act, eq) in enumerate(row):
        x = 40 + j * (TW + 26); im.paste(Image.open(p).convert('RGB').resize((TW, TH), Image.LANCZOS), (x, y))
        if eq: d.rectangle((x, y, x + TW - 1, y + TH - 1), outline=DIM, width=2)
        T(d, (x, y + TH + 8), cap, 'Regular', 16, DIM if eq else SUB)
        T(d, (x, y + TH + 30), ('主动作：' + act) if n_ == 2 else ('主动作（演练专属）：' + act) if act != '—' else '主动作：—', 'Regular', 16, AMB if act != '—' else DIM)
    y += TH + 70
T(d, (40, y), '玩家图不带标注：player/。灰框为等价交付（演练实拍为左推进；正式 F3 为现装实拍），不是本包画面。入口：redepart-sample.html、f3repair-sample.html；字段与出处 main341-fields.md。', 'Regular', 16, DIM)
im.crop((0, 0, im.size[0], y + 40)).save(os.path.join(W, 'm341-01-再出航修正与推进舱抢修.png')); print('M341_SHEET_OK')
