# ART-UI-07 (Claude): review images for direction C, second version, from the shots of shots_c.js (and the first-version shots of shots.js).
#   c2-01-第一版对比第二版.png   the same moments, first version left, second version right
#   c2-02-作业台与启航.png       the helm's departure slot and the work bench states
#   c2-03-交易与账本流程.png     trade phases (browse, compare, unavailable, retry, receipt) and the ledger cash explanation
#   c2-04-操作逻辑.png          the logic sheet
#   c2-05-720p检查.png          real 720p pixels at 1:1, including long place names
# Usage: python compose_c.py <ART-UI-07 work dir>
import sys, os
from PIL import Image, ImageDraw, ImageFont
WORK = sys.argv[1]; S2 = os.path.join(WORK, 'c2', 'shots'); S1 = os.path.join(WORK, 'shots', '1080'); OUT = os.path.join(WORK, 'c2')
F = {s: ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', s) for s in (22, 24, 34)}; FB = ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc', 26)
BG, T1, T2, AM = (9, 12, 14), (236, 240, 238), (170, 184, 186), (255, 181, 71)


def grid(name, title, cells, cols, cw, ch):
    lab, gap, top = 50, 14, 74; rows = (len(cells) + cols - 1) // cols
    im = Image.new('RGB', (cols * cw + (cols + 1) * gap, top + rows * (lab + ch + gap) + gap), BG); d = ImageDraw.Draw(im)
    d.text((gap, 18), title, font=F[34], fill=T1)
    for i, (path, head, note) in enumerate(cells):
        x = gap + (i % cols) * (cw + gap); y = top + (i // cols) * (lab + ch + gap)
        d.text((x + 2, y + 10), head, font=FB, fill=AM); d.text((x + 14 + d.textlength(head, font=FB), y + 12), note, font=F[22], fill=T2)
        im.paste(Image.open(path).convert('RGB').resize((cw, ch), Image.LANCZOS), (x, y + lab))
    im.save(os.path.join(OUT, name)); print('C2', name, im.size)


s2 = lambda n, r='1080': os.path.join(S2, r, n + '.png')
grid('c2-01-第一版对比第二版.png', 'C 三工作台：第一版（左）对第二版（右），同一时刻同一数据', [
    (os.path.join(S1, 'C-arrive-external.png'), '第一版', '进港·船外：通栏渐变底，四栏贴底'), (s2('fly-external'), '第二版', '切角读数板居中，页签带图标，靠港页签在航行中变暗'),
    (os.path.join(S1, 'C-sell-compare.png'), '第一版', '卖货：行内各有按钮，报价栏单独一块'), (s2('trade-compare'), '第二版', '中栏只选对象，右下动作区带 Enter / Esc；亏损带"亏"字标记'),
    (os.path.join(S1, 'C-sell-failed.png'), '第一版', '保存失败'), (s2('trade-retry'), '第二版', '报价划线失效，原位"重新报价"是主动作'),
    (os.path.join(S1, 'C-ledger-cash.png'), '第一版', '查账：现金差额'), (s2('ledger-cash'), '第二版', '标明取样起止；对账表三行'),
], 2, 1280, 720)
grid('c2-02-作业台与启航.png', '作业台与启航：同一个图标连起作业页签和航行台的启航栏', [
    (s2('dock-helm'), '航行台', '停靠：启航栏灰，挂着和 F3 页签同一个进度环'), (s2('work-loading'), '作业台', '装货中：货位 2 转运中，还要装 12 U'),
    (s2('work-returning'), '作业台', '等待归位：已装 20 U，图标换成搬运车，不画满格'), (s2('work-blocked'), '作业台', '通道受阻：唯一一句"请离开货梯和搬运通道"'),
    (s2('work-ready'), '作业台', '可以启航：车已归位，启航变成琥珀主按钮'), (s2('work-repair'), '作业台', '航行中按 F3：只有维修，靠港页签变暗'),
], 3, 864, 486)
grid('c2-03-交易与账本流程.png', '靠港台：中栏选对象，右栏底部动作区做决定（MAIN296 的五个交易阶段）', [
    (s2('trade-browse'), '浏览', '只有货品和持货；右栏给选中货品的动作'), (s2('trade-compare'), '报价', '应收 274、亏损 −52；港口比较按需展开'),
    (s2('trade-unavailable'), '不可成交', '启明矿料库存 0：应付写"—"，不补零'), (s2('trade-retry'), '重报', '保存失败，交易未成交；余额仍 2388'),
    (s2('trade-receipt'), '成交', '余额 2662，持货清零；回执留在动作区'), (s2('ledger-cash'), '账本', '已实现 +2908，现金 +2662，差额是船上矿料 246'),
], 3, 864, 486)
Image.open(s2('map')).save(os.path.join(OUT, 'c2-04-操作逻辑.png')); print('C2 c2-04')
CROPS = [(s2('trade-retry', '720'), (820, 60, 1280, 700), '720p 保存失败'), (s2('work-loading', '720'), (220, 60, 1280, 700), '720p 装货中'),
         (s2('fly-external', '720-long'), (300, 520, 1100, 720), '720p 长地名：青禾地表港'), (s2('dock-helm', '720-long'), (300, 520, 1100, 720), '720p 长地名：石脊矿港'),
         (s2('trade-quote', '720-long'), (0, 0, 560, 380), '720p 长地名：港名在左栏')]
W = 20 + 460 + 20 + 1060 + 20; im = Image.new('RGB', (W, 760 + 3 * 240), BG); d = ImageDraw.Draw(im); d.text((20, 14), '720p 原始像素（1:1，未放大）', font=F[34], fill=T1)
x, y = 20, 70
for i, (p, box, cap) in enumerate(CROPS):
    c = Image.open(p).convert('RGB').crop(box)
    if i == 0:
        im.paste(c, (20, 100)); d.text((20, 72), cap, font=F[24], fill=AM)
    elif i == 1:
        im.paste(c, (500, 100)); d.text((500, 72), cap, font=F[24], fill=AM)
    else:
        yy = 760 + (i - 2) * 240; d.text((20, yy - 4), cap, font=F[24], fill=AM); im.paste(c, (20, yy + 28))
im.save(os.path.join(OUT, 'c2-05-720p检查.png')); print('C2 c2-05', im.size)
