# ART-UI-10 · 船坞报价对照 (Claude): one review board for the three quotes (player frames stay unannotated in player/) with the existing
# ART-UI-10 frames it relies on shown as small referenced thumbnails (not redrawn).
# Usage: python yq_sheets.py <游戏 root> <work dir>
import sys, os, json
from PIL import Image, ImageDraw, ImageFont
ROOT, W = sys.argv[1:3]
FONTS = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC', 'HarmonyOS_Sans_SC_%s.ttf')
UI10 = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'gameplay-art', 'ART-UI-10-damaged-return-v1')
YQ = json.load(open(os.path.join(W, 'data', 'yardquote.json'), encoding='utf-8'))
font = lambda w, px: ImageFont.truetype(FONTS % w, int(px))
BG, INK, SUB, DIM, ACC = (14, 18, 22), (232, 238, 236), (170, 186, 186), (110, 126, 130), (94, 211, 197)


def T(d, xy, s, w='Regular', px=20, col=INK, anchor='la'): d.text(xy, s, font=font(w, px), fill=col, anchor=anchor)


TW, TH, GAP = 860, 484, 30
im = Image.new('RGB', (40 + 3 * (TW + GAP) + 10, 1560), BG); d = ImageDraw.Draw(im)
T(d, (40, 30), 'ART-UI-10 · 船坞报价对照：自备件 / 港供件 / 余额不足（现装 F2 控件）', 'Medium', 38)
T(d, (40, 88), '底图为 Shipping 实拍（supply1080 bb6ec164 / supply720 e98f4cce，启明港 F2 补给页）；先用同一套绘制重建实拍补给页，字形框与实拍相差 ≤ 2 px，再换成船坞内容。空格 = 待定数值的位置。', 'Regular', 20, SUB)
CAP = {'own': ('自备件', ['柜内有一包，材料行不收钱；工时、合计、修后余额留空。', '按钮：确认彻修 · 改用港供件 · 取消报价。', 'A 线结算后：余额 830 CR，左推进限功 69%。']),
       'port': ('港供件', ['柜内无件，自备件行写「柜内无件」；港供件、工时、合计、修后余额留空。', '按钮：确认彻修 · 取消报价。', 'B 线结算后：余额 2983 CR，左推进受损 39%。']),
       'short': ('余额不足', ['同自备件，但到港还没结算委托：余额 0 CR。确认置灰，旁边写', '「余额不足，还缺 ＿ CR。」；出口「返回委托」「取消报价」；修后余额为负（亏损色）。', '金额随报价填入；还缺多少 = 合计 − 余额。'])}
for j, key in enumerate(('own', 'port', 'short')):
    x = 40 + j * (TW + GAP); f = Image.open(os.path.join(W, 'player', 'yq-%s-1080.png' % key)).convert('RGB')
    T(d, (x, 150), CAP[key][0], 'Medium', 28, ACC); im.paste(f.resize((TW, TH), Image.LANCZOS), (x, 196))
    for k, ln in enumerate(CAP[key][1]): T(d, (x, 196 + TH + 16 + 30 * k), ln, 'Regular', 18, SUB)
y = 196 + TH + 130
T(d, (40, y), '已有画面（直接引用，不重画）', 'Medium', 26, ACC); y += 44
REF = [('staging-p0/player/a5-1080.png', 'a5 自备件报价（样板画法）'), ('staging-p0/player/a6-1080.png', 'a6 写盘失败 · 重试彻修'),
       ('staging-e325/player/b4-1080.png', 'b4 港供件未报价：确认置灰 +「港供件和工时尚未报价。」')]
RW, RH = 560, 315
for j, (rel, cap) in enumerate(REF):
    x = 40 + j * (RW + 40); f = Image.open(os.path.join(UI10, *rel.split('/'))).convert('RGB'); im.paste(f.resize((RW, RH), Image.LANCZOS), (x, y))
    T(d, (x, y + RH + 10), cap, 'Regular', 17, SUB); T(d, (x, y + RH + 36), 'ART-UI-10-damaged-return-v1/' + rel, 'Regular', 14, DIM)
x = 40 + 3 * (RW + 40); notes = ['还没报价时不用本组：沿用 e325 b4（置灰 + 原因）。', '写盘失败沿用 a6：「彻修未保存，余额、备件和船况未变。」', '+「重试彻修」。',
                                  '本组只换控件画法与新增余额不足一态；', '流程、文案与 ART-UI-10 一致。']
for k, ln in enumerate(notes): T(d, (x, y + 30 * k), ln, 'Regular', 18, SUB)
y += RH + 90
T(d, (40, y), '控件：F2 列表行（选中 = 252622 + 琥珀竖条）· Row298 数据行（标签 Secondary 18 / 金额 Barlow 26 / 文字 22）· Line 文本行 17 · BenchAction 主按钮（琥珀）/ 普通按钮 / 置灰按钮 · 底部余额行（交易页同款）。', 'Regular', 18, DIM)
T(d, (40, y + 32), '数据：备件柜 = economy.repair_kits / kit_issued；余额 = credits；检测行 = 每侧可用度与破口（正式航次尚无，见 staging-main334 G0）；港供件、工时 = 待定。', 'Regular', 18, DIM)
im.crop((0, 0, im.size[0], y + 80)).save(os.path.join(W, 'yq-01-船坞报价对照.png')); print('YQ_SHEET_OK')
