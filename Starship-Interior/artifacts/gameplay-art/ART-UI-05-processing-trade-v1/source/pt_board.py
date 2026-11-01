# ART-UI-05 (Claude, MAIN291): first-trip processing on the trade page - one board with the five states of the installed block
# (quote, accepted, outer port not yet, ready at Qiming, collected and loaded) and the save-failure contrast. Every line and button is
# the installed text of WayfarerClientHUD.cpp ProcessingPanel / WayfarerProcessing.cpp / WayfarerSessionProcessing.cpp; marks show what
# to delete (red strike), what to change (amber) and where the block sits. Numbers other than 4 U ore, 80 CR, 2 arrivals and 4 U parts are
# examples. PIL only, no Blender, no game files written.
# Usage: python pt_board.py <out png>
import sys
from PIL import Image, ImageDraw, ImageFont
OUT = sys.argv[1]
FONT = 'C:/Windows/Fonts/msyh.ttc'; F = {s: ImageFont.truetype(FONT, s) for s in (16, 18, 20, 21, 24, 26, 30)}
BG, PANEL, EDGE, TXT, DIM, TEAL, RED, AMBER = (12, 15, 18), (19, 31, 38), (54, 74, 82), (226, 233, 231), (112, 126, 131), (96, 214, 200), (236, 90, 80), (255, 196, 92)
BTN, BTN_EDGE, ERR = (28, 44, 52), (82, 110, 118), (240, 120, 100)
CW, GAP, X0, Y0 = 400, 26, 30, 150
STATES = [
    {'name': '1 报价', 'where': '启明港 · 持矿 4 U · 余额 1240 CR', 'need': '付多少、换什么、何时何地领',
     'market': [('矿料', 4), ('工程配件', 0)],
     'lines': [('委托加工', 26, 'k'), ('自带矿料 4 U → 工程配件 4 U', 21, 'k'), ('工期：两段航程 · 启明港领取', 20, 'k'),
               ('加工费 80 CR · 付款后 1160 CR', 21, 'k'), ('含原料成本 192 CR · 48.00 CR/U', 20, 'k')],
     'buttons': [('确认加工', True)], 'toast': None, 'ledger': None},
    {'name': '2 已受理', 'where': '启明港 · 确认并写盘成功', 'need': '已扣 4 U 矿和 80 CR；还要两次抵达',
     'market': [('矿料', 0), ('工程配件', 0)],
     'lines': [('委托加工', 26, 'k'), ('加工中 · 还需完成 2 段航程', 21, 'k'), ('加工尚未完成。', 20, 'del')],
     'buttons': [('领取成品', False)], 'toast': '加工已受理：4 U 矿料 → 4 U 工程配件，80 CR；两段航程后回启明港领取。',
     'ledger': ('委托加工 · 矿料 → 工程配件', '−80 CR')},
    {'name': '3 外港尚不能领', 'where': '远望站 · 第 1 次抵达后', 'need': '还差一程；只能回启明领',
     'market': [('矿料', 0), ('工程配件', 0)],
     'lines': [('委托加工', 26, 'k'), ('加工中 · 还需完成 1 段航程', 21, 'k'), ('请回启明港领取。', 20, 'k')],
     'buttons': [('领取成品', False)], 'toast': None, 'ledger': None, 'moveUp': True},
    {'name': '4 回启明可领', 'where': '启明港 · 第 2 次抵达', 'need': '已完工，现在可领',
     'market': [('矿料', 0), ('工程配件', 0)],
     'lines': [('委托加工', 26, 'k'), ('工程配件 4 U · 已完工', 21, 'k')],
     'buttons': [('领取成品', True)], 'toast': None, 'ledger': None, 'variant': '货位不足时加一行：需要空出 4 U 货位，成品继续保存在厂内。'},
    {'name': '5 领件已装船', 'where': '启明港 · 领取并写盘成功', 'need': '4 U 配件已进货舱',
     'market': [('矿料', 0), ('工程配件', 4)],
     'lines': [('委托加工', 26, 'k'), ('已领取 · 工程配件 4 U 已装船', 21, 'add'), ('自带矿料 4 U → 工程配件 4 U', 21, 'k'), ('工期：两段航程 · 启明港领取', 20, 'k')],
     'buttons': [('查看加工价格', True)], 'toast': '已领取 4 U 工程配件。', 'ledger': ('领取工程配件 4 U', '+0 CR')},
    {'name': '对照 · 保存失败', 'where': '启明港 · 确认时写盘失败', 'need': '没受理：矿、钱都没动，要重新看价',
     'market': [('矿料', 4), ('工程配件', 0)],
     'lines': [('委托加工', 26, 'k'), ('自带矿料 4 U → 工程配件 4 U', 21, 'k'), ('工期：两段航程 · 启明港领取', 20, 'k'), ('保存失败，本次操作未生效。', 21, 'err')],
     'buttons': [('查看加工价格', True)], 'toast': '保存失败，本次操作未生效。', 'ledger': None, 'variant': '领取时失败同理：保留"已完工"和可点的领取成品，成品留在厂内。'},
]
H = 1100; W = X0 * 2 + len(STATES) * CW + (len(STATES) - 1) * GAP
im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im)
d.text((X0, 18), '首趟委托加工 · 贸易页加工块的五个状态与保存失败对照（同一页、现装控件；4 U 自有矿 · 80 CR · 两次抵达 · 4 U 工程配件）', font=F[30], fill=TXT)
d.text((X0, 66), '白字 = 现装文字照用；红删除线 = 可删的重复；琥珀 = 只改文案或显示条件（复用现有行 / 现有错误色），无新控件、无新美术；按钮暗字 = 不可点。其他数字为示例。', font=F[20], fill=DIM)
d.text((X0, 96), '位置：现装加工块排在贸易页末尾，要先滚过 5 个货品的买卖行。建议在有加工单或持矿 ≥ 4 U 时移到"数量"行之前（只改顺序）。', font=F[20], fill=AMBER)


def strike(x, y, w, col):
    d.line([(x, y), (x + w, y)], fill=col, width=2)


for i, s in enumerate(STATES):
    x = X0 + i * (CW + GAP); y = Y0
    d.text((x, y - 4), s['name'], font=F[26], fill=TEAL if i < 5 else ERR); d.text((x, y + 30), s['where'], font=F[18], fill=DIM)
    py = y + 62; d.rounded_rectangle([x, py, x + CW, py + 620], radius=6, fill=PANEL, outline=EDGE, width=2)
    tx = ['航行', '委托', '贸易', '升级', '账本']; tw = CW / 5
    for j, t in enumerate(tx):
        cx = x + tw * j + tw / 2; d.text((cx, py + 10), t, font=F[18], fill=TXT if t == '贸易' else DIM, anchor='mt')
        if t == '贸易':
            d.line([(cx - 22, py + 36), (cx + 22, py + 36)], fill=TEAL, width=3)
    yy = py + 50; d.text((x + 14, yy), '…货品行（净水 / 食品 / 药品）', font=F[16], fill=DIM); yy += 26
    for g, held in s['market']:
        d.text((x + 14, yy), g, font=F[20], fill=TXT); d.text((x + 150, yy + 2), '库存 … · 持货 %d U' % held, font=F[18], fill=AMBER if (i in (1, 4) or (i == 5 and g == '矿料')) else DIM); yy += 30
        bw = (CW - 34) / 2
        for k, cap in enumerate(('买入', '卖出')):
            bx = x + 14 + k * (bw + 6); d.rounded_rectangle([bx, yy, bx + bw, yy + 26], radius=4, fill=BTN, outline=BTN_EDGE); d.text((bx + bw / 2, yy + 13), cap, font=F[16], fill=DIM, anchor='mm')
        yy += 36
    d.line([(x + 10, yy + 4), (x + CW - 10, yy + 4)], fill=EDGE, width=1); yy += 16
    for text, size, kind in s['lines']:
        col = {'k': TXT, 'del': RED, 'add': AMBER, 'err': ERR}[kind]; d.text((x + 14, yy), text, font=F[size], fill=col)
        tw_ = d.textlength(text, font=F[size])
        if kind == 'del':
            strike(x + 14, yy + size * 0.62, tw_, RED); d.text((x + 22 + tw_, yy + 2), '删：重复上一行', font=F[16], fill=RED)
        if kind == 'add':
            d.text((x + 14, yy + size + 6), '改：成功后用同一反馈行留一句回执，直到下次看价', font=F[16], fill=AMBER); yy += 24
        if kind == 'err':
            d.text((x + 14, yy + size + 6), '改：用贸易反馈同款错误色（state.error）', font=F[16], fill=AMBER); yy += 24
        yy += size + 14
    for cap, on in s['buttons']:
        d.rounded_rectangle([x + 14, yy, x + CW - 14, yy + 40], radius=5, fill=BTN, outline=TEAL if on else BTN_EDGE, width=2 if on else 1)
        d.text((x + CW / 2, yy + 20), cap, font=F[21], fill=TXT if on else DIM, anchor='mm'); yy += 52
    if s.get('moveUp'):
        d.text((x + 14, yy), '外港只在有加工单时出现此块', font=F[16], fill=DIM); yy += 24
    if s.get('variant'):
        words = s['variant']; line = ''
        for ch in words:
            if d.textlength(line + ch, font=F[16]) > CW - 28:
                d.text((x + 14, yy), line, font=F[16], fill=DIM); yy += 22; line = ''
            line += ch
        d.text((x + 14, yy), line, font=F[16], fill=DIM); yy += 22
    ty = py + 640
    if s['toast']:
        d.rounded_rectangle([x, ty, x + CW, ty + 78], radius=6, fill=(24, 36, 42), outline=EDGE); d.text((x + 10, ty + 6), '底部提示（现装 Message）', font=F[16], fill=DIM)
        line = ''; ly = ty + 30
        for ch in s['toast']:
            if d.textlength(line + ch, font=F[18]) > CW - 20:
                d.text((x + 10, ly), line, font=F[18], fill=ERR if i == 5 else TXT); ly += 22; line = ''
            line += ch
        d.text((x + 10, ly), line, font=F[18], fill=ERR if i == 5 else TXT)
    if s['ledger']:
        ly = ty + 88; d.text((x, ly), '账本 · 历史流水', font=F[16], fill=DIM); d.text((x, ly + 22), s['ledger'][0], font=F[18], fill=TXT); d.text((x + CW, ly + 22), s['ledger'][1], font=F[18], fill=TXT, anchor='ra')
    d.text((x, H - 70), '玩家此刻要知道：', font=F[18], fill=DIM); d.text((x, H - 44), s['need'], font=F[20], fill=TEAL if i < 5 else ERR)
im.save(OUT)
print('PT_BOARD', OUT, im.size)
