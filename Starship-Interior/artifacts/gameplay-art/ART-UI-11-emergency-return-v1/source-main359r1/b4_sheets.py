# ART-UI-11 MAIN359 r1 (Claude): review board - BR-004 边境补给 12 U 远望站 → 启明港 → 交付 → 卸货 → 归位 → 账本 (session chapter six), with the
# two MAIN359 fixes already frozen in staging-main359 shown for reference. Frames come from session-states.json (reused ones by path).
# Usage: python b4_sheets.py <work dir> <游戏 root>
import sys, os, json
from PIL import Image, ImageDraw, ImageFont
W, ROOT = sys.argv[1:3]
FONTS = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC', 'HarmonyOS_Sans_SC_%s.ttf')
font = lambda w, px: ImageFont.truetype(FONTS % w, int(px))
BG, INK, SUB, DIM, ACC, AMB, CARD = (14, 18, 22), (232, 238, 236), (170, 186, 186), (110, 126, 130), (94, 211, 197), (255, 181, 71), (11, 16, 19)
def T(d, xy, s, w='Regular', px=18, col=INK): d.text(xy, s, font=font(w, px), fill=col)
D = json.load(open(os.path.join(W, 'data', 'session-states.json'), encoding='utf-8'))
P = lambda img, t: os.path.normpath(os.path.join(W, D['img'][img][t]))
im = Image.new('RGB', (1900, 3000), BG); d = ImageDraw.Draw(im)
def paste(path, x, y, w, h):
    im.paste(Image.open(path).convert('RGB').resize((w, h), Image.LANCZOS), (x, y)); d.rectangle((x, y, x + w - 1, y + h - 1), outline=DIM, width=1)
def cardbox(st, x, y, w, h):
    d.rectangle((x, y, x + w - 1, y + h - 1), fill=CARD, outline=DIM, width=1); T(d, (x + 24, y + 70), st['cardTitle'], 'Medium', 19, INK)
    for i, l in enumerate(st['cardLines']): T(d, (x + 24, y + 108 + 28 * i), l, 'Regular', 14, SUB)
    for i, a in enumerate(st.get('cardActions', [])): d.rectangle((x + 24 + 130 * i, y + 180, x + 140 + 130 * i, y + 210), outline=(78, 108, 114)); T(d, (x + 34 + 130 * i, y + 184), a[0], 'Regular', 15, INK)
    T(d, (x + w - 70, y + 10), '文字卡', 'Regular', 13, DIM)
T(d, (40, 26), 'ART-UI-11 MAIN359 r1（候选 staging-main359r1）· BR-004 边境补给 12 U：远望站 → 启明港 → 交付 → 卸货 → 归位 → 账本', 'Medium', 27)
T(d, (40, 72), '接在 staging-main359 连续会话的第六章；已有画面按路径引用 359，本包只新增船坞与账本两张。实收、结算后余额与流水等同档原生回执，留空。', 'Regular', 17, SUB)
STRIP = [('rl-ready', '远望站 · 装好归位'), ('rl-departed', '启航 → 启明港'), ('b4-arrive', '启明港 · 到港'), ('b4-unloading', '交付并卸货 → 卸货中'),
         ('b4-done', '已归位 · 已入库 12 U'), ('b4-yard', 'F2 · 船坞（带伤默认）'), ('b4-ledger', '账本 5 · 最近结算'), (None, '')]
TW, TH = 445, 250; y = 116
T(d, (40, y), '① BR-004 这一段（720p，按会话顺序）', 'Medium', 18, ACC); y += 32
for i, (sid, cap) in enumerate(STRIP):
    if not sid: continue
    st = D['states'][sid]; x = 40 + (i % 4) * (TW + 13); yy = y + (i // 4) * (TH + 58)
    if st.get('kind') == 'text': cardbox(st, x, yy, TW, TH)
    else: paste(P(st['img'], '720'), x, yy, TW, TH)
    T(d, (x, yy + TH + 6), '%d %s' % (i + 1, cap), 'Regular', 15, INK); T(d, (x, yy + TH + 28), '余额 ' + D['money'][st['at']]['credits'], 'Regular', 14, AMB)
y += 2 * (TH + 58) + 20
BW, BH = 900, 506
rows = [('② 账本：BR-003 原图 → BR-004（同一页，金额全部留空）', 'hv-ledger', 'BR-003 最近结算（原图）：910 / −402 / 0 / 508 · 508 / 4871 / 0', 'b4-ledger',
         'BR-004 最近结算：七个金额与通知金额留空；「展开BR-004 结算单」的 4 取自原图同字号字形'),
        ('③ 两项小修已在 staging-main359（本会话沿用）', 'rn-orders-default', 'E359-01：Ⅱ 温室循环泵补给 8 U · 1195，去麦穗站，地区补给需求已满足，不可接',
         'rn-accept-failed', 'E359-02：接单未保存，委托未生效 → 重试接单只提交一次')]
for title, a, ca, b, cb in rows:
    T(d, (40, y), title, 'Medium', 18, ACC); y += 32
    paste(P(a, '1080'), 40, y, BW, BH); T(d, (40, y + BH + 8), ca, 'Regular', 15, AMB)
    paste(P(b, '1080'), 40 + BW + 20, y, BW, BH); T(d, (40 + BW + 20, y + BH + 8), cb, 'Regular', 15, AMB)
    y += BH + 48
for i, l in enumerate(['入口 session.html：顶栏章节「BR-004 到启明港」直接到这一段；也可从远望站启航后按「下一时刻」接上。',
                       '到港（驾驶仪货舱 12 / 24 U）、卸货中、作业页已归位没有同档原图，用文字卡；不在原图上改数字或驾驶仪。',
                       '依据、金额表、待补原图与开发日志见 session-fields.md。']):
    T(d, (40, y + i * 28), l, 'Regular', 16, DIM)
y += 3 * 28 + 20
assert y <= im.size[1], y
im.crop((0, 0, im.size[0], y)).save(os.path.join(W, 'm359r1-01-BR004到启明港.png')); print('M359R1_SHEET_OK', y)
